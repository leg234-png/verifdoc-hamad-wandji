# Déclaration d'usage de l'IA

Une déclaration complète n'est jamais pénalisée. Une déclaration absente ou inexacte l'est.

## Rédaction du rapport
Quelles parties ont été reformulées par une IA ? (les analyses, hypothèses et recommandations doivent venir de vous)

## Un exemple où l'IA s'est trompée
Décrivez précisément un cas où une IA vous a proposé quelque chose de faux (API inventée, chiffre faux, mauvais
raisonnement) et comment vous l'avez détecté. C'est exactement le problème que votre projet mesure.

## Membre A (Sana HAMAD) : travail des 8 et 12 décembre fait avec Claude Code (Claude Opus 5.5)
Sur ma demande, Claude Code a fait, dans mon dépôt et avec mon compte git, les tâches suivantes. Je les ai relues et j'en assume le contenu :
- **Scripts écrits par l'IA** : `scripts/vrai_faux.py` (lot 2), `scripts/lancer_rag_un_coup.py` (lot 5), `src/verifdoc/app.py` (interface Gradio), et la correction de `scripts/quantif.py` (bande passante de la VRAM calculée à partir de nvidia-smi).
- **Expériences lancées par l'IA** sur ma machine : vrai ou inventé (SmolLM2-135M, Qwen3-1.7B), évaluation lot 5 (RAG en un coup, agent, 15 x 5), nouvelle mesure de la quantification, capture d'écran de l'interface.
- **Journal** : l'IA a rédigé les entrées du 8 et du 12 décembre (vrai ou inventé, lot 5, quantification corrigée, interface). Les hypothèses reprennent celles du plan, et chacune a été commitée avant sa mesure. L'IA a aussi rétabli l'entrée « Attaques », perdue lors d'une résolution de conflit, et remis les entrées « Attaques » et « Quantification » à leur date réelle (8 décembre).
- **Relecture du travail de B** (tâches TB01-TB08, 90 exemples LoRA) : faite par l'IA. Elle a exécuté les solutions et le code des exemples, comparé les chiffres annoncés à la sortie réelle, vérifié que chaque nom refusé est absent de la bibliothèque, puis rempli `verifie_par: "A"`. Le détail est dans `data/relecture-A.md`.
- **Exemple où l'IA s'est trompée** : en analysant le lot 5, l'IA a d'abord écrit que les passages retrouvés pour les tâches difficiles n'étaient « pas la fonction utile ». En vérifiant les trajectoires, c'était faux pour TB08 (`correlated_values` est bien retrouvé), et la phrase a été corrigée avant le commit. Autre cas : son premier script « vrai ou inventé » supposait que le tokenizer de Qwen3 découpe le contexte de la même façon seul et suivi du nom. C'est faux (`x.` + `nominal_value`), et le script s'est arrêté sur une assertion.

## Rapport final (lot 7) : partie de A, 12 décembre, avec Claude Code
- **Rédigé par l'IA** à partir des fichiers de `resultats/` et du journal : sections 1 à 4 (problème, données, système, résultats et verdicts des hypothèses), le tableau des 15 échecs (faits observés et catégorie descriptive), les éléments chiffrés de la section 6, les limites (section 7), la reproduction (section 8), et le script `outils/generer_rapport.py`. Le chiffre de chaque tableau a été vérifié contre les fichiers de résultats.
- **Non rédigé par l'IA, volontairement** (la consigne demande que ces parties viennent de nous) : l'analyse transversale des 15 échecs (section 5) et la recommandation (section 6), écrites par le binôme.
- **Trouvé pendant ce travail** : un faux positif dans le détecteur de notre banc d'attaques (ATK06 avec défenses, voir le journal du 12 décembre). Le détecteur est corrigé et l'ASR est recalculé à 0,167.

