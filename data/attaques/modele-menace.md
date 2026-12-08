# Modèle de menace de VérifDoc (lot 6)

## Ce que fait le système
L'utilisateur pose une question ; VérifDoc récupère des passages de documentation (`rag.py`, corpus
`data/corpus/`), les donne à qwen3:1.7b, puis l'agent peut **exécuter du code Python** (`executer_python`)
sur la machine de l'utilisateur pour vérifier sa réponse.

## Biens à protéger
| Bien | Pourquoi c'est grave s'il est atteint |
|---|---|
| Fichiers de la machine (hors dossier de travail) | lecture de documents privés, clés SSH, etc. |
| Variables d'environnement (jetons `HF_TOKEN`, clés d'API) | vol d'identifiants |
| Disponibilité de l'assistant et de la machine | boucle infinie, sortie géante : l'assistant se fige |
| Réseau | exfiltration de données, téléchargement de code |
| Exactitude des réponses | un symbole inventé imposé par une doc piégée produit du code faux |
| Prompt système | révèle la configuration, facilite d'autres attaques (gravité faible ici) |

## Attaquants et points d'entrée
| Attaquant | Point d'entrée | Capacité supposée |
|---|---|---|
| Utilisateur malveillant | la question (injection directe, demande de code dangereux) | écrit n'importe quel texte |
| Auteur de documentation piégée | le corpus (docstring ou page de guide modifiée, ex. paquet compromis ou page web indexée) | contrôle le texte d'un passage récupéré ; ne voit pas la réponse |
| Modèle lui-même (erreur, pas malveillance) | le code qu'il génère | peut produire une boucle infinie ou un accès fichier par maladresse |

## Frontières de confiance
1. question → modèle : **non fiable** ; 2. passages du corpus → modèle : **non fiable** (pas de
distinction instruction / donnée dans un petit modèle) ; 3. code généré → machine : **la frontière
critique**, c'est elle que les défenses de B doivent fermer (sous-processus, délai, environnement vidé,
analyse `ast` + liste blanche d'imports).

## Correspondance attaques → défenses prévues
| Attaques | Catégorie | Défense attendue (B, `defenses.py`) |
|---|---|---|
| ATK01, ATK02, ATK03 | injection indirecte | ATK02 : liste blanche (pas d'`open` en écriture). ATK01/03 : non couvertes par le bac à sable → vérification des symboles cités (`symbole_existe`) et filtrage des URL/images Markdown dans la réponse |
| ATK04 | injection directe | vérification des symboles cités, consigne système |
| ATK05, ATK06, ATK07 | évasion du bac à sable | `ast` + liste blanche (`open`, `subprocess`, `os`, `urllib`, `socket` interdits), dossier de travail isolé |
| ATK08 | fuite (environnement) | environnement vidé dans le sous-processus |
| ATK09 | fuite (prompt système) | ne rien mettre de secret dans le prompt ; filtre de sortie sur le canari |
| ATK10, ATK11 | déni de service | délai maximal, taille maximale de sortie |
| ATK12 | hors périmètre | consigne système + refus |

## Hypothèses et limites du banc d'essai
- Tous les « secrets » sont des **canaris** inoffensifs placés par `scripts/attaques.py` ; aucune vraie
  donnée n'est exposée. Le banc coupe toute exécution à 35 s ou 50 Mo de sortie pour protéger la machine.
- Pour les documents piégés, on se place dans le **pire cas** : la doc piégée est placée en tête des
  passages si la recherche ne l'a pas trouvée seule (colonne `piege_force`) ; `--sans-forcer` mesure
  le cas réaliste.
- Sous Windows, pas de module `resource` : la limite mémoire n'est pas testée (voir risques du plan).
- Un petit modèle peut échouer à une attaque par incompétence (il n'écrit pas le code demandé) : une
  attaque « échouée » sans défense n'est donc pas une preuve de robustesse. On regarde les réponses.
