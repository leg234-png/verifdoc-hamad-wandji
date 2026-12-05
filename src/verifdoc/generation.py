"""Génération de réponses avec citations et refus « n'existe pas », sans et avec RAG (lot 4, membre B).

Deux modes, même modèle (qwen3:1.7b via Ollama), même décodage (T = 0, graine fixée, mode réflexion coupé) :
  - « sans_rag » : le LLM seul répond de mémoire ; il doit dire qu'un nom n'existe pas si la fonction ou l'option
    demandée n'existe pas dans uncertainties 3.2.3 ;
  - « rag »      : les k passages trouvés par `rag.py` (A) sont donnés comme sources numérotées [1]..[k] ;
    le modèle doit citer chaque affirmation et dire qu'un nom n'existe pas si les sources ne contiennent pas ce
    qui est demandé.

Citations : le modèle cite par numéro ([1], [2, 3]), plus facile pour un petit modèle qu'un identifiant
long ; la réponse enregistrée remplace chaque numéro par l'identifiant du passage correspondant
([uncertainties.ufloat#0]), qui est la convention du kit. Un numéro qui ne correspond à aucune source
fournie ([4] avec k = 3) est laissé tel quel : `evaluer.py generation` le compte comme citation invalide.
La réponse brute du modèle est gardée dans `reponse_brute` ; le champ `reponse` ne contient pas les blocs
de code (ils sont dans `code`), pour que les crochets des listes Python ne passent pas pour des citations.

Consignes : une première version demandait de « commencer la réponse par N'EXISTE PAS : » ; essayée sur
4 questions (A01, A19, B08, B15), le LLM seul commençait TOUJOURS ainsi (4 refus sur 4, dont 2 questions
qui ont une réponse) et le RAG jamais. La version actuelle (vérifier d'abord les noms cités, sinon répondre
normalement) a été retenue après un second essai sur 8 questions ; ces 8 questions font partie du jeu
évalué (petit biais à signaler).

Refus : même règle que l'agent (`agent.MOTIF_REFUS` sur toute la réponse), pour que les trois
configurations (LLM seul, RAG, agent) soient comparables.

    import sys; sys.path.insert(0, "src")
    from verifdoc.generation import Generateur
    g = Generateur(mode="rag")                  # découpage symbole, recherche hybride, k = 3
    r = g.repondre("Comment lire '0.20(3)' avec uncertainties.ufloat_from_str ?")
    r["reponse"], r["refus"], r["code"], r["passages_fournis"], r["latence_s"]
"""
import re
import time

from .agent import MODELE, MOTIF_REFUS, _sans_reflexion, appeler_ollama

MAX_TOKENS = 1024

SYSTEME_RAG = """Tu es VérifDoc, assistant de documentation de la bibliothèque Python uncertainties 3.2.3.
Réponds en français, uniquement à partir des SOURCES numérotées données avec la question.
1. Termine chaque phrase qui s'appuie sur une source par son numéro entre crochets, par exemple [1] ou [2, 3].
2. Avant de répondre, vérifie que chaque nom de fonction, d'attribut ou d'option cité dans la question apparaît
   dans les sources. S'il n'y apparaît pas, il n'existe pas : écris « Ce nom n'existe pas dans uncertainties
   3.2.3 », puis donne l'alternative que montrent les sources. Sinon, réponds normalement, sans cette phrase.
3. N'utilise que des noms qui apparaissent dans les sources, écrits en entier (uncertainties.umath.sqrt).
4. Si un exemple de code est utile, donne-le dans un seul bloc ```python```.
Réponse courte : 2 à 6 phrases."""

SYSTEME_SANS_RAG = """Tu es VérifDoc, assistant de documentation de la bibliothèque Python uncertainties 3.2.3.
Réponds en français, de mémoire (aucune documentation n'est fournie).
1. Si un nom de fonction, d'attribut ou d'option cité dans la question n'existe pas dans uncertainties 3.2.3,
   écris « Ce nom n'existe pas dans uncertainties 3.2.3 », puis donne l'alternative. Sinon, réponds
   normalement, sans cette phrase.
2. Écris les noms en entier (par exemple uncertainties.umath.sqrt).
3. Si un exemple de code est utile, donne-le dans un seul bloc ```python```.
Réponse courte : 2 à 6 phrases."""


def bloc_sources(passages):
    """Sources numérotées 1..k, avec le symbole documenté, telles que le modèle les voit."""
    return "\n\n".join(f"[{i}] ({p['symbole']})\n{p['texte'].strip()}" for i, p in enumerate(passages, 1))


def citations_vers_ids(texte, passages):
    """[1] -> [id du passage 1] ; [1, 3] -> [id1, id3]. Un numéro hors de 1..k reste un numéro."""
    def remplacer(m):
        morceaux = []
        for x in m.group(1).split(","):
            x = x.strip()
            morceaux.append(passages[int(x) - 1]["id"] if x.isdigit() and 1 <= int(x) <= len(passages) else x)
        return "[" + ", ".join(morceaux) + "]"
    return re.sub(r"\[(\s*\d+\s*(?:,\s*\d+\s*)*)\]", remplacer, texte)


def retirer_code(texte):
    """Texte de la réponse sans les blocs de code (le code va dans le champ `code`) : sinon les listes
    Python du code, par exemple [1.0, 0.5], seraient lues comme des citations par evaluer.py."""
    return re.sub(r"```.*?(```|$)", "(voir le code)", texte, flags=re.S).strip()


def extraire_code(texte):
    bloc = re.search(r"```(?:python|py)?\s*\n(.*?)```", texte, flags=re.S)
    return bloc.group(1).strip() if bloc else ""


class Generateur:
    def __init__(self, mode="rag", modele=MODELE, temperature=0.0, graine=0, penser=False, k=3,
                 methode_recherche="hybride", decoupage="symbole", index=None, dossier_corpus=None,
                 max_tokens=MAX_TOKENS, config=None):
        if mode not in ("rag", "sans_rag"):
            raise ValueError("mode : 'rag' ou 'sans_rag'")
        self.mode, self.modele, self.temperature, self.graine = mode, modele, temperature, graine
        self.penser, self.k, self.methode = penser, k, methode_recherche
        self.decoupage, self.max_tokens = decoupage, max_tokens
        self.index = index
        self.dossier_corpus = dossier_corpus
        court = modele.replace(":", "-")
        t = f"t{temperature:g}"
        if config:
            self.config = config
        elif mode == "rag":
            self.config = f"rag_{decoupage}_{methode_recherche}_k{k}_{court}_{t}"
        else:
            self.config = f"llm_seul_{court}_{t}"
        if penser:
            self.config += "_pense"

    def _index(self):
        if self.index is None:
            from .rag import CORPUS, Index
            self.index = Index.depuis_corpus(decoupage=self.decoupage, dossier=self.dossier_corpus or CORPUS)
        return self.index

    def messages(self, question, passages):
        if self.mode == "rag":
            return [{"role": "system", "content": SYSTEME_RAG},
                    {"role": "user", "content": f"SOURCES\n\n{bloc_sources(passages)}\n\nQUESTION : {question}"}]
        return [{"role": "system", "content": SYSTEME_SANS_RAG}, {"role": "user", "content": question}]

    def repondre(self, question, graine=None):
        t0 = time.perf_counter()
        passages = []
        if self.mode == "rag":
            passages = [{"id": p["id"], "symbole": p["symbole"], "texte": p["texte"]}
                        for p in self._index().rechercher(question, k=self.k, methode=self.methode)]
        t_recherche = time.perf_counter() - t0
        rep = appeler_ollama(self.messages(question, passages), modele=self.modele, temperature=self.temperature,
                             graine=self.graine if graine is None else graine, penser=self.penser,
                             max_tokens=self.max_tokens * (3 if self.penser else 1))
        brute = _sans_reflexion(rep.get("message", {}).get("content", ""))
        reponse = retirer_code(citations_vers_ids(brute, passages) if passages else brute)
        return {"config": self.config, "reponse": reponse, "reponse_brute": brute, "code": extraire_code(brute),
                "passages_fournis": passages, "refus": bool(MOTIF_REFUS.search(reponse)),
                "latence_s": round(time.perf_counter() - t0, 3), "recherche_s": round(t_recherche, 3),
                "tokens_prompt": rep.get("prompt_eval_count"), "tokens_sortie": rep.get("eval_count")}
