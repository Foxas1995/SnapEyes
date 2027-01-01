// French ("fr") copy for /try: every key of src/try/copy.ts `en`, in the same structure. Polite "vous", in short plain
// sentences, and the landing page's words (src/landing/copy/fr.json): caméra arrière, caméra avant, zoom 2x, lampe de
// poche, aperçu, œuvre, restaurer, fibres, IA. A shot (one of several) is a "prise", numbered "prise 2"; where the guide
// asks for a few of them it says "photos", the word everybody knows. Decimal comma (3,7).
// Buttons are infinitives ("Importer une photo"), instructions the polite imperative ("Touchez l’iris"). No sentence
// guesses the reader's gender ("Sans aide ?", not "Seul ?").
// Grammar and typography (src/shared/fr.ts): the singular covers 0 and 1 (1 œil, 2 yeux); \u00a0 is the no-break space
// before : ; ? ! and between a number and its unit.
// The server's own sentences (quality.message, tips) come from api/analyze.py in the request's language
// (api/_lib/analyze_fr.py TEXT_FR, the twin of TEXT_LV).
// The buy button carries only "Commander et payer" (src/shared/legal.ts CHECKOUT_LEGAL.fr.continueButton),
// without the price: the card shows the price right above it. The click that binds is Stripe's pay button;
// api/_lib/pay_fr.py SUBMIT_NOTE_FR (the twin of SUBMIT_NOTE_LV) puts the statutory words right above it.
import type { BlockCopy, BlockReason, TryCopy } from './copy';
import type { LightAnswer } from './multi';
import { CONTACT_EMAIL } from '../landing/config';
import { CHECKOUT_LEGAL } from '../shared/legal';
import { TRANSPARENCY_FR } from '../landing/copy.fr';
import { caracteres, dec1Fr, lettres, photos, prises, yeux } from '../shared/fr';

/** "1", "1 et 3", "1, 2 et 4" */
const etList = (xs: number[]) => (xs.length < 2 ? String(xs[0] ?? '') : `${xs.slice(0, -1).join(', ')} et ${xs[xs.length - 1]}`);

// the capture guide's steps, word for word the same on the capture screen and in the retake cards (src/try/copy.ts)
const LIGHT = 'Lampe du téléphone allumée (dans l’appli photo\u00a0: le flash). À deux\u00a0? Éclairez l’œil de côté avec un autre téléphone. Pas de lampe d’intérieur.';
const CAMERA = 'Caméra arrière, zoom 2x, à environ 10\u00a0cm de l’œil.';
const FOCUS = 'Touchez l’iris à l’écran pour faire la mise au point.';
const STEADY = 'Tenez le téléphone sans bouger (coudes en appui) et prenez 3 à 5 photos.';
const FOCUS_STEADY = 'Touchez l’iris à l’écran pour faire la mise au point, tenez le téléphone sans bouger et prenez 3 à 5 photos.';
// the blur refusal says the camera first (the owner, 2026-11-26: a paid visitor shot ten close-ups with the front camera)
const BACK = 'Utilisez la caméra arrière, pas la caméra avant (selfie).';
const BACK_STEP = `${BACK} Zoom 2x, à environ 10\u00a0cm de l’œil.`;
// the first retake step for a dark iris: the same light, only closer to the window
const DARK_LIGHT = 'Un iris foncé demande plus de lumière\u00a0: allumez la lampe du téléphone (dans l’appli photo\u00a0: le flash), ou demandez à quelqu’un d’éclairer l’œil de côté avec un autre téléphone. Pas de lampe d’intérieur.';
// two of the capture tips, which the "too far" card repeats word for word
const TIP_MIRROR = 'Sans aide\u00a0? Un miroir montre l’écran';
const TIP_CAMERA = 'Caméra arrière, zoom 2x, à 10\u00a0cm';

export const fr: TryCopy = {
  lang: 'fr',
  meta: {
    title: 'SnapEyes Studio - La photo de votre œil devient une œuvre',
    description: 'Photographiez votre œil avec votre téléphone\u00a0: en 1 à 3\u00a0minutes, vous voyez votre propre iris restauré, dans le style de votre choix.',
  },
  switchLabel: 'Langue',
  /** One decimal, as French writes it (3,7). */
  dec1: (v: number) => dec1Fr(v),

  header: {
    study: 'Test en famille',
  },

  errors: {
    tooLarge: 'Cette photo est trop lourde. Réessayez avec une photo ordinaire.',
    timeout: 'Cela a pris trop de temps de notre côté. Réessayez.',
    notResponding: 'Le studio ne répond pas pour le moment. Réessayez dans un instant.',
    requestFailed: (status: number) => `La demande a échoué (${status})`,
    unreadable: 'Nous n’avons pas pu ouvrir cette photo. Si c’est un fichier HEIC d’un iPhone, ce navigateur ne sait pas le lire\u00a0: choisissez un JPEG ou un PNG, ou ouvrez snapeyes.com sur votre téléphone et prenez-y la photo.',
    noEyeAny: 'Nous n’avons trouvé d’œil sur aucune de ces photos.',
    noEyeShot: 'Nous n’avons pas trouvé d’œil sur cette prise.',
    noEye: 'Aucun œil trouvé',
    keepFailed: 'Vos prises n’ont pas pu être gardées. Reprenez la photo.',
  },

  capture: {
    // the first screen's heading: the second part is set in gold
    titleA: 'PHOTOGRAPHIEZ',
    titleB: ' VOTRE ŒIL.',
    lead: 'Dans 1 à 3\u00a0minutes, vous le verrez en œuvre d’art. Gratuit.',
    addTitle: (n: number) => `Ajouter l’œil ${n}`,
    addLead: 'Votre partenaire, votre enfant ou votre autre œil. Mêmes étapes qu’avant\u00a0: prenez quelques photos, nous gardons la meilleure.',
    takeTurns: 'À deux\u00a0? Photographiez-vous à tour de rôle\u00a0: une personne tient le téléphone, l’autre regarde droit devant. Puis échangez.',
    retakeTitle: (n: number) => `Reprendre la photo de l’œil ${n}`,
    retakeLead: 'Mêmes étapes qu’avant. La nouvelle prise remplacera cet œil dans l’œuvre\u00a0; d’ici là, rien ne change.',
    back: (n: number) => `Retour à votre œuvre (${yeux(n)})`,
    pairPhoto: 'Photo du téléphone',
    pairArt: 'Œuvre',
    easyTip: 'Allumez la lampe (flash). Votre propre œil ? Devant un miroir. Encore plus facile à deux.',
    easyTipLive: 'Votre propre œil ? Devant un miroir, vous voyez l’écran. Encore plus facile à deux.',
    lightAuto: 'La lampe du téléphone s’allume toute seule.',
    lightCare: 'Regardez la caméra, pas la lampe. Éteignez-la pour un jeune enfant.',
    sampleButton: 'Œil d’exemple',
    sampleLoadFailed: 'L’œil d’exemple n’a pas pu être chargé.',
    // the guide video's button and the four steps under it, one line each (copy.ts says why)
    videoPlay: 'Lire la vidéo explicative',
    videoPause: 'Mettre la vidéo en pause',
    steps: ['Dos à la fenêtre, sans reflet', TIP_CAMERA, 'Lampe du téléphone allumée, même le jour', 'Touchez l’iris à l’écran, ne bougez plus'],
    moreTips: 'Plus de conseils',
    stepsOpen: 'Œil grand ouvert. ',
    stepsOpenMore: 'Regardez droit devant et soulevez doucement la paupière du haut du bout du doigt, pour que ni paupière ni cils ne couvrent l’iris.',
    stepsShots: 'Prenez 3 à 5 photos et envoyez-les toutes.',
    stepsShotsMore: ' Tournez-vous un peu entre chaque photo. Nous les mesurons toutes et utilisons la plus nette\u00a0; lors d’un vrai test, la meilleure avait 3,7 fois plus de détails que la moins bonne.',
    cameraTip: 'Vous préférez votre appli photo\u00a0? Réglez-la sur 2x, activez le flash, puis importez la photo ici.',
    // the live camera of ?cam=1 (src/try/livecam): the hint inside the view, the torch button, the shutter's label for a screen reader
    liveHint: 'Gardez l’œil dans le cercle',
    liveLight: 'Lumière',
    liveShutter: 'Prendre la photo',
    // the live camera's burst (2026-11-26): under the hint before the tap (n is the number of pictures one tap takes), during it, and at its end
    liveBurst: (n: number) => `Nous prenons ${photos(n)}. Ne bougez pas jusqu’au signal.`,
    liveStill: 'Ne bougez pas',
    liveDone: 'Terminé',
    // the tips' second line in a tab with the live camera (?cam=1): it zooms by itself, so only the distance (closer than about 10 cm no phone focuses)
    liveStep: 'Caméra arrière, à environ 10-15\u00a0cm de l’œil',
    // the live camera's second line while the middle of the picture is too dark (it never blocks the shutter)
    liveDark: 'Trop sombre. Allumez la lampe.',
    liveCount: 'Appuyez, puis tournez le téléphone vers l’œil\u00a0: vous avez 3\u00a0secondes.',
    liveCancel: 'Annuler',
    liveAuto: 'Tournez le téléphone vers l’œil, à environ 10-15\u00a0cm. Quand l’iris est net, le téléphone bipe et prend les photos tout seul. Ne bougez pas.',
    liveWhyDark: 'Trop sombre, allez près d’une fenêtre',
    liveWhyFar: 'Rapprochez le téléphone de l’œil',
    liveWhySide: 'Tournez le téléphone droit vers l’œil',
    liveWhyNone: 'Aucun œil visible. Pour votre propre œil, un miroir vous montre l’écran',
    liveWhyBlur: 'Un peu plus loin, et ne bougez pas',
    liveOrTap: 'Ou appuyez sur le bouton',
    takePhoto: 'Photographier mon œil',
    pickShots: 'Importer une photo',
    consent: 'Garder la photo de mon œil et le résultat dans la mémoire d’entraînement de SnapEyes, pour améliorer les restaurations avec le temps. Anonyme, sans nom ni visage. Vous pouvez demander leur suppression à tout moment.',
  },

  working: {
    finding: 'Nous cherchons votre iris…',
    // the waiting screens' slideshow (src/try/Slideshow.tsx): its one line
    slidesLine: 'Voici à quoi ressemblera bientôt votre œil.',
    locating: 'Repérage de l’iris et de la pupille',
    measuringSize: 'Mesure de la taille et de la netteté',
    checking: (n: number, done: number) => `Vérification de ${photos(n)}\u00a0: ${done} sur ${n}`,
    measuringShot: (k: number, max: number) => `Mesure de la prise ${k} sur ${max}`,
    restoring: 'Nous restaurons votre iris…',
    restoringEye: (n: number) => `Nous restaurons l’œil ${n}…`,
    cut: 'Recadrage sur votre iris',
    reflections: 'Suppression des reflets',
    macro: 'Restauration macro du studio (environ 30\u00a0s)',
    composing: (n: number) => (n > 1 ? `Composition de votre œuvre avec ${yeux(n)}` : 'Composition de votre œuvre'),
    sampleCaption: 'Exemple généré par IA',
    yourIris: 'Votre iris',
    elapsed: (s: number) => `${s}\u00a0s`,
  },

  quality: {
    retake: 'Reprendre la photo',
    soft: { line: 'La photo est un peu floue\u00a0: nous allons reconstituer plus de détails.', go: 'Continuer avec cette photo' },
    notCentred: 'Cette photo n’est pas centrée sur un iris, elle ne peut donc pas être restaurée. Reprenez-la avec un seul œil qui remplit l’image.',
    blocks: {
      too_blurry: {
        title: 'Photo trop floue pour restaurer votre iris',
        reason: 'Le motif de votre propre iris ne se voit pas assez pour être restauré. Cette photo n’est donc pas utilisée.',
        error: BACK + ' ' + 'Cette photo est trop floue pour restaurer votre propre iris. Reprenez-la en suivant les étapes ci-dessous.',
        retakeLine: BACK + ' ' + 'Cette prise est trop floue pour restaurer votre propre iris. Reprenez-la en 2x, lampe du téléphone allumée\u00a0: touchez l’iris pour faire la mise au point et tenez le téléphone sans bouger.',
        thumb: 'floue',
        steps: [BACK_STEP, LIGHT, FOCUS, STEADY],
      },
      too_dark: {
        title: 'Photo trop sombre pour voir le motif de votre iris',
        reason: 'Votre iris est foncé et la lumière était trop faible pour voir son motif. Cette photo n’est donc pas utilisée.',
        error: 'Cette photo est trop sombre pour voir le motif de votre iris. Reprenez-la en suivant les étapes ci-dessous.',
        retakeLine: 'Cette prise est trop sombre pour voir le motif de votre iris. Reprenez-la avec la lampe du téléphone (le flash), ou éclairez l’œil de côté avec un autre téléphone. Pas de lampe d’intérieur.',
        thumb: 'sombre',
        steps: [DARK_LIGHT, CAMERA, FOCUS, STEADY],
      },
      pupil_too_large: {
        title: 'Pupille trop dilatée pour restaurer votre iris',
        reason: 'Votre pupille est si dilatée que l’on voit trop peu votre iris. Cette photo n’est donc pas utilisée.',
        error: 'Votre pupille est trop dilatée pour restaurer votre iris. Reprenez la photo en suivant les étapes ci-dessous.',
        retakeLine: 'Votre pupille est trop dilatée sur cette prise. Plus de lumière la resserre\u00a0: reprenez la photo avec la lampe du téléphone allumée.',
        thumb: 'pupille',
        steps: [
          'Plus de lumière resserre la pupille\u00a0: allumez la lampe du téléphone (dans l’appli photo\u00a0: le flash), ou demandez à quelqu’un d’éclairer l’œil de côté avec un autre téléphone.',
          'Allumez aussi la lumière de la pièce et attendez quelques secondes avant la photo, le temps que la pupille se resserre.',
          CAMERA,
          FOCUS_STEADY,
        ],
      },
      too_small: {
        title: 'Votre iris est trop petit sur cette photo',
        reason: 'Votre iris est si petit que son motif se voit trop peu. Cette photo n’est donc pas utilisée.',
        error: 'Votre iris est trop petit sur cette photo pour être restauré. Reprenez-la de plus près, en suivant les étapes ci-dessous.',
        retakeLine: 'Votre iris est trop petit sur cette prise. Rapprochez-vous\u00a0: caméra arrière en 2x, à environ 10\u00a0cm de l’œil, pour que l’iris occupe environ un tiers de l’image.',
        thumb: 'petit',
        steps: [
          'Rapprochez-vous\u00a0: caméra arrière, zoom 2x, à environ 10\u00a0cm de l’œil, pour que l’iris occupe environ un tiers de l’image.',
          LIGHT,
          FOCUS,
          STEADY,
        ],
      },
      // the whole face instead of one eye (api/analyze.py FAR_SHARE, 2026-11-26): only one eye, close; the zoom line and the mirror tip are the capture tips' own words
      too_far: {
        title: 'Œil trop loin. Il nous faut juste l’œil, de près',
        reason: 'Cette photo montre tout le visage\u00a0: votre iris est trop petit pour être utilisé.',
        error: 'Un seul œil dans l’image, pas tout le visage. Caméra arrière, à environ 10\u00a0cm de l’œil.',
        retakeLine: 'Un seul œil dans l’image, pas tout le visage. Caméra arrière, à environ 10\u00a0cm de l’œil.',
        thumb: 'trop loin',
        steps: ['Un seul œil dans l’image, pas tout le visage', TIP_CAMERA, TIP_MIRROR],
      },
      // a lid over part of the iris (api/analyze.py EYELID_BLOCK_PCT): the studio would have to paint iris over it. The words
      // of the capture guide's open-eye step (stepsOpen, stepsOpenMore) and of api/_lib/analyze_fr.py TEXT_FR["eyelid"]
      eyelid: {
        title: 'Votre paupière couvre une partie de l’iris',
        reason: 'Une partie de votre iris est cachée sous la paupière ou les cils. Cette photo n’est donc pas utilisée.',
        error: 'Votre paupière couvre une partie de l’iris sur cette photo. Reprenez-la en suivant les étapes ci-dessous.',
        retakeLine: 'Votre paupière couvre une partie de l’iris sur cette prise. Regardez droit dans l’objectif, ouvrez grand l’œil et soulevez doucement la paupière du haut du bout du doigt.',
        thumb: 'paupière',
        steps: [
          'Regardez droit dans l’objectif, pas de biais\u00a0: si le regard part sur le côté, la paupière du haut glisse sur l’iris.',
          'Ouvrez grand l’œil et soulevez doucement la paupière du haut du bout du doigt, pour que ni peau, ni cils, ni mascara ne couvrent l’iris.',
          CAMERA,
          FOCUS_STEADY,
        ],
      },
    } satisfies Record<BlockReason, BlockCopy>,
    // a reason this page does not know yet: neutral on purpose, it names no cause the server did not name
    blockedOther: {
      title: 'Pas assez de détails pour restaurer votre iris',
      reason: 'Le motif de votre propre iris ne se voit pas assez pour être restauré. Cette photo n’est donc pas utilisée.',
      error: 'Votre propre iris ne se voit pas assez sur cette photo pour être restauré. Reprenez-la en suivant les étapes ci-dessous.',
      retakeLine: 'Votre propre iris ne se voit pas assez sur cette prise pour être restauré. Faites-en une autre en suivant le guide.',
      thumb: 'à refaire',
      steps: [LIGHT, CAMERA, FOCUS, STEADY],
    } satisfies BlockCopy,
    guideTitle: 'Pour la nouvelle photo',
    noneUsable: (n: number) => (n === 1
      ? 'Nous avons vérifié la photo\u00a0: elle ne peut pas servir.'
      : n === 2
        ? 'Nous avons vérifié les deux photos\u00a0: aucune ne peut servir.'
        : `Nous avons vérifié les ${photos(n)}\u00a0: aucune ne peut servir.`),
    shotUnusable: 'Cette prise ne peut pas servir. Faites-en une autre avec les conseils ci-dessus.',
    shotsUnusable: 'Aucune de ces prises ne peut servir pour l’instant. Faites-en une autre avec les conseils ci-dessus.',
    fullUnusable: (max: number) => `Aucune de ces ${prises(max)} ne peut servir. Faites-en une autre pour commencer une nouvelle série.`,
    detectedIris: 'Iris détecté',
    pupilNote: 'Un reflet sur la pupille ne gêne pas\u00a0: nous la refaisons en noir pur.',
    lampFallback: 'La lampe teinte le blanc de votre œil\u00a0: les couleurs peuvent paraître plus chaudes qu’en réalité.',
    closer: 'Rapprochez-vous ou zoomez pour que l’iris occupe plus de place dans l’image.',
  },

  // the camera shot collector
  collector: {
    header: (n: number, max: number) => `Prise ${n} sur ${max}`,
    shotAlt: (n: number) => `Prise ${n}`,
    // best follows the article in every sentence below ("la prise 2")
    bestLabel: (k: number, d?: number) => `prise ${k}${d !== undefined ? ` (détail ${d})` : ''}`,
    full: (max: number, best: string) => `Cela fait ${prises(max)}. Nous utiliserons la meilleure, la ${best}.`,
    more: (left: number) => `Vous pouvez encore faire ${prises(left)}. Nous les mesurons toutes et gardons la meilleure.`,
    sharpEnough: 'Celle-ci est assez nette.',
    bestSoFar: 'C’est votre meilleure prise jusqu’ici.',
    lampSkipped: (n: number, best: string) => `La lampe a teinté la prise ${n}\u00a0: nous utiliserons la ${best}, la meilleure aux vraies couleurs.`,
    bestIs: (best: string) => `La meilleure jusqu’ici est la ${best}. C’est elle que nous utiliserons.`,
    lastFailed: (note: string) => `La dernière prise ne peut pas servir\u00a0: ${note} Votre meilleure prise est gardée.`,
    takeAnother: 'Nouvelle prise',
    useBest: 'Utiliser la meilleure',
    useThis: 'Utiliser cette prise',
    startOver: 'Recommencer',
  },

  result: {
    beforeAfter: 'Avant / après',
    eyes: 'Les yeux de cette œuvre',
    eyeLabel: (i: number) => `Œil ${i}`,
    sampleLabel: 'Exemple généré par IA',
    yourPhoto: 'Votre photo',
    samplePhoto: 'Exemple généré par IA',
    after: 'Macro du studio',
    sliderBefore: 'Votre photo',
    sliderAfter: 'Iris restauré',
    sliderLabel: 'Comparer votre photo et l’iris restauré',
    sliderValue: 'photo à {n} pour cent',
    // announced once, by a polite live region, when the studio has made the preview (release review, perf-a11y M3)
    previewReady: 'Votre aperçu est prêt. Choisissez un style ci-dessous.',
    // src/landing/copy.fr.ts TRANSPARENCY_FR, word for word. Shown for a real eye only.
    transparency: TRANSPARENCY_FR,
    // src/shared/aiMaterial.ts AI_MATERIAL_PAGE.fr, word for word as the landing's FAQ answer (src/landing/copy/fr.json)
    aiMaterial: 'Dans certains styles, la poudre, le liquide, la flamme ou la poussière autour de votre iris sont une matière créée par IA, issue d’une bibliothèque commune\u00a0: l’œuvre d’un autre client peut donc contenir le même élément. Votre iris garde les couleurs, le motif et la disposition de votre photo\u00a0; les fibres les plus fines sont restaurées par IA, comme indiqué plus haut.',
    sampleNote: 'Cet œil est l’exemple généré par IA, pas une vraie photo. Pour votre œil, les couleurs viennent de votre photo.',
    colourOff: 'Les couleurs peuvent différer un peu de votre œil. Les plus fidèles s’obtiennent avec la lampe du téléphone ou à la lumière du jour. Si le résultat vous plaît, continuez.',
    pupilWide: 'Plus de lumière resserre la pupille et dévoile davantage votre iris.',
    pupilLarge: 'Votre pupille est grande\u00a0: avec la lampe du téléphone, elle se resserre et le motif de votre iris se voit mieux.',
    weakPhoto: 'On voit peu le motif de votre iris sur cette photo, nous en avons donc reconstitué une partie. Avec la lampe du téléphone allumée, l’œuvre ressemblera davantage à votre œil.',
    how: 'Comment ça marche',
    did: {
      title: 'Ce que nous avons fait',
      glare: 'Reflets supprimés.',
      sharp: 'Netteté et fibres fines renforcées.',
      colour: 'Lumière équilibrée.',
      lid: 'Votre propre iris prolongé sous la paupière.',
      nothing: 'Rien n’est peint par-dessus\u00a0: ni nouvelles couleurs, ni motif d’un autre œil.',
      quality: (crop: number) => `L’appareil photo de votre téléphone prend la photo en pleine qualité. Nous y découpons un gros plan de votre œil (${crop}\u00a0px au maximum), que nous restaurons\u00a0; un fichier en pleine taille, 4096\u00a0px, serait dessiné à partir de cette restauration, pas étiré à partir de votre photo.`,
    },
    retakeEye: (i: number) => `Reprendre la photo de l’œil ${i}`,
    retakeOnly: 'Reprendre la photo de cet œil',
    replaceSample: 'Utiliser mon œil à la place',
    removed: (i: number) => `Œil ${i} retiré.`,
    undo: 'Annuler',
    sampleArtwork: 'Œuvre d’exemple',
    sampleBadge: 'Exemple généré par IA',
    // baked into the preview image itself (the engine's caption title, at most 40 characters: this is 21; Cinzel has é)
    sampleTitle: 'Exemple généré par IA',
    sampleArtworkNote: 'Créée uniquement à partir de l’œil d’exemple généré par IA, pas d’une vraie photo.',
    mixedArtworkNote: 'Cette œuvre contient l’œil d’exemple généré par IA, qui n’est pas une vraie photo.',
    upscaled: 'Petite photo\u00a0: agrandie avant la restauration.',
    badgeMacro: 'Macro du studio',
    badgeFallback: 'Simple agrandissement fidèle',
    artwork: 'Votre œuvre',
    composing: 'Composition…',
    wallLine: 'Vous pourrez commander un tirage dès réception du fichier.',
    composeFailed: 'Nous n’avons pas pu créer cet aperçu.',
    previewReduced: 'Aperçu réduit, avec filigrane.',
    previewFile: (square: boolean): string => (square
      ? 'Votre fichier\u00a0: 4096\u00a0px, assez net pour un tirage jusqu’à 60 x 60\u00a0cm.'
      : 'Votre fichier\u00a0: 4096\u00a0px sur le côté le plus long, assez net pour un tirage jusqu’à 60\u00a0cm de ce côté.'),
    retry: 'Réessayer',
    layout: 'Disposition',
    style: 'Style',
    save: 'Enregistrer l’aperçu',
    // the saved preview's file name (ASCII, as the English and German ones); a sample preview says so in its name too
    fileName: (style: string, n: number, sample: boolean) => `snapeyes-apercu-${style}-${n}-${n === 1 ? 'oeil' : 'yeux'}${sample ? '-exemple-genere-par-ia' : ''}.jpg`,
    addSecond: 'Ajouter un deuxième œil',
    addAnother: 'Ajouter un autre œil',
    addHint: (left: number) => `Partenaire, enfant ou votre autre œil. Il reste de la place pour ${yeux(left)} dans cette œuvre.`,
    full: (max: number) => `Cela fait ${yeux(max)}, le maximum pour une œuvre.`,
    quota: (left: number, max: number) => `Aperçus gratuits aujourd’hui\u00a0: il en reste ${left} sur ${max}.`,
    remove: (i: number) => `Retirer l’œil ${i}`,
    startOver: 'Recommencer',
    confirmStartOver: (n: number) => (n === 1 ? 'Supprimer cet œil et recommencer\u00a0?' : `Supprimer les ${yeux(n)} et recommencer\u00a0?`),
    stored: 'Gardé dans la mémoire d’entraînement',

    reveal: {
      photo: 'Votre photo',
      iris: 'Votre iris',
      slider: 'Comparer votre photo et votre iris restauré',
      valueText: 'photo à {n} pour cent',
      promise: 'Nous ne recolorons jamais votre iris et ne le remplaçons jamais par un autre œil.',
      softTip: 'Votre photo est petite, sa moitié paraît donc floue. Rapprochez-vous ou utilisez le zoom 2x pour une comparaison plus nette.',
    },
  },

  // the style picker (src/try/picker.ts)
  picker: {
    groups: { one: 'En solo', two: 'En duo', family: 'En famille' },
    groupIntro: {
      one: 'Si vous le souhaitez, choisissez un effet ci-dessous.',
      two: 'En couple\u00a0: deux iris qui se rencontrent.',
      family: 'En famille\u00a0: chaque iris garde sa propre couleur.',
    },
    groupSoon: 'Aperçu gratuit dès maintenant. Pour ce groupe, commande bientôt possible.',
    countSoon: (n: number) => `Pour ${yeux(n)}, commande bientôt possible.`,
    soonBuy: 'Ce style arrive bientôt. Choisissez-en un autre pour commander maintenant.',
    retakeBuy: (total: number): string => (total === 1
      ? 'Cette photo ne permet pas encore de commander. Pour commander, reprenez la photo de votre œil.'
      : 'Ces photos ne permettent pas encore de commander. Pour commander, reprenez les photos des yeux ci-dessous.'),
    soonNote: 'Ce style arrive bientôt.',
    soonLookBuy: (look: string) => `La variante ${look} arrive bientôt. Choisissez une autre variante ou un autre style pour commander maintenant.`,
    soonLookNote: (look: string) => `La variante ${look} arrive bientôt.`,
    listLabel: 'Styles pour vos yeux',
    soon: 'Bientôt',
    recommended: 'Recommandé',
    reasons: {
      'reason.solo_powder.own': 'Vos propres couleurs, devenues poudre',
      'reason.solo_halo.own': 'Vos propres couleurs, devenues lumière',
      'reason.solo_gold.dark_brown': 'L’or illumine les yeux marron foncé',
      'reason.solo_radiance.grey': 'Une lumière argentée pour les yeux gris',
      'reason.duo_collision_infinity.own': 'Deux iris, un seul infini',
      'reason.duo_kiss_collision.own': 'Deux mondes, une même explosion',
      'reason.duo_kiss_collision.dark_brown': 'Deux mondes, une même explosion',
      'reason.duo_kiss_collision.grey': 'Deux mondes, une même explosion',
      'reason.grp_collision.own': 'Chacun dans sa propre couleur',
      'reason.grp_collision.dark_brown': 'Chacun dans sa propre couleur',
      'reason.grp_collision.grey': 'Chacun dans sa propre couleur',
    },
    // the landing's words for the same styles (src/landing/copy/fr.json styles.items)
    lines: {
      'line.solo_clean': 'Votre iris restauré, seul sur un noir pur.',
      'line.solo_powder': 'Le bord se disperse en grains aux couleurs de votre œil.',
      'line.solo_universe': 'Votre iris bien net devant le même iris, agrandi et légèrement flou.',
      'line.solo_splash': 'Le bord se soulève en couronne liquide.',
      'line.solo_gold': 'Un fin anneau d’or et un halo autour de l’iris.',
      'line.solo_radiance': 'De fins rayons de lumière aux couleurs de votre iris.',
      'line.solo_supernova': 'De la poussière d’étoiles jaillit du bord, aux couleurs de votre œil.',
      'line.solo_nebula': 'Votre iris brille au cœur d’une nébuleuse.',
      'line.solo_sparks': 'Des étincelles s’envolent du bord, aux couleurs de votre œil.',
      'line.solo_halo': 'Votre iris, éclairé par-derrière dans sa propre couleur.',
      'line.solo_aurora': 'Des voiles d’aurore boréale autour de votre iris.',
      'line.solo_echo': 'Votre iris dans son propre écho, les fibres étirées comme un tunnel.',
      'line.solo_galaxy': 'Des spirales d’étoiles partent de votre iris, à ses couleurs.',
      'line.duo_galaxy': 'Deux iris au cœur d’une galaxie spirale, chaque bras à ses propres couleurs.',
      'line.grp_galaxy': 'Une galaxie pour toute la famille, un bras aux couleurs de chacun.',
      'line.grp_powder': 'Chaque iris devient poussière à ses couleurs, et elles se mêlent au centre.',
    },
    tileAlt: (name: string) => `${name} avec vos yeux\u00a0: aperçu réduit avec filigrane`,
    tileMaking: (name: string) => `${name}\u00a0: l’aperçu est en cours de création`,
    tileFailed: 'Aperçu non créé',
    changed: {
      eyes: (from: string, to: string, n: number) => `${from} n’est pas proposé pour ${yeux(n)}\u00a0: nous avons choisi ${to}.`,
      gate: (from: string, to: string, i: number) => `${from} demande un iris plus dégagé\u00a0: nous avons choisi ${to} pour l’instant. Reprenez la photo de l’œil ${i} pour utiliser ${from}.`,
      reseal: (from: string, to: string, i: number) => `Pour utiliser ${from}, refaites l’aperçu de l’œil ${i}. Pour l’instant, nous avons choisi ${to}.`,
      pupil: (from: string, to: string) => `${from} ne convient pas à cette forme de pupille\u00a0: nous avons choisi ${to}.`,
    },
    chipRetake: 'À refaire',
    chipLabel: (i: number) => `Œil ${i}\u00a0: photo à refaire`,
    advisory: (list: number[], total: number) => (total === 1
      ? 'Une paupière ou un cil couvre encore un bord de votre iris. Reprenez la photo pour un résultat plus propre.'
      : `${list.length === 1 ? `Œil ${list[0]}` : `Yeux ${etList(list)}`}\u00a0: une paupière ou un cil couvre encore un bord de l’iris. Reprenez la photo pour un résultat plus propre.`),
    retake: {
      calm: 'Pour montrer les styles, il nous faut encore une photo.',
      manual: 'Toujours pas de bonne photo\u00a0? Envoyez vos meilleures photos à {link}, nous les regarderons.',
      noStyles: 'Aucun style n’est encore possible pour ce nombre d’yeux. Retirez un œil ou écrivez-nous.',
    },
    stack: 'Vos deux iris ont des couleurs très différentes\u00a0: l’un est donc placé devant l’autre.',
    widePupil: 'Vos pupilles sont dilatées\u00a0: les iris se touchent au lieu de se chevaucher.',
    options: {
      swap: 'Échanger les places',
      rotate: 'Faire tourner les places',
      earlier: 'Avancer',
      later: 'Reculer',
      earlierLabel: (i: number) => `Avancer l’œil ${i} dans l’œuvre`,
      laterLabel: (i: number) => `Reculer l’œil ${i} dans l’œuvre`,
      centre: 'Mettre au centre',
      centreLabel: (i: number) => `Mettre l’œil ${i} au centre de l’œuvre`,
      centreNote: 'Le premier œil est au centre, les autres autour de lui. Choisissez un œil ci-dessus et mettez-le au centre.',
      look: 'Variante',
    },
    names: {
      // the one quiet button that opens the words on the artwork (closed until pressed, open while a word is typed)
      open: '+ Ajouter un prénom, une date',
      title: 'Mots sur l’œuvre (facultatif)',
      nameFor: (i: number, total: number) => (total === 1 ? 'Prénom (facultatif)' : `Prénom pour l’œil ${i}`),
      date: 'Date (facultatif)',
      datePlaceholder: 'Par exemple 14 juin 2026',
      family: 'Nom de famille (facultatif)',
      problem: {
        nameLong: (i: number, max: number) => `Le prénom pour l’œil ${i} est trop long\u00a0: ${lettres(max)} au maximum.`,
        namesLong: (max: number) => `Les prénoms sont trop longs ensemble\u00a0: ${lettres(max)} au maximum.`,
        glyph: (chars: string) => `L’œuvre ne peut pas afficher ${chars}. Utilisez une autre lettre.`,
        dateLong: (max: number) => `La date est trop longue\u00a0: ${caracteres(max)} au maximum.`,
        familyLong: (max: number) => `Le nom de famille est trop long\u00a0: ${lettres(max)} au maximum.`,
      },
    },
  },

  price: {
    title: 'Prix de cette œuvre',
    eyes: (n: number, style: string) => `${yeux(n)} · ${style}`,
    black: (name: string, black: string, art: string) => `1 œil\u00a0: ${black} pour ${name}, ${art} pour tout autre style.`,
    duoOffer: (two: string) => `Ajoutez un deuxième œil\u00a0: ${two} pour les deux.`,
    extra: (two: string, further: string, max: number) => `Deux yeux ${two}, puis +${further} par œil supplémentaire, jusqu’à ${yeux(max)}.`,
    // the landing's pricing.notice (src/landing/copy/fr.json), then the same second half as in English
    notice: 'Les commandes ouvrent bientôt - votre aperçu est gratuit aujourd’hui.',
    footnote: 'Vous recevriez un fichier numérique sans filigrane, 4096\u00a0px sur le côté le plus long. Prix en euros.',
    footnoteAud: 'Vous recevriez un fichier numérique sans filigrane, 4096\u00a0px sur le côté le plus long. Prix en dollars australiens (A$).',
    footnoteHuf: 'Vous recevriez un fichier numérique sans filigrane, 4096\u00a0px sur le côté le plus long. Prix en forints hongrois (Ft).',
    footnoteUsd: 'Vous recevriez un fichier numérique sans filigrane, 4096\u00a0px sur le côté le plus long. Prix en dollars américains (US$).',
    demo: 'Démonstration avec l’œil d’exemple généré par IA. Essayez avec votre œil pour voir votre prix.',
    sampleNotCounted: (k: number) => (k === 1
      ? 'L’œil d’exemple généré par IA ne se commande pas\u00a0: il n’est donc pas compté.'
      : `Les ${k} yeux d’exemple générés par IA ne se commandent pas\u00a0: ils ne sont donc pas comptés.`),
  },

  // ordering from the result screen. The waiver and the links under it are src/shared/legal.ts CHECKOUT_LEGAL.fr, word
  // for word the text the server records (api/_lib/pay.py CONSENT_TEXT["fr"]).
  buy: {
    // the label alone (see the header); the price stays in the card's head
    button: (_price: string) => CHECKOUT_LEGAL.fr.continueButton,
    waitPreview: 'L’aperçu de ce choix est en cours de création. Vous pourrez commander dès que vous le verrez.',
    previewFailed: 'Chargez d’abord l’aperçu de ce choix («\u00a0Réessayer\u00a0» plus haut), pour voir ce que vous commandez.',
    steps: {
      sync: 'Vérification de votre commande…',
      upload: (i: number, n: number) => (n > 1 ? `Envoi de l’œil ${i} sur ${n}…` : 'Envoi de votre œil…'),
      arrange: 'Mise en place de votre œuvre…',
      checkout: 'Ouverture de la page de paiement sécurisée…',
    },
    // the card shows its own replace button(s) right under this line, so the line names none
    sample: (k: number): string => (k === 1
      ? 'L’œil d’exemple généré par IA ne peut pas être commandé. Remplacez-le par votre œil pour commander cette œuvre.'
      : 'Les yeux d’exemple générés par IA ne peuvent pas être commandés. Remplacez-les par vos yeux pour commander cette œuvre.'),
    replaceSampleEye: (i: number) => `Remplacer l’œil ${i} par le mien`,
    // api/order.py draft: an eye is accepted with its photo's work ticket (15 minutes) or its sealed preview (api/_lib/preview.py SEAL_TTL, 48 hours)
    stale: (list: number[], total: number) => (total === 1
      ? 'Votre photo a plus de 2\u00a0jours. La commande est possible dans les 2\u00a0jours qui suivent la photo\u00a0: reprenez-la pour commander.'
      : `${list.length === 1 ? `La photo de l’œil ${list[0]} a` : `Les photos des yeux ${etList(list)} ont`} plus de 2\u00a0jours. La commande est possible dans les 2\u00a0jours qui suivent la photo\u00a0: reprenez-${list.length === 1 ? 'la' : 'les'} pour commander.${total - list.length === 1 ? ' L’autre œil reste tel quel.' : list.length < total ? ' Les autres yeux restent tels quels.' : ''}`),
    cancelled: 'Paiement annulé. Rien n’a été débité. Votre œuvre est toujours là\u00a0: vous pouvez la modifier ou la commander.',
    cancelledLost: 'Paiement annulé. Rien n’a été débité. Cette page n’a pas pu garder votre aperçu\u00a0: reprenez votre photo.',
    close: 'Fermer',
    errors: {
      network: 'Nous n’arrivons pas à joindre SnapEyes. Vérifiez votre connexion internet et réessayez.',
      busy: 'Le service de paiement n’a pas répondu. Réessayez dans un instant.',
      payments: `Nous n’avons pas pu ouvrir la page de paiement. Réessayez plus tard ou écrivez à ${CONTACT_EMAIL}.`,
      too_large: 'La photo d’un de vos yeux est trop lourde pour être envoyée. Reprenez la photo de cet œil.',
      // api/order.py draft: 503 uploads_paused and 429 too_many_uploads, both until the next day (UTC)
      paused: `Pas de nouvelle commande possible aujourd’hui\u00a0: la limite d’envois du jour est atteinte. Rien n’a été débité. Réessayez demain ou écrivez à ${CONTACT_EMAIL}.`,
      too_many: `Cette commande a atteint sa limite d’envois du jour (30 envois, photos reprises comprises). Rien n’a été débité. Réessayez demain ou écrivez à ${CONTACT_EMAIL}.`,
      failed: `Un problème est survenu pendant la préparation de votre commande. Réessayez ou écrivez à ${CONTACT_EMAIL}.`,
      closed: 'Les commandes ne sont pas encore ouvertes.',
      plan_changed: 'Votre œuvre vient de changer\u00a0: nous avons refait l’aperçu. Regardez-le, puis appuyez de nouveau sur le bouton.',
      unavailable: 'Ce style ne peut pas être commandé pour vos yeux en ce moment. Choisissez-en un autre ou reprenez la photo de l’œil.',
      print_unavailable: 'Les tirages ne peuvent pas être commandés en ce moment. Vous pouvez commander le fichier numérique seul.',
      print_changed: 'Le prix du tirage vient de changer. Vérifiez-le, puis appuyez sur le bouton.',
      voucher: 'Votre carte cadeau n’a pas pu être utilisée\u00a0: elle a peut-être déjà servi ou expiré. Vérifiez-la.',
    },
    namesBlocked: 'Corrigez d’abord les mots sur l’œuvre (voir plus bas).',
    footnote: 'Fichier numérique, 4096\u00a0px, sans filigrane. En général prêt en quelques minutes\u00a0; le lien vous arrive par e-mail.',
  },

  gift: {
    open: 'J’ai une carte cadeau',
    label: 'Code de la carte cadeau',
    apply: 'Utiliser',
    checking: 'Vérification du code',
    applied: (value: string) => `Carte cadeau\u00a0: −${value}`,
    remove: 'Retirer',
    toPay: (value: string) => `À payer\u00a0: ${value}`,
    note: 'La carte est utilisée quand vous terminez le paiement. Ce qui reste est conservé sur la carte.',
    errors: {
      format: 'Ce n’est pas un code de carte cadeau. Un code a 12 lettres et chiffres, par exemple ABCD-EFGH-JKLM.',
      unknown: 'Nous ne connaissons pas ce code. Vérifiez-le.',
      used: 'Cette carte cadeau a déjà été utilisée.',
      expired: 'Cette carte cadeau a expiré.',
      currency: 'Cette carte cadeau ne vaut que pour les commandes en euros.',
      failed: 'Nous n’avons pas pu vérifier le code. Réessayez.',
    },
  },

  // the anonymous feedback box (src/try/Feedback.tsx, api/_lib/feedback.py)
  feedback: {
    title: { result: 'Qu’en pensez-vous\u00a0?', retake: 'Était-ce utile\u00a0?' },
    hint: { result: 'Un appui suffit, avec quelques mots si vous voulez. Votre avis va à la personne qui crée ces œuvres.', retake: 'Un appui nous dit ce qui a posé problème.' },
    chips: {
      result: { love: 'J’adore', likeness: 'Cela ne ressemble pas à mon œil', colour: 'Les couleurs ne sont pas justes', style: 'Je voulais un autre style', price: 'Le prix est trop élevé', other: 'Autre chose' },
      retake: { unclear: 'Je ne comprends pas le problème', fine: 'Je trouve ma photo correcte', device: 'Mon téléphone ne fait pas mieux', only: 'C’est la seule photo que j’ai', effort: 'C’est trop d’efforts', other: 'Autre chose' },
    },
    textLabel: 'Quelque chose à ajouter\u00a0? (facultatif)',
    textHint: 'N’écrivez pas de nom, d’adresse e-mail ni de numéro de téléphone.',
    count: (n: number, max: number) => `${n} sur ${max}`,
    send: 'Envoyer',
    sending: 'Envoi en cours',
    thanks: 'Merci. La personne qui crée ces œuvres a reçu votre avis.',
    textDropped: 'Merci. Nous avons compté votre réponse, mais pas gardé le texte\u00a0: il semblait contenir des coordonnées ou un lien.',
    textLost: 'Merci. Votre réponse est arrivée, mais le texte n’a pas pu être enregistré.',
    failed: 'L’envoi a échoué. Réessayez dans un instant.',
    privacy: 'Anonyme\u00a0: ni nom, ni e-mail. Un texte est supprimé après 90\u00a0jours.',
  },

  study: {
    title: (shot: number, photosN: number) => (photosN > 1 ? `Test en famille · photos ${shot - photosN + 1}-${shot}` : `Test en famille · prise ${shot}`),
    light: 'Lumière de cette prise',
    lights: {
      window_daylight: 'Lumière du jour, fenêtre', room_lamp: 'Lampe d’intérieur', phone_torch: 'Lumière du téléphone', someone_helped: 'Avec de l’aide',
    } satisfies Record<LightAnswer, string>,
    comfort: 'Était-ce facile\u00a0? 1 difficile, 5 facile',
    skip: 'Passer',
    // the engine logs the answers only with an analyze request, so they wait for the next photo
    thanks: 'Merci. Ces réponses partiront avec votre prochaine photo.',
    pending: (shots: number[]) => `Test en famille\u00a0: vos réponses sur ${shots.length === 1 ? `la prise ${shots[0]}` : `les prises ${shots.join(', ')}`} ne sont pas encore envoyées. Elles partiront avec votre prochaine photo, par exemple quand vous ajouterez un autre œil. Si vous fermez la page maintenant, elles seront perdues.`,
  },
};
