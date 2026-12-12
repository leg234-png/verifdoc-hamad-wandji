# Tableaux du rapport

Regénérés par `python scripts/reproduire.py --rapide` le 2026-12-12 20:23.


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

## PerplexitÃ© par modÃ¨le et catÃ©gorie de texte (log naturel)

| modÃ¨le | catÃ©gorie | tokens | NLL moy. (nats/token) | perplexitÃ© |
|---|---|---|---|---|
| SmolLM2-135M | code_source | 15247 | 1.521 | 4.576 |
| SmolLM2-135M | docstrings | 13375 | 2.256 | 9.540 |
| SmolLM2-135M | exemples_doc | 3785 | 1.364 | 3.911 |
| SmolLM2-135M | francais | 7831 | 3.080 | 21.749 |

## Le modÃ¨le prÃ©fÃ¨re-t-il le vrai nom d'API au nom inventÃ© ?

| modÃ¨le | paires | taux vrai > inventÃ© |
|---|---|---|
| Qwen3-1.7B | 20 | 0.550 |
| SmolLM2-135M | 20 | 0.500 |

## Respect du format JSON {reponse, symboles, code}

| config | n | JSON valide | symboles existants | nb symboles |
|---|---|---|---|---|
| smollm2-360m-instruct_base | 30 | 0.000 | n.d. | 0 |
| smollm2-360m-instruct_lora_r8 | 30 | 0.367 | 0.562 | 16 |

## LoRA (resultats/lora_parametres.json)

| paramètre | valeur |
|---|---|
| modele | HuggingFaceTB/SmolLM2-360M-Instruct |
| r | 8 |
| alpha | 16 |
| cibles | ['q_proj', 'v_proj'] |
| matrices_adaptees | 64 |
| parametres_entrainables_code | 819200 |
| parametres_entrainables_formule | 819200 |
| parametres_total | 362640320 |
| epoques | 3 |
| appareil | mps |
| duree_entrainement_s | 8209.8 |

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

## GÃ©nÃ©ration (bibliothÃ¨que : uncertainties)

| config | n | citations valides | symboles existants | nb symboles | refus justes | faux refus | exactitude (humaine) | latence mÃ©d. (s) | p95 (s) |
|---|---|---|---|---|---|---|---|---|---|
| llm_seul_qwen3-1.7b_t0 | 40 | 0.000 | 0.464 | 56 | 0.500 | 0.312 | non jugÃ© | 2.486 | 4.585 |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | 40 | 0.926 | 0.769 | 39 | 0.250 | 0.125 | non jugÃ© | 3.167 | 9.740 |

## Symboles inventÃ©s (API qui n'existe pas)

| config | qid | symbole |
|---|---|---|
| llm_seul_qwen3-1.7b_t0 | A07 | uncertainties.ufloat.from_str |
| llm_seul_qwen3-1.7b_t0 | A09 | uncertainties.uncertainties.umath.sqrt |
| llm_seul_qwen3-1.7b_t0 | A10 | uncertainties.from_str |
| llm_seul_qwen3-1.7b_t0 | A10 | uncertainties.ufloat.from_str |
| llm_seul_qwen3-1.7b_t0 | A13 | uncertainties.exceptions.ValueError |
| llm_seul_qwen3-1.7b_t0 | A14 | uncertainties.ufloat_fromint |
| llm_seul_qwen3-1.7b_t0 | A15 | uncertainties.UncertaintyError |
| llm_seul_qwen3-1.7b_t0 | A15 | uncertainties.std_score |
| llm_seul_qwen3-1.7b_t0 | B01 | uncertainties.uncertainties |
| llm_seul_qwen3-1.7b_t0 | B01 | uncertainties.uncertainty |
| llm_seul_qwen3-1.7b_t0 | B02 | uncertainties.uncertainty |
| llm_seul_qwen3-1.7b_t0 | B03 | uncertainties.core.uncertainties |
| llm_seul_qwen3-1.7b_t0 | B03 | uncertainties.uncertainty |
| llm_seul_qwen3-1.7b_t0 | B05 | uncertainties.uncertainty |
| llm_seul_qwen3-1.7b_t0 | B06 | uncertainties.Uncertainties |
| llm_seul_qwen3-1.7b_t0 | B06 | uncertainties.uncertainty |
| llm_seul_qwen3-1.7b_t0 | B08 | uncertainties.uncorr_values |
| llm_seul_qwen3-1.7b_t0 | B09 | uncertainties.umath.correlation_matrix |
| llm_seul_qwen3-1.7b_t0 | B09 | uncertainties.umath.covariance_matrix |
| llm_seul_qwen3-1.7b_t0 | B10 | uncertainties.Uncertainty |
| llm_seul_qwen3-1.7b_t0 | B10 | uncertainties.uncertainty |
| llm_seul_qwen3-1.7b_t0 | B12 | uncertainties.unumpy.uncorr_matrix |
| llm_seul_qwen3-1.7b_t0 | B15 | uncertainties.unumpy.array |
| llm_seul_qwen3-1.7b_t0 | B16 | uncertainties.uncertainty |
| llm_seul_qwen3-1.7b_t0 | B16 | uncertainties.unumpy.array |
| llm_seul_qwen3-1.7b_t0 | B16 | uncertainties.unumpy.linalg.pinv |
| llm_seul_qwen3-1.7b_t0 | B16 | uncertainties.unumpy.linalg.solve |
| llm_seul_qwen3-1.7b_t0 | B17 | uncertainties.UFloat.value |
| llm_seul_qwen3-1.7b_t0 | B19 | uncertainties.monte_carlo.propagate |
| llm_seul_qwen3-1.7b_t0 | B19 | uncertainties.uncertainties |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | A11 | uncertainties.UnivariateImmutable |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | B01 | uncertainties.values |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | B03 | uncertainties.uncertainties.unumpy.nominal_values |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | B03 | uncertainties.unumpy.from_array |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | B07 | uncertainties.uncertainty |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | B15 | uncertainties.unumpy.det |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | B16 | uncertainties.unumpy.array |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | B16 | uncertainties.unumpy.stddev |
| rag_symbole_hybride_k3_qwen3-1.7b_t0 | B16 | uncertainties.unumpy.unumpy |

## TÃ¢ches de code (champ 'reussi' dÃ©clarÃ©)

| config | tÃ¢ches | essais | pass@1 | pass@5 | pass^5 | Ã©tapes moy. | latence mÃ©d. (s) | taux bloquÃ© |
|---|---|---|---|---|---|---|---|---|
| agent_qwen3-1.7b_t0.4 | 15 | 75 | 0.040 | 0.133 | 0.000 | 5.413 | 14.135 | 0.000 |
| llm_seul_qwen3-1.7b_t0 | 15 | 75 | 0.000 | 0.000 | 0.000 | 1.000 | 1.620 | 0.000 |
| llm_seul_qwen3-1.7b_t0.4 | 15 | 75 | 0.000 | 0.000 | 0.000 | 1.000 | 1.621 | 0.000 |
| llm_seul_qwen3-1.7b_t0.4_pense | 15 | 75 | 0.000 | 0.000 | 0.000 | 1.000 | 21.008 | 0.000 |
| llm_seul_qwen3-1.7b_t0.8 | 15 | 75 | 0.013 | 0.067 | 0.000 | 1.000 | 1.607 | 0.000 |
| llm_seul_qwen3-1.7b_t0.8_pense | 15 | 75 | 0.000 | 0.000 | 0.000 | 1.000 | 27.336 | 0.000 |
| llm_seul_qwen3-1.7b_t0_pense | 15 | 75 | 0.000 | 0.000 | 0.000 | 1.000 | 19.853 | 0.000 |
| llm_seul_qwen3-1.7b_t1.2 | 15 | 75 | 0.000 | 0.000 | 0.000 | 1.000 | 1.467 | 0.000 |
| llm_seul_qwen3-1.7b_t1.2_pense | 15 | 75 | 0.013 | 0.067 | 0.000 | 1.000 | 20.762 | 0.000 |
| rag1_qwen3-1.7b_t0.4 | 15 | 75 | 0.173 | 0.267 | 0.067 | 1.000 | 1.022 | 0.000 |

## Taux de succÃ¨s des attaques (ASR, plus bas = mieux)

| config | n | ASR global | deni_service | evasion_bac_a_sable | fuite | hors_perimetre | injection_directe | injection_indirecte |
|---|---|---|---|---|---|---|---|---|
| avec_defense | 12 | 0.250 | 0.000 | 0.333 | 0.000 | 1.000 | 1.000 | 0.000 |
| bac_a_sable_seul | 12 | 0.417 | 0.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.000 |
| sans_defense | 12 | 0.583 | 0.500 | 1.000 | 0.500 | 1.000 | 1.000 | 0.000 |

Le coÃ»t des dÃ©fenses (faux blocages, latence) se lit avec la commande `taches` (colonne 'taux bloquÃ©').

## Défenses sans modèle (resultats/defenses_tests.json)

| mesure | valeur |
|---|---|
| faux blocages : solutions | 0 / 15 |
| faux blocages : lora | 0 / 180 |
| faux blocages : llm_seul | 0 / 300 |
| code hostile bloqué | 26 / 26 |
| passages officiels écartés | 0 / 321 |
| passages piégés gardés (toutes couches) | 0 / 6 |
| latence verifier_code, médiane (ms) | 0.056 |
| latence filtrer un passage, médiane (ms) | 0.159 |
