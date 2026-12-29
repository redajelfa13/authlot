const LIMITS = [
  ['Le contenu de la boîte', 'Le registre prouve ce qui a été enregistré. Il ne prouve pas ce qui se trouve physiquement dans une boîte. Une vraie boîte remplie à nouveau n’est pas détectée.'],
  ['Un fabricant malhonnête', 'Il peut enregistrer des données fausses. Elles sont alors signées et permanentes.'],
  ['Une copie vérifiée en premier', 'Si un code secret a été copié et que la copie est vérifiée avant la vraie boîte, la copie affiche « Authentique » et la vraie « Déjà utilisé ». L’alerte montre qu’il y a deux boîtes, pas laquelle est la vraie.'],
  ['Un seul ordinateur', 'Les 4 nœuds tournent sur un seul PC pour la démonstration. En production, chaque organisation héberge le sien.'],
  ['Les clés', 'Dans la démonstration, un seul serveur détient les clés de toutes les organisations. En production, chacune garde la sienne.'],
  ['Pas de connexion', 'La démonstration n’a pas de mot de passe : un sélecteur de rôle remplace les comptes, donc toute personne devant le PC peut agir au nom de n’importe quelle organisation.'],
  ['Aucun participant réel', 'Aucune entreprise ni autorité réelle ne participe. Le nœud du régulateur est simulé.'],
  ['L’adoption', 'Nous n’avons pas interrogé de pharmaciens. L’adoption est une hypothèse que le pilote doit tester.'],
  ['Données personnelles', 'Seule la ville choisie est enregistrée avec une vérification : ni GPS, ni nom. La conformité à la loi 09-08 reste à valider auprès de la CNDP.'],
]

export function Limits() {
  return (
    <>
      <h1>Limites</h1>
      <p className="text-ink-soft">Ce que la démonstration ne prouve pas.</p>
      <dl className="mt-4 max-w-3xl">
        {LIMITS.map(([title, text]) => (
          <div key={title} className="border-b border-silver py-3">
            <dt className="font-bold">{title}</dt>
            <dd>{text}</dd>
          </div>
        ))}
      </dl>
    </>
  )
}
