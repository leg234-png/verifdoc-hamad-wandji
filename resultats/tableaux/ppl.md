## Perplexité par modèle et catégorie de texte (log naturel)

| modèle | catégorie | tokens | NLL moy. (nats/token) | perplexité |
|---|---|---|---|---|
| SmolLM2-135M | code_source | 15247 | 1.521 | 4.576 |
| SmolLM2-135M | docstrings | 13375 | 2.256 | 9.540 |
| SmolLM2-135M | exemples_doc | 3785 | 1.364 | 3.911 |
| SmolLM2-135M | francais | 7831 | 3.080 | 21.749 |

## Le modèle préfère-t-il le vrai nom d'API au nom inventé ?

| modèle | paires | taux vrai > inventé |
|---|---|---|
| Qwen3-1.7B | 20 | 0.550 |
| SmolLM2-135M | 20 | 0.500 |
