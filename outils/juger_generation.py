"""Saisie du jugement humain `exacte` dans resultats/generation.jsonl (lot 4).

Le kit demande l'exactitude jugée À LA MAIN sur au moins 20 réponses par configuration. Ce script ne juge
rien : il affiche la question, la réponse attendue, les sources fournies et la réponse du modèle, puis
enregistre ce que tape la personne qui juge (o = exacte, n = fausse, s = passer, q = quitter et
enregistrer). Le fichier est réécrit à chaque jugement (pas de perte si on quitte).

    python outils/juger_generation.py --juge A                     # toutes les configurations, 20 chacune
    python outils/juger_generation.py --juge A --config llm_seul_qwen3-1.7b_t0 --n 40

Les questions sont tirées dans un ordre fixe (graine 2026) et LES MÊMES pour toutes les configurations,
pour que les exactitudes soient comparables. Le champ `juge_par` garde qui a jugé.
"""
import argparse
import json
import os
import random
import sys
import textwrap

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402


def ecrire(chemin, lignes):
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for l in lignes:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
    os.replace(tmp, chemin)


def bloc(titre, texte, largeur=100):
    print(f"--- {titre}")
    for para in str(texte).splitlines() or [""]:
        print(textwrap.fill(para, largeur) if para.strip() else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fichier", default=os.path.join(RACINE, "resultats", "generation.jsonl"))
    ap.add_argument("--juge", required=True, help="A ou B")
    ap.add_argument("--config", help="une seule configuration (défaut : toutes)")
    ap.add_argument("--n", type=int, default=20, help="réponses à juger par configuration")
    ap.add_argument("--sources", action="store_true", help="affiche aussi le texte des passages fournis")
    a = ap.parse_args()

    qs = {q["id"]: q for q in evaluer.lire_jsonl(os.path.join(RACINE, "data", "questions.jsonl"))}
    lignes = evaluer.lire_jsonl(a.fichier)
    ordre = sorted(qs)
    random.Random(2026).shuffle(ordre)
    rang = {qid: i for i, qid in enumerate(ordre)}
    configs = sorted({l["config"] for l in lignes if not a.config or l["config"] == a.config})
    for conf in configs:
        a_juger = sorted((i for i, l in enumerate(lignes) if l["config"] == conf), key=lambda i: rang.get(lignes[i]["qid"], 999))
        deja = sum(lignes[i].get("exacte") is not None for i in a_juger)
        for i in a_juger:
            if deja >= a.n:
                break
            l = lignes[i]
            if l.get("exacte") is not None:
                continue
            q = qs.get(l["qid"], {})
            print("\n" + "=" * 100 + f"\n{conf} · {l['qid']} ({q.get('type')}) · déjà jugées : {deja}/{a.n}")
            bloc("question", q.get("question", "?"))
            bloc("réponse attendue", q.get("reponse_attendue", "?"))
            if a.sources:
                for p in l.get("passages_fournis", []):
                    bloc(f"source {p['id']}", p.get("texte", "")[:800])
            else:
                print("--- sources fournies :", ", ".join(p["id"] for p in l.get("passages_fournis", [])) or "aucune")
            bloc("réponse du modèle", l.get("reponse", ""))
            while True:
                c = input("Exacte ? [o/n/s/q] ").strip().lower()
                if c in ("o", "n", "s", "q"):
                    break
            if c == "q":
                ecrire(a.fichier, lignes)
                print("Enregistré.")
                return
            if c == "s":
                continue
            l["exacte"] = c == "o"
            l["juge_par"] = a.juge
            deja += 1
            ecrire(a.fichier, lignes)
        print(f"\n{conf} : {deja} réponse(s) jugée(s).")
    print("Terminé.")


if __name__ == "__main__":
    main()
