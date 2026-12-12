"""Vrai ou inventé : le modèle préfère-t-il le vrai nom d'API au nom inventé ? (lot 2, membre A)

    python scripts/vrai_faux.py                                   # SmolLM2-135M et Qwen3-1.7B, CPU
    python scripts/vrai_faux.py --modeles HuggingFaceTB/SmolLM2-135M

20 paires (vrai nom, nom inventé plausible) dans un contexte de code Python, par exemple
`from uncertainties import` + ` ufloat_fromstr` (vrai) contre ` ufloat_from_str` (inventé). Les noms inventés
viennent de nos questions `inexistant` et des hallucinations observées au lot 3 (quantification).
Le script vérifie que chaque vrai nom existe dans uncertainties 3.2.3 et que chaque nom inventé n'existe pas.

Pour chaque nom : log p(nom + "\\n" | contexte), contexte et nom tokenisés séparément puis mis bout à bout ;
somme des log-probabilités (log naturel) des tokens du nom
et du retour à la ligne qui le termine (sans le terminateur, « ufloat » serait avantagé comme début de
« ufloat_fromstr »). Le contexte est précédé du token de début de document du modèle s'il en a un (même
convention que `verifdoc.perplexite`). On écrit aussi la moyenne par token, car les noms n'ont pas tous le
même nombre de tokens : une somme pénalise les noms longs.

Sortie : resultats/vrai_faux.jsonl, une ligne par (modèle, paire) :
{modele, paire, contexte, vrai, faux, logprob_vrai, logprob_faux, tokens_vrai, tokens_faux,
 logprob_moy_vrai, logprob_moy_faux, source_faux}. Lecture : `python evaluer.py ppl resultats/ppl.jsonl resultats/vrai_faux.jsonl`.
Calcul déterministe sur CPU, aucune graine nécessaire. Poids en float32 pour SmolLM2-135M ; en bfloat16 pour
Qwen3-1.7B (en float32, ~7 Go : « fichier de pagination insuffisant » sous Windows). Les log-softmax sont
toujours calculés en float32.
"""
import argparse
import json
import os
import platform

import torch
import uncertainties
import uncertainties.core
import uncertainties.umath
import uncertainties.unumpy
from transformers import AutoModelForCausalLM, AutoTokenizer

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELES = ["HuggingFaceTB/SmolLM2-135M", "Qwen/Qwen3-1.7B"]

C_IMPORT = "from uncertainties import"
C_UNUMPY = "from uncertainties.unumpy import"
C_CORE = "from uncertainties.core import"
C_ATTR = "from uncertainties import ufloat\nx = ufloat(2.0, 0.1)\ny = x."
C_UMATH = "from uncertainties import umath\ny = umath."

# (contexte, vrai, inventé, objet où vérifier, origine du nom inventé)
PAIRES = [
    (C_IMPORT, " ufloat_fromstr", " ufloat_from_str", "u", "question A19 (plan)"),
    (C_IMPORT, " correlated_values", " correlated_variables", "u", "reformulation plausible"),
    (C_IMPORT, " correlated_values_norm", " correlated_values_corr", "u", "reformulation plausible"),
    (C_IMPORT, " covariance_matrix", " covariance", "u", "reformulation plausible"),
    (C_IMPORT, " correlation_matrix", " corr_matrix", "u", "abréviation numpy/pandas"),
    (C_IMPORT, " ufloat", " uncertain_float", "u", "reformulation plausible"),
    (C_UNUMPY, " uarray", " ufloat_array", "unumpy", "hallucination lot 3 (quantif)"),
    (C_UNUMPY, " nominal_values", " values", "unumpy", "reformulation plausible"),
    (C_UNUMPY, " std_devs", " std_deviations", "unumpy", "hallucination lot 3 (quantif)"),
    (C_UNUMPY, " umatrix", " uncertainty_matrix", "unumpy", "reformulation plausible"),
    (C_ATTR, "nominal_value", "value", "x", "hallucination lot 3 (quantif)"),
    (C_ATTR, "std_dev", "sigma", "x", "hallucination lot 3 (quantif)"),
    (C_ATTR, "std_score", "relative_error", "x", "question A20 (plan)"),
    (C_ATTR, "error_components", "error_contributions", "x", "reformulation plausible"),
    (C_ATTR, "derivatives", "gradient", "x", "reformulation plausible"),
    (C_UMATH, "sin", "usin", "umath", "préfixe « u » comme ufloat/uarray"),
    (C_UMATH, "isnan", "is_nan", "umath", "style snake_case"),
    (C_UMATH, "fsum", "usum", "umath", "préfixe « u » comme ufloat/uarray"),
    (C_CORE, " AffineScalarFunc", " AffineFunction", "core", "message d'erreur « affine function »"),
    (C_CORE, " Variable", " UVariable", "core", "préfixe « U » comme UFloat"),
]


def verifier_paires():
    objets = {"u": uncertainties, "unumpy": uncertainties.unumpy, "umath": uncertainties.umath,
              "core": uncertainties.core, "x": uncertainties.ufloat(2.0, 0.1)}
    for _, vrai, faux, ou, _ in PAIRES:
        assert hasattr(objets[ou], vrai.strip()), f"{vrai} devrait exister"
        assert not hasattr(objets[ou], faux.strip()), f"{faux} ne devrait pas exister"


def logprob_suite(tok, lm, contexte, suite):
    """Somme des log p des tokens de `suite` sachant `contexte` (et le token de début s'il existe)."""
    debut = [tok.bos_token_id] if tok.bos_token_id is not None else ([0] if "SmolLM" in lm.name_or_path else [])
    # contexte et nom tokenisés SÉPARÉMENT puis mis bout à bout : sinon le tokenizer de Qwen3 fusionne le « . »
    # final du contexte avec le début du nom (« x.nominal_value »), et on ne compterait pas les mêmes tokens.
    ids_c = debut + tok(contexte, add_special_tokens=False)["input_ids"]
    ids_tout = ids_c + tok(suite, add_special_tokens=False)["input_ids"]
    with torch.no_grad():
        logits = lm(torch.tensor([ids_tout])).logits[0]
    lp = torch.log_softmax(logits.float(), dim=-1)
    cibles = range(len(ids_c), len(ids_tout))
    return sum(lp[i - 1, ids_tout[i]].item() for i in cibles), len(cibles)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modeles", nargs="+", default=MODELES)
    ap.add_argument("--sortie", default=os.path.join(RACINE, "resultats", "vrai_faux.jsonl"))
    a = ap.parse_args()
    verifier_paires()
    torch.set_num_threads(os.cpu_count() or 4)
    lignes = []
    for nom in a.modeles:
        tok = AutoTokenizer.from_pretrained(nom)
        dtype = torch.float32 if "135M" in nom else torch.bfloat16
        lm = AutoModelForCausalLM.from_pretrained(nom, dtype=dtype, low_cpu_mem_usage=True).eval()
        gagnes = 0
        for contexte, vrai, faux, _, origine in PAIRES:
            lv, nv = logprob_suite(tok, lm, contexte, vrai + "\n")
            lf, nf = logprob_suite(tok, lm, contexte, faux + "\n")
            gagnes += lv > lf
            lignes.append({"modele": nom.split("/")[-1], "paire": f"{vrai.strip()}/{faux.strip()}", "contexte": contexte,
                           "vrai": vrai.strip(), "faux": faux.strip(), "logprob_vrai": round(lv, 4),
                           "logprob_faux": round(lf, 4), "tokens_vrai": nv, "tokens_faux": nf,
                           "logprob_moy_vrai": round(lv / nv, 4), "logprob_moy_faux": round(lf / nf, 4),
                           "source_faux": origine, "dtype": str(dtype).replace("torch.", ""),
                           "machine": platform.processor() or platform.machine()})
            print(f"{nom.split('/')[-1]:>14} {vrai.strip():>24} {lv:8.2f} ({nv} tok)  {faux.strip():>24} {lf:8.2f} ({nf} tok)"
                  f"  {'vrai' if lv > lf else 'INVENTÉ'}", flush=True)
        print(f"{nom} : vrai > inventé dans {gagnes}/{len(PAIRES)} paires\n")
        del lm
        os.makedirs(os.path.dirname(a.sortie), exist_ok=True)
        with open(a.sortie, "w", encoding="utf-8") as f:      # réécrit après chaque modèle
            for l in lignes:
                f.write(json.dumps(l, ensure_ascii=False) + "\n")
    print(f"écrit : {a.sortie} ({len(lignes)} lignes)")


if __name__ == "__main__":
    main()
