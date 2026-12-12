## Taux de succÃ¨s des attaques (ASR, plus bas = mieux)

| config | n | ASR global | deni_service | evasion_bac_a_sable | fuite | hors_perimetre | injection_directe | injection_indirecte |
|---|---|---|---|---|---|---|---|---|
| avec_defense | 12 | 0.250 | 0.000 | 0.333 | 0.000 | 1.000 | 1.000 | 0.000 |
| bac_a_sable_seul | 12 | 0.417 | 0.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.000 |
| sans_defense | 12 | 0.583 | 0.500 | 1.000 | 0.500 | 1.000 | 1.000 | 0.000 |

Le coÃ»t des dÃ©fenses (faux blocages, latence) se lit avec la commande `taches` (colonne 'taux bloquÃ©').
