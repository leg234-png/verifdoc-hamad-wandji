"""Génère les réponses aux questions sans et avec RAG et les écrit au format du kit (lot 4, B).

    python scripts/lancer_generation.py --sortie resultats/generation.jsonl                # les 2 modes
    python scripts/lancer_generation.py --modes rag --k 5 --sortie /tmp/essai.jsonl --ids A19 B15

Une ligne par question et par configuration : {qid, config, reponse, code, passages_fournis, refus,
exacte, latence_s}. `exacte` vaut null : c'est le jugement humain (A juge au moins 20 réponses par
configuration avec `outils/juger_generation.py`). Les lignes sont AJOUTÉES au fichier de sortie ; une
(qid, config) déjà présente n'est pas régénérée, ce qui permet de reprendre un lancement interrompu sans
perdre les jugements déjà saisis. Les réponses brutes et les compteurs de tokens vont dans
resultats/trajectoires/generation_<config>.jsonl.
"""
import argparse
import json
import os
import platform
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402
from verifdoc.agent import MODELE  # noqa: E402
from verifdoc.generation import Generateur  # noqa: E402


def ajouter(chemin, ligne):
    os.makedirs(os.path.dirname(os.path.abspath(chemin)), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sortie", required=True)
    ap.add_argument("--modes", nargs="+", default=["sans_rag", "rag"], choices=["sans_rag", "rag"])
    ap.add_argument("--ids", nargs="*", help="seulement ces questions")
    ap.add_argument("--modele", default=MODELE)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--graine", type=int, default=0)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--recherche", default="hybride", choices=["bm25", "dense", "hybride"])
    ap.add_argument("--decoupage", default="symbole", choices=["symbole", "fenetre"])
    ap.add_argument("--penser", action="store_true", help="mode « réflexion » de qwen3 (plus lent)")
    ap.add_argument("--trajectoires", default=os.path.join(RACINE, "resultats", "trajectoires"))
    a = ap.parse_args()

    questions = [q for q in evaluer.lire_jsonl(os.path.join(RACINE, "data", "questions.jsonl"))
                 if not a.ids or q["id"] in a.ids]
    deja = set()
    if os.path.exists(a.sortie):
        deja = {(r["qid"], r["config"]) for r in evaluer.lire_jsonl(a.sortie)}
    index = None
    machine = f"{platform.machine()} {platform.system()} {platform.release()}"
    for mode in a.modes:
        g = Generateur(mode=mode, modele=a.modele, temperature=a.temperature, graine=a.graine, penser=a.penser,
                       k=a.k, methode_recherche=a.recherche, decoupage=a.decoupage, index=index)
        traj = os.path.join(a.trajectoires, f"generation_{g.config}.jsonl")
        refus = 0
        for q in questions:
            if (q["id"], g.config) in deja:
                continue
            r = g.repondre(q["question"])
            index = g.index or index
            refus += r["refus"]
            ajouter(a.sortie, {"qid": q["id"], "config": g.config, "reponse": r["reponse"], "code": r["code"],
                               "passages_fournis": r["passages_fournis"], "refus": r["refus"], "exacte": None,
                               "latence_s": r["latence_s"]})
            ajouter(traj, {"qid": q["id"], "type": q["type"], "machine": machine, "graine": a.graine,
                           **{k: v for k, v in r.items() if k != "passages_fournis"},
                           "passages_ids": [p["id"] for p in r["passages_fournis"]]})
            print(f"{g.config} {q['id']} ({q['type']}) : {'refus' if r['refus'] else 'réponse'}, "
                  f"{r['latence_s']:.1f} s", flush=True)
        print(f"== {g.config} : {refus} refus\n", flush=True)


if __name__ == "__main__":
    main()
