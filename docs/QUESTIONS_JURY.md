# 20 questions difficiles du jury

**1. Pourquoi pas une simple base de données ?**
Parce que celui qui l'héberge peut la modifier sans que les autres le voient. Ici, 4 organisations tiennent chacune une copie et 3 doivent signer. Si une seule entreprise gérait tout, une base de données suffirait.

**2. Un QR code, ça se copie, non ?**
Oui. C'est pourquoi le QR seul n'affiche jamais « Authentique ». Il faut aussi le code secret sous la zone à gratter, et il ne sert qu'une fois.

**3. Qui a accepté de partager le registre ?**
Personne pour l'instant. Aucune entreprise ni autorité réelle ne participe. C'est l'hypothèse qu'un pilote devrait tester.

**4. Si le faussaire copie aussi le code secret ?**
La première vérification gagne et la deuxième affiche « Déjà utilisé ». Nous savons alors qu'il y a deux boîtes, pas laquelle est la vraie.

**5. Et si le client ne gratte pas ?**
La boîte n'est pas vérifiée. La protection dépend de ce geste, et nous ne savons pas combien de clients le feront.

**6. Quelqu'un peut-il remplir une vraie boîte vide ?**
Oui. Le registre prouve ce qui a été enregistré, pas ce qu'il y a dans la boîte.

**7. Qu'est-ce qui empêche un fabricant de mentir ?**
Rien. Ses données sont signées et permanentes, donc on sait qui a menti, mais la blockchain ne les vérifie pas.

**8. Que se passe-t-il si un nœud tombe ?**
Le service continue avec 3 nœuds. L'application passe au nœud suivant et n'envoie jamais deux fois la même transaction.

**9. Et si deux nœuds tombent ?**
Plus aucun bloc n'est validé. La vérification répond « impossible » au lieu d'inventer un résultat. Dans notre essai, il a fallu redémarrer les 4 nœuds pour repartir vite.

**10. Qu'est-ce qui est écrit sur la blockchain ?**
Les lots, les transferts, les rappels et l'activation de chaque boîte. Aucun nom de client, aucune ville, aucun code secret.

**11. Comment vérifier une boîte sans stocker tous les codes sur la chaîne ?**
Le fabricant inscrit une seule empreinte par lot, la racine d'un arbre de Merkle. Chaque boîte apporte une preuve qu'elle en fait partie.

**12. Qui paie les frais de transaction ?**
Personne : le prix du gaz est à zéro, car le réseau est privé.

**13. Pourquoi Hyperledger Besu et QBFT ?**
Besu exécute des contrats Solidity, et QBFT convient à un petit groupe de membres connus. Un bloc est produit toutes les 2 secondes.

**14. Que se passe-t-il si une clé est volée ?**
C'est une faiblesse : le contrat ne permet pas encore de retirer un membre. Il faudrait l'ajouter avant toute utilisation réelle.

**15. Et les données personnelles ?**
Nous enregistrons seulement la ville choisie, et c'est facultatif. La conformité à la loi 09-08 reste à valider auprès de la CNDP.

**16. Le pharmacien va-t-il faire ce travail en plus ?**
Nous ne le savons pas. Nous n'avons pas interrogé de pharmaciens. Le pilote doit le mesurer.

**17. Comment gagnez-vous de l'argent ?**
Un abonnement mensuel payé par les fabricants. Les prix et les coûts de la page Économie sont des hypothèses de l'équipe, pas des données de marché.

**18. Combien de clients pour être à l'équilibre ?**
20 fabricants avec nos hypothèses, et 23 si le coût variable double.

**19. Votre solution passe-t-elle à l'échelle ?**
Nous ne l'avons pas mesuré. La démonstration traite les demandes une par une sur un seul PC.

**20. Qu'est-ce qui n'est pas fini ?**
Le retrait d'un membre, la relecture de la darija par une personne qui la parle, et tout essai avec de vrais utilisateurs.
