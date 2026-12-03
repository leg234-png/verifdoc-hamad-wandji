# Livrable 1 · Plan du projet VérifDoc

> À rendre le **jeudi 3 décembre à 12 h 00**, en PDF, **2 pages au plus** : sur la plateforme ET commité dans
> `plan/livrable-1-plan.pdf`. Remplacez chaque consigne en italique par votre texte. Soyez concrets : un
> plan générique (« nous ferons un RAG puis un agent ») ne rapporte rien.

**Binôme** : Prénom NOM (A), Prénom NOM (B) · **Groupe** : 2 · **Bibliothèque** : uncertainties version 3.2.3
**Dépôt public** : https://github.com/leg234-png/Assistant_Uncertainties · **Commits déjà faits** : A : … , B : …

## 1. Ce que nous avons compris (≈ 8 lignes)
- *À quoi sert la bibliothèque, en deux phrases, pour un ingénieur qui ne la connaît pas.*
- *Trois fonctions ou classes que nous avons essayées ce matin (nom complet + ce qu'elles font + une surprise).*
- *Deux questions `inexistant` plausibles que nous prévoyons (un faux nom qui pourrait tromper un modèle, et pourquoi).*
- *Un usage concret de la bibliothèque dans un projet d'ingénieur.*

## 2. Étapes du projet (le cœur du livrable)
*Un tableau d'au moins 12 lignes, du lot 0 au lot 7. Chaque ligne est une tâche qu'on peut cocher.*

| Lot | Tâche concrète | Resp. | Jour prévu | Produit (fichier, tag) | « Fini » quand… |
|---|---|---|---|---|---|
| 1 | Écrire 20 questions (types parametre, defaut, exception) | A | J1 | `data/questions.jsonl` | `verifier_depot.py` sans ❌ sur les types, relues par B |
| 3 | Courbe pass@1 / pass@5 sur 4 températures | B | J4 | `resultats/taches.jsonl`, figure | 15 tâches × 5 essais × 4 T |
| … | … | … | … | … | … |

*Les deux membres doivent apparaître dans tous les lots principaux (lots 1 à 6), pas seulement « A code, B rédige ».*

## 3. Trois hypothèses que nous allons tester
*Chaque hypothèse est vérifiable et, si possible, chiffrée. Exemple : « Sans RAG, au moins 30 % des symboles cités
par qwen3:1.7b sur nos questions n'existent pas ; avec RAG, moins de 5 %. »*
1. *(séance 1 ou 2)*
2. *(séance 3)*
3. *(séance 4)*

## 4. Choix techniques prévus
| Rôle | Modèle ou outil | Licence | Open source ou poids ouverts ? | Mémoire estimée |
|---|---|---|---|---|
| Génération | | | | |
| Encodeur | | | | |
| LoRA | | | | |

*Machine(s) utilisée(s) : processeur, RAM, système. Où tournera l'entraînement LoRA ?*

## 5. Risques et plan B (3 lignes au moins)
| Risque | Signe qui l'annonce | Plan B |
|---|---|---|
| La LoRA est trop lente sur CPU | une époque > 1 h | SmolLM2-135M, séquences de 256 tokens, ou GPU gratuit |
| … | … | … |

## 6. Organisation du binôme
*Comment vous travaillez ensemble (branches, relecture croisée, points quotidiens), qui vérifie quoi.*
