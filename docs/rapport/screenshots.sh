#!/usr/bin/env bash
# Picks the report's screenshots from docs/screens (made by ./e2e/run.sh) and writes their captions.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf screenshots && mkdir screenshots
n=0
{
  echo "# Légendes des captures"
  echo
  echo "Entreprises, marques et personnes inventées. Les codes secrets sont masqués."
  echo
  while IFS='|' read -r file caption; do
    n=$((n + 1))
    name=$(printf '%02d-%s' "$n" "$(echo "$file" | sed 's/^[0-9]*-//').png")
    cp "../screens/$file.png" "screenshots/$name"
    echo "$n. \`$name\` : $caption"
  done <<'LIST'
41-accueil|L'accueil : ce qu'est AuthLot et la saisie d'un numéro de boîte.
01-demo-depart|La démonstration : l'écran métier, les boîtes à scanner et le téléphone du client.
02-fabricant-lot-cree|Le fabricant enregistre un lot et télécharge les étiquettes.
03-distributeur|Le distributeur réceptionne le lot puis l'expédie à la pharmacie.
04-pharmacien-controle|La pharmacie contrôle une boîte et voit le parcours du lot.
05-client-code-connu|Le client a scanné le QR : le code est connu, rien n'est encore prouvé.
06-client-authentique|Le code secret est vérifié pour la première fois : Authentique.
07-client-deja-utilise-et-alertes|La copie est prise : Déjà utilisé, avec les deux villes et une alerte.
08-client-rappele|Après le rappel, chaque scan le signale.
09-explorateur|Chaque action sur le lot est une transaction du registre.
10-sceau-modifie|La base a été modifiée : le sceau change et le champ est nommé.
11-reseau-un-noeud-arrete|Un nœud est arrêté : 3 nœuds sur 4 continuent.
12-un-noeud-arrete-authentique|Une boîte est vérifiée pendant qu'un nœud est arrêté.
22-etat-code-faux|Un code faux, avec le nombre d'essais restants.
24-etat-inconnu|Une boîte inconnue du registre.
26-etat-jamais-arrive|Un code juste, mais aucune pharmacie n'a reçu la quantité.
28-etat-verification-impossible|Deux nœuds sont arrêtés : la vérification le dit au lieu d'inventer un résultat.
31-darija-authentique|La page client en darija, de droite à gauche (texte à relire).
projecteur-economie|La page Économie. Toutes les valeurs sont une hypothèse de l'équipe.
projecteur-limites|Les limites de la démonstration.
LIST
} > LEGENDES.md
