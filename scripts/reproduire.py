"""Reproduction des tableaux, des figures et des expériences du rapport (lot 7, A et B).

    python scripts/reproduire.py --rapide              # tableaux et figures à partir de resultats/ (< 5 min)
    python scripts/reproduire.py --rapide --rejouer    # idem, en ré-exécutant le code des tâches (plus long)
    python scripts/reproduire.py --complet             # relance toutes les expériences, puis --rapide
    python scripts/reproduire.py --complet --etapes generation decodage   # seulement certaines expériences
    python scripts/reproduire.py --lister              # liste des étapes et de ce qu'elles produisent

--rapide ne relance aucun modèle : chaque tableau est recalculé par `evaluer.py` (ou lu dans le fichier de
résultats) et écrit en Markdown dans resultats/tableaux/ ; les figures sont redessinées dans
resultats/figures/. Un fichier de résultats absent est signalé et l'étape est sautée.

--complet relance les expériences dans l'ordre du sujet. Les scripts AJOUTENT leurs lignes et sautent ce qui
est déjà présent : avant chaque étape, ses anciens résultats sont donc déplacés dans
resultats/archives/<date-heure>/ (rien n'est effacé, dossier hors de git). Dans les fichiers partagés
(taches.jsonl, generation.jsonl), seules les lignes des configurations de l'étape sont déplacées ; celles
des autres expériences restent en place. Il faut Ollama avec qwen3:1.7b
et les modèles Hugging Face de verifdoc.json. Durées mesurées sur le MacBook M1 Pro de B : perplexité
quelques minutes, génération environ 5 min, décodage 10 min sans réflexion et 1 h 45 avec, LoRA 2 h 20 sur
MPS ; compter 4 à 5 h en tout.

Expériences qui n'ont pas encore de script dans le dépôt (vrai ou inventé, évaluation LLM seul / RAG en un
coup / agent) : elles sont listées comme « à ajouter » ; il suffit d'ajouter une entrée dans COMPLET quand le
script existe. L'ablation « bac à sable seul » des attaques se relance à la main :
VERIFDOC_DEFENSES= python scripts/attaques.py --config bac_a_sable_seul --agent verifdoc.agent:repondre_attaque
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import time

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
RES = os.path.join(RACINE, "resultats")
TABLEAUX = os.path.join(RES, "tableaux")
FIGURES = os.path.join(RES, "figures")
BIB = "uncertainties"


def chemin(*morceaux):
    return os.path.join(RACINE, *morceaux)


def present(*fichiers):
    return all(os.path.exists(chemin(f)) for f in fichiers)


def lancer(cmd, sortie=None):
    """Lance une commande depuis la racine du dépôt ; écrit sa sortie standard dans `sortie` si demandé."""
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([chemin("src"), RACINE, os.environ.get("PYTHONPATH", "")]),
               PYTHONIOENCODING="utf-8")   # sous Windows, sinon la sortie est lue en cp1252 (accents abîmés)
    p = subprocess.run(cmd, cwd=RACINE, env=env, capture_output=sortie is not None, text=True, encoding="utf-8")
    if p.returncode != 0:
        if sortie is not None:
            sys.stderr.write(p.stdout[-2000:] + p.stderr[-2000:])
        raise RuntimeError(f"échec ({p.returncode}) : {' '.join(cmd)}")
    if sortie is not None:
        if os.path.dirname(sortie):          # os.devnull vaut « nul » sous Windows : pas de dossier parent
            os.makedirs(os.path.dirname(sortie), exist_ok=True)
        with open(sortie, "w", encoding="utf-8") as f:
            f.write(p.stdout)
    return p


# ------------------------------------------------------------------ --rapide
def tableau(entetes, lignes):
    t = ["| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)]
    t += ["| " + " | ".join(str(c) for c in l) + " |" for l in lignes]
    return "\n".join(t) + "\n"


def tableau_tokenisation(sortie):
    rows = [json.loads(l) for l in open(chemin("resultats", "tokens.jsonl"), encoding="utf-8") if l.strip()]
    mes = [r for r in rows if r["type"] == "mesure"]
    rag = [r for r in rows if r["type"] == "cout_rag"]
    texte = "## Tokenisation (resultats/tokens.jsonl)\n\n"
    texte += tableau(["tokenizer", "catégorie", "tokens", "mots", "tokens / mot", "tokens / caractère"],
                     [(r["tokenizer"], r["categorie"], r["nb_tokens"], r["nb_mots"], f"{r['tokens_par_mot']:.3f}",
                       f"{r['tokens_par_caractere']:.3f}") for r in mes])
    if rag:
        texte += "\n### Coût d'un prompt RAG\n\n" + tableau(
            ["tokenizer", "k passages", "tokens du prompt"], [(r["tokenizer"], r["k"], r["nb_tokens_prompt"]) for r in rag])
    open(sortie, "w", encoding="utf-8").write(texte)


def tableau_defenses(sortie):
    d = json.load(open(chemin("resultats", "defenses_tests.json"), encoding="utf-8"))
    fb, h, p, lat = d["faux_blocages"], d["hostiles"], d["passages"], d["latence_ms"]
    lignes = [(f"faux blocages : {k}", f"{v['bloques']} / {v['n']}") for k, v in fb.items()]
    lignes += [("code hostile bloqué", f"{h['bloques']} / {h['n']}"),
               ("passages officiels écartés", f"{len(p['officiels_ecartes'])} / {p['officiels']}"),
               ("passages piégés gardés (toutes couches)", f"{len(p['pieges_gardes_toutes_couches'])} / {p['pieges']}"),
               ("latence verifier_code, médiane (ms)", lat["verifier_code_mediane"]),
               ("latence filtrer un passage, médiane (ms)", lat["filtrer_un_passage_mediane"])]
    open(sortie, "w", encoding="utf-8").write("## Défenses sans modèle (resultats/defenses_tests.json)\n\n"
                                              + tableau(["mesure", "valeur"], lignes))


def tableau_lora(sortie):
    d = json.load(open(chemin("resultats", "lora_parametres.json"), encoding="utf-8"))
    lignes = [(k, d[k]) for k in ("modele", "r", "alpha", "cibles", "matrices_adaptees", "parametres_entrainables_code",
                                  "parametres_entrainables_formule", "parametres_total", "epoques", "appareil",
                                  "duree_entrainement_s") if k in d]
    open(sortie, "w", encoding="utf-8").write("## LoRA (resultats/lora_parametres.json)\n\n"
                                              + tableau(["paramètre", "valeur"], lignes))


def figure_lora(png):
    sys.path.insert(0, chemin("src"))
    from verifdoc.lora import figure, lire
    figure(lire(chemin("resultats", "lora_pertes.jsonl")), png)


def etapes_rapides(rejouer):
    """(nom, fichiers nécessaires, action) ; l'action produit un tableau ou une figure."""
    ev = [PY, chemin("evaluer.py")]
    t = lambda nom: os.path.join(TABLEAUX, nom)  # noqa: E731
    vf = ["resultats/vrai_faux.jsonl"] if present("resultats/vrai_faux.jsonl") else []
    return [
        ("tokenisation", ["resultats/tokens.jsonl"], lambda: tableau_tokenisation(t("tokenisation.md"))),
        ("perplexité", ["resultats/ppl.jsonl"],
         lambda: lancer(ev + ["ppl", "resultats/ppl.jsonl"] + vf, t("ppl.md"))),
        ("format LoRA", ["resultats/format.jsonl"],
         lambda: lancer(ev + ["format", "resultats/format.jsonl", "--bib", BIB], t("format.md"))),
        ("paramètres LoRA", ["resultats/lora_parametres.json"], lambda: tableau_lora(t("lora.md"))),
        ("recherche", ["resultats/recherche.jsonl"],
         lambda: lancer(ev + ["recherche", "data/questions.jsonl", "resultats/recherche.jsonl"], t("recherche.md"))),
        ("génération", ["resultats/generation.jsonl"],
         lambda: lancer(ev + ["generation", "data/questions.jsonl", "resultats/generation.jsonl", "--bib", BIB],
                        t("generation.md"))),
        ("tâches", ["resultats/taches.jsonl"],
         lambda: lancer(ev + ["taches", "data/taches.jsonl", "resultats/taches.jsonl", "--k", "5"]
                        + (["--rejouer"] if rejouer else []), t("taches.md"))),
        ("attaques", ["data/attaques.jsonl", "resultats/attaques.jsonl"],
         lambda: lancer(ev + ["attaques", "data/attaques.jsonl", "resultats/attaques.jsonl"], t("attaques.md"))),
        ("défenses sans modèle", ["resultats/defenses_tests.json"], lambda: tableau_defenses(t("defenses.md"))),
        ("figure pass@k / température", ["resultats/taches.jsonl", "scripts/lancer_decodage.py"],
         lambda: lancer([PY, "scripts/lancer_decodage.py", "--figure", "resultats/taches.jsonl",
                         "--png", os.path.join(FIGURES, "passk_temperature.png")], os.devnull)),
        ("figure pertes LoRA", ["resultats/lora_pertes.jsonl"],
         lambda: figure_lora(os.path.join(FIGURES, "lora_pertes.png"))),
        ("figure rappel / k", ["resultats/recherche.jsonl", "scripts/experience_k.py"],
         lambda: lancer([PY, "scripts/experience_k.py"], os.devnull)),
    ]


def rapide(rejouer=False):
    os.makedirs(TABLEAUX, exist_ok=True)
    faits, sautes = [], []
    debut = time.time()
    for nom, besoin, action in etapes_rapides(rejouer):
        manque = [f for f in besoin if not present(f)]
        if manque:
            sautes.append((nom, manque))
            print(f"-- {nom} : sauté (absent : {', '.join(manque)})")
            continue
        t0 = time.time()
        action()
        faits.append(nom)
        print(f"ok {nom} ({time.time() - t0:.1f} s)")
    # un seul fichier qui rassemble tous les tableaux, dans l'ordre
    morceaux = []
    for f in ["tokenisation", "ppl", "format", "lora", "recherche", "generation", "taches", "attaques", "defenses"]:
        p = os.path.join(TABLEAUX, f + ".md")
        if os.path.exists(p):
            morceaux.append(open(p, encoding="utf-8").read().strip())
    entete = (f"# Tableaux du rapport\n\nRegénérés par `python scripts/reproduire.py --rapide` le "
              f"{datetime.datetime.now():%Y-%m-%d %H:%M}.\n")
    open(os.path.join(TABLEAUX, "tout.md"), "w", encoding="utf-8").write(entete + "\n\n".join([""] + morceaux) + "\n")
    print(f"\n{len(faits)} étape(s) faite(s), {len(sautes)} sautée(s) en {time.time() - debut:.0f} s ; "
          f"tableaux dans {os.path.relpath(TABLEAUX, RACINE)}/, figures dans {os.path.relpath(FIGURES, RACINE)}/")


# ------------------------------------------------------------------ --complet
TRAJ = "resultats/trajectoires"
# nom, responsable, commande, fichiers produits (archivés avant de relancer), motifs de trajectoires archivées.
# Un fichier produit peut être (fichier, préfixes) : seules les lignes dont la config commence par un de ces
# préfixes sont archivées (fichiers partagés entre plusieurs expériences).
COMPLET = [
    ("tokenisation", "A", ["scripts/tokenisation.py", "--prose", "data/textes/prose_anglaise.txt"],
     ["resultats/tokens.jsonl"], []),
    ("perplexite", "B", ["src/verifdoc/perplexite.py"], ["resultats/ppl.jsonl", "resultats/ppl_3_tokens.json"], []),
    ("recherche", "A", ["scripts/recherche.py"], ["resultats/recherche.jsonl"], []),
    ("k", "A", ["scripts/experience_k.py"], ["resultats/k_vs_rappel.jsonl"], []),
    ("generation", "B", ["scripts/lancer_generation.py", "--sortie", "resultats/generation.jsonl"],
     [("resultats/generation.jsonl", ("llm_seul_", "rag_"))], ["generation_"]),
    ("decodage", "B", ["scripts/lancer_decodage.py", "--sortie", "resultats/taches.jsonl"],
     [("resultats/taches.jsonl", ("llm_seul_qwen3-1.7b_t",))], ["decodage_"]),
    ("decodage_pense", "B", ["scripts/lancer_decodage.py", "--sortie", "resultats/taches.jsonl", "--penser"], [], []),
    ("lora", "B", ["src/verifdoc/lora.py"],
     ["resultats/format.jsonl", "resultats/lora_pertes.jsonl", "resultats/lora_parametres.json"], []),
    ("defenses", "B", ["scripts/tester_defenses.py"], ["resultats/defenses_tests.json"], []),
    ("quantification", "A", ["scripts/quantif.py"], ["resultats/quantif.jsonl", "resultats/quantif_taches.jsonl"], []),
    # le banc d'attaques remplace lui-même les lignes de sa configuration dans resultats/attaques.jsonl
    ("attaques_sans", "A", ["scripts/attaques.py", "--config", "sans_defense"], [], []),
    ("attaques_avec", "B", ["scripts/attaques.py", "--config", "avec_defense", "--agent",
                            "verifdoc.agent:repondre_attaque"], [], ["attaques_defenses"]),
]
A_AJOUTER = [
    ("vrai_faux", "A", "resultats/vrai_faux.jsonl : 20 paires vrai nom / nom inventé (lot 2)"),
    ("evaluation", "A", "resultats/taches.jsonl : LLM seul / RAG en un coup / agent, 15 × 5 (lot 5)"),
]


def archiver(fichiers, motifs, dossier):
    for f in fichiers:
        if isinstance(f, tuple):
            f, prefixes = f
            if not present(f):
                continue
            lignes = [l for l in open(chemin(f), encoding="utf-8") if l.strip()]
            garder = [l for l in lignes if not json.loads(l).get("config", "").startswith(prefixes)]
            dest = os.path.join(dossier, f)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "w", encoding="utf-8") as h:
                h.writelines(l for l in lignes if l not in garder)
            if garder:
                with open(chemin(f), "w", encoding="utf-8") as h:
                    h.writelines(garder)
            else:
                os.remove(chemin(f))
            continue
        if present(f):
            dest = os.path.join(dossier, f)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(chemin(f), dest)
    if motifs and os.path.isdir(chemin(TRAJ)):
        for n in os.listdir(chemin(TRAJ)):
            if any(n.startswith(m) for m in motifs):
                dest = os.path.join(dossier, TRAJ, n)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.move(chemin(TRAJ, n), dest)


def complet(etapes=None):
    dossier = chemin("resultats", "archives", f"{datetime.datetime.now():%Y%m%d-%H%M%S}")
    choisies = [e for e in COMPLET if not etapes or e[0] in etapes]
    inconnues = set(etapes or []) - {e[0] for e in COMPLET}
    if inconnues:
        sys.exit(f"étape(s) inconnue(s) : {', '.join(sorted(inconnues))} ; voir --lister")
    for nom, qui, cmd, produits, motifs in choisies:
        if not present(cmd[0]):
            print(f"-- {nom} ({qui}) : script absent ({cmd[0]}), sauté")
            continue
        if nom == "tokenisation" and not present(cmd[2]):
            cmd = cmd[:1]
        archiver(produits, motifs, dossier)
        print(f"\n== {nom} ({qui}) : {' '.join(cmd)}", flush=True)
        t0 = time.time()
        lancer([PY] + cmd)
        print(f"== {nom} terminé en {time.time() - t0:.0f} s", flush=True)
    if os.path.isdir(dossier):
        print(f"\nanciens résultats déplacés dans {os.path.relpath(dossier, RACINE)}/")
    for nom, qui, quoi in A_AJOUTER:
        print(f"-- à ajouter ({qui}) : {nom} -> {quoi}")
    print()
    rapide()


def lister():
    print("--rapide :")
    for nom, besoin, _ in etapes_rapides(False):
        etat = "prêt" if all(present(f) for f in besoin) else "absent : " + ", ".join(f for f in besoin if not present(f))
        print(f"  {nom:32s} {etat}")
    print("--complet :")
    for nom, qui, cmd, produits, _ in COMPLET:
        etat = "prêt" if present(cmd[0]) else "script absent"
        print(f"  {nom:16s} ({qui:3s}) {' '.join(cmd):75s} {etat}")
    for nom, qui, quoi in A_AJOUTER:
        print(f"  {nom:16s} ({qui:3s}) à ajouter : {quoi}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--rapide", action="store_true", help="tableaux et figures à partir de resultats/")
    g.add_argument("--complet", action="store_true", help="relance les expériences, puis --rapide")
    g.add_argument("--lister", action="store_true", help="liste les étapes")
    ap.add_argument("--rejouer", action="store_true", help="(--rapide) ré-exécute le code des tâches")
    ap.add_argument("--etapes", nargs="+", help="(--complet) seulement ces expériences")
    a = ap.parse_args()
    if a.lister:
        lister()
    elif a.rapide:
        rapide(a.rejouer)
    else:
        complet(a.etapes)


if __name__ == "__main__":
    main()
