"""Complète le corpus VérifDoc d'uncertainties (lot 1, membre A).

Pourquoi : `outils/extraire_doc.py` (kit, non modifié) déduplique les symboles par
(module d'origine, __qualname__). Or toutes les fonctions de `umath` et de `unumpy`
sont fabriquées par le même « wrapper » : elles partagent un même __qualname__
(ex. `f_with_affine_output`) et seule la première est gardée. Résultat : `umath.sin`,
`umath.sqrt`, `unumpy.exp`... manquent au corpus fourni.

Ce script :
  1. relit le corpus du kit (data/corpus/uncertainties.jsonl, docstrings) ;
  2. ajoute toutes les fonctions publiques de `uncertainties.umath` et
     `uncertainties.unumpy` absentes (docstring + signature, même format) ;
  3. découpe le guide utilisateur officiel (fichiers .rst de la version 3.2.3,
     licence BSD) en sections -> data/corpus/guide.jsonl ;
  4. affiche la taille du corpus (symboles, caractères, mots).

Usage (depuis la racine du dépôt) :
    python outils/completer_corpus.py --guide chemin/vers/doc_rst/
Les .rst se téléchargent ainsi (voir data/SOURCES.md) :
    https://raw.githubusercontent.com/lmfit/uncertainties/3.2.3/doc/<nom>.rst
Bibliothèque standard + uncertainties seulement.
"""
import argparse
import importlib
import inspect
import json
import os
import re

GUIDES = ["index", "user_guide", "numpy_guide", "formatting", "tech_guide"]
SOULIGNE = re.compile(r"^([=\-~^\"'`#*+])\1{3,}\s*$")


def lire_jsonl(chemin):
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def ecrire_jsonl(chemin, lignes):
    with open(chemin, "w", encoding="utf-8") as f:
        for l in lignes:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")


def signature_de(obj):
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        return ""


def fonctions_manquantes(existants, version):
    ajouts = []
    for nom_mod in ("uncertainties.umath", "uncertainties.unumpy"):
        mod = importlib.import_module(nom_mod)
        noms = getattr(mod, "__all__", None) or [n for n in dir(mod) if not n.startswith("_")]
        for nom in sorted(noms):
            obj = getattr(mod, nom, None)
            ident = f"{nom_mod}.{nom}"
            if ident in existants or obj is None or inspect.ismodule(obj) or not callable(obj):
                continue
            doc = inspect.getdoc(obj) or ""
            if not doc:
                continue
            ajouts.append({"id": ident, "type": "classe" if inspect.isclass(obj) else "fonction",
                           "module": nom_mod, "signature": signature_de(obj), "doc": doc,
                           "version": version, "source": "docstring (ajout completer_corpus.py)"})
    return ajouts


def sections_rst(nom_fichier, texte, version):
    """Découpe un .rst en sections (titre = ligne suivie d'un soulignement)."""
    lignes = texte.splitlines()
    sections, titre, courant = [], nom_fichier, []
    i = 0
    while i < len(lignes):
        l = lignes[i]
        if i + 1 < len(lignes) and l.strip() and SOULIGNE.match(lignes[i + 1]) and not SOULIGNE.match(l):
            if "".join(courant).strip():
                sections.append((titre, "\n".join(courant).strip()))
            titre, courant = l.strip(), []
            i += 2
            continue
        if SOULIGNE.match(l):  # surlignement d'un titre
            i += 1
            continue
        courant.append(l)
        i += 1
    if "".join(courant).strip():
        sections.append((titre, "\n".join(courant).strip()))
    out = []
    for n, (t, corps) in enumerate(sections):
        out.append({"id": f"guide.{nom_fichier}#{n}", "type": "guide", "module": "uncertainties",
                    "titre": t, "signature": "", "doc": corps, "version": version,
                    "source": f"doc/{nom_fichier}.rst (uncertainties {version}, BSD)"})
    return out


def taille(lignes):
    return len(lignes), sum(len(l["doc"]) for l in lignes), sum(len(l["doc"].split()) for l in lignes)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", default="data/corpus/uncertainties.jsonl")
    ap.add_argument("--guide", help="dossier contenant les .rst du guide utilisateur")
    ap.add_argument("--sortie-guide", default="data/corpus/guide.jsonl")
    a = ap.parse_args()

    from importlib.metadata import version as v
    version = v("uncertainties")
    corpus = lire_jsonl(a.corpus)
    avant = taille(corpus)
    ajouts = fonctions_manquantes({l["id"] for l in corpus}, version)
    corpus += ajouts
    ecrire_jsonl(a.corpus, corpus)
    print(f"docstrings : {avant[0]} -> {len(corpus)} symboles (+{len(ajouts)} umath/unumpy)")
    print("  ajoutés :", ", ".join(x["id"].split(".", 1)[1] for x in ajouts))

    guide = []
    if a.guide:
        for nom in GUIDES:
            chemin = os.path.join(a.guide, nom + ".rst")
            if os.path.exists(chemin):
                with open(chemin, encoding="utf-8") as f:
                    guide += sections_rst(nom, f.read(), version)
            else:
                print(f"[absent] {chemin}")
        ecrire_jsonl(a.sortie_guide, guide)

    print("\n| partie | entrées | caractères | mots |\n|---|---|---|---|")
    for nom, l in [("docstrings (kit)", corpus[:avant[0]]), ("docstrings ajoutées", ajouts),
                   ("guide utilisateur", guide), ("total", corpus + guide)]:
        n, c, m = taille(l)
        print(f"| {nom} | {n} | {c} | {m} |")
    print("\n(tokens : voir scripts/tokenisation.py, colonne corpus)")


if __name__ == "__main__":
    main()
