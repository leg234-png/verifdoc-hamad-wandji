"""Perplexité de SmolLM2-135M sur plusieurs catégories de textes (lot 2, membre B).

    python -m verifdoc.perplexite                     # (avec src/ dans le PYTHONPATH) écrit resultats/ppl.jsonl
    python src/verifdoc/perplexite.py --fenetre 512   # autre taille de fenêtre

Catégories (au moins 5 000 tokens SmolLM2 chacune, sauf « exemples_doc », gardée comme complément) :
  - docstrings    : docstrings du corpus officiel (`data/corpus/uncertainties.jsonl`, champ `doc`), anglais ;
  - code_source   : code Python de la bibliothèque installée (uncertainties 3.2.3 : core, ops, formatting,
                    parsing, umath_core, unumpy/core), docstrings et commentaires retirés (`ast`), pour
                    avoir du code pur ;
  - francais      : textes en français rédigés par le binôme (plan du livrable 1, journal, fiche de
                    contribution), dans leur version du commit courant ;
  - exemples_doc  : code d'exemple de la documentation officielle (lignes `>>>` et `...` du guide et des
                    docstrings) ; environ 3 800 tokens seulement : c'est tout ce que contient la doc.

Méthode : chaque texte est tokenisé, puis coupé en fenêtres de `--fenetre` tokens (sans recouvrement) ;
chaque fenêtre est précédée du token de début de document `<|endoftext|>` (id 0, celui qui sépare les
documents à l'entraînement de SmolLM2) et le modèle prédit TOUS ses tokens à partir des précédents. Sans ce
token, le premier token n'a aucun contexte et les suivants sont très mal prédits (essai : p(« import » |
« from uncertainties ») = 0,00002 sans, 0,81 avec). Une ligne de `resultats/ppl.jsonl` = une fenêtre : `somme_logprob` (log naturel) et `nb_tokens`
(tokens prédits, le token de début n'est pas compté). `evaluer.py ppl` agrège : perplexité = exp(- somme des log p / nombre de tokens).
CPU, float32, aucune graine nécessaire (calcul déterministe).

Le fichier `resultats/ppl_3_tokens.json` donne, pour une phrase courte, la probabilité de 3 tokens
successifs : c'est la matière du calcul à la main demandé dans le rapport (à refaire soi-même).
"""
import argparse
import ast
import glob
import json
import math
import os
import platform
import re
import subprocess
import time

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELE = "HuggingFaceTB/SmolLM2-135M"
FICHIERS_SOURCE = ["core.py", "ops.py", "formatting.py", "parsing.py", "umath_core.py", "unumpy/core.py"]
FICHIERS_FR = ["plan/livrable-1-plan.md", "journal-decisions.md", "contribution.md"]
PHRASE_3_TOKENS = "from uncertainties import ufloat"


def _commit(chemin):
    try:
        return subprocess.run(["git", "log", "-1", "--format=%h", "--", chemin], cwd=RACINE, capture_output=True,
                              text=True, timeout=10).stdout.strip() or "non commité"
    except Exception:
        return "?"


def _lire_jsonl(chemin):
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def sans_docstrings(source):
    """Code Python sans docstrings ni commentaires (réécrit par ast.unparse)."""
    arbre = ast.parse(source)
    for noeud in ast.walk(arbre):
        corps = getattr(noeud, "body", None)
        if isinstance(corps, list) and corps and isinstance(corps[0], ast.Expr) \
                and isinstance(getattr(corps[0], "value", None), ast.Constant) and isinstance(corps[0].value.value, str):
            noeud.body = corps[1:] or [ast.Pass()]
    return ast.unparse(arbre)


def textes_par_categorie():
    """{categorie: [(source, texte), ...]}"""
    import uncertainties
    corpus = _lire_jsonl(os.path.join(RACINE, "data", "corpus", "uncertainties.jsonl"))
    guide = _lire_jsonl(os.path.join(RACINE, "data", "corpus", "guide.jsonl"))
    cats = {"docstrings": [("data/corpus/uncertainties.jsonl#doc", "\n\n".join(e["doc"] for e in corpus if e.get("doc")))]}
    dossier = os.path.dirname(uncertainties.__file__)
    cats["code_source"] = []
    for f in FICHIERS_SOURCE:
        with open(os.path.join(dossier, f), encoding="utf-8") as h:
            cats["code_source"].append((f"uncertainties {uncertainties.__version__} : {f}", sans_docstrings(h.read())))
    cats["francais"] = []
    for f in FICHIERS_FR:
        with open(os.path.join(RACINE, f), encoding="utf-8") as h:
            cats["francais"].append((f"{f}@{_commit(f)}", h.read()))
    lignes = []
    for e in guide + corpus:
        lignes += [m.group(2) for m in re.finditer(r"(?m)^\s*(>>>|\.\.\.) ?(.*)$", e.get("doc", ""))]
    cats["exemples_doc"] = [("lignes >>> et ... du guide et des docstrings", "\n".join(lignes))]
    return cats


def charger(modele=MODELE):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_grad_enabled(False)
    tok = AutoTokenizer.from_pretrained(modele)
    lm = AutoModelForCausalLM.from_pretrained(modele, dtype=torch.float32)
    lm.eval()
    return tok, lm


def logprobs(lm, ids, debut=0):
    """log p(token_i | <|endoftext|>, tokens_<i) pour chaque token de `ids` (log naturel), liste de floats.
    `debut` : id du token de début de document ajouté devant (non prédit, non compté)."""
    import torch
    x = torch.tensor([[debut] + list(ids)])
    lp = torch.log_softmax(lm(x).logits[0, :-1].float(), dim=-1)
    return lp.gather(1, x[0, 1:].unsqueeze(1)).squeeze(1).tolist()


def evaluer_textes(tok, lm, cats, fenetre, nom_modele):
    lignes = []
    for cat, textes in cats.items():
        for source, texte in textes:
            ids = tok(texte)["input_ids"]
            for debut in range(0, len(ids), fenetre):
                morceau = ids[debut:debut + fenetre]
                lp = logprobs(lm, morceau, tok.bos_token_id or 0)
                lignes.append({"modele": nom_modele, "categorie": cat, "nb_tokens": len(lp),
                               "somme_logprob": round(sum(lp), 6), "source": source, "debut_token": debut,
                               "fenetre": fenetre})
        n = sum(l["nb_tokens"] for l in lignes if l["categorie"] == cat)
        s = sum(l["somme_logprob"] for l in lignes if l["categorie"] == cat)
        print(f"{cat:13s} {n:6d} tokens  perplexité {math.exp(-s / n):8.2f}", flush=True)
    return lignes


def trois_tokens(tok, lm, phrase=PHRASE_3_TOKENS):
    ids = tok(phrase)["input_ids"]
    lp = logprobs(lm, ids, tok.bos_token_id or 0)
    toks = tok.convert_ids_to_tokens(ids)
    detail = [{"token": toks[i], "contexte": "<|endoftext|>" + tok.decode(ids[:i]), "probabilite": math.exp(lp[i]),
               "log_p": lp[i]} for i in range(len(lp))][-3:]
    return {"phrase": phrase, "tokens": toks, "trois_derniers_tokens": detail,
            "perplexite_calculee_par_le_code": math.exp(-sum(d["log_p"] for d in detail) / 3),
            "note": "à refaire à la main dans le rapport : PPL = exp(-(log p1 + log p2 + log p3) / 3)"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modele", default=MODELE)
    ap.add_argument("--fenetre", type=int, default=1024)
    ap.add_argument("--sortie", default=os.path.join(RACINE, "resultats", "ppl.jsonl"))
    a = ap.parse_args()
    t0 = time.perf_counter()
    tok, lm = charger(a.modele)
    nom = a.modele.split("/")[-1]
    lignes = evaluer_textes(tok, lm, textes_par_categorie(), a.fenetre, nom)
    machine = f"{platform.machine()} {platform.system()} {platform.release()}, CPU float32"
    for l in lignes:
        l["machine"] = machine
    os.makedirs(os.path.dirname(a.sortie), exist_ok=True)
    with open(a.sortie, "w", encoding="utf-8") as f:
        for l in lignes:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
    detail = trois_tokens(tok, lm)
    with open(os.path.join(os.path.dirname(a.sortie), "ppl_3_tokens.json"), "w", encoding="utf-8") as f:
        json.dump({"modele": nom, **detail}, f, ensure_ascii=False, indent=2)
    print(f"{len(lignes)} fenêtres écrites dans {a.sortie} ({time.perf_counter() - t0:.0f} s)")


if __name__ == "__main__":
    main()
