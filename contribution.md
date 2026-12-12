# Fiche de contribution

Chaque membre remplit SA partie, seul, et la signe (nom + date). Elle doit être cohérente avec l'historique git.
Les responsabilités ci-dessous sont celles **prévues** au plan (`plan/livrable-1-plan.pdf`, 3 décembre) ; chaque
membre complète le reste à la fin du projet (J11), et note au journal tout changement de répartition.

## Membre A : Sana HAMAD
- Lots dont j'étais responsable (prévu) :
  - lot 0 : plan du livrable 1 (avec B), mise à jour du dépôt, README et manifeste ;
  - lot 1 : compléter le corpus (`umath.*`, `unumpy.*`, guide utilisateur) ; 20 questions (parametre, defaut,
    exception, inexistant) ; relecture des questions, tâches et données LoRA de B ;
  - lot 2 : tokenisation Qwen3 vs SmolLM2 ; expérience « vrai ou inventé » (20 paires) ;
  - lot 3 : quantification qwen3:1.7b Q4_K_M vs Q8_0 ;
  - lot 4 : découpages et recherches (BM25, e5-small, RRF) ; expérience de paramètre k ;
  - lot 5 : évaluation LLM seul / RAG / agent ; interface web (`src/verifdoc/app.py`) ;
  - lot 6 : modèle de menace et 10 attaques ;
  - lot 7 : analyse d'erreurs, recommandation et rapport (avec B).
- Fichiers et fonctions que j'ai écrits (chemins, d'après mes commits) :
  - corpus : `outils/completer_corpus.py`, `data/corpus/guide.jsonl`, `data/SOURCES.md` ;
  - données : `scripts/verifier_donnees.py`, `outils/generer_lora_A.py`, `data/lora/train_A.jsonl`, `test_A.jsonl`, `data/relecture-A.md` ;
  - lot 2 : `scripts/tokenisation.py`, `scripts/vrai_faux.py` ; lot 3 : `scripts/quantif.py` ;
  - lot 4 : `src/verifdoc/rag.py` (`decouper_par_symbole`, `decouper_par_fenetre`, `BM25`, `EncodeurE5`, `Index.rechercher`), `scripts/recherche.py`, `scripts/experience_k.py` ;
  - lot 5 : `scripts/lancer_rag_un_coup.py`, `src/verifdoc/app.py` ; lot 6 : `scripts/attaques.py`, `data/attaques.jsonl`, `data/attaques/` (docs piégées, modèle de menace) ;
  - lot 7 : `rapport/rapport.md`, `outils/generer_rapport.py` (avec B pour l'analyse et la recommandation).
  - Une partie de ce code a été écrite avec Claude Code : le détail est dans `declaration-ia.md`.
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées : rédigées A01-A20, TA01-TA07, LoRA LA (75 + 15) ; vérifiées B01-B20, TB01-TB08, et les 90 exemples LoRA de B.
- Une décision du journal que j'ai portée, et pourquoi : garder le découpage par symbole + recherche hybride avec k = 3 (lot 4).
- Une chose que je referais autrement : tester dès le début sur toutes les questions du binôme, et pas seulement sur les tiennes (le rappel est passé de 0,83 à 0,75).
- Part estimée du travail total : 50%

## Membre B : Emmanuel WANDJI
- Lots dont j'étais responsable (prévu) :
  - lot 0 : création du dépôt public, premier commit, plan du livrable 1 (avec A) ;
  - lot 1 : 20 questions (reformulation, comparaison, inexistant) ; 15 tâches de code avec tests ; 150 + 30
    exemples LoRA ; relecture des questions de A ;
  - lot 2 : perplexité SmolLM2-135M sur 3 catégories ;
  - lot 3 : décodage à 4 températures (pass@1, pass@5) ; LoRA SmolLM2-360M-Instruct ;
  - lot 4 : génération avec citations et refus, sans/avec RAG ;
  - lot 5 : outils de l'agent et bac à sable ;
  - lot 6 : défenses dans le code et leur coût ;
  - lot 7 : analyse d'erreurs, recommandation et rapport (avec A).
- Fichiers et fonctions que j'ai écrits (chemins) : *à compléter à J11*
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées : *à compléter à J11*
- Une décision du journal que j'ai portée, et pourquoi : *à compléter à J11*
- Une chose que je referais autrement : *à compléter à J11*
- Part estimée du travail total : 50 %

Signé : A (12/12/2026), B (date). Les deux membres approuvent la répartition ci-dessus.
