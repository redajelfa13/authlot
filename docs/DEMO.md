# Démonstration en 4 minutes

**Avant :** `./start.sh`, puis `./check.sh` (tout doit être « OK »). Ouvrir <http://127.0.0.1:8000/demo> en plein écran et cliquer « Réinitialiser la démo ».

| Temps | Action | Ce qu'on dit | Si ça échoue |
|---|---|---|---|
| 0:00 | Écran de départ | « Devant une boîte, le client ne peut pas savoir si elle est authentique. » | Recharger la page (F5). |
| 0:20 | Onglet Fabricant : montrer le lot L-042 et son sceau | « Le fabricant a enregistré 500 boîtes. Le sceau est dessiné à partir de l'empreinte du registre. » | Ouvrir l'onglet Explorateur. |
| 0:45 | Onglet Pharmacien : contrôler `L042-0017` | « La pharmacie a reçu 100 boîtes. Le contrôle ne consomme pas la boîte. » | Passer à l'étape suivante. |
| 1:10 | Boîte authentique : Scanner | « Le QR seul ne prouve rien. » | Saisir `L042-0017` sur la page d'accueil. |
| 1:25 | Gratter, « Recopier le code gratté », « Vérifier le code » | « Première vérification : le sceau se ferme. » | Bouton « Découvrir le code sans gratter ». |
| 1:50 | Boîte copiée : Scanner, découvrir, vérifier | « Même code, à Agadir : déjà utilisé. Une des deux boîtes est peut-être une copie. » | « Réinitialiser la démo » (moins d'une minute), reprendre à 1:10. |
| 2:15 | Onglet Fabricant : rappeler L-042, puis scanner | « Tous les scans suivants voient le rappel. » | Onglet Régulateur, même bouton. |
| 2:45 | « Altérer la base de données » | « Le sceau change. Le champ modifié est nommé. » | Onglet Régulateur, « Voir ce qui a changé ». |
| 3:10 | Onglet Réseau : arrêter un nœud, **attendre 5 secondes** | « 3 nœuds sur 4 : le service continue. » | Montrer les derniers blocs et leurs signataires. |
| 3:30 | Autres boîtes à essayer : « D’un autre lot », recopier le code, vérifier | « Une boîte est vérifiée pendant la panne. » | « Réinitialiser la démo » redémarre aussi le nœud. |
| 3:45 | Redémarrer le nœud. Onglet Limites | « Le registre prouve ce qui a été enregistré, pas le contenu. » | Conclure sans écran. |

**Secours :** la vidéo `video/authlot-demo.mp4`, produite par `./e2e/record.sh`. Elle n'est pas dans git : la copier sur une clé USB.

**Ne pas faire en direct :** arrêter un deuxième nœud.
