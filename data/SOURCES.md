# Sources du corpus

| Source | Fichier | Contenu | Licence |
|---|---|---|---|
| Docstrings d'uncertainties 3.2.3, extraites par le kit (`outils/extraire_doc.py`) | `data/corpus/uncertainties.jsonl` (84 premières lignes) | 84 symboles, 6 366 mots | BSD-3-Clause (uncertainties) |
| Docstrings de `umath` et `unumpy` absentes de l'extraction du kit, ajoutées par `outils/completer_corpus.py` | `data/corpus/uncertainties.jsonl` (lignes 85 à 155, champ `source`) | 71 fonctions (dont `umath.sin`, `umath.sqrt`, `unumpy.exp`), 1 082 mots | BSD-3-Clause (uncertainties) |
| Guide utilisateur officiel, version 3.2.3 : `doc/index.rst`, `user_guide.rst`, `numpy_guide.rst`, `formatting.rst`, `tech_guide.rst` du dépôt https://github.com/lmfit/uncertainties (tag `3.2.3`), découpé par section | `data/corpus/guide.jsonl` | 58 sections, 6 803 mots | BSD-3-Clause (copie de la licence : `data/corpus/LICENSE-uncertainties.txt`) |

**Taille totale** : 213 entrées, 100 038 caractères, 14 251 mots. Tokens : voir `resultats/tokens.jsonl`
(`scripts/tokenisation.py`, lot 2).

**Pourquoi des fonctions manquaient** : `extraire_doc.py` déduplique par (module, `__qualname__`) ; toutes les
fonctions de `umath` et `unumpy` sont créées par le même wrapper et partagent un `__qualname__`, donc seule la
première était gardée (6 fonctions `umath` sur 40). Le script du kit n'est pas modifié ; la correction est dans
`outils/completer_corpus.py`.

**Reproduire** :
```bash
python outils/extraire_doc.py uncertainties data/corpus/uncertainties.jsonl
mkdir -p /tmp/doc && for f in index user_guide numpy_guide formatting tech_guide; do
  curl -s -o /tmp/doc/$f.rst https://raw.githubusercontent.com/lmfit/uncertainties/3.2.3/doc/$f.rst; done
python outils/completer_corpus.py --guide /tmp/doc
```
