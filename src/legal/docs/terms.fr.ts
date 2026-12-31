// Conditions générales de vente: the French twin of `en` in src/legal/docs/terms.ts, same section ids and blocks in the same
// order, the same facts from src/landing/config.ts (through ../facts). Everything the English header says holds here
// too: no ODR link, no VAT number, no promise the code does not keep, the right of withdrawal ends when making the file
// begins (or with the 14-day period, counted as withdraw.py period_end counts it), the seller line has no phone (owner
// decision).
// The law behind the wording is named as the English text names it (Directive 2011/83/EU), in the words of its official
// French text: "droit de rétractation", "délai de rétractation", "modèle de formulaire de rétractation", "support durable":
//  - Art. 8(2): the order button says "commande avec obligation de paiement" or a similar unambiguous wording. Our button
//    (CHECKOUT_LEGAL.fr.continueButton) places no order; the binding order is Stripe's pay button (Stripe Checkout,
//    locale "fr"), which the terms say. Whether Stripe's own French label alone ("Payer") is unambiguous enough is a question
//    for a lawyer, as the German "Bezahlen" is; api/_lib/pay_fr.py SUBMIT_NOTE_FR puts the statutory words right above it.
//  - Art. 9: 14 days from the conclusion of the contract for digital content; Art. 16(m): the digital content exception
//    (express prior consent, acknowledgement of losing the right, the confirmation of Art. 8(7)); Art. 11a: the online
//    function ("Se rétracter du contrat ici", "Confirmer la rétractation"); Art. 13: refund within 14 days.
//  - The counting of the period (the day of payment not counted, a last day on a Saturday, Sunday or public holiday
//    moved to the next working day) is Regulation 1182/71 Art. 3, as withdraw.py period_end counts it.
//  - Out of court: the seller is Lithuanian, so the out-of-court body stays the Lithuanian Valstybinė vartotojų teisių
//    apsaugos tarnyba (VVTAT); no ODR link (the platform closed on 20 July 2025). As in the English text no French statute
//    or authority is named: "disputes" says that a consumer keeps the mandatory law of the own country (Rome I Art. 6(2)).
//  - VAT: the English sentence wherever a price is final ("Nous ne sommes pas immatriculés à la TVA, ...").
//  - The contract languages are named ("Langues du contrat"): the other languages' terms must name French too (the build
//    checks it, scripts/check_texts.mjs CONTRACT).
//  - The latest delivery time is "dans les N heures" (delaiHeures below: "dans l’heure" for one).
// Not reviewed by a lawyer.
import type { LegalDoc } from '../types';
import { DELIVERY_MAX_HOURS, MAIL, PRICE_CENTS, SELLER, address, company, eur, phoneSuffix, representedSuffix } from '../facts';
import { aiBlocks } from '../../shared/aiMaterial';
import { CHECKOUT_LEGAL, WITHDRAWAL_ONLINE } from '../../shared/legal';
import { TRANSPARENCY_FR } from '../../landing/copy.fr';

const companyFr = company('fr');
const addressFr = address('fr');
const phoneSuffixFr = phoneSuffix('fr');
const representedSuffixFr = representedSuffix('fr');
const eurFr = (cents: number) => eur(cents, 'fr');
const WITHDRAWAL_ONLINE_FR = WITHDRAWAL_ONLINE.fr;
const CHECKOUT_LEGAL_FR = CHECKOUT_LEGAL.fr;

/** "dans les 48 heures", "dans l’heure": before "suivant la confirmation". */
const delaiHeures = (n: number) => (n === 1 ? 'dans l’heure' : `dans les ${n}\u00a0heures`);

const PX = '4096\u00a0px';
const SQUARE = '4096\u00a0×\u00a04096\u00a0px';

const STANDARD_LIST_NOTE_FR =
  'Le tableau ci-dessus est notre grille tarifaire standard. De temps en temps, pour une durée limitée, nous essayons d’autres grilles tarifaires auprès de certains visiteurs, choisis au hasard. Vous payez toujours les prix qui vous sont affichés sur la page de l’œuvre avant de payer et sur la page de paiement, et votre e-mail de confirmation de commande indique la grille tarifaire appliquée à votre commande. La grille tarifaire que vous voyez ne dépend jamais du pays où vous habitez, mais seulement du marché (de la devise) que vous choisissez.';
const PAY_FR = 'Vous payez d’avance, par notre prestataire de paiement Stripe, avec les moyens de paiement affichés sur la page de paiement.';

export const fr: LegalDoc = {
  title: 'Conditions générales de vente',
  description:
    'Les conditions pour commander une œuvre d’iris numérique SnapEyes\u00a0: le produit, les prix, le paiement, la livraison, votre licence, le droit de rétractation et les réclamations.',
  lead: 'Ces conditions s’appliquent à toute commande passée sur snapeyes.com. Merci de les lire avant de commander. L’aperçu gratuit est proposé sans aucun engagement.',
  toc: true,
  numbered: true,
  sections: [
    {
      id: 'parties',
      title: 'Avec qui vous concluez le contrat',
      blocks: [
        `Votre contrat est conclu avec ${companyFr}, une petite société de personnes de droit lituanien (mažoji bendrija)${representedSuffixFr}, numéro d’entreprise ${SELLER.code}, ${addressFr}, e-mail ${MAIL}${phoneSuffixFr} («\u00a0nous\u00a0», «\u00a0SnapEyes\u00a0»). Toutes les informations figurent dans nos [Mentions légales](doc:imprint).`,
        'Notre offre s’adresse aux consommateurs. Si vous avez moins de 18\u00a0ans, merci de demander à un parent ou à un tuteur de commander pour vous.',
      ],
    },
    {
      id: 'product',
      title: 'Ce que vous achetez',
      blocks: [
        `Une œuvre numérique personnalisée, réalisée à partir de votre propre photo d’un œil (ou de plusieurs yeux), dans le style, la disposition et avec l’inscription que vous choisissez. Vous recevez un fichier image (JPEG) sans filigrane\u00a0: ${SQUARE} pour un œil, ${PX} sur le côté le plus long pour plusieurs yeux. L’œuvre est livrée uniquement sous forme de fichier numérique, par téléchargement. Nous ne vendons ni tirages, ni cadres, ni aucun autre produit physique.`,
        `${TRANSPARENCY_FR} L’œuvre est donc une restauration artistique, et non une image médicale ou prise au microscope, et elle ne convient à aucun usage médical ni à l’identification d’une personne.`,
        ...aiBlocks('fr'),
      ],
    },
    {
      id: 'preview',
      title: 'Votre aperçu et votre fichier',
      blocks: [
        'Avant de commander, vous voyez un aperçu gratuit avec filigrane et vous le validez. Votre fichier suit l’aperçu que vous avez validé\u00a0: le même œil, le même style, la même disposition, le même ordre des yeux et la même inscription, avec les mêmes couleurs et la même tonalité, réalisé une seule fois en pleine résolution. En taille réelle, notre IA ajoute le détail fin des fibres que l’aperçu est trop petit pour montrer\u00a0: les détails les plus fins peuvent donc différer légèrement de l’aperçu. Un aperçu de cinq à huit yeux est réalisé à partir de copies plus petites de vos photos\u00a0; il est donc moins fin que votre fichier.',
        'Si votre fichier diffère nettement de l’aperçu que vous avez validé (par exemple par la couleur, la luminosité ou la pupille), c’est un défaut\u00a0: voir [Réclamations et défauts](#defects).',
      ],
    },
    {
      id: 'contract',
      title: 'Comment le contrat est conclu',
      blocks: [
        `Les aperçus et les prix affichés sur notre site ne sont pas encore une offre ferme. Avant de payer, vous pouvez vérifier vos yeux, le style, la disposition et l’inscription, et corriger toute saisie en revenant en arrière ou en reprenant une photo. Vous ouvrez ensuite la page de paiement de notre prestataire de paiement Stripe avec notre bouton «\u00a0${CHECKOUT_LEGAL_FR.continueButton}\u00a0»\u00a0; ce bouton ne passe pas encore de commande. Sur cette page, vous saisissez votre adresse e-mail et vos données de paiement, et vous pouvez les corriger. Vous passez une commande ferme lorsque vous y confirmez le paiement avec le bouton de paiement.`,
        'Le contrat est conclu lorsque votre paiement est confirmé. Votre page de commande s’ouvre alors, et nous vous envoyons son lien par e-mail avec votre confirmation de commande. Nous y commençons la réalisation de votre fichier dès que cet e-mail est parti.',
        'Langues du contrat\u00a0: français, anglais, allemand, lituanien, hongrois, croate, finnois, estonien et letton.',
        'Nous enregistrons votre commande avec les éléments du contrat\u00a0: l’œuvre commandée, le prix, la date, votre adresse e-mail et votre accord pour un début immédiat. Votre page de commande affiche ces éléments aussi longtemps que nous conservons votre commande. Nous ne gardons pas de copie séparée de ces conditions pour chaque commande. À la place, votre e-mail de confirmation de commande contient, sous forme de texte, les éléments de votre commande, ces conditions et les informations sur la rétractation avec le modèle de formulaire de rétractation, dans la version en vigueur au moment de votre commande\u00a0: merci de conserver cet e-mail. Vous pouvez aussi enregistrer ou imprimer cette page à tout moment.',
      ],
    },
    {
      id: 'prices',
      title: 'Prix et paiement',
      blocks: [
        {
          dl: [
            ['Un œil, Clean Iris', eurFr(PRICE_CENTS.studioBlack)],
            ['Un œil, tout autre style', eurFr(PRICE_CENTS.artBackground)],
            ['Deux yeux, tous styles', eurFr(PRICE_CENTS.coupleDuo)],
            ['Chaque œil supplémentaire', `+${eurFr(PRICE_CENTS.extraEye)}`],
          ],
        },
        'Tous les prix sont des prix définitifs en euros. Nous ne sommes pas immatriculés à la TVA, donc aucune TVA n’est facturée ni indiquée. Il n’y a pas de frais de livraison.',
        STANDARD_LIST_NOTE_FR,
        PAY_FR,
      ],
    },
    {
      id: 'delivery',
      title: 'Livraison',
      blocks: [
        `Votre page de commande réalise votre fichier dès que votre e-mail de confirmation de commande est parti, normalement dans la minute qui suit votre paiement\u00a0; la réalisation prend en général quelques minutes. Si vous fermez la page avant que votre fichier soit terminé, la réalisation reprend lorsque vous rouvrez la page avec le lien de l’e-mail. Si notre contrôle qualité automatique signale un fichier, nous l’examinons nous-mêmes avant de vous le remettre, et nous vous écrivons par e-mail lorsqu’il est prêt. **Au plus tard, votre fichier est prêt à être téléchargé sur votre page de commande ${delaiHeures(DELIVERY_MAX_HOURS)} suivant la confirmation de votre paiement.** Depuis votre page de commande, vous pouvez télécharger votre fichier à tout moment tant que nous le conservons\u00a0: 12\u00a0mois à compter de votre paiement (voir notre [Politique de confidentialité](doc:privacy)). Chaque lien de téléchargement que crée la page est valable 7\u00a0jours\u00a0; elle en crée un nouveau chaque fois que vous l’ouvrez. Si vous perdez l’e-mail, écrivez-nous.`,
        'Le lien vers votre page de commande contient une clé privée\u00a0: toute personne qui a ce lien peut télécharger votre œuvre, alors gardez-le pour vous. Merci de télécharger votre fichier et d’en garder une copie. Après 12\u00a0mois, il est supprimé et ne peut pas être récupéré.',
      ],
    },
    {
      id: 'withdrawal',
      title: 'Droit de rétractation',
      blocks: [
        `Votre œuvre est un fichier numérique réalisé pour vous, et vous en voyez un aperçu gratuit avant d’acheter. **En payant, vous acceptez que nous commencions immédiatement la réalisation de votre fichier et qu’une fois que nous avons commencé, il ne soit plus possible de se rétracter du contrat et que le prix ne soit pas remboursé.** Nous commençons juste après le départ de votre e-mail de confirmation de commande, normalement dans la minute qui suit votre paiement. Si nous ne pouvons pas livrer votre fichier, nous vous remboursons intégralement\u00a0; si votre fichier est défectueux, voir [Réclamations et défauts](#defects).`,
        `Tant que nous n’avons pas commencé, vous pouvez vous rétracter pendant le délai de rétractation de 14\u00a0jours, par e-mail, par courrier ou en ligne avec le bouton «\u00a0${WITHDRAWAL_ONLINE_FR.button}\u00a0», et nous vous remboursons intégralement. Les informations complètes, la fonction en ligne et un modèle de formulaire de rétractation se trouvent sur notre page [Droit de rétractation](doc:withdrawal).`,
      ],
    },
    {
      id: 'photos',
      title: 'Vos photos',
      blocks: [
        'N’envoyez que des photos de votre propre œil, ou de l’œil d’une personne qui a donné son accord (pour un enfant\u00a0: un parent ou un tuteur). En envoyant une photo, vous confirmez que vous avez le droit de l’utiliser à cette fin.',
        'Les droits sur votre photo restent les vôtres. Nous l’utilisons uniquement pour réaliser votre aperçu et votre œuvre, comme décrit dans notre [Politique de confidentialité](doc:privacy).',
        'Nous pouvons refuser une commande, et rembourser intégralement tout paiement, si une photo enfreint clairement ces règles.',
      ],
    },
    {
      id: 'licence',
      title: 'Ce que vous pouvez faire de votre œuvre',
      blocks: [
        'Vous recevez une licence non exclusive et permanente pour utiliser votre œuvre à des fins personnelles et non commerciales. Vous pouvez, par exemple, l’imprimer pour vous (chez vous ou chez un imprimeur), l’encadrer, l’offrir, l’utiliser comme fond d’écran sur vos appareils et la partager sur vos réseaux sociaux personnels.',
        'Sans notre autorisation (un e-mail suffit), vous ne pouvez pas vendre l’œuvre ou des produits réalisés à partir de celle-ci, accorder à d’autres des droits sur elle, ni l’utiliser pour la publicité ou à d’autres fins commerciales.',
        'Les styles, les fonds, les dispositions et le design SnapEyes restent à nous, y compris les droits d’auteur éventuels sur ceux-ci. Il en va de même pour les aperçus avec filigrane.',
      ],
    },
    {
      id: 'defects',
      title: 'Réclamations et défauts',
      blocks: [
        `Vos droits légaux en cas de contenu numérique non conforme au contrat s’appliquent intégralement. Si votre fichier est défectueux, par exemple s’il ne peut pas être téléchargé ou ouvert, s’il est endommagé, plus petit que promis ou nettement différent de l’aperçu que vous avez validé, écrivez à ${MAIL} en indiquant votre numéro de commande. Nous réaliserons de nouveau le fichier gratuitement ou, si cela ne corrige pas le défaut, nous vous rembourserons.`,
      ],
    },
    {
      id: 'liability',
      title: 'Responsabilité',
      blocks: [
        'Notre responsabilité est illimitée en cas de faute intentionnelle ou de faute lourde, en cas d’atteinte à la vie, à l’intégrité physique ou à la santé, et partout où la loi impérative le prévoit. Pour le reste, en cas de faute légère, nous ne sommes responsables que du manquement à des obligations contractuelles essentielles, et seulement du dommage typique et prévisible pour ce type de contrat. L’aperçu gratuit est proposé tel quel, sans aucun droit à sa disponibilité.',
      ],
    },
    {
      id: 'disputes',
      title: 'Litiges et droit applicable',
      blocks: [
        'Si quelque chose ne va pas, écrivez-nous d’abord\u00a0: la plupart des problèmes se règlent vite par e-mail.',
        'Si nous ne trouvons pas d’accord, les consommateurs peuvent s’adresser à l’Autorité nationale lituanienne de protection des droits des consommateurs (Valstybinė vartotojų teisių apsaugos tarnyba, [vvtat.lt](https://vvtat.lt)), qui règle les litiges de consommation en dehors des tribunaux, ou aux organismes de protection des consommateurs et aux tribunaux de leur propre pays.',
        'Le droit lituanien s’applique. Si, en tant que consommateur, vous résidez dans un autre pays de l’Union européenne, vous conservez la protection du droit impératif de la consommation de ce pays.',
      ],
    },
    {
      id: 'changes',
      title: 'Modification de ces conditions',
      blocks: ['Les conditions en vigueur au moment où vous passez votre commande s’appliquent à cette commande.'],
    },
  ],
};
