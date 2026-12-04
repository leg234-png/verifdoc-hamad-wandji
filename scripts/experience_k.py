"""Lot 4 (membre A) : expérience de paramètre k = 1, 3, 5, 10.

    python scripts/experience_k.py

Lit resultats/recherche.jsonl (produit par scripts/recherche.py), calcule le rappel@k
de chaque configuration pour k = 1, 3, 5, 10 (questions avec preuve seulement), écrit
resultats/k_vs_rappel.jsonl et la figure resultats/figures/k_vs_rappel.png.
"""
import argparse
import json
import os
import sys
from collections import defaultdict

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402

KS = (1, 3, 5, 10)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--questions", default=os.path.join(RACINE, "data", "questions.jsonl"))
    ap.add_argument("--resultats", default=os.path.join(RACINE, "resultats", "recherche.jsonl"))
    ap.add_argument("--sortie", default=os.path.join(RACINE, "resultats", "k_vs_rappel.jsonl"))
    ap.add_argument("--figure", default=os.path.join(RACINE, "resultats", "figures", "k_vs_rappel.png"))
    a = ap.parse_args(argv)

    qs = {q["id"]: q for q in evaluer.lire_jsonl(a.questions)}
    rangs = defaultdict(list)          # config -> rang du premier passage pertinent (None si absent)
    for r in evaluer.lire_jsonl(a.resultats):
        q = qs.get(r["qid"])
        if not q or not q.get("preuves"):
            continue
        rg = [i for i, p in enumerate(r["passages"], 1) if any(evaluer.est_pertinent(p, pr) for pr in q["preuves"])]
        rangs[r["config"]].append(rg[0] if rg else None)

    lignes, table = [], []
    for conf in sorted(rangs):
        v = rangs[conf]
        rappels = [sum(1 for p in v if p and p <= k) / len(v) for k in KS]
        for k, rap in zip(KS, rappels):
            lignes.append({"config": conf, "k": k, "rappel": rap, "n": len(v)})
        table.append([conf, len(v)] + rappels)
    with open(a.sortie, "w", encoding="utf-8") as f:
        for l in lignes:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
    print("## Rappel@k selon k\n")
    print(evaluer.tableau(["config", "n"] + [f"k={k}" for k in KS], table))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for conf in sorted(rangs):
        ys = [l["rappel"] for l in lignes if l["config"] == conf]
        style = "-" if conf.startswith("symbole") else "--"
        ax.plot(KS, ys, style, marker="o", label=conf)
    ax.set_xticks(KS)
    ax.set_xlabel("k (nombre de passages renvoyés)")
    ax.set_ylabel("rappel@k")
    ax.set_ylim(0, 1.02)
    ax.set_title(f"Rappel@k selon k ({len(next(iter(rangs.values()), []))} questions avec preuve)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    os.makedirs(os.path.dirname(a.figure), exist_ok=True)
    fig.savefig(a.figure, dpi=150)
    print(f"\n-> {a.sortie}\n-> {a.figure}")


if __name__ == "__main__":
    main()
