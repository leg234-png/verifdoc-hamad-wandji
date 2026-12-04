"""Lot 4 (membre A) : compare 2 découpages x 3 méthodes de recherche.

    python scripts/recherche.py                 # 6 configurations (BM25, dense, hybride)
    python scripts/recherche.py --sans-dense    # BM25 seul (pas de téléchargement)

Écrit resultats/recherche.jsonl (10 premiers passages par question et configuration,
format de `evaluer.py recherche`) puis affiche rappel@1/@5/@10 et MRR, par type.
"""
import argparse
import json
import os
import sys
import time

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402
from verifdoc.rag import Index  # noqa: E402


def main(argv=None, encodeur=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--questions", default=os.path.join(RACINE, "data", "questions.jsonl"))
    ap.add_argument("--sortie", default=os.path.join(RACINE, "resultats", "recherche.jsonl"))
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--sans-dense", action="store_true")
    a = ap.parse_args(argv)

    qs = evaluer.lire_jsonl(a.questions)
    methodes = ["bm25"] if a.sans_dense else ["bm25", "dense", "hybride"]
    lignes = []
    for decoupage in ("symbole", "fenetre"):
        index = Index.depuis_corpus(decoupage, encodeur=encodeur)
        print(f"découpage {decoupage} : {len(index.passages)} passages")
        for m in methodes:
            debut = time.perf_counter()
            for q in qs:
                t0 = time.perf_counter()
                passages = index.rechercher(q["question"], k=a.k, methode=m)
                lignes.append({"qid": q["id"], "config": f"{decoupage}_{m}", "passages": passages,
                               "latence_s": round(time.perf_counter() - t0, 4)})
            print(f"  {m} : {time.perf_counter() - debut:.1f} s pour {len(qs)} questions")
    os.makedirs(os.path.dirname(a.sortie), exist_ok=True)
    with open(a.sortie, "w", encoding="utf-8") as f:
        for l in lignes:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
    print(f"-> {a.sortie}\n")
    evaluer.cmd_recherche(argparse.Namespace(questions=a.questions, resultats=a.sortie))


if __name__ == "__main__":
    main()
