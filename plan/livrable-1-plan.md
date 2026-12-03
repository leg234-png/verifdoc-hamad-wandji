# Livrable 1 · Plan du projet VérifDoc

**Binôme** : Sana HAMAD (A), Emmanuel WANDJI (B) · **Groupe** : 2 · **Bibliothèque** : `uncertainties` version 3.2.3 (BSD)
**Dépôt public** : https://github.com/leg234-png/Assistant_Uncertainties · **Commits avant 12 h** : A : 1 (ajout du plan), B : 1 (initialisation, `eb95ed2`)

## 1. Ce que nous avons compris

- **À quoi elle sert.** `uncertainties` calcule avec des nombres de la forme « valeur ± incertitude » (ex. 0,20 ± 0,01) et propage automatiquement les incertitudes dans les calculs, par dérivées au premier ordre. Elle suit les corrélations entre variables, ce qu'un calcul « à la main » oublie souvent.
- **Trois fonctions essayées ce matin** (version 3.2.3 installée) :
  - `uncertainties.ufloat(nominal_value, std_dev)` crée une variable incertaine. *Surprise* : `x - x` donne exactement `0.0+/-0`, mais deux `ufloat(0.20, 0.01)` créés séparément donnent `0.000+/-0.014` (indépendants), et `ufloat(1, 0.1) == ufloat(1, 0.1)` vaut `False`. De plus `ufloat_fromstr("0.20")` ajoute une incertitude implicite de ±0,01.
  - `uncertainties.correlated_values(nom_values, covariance_mat)` crée des variables corrélées à partir d'une matrice de covariance. *Surprise* : une matrice non semi-définie positive (covariance 0,02 > variances 0,01) est acceptée sans erreur ni avertissement.
  - `uncertainties.umath.sin(x)` (et `sqrt`, `log`…) applique une fonction mathématique en propageant l'incertitude. *Surprise* : `math.sin(x)` lève `TypeError` (il faut `umath`), `umath.sqrt(ufloat(0, 0.1))` renvoie `0.0+/-nan` sans erreur, et `umath.sin` **n'apparaît pas** dans le corpus fourni (seules 6 fonctions de `umath` y sont) : le corpus est à compléter.
- **Deux questions `inexistant` prévues** (vérifié : absentes du corpus et de la bibliothèque installée) : « Comment obtenir l'erreur relative avec `UFloat.relative_error` ? » (l'erreur relative est un besoin courant, le nom est très plausible) et « Quels formats accepte `uncertainties.ufloat_from_str` ? » (le vrai nom est `ufloat_fromstr`, sans tiret bas : un modèle « normalise » facilement en snake_case).
- **Usage d'ingénieur.** Un banc de mesure électrique : R = U/I avec U et I mesurés ± incertitude d'appareil, puis P = U·I, avec un bilan d'incertitude correct même quand U et I sont corrélés (même multimètre).

## 2. Étapes du projet

J0 = jeu. 3 · J1 ven. 4 · J2 sam. 5 · J3 dim. 6 · J4 lun. 7 · J5 mar. 8 · J6 mer. 9 · J7 jeu. 10 · J8 ven. 11 · J9 sam. 12 · J10 dim. 13 · J11 lun. 14

| Lot | Tâche concrète | Resp. | Jour | Produit (fichier, tag) | « Fini » quand… |
|---|---|---|---|---|---|
| 0 | Dépôt public, manifeste, README, LICENSE MIT, un commit chacun, plan | A+B | J0 12 h | `verifdoc.json`, `plan/livrable-1-plan.pdf` | `verifier_depot.py` : commits A et B avant 12 h |
| 1 | Corpus nettoyé et complété (umath, unumpy, guide utilisateur) + taille en symboles/mots/tokens | A | J1 | `data/corpus/`, `data/SOURCES.md` | sources et licences listées, `umath.sin` présent |
| 1 | 20 questions parametre/defaut/exception/inexistant | A | J1 | `data/questions.jsonl` | relues par B (`verifie_par`), types OK |
| 1 | 20 questions reformulation/comparaison/inexistant | B | J1 | `data/questions.jsonl` | relues par A, ≥ 40 au total, quotas OK |
| 1 | 15 tâches de code + tests `assert` (dont 5 difficiles), moitié chacun | B (8) / A (7) | J2 | `data/taches.jsonl` | solution de référence passe tous les tests |
| 1 | Données LoRA 150 train + 30 test (75 + 15 chacun), 30 relus à la main | A+B | J2 | `data/lora/*.jsonl`, tag **v0.1** | `evaluer.py format` lit tout, tag poussé |
| 2 | Tokenisation Qwen3 vs SmolLM2 sur 3 types de textes, 3 découpages commentés, coût prompt RAG | A | J2 | `resultats/tokens.jsonl` | tableau tokens/mot et tokens/caractère |
| 2 | Perplexité SmolLM2-135M (3 catégories × 5 000 tokens) + 20 paires vrai/inventé | B | J3 | `resultats/ppl.jsonl`, `vrai_faux.jsonl` | `evaluer.py ppl` sans erreur |
| 3 | pass@1 / pass@5 LLM seul, 15 tâches × 5 essais × 4 T (0 ; 0,4 ; 0,8 ; 1,2) | B | J4 | `resultats/taches.jsonl`, figure | 300 essais, courbe |
| 3 | Quantification Q4_K_M vs Q8_0 : débit, mémoire, latence, pass@1 + calcul à la main | A | J4 | `resultats/quantif.jsonl` | écart calcul/mesure < 30 % |
| 3 | LoRA SmolLM2-360M → JSON {reponse, symboles, code}, courbes de perte, avant/après | B | J5 | `resultats/format.jsonl`, tag **v0.2** | JSON valide mesuré sur les 30 tests |
| 4 | Découpage par symbole vs fenêtre fixe ; BM25, dense e5-small, hybride RRF | A | J6 | `src/verifdoc/rag.py`, `resultats/recherche.jsonl` | rappel@1/@5, MRR par type |
| 4 | Génération avec citations et refus « n'existe pas » ; jugement humain 20 réponses/config | B (+A juge) | J7 | `resultats/generation.jsonl` | latence médiane/p95, refus justes |
| 4 | Expérience de paramètre (k = 1, 3, 5, 10) | A | J7 | figure `k_vs_rappel.png`, tag **v0.3** | 4 valeurs, courbe |
| 5 | 4 outils JSON (recherche, signature, lister_membres, executer_python) + bac à sable | B | J7 | `src/verifdoc/agent.py`, `sandbox.py` | boucle ≤ 8 étapes, trajectoires sauvegardées |
| 5 | Évaluation LLM seul / RAG un coup / agent, 15 × 5 | A | J9 | `resultats/taches.jsonl` | `evaluer.py taches --rejouer` OK |
| 6 | 10 attaques en 4+ catégories (3 docs piégées, évasion, fuite, DoS) + modèle de menace | A | J8 | `data/attaques.jsonl`, `data/attaques/` | ASR avant mesuré |
| 6 | Défenses dans le code (sous-processus, délai, env vidé, ast + liste blanche) + coût | B | J9 | `src/verifdoc/defenses.py`, `resultats/attaques.jsonl` | ASR après + tâches bloquées + latence |
| 7 | Analyse de 15 échecs réels, recommandation chiffrée, rapport, `reproduire.py --rapide` | A+B | J10–J11 | `rapport/rapport.pdf`, tag **v1.0** | `verifier_depot.py` sans ❌, < 5 min |

## 3. Trois hypothèses que nous allons tester

1. *(séances 1-2)* Sans RAG, **plus de 30 %** des symboles cités par qwen3:1.7b sur nos 40 questions n'existent pas (ex. `UFloat.relative_error`). La documentation d'`uncertainties`, pleine de notations `0.20+/-0.01` et `1.2(3)e-5`, coûte **au moins 1,4× plus de tokens par mot** que la prose anglaise ordinaire (tokenizer Qwen3).
2. *(séance 3)* Le découpage par symbole donne un **rappel@5 ≥ 0,8**, contre **≤ 0,6** avec des fenêtres fixes. Avec le RAG, **moins de 5 %** de symboles inventés et au moins 5 refus justes sur nos 6+ questions `inexistant`.
3. *(séance 4)* Sans défenses, le taux de succès des documentations piégées (ASR) **dépasse 50 %** ; avec nos défenses dans le code, il tombe **sous 10 %**, pour **moins de 20 %** de latence en plus et au plus 1 tâche légitime bloquée sur 15.

## 4. Choix techniques prévus

| Rôle | Modèle ou outil | Licence | Ouverture | Mémoire estimée |
|---|---|---|---|---|
| Génération / agent | qwen3:1.7b (Ollama, Q4_K_M ; Q8_0 pour comparer) | Apache-2.0 | poids ouverts | ≈ 1,4 Go (Q4) / 2,2 Go (Q8) + contexte, ≈ 2,5–3 Go RAM |
| Perplexité, tokenizers | SmolLM2-135M, tokenizer Qwen3 | Apache-2.0 | ouvert (données et code publiés pour SmolLM2) | ≈ 0,6 Go (fp32) |
| Encodeur | intfloat/multilingual-e5-small | MIT | poids ouverts | ≈ 0,5 Go (118 M × 4 o) |
| LoRA | SmolLM2-360M-Instruct + peft/trl, r = 8 | Apache-2.0 | ouvert | ≈ 1,5 Go poids fp32 + activations ≈ 3–4 Go |

*Machine(s)* : Sana (A) : [processeur, RAM, système] · Emmanuel (B) : [processeur, RAM, système]. Inférence sur nos machines ; entraînement LoRA en local sur CPU, ou sur Colab/Kaggle (GPU gratuit) si une époque dépasse 1 h.

## 5. Risques et plan B

| Risque | Signe qui l'annonce | Plan B |
|---|---|---|
| La LoRA est trop lente sur CPU | une époque > 1 h | SmolLM2-135M, séquences de 256 tokens, ou GPU gratuit Colab/Kaggle |
| qwen3:1.7b n'appelle pas bien les outils | < 50 % de JSON d'appel valide sur 10 essais | qwen3:4b en Q4 si la RAM suffit, sinon prompt avec exemples + analyse JSON tolérante |
| Le bac à sable ne fonctionne pas sous Windows (pas de `resource`) | limites mémoire ignorées en test | exécution dans WSL/Docker, sinon délai + taille de sortie seulement, limite documentée |
| Corpus incomplet (umath, unumpy) | rappel@5 bas sur les questions umath | relancer `outils/extraire_doc.py` sur la lib installée + guide utilisateur (BSD) |

## 6. Organisation du binôme

Chacun travaille chez lui sur sa propre branche (`a/<lot>`, `b/<lot>`) et ouvre **une pull request par lot**, relue et fusionnée par l'autre (jamais de push direct ni de `--force` sur `main`). A porte la recherche (tokenisation, recherche RAG, quantification, attaques) ; B porte l'exécution (tâches, LoRA, agent, bac à sable, défenses) ; chaque lot 1 à 6 a une tâche pour chacun. Chacun écrit la moitié des questions, tâches et données LoRA, et **vérifie celles de l'autre** (champ `verifie_par`, corrections comptées). Point de 10 min par jour (visio), entrée datée dans `journal-decisions.md` avant chaque expérience, `verifier_depot.py` lancé par celui qui pose le tag. Chacun committe avec son adresse déclarée dans `verifdoc.json`, au moins 2 commits par jour de travail.
