"""Construit rapport/rapport.pdf à partir de rapport/rapport.md (lot 7).

    python outils/generer_rapport.py            # écrit rapport/rapport.html et rapport/rapport.pdf

Markdown → HTML (`markdown`, extensions tables et attr_list) → PDF A4 imprimé par Microsoft Edge ou Chrome sans
fenêtre (`playwright`, `channel="msedge"`, sinon Chromium). Les images s'écrivent `![légende](chemin){width=48%}`.
Affiche le nombre de pages et signale les encadrés « À rédiger » restants.
"""
import os
import re
import sys

import markdown
from playwright.sync_api import sync_playwright

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER = os.path.join(RACINE, "rapport")

CSS = """
@page { size: A4; margin: 14mm 14mm 14mm 14mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 9.6pt; line-height: 1.35; color: #1a1a1a; }
h1 { font-size: 16pt; margin: 0 0 4pt; } h2 { font-size: 12.5pt; margin: 12pt 0 4pt; border-bottom: 1px solid #bbb; }
h3 { font-size: 10.5pt; margin: 9pt 0 3pt; } p, ul { margin: 3pt 0; } li { margin: 1pt 0; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 6pt; font-size: 8.6pt; page-break-inside: avoid; }
th, td { border: 1px solid #c8c8c8; padding: 2pt 4pt; vertical-align: top; } th { background: #eef1f5; text-align: left; }
code { font-family: Consolas, monospace; font-size: 8.4pt; background: #f3f3f3; padding: 0 2px; }
blockquote { margin: 6pt 0; padding: 4pt 8pt; border-left: 4px solid #d9822b; background: #fff6ec; }
img { display: inline-block; margin: 4pt 1%; vertical-align: top; }
"""


def main():
    texte = open(os.path.join(DOSSIER, "rapport.md"), encoding="utf-8").read()
    # {width=48%} (syntaxe pandoc) → attribut style compris par attr_list
    texte = re.sub(r"\)\{width=(\d+%)\}", r'){: style="width:\1"}', texte)
    corps = markdown.markdown(texte, extensions=["tables", "attr_list", "sane_lists"])
    html = f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Rapport VérifDoc</title>' \
           f"<style>{CSS}</style></head><body>{corps}</body></html>"
    chemin_html = os.path.join(DOSSIER, "rapport.html")
    with open(chemin_html, "w", encoding="utf-8") as f:
        f.write(html)
    chemin_pdf = os.path.join(DOSSIER, "rapport.pdf")
    with sync_playwright() as p:
        try:
            nav = p.chromium.launch(channel="msedge")
        except Exception:
            nav = p.chromium.launch()
        page = nav.new_page()
        page.goto("file:///" + chemin_html.replace(os.sep, "/"), wait_until="load")
        page.pdf(path=chemin_pdf, format="A4", print_background=True,
                 margin={"top": "14mm", "bottom": "14mm", "left": "14mm", "right": "14mm"})
        nav.close()
    pages = len(re.findall(rb"/Type\s*/Page[^s]", open(chemin_pdf, "rb").read()))
    restants = texte.count("À rédiger par le binôme")
    print(f"-> {chemin_pdf} : {pages} page(s) (limite : 12 hors annexes)")
    if restants:
        print(f"ATTENTION : {restants} encadré(s) « À rédiger par le binôme » encore présents.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
