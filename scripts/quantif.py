"""Lot 3 (membre A) : quantification Q4_K_M contre Q8_0 de qwen3:1.7b (Ollama).

    ollama pull qwen3:1.7b-q4_K_M
    ollama pull qwen3:1.7b-q8_0
    python scripts/quantif.py                       # tout : calcul à la main, débit, mémoire, pass@1
    python scripts/quantif.py --sans-taches         # seulement débit / latence / mémoire (~5 min)

Mesures, pour chaque quantification :
  - taille du fichier (Ollama /api/tags) et mémoire occupée une fois chargé (/api/ps, champ size) ;
  - débit de génération (tokens/s, eval_count / eval_duration), débit de lecture du prompt,
    latence du premier token (chargement + lecture du prompt) et latence totale, sur 5 prompts x 3 ;
  - pass@1 sur data/taches.jsonl (code généré, testé comme `evaluer.py taches --rejouer`).

Calcul à la main (avant la mesure, mêmes formules que dans le rapport) :
  - taille     = nb_paramètres x bits_par_poids / 8  (Q4_K_M ≈ 4,85 bits/poids, Q8_0 = 8,5 bits/poids :
                 blocs de 32 poids + une échelle fp16, soit 34 octets pour 32 poids) ;
  - mémoire    = taille + cache KV (2 x couches x têtes_KV x dim_tête x contexte x 2 octets en fp16) ;
  - débit      = bande passante mémoire / taille (la génération lit tous les poids à chaque token : elle
                 est limitée par la mémoire, pas par le calcul). Ollama charge qwen3:1.7b à 100 % sur le GPU
                 (`ollama ps`) : c'est donc la bande passante de la VRAM qui compte, pas celle de la RAM.
                 B_GPU = 2 x horloge mémoire max (nvidia-smi, GDDR6 : 2 transferts par cycle) x largeur du
                 bus / 8 ; RTX 3050 Laptop 6 Go : 2 x 5 501 MHz x 96 bits / 8 ≈ 132 Go/s (`--bus-gpu`,
                 `--bande-passante-gpu` pour une autre carte). Sans GPU NVIDIA, on garde la bande passante
                 RAM mesurée par copie numpy (enregistrée dans tous les cas, pour comparaison) ;
  - rapport des débits Q4/Q8 = taille_Q8 / taille_Q4 (indépendant de la machine).
Écart relatif calcul/mesure affiché pour chaque grandeur (critère du plan : < 30 %).

Sorties : resultats/quantif.jsonl (calculs, mesures, résumé) et resultats/quantif_taches.jsonl
(un essai par ligne, format de `evaluer.py taches`, rejouable avec --rejouer).
"""
import argparse
import json
import os
import platform
import re
import statistics
import sys
import time
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402

MODELES = {"Q4_K_M": "qwen3:1.7b-q4_K_M", "Q8_0": "qwen3:1.7b-q8_0"}
BITS_PAR_POIDS = {"Q4_K_M": 4.85, "Q8_0": 8.5}
CONTEXTE = 4096
# Qwen3-1.7B (config.json du modèle) si /api/show ne donne pas l'information
DEFAUT_ARCHI = {"parametres": 2.03e9, "couches": 28, "tetes_kv": 8, "dim_tete": 128}
PROMPTS = [
    "Explique en trois phrases ce que fait la bibliothèque Python uncertainties.",
    "Écris une fonction Python qui calcule la moyenne et l'écart-type d'une liste de nombres.",
    "Quelle est la différence entre une incertitude absolue et une incertitude relative ? Donne un exemple.",
    "Écris un code Python qui lit un fichier CSV de mesures et affiche la valeur maximale de chaque colonne.",
    "Comment propage-t-on l'incertitude d'un produit de deux grandeurs indépendantes ?",
]
CONSIGNE_TACHE = ("Tu écris du code Python qui utilise la bibliothèque uncertainties 3.2.3. "
                  "Réponds uniquement par un bloc ```python``` contenant les imports et la fonction demandée, "
                  "sans exemple d'utilisation ni test.")


# ---------------------------------------------------------------- Ollama
def appel(url, chemin, corps=None, delai=900):
    donnees = json.dumps(corps).encode("utf-8") if corps is not None else None
    req = urllib.request.Request(url.rstrip("/") + chemin, data=donnees,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read().decode("utf-8"))


def generer(url, modele, prompt, temperature=0.0, num_predict=256, systeme=None, graine=0):
    corps = {"model": modele, "prompt": prompt, "stream": False, "think": False,
             "options": {"temperature": temperature, "num_predict": num_predict, "num_ctx": CONTEXTE, "seed": graine}}
    if systeme:
        corps["system"] = systeme
    t0 = time.perf_counter()
    r = appel(url, "/api/generate", corps)
    r["_mur_s"] = time.perf_counter() - t0
    return r


def decharger(url, modele):
    try:
        appel(url, "/api/generate", {"model": modele, "keep_alive": 0})
    except Exception:
        pass


def taille_fichier(url, modele):
    for m in appel(url, "/api/tags").get("models", []):
        if m.get("name") == modele or m.get("model") == modele:
            return m.get("size")
    sys.exit(f"Modèle {modele} absent : lancer `ollama pull {modele}`")


def memoire_chargee(url, modele):
    for m in appel(url, "/api/ps").get("models", []):
        if m.get("name") == modele or m.get("model") == modele:
            return m.get("size"), m.get("size_vram", 0)
    return None, None


def architecture(url, modele):
    info = appel(url, "/api/show", {"model": modele}).get("model_info", {}) or {}

    def cherche(suffixe):
        for k, v in info.items():
            if k.endswith(suffixe):
                return v
        return None
    archi = dict(DEFAUT_ARCHI)
    for cle, suffixe in [("parametres", "general.parameter_count"), ("couches", ".block_count"),
                         ("tetes_kv", ".attention.head_count_kv"), ("dim_tete", ".attention.key_length")]:
        v = cherche(suffixe)
        if v:
            archi[cle] = v
    archi["source"] = "api/show" if info else "valeurs par défaut (config Qwen3-1.7B)"
    return archi


# ---------------------------------------------------------------- calcul à la main
def bande_passante_mesuree(taille_mo=512, repetitions=5):
    """Bande passante mémoire effective (Go/s) : copie d'un grand tableau (lecture + écriture)."""
    import numpy as np
    a = np.ones(taille_mo * 2**20 // 8)
    b = np.empty_like(a)
    np.copyto(b, a)
    meilleurs = []
    for _ in range(repetitions):
        t0 = time.perf_counter()
        np.copyto(b, a)
        meilleurs.append(2 * a.nbytes / (time.perf_counter() - t0) / 1e9)
    return max(meilleurs)


def bande_passante_gpu(bus_bits=96):
    """Bande passante théorique de la VRAM (Go/s) à partir de l'horloge mémoire max donnée par nvidia-smi
    (GDDR6 : 2 transferts par cycle d'horloge). None s'il n'y a pas de GPU NVIDIA."""
    import subprocess
    try:
        sortie = subprocess.run(["nvidia-smi", "--query-gpu=name,clocks.max.memory", "--format=csv,noheader,nounits"],
                                capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0]
        nom, mhz = [x.strip() for x in sortie.split(",")]
        return 2 * float(mhz) * 1e6 * bus_bits / 8 / 1e9, nom, float(mhz)
    except Exception:
        return None, None, None


def calcul_main(archi, bp_go_s):
    kv = 2 * archi["couches"] * archi["tetes_kv"] * archi["dim_tete"] * CONTEXTE * 2
    out = {}
    for q, bits in BITS_PAR_POIDS.items():
        taille = archi["parametres"] * bits / 8
        out[q] = {"taille_octets": taille, "kv_octets": kv, "memoire_octets": taille + kv,
                  "debit_tok_s": bp_go_s * 1e9 / taille}
    out["rapport_debit_Q4_sur_Q8"] = out["Q8_0"]["taille_octets"] / out["Q4_K_M"]["taille_octets"]
    return out


def ecart(calc, mes):
    return abs(calc - mes) / mes if mes else float("nan")


# ---------------------------------------------------------------- mesures
def mesurer_debit(url, quant, modele, repetitions):
    decharger(url, modele)
    lignes = []
    r = generer(url, modele, "Bonjour", num_predict=8)     # chargement (mesuré à part)
    chargement = r.get("load_duration", 0) / 1e9
    mem, vram = memoire_chargee(url, modele)
    for rep in range(repetitions):
        for i, p in enumerate(PROMPTS):
            r = generer(url, modele, p, graine=rep)
            ev, evd = r.get("eval_count", 0), r.get("eval_duration", 0) / 1e9
            pe, ped = r.get("prompt_eval_count", 0), r.get("prompt_eval_duration", 0) / 1e9
            lignes.append({"type": "mesure_debit", "quant": quant, "modele": modele, "prompt": i, "repetition": rep,
                           "tokens_generes": ev, "debit_generation_tok_s": ev / evd if evd else None,
                           "tokens_prompt": pe, "debit_prompt_tok_s": pe / ped if ped else None,
                           "latence_premier_token_s": (r.get("load_duration", 0) / 1e9) + ped,
                           "latence_totale_s": r.get("total_duration", 0) / 1e9})
    return lignes, {"chargement_s": chargement, "memoire_ollama_octets": mem, "memoire_vram_octets": vram}


def premier_code(texte):
    texte = re.sub(r"<think>.*?</think>", "", texte, flags=re.S)
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", texte, flags=re.S)
    return m.group(1) if m else texte


def mesurer_taches(url, quant, modele, taches, essais, temperature):
    lignes = []
    for t in taches:
        for e in range(essais):
            r = generer(url, modele, t["enonce"], temperature=temperature, num_predict=600,
                        systeme=CONSIGNE_TACHE, graine=e)
            code = premier_code(r.get("response", ""))
            ok = evaluer.executer_test(code, t["tests"], 20)
            lignes.append({"tid": t["id"], "config": f"quantif_{quant}", "essai": e, "code": code, "reussi": ok,
                           "etapes": 1, "latence_s": round(r["_mur_s"], 2), "temperature": temperature})
            print(f"  {quant} {t['id']} essai {e} : {'OK' if ok else 'échec'} ({r['_mur_s']:.1f} s)")
    return lignes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ollama", default="http://localhost:11434")
    ap.add_argument("--repetitions", type=int, default=3)
    ap.add_argument("--essais", type=int, default=3, help="essais par tâche pour pass@1")
    ap.add_argument("--temperature", type=float, default=0.4)
    ap.add_argument("--sans-taches", action="store_true")
    ap.add_argument("--bus-gpu", type=int, default=96, help="largeur du bus mémoire du GPU en bits")
    ap.add_argument("--bande-passante-gpu", type=float, help="bande passante VRAM (Go/s), sinon calculée")
    ap.add_argument("--taches", default=os.path.join(RACINE, "data", "taches.jsonl"))
    ap.add_argument("--sortie", default=os.path.join(RACINE, "resultats", "quantif.jsonl"))
    ap.add_argument("--sortie-taches", default=os.path.join(RACINE, "resultats", "quantif_taches.jsonl"))
    a = ap.parse_args()

    machine = {"systeme": platform.platform(), "processeur": platform.processor(), "python": platform.python_version()}
    archi = architecture(a.ollama, MODELES["Q4_K_M"])
    bp = bande_passante_mesuree()
    bp_gpu, gpu, mhz = bande_passante_gpu(a.bus_gpu)
    if a.bande_passante_gpu:
        bp_gpu = a.bande_passante_gpu
    calc = calcul_main(archi, bp_gpu or bp)
    calc_ram = calcul_main(archi, bp)
    print(f"Bande passante RAM mesurée (copie numpy) : {bp:.1f} Go/s")
    if bp_gpu:
        print(f"Bande passante VRAM ({gpu}, {mhz:.0f} MHz, bus {a.bus_gpu} bits) : {bp_gpu:.1f} Go/s, utilisée pour le calcul")
    print(f"Architecture ({archi['source']}) : {archi['parametres'] / 1e9:.2f} G paramètres, {archi['couches']} couches, "
          f"{archi['tetes_kv']} têtes KV x {archi['dim_tete']}")

    sortie = [{"type": "machine", **machine, "bande_passante_go_s": bp, "gpu": gpu, "horloge_memoire_max_mhz": mhz,
               "bus_gpu_bits": a.bus_gpu, "bande_passante_gpu_go_s": bp_gpu},
              {"type": "calcul_main", "architecture": archi, "contexte": CONTEXTE, "bande_passante_utilisee":
               "gpu" if bp_gpu else "ram", "bits_par_poids": BITS_PAR_POIDS, **calc},
              {"type": "calcul_main_ram", "debit_tok_s": {q: calc_ram[q]["debit_tok_s"] for q in BITS_PAR_POIDS}}]
    resume = {}
    for quant, modele in MODELES.items():
        taille = taille_fichier(a.ollama, modele)
        print(f"\n== {quant} ({modele}) : débit, latence, mémoire")
        lignes, charge = mesurer_debit(a.ollama, quant, modele, a.repetitions)
        sortie += lignes
        gen = [l["debit_generation_tok_s"] for l in lignes if l["debit_generation_tok_s"]]
        pro = [l["debit_prompt_tok_s"] for l in lignes if l["debit_prompt_tok_s"]]
        resume[quant] = {"modele": modele, "taille_fichier_octets": taille, **charge,
                         "debit_generation_median_tok_s": statistics.median(gen),
                         "debit_prompt_median_tok_s": statistics.median(pro),
                         "latence_premier_token_median_s": statistics.median(l["latence_premier_token_s"] for l in lignes),
                         "latence_totale_mediane_s": statistics.median(l["latence_totale_s"] for l in lignes)}
        decharger(a.ollama, modele)

    lignes_taches = []
    if not a.sans_taches:
        taches = evaluer.lire_jsonl(a.taches)
        for quant, modele in MODELES.items():
            print(f"\n== {quant} : pass@1 sur {len(taches)} tâches x {a.essais} essais (T = {a.temperature})")
            lt = mesurer_taches(a.ollama, quant, modele, taches, a.essais, a.temperature)
            lignes_taches += lt
            par_tache = {}
            for l in lt:
                par_tache.setdefault(l["tid"], []).append(l["reussi"])
            resume[quant]["pass_at_1"] = statistics.mean(sum(v) / len(v) for v in par_tache.values())
            decharger(a.ollama, modele)

    # comparaison calcul / mesure
    comp = []
    for q in MODELES:
        m, c = resume[q], calc[q]
        comp.append([q, "taille (Go)", c["taille_octets"] / 1e9, m["taille_fichier_octets"] / 1e9,
                     ecart(c["taille_octets"], m["taille_fichier_octets"])])
        if m["memoire_ollama_octets"]:
            comp.append([q, "mémoire chargée (Go)", c["memoire_octets"] / 1e9, m["memoire_ollama_octets"] / 1e9,
                         ecart(c["memoire_octets"], m["memoire_ollama_octets"])])
        comp.append([q, "débit génération (tok/s)", c["debit_tok_s"], m["debit_generation_median_tok_s"],
                     ecart(c["debit_tok_s"], m["debit_generation_median_tok_s"])])
    r_mes = resume["Q4_K_M"]["debit_generation_median_tok_s"] / resume["Q8_0"]["debit_generation_median_tok_s"]
    comp.append(["Q4/Q8", "rapport des débits", calc["rapport_debit_Q4_sur_Q8"], r_mes,
                 ecart(calc["rapport_debit_Q4_sur_Q8"], r_mes)])
    sortie.append({"type": "resume", **resume})
    sortie += [{"type": "comparaison", "quant": c[0], "grandeur": c[1], "calcul": c[2], "mesure": c[3], "ecart_relatif": c[4]}
               for c in comp]

    os.makedirs(os.path.dirname(a.sortie), exist_ok=True)
    with open(a.sortie, "w", encoding="utf-8") as f:
        for l in sortie:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
    if lignes_taches:
        with open(a.sortie_taches, "w", encoding="utf-8") as f:
            for l in lignes_taches:
                f.write(json.dumps(l, ensure_ascii=False) + "\n")

    print("\n## Q4_K_M contre Q8_0 (médianes)\n")
    cols = ["taille_fichier_octets", "memoire_ollama_octets", "debit_generation_median_tok_s", "debit_prompt_median_tok_s",
            "latence_premier_token_median_s", "latence_totale_mediane_s", "pass_at_1"]
    noms = ["fichier (Go)", "mémoire (Go)", "génération (tok/s)", "prompt (tok/s)", "1er token (s)", "totale (s)", "pass@1"]
    lignes = []
    for q in MODELES:
        v = []
        for c in cols:
            x = resume[q].get(c)
            v.append("n.d." if x is None else (x / 1e9 if "octets" in c else float(x)))
        lignes.append([q] + v)
    print(evaluer.tableau(["quant"] + noms, lignes))
    print("\n## Calcul à la main contre mesure (critère : écart < 30 %)\n")
    print(evaluer.tableau(["quant", "grandeur", "calcul", "mesure", "écart"],
                          [c[:4] + [f"{100 * c[4]:.0f} %{' ✅' if c[4] < 0.3 else ' ❌'}"] for c in comp]))
    print(f"\n-> {a.sortie}" + (f"\n-> {a.sortie_taches}" if lignes_taches else ""))


if __name__ == "__main__":
    main()
