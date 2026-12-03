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
