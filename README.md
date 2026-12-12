# VérifDoc : assistant de documentation pour `uncertainties`

> Binôme : Sana HAMAD, Emmanuel WANDJI · Groupe n° 2 · Cours « Grands modèles de langage », 2026
> Dépôt : https://github.com/leg234-png/verifdoc-hamad-wandji

Un assistant de documentation de la bibliothèque Python [`uncertainties`](https://pypi.org/project/uncertainties/)
(version 3.2.3, calculs avec propagation des incertitudes) qui **prouve** ce qu'il affirme : il cite la
documentation, n'invente pas de fonctions, et vérifie son code en l'exécutant dans un bac à sable.

Résultat principal (qwen3:1.7b, détail dans `rapport/rapport.pdf`) : avec le RAG, la part de symboles cités qui
existent passe de 46 % à 77 %, et 93 % des citations sont valides. Sur le code, le RAG en un coup résout 17 % des essais
(pass@1, 15 tâches × 5) contre 0 % pour le modèle seul et 4 % pour l'agent. Les défenses font passer le taux de succès
des attaques de 58 % à 17 %. L'objectif du plan (moins de 5 % de symboles inventés avec RAG) n'est pas atteint : il en
reste 23 %.

## Matériel utilisé
- Sana HAMAD : Intel Core i7-13620H (10 cœurs, 16 threads), 32 Go RAM, Windows 11 Pro, GPU NVIDIA GeForce RTX 3050 Laptop 6 Go
- Emmanuel WANDJI : Apple MacBook M1 Pro (10 cœurs CPU), 32 Go de mémoire unifiée, macOS

Les mesures d'inférence (débit, latence) sont faites sur une seule de ces machines, indiquée dans chaque fichier
de `resultats/`. L'entraînement LoRA peut se faire sur GPU gratuit (Colab/Kaggle) ; c'est alors précisé.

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
| `python scripts/reproduire.py --rapide` | 3 s (45 s avec `--rejouer`) | tableaux du rapport dans `resultats/tableaux/` (tous réunis dans `tout.md`) et figures dans `resultats/figures/`, à partir de `resultats/` |
| `python scripts/reproduire.py --complet` | 4 à 5 h (dont LoRA 2 h 20, décodage avec réflexion 1 h 45) | relance toutes les expériences ; les anciens résultats vont dans `resultats/archives/` |
| `python scripts/reproduire.py --lister` | immédiat | étapes prêtes, fichiers absents, expériences encore sans script |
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
### Interface web locale (lot 5)
```bash
ollama serve                                   # qwen3:1.7b doit être téléchargé
cd src && python -m verifdoc.app               # puis ouvrir http://127.0.0.1:7860
python -m verifdoc.app --defenses              # avec les défenses du lot 6
python -m verifdoc.app --verifier              # sans navigateur : les 3 questions de démo et un bilan
```
Pour chaque question, la page montre la réponse (avec un badge quand l'agent refuse un nom inexistant), les
passages fournis par la recherche (en gras ceux qui sont cités), le code final, sa dernière exécution dans le
bac à sable et la trajectoire de l'agent (un appel d'outil par ligne). Le serveur n'écoute que sur
`127.0.0.1`, car l'agent exécute du code.

![Interface web de VérifDoc : refus de ufloat_from_str, sources citées, trajectoire](resultats/figures/interface_web.png)

Sur les 3 questions de démo (12 décembre, `--verifier`) : la question `inexistant` (`ufloat_from_str`) est
bien refusée, avec l'alternative `ufloat_fromstr` ; la question sur les valeurs corrélées cite
`uncertainties.correlated_values` ; la tâche « aire d'un disque » produit un code **faux** (pas de π, et un
`ufloat` refabriqué au lieu de propager celui reçu). C'est la limite mesurée au lot 5 : l'agent vérifie que son
code s'exécute, pas qu'il est juste (`journal-decisions.md`, entrée du 8/12 décembre).

### Exemples attendus

Question (type `inexistant`) :
```
> Comment obtenir l'erreur relative d'une mesure avec UFloat.relative_error ?
```
Réponse attendue : *« `UFloat.relative_error` n'existe pas dans uncertainties 3.2.3. On peut calculer
`x.std_dev / abs(x.nominal_value)` [uncertainties.UFloat.std_dev#0] [uncertainties.UFloat.nominal_value#0]. »*

Tâche de code :
```
> Écrire puissance(u, i) qui renvoie P = U·I avec son incertitude, pour U = 12,0 ± 0,1 V et I = 2,00 ± 0,05 A.
```
Code attendu, vérifié dans le bac à sable :
```python
from uncertainties import ufloat
def puissance(u, i):
    return u * i
p = puissance(ufloat(12.0, 0.1), ufloat(2.00, 0.05))   # 24.0+/-0.6
```

## Limites connues
Prévues à ce stade (à confirmer par les mesures, voir le rapport) :
- le corpus fourni est incomplet (par exemple `umath.sin` est absent) : il faut le compléter avant le RAG ;
- un petit modèle (qwen3:1.7b) peut mal appeler les outils ou inventer des noms proches (`ufloat_from_str`) ;
- le bac à sable ne peut pas limiter la mémoire de la même façon sous Windows (pas de module `resource`) ;
- les incertitudes sont propagées au premier ordre : l'assistant ne doit pas présenter ces résultats comme
  exacts pour des fonctions très non linéaires.

## Licences
Code : MIT (fichier LICENSE). Documentation indexée : licence BSD de `uncertainties` (voir data/SOURCES.md).
Modèles : voir verifdoc.json.
