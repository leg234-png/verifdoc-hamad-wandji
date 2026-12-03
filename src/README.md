# `src/` : code de VérifDoc

Le code du projet vit dans le paquet `src/verifdoc/`. Ce dossier est vide pour l'instant (3 décembre) ; ce
fichier décrit les modules prévus au plan (`plan/livrable-1-plan.pdf`) et qui les écrit.

| Module prévu | Rôle | Lot | Resp. | Jalon |
|---|---|---|---|---|
| `verifdoc/corpus.py` | chargement et nettoyage du corpus `data/corpus/*.jsonl`, taille en symboles, mots et tokens | 1 | A | v0.1 |
| `verifdoc/tokenisation.py` | comparaison des tokenizers Qwen3 et SmolLM2, coût d'un prompt RAG | 2 | A | v0.1 |
| `verifdoc/perplexite.py` | perplexité SmolLM2-135M par catégorie, test « vrai ou inventé » | 2 | B, A | v0.2 |
| `verifdoc/decodage.py` | LLM seul via Ollama, 15 tâches × 5 essais × 4 températures, quantification | 3 | B, A | v0.2 |
| `verifdoc/lora.py` | adaptation LoRA de SmolLM2-360M-Instruct, sortie JSON `{reponse, symboles, code}` | 3 | B | v0.2 |
| `verifdoc/rag.py` | découpages (symbole, fenêtre fixe), recherches BM25 / dense e5-small / hybride RRF | 4 | A | v0.3 |
| `verifdoc/generation.py` | réponse avec sources numérotées, citations et refus « n'existe pas » | 4 | B | v0.3 |
| `verifdoc/outils.py` | outils JSON : `rechercher`, `signature`, `lister_membres` (par introspection), `executer_python` | 5 | B | v0.3 |
| `verifdoc/sandbox.py` | bac à sable : sous-processus, délai, limite de sortie, répertoire temporaire, environnement vidé | 5 | B | v0.3 |
| `verifdoc/agent.py` | boucle d'appel d'outils (qwen3:1.7b, ≤ 8 étapes), trajectoires sauvegardées | 5 | B | v0.3 |
| `verifdoc/defenses.py` | analyse `ast` avec liste blanche d'imports, filtrage des documents piégés | 6 | B | v1.0 |
| `verifdoc/app.py` | interface web Gradio locale (`127.0.0.1`) pour discuter avec l'agent | 5 | A | v1.0 |

## Conventions
- Toutes les sorties d'expérience vont dans `resultats/` au format JSONL du kit, avec un champ `config` ;
  elles sont lues par `evaluer.py` et par `scripts/reproduire.py`.
- Graines fixées, modèle et quantification notés (`ollama list`) dans chaque fichier de résultats.
- Aucun poids de modèle, adaptateur LoRA ou index volumineux n'est versionné (voir `.gitignore`).
- Lancement depuis la racine du dépôt, par exemple `python -m verifdoc.app` avec `src/` dans le `PYTHONPATH`.
