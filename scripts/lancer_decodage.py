"""Décodage du LLM seul sur les 15 tâches : 5 essais × plusieurs températures (lot 3, B).

    python scripts/lancer_decodage.py --sortie resultats/taches.jsonl                      # T = 0 ; 0,4 ; 0,8 ; 1,2
    python scripts/lancer_decodage.py --temperatures 0.8 --essais 2 --ids TB01 --sortie /tmp/essai.jsonl
    python scripts/lancer_decodage.py --figure resultats/taches.jsonl                     # figure seule

Une ligne par essai au format du kit {tid, config, essai, code, reussi, etapes, latence_s, bloque} ;
config = llm_seul_<modèle>_t<T>, étapes = 1 (un seul appel), bloque = false (pas de défense).
`reussi` est calculé avec les tests cachés (`evaluer.executer_test`, délai 20 s), comme `--rejouer`.
L'essai n utilise la graine n : à T = 0 les 5 essais sont identiques (décodage glouton), à T > 0 ils
diffèrent. Une (tid, config, essai) déjà présente n'est pas relancée (reprise possible).
Sorties brutes, débit et tokens : resultats/trajectoires/decodage_<config>.jsonl.
Figure : resultats/figures/passk_temperature.png (pass@1 et pass@5 moyens sur les 15 tâches, estimateur
non biaisé de `evaluer.py`).
"""
import argparse
import json
import os
import platform
import sys
from collections import defaultdict

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402
from verifdoc.agent import MODELE  # noqa: E402
from verifdoc.decodage import generer_code  # noqa: E402


def ajouter(chemin, ligne):
    os.makedirs(os.path.dirname(os.path.abspath(chemin)), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def nom_config(modele, t, penser=False):
    return f"llm_seul_{modele.replace(':', '-')}_t{t:g}" + ("_pense" if penser else "")


def figure(fichier, sortie_png, k=5, prefixe="llm_seul_"):
    """pass@1 et pass@k moyens en fonction de T ; une série par variante (sans / avec réflexion)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    par = defaultdict(lambda: defaultdict(list))
    for r in evaluer.lire_jsonl(fichier):
        if r["config"].startswith(prefixe) and "_t" in r["config"]:
            par[r["config"]][r["tid"]].append(bool(r["reussi"]))
    series = defaultdict(list)
    for conf, d in par.items():
        base, _, reste = conf.rpartition("_t")
        t_txt, _, variante = reste.partition("_")
        try:
            t = float(t_txt)
        except ValueError:
            continue
        p1 = evaluer.moyenne([sum(v) / len(v) for v in d.values()])
        pk = evaluer.moyenne([evaluer.pass_at_k(len(v), sum(v), k) for v in d.values()])
        series[variante or "sans réflexion"].append((t, p1, pk, len(d)))
    if not series:
        print("aucune configuration llm_seul_* trouvée")
        return
    fig, ax = plt.subplots(figsize=(5.8, 3.8), dpi=150)
    haut = 0.3
    for variante, points in sorted(series.items()):
        points.sort()
        nom = "réflexion" if variante == "pense" else variante
        ts = [p[0] for p in points]
        ligne, = ax.plot(ts, [p[1] for p in points], "o-", label=f"pass@1 ({nom})")
        ax.plot(ts, [p[2] for p in points], "s--", color=ligne.get_color(), label=f"pass@{k} ({nom})")
        haut = max(haut, max(max(p[1], p[2]) for p in points) + 0.1)
        for t, p1, pk, n in points:
            print(f"{nom} · T = {t:g} : pass@1 = {p1:.3f}, pass@{k} = {pk:.3f} ({n} tâches)")
    ax.set_xlabel("température")
    ax.set_ylabel("taux moyen sur les 15 tâches")
    ax.set_title("LLM seul qwen3:1.7b, 5 essais par tâche")
    ax.set_ylim(-0.02, min(1.02, haut))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    os.makedirs(os.path.dirname(sortie_png), exist_ok=True)
    fig.savefig(sortie_png)
    print(f"figure : {sortie_png}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sortie", help="fichier de résultats (ajout)")
    ap.add_argument("--temperatures", nargs="+", type=float, default=[0.0, 0.4, 0.8, 1.2])
    ap.add_argument("--essais", type=int, default=5)
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--modele", default=MODELE)
    ap.add_argument("--penser", action="store_true")
    ap.add_argument("--trajectoires", default=os.path.join(RACINE, "resultats", "trajectoires"))
    ap.add_argument("--figure", metavar="FICHIER", help="trace seulement la figure à partir de ce fichier")
    ap.add_argument("--png", default=os.path.join(RACINE, "resultats", "figures", "passk_temperature.png"))
    a = ap.parse_args()
    if a.figure:
        figure(a.figure, a.png)
        return
    if not a.sortie:
        ap.error("--sortie est obligatoire (ou --figure)")

    taches = [t for t in evaluer.lire_jsonl(os.path.join(RACINE, "data", "taches.jsonl")) if not a.ids or t["id"] in a.ids]
    deja = set()
    if os.path.exists(a.sortie):
        deja = {(r["tid"], r["config"], r.get("essai")) for r in evaluer.lire_jsonl(a.sortie)}
    machine = f"{platform.machine()} {platform.system()} {platform.release()}"
    for t in a.temperatures:
        conf = nom_config(a.modele, t, a.penser)
        traj = os.path.join(a.trajectoires, f"decodage_{conf}.jsonl")
        ok_total = n_total = 0
        for tache in taches:
            for essai in range(1, a.essais + 1):
                if (tache["id"], conf, essai) in deja:
                    continue
                r = generer_code(tache["enonce"], modele=a.modele, temperature=t, graine=essai, penser=a.penser)
                ok = bool(r["code"]) and evaluer.executer_test(r["code"], tache["tests"], 20)
                ok_total += ok
                n_total += 1
                ajouter(a.sortie, {"tid": tache["id"], "config": conf, "essai": essai, "code": r["code"],
                                   "reussi": ok, "etapes": 1, "latence_s": r["latence_s"], "bloque": False})
                ajouter(traj, {"tid": tache["id"], "config": conf, "essai": essai, "graine": essai, "temperature": t,
                               "machine": machine, "reussi": ok, **r})
                print(f"{conf} {tache['id']} essai {essai} : {'réussi' if ok else 'échoué'} ({r['latence_s']:.1f} s)",
                      flush=True)
        print(f"== {conf} : {ok_total}/{n_total} essais réussis\n", flush=True)
    figure(a.sortie, a.png)


if __name__ == "__main__":
    main()
