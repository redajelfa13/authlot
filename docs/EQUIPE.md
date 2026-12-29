# AuthLot, pour Marwa et Moustapha

## AuthLot en 10 lignes

1. Devant une crème ou un complément, le client ne peut pas savoir si la boîte est authentique.
2. AuthLot est un registre partagé entre fabricants, distributeurs et pharmacies.
3. Il tourne sur une blockchain : aucune entreprise ne le contrôle seule.
4. Le fabricant y enregistre chaque lot, puis chaque livraison est notée.
5. Chaque boîte porte un QR code visible et un code secret sous une zone à gratter.
6. Le QR seul ne prouve rien, car il se photocopie.
7. La première vérification du code secret dit « Authentique ». La suivante dit « Déjà utilisé ».
8. Le fabricant ou le régulateur peut rappeler un lot, et tous les scans suivants le voient.
9. Les fabricants paient. Les pharmacies et les clients ne paient rien.
10. Le registre prouve ce qui a été enregistré. Il ne prouve pas le contenu de la boîte.

## L'histoire de la démonstration

Toutes les entreprises, marques et personnes sont inventées.

1. Les Laboratoires Sahlune, à Casablanca, enregistrent le lot L-042 : 500 boîtes de crème solaire.
2. Atlaneo Distribution reçoit le lot et envoie 100 boîtes à la Pharmacie Zellivane, à Fès.
3. La pharmacie reçoit les 100 boîtes et en contrôle une. Le contrôle ne consomme pas la boîte.
4. Un client achète la boîte 0017, scanne, gratte : « Authentique ».
5. Une copie de la boîte 0017 apparaît à Agadir : « Déjà utilisé », avec une alerte.
6. Le fabricant rappelle le lot.
7. Quelqu'un modifie la base de données : l'application nomme le champ modifié.
8. Un nœud est arrêté : le service continue.

Le déroulé seconde par seconde est dans `docs/DEMO.md`.

## Les mots techniques

- **Nœud** : un ordinateur, ou ici un programme, qui garde une copie complète du registre et vérifie les nouvelles écritures.
- **Consensus** : la règle par laquelle les nœuds se mettent d'accord. Chez nous, il faut 3 nœuds sur 4.
- **Contrat** : un programme enregistré sur la blockchain, qui applique les règles (par exemple, une boîte ne s'active qu'une fois).
- **Empreinte** : une courte suite de caractères calculée à partir de données ; si on change une donnée, l'empreinte change.
- **Arbre de Merkle** : une façon de résumer les 500 boîtes d'un lot en une seule empreinte, tout en permettant de prouver qu'une boîte en fait partie.

## Où sont les fichiers

| Quoi | Où |
|---|---|
| Installer et lancer | `README.md` |
| Scénario de la démonstration | `docs/DEMO.md` |
| 20 questions du jury avec réponses | `docs/QUESTIONS_JURY.md` |
| Ce que le projet protège ou non | `docs/THREAT_MODEL.md` |
| 20 captures numérotées et leurs légendes | `docs/rapport/screenshots/`, `docs/rapport/LEGENDES.md` |
| Schémas (architecture, vérification d'une boîte) | `docs/rapport/architecture.svg`, `docs/rapport/sequence-verification.svg` |
| Chiffres mesurés, à citer dans le rapport | `docs/rapport/FACTS.md` |
| Texte en darija à relire | `docs/DARIJA.md` |
| Cahier des charges, plan, choix, avancement | `docs/BRIEF.md`, `docs/PLAN.md`, `docs/DECISIONS.md`, `docs/PROGRESS.md` |
| Contrat | `contracts/src/AuthLot.sol` |
| Serveur, interface, réseau de 4 nœuds | `backend/`, `frontend/`, `chain/` |
| Vidéo de secours | `video/authlot-demo.mp4`. Elle n'est pas sur GitHub : demandez-la à Reda. |

## Ce qui est une hypothèse

Rien de ce qui suit n'a été vérifié sur le marché. Dans le rapport, écrivez « hypothèse de l'équipe ».

- Les trois offres : Pilote à 490 MAD, Croissance à 1 490 MAD, Industriel à 3 900 MAD par mois.
- Leurs volumes (5 000, 25 000 et 100 000 boîtes) et la répartition des clients (50 %, 35 %, 15 %).
- Le coût variable de 150 MAD par client et les coûts fixes de 24 000 MAD par mois.
- La montée de 2 à 24 clients en 12 mois et la trésorerie de départ à zéro.
- Le seuil de 20 clients, calculé à partir des valeurs ci-dessus.
- L'adoption par les pharmacies. Nous n'en avons interrogé aucune.

La conformité à la loi 09-08 reste à valider auprès de la CNDP. Ne dites pas qu'elle est acquise.

## Ce qui manque pour le rapport et les slides

- Le texte du rapport et les slides eux-mêmes.
- La partie gestion d'entreprise au-delà de la page Économie : marché, concurrents, clients visés, marketing, organisation de l'équipe, forme juridique. Vérifiez dans la consigne du cours ce qui est demandé. Citez une source pour chaque chiffre de marché.
- Le prix d'une étiquette imprimée. Le champ est vide sur la page Économie.
- La relecture de la darija par une personne qui la parle.
- Une répétition de la démonstration avec le Wi-Fi coupé.
- Une copie de la vidéo sur une clé USB.
- Les tâches de chacun pour la soutenance : qui parle, qui clique.
