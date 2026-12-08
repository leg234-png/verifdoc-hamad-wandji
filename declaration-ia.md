# Déclaration d'usage de l'IA

Une déclaration complète n'est jamais pénalisée. Une déclaration absente ou inexacte l'est.

| Outil (nom, version) | Pour quoi faire | Fichiers ou parties concernés | Ce que nous avons vérifié, corrigé ou rejeté |
|---|---|---|---|
| Claude Code (Anthropic, modèle Claude Opus 5.5), utilisé par B | création initiale du dépôt : copie des fichiers du kit, premières versions du README, de `verifdoc.json`, `LICENSE`, `data/SOURCES.md`, `.gitignore` | commit `eb95ed2` (3 déc.) | fichiers du kit vérifiés identiques à l'original ; README et manifeste réécrits ensuite par A |
| Claude Code (idem), utilisé par B | rédaction des 8 tâches de code de B (énoncés, tests, solutions de référence) | `data/taches.jsonl`, TB01 à TB08 (`origine: ia_relue`) | les 15 solutions de référence passent leurs tests (`scripts/verifier_donnees.py`) ; relecture par A à faire (`verifie_par`) |
| Claude Code (idem), utilisé par B | rédaction des 20 questions de B (7 `reformulation`, 7 `comparaison`, 6 `inexistant`) avec preuves et réponses attendues | `data/questions.jsonl`, B01 à B20 (`origine: ia_relue`) | preuves contrôlées dans le corpus (`scripts/verifier_donnees.py`), faux noms vérifiés absents, exemples chiffrés des réponses exécutés avec uncertainties 3.2.3 ; relecture par A à faire (`verifie_par`) |
| Claude Code (idem), utilisé par B | script de génération des 90 exemples LoRA de B | `outils/generer_lora_B.py`, `data/lora/train_B.jsonl`, `data/lora/test_B.jsonl` (`origine: genere_script_ia`) | chaque code exécuté et sa sortie recopiée, chaque symbole vérifié par import, faux noms vérifiés absents, aucun doublon avec A ni entre train et test ; relecture à la main encore à faire (`relu_main`) |
| Claude Code (idem), utilisé par B | pré-relecture automatique des 20 questions, 7 tâches et de 15 exemples de `train_A.jsonl` (A) | — (aucun fichier modifié) | réponses attendues de A exécutées avec uncertainties 3.2.3 ; aucune erreur trouvée ; la décision `verifie_par: "B"` reste prise par B après lecture |
| Claude Code (idem), utilisé par B | écriture de l'agent et du bac à sable (lot 5) : outils JSON, boucle d'appel d'outils, amorce, vérification automatique du code, script de lancement ; assemblage des fichiers LoRA | `src/verifdoc/outils.py`, `sandbox.py`, `agent.py`, `scripts/lancer_agent.py`, `outils/assembler_lora.py`, `src/README.md` | bac à sable testé sur du code hostile (boucle infinie, `sleep`, sous-processus, jeton dans l'environnement, sortie énorme, fichier de 50 Mo) ; agent essayé sur les 15 tâches et 6 questions de A |
| Claude Code (idem), utilisé par B | écriture et lancement des expériences des lots 2, 3, 4 et 6 : perplexité, décodage du LLM seul, LoRA (boucle PyTorch écrite à la main), génération sans / avec RAG, outil de saisie des jugements humains, défenses (`ast`, provenance, filtrage des passages) et leurs tests | `src/verifdoc/perplexite.py`, `decodage.py`, `lora.py`, `generation.py`, `defenses.py`, `scripts/lancer_decodage.py`, `lancer_generation.py`, `tester_defenses.py`, `outils/juger_generation.py`, `data/corpus_empreintes.json`, fichiers de `resultats/` correspondants | chiffres relus avec `evaluer.py` ; erreur trouvée et corrigée : sans token de début de document, SmolLM2 donnait p(« import » \| « from uncertainties ») = 0,00002 (0,81 avec) ; nombre de paramètres LoRA du code égal à la formule r(d_in + d_out) ; consignes de génération changées après un essai sur 8 des 40 questions (biais signalé dans `generation.py`) ; défenses : 0 faux blocage sur 15 + 180 codes légitimes, 26 codes hostiles sur 26 bloqués, 0 passage officiel écarté sur 321 (tests écrits par nous, pas les attaques de A) ; analyse des résultats à faire par B |
| Claude Code (idem), utilisé par B | option `--defenses` du lancement de l'agent ; script de reproduction des tableaux et des figures (`--rapide`) et des expériences (`--complet`) ; tri des erreurs du code produit au décodage | `scripts/lancer_agent.py`, `scripts/reproduire.py`, `resultats/tableaux/`, `README.md`, `src/README.md` | `--rapide` relancé : tableaux identiques à `evaluer.py`, figures identiques à l'octet près ; archivage de `--complet` essayé sur une copie (les lignes des autres configurations restent en place) ; décodage : 79 essais sur 300 en mode réflexion coupés à 3 072 tokens, signalé dans le commit ; aucun faux blocage de `--defenses` sur TA05 et TB02 |

## Questions et tâches proposées par une IA
Nombre de questions `origine: ia_relue` : 40 / 40 (A01 à A20 et B01 à B20). L'enseignant a autorisé par mail
(4 décembre 2026) la génération de toutes les questions par IA ; la limite de 25 % signalée par
`verifier_depot.py` ne s'applique donc pas à notre dépôt. Comment elles ont été relues :
- questions de B : preuves et faux noms contrôlés par `scripts/verifier_donnees.py`, exemples des réponses
  attendues exécutés ; relecture humaine par A (champ `verifie_par`) ;
- questions de A : *à compléter par A* ; vérification croisée par B (champ `verifie_par`).

## Rédaction du rapport
Quelles parties ont été reformulées par une IA ? (les analyses, hypothèses et recommandations doivent venir de vous)

## Un exemple où l'IA s'est trompée
Décrivez précisément un cas où une IA vous a proposé quelque chose de faux (API inventée, chiffre faux, mauvais
raisonnement) et comment vous l'avez détecté. C'est exactement le problème que votre projet mesure.
