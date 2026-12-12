## Recherche (questions avec preuve)

| config | n | rappel@1 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| fenetre_bm25 | 32 | 0.094 | 0.406 | 0.625 | 0.236 |
| fenetre_dense | 32 | 0.219 | 0.375 | 0.594 | 0.295 |
| fenetre_hybride | 32 | 0.219 | 0.500 | 0.625 | 0.323 |
| symbole_bm25 | 32 | 0.438 | 0.688 | 0.750 | 0.558 |
| symbole_dense | 32 | 0.250 | 0.688 | 0.750 | 0.439 |
| symbole_hybride | 32 | 0.531 | 0.750 | 0.812 | 0.624 |

## Rappel@5 par type de question

| config | comparaison | defaut | exception | parametre | reformulation |
|---|---|---|---|---|---|
| fenetre_bm25 | 0.571 | 0.500 | 0.333 | 0.500 | 0.143 |
| fenetre_dense | 0.571 | 0.667 | 0.167 | 0.333 | 0.143 |
| fenetre_hybride | 0.714 | 0.667 | 0.500 | 0.500 | 0.143 |
| symbole_bm25 | 0.857 | 0.833 | 0.667 | 1.000 | 0.143 |
| symbole_dense | 0.714 | 0.833 | 0.500 | 1.000 | 0.429 |
| symbole_hybride | 1.000 | 0.833 | 0.667 | 1.000 | 0.286 |
