"""Recherche de passages pour VérifDoc (lot 4, membre A).

Deux découpages du corpus :
  - « symbole » : un passage par entrée du corpus (docstring d'un symbole ou section
    du guide) ; une entrée trop longue est coupée en morceaux #0, #1... qui gardent
    le même `symbole` ;
  - « fenetre » : tout le corpus mis bout à bout, coupé en fenêtres fixes de N mots
    (avec recouvrement) sans tenir compte des frontières entre symboles ; le
    `symbole` d'une fenêtre est celui de l'entrée qui contient son mot du milieu.

Trois méthodes de recherche :
  - « bm25 »    : Okapi BM25 (k1 = 1,5 ; b = 0,75), codé ici, sans dépendance ;
  - « dense »   : intfloat/multilingual-e5-small (préfixes « query: » / « passage: »,
                  similarité cosinus) ;
  - « hybride » : fusion des deux classements par Reciprocal Rank Fusion
                  (score = somme de 1 / (60 + rang)).

Utilisation depuis le code (ex. génération, agent) :
    from verifdoc.rag import Index
    index = Index.depuis_corpus(decoupage="symbole")
    passages = index.rechercher("Quelle exception lève ufloat_fromstr ?", k=5, methode="hybride")
    # -> [{"id": "uncertainties.ufloat_fromstr#0", "symbole": "...", "texte": "...", "score": ...}, ...]

Format d'un passage = celui attendu par `evaluer.py recherche`.
"""
import glob
import json
import math
import os
import re
from collections import Counter, defaultdict

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(RACINE, "data", "corpus")
CACHE = os.path.join(RACINE, ".cache_rag")       # embeddings (dans .gitignore)
MODELE_DENSE = "intfloat/multilingual-e5-small"
MAX_MOTS_SYMBOLE = 300      # au-delà, une entrée est coupée en morceaux
FENETRE, PAS = 200, 150     # découpage fixe : 200 mots, recouvrement de 50
RRF_K = 60


# ---------------------------------------------------------------- corpus
def lire_corpus(dossier=CORPUS):
    entrees = []
    for f in sorted(glob.glob(os.path.join(dossier, "*.jsonl"))):
        with open(f, encoding="utf-8") as h:
            entrees += [json.loads(l) for l in h if l.strip()]
    return entrees


def texte_entree(e):
    """Texte indexé : identifiant + signature (ou titre de section) + documentation."""
    tete = e["id"] + (e.get("signature") or "")
    if e.get("titre"):
        tete += " : " + e["titre"]
    return tete + "\n" + e["doc"]


def decouper_par_symbole(entrees, max_mots=MAX_MOTS_SYMBOLE):
    passages = []
    for e in entrees:
        mots = texte_entree(e).split(" ")
        for n, debut in enumerate(range(0, max(len(mots), 1), max_mots)):
            passages.append({"id": f"{e['id']}#{n}", "symbole": e["id"],
                             "texte": " ".join(mots[debut:debut + max_mots])})
    return passages


def decouper_par_fenetre(entrees, taille=FENETRE, pas=PAS):
    mots, proprietaire = [], []
    for e in entrees:
        m = texte_entree(e).split()
        mots += m
        proprietaire += [e["id"]] * len(m)
    passages = []
    for n, debut in enumerate(range(0, max(len(mots) - taille + pas, 1), pas)):
        fin = min(debut + taille, len(mots))
        milieu = (debut + fin) // 2
        passages.append({"id": f"fenetre#{n}", "symbole": proprietaire[milieu],
                         "texte": " ".join(mots[debut:fin])})
    return passages


# ---------------------------------------------------------------- BM25
def jetons(texte):
    """Mots en minuscules ; un nom pointé ou souligné donne aussi ses morceaux
    (`uncertainties.umath.sqrt` -> uncertainties.umath.sqrt, uncertainties, umath, sqrt)."""
    out = []
    for m in re.findall(r"[\w.]+", texte.lower()):
        m = m.strip(".")
        if not m:
            continue
        out.append(m)
        morceaux = [p for p in re.split(r"[._]", m) if p]
        if len(morceaux) > 1:
            out += morceaux
    return out


class BM25:
    def __init__(self, textes, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(jetons(t)) for t in textes]
        self.longueurs = [sum(d.values()) for d in self.docs]
        self.moy = sum(self.longueurs) / max(len(self.docs), 1)
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.index = defaultdict(list)          # jeton -> [(doc, fréquence)]
        for i, d in enumerate(self.docs):
            for t, f in d.items():
                self.index[t].append((i, f))

    def scores(self, requete):
        s = defaultdict(float)
        for t in set(jetons(requete)):
            idf = self.idf.get(t)
            if idf is None:
                continue
            for i, f in self.index[t]:
                norm = f + self.k1 * (1 - self.b + self.b * self.longueurs[i] / self.moy)
                s[i] += idf * f * (self.k1 + 1) / norm
        return s


# ---------------------------------------------------------------- dense
class EncodeurE5:
    """Encodeur dense ; les embeddings des passages sont mis en cache sur disque."""

    def __init__(self, nom=MODELE_DENSE):
        from sentence_transformers import SentenceTransformer   # import tardif : BM25 seul n'en a pas besoin
        self.nom = nom
        self.modele = SentenceTransformer(nom)

    def encoder(self, textes, prefixe):
        return self.modele.encode([prefixe + t for t in textes], batch_size=32,
                                  normalize_embeddings=True, convert_to_numpy=True)


def _cle_cache(passages, nom):
    import hashlib
    h = hashlib.sha1((nom + "".join(p["id"] + p["texte"] for p in passages)).encode("utf-8")).hexdigest()
    return os.path.join(CACHE, h[:16] + ".npy")


# ---------------------------------------------------------------- index
class Index:
    def __init__(self, passages, encodeur=None):
        self.passages = passages
        self.bm25 = BM25([p["texte"] for p in passages])
        self._encodeur = encodeur
        self._emb = None

    @classmethod
    def depuis_corpus(cls, decoupage="symbole", dossier=CORPUS, encodeur=None):
        entrees = lire_corpus(dossier)
        if decoupage == "symbole":
            passages = decouper_par_symbole(entrees)
        elif decoupage == "fenetre":
            passages = decouper_par_fenetre(entrees)
        else:
            raise ValueError(f"découpage inconnu : {decoupage}")
        return cls(passages, encodeur)

    # -- dense
    def _embeddings(self):
        import numpy as np
        if self._emb is None:
            if self._encodeur is None:
                self._encodeur = EncodeurE5()
            chemin = _cle_cache(self.passages, getattr(self._encodeur, "nom", "?"))
            if os.path.exists(chemin):
                self._emb = np.load(chemin)
            else:
                self._emb = self._encodeur.encoder([p["texte"] for p in self.passages], "passage: ")
                os.makedirs(CACHE, exist_ok=True)
                np.save(chemin, self._emb)
        return self._emb

    def _classement_bm25(self, question):
        s = self.bm25.scores(question)
        return sorted(s, key=lambda i: -s[i]), s

    def _classement_dense(self, question):
        emb = self._embeddings()
        q = self._encodeur.encoder([question], "query: ")[0]
        s = emb @ q
        ordre = sorted(range(len(s)), key=lambda i: -s[i])
        return ordre, {i: float(s[i]) for i in ordre}

    def rechercher(self, question, k=5, methode="hybride"):
        if methode == "bm25":
            ordre, s = self._classement_bm25(question)
        elif methode == "dense":
            ordre, s = self._classement_dense(question)
        elif methode == "hybride":
            o1, _ = self._classement_bm25(question)
            o2, _ = self._classement_dense(question)
            s = defaultdict(float)
            for ordre_m in (o1, o2):
                for rang, i in enumerate(ordre_m, 1):
                    s[i] += 1 / (RRF_K + rang)
            ordre = sorted(s, key=lambda i: -s[i])
        else:
            raise ValueError(f"méthode inconnue : {methode}")
        return [dict(self.passages[i], score=round(float(s[i]), 6)) for i in ordre[:k]]
