import Link from "next/link";
import LegalPage, { Contact, Section } from "@/components/LegalPage";

export const metadata = { title: "Conditions d'utilisation - CNIScan" };

export default function ConditionsPage() {
  return (
    <LegalPage
      titre="Conditions d'utilisation"
      autre={{ href: "/confidentialite", label: "Politique de confidentialité" }}
    >
      <Section titre="1. Le service">
        <p>
          CNIScan est un service de Sahal Tech Innovation Labs (« Sahal »). Il lit une carte d&apos;identité ou un
          passeport et remplit une fiche avec les informations de la pièce, pour enregistrer un visiteur ou un client.
        </p>
        <p>
          Ces conditions s&apos;appliquent à l&apos;entreprise qui crée un compte (« l&apos;entreprise ») et à toutes
          les personnes qui utilisent ses accès.
        </p>
      </Section>

      <Section titre="2. Le compte">
        <ul className="list-disc pl-5 space-y-1">
          <li>La personne qui crée le compte déclare avoir le droit d&apos;agir au nom de l&apos;entreprise.</li>
          <li>Les informations données à l&apos;inscription doivent être exactes et à jour.</li>
          <li>L&apos;adresse email doit être confirmée. Sahal peut vérifier l&apos;entreprise avant d&apos;ouvrir l&apos;accès.</li>
          <li>Chaque utilisateur garde son mot de passe secret. L&apos;entreprise répond de l&apos;usage de ses comptes.</li>
          <li>En cas d&apos;accès suspect, l&apos;entreprise prévient Sahal sans attendre.</li>
        </ul>
      </Section>

      <Section titre="3. Les pièces d'identité scannées">
        <p>L&apos;entreprise décide quelles pièces elle scanne et pourquoi. Elle s&apos;engage à :</p>
        <ul className="list-disc pl-5 space-y-1">
          <li>scanner une pièce seulement pour un besoin réel et légal, comme l&apos;accueil ou l&apos;enregistrement ;</li>
          <li>informer la personne avant le scan et obtenir son accord quand il est nécessaire ;</li>
          <li>vérifier les informations lues avant de les enregistrer ;</li>
          <li>donner accès aux fiches uniquement aux personnes qui en ont besoin ;</li>
          <li>faire ses propres démarches auprès de l&apos;autorité de protection des données, si elles sont obligatoires.</li>
        </ul>
      </Section>

      <Section titre="4. Ce qui est interdit">
        <ul className="list-disc pl-5 space-y-1">
          <li>Utiliser la pièce ou les informations d&apos;une personne à son insu, ou pour lui nuire.</li>
          <li>Utiliser CNIScan pour une fraude, une usurpation d&apos;identité ou une surveillance illégale.</li>
          <li>Vendre ou diffuser les informations enregistrées.</li>
          <li>Essayer d&apos;accéder aux données d&apos;une autre entreprise, ou de perturber le service.</li>
        </ul>
      </Section>

      <Section titre="5. Limites de la lecture automatique">
        <p>
          La lecture est faite par un logiciel et peut contenir des erreurs, surtout si la photo est floue. CNIScan ne
          vérifie pas si une pièce est authentique. L&apos;utilisateur doit toujours comparer la fiche avec la pièce.
        </p>
      </Section>

      <Section titre="6. Disponibilité">
        <p>
          Sahal fait son possible pour que le service marche en continu, sans pouvoir le garantir. Il peut être
          interrompu pour une mise à jour, une panne ou un problème chez un prestataire.
        </p>
      </Section>

      <Section titre="7. Données personnelles">
        <p>
          Les données traitées, leur durée de conservation et les droits des personnes sont expliqués dans la{" "}
          <Link href="/confidentialite" className="text-[#1d4ed8] font-semibold hover:underline">
            politique de confidentialité
          </Link>.
        </p>
      </Section>

      <Section titre="8. Responsabilité">
        <p>
          L&apos;entreprise est responsable de l&apos;usage qu&apos;elle fait des fiches et des décisions qu&apos;elle
          prend à partir d&apos;elles. Sahal est responsable du fonctionnement et de la sécurité du service, dans les
          limites prévues par la loi.
        </p>
      </Section>

      <Section titre="9. Suspension et fermeture">
        <p>
          Sahal peut suspendre un compte qui ne respecte pas ces conditions ou qui met en danger la sécurité du service.
          L&apos;entreprise peut demander la fermeture de son compte à tout moment. Avant la fermeture, elle peut
          exporter ses fiches.
        </p>
      </Section>

      <Section titre="10. Changement des conditions">
        <p>
          Ces conditions peuvent changer. La version et la date sont indiquées en haut de la page. En cas de changement
          important, les entreprises sont prévenues.
        </p>
      </Section>

      <Section titre="11. Droit applicable">
        <p>
          Ces conditions suivent le droit du Burkina Faso. En cas de désaccord, les deux parties cherchent d&apos;abord
          une solution à l&apos;amiable, avant de saisir les tribunaux compétents du Burkina Faso.
        </p>
      </Section>

      <Section titre="12. Contact">
        <Contact />
      </Section>
    </LegalPage>
  );
}
