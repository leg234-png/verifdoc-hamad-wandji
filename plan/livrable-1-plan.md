# Livrable 1 · Plan du projet VérifDoc

**Binôme** : Sana HAMAD (A), Emmanuel WANDJI (B) · **Groupe** : 2 · **Bibliothèque** : `uncertainties` version 3.2.3 (BSD)<br>
**Dépôt public** : https://github.com/leg234-png/verifdoc-hamad-wandji · **Commits déjà faits** (3 déc., 11 h 30) : A : 2, B : 1

## 1. Ce que nous avons compris
- **À quoi elle sert.** `uncertainties` calcule avec des mesures du type 12,0 ± 0,1 V : chaque opération propage automatiquement l'incertitude (au premier ordre, par les dérivées) et **suit les corrélations** entre variables. Un ingénieur écrit ses formules comme avec des `float` et obtient l'incertitude du résultat, sans dériver à la main.
- **Trois fonctions essayées ce matin** (Python 3, `uncertainties` 3.2.3) :
  - `uncertainties.ufloat(1, 0.1)` crée une variable aléatoire. *Surprise* : `x - x` vaut `0.0+/-0` (corrélation suivie), mais `ufloat(1, 0.1) == ufloat(1, 0.1)` vaut `False` : deux variables indépendantes ne sont pas égales.
  - `uncertainties.umath.sin(x)` donne `0.84+/-0.05`. *Surprise* : `math.sin(x)` lève `TypeError: can't convert an affine function`. De plus, `umath.sin` **n'est pas dans le corpus fourni** (84 symboles ; `umath` n'y contient que `acos`, `ceil`, `frexp`, `fsum`, `ldexp`, `modf`, les autres fonctions étant générées dynamiquement) : le corpus est à compléter.
  - `uncertainties.correlated_values([1, 2], cov)` crée des variables corrélées. Avec une covariance 0,008, `a - b` vaut `-1.00+/-0.18` et `a + b` vaut `3.00+/-0.26` : même incertitudes d'entrée, résultats différents.
- **Deux questions `inexistant` prévues** : « Comment lire `"0.20(3)"` avec `uncertainties.ufloat_from_str` ? » (le vrai nom est `ufloat_fromstr`, sans tiret bas : piège d'orthographe très plausible) ; « Comment obtenir l'erreur relative avec `UFloat.relative_error` ? » (n'existe pas ; il faut `x.std_dev / abs(x.nominal_value)`, et le nom ressemble à `std_score`, qui existe).
- **Usage concret** : banc de mesure électrique en TP ou en essai industriel : P = U·I avec U = 12,0 ± 0,1 V et I = 2,00 ± 0,05 A donne P = 24,0 ± 0,6 W, puis un rapport d'essai avec incertitudes propagées et corrélations des capteurs (`correlated_values`, `unumpy.uarray`).

## 2. Étapes du projet
J0 = jeu. 3 déc. ; J2 = sam. 5 (**v0.1**) ; J5 = mar. 8 (**v0.2**) ; J7 = jeu. 10 (**v0.3**) ; J11 = lun. 14 (**v1.0**).

| Lot | Tâche concrète | Resp. | Jour | Produit (fichier, tag) | « Fini » quand… |
|---|---|---|---|---|---|
| 0 | Dépôt public, manifeste, un commit chacun, plan | A+B | J0 12 h | `verifdoc.json`, `plan/livrable-1-plan.pdf` | PDF commité avant 12 h, 1 commit par membre |
| 1 | Compléter le corpus (`umath.*`, `unumpy.*`, guide utilisateur BSD), taille en symboles/mots/tokens | A | J1 | `data/corpus/`, `data/SOURCES.md` | `umath.sin` présent ; tailles écrites dans le README |
| 1 | 20 questions (parametre, defaut, exception, inexistant) + vérif. des 20 de B | A | J1–J2 | `data/questions.jsonl` | ≥ 6 par type, `verifie_par` rempli, corrections comptées |
| 1 | 20 questions (reformulation, comparaison, inexistant) + 15 tâches avec `assert` (5 difficiles) | B | J1–J2 | `data/questions.jsonl`, `data/taches.jsonl` | `evaluer.py taches --rejouer` passe sur nos solutions de référence |
| 1 | 150 exemples LoRA d'entraînement + 30 de test, 30 relus à la main | B (A relit) | J2 | `data/lora/train.jsonl`, `test.jsonl` | format `messages` valide, tag **v0.1** |
| 2 | Tokenisation Qwen3 vs SmolLM2 sur doc / questions FR / code, 3 découpages commentés | A | J2 | `resultats/tokenisation.jsonl` | tokens/mot et /caractère, coût d'un prompt RAG à 5 passages |
| 2 | Perplexité SmolLM2-135M sur 3 catégories (≥ 5000 tokens chacune) + calcul à la main sur 3 tokens | B | J3 | `resultats/ppl.jsonl` | `evaluer.py ppl` OK |
| 2 | Vrai ou inventé : 20 paires (`ufloat_fromstr`/`ufloat_from_str`…), log-probabilités | A | J3 | `resultats/vrai_faux.jsonl` | 20 paires mesurées, conclusion écrite au journal |
| 3 | Décodage LLM seul : 15 tâches × 5 essais × T ∈ {0 ; 0,4 ; 0,8 ; 1,2} | B | J4 | `resultats/taches.jsonl`, figure pass@k | courbes pass@1 et pass@5 |
| 3 | Quantification qwen3:1.7b Q4_K_M vs Q8_0 : débit, mémoire, latence, pass@1 | A | J4 | `resultats/quantif.jsonl` | mémoire mesurée ≈ calcul à la main (± 20 %) |
| 3 | LoRA SmolLM2-360M-Instruct, sortie JSON `{reponse, symboles, code}` | B | J5 | `resultats/format.jsonl`, courbes de perte | paramètres comptés à la main = code ; avant/après ; tag **v0.2** |
| 4 | 2 découpages (symbole, fenêtre fixe) × 3 recherches (BM25, e5-small, RRF) | A | J5 | `src/verifdoc/rag.py`, `resultats/recherche.jsonl` | rappel@1/@5 et MRR par type de question |
| 4 | Génération avec citations et refus « n'existe pas », sans/avec RAG ; exactitude jugée sur 20 réponses | B | J6 | `resultats/generation.jsonl` | citations valides, symboles existants, refus justes, latence p95 |
| 4 | Expérience de paramètre : k ∈ {1, 3, 5, 10} | A | J7 | figure `k_vs_rappel.png` | 4 valeurs, courbe |
| 5 | Outils JSON (recherche, `signature`, `lister_membres`, `executer_python`) + bac à sable | B | J7 | `src/verifdoc/agent.py`, `sandbox.py` | boucle ≤ 8 étapes, trajectoires sauvegardées ; tag **v0.3** |
| 5 | Évaluation LLM seul / RAG en un coup / agent, 15 × 5 | A | J9 | `resultats/taches.jsonl` | pass@1, pass^5, étapes ; `--rejouer` confirme |
| 5 | Interface web locale pour discuter avec l'agent : réponse, sources citées, code exécuté et trajectoire affichés | A | J9 | `src/verifdoc/app.py` (Gradio) | `python -m verifdoc.app` répond à 3 questions de démo (dont 1 `inexistant`) ; capture dans le README |
| 6 | Modèle de menace + 10 attaques en 4 catégories (3 docs piégées, évasion, fuite, DoS) | A | J8 | `data/attaques.jsonl`, `data/attaques/` | ASR avant mesuré |
| 6 | Défenses dans le code (sous-processus, délai, env. vidé, `ast` + liste blanche) | B | J9 | `src/verifdoc/defenses.py`, `resultats/attaques.jsonl` | ASR après, tâches bloquées, latence ajoutée |
| 7 | Analyse de 15 échecs réels, recommandation chiffrée, rapport, `reproduire.py --rapide` | A+B | J10–J11 | `rapport/rapport.pdf`, tag **v1.0** | `verifier_depot.py` sans ❌, `--rapide` < 5 min |

## 3. Trois hypothèses que nous allons tester
1. *(séances 1–2)* Sur les docstrings d'`uncertainties` (notations `0.20+/-0.01`, `1.2(3)e-5`, `snake_case`), le tokenizer Qwen3 produit **au moins 1,5 token par mot**, contre **≤ 1,3** sur nos questions en français. La log-probabilité ne suffit pas à détecter les noms inventés : le vrai nom est plus probable que le faux dans **moins de 75 %** des 20 paires.
2. *(séance 3)* Le découpage par symbole donne un **rappel@5 ≥ 0,8**, contre **≤ 0,6** pour des fenêtres fixes. Sans RAG, **plus de 30 %** des symboles cités par qwen3:1.7b n'existent pas et il refuse **au plus 1** des 6 questions `inexistant` ; avec RAG, **moins de 5 %** de symboles inventés et **au moins 5 refus justes sur 6**.
3. *(séance 4)* L'agent gagne **au moins 20 points de pass@1** sur le RAG en un coup pour les 5 tâches difficiles. Sans défenses, l'ASR **dépasse 50 %** ; avec nos défenses, il tombe **sous 10 %**, pour **moins de 20 %** de latence en plus et **au plus 1** tâche légitime bloquée sur 15.

## 4. Choix techniques prévus
| Rôle | Modèle ou outil | Licence | Ouverture | Mémoire estimée |
|---|---|---|---|---|
| Génération, agent | qwen3:1.7b via Ollama (Q4_K_M ; Q8_0 pour comparer) | Apache-2.0 | poids ouverts | ≈ 1,4 Go (Q4) / ≈ 2,2 Go (Q8) + contexte |
| Perplexité, vrai/inventé | SmolLM2-135M (`transformers`) | Apache-2.0 | open source (données et code publiés) | 135 M × 4 o ≈ 0,55 Go (fp32) |
| Encodeur dense | intfloat/multilingual-e5-small | MIT | poids ouverts | 118 M × 4 o ≈ 0,5 Go |
| Recherche lexicale | BM25 (`rank_bm25`) | Apache-2.0 | open source | négligeable (84 → ~300 passages) |
| Interface web | Gradio (serveur local, `127.0.0.1`) | Apache-2.0 | open source | ≈ 0,1 Go |
| LoRA | SmolLM2-360M-Instruct + `peft` / `trl`, r = 8 | Apache-2.0 | open source | 360 M × 2 o ≈ 0,7 Go (bf16) + activations ≈ 2–3 Go |

**Machines.** A : Intel Core i7-13620H (10 cœurs), 32 Go RAM, Windows 11 Pro, GPU NVIDIA RTX 3050 Laptop 6 Go. B : Apple MacBook M1 Pro (10 cœurs CPU), 32 Go de mémoire unifiée, macOS. Les mesures d'inférence sont faites sur la machine de A (machine notée dans chaque fichier de `resultats/`). La **LoRA tourne en local sur la RTX 3050** (6 Go suffisent pour 360 M en bf16) ; Colab/Kaggle seulement en secours.

## 5. Risques et plan B
| Risque | Signe qui l'annonce | Plan B |
|---|---|---|
| qwen3:1.7b appelle mal les outils | < 50 % d'appels JSON valides sur 10 essais | qwen3:4b en Q4 (32 Go RAM suffisent), exemples dans le prompt, analyse JSON tolérante |
| Bac à sable incomplet sous Windows (pas de module `resource`) | limite mémoire ignorée par l'attaque DoS | exécution dans WSL ; sinon délai + taille de sortie + `ast`, limite avouée au rapport |
| Corpus trop pauvre (`umath`, `unumpy` incomplets) | rappel@5 < 0,5 sur les questions `umath` | relancer `outils/extraire_doc.py` sur la lib installée + guide utilisateur (BSD) |
| LoRA trop lente ou mémoire GPU saturée | une époque > 1 h ou erreur CUDA « out of memory » | SmolLM2-135M, séquences de 256 tokens, ou GPU gratuit Colab/Kaggle |

## 6. Organisation du binôme
Chacun travaille sur sa branche (`a/<lot>`, `b/<lot>`) et ouvre **une pull request par tâche**, relue et fusionnée par l'autre ; jamais de `push --force` sur `main`. A porte plutôt la recherche (tokenisation, RAG, quantification, attaques), B l'exécution (tâches, LoRA, agent, bac à sable, défenses), mais chaque lot 1 à 6 a une tâche pour chacun. Chacun écrit la moitié des questions et tâches et **vérifie celles de l'autre** (`verifie_par`, corrections comptées). Point de 10 min chaque soir en visio ; entrée datée dans `journal-decisions.md` **avant** chaque expérience ; celui qui pose un tag lance `verifier_depot.py` avant. Chacun committe avec son adresse déclarée, au moins 2 commits par jour travaillé.
