// French ("fr") copy for /order: every key of src/order/copy.ts `en`, in the same structure. Polite "vous", and the words
// of /try and the landing page (œuvre, aperçu, œil, fichier, tirage, carte cadeau). The page words every server answer
// itself from its reason code, as in English. \u00a0 is the no-break space (src/shared/fr.ts says where it stands).
// The right of withdrawal is "droit de rétractation", as the French text of Directive 2011/83/EU has it; the online
// withdrawal function's two button labels are src/shared/legal.ts WITHDRAWAL_ONLINE.fr ("Se rétracter du contrat ici",
// "Confirmer la rétractation"). The statement follows the model withdrawal form (Annex I(B) of the Directive: "Je vous
// notifie par la présente ma rétractation du contrat portant sur ...") and must stay word for word the same as
// api/_lib/withdraw_fr.py STATEMENT_FR. A cancel button here is "Annuler", never "Se rétracter": that word is the
// Directive's word for withdrawing.
import type { OrderCopy } from './copy';
import { CONTACT_EMAIL } from '../landing/config';
import { dateFr, mbFr, whenFr, yeux } from '../shared/fr';

export const fr: OrderCopy = {
  lang: 'fr',
  meta: {
    title: 'Votre commande | SnapEyes',
    description: 'Votre commande SnapEyes\u00a0: l’œuvre de votre iris est créée ici, puis prête à télécharger.',
  },
  switchLabel: 'Langue',
  tag: 'Commande',
  title: 'Votre commande',
  orderNo: (o: string) => `Commande ${o}`,
  loading: 'Ouverture de votre commande…',
  summary: {
    eyes: (n: number) => yeux(n),
    paid: (amount: string) => `Payé\u00a0: ${amount}`,
    inscription: (s: string) => `Inscription\u00a0: ${s}`,
  },
  unpaid: {
    title: 'Pas encore payée',
    body: 'Nous n’avons pas reçu de paiement pour cette commande.',
    confirming: 'Nous vérifions votre paiement auprès de Stripe…',
    expired: 'Cette commande n’a pas été payée dans les 24\u00a0heures\u00a0; elle ne peut donc plus l’être. Rien n’a été débité.',
    hint: 'Si vous venez de payer, vérifiez à nouveau dans un instant. Sinon, vous pouvez retourner au studio et commander de là.',
    check: 'Vérifier à nouveau',
    studio: 'Retour au studio',
  },
  pending: {
    title: 'Votre paiement est en cours de confirmation',
    body: 'Votre moyen de paiement demande un peu plus de temps. Nous commençons votre œuvre dès que le paiement est confirmé. Cette page se met à jour toute seule.',
    // paid, but the order confirmation email (it confirms the withdrawal waiver) has not gone out yet: nothing is made
    mailTitle: 'Paiement reçu',
    mailBody: 'Votre paiement est confirmé. Nous vous envoyons la confirmation de commande par e-mail et commençons votre œuvre juste après. Cette page se met à jour toute seule.',
  },
  making: {
    title: 'Création de votre œuvre',
    lead: 'Votre fichier est créé en 4096\u00a0px, exactement à partir des aperçus que vous avez validés. Comptez environ 30\u00a0secondes par œil.',
    keepOpen: 'Gardez cette page ouverte jusqu’à ce que le téléchargement soit prêt.',
    closeEmail: 'Si vous la fermez, ouvrez le lien reçu par e-mail pour continuer.',
    closeNoEmail: 'Si vous la fermez, rouvrez cette page à la même adresse pour continuer.',
    // the server makes the order by itself (api/_lib/maker.py): the page may be closed
    serverOn: 'Nous créons votre œuvre de notre côté\u00a0: vous pouvez fermer cette page.',
    serverEmail: 'Nous vous envoyons un e-mail quand elle est prête.',
    serverNoEmail: 'Rouvrez cette page plus tard, à la même adresse, pour la télécharger.',
    eye: (i: number) => `Œil ${i}`,
    done: 'Prêt',
    working: 'En cours…',
    waiting: 'En attente',
    composing: 'Assemblage de votre œuvre…',
    part: (k: number, of: number) => `Assemblage de votre œuvre (${k} sur ${of})…`,
    progress: (done: number, n: number) => `${n === 1 ? 'Œil prêt' : 'Yeux prêts'}\u00a0: ${done} sur ${n}`,
    elapsed: (s: number) => `${s}\u00a0s`,
  },
  wait: {
    busy: (s: number) => `Le studio est occupé. Nouvel essai dans ${s}\u00a0s…`,
    network: (s: number) => `La connexion a été coupée. Nouvel essai dans ${s}\u00a0s…`,
    rendering: (s: number) => `Cet œil est déjà en cours de création. Nouvelle vérification dans ${s}\u00a0s…`,
    confirming: (s: number) => `Nouvelle vérification dans ${s}\u00a0s…`,
  },
  review: {
    title: 'Nous vérifions votre œuvre',
    body: 'Nous vérifions nous-mêmes votre œuvre avant de vous la livrer, puis nous vous écrivons par e-mail. Vous n’avez rien à faire.',
  },
  ready: {
    title: 'Votre œuvre est prête',
    download: 'Télécharger en pleine taille',
    open: 'Ouvrir l’image',
    alt: 'Votre œuvre SnapEyes',
    details: (w: number, h: number, mb: string) => `JPEG, ${w} × ${h}\u00a0px, ${mb}\u00a0Mo`,
    link: 'Le lien de téléchargement fonctionne 7\u00a0jours. Pour un nouveau lien, rouvrez cette page quand vous voulez\u00a0: nous gardons votre fichier 12\u00a0mois.',
    email: 'Le lien vers cette page est aussi dans votre e-mail.',
    bookmark: 'Gardez l’adresse de cette page\u00a0: elle vous donne accès à votre fichier.',
  },
  // the order's print (api/_lib/prints.py order_view): preparing, sent (in production), shipped (with its tracking link), canceled
  print: {
    title: 'Votre tirage',
    preparing: 'Il part en fabrication dès que votre fichier est prêt.',
    // the same once the file is delivered already (a print bought after the artwork): it goes to production at once
    preparingNow: 'Il part en fabrication maintenant.',
    sent: 'En fabrication. Nous vous envoyons le lien de suivi par e-mail au moment de l’expédition.',
    shipped: 'En route vers vous.',
    canceled: 'Ce tirage a été annulé. Écrivez-nous si vous avez une question.',
    track: 'Suivre le colis',
  },
  // a print of the artwork, offered under a delivered artwork that has none (./PrintOffer.tsx; api/_lib/prints.py addon_offer, addon_buy and
  // addon_status): the card, the picker's words (src/try/PrintPick.tsx) and the way back from Stripe's payment page
  offer: {
    title: 'Votre œuvre en tirage',
    lead: 'Nous pouvons aussi imprimer cette œuvre pour vous\u00a0: sous verre acrylique, sur métal brillant, sur toile, en affiche ou en bloc acrylique. Et aussi en porte-clés. Chaque tirage est fabriqué sur commande et envoyé chez vous. C’est une commande à part\u00a0; votre fichier reste tel quel.',
    product: 'Tirage',
    choose: 'Choisir un tirage',
    option: (name: string, price: string) => `${name}, ${price}`,
    country: 'Pays de livraison',
    pick: 'Choisir le pays',
    shipping: 'Livraison',
    arrives: 'Le colis est suivi.',
    mockAlt: (name: string) => `${name}\u00a0: aperçu de votre œuvre`,
    total: 'Total',
    opening: 'Ouverture de la page de paiement…',
    consentMissing: 'Cochez la case concernant votre tirage.',
    countryMissing: 'Choisissez le pays de livraison de votre tirage.',
    footnote: 'C’est le prix définitif\u00a0: nous ne sommes pas immatriculés à la TVA, donc aucune TVA n’est ajoutée. Vous indiquez l’adresse de livraison sur la page de paiement.',
    changed: 'Le prix du tirage vient de changer. Vérifiez-le, puis appuyez sur le bouton.',
    unavailable: 'Les tirages ne peuvent pas être commandés en ce moment. Réessayez plus tard.',
    cancelled: 'Le paiement n’a pas eu lieu\u00a0: rien n’a été débité. Vous pouvez commander un tirage ici quand vous voulez.',
    checking: 'Nous confirmons le paiement de votre tirage…',
    slow: 'La confirmation de votre paiement prend un peu plus de temps. Vous n’avez rien à faire\u00a0: votre tirage apparaît ici une fois le paiement confirmé, et nous vous envoyons la confirmation par e-mail.',
    processing: 'Votre moyen de paiement demande un peu plus de temps. Nous commandons votre tirage dès que le paiement est confirmé.',
    expired: 'Cette page de paiement avait expiré\u00a0: rien n’a été débité. Vous pouvez commander à nouveau le tirage ci-dessous.',
    extra: 'Cette commande avait déjà un tirage\u00a0: ce deuxième paiement n’était pas nécessaire. Nous allons le rembourser. Écrivez-nous si vous vouliez l’autre tirage à la place.',
    done: 'Merci, votre tirage est commandé.',
    doneEmail: 'La confirmation vous arrive par e-mail.',
    // a gift voucher on the print (the owner's decision of 2026-11-25 (value vouchers)): the balance of the one the artwork was paid with, or a code typed in
    voucher: {
      balance: (v: string) => `Solde de la carte cadeau\u00a0: ${v}`,
      row: 'Carte cadeau',
      pay: 'À payer',
      open: 'J’ai une carte cadeau',
      apply: 'Utiliser',
      bad: 'Ce code ne peut pas être utilisé ici.',
      artwork: 'Cette carte cadeau ne vaut que pour une œuvre.',
    },
  },
  deleted: {
    title: 'Fichiers supprimés',
    body: `Les fichiers de cette commande ont été supprimés. Écrivez à ${CONTACT_EMAIL}.`,
  },
  errors: {
    title: 'Un problème est survenu',
    bad_link: `Ce lien de commande n’est pas valable. Ouvrez à nouveau le lien reçu par e-mail ou écrivez à ${CONTACT_EMAIL}.`,
    missing: `Cette page a besoin du lien complet, celui de votre e-mail ou de la page de paiement. Si vous ne le trouvez pas, écrivez à ${CONTACT_EMAIL}.`,
    network: 'Nous n’arrivons pas à joindre SnapEyes. Vérifiez votre connexion internet et réessayez.',
    busy: 'Le studio est très occupé en ce moment. Réessayez dans quelques minutes.',
    failed: `Un problème est survenu de notre côté. Réessayez. Si cela se reproduit, écrivez à ${CONTACT_EMAIL} avec votre numéro de commande.`,
    retry: 'Réessayer',
  },
  // The online withdrawal function (Art. 11a Directive 2011/83/EU as amended by Directive (EU) 2023/2673): a button with
  // the statutory words, a short statement form (name, contract, email for the receipt) and a second button with the
  // statutory words that sends it (./WithdrawPanel.tsx).
  withdraw: {
    heading: 'Se rétracter du contrat',
    lead: 'Au moment de commander, vous avez accepté que nous commencions tout de suite la réalisation de votre fichier. Tant que nous n’avons pas commencé, vous pouvez vous rétracter de ce contrat ici. Dès que la réalisation commence, votre droit de rétractation prend fin.',
    acl: 'Il s’agit du droit de rétractation prévu par le droit européen de la consommation, si vous changez d’avis. Il ne change rien à vos droits selon la loi australienne sur la consommation (Australian Consumer Law)\u00a0: si votre fichier est défectueux ou non conforme à sa description, écrivez-nous avec votre numéro de commande.',
    us: 'Il s’agit du droit de rétractation prévu par le droit européen de la consommation, si vous changez d’avis. Il ne change rien à vos droits en cas de fichier défectueux\u00a0: si votre fichier est défectueux ou non conforme à sa description, écrivez-nous avec votre numéro de commande.',
    info: 'Droit de rétractation',
    formLead: (confirm: string) => `Vérifiez vos données. Avec «\u00a0${confirm}\u00a0», vous nous envoyez cette déclaration\u00a0:`,
    // identical to api/_lib/withdraw_fr.py STATEMENT_FR ({order} there)
    statement: (o: string) => `Je vous notifie par la présente ma rétractation du contrat portant sur la fourniture du contenu numérique suivant\u00a0: œuvre SnapEyes, commande ${o}.`,
    statementNoOrder: 'Je vous notifie par la présente ma rétractation du contrat portant sur la fourniture du contenu numérique suivant\u00a0: œuvre SnapEyes, commande indiquée ci-dessous.',
    name: 'Votre nom',
    email: 'Adresse e-mail pour la confirmation',
    emailHint: 'Nous envoyons l’accusé de réception, avec la date et l’heure, à cette adresse.',
    emailHintNoLink: 'Indiquez l’adresse e-mail utilisée pour payer\u00a0: elle nous montre que la commande est la vôtre. Nous y envoyons l’accusé de réception, avec la date et l’heure.',
    order: 'Numéro de commande',
    orderHint: 'Il se trouve dans l’e-mail de confirmation et sur la page de commande.',
    sending: 'Envoi de votre rétractation…',
    cancel: 'Annuler',
    back: 'Retour à votre commande',
    invalid: {
      name: 'Indiquez votre nom.',
      email: 'Indiquez une adresse e-mail valable.',
      order: 'Indiquez votre numéro de commande tel qu’il figure dans votre e-mail.',
    },
    errors: {
      network: 'Nous n’arrivons pas à joindre SnapEyes et ne savons donc pas si votre rétractation est arrivée. Vérifiez votre connexion et réessayez\u00a0: l’envoyer deux fois ne pose aucun problème.',
      busy: `Notre système est occupé\u00a0: votre rétractation n’a pas pu être enregistrée. Réessayez dans un instant ou envoyez-la à ${CONTACT_EMAIL}\u00a0: un e-mail est tout aussi valable.`,
      unmatched: (when: string | null) => `Nous n’avons pas trouvé de commande qui corresponde à ces données. Nous avons gardé votre déclaration${when ? ` (reçue le ${when})` : ''} et la vérifions nous-mêmes. Vérifiez le numéro de commande et, si vous n’avez pas utilisé le lien de votre commande, indiquez l’adresse e-mail utilisée pour payer. Vous pouvez aussi écrire à ${CONTACT_EMAIL}.`,
      // api/_lib/withdraw.py 409 no_order: nothing was stored, so nothing here may say it was kept
      no_order: `Nous n’avons pas trouvé de commande avec ce numéro\u00a0; rien n’a été enregistré. Vérifiez-le ou écrivez à ${CONTACT_EMAIL}.`,
      not_paid: 'Cette commande n’a jamais été payée\u00a0: il n’y a donc aucun contrat dont se rétracter. Rien n’a été débité.',
      invalid: 'Vérifiez votre nom et votre adresse e-mail, puis réessayez.',
      paused: `La rétractation en ligne n’est pas possible en ce moment. Envoyez votre rétractation à ${CONTACT_EMAIL}\u00a0: un e-mail est tout aussi valable.`,
      too_many: `Nous avons déjà reçu aujourd’hui plusieurs déclarations de rétractation pour cette commande. S’il manque quelque chose, écrivez à ${CONTACT_EMAIL}.`,
      failed: `Votre rétractation n’a pas pu être envoyée. Réessayez ou envoyez-la à ${CONTACT_EMAIL}\u00a0: un e-mail est tout aussi valable.`,
    },
    done: {
      effectiveTitle: 'Rétractation bien reçue',
      lapsedTitle: 'Déclaration bien reçue',
      checking: 'Nous vérifions maintenant votre commande nous-mêmes et vous envoyons le résultat par e-mail.',
      received: (when: string) => `Nous avons reçu votre rétractation le ${when}.`,
      effective: 'Votre rétractation du contrat est effective. Nous ne réalisons pas votre fichier.',
      refund: (amount: string) => `Nous vous remboursons les ${amount} que vous avez payés, par le même moyen de paiement, au plus tard dans les 14\u00a0jours.`,
      refundNoAmount: 'Nous vous remboursons ce que vous avez payé, par le même moyen de paiement, au plus tard dans les 14\u00a0jours.',
      refundBy: (amount: string, date: string) => `Nous vous remboursons les ${amount} que vous avez payés, par le même moyen de paiement, au plus tard le ${date}. Ce remboursement est sans frais pour vous.`,
      settling: 'Votre paiement était encore en cours de traitement au moment de votre rétractation. S’il nous parvient, nous le remboursons en totalité, par le même moyen de paiement, au plus tard dans les 14\u00a0jours.',
      refundStarted: (amount: string) => `Le remboursement de ${amount} sur le moyen de paiement que vous avez utilisé est lancé. Selon votre banque, il peut mettre quelques jours à arriver.`,
      lapsed: 'La réalisation de votre fichier avait déjà commencé. Au moment de commander, vous avez accepté que nous commencions tout de suite et reconnu perdre votre droit de rétractation dès ce moment\u00a0: il avait donc déjà pris fin. Votre commande reste en place\u00a0: votre fichier est sur votre page de commande.',
      lapsedTerms: 'La réalisation de votre fichier avait déjà commencé. Selon nos conditions générales de vente, en payant, vous avez accepté que nous commencions tout de suite et qu’il ne soit plus possible de se rétracter ensuite\u00a0: ce droit avait donc déjà pris fin. Votre commande reste en place\u00a0: votre fichier est sur votre page de commande.',
      lapsedPeriod: 'Le délai de rétractation de 14\u00a0jours était déjà terminé pour cette commande\u00a0: votre droit de rétractation avait donc pris fin quand votre déclaration est arrivée.',
      lapsedHelp: 'Nous lisons tout de même votre déclaration personnellement et vous répondons par e-mail. Vos droits légaux en cas de fichier défectueux restent inchangés.',
      mailSent: (email: string) => `Nous envoyons un accusé de réception à ${email}.`,
      mailRedirected: 'Nous envoyons un accusé de réception à l’adresse e-mail utilisée pour payer.',
      mailLater: (email: string) => `Nous n’avons pas pu envoyer l’accusé de réception à ${email} pour l’instant. Nous l’envoyons dès que possible. Votre rétractation compte à partir de l’heure indiquée ci-dessus.`,
      mailFailed: (email: string) => `Nous n’avons pas pu envoyer l’accusé de réception à ${email}. Votre rétractation est enregistrée à l’heure indiquée ci-dessus. Vérifiez cette adresse ou écrivez à ${CONTACT_EMAIL} pour en recevoir une copie.`,
    },
    withdrawn: {
      title: 'Rétractation reçue pour cette commande',
      body: (when: string) => `Nous avons reçu votre rétractation le ${when}. Rien n’est réalisé pour cette commande.`,
      bodyNoTime: 'Nous avons reçu votre rétractation. Rien n’est réalisé pour cette commande.',
    },
    unpaid: 'Cette commande n’est pas payée\u00a0: il n’y a donc aucun contrat dont se rétracter. Rien n’a été débité.',
  },
  contact: {
    lead: 'Une question sur votre commande\u00a0?',
    write: (email: string) => `Écrire à ${email}`,
    subject: (o: string) => `Commande SnapEyes ${o}`,
  },
};

// The helpers of src/order/copy.ts for 'fr'. The amount of a paid order is shown in its own currency by
// src/shared/markets.ts money() ("24,97 €").
/** mbOf(bytes, 'fr'): "4,2" */
export const mbOfFr = (bytes: number) => mbFr(bytes);
/** dateOf(unixSeconds, 'fr'): "13/10/2026" (the date a refund is due by: "au plus tard le ...") */
export const dateOfFr = (unixSeconds: number) => dateFr(unixSeconds);
/** whenOf(unixSeconds, 'fr'): "29/09/2026 à 13:15 (UTC+2)" (the withdrawal receipt names date and time) */
export const whenOfFr = (unixSeconds: number) => whenFr(unixSeconds);
