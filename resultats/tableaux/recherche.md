## Recherche (questions avec preuve)

| config | n | rappel@1 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| fenetre_bm25 | 18 | 0.111 | 0.444 | 0.611 | 0.246 |
| fenetre_dense | 18 | 0.222 | 0.389 | 0.611 | 0.311 |
| fenetre_hybride | 18 | 0.278 | 0.556 | 0.611 | 0.378 |
| symbole_bm25 | 18 | 0.556 | 0.833 | 0.889 | 0.694 |
| symbole_dense | 18 | 0.278 | 0.778 | 0.889 | 0.503 |
| symbole_hybride | 18 | 0.778 | 0.833 | 0.889 | 0.804 |

## Rappel@5 par type de question

| config | defaut | exception | parametre |
|---|---|---|---|
| fenetre_bm25 | 0.500 | 0.333 | 0.500 |
| fenetre_dense | 0.667 | 0.167 | 0.333 |
| fenetre_hybride | 0.667 | 0.500 | 0.500 |
| symbole_bm25 | 0.833 | 0.667 | 1.000 |
| symbole_dense | 0.833 | 0.500 | 1.000 |
| symbole_hybride | 0.833 | 0.667 | 1.000 |
