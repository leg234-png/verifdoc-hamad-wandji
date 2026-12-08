"""LLM seul sur les tâches de code, en un appel (lot 3, membre B ; réutilisable au lot 5).

Le modèle reçoit l'énoncé (jamais les tests) et doit répondre par un seul bloc ```python``` contenant le
programme complet. Pas d'outil, pas de documentation : c'est la configuration « LLM seul ».
Option `passages` : pour la configuration « RAG en un coup » du lot 5 (A), les passages trouvés sont
ajoutés au message comme sources ; tout le reste est identique.

    import sys; sys.path.insert(0, "src")
    from verifdoc.decodage import generer_code
    r = generer_code(tache["enonce"], temperature=0.8, graine=3)
    r["code"], r["latence_s"], r["tokens_sortie"]

Mode « réflexion » de qwen3 coupé par défaut (`penser=False`), comme pour la génération et l'agent.
"""
import re
import time

from .agent import MODELE, _sans_reflexion, appeler_ollama

MAX_TOKENS = 1024

SYSTEME_CODE = """Tu écris du code Python qui utilise la bibliothèque uncertainties 3.2.3.
Réponds UNIQUEMENT par un bloc ```python``` contenant le programme complet : les imports et la définition
de la fonction demandée, sans exemple d'utilisation ni affichage."""


def extraire_code(texte):
    """Dernier bloc ```python``` complet ; à défaut, un bloc non fermé ; à défaut, le texte s'il ressemble
    à du code (commence par import/from/def)."""
    blocs = re.findall(r"```(?:python|py)?\s*\n(.*?)```", texte, flags=re.S)
    if blocs:
        return max(blocs, key=lambda b: ("def " in b, len(b))).strip()
    ouvert = re.search(r"```(?:python|py)?\s*\n(.*)$", texte, flags=re.S)
    if ouvert:
        return ouvert.group(1).strip()
    t = texte.strip()
    return t if re.match(r"(import|from|def)\s", t) else ""


def messages_code(enonce, passages=None):
    contenu = f"Énoncé : {enonce}"
    if passages:
        sources = "\n\n".join(f"[{p['id']}]\n{p['texte'].strip()}" for p in passages)
        contenu = f"Documentation utile :\n\n{sources}\n\n{contenu}"
    return [{"role": "system", "content": SYSTEME_CODE}, {"role": "user", "content": contenu}]


def generer_code(enonce, modele=MODELE, temperature=0.0, graine=0, penser=False, passages=None,
                 max_tokens=MAX_TOKENS):
    t0 = time.perf_counter()
    rep = appeler_ollama(messages_code(enonce, passages), modele=modele, temperature=temperature, graine=graine,
                         penser=penser, max_tokens=max_tokens * (3 if penser else 1))
    brut = _sans_reflexion(rep.get("message", {}).get("content", ""))
    duree = rep.get("eval_duration") or 0
    return {"code": extraire_code(brut), "brut": brut, "latence_s": round(time.perf_counter() - t0, 3),
            "tokens_prompt": rep.get("prompt_eval_count"), "tokens_sortie": rep.get("eval_count"),
            "debit_tok_s": round(rep["eval_count"] / (duree / 1e9), 2) if duree and rep.get("eval_count") else None}
