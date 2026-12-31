// The words of the gift voucher page (/gift, ./GiftApp.tsx; api/_lib/voucher.py) in the five languages of the site. Plain words, short sentences: the
// page is read on a phone by someone buying a present. The Hungarian page speaks to the visitor with "te", as /try does.
import type { Lang } from '../shared/lang';
import type { GiftAmount } from '../shared/gift';

/** The old kinds of voucher, sold until the owner's decision of 2026-11-25 (value vouchers): their words stay for the page that shows the code of one
 *  bought before (a payment page opened before that day can still be paid). Every voucher sold since is an amount (kind "value"). */
export type GiftKind = 'one' | 'two';

export interface GiftCopy {
  meta: { title: string; description: string };
  switchLabel: string;
  tag: string;
  title: string;
  lead: string;
  choose: string;
  /** one short line under the chosen amount: what it covers, as an example (the owner's decision of 2026-11-25: never a promise per country) */
  amounts: Record<GiftAmount, string>;
  /** the "For" row of a value voucher's code */
  valueFor: string;
  kinds: Record<GiftKind, { name: string; note: string; alt: string }>;
  stepsTitle: string;
  /** the captions under the three pictures of how it works (2026-11-25): short, no full stop */
  steps: [string, string, string];
  rules: string;
  buy: (price: string) => string;
  /** the quiet link under the buy button, to /try (the owner, 2026-12-02: the visitor of an advertisement is asked for 30 EUR at once) */
  tryFirst: string;
  next: string;
  accept: [string, string, string];
  euroOnly: string;
  closed: string;
  cancelled: string;
  waiting: string;
  slow: string;
  expired: string;
  unknown: string;
  errors: { network: string; busy: string; failed: string };
  ready: {
    title: string;
    rows: { code: string; value: string; for: string; until: string };
    mailed: string;
    copy: string;
    copied: string;
    print: string;
    again: string;
  };
  card: { heading: string; line: string; how: string; until: (day: string) => string };
  contact: string;
}

const en: GiftCopy = {
  meta: {
    title: 'Gift voucher | SnapEyes',
    description: 'Give someone an artwork of their own iris. Buy a SnapEyes gift voucher now; they photograph their eye with their phone later.',
  },
  switchLabel: 'Language',
  tag: 'Gift voucher',
  title: 'Give an artwork of their own eye',
  lead: 'You buy the voucher now. The person you give it to photographs their eye with their phone later, chooses a style and gets their artwork.',
  choose: 'Choose the amount',
  amounts: {
    3000: 'For example, an artwork of one eye in any style: a 4096 px file.',
    6000: 'For example, an artwork for two, or an artwork and a keyring.',
    10000: 'For example, an artwork and a 30 cm acrylic or metal print.',
    12000: 'For example, an artwork and a 40 cm acrylic print.',
    17000: 'For example, an artwork and a 60 cm acrylic print.',
  },
  valueFor: 'Artworks and prints',
  kinds: {
    one: { name: 'One eye', note: 'An artwork of one eye, any style', alt: 'An artwork of one eye' },
    two: { name: 'Two eyes', note: 'An artwork of two eyes, for a couple or two people', alt: 'An artwork of two eyes' },
  },
  stepsTitle: 'How it works',
  steps: [
    'You get a code by email',
    'They photograph their eye',
    'And get their own artwork',
  ],
  rules: 'Valid for 12 months.',
  buy: (price) => `Buy the voucher · ${price}`,
  tryFirst: 'Try it with your own eye first',
  next: "Next is Stripe's secure payment page. There you enter your email; we send the code to it.",
  accept: ['By buying you accept our ', 'terms of sale', '.'],
  euroOnly: 'Gift vouchers are sold and used in euros.',
  closed: 'Gift vouchers will be on sale soon.',
  cancelled: 'Payment cancelled. Nothing was charged.',
  waiting: 'Confirming your payment',
  slow: 'Your payment is still being confirmed. The code will come by email, or reload this page in a minute.',
  expired: 'This payment page has expired. Nothing was charged.',
  unknown: 'We could not find this voucher payment. If you were charged, please write to info@snapeyes.com.',
  errors: {
    network: 'We could not reach SnapEyes. Please check your internet connection and try again.',
    busy: 'The payment service did not answer. Please try again in a moment.',
    failed: 'We could not open the payment page. Please try again, or write to info@snapeyes.com.',
  },
  ready: {
    title: 'Your gift voucher',
    rows: { code: 'Code', value: 'Value', for: 'For', until: 'Valid until' },
    mailed: 'We also sent the code to your email.',
    copy: 'Copy the code',
    copied: 'Copied',
    print: 'Print the card',
    again: 'Buy another voucher',
  },
  card: {
    heading: 'Gift voucher',
    line: 'An artwork of your own eye',
    how: 'Open snapeyes.com on your phone, photograph your eye, choose a style and enter this code at checkout.',
    until: (day) => `Valid until ${day}`,
  },
  contact: 'Questions? Write to',
};

const de: GiftCopy = {
  meta: {
    title: 'Geschenkgutschein | SnapEyes',
    description: 'Schenken Sie ein Kunstwerk aus der eigenen Iris. Kaufen Sie jetzt einen SnapEyes-Geschenkgutschein; das Auge wird später mit dem Smartphone fotografiert.',
  },
  switchLabel: 'Sprache',
  tag: 'Geschenkgutschein',
  title: 'Schenken Sie ein Kunstwerk aus dem eigenen Auge',
  lead: 'Sie kaufen den Gutschein jetzt. Die beschenkte Person fotografiert später ihr Auge mit dem Smartphone, wählt einen Stil und erhält ihr Kunstwerk.',
  choose: 'Wählen Sie den Betrag',
  amounts: {
    3000: 'Zum Beispiel ein Kunstwerk mit einem Auge in jedem Stil: eine Datei mit 4096 px.',
    6000: 'Zum Beispiel für ein Kunstwerk zu zweit oder ein Kunstwerk und einen Schlüsselanhänger.',
    10000: 'Zum Beispiel für ein Kunstwerk und ein Acryl- oder Metallbild, 30 cm.',
    12000: 'Zum Beispiel für ein Kunstwerk und ein Acrylglasbild, 40 cm.',
    17000: 'Zum Beispiel für ein Kunstwerk und ein Acrylglasbild, 60 cm.',
  },
  valueFor: 'Kunstwerke und Drucke',
  kinds: {
    one: { name: 'Ein Auge', note: 'Ein Kunstwerk mit einem Auge, jeder Stil', alt: 'Ein Kunstwerk mit einem Auge' },
    two: { name: 'Zwei Augen', note: 'Ein Kunstwerk mit zwei Augen, für ein Paar oder zwei Personen', alt: 'Ein Kunstwerk mit zwei Augen' },
  },
  stepsTitle: 'So funktioniert es',
  steps: [
    'Sie erhalten einen Code per E-Mail',
    'Die beschenkte Person fotografiert ihr Auge',
    'Und bekommt ihr eigenes Kunstwerk',
  ],
  rules: '12 Monate gültig.',
  buy: (price) => `Gutschein kaufen · ${price}`,
  tryFirst: 'Zuerst mit dem eigenen Auge ausprobieren',
  next: 'Als Nächstes öffnet sich die sichere Zahlungsseite von Stripe. Dort geben Sie Ihre E-Mail-Adresse ein; dorthin senden wir den Code.',
  accept: ['Mit dem Kauf akzeptieren Sie unsere ', 'AGB', '.'],
  euroOnly: 'Geschenkgutscheine werden in Euro verkauft und eingelöst.',
  closed: 'Geschenkgutscheine gibt es bald.',
  cancelled: 'Zahlung abgebrochen. Es wurde nichts berechnet.',
  waiting: 'Ihre Zahlung wird bestätigt',
  slow: 'Ihre Zahlung wird noch bestätigt. Der Code kommt per E-Mail, oder laden Sie diese Seite in einer Minute neu.',
  expired: 'Diese Zahlungsseite ist abgelaufen. Es wurde nichts berechnet.',
  unknown: 'Wir konnten diese Gutscheinzahlung nicht finden. Wurde Ihnen etwas berechnet, schreiben Sie bitte an info@snapeyes.com.',
  errors: {
    network: 'Wir konnten SnapEyes nicht erreichen. Bitte prüfen Sie Ihre Internetverbindung und versuchen Sie es noch einmal.',
    busy: 'Der Zahlungsdienst hat nicht geantwortet. Bitte versuchen Sie es gleich noch einmal.',
    failed: 'Wir konnten die Zahlungsseite nicht öffnen. Bitte versuchen Sie es noch einmal oder schreiben Sie an info@snapeyes.com.',
  },
  ready: {
    title: 'Ihr Geschenkgutschein',
    rows: { code: 'Code', value: 'Wert', for: 'Für', until: 'Gültig bis' },
    mailed: 'Den Code haben wir Ihnen auch per E-Mail gesendet.',
    copy: 'Code kopieren',
    copied: 'Kopiert',
    print: 'Karte drucken',
    again: 'Noch einen Gutschein kaufen',
  },
  card: {
    heading: 'Geschenkgutschein',
    line: 'Ein Kunstwerk aus Ihrem eigenen Auge',
    how: 'Öffnen Sie snapeyes.com auf dem Smartphone, fotografieren Sie Ihr Auge, wählen Sie einen Stil und geben Sie diesen Code an der Kasse ein.',
    until: (day) => `Gültig bis ${day}`,
  },
  contact: 'Fragen? Schreiben Sie an',
};

const lt: GiftCopy = {
  meta: {
    title: 'Dovanų kuponas | SnapEyes',
    description: 'Padovanokite kūrinį iš žmogaus akies rainelės. Nupirkite SnapEyes dovanų kuponą dabar, o apdovanotas žmogus akį vėliau nusifotografuos telefonu pats.',
  },
  switchLabel: 'Kalba',
  tag: 'Dovanų kuponas',
  title: 'Padovanokite kūrinį iš artimo žmogaus akies',
  lead: 'Kuponą perkate dabar. Apdovanotas žmogus vėliau pats nusifotografuoja akį telefonu, pasirenka stilių ir gauna savo kūrinį.',
  choose: 'Pasirinkite sumą',
  amounts: {
    3000: 'Pavyzdžiui, vienos akies kūrinys bet kuriuo stiliumi: 4096 px failas.',
    6000: 'Pavyzdžiui, užtenka kūriniui porai arba kūriniui ir raktų pakabukui.',
    10000: 'Pavyzdžiui, užtenka kūriniui ir 30 cm akrilo ar metalo spaudiniui.',
    12000: 'Pavyzdžiui, užtenka kūriniui ir 40 cm akrilo spaudiniui.',
    17000: 'Pavyzdžiui, užtenka kūriniui ir 60 cm akrilo spaudiniui.',
  },
  valueFor: 'Kūriniams ir spaudiniams',
  kinds: {
    one: { name: 'Viena akis', note: 'Vienos akies kūrinys, bet kuris stilius', alt: 'Vienos akies kūrinys' },
    two: { name: 'Dvi akys', note: 'Dviejų akių kūrinys, porai arba dviem žmonėms', alt: 'Dviejų akių kūrinys' },
  },
  stepsTitle: 'Kaip tai veikia',
  steps: [
    'Gaunate kodą el. paštu',
    'Apdovanotasis nufotografuoja akį',
    'Ir gauna savo kūrinį',
  ],
  rules: 'Galioja 12 mėnesių.',
  buy: (price) => `Pirkti kuponą · ${price}`,
  tryFirst: 'Pirma išbandyti savo akimi',
  next: 'Toliau atsidarys saugus Stripe mokėjimo puslapis. Ten įvesite el. paštą; juo atsiųsime kodą.',
  accept: ['Pirkdami sutinkate su mūsų ', 'pardavimo sąlygomis', '.'],
  euroOnly: 'Dovanų kuponai parduodami ir naudojami eurais.',
  closed: 'Dovanų kuponus pardavinėsime netrukus.',
  cancelled: 'Mokėjimas atšauktas. Nieko nenuskaičiavome.',
  waiting: 'Tvirtiname Jūsų mokėjimą',
  slow: 'Jūsų mokėjimas dar tvirtinamas. Kodą atsiųsime el. paštu, arba po minutės perkraukite šį puslapį.',
  expired: 'Šio mokėjimo puslapio galiojimas baigėsi. Nieko nenuskaičiavome.',
  unknown: 'Šio kupono mokėjimo neradome. Jei pinigai buvo nuskaičiuoti, parašykite info@snapeyes.com.',
  errors: {
    network: 'Nepavyko susisiekti su SnapEyes. Patikrinkite interneto ryšį ir bandykite dar kartą.',
    busy: 'Mokėjimų paslauga neatsakė. Po akimirkos bandykite dar kartą.',
    failed: 'Nepavyko atidaryti mokėjimo puslapio. Bandykite dar kartą arba parašykite info@snapeyes.com.',
  },
  ready: {
    title: 'Jūsų dovanų kuponas',
    rows: { code: 'Kodas', value: 'Vertė', for: 'Kam', until: 'Galioja iki' },
    mailed: 'Kodą atsiuntėme ir el. paštu.',
    copy: 'Kopijuoti kodą',
    copied: 'Nukopijuota',
    print: 'Spausdinti kortelę',
    again: 'Pirkti dar vieną kuponą',
  },
  card: {
    heading: 'Dovanų kuponas',
    line: 'Kūrinys iš Jūsų akies',
    how: 'Telefone atsidarykite snapeyes.com, nusifotografuokite akį, pasirinkite stilių ir kasoje įveskite šį kodą.',
    until: (day) => `Galioja iki ${day}`,
  },
  contact: 'Klausimai? Rašykite',
};

const hu: GiftCopy = {
  meta: {
    title: 'Ajándékutalvány | SnapEyes',
    description: 'Ajándékozz valakinek alkotást a saját íriszéből. Vásárolj most SnapEyes ajándékutalványt; a megajándékozott később a telefonjával fotózza le a szemét.',
  },
  switchLabel: 'Nyelv',
  tag: 'Ajándékutalvány',
  title: 'Ajándékozz valakinek alkotást a saját szeméből',
  lead: 'Az utalványt most veszed meg. A megajándékozott később lefotózza a szemét a telefonjával, stílust választ, és megkapja az alkotását.',
  choose: 'Válaszd ki az összeget',
  amounts: {
    3000: 'Például egy alkotás egy szemről, bármilyen stílusban: 4096 px-es fájl.',
    6000: 'Például egy alkotás két szemről, vagy egy alkotás és egy kulcstartó.',
    10000: 'Például egy alkotás és egy 30 cm-es akril- vagy fémnyomat.',
    12000: 'Például egy alkotás és egy 40 cm-es akrilüveg kép.',
    17000: 'Például egy alkotás és egy 60 cm-es akrilüveg kép.',
  },
  valueFor: 'Alkotások és nyomatok',
  kinds: {
    one: { name: 'Egy szem', note: 'Alkotás egy szemről, bármilyen stílusban', alt: 'Alkotás egy szemről' },
    two: { name: 'Két szem', note: 'Alkotás két szemről, párnak vagy két embernek', alt: 'Alkotás két szemről' },
  },
  stepsTitle: 'Így működik',
  steps: [
    'E-mailben kapsz egy kódot',
    'A megajándékozott lefotózza a szemét',
    'És megkapja a saját alkotását',
  ],
  rules: '12 hónapig érvényes.',
  buy: (price) => `Utalvány megvásárlása · ${price}`,
  tryFirst: 'Előbb kipróbálom a saját szememmel',
  next: 'Ezután megnyílik a Stripe biztonságos fizetési oldala. Ott megadod az e-mail-címedet; oda küldjük a kódot.',
  accept: ['A vásárlással elfogadod az ', 'általános szerződési feltételeinket', '.'],
  euroOnly: 'Az ajándékutalványokat euróban árusítjuk és euróban lehet beváltani.',
  closed: 'Az ajándékutalványok hamarosan megvásárolhatók.',
  cancelled: 'A fizetés megszakadt. Nem vontunk le semmit.',
  waiting: 'A fizetésed visszaigazolása',
  slow: 'A fizetésed visszaigazolása még folyamatban van. A kódot e-mailben küldjük, vagy egy perc múlva töltsd újra ezt az oldalt.',
  expired: 'Ez a fizetési oldal lejárt. Nem vontunk le semmit.',
  unknown: 'Nem találjuk ezt az utalványfizetést. Ha levontak tőled pénzt, írj az info@snapeyes.com címre.',
  errors: {
    network: 'Nem értük el a SnapEyes-t. Ellenőrizd az internetkapcsolatot, és próbáld újra.',
    busy: 'A fizetési szolgáltatás nem válaszolt. Próbáld újra egy kicsit később.',
    failed: 'Nem sikerült megnyitni a fizetési oldalt. Próbáld újra, vagy írj az info@snapeyes.com címre.',
  },
  ready: {
    title: 'Az ajándékutalványod',
    rows: { code: 'Kód', value: 'Érték', for: 'Mire szól', until: 'Érvényes eddig' },
    mailed: 'A kódot e-mailben is elküldtük.',
    copy: 'Kód másolása',
    copied: 'Másolva',
    print: 'Kártya nyomtatása',
    again: 'Még egy utalvány vásárlása',
  },
  card: {
    heading: 'Ajándékutalvány',
    line: 'Alkotás a saját szemedből',
    how: 'Nyisd meg a snapeyes.com oldalt a telefonodon, fotózd le a szemed, válassz stílust, és a pénztárnál írd be ezt a kódot.',
    until: (day) => `Érvényes eddig: ${day}`,
  },
  contact: 'Kérdésed van? Írj ide:',
};

const hr: GiftCopy = {
  meta: {
    title: 'Poklon-bon | SnapEyes',
    description: 'Poklonite dragoj osobi umjetničku sliku njezine šarenice. Kupite SnapEyes poklon-bon sada; oko se kasnije fotografira mobitelom.',
  },
  switchLabel: 'Jezik',
  tag: 'Poklon-bon',
  title: 'Poklonite dragoj osobi umjetničku sliku njezina oka',
  lead: 'Bon kupujete sada. Osoba kojoj ga darujete kasnije fotografira svoje oko mobitelom, odabere stil i dobije svoju sliku.',
  choose: 'Odaberite iznos',
  amounts: {
    3000: 'Na primjer, slika jednog oka u bilo kojem stilu: datoteka od 4096 px.',
    6000: 'Na primjer, slika dvaju očiju ili slika i privjesak za ključeve.',
    10000: 'Na primjer, slika i ispis na akrilnom staklu ili metalu od 30 cm.',
    12000: 'Na primjer, slika i ispis na akrilnom staklu od 40 cm.',
    17000: 'Na primjer, slika i ispis na akrilnom staklu od 60 cm.',
  },
  valueFor: 'Umjetničke slike i ispisi',
  kinds: {
    one: { name: 'Jedno oko', note: 'Umjetnička slika jednog oka, bilo koji stil', alt: 'Umjetnička slika jednog oka' },
    two: { name: 'Dva oka', note: 'Umjetnička slika dvaju očiju, za par ili dvije osobe', alt: 'Umjetnička slika dvaju očiju' },
  },
  stepsTitle: 'Kako funkcionira',
  steps: [
    'Kôd dobivate e-poštom',
    'Darovana osoba fotografira svoje oko',
    'I dobiva vlastitu sliku',
  ],
  rules: 'Vrijedi 12 mjeseci.',
  buy: (price) => `Kupite bon · ${price}`,
  tryFirst: 'Najprije isprobajte sa svojim okom',
  next: 'Zatim se otvara Stripeova sigurna stranica za plaćanje. Ondje upisujete adresu e-pošte; na nju šaljemo kod.',
  accept: ['Kupnjom prihvaćate naše ', 'uvjete prodaje', '.'],
  euroOnly: 'Poklon-bonovi se prodaju i koriste u eurima.',
  closed: 'Poklon-bonovi uskoro će biti u prodaji.',
  cancelled: 'Plaćanje je otkazano. Ništa nije naplaćeno.',
  waiting: 'Potvrđujemo vaše plaćanje',
  slow: 'Vaše se plaćanje još potvrđuje. Kod će stići e-poštom, ili za minutu ponovno učitajte ovu stranicu.',
  expired: 'Ova je stranica za plaćanje istekla. Ništa nije naplaćeno.',
  unknown: 'Ne možemo pronaći ovo plaćanje bona. Ako vam je naplaćeno, pišite na info@snapeyes.com.',
  errors: {
    network: 'Nismo uspjeli doći do SnapEyesa. Provjerite internetsku vezu i pokušajte ponovno.',
    busy: 'Usluga plaćanja nije odgovorila. Pokušajte ponovno za trenutak.',
    failed: 'Nismo mogli otvoriti stranicu za plaćanje. Pokušajte ponovno ili pišite na info@snapeyes.com.',
  },
  ready: {
    title: 'Vaš poklon-bon',
    rows: { code: 'Kod', value: 'Vrijednost', for: 'Za', until: 'Vrijedi do' },
    mailed: 'Kod smo vam poslali i e-poštom.',
    copy: 'Kopirajte kod',
    copied: 'Kopirano',
    print: 'Ispišite karticu',
    again: 'Kupite još jedan bon',
  },
  card: {
    heading: 'Poklon-bon',
    line: 'Umjetnička slika vašeg oka',
    how: 'Otvorite snapeyes.com na mobitelu, fotografirajte svoje oko, odaberite stil i upišite ovaj kod na blagajni.',
    until: (day) => `Vrijedi do ${day}`,
  },
  contact: 'Pitanja? Pišite na',
};
const fi: GiftCopy = {
  meta: {
    title: 'Lahjakortti | SnapEyes',
    description: 'Anna lahjaksi taideteos saajan omasta iiriksestä. Osta SnapEyes-lahjakortti nyt; saaja kuvaa silmänsä puhelimellaan myöhemmin.',
  },
  switchLabel: 'Kieli',
  tag: 'Lahjakortti',
  title: 'Anna lahjaksi taideteos saajan omasta silmästä',
  lead: 'Ostat lahjakortin nyt. Lahjan saaja kuvaa silmänsä puhelimellaan myöhemmin, valitsee tyylin ja saa taideteoksensa.',
  choose: 'Valitse summa',
  amounts: {
    3000: 'Esimerkiksi taideteos yhdestä silmästä millä tahansa tyylillä: 4096 px:n tiedosto.',
    6000: 'Esimerkiksi taideteos kahdesta silmästä tai taideteos ja avaimenperä.',
    10000: 'Esimerkiksi taideteos ja 30 cm:n akryyli- tai metallitaulu.',
    12000: 'Esimerkiksi taideteos ja 40 cm:n akryylilasitaulu.',
    17000: 'Esimerkiksi taideteos ja 60 cm:n akryylilasitaulu.',
  },
  valueFor: 'Taideteokset ja tulosteet',
  kinds: {
    one: { name: 'Yksi silmä', note: 'Taideteos yhdestä silmästä, mikä tahansa tyyli', alt: 'Taideteos yhdestä silmästä' },
    two: { name: 'Kaksi silmää', note: 'Taideteos kahdesta silmästä, pariskunnalle tai kahdelle ihmiselle', alt: 'Taideteos kahdesta silmästä' },
  },
  stepsTitle: 'Näin se toimii',
  steps: [
    'Saatte koodin sähköpostiin',
    'Lahjan saaja kuvaa silmänsä',
    'Ja saa oman taideteoksensa',
  ],
  rules: 'Voimassa 12 kuukautta.',
  buy: (price) => `Osta lahjakortti · ${price}`,
  tryFirst: 'Kokeile ensin omalla silmälläsi',
  next: 'Seuraavaksi avautuu Stripen turvallinen maksusivu. Siellä annat sähköpostiosoitteesi; lähetämme koodin siihen.',
  accept: ['Ostamalla hyväksyt ', 'myyntiehtomme', '.'],
  euroOnly: 'Lahjakortit myydään ja käytetään euroina.',
  closed: 'Lahjakortit tulevat pian myyntiin.',
  cancelled: 'Maksu peruttiin. Mitään ei veloitettu.',
  waiting: 'Vahvistamme maksuasi',
  slow: 'Maksuasi vahvistetaan vielä. Koodi tulee sähköpostiisi, tai lataa tämä sivu uudelleen minuutin kuluttua.',
  expired: 'Tämä maksusivu on vanhentunut. Mitään ei veloitettu.',
  unknown: 'Emme löytäneet tätä lahjakortin maksua. Jos sinulta veloitettiin, kirjoita osoitteeseen info@snapeyes.com.',
  errors: {
    network: 'Emme saaneet yhteyttä SnapEyesiin. Tarkista verkkoyhteytesi ja yritä uudelleen.',
    busy: 'Maksupalvelu ei vastannut. Yritä hetken kuluttua uudelleen.',
    failed: 'Emme saaneet maksusivua auki. Yritä uudelleen tai kirjoita osoitteeseen info@snapeyes.com.',
  },
  ready: {
    title: 'Lahjakorttisi',
    rows: { code: 'Koodi', value: 'Arvo', for: 'Käyttökohde', until: 'Viimeinen käyttöpäivä' },
    mailed: 'Lähetimme koodin myös sähköpostiisi.',
    copy: 'Kopioi koodi',
    copied: 'Kopioitu',
    print: 'Tulosta kortti',
    again: 'Osta toinen lahjakortti',
  },
  card: {
    heading: 'Lahjakortti',
    line: 'Taideteos omasta silmästäsi',
    how: 'Avaa snapeyes.com puhelimellasi, kuvaa silmäsi, valitse tyyli ja kirjoita tämä koodi kassalla.',
    until: (day) => `Voimassa ${day} asti`,
  },
  contact: 'Kysyttävää? Kirjoita osoitteeseen',
};
const et: GiftCopy = {
  meta: {
    title: 'Kinkekaart | SnapEyes',
    description: 'Kingi kellelegi kunstiteos tema enda iirisest. Osta SnapEyesi kinkekaart kohe; kingisaaja pildistab oma silma telefoniga hiljem.',
  },
  switchLabel: 'Keel',
  tag: 'Kinkekaart',
  title: 'Kingi kunstiteos tema enda silmast',
  lead: 'Sina ostad kinkekaardi kohe. Kingisaaja pildistab oma silma hiljem telefoniga, valib stiili ja saab oma kunstiteose.',
  choose: 'Vali summa',
  amounts: {
    3000: 'Näiteks ühe silma kunstiteos mis tahes stiilis: 4096 px fail.',
    6000: 'Näiteks kahe silma kunstiteos või kunstiteos ja võtmehoidja.',
    10000: 'Näiteks kunstiteos ja 30 cm pilt akrüülklaasil või metallil.',
    12000: 'Näiteks kunstiteos ja 40 cm pilt akrüülklaasil.',
    17000: 'Näiteks kunstiteos ja 60 cm pilt akrüülklaasil.',
  },
  valueFor: 'Kunstiteosed ja trükitud pildid',
  kinds: {
    one: { name: 'Üks silm', note: 'Kunstiteos ühest silmast, mis tahes stiilis', alt: 'Kunstiteos ühest silmast' },
    two: { name: 'Kaks silma', note: 'Kunstiteos kahest silmast, paarile või kahele inimesele', alt: 'Kunstiteos kahest silmast' },
  },
  stepsTitle: 'Kuidas see käib',
  steps: [
    'Saate koodi e-postiga',
    'Kingisaaja pildistab oma silma',
    'Ja saab oma kunstiteose',
  ],
  rules: 'Kehtib 12 kuud.',
  buy: (price) => `Osta kinkekaart · ${price}`,
  tryFirst: 'Proovi kõigepealt oma silmaga',
  next: 'Järgmisena avaneb Stripe’i turvaline makseleht. Seal sisestad oma e-posti aadressi; saadame koodi sellele.',
  accept: ['Ostes nõustud meie ', 'müügitingimustega', '.'],
  euroOnly: 'Kinkekaarte müüakse ja kasutatakse eurodes.',
  closed: 'Kinkekaardid tulevad peagi müügile.',
  cancelled: 'Makse tühistati. Raha ei võetud.',
  waiting: 'Kinnitame sinu makset',
  slow: 'Sinu makset alles kinnitatakse. Kood saabub e-kirjaga või laadi see leht minuti pärast uuesti.',
  expired: 'See makseleht on aegunud. Raha ei võetud.',
  unknown: 'Me ei leidnud seda kinkekaardi makset. Kui sinult võeti raha, kirjuta palun aadressile info@snapeyes.com.',
  errors: {
    network: 'Me ei saanud SnapEyesiga ühendust. Palun kontrolli internetiühendust ja proovi uuesti.',
    busy: 'Makseteenus ei vastanud. Palun proovi hetke pärast uuesti.',
    failed: 'Me ei saanud makselehte avada. Palun proovi uuesti või kirjuta aadressile info@snapeyes.com.',
  },
  ready: {
    title: 'Sinu kinkekaart',
    rows: { code: 'Kood', value: 'Väärtus', for: 'Mille jaoks', until: 'Kehtib kuni' },
    mailed: 'Saatsime koodi ka sinu e-posti aadressile.',
    copy: 'Kopeeri kood',
    copied: 'Kopeeritud',
    print: 'Trüki kaart välja',
    again: 'Osta veel üks kinkekaart',
  },
  card: {
    heading: 'Kinkekaart',
    line: 'Kunstiteos sinu enda silmast',
    how: 'Ava oma telefonis snapeyes.com, pildista oma silma, vali stiil ja sisesta see kood tellimisel.',
    until: (day) => `Kehtib kuni ${day}`,
  },
  contact: 'Küsimusi? Kirjuta aadressile',
};

const lv: GiftCopy = {
  meta: {
    title: 'Dāvanu karte | SnapEyes',
    description: 'Uzdāviniet mākslas darbu, kas tapis no apdāvinātā acs varavīksnenes. Nopērciet SnapEyes dāvanu karti tagad; savu aci ar telefonu viņš nofotografēs vēlāk.',
  },
  switchLabel: 'Valoda',
  tag: 'Dāvanu karte',
  title: 'Uzdāviniet mākslas darbu no apdāvinātā acs',
  lead: 'Karti jūs pērkat tagad. Apdāvinātais vēlāk ar telefonu nofotografē savu aci, izvēlas stilu un saņem savu mākslas darbu.',
  choose: 'Izvēlieties summu',
  amounts: {
    3000: 'Piemēram, vienas acs mākslas darbs jebkurā stilā: 4096 px fails.',
    6000: 'Piemēram, divu acu mākslas darbs vai mākslas darbs un atslēgu piekariņš.',
    10000: 'Piemēram, mākslas darbs un 30 cm izdruka uz akrila stikla vai metāla.',
    12000: 'Piemēram, mākslas darbs un 40 cm izdruka uz akrila stikla.',
    17000: 'Piemēram, mākslas darbs un 60 cm izdruka uz akrila stikla.',
  },
  valueFor: 'Mākslas darbi un izdrukas',
  kinds: {
    one: { name: 'Viena acs', note: 'Vienas acs mākslas darbs, jebkurš stils', alt: 'Vienas acs mākslas darbs' },
    two: { name: 'Divas acis', note: 'Divu acu mākslas darbs, pārim vai diviem cilvēkiem', alt: 'Divu acu mākslas darbs' },
  },
  stepsTitle: 'Kā tas notiek',
  steps: [
    'Kodu saņemat e-pastā',
    'Apdāvinātais nofotografē savu aci',
    'Un saņem savu mākslas darbu',
  ],
  rules: 'Derīga 12 mēnešus.',
  buy: (price) => `Pirkt karti · ${price}`,
  tryFirst: 'Vispirms izmēģināt ar savu aci',
  next: 'Tālāk atvērsies Stripe drošā maksājuma lapa. Tur ievadāt savu e-pasta adresi; uz to nosūtīsim kodu.',
  accept: ['Pērkot jūs piekrītat mūsu ', 'pārdošanas noteikumiem', '.'],
  euroOnly: 'Dāvanu kartes tiek pārdotas un izmantotas eiro.',
  closed: 'Dāvanu kartes drīz būs pārdošanā.',
  cancelled: 'Maksājums atcelts. Nekas nav iekasēts.',
  waiting: 'Apstiprinām jūsu maksājumu',
  slow: 'Jūsu maksājums vēl tiek apstiprināts. Kods atnāks e-pastā, vai arī pēc minūtes pārlādējiet šo lapu.',
  expired: 'Šīs maksājuma lapas derīgums ir beidzies. Nekas nav iekasēts.',
  unknown: 'Šo kartes maksājumu neizdevās atrast. Ja no jums ir iekasēta nauda, lūdzu, rakstiet uz info@snapeyes.com.',
  errors: {
    network: 'Neizdevās sasniegt SnapEyes. Pārbaudiet interneta savienojumu un mēģiniet vēlreiz.',
    busy: 'Maksājumu pakalpojums neatbildēja. Mēģiniet vēlreiz pēc brīža.',
    failed: 'Neizdevās atvērt maksājuma lapu. Mēģiniet vēlreiz vai rakstiet uz info@snapeyes.com.',
  },
  ready: {
    title: 'Jūsu dāvanu karte',
    rows: { code: 'Kods', value: 'Vērtība', for: 'Dāvana', until: 'Derīga līdz' },
    mailed: 'Kodu nosūtījām arī uz jūsu e-pastu.',
    copy: 'Kopēt kodu',
    copied: 'Nokopēts',
    print: 'Drukāt kartīti',
    again: 'Pirkt vēl vienu karti',
  },
  card: {
    heading: 'Dāvanu karte',
    line: 'Mākslas darbs no jūsu pašu acs',
    how: 'Atveriet snapeyes.com telefonā, nofotografējiet savu aci, izvēlieties stilu un pasūtot ievadiet šo kodu.',
    until: (day) => `Derīga līdz ${day}`,
  },
  contact: 'Jautājumi? Rakstiet uz',
};

const fr: GiftCopy = {
  meta: {
    title: 'Carte cadeau | SnapEyes',
    description: 'Offrez à un proche son iris en œuvre d’art. Achetez la carte cadeau SnapEyes maintenant\u00a0; il photographiera son œil plus tard avec son téléphone.',
  },
  switchLabel: 'Langue',
  tag: 'Carte cadeau',
  title: 'Offrez à un proche son œil en œuvre d’art',
  lead: 'Vous achetez la carte maintenant. Plus tard, la personne à qui vous l’offrez photographie son œil avec son téléphone, choisit un style et reçoit son œuvre.',
  choose: 'Choisissez le montant',
  amounts: {
    3000: 'Par exemple, une œuvre avec un œil, style au choix\u00a0: un fichier de 4096\u00a0px.',
    6000: 'Par exemple, une œuvre pour deux, ou une œuvre et un porte-clés.',
    10000: 'Par exemple, une œuvre et un tirage de 30\u00a0cm sous verre acrylique ou sur métal.',
    12000: 'Par exemple, une œuvre et un tirage de 40\u00a0cm sous verre acrylique.',
    17000: 'Par exemple, une œuvre et un tirage de 60\u00a0cm sous verre acrylique.',
  },
  valueFor: 'Œuvres et tirages',
  kinds: {
    one: { name: 'Un œil', note: 'Une œuvre avec un œil, style au choix', alt: 'Une œuvre avec un œil' },
    two: { name: 'Deux yeux', note: 'Une œuvre avec deux yeux, pour un couple ou deux personnes', alt: 'Une œuvre avec deux yeux' },
  },
  stepsTitle: 'Comment ça marche',
  steps: [
    'Vous recevez un code par e-mail',
    'La personne photographie son œil',
    'Et reçoit sa propre œuvre',
  ],
  rules: 'Valable 12\u00a0mois.',
  buy: (price) => `Acheter la carte · ${price}`,
  tryFirst: 'Essayer d’abord avec votre œil',
  next: 'Ensuite s’ouvre la page de paiement sécurisée de Stripe. Saisissez-y votre adresse e-mail\u00a0: nous y enverrons le code.',
  accept: ['En achetant, vous acceptez nos ', 'conditions générales de vente', '.'],
  euroOnly: 'Les cartes cadeaux sont vendues et utilisées en euros.',
  closed: 'Les cartes cadeaux seront bientôt en vente.',
  cancelled: 'Paiement annulé. Rien n’a été débité.',
  waiting: 'Nous confirmons votre paiement',
  slow: 'Votre paiement est encore en cours de confirmation. Le code arrivera par e-mail, ou rechargez cette page dans une minute.',
  expired: 'Cette page de paiement a expiré. Rien n’a été débité.',
  unknown: 'Nous n’avons pas trouvé le paiement de cette carte. Si une somme a été débitée, écrivez à info@snapeyes.com.',
  errors: {
    network: 'Impossible de joindre SnapEyes. Vérifiez votre connexion internet et réessayez.',
    busy: 'Le service de paiement n’a pas répondu. Réessayez dans un instant.',
    failed: 'Impossible d’ouvrir la page de paiement. Réessayez ou écrivez à info@snapeyes.com.',
  },
  ready: {
    title: 'Votre carte cadeau',
    rows: { code: 'Code', value: 'Valeur', for: 'Pour', until: 'Valable jusqu’au' },
    mailed: 'Nous vous avons aussi envoyé le code par e-mail.',
    copy: 'Copier le code',
    copied: 'Copié',
    print: 'Imprimer la carte',
    again: 'Acheter une autre carte',
  },
  card: {
    heading: 'Carte cadeau',
    line: 'Votre propre œil en œuvre d’art',
    how: 'Ouvrez snapeyes.com sur votre téléphone, photographiez votre œil, choisissez un style et saisissez ce code au moment de payer.',
    until: (day) => `Valable jusqu’au ${day}`,
  },
  contact: 'Une question\u00a0? Écrivez à',
};

export const GIFT_COPY: Record<Lang, GiftCopy> = { en, de, lt, hu, hr, fi, et, lv, fr };
