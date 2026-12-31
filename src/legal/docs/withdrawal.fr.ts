// Droit de rétractation: the French twin of `en` in src/legal/docs/withdrawal.ts, same section ids and blocks in the same
// order. Every rule of the English header (when the right ends, as api/_lib/withdraw.py decides it; the online
// function; the receipts and their limits) holds here word for word in meaning.
//
// The right of withdrawal is "droit de rétractation", the period "délai de rétractation", the statement "déclaration de
// rétractation", the receipt "accusé de réception de la rétractation", a durable medium "support durable": the words of
// the official French text of Directive 2011/83/EU. The statutory parts are the EU models in that text, kept word for word
// (checked 2026-12-31 against the Publications Office's French editions of 2011/83/EU, (EU) 2019/2161 and OJ L, 2023/2673,
// 28.11.2023). No national model is used here: this file follows the English one block for block.
//  - "right": Annex I(A) "Informations standardisées sur la rétractation" in the wording of Directive (EU) 2019/2161
//    ("lettre envoyée par la poste ou courrier électronique"). Its gaps are filled as its own instructions say: [1] "de la
//    conclusion du contrat" (instruction 1 a: digital content not supplied on a tangible medium), [2] the seller's details in
//    brackets (contactLineFr: name, address, email, and the phone once the owner shows one; the owner decided to show none,
//    PHONE_OMITTED_BY_OWNER), [3] the sentence of instruction 3 as replaced by Annex I of Directive (EU) 2023/2673 for
//    an obligatory online function, with the address and the button inserted where the model says "[insérer l’adresse du
//    site internet ou une autre référence adéquate indiquant où se trouve la fonction de rétractation]".
//  - "effects": the model's paragraph, unchanged. Delivery costs do not exist here, but the clause stays: it is the
//    unchanged model.
//  - "form": Annex I(B) "Modèle de formulaire de rétractation", word for word, its "À l’attention de" line filled with
//    formLineFr. Typography only: the model starts its lines with an em dash; here they are the lines of a box, each with
//    its colon (owner rule: no en or em dashes anywhere).
// The model writes "quatorze jours" in words; our own sentences write "14 jours", as the English ones do.
// The online function's labels are WITHDRAWAL_ONLINE.fr in src/shared/legal.ts: "Confirmer la rétractation" is the Directive's
// own label (Art. 11a(3)); for the first one Art. 11a(1) says "renoncer au contrat ici" or a similar unambiguous wording, and
// ours is "Se rétracter du contrat ici". The early end for digital content is Art. 16(m) of the Directive.
// "jour ouvrable" is the word of Regulation 1182/71 Art. 3(4) in French: there not a Saturday, a Sunday or a holiday, which is
// how withdraw.py period_end counts it.
// Not reviewed by a lawyer.
import type { LegalDoc } from '../types';
import { CONTACT_EMAIL, contactLine, formLine } from '../facts';
import { WITHDRAWAL_ONLINE, withdrawFunctionAddress, withdrawFunctionHref } from '../../shared/legal';

const formLineFr = formLine('fr');
const contactLineFr = contactLine('fr');
const WITHDRAWAL_ONLINE_FR = WITHDRAWAL_ONLINE.fr;
const withdrawFunctionHrefFr = () => withdrawFunctionHref('fr');
const withdrawFunctionAddressFr = () => withdrawFunctionAddress('fr');

const W = WITHDRAWAL_ONLINE_FR;

export const fr: LegalDoc = {
  title: 'Droit de rétractation',
  description:
    'Informations sur la rétractation pour les fichiers numériques SnapEyes\u00a0: le droit de rétractation de 14\u00a0jours, quand il prend fin plus tôt, et un modèle de formulaire de rétractation.',
  lead:
    'Votre œuvre est un fichier numérique réalisé pour vous, et vous en voyez un aperçu gratuit avant d’acheter. En payant, vous acceptez que nous commencions immédiatement la réalisation de votre fichier et qu’une fois que nous avons commencé, il ne soit plus possible de se rétracter du contrat et que le prix ne soit pas remboursé. Voici les informations complètes, avec le modèle de formulaire pour une rétractation avant que nous commencions.',
  sections: [
    {
      id: 'right',
      title: 'Droit de rétractation',
      blocks: [
        'Vous avez le droit de vous rétracter du présent contrat sans donner de motif dans un délai de quatorze jours.',
        'Le délai de rétractation expire quatorze jours après le jour de la conclusion du contrat.',
        `Pour exercer le droit de rétractation, vous devez nous notifier (${contactLineFr}) votre décision de rétractation du présent contrat au moyen d’une déclaration dénuée d’ambiguïté (par exemple, lettre envoyée par la poste ou courrier électronique). Vous pouvez utiliser le modèle de formulaire de rétractation mais ce n’est pas obligatoire. Vous pouvez également exercer votre droit de rétractation en ligne sur [${withdrawFunctionAddressFr()}](${withdrawFunctionHrefFr()}) (le bouton «\u00a0${W.button}\u00a0»). Si vous utilisez cette fonctionnalité en ligne, nous vous enverrons, sans retard excessif, un accusé de réception de la rétractation sur un support durable (par exemple, par courriel), y compris son contenu ainsi que la date et l’heure de sa soumission.`,
        'Pour que le délai de rétractation soit respecté, il suffit que vous transmettiez votre communication relative à l’exercice du droit de rétractation avant l’expiration du délai de rétractation.',
      ],
    },
    {
      id: 'effects',
      title: 'Effets de la rétractation',
      blocks: [
        'En cas de rétractation de votre part du présent contrat, nous vous rembourserons tous les paiements reçus de vous, y compris les frais de livraison (à l’exception des frais supplémentaires découlant du fait que vous avez choisi, le cas échéant, un mode de livraison autre que le mode moins coûteux de livraison standard proposé par nous) sans retard excessif et, en tout état de cause, au plus tard quatorze jours à compter du jour où nous sommes informés de votre décision de rétractation du présent contrat. Nous procéderons au remboursement en utilisant le même moyen de paiement que celui que vous aurez utilisé pour la transaction initiale, sauf si vous convenez expressément d’un moyen différent\u00a0; en tout état de cause, ce remboursement n’occasionnera pas de frais pour vous.',
      ],
    },
    {
      id: 'expiry',
      title: 'Quand le droit de rétractation prend fin plus tôt',
      blocks: [
        '**Votre droit de rétractation prend fin** dès que nous avons commencé la réalisation de votre fichier (l’exécution du contrat). En payant, vous acceptez que nous commencions immédiatement, avant la fin du délai de rétractation, et qu’il ne soit plus possible de se rétracter du contrat une fois que nous avons commencé\u00a0; nos [conditions générales de vente](doc:terms#withdrawal) le disent.',
        'Nous commençons juste après le départ de votre e-mail de confirmation de commande, normalement dans la minute qui suit votre paiement, pendant que votre page de commande est ouverte\u00a0: la page de paiement vous y conduit directement. Si vous n’êtes pas sur votre page de commande à ce moment-là, nous commençons lorsque vous la rouvrez avec le lien contenu dans cet e-mail. À partir de ce moment, il n’est plus possible de se rétracter du contrat et le prix n’est pas remboursé, même si votre fichier est encore en cours de réalisation ou attend notre contrôle qualité. Si nous n’avons pas commencé, votre droit de rétractation prend fin à l’expiration du délai de rétractation de 14\u00a0jours\u00a0: le jour de votre paiement n’est pas compté, et si le dernier jour du délai est un samedi, un dimanche ou un jour férié, le délai prend fin à la fin du jour ouvrable suivant.',
        'Si nous ne pouvons pas livrer votre fichier, nous vous remboursons intégralement. Vos droits légaux en cas de fichier défectueux restent inchangés\u00a0: voir [Réclamations et défauts](doc:terms#defects) dans nos conditions générales de vente.',
      ],
    },
    {
      id: 'online',
      title: 'Se rétracter en ligne',
      blocks: [
        `Tant que dure votre droit de rétractation, vous pouvez vous rétracter en ligne à tout moment avec la fonction [«\u00a0${W.button}\u00a0»](${withdrawFunctionHrefFr()}). Vous la trouvez en bas de nos pages d’informations légales. L’ouverture de votre page de commande lance la réalisation de votre fichier une fois que votre e-mail de confirmation de commande est parti, et à partir de là il n’est plus possible de se rétracter du contrat (voir [Quand le droit de rétractation prend fin plus tôt](#expiry)).`,
        `Comment ça marche\u00a0: saisissez votre nom, votre numéro de commande (il est déjà rempli si vous venez de votre page de commande ou par le lien de rétractation) et l’adresse e-mail pour l’accusé de réception, puis envoyez votre rétractation avec le bouton «\u00a0${W.confirm}\u00a0». Si vous venez sans l’un de ces liens, indiquez l’adresse e-mail avec laquelle vous avez payé, pour que nous puissions retrouver votre commande. Si ces données ne correspondent à aucune de nos commandes, la page vous le dit\u00a0; nous conservons tout de même votre déclaration, nous la vérifions à la main et nous vous envoyons un accusé de réception par e-mail. Pour éviter tout abus de nos e-mails, les accusés de réception sont limités\u00a0: pour les déclarations qui ne correspondent à aucune de nos commandes, à deux par jour et quatre par mois à la même adresse\u00a0; pour une commande, à trois en tout à des adresses autres que celle avec laquelle elle a été payée (les suivants partent à l’adresse avec laquelle vous avez payé)\u00a0; et pour une déclaration répétée au sujet d’une commande pour laquelle nous avons déjà répondu, à un par jour pour cette commande et cinq par jour pour toutes les commandes réunies. Si la page ne peut pas recevoir votre déclaration, par exemple à cause d’une panne technique ou d’un nombre inhabituel de déclarations, elle vous le dit\u00a0: envoyez-nous alors votre rétractation par e-mail\u00a0; un e-mail est tout aussi valable.`,
        'Ce qui se passe ensuite\u00a0: nous enregistrons votre déclaration avec la date et l’heure où elle nous est parvenue. Si votre commande est payée, que nous n’avons pas commencé la réalisation de votre fichier et que le délai de rétractation de 14\u00a0jours n’est pas terminé, votre rétractation prend effet\u00a0: nous arrêtons votre commande, rien n’est donc réalisé, et nous vous remboursons comme décrit sous [Effets de la rétractation](#effects). Si votre paiement était encore en cours de traitement au moment de votre rétractation, rien n’est réalisé non plus et, si le paiement nous parvient, nous le remboursons intégralement. Nous vous envoyons sans retard, par e-mail, un accusé de réception avec le contenu de votre rétractation, sa date et son heure.',
        'Si nous avions déjà commencé la réalisation de votre fichier avec votre accord, ou si le délai de rétractation de 14\u00a0jours était terminé, votre droit de rétractation avait déjà pris fin (voir [Quand le droit de rétractation prend fin plus tôt](#expiry))\u00a0: la page et l’accusé de réception vous le disent, et nous examinons quand même votre déclaration personnellement. Si votre commande n’a jamais été payée, il n’y a pas de contrat dont se rétracter\u00a0: la page vous le dit, et rien n’a été débité. Vos droits en cas de fichier défectueux restent inchangés.',
      ],
    },
    {
      id: 'form',
      title: 'Modèle de formulaire de rétractation',
      blocks: [
        '(Veuillez compléter et renvoyer le présent formulaire uniquement si vous souhaitez vous rétracter du contrat.)',
        {
          box: [
            `À l’attention de\u00a0: ${formLineFr}`,
            'Je/Nous\u00a0(*) vous notifie/notifions\u00a0(*) par la présente ma/notre\u00a0(*) rétractation du contrat portant sur la vente du bien\u00a0(*)/pour la prestation de service\u00a0(*) ci-dessous\u00a0:',
            'Commandé le\u00a0(*)/reçu le\u00a0(*)\u00a0:',
            'Nom du (des) consommateur(s)\u00a0:',
            'Adresse du (des) consommateur(s)\u00a0:',
            'Signature du (des) consommateur(s) (uniquement en cas de notification du présent formulaire sur papier)\u00a0:',
            'Date\u00a0:',
            '(*) Biffez la mention inutile.',
          ],
        },
        `Par e-mail, envoyez simplement le formulaire complété, ou votre propre déclaration, à [${CONTACT_EMAIL}](mailto:${CONTACT_EMAIL}?subject=R%C3%A9tractation). Merci d’ajouter votre numéro de commande si vous l’avez. En ligne, utilisez la fonction [«\u00a0${W.button}\u00a0»](${withdrawFunctionHrefFr()}) décrite ci-dessus.`,
      ],
    },
  ],
};
