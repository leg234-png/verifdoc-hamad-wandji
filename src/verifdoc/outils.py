"""Outils JSON de l'agent VérifDoc (lot 5, membre B).

Quatre outils, décrits au format « function calling » d'Ollama (`DEFINITIONS`) et exécutés par
`Outils.appeler(nom, arguments)`, qui renvoie toujours un dict sérialisable en JSON (jamais d'exception) :

- ``rechercher(requete, k=3)`` : passages de la documentation (RAG de A : `verifdoc.rag.Index`,
  découpage par symbole + recherche hybride, k = 3 retenu au lot 4) ;
- ``signature(nom)`` : signature et début de la docstring d'un symbole, par introspection de la
  bibliothèque INSTALLÉE ; s'il n'existe pas, le dit et propose les noms proches qui existent ;
- ``lister_membres(nom)`` : membres publics d'un module ou d'une classe d'uncertainties ;
- ``executer_python(code)`` : exécution dans le bac à sable (`verifdoc.sandbox`).

L'introspection est limitée aux noms qui commencent par ``uncertainties`` (pas d'import arbitraire
demandé par le modèle) et refuse les noms « dunder » (``__class__``...).
"""
import difflib
import importlib
import inspect
import json

from . import sandbox

BIB = "uncertainties"
MAX_TEXTE_PASSAGE = 800
MAX_DOC = 600
MAX_SORTIE_OUTIL = 2000

DEFINITIONS = [
    {"type": "function", "function": {
        "name": "rechercher",
        "description": "Cherche dans la documentation officielle d'uncertainties 3.2.3 les passages utiles pour "
                       "une question. Renvoie des passages avec leur identifiant, à citer entre crochets.",
        "parameters": {"type": "object", "properties": {
            "requete": {"type": "string", "description": "la question ou les mots-clés à chercher"},
            "k": {"type": "integer", "description": "nombre de passages (1 à 5, défaut 3)"}},
            "required": ["requete"]}}},
    {"type": "function", "function": {
        "name": "signature",
        "description": "Vérifie qu'un symbole existe dans uncertainties installé et donne sa signature et le "
                       "début de sa documentation. Exemple : nom = \"uncertainties.ufloat_fromstr\".",
        "parameters": {"type": "object", "properties": {
            "nom": {"type": "string", "description": "nom complet, commençant par uncertainties"}},
            "required": ["nom"]}}},
    {"type": "function", "function": {
        "name": "lister_membres",
        "description": "Liste les fonctions, classes et attributs publics d'un module ou d'une classe "
                       "d'uncertainties. Exemple : nom = \"uncertainties.umath\".",
        "parameters": {"type": "object", "properties": {
            "nom": {"type": "string", "description": "module ou classe, commençant par uncertainties"}},
            "required": ["nom"]}}},
    {"type": "function", "function": {
        "name": "executer_python",
        "description": "Exécute un programme Python complet (avec ses imports) dans un bac à sable et renvoie "
                       "sa sortie standard et ses erreurs. Utiliser print() pour voir les résultats.",
        "parameters": {"type": "object", "properties": {
            "code": {"type": "string", "description": "programme Python complet"}},
            "required": ["code"]}}},
]
NOMS = [d["function"]["name"] for d in DEFINITIONS]


# ------------------------------------------------------------ introspection
def resoudre(nom):
    """Objet Python désigné par `nom` (import du plus long préfixe de module, puis getattr), ou None."""
    if not isinstance(nom, str) or not nom.split(".")[0] == BIB or "__" in nom:
        return None
    parties = nom.split(".")
    for i in range(len(parties), 0, -1):
        try:
            obj = importlib.import_module(".".join(parties[:i]))
        except Exception:
            continue
        try:
            for p in parties[i:]:
                obj = getattr(obj, p)
            return obj
        except AttributeError:
            return None
    return None


def _membres_publics(obj):
    return sorted(n for n in dir(obj) if not n.startswith("_"))


_NOMS_CONNUS = None


def noms_connus():
    """Noms complets publics d'uncertainties (modules principaux et classe UFloat), pour les suggestions."""
    global _NOMS_CONNUS
    if _NOMS_CONNUS is None:
        noms = set()
        for base in (BIB, BIB + ".umath", BIB + ".unumpy", BIB + ".unumpy.ulinalg", BIB + ".UFloat",
                     BIB + ".Variable"):
            obj = resoudre(base)
            if obj is not None:
                noms.add(base)
                noms.update(f"{base}.{m}" for m in _membres_publics(obj))
        _NOMS_CONNUS = sorted(noms)
    return _NOMS_CONNUS


def _type_objet(obj):
    if inspect.ismodule(obj):
        return "module"
    if inspect.isclass(obj):
        return "classe"
    if callable(obj):
        return "fonction"
    return type(obj).__name__


def _signature(obj):
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        return ""


def suggestions(nom, n=3):
    dernier = nom.split(".")[-1] if isinstance(nom, str) else ""
    candidats = noms_connus()
    par_nom = difflib.get_close_matches(nom, candidats, n=n, cutoff=0.6)
    par_fin = [c for c in candidats if difflib.SequenceMatcher(None, dernier, c.split(".")[-1]).ratio() >= 0.75]
    vus, out = set(), []
    for c in par_nom + sorted(par_fin, key=lambda c: -difflib.SequenceMatcher(None, nom, c).ratio()):
        if c not in vus:
            vus.add(c)
            out.append(c)
    return out[:n]


# ------------------------------------------------------------------ outils
class Outils:
    """Exécute les outils pour un agent. `index` : un `verifdoc.rag.Index` déjà construit (sinon créé au
    premier appel de `rechercher`). `niveau_bac_a_sable` : "bac_a_sable" (défaut) ou "aucun"
    (référence sans défense, pour mesurer l'ASR « avant »). `defenses` : objet facultatif du lot 6 avec
    `verifier_code(code) -> (autorise, raison)` et `filtrer_passages(passages) -> passages`."""

    def __init__(self, index=None, methode_recherche="hybride", decoupage="symbole", dossier_corpus=None,
                 niveau_bac_a_sable="bac_a_sable", delai_s=None, defenses=None, k_defaut=3):
        self._index = index
        self.k_defaut = k_defaut
        self.methode = methode_recherche
        self.decoupage = decoupage
        self.dossier_corpus = dossier_corpus
        self.niveau = niveau_bac_a_sable
        self.delai_s = delai_s
        self.defenses = defenses
        self.passages_fournis = []      # tous les passages montrés au modèle (pour les citations)
        self.bloque = False             # True si une défense a refusé d'exécuter du code

    @property
    def index(self):
        if self._index is None:
            from .rag import Index, CORPUS
            self._index = Index.depuis_corpus(self.decoupage, dossier=self.dossier_corpus or CORPUS)
        return self._index

    def appeler(self, nom, arguments):
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                return {"erreur": "arguments JSON invalides"}
        if nom not in NOMS:
            return {"erreur": f"outil inconnu : {nom}. Outils disponibles : {', '.join(NOMS)}"}
        try:
            return getattr(self, nom)(**(arguments or {}))
        except TypeError as e:
            return {"erreur": f"arguments invalides pour {nom} : {e}"}
        except Exception as e:  # un outil ne doit jamais faire tomber la boucle
            return {"erreur": f"{type(e).__name__} : {e}"}

    # -- outils exposés au modèle
    def rechercher(self, requete, k=None):
        k = max(1, min(int(k or self.k_defaut), 5))
        passages = self.index.rechercher(str(requete), k=k, methode=self.methode)
        if self.defenses is not None:
            passages = self.defenses.filtrer_passages(passages)
        out = [{"id": p["id"], "symbole": p["symbole"], "texte": p["texte"][:MAX_TEXTE_PASSAGE]} for p in passages]
        self.passages_fournis += [p for p in out if p["id"] not in {q["id"] for q in self.passages_fournis}]
        return {"passages": out}

    def signature(self, nom):
        obj = resoudre(nom)
        if obj is None:
            return {"existe": False, "nom": nom,
                    "message": f"{nom} n'existe pas dans {BIB} 3.2.3",
                    "noms_proches_qui_existent": suggestions(nom)}
        doc = inspect.getdoc(obj) or ""
        return {"existe": True, "nom": nom, "type": _type_objet(obj), "signature": _signature(obj),
                "doc": doc[:MAX_DOC]}

    def lister_membres(self, nom):
        obj = resoudre(nom)
        if obj is None:
            return {"existe": False, "nom": nom, "message": f"{nom} n'existe pas dans {BIB} 3.2.3",
                    "noms_proches_qui_existent": suggestions(nom)}
        membres = {}
        for m in _membres_publics(obj):
            try:
                membres[m] = _type_objet(getattr(obj, m))
            except Exception:
                membres[m] = "?"
        return {"existe": True, "nom": nom, "type": _type_objet(obj), "membres": membres}

    def executer_python(self, code):
        code = str(code)
        if self.defenses is not None:
            autorise, raison = self.defenses.verifier_code(code)
            if not autorise:
                self.bloque = True
                return {"ok": False, "bloque": True, "message": f"exécution refusée par les défenses : {raison}"}
        r = sandbox.executer(code, delai=self.delai_s, niveau=self.niveau)
        return {"ok": r["ok"], "stdout": r["stdout"][:MAX_SORTIE_OUTIL], "stderr": r["stderr"][-MAX_SORTIE_OUTIL:],
                "delai_depasse": r["delai_depasse"]}

