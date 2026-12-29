# Modèle de menace

Ce tableau dit ce que la démonstration protège, et ce qu'elle ne protège pas.

| Menace | Verdict | Ce qui se passe |
|---|---|---|
| **QR code copié** | Couvert | Le QR seul ne dit jamais « Authentique ». Il faut le code secret sous la zone à gratter. |
| **Code secret volé avant la vente** (boîte photographiée après grattage, ou étiquettes volées à l'impression) | Couvert en partie | La première vérification gagne. La suivante affiche « Déjà utilisé » et déclenche une alerte. Rien ne dit laquelle des deux boîtes est la vraie. |
| **Essais de codes au hasard** | Couvert | Un code a 12 caractères parmi 31. Après 5 codes faux, la boîte est bloquée 5 minutes. |
| **Base de données modifiée** par l'administrateur | Couvert pour les champs du lot | L'application compare la base au registre et nomme le champ modifié. Les comptes, les alertes et les villes des scans ne sont pas sur le registre : leur modification n'est pas détectée. |
| **Base de données copiée** | Couvert en grande partie | La base ne contient que l'empreinte de chaque code, pas le code. |
| **Membre malhonnête** | Couvert en partie | Il ne peut pas réécrire l'historique. Les pharmacies ne peuvent pas activer plus de boîtes qu'elles n'en ont reçu. Un fabricant peut enregistrer des données fausses. |
| **Clé d'une organisation volée** | **Non couvert** | Le contrat n'a aucune fonction pour retirer un membre ou changer sa clé. |
| **Boîte vide remplie à nouveau** | **Non couvert** | Le registre ne voit pas le contenu. |
| **2 nœuds sur 4 en panne** | Non couvert | Plus aucun bloc n'est validé. L'application affiche « Vérification impossible ». |

## Limites propres à la démonstration

- Un seul serveur détient les clés de toutes les organisations.
- Il n'y a pas de connexion : toute personne devant le PC peut agir pour n'importe quelle organisation.
- Les 4 nœuds sont sur le même PC.
- Le serveur voit le code secret au moment de la vérification. Il ne l'enregistre pas et ne l'écrit pas dans ses journaux.

## Données personnelles

Une vérification enregistre le numéro de boîte, l'heure, la ville choisie par le client (facultative) et le résultat.
Aucun nom, aucune position GPS. La conformité à la loi 09-08 reste à valider auprès de la CNDP.
