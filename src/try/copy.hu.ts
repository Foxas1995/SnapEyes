// Hungarian ("hu") copy for /try: every key of src/try/copy.ts `en`, in the same structure. Friendly "te", the
// landing page's words (src/landing/copy.hu.ts): hátsó kamera, szelfikamera, 2x-es zoom, felvétel (shot), fotó,
// előnézet, alkotás, helyreállít, rostok, mesterséges intelligencia / MI, művészi háttér. Decimal comma (3,7).
// Hungarian grammar the English helpers do not need:
//  - a noun stays singular after a number (2 szem, 5 fotó), so "eye/eyes" collapses to "szem";
//  - "Eye 3" is an ordinal, "3. szem";
//  - the article before a number depends on how the number is spoken: "az 1.", "az 5.", "az 50.", else "a" (az());
//  - "-szer/-szor/-ször" after a number follows how the number is spoken (szer()).
// Two deliberate differences from the English, for honesty in Hungary („íriszfotózás” means studio
// macro photography there): the "Studio macro" badge and step are „Részletes helyreállítás” / „Finom rostok
// helyreállítása”, so nothing here reads as a studio macro photo.
// The buy button carries only „Megrendelés fizetési kötelezettséggel” (the label of the owner's Hungarian launch plan: an "equivalent,
// unambiguous" wording under 45/2014. Korm. rendelet 15. § (2), whose own words are „fizetési kötelezettséggel járó
// megrendelés”; Art. 8(2) Directive 2011/83/EU), without the price: the card shows the price right above it. The
// click that binds is Stripe's pay button; api/_lib/pay_hu.py SUBMIT_NOTE_HU puts the decree's words right above it.
import type { BlockCopy, BlockReason, TryCopy } from './copy';
import type { LightAnswer } from './multi';
import { CONTACT_EMAIL } from '../landing/config';
import { CHECKOUT_LEGAL } from '../shared/legal';
import { TRANSPARENCY_HU } from '../landing/copy.hu';

/** "Az" or "A" before a number, as it is spoken: az 1., az 5., az 50-59., else a (numbers up to 99, all this page uses). */
export const Az = (n: number) => (n === 1 || n === 5 || (n >= 50 && n <= 59) ? 'Az' : 'A');
export const az = (n: number) => Az(n).toLowerCase();

/** The suffix of "n times" after a number written with digits, as the number is spoken. A decimal is read with
 *  "tized" or "fél" (3,7: három egész hét tized; 2,5: két és fél), so it always takes -szer: 3,7-szer, 2,5-szer.
 *  A whole number follows its last spoken word: 2-szer, 3-szor, 5-ször, 6-szor, 8-szor; a round number its tens or
 *  hundreds: 10-szer (tíz), 20-szor (húsz), 30-szor, 40-szer, 50-szer, 60-szor, 70-szer, 80-szor, 90-szer,
 *  100-szor (száz), 1000-szer (ezer). */
export function szer(num: string): string {
  const s = num.trim();
  if (/[.,]/.test(s)) return 'szer';
  const digits = s.replace(/\D/g, '');
  if (!digits) return 'szer';
  const last = digits.slice(-1);
  if (last !== '0') return last === '5' ? 'ször' : ['3', '6', '8'].includes(last) ? 'szor' : 'szer';
  if (/000$/.test(digits)) return 'szer';                                        // ezer
  if (/00$/.test(digits)) return 'szor';                                         // száz
  return ['2', '3', '6', '8'].includes(digits.slice(-2, -1)) ? 'szor' : 'szer';  // húsz, harminc, hatvan, nyolcvan
}

/** "1.", "1. és 3.", "1., 2. és 4.": ordinals in a list. */
const ordList = (xs: number[]) => {
  const o = xs.map((x) => `${x}.`);
  return o.length < 2 ? (o[0] ?? '') : `${o.slice(0, -1).join(', ')} és ${o[o.length - 1]}`;
};

// the capture guide's steps, word for word the same on the capture screen and in the retake cards (src/try/copy.ts)
const LIGHT = 'A telefon lámpája bekapcsolva (a kameraalkalmazásban: vaku be). Ketten vagytok? Világíts a szemre oldalról egy másik telefonnal. Szobalámpa ne.';
const CAMERA = 'Hátsó kamera 2x-es zoommal, kb. 10 cm-re a szemtől.';
const FOCUS = 'Koppints az íriszre a képernyőn, hogy a kamera arra állítsa az élességet.';
const STEADY = 'Tartsd stabilan a telefont (támaszd meg a könyöködet), és készíts 3-5 felvételt.';
// the blur refusal says the camera first (the owner, 2026-11-26: a paid visitor shot ten close-ups with the front camera)
const BACK = 'A hátsó kamerát használd, ne az elülsőt (szelfi).';
const BACK_STEP = `${BACK} 2x-es zoommal, kb. 10 cm-re a szemtől.`;
const DARK_LIGHT = 'Több fénynél a sötét írisz mintázata is előtűnik: kapcsold be a telefon lámpáját (a kameraalkalmazásban: vaku be), vagy kérj meg valakit, hogy oldalról világítson a szemedre egy másik telefonnal. Szobalámpa ne.';
const HU_DECIMAL = new Intl.NumberFormat('hu-HU', { minimumFractionDigits: 1, maximumFractionDigits: 1 });

export const hu: TryCopy = {
  lang: 'hu',
  meta: {
    title: 'SnapEyes Studio - Íriszalkotás a szemfotódból',
    description: 'Fotózd le a szemedet a telefonoddal, és 1-3 perc alatt meglátod a saját íriszedet helyreállítva, a választott stílusban.',
  },
  switchLabel: 'Nyelv',
  dec1: (v: number) => HU_DECIMAL.format(v),

  header: {
    study: 'Családi teszt',
  },

  errors: {
    tooLarge: 'Ez a fotó túl nagy. Próbáld újra egy szokásos kamerás fotóval.',
    timeout: 'Ez nálunk túl sokáig tartott. Kérjük, próbáld újra.',
    notResponding: 'A stúdió most nem válaszol. Kérjük, próbáld újra egy kicsit később.',
    requestFailed: (status: number) => `A kérés nem sikerült (${status})`,
    unreadable: 'Ezt a fényképet nem sikerült megnyitni. Ha iPhone-ról származó HEIC fájl, ez a böngésző nem tudja beolvasni: válassz JPEG vagy PNG fájlt, vagy nyisd meg a snapeyes.com oldalt a telefonodon, és ott fotózz.',
    noEyeAny: 'Egyik fotón sem találtunk szemet.',
    noEyeShot: 'Ezen a felvételen nem találtunk szemet.',
    noEye: 'Nem található szem',
    keepFailed: 'Hiba történt a felvételeid mentésekor. Kérjük, készítsd el újra a fotót.',
  },

  capture: {
    titleA: 'FOTÓZD LE',
    titleB: ' A SZEMED.',
    lead: '1-3 perc múlva műalkotásként látod. Ingyen.',
    addTitle: (n: number) => `${n}. szem hozzáadása`,
    addLead: 'A párod, a gyermeked vagy a másik szemed. Ugyanazok a lépések, mint az előbb: készíts néhány felvételt, és a legjobbat megtartjuk.',
    takeTurns: 'Egymást fotózzátok? Felváltva csináljátok: az egyik tartja a telefont, a másik egyenesen előre néz. Aztán cseréljetek.',
    retakeTitle: (n: number) => `${n}. szem újrafotózása`,
    retakeLead: 'Ugyanazok a lépések, mint az előbb. Az új felvételed lecseréli ezt a szemet az alkotáson; addig minden marad, ahogy van.',
    back: (n: number) => `Vissza az alkotásodhoz (${n} szem)`,
    pairPhoto: 'Telefonos fotó',
    pairArt: 'Alkotás',
    easyTip: 'Kapcsold be a lámpát (vakut). A saját szemed? Állj tükör elé. Ketten még könnyebb.',
    easyTipLive: 'A saját szemed? Állj tükör elé, ott látod a kijelzőt. Ketten még könnyebb.',
    lightAuto: 'A telefon lámpája magától bekapcsol.',
    lightCare: 'A kamerába nézz, ne a fénybe. Kisgyereknél kapcsold ki.',
    sampleButton: 'Mintaszem',
    sampleLoadFailed: 'A mintaszemet nem sikerült betölteni.',
    videoPlay: 'Útmutató videó lejátszása',
    videoPause: 'Útmutató videó szüneteltetése',
    steps: ['Fordulj el az ablaktól, tükröződik a szemedben', 'Hátsó kamera, 2x zoom, kb. 10 cm-re', 'A telefon lámpája be, nappal is', 'Koppints az íriszre, ne mozdulj'],
    moreTips: 'További tippek',
    stepsOpen: 'Tágra nyitott szem. ',
    stepsOpenMore: 'Nézz egyenesen előre, és egy ujjheggyel óvatosan emeld meg a felső szemhéjadat, hogy se a szemhéj, se a szempillák ne takarják az íriszt.',
    stepsShots: 'Készíts 3-5 felvételt, és küldd el mindet.',
    stepsShotsMore: ' A felvételek között fordulj egy kicsit. Mindegyiket megmérjük, és a legélesebbet használjuk; egy valódi teszten a legjobb felvételen 3,7-szer annyi részlet volt, mint a leggyengébben.',
    cameraTip: 'Inkább a saját kameraalkalmazásoddal? Állítsd 2x-re, kapcsold be a vakut, és töltsd fel ide a fotót.',
    // the live camera of ?cam=1 (src/try/livecam): the hint inside the view, the torch button, the shutter's label for a screen reader
    liveHint: 'Tartsd a szemed a körben',
    liveLight: 'Fény',
    liveShutter: 'Fotó készítése',
    // the live camera's burst (2026-11-26): under the hint before the tap (n is the number of pictures one tap takes), during it, and at its end
    liveBurst: (n: number) => `${n} fotót készítünk. Ne mozdulj a jelzésig.`,
    liveStill: 'Ne mozdulj',
    liveDone: 'Kész',
    // the tips' second line in a tab with the live camera (?cam=1): it zooms by itself, so only the distance (closer than about 10 cm no phone focuses)
    liveStep: 'Hátsó kamera, kb. 10-15 cm-re a szemtől',
    // the live camera's second line while the middle of the picture is too dark (it never blocks the shutter)
    liveDark: 'Túl sötét. Kapcsold be a fényt.',
    liveCount: 'Koppintás után 3 másodperced van a telefont a szemed felé fordítani.',
    liveCancel: 'Mégse',
    liveAuto: 'Fordítsd a telefont a szemed felé, kb. 10-15 cm-re. Ha az írisz éles, sípol és magától fényképez. Ne mozdulj.',
    liveWhyDark: 'Túl sötét, menj ablakhoz',
    liveWhyFar: 'Vidd közelebb a telefont a szemedhez',
    liveWhySide: 'Fordítsd a telefont egyenesen a szemed felé',
    liveWhyNone: 'Nem látszik a szem. A saját szemedhez állj tükör elé, ott látod a kijelzőt',
    liveWhyBlur: 'Tartsd nyugodtan, kicsit távolabb',
    liveOrTap: 'Vagy nyomd meg a gombot',
    takePhoto: 'Szemfotó készítése',
    pickShots: 'Fotó feltöltése',
    consent: 'A szemfotóm és az eredmény mentése a SnapEyes tanító adattárába, hogy a helyreállítások idővel jobbak legyenek. Névtelenül, név és arc nélkül. Bármikor kérheted a törlésüket.',
  },

  working: {
    finding: 'Keressük az íriszedet…',
    // the waiting screens' slideshow (src/try/Slideshow.tsx): its one line
    slidesLine: 'Hamarosan a te szemed is ilyen lesz.',
    locating: 'Az írisz és a pupilla megkeresése',
    measuringSize: 'Méret és élesség mérése',
    checking: (n: number, done: number) => `${n} fotó ellenőrzése: ${done}/${n} kész`,
    measuringShot: (k: number, max: number) => `Felvétel mérése: ${k}/${max}`,
    restoring: 'Az íriszed helyreállítása…',
    restoringEye: (n: number) => `${n}. szem helyreállítása…`,
    cut: 'Az íriszed kivágása',
    reflections: 'Tükröződések eltávolítása',
    macro: 'Finom rostok helyreállítása (kb. 30 mp)',
    composing: (n: number) => (n > 1 ? `Az alkotásod összeállítása ${n} szemmel` : 'Az alkotásod összeállítása'),
    sampleCaption: 'MI által generált minta',
    yourIris: 'Az íriszed',
    elapsed: (s: number) => `${s} mp`,
  },

  quality: {
    retake: 'Újrafotózás',
    soft: { line: 'A fotó életlen, ezért több részletet építünk újra.', go: 'Folytatás ezzel a fotóval' },
    notCentred: 'Ezen a fotón az írisz nincs középen, ezért nem állítható helyre. Kérjük, fotózd újra úgy, hogy az egyik szemed kitöltse a képet.',
    blocks: {
      too_blurry: {
        title: 'Túl elmosódott ahhoz, hogy a saját íriszedet helyreállítsuk',
        reason: 'Ezen a fotón nem látszik eléggé a saját íriszmintázatod ahhoz, hogy helyreállítsuk, ezért nem használjuk.',
        error: BACK + ' ' + 'Ez a fotó túl elmosódott ahhoz, hogy a saját íriszedet helyreállítsuk. Kérjük, fotózd újra az alábbi lépések szerint.',
        retakeLine: BACK + ' ' + 'Ez a felvétel túl elmosódott ahhoz, hogy a saját íriszedet helyreállítsuk. Fotózd újra bekapcsolt telefonlámpával, 2x-es zoommal: koppints az íriszre az élességállításhoz, és tartsd stabilan a telefont.',
        thumb: 'elmosódott',
        steps: [BACK_STEP, LIGHT, FOCUS, STEADY],
      },
      too_dark: {
        title: 'Túl sötét ahhoz, hogy látsszon a saját íriszmintázatod',
        reason: 'Az íriszed sötét, és túl kevés volt a fény ahhoz, hogy a saját mintázata látsszon, ezért ezt a fotót nem használjuk.',
        error: 'Ez a fotó túl sötét ahhoz, hogy látsszon a saját íriszmintázatod. Kérjük, fotózd újra az alábbi lépések szerint.',
        retakeLine: 'Ez a felvétel túl sötét ahhoz, hogy látsszon a saját íriszmintázatod. Fotózd újra bekapcsolt telefonlámpával (vakuval), vagy világíts a szemre oldalról egy másik telefonnal. Szobalámpa ne.',
        thumb: 'sötét',
        steps: [DARK_LIGHT, CAMERA, FOCUS, STEADY],
      },
      pupil_too_large: {
        title: 'A pupillád túl tág ahhoz, hogy az íriszedet helyreállítsuk',
        reason: 'Ezen a fotón annyira tág a pupillád, hogy túl kevés látszik körülötte az íriszedből, ezért nem használjuk.',
        error: 'Ezen a fotón túl tág a pupillád ahhoz, hogy a saját íriszedet helyreállítsuk. Kérjük, fotózd újra az alábbi lépések szerint.',
        retakeLine: 'Ezen a felvételen túl tág a pupillád. Több fénynél kisebb lesz: fotózd újra bekapcsolt telefonlámpával.',
        thumb: 'pupilla',
        steps: [
          'Több fénynél kisebb lesz a pupillád: kapcsold be a telefon lámpáját (a kameraalkalmazásban: vaku be), vagy kérj meg valakit, hogy oldalról világítson a szemedre egy másik telefonnal.',
          'Kapcsold fel a szobában is a villanyt, és fotózás előtt várj pár másodpercet, hogy a pupilla összeszűkülhessen.',
          CAMERA,
          'Koppints az íriszre a képernyőn az élességállításhoz, tartsd stabilan a telefont, és készíts 3-5 felvételt.',
        ],
      },
      too_small: {
        title: 'Az íriszed túl kicsi ezen a fotón',
        reason: 'Az íriszed olyan kicsi ezen a fotón, hogy túl kevés látszik a saját mintázatából, ezért nem használjuk.',
        error: 'Az íriszed túl kicsi ezen a fotón ahhoz, hogy helyreállítsuk. Kérjük, fotózd újra közelebbről, az alábbi lépések szerint.',
        retakeLine: 'Az íriszed túl kicsi ezen a felvételen. Menj közelebb: hátsó kamera 2x-es zoommal, kb. 10 cm-re a szemedtől, hogy az írisz a kép kb. harmadát kitöltse.',
        thumb: 'kicsi',
        steps: [
          'Menj közelebb: hátsó kamera 2x-es zoommal, kb. 10 cm-re a szemtől, hogy az írisz a kép kb. harmadát kitöltse.',
          LIGHT,
          FOCUS,
          STEADY,
        ],
      },
      // the whole face instead of one eye (api/analyze.py FAR_SHARE, 2026-11-26): only one eye, close; the zoom line and the mirror tip are the capture tips' own words
      too_far: {
        title: 'Túl messze a szem. Csak a szem kell, közelről',
        reason: 'Ezen a fotón az egész arc látszik, ezért az íriszed túl kicsi.',
        error: 'Csak egy szem legyen a képen, ne az egész arc. Hátsó kamera, kb. 10 cm-re a szemtől.',
        retakeLine: 'Csak egy szem legyen a képen, ne az egész arc. Hátsó kamera, kb. 10 cm-re a szemtől.',
        thumb: 'túl messze',
        steps: ['Csak egy szem a képen, ne az egész arc', 'Hátsó kamera, 2x zoom, kb. 10 cm-re', 'Egyedül? A tükörben látod a kijelzőt'],
      },
      // a lid over part of the iris (api/analyze.py EYELID_BLOCK_PCT): the studio would have to paint iris over it. The words
      // of the capture guide's open-eye step (stepsOpen, stepsOpenMore) and of api/_lib/analyze_hu.py TEXT_HU["eyelid"]
      eyelid: {
        title: 'A szemhéjad eltakarja az íriszed egy részét',
        reason: 'Ezen a fotón az íriszed egy részét a szemhéjad vagy a szempilláid takarják, ezért nem használjuk.',
        error: 'A szemhéjad ezen a fotón eltakarja az íriszed egy részét. Kérjük, fotózd újra az alábbi lépések szerint.',
        retakeLine: 'A szemhéjad ezen a felvételen eltakarja az íriszed egy részét. Nézz egyenesen a kamerába, nyisd tágra a szemedet, és egy ujjheggyel óvatosan emeld meg a felső szemhéjadat.',
        thumb: 'szemhéj',
        steps: [
          'Nézz egyenesen a kamerába, ne ferdén: oldalra nézve a felső szemhéj rácsúszik az íriszre.',
          'Nyisd tágra a szemedet, és egy ujjheggyel óvatosan emeld meg a felső szemhéjadat, hogy se bőr, se szempilla, se szempillaspirál ne lógjon az íriszre.',
          CAMERA,
          'Koppints az íriszre a képernyőn az élességállításhoz, tartsd stabilan a telefont, és készíts 3-5 felvételt.',
        ],
      },
    } satisfies Record<BlockReason, BlockCopy>,
    blockedOther: {
      title: 'Túl kevés a részlet ahhoz, hogy a saját íriszedet helyreállítsuk',
      reason: 'Ezen a fotón nem látszik eléggé a saját íriszmintázatod ahhoz, hogy helyreállítsuk, ezért nem használjuk.',
      error: 'Ezen a fotón nem látszik eléggé a saját íriszed ahhoz, hogy helyreállítsuk. Kérjük, fotózd újra az alábbi lépések szerint.',
      retakeLine: 'Ezen a felvételen nem látszik eléggé a saját íriszed ahhoz, hogy helyreállítsuk. Készíts egy újat a fotózási útmutató szerint.',
      thumb: 'újra',
      steps: [LIGHT, CAMERA, FOCUS, STEADY],
    } satisfies BlockCopy,
    guideTitle: 'Az újrafotózáshoz',
    noneUsable: (n: number) => (n === 2 ? 'Mindkét fotót ellenőriztük, de egyik sem használható.' : `Mind ${az(n)} ${n} fotót ellenőriztük, de egyik sem használható.`),
    shotUnusable: 'Ez a felvétel nem használható. Készíts egy újat a fenti tanácsok szerint.',
    shotsUnusable: 'Ezek közül még egyik felvétel sem használható. Készíts egy újat a fenti tanácsok szerint.',
    fullUnusable: (max: number) => `Ennek ${az(max)} ${max} felvételnek egyike sem használható. Egy újabb felvétellel új sorozatot kezdesz.`,
    detectedIris: 'Felismert írisz',
    pupilNote: 'A pupillán lévő tükröződés nem gond: a pupillát tiszta sötétként építjük újra.',
    lampFallback: 'A lámpafény elszínezi a szemfehérjédet, ezért a színek melegebbnek tűnhetnek, mint amilyenek valójában.',
    closer: 'Menj közelebb, vagy zoomolj rá, hogy az írisz nagyobb részt töltsön ki a képből.',
  },

  collector: {
    header: (n: number, max: number) => `Felvétel: ${n}/${max}`,
    shotAlt: (n: number) => `${n}. felvétel`,
    bestLabel: (k: number, d?: number) => `${k}. felvétel${d !== undefined ? ` (részletesség ${d})` : ''}`,
    full: (max: number, best: string) => `Ez már ${max} felvétel. A legjobbat használjuk: ${best}.`,
    more: (left: number) => `Még legfeljebb ${left} felvételt készíthetsz. Mindegyiket megmérjük, és a legjobbat tartjuk meg.`,
    sharpEnough: 'Ez elég éles ahhoz, hogy használjuk.',
    bestSoFar: 'Ez az eddigi legjobb felvételed.',
    lampSkipped: (n: number, best: string) => `A lámpafény elszínezte ${az(n)} ${n}. felvételt, ezért a legjobb, valódi színű felvételedet használjuk: ${best}.`,
    bestIs: (best: string) => `Az eddigi legjobb: ${best}. Ezt fogjuk használni.`,
    lastFailed: (note: string) => `Az utolsó felvétel nem használható. ${note} Az eddigi legjobb felvételed megmarad.`,
    takeAnother: 'Még egy felvétel',
    useBest: 'A legjobbat használom',
    useThis: 'Ezt használom',
    startOver: 'Újrakezdés',
  },

  result: {
    beforeAfter: 'Előtte / utána',
    eyes: 'Szemek ezen az alkotáson',
    eyeLabel: (i: number) => `${i}. szem`,
    sampleLabel: 'MI által generált minta',
    yourPhoto: 'A fotód',
    samplePhoto: 'MI által generált minta',
    after: 'Helyreállítva',
    sliderBefore: 'A fotód',
    sliderAfter: 'Helyreállítva',
    sliderLabel: 'Hasonlítsd össze a fotódat és a helyreállított íriszt',
    sliderValue: 'fotó {n} százalék',
    // announced once, by a polite live region, when the studio has made the preview (release review, perf-a11y M3)
    previewReady: 'Az előnézeted elkészült. Válaszd ki lent a stílust.',
    // src/landing/copy.hu.ts TRANSPARENCY_HU, word for word
    transparency: TRANSPARENCY_HU,
    aiMaterial: 'Egyes stílusoknál az íriszedet körülvevő púder, folyadék, láng vagy por egy közös könyvtárból származó, mesterséges intelligencia által készített anyag, ezért egy másik vásárló alkotásában ugyanaz a darab is szerepelhet. Az íriszednek megmaradnak a fotód színei, mintázata és elrendezése; a legfinomabb rostokat, a fent leírtak szerint, a mesterséges intelligencia állítja helyre.',
    sampleNote: 'Ez a szem az MI által generált minta, nem valódi fotó. A saját fotóddal a szín a te fotódból származik.',
    // new sentences of 2026-10-20 (colourOff, pupilWide, how, did): written without a native reader
    colourOff: 'A színek kissé eltérhetnek a szemedétől. Telefonlámpával vagy nappali fényben a leghűbbek; ha tetszik, folytasd nyugodtan.',
    pupilWide: 'Több fénynél kisebb a pupilla, és több látszik az íriszedből.',
    pupilLarge: 'Nagy a pupillád: telefonlámpával összeszűkül, és több látszik az íriszed mintázatából.',
    weakPhoto: 'Ezen a fotón kevés látszik az íriszed mintázatából, ezért egy részét mi építettük újra. Bekapcsolt telefonlámpával az alkotás jobban hasonlít majd a szemedre.',
    how: 'Hogyan működik?',
    did: {
      title: 'Mit csináltunk',
      glare: 'Eltávolítottuk a tükröződéseket.',
      sharp: 'Élesítettük a fókuszt és a finom rostokat.',
      colour: 'Kiegyenlítettük a fényt.',
      lid: 'A szemhéj alatt a saját íriszedet folytattuk.',
      nothing: 'Semmit nem festettünk rá: se új színeket, se egy másik szem mintázatát.',
      quality: (crop: number) => `A fotót a telefonod saját kamerája készíti, teljes minőségben. Ebből kivágjuk a szemedet (legfeljebb ${crop} px), és azt állítjuk helyre; a teljes méretű fájl (4096 px) ebből a helyreállításból készülne, nem a fotód felnagyításával.`,
    },
    retakeEye: (i: number) => `${i}. szem újrafotózása`,
    retakeOnly: 'A szem újrafotózása',
    replaceSample: 'Használd inkább a saját szemedet',
    removed: (i: number) => `${i}. szem eltávolítva.`,
    undo: 'Visszavonás',
    sampleArtwork: 'Mintaalkotás',
    sampleBadge: 'MI által generált minta',
    // baked into the preview image (the engine's caption title, at most 40 characters): 23 characters
    sampleTitle: 'MI által generált minta',
    sampleArtworkNote: 'Kizárólag az MI által generált mintaszemből készült, nem valódi fotóból.',
    mixedArtworkNote: 'Ez az alkotás tartalmazza az MI által generált mintaszemet, amely nem valódi fotó.',
    upscaled: 'Kis fotó: helyreállítás előtt felnagyítva.',
    badgeMacro: 'Részletes helyreállítás',
    badgeFallback: 'Csak hű nagyítás',
    artwork: 'Az alkotásod',
    composing: 'Összeállítás…',
    wallLine: 'Nyomatot akkor rendelhetsz, amikor megkaptad a fájlt.',
    composeFailed: 'Ezt az előnézetet nem sikerült összeállítani.',
    previewReduced: 'Az előnézet kicsinyített és vízjeles.',
    previewFile: (square: boolean): string => (square
      ? 'A fájlod: 4096 px, elég éles a legfeljebb 60 x 60 cm-es nyomtatáshoz.'
      : 'A fájlod: 4096 px a hosszabbik oldalán, elég éles olyan nyomtatáshoz, amelynek hosszabbik oldala legfeljebb 60 cm.'),
    retry: 'Próbáld újra',
    layout: 'Elrendezés',
    style: 'Stílus',
    save: 'Előnézet mentése',
    // ASCII only, as the English and German names are
    fileName: (style: string, n: number, sample: boolean) => `snapeyes-elonezet-${style}-${n}-szem${sample ? '-mi-altal-generalt-minta' : ''}.jpg`,
    addSecond: 'Második szem hozzáadása',
    addAnother: 'Újabb szem hozzáadása',
    addHint: (left: number) => `A párod, a gyermeked vagy a másik szemed. Még ${left} szem fér el ezen az alkotáson.`,
    full: (max: number) => `Ez ${max} szem: ennél több nem fér el egy alkotáson.`,
    quota: (left: number, max: number) => `Ingyenes előnézetek ma: még ${left} (napi keret: ${max}).`,
    remove: (i: number) => `${i}. szem eltávolítása`,
    startOver: 'Újrakezdés',
    confirmStartOver: (n: number) => `Elveted mind ${az(n)} ${n} szemet, és újrakezded?`,
    stored: 'Mentve a tanító adattárba',

    reveal: {
      photo: 'A fotód',
      iris: 'Az íriszed',
      slider: 'Hasonlítsd össze a fotódat a helyreállított íriszeddel',
      valueText: 'fotó {n} százalék',
      promise: 'Az íriszedet sosem színezzük át, és sosem cseréljük le másik szemre.',
      softTip: 'A fotód kicsi, ezért a fele lágynak tűnik. Menj közelebb, vagy használj 2x-es zoomot az élesebb összehasonlításhoz.',
    },
  },

  // the style picker (src/try/picker.ts): not yet read by a native speaker
  picker: {
    groups: { one: 'Csak te', two: 'Ti ketten', family: 'Család' },
    groupIntro: {
      one: 'Ha szeretnél, válassz lent egy effektet.',
      two: 'A párodnak: két írisz, amelyek találkoznak.',
      family: 'A családodnak: minden írisz megtartja a saját színét.',
    },
    groupSoon: 'Az előnézet már most ingyenes. Ennek a csoportnak a rendelése hamarosan indul.',
    countSoon: (n: number) => `${n} szem rendelése hamarosan indul.`,
    soonBuy: 'Ez a stílus hamarosan elérhető lesz. Válassz egy másikat, ha most szeretnél rendelni.',
    retakeBuy: (total: number) => (total === 1
      ? 'Ezzel a fotóval egyelőre semmit sem lehet rendelni. A rendeléshez fotózd újra a szemedet.'
      : 'Ezekkel a fotókkal egyelőre semmit sem lehet rendelni. A rendeléshez fotózd újra a lent megnevezett szemeket.'),
    soonNote: 'Ez a stílus hamarosan elérhető lesz.',
    soonLookBuy: (look: string) => `${look} változat: hamarosan elérhető lesz. Válassz másik változatot vagy stílust, ha most szeretnél rendelni.`,
    soonLookNote: (look: string) => `${look} változat: hamarosan elérhető lesz.`,
    listLabel: 'Stílusok a szemeidhez',
    soon: 'Hamarosan',
    recommended: 'Ajánlott',
    reasons: {
      'reason.solo_powder.own': 'A saját színeid, porrá változtatva',
      'reason.solo_halo.own': 'A saját színeid, fénnyé változtatva',
      'reason.solo_gold.dark_brown': 'Az arany ragyogóvá teszi a sötétbarna szemeket',
      'reason.solo_radiance.grey': 'Ezüstös fény a szürke szemeknek',
      'reason.duo_collision_infinity.own': 'Két írisz, egy végtelen',
      'reason.duo_kiss_collision.own': 'Két világ, egy kitörés',
      'reason.duo_kiss_collision.dark_brown': 'Két világ, egy kitörés',
      'reason.duo_kiss_collision.grey': 'Két világ, egy kitörés',
      'reason.grp_collision.own': 'Mindenki a saját színében',
      'reason.grp_collision.dark_brown': 'Mindenki a saját színében',
      'reason.grp_collision.grey': 'Mindenki a saját színében',
    },
    lines: {
      'line.solo_clean': 'A helyreállított íriszed egyedül, tiszta fekete háttéren.',
      'line.solo_powder': 'A perem szemcsékre bomlik, a szemed saját színeiben.',
      'line.solo_universe': 'Éles íriszed ugyanannak az íriszednek a felnagyított, lágyan elmosódott képe előtt.',
      'line.solo_splash': 'A perem folyadékkoronává emelkedik.',
      'line.solo_gold': 'Finom aranygyűrű és fénykoszorú az írisz körül.',
      'line.solo_radiance': 'Finom fénysugarak a saját íriszed színeiben.',
      'line.solo_supernova': 'Csillagpor tör elő a peremből, a szemed saját színeiben.',
      'line.solo_nebula': 'Az íriszed egy csillagköd szívében ragyog.',
      'line.solo_sparks': 'Szikrák szállnak fel a peremről, a szemed saját színeiben.',
      'line.solo_halo': 'Az íriszed a saját színének fényében ragyog.',
      'line.solo_aurora': 'Sarki fény függönyei az íriszed körül.',
      'line.solo_echo': 'Az íriszed a saját visszhangjában, rostjai alagútként nyúlnak.',
      'line.solo_galaxy': 'Csillagspirálok kanyarognak az íriszed körül, a saját színeiben.',
      'line.duo_galaxy': 'Két írisz egy spirálgalaxis szívében, minden kar a saját színeiben.',
      'line.grp_galaxy': 'Egy galaxis az egész családnak, mindenkinek egy kar a saját színeiben.',
      'line.grp_powder': 'Minden írisz saját színű porrá válik, és középen összekeverednek.',
    },
    tileAlt: (name: string) => `${name} a szemeiden: kicsinyített, vízjeles előnézet`,
    tileMaking: (name: string) => `${name}: az előnézet készül`,
    tileFailed: 'Az előnézet nem készült el',
    changed: {
      eyes: (from: string, to: string, n: number) => `${from} nem választható ${n} szemhez, ezért ezt választottuk: ${to}.`,
      gate: (from: string, to: string, i: number) => `${from} stílushoz tisztább íriszre van szükség, ezért egyelőre ezt választottuk: ${to}. Fotózd újra ${az(i)} ${i}. szemet, hogy használhasd a stílust.`,
      reseal: (from: string, to: string, i: number) => `${from} használatához készítsd el újra ${az(i)} ${i}. szem előnézetét. Egyelőre ezt választottuk: ${to}.`,
      pupil: (from: string, to: string) => `${from} nem illik ehhez a pupillaformához, ezért ezt választottuk: ${to}.`,
    },
    chipRetake: 'Újra',
    chipLabel: (i: number) => `${i}. szem: újrafotózás szükséges`,
    advisory: (list: number[], total: number) => (total === 1
      ? 'Az íriszed gyűrűjében még szemhéj vagy szempilla van. Egy újrafotózás tisztább eredményt ad.'
      : `${Az(list[0] ?? 0)} ${ordList(list)} szem gyűrűjében még szemhéj vagy szempilla van. Egy újrafotózás tisztább eredményt ad.`),
    retake: {
      calm: 'A stílusok megjelenítéséhez még egy fotóra van szükségünk.',
      manual: 'Továbbra sem sikerül? Küldd el a legjobb fotóidat erre a címre: {link}. Megnézzük őket.',
      noStyles: 'Ennyi szemhez még egyetlen stílust sem tudunk mutatni. Távolíts el egy szemet, vagy írj nekünk.',
    },
    stack: 'A két íriszed színe erősen eltér, ezért az egyik a másik előtt van.',
    widePupil: 'A pupilláid tágak, ezért az íriszek összeérnek, ahelyett, hogy átfednék egymást.',
    options: {
      swap: 'Helycsere',
      rotate: 'Helyek forgatása',
      earlier: 'Előrébb',
      later: 'Hátrébb',
      earlierLabel: (i: number) => `${i}. szem előrébb helyezése az alkotáson`,
      laterLabel: (i: number) => `${i}. szem hátrébb helyezése az alkotáson`,
      centre: 'Középre',
      centreLabel: (i: number) => `${i}. szem az alkotás közepére`,
      centreNote: 'Az első szem van középen, a többi körülötte kering. Válassz fent egy szemet, és tedd középre.',
      look: 'Változat',
    },
    names: {
      // the one quiet button that opens the words on the artwork (closed until pressed, open while a word is typed)
      open: '+ Név vagy dátum hozzáadása',
      title: 'Szavak az alkotáson (nem kötelező)',
      nameFor: (i: number, total: number) => (total === 1 ? 'Név (nem kötelező)' : `${i}. szem neve`),
      date: 'Dátum (nem kötelező)',
      datePlaceholder: 'Például 2026. június 14.',
      family: 'Családnév (nem kötelező)',
      problem: {
        nameLong: (i: number, max: number) => `${Az(i)} ${i}. szem neve túl hosszú: legfeljebb ${max} betű.`,
        namesLong: (max: number) => `A nevek együtt túl hosszúak: legfeljebb ${max} betű.`,
        glyph: (chars: string) => `Az alkotás betűtípusa nem tudja megjeleníteni ezt: ${chars}. Kérjük, használj másik betűt.`,
        dateLong: (max: number) => `A dátum túl hosszú: legfeljebb ${max} karakter.`,
        familyLong: (max: number) => `A családnév túl hosszú: legfeljebb ${max} betű.`,
      },
    },
  },

  price: {
    title: 'Az alkotás ára',
    eyes: (n: number, style: string) => `${n} szem · ${style}`,
    black: (name: string, black: string, art: string) => `1 szem: ${name} stílusban ${black}, minden más stílusban ${art}.`,
    duoOffer: (two: string) => `Egy második szemmel: ${two} mindkettőért.`,
    extra: (two: string, further: string, max: number) => `Két szem ${two}, utána +${further} minden további szemért, legfeljebb ${max} szemig.`,
    // src/landing/copy.hu.ts pricing.notice, word for word
    notice: 'A rendelés hamarosan indul: az előnézeted már ma ingyenes.',
    footnote: 'Egy vízjel nélküli digitális fájlt kapnál, a hosszabbik oldalán 4096 px méretben. Az árak euróban értendők.',
    footnoteAud: 'Egy vízjel nélküli digitális fájlt kapnál, a hosszabbik oldalán 4096 px méretben. Az árak ausztrál dollárban (A$) értendők.',
    footnoteHuf: 'Egy vízjel nélküli digitális fájlt kapnál, a hosszabbik oldalán 4096 px méretben. Az árak forintban értendők.',
    footnoteUsd: 'Egy vízjel nélküli digitális fájlt kapnál, a hosszabbik oldalán 4096 px méretben. Az árak amerikai dollárban (US$) értendők.',
    demo: 'Ez egy bemutató az MI által generált mintaszemmel. Próbáld ki a saját szemeddel, hogy lásd az árat.',
    sampleNotCounted: (k: number) => (k === 1
      ? 'Az MI által generált mintaszem nem része a rendelésnek, ezért nem számoljuk bele.'
      : `${Az(k)} ${k} MI által generált mintaszem nem része a rendelésnek, ezért nem számoljuk bele.`),
  },

  buy: {
    // the label alone (see the header); the price stays in the card's head
    button: (_price: string) => CHECKOUT_LEGAL.hu.continueButton,
    waitPreview: 'Ennek a választásnak az előnézete még készül. Amint megjelenik, rendelhetsz.',
    previewFailed: 'Kérjük, előbb töltsd be ennek a választásnak az előnézetét (fent: „Próbáld újra”), hogy lásd, mit rendelsz.',
    steps: {
      sync: 'A rendelésed ellenőrzése…',
      upload: (i: number, n: number) => (n > 1 ? `Szem feltöltése: ${i}/${n}…` : 'A szemed feltöltése…'),
      arrange: 'A szemek elrendezése…',
      checkout: 'A biztonságos fizetési oldal megnyitása…',
    },
    sample: (k: number): string => (k === 1
      ? 'Az MI által generált mintaszem nem rendelhető meg. Cseréld le a saját szemedre, hogy megrendelhesd ezt az alkotást.'
      : 'Az MI által generált mintaszemek nem rendelhetők meg. Cseréld le őket valódi szemekre, hogy megrendelhesd ezt az alkotást.'),
    replaceSampleEye: (i: number) => `${i}. szem cseréje a sajátodra`,
    // api/order.py draft: an eye is accepted with its photo's work ticket (15 minutes) or its sealed preview (api/_lib/preview.py SEAL_TTL, 48 hours)
    stale: (list: number[], total: number) => (total === 1
      ? 'A fotódat több mint 2 napja készítetted. Egy fotó az elkészítése után 2 napig rendelhető meg, ezért a rendeléshez kérjük, fotózd újra.'
      : `${Az(list[0] ?? 0)} ${ordList(list)} szemet több mint 2 napja fotóztad. Egy fotó az elkészítése után 2 napig rendelhető meg, ezért a rendeléshez kérjük, fotózd újra${list.length === 1 ? '' : ' őket'}.${list.length < total ? ' A többi szem marad, ahogy van.' : ''}`),
    cancelled: 'Fizetés megszakítva. Nem történt terhelés. Az alkotásod még itt van: módosíthatod, vagy újra megrendelheted.',
    cancelledLost: 'Fizetés megszakítva. Nem történt terhelés. Ez az oldal nem tudta megőrizni az előnézetedet, ezért kérjük, készítsd el újra a fotódat.',
    close: 'Bezárás',
    errors: {
      network: 'Nem sikerült elérni a SnapEyes szolgáltatást. Kérjük, ellenőrizd az internetkapcsolatodat, és próbáld újra.',
      busy: 'A fizetési szolgáltatás nem válaszolt. Kérjük, próbáld újra egy kicsit később.',
      payments: `Nem sikerült megnyitni a fizetési oldalt. Kérjük, próbáld újra később, vagy írj nekünk: ${CONTACT_EMAIL}.`,
      too_large: 'Az egyik szemedről készült felvétel túl nagy a feltöltéshez. Kérjük, fotózd újra azt a szemet.',
      paused: `Az új rendeléseket mára szüneteltetjük: elértük a napi feltöltési korlátot. Nem történt terhelés. Kérjük, próbáld újra holnap, vagy írj nekünk: ${CONTACT_EMAIL}.`,
      too_many: `Ez a rendelés mára elérte a feltöltési korlátját (30 feltöltés, az újrafotózásokkal együtt). Nem történt terhelés. Kérjük, próbáld újra holnap, vagy írj nekünk: ${CONTACT_EMAIL}.`,
      failed: `Hiba történt a rendelésed előkészítése közben. Kérjük, próbáld újra, vagy írj nekünk: ${CONTACT_EMAIL}.`,
      closed: 'Rendelni egyelőre még nem lehet.',
      plan_changed: 'Az alkotásod éppen megváltozott, ezért újra elkészítettük az előnézetet. Nézd meg, majd nyomd meg újra a gombot.',
      unavailable: 'Ez a stílus most nem rendelhető meg a szemeidhez. Válassz másikat, vagy fotózd újra a szemet.',
      print_unavailable: 'Nyomatot most nem lehet rendelni. A digitális fájlt külön is megrendelheted.',
      print_changed: 'A nyomat ára épp most változott. Nézd meg újra, aztán nyomd meg a gombot.',
      voucher: 'Az ajándékutalványt nem sikerült beváltani: lehet, hogy már felhasználták, vagy lejárt. Ellenőrizd újra.',
    },
    namesBlocked: 'Először javítsd ki az alkotáson szereplő szavakat (lásd lent).',
    footnote: 'Digitális fájl, 4096 px, vízjel nélkül. Általában néhány perc alatt elkészül, a linket e-mailben küldjük.',
  },

  gift: {
    open: 'Van ajándékutalványom',
    label: 'Ajándékutalvány kódja',
    apply: 'Beváltás',
    checking: 'A kód ellenőrzése',
    applied: (value: string) => `Ajándékutalvány: −${value}`,
    remove: 'Eltávolítás',
    toPay: (value: string) => `Fizetendő: ${value}`,
    note: 'Az utalványt a fizetés befejezésekor váltjuk be. Ami megmarad, az utalványon marad.',
    errors: {
      format: 'Ez nem utalványkód. A kód 12 betűből és számból áll, például ABCD-EFGH-JKLM.',
      unknown: 'Ezt a kódot nem ismerjük. Ellenőrizd, kérlek.',
      used: 'Ezt az utalványt már felhasználták.',
      expired: 'Ez az utalvány lejárt.',
      currency: 'Ez az utalvány csak euróban fizetett rendelésekhez használható.',
      failed: 'Most nem tudtuk ellenőrizni a kódot. Próbáld újra.',
    },
  },

  // a névtelen visszajelzés doboz (src/try/Feedback.tsx, api/_lib/feedback.py)
  feedback: {
    title: { result: 'Hogy tetszik?', retake: 'Segített ez?' },
    hint: { result: 'Egy koppintás és, ha szeretnéd, néhány szó. Ahhoz jut el, aki ezeket a képeket készíti.', retake: 'Egy koppintás megmutatja, mi állt az utadba.' },
    chips: {
      result: { love: 'Nagyon tetszik', likeness: 'Nem hasonlít az én szememre', colour: 'A színek nem stimmelnek', style: 'Másik stílust szerettem volna', price: 'Az ár túl magas nekem', other: 'Valami más' },
      retake: { unclear: 'Nem értem, mi a baj', fine: 'Szerintem jó a fotóm', device: 'A telefonom nem tud jobbat', only: 'Ez az egyetlen fotóm', effort: 'Túl sok fáradság', other: 'Valami más' },
    },
    textLabel: 'Szeretnél hozzáfűzni valamit? (nem kötelező)',
    textHint: 'Kérjük, ne írj nevet, e-mail-címet vagy telefonszámot.',
    count: (n: number, max: number) => `${n} / ${max}`,
    send: 'Küldés',
    sending: 'Küldés folyamatban',
    thanks: 'Köszönjük. Elérte azt, aki ezeket a képeket készíti.',
    textDropped: 'Köszönjük. A válaszodat megszámoltuk, a szöveget azonban nem tartottuk meg, mert úgy tűnt, elérhetőséget vagy hivatkozást tartalmaz.',
    textLost: 'Köszönjük. A válaszod megérkezett, de a szöveget nem sikerült elmenteni.',
    failed: 'Nem sikerült elküldeni. Kérjük, próbáld újra egy pillanat múlva.',
    privacy: 'Névtelenül: nincs név, nincs e-mail. A szöveget 90 nap után töröljük.',
  },

  study: {
    title: (shot: number, photos: number) => (photos > 1 ? `Családi teszt · ${shot - photos + 1}-${shot}. fotó` : `Családi teszt · ${shot}. felvétel`),
    light: 'A felvétel fénye',
    lights: {
      window_daylight: 'Nappali fény az ablaknál', room_lamp: 'Szobalámpa', phone_torch: 'A telefon zseblámpája', someone_helped: 'Valaki segített',
    } satisfies Record<LightAnswer, string>,
    comfort: 'Mennyire volt könnyű? 1 nehéz, 5 könnyű',
    skip: 'Kihagyás',
    thanks: 'Köszönjük! Ezeket a válaszokat a következő fotóddal küldjük el.',
    pending: (shots: number[]) => `Családi teszt: ${az(shots[0] ?? 0)} ${ordList(shots)} felvételre adott válaszaidat még nem küldtük el. A következő fotóddal mennek, például amikor újabb szemet adsz hozzá. Ha most bezárod az oldalt, elvesznek.`,
  },
};
