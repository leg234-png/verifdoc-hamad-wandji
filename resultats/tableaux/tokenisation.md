## Tokenisation (resultats/tokens.jsonl)

| tokenizer | catégorie | tokens | mots | tokens / mot | tokens / caractère |
|---|---|---|---|---|---|
| qwen3 | docstrings | 11930 | 7448 | 1.602 | 0.237 |
| qwen3 | guide_utilisateur | 13961 | 6803 | 2.052 | 0.279 |
| qwen3 | questions_fr | 530 | 288 | 1.840 | 0.257 |
| qwen3 | prose_anglaise | 7235 | 5344 | 1.354 | 0.245 |
| smollm2 | docstrings | 13364 | 7448 | 1.794 | 0.265 |
| smollm2 | guide_utilisateur | 15277 | 6803 | 2.246 | 0.305 |
| smollm2 | questions_fr | 693 | 288 | 2.406 | 0.336 |
| smollm2 | prose_anglaise | 7594 | 5344 | 1.421 | 0.257 |

### Coût d'un prompt RAG

| tokenizer | k passages | tokens du prompt |
|---|---|---|
| qwen3 | 1 | 138 |
| qwen3 | 3 | 238 |
| qwen3 | 5 | 338 |
| qwen3 | 10 | 588 |
| smollm2 | 1 | 163 |
| smollm2 | 3 | 273 |
| smollm2 | 5 | 383 |
| smollm2 | 10 | 658 |
