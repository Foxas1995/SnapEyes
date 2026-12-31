// The words of the e-mail before the result (src/try/MailGate.tsx), Lithuanian (the owner's decision of 2026-12-02) and French (2026-12-31): every other
// language has neither the field nor these words (src/try/lead.ts asksHere). The letters' own words are in api/_lib/lead.py WORDS. The owner's rule: under
// the field one very short nice line, no checkbox and no other sentence.
const lt = {
  title: 'Kur atsiųsti Jūsų paveikslą?',
  line: 'Atsiųsime ir į el. paštą.',
  label: 'El. pašto adresas',
  placeholder: 'vardas@pastas.lt',
  save: 'Išsaugoti',
  show: 'Rodyti mano paveikslą',
  busy: 'Palaukite...',
  thanks: 'Ačiū! Atsiųsime, kai paveikslas bus paruoštas.',
  bad: 'Patikrinkite el. pašto adresą.',
  later: 'Neišeina dabar? Atsiųsime nuorodą, pabandysite dienos šviesoje.',
  laterSend: 'Atsiųsti nuorodą',
  laterDone: 'Išsiuntėme. Patikrinkite savo el. paštą.',
  laterFailed: 'Nepavyko išsiųsti. Pabandykite dar kartą.',
  opening: 'Atveriame Jūsų paveikslą...',
  gone: 'Ši nuoroda nebegalioja. Nufotografuokite akį dar kartą.',
};
export type MailCopy = typeof lt;

const fr: MailCopy = {
  title: 'Où envoyer votre œuvre\u00a0?',
  line: 'Nous vous l’enverrons aussi par e-mail.',
  label: 'Adresse e-mail',
  placeholder: 'prenom@exemple.fr',
  save: 'Enregistrer',
  show: 'Voir mon œuvre',
  busy: 'Un instant...',
  thanks: 'Merci\u00a0! Nous vous enverrons votre œuvre dès qu’elle sera prête.',
  bad: 'Vérifiez l’adresse e-mail.',
  later: 'Pas possible maintenant\u00a0? Recevez le lien et réessayez à la lumière du jour.',
  laterSend: 'Recevoir le lien',
  laterDone: 'C’est envoyé. Regardez vos e-mails.',
  laterFailed: 'L’envoi a échoué. Réessayez.',
  opening: 'Nous ouvrons votre œuvre...',
  gone: 'Ce lien n’est plus valable. Reprenez votre œil en photo.',
};

/** The words by the page's language; src/try/lead.ts MAIL_LANGS are its keys. */
export const MAIL = { lt, fr };
export const mailWords = (lang: string): MailCopy => (lang === 'fr' ? fr : lt);
