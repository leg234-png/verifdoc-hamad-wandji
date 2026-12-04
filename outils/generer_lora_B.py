"""Génère les exemples LoRA du membre B : data/lora/train_B.jsonl (75) et data/lora/test_B.jsonl (15).

    python outils/generer_lora_B.py

Même format que les exemples de A (data/lora/train_A.jsonl) : messages system / user / assistant,
l'assistant répond par un objet JSON {"reponse", "symboles", "code"}. Le message système est celui de A.

Chaque code est exécuté avec uncertainties 3.2.3 et sa sortie est recopiée dans la réponse ;
chaque symbole cité est vérifié par import (evaluer.symbole_existe) ; les noms des exemples
`inexistant` sont vérifiés comme absents. Le script s'arrête si une vérification échoue.

Catégories, choisies pour compléter celles de A (umath, unumpy, coeur, inexistant) :
physique (formules d'ingénieur), correlations, unumpy_avance, attributs, inexistant (autres faux
noms que ceux de A), limites (ce que la bibliothèque ne fait pas). Graines fixes : reproductible.
"""
import json
import math
import os
import random
import subprocess
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
import evaluer  # noqa: E402

SYSTEME = ("Tu es VérifDoc, assistant de documentation de la bibliothèque Python uncertainties 3.2.3. "
           "Réponds uniquement par un objet JSON avec les clés \"reponse\" (texte en français), \"symboles\" "
           "(liste des noms complets utilisés, ex. \"uncertainties.umath.sin\") et \"code\" (code Python "
           "exécutable, ou chaîne vide). N'invente jamais de fonction.")

U = "uncertainties."


def arr(x, nd):
    return round(x, nd)


def sig(rng, v, choix=(0.01, 0.02, 0.05)):
    """Incertitude « ronde » proportionnelle à v."""
    return float(f"{abs(v) * rng.choice(choix):.1g}")


# ------------------------------------------------------------------ physique
def phy_energie(rng):
    m, v = arr(rng.uniform(0.5, 5), 2), arr(rng.uniform(2, 30), 1)
    sm, sv = sig(rng, m), sig(rng, v)
    return (f"Comment calculer l'énergie cinétique E = ½·m·v² avec m = {m} ± {sm} kg et v = {v} ± {sv} m/s, "
            "mesures indépendantes ?",
            "On crée les deux mesures avec `ufloat`, puis on écrit la formule comme avec des float : "
            "l'incertitude est propagée automatiquement. E = {l1} J.",
            [U + "ufloat"],
            f"from uncertainties import ufloat\nm = ufloat({m}, {sm})\nv = ufloat({v}, {sv})\nE = 0.5 * m * v**2\nprint(E)")


def phy_masse_volumique(rng):
    m, d, h = arr(rng.uniform(20, 200), 1), arr(rng.uniform(10, 40), 2), arr(rng.uniform(20, 80), 2)
    sm, sd, sh = 0.1, 0.02, 0.05
    return (f"Un cylindre a une masse m = {m} ± {sm} g, un diamètre d = {d} ± {sd} mm et une hauteur "
            f"h = {h} ± {sh} mm. Comment obtenir sa masse volumique en g/cm³ avec son incertitude ?",
            "ρ = m / (π·(d/2)²·h), multiplié par 1000 pour passer de g/mm³ à g/cm³. `math.pi` est une constante "
            "exacte : on peut la combiner librement avec des `ufloat`. ρ = {l1} g/cm³.",
            [U + "ufloat"],
            f"import math\nfrom uncertainties import ufloat\nm = ufloat({m}, {sm})\nd = ufloat({d}, {sd})\n"
            f"h = ufloat({h}, {sh})\nrho = m / (math.pi * (d / 2)**2 * h) * 1000\nprint(rho)")


def phy_pendule(rng):
    L = arr(rng.uniform(0.3, 2.0), 3)
    T = arr(2 * math.pi * math.sqrt(L / 9.81) * rng.uniform(0.99, 1.01), 3)
    sL, sT = 0.002, rng.choice([0.005, 0.01, 0.02])
    return (f"Avec un pendule de longueur L = {L} ± {sL} m, j'ai mesuré une période T = {T} ± {sT} s. "
            "Comment en déduire g avec son incertitude ?",
            "g = 4π²·L / T² ; il suffit de l'écrire avec deux `ufloat`. g = {l1} m/s² : "
            "l'incertitude sur T compte double car T est au carré.",
            [U + "ufloat"],
            f"import math\nfrom uncertainties import ufloat\nL = ufloat({L}, {sL})\nT = ufloat({T}, {sT})\n"
            "g = 4 * math.pi**2 * L / T**2\nprint(g)")


def phy_snell(rng):
    i = arr(rng.uniform(30, 60), 1)
    n = rng.uniform(1.33, 1.52)
    r = arr(math.degrees(math.asin(math.sin(math.radians(i)) / n)), 1)
    si, sr = rng.choice([0.5, 1.0]), rng.choice([0.5, 1.0])
    return (f"J'ai mesuré un angle d'incidence de {i} ± {si}° et un angle de réfraction de {r} ± {sr}°. "
            "Comment calculer l'indice n = sin(i) / sin(r) avec son incertitude ?",
            "Les angles sont en degrés : `umath.radians` les convertit (en propageant l'incertitude), puis "
            "`umath.sin` remplace `math.sin`, qui refuse un ufloat. n = {l1}.",
            [U + "ufloat", U + "umath.radians", U + "umath.sin"],
            f"from uncertainties import ufloat, umath\ni = umath.radians(ufloat({i}, {si}))\n"
            f"r = umath.radians(ufloat({r}, {sr}))\nn = umath.sin(i) / umath.sin(r)\nprint(n)")


def phy_decibels(rng):
    p = arr(rng.uniform(0.2, 50), 2)
    sp = sig(rng, p, (0.02, 0.05))
    return (f"Une puissance mesurée vaut P = {p} ± {sp} mW. Comment l'exprimer en dBm, L = 10·log10(P / 1 mW), "
            "avec l'incertitude ?",
            "`umath.log10` est la version de `math.log10` qui accepte un ufloat : L = {l1} dBm.",
            [U + "ufloat", U + "umath.log10"],
            f"from uncertainties import ufloat, umath\nP = ufloat({p}, {sp})\nL = 10 * umath.log10(P / 1.0)\nprint(L)")


def phy_parallele(rng):
    r1, r2 = rng.choice([100, 220, 330, 470, 680, 1000]), rng.choice([150, 270, 390, 560, 820, 1200])
    s = rng.choice([0.01, 0.05])
    return (f"Deux résistances R1 = {r1} Ω et R2 = {r2} Ω ont chacune une tolérance (écart-type) de {int(s * 100)} %. "
            "Comment calculer leur résistance équivalente en parallèle avec l'incertitude ?",
            "On écrit directement R1·R2 / (R1 + R2) : R1 et R2 apparaissent deux fois, mais uncertainties suit "
            "ces dépendances et ne compte pas leur incertitude en double. R = {l1} Ω.",
            [U + "ufloat"],
            f"from uncertainties import ufloat\nR1 = ufloat({r1}, {r1 * s:g})\nR2 = ufloat({r2}, {r2 * s:g})\n"
            "R = R1 * R2 / (R1 + R2)\nprint(R)")


def phy_distance(rng):
    dx, dy = arr(rng.uniform(1, 50), 2), arr(rng.uniform(1, 50), 2)
    s = rng.choice([0.01, 0.05, 0.1])
    return (f"Un point est à dx = {dx} ± {s} m et dy = {dy} ± {s} m de l'origine. Comment obtenir sa distance "
            "√(dx² + dy²) avec l'incertitude ?",
            "`umath.hypot` calcule √(dx² + dy²) en propageant les deux incertitudes : d = {l1} m.",
            [U + "ufloat", U + "umath.hypot"],
            f"from uncertainties import ufloat, umath\ndx = ufloat({dx}, {s})\ndy = ufloat({dy}, {s})\n"
            "print(umath.hypot(dx, dy))")


def phy_rc(rng):
    R, C = rng.choice([1.0, 2.2, 4.7, 10.0, 22.0]), rng.choice([0.47, 1.0, 2.2, 10.0, 47.0])
    sR, sC = R * 0.01, C * rng.choice([0.05, 0.1])
    return (f"Quelle est la constante de temps τ = R·C d'un circuit avec R = {R} ± {sR:g} kΩ et C = {C} ± {sC:g} µF ?",
            "Le produit de deux `ufloat` indépendants propage les incertitudes relatives ; kΩ × µF donne des ms : "
            "τ = {l1} ms.",
            [U + "ufloat"],
            f"from uncertainties import ufloat\nR = ufloat({R}, {sR:g})\nC = ufloat({C}, {sC:g})\nprint(R * C)")


def phy_rendement(rng):
    pin = arr(rng.uniform(50, 500), 1)
    pout = arr(pin * rng.uniform(0.6, 0.95), 1)
    s1, s2 = sig(rng, pin), sig(rng, pout)
    return (f"Un moteur absorbe P_in = {pin} ± {s1} W et fournit P_out = {pout} ± {s2} W. Quel est son rendement "
            "en % avec l'incertitude ?",
            "η = 100·P_out / P_in, écrit avec deux `ufloat` : η = {l1} %.",
            [U + "ufloat"],
            f"from uncertainties import ufloat\nP_in = ufloat({pin}, {s1})\nP_out = ufloat({pout}, {s2})\n"
            "print(100 * P_out / P_in)")


def phy_gaz(rng):
    p, V, T = arr(rng.uniform(90, 300), 1), arr(rng.uniform(0.5, 20), 2), arr(rng.uniform(270, 350), 1)
    sp, sV, sT = 0.5, 0.01, 0.2
    return (f"Avec p = {p} ± {sp} kPa, V = {V} ± {sV} L et T = {T} ± {sT} K, combien de moles de gaz parfait "
            "(n = pV / RT) avec l'incertitude ?",
            "On convertit en unités SI (kPa → Pa, L → m³) ; R = 8,314 J/(mol·K) est pris exact. n = {l1} mol.",
            [U + "ufloat"],
            f"from uncertainties import ufloat\np = ufloat({p}, {sp}) * 1e3\nV = ufloat({V}, {sV}) * 1e-3\n"
            f"T = ufloat({T}, {sT})\nn = p * V / (8.314 * T)\nprint(n)")


def phy_decroissance(rng):
    n0, tau, t = rng.randint(800, 5000), arr(rng.uniform(5, 30), 1), rng.randint(2, 40)
    sn0, stau = rng.choice([10, 20, 50]), rng.choice([0.2, 0.5])
    return (f"Avec N0 = {n0} ± {sn0} noyaux et une constante de temps τ = {tau} ± {stau} s, combien en reste-t-il "
            f"à t = {t} s (N = N0·exp(−t/τ)) ?",
            "`umath.exp` accepte un ufloat (contrairement à `math.exp`) : N = {l1}.",
            [U + "ufloat", U + "umath.exp"],
            f"from uncertainties import ufloat, umath\nN0 = ufloat({n0}, {sn0})\ntau = ufloat({tau}, {stau})\n"
            f"print(N0 * umath.exp(-{t} / tau))")


# -------------------------------------------------------------- correlations
def cor_ajustement(rng):
    a, b, x = arr(rng.uniform(0.5, 5), 3), arr(rng.uniform(-3, 3), 3), arr(rng.uniform(2, 10), 1)
    sa, sb, rho = a * rng.uniform(0.02, 0.05), rng.uniform(0.05, 0.2), rng.uniform(-0.95, -0.6)
    pcov = [[float(f"{sa * sa:.3g}"), float(f"{rho * sa * sb:.3g}")],
            [float(f"{rho * sa * sb:.3g}"), float(f"{sb * sb:.3g}")]]
    return (f"Mon ajustement linéaire y = a·x + b donne a = {a}, b = {b} et la matrice de covariance "
            f"pcov = {pcov}. Comment obtenir y en x = {x} avec la bonne incertitude ?",
            "`correlated_values` crée a et b à partir de leurs valeurs et de la matrice de covariance, donc avec "
            "leur corrélation : y = {l1}. En les créant indépendants avec `ufloat`, on obtiendrait {l2}, "
            "une incertitude fausse.",
            [U + "correlated_values", U + "ufloat", U + "UFloat.n", U + "UFloat.s"],
            f"from uncertainties import correlated_values, ufloat\na, b = correlated_values([{a}, {b}], {pcov})\n"
            f"print(a * {x} + b)\nprint(ufloat(a.n, a.s) * {x} + ufloat(b.n, b.s))")


def cor_difference(rng):
    t1 = arr(rng.uniform(15, 80), 2)
    t2 = arr(t1 + rng.uniform(-2, 2), 2)
    s1, s2, rho = rng.choice([0.1, 0.2]), rng.choice([0.1, 0.2]), arr(rng.uniform(0.5, 0.9), 2)
    return (f"Deux sondes étalonnées ensemble mesurent T1 = {t1} ± {s1} °C et T2 = {t2} ± {s2} °C, avec un "
            f"coefficient de corrélation de {rho}. Quelle est l'incertitude sur l'écart T1 − T2 ?",
            "`correlated_values_norm` prend des paires (valeur, écart-type) et la matrice de corrélation. "
            "T1 − T2 = {l1} : la corrélation positive réduit l'incertitude de l'écart (et augmente celle de la "
            "somme, {l2}).",
            [U + "correlated_values_norm"],
            f"from uncertainties import correlated_values_norm\nT1, T2 = correlated_values_norm([({t1}, {s1}), ({t2}, {s2})], "
            f"[[1, {rho}], [{rho}, 1]])\nprint(T1 - T2)\nprint(T1 + T2)")


def cor_matrice3(rng):
    x, w = arr(rng.uniform(1, 10), 2), arr(rng.uniform(1, 10), 2)
    sx, sw = rng.choice([0.1, 0.2, 0.3]), rng.choice([0.1, 0.2, 0.3])
    return (f"J'ai x = {x} ± {sx} et w = {w} ± {sw} indépendants, puis y = x + w et z = 2·w. Comment obtenir la "
            "matrice de covariance de (x, y, z) ?",
            "`covariance_matrix` prend la liste des résultats et renvoie leurs covariances (liste de listes) : "
            "{l1}. Les termes non nuls hors diagonale viennent des variables partagées.",
            [U + "ufloat", U + "covariance_matrix"],
            f"from uncertainties import ufloat, covariance_matrix\nx = ufloat({x}, {sx})\nw = ufloat({w}, {sw})\n"
            "y = x + w\nz = 2 * w\nprint([[round(c, 6) for c in ligne] for ligne in covariance_matrix([x, y, z])])")


def cor_coef(rng):
    a, b = arr(rng.uniform(2, 20), 2), arr(rng.uniform(2, 20), 2)
    sa, sb = sig(rng, a, (0.02, 0.05)), sig(rng, b, (0.02, 0.05))
    return (f"Avec a = {a} ± {sa} et b = {b} ± {sb} indépendants, quel est le coefficient de corrélation entre le "
            "produit a·b et le rapport a/b ?",
            "`correlation_matrix` renvoie la matrice de corrélation (tableau NumPy) des résultats ; le coefficient "
            "cherché est hors diagonale : {l1}.",
            [U + "ufloat", U + "correlation_matrix"],
            f"from uncertainties import ufloat, correlation_matrix\na = ufloat({a}, {sa})\nb = ufloat({b}, {sb})\n"
            "print(round(float(correlation_matrix([a * b, a / b])[0][1]), 4))")


def cor_independance(rng):
    x, y = arr(rng.uniform(1, 10), 2), arr(rng.uniform(1, 10), 2)
    sx, sy = rng.choice([0.1, 0.2, 0.5]), rng.choice([0.1, 0.2, 0.5])
    return (f"Si je crée x = ufloat({x}, {sx}) et y = ufloat({y}, {sy}) séparément, sont-ils corrélés ? "
            "Et x avec x + y ?",
            "Deux appels à `ufloat` créent des variables indépendantes : cov(x, y) = {l1}. Une corrélation "
            "apparaît dès que des résultats partagent une variable : cov(x, x + y) = {l2}, la variance de x.",
            [U + "ufloat", U + "covariance_matrix"],
            f"from uncertainties import ufloat, covariance_matrix\nx = ufloat({x}, {sx})\ny = ufloat({y}, {sy})\n"
            "print(covariance_matrix([x, y])[0][1])\nprint(round(covariance_matrix([x, x + y])[0][1], 6))")


# ------------------------------------------------------------- unumpy_avance
def un_inverse(rng):
    while True:
        nom = [[arr(rng.uniform(1, 6), 1), arr(rng.uniform(-2, 2), 1)],
               [arr(rng.uniform(-2, 2), 1), arr(rng.uniform(1, 6), 1)]]
        if abs(nom[0][0] * nom[1][1] - nom[0][1] * nom[1][0]) > 2:
            break
    s = rng.choice([0.05, 0.1])
    return (f"Comment inverser la matrice {nom} quand chaque coefficient a une incertitude de {s} ?",
            "`unumpy.ulinalg.inv` inverse un tableau créé avec `unumpy.uarray` en propageant les incertitudes "
            "(`numpy.linalg.inv` refuse les tableaux d'objets). Valeurs nominales {l1}, incertitudes {l2}.",
            [U + "unumpy.uarray", U + "unumpy.ulinalg.inv", U + "unumpy.nominal_values", U + "unumpy.std_devs"],
            f"from uncertainties import unumpy\nM = unumpy.uarray({nom}, [[{s}, {s}], [{s}, {s}]])\n"
            "Minv = unumpy.ulinalg.inv(M)\nprint(unumpy.nominal_values(Minv).round(4).tolist())\n"
            "print(unumpy.std_devs(Minv).round(4).tolist())")


def un_somme(rng):
    n = rng.randint(3, 5)
    v = [arr(rng.uniform(5, 50), 1) for _ in range(n)]
    s = [rng.choice([0.1, 0.2, 0.5]) for _ in range(n)]
    return (f"J'ai les mesures {v} avec les incertitudes {s}, indépendantes. Comment obtenir leur somme et leur "
            "moyenne avec incertitude ?",
            "Une fois le tableau créé avec `unumpy.uarray`, les méthodes NumPy `sum()` et `mean()` propagent les "
            "incertitudes : somme {l1}, moyenne {l2}.",
            [U + "unumpy.uarray"],
            f"from uncertainties import unumpy\na = unumpy.uarray({v}, {s})\nprint(a.sum())\nprint(a.mean())")


def un_travail(rng):
    F = [arr(rng.uniform(-20, 20), 1) for _ in range(3)]
    d = [arr(rng.uniform(-5, 5), 2) for _ in range(3)]
    sF, sd = rng.choice([0.1, 0.5]), rng.choice([0.01, 0.05])
    return (f"Une force F = {F} N (± {sF} N par composante) déplace un objet de d = {d} m (± {sd} m par "
            "composante). Comment calculer le travail W = F·d avec l'incertitude ?",
            "Avec deux tableaux `unumpy.uarray`, `numpy.dot` fait le produit scalaire en propageant : W = {l1} J.",
            [U + "unumpy.uarray"],
            f"import numpy as np\nfrom uncertainties import unumpy\nF = unumpy.uarray({F}, [{sF}] * 3)\n"
            f"d = unumpy.uarray({d}, [{sd}] * 3)\nprint(np.dot(F, d))")


def un_norme(rng):
    x = [arr(rng.uniform(1, 10), 1) for _ in range(3)]
    y = [arr(rng.uniform(1, 10), 1) for _ in range(3)]
    s = rng.choice([0.1, 0.2])
    return (f"J'ai trois points de coordonnées x = {x} et y = {y}, chaque coordonnée à ± {s}. Comment calculer "
            "toutes les distances à l'origine d'un coup ?",
            "`unumpy.hypot` est la version élément par élément de `umath.hypot` : distances {l1}, "
            "incertitudes {l2}.",
            [U + "unumpy.uarray", U + "unumpy.hypot", U + "unumpy.nominal_values", U + "unumpy.std_devs"],
            f"from uncertainties import unumpy\nx = unumpy.uarray({x}, [{s}] * 3)\ny = unumpy.uarray({y}, [{s}] * 3)\n"
            "r = unumpy.hypot(x, y)\nprint(unumpy.nominal_values(r).round(3).tolist())\n"
            "print(unumpy.std_devs(r).round(3).tolist())")


def un_nan(rng):
    v = [arr(rng.uniform(1, 10), 2) for _ in range(4)]
    k = rng.randint(0, 3)
    v[k] = "float('nan')"
    liste = "[" + ", ".join("nan" if isinstance(e, str) else str(e) for e in v) + "]"
    return (f"Mon tableau de mesures contient une valeur manquante : {liste}, incertitude 0.1 partout. "
            "Comment repérer les nan dans le tableau de ufloat ?",
            "`unumpy.isnan` s'applique élément par élément à un tableau `unumpy.uarray` et renvoie un masque "
            "booléen : {l1}.",
            [U + "unumpy.uarray", U + "unumpy.isnan"],
            "from uncertainties import unumpy\na = unumpy.uarray([" + ", ".join(str(e) for e in v) + "], [0.1] * 4)\n"
            "print(unumpy.isnan(a).tolist())")


def un_angles(rng):
    x = [arr(rng.uniform(0.5, 5), 2) for _ in range(3)]
    y = [arr(rng.uniform(-5, 5), 2) for _ in range(3)]
    s = rng.choice([0.02, 0.05])
    return (f"Pour des vecteurs de composantes x = {x} et y = {y} (± {s}), comment obtenir leurs angles en degrés "
            "avec incertitude, sans boucle ?",
            "`unumpy.arctan2(y, x)` puis `unumpy.degrees`, versions vectorisées : angles {l1}, incertitudes {l2}.",
            [U + "unumpy.uarray", U + "unumpy.arctan2", U + "unumpy.degrees", U + "unumpy.nominal_values",
             U + "unumpy.std_devs"],
            f"from uncertainties import unumpy\nx = unumpy.uarray({x}, [{s}] * 3)\ny = unumpy.uarray({y}, [{s}] * 3)\n"
            "a = unumpy.degrees(unumpy.arctan2(y, x))\nprint(unumpy.nominal_values(a).round(2).tolist())\n"
            "print(unumpy.std_devs(a).round(2).tolist())")


# ------------------------------------------------------------------ attributs
def at_raccourcis(rng):
    v = arr(rng.uniform(1, 100), 2)
    s = sig(rng, v)
    return (f"Existe-t-il plus court que nominal_value et std_dev pour lire les deux parties de la mesure {v} ± {s} ?",
            "Oui : `x.n` et `x.s` sont des alias de `nominal_value` et `std_dev` : {l1}.",
            [U + "ufloat", U + "UFloat.n", U + "UFloat.s"],
            f"from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(x.n, x.s)")


def at_format(rng):
    v = arr(rng.uniform(1, 1000), 3)
    s = arr(v * rng.uniform(0.005, 0.03), 4)
    k = rng.choice([1, 2, 3])
    return (f"Comment obtenir la chaîne de {v} ± {s} avec {k} chiffre(s) significatif(s) sur l'incertitude, sans "
            "f-string ?",
            f"La méthode `format` d'un ufloat accepte la même spécification que `format()` : x.format('.{k}u') "
            "donne {l1}.",
            [U + "ufloat", U + "UFloat.format"],
            f"from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(x.format('.{k}u'))")


def at_modifier(rng):
    v = arr(rng.uniform(1, 20), 1)
    s, s2 = rng.choice([0.1, 0.2]), rng.choice([0.3, 0.5, 1.0])
    a, b = rng.randint(2, 5), rng.randint(1, 9)
    return (f"J'ai créé x = ufloat({v}, {s}) puis calculé y = {a}·x + {b}. Si je corrige ensuite l'incertitude de x "
            f"en {s2}, dois-je recalculer y ?",
            "Non : on peut affecter `x.std_dev` sur une variable créée par `ufloat`, et les résultats qui en "
            "dépendent en tiennent compte : y passe de {l1} à {l2}.",
            [U + "ufloat", U + "UFloat.std_dev"],
            f"from uncertainties import ufloat\nx = ufloat({v}, {s})\ny = {a} * x + {b}\nprint(y)\n"
            f"x.std_dev = {s2}\nprint(y)")


def at_budget(rng):
    m, a, t = arr(rng.uniform(1, 10), 2), arr(rng.uniform(1, 10), 2), arr(rng.uniform(1, 10), 2)
    sm, sa, st = sig(rng, m), sig(rng, a), sig(rng, t)
    return (f"Pour F = m·a·t avec m = {m} ± {sm}, a = {a} ± {sa} et t = {t} ± {st}, comment classer les trois "
            "mesures selon leur part dans la variance de F ?",
            "On donne un `tag` à chaque `ufloat` ; `error_components()` renvoie la contribution de chaque variable "
            "(en écart-type), qu'on élève au carré et divise par la variance totale. Parts en % : {l1}.",
            [U + "ufloat", U + "UFloat.error_components", U + "Variable.tag", U + "UFloat.s"],
            f"from uncertainties import ufloat\nm = ufloat({m}, {sm}, tag='m')\na = ufloat({a}, {sa}, tag='a')\n"
            f"t = ufloat({t}, {st}, tag='t')\nF = m * a * t\n"
            "parts = sorted(((v.tag, round(100 * c**2 / F.s**2, 1)) for v, c in F.error_components().items()),\n"
            "               key=lambda p: -p[1])\nprint(parts)")


def at_derivees(rng):
    x, y = arr(rng.uniform(1, 5), 2), arr(rng.uniform(1, 5), 2)
    return (f"Comment lire les dérivées partielles de z = x² / y en x = {x}, y = {y} (incertitudes 0.1) ?",
            "`z.derivatives` est un dictionnaire {variable : dérivée partielle} ; avec des `tag` on s'y retrouve "
            "facilement : {l1}.",
            [U + "ufloat", U + "UFloat.derivatives", U + "Variable.tag"],
            f"from uncertainties import ufloat\nx = ufloat({x}, 0.1, tag='x')\ny = ufloat({y}, 0.1, tag='y')\n"
            "z = x**2 / y\nprint({v.tag: round(d, 4) for v, d in z.derivatives.items()})")


# ----------------------------------------------------------------- inexistant
def _inex(faux, question, reponse, symboles, code):
    def g(rng):
        v = arr(rng.uniform(1, 50), 2)
        s = sig(rng, v)
        return (question.format(v=v, s=s), f"`{faux}` n'existe pas dans uncertainties 3.2.3. " + reponse,
                symboles, code.format(v=v, s=s), faux)
    return g


INEXISTANTS = [
    _inex(U + "UFloat.sigma", "Mon code appelle x.sigma pour lire l'écart-type de la mesure {v} ± {s} et lève "
          "AttributeError. Pourquoi ?", "L'écart-type s'appelle `std_dev` (alias `s`) : {l1}.",
          [U + "ufloat", U + "UFloat.std_dev"], "from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(x.std_dev)"),
    _inex(U + "covariance", "Donne-moi un exemple d'appel à uncertainties.covariance(x, y) pour x = {v} ± {s} et y = 2x.",
          "La fonction s'appelle `covariance_matrix` et prend une liste de résultats ; cov(x, y) = {l1}.",
          [U + "ufloat", U + "covariance_matrix"],
          "from uncertainties import ufloat, covariance_matrix\nx = ufloat({v}, {s})\ny = 2 * x\n"
          "print(round(covariance_matrix([x, y])[0][1], 6))"),
    _inex(U + "correlation", "Comment appeler uncertainties.correlation pour le coefficient de corrélation entre x = "
          "{v} ± {s} et x² ?", "Il faut `correlation_matrix` (liste de résultats, tableau NumPy en sortie) : {l1}.",
          [U + "ufloat", U + "correlation_matrix"],
          "from uncertainties import ufloat, correlation_matrix\nx = ufloat({v}, {s})\n"
          "print(round(float(correlation_matrix([x, x**2])[0][1]), 4))"),
    _inex(U + "UFloat.error", "x.error renvoie-t-il l'incertitude absolue ou relative de x = {v} ± {s} ?",
          "L'incertitude absolue est `std_dev` ; l'incertitude relative se calcule : {l1}.",
          [U + "ufloat", U + "UFloat.std_dev", U + "UFloat.nominal_value"],
          "from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(x.std_dev, round(x.std_dev / abs(x.nominal_value), 4))"),
    _inex(U + "umath.norm", "uncertainties.umath.norm(dx, dy) accepte-t-il dx = {v} ± {s} et dy = {s} ± 0.01 ?",
          "Pour √(dx² + dy²), il faut `umath.hypot` : {l1}.",
          [U + "ufloat", U + "umath.hypot"],
          "from uncertainties import ufloat, umath\nprint(umath.hypot(ufloat({v}, {s}), ufloat({s}, 0.01)))"),
    _inex(U + "unumpy.sum", "J'ai un tableau unumpy.uarray([{v}, {v}], [{s}, {s}]). Faut-il utiliser "
          "uncertainties.unumpy.sum pour le sommer ?", "La méthode NumPy `sum()` du tableau suffit : {l1}.",
          [U + "unumpy.uarray"], "from uncertainties import unumpy\na = unumpy.uarray([{v}, {v}], [{s}, {s}])\nprint(a.sum())"),
    _inex(U + "UFloat.to_latex", "x.to_latex() donne-t-il le code LaTeX de la mesure {v} ± {s} ?",
          "On utilise la spécification de format `L` : {l1}.",
          [U + "ufloat"], "from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(format(x, 'L'))"),
    _inex(U + "ufloat_from_tuple", "J'ai des tuples (valeur, incertitude) comme ({v}, {s}). Comment les convertir "
          "avec uncertainties.ufloat_from_tuple ?", "On dépaquette le tuple dans `ufloat` : ufloat(*t) donne {l1}.",
          [U + "ufloat"], "from uncertainties import ufloat\nt = ({v}, {s})\nprint(ufloat(*t))"),
    _inex(U + "umath.exp2", "Peut-on calculer 2**x avec uncertainties.umath.exp2 pour x = {v} ± {s} ?",
          "L'opérateur `**` fonctionne directement avec un ufloat en exposant : {l1}.",
          [U + "ufloat"], "from uncertainties import ufloat\nx = ufloat({v}, {s}) / 10\nprint(2 ** x)"),
    _inex(U + "unumpy.inv", "Pourquoi uncertainties.unumpy.inv lève-t-il AttributeError sur ma matrice "
          "[[{v}, 1], [1, {v}]] (± {s}) ?", "L'inverse est dans le sous-module `unumpy.ulinalg` : valeurs nominales {l1}.",
          [U + "unumpy.uarray", U + "unumpy.ulinalg.inv", U + "unumpy.nominal_values"],
          "from uncertainties import unumpy\nM = unumpy.uarray([[{v}, 1], [1, {v}]], [[{s}] * 2] * 2)\n"
          "print(unumpy.nominal_values(unumpy.ulinalg.inv(M)).round(5).tolist())"),
    _inex(U + "UFloat.confidence_interval", "Comment obtenir l'intervalle à 95 % de {v} ± {s} avec "
          "x.confidence_interval(0.95) ?", "On le calcule : pour une loi normale, n ± 1,96·s donne {l1}.",
          [U + "ufloat", U + "UFloat.n", U + "UFloat.s"],
          "from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(round(x.n - 1.96 * x.s, 4), round(x.n + 1.96 * x.s, 4))"),
    _inex(U + "unumpy.uarray_fromstr", "uncertainties.unumpy.uarray_fromstr peut-il lire la liste "
          "[\"{v}+/-{s}\", \"{v}(1)\"] ?", "On lit chaque chaîne avec `ufloat_fromstr` puis on extrait "
          "les parties avec `unumpy.nominal_values` et `unumpy.std_devs` : {l1}.",
          [U + "ufloat_fromstr", U + "unumpy.nominal_values", U + "unumpy.std_devs"],
          "from uncertainties import ufloat_fromstr, unumpy\nimport numpy as np\n"
          "a = np.array([ufloat_fromstr(c) for c in [\"{v}+/-{s}\", \"{v}(1)\"]])\n"
          "print(unumpy.nominal_values(a).tolist(), unumpy.std_devs(a).tolist())"),
    _inex(U + "correlated_ufloats", "Quels arguments prend uncertainties.correlated_ufloats pour deux mesures "
          "{v} et {s} de covariance 0.001 ?", "La fonction s'appelle `correlated_values(valeurs, matrice_de_covariance)` : {l1}.",
          [U + "correlated_values"], "from uncertainties import correlated_values\n"
          "a, b = correlated_values([{v}, {s}], [[0.01, 0.001], [0.001, 0.01]])\nprint(a, b)"),
    _inex(U + "UFloat.nominal", "x.nominal renvoie-t-il la valeur centrale de {v} ± {s} ?",
          "L'attribut s'appelle `nominal_value` (alias `n`) : {l1}.",
          [U + "ufloat", U + "UFloat.nominal_value"], "from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(x.nominal_value)"),
    _inex(U + "umath.square", "Faut-il uncertainties.umath.square pour élever {v} ± {s} au carré ?",
          "`x**2` suffit, l'incertitude est propagée : {l1}.",
          [U + "ufloat"], "from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(x**2)"),
    _inex(U + "unumpy.std", "Dans uncertainties, unumpy.std renvoie-t-il les incertitudes d'un tableau "
          "uarray([{v}, {s}], [0.1, 0.2]) ?", "Les incertitudes s'obtiennent avec `unumpy.std_devs` : {l1}.",
          [U + "unumpy.uarray", U + "unumpy.std_devs"],
          "from uncertainties import unumpy\nprint(unumpy.std_devs(unumpy.uarray([{v}, {s}], [0.1, 0.2])).tolist())"),
    _inex(U + "UFloat.uncertainty_percent", "x.uncertainty_percent donne-t-il l'incertitude en % de {v} ± {s} ?",
          "On la calcule à partir de `std_dev` et `nominal_value` : {l1} %.",
          [U + "ufloat", U + "UFloat.std_dev", U + "UFloat.nominal_value"],
          "from uncertainties import ufloat\nx = ufloat({v}, {s})\nprint(round(100 * x.std_dev / abs(x.nominal_value), 3))"),
    _inex(U + "unumpy.weighted_mean", "Comment faire une moyenne pondérée de uarray([{v}, {v}], [{s}, 0.5]) avec "
          "unumpy.weighted_mean ?", "On la calcule avec les poids 1/σ² tirés de `unumpy.std_devs` : {l1}.",
          [U + "unumpy.uarray", U + "unumpy.std_devs"],
          "from uncertainties import unumpy\na = unumpy.uarray([{v}, {v}], [{s}, 0.5])\n"
          "w = 1 / unumpy.std_devs(a)**2\nprint((a * w).sum() / w.sum())"),
]


# -------------------------------------------------------------------- limites
def li_premier_ordre(rng):
    s = rng.choice([0.05, 0.1, 0.2])
    return (f"Pourquoi x**2 avec x = 0 ± {s} donne-t-il une incertitude nulle ?",
            "uncertainties propage au premier ordre (par les dérivées) : en 0, la dérivée de x² est nulle, donc "
            "l'incertitude calculée aussi ({l1}) ; de même pour cos en 0 ({l2}). C'est une limite de la méthode "
            "linéaire, à garder en tête pour les fonctions très non linéaires.",
            [U + "ufloat", U + "umath.cos"],
            f"from uncertainties import ufloat, umath\nx = ufloat(0, {s})\nprint(x**2)\nprint(umath.cos(x))")


def li_egalite(rng):
    v, s = arr(rng.uniform(1, 20), 1), rng.choice([0.1, 0.2])
    return (f"Pourquoi ufloat({v}, {s}) == ufloat({v}, {s}) vaut-il False ?",
            "Chaque appel à `ufloat` crée une variable aléatoire indépendante : deux variables différentes ne sont "
            "pas égales (a == b, a == a : {l1}), et a − b garde une incertitude : {l2}.",
            [U + "ufloat"],
            f"from uncertainties import ufloat\na = ufloat({v}, {s})\nb = ufloat({v}, {s})\nprint(a == b, a == a)\nprint(a - b)")


def li_uniforme(rng):
    v, h = arr(rng.uniform(1, 100), 2), rng.choice([0.05, 0.1, 0.5])
    return (f"Mon appareil donne une tolérance de ± {h} (loi uniforme). Quelle incertitude passer à ufloat pour la "
            f"lecture {v} ?",
            "uncertainties ne manipule que des écarts-types : pour une loi uniforme de demi-largeur h, σ = h/√3, "
            "d'où x = {l1}. La propagation reste linéaire et ne garde pas la forme de la loi.",
            [U + "ufloat"],
            f"import math\nfrom uncertainties import ufloat\nx = ufloat({v}, {h} / math.sqrt(3))\nprint(x)")


def li_float(rng):
    v = arr(rng.uniform(1, 100), 2)
    s = sig(rng, v)
    return (f"Pourquoi float(x) échoue-t-il pour x = ufloat({v}, {s}), et comment récupérer le nombre ?",
            "Un ufloat ne se convertit pas en float ({l1}), pour ne pas perdre l'incertitude sans le voir ; on lit "
            "explicitement `x.nominal_value` : {l2}.",
            [U + "ufloat", U + "UFloat.nominal_value"],
            f"from uncertainties import ufloat\nx = ufloat({v}, {s})\ntry:\n    float(x)\nexcept TypeError:\n"
            "    print('TypeError')\nprint(x.nominal_value)")


CATEGORIES = {
    "physique": [phy_energie, phy_masse_volumique, phy_pendule, phy_snell, phy_decibels, phy_parallele,
                 phy_distance, phy_rc, phy_rendement, phy_gaz, phy_decroissance],
    "correlations": [cor_ajustement, cor_difference, cor_matrice3, cor_coef, cor_independance],
    "unumpy_avance": [un_inverse, un_somme, un_travail, un_norme, un_nan, un_angles],
    "attributs": [at_raccourcis, at_format, at_modifier, at_budget, at_derivees],
    "limites": [li_premier_ordre, li_egalite, li_uniforme, li_float],
}
NB_TRAIN = {"physique": 18, "correlations": 13, "unumpy_avance": 12, "attributs": 10, "inexistant": 15, "limites": 7}
NB_TEST = {"physique": 3, "correlations": 3, "unumpy_avance": 2, "attributs": 2, "inexistant": 3, "limites": 2}


def executer(code):
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30)
    if p.returncode:
        raise RuntimeError(f"le code échoue :\n{code}\n{p.stderr}")
    return [l.strip() for l in p.stdout.strip().splitlines()]


def exemple(id_, cat, gen, rng):
    sortie = gen(rng)
    question, reponse, symboles, code = sortie[:4]
    if len(sortie) == 5 and evaluer.symbole_existe(sortie[4]):
        raise RuntimeError(f"{id_} : le faux nom {sortie[4]} existe")
    for s in symboles:
        if not evaluer.symbole_existe(s):
            raise RuntimeError(f"{id_} : symbole inexistant {s}")
    lignes = executer(code)
    reponse = reponse.replace("{l1}", lignes[0]).replace("{l2}", lignes[1] if len(lignes) > 1 else "")
    assistant = json.dumps({"reponse": reponse, "symboles": symboles, "code": code}, ensure_ascii=False)
    return {"id": id_, "categorie": cat,
            "messages": [{"role": "system", "content": SYSTEME}, {"role": "user", "content": question},
                         {"role": "assistant", "content": assistant}],
            "auteur": "B", "origine": "genere_script_ia", "relu_main": False, "verifie_par": ""}


def generer(nb, prefixe, graine, inexistants, deja_vus):
    rng, out = random.Random(graine), []
    for cat, n in nb.items():
        gens = inexistants if cat == "inexistant" else CATEGORIES[cat]
        k = 0
        while sum(e["categorie"] == cat for e in out) < n:
            e = exemple(f"{prefixe}{len(out) + 1:03d}", cat, gens[k % len(gens)], rng)
            k += 1
            q = e["messages"][1]["content"]
            if q not in deja_vus:
                deja_vus.add(q)
                out.append(e)
    rng.shuffle(out)
    for i, e in enumerate(out, 1):
        e["id"] = f"{prefixe}{i:03d}"
    return out


def ecrire(chemin, exemples):
    with open(chemin, "w", encoding="utf-8") as f:
        for e in exemples:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"{chemin} : {len(exemples)} exemples")


def main():
    """Arguments facultatifs : fichiers JSONL dont les questions ne doivent pas être reprises
    (par défaut data/lora/train_A.jsonl et test_A.jsonl)."""
    deja_vus = set()
    exclus = sys.argv[1:] or [os.path.join(RACINE, "data", "lora", f) for f in ("train_A.jsonl", "test_A.jsonl")]
    for chemin in exclus:  # pas de doublon avec les exemples de A
        if os.path.exists(chemin):
            deja_vus |= {e["messages"][1]["content"] for e in evaluer.lire_jsonl(chemin)}
    # les faux noms de test ne sont jamais vus à l'entraînement
    train = generer(NB_TRAIN, "LB", 2026, INEXISTANTS[:15], deja_vus)
    test = generer(NB_TEST, "LTB", 1203, INEXISTANTS[15:], deja_vus)
    os.makedirs(os.path.join(RACINE, "data", "lora"), exist_ok=True)
    ecrire(os.path.join(RACINE, "data", "lora", "train_B.jsonl"), train)
    ecrire(os.path.join(RACINE, "data", "lora", "test_B.jsonl"), test)


if __name__ == "__main__":
    main()
