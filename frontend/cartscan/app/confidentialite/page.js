import LegalPage, { Contact, Section } from "@/components/LegalPage";

export const metadata = { title: "Politique de confidentialité - CNIScan" };

const PRESTATAIRES = [
  { nom: "Render", role: "Héberge le serveur et la base de données", donnees: "Fiches et comptes utilisateurs" },
  { nom: "Vercel", role: "Héberge le site", donnees: "Données de connexion au site" },
  {
    nom: "Groq",
    role: "Intelligence artificielle : aide à lire certaines pièces et transcrit le motif dicté",
    donnees: "Texte lu sur la pièce, image de la pièce pour le service API, enregistrement de la voix",
  },
];

export default function ConfidentialitePage() {
  return (
    <LegalPage
      titre="Politique de confidentialité"
      autre={{ href: "/conditions", label: "Conditions d'utilisation" }}
    >
      <Section titre="1. Qui est responsable ?">
        <p>
          L&apos;entreprise qui scanne votre pièce (hôtel, société de gardiennage, administration...) décide pourquoi
          vos informations sont enregistrées. Sahal Tech Innovation Labs fournit l&apos;outil CNIScan et traite les
          informations pour elle. Sahal est responsable des données des comptes utilisateurs.
        </p>
      </Section>

      <Section titre="2. Quelles données ?">
        <ul className="list-disc pl-5 space-y-1">
          <li>
            <strong>Personne scannée :</strong>{" "}
            nom, prénoms, date et lieu de naissance, sexe, nationalité, profession,
            type, numéro et dates de la pièce, motif de la visite, heures d&apos;entrée et de sortie.
          </li>
          <li>
            <strong>Utilisateur de CNIScan :</strong>{" "}
            nom, prénom, email, identifiant, rôle et mot de passe. Le mot de
            passe est enregistré sous une forme illisible.
          </li>
        </ul>
        <p>
          <strong>L&apos;image de la pièce, la photo du visage et l&apos;enregistrement de la voix ne sont pas
          conservés.</strong>{" "}
            Ils servent à la lecture, puis sont supprimés.
        </p>
      </Section>

      <Section titre="3. Pourquoi ?">
        <ul className="list-disc pl-5 space-y-1">
          <li>Remplir la fiche d&apos;un visiteur ou d&apos;un client sans tout écrire à la main.</li>
          <li>Permettre à l&apos;entreprise de suivre ses entrées et ses sorties.</li>
          <li>Gérer les comptes et protéger le service.</li>
        </ul>
        <p>Les données ne sont pas vendues et ne servent pas à la publicité.</p>
      </Section>

      <Section titre="4. Combien de temps ?">
        <ul className="list-disc pl-5 space-y-1">
          <li>
            <strong>Fiches :</strong>{" "}
            l&apos;entreprise qui vous a enregistré décide de la durée, selon ses besoins et ses obligations.
            Vous pouvez lui demander la suppression de votre fiche.
          </li>
          <li><strong>Comptes utilisateurs :</strong>{" "}
            tant que le compte est ouvert.</li>
        </ul>
        <p>Une entreprise qui a exporté ses fiches est responsable de la conservation de ses fichiers.</p>
      </Section>

      <Section titre="5. Qui voit les données ?">
        <p>
          Les utilisateurs autorisés de l&apos;entreprise voient ses fiches. Une entreprise ne voit pas les données
          d&apos;une autre. Chez Sahal, seules les personnes chargées de la plateforme peuvent y accéder.
        </p>
      </Section>

      <Section titre="6. Prestataires et transfert à l'étranger">
        <p>
          CNIScan utilise des services situés hors du Burkina Faso, notamment aux États-Unis. Des données sont donc
          traitées à l&apos;étranger.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full text-sm border border-gray-200">
            <thead>
              <tr className="bg-gray-50 text-left text-xs text-gray-600">
                <th className="p-2 font-semibold">Prestataire</th>
                <th className="p-2 font-semibold">Rôle</th>
                <th className="p-2 font-semibold">Données</th>
              </tr>
            </thead>
            <tbody>
              {PRESTATAIRES.map((p) => (
                <tr key={p.nom} className="border-t border-gray-200 align-top">
                  <td className="p-2 font-semibold">{p.nom}</td>
                  <td className="p-2">{p.role}</td>
                  <td className="p-2">{p.donnees}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          Chez Groq, l&apos;option qui évite de conserver les données envoyées est activée. Un service d&apos;envoi
          d&apos;emails reçoit aussi l&apos;adresse et le prénom de la personne qui crée un compte.
        </p>
      </Section>

      <Section titre="7. Sécurité">
        <ul className="list-disc pl-5 space-y-1">
          <li>Connexion chiffrée entre l&apos;appareil et le serveur (HTTPS).</li>
          <li>Accès par identifiant et mot de passe, avec blocage après plusieurs essais ratés.</li>
          <li>Données séparées pour chaque entreprise.</li>
        </ul>
      </Section>

      <Section titre="8. Vos droits">
        <p>
          Vous pouvez demander à voir vos informations, à les corriger, à les supprimer, ou vous opposer à leur
          utilisation. Adressez-vous d&apos;abord à l&apos;entreprise qui a scanné votre pièce, ou contactez Sahal, qui
          transmettra votre demande. Une preuve d&apos;identité peut vous être demandée.
        </p>
        <p>
          Si la réponse ne vous convient pas, vous pouvez saisir l&apos;autorité burkinabè de protection des données
          personnelles (CIL).
        </p>
      </Section>

      <Section titre="9. Cookies">
        <p>
          CNIScan utilise un seul cookie. Il garde la connexion ouverte pendant 12 heures au maximum. Il n&apos;y a pas
          de cookie publicitaire.
        </p>
      </Section>

      <Section titre="10. Contact">
        <Contact />
      </Section>
    </LegalPage>
  );
}
