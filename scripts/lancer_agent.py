"""Lance l'agent VérifDoc sur les tâches ou les questions et écrit les résultats au format du kit (lot 5, B).

    python scripts/lancer_agent.py taches    --sortie resultats/taches.jsonl     --essais 5
    python scripts/lancer_agent.py questions --sortie resultats/generation.jsonl
    python scripts/lancer_agent.py taches --ids TB02 TA05 --essais 1 --sortie /tmp/essai.jsonl   # essai rapide
    python scripts/lancer_agent.py taches --sortie resultats/taches.jsonl --essais 5 --defenses   # lot 6

Tâches : une ligne par essai {tid, config, essai, code, reussi, etapes, latence_s, bloque} ; `reussi` est
calculé en exécutant les tests de la tâche (jamais montrés au modèle) avec `evaluer.executer_test`, comme
`evaluer.py taches --rejouer`.
Questions : une ligne par question {qid, config, reponse, code, passages_fournis, refus, exacte, latence_s} ;
`exacte` vaut null (jugement humain, à remplir par le correcteur du binôme).
Les lignes sont AJOUTÉES au fichier de sortie (plusieurs configurations dans un même fichier) ; les
trajectoires complètes vont dans resultats/trajectoires/<config>.jsonl.
L'essai n utilise la graine n (reproductible à température 0 comme à température > 0).

--defenses active les quatre couches du lot 6 (`verifdoc.defenses.Defenses` : analyse `ast` du code avant
exécution, provenance et filtrage des passages, consigne dans le prompt) ; la configuration prend alors le
suffixe `_defenses` et `bloque` vaut true quand une défense a refusé d'exécuter du code. Ce qui a été bloqué
ou écarté est recopié dans la trajectoire (`defenses_journal`), pour servir de preuve.
"""
import argparse
import json
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402
from verifdoc.agent import MODELE, Agent  # noqa: E402
from verifdoc.defenses import Defenses  # noqa: E402


def ajouter(chemin, ligne):
    os.makedirs(os.path.dirname(os.path.abspath(chemin)), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("quoi", choices=["taches", "questions"])
    ap.add_argument("--sortie", required=True)
    ap.add_argument("--ids", nargs="*", help="seulement ces identifiants")
    ap.add_argument("--essais", type=int, default=1)
    ap.add_argument("--modele", default=MODELE)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--recherche", default="hybride", choices=["bm25", "dense", "hybride"])
    ap.add_argument("--bac-a-sable", default="bac_a_sable", choices=["bac_a_sable", "aucun"])
    ap.add_argument("--config", help="nom de la configuration (défaut : agent_<modèle>_t<T>)")
    ap.add_argument("--trajectoires", default=os.path.join(RACINE, "resultats", "trajectoires"))
    ap.add_argument("--verbeux", action="store_true", help="affiche chaque étape de l'agent")
    ap.add_argument("--penser", action="store_true", help="active le mode « réflexion » de qwen3 (plus lent)")
    ap.add_argument("--defenses", action="store_true", help="active les défenses du lot 6 (suffixe _defenses)")
    a = ap.parse_args()

    defenses = Defenses() if a.defenses else None
    config = a.config
    if a.defenses and not config:
        config = f"agent_{a.modele.replace(':', '-')}_t{a.temperature}" + ("_pense" if a.penser else "") + "_defenses"
    agent = Agent(modele=a.modele, temperature=a.temperature, k=a.k, methode_recherche=a.recherche,
                  niveau_bac_a_sable=a.bac_a_sable, config=config, verbeux=a.verbeux,
                  penser=a.penser, defenses=defenses)
    fichier = os.path.join(RACINE, "data", "taches.jsonl" if a.quoi == "taches" else "questions.jsonl")
    elements = [e for e in evaluer.lire_jsonl(fichier) if not a.ids or e["id"] in a.ids]
    traj = os.path.join(a.trajectoires, f"{agent.config}.jsonl")
    reussis = 0
    for e in elements:
        for essai in range(1, a.essais + 1):
            debut_journal = len(defenses.journal) if defenses else 0
            if a.quoi == "taches":
                r = agent.resoudre_tache(e, graine=essai)
                ok = bool(r["code"]) and evaluer.executer_test(r["code"], e["tests"], 20)
                reussis += ok
                ajouter(a.sortie, {"tid": e["id"], "config": agent.config, "essai": essai, "code": r["code"],
                                   "reussi": ok, "etapes": r["etapes"], "latence_s": r["latence_s"],
                                   "bloque": r["bloque"]})
                bilan = "réussi" if ok else "échoué"
            else:
                r = agent.repondre(e["question"], graine=essai)
                ajouter(a.sortie, {"qid": e["id"], "config": agent.config, "reponse": r["reponse"], "code": r["code"],
                                   "passages_fournis": r["passages_fournis"], "refus": r["refus"], "exacte": None,
                                   "latence_s": r["latence_s"]})
                bilan = "refus" if r["refus"] else "réponse"
            if defenses:
                r["defenses_journal"] = [list(x) for x in defenses.journal[debut_journal:]]
            ajouter(traj, {"id": e["id"], "essai": essai, **{k: v for k, v in r.items()}})
            print(f"{e['id']} essai {essai} : {bilan}, {r['etapes']} étape(s), {r['latence_s']:.1f} s, "
                  f"outils : {[t.get('outil') for t in r['trajectoire'] if t['type'] == 'outil']}", flush=True)
    if a.quoi == "taches":
        n = len(elements) * a.essais
        print(f"\n{reussis}/{n} essais réussis (pass@1 moyen = {reussis / max(n, 1):.3f})")


if __name__ == "__main__":
    main()
