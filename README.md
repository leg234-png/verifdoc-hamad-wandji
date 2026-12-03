# VérifDoc : assistant de documentation pour `uncertainties`

> Binôme : Prénom NOM, Prénom NOM · Groupe n° 2 · Cours « Grands modèles de langage », 2026

Un assistant de documentation de la bibliothèque Python [`uncertainties`](https://pypi.org/project/uncertainties/)
(version 3.2.3, calculs avec propagation des incertitudes) qui **prouve** ce qu'il affirme : il cite la
documentation, n'invente pas de fonctions, et vérifie son code en l'exécutant dans un bac à sable.

Résultat principal : *à compléter (un chiffre).*

## Matériel utilisé
*À compléter* : processeur, RAM, système, GPU ou non. Tous les chiffres du rapport ont été obtenus sur cette machine.

## Installation
```bash
python -m venv .venv && source .venv/bin/activate    # Windows : .venv\Scripts\activate
pip install -r requirements.txt
ollama pull qwen3:1.7b                               # modèles utilisés : voir verifdoc.json
python outils/extraire_doc.py uncertainties data/corpus/uncertainties.jsonl
```

## Reproduction
| Commande | Durée sur notre machine | Ce qu'elle produit |
|---|---|---|
| `python scripts/reproduire.py --rapide` | < 5 min | tableaux et figures du rapport à partir de `resultats/` |
| `python scripts/reproduire.py --complet` | ~ x h | relance toutes les expériences et réécrit `resultats/` |
| `python evaluer.py ...` | secondes | chaque tableau du rapport (voir section 4 du rapport) |
| `python verifier_depot.py .` | secondes | vérification du dépôt avant chaque jalon |

## Organisation du dépôt
```
├── README.md  LICENSE  requirements.txt  .gitignore  verifdoc.json
├── evaluer.py  verifier_depot.py  outils/extraire_doc.py   # copiés du kit, non modifiés
├── data/
│   ├── corpus/uncertainties.jsonl   # documentation extraite (docstrings + signatures)
│   └── SOURCES.md                   # origine et licence de chaque source
├── plan/                            # livrable 1 (plan du projet)
├── journal-decisions.md             # une entrée datée par décision ou expérience
├── declaration-ia.md                # usage de l'IA
└── contribution.md                  # fiche de contribution de chaque membre
```
À venir : `data/questions.jsonl`, `data/taches.jsonl`, `data/attaques.jsonl`, `data/lora/`, `src/verifdoc/`,
`scripts/reproduire.py`, `resultats/`, `rapport/`.

## Utilisation
*À compléter* : exemple de question, de tâche, et sortie obtenue.

## Limites connues
*À compléter* : ce que le système ne fait pas bien, avec renvoi au rapport.

## Licences
Code : MIT (fichier LICENSE). Documentation indexée : licence BSD de `uncertainties` (voir data/SOURCES.md).
Modèles : voir verifdoc.json.
