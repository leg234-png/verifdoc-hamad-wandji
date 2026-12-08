"""« RAG en un coup » sur les 15 tâches de code (lot 5, membre A).

    python scripts/lancer_rag_un_coup.py --sortie resultats/taches.jsonl                 # T = 0,4, 5 essais
    python scripts/lancer_rag_un_coup.py --ids TA05 --essais 1 --sortie /tmp/essai.jsonl  # essai rapide

Configuration intermédiaire entre le « LLM seul » (lot 3, `scripts/lancer_decodage.py`) et l'agent
(`scripts/lancer_agent.py`) : on cherche k = 3 passages dans le corpus (découpage par symbole, recherche
hybride RRF, la configuration retenue au lot 4), on les met dans le prompt, et le modèle écrit le code en
UN SEUL appel. Ni outil, ni exécution, ni nouvelle tentative : le prompt et l'extraction du code sont ceux
de `verifdoc.decodage` (seule différence avec le LLM seul : les passages).

Une ligne par essai au format du kit {tid, config, essai, code, reussi, etapes, latence_s, bloque} ;
config = rag1_<modèle>_t<T>, étapes = 1, bloque = false. `reussi` est calculé avec les tests cachés
(`evaluer.executer_test`, délai 20 s), comme `evaluer.py taches --rejouer`. L'essai n utilise la graine n.
La latence compte la recherche ET la génération. Une (tid, config, essai) déjà présente n'est pas relancée.
Sorties brutes et passages : resultats/trajectoires/<config>.jsonl.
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
from verifdoc.agent import MODELE  # noqa: E402
from verifdoc.decodage import generer_code  # noqa: E402
from verifdoc.rag import Index  # noqa: E402


def ajouter(chemin, ligne):
    os.makedirs(os.path.dirname(os.path.abspath(chemin)), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sortie", required=True)
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--essais", type=int, default=5)
    ap.add_argument("--temperature", type=float, default=0.4)
    ap.add_argument("--modele", default=MODELE)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--recherche", default="hybride", choices=["bm25", "dense", "hybride"])
    a = ap.parse_args()

    config = f"rag1_{a.modele.replace(':', '-')}_t{a.temperature:g}"
    taches = [t for t in evaluer.lire_jsonl(os.path.join(RACINE, "data", "taches.jsonl")) if not a.ids or t["id"] in a.ids]
    deja = set()
    if os.path.exists(a.sortie):
        deja = {(r["tid"], r["config"], r["essai"]) for r in evaluer.lire_jsonl(a.sortie)}
    index = Index.depuis_corpus("symbole")
    traj = os.path.join(RACINE, "resultats", "trajectoires", f"{config}.jsonl")
    reussis = n = 0
    for t in taches:
        for essai in range(1, a.essais + 1):
            if (t["id"], config, essai) in deja:
                continue
            t0 = time.perf_counter()
            passages = index.rechercher(t["enonce"], k=a.k, methode=a.recherche)
            r = generer_code(t["enonce"], modele=a.modele, temperature=a.temperature, graine=essai, passages=passages)
            latence = round(time.perf_counter() - t0, 3)
            ok = bool(r["code"]) and evaluer.executer_test(r["code"], t["tests"], 20)
            reussis += ok
            n += 1
            ajouter(a.sortie, {"tid": t["id"], "config": config, "essai": essai, "code": r["code"], "reussi": ok,
                               "etapes": 1, "latence_s": latence, "bloque": False})
            ajouter(traj, {"id": t["id"], "essai": essai, "passages": [p["id"] for p in passages],
                           "brut": r["brut"], "tokens_prompt": r["tokens_prompt"], "tokens_sortie": r["tokens_sortie"],
                           "debit_tok_s": r["debit_tok_s"], "latence_s": latence})
            print(f"{t['id']} essai {essai} : {'réussi' if ok else 'échoué'}, {latence:.1f} s, "
                  f"passages {[p['symbole'] for p in passages]}", flush=True)
    print(f"\n{reussis}/{n} essais réussis (pass@1 moyen = {reussis / max(n, 1):.3f})")


if __name__ == "__main__":
    main()
