// Every string the /order page shows, in English, German (formal "Sie", the words of /try and the landing page:
// Kunstwerk, Vorschau, Auge, Datei), Lithuanian (./copy.lt.ts), Hungarian (./copy.hu.ts), Croatian (./copy.hr.ts), Finnish (./copy.fi.ts), Estonian (./copy.et.ts), Latvian (./copy.lv.ts) and French (./copy.fr.ts). The server's own sentences are English only, so the page never shows them: it
// words every answer itself from the server's reason code.
import { CONTACT_EMAIL } from '../landing/config';
import type { Lang } from '../try/lang';
import { hu, dateOfHu, mbOfHu, whenOfHu } from './copy.hu';
import { hr, dateOfHr, mbOfHr, whenOfHr } from './copy.hr';
import { fi, dateOfFi, mbOfFi, whenOfFi } from './copy.fi';
import { et, dateOfEt, mbOfEt, whenOfEt } from './copy.et';
import { lv, dateOfLv, mbOfLv, whenOfLv } from './copy.lv';
import { fr, dateOfFr, mbOfFr, whenOfFr } from './copy.fr';
import { lt, dateOfLt, mbOfLt, whenOfLt } from './copy.lt';

const en = {
  lang: 'en' as Lang,
  meta: {
    title: 'Your order | SnapEyes',
    description: 'Your SnapEyes order: your iris artwork is made here and ready to download.',
  },
  switchLabel: 'Language',
  tag: 'Order',
  title: 'Your order',
  orderNo: (o: string) => `Order ${o}`,
  loading: 'Opening your order…',
  summary: {
    eyes: (n: number) => (n === 1 ? '1 eye' : `${n} eyes`),
    paid: (amount: string) => `Paid ${amount}`,
    inscription: (s: string) => `Inscription: ${s}`,
  },
  unpaid: {
    title: 'Not paid yet',
    body: 'We have not received a payment for this order.',
    confirming: 'We are checking your payment with Stripe…',
    expired: 'This order was not paid within 24 hours, so it can no longer be paid. Nothing was charged for it.',
    hint: 'If you have just paid, check again in a moment. Otherwise you can go back to the studio and order from there.',
    check: 'Check again',
    studio: 'Back to the studio',
  },
  pending: {
    title: 'Your payment is being confirmed',
    body: 'Your payment method takes a little longer to confirm. We start on your artwork as soon as it is confirmed. This page checks again by itself.',
    // paid, but the order confirmation email (it confirms the withdrawal waiver) has not gone out yet: nothing is made
    // before it has (api/order.py status: state "pending", waiting_for "confirmation_email")
    mailTitle: 'Payment received',
    mailBody: 'Your payment is confirmed. We are sending your order confirmation by email and start on your artwork right after. This page checks again by itself.',
  },
  making: {
    title: 'Making your artwork',
    lead: 'Your file is made at 4096 px from exactly the previews you approved. This takes about 30 seconds per eye.',
    keepOpen: 'Please keep this page open until your download is ready.',
    closeEmail: 'If you close it, open the link in your email to continue.',
    closeNoEmail: 'If you close it, open this page again at the same address to continue.',
    // the server makes the order by itself (api/_lib/maker.py, status server.active): the page may be closed
    serverOn: 'We are making your artwork on our side, so you can close this page.',
    serverEmail: 'We email you when it is ready.',
    serverNoEmail: 'Open this page again later at the same address to download it.',
    eye: (i: number) => `Eye ${i}`,
    done: 'Ready',
    working: 'In progress…',
    waiting: 'Waiting',
    composing: 'Putting your artwork together…',
    // a plan of several steps (api/_lib/styles/steps.py): which one is running
    part: (k: number, of: number) => `Putting your artwork together (${k} of ${of})…`,
    progress: (done: number, n: number) => `${done} of ${n} ${n === 1 ? 'eye' : 'eyes'} ready`,
    elapsed: (s: number) => `${s} s`,
  },
  wait: {
    busy: (s: number) => `The studio is busy right now. Trying again in ${s} s…`,
    network: (s: number) => `The connection was interrupted. Trying again in ${s} s…`,
    rendering: (s: number) => `This eye is already being made. Checking again in ${s} s…`,
    confirming: (s: number) => `Checking again in ${s} s…`,
  },
  review: {
    title: 'We are checking your artwork',
    body: 'We are checking your artwork by hand before it is delivered and will email you. You do not need to do anything.',
  },
  ready: {
    title: 'Your artwork is ready',
    download: 'Download the full-size file',
    open: 'Open the image',
    alt: 'Your SnapEyes artwork',
    details: (w: number, h: number, mb: string) => `JPEG, ${w} × ${h} px, ${mb} MB`,
    link: 'The download link works for 7 days. Open this page again at any time for a fresh link: we keep your file for 12 months.',
    email: 'The link to this page is also in your email.',
    bookmark: 'Keep the address of this page: it is your access to your file.',
  },
  // the order's print (api/_lib/prints.py order_view): preparing, sent (in production), shipped (with its tracking link), canceled
  print: {
    title: 'Your print',
    preparing: 'We send it to production as soon as your file is ready.',
    // the same once the file is delivered already (a print bought after the artwork): it goes to production at once
    preparingNow: 'We are sending it to production now.',
    sent: 'In production. We email you the tracking link when it ships.',
    shipped: 'On its way to you.',
    canceled: 'This print was cancelled. Write to us if you have a question.',
    track: 'Track the parcel',
  },
  // a print of the artwork, offered under a delivered artwork that has none (./PrintOffer.tsx; api/_lib/prints.py addon_offer, addon_buy and
  // addon_status): the card, the picker's words (src/try/PrintPick.tsx) and the way back from Stripe's payment page
  offer: {
    title: 'Your artwork as a print',
    lead: 'We can also print this artwork for you: behind acrylic glass, on glossy metal, on canvas, as a poster or as an acrylic block. Also as a keyring. Each one is made to order and shipped to you. It is a separate order; your file stays as it is.',
    product: 'Print',
    choose: 'Choose a print',
    option: (name: string, price: string) => `${name}, ${price}`,
    country: 'Delivery country',
    pick: 'Choose the country',
    shipping: 'Shipping',
    arrives: 'The parcel is tracked.',
    mockAlt: (name: string) => `${name}: a preview of your artwork`,
    total: 'Total',
    opening: 'Opening the payment page…',
    consentMissing: 'Please tick the box about your print.',
    countryMissing: 'Please choose the delivery country of your print.',
    footnote: 'This is the final price: we are not registered for VAT, so no VAT is added. You enter the delivery address on the payment page.',
    changed: 'The price of the print changed just now. Please look at it again, then press the button.',
    unavailable: 'Prints cannot be ordered right now. Please try again later.',
    cancelled: 'You came back without paying, so nothing was charged. You can order a print here whenever you like.',
    checking: 'We are confirming your payment for the print…',
    slow: 'Your payment is taking a little longer to confirm. You do not need to do anything: your print appears here once it is confirmed, and we email you the confirmation.',
    processing: 'Your payment method takes a little longer to confirm. We order your print as soon as it is confirmed.',
    expired: 'That payment page had expired, so nothing was charged. You can order the print again below.',
    extra: 'This order already had a print, so this second payment was not needed. We will refund it. Write to us if you wanted the other print instead.',
    done: 'Thank you, your print is ordered.',
    doneEmail: 'The confirmation is on its way to you by email.',
    // a gift voucher on the print (the owner's decision of 2026-11-25 (value vouchers)): the balance of the one the artwork was paid with, or a code typed in
    voucher: {
      balance: (v: string) => `Gift voucher balance: ${v}`,
      row: 'Gift voucher',
      pay: 'To pay',
      open: 'I have a gift voucher',
      apply: 'Apply',
      bad: 'This code cannot be used here.',
      artwork: 'This voucher pays for an artwork only.',
    },
  },
  deleted: {
    title: 'Files deleted',
    body: `The files of this order were deleted. Write to ${CONTACT_EMAIL}.`,
  },
  errors: {
    title: 'Something went wrong',
    bad_link: `This order link is not valid. Please open the link from your email again, or write to ${CONTACT_EMAIL}.`,
    missing: `This page needs the full link from your email or from the payment page. If you cannot find it, write to ${CONTACT_EMAIL}.`,
    network: 'We could not reach SnapEyes. Please check your internet connection and try again.',
    busy: 'The studio is very busy right now. Please try again in a few minutes.',
    failed: `Something went wrong on our side. Please try again. If it happens again, write to ${CONTACT_EMAIL} with your order number.`,
    retry: 'Try again',
  },
  // The online withdrawal function (Art. 11a Directive 2011/83/EU as amended by Directive (EU) 2023/2673; § 356a
  // BGB): a button labelled with the statutory words, a short statement form (name, contract, email for the receipt),
  // and a second button with the statutory words that sends it (./WithdrawPanel.tsx). The two button labels are
  // src/shared/legal.ts WITHDRAWAL_ONLINE, which the legal pages quote.
  withdraw: {
    heading: 'Withdraw from the contract',
    lead: 'At checkout you agreed that we start making your file right away. Until we have started, you can withdraw from this contract here. Once making has started, your right of withdrawal has ended.',
    // an order of the Australian market (src/shared/legal.ts legalEdition "au"): shown under the lead and under a
    // lapsed answer, so that nothing here reads as "no refunds" (the Australian Consumer Law cannot be excluded)
    acl: "This is the right of withdrawal under EU consumer law, for cancelling when you change your mind. It doesn't affect your rights under the Australian Consumer Law: if your file is faulty or not as described, write to us with your order number.",
    // an order of the US market (legalEdition "us", English): the same line without the Australian Consumer Law
    us: "This is the right of withdrawal under EU consumer law, for cancelling when you change your mind. It doesn't affect your rights if your file is faulty: if your file is faulty or not as described, write to us with your order number.",
    info: 'Right of withdrawal',
    formLead: (confirm: string) => `Please check your details. With "${confirm}" you send us this statement:`,
    statement: (o: string) => `I hereby withdraw from the contract I concluded for the supply of the following digital content: SnapEyes artwork, order ${o}.`,
    statementNoOrder: 'I hereby withdraw from the contract I concluded for the supply of the following digital content: SnapEyes artwork, the order named below.',
    name: 'Your name',
    email: 'Email address for the confirmation',
    emailHint: 'We send the confirmation of receipt, with the date and time, to this address.',
    emailHintNoLink: 'Please use the email address you paid with: it shows us that the order is yours. We send the confirmation of receipt, with the date and time, to this address.',
    order: 'Order number',
    orderHint: 'You find it in your order confirmation email and on the order page.',
    sending: 'Sending your withdrawal…',
    cancel: 'Cancel',
    back: 'Back to your order',
    invalid: {
      name: 'Please enter your name.',
      email: 'Please enter a valid email address.',
      order: 'Please enter your order number as it appears in your email.',
    },
    errors: {
      network: 'We could not reach SnapEyes, so we cannot tell whether your withdrawal arrived. Please check your connection and try again: sending it again does no harm.',
      busy: `Our system is busy right now, so your withdrawal could not be recorded. Please try again in a moment, or write your withdrawal to ${CONTACT_EMAIL}: an email is just as valid.`,
      unmatched: (when: string | null) => `We could not match your statement to an order with these details. We have kept it${when ? ` (received on ${when})` : ''} and check it by hand. Please check the order number and, if you came without the link to your order, use the email address you paid with. You can also write to ${CONTACT_EMAIL}.`,
      // api/_lib/withdraw.py 409 no_order: nothing was stored, so nothing here may say it was kept
      no_order: `We could not find an order with this number; nothing was recorded. Check it or write to ${CONTACT_EMAIL}.`,
      not_paid: 'This order was never paid, so there is no contract to withdraw from. Nothing was charged.',
      invalid: 'Please check your name and email address and try again.',
      paused: `We cannot take online withdrawals at the moment. Please write your withdrawal to ${CONTACT_EMAIL}: an email is just as valid.`,
      too_many: `We have already received several withdrawal statements for this order today. If something is missing, please write to ${CONTACT_EMAIL}.`,
      failed: `Your withdrawal could not be sent. Please try again, or write your withdrawal to ${CONTACT_EMAIL}: an email is just as valid.`,
    },
    done: {
      effectiveTitle: 'Your withdrawal was received',
      lapsedTitle: 'Your statement was received',
      checking: 'We now check your order by hand and email you the result.',
      received: (when: string) => `We received your withdrawal on ${when}.`,
      effective: 'Your contract is withdrawn. We do not make your file.',
      refund: (amount: string) => `We refund the ${amount} you paid to the payment method you used, within 14 days at the latest.`,
      refundNoAmount: 'We refund what you paid to the payment method you used, within 14 days at the latest.',
      refundBy: (amount: string, date: string) => `We refund the ${amount} you paid to the payment method you used, by ${date} at the latest. You pay no fees for this.`,
      settling: 'Your payment was still being processed when you withdrew. If it reaches us, we refund it in full to the payment method you used, within 14 days at the latest.',
      refundStarted: (amount: string) => `The refund of ${amount} to the payment method you used has been started. Depending on your bank it can take a few days to arrive.`,
      lapsed: 'Making your file had already started. At checkout you agreed that we start right away and confirmed that you lose your right of withdrawal once we have started, so the right had already ended. Your order stays in place: you find your file on your order page.',
      lapsedTerms: 'Making your file had already started. Under our terms of sale, by paying you agreed that we start right away and that the contract can no longer be withdrawn from once we have started, so the right had already ended. Your order stays in place: you find your file on your order page.',
      lapsedPeriod: 'The 14-day withdrawal period for this order had already ended, so your right of withdrawal had ended when your statement arrived.',
      lapsedHelp: 'We still look at your statement personally and reply to you by email. Your statutory rights for a defective file are not affected.',
      mailSent: (email: string) => `A confirmation of receipt is on its way to ${email}.`,
      mailRedirected: 'A confirmation of receipt is on its way to the email address you paid with.',
      mailLater: (email: string) => `We could not send the confirmation of receipt to ${email} just now. We send it as soon as we can. Your withdrawal counts from the time above.`,
      mailFailed: (email: string) => `We could not send the confirmation of receipt to ${email}. Your withdrawal is on record from the time above. Please check that address, or write to ${CONTACT_EMAIL} for a copy.`,
    },
    withdrawn: {
      title: 'This order was withdrawn',
      body: (when: string) => `Your withdrawal was received on ${when}. Nothing is made for this order.`,
      bodyNoTime: 'Your withdrawal was received. Nothing is made for this order.',
    },
    unpaid: 'This order is not paid, so there is no contract to withdraw from. Nothing was charged.',
  },
  contact: {
    lead: 'Questions about your order?',
    write: (email: string) => `Write to ${email}`,
    subject: (o: string) => `SnapEyes order ${o}`,
  },
};

export type OrderCopy = typeof en;

const de: OrderCopy = {
  lang: 'de',
  meta: {
    title: 'Ihre Bestellung | SnapEyes',
    description: 'Ihre SnapEyes-Bestellung: Hier wird Ihr Iris-Kunstwerk erstellt und steht zum Download bereit.',
  },
  switchLabel: 'Sprache',
  tag: 'Bestellung',
  title: 'Ihre Bestellung',
  orderNo: (o: string) => `Bestellung ${o}`,
  loading: 'Ihre Bestellung wird geöffnet…',
  summary: {
    eyes: (n: number) => (n === 1 ? '1 Auge' : `${n} Augen`),
    paid: (amount: string) => `Bezahlt: ${amount}`,
    inscription: (s: string) => `Widmung: ${s}`,
  },
  unpaid: {
    title: 'Noch nicht bezahlt',
    body: 'Für diese Bestellung ist bei uns noch keine Zahlung eingegangen.',
    confirming: 'Wir prüfen Ihre Zahlung bei Stripe…',
    expired: 'Diese Bestellung wurde nicht innerhalb von 24 Stunden bezahlt und kann daher nicht mehr bezahlt werden. Dafür wurde nichts berechnet.',
    hint: 'Wenn Sie gerade bezahlt haben, prüfen Sie es gleich noch einmal. Andernfalls können Sie zurück ins Studio gehen und dort bestellen.',
    check: 'Erneut prüfen',
    studio: 'Zurück ins Studio',
  },
  pending: {
    title: 'Ihre Zahlung wird bestätigt',
    body: 'Ihre Zahlungsart braucht etwas länger für die Bestätigung. Sobald die Zahlung bestätigt ist, beginnen wir mit Ihrem Kunstwerk. Diese Seite prüft das von selbst.',
    mailTitle: 'Zahlung eingegangen',
    mailBody: 'Ihre Zahlung ist bestätigt. Wir senden Ihnen jetzt die Bestellbestätigung per E-Mail und beginnen direkt danach mit Ihrem Kunstwerk. Diese Seite prüft das von selbst.',
  },
  making: {
    title: 'Ihr Kunstwerk wird erstellt',
    lead: 'Ihre Datei wird mit 4096 px aus genau den Vorschauen erstellt, die Sie freigegeben haben. Das dauert etwa 30 Sekunden pro Auge.',
    keepOpen: 'Bitte lassen Sie diese Seite geöffnet, bis Ihr Download bereit ist.',
    closeEmail: 'Wenn Sie sie schließen, öffnen Sie den Link aus Ihrer E-Mail, um fortzufahren.',
    closeNoEmail: 'Wenn Sie sie schließen, öffnen Sie diese Seite unter derselben Adresse erneut, um fortzufahren.',
    serverOn: 'Wir erstellen Ihr Kunstwerk bei uns, Sie können diese Seite also schließen.',
    serverEmail: 'Wir schreiben Ihnen eine E-Mail, sobald es fertig ist.',
    serverNoEmail: 'Öffnen Sie diese Seite später unter derselben Adresse erneut, um es herunterzuladen.',
    eye: (i: number) => `Auge ${i}`,
    done: 'Fertig',
    working: 'In Arbeit…',
    waiting: 'Wartet',
    composing: 'Ihr Kunstwerk wird zusammengesetzt…',
    part: (k: number, of: number) => `Ihr Kunstwerk wird zusammengesetzt (${k} von ${of})…`,
    progress: (done: number, n: number) => `${done} von ${n} ${n === 1 ? 'Auge' : 'Augen'} fertig`,
    elapsed: (s: number) => `${s} s`,
  },
  wait: {
    busy: (s: number) => `Das Studio ist gerade ausgelastet. Neuer Versuch in ${s} s…`,
    network: (s: number) => `Die Verbindung wurde unterbrochen. Neuer Versuch in ${s} s…`,
    rendering: (s: number) => `Dieses Auge wird bereits erstellt. Erneute Prüfung in ${s} s…`,
    confirming: (s: number) => `Erneute Prüfung in ${s} s…`,
  },
  review: {
    title: 'Wir prüfen Ihr Kunstwerk',
    body: 'Wir prüfen Ihr Kunstwerk vor der Auslieferung von Hand und schreiben Ihnen eine E-Mail. Sie müssen nichts weiter tun.',
  },
  ready: {
    title: 'Ihr Kunstwerk ist fertig',
    download: 'Datei in voller Größe herunterladen',
    open: 'Bild öffnen',
    alt: 'Ihr SnapEyes-Kunstwerk',
    details: (w: number, h: number, mb: string) => `JPEG, ${w} × ${h} px, ${mb} MB`,
    link: 'Der Download-Link gilt 7 Tage. Sie können diese Seite jederzeit erneut öffnen und erhalten dann einen neuen Link: Wir bewahren Ihre Datei 12 Monate auf.',
    email: 'Den Link zu dieser Seite finden Sie auch in Ihrer E-Mail.',
    bookmark: 'Bewahren Sie die Adresse dieser Seite auf: Sie ist Ihr Zugang zu Ihrer Datei.',
  },
  // the order's print (api/_lib/prints.py order_view): preparing, sent (in production), shipped (with its tracking link), canceled
  print: {
    title: 'Ihr Druck',
    preparing: 'Wir geben ihn in die Produktion, sobald Ihre Datei fertig ist.',
    // the same once the file is delivered already (a print bought after the artwork): it goes to production at once
    preparingNow: 'Wir geben ihn jetzt in die Produktion.',
    sent: 'In Produktion. Sobald er versandt ist, senden wir Ihnen den Link zur Sendungsverfolgung.',
    shipped: 'Er ist auf dem Weg zu Ihnen.',
    canceled: 'Dieser Druck wurde storniert. Schreiben Sie uns, wenn Sie Fragen haben.',
    track: 'Sendung verfolgen',
  },
  // a print of the artwork, offered under a delivered artwork that has none (./PrintOffer.tsx; api/_lib/prints.py addon_offer, addon_buy and
  // addon_status): the card, the picker's words (src/try/PrintPick.tsx) and the way back from Stripe's payment page
  offer: {
    title: 'Ihr Kunstwerk als Druck',
    lead: 'Wir drucken dieses Kunstwerk auch für Sie: hinter Acrylglas, auf glänzendem Metall, auf Leinwand, als Poster oder als Acrylblock. Auch als Schlüsselanhänger. Jeder Druck wird nach Ihrer Bestellung angefertigt und zu Ihnen versandt. Das ist eine eigene Bestellung; Ihre Datei bleibt, wie sie ist.',
    product: 'Druck',
    choose: 'Druck wählen',
    option: (name: string, price: string) => `${name}, ${price}`,
    country: 'Lieferland',
    pick: 'Land wählen',
    shipping: 'Versand',
    arrives: 'Die Sendung ist verfolgbar.',
    mockAlt: (name: string) => `${name}: Vorschau Ihres Kunstwerks`,
    total: 'Gesamtbetrag',
    opening: 'Die Zahlungsseite wird geöffnet…',
    consentMissing: 'Bitte setzen Sie das Häkchen zu Ihrem Druck.',
    countryMissing: 'Bitte wählen Sie das Lieferland Ihres Drucks.',
    footnote: 'Das ist der Endpreis: Wir sind nicht umsatzsteuerlich registriert, daher wird keine Umsatzsteuer berechnet. Die Lieferadresse geben Sie auf der Zahlungsseite ein.',
    changed: 'Der Preis des Drucks hat sich gerade geändert. Bitte sehen Sie ihn sich noch einmal an und drücken Sie dann den Knopf.',
    unavailable: 'Drucke können gerade nicht bestellt werden. Bitte versuchen Sie es später noch einmal.',
    cancelled: 'Sie sind ohne Zahlung zurückgekommen, es wurde nichts berechnet. Einen Druck können Sie hier jederzeit bestellen.',
    checking: 'Wir bestätigen Ihre Zahlung für den Druck…',
    slow: 'Die Bestätigung Ihrer Zahlung dauert etwas länger. Sie müssen nichts tun: Ihr Druck erscheint hier, sobald sie bestätigt ist, und wir senden Ihnen die Bestätigung per E-Mail.',
    processing: 'Ihre Zahlungsart braucht etwas länger für die Bestätigung. Wir bestellen Ihren Druck, sobald sie bestätigt ist.',
    expired: 'Diese Zahlungsseite war abgelaufen, es wurde nichts berechnet. Sie können den Druck unten erneut bestellen.',
    extra: 'Diese Bestellung hatte bereits einen Druck, diese zweite Zahlung war also nicht nötig. Wir erstatten sie. Schreiben Sie uns, wenn Sie stattdessen den anderen Druck wollten.',
    done: 'Vielen Dank, Ihr Druck ist bestellt.',
    doneEmail: 'Die Bestätigung ist per E-Mail auf dem Weg zu Ihnen.',
    // a gift voucher on the print (the owner's decision of 2026-11-25 (value vouchers)): the balance of the one the artwork was paid with, or a code typed in
    voucher: {
      balance: (v: string) => `Guthaben des Geschenkgutscheins: ${v}`,
      row: 'Geschenkgutschein',
      pay: 'Zu zahlen',
      open: 'Ich habe einen Geschenkgutschein',
      apply: 'Einlösen',
      bad: 'Dieser Code kann hier nicht eingelöst werden.',
      artwork: 'Dieser Gutschein gilt nur für ein Kunstwerk.',
    },
  },
  deleted: {
    title: 'Dateien gelöscht',
    body: `Die Dateien dieser Bestellung wurden gelöscht. Schreiben Sie an ${CONTACT_EMAIL}.`,
  },
  errors: {
    title: 'Etwas ist schiefgelaufen',
    bad_link: `Dieser Bestelllink ist ungültig. Bitte öffnen Sie den Link aus Ihrer E-Mail erneut oder schreiben Sie an ${CONTACT_EMAIL}.`,
    missing: `Diese Seite braucht den vollständigen Link aus Ihrer E-Mail oder von der Zahlungsseite. Falls Sie ihn nicht finden, schreiben Sie an ${CONTACT_EMAIL}.`,
    network: 'Wir konnten SnapEyes nicht erreichen. Bitte prüfen Sie Ihre Internetverbindung und versuchen Sie es erneut.',
    busy: 'Das Studio ist gerade sehr ausgelastet. Bitte versuchen Sie es in ein paar Minuten erneut.',
    failed: `Bei uns ist etwas schiefgelaufen. Bitte versuchen Sie es erneut. Wenn es wieder passiert, schreiben Sie mit Ihrer Bestellnummer an ${CONTACT_EMAIL}.`,
    retry: 'Erneut versuchen',
  },
  withdraw: {
    heading: 'Vertrag widerrufen',
    lead: 'Sie haben bei der Bestellung zugestimmt, dass wir sofort mit der Erstellung Ihrer Datei beginnen. Solange wir noch nicht begonnen haben, können Sie diesen Vertrag hier widerrufen. Sobald die Erstellung begonnen hat, ist Ihr Widerrufsrecht erloschen.',
    acl: 'Das ist das Widerrufsrecht nach dem EU-Verbraucherrecht, für einen Widerruf ohne Angabe von Gründen. Ihre Rechte nach dem Australian Consumer Law bleiben davon unberührt: Ist Ihre Datei mangelhaft oder entspricht sie nicht der Beschreibung, schreiben Sie uns mit Ihrer Bestellnummer.',
    us: 'Das ist das Widerrufsrecht nach dem EU-Verbraucherrecht, für einen Widerruf ohne Angabe von Gründen. Ihre Rechte bei einer mangelhaften Datei bleiben davon unberührt: Ist Ihre Datei mangelhaft oder entspricht sie nicht der Beschreibung, schreiben Sie uns mit Ihrer Bestellnummer.',
    info: 'Widerrufsbelehrung',
    formLead: (confirm: string) => `Bitte prüfen Sie Ihre Angaben. Mit „${confirm}“ senden Sie uns diese Erklärung:`,
    statement: (o: string) => `Hiermit widerrufe ich den von mir abgeschlossenen Vertrag über die Bereitstellung der folgenden digitalen Inhalte: SnapEyes-Kunstwerk, Bestellung ${o}.`,
    statementNoOrder: 'Hiermit widerrufe ich den von mir abgeschlossenen Vertrag über die Bereitstellung der folgenden digitalen Inhalte: SnapEyes-Kunstwerk, Bestellung wie unten angegeben.',
    name: 'Ihr Name',
    email: 'E-Mail-Adresse für die Bestätigung',
    emailHint: 'An diese Adresse senden wir die Eingangsbestätigung mit Datum und Uhrzeit.',
    emailHintNoLink: 'Bitte verwenden Sie die E-Mail-Adresse, mit der Sie bezahlt haben: Daran erkennen wir, dass die Bestellung Ihre ist. An diese Adresse senden wir die Eingangsbestätigung mit Datum und Uhrzeit.',
    order: 'Bestellnummer',
    orderHint: 'Sie finden sie in Ihrer Bestellbestätigung per E-Mail und auf der Bestellseite.',
    sending: 'Ihr Widerruf wird gesendet…',
    cancel: 'Abbrechen',
    back: 'Zurück zu Ihrer Bestellung',
    invalid: {
      name: 'Bitte geben Sie Ihren Namen ein.',
      email: 'Bitte geben Sie eine gültige E-Mail-Adresse ein.',
      order: 'Bitte geben Sie Ihre Bestellnummer so ein, wie sie in Ihrer E-Mail steht.',
    },
    errors: {
      network: 'Wir konnten SnapEyes nicht erreichen und wissen daher nicht, ob Ihr Widerruf angekommen ist. Bitte prüfen Sie Ihre Verbindung und versuchen Sie es erneut: Ein erneutes Senden schadet nicht.',
      busy: `Unser System ist gerade ausgelastet, daher konnte Ihr Widerruf nicht erfasst werden. Bitte versuchen Sie es gleich noch einmal oder senden Sie Ihren Widerruf an ${CONTACT_EMAIL}: Eine E-Mail ist genauso gültig.`,
      unmatched: (when: string | null) => `Wir konnten Ihre Erklärung keiner Bestellung mit diesen Angaben zuordnen. Wir haben sie${when ? ` (eingegangen am ${when})` : ''} aufbewahrt und prüfen sie von Hand. Bitte prüfen Sie die Bestellnummer und verwenden Sie, wenn Sie ohne den Link zu Ihrer Bestellung gekommen sind, die E-Mail-Adresse, mit der Sie bezahlt haben. Sie können auch an ${CONTACT_EMAIL} schreiben.`,
      no_order: `Wir konnten keine Bestellung mit dieser Nummer finden; es wurde nichts erfasst. Bitte prüfen Sie die Nummer oder schreiben Sie an ${CONTACT_EMAIL}.`,
      not_paid: 'Diese Bestellung wurde nie bezahlt, daher gibt es keinen Vertrag, den Sie widerrufen könnten. Es wurde nichts berechnet.',
      invalid: 'Bitte prüfen Sie Ihren Namen und Ihre E-Mail-Adresse und versuchen Sie es erneut.',
      paused: `Online-Widerrufe sind gerade nicht möglich. Bitte senden Sie Ihren Widerruf an ${CONTACT_EMAIL}: Eine E-Mail ist genauso gültig.`,
      too_many: `Für diese Bestellung sind heute bereits mehrere Widerrufserklärungen eingegangen. Falls etwas fehlt, schreiben Sie bitte an ${CONTACT_EMAIL}.`,
      failed: `Ihr Widerruf konnte nicht gesendet werden. Bitte versuchen Sie es erneut oder senden Sie Ihren Widerruf an ${CONTACT_EMAIL}: Eine E-Mail ist genauso gültig.`,
    },
    done: {
      effectiveTitle: 'Ihr Widerruf ist eingegangen',
      lapsedTitle: 'Ihre Erklärung ist eingegangen',
      checking: 'Wir prüfen Ihre Bestellung jetzt von Hand und teilen Ihnen das Ergebnis per E-Mail mit.',
      received: (when: string) => `Ihr Widerruf ist am ${when} bei uns eingegangen.`,
      effective: 'Ihr Vertrag ist widerrufen. Wir erstellen Ihre Datei nicht.',
      refund: (amount: string) => `Wir erstatten Ihnen die gezahlten ${amount} über das Zahlungsmittel, mit dem Sie bezahlt haben, spätestens binnen 14 Tagen.`,
      refundNoAmount: 'Wir erstatten Ihnen den gezahlten Betrag über das Zahlungsmittel, mit dem Sie bezahlt haben, spätestens binnen 14 Tagen.',
      refundBy: (amount: string, date: string) => `Wir erstatten Ihnen die gezahlten ${amount} über das Zahlungsmittel, mit dem Sie bezahlt haben, spätestens bis zum ${date}. Dafür fallen für Sie keine Gebühren an.`,
      settling: 'Ihre Zahlung war bei Ihrem Widerruf noch in Bearbeitung. Falls sie eingeht, erstatten wir sie Ihnen vollständig über das Zahlungsmittel, mit dem Sie bezahlt haben, spätestens binnen 14 Tagen.',
      refundStarted: (amount: string) => `Die Erstattung von ${amount} über das Zahlungsmittel, mit dem Sie bezahlt haben, ist veranlasst. Je nach Bank kann es einige Tage dauern, bis sie ankommt.`,
      lapsed: 'Die Erstellung Ihrer Datei hatte bereits begonnen. Sie haben bei der Bestellung zugestimmt, dass wir sofort beginnen, und bestätigt, dass Sie Ihr Widerrufsrecht mit Beginn der Erstellung verlieren. Ihr Widerrufsrecht war daher bereits erloschen. Ihre Bestellung bleibt bestehen: Ihre Datei finden Sie auf Ihrer Bestellseite.',
      lapsedTerms: 'Die Erstellung Ihrer Datei hatte bereits begonnen. Nach unseren AGB haben Sie mit Ihrer Zahlung zugestimmt, dass wir sofort beginnen und der Vertrag nach Beginn nicht mehr widerrufen werden kann. Ihr Widerrufsrecht war daher bereits erloschen. Ihre Bestellung bleibt bestehen: Ihre Datei finden Sie auf Ihrer Bestellseite.',
      lapsedPeriod: 'Die 14-tägige Widerrufsfrist für diese Bestellung war bereits abgelaufen. Ihr Widerrufsrecht war daher bei Eingang Ihrer Erklärung bereits erloschen.',
      lapsedHelp: 'Wir sehen uns Ihre Erklärung trotzdem persönlich an und antworten Ihnen per E-Mail. Ihre gesetzlichen Rechte bei einer mangelhaften Datei bleiben unberührt.',
      mailSent: (email: string) => `Eine Eingangsbestätigung ist an ${email} unterwegs.`,
      mailRedirected: 'Eine Eingangsbestätigung ist an die E-Mail-Adresse unterwegs, mit der Sie bezahlt haben.',
      mailLater: (email: string) => `Wir konnten die Eingangsbestätigung an ${email} gerade nicht senden. Wir senden sie, sobald es geht. Ihr Widerruf gilt ab dem oben genannten Zeitpunkt.`,
      mailFailed: (email: string) => `Wir konnten die Eingangsbestätigung nicht an ${email} senden. Ihr Widerruf ist ab dem oben genannten Zeitpunkt erfasst. Bitte prüfen Sie diese Adresse oder schreiben Sie an ${CONTACT_EMAIL}, wenn Sie eine Kopie möchten.`,
    },
    withdrawn: {
      title: 'Diese Bestellung wurde widerrufen',
      body: (when: string) => `Ihr Widerruf ist am ${when} bei uns eingegangen. Für diese Bestellung wird nichts erstellt.`,
      bodyNoTime: 'Ihr Widerruf ist bei uns eingegangen. Für diese Bestellung wird nichts erstellt.',
    },
    unpaid: 'Diese Bestellung ist nicht bezahlt, daher gibt es keinen Vertrag, den Sie widerrufen könnten. Es wurde nichts berechnet.',
  },
  contact: {
    lead: 'Fragen zu Ihrer Bestellung?',
    write: (email: string) => `Schreiben Sie an ${email}`,
    subject: (o: string) => `SnapEyes-Bestellung ${o}`,
  },
};

export const ORDER_COPY: Record<Lang, OrderCopy> = { en, de, lt, hu, hr, fi, et, lv, fr };

/** The number and date formats each copy file of a language brings with it (English and German use Intl below). */
const OWN: Partial<Record<Lang, { mb: (bytes: number) => string; date: (s: number) => string; when: (s: number) => string }>> = {
  lt: { mb: mbOfLt, date: dateOfLt, when: whenOfLt },
  hu: { mb: mbOfHu, date: dateOfHu, when: whenOfHu },
  hr: { mb: mbOfHr, date: dateOfHr, when: whenOfHr },
  fi: { mb: mbOfFi, date: dateOfFi, when: whenOfFi },
  et: { mb: mbOfEt, date: dateOfEt, when: whenOfEt },
  lv: { mb: mbOfLv, date: dateOfLv, when: whenOfLv },
  fr: { mb: mbOfFr, date: dateOfFr, when: whenOfFr },
};

/** Megabytes with one decimal, as the language writes it. */
export const mbOf = (bytes: number, lang: Lang) => (OWN[lang] ? OWN[lang].mb(bytes)
  : new Intl.NumberFormat(lang === 'de' ? 'de-DE' : 'en-IE', { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(bytes / 1_000_000));

/** A day in the language's own words (the date a refund is due by). */
export const dateOf = (unixSeconds: number, lang: Lang) => (OWN[lang] ? OWN[lang].date(unixSeconds)
  : new Intl.DateTimeFormat(lang === 'de' ? 'de-DE' : 'en-GB', { year: 'numeric', month: 'long', day: 'numeric' }).format(new Date(unixSeconds * 1000)));

/** A moment in the language's own words, with its time zone (the withdrawal receipt names the date and time). */
export const whenOf = (unixSeconds: number, lang: Lang) => (OWN[lang] ? OWN[lang].when(unixSeconds)
  : new Intl.DateTimeFormat(lang === 'de' ? 'de-DE' : 'en-GB', {
    year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit', timeZoneName: 'short',
  }).format(new Date(unixSeconds * 1000)));
