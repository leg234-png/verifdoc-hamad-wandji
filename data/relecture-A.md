# Relecture par A du travail de B (lot 1)

Relecture du 8 décembre, faite avec l'aide de Claude Code (voir `declaration-ia.md`) : contrôles automatiques, puis lecture des énoncés et des réponses.

## Tâches TB01 à TB08 (`data/taches.jsonl`, `verifie_par: "A"`)
- Les 8 solutions de référence passent leurs tests (`evaluer.executer_test`, délai 20 s) et `scripts/verifier_donnees.py` affiche OK.
- Énoncés et tests relus : les valeurs attendues ont été recalculées à la main (TB02 : σ_T/T = σ_l/(2l) ; TB03 : dérivées de atan2 ; TB08 : variance de la moyenne = somme de la matrice de covariance / n²). Aucune erreur trouvée.
- Remarque : TB01 dépend du format d'affichage d'uncertainties (`.2u`), qui est documenté. TB07 impose d'utiliser `wrap` : la consigne le dit clairement.

## 90 exemples LoRA de B (`train_B.jsonl` 75 + `test_B.jsonl` 15, et leurs copies dans `train.jsonl` / `test.jsonl`)
- Format : 90/90 JSON valides `{reponse, symboles, code}`, 100 % de symboles existants (`scripts/verifier_lora.py --executer` : OK, code exécuté sans erreur).
- Fond : pour chaque exemple, les nombres annoncés dans `reponse` ont été comparés à la sortie réelle du code. Ils correspondent tous (les seules alertes venaient de « 3.2.3 », le numéro de version).
- Les 18 exemples `inexistant` ont été relus un par un : chaque nom refusé (`x.sigma`, `correlated_ufloats`, `umath.exp2`, `unumpy.inv`, `ufloat_from_tuple`…) est bien absent d'uncertainties 3.2.3, et l'alternative proposée existe (`std_dev`/`s`, `correlated_values`, `**`, `unumpy.ulinalg.inv`, `ufloat(*t)`…).
- Une remarque, sans correction : dans LB011, la question donne la covariance (0,001) mais pas les variances ; la réponse suppose σ = 0,1 pour les deux mesures. C'est à préciser dans la question si on régénère les données.
