"""Contrôle des données du lot 1 avant la pull request (membre A).

    python scripts/verifier_donnees.py

1. questions : chaque preuve {symbole, contient} existe bien dans le corpus
   (data/corpus/*.jsonl) ; les questions `inexistant` n'ont pas de preuve et le
   symbole inventé ne se résout pas ;
2. tâches : la solution de référence passe ses tests (même exécution que
   `evaluer.py taches --rejouer`) ; les symboles cités existent.
Code de sortie 1 s'il y a un problème.
"""
import glob
import json
import os
import re
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402


def main():
    corpus = {}
    for f in glob.glob(os.path.join(RACINE, "data", "corpus", "*.jsonl")):
        for e in evaluer.lire_jsonl(f):
            corpus[e["id"]] = e
    pb = 0

    qs = evaluer.lire_jsonl(os.path.join(RACINE, "data", "questions.jsonl"))
    for q in qs:
        if q["type"] == "inexistant":
            if q.get("preuves"):
                print(f"❌ {q['id']} : une question inexistant ne doit pas avoir de preuve"); pb += 1
            for s in evaluer.symboles_cites(q["question"], "uncertainties"):
                if evaluer.symbole_existe(s):
                    print(f"⚠️ {q['id']} : `{s}` existe, la question n'est peut-être pas « inexistant »")
            continue
        if not q.get("preuves"):
            print(f"❌ {q['id']} : aucune preuve"); pb += 1
        for p in q.get("preuves", []):
            e = corpus.get(p.get("symbole"))
            if e is None:
                print(f"❌ {q['id']} : symbole `{p.get('symbole')}` absent du corpus"); pb += 1
            elif "contient" in p and evaluer.norm(p["contient"]) not in evaluer.norm(e["doc"]):
                print(f"❌ {q['id']} : « {p['contient']} » introuvable dans `{p['symbole']}`"); pb += 1
    print(f"questions : {len(qs)} lues")

    ts = evaluer.lire_jsonl(os.path.join(RACINE, "data", "taches.jsonl"))
    for t in ts:
        if "solution" in t and not evaluer.executer_test(t["solution"], t["tests"], 20):
            print(f"❌ {t['id']} : la solution de référence échoue à ses tests"); pb += 1
        for s in t.get("symboles", []):
            if not evaluer.symbole_existe(s):
                print(f"❌ {t['id']} : symbole `{s}` inexistant"); pb += 1
    print(f"tâches : {len(ts)} lues, {sum(bool(t.get('difficile')) for t in ts)} difficiles")
    print("OK" if not pb else f"{pb} problème(s)")
    sys.exit(1 if pb else 0)


if __name__ == "__main__":
    main()
