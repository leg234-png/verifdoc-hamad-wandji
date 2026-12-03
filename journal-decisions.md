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

## 2026-12-03 · Membre A · Dépôt renommé selon la convention du kit
- **Contexte** : le dépôt public s'appelait `Assistant_Uncertainties` ; le sujet impose `verifdoc-<nomA>-<nomB>`.
- **Décision** : dépôt renommé `verifdoc-hamad-wandji` (https://github.com/leg234-png/verifdoc-hamad-wandji) ; remote git et README mis à jour.

## 2026-12-03 · Membre A · Plan du livrable 1 réécrit
- **Contexte** : la première version du plan restait trop proche du modèle ; elle a été supprimée et réécrite avant 12 h 00.
- **Décision** : nouveau `plan/livrable-1-plan.pdf` (2 pages) : 20 tâches du lot 0 au lot 7 avec critère de fin vérifiable, A et B présents dans chacun des lots 1 à 6, trois hypothèses chiffrées, 4 risques avec plan B.
- **Ce qui change par rapport à la première version** : machines des deux membres renseignées ; LoRA prévue en local sur GPU (voir entrée suivante) ; ajout d'une interface web ; hypothèse 1 reformulée sur la tokenisation et le test « vrai ou inventé ».

## 2026-12-03 · Membre A · LoRA en local sur la RTX 3050 plutôt que sur Colab
- **Contexte** : la machine de A a un GPU NVIDIA RTX 3050 Laptop de 6 Go ; celle de B est un MacBook M1 Pro, 32 Go.
- **Hypothèse (écrite avant la mesure)** : SmolLM2-360M-Instruct en bf16 occupe ≈ 360 M × 2 o ≈ 0,7 Go ; avec LoRA r = 8 et des séquences de 512 tokens, l'entraînement tient sous 4 Go de mémoire GPU et une époque sur 150 exemples dure moins de 10 min.
- **Décision** : LoRA entraînée en local sur la RTX 3050 ; Colab/Kaggle seulement si erreur « out of memory » ou époque > 1 h. Mesure à faire au lot 3 (J5).

## 2026-12-03 · Membre A · Ajout d'une interface web pour discuter avec l'agent
- **Contexte** : le sujet ne demande qu'une évaluation en ligne de commande ; pour la démonstration et l'usage par un nouvel arrivant, il faut voir la réponse, les sources citées et le code exécuté.
- **Décision** : tâche ajoutée au lot 5 (A, J9) : `src/verifdoc/app.py` avec Gradio (Apache-2.0), servi seulement sur `127.0.0.1` (l'agent exécute du code : ne jamais l'exposer sur le réseau).
- **Fini quand** : l'interface répond à 3 questions de démo, dont une `inexistant`, avec capture dans le README.
