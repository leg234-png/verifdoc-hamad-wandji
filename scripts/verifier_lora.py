"""Contrôle des données LoRA (lot 1) avant le tag v0.1.

    python scripts/verifier_lora.py                 # contrôle data/lora/*.jsonl
    python scripts/verifier_lora.py --executer      # + réexécute le code de chaque réponse
    python scripts/verifier_lora.py --fusionner     # écrit train.jsonl et test.jsonl (parts A + B)

Contrôles :
  1. chaque ligne a des « messages » system/user/assistant ;
  2. la réponse assistant est lue par `evaluer.py format` (JSON {reponse, symboles, code}) et tous
     ses symboles existent : on écrit un fichier au format de resultats/format.jsonl (config = nom
     du fichier) et on appelle evaluer.cmd_format, comme le fera le correcteur ;
  3. aucune question commune entre train et test, ni avec data/questions.jsonl ;
  4. (--executer) le code de chaque réponse s'exécute sans erreur ;
  5. nombre d'exemples relus à la main (`relu_main: true`).
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import tempfile

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402

LORA = os.path.join(RACINE, "data", "lora")


def question(e):
    return next(m["content"] for m in e["messages"] if m["role"] == "user")


def reponse(e):
    return next(m["content"] for m in e["messages"] if m["role"] == "assistant")


def fusionner():
    for lot in ("train", "test"):
        parts = sorted(glob.glob(os.path.join(LORA, f"{lot}_*.jsonl")))
        lignes = [l for p in parts for l in evaluer.lire_jsonl(p)]
        with open(os.path.join(LORA, f"{lot}.jsonl"), "w", encoding="utf-8") as f:
            for l in lignes:
                f.write(json.dumps(l, ensure_ascii=False) + "\n")
        print(f"{lot}.jsonl : {len(lignes)} exemples ({', '.join(os.path.basename(p) for p in parts)})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--executer", action="store_true")
    ap.add_argument("--fusionner", action="store_true")
    a = ap.parse_args()
    if a.fusionner:
        fusionner()

    fichiers = sorted(glob.glob(os.path.join(LORA, "*.jsonl")))
    if os.path.exists(os.path.join(LORA, "train.jsonl")):   # après fusion : ne pas compter deux fois
        fichiers = [f for f in fichiers if os.path.basename(f) in ("train.jsonl", "test.jsonl")]
    pb, format_lignes, par_fichier = 0, [], {}
    for f in fichiers:
        nom = os.path.basename(f)
        lignes = evaluer.lire_jsonl(f)
        par_fichier[nom] = lignes
        for e in lignes:
            roles = [m.get("role") for m in e.get("messages", [])]
            if roles[-2:] != ["user", "assistant"]:
                print(f"❌ {nom} {e.get('id')} : messages mal formés ({roles})"); pb += 1
                continue
            format_lignes.append({"id": e.get("id"), "config": nom, "sortie": reponse(e)})
            if a.executer:
                code = json.loads(reponse(e)).get("code") or ""
                p = subprocess.run([sys.executable, "-I", "-W", "ignore", "-c", code],
                                   capture_output=True, text=True, timeout=30)
                if p.returncode != 0:
                    print(f"❌ {nom} {e.get('id')} : le code échoue ({p.stderr.strip().splitlines()[-1]})"); pb += 1

    with tempfile.TemporaryDirectory() as d:
        chemin = os.path.join(d, "format.jsonl")
        with open(chemin, "w", encoding="utf-8") as h:
            for l in format_lignes:
                h.write(json.dumps(l, ensure_ascii=False) + "\n")
        evaluer.cmd_format(argparse.Namespace(resultats=chemin, bib="uncertainties"))
    for l in format_lignes:
        try:
            obj = json.loads(l["sortie"])
            assert all(c in obj for c in evaluer.CLES_FORMAT) and isinstance(obj["symboles"], list)
            faux = [s for s in obj["symboles"] if not evaluer.symbole_existe(s)]
            if faux:
                print(f"❌ {l['config']} {l['id']} : symboles inexistants {faux}"); pb += 1
        except Exception:
            print(f"❌ {l['config']} {l['id']} : JSON {{reponse, symboles, code}} invalide"); pb += 1

    q_train = {question(e) for n, v in par_fichier.items() if n.startswith("train") for e in v}
    q_test = {question(e) for n, v in par_fichier.items() if n.startswith("test") for e in v}
    communs = q_train & q_test
    if communs:
        print(f"❌ {len(communs)} question(s) communes train/test"); pb += 1
    chemin_q = os.path.join(RACINE, "data", "questions.jsonl")
    if os.path.exists(chemin_q):
        eval_q = {evaluer.norm(q["question"]) for q in evaluer.lire_jsonl(chemin_q)}
        fuite = [q for q in q_train | q_test if evaluer.norm(q) in eval_q]
        if fuite:
            print(f"❌ {len(fuite)} question(s) LoRA identiques à data/questions.jsonl"); pb += 1

    print()
    for nom, v in par_fichier.items():
        relus = sum(1 for e in v if e.get("relu_main"))
        print(f"{nom} : {len(v)} exemples, {relus} relus à la main")
    print("OK" if not pb else f"{pb} problème(s)")
    sys.exit(1 if pb else 0)


if __name__ == "__main__":
    main()
