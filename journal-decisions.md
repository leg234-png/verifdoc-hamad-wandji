# Journal de décisions

Une entrée par décision ou expérience, écrite AU MOMENT où elle est prise (le correcteur compare les dates du
journal à celles des commits). Au moins 12 entrées. Une hypothèse réfutée et bien analysée vaut autant
qu'une hypothèse confirmée.

Modèle d'une entrée (titre de niveau 2 commençant par la date, au format `AAAA-MM-JJ`) :

```
## AAAA-MM-JJ · Membre A · Titre de la décision
- **Contexte** : ce qui pose question, avec un exemple réel tiré de vos données.
- **Hypothèse (écrite avant la mesure)** : « ... ». Prédiction chiffrée si possible.
- **Expérience** : configuration, commande exacte, commit (`git rev-parse --short HEAD`).
- **Résultat** : chiffres (copiés de `evaluer.py`), fichier de résultats.
- **Décision** : ce que l'on garde, ce que l'on abandonne, et pourquoi.
- **Ce qui nous a surpris** :
```

## 2026-12-03 · Membre A · Trois fonctions essayées et noms inventés retenus
- **Contexte** : exploration d'uncertainties 3.2.3 pour le livrable 1.
- **Hypothèse (écrite avant la mesure)** : `math.sin` accepte un `ufloat` comme un float.
- **Expérience** : essais dans Python de `ufloat`, `correlated_values`, `umath.sin` ; recherche des noms dans `data/corpus/uncertainties.jsonl`.
- **Résultat** : `math.sin(x)` lève `TypeError` (il faut `umath`) ; `umath.sin` absent du corpus fourni ; `UFloat.relative_error` et `ufloat_from_str` n'existent pas.
- **Décision** : ces deux noms deviennent nos premières questions `inexistant` ; le corpus sera complété (umath, unumpy) au lot 1.
- **Ce qui nous a surpris** : `ufloat(1, 0.1) == ufloat(1, 0.1)` vaut `False`.

## 2026-12-03 · Membre B · Répartition du travail et organisation
- **Contexte** : dix jours de travail à deux, chacun chez soi.
- **Décision** : A porte la recherche (tokenisation, RAG, quantification, attaques), B l'exécution (tâches, LoRA, agent, bac à sable, défenses) ; une branche par membre et par lot, une PR relue par l'autre ; chacun vérifie les annotations de l'autre (`verifie_par`). Détail dans `plan/livrable-1-plan.pdf`.

## 2026-12-04 · Membre A · Compléter le corpus : umath, unumpy et guide utilisateur
- **Contexte** : le corpus du kit n'a que 6 fonctions `umath` sur 40 (`umath.sin`, `umath.sqrt` absentes) et aucune fonction mathématique de `unumpy`.
- **Hypothèse (écrite avant la mesure)** : `extraire_doc.py` ne « rate » pas ces fonctions faute de docstring, mais à cause de sa déduplication.
- **Expérience** : `umath.sin.__module__` vaut `uncertainties.ops` et toutes les fonctions enveloppées partagent le même `__qualname__` ; la clé de déduplication `(module, __qualname__)` ne garde que la première. Script `outils/completer_corpus.py` (le script du kit n'est pas modifié) + découpage du guide utilisateur 3.2.3 (5 fichiers .rst, BSD) par section.
- **Résultat** : 84 → 155 symboles (+34 `umath`, +37 `unumpy`), plus 58 sections de guide ; total 213 entrées, 100 038 caractères, 14 251 mots (`data/SOURCES.md`).
- **Décision** : on garde le guide dans un fichier séparé (`data/corpus/guide.jsonl`, type `guide`) pour pouvoir comparer au lot 4 un RAG « docstrings seules » et « docstrings + guide ».
- **Ce qui nous a surpris** : la signature de `ufloat` annonce `std_dev=None`, mais `ufloat(5)` lève `TypeError` en 3.2.3 : la documentation contredit le code (question A08).

## 2026-12-04 · Membre A · 20 questions (parametre, defaut, exception, inexistant) et 7 tâches
- **Contexte** : lot 1, part de A : 6 `parametre`, 6 `defaut`, 6 `exception`, 2 `inexistant` (A19, A20, prévues au plan) ; 7 tâches dont 3 difficiles (TA05 corrélation, TA06 budget d'incertitude, TA07 unumpy).
- **Expérience** : chaque réponse attendue a été exécutée avec uncertainties 3.2.3 ; `python scripts/verifier_donnees.py` contrôle que chaque preuve (`symbole` + `contient`) est dans le corpus et que chaque solution de référence passe ses tests.
- **Résultat** : 0 problème. Premier essai : le test de TA03 était faux (somme des incertitudes au lieu de la somme quadratique), détecté par le script.
- **Décision** : convention des preuves pour le guide : `symbole` = identifiant de section (`guide.user_guide#9`) ; à garder dans `rag.py` (champ `symbole` des passages).
- **Ce qui nous a surpris** :

## 2026-12-04 · Membre A · Hypothèse tokenisation (écrite avant la mesure)
- **Contexte** : les docstrings sont pleines de `0.20+/-0.01`, `1.2(3)e-5`, `ufloat_fromstr`.
- **Hypothèse (écrite avant la mesure)** : avec le tokenizer Qwen3, les docstrings coûtent au moins 1,4x plus de tokens par mot que la prose anglaise ordinaire ; SmolLM2 (vocabulaire 49k contre 151k) coûte plus de tokens que Qwen3 sur toutes les catégories ; les questions en français coûtent plus que la prose anglaise.
- **Expérience** : `python scripts/tokenisation.py --prose data/textes/prose_anglaise.txt` ; prose de référence : Pride and Prejudice, chapitres 1–5 (Project Gutenberg n° 1342, 5 344 mots) (commit : COMMIT).
- **Résultat** (`resultats/tokens.jsonl`) : Qwen3 : docstrings 1,60 tokens/mot, guide 2,05, questions FR 1,84, prose 1,35 → docstrings/prose = **1,18×** : hypothèse **réfutée** (seuil 1,4×). Le guide utilisateur atteint 1,52×. SmolLM2 coûte plus que Qwen3 partout (+6 à +31 %), surtout en français (2,41 contre 1,84) : confirmé. En tokens/caractère, docstrings et prose sont presque égales (0,237 contre 0,245). Prompt RAG Qwen3 : 138 / 238 / 338 / 588 tokens pour k = 1 / 3 / 5 / 10, soit ~88 tokens fixes + 50 par extrait.
- **Découpages commentés** : (1) `0.20+/-0.01` : chaque chiffre est un token, `0.20` en coûte 4 ; seul `+/-` est fusionné. (2) `ufloat_fromstr("1.2(3)e-5")` : la notation compacte éclate en ~12 tokens chez les deux tokenizers, SmolLM2 sépare aussi `_` et `)e`. (3) `uncertainties.umath.sqrt(x)` : Qwen3 garde `.sqrt`, `.um`, SmolLM2 isole chaque `.` (22 tokens contre 16).
- **Décision** : on garde Qwen3 pour la génération (moins cher en code et en français). Le coût du prompt reste < 600 tokens même à k = 10 : la taille du contexte ne limite pas le choix de k au lot 4. On compte la doc en tokens/caractère plutôt qu'en tokens/mot, la notion de « mot » étant floue dans du code.
- **Ce qui nous a surpris** : ce ne sont pas les docstrings mais le guide utilisateur (exemples numériques en série) qui coûte le plus ; l'écart docstrings/prose vient surtout du découpage en « mots » courts, pas d'un texte plus cher par caractère.