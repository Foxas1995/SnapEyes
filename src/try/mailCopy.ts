// The words of the e-mail before the result (src/try/MailGate.tsx), Lithuanian (the owner's decision of 2026-12-02), French (2026-12-31), Estonian, Latvian and Hungarian (2027-01-02): every other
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
  later: 'Neišeina dabar? Atsiųsime nuorodą, pabandysite vėliau.',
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
  later: 'Pas possible maintenant\u00a0? Recevez le lien et réessayez plus tard.',
  laterSend: 'Recevoir le lien',
  laterDone: 'C’est envoyé. Regardez vos e-mails.',
  laterFailed: 'L’envoi a échoué. Réessayez.',
  opening: 'Nous ouvrons votre œuvre...',
  gone: 'Ce lien n’est plus valable. Reprenez votre œil en photo.',
};

const et: MailCopy = {
  title: 'Kuhu saadame sinu teose?',
  line: 'Saadame selle ka e-postiga.',
  label: 'E-posti aadress',
  placeholder: 'nimi@naide.ee',
  save: 'Salvesta',
  show: 'Näita minu teost',
  busy: 'Üks hetk...',
  thanks: 'Aitäh! Saadame, kui teos on valmis.',
  bad: 'Kontrolli e-posti aadressi.',
  later: 'Praegu ei õnnestu? Saadame lingi, proovid hiljem.',
  laterSend: 'Saada link',
  laterDone: 'Saadetud. Vaata oma e-posti.',
  laterFailed: 'Saatmine ei õnnestunud. Proovi uuesti.',
  opening: 'Avame sinu teose...',
  gone: 'See link enam ei kehti. Pildista silma uuesti.',
};

const lv: MailCopy = {
  title: 'Kur nosūtīt jūsu mākslas darbu?',
  line: 'Nosūtīsim arī uz e-pastu.',
  label: 'E-pasta adrese',
  placeholder: 'vards@piemers.lv',
  save: 'Saglabāt',
  show: 'Parādīt manu mākslas darbu',
  busy: 'Uzgaidiet...',
  thanks: 'Paldies! Nosūtīsim, kad mākslas darbs būs gatavs.',
  bad: 'Pārbaudiet e-pasta adresi.',
  later: 'Šobrīd nesanāk? Nosūtīsim saiti, pamēģināsiet vēlāk.',
  laterSend: 'Nosūtīt saiti',
  laterDone: 'Nosūtīts. Pārbaudiet savu e-pastu.',
  laterFailed: 'Neizdevās nosūtīt. Mēģiniet vēlreiz.',
  opening: 'Atveram jūsu mākslas darbu...',
  gone: 'Šī saite vairs nav derīga. Nofotografējiet aci vēlreiz.',
};

const hu: MailCopy = {
  title: 'Hová küldjük az alkotásodat?',
  line: 'E-mailben is elküldjük.',
  label: 'E-mail-cím',
  placeholder: 'nev@pelda.hu',
  save: 'Mentés',
  show: 'Mutasd az alkotásomat',
  busy: 'Egy pillanat...',
  thanks: 'Köszönjük! Elküldjük, amint elkészült az alkotás.',
  bad: 'Ellenőrizd az e-mail-címet.',
  later: 'Most nem sikerül? Elküldjük a linket, később is megpróbálhatod.',
  laterSend: 'Kérem a linket',
  laterDone: 'Elküldtük. Nézd meg az e-mailjeidet.',
  laterFailed: 'Nem sikerült elküldeni. Próbáld újra.',
  opening: 'Megnyitjuk az alkotásodat...',
  gone: 'Ez a link már nem érvényes. Fotózd le újra a szemed.',
};

/** The words by the page's language; src/try/lead.ts MAIL_LANGS are its keys. */
export const MAIL = { lt, fr, et, lv, hu };
export const mailWords = (lang: string): MailCopy => (Object.prototype.hasOwnProperty.call(MAIL, lang) ? MAIL[lang as keyof typeof MAIL] : lt);
