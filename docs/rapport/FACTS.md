# Chiffres mesurés

Mesurés le 29 décembre 2026 sur un seul PC (16 processeurs logiques, 14 Gio de mémoire), sous Linux.
Refaites la mesure avant de citer un chiffre si le code a changé.

## Tests

| Fait | Valeur | Commande |
|---|---|---|
| Tests du contrat | 32 réussis | `./scripts/test-contracts.sh` |
| Tests de l'API, chaîne de test locale | 45 réussis | `.venv/bin/pytest backend` |
| Tests du sceau et de l'économie | 11 réussis | `cd frontend && npm test` |
| Tests dans le navigateur, Chromium | 11 réussis sur les 4 nœuds | `./e2e/run.sh` |
| Tests dans le navigateur, Firefox | 10 réussis, avant les corrections de la réinitialisation et de l'écran pharmacien ; pas relancés en entier depuis | `BROWSER=firefox ./e2e/run.sh` |
| Tests de l'API sur les 4 nœuds Besu | 41 réussis, 1 ignoré, 1 en échec à cause du test lui-même, corrigé puis relancé avec succès. Fait avant les 2 derniers ajouts de tests | `AUTHLOT_TEST_RPC=http://127.0.0.1:8545,... .venv/bin/pytest backend` |

## Réseau

| Fait | Valeur | Commande |
|---|---|---|
| Temps par bloc, 4 nœuds en marche (15 derniers blocs) | 2,0 s | `eth_getBlockByNumber` |
| Mémoire par nœud | 326 à 381 Mio | `docker stats --no-stream` |
| Vérification d'une boîte avec un nœud arrêté (chacun des 4) | 1,4 à 7,5 s (sur plusieurs exécutions) | `./e2e/run.sh -s` |
| Réinitialisation avec un nœud arrêté | 17,3 s (Chromium), 18,6 s (Firefox, mesure antérieure) | `./e2e/run.sh -s` |
| Réinitialisation après l'arrêt de 2 nœuds | 36,7 s (45,4 s à une autre exécution) | `./e2e/run.sh -s` |
| Reprise après un blocage de 15, 45 et 120 s, en redémarrant seulement les 2 nœuds arrêtés | 40, 136 et 266 s | `./chain/recovery-experiment.sh` |

## Application

| Fait | Valeur | Où le vérifier |
|---|---|---|
| Fonctions du contrat appelables | 7 : `approveMember`, `registerLot`, `getLot`, `ship`, `accept`, `activateBox`, `recallLot` | `contracts/src/AuthLot.sol` |
| Écrans | 11 : accueil, page client, démonstration, fabricant, distributeur, pharmacien, régulateur, réseau, explorateur, économie, limites | `frontend/src/main.tsx` |
| Vidéo de démonstration | 1920x1080, 3 min 47 | `./e2e/record.sh` |
