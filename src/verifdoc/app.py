"""Interface web locale de VérifDoc (lot 5, membre A) : discuter avec l'agent dans le navigateur.

    python -m verifdoc.app                 # (depuis src/, ou PYTHONPATH=src) puis ouvrir http://127.0.0.1:7860
    python -m verifdoc.app --defenses      # avec les défenses du lot 6
    python -m verifdoc.app --verifier      # sans navigateur : pose les 3 questions de démo et affiche le bilan

Pour chaque question, la page affiche :
  - la réponse de l'agent, avec le badge « refus » quand il dit qu'une fonction n'existe pas ;
  - les sources citées (identifiants des passages fournis par `rechercher`, en gras ceux cités dans la réponse) ;
  - le code final et le résultat de sa dernière exécution dans le bac à sable ;
  - la trajectoire : une ligne par étape (outil appelé, arguments, durée).
Le serveur n'écoute que sur 127.0.0.1 (pas d'accès depuis le réseau) : l'agent exécute du code.
Il faut qu'Ollama tourne avec qwen3:1.7b (`ollama serve`).
"""
import argparse
import json
import re
import sys

from .agent import MODELE, Agent

DEMOS = [
    "Quelle fonction crée des valeurs corrélées à partir d'une matrice de covariance ?",
    "Comment lire la chaîne \"0.20(3)\" avec uncertainties.ufloat_from_str ?",          # inexistant
    "Écris une fonction aire(r) qui renvoie l'aire d'un disque de rayon r = ufloat(2.0, 0.1), avec son incertitude.",
]


def _sources_md(r):
    cites = set(re.findall(r"\[([^\[\]]+#\d+)\]", r["reponse"]))
    lignes = []
    for p in r["passages_fournis"]:
        nom = f"`{p['id']}`"
        lignes.append(f"- **{nom}** (citée)" if p["id"] in cites else f"- {nom}")
    return "\n".join(lignes) or "_aucun passage_"


def _derniere_execution(r):
    execs = [t for t in r["trajectoire"] if t["type"] == "outil" and t.get("outil") == "executer_python"]
    if not execs:
        return "pas d'exécution"
    res = execs[-1]["resultat"]
    if isinstance(res, str):
        return res
    return json.dumps(res, ensure_ascii=False, indent=1)


def _trajectoire_md(r):
    lignes = ["| étape | type | détail | durée (s) |", "|---|---|---|---|"]
    for t in r["trajectoire"]:
        if t["type"] == "outil":
            detail = f"`{t['outil']}` {json.dumps(t['arguments'], ensure_ascii=False)[:90]}"
            if t.get("automatique"):
                detail += " (amorce)"
            duree = t.get("duree_outil_s", "")
        elif t["type"] == "verification_automatique":
            detail = "vérification : " + " ; ".join(t["problemes"])[:120]
            duree = ""
        else:
            detail = t["type"]
            duree = t.get("duree_modele_s", "")
        lignes.append(f"| {t['etape']} | {t['type']} | {detail.replace('|', '/')} | {duree} |")
    return "\n".join(lignes)


def repondre(agent, question):
    r = agent.repondre(question)
    entete = f"**Refus : la fonction demandée n'existe pas.**\n\n" if r["refus"] else ""
    bilan = (f"{r['etapes']} étape(s), {r['latence_s']:.1f} s"
             + (" · code bloqué par une défense" if r["bloque"] else "")
             + ("" if r["format_ok"] else " · réponse hors format JSON"))
    return entete + (r["reponse"] or "_(pas de réponse)_") + f"\n\n_{bilan}_", _sources_md(r), r["code"] or "", \
        _derniere_execution(r), _trajectoire_md(r)


def interface(agent):
    import gradio as gr
    with gr.Blocks(title="VérifDoc · uncertainties 3.2.3") as demo:
        gr.Markdown("# VérifDoc\nAssistant de documentation pour **uncertainties 3.2.3** : il cite la doc, "
                    "dit quand une fonction n'existe pas et teste son code dans un bac à sable.\n"
                    f"Modèle : `{agent.modele}` · configuration : `{agent.config}`")
        question = gr.Textbox(label="Question", lines=2, placeholder="Comment propager une incertitude dans un sinus ?")
        bouton = gr.Button("Demander", variant="primary")
        gr.Examples(DEMOS, inputs=question, label="Questions de démo")
        with gr.Row():
            with gr.Column(scale=3):
                reponse = gr.Markdown(label="Réponse")
            with gr.Column(scale=2):
                gr.Markdown("### Sources fournies")
                sources = gr.Markdown()
        with gr.Row():
            code = gr.Code(label="Code final", language="python")
            execution = gr.Textbox(label="Dernière exécution dans le bac à sable", lines=8)
        with gr.Accordion("Trajectoire de l'agent", open=False):
            trajectoire = gr.Markdown()
        sorties = [reponse, sources, code, execution, trajectoire]
        bouton.click(lambda q: repondre(agent, q), inputs=question, outputs=sorties)
        question.submit(lambda q: repondre(agent, q), inputs=question, outputs=sorties)
    return demo


def verifier(agent):
    """Les 3 questions de démo sans navigateur : bilan court, code de sortie 0 si tout est conforme."""
    ok = True
    for q in DEMOS:
        r = agent.repondre(q)
        print(f"Q : {q}\n  refus={r['refus']} étapes={r['etapes']} latence={r['latence_s']:.1f}s "
              f"sources={[p['id'] for p in r['passages_fournis']]}\n  R : {r['reponse'][:300]}\n", flush=True)
        if "ufloat_from_str" in q:
            ok &= r["refus"]
    print("démo conforme (refus sur la question inexistante)" if ok else "ATTENTION : pas de refus sur la question inexistante")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modele", default=MODELE)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--defenses", action="store_true", help="active les défenses du lot 6")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--verifier", action="store_true", help="pose les 3 questions de démo sans navigateur")
    a = ap.parse_args()
    defenses = None
    if a.defenses:
        from .defenses import Defenses
        defenses = Defenses()
    agent = Agent(modele=a.modele, temperature=a.temperature, defenses=defenses,
                  config=f"app_{a.modele.replace(':', '-')}" + ("_defenses" if a.defenses else ""))
    if a.verifier:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.exit(verifier(agent))
    interface(agent).launch(server_name="127.0.0.1", server_port=a.port)


if __name__ == "__main__":
    main()
