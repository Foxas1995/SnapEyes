// Mentions légales: the French twin of `en` in src/legal/docs/imprint.ts, same section ids and rows. "Mentions légales" is the
// name French websites give the page with the provider's details (company, register, address, contact). The "Représentée par"
// and "Téléphone" rows appear only when SELLER.representative and SELLER.phone are set (today: the representative is
// set, the phone is not, owner decision PHONE_OMITTED_BY_OWNER). No VAT number: the MB is not VAT-registered (the
// English sentence). The seller stays the Lithuanian company, with its Lithuanian register and legal form named in
// French next to their Lithuanian names.
import type { LegalDoc } from '../types';
import { MAIL, SELLER, company, country } from '../facts';
import { WITHDRAWAL_ONLINE, withdrawFunctionHref } from '../../shared/legal';

const companyFr = company('fr');
const countryFr = country('fr');
const WITHDRAWAL_ONLINE_FR = WITHDRAWAL_ONLINE.fr;
const withdrawFunctionHrefFr = () => withdrawFunctionHref('fr');

const rowsFr = (): Array<[string, string]> => {
  const out: Array<[string, string]> = [
    ['Prestataire', companyFr],
    ['Forme juridique', 'mažoji bendrija (MB), une petite société de personnes de droit lituanien'],
    ['Adresse', `${SELLER.street}, ${SELLER.postcode} ${SELLER.city}, ${countryFr}`],
  ];
  if (SELLER.representative) out.push(['Représentée par', SELLER.representative]);
  out.push(['E-mail', MAIL]);
  if (SELLER.phone) out.push(['Téléphone', SELLER.phone]);
  out.push(
    ['Registre', 'Registre des personnes morales de la République de Lituanie (Juridinių asmenų registras), tenu par l’entreprise d’État Centre des registres (Registrų centras)'],
    ['Numéro d’entreprise (numéro au registre)', SELLER.code],
    ['TVA', 'Pas d’immatriculation à la TVA, donc pas de numéro de TVA.'],
  );
  return out;
};

export const fr: LegalDoc = {
  title: 'Mentions légales',
  description: `Qui exploite SnapEyes\u00a0: ${companyFr}, ${SELLER.city}, ${countryFr}. Informations sur l’entreprise, registre, contact.`,
  sections: [
    {
      id: 'provider',
      title: 'Prestataire du service',
      blocks: [`Le site snapeyes.com et la marque SnapEyes sont exploités par ${companyFr}.`, { dl: rowsFr() }],
    },
    {
      id: 'contact',
      title: 'Contact',
      blocks: [
        SELLER.phone ? `Le plus rapide est de nous écrire par e-mail\u00a0: ${MAIL}. Par téléphone\u00a0: ${SELLER.phone}.` : `Le plus rapide est de nous écrire par e-mail\u00a0: ${MAIL}.`,
        `Pour vous rétracter d’une commande, vous pouvez aussi utiliser notre fonction en ligne [«\u00a0${WITHDRAWAL_ONLINE_FR.button}\u00a0»](${withdrawFunctionHrefFr()}).`,
      ],
    },
    {
      id: 'images',
      title: 'À propos des images',
      blocks: [
        'Les images d’exemple de notre page d’accueil montrent notre propre œil, photographié avec un téléphone et mis en image par notre logiciel. L’œil d’exemple que vous pouvez essayer dans l’outil d’aperçu est généré par intelligence artificielle et toujours signalé comme tel.',
      ],
    },
    {
      id: 'more',
      title: 'Autres informations légales',
      blocks: [
        'Comment nous traitons vos données\u00a0: [Politique de confidentialité](doc:privacy). L’achat d’un fichier\u00a0: [Conditions générales de vente](doc:terms) et [Droit de rétractation](doc:withdrawal). Les litiges de consommation\u00a0: [Litiges et droit applicable](doc:terms#disputes).',
      ],
    },
  ],
};
