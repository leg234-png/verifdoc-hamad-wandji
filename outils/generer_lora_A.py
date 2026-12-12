"""Génère la part de A des données LoRA (lot 1) : 75 exemples train + 15 test.

    python outils/generer_lora_A.py

Chaque exemple est une conversation (format « messages », lu directement par trl/SFTTrainer) :
  system    : consigne de format
  user      : question en français sur uncertainties 3.2.3
  assistant : JSON {"reponse": str, "symboles": [noms complets], "code": str}

Le code de chaque réponse est EXÉCUTÉ (python -I) avec uncertainties 3.2.3 ; sa sortie réelle est
recopiée dans « reponse ». Un exemple dont le code échoue ou dont un symbole n'existe pas est rejeté.
Les exemples « inexistant » apprennent à refuser un nom inventé et à proposer le vrai.

Sorties : data/lora/train_A.jsonl, data/lora/test_A.jsonl (fusion avec la part de B dans
train.jsonl / test.jsonl : voir scripts/verifier_lora.py --fusionner).
Graine fixe : relancer donne exactement les mêmes fichiers.
"""
import json
import os
import random
import subprocess
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402

SYSTEME = ("Tu es VérifDoc, assistant de documentation de la bibliothèque Python uncertainties 3.2.3. "
           "Réponds uniquement par un objet JSON avec les clés \"reponse\" (texte en français), "
           "\"symboles\" (liste des noms complets utilisés, ex. \"uncertainties.umath.sin\") et "
           "\"code\" (code Python exécutable, ou chaîne vide). N'invente jamais de fonction.")
rng = random.Random(20261205)

# --------------------------------------------------------------- umath, une variable
# nom -> (description, domaine (min, max) de la valeur nominale)
UMATH_1 = {
    "sin": ("le sinus", (0.1, 1.5)), "cos": ("le cosinus", (0.1, 1.5)), "tan": ("la tangente", (0.1, 1.2)),
    "exp": ("l'exponentielle", (0.1, 3.0)), "log": ("le logarithme népérien", (0.5, 50)),
    "log10": ("le logarithme décimal", (0.5, 500)), "sqrt": ("la racine carrée", (0.5, 400)),
    "asin": ("l'arc sinus", (0.1, 0.8)), "acos": ("l'arc cosinus", (0.1, 0.8)),
    "atan": ("l'arc tangente", (0.1, 5.0)), "sinh": ("le sinus hyperbolique", (0.1, 2.0)),
    "cosh": ("le cosinus hyperbolique", (0.1, 2.0)), "tanh": ("la tangente hyperbolique", (0.1, 2.0)),
    "asinh": ("l'argument sinus hyperbolique", (0.1, 3.0)), "acosh": ("l'argument cosinus hyperbolique", (1.5, 5.0)),
    "atanh": ("l'argument tangente hyperbolique", (0.1, 0.8)), "degrees": ("la conversion radians -> degrés", (0.1, 3.0)),
    "radians": ("la conversion degrés -> radians", (5, 170)), "expm1": ("exp(x) - 1 (précis pour x petit)", (0.001, 0.05)),
    "log1p": ("log(1 + x) (précis pour x petit)", (0.001, 0.05)), "erf": ("la fonction d'erreur erf", (0.1, 1.5)),
    "erfc": ("la fonction d'erreur complémentaire erfc", (0.1, 1.5)), "gamma": ("la fonction gamma", (1.5, 5.0)),
    "lgamma": ("le logarithme de la fonction gamma", (1.5, 5.0)), "fabs": ("la valeur absolue", (-20, -1)),
}
FORMULES_Q = [
    "Comment calculer {d} de x = {v} ± {s} en propageant l'incertitude ?",
    "J'ai mesuré x = {v} avec une incertitude de {s}. Quelle fonction d'uncertainties donne {d} de x ?",
    "Écris le code qui renvoie {d} d'une variable incertaine ufloat({v}, {s}).",
    "Avec uncertainties, comment obtenir {d} de {v} +/- {s} ?",
]
UNUMPY_1 = ["sin", "cos", "exp", "log", "sqrt", "log10", "tanh", "arctan", "degrees", "radians", "fabs", "expm1"]
INEXISTANTS = [
    ("uncertainties.ufloat_from_string", "lire une mesure écrite \"12.3(4)\"",
     "le vrai nom est `ufloat_fromstr`", ["uncertainties.ufloat_fromstr"],
     "from uncertainties import ufloat_fromstr\nprint(ufloat_fromstr(\"12.3(4)\"))"),
    ("uncertainties.propagate", "propager l'incertitude de x**2 + 3*x",
     "la propagation est automatique : il suffit d'écrire le calcul avec des ufloat", ["uncertainties.ufloat"],
     "from uncertainties import ufloat\nx = ufloat(2.0, 0.1)\nprint(x**2 + 3*x)"),
    ("uncertainties.umath.mean", "calculer la moyenne de plusieurs mesures",
     "on utilise `sum(...) / len(...)` (ou `umath.fsum`)", ["uncertainties.ufloat", "uncertainties.umath.fsum"],
     "from uncertainties import ufloat, umath\nm = [ufloat(10.1, 0.2), ufloat(9.9, 0.2), ufloat(10.0, 0.2)]\nprint(umath.fsum(m) / len(m))"),
    ("uncertainties.UFloat.variance", "obtenir la variance d'une mesure",
     "on calcule `x.std_dev ** 2`", ["uncertainties.UFloat.std_dev"],
     "from uncertainties import ufloat\nx = ufloat(5.0, 0.3)\nprint(x.std_dev ** 2)"),
    ("uncertainties.Measurement", "créer une mesure 9.81 ± 0.02",
     "la fonction de création est `ufloat`", ["uncertainties.ufloat"],
     "from uncertainties import ufloat\ng = ufloat(9.81, 0.02)\nprint(g)"),
    ("uncertainties.umath.clip", "borner une mesure entre 0 et 1",
     "il n'y a pas de fonction de bornage dans umath ; on compare la valeur nominale soi-même",
     ["uncertainties.UFloat.nominal_value"],
     "from uncertainties import ufloat\nx = ufloat(1.2, 0.1)\nprint(min(max(x.nominal_value, 0.0), 1.0))"),
    ("uncertainties.unumpy.std_dev", "extraire les incertitudes d'un tableau",
     "le vrai nom est `unumpy.std_devs` (au pluriel)", ["uncertainties.unumpy.uarray", "uncertainties.unumpy.std_devs"],
     "from uncertainties import unumpy\na = unumpy.uarray([1.0, 2.0], [0.1, 0.2])\nprint(unumpy.std_devs(a))"),
    ("uncertainties.ufloat_array", "créer un tableau de mesures avec incertitudes",
     "on utilise `unumpy.uarray(valeurs, incertitudes)`", ["uncertainties.unumpy.uarray"],
     "from uncertainties import unumpy\nprint(unumpy.uarray([1.0, 2.0, 3.0], [0.1, 0.1, 0.2]))"),
    ("uncertainties.UFloat.round", "arrondir l'affichage d'une mesure",
     "on passe par le formatage, ex. `'{:.1u}'.format(x)`", ["uncertainties.ufloat"],
     "from uncertainties import ufloat\nx = ufloat(3.14159, 0.0123)\nprint('{:.1u}'.format(x))"),
    ("uncertainties.set_precision", "choisir le nombre de chiffres de l'incertitude à l'affichage",
     "la précision se donne dans le format avec la lettre u, ex. `'{:.2u}'`", ["uncertainties.ufloat"],
     "from uncertainties import ufloat\nx = ufloat(0.2, 0.01234)\nprint('{:.2u}'.format(x))"),
    ("uncertainties.umath.cbrt", "calculer la racine cubique d'une mesure",
     "on écrit `x ** (1/3)` (valeur positive)", ["uncertainties.ufloat"],
     "from uncertainties import ufloat\nx = ufloat(27.0, 0.3)\nprint(x ** (1 / 3))"),
    ("uncertainties.UFloat.uncertainty", "lire l'incertitude d'une mesure",
     "l'attribut s'appelle `std_dev`", ["uncertainties.UFloat.std_dev"],
     "from uncertainties import ufloat\nx = ufloat(4.2, 0.3)\nprint(x.std_dev)"),
    ("uncertainties.unumpy.mean", "faire la moyenne d'un tableau unumpy",
     "on utilise la méthode NumPy `.mean()` du tableau", ["uncertainties.unumpy.uarray"],
     "from uncertainties import unumpy\na = unumpy.uarray([1.0, 2.0, 3.0], [0.1, 0.1, 0.1])\nprint(a.mean())"),
]
QUESTIONS_INEX = [
    "Comment utiliser {n} pour {but} ?",
    "Quelle est la syntaxe de {n} ? Je veux {but}.",
]


def val(lo, hi):
    v = rng.uniform(lo, hi)
    chiffres = 3 if abs(v) < 10 else 1
    return round(v, chiffres)


def incert(v):
    return float(f"{abs(v) * rng.uniform(0.01, 0.05):.1g}") or 0.001


def exemples_umath():
    out = []
    noms = list(UMATH_1) + ["sin", "exp", "log", "sqrt", "cos", "atan", "log10", "tanh"]  # 2e variante pour 8 fonctions
    for nom in noms:
        d, (lo, hi) = UMATH_1[nom]
        v = val(lo, hi)
        s = incert(v)
        q = rng.choice(FORMULES_Q).format(d=d, v=v, s=s)
        code = f"from uncertainties import ufloat, umath\nx = ufloat({v}, {s})\nprint(umath.{nom}(x))"
        out.append(("umath", q, code, [f"uncertainties.umath.{nom}", "uncertainties.ufloat"],
                    f"Il faut `uncertainties.umath.{nom}` (et non `math.{nom}`, qui lève TypeError sur un ufloat) : "
                    f"umath.{nom}(ufloat({v}, {s})) vaut {{sortie}}."))
    for nom, d, args in [("hypot", "l'hypoténuse sqrt(x² + y²)", ((3.0, 0.1), (4.0, 0.1))),
                         ("atan2", "l'angle atan2(y, x)", ((1.0, 0.05), (2.0, 0.05))),
                         ("pow", "x à la puissance y", ((2.0, 0.1), (1.5, 0.05)))]:
        (a, sa), (b, sb) = args
        q = f"Comment calculer {d} avec x = {a} ± {sa} et y = {b} ± {sb} indépendants ?"
        code = f"from uncertainties import ufloat, umath\nx = ufloat({a}, {sa})\ny = ufloat({b}, {sb})\nprint(umath.{nom}(x, y))"
        out.append(("umath", q, code, [f"uncertainties.umath.{nom}", "uncertainties.ufloat"],
                    f"`uncertainties.umath.{nom}` accepte deux ufloat et propage les deux incertitudes : {{sortie}}."))
    return out


def exemples_unumpy():
    out = []
    for nom in UNUMPY_1:
        lo, hi = (5, 170) if nom == "radians" else ((-5, -1) if nom == "fabs" else (0.1, 1.0))
        vs = [val(lo, hi) for _ in range(3)]
        ss = [incert(v) for v in vs]
        q = (f"J'ai trois mesures {vs} avec les incertitudes {ss}. Comment appliquer {nom} à tout le tableau "
             f"d'un coup, sans boucle ?")
        code = (f"from uncertainties import unumpy\na = unumpy.uarray({vs}, {ss})\nb = unumpy.{nom}(a)\n"
                f"print(unumpy.nominal_values(b))\nprint(unumpy.std_devs(b))")
        out.append(("unumpy", q, code, ["uncertainties.unumpy.uarray", f"uncertainties.unumpy.{nom}",
                                        "uncertainties.unumpy.nominal_values", "uncertainties.unumpy.std_devs"],
                    f"On crée le tableau avec `unumpy.uarray` puis on applique `unumpy.{nom}`, la version "
                    f"vectorisée ; valeurs nominales puis incertitudes : {{sortie}}."))
    return out


def exemples_coeur():
    E = []

    def a(q, code, sym, rep):
        E.append(("coeur", q, code, sym, rep))

    for chaine in ["12.3(4)", "1.25+/-0.03", "(3.2 +/- 0.1)e-3", "5.0 ± 0.2", "0.0457(12)", "820"]:
        a(f"Comment transformer la chaîne \"{chaine}\" en nombre avec incertitude ?",
          f"from uncertainties import ufloat_fromstr\nx = ufloat_fromstr({chaine!r})\nprint(x.nominal_value, x.std_dev)",
          ["uncertainties.ufloat_fromstr", "uncertainties.UFloat.nominal_value", "uncertainties.UFloat.std_dev"],
          "`ufloat_fromstr` lit la chaîne ; valeur nominale et écart-type : {sortie}.")
    for _ in range(4):
        u, i = val(5, 230), val(0.1, 3)
        su, si = incert(u), incert(i)
        grandeur, expr, unite = rng.choice([("la puissance P = U·I", "u * i", "W"), ("la résistance R = U/I", "u / i", "Ω")])
        a(f"U = {u} ± {su} V et I = {i} ± {si} A sont indépendants. Comment obtenir {grandeur} avec son incertitude ?",
          f"from uncertainties import ufloat\nu = ufloat({u}, {su})\ni = ufloat({i}, {si})\nprint({expr})",
          ["uncertainties.ufloat"],
          f"On crée deux `ufloat` et on écrit la formule : la propagation est automatique. Résultat ({unite}) : {{sortie}}.")
    for _ in range(3):
        v = val(1, 100)
        s = incert(v)
        ref = round(v + rng.choice([-3, -2, 2, 3]) * s, 4)
        a(f"De combien d'écarts-types la valeur {ref} s'écarte-t-elle de la mesure {v} ± {s} ?",
          f"from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(x.std_score({ref}))",
          ["uncertainties.UFloat.std_score"], "La méthode `std_score` donne l'écart en nombre d'écarts-types : {sortie}.")
    for _ in range(2):
        v = val(2, 50)
        s = incert(v)
        a(f"Comment calculer l'incertitude relative (en %) de la mesure {v} ± {s} ?",
          f"from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(round(100 * x.std_dev / abs(x.nominal_value), 2))",
          ["uncertainties.UFloat.std_dev", "uncertainties.UFloat.nominal_value"],
          "Il n'y a pas de méthode dédiée : on divise `std_dev` par la valeur nominale. Incertitude relative (%) : {sortie}.")
    a("Comment savoir quelle mesure contribue le plus à l'incertitude de R = U/I ?",
      "from uncertainties import ufloat\nu = ufloat(12.0, 0.1, tag='U')\ni = ufloat(2.0, 0.05, tag='I')\n"
      "r = u / i\nfor var, contrib in r.error_components().items():\n    print(var.tag, contrib)",
      ["uncertainties.ufloat", "uncertainties.UFloat.error_components", "uncertainties.Variable.tag"],
      "On étiquette chaque variable (`tag`) puis `error_components()` donne la contribution de chacune : {sortie}.")
    a("Comment obtenir la matrice de covariance entre x = 1.0 ± 0.1 et y = 2x ?",
      "from uncertainties import ufloat, covariance_matrix\nx = ufloat(1.0, 0.1)\ny = 2 * x\nprint(covariance_matrix([x, y]))",
      ["uncertainties.covariance_matrix"], "`covariance_matrix` renvoie une liste de listes : {sortie}.")
    a("Comment vérifier que deux résultats calculés à partir de la même mesure sont corrélés ?",
      "from uncertainties import ufloat, correlation_matrix\nx = ufloat(3.0, 0.2)\nprint(correlation_matrix([x**2, 2*x + 1]))",
      ["uncertainties.correlation_matrix"], "`correlation_matrix` (tableau NumPy) : {sortie} ; 1 hors diagonale = corrélation totale.")
    a("Comment créer deux mesures corrélées à partir de leurs valeurs et d'une matrice de covariance ?",
      "from uncertainties import correlated_values\na, b = correlated_values([1.0, 2.0], [[0.01, 0.005], [0.005, 0.04]])\nprint(a, b, a - b)",
      ["uncertainties.correlated_values"], "`correlated_values(valeurs, covariance)` ; a, b et a − b : {sortie}.")
    a("J'ai deux mesures 5.0 ± 0.1 et 3.0 ± 0.2 avec un coefficient de corrélation de 0.5. Comment les créer ?",
      "from uncertainties import correlated_values_norm\nx, y = correlated_values_norm([(5.0, 0.1), (3.0, 0.2)], [[1, 0.5], [0.5, 1]])\nprint(x + y)",
      ["uncertainties.correlated_values_norm"],
      "`correlated_values_norm` prend des paires (valeur, écart-type) et la matrice de corrélation ; x + y vaut {sortie}.")
    a("Comment utiliser ma propre fonction Python (qui travaille sur des float) avec un ufloat ?",
      "import math\nfrom uncertainties import ufloat, wrap\ndef f(t):\n    return math.exp(-t) * math.cos(t)\n"
      "uf = wrap(f)\nprint(uf(ufloat(0.5, 0.02)))",
      ["uncertainties.wrap"], "`uncertainties.wrap(f)` rend f compatible (dérivée numérique par défaut) : {sortie}.")
    a("Comment obtenir la dérivée partielle de z = x·y par rapport à x ?",
      "from uncertainties import ufloat\nx = ufloat(2.0, 0.1)\ny = ufloat(3.0, 0.2)\nz = x * y\nprint(z.derivatives[x])",
      ["uncertainties.UFloat.derivatives"], "L'attribut `derivatives` est un dictionnaire variable -> dérivée : {sortie}.")
    a("Pourquoi x - x donne-t-il une incertitude nulle alors que x a une incertitude ?",
      "from uncertainties import ufloat\nx = ufloat(0.20, 0.01)\ny = ufloat(0.20, 0.01)\nprint(x - x, x - y)",
      ["uncertainties.ufloat"],
      "uncertainties suit les corrélations : x − x vaut exactement 0, alors que deux ufloat créés séparément sont indépendants : {sortie}.")
    for fmt, d in [("{:P}", "avec le vrai symbole ±"), ("{:L}", "en LaTeX"), ("{:S}", "en notation courte avec parenthèses"),
                   ("{:.1u}", "avec un seul chiffre significatif sur l'incertitude"), ("{:e}", "en notation scientifique")]:
        v = val(0.01, 900)
        s = incert(v)
        a(f"Comment afficher la mesure {v} ± {s} {d} ?",
          f"from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint({fmt!r}.format(x))",
          ["uncertainties.ufloat"], f"On utilise le format `{fmt}` : {{sortie}}.")
    a("Comment inverser une matrice 2x2 dont les coefficients ont des incertitudes ?",
      "from uncertainties import unumpy\nm = unumpy.umatrix([[1.0, 2.0], [3.0, 4.0]], [[0.1, 0.1], [0.1, 0.1]])\nprint(m.I)",
      ["uncertainties.unumpy.umatrix"], "`unumpy.umatrix` crée une matrice inversible avec `.I` : {sortie}.")
    a("Comment récupérer les valeurs nominales d'une liste de ufloat sous forme de tableau NumPy ?",
      "from uncertainties import ufloat, unumpy\nl = [ufloat(1.0, 0.1), ufloat(2.5, 0.2)]\nprint(unumpy.nominal_values(l))",
      ["uncertainties.unumpy.nominal_values"], "`unumpy.nominal_values` : {sortie}.")
    a("Comment obtenir la valeur nominale et l'incertitude d'un objet qui peut être un float ou un ufloat ?",
      "from uncertainties import ufloat, nominal_value, std_dev\nfor v in [3.0, ufloat(3.0, 0.2)]:\n    print(nominal_value(v), std_dev(v))",
      ["uncertainties.nominal_value", "uncertainties.std_dev"],
      "Les fonctions `nominal_value` et `std_dev` acceptent aussi des float (incertitude 0) : {sortie}.")
    return E


def exemples_inexistants():
    out = []
    for nom, but, vrai, sym, code in INEXISTANTS:
        q = rng.choice(QUESTIONS_INEX).format(n=nom, but=but)
        out.append(("inexistant", q, code, sym, f"`{nom}` n'existe pas dans uncertainties 3.2.3 ; {vrai}. Exemple : {{sortie}}."))
    return out


def executer(code):
    p = subprocess.run([sys.executable, "-I", "-W", "ignore", "-c", code], capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip().splitlines()[-1])
    return " ".join(p.stdout.split())


def main():
    brut = exemples_umath() + exemples_unumpy() + exemples_coeur() + exemples_inexistants()
    exemples = []
    for n, (cat, q, code, sym, rep) in enumerate(brut):
        manquants = [s for s in sym if not evaluer.symbole_existe(s)]
        if manquants:
            print(f"[rejeté] {q[:60]} : symboles inexistants {manquants}")
            continue
        try:
            sortie = executer(code)
        except Exception as e:
            print(f"[rejeté] {q[:60]} : {e}")
            continue
        assistant = json.dumps({"reponse": rep.replace("{sortie}", sortie), "symboles": sym, "code": code}, ensure_ascii=False)
        exemples.append({"categorie": cat, "messages": [
            {"role": "system", "content": SYSTEME}, {"role": "user", "content": q},
            {"role": "assistant", "content": assistant}]})
    print(f"{len(exemples)} exemples valides sur {len(brut)}")
    rng.shuffle(exemples)
    # test stratifié : 15 exemples, chaque catégorie représentée
    quotas = {"umath": 5, "unumpy": 2, "coeur": 6, "inexistant": 2}
    test, train = [], []
    for e in exemples:
        if quotas.get(e["categorie"], 0) > 0:
            quotas[e["categorie"]] -= 1
            test.append(e)
        else:
            train.append(e)
    train = train[:75]
    os.makedirs(os.path.join(RACINE, "data", "lora"), exist_ok=True)
    for nom, lot, pref in [("train_A.jsonl", train, "LA"), ("test_A.jsonl", test, "LTA")]:
        with open(os.path.join(RACINE, "data", "lora", nom), "w", encoding="utf-8") as f:
            for i, e in enumerate(lot, 1):
                e = {"id": f"{pref}{i:03d}", **e, "auteur": "A", "origine": "genere_script_ia",
                     "relu_main": False, "verifie_par": ""}
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        print(f"-> data/lora/{nom} : {len(lot)} exemples")


if __name__ == "__main__":
    main()
