"""Adaptation LoRA de SmolLM2-360M-Instruct pour répondre au format JSON {reponse, symboles, code} (lot 3, B).

    python src/verifdoc/lora.py                       # entraîne, mesure avant/après, écrit les résultats
    python src/verifdoc/lora.py --epoques 1 --limite 16 --sortie-format /tmp/f.jsonl   # essai rapide

Boucle PyTorch écrite à la main (autorisée par le sujet, à la place de peft/trl) : chaque matrice adaptée
W (d_out × d_in) devient W x + (alpha / r) · B A x, avec A (r × d_in) initialisée au hasard et B
(d_out × r) à zéro, si bien que le modèle de départ est exactement le modèle de base. Seules A et B sont
entraînées ; tous les poids d'origine sont gelés. Nombre de paramètres entraînables par matrice :
r · (d_in + d_out) ; le script l'affiche et le compare au décompte réel des tenseurs.

Données : data/lora/train.jsonl (entraînement) et data/lora/test.jsonl (perte de validation et mesure
avant/après) au format `messages` [system, user, assistant] ; la perte ne porte que sur les tokens de la
réponse de l'assistant (le prompt est masqué). Pas de sélection de modèle sur la validation : nombre
d'époques fixé à l'avance, le jeu de test ne sert qu'à mesurer.

Sorties :
  - resultats/format.jsonl            {id, config, sortie} pour le modèle de base et le modèle adapté, sur
                                       les 30 exemples de test (décodage glouton, même prompt système) ;
  - resultats/lora_pertes.jsonl       perte d'entraînement par pas et de validation régulièrement ;
  - resultats/lora_parametres.json    paramètres entraînables (formule et code), hyperparamètres, machine ;
  - resultats/figures/lora_pertes.png courbes de perte ;
  - sorties_lora/adaptateur_r<r>.pt   poids A et B (dans .gitignore : jamais versionné).
Puis : python evaluer.py format resultats/format.jsonl --bib uncertainties
"""
import argparse
import json
import math
import os
import platform
import random
import time

import torch
from torch import nn

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELE = "HuggingFaceTB/SmolLM2-360M-Instruct"


class LoRALinear(nn.Module):
    """y = W x + (alpha / r) · B (A dropout(x)) ; W gelée."""

    def __init__(self, base: nn.Linear, r=8, alpha=16, dropout=0.05):
        super().__init__()
        self.base = base
        self.r, self.echelle = r, alpha / r
        self.A = nn.Parameter(torch.empty(r, base.in_features, dtype=base.weight.dtype, device=base.weight.device))
        self.B = nn.Parameter(torch.zeros(base.out_features, r, dtype=base.weight.dtype, device=base.weight.device))
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))
        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        return self.base(x) + (self.dropout(x) @ self.A.T @ self.B.T) * self.echelle


def ajouter_lora(modele, cibles=("q_proj", "v_proj"), r=8, alpha=16, dropout=0.05):
    """Remplace les nn.Linear dont le nom finit par une des `cibles` ; renvoie la liste (nom, d_in, d_out)."""
    for p in modele.parameters():
        p.requires_grad = False
    remplaces = []
    for nom, module in list(modele.named_modules()):
        for enfant_nom, enfant in list(module.named_children()):
            if isinstance(enfant, nn.Linear) and enfant_nom in cibles:
                setattr(module, enfant_nom, LoRALinear(enfant, r, alpha, dropout))
                remplaces.append((f"{nom}.{enfant_nom}", enfant.in_features, enfant.out_features))
    return remplaces


def lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def encoder(tok, exemple, max_len):
    """input_ids et labels (-100 sur le prompt) pour un exemple [system, user, assistant]."""
    msgs = exemple["messages"]
    prompt = tok.apply_chat_template(msgs[:-1], add_generation_prompt=True, tokenize=False)
    complet = tok.apply_chat_template(msgs, tokenize=False)
    if not complet.startswith(prompt):
        raise ValueError(f"{exemple['id']} : le gabarit de conversation ne prolonge pas le prompt")
    ids_p = tok(prompt, add_special_tokens=False)["input_ids"]
    ids = tok(complet, add_special_tokens=False)["input_ids"][:max_len]
    labels = [-100] * min(len(ids_p), len(ids)) + ids[len(ids_p):]
    return ids, labels


def lots(donnees, taille, pad_id, melanger, graine):
    ordre = list(range(len(donnees)))
    if melanger:
        random.Random(graine).shuffle(ordre)
    for i in range(0, len(ordre), taille):
        paquet = [donnees[j] for j in ordre[i:i + taille]]
        n = max(len(ids) for ids, _ in paquet)
        ids = torch.full((len(paquet), n), pad_id)
        lab = torch.full((len(paquet), n), -100)
        att = torch.zeros((len(paquet), n), dtype=torch.long)
        for k, (x, y) in enumerate(paquet):
            ids[k, :len(x)], lab[k, :len(y)], att[k, :len(x)] = torch.tensor(x), torch.tensor(y), 1
        yield ids, lab, att


def perte_moyenne(modele, donnees, taille, pad_id, dev):
    modele.eval()
    tot, n = 0.0, 0
    with torch.no_grad():
        for ids, lab, att in lots(donnees, taille, pad_id, False, 0):
            out = modele(input_ids=ids.to(dev), attention_mask=att.to(dev))
            logits = out.logits[:, :-1].float()
            cible = lab[:, 1:].to(dev)
            l = nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), cible.reshape(-1),
                                            ignore_index=-100, reduction="sum")
            tot += l.item()
            n += (cible != -100).sum().item()
    modele.train()
    return tot / n


def generer(modele, tok, exemples, dev, max_new):
    modele.eval()
    sorties = []
    with torch.no_grad():
        for e in exemples:
            prompt = tok.apply_chat_template(e["messages"][:-1], add_generation_prompt=True, tokenize=False)
            x = tok(prompt, return_tensors="pt", add_special_tokens=False).to(dev)
            y = modele.generate(**x, max_new_tokens=max_new, do_sample=False, pad_token_id=tok.pad_token_id,
                                eos_token_id=tok.eos_token_id)
            sorties.append(tok.decode(y[0, x["input_ids"].shape[1]:], skip_special_tokens=True).strip())
    modele.train()
    return sorties


def figure(pertes, chemin):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    tr = [(p["etape"], p["perte_train"]) for p in pertes if "perte_train" in p]
    va = [(p["etape"], p["perte_val"]) for p in pertes if "perte_val" in p]
    fig, ax = plt.subplots(figsize=(5.5, 3.6), dpi=150)
    ax.plot(*zip(*tr), alpha=0.5, label="entraînement (par pas)")
    ax.plot(*zip(*va), "o-", label="validation (30 ex. de test)")
    ax.set_xlabel("pas d'optimisation")
    ax.set_ylabel("perte (nats / token de réponse)")
    ax.set_title("LoRA SmolLM2-360M-Instruct")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    fig.savefig(chemin)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modele", default=MODELE)
    ap.add_argument("--r", type=int, default=8)
    ap.add_argument("--alpha", type=int, default=16)
    ap.add_argument("--dropout", type=float, default=0.05)
    ap.add_argument("--cibles", nargs="+", default=["q_proj", "v_proj"])
    ap.add_argument("--epoques", type=int, default=3)
    ap.add_argument("--lot", type=int, default=4)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--max-len", type=int, default=512)
    ap.add_argument("--max-new", type=int, default=320)
    ap.add_argument("--graine", type=int, default=0)
    ap.add_argument("--val-tous", type=int, default=10, help="perte de validation tous les N pas")
    ap.add_argument("--limite", type=int, help="n'utiliser que N exemples (essai rapide)")
    ap.add_argument("--sortie-format", default=os.path.join(RACINE, "resultats", "format.jsonl"))
    ap.add_argument("--resultats", default=os.path.join(RACINE, "resultats"))
    a = ap.parse_args()

    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(a.graine)
    random.seed(a.graine)
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.modele)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    modele = AutoModelForCausalLM.from_pretrained(a.modele, dtype=torch.float32).to(dev)
    court = a.modele.split("/")[-1].lower()
    train, test = lire(os.path.join(RACINE, "data", "lora", "train.jsonl")), lire(os.path.join(RACINE, "data", "lora", "test.jsonl"))
    if a.limite:
        train, test = train[:a.limite], test[:max(4, a.limite // 4)]
    enc_train = [encoder(tok, e, a.max_len) for e in train]
    enc_test = [encoder(tok, e, a.max_len) for e in test]
    t_debut = time.perf_counter()

    # 1. avant : modèle de base, même prompt système que les données
    print(f"appareil : {dev} ; génération avant adaptation ({len(test)} exemples)...", flush=True)
    avant = generer(modele, tok, test, dev, a.max_new)

    # 2. LoRA
    t_lora = time.perf_counter()
    remplaces = ajouter_lora(modele, a.cibles, a.r, a.alpha, a.dropout)
    modele.to(dev)
    entrainables = sum(p.numel() for p in modele.parameters() if p.requires_grad)
    total = sum(p.numel() for p in modele.parameters())
    formule = sum(a.r * (din + dout) for _, din, dout in remplaces)
    formes = sorted({(din, dout) for _, din, dout in remplaces})
    print(f"{len(remplaces)} matrices adaptées, formes (d_in, d_out) : {formes}")
    print(f"paramètres entraînables : code = {entrainables:,} ; formule r(d_in + d_out) = {formule:,} ; "
          f"total du modèle = {total:,} ({100 * entrainables / total:.3f} %)", flush=True)
    optim = torch.optim.AdamW([p for p in modele.parameters() if p.requires_grad], lr=a.lr, weight_decay=0.0)
    pas_par_epoque = math.ceil(len(enc_train) / a.lot)
    total_pas = pas_par_epoque * a.epoques
    sched = torch.optim.lr_scheduler.LambdaLR(optim, lambda s: min(1.0, (s + 1) / 10) * max(0.0, 1 - s / total_pas))
    pertes = [{"etape": 0, "epoque": 0, "perte_val": perte_moyenne(modele, enc_test, a.lot, tok.pad_token_id, dev)}]
    print(f"pas 0 : perte de validation {pertes[0]['perte_val']:.4f}", flush=True)
    modele.train()
    pas = 0
    for ep in range(1, a.epoques + 1):
        for ids, lab, att in lots(enc_train, a.lot, tok.pad_token_id, True, a.graine + ep):
            out = modele(input_ids=ids.to(dev), attention_mask=att.to(dev))
            logits = out.logits[:, :-1].float()
            perte = nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), lab[:, 1:].to(dev).reshape(-1),
                                                ignore_index=-100)
            optim.zero_grad()
            perte.backward()
            torch.nn.utils.clip_grad_norm_([p for p in modele.parameters() if p.requires_grad], 1.0)
            optim.step()
            sched.step()
            pas += 1
            ligne = {"etape": pas, "epoque": ep, "perte_train": round(perte.item(), 5)}
            if pas % a.val_tous == 0 or pas == total_pas:
                ligne["perte_val"] = round(perte_moyenne(modele, enc_test, a.lot, tok.pad_token_id, dev), 5)
            pertes.append(ligne)
            print(f"époque {ep} pas {pas}/{total_pas} : perte {ligne['perte_train']:.4f}"
                  + (f" ; validation {ligne['perte_val']:.4f}" if "perte_val" in ligne else ""), flush=True)
    t_entrainement = time.perf_counter() - t_lora

    # 3. après
    print("génération après adaptation...", flush=True)
    apres = generer(modele, tok, test, dev, a.max_new)

    # 4. sorties
    os.makedirs(os.path.join(RACINE, "sorties_lora"), exist_ok=True)
    torch.save({n: p.detach().cpu() for n, p in modele.named_parameters() if p.requires_grad},
               os.path.join(RACINE, "sorties_lora", f"adaptateur_r{a.r}.pt"))
    os.makedirs(os.path.dirname(a.sortie_format), exist_ok=True)
    with open(a.sortie_format, "w", encoding="utf-8") as f:
        for conf, sorties in ((f"{court}_base", avant), (f"{court}_lora_r{a.r}", apres)):
            for e, s in zip(test, sorties):
                f.write(json.dumps({"id": e["id"], "config": conf, "sortie": s}, ensure_ascii=False) + "\n")
    if not a.limite:
        with open(os.path.join(a.resultats, "lora_pertes.jsonl"), "w", encoding="utf-8") as f:
            for p in pertes:
                f.write(json.dumps(p) + "\n")
        figure(pertes, os.path.join(a.resultats, "figures", "lora_pertes.png"))
        with open(os.path.join(a.resultats, "lora_parametres.json"), "w", encoding="utf-8") as f:
            json.dump({"modele": a.modele, "r": a.r, "alpha": a.alpha, "dropout": a.dropout, "cibles": a.cibles,
                       "matrices_adaptees": len(remplaces), "formes_d_in_d_out": formes,
                       "parametres_entrainables_code": entrainables, "parametres_entrainables_formule": formule,
                       "parametres_total": total, "epoques": a.epoques, "taille_lot": a.lot, "lr": a.lr,
                       "max_len": a.max_len, "graine": a.graine, "exemples_train": len(train), "exemples_test": len(test),
                       "appareil": dev, "machine": f"{platform.machine()} {platform.system()} {platform.release()}",
                       "duree_s": round(time.perf_counter() - t_debut, 1), "duree_entrainement_s": round(t_entrainement, 1)},
                      f, ensure_ascii=False, indent=2)
    print(f"terminé en {time.perf_counter() - t_debut:.0f} s ; résultats dans {a.sortie_format}")


if __name__ == "__main__":
    main()
