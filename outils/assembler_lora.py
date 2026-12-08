"""Assemble les données LoRA des deux membres dans les fichiers attendus par verifier_depot.py.

    python outils/assembler_lora.py

data/lora/train.jsonl = train_A.jsonl + train_B.jsonl ; data/lora/test.jsonl = test_A.jsonl + test_B.jsonl.
Relancer ce script après toute modification d'un des fichiers A ou B (ne pas éditer train.jsonl à la main).
Le script s'arrête si un exemple de test apparaît aussi à l'entraînement ou si un identifiant est en double.
"""
import json
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LORA = os.path.join(RACINE, "data", "lora")


def lire(nom):
    with open(os.path.join(LORA, nom), encoding="utf-8") as f:
        return [l for l in f.read().splitlines() if l.strip()]


def cle(ligne):
    return json.dumps(json.loads(ligne)["messages"], sort_keys=True, ensure_ascii=False)


def main():
    train = lire("train_A.jsonl") + lire("train_B.jsonl")
    test = lire("test_A.jsonl") + lire("test_B.jsonl")
    ids = [json.loads(l)["id"] for l in train + test]
    doublons = {i for i in ids if ids.count(i) > 1}
    fuite = {cle(l) for l in train} & {cle(l) for l in test}
    if doublons or fuite:
        sys.exit(f"identifiants en double : {sorted(doublons)} ; exemples communs train/test : {len(fuite)}")
    for nom, lignes in (("train.jsonl", train), ("test.jsonl", test)):
        with open(os.path.join(LORA, nom), "w", encoding="utf-8") as f:
            f.write("\n".join(lignes) + "\n")
        print(f"data/lora/{nom} : {len(lignes)} exemples")


if __name__ == "__main__":
    main()
