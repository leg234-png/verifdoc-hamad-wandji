"""Lot 2 (membre A) : tokenisation Qwen3 vs SmolLM2 sur plusieurs types de textes.

Hypothèse 1 (plan, partie tokens) : la documentation d'uncertainties, pleine de
notations `0.20+/-0.01` et `1.2(3)e-5`, coûte au moins 1,4x plus de tokens par
mot que la prose anglaise ordinaire (tokenizer Qwen3).

    pip install -r requirements.txt
    python scripts/tokenisation.py --prose data/textes/prose_anglaise.txt

Le fichier de prose anglaise ordinaire n'est pas fourni : prendre un texte du
domaine public (ex. un chapitre d'un roman sur gutenberg.org, ~5 000 mots) et
noter sa source dans data/SOURCES.md.

Produit resultats/tokens.jsonl, une ligne par mesure :
  {"type": "mesure", "tokenizer": ..., "categorie": ..., "nb_tokens", "nb_mots", "nb_caracteres",
   "tokens_par_mot", "tokens_par_caractere"}
  {"type": "decoupage", "tokenizer": ..., "texte": ..., "tokens": [...]}       # à commenter dans le journal
  {"type": "cout_rag", "tokenizer": ..., "k": ..., "nb_tokens_prompt": ...}
et affiche les tableaux Markdown pour le rapport.
"""
import argparse
import json
import os
import platform
import statistics

from tokenizers import Tokenizer

TOKENIZERS = {"qwen3": "Qwen/Qwen3-1.7B", "smollm2": "HuggingFaceTB/SmolLM2-135M"}
DECOUPAGES = [
    "x = ufloat(0.20, 0.01)  # 0.20+/-0.01",
    "ufloat_fromstr(\"1.2(3)e-5\") vaut (1.2+/-0.3)e-05",
    "uncertainties.umath.sqrt(x) et unumpy.std_devs(arr)",
    "Comment obtenir l'erreur relative d'une mesure ?",
]
GABARIT_RAG = (
    "Tu es un assistant de documentation pour la bibliothèque Python uncertainties 3.2.3. "
    "Réponds uniquement à partir des passages ci-dessous et cite-les entre crochets, "
    "ex. [uncertainties.ufloat#0]. Si le symbole demandé n'existe pas, dis-le.\n\n"
    "{passages}\n\nQuestion : {question}\nRéponse :"
)


def lire_jsonl(chemin):
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def textes(args):
    cats = {}
    cats["docstrings"] = "\n\n".join(e["doc"] for e in lire_jsonl(args.corpus))
    if os.path.exists(args.guide):
        cats["guide_utilisateur"] = "\n\n".join(e["doc"] for e in lire_jsonl(args.guide))
    if os.path.exists(args.questions):
        cats["questions_fr"] = "\n".join(q["question"] for q in lire_jsonl(args.questions))
    if args.prose:
        with open(args.prose, encoding="utf-8") as f:
            cats["prose_anglaise"] = f.read()
    return cats


def tableau(entetes, lignes):
    out = ["| " + " | ".join(entetes) + " |", "|" + "|".join("---" for _ in entetes) + "|"]
    for l in lignes:
        out.append("| " + " | ".join(f"{x:.3f}" if isinstance(x, float) else str(x) for x in l) + " |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", default="data/corpus/uncertainties.jsonl")
    ap.add_argument("--guide", default="data/corpus/guide.jsonl")
    ap.add_argument("--questions", default="data/questions.jsonl")
    ap.add_argument("--prose", help="texte de prose anglaise ordinaire (domaine public)")
    ap.add_argument("--sortie", default="resultats/tokens.jsonl")
    a = ap.parse_args()

    cats = textes(a)
    if "prose_anglaise" not in cats:
        print("[attention] pas de --prose : le rapport docstrings / prose ne pourra pas être calculé")
    corpus = lire_jsonl(a.corpus) + (lire_jsonl(a.guide) if os.path.exists(a.guide) else [])
    question = "Comment obtenir l'erreur relative d'une mesure avec UFloat.relative_error ?"
    machine = f"{platform.system()} {platform.machine()}"
    sortie, lignes_tab, ratios = [], [], {}

    for court, nom_hf in TOKENIZERS.items():
        tok = Tokenizer.from_pretrained(nom_hf)
        n_tok = lambda t: len(tok.encode(t, add_special_tokens=False).ids)
        for cat, t in cats.items():
            nt, nm, nc = n_tok(t), len(t.split()), len(t)
            sortie.append({"type": "mesure", "tokenizer": court, "modele_hf": nom_hf, "categorie": cat,
                           "nb_tokens": nt, "nb_mots": nm, "nb_caracteres": nc,
                           "tokens_par_mot": nt / nm, "tokens_par_caractere": nt / nc, "machine": machine})
            lignes_tab.append([court, cat, nt, nm, nc, nt / nm, nt / nc])
            ratios[(court, cat)] = nt / nm
        for t in DECOUPAGES:
            enc = tok.encode(t, add_special_tokens=False)
            sortie.append({"type": "decoupage", "tokenizer": court, "texte": t, "tokens": enc.tokens,
                           "nb_tokens": len(enc.ids)})
        # coût d'un prompt RAG : k passages de longueur médiane du corpus
        long_med = statistics.median(n_tok(e["doc"]) for e in corpus)
        passage_type = sorted(corpus, key=lambda e: abs(n_tok(e["doc"]) - long_med))[0]
        for k in (1, 3, 5, 10):
            passages = "\n\n".join(f"[{passage_type['id']}#{j}]\n{passage_type['doc']}" for j in range(k))
            nt = n_tok(GABARIT_RAG.format(passages=passages, question=question))
            sortie.append({"type": "cout_rag", "tokenizer": court, "k": k, "nb_tokens_prompt": nt,
                           "tokens_passage_median": long_med})

    os.makedirs(os.path.dirname(a.sortie) or ".", exist_ok=True)
    with open(a.sortie, "w", encoding="utf-8") as f:
        for l in sortie:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")

    print("## Tokens par mot et par caractère\n")
    print(tableau(["tokenizer", "catégorie", "tokens", "mots", "caractères", "tokens/mot", "tokens/caractère"],
                  lignes_tab))
    if ("qwen3", "prose_anglaise") in ratios:
        r = ratios[("qwen3", "docstrings")] / ratios[("qwen3", "prose_anglaise")]
        print(f"\nHypothèse 1 (Qwen3) : docstrings / prose = {r:.2f}x tokens par mot "
              f"(seuil prévu 1,4x : {'confirmée' if r >= 1.4 else 'réfutée'})")
    print("\n## Découpages (à commenter dans le journal)\n")
    for l in sortie:
        if l["type"] == "decoupage":
            print(f"- {l['tokenizer']} ({l['nb_tokens']}) : " + " | ".join(l["tokens"]))
    print("\n## Coût du prompt RAG (tokens)\n")
    print(tableau(["tokenizer", "k", "tokens du prompt"],
                  [[l["tokenizer"], l["k"], l["nb_tokens_prompt"]] for l in sortie if l["type"] == "cout_rag"]))
    print(f"\n-> {a.sortie}")


if __name__ == "__main__":
    main()
