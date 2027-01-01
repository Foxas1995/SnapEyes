// Lithuanian /try copy: the twin of `en` in src/try/copy.ts same keys, same order, same function
// signatures. Polite "Jūs" (capitalised in every form) and the landing page's words (src/landing/copy.lt.ts):
// galinė kamera, priekinė kamera, 2x priartinimas, kadras (shot), peržiūra, kūrinys, atkurti,
// skaidulos, DI, meninis fonas. Numbers with a decimal comma.
// The server's own sentences (quality.message, tips) come from api/analyze.py in the request's language:
// api/_lib/analyze_lt.py TEXT_LT. src/try/shots.ts recognises three of those tips by words (see the header of that file).
import type { BlockCopy, BlockReason, TryCopy } from './copy';
import type { LightAnswer } from './multi';
import { CONTACT_EMAIL } from '../landing/config';
import { CHECKOUT_LEGAL } from '../shared/legal';
import { akiuWord, akys, akysWord, dec1Lt, kadrai, kadruWord, ltForm, nuotraukasAcc } from '../shared/lt';

// "1", "1 ir 3", "1, 2 ir 4"
const andList = (xs: number[], and: string) => (xs.length < 2 ? String(xs[0] ?? '') : `${xs.slice(0, -1).join(', ')} ${and} ${xs[xs.length - 1]}`);

// The retake cards' steps, the same light as the English file's (2026-10-22: daylight or a torch from the side, never a
// room lamp or the flash).
const LIGHT = 'Įjungta telefono lemputė (kameros programėlėje: blykstė). Esate dviese? Pašvieskite į akį iš šono kitu telefonu. Ne kambario lempa.';
const CAMERA = 'Galinė kamera su 2x priartinimu, maždaug 10 cm nuo akies.';
const FOCUS = 'Bakstelėkite rainelę ekrane, kad kamera ją sufokusuotų.';
const STEADY = 'Laikykite telefoną stabiliai (alkūnes atremkite į ką nors tvirto) ir padarykite 3-5 kadrus.';
// the blur refusal says the camera first (the owner, 2026-11-26: a paid visitor shot ten close-ups with the front camera)
const BACK = 'Naudokite galinę kamerą, ne priekinę (asmenukių).';
const BACK_STEP = `${BACK} Su 2x priartinimu, maždaug 10 cm nuo akies.`;
// the first retake step for a dark iris: the same light, only closer to the window
const DARK_LIGHT = 'Daugiau šviesos išryškina tamsią rainelę: įjunkite telefono lemputę (kameros programėlėje: blykstę) arba paprašykite, kad kas nors pašviestų į akį iš šono kitu telefonu. Ne kambario lempa.';

export const lt: TryCopy = {
  lang: 'lt',
  meta: {
    title: 'SnapEyes Studio - rainelės menas iš Jūsų akies nuotraukos',
    description: 'Nufotografuokite savo akį telefonu ir per 1-3 minutes pamatykite savo rainelę, atkurtą ir pateiktą Jūsų pasirinktu stiliumi.',
  },
  switchLabel: 'Kalba',
  /** One decimal, as Lithuanian writes it (3,7). */
  dec1: (v: number) => dec1Lt(v),

  header: {
    study: 'Šeimos testas',
  },

  errors: {
    tooLarge: 'Ši nuotrauka per didelė. Pabandykite dar kartą su įprasta kameros nuotrauka.',
    timeout: 'Mūsų pusėje tai užtruko per ilgai. Pabandykite dar kartą.',
    notResponding: 'Studija šiuo metu neatsako. Po akimirkos pabandykite dar kartą.',
    requestFailed: (status: number) => `Užklausa nepavyko (${status})`,
    unreadable: 'Šios nuotraukos nepavyko atidaryti. Jei tai HEIC failas iš iPhone, ši naršyklė jo nenuskaito: pasirinkite JPEG arba PNG failą arba atidarykite snapeyes.com telefone ir nufotografuokite ten.',
    noEyeAny: 'Nė vienoje iš šių nuotraukų neradome akies.',
    noEyeShot: 'Šiame kadre neradome akies.',
    noEye: 'Akis nerasta',
    keepFailed: 'Išsaugant Jūsų kadrus kažkas nepavyko. Nufotografuokite dar kartą.',
  },

  capture: {
    // the first screen's heading: the second part is set in gold
    titleA: 'NUFOTOGRAFUOKITE',
    titleB: ' SAVO AKĮ.',
    lead: 'Po 1-3 minučių pamatysite ją paverstą kūriniu. Nemokamai.',
    addTitle: (n: number) => `Pridėti akį ${n}`,
    addLead: 'Partnerio, vaiko arba kita Jūsų akis. Tie patys žingsniai kaip anksčiau: padarykite kelis kadrus, o mes pasiliksime geriausią.',
    takeTurns: 'Fotografuojate vienas kitą? Darykite tai paeiliui: vienas laiko telefoną, kitas žiūri tiesiai į priekį. Tada apsikeiskite.',
    retakeTitle: (n: number) => `Fotografuoti akį ${n} iš naujo`,
    retakeLead: 'Tie patys žingsniai kaip anksčiau. Naujas kadras pakeis šią akį kūrinyje; iki tol ji lieka tokia, kokia yra.',
    back: (n: number) => `Grįžti prie kūrinio (${akys(n)})`,
    pairPhoto: 'Telefono nuotrauka',
    pairArt: 'Kūrinys',
    easyTip: 'Įjunkite lemputę (blykstę). Savo akį fotografuokite prieš veidrodį. Dviese dar lengviau.',
    easyTipLive: 'Savo akį fotografuokite prieš veidrodį, jame matysite ekraną. Dviese dar lengviau.',
    lightAuto: 'Telefono lemputė įsijungs pati.',
    lightCare: 'Žiūrėkite į kamerą, ne į lemputę. Fotografuodami mažą vaiką ją išjunkite.',
    sampleButton: 'Pavyzdinė akis',
    sampleLoadFailed: 'Nepavyko įkelti pavyzdinės akies.',
    // the guide video's button and the four steps under it, one line each (copy.ts says why)
    videoPlay: 'Paleisti vaizdo įrašą',
    videoPause: 'Pristabdyti vaizdo įrašą',
    steps: ['Nusisukite nuo lango, jis atsispindi akyje', 'Galinė kamera, 2x, 10 cm nuo akies', 'Telefono lemputė įjungta, net ir dieną', 'Bakstelėkite rainelę ir nejudėkite'],
    moreTips: 'Daugiau patarimų',
    stepsOpen: 'Plačiai atmerkta akis. ',
    stepsOpenMore: 'Žiūrėkite tiesiai į priekį ir piršto galiuku švelniai pakelkite viršutinį voką, kad nei vokas, nei blakstienos nedengtų rainelės.',
    stepsShots: 'Padarykite 3-5 kadrus ir siųskite visus.',
    stepsShotsMore: ' Tarp kadrų šiek tiek pasisukite. Įvertiname kiekvieną ir naudojame ryškiausią; tikrame bandyme geriausias kadras turėjo 3,7 karto daugiau detalių nei prasčiausias.',
    cameraTip: 'Patogiau savo kameros programėle? Nustatykite 2x, įjunkite blykstę ir įkelkite nuotrauką čia.',
    // the live camera of ?cam=1 (src/try/livecam): the hint inside the view, the torch button, the shutter's label for a screen reader
    liveHint: 'Laikykite akį apskritime',
    liveLight: 'Šviesa',
    liveShutter: 'Fotografuoti',
    // the live camera's burst (2026-11-26): under the hint before the tap (n is the number of pictures one tap takes), during it, and at its end
    liveBurst: (n: number) => `Padarysime ${n} kadrus. Nejudėkite iki signalo.`,
    liveStill: 'Nejudėkite',
    liveDone: 'Paruošta',
    // the tips' second line in a tab with the live camera (?cam=1): it zooms by itself, so only the distance (closer than about 10 cm no phone focuses)
    liveStep: 'Galinė kamera, apie 10-15 cm nuo akies',
    // the live camera's second line while the middle of the picture is too dark (it never blocks the shutter)
    liveDark: 'Per tamsu. Įjunkite šviesą.',
    liveCount: 'Paspaudę turėsite 3 sekundes atsukti telefoną į akį.',
    liveCancel: 'Atšaukti',
    liveAuto: 'Atsukite telefoną į akį, apie 10-15 cm. Kai rainelė bus ryški, pyptelės ir nufotografuos pats. Nejudėkite.',
    liveWhyDark: 'Per tamsu, prieikite prie lango',
    liveWhyFar: 'Priartinkite telefoną prie akies',
    liveWhySide: 'Pasukite telefoną tiesiai į akį',
    liveWhyNone: 'Akies nematyti. Savo akį fotografuokite prieš veidrodį, jame matysite ekraną',
    liveWhyBlur: 'Laikykite ramiai, šiek tiek toliau',
    liveOrTap: 'Arba paspauskite mygtuką',
    takePhoto: 'Fotografuoti akį',
    pickShots: 'Įkelti nuotrauką',
    consent: 'Išsaugoti mano akies nuotrauką ir rezultatą SnapEyes mokymosi atmintyje, kad atkūrimas laikui bėgant gerėtų. Anonimiškai, be vardo ir veido. Bet kada galite paprašyti juos ištrinti.',
  },

  working: {
    finding: 'Ieškome Jūsų rainelės…',
    // the waiting screens' slideshow (src/try/Slideshow.tsx): its one line
    slidesLine: 'Tuoj taip atrodys ir Jūsų akis.',
    locating: 'Ieškome rainelės ir vyzdžio',
    measuringSize: 'Matuojame dydį ir ryškumą',
    checking: (n: number, done: number) => `Tikriname nuotraukas: ${done} iš ${n}`,
    measuringShot: (k: number, max: number) => `Matuojame kadrą ${k} iš ${max}`,
    restoring: 'Atkuriame Jūsų rainelę…',
    restoringEye: (n: number) => `Atkuriame akį ${n}…`,
    cut: 'Iškerpame Jūsų rainelę',
    reflections: 'Šaliname atspindžius',
    macro: 'Studijinis makro atkūrimas (apie 30 s)',
    composing: (n: number) => (n > 1 ? `Kuriame Jūsų kūrinį (${akys(n)})` : 'Kuriame Jūsų kūrinį'),
    sampleCaption: 'DI sugeneruotas pavyzdys',
    yourIris: 'Jūsų rainelė',
    elapsed: (s: number) => `${s} s`,
  },

  quality: {
    retake: 'Fotografuoti iš naujo',
    soft: { line: 'Nuotrauka neryški, todėl daugiau detalių atkursime.', go: 'Tęsti su šia nuotrauka' },
    notCentred: 'Šios nuotraukos centre nėra rainelės, todėl jos atkurti negalime. Nufotografuokite iš naujo taip, kad viena akis užpildytų kadrą.',
    blocks: {
      too_blurry: {
        title: 'Nuotrauka per neryški, kad atkurtume Jūsų rainelę',
        reason: 'Šioje nuotraukoje matyti per mažai Jūsų rainelės rašto, kad galėtume jį atkurti, todėl šios nuotraukos nenaudojame.',
        error: BACK + ' ' + 'Ši nuotrauka per neryški, kad atkurtume Jūsų rainelę. Nufotografuokite iš naujo pagal toliau pateiktus žingsnius.',
        retakeLine: BACK + ' ' + 'Šis kadras per neryškus, kad atkurtume Jūsų rainelę. Fotografuokite iš naujo su įjungta telefono lempute ir 2x priartinimu: bakstelėkite rainelę, kad kamera ją sufokusuotų, ir laikykite telefoną stabiliai.',
        thumb: 'neryški',
        steps: [BACK_STEP, LIGHT, FOCUS, STEADY],
      },
      too_dark: {
        title: 'Per tamsu, kad būtų matomas Jūsų rainelės raštas',
        reason: 'Jūsų rainelė tamsi, o šviesos buvo per mažai, kad būtų matomas jos raštas, todėl šios nuotraukos nenaudojame.',
        error: 'Ši nuotrauka per tamsi, kad būtų matomas Jūsų rainelės raštas. Nufotografuokite iš naujo pagal toliau pateiktus žingsnius.',
        retakeLine: 'Šis kadras per tamsus, kad būtų matomas Jūsų rainelės raštas. Fotografuokite iš naujo su įjungta telefono lempute (blykste) arba pašvieskite į akį iš šono kitu telefonu. Ne kambario lempa.',
        thumb: 'tamsi',
        steps: [DARK_LIGHT, CAMERA, FOCUS, STEADY],
      },
      pupil_too_large: {
        title: 'Vyzdys per platus, kad atkurtume Jūsų rainelę',
        reason: 'Šioje nuotraukoje Jūsų vyzdys taip išsiplėtęs, kad aplink jį matyti per mažai rainelės, todėl šios nuotraukos nenaudojame.',
        error: 'Šioje nuotraukoje Jūsų vyzdys per platus, kad atkurtume Jūsų rainelę. Nufotografuokite iš naujo pagal toliau pateiktus žingsnius.',
        retakeLine: 'Šiame kadre Jūsų vyzdys per platus. Daugiau šviesos jį sumažina: fotografuokite iš naujo su įjungta telefono lempute.',
        thumb: 'vyzdys',
        steps: [
          'Daugiau šviesos sumažina vyzdį: įjunkite telefono lemputę (kameros programėlėje: blykstę) arba paprašykite, kad kas nors pašviestų į akį iš šono kitu telefonu.',
          'Įjunkite ir kambario šviesą, o prieš fotografuodami palaukite kelias sekundes, kad vyzdys spėtų susiaurėti.',
          CAMERA,
          'Bakstelėkite rainelę ekrane, kad kamera ją sufokusuotų, laikykite telefoną stabiliai ir padarykite 3-5 kadrus.',
        ],
      },
      too_small: {
        title: 'Šioje nuotraukoje Jūsų rainelė per maža',
        reason: 'Šioje nuotraukoje Jūsų rainelė tokia maža, kad matyti per mažai jos rašto, todėl nuotraukos nenaudojame.',
        error: 'Šioje nuotraukoje Jūsų rainelė per maža, kad ją atkurtume. Nufotografuokite iš naujo iš arčiau pagal toliau pateiktus žingsnius.',
        retakeLine: 'Šiame kadre Jūsų rainelė per maža. Fotografuokite iš arčiau: galinė kamera su 2x priartinimu, maždaug 10 cm nuo akies, kad rainelė užpildytų maždaug trečdalį kadro.',
        thumb: 'maža',
        steps: [
          'Fotografuokite iš arčiau: galinė kamera su 2x priartinimu, maždaug 10 cm nuo akies, kad rainelė užpildytų maždaug trečdalį kadro.',
          LIGHT,
          FOCUS,
          STEADY,
        ],
      },
      // the whole face instead of one eye (api/analyze.py FAR_SHARE, 2026-11-26): only one eye, close; the zoom line and the mirror tip are the capture tips' own words
      too_far: {
        title: 'Akis per toli. Reikia tik akies, iš arti',
        reason: 'Šioje nuotraukoje visas veidas, todėl Jūsų rainelė per maža.',
        error: 'Kadre turi būti tik viena akis, ne visas veidas. Galinė kamera, apie 10 cm nuo akies.',
        retakeLine: 'Kadre turi būti tik viena akis, ne visas veidas. Galinė kamera, apie 10 cm nuo akies.',
        thumb: 'per toli',
        steps: ['Tik viena akis kadre, ne visas veidas', 'Galinė kamera, 2x, 10 cm nuo akies', 'Vienas? Prieš veidrodį matysite ekraną'],
      },
      // a lid over part of the iris (api/analyze.py EYELID_BLOCK_PCT): the studio would have to paint iris over it. The words
      // of the capture guide's open-eye step (stepsOpen, stepsOpenMore) and of api/_lib/analyze_lt.py TEXT_LT["eyelid"]
      eyelid: {
        title: 'Vokas dengia dalį Jūsų rainelės',
        reason: 'Šioje nuotraukoje dalį Jūsų rainelės dengia vokas arba blakstienos, todėl šios nuotraukos nenaudojame.',
        error: 'Šioje nuotraukoje vokas dengia dalį Jūsų rainelės. Nufotografuokite iš naujo pagal toliau pateiktus žingsnius.',
        retakeLine: 'Šiame kadre vokas dengia dalį Jūsų rainelės. Žiūrėkite tiesiai į kamerą, plačiai atmerkite akį ir piršto galiuku švelniai pakelkite viršutinį voką.',
        thumb: 'vokas',
        steps: [
          'Žiūrėkite tiesiai į kamerą, ne įstrižai: žvelgiant į šoną viršutinis vokas užslenka ant rainelės.',
          'Plačiai atmerkite akį ir piršto galiuku švelniai pakelkite viršutinį voką, kad nei oda, nei blakstienos, nei blakstienų tušas nepatektų ant rainelės.',
          CAMERA,
          'Bakstelėkite rainelę ekrane, kad kamera ją sufokusuotų, laikykite telefoną stabiliai ir padarykite 3-5 kadrus.',
        ],
      },
    } satisfies Record<BlockReason, BlockCopy>,
    // a reason this page does not know yet: neutral on purpose, it names no cause the server did not name
    blockedOther: {
      title: 'Per mažai detalių, kad atkurtume Jūsų rainelę',
      reason: 'Šioje nuotraukoje matyti per mažai Jūsų rainelės rašto, kad galėtume jį atkurti, todėl šios nuotraukos nenaudojame.',
      error: 'Šioje nuotraukoje matyti per mažai Jūsų rainelės, kad ją atkurtume. Nufotografuokite iš naujo pagal toliau pateiktus žingsnius.',
      retakeLine: 'Šiame kadre matyti per mažai Jūsų rainelės, kad ją atkurtume. Padarykite kitą kadrą pagal fotografavimo patarimus.',
      thumb: 'iš naujo',
      steps: [LIGHT, CAMERA, FOCUS, STEADY],
    } satisfies BlockCopy,
    guideTitle: 'Fotografuojant iš naujo',
    noneUsable: (n: number) => (n === 2 ? 'Patikrinome abi nuotraukas, bet nė vienos negalima panaudoti.' : `Patikrinome visas ${nuotraukasAcc(n)}, bet nė vienos iš jų negalima panaudoti.`),
    shotUnusable: 'Šio kadro panaudoti negalima. Padarykite kitą pagal aukščiau pateiktus patarimus.',
    shotsUnusable: 'Kol kas nė vieno iš šių kadrų panaudoti negalima. Padarykite kitą pagal aukščiau pateiktus patarimus.',
    fullUnusable: (max: number) => `Nė vieno iš šių ${max} ${kadruWord(max)} panaudoti negalima. Padarykite dar vieną ir pradėkite naują seriją.`,
    detectedIris: 'Rasta rainelė',
    pupilNote: 'Atspindys vyzdyje netrukdo: vyzdį atkuriame kaip švarią tamsą.',
    lampFallback: 'Lempos šviesa nuspalvina Jūsų akies baltymą, todėl spalvos gali atrodyti šiltesnės, nei yra iš tikrųjų.',
    closer: 'Fotografuokite iš arčiau arba priartinkite vaizdą, kad rainelė užpildytų didesnę kadro dalį.',
  },

  // the camera shot collector
  collector: {
    header: (n: number, max: number) => `Kadras ${n} iš ${max}`,
    shotAlt: (n: number) => `Kadras ${n}`,
    // best is printed in the nominative after a colon or as a subject ("Kol kas geriausias: kadras 2")
    bestLabel: (k: number, d?: number) => `kadras ${k}${d !== undefined ? ` (detalumas ${d})` : ''}`,
    full: (max: number, best: string) => `Tai jau ${kadrai(max)}. Panaudosime geriausią: ${best}.`,
    more: (left: number) => `Galite padaryti dar iki ${left} ${kadruWord(left)}. Įvertiname kiekvieną kadrą ir pasiliekame geriausią.`,
    sharpEnough: 'Šis kadras pakankamai ryškus.',
    bestSoFar: 'Kol kas tai geriausias Jūsų kadras.',
    lampSkipped: (n: number, best: string) => `Lempos šviesa nuspalvino kadrą ${n}, todėl naudosime geriausią kadrą tikromis spalvomis: ${best}.`,
    bestIs: (best: string) => `Kol kas geriausias: ${best}. Būtent jį ir panaudosime.`,
    lastFailed: (note: string) => `Paskutinio kadro panaudoti negalima: ${note} Geriausias iki šiol kadras išsaugotas.`,
    takeAnother: 'Dar vienas kadras',
    useBest: 'Naudoti geriausią',
    useThis: 'Naudoti šį kadrą',
    startOver: 'Pradėti iš naujo',
  },

  result: {
    beforeAfter: 'Prieš ir po',
    eyes: 'Akys šiame kūrinyje',
    eyeLabel: (i: number) => `Akis ${i}`,
    sampleLabel: 'DI sugeneruotas pavyzdys',
    yourPhoto: 'Jūsų nuotrauka',
    samplePhoto: 'DI pavyzdys',
    after: 'Studijinis makro',
    sliderBefore: 'Jūsų nuotrauka',
    sliderAfter: 'Atkurta',
    sliderLabel: 'Palyginkite savo nuotrauką ir atkurtą rainelę',
    sliderValue: 'nuotrauka {n} %',
    // announced once, by a polite live region, when the studio has made the preview (release review, perf-a11y M3)
    previewReady: 'Jūsų peržiūra paruošta. Žemiau pasirinkite stilių.',
    // src/landing/copy.lt.ts TRANSPARENCY_LT, word for word. Shown for a real eye only.
    transparency: 'Spalva paimta iš Jūsų pačių nuotraukos. Kur telefonas neužfiksavo smulkiausių skaidulų, jas atkuria mūsų DI.',
    aiMaterial: 'Kai kuriuose stiliuose milteliai, skystis, liepsna ar dulkės aplink Jūsų rainelę yra DI sukurta medžiaga iš bendros bibliotekos, todėl kito kliento kūrinyje gali būti tas pats elementas. Jūsų rainelė išlaiko Jūsų nuotraukos spalvas, raštą ir išdėstymą; smulkiausias skaidulas, kaip aprašyta aukščiau, atkuria DI.',
    sampleNote: 'Ši akis yra DI sugeneruotas pavyzdys, ne tikra nuotrauka. Su Jūsų nuotrauka spalva paimama iš Jūsų nuotraukos.',
    // the owner's own language (2026-10-20): colourOff, pupilWide, how and did are new sentences, for his read
    colourOff: 'Spalvos gali šiek tiek skirtis nuo Jūsų akies. Tikriausios jos su telefono lempute arba dienos šviesoje; jei patinka, galite tęsti.',
    pupilWide: 'Daugiau šviesos sumažins vyzdį ir parodys daugiau rainelės.',
    pupilLarge: 'Vyzdys didelis: su telefono lempute jis susitrauks ir matysis daugiau rainelės rašto.',
    weakPhoto: 'Šioje nuotraukoje mažai matyti Jūsų rainelės rašto, todėl dalį jo atkūrėme. Su įjungta telefono lempute paveikslas bus panašesnis į Jūsų akį.',
    how: 'Kaip tai veikia?',
    did: {
      title: 'Ką padarėme',
      glare: 'Pašalinome atspindžius.',
      sharp: 'Paryškinome fokusą ir smulkias skaidulas.',
      colour: 'Išlyginome šviesą.',
      lid: 'Po voku pratęsėme Jūsų pačių rainelę.',
      nothing: 'Ant viršaus nieko nepiešėme: jokių naujų spalvų, jokio kitos akies rašto.',
      quality: (crop: number) => `Nuotrauką daro Jūsų telefono kamera visa savo kokybe. Iš jos iškerpame Jūsų akį (ne daugiau kaip ${crop} px) ir ją atkuriame; viso dydžio failas (4096 px) būtų kuriamas iš šio atkūrimo, o ne ištemptas iš nuotraukos.`,
    },
    retakeEye: (i: number) => `Fotografuoti akį ${i} iš naujo`,
    retakeOnly: 'Fotografuoti šią akį iš naujo',
    replaceSample: 'Naudoti savo akį',
    removed: (i: number) => `Akis ${i} pašalinta.`,
    undo: 'Atšaukti',
    sampleArtwork: 'Pavyzdinis kūrinys',
    sampleBadge: 'DI sugeneruotas pavyzdys',
    // baked into the preview image itself (the engine's caption title, at most 40 characters: this is 24)
    sampleTitle: 'DI sugeneruotas pavyzdys',
    sampleArtworkNote: 'Sukurta tik iš DI sugeneruotos pavyzdinės akies, ne iš tikros nuotraukos.',
    mixedArtworkNote: 'Šiame kūrinyje yra DI sugeneruota pavyzdinė akis, kuri nėra tikra nuotrauka.',
    upscaled: 'Maža nuotrauka: prieš atkuriant padidinta.',
    badgeMacro: 'Studijinis makro',
    badgeFallback: 'Tik tikslus padidinimas',
    artwork: 'Jūsų kūrinys',
    composing: 'Kuriama…',
    wallLine: 'Spaudinį galėsite užsisakyti, kai gausite failą.',
    composeFailed: 'Nepavyko sukurti šios peržiūros.',
    previewReduced: 'Peržiūra sumažinta ir su vandens ženklu.',
    previewFile: (square: boolean): string => (square
      ? 'Jūsų failas: 4096 px, pakankamai ryškus spaudiniui iki 60 x 60 cm.'
      : 'Jūsų failas: 4096 px ilgiausioje kraštinėje, pakankamai ryškus spaudiniui, kurio ilgiausia kraštinė iki 60 cm.'),
    retry: 'Bandyti dar kartą',
    layout: 'Išdėstymas',
    style: 'Stilius',
    save: 'Išsaugoti peržiūrą',
    // the saved preview's file name (ASCII, as the German one); a sample preview says so in its name too
    fileName: (style: string, n: number, sample: boolean) => `snapeyes-perziura-${style}-${n}-${ltForm(n, 'akis', 'akys', 'akiu')}${sample ? '-di-sugeneruotas-pavyzdys' : ''}.jpg`,
    addSecond: 'Pridėti antrą akį',
    addAnother: 'Pridėti dar vieną akį',
    addHint: (left: number) => `Partnerio, vaiko arba kita Jūsų akis. Šiame kūrinyje telpa dar ${left} ${akysWord(left)}.`,
    full: (max: number) => `Tai jau ${akys(max)}: daugiau viename kūrinyje netelpa.`,
    quota: (left: number, max: number) => `Nemokamos peržiūros šiandien: liko ${left} iš ${max}.`,
    remove: (i: number) => `Pašalinti akį ${i}`,
    startOver: 'Pradėti iš naujo',
    confirmStartOver: (n: number) => `Pašalinti visas akis (${n}) ir pradėti iš naujo?`,
    stored: 'Išsaugota mokymosi atmintyje',

    reveal: {
      photo: 'Jūsų nuotrauka',
      iris: 'Jūsų rainelė',
      slider: 'Palyginkite nuotrauką su atkurta rainele',
      valueText: 'nuotrauka {n} %',
      promise: 'Niekada nekeičiame Jūsų rainelės spalvos ir nepakeičiame jos kita akimi.',
      softTip: 'Jūsų nuotrauka maža, todėl jos pusė atrodo minkšta. Prisiartinkite arba naudokite 2x priartinimą, kad palyginimas būtų ryškesnis.',
    },
  },

  // the style picker (src/try/picker.ts): not yet read by a native speaker
  picker: {
    groups: { one: 'Tik Jūs', two: 'Jūs dviese', family: 'Šeima' },
    groupIntro: {
      one: 'Jei norite, žemiau pasirinkite efektą.',
      two: 'Partneriui: dvi rainelės, kurios susitinka.',
      family: 'Šeimai: kiekviena rainelė išlaiko savo spalvą.',
    },
    groupSoon: 'Peržiūra jau dabar nemokama. Šios grupės užsakymus pradėsime priimti netrukus.',
    countSoon: (n: number) => `Užsakymus kūriniams iš ${n} ${akiuWord(n)} pradėsime priimti netrukus.`,
    soonBuy: 'Šis stilius netrukus bus prieinamas. Pasirinkite kitą, jei norite užsisakyti dabar.',
    retakeBuy: (total: number) => (total === 1
      ? 'Su šia nuotrauka kol kas nieko užsisakyti negalima. Norėdami užsisakyti, nufotografuokite akį iš naujo.'
      : 'Su šiomis nuotraukomis kol kas nieko užsisakyti negalima. Norėdami užsisakyti, nufotografuokite toliau nurodytas akis iš naujo.'),
    soonNote: 'Šis stilius netrukus bus prieinamas.',
    soonLookBuy: (look: string) => `Variantas ${look} netrukus bus prieinamas. Pasirinkite kitą variantą arba stilių, jei norite užsisakyti dabar.`,
    soonLookNote: (look: string) => `Variantas ${look} netrukus bus prieinamas.`,
    listLabel: 'Stiliai Jūsų akims',
    soon: 'Netrukus',
    recommended: 'Rekomenduojama',
    reasons: {
      'reason.solo_powder.own': 'Jūsų pačių spalvos, paverstos milteliais',
      'reason.solo_halo.own': 'Jūsų pačių spalvos, virtusios šviesa',
      'reason.solo_gold.dark_brown': 'Su auksu tamsiai rudos akys švyti',
      'reason.solo_radiance.grey': 'Sidabrinė šviesa pilkoms akims',
      'reason.duo_collision_infinity.own': 'Dvi rainelės, viena begalybė',
      'reason.duo_kiss_collision.own': 'Du pasauliai, vienas sprogimas',
      'reason.duo_kiss_collision.dark_brown': 'Du pasauliai, vienas sprogimas',
      'reason.duo_kiss_collision.grey': 'Du pasauliai, vienas sprogimas',
      'reason.grp_collision.own': 'Kiekvienas savo spalva',
      'reason.grp_collision.dark_brown': 'Kiekvienas savo spalva',
      'reason.grp_collision.grey': 'Kiekvienas savo spalva',
    },
    lines: {
      'line.solo_clean': 'Tik Jūsų atkurta rainelė grynai juodame fone.',
      'line.solo_powder': 'Kraštas skyla į grūdelius Jūsų akies spalvomis.',
      'line.solo_universe': 'Ryški Jūsų rainelė, o už jos ta pati rainelė, padidinta ir švelniai neryški.',
      'line.solo_splash': 'Kraštas iškyla kaip skysčio karūna.',
      'line.solo_gold': 'Plonas auksinis žiedas ir šviesos aureolė aplink rainelę.',
      'line.solo_radiance': 'Ploni šviesos spinduliai Jūsų rainelės spalvomis.',
      'line.solo_supernova': 'Žvaigždžių dulkės išsiveržia iš krašto Jūsų akies spalvomis.',
      'line.solo_nebula': 'Jūsų rainelė šviečia ūko širdyje.',
      'line.solo_sparks': 'Kibirkštys kyla nuo krašto Jūsų akies spalvomis.',
      'line.solo_halo': 'Jūsų rainelė švyti savo pačios spalvos šviesoje.',
      'line.solo_aurora': 'Šiaurės pašvaistės užuolaidos aplink Jūsų rainelę.',
      'line.solo_echo': 'Jūsų rainelė savo pačios aide, skaidulos tęsiasi lyg tunelis.',
      'line.solo_galaxy': 'Galaktikos vijos sukasi aplink Jūsų rainelę jos pačios spalvomis.',
      'line.duo_galaxy': 'Dvi rainelės vienos spiralinės galaktikos širdyje, kiekviena vija savo spalvomis.',
      'line.grp_galaxy': 'Viena galaktika visai šeimai, po viją kiekvieno spalvomis.',
      'line.grp_powder': 'Kiekviena rainelė virsta savo spalvų dulkėmis, kurios susimaišo viduryje.',
    },
    tileAlt: (name: string) => `${name} Jūsų akims: sumažinta peržiūra su vandens ženklu`,
    tileMaking: (name: string) => `${name}: peržiūra kuriama`,
    tileFailed: 'Peržiūra nesukurta',
    changed: {
      eyes: (from: string, to: string, n: number) => `${from} nekuriamas ${n} ${akiuWord(n)} kūriniui, todėl pasirinkome ${to}.`,
      gate: (from: string, to: string, i: number) => `Stiliui ${from} reikia švaresnės rainelės, todėl kol kas pasirinkome ${to}. Nufotografuokite akį ${i} iš naujo, jei norite naudoti ${from}.`,
      reseal: (from: string, to: string, i: number) => `Norėdami naudoti ${from}, sukurkite akies ${i} peržiūrą iš naujo. Kol kas pasirinkome ${to}.`,
      pupil: (from: string, to: string) => `${from} netinka šiai vyzdžio formai, todėl pasirinkome ${to}.`,
    },
    chipRetake: 'Iš naujo',
    chipLabel: (i: number) => `Akis ${i}: reikia nufotografuoti iš naujo`,
    advisory: (list: number[], total: number) => (total === 1
      ? 'Jūsų rainelės žiede dar yra voko ar blakstienų. Nufotografuokite iš naujo, kad rezultatas būtų švaresnis.'
      : `${list.length === 1 ? `Akis ${list[0]}` : `Akys ${andList(list, 'ir')}`}: žiede dar yra voko ar blakstienų. Nufotografuokite iš naujo, kad rezultatas būtų švaresnis.`),
    retake: {
      calm: 'Kad parodytume stilius, reikia dar vienos nuotraukos.',
      manual: 'Vis dar nepavyksta? Atsiųskite geriausias savo nuotraukas adresu {link}, ir mes jas peržiūrėsime.',
      noStyles: 'Šiam akių skaičiui kol kas negalime parodyti nė vieno stiliaus. Pašalinkite akį arba parašykite mums.',
    },
    stack: 'Jūsų dviejų rainelių spalvos labai skiriasi, todėl viena yra priešakyje, o kita už jos.',
    widePupil: 'Jūsų vyzdžiai platūs, todėl rainelės liečiasi, o ne persidengia.',
    options: {
      swap: 'Sukeisti vietomis',
      rotate: 'Pasukti vietas',
      earlier: 'Perkelti anksčiau',
      later: 'Perkelti vėliau',
      earlierLabel: (i: number) => `Perkelti akį ${i} kūrinyje anksčiau`,
      laterLabel: (i: number) => `Perkelti akį ${i} kūrinyje vėliau`,
      centre: 'Į centrą',
      centreLabel: (i: number) => `Perkelti akį ${i} į kūrinio centrą`,
      centreNote: 'Pirmoji akis yra centre, kitos sukasi aplink ją. Pasirinkite akį viršuje ir perkelkite ją į centrą.',
      look: 'Variantas',
    },
    names: {
      // the one quiet button that opens the words on the artwork (closed until pressed, open while a word is typed)
      open: '+ Pridėti vardą ar datą',
      title: 'Žodžiai ant kūrinio (nebūtina)',
      nameFor: (i: number, total: number) => (total === 1 ? 'Vardas (nebūtina)' : `Akies ${i} vardas`),
      date: 'Data (nebūtina)',
      datePlaceholder: 'Pavyzdžiui, 2026 m. birželio 14 d.',
      family: 'Šeimos pavardė (nebūtina)',
      problem: {
        nameLong: (i: number, max: number) => `Akies ${i} vardas per ilgas: daugiausia ${max} ${ltForm(max, 'raidė', 'raidės', 'raidžių')}.`,
        namesLong: (max: number) => `Vardai kartu per ilgi: daugiausia ${max} ${ltForm(max, 'raidė', 'raidės', 'raidžių')}.`,
        glyph: (chars: string) => `Kūrinio šriftas negali pavaizduoti ${chars}. Naudokite kitą raidę.`,
        dateLong: (max: number) => `Data per ilga: daugiausia ${max} ženklų.`,
        familyLong: (max: number) => `Šeimos pavardė per ilga: daugiausia ${max} ${ltForm(max, 'raidė', 'raidės', 'raidžių')}.`,
      },
    },
  },

  price: {
    title: 'Šio kūrinio kaina',
    eyes: (n: number, style: string) => `${akys(n)} · ${style}`,
    black: (name: string, black: string, art: string) => `1 akis: ${black} už ${name}, ${art} už bet kurį kitą stilių.`,
    duoOffer: (two: string) => `Pridėkite antrą akį: ${two} už abi.`,
    extra: (two: string, further: string, max: number) => `Dvi akys ${two}, toliau +${further} už kiekvieną papildomą akį, iki ${max} ${akiuWord(max)}.`,
    // src/landing/copy.lt.ts pricing.notice, word for word
    notice: 'Užsakymus pradėsime priimti netrukus - peržiūra jau šiandien nemokama.',
    footnote: 'Gautumėte vieną skaitmeninį failą be vandens ženklo, kurio ilgoji kraštinė yra 4096 px. Kainos nurodytos eurais.',
    footnoteAud: 'Gautumėte vieną skaitmeninį failą be vandens ženklo, kurio ilgoji kraštinė yra 4096 px. Kainos nurodytos Australijos doleriais (A$).',
    footnoteHuf: 'Gautumėte vieną skaitmeninį failą be vandens ženklo, kurio ilgoji kraštinė yra 4096 px. Kainos nurodytos Vengrijos forintais (Ft).',
    footnoteUsd: 'Gautumėte vieną skaitmeninį failą be vandens ženklo, kurio ilgoji kraštinė yra 4096 px. Kainos nurodytos JAV doleriais (US$).',
    demo: 'Tai demonstracija su DI sugeneruota pavyzdine akimi. Išbandykite su savo akimi ir pamatysite savo kainą.',
    sampleNotCounted: (k: number) => (k === 1
      ? 'DI sugeneruota pavyzdinė akis nėra užsakymo dalis, todėl ji neskaičiuojama.'
      : `DI sugeneruotos pavyzdinės akys (${k}) nėra užsakymo dalis, todėl jos neskaičiuojamos.`),
  },

  // ordering from the result screen. The waiver and the links under it are src/shared/legal.ts
  // CHECKOUT_LEGAL.lt, word for word the text the server records (api/_lib/pay_lt.py CONSENT_TEXT_LT). The
  // button only opens Stripe's page, so it carries continueButton, never "pirkti" or "užsakyti"; the binding order is
  // Stripe's own pay button ("užsakymas su prievole sumokėti", CK 6.228(8) straipsnio 3 dalis).
  buy: {
    button: (price: string) => `${CHECKOUT_LEGAL.lt.continueButton} · ${price}`,
    waitPreview: 'Šio pasirinkimo peržiūra dar kuriama. Užsisakyti galėsite, kai tik ją pamatysite.',
    previewFailed: 'Pirmiausia įkelkite šio pasirinkimo peržiūrą (aukščiau: „Bandyti dar kartą“), kad matytumėte, ką užsisakote.',
    steps: {
      sync: 'Tikriname Jūsų užsakymą…',
      upload: (i: number, n: number) => (n > 1 ? `Įkeliame akį ${i} iš ${n}…` : 'Įkeliame Jūsų akį…'),
      arrange: 'Išdėstome Jūsų akis…',
      checkout: 'Atidarome saugų mokėjimo puslapį…',
    },
    // the card shows its own replace button(s) right under this line, so the line names none
    sample: (k: number): string => (k === 1
      ? 'DI sugeneruotos pavyzdinės akies užsisakyti negalima. Pakeiskite ją savo akimi, kad galėtumėte užsisakyti šį kūrinį.'
      : 'DI sugeneruotų pavyzdinių akių užsisakyti negalima. Pakeiskite jas savo akimis, kad galėtumėte užsisakyti šį kūrinį.'),
    replaceSampleEye: (i: number) => `Pakeisti akį ${i} savo akimi`,
    // api/order.py draft: an eye is accepted with its photo's work ticket (15 minutes) or its sealed preview (api/_lib/preview.py SEAL_TTL, 48 hours)
    stale: (list: number[], total: number) => (total === 1
      ? 'Jūsų nuotrauka padaryta daugiau nei prieš 2 paras. Nuotrauką galima užsisakyti per 2 paras nuo jos padarymo, todėl, kad galėtumėte užsisakyti, nufotografuokite dar kartą.'
      : `${list.length === 1 ? `Akis ${list[0]} nufotografuota` : `Akys ${andList(list, 'ir')} nufotografuotos`} daugiau nei prieš 2 paras. Nuotrauką galima užsisakyti per 2 paras nuo jos padarymo, todėl, kad galėtumėte užsisakyti, ${list.length === 1 ? 'ją' : 'jas'} nufotografuokite dar kartą.${list.length < total ? ' Kitos Jūsų akys lieka tokios, kokios yra.' : ''}`),
    cancelled: 'Mokėjimas atšauktas. Pinigai nenuskaityti. Jūsų kūrinys vis dar čia: galite jį pakeisti arba užsisakyti dar kartą.',
    cancelledLost: 'Mokėjimas atšauktas. Pinigai nenuskaityti. Šis puslapis neišsaugojo Jūsų peržiūros, todėl nufotografuokite dar kartą.',
    close: 'Uždaryti',
    errors: {
      network: 'Nepavyko susisiekti su SnapEyes. Patikrinkite interneto ryšį ir bandykite dar kartą.',
      busy: 'Mokėjimų paslauga neatsakė. Po akimirkos bandykite dar kartą.',
      payments: `Nepavyko atidaryti mokėjimo puslapio. Bandykite vėliau arba parašykite mums adresu ${CONTACT_EMAIL}.`,
      too_large: 'Vienos iš Jūsų akių nuotrauka per didelė, kad ją įkeltume. Nufotografuokite tą akį dar kartą.',
      // api/order.py draft: 503 uploads_paused and 429 too_many_uploads, both until the next day (UTC)
      paused: `Nauji užsakymai šiandien sustabdyti: pasiektas dienos įkėlimų limitas. Pinigai nenuskaityti. Bandykite rytoj arba parašykite mums adresu ${CONTACT_EMAIL}.`,
      too_many: `Šis užsakymas šiandien pasiekė įkėlimų limitą (30 įkėlimų, įskaitant pakartotinius kadrus). Pinigai nenuskaityti. Bandykite rytoj arba parašykite mums adresu ${CONTACT_EMAIL}.`,
      failed: `Ruošiant Jūsų užsakymą kažkas nepavyko. Bandykite dar kartą arba parašykite mums adresu ${CONTACT_EMAIL}.`,
      closed: 'Užsakymų dar nepriimame.',
      plan_changed: 'Jūsų kūrinys ką tik pasikeitė, todėl peržiūrą sukūrėme iš naujo. Pažiūrėkite į ją ir dar kartą paspauskite mygtuką.',
      unavailable: 'Šio stiliaus Jūsų akims dabar užsisakyti negalima. Pasirinkite kitą arba nufotografuokite akį iš naujo.',
      print_unavailable: 'Spaudinių šiuo metu užsisakyti negalima. Galite užsisakyti tik skaitmeninį failą.',
      print_changed: 'Spaudinio kaina ką tik pasikeitė. Peržiūrėkite ją dar kartą ir paspauskite mygtuką.',
      voucher: 'Dovanų kupono panaudoti nepavyko: galbūt jis jau panaudotas arba baigėsi jo galiojimas. Patikrinkite jį dar kartą.',
    },
    namesBlocked: 'Pirmiausia ištaisykite žodžius ant kūrinio (žr. žemiau).',
    footnote: 'Skaitmeninis failas, 4096 px, be vandens ženklo. Nuorodą gausite el. paštu, paprastai per kelias minutes.',
  },

  gift: {
    open: 'Turiu dovanų kuponą',
    label: 'Dovanų kupono kodas',
    apply: 'Panaudoti',
    checking: 'Tikriname kodą',
    applied: (value: string) => `Dovanų kuponas: −${value}`,
    remove: 'Pašalinti',
    toPay: (value: string) => `Mokėti: ${value}`,
    note: 'Kuponas panaudojamas, kai užbaigiate mokėjimą. Likutis lieka kupone.',
    errors: {
      format: 'Tai ne kupono kodas. Kodą sudaro 12 raidžių ir skaičių, pavyzdžiui, ABCD-EFGH-JKLM.',
      unknown: 'Tokio kodo nežinome. Patikrinkite jį.',
      used: 'Šis kuponas jau panaudotas.',
      expired: 'Šio kupono galiojimas baigėsi.',
      currency: 'Šį kuponą galima panaudoti tik užsakymams eurais.',
      failed: 'Šiuo metu nepavyko patikrinti kodo. Bandykite dar kartą.',
    },
  },

  // anoniminė atsiliepimų dėžutė (src/try/Feedback.tsx, api/_lib/feedback.py)
  feedback: {
    title: { result: 'Kaip Jums atrodo?', retake: 'Ar tai padėjo?' },
    hint: { result: 'Vienas paspaudimas ir, jei norite, keli žodžiai. Tai pasiekia žmogų, kuris kuria šiuos paveikslus.', retake: 'Vienas paspaudimas parodo, kas Jums sutrukdė.' },
    chips: {
      result: { love: 'Man labai patinka', likeness: 'Neatrodo kaip mano akis', colour: 'Spalvos neatrodo teisingos', style: 'Norėjau kito stiliaus', price: 'Kaina man per didelė', other: 'Kas nors kita' },
      retake: { unclear: 'Nesuprantu, kas negerai', fine: 'Manau, mano nuotrauka gera', device: 'Mano telefonas geriau nepadaro', only: 'Tai vienintelė mano turima nuotrauka', effort: 'Tai per daug vargo', other: 'Kas nors kita' },
    },
    textLabel: 'Norite ką nors pridėti? (neprivaloma)',
    textHint: 'Prašome nerašyti vardų, el. pašto adresų ar telefono numerių.',
    count: (n: number, max: number) => `${n} iš ${max}`,
    send: 'Siųsti',
    sending: 'Siunčiama',
    thanks: 'Ačiū. Tai pasiekė žmogų, kuris kuria šiuos paveikslus.',
    textDropped: 'Ačiū. Jūsų atsakymą suskaičiavome, bet teksto neišsaugojome, nes atrodė, kad jame yra kontaktinių duomenų arba nuoroda.',
    textLost: 'Ačiū. Jūsų atsakymas mus pasiekė, bet teksto išsaugoti nepavyko.',
    failed: 'Nepavyko išsiųsti. Pabandykite dar kartą po akimirkos.',
    privacy: 'Anonimiškai: be vardo, be el. pašto. Tekstas ištrinamas po 90 dienų.',
  },

  study: {
    title: (shot: number, photos: number) => (photos > 1 ? `Šeimos testas · nuotraukos ${shot - photos + 1}-${shot}` : `Šeimos testas · kadras ${shot}`),
    light: 'Šviesa šiam kadrui',
    lights: {
      window_daylight: 'Dienos šviesa pro langą', room_lamp: 'Kambario lempa', phone_torch: 'Telefono žibintuvėlis', someone_helped: 'Padėjo kitas žmogus',
    } satisfies Record<LightAnswer, string>,
    comfort: 'Ar buvo lengva? 1 sunku, 5 lengva',
    skip: 'Praleisti',
    // the engine logs the answers only with an analyze request, so they wait for the next photo
    thanks: 'Ačiū. Šie atsakymai bus išsiųsti su kita Jūsų nuotrauka.',
    pending: (shots: number[]) => `Šeimos testas: Jūsų atsakymai apie ${shots.length === 1 ? `kadrą ${shots[0]}` : `kadrus ${shots.join(', ')}`} dar neišsiųsti. Jie bus išsiųsti su kita nuotrauka, pavyzdžiui, kai pridėsite dar vieną akį. Jei dabar uždarysite puslapį, jie bus prarasti.`,
  },
};
