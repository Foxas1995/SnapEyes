// Every string /try shows, in English, German (formal "Sie", the landing page's words: src/landing/copy.ts),
// Lithuanian (./copy.lt.ts), Hungarian (./copy.hu.ts), Croatian (./copy.hr.ts), Finnish (./copy.fi.ts), Estonian (./copy.et.ts), Latvian (./copy.lv.ts) and French (./copy.fr.ts), in one place. T is the copy of the page's current language: TryApp sets it with setCopyLang() before it
// renders, and again when the visitor switches, so every component and helper reads T at render time.
// The server's own sentences (quality.message, tips, errors) come in the language the request asked for
// (the "lang" field every request carries).
import type { LightAnswer } from './multi';
import type { Lang } from './lang';
import { CONTACT_EMAIL } from '../landing/config';
import { CHECKOUT_LEGAL } from '../shared/legal';
import { layoutName } from '../shared/layouts';
import { lt } from './copy.lt';
import { hu } from './copy.hu';
import { hr } from './copy.hr';
import { fi } from './copy.fi';
import { et } from './copy.et';
import { lv } from './copy.lv';
import { fr } from './copy.fr';

/** The reasons api/analyze.py gives for blocking a shot (quality.block_reason). A blocked shot gets no work
 *  ticket, so the page offers only a retake. */
export type BlockReason = 'too_blurry' | 'too_dark' | 'pupil_too_large' | 'too_small' | 'eyelid' | 'too_far';

/** What the page says about a blocked shot (no verdict pill any more, the owner, 2026-10-22: the retake card's title says why). title: the retake
 *  card's heading; reason: why, in one line, on the single-photo card (the steps follow in the retake card, so the server's own message,
 *  which lists them too, is not shown next to them); error: when the studio is asked for it anyway; retakeLine:
 *  one self-contained line for a shot collector whose best shot is still usable (no retake card there), used
 *  only when the server sends no message; thumb: under its thumbnail instead of its number; steps: the
 *  retake card's list. */
export interface BlockCopy { title: string; reason: string; error: string; retakeLine: string; thumb: string; steps: string[] }

// ---------------------------------------------------------------------------------------------------- English

const eyes = (n: number) => `${n} ${n === 1 ? 'eye' : 'eyes'}`;
// "1", "1 and 3", "1, 2 and 4"
const andList = (xs: number[], and: string) => (xs.length < 2 ? String(xs[0] ?? '') : `${xs.slice(0, -1).join(', ')} ${and} ${xs[xs.length - 1]}`);

// The capture guide's steps, word for word the same on the capture screen and in the retake guide of a shot the
// engine blocked, so "Retake" never leads to advice that contradicts the screen it came from. Daylight from the
// side: straight-on light washes over the iris (04 in the test set), and a warm room lamp tints it (api/analyze.py
// LAMP_MESSAGE). A torch held from the side is as good as a window (the owner, 2026-10-22: his 2021 studio lit irises that way),
// so the light lines offer both and refuse only the room lamp and the flash.
const LIGHT = 'Phone light on (in the camera app: flash on). Two people? Light the eye from the side with a second phone. No room lamp.';
const CAMERA = 'Back camera at 2x zoom, about 10 cm from the eye.';
const FOCUS = 'Tap the iris on the screen so the camera focuses on it.';
const STEADY = 'Hold the phone steady (rest your elbows on something) and take 3-5 shots.';
// the blur refusal says the camera first (the owner, 2026-11-26: a paid visitor shot ten close-ups with the front camera)
const BACK = 'Use the back camera, not the front (selfie) one.';
const BACK_STEP = `${BACK} At 2x zoom, about 10 cm from the eye.`;
// the first retake step for a dark iris: the same light as LIGHT, only closer to the window, since more light is
// what brings a dark iris's pattern out (api/analyze.py DARK_IRIS_TIP)
const DARK_LIGHT = 'More light brings out a dark iris: turn the phone light on (in the camera app: flash on), or have someone light the eye from the side with a second phone. No room lamp.';

const en = {
  lang: 'en' as Lang,
  meta: {
    title: 'SnapEyes Studio - Turn your eye photo into iris art',
    description: 'Take a photo of your eye with your phone and see your own iris restored and set in the style you choose in 1 to 3 minutes.',
  },
  switchLabel: 'Language',
  /** One decimal, as this language writes it (3.7 / 3,7). */
  dec1: (v: number) => v.toFixed(1),

  header: {
    study: 'Family test',
  },

  errors: {
    tooLarge: 'That photo is too large. Try again with a normal camera photo.',
    timeout: 'That took too long on our side. Please try again.',
    notResponding: 'The studio is not responding right now. Please try again in a moment.',
    requestFailed: (status: number) => `Request failed (${status})`,
    unreadable: 'We could not open this photo. If it is a HEIC file from an iPhone, this browser cannot read it: please choose a JPEG or PNG, or open snapeyes.com on your phone and take the photo there.',
    noEyeAny: 'We could not find an eye in any of those photos.',
    noEyeShot: 'We could not find an eye in that shot.',
    noEye: 'No eye found',
    keepFailed: 'Something went wrong keeping your shots. Please take the photo again.',
  },

  capture: {
    // the first screen's heading: the second part is set in gold. Calm and short (the owner, 2026-10-20: a page that has to say "for real" makes people read the opposite)
    titleA: 'PHOTOGRAPH',
    titleB: ' YOUR EYE.',
    lead: 'In 1 to 3 minutes you will see it turned into art. Free.',
    addTitle: (n: number) => `Add eye ${n}`,
    addLead: 'Your partner, your child, or your other eye. Same steps as before: take a few shots and we keep the best one.',
    // a couple with one phone: the back camera cannot be aimed at your own eye while you watch the screen
    takeTurns: 'Photographing each other? Take turns: one holds the phone, the other looks straight ahead. Then swap.',
    retakeTitle: (n: number) => `Retake eye ${n}`,
    retakeLead: 'Same steps as before. Your new shot replaces this eye on the artwork; until then it stays as it is.',
    back: (n: number) => `Back to your artwork (${eyes(n)})`,
    // the first screen's picture pair (src/shared/EyePair.tsx): the phone photo and the artwork made from it
    pairPhoto: 'Phone photo',
    pairArt: 'Artwork',
    // the one big tip above the gold button, for everybody, beside a still of the guide video's two people (2026-12-10)
    easyTip: 'Phone light (flash) on. Your own eye: stand at a mirror. Even easier with two people.',
    easyTipLive: 'Your own eye? Stand at a mirror, it shows you the screen. Even easier with two people.',
    lightAuto: 'The phone light comes on by itself.',
    lightCare: 'Look at the camera, not into the light. Switch it off for small children.',
    sampleButton: 'Sample eye',
    sampleLoadFailed: 'The sample eye could not be loaded.',
    // the two words of the guide video's one button (src/shared/GuideVideo.tsx): the video itself is decorative, the steps below say the same
    videoPlay: 'Play the guide video',
    videoPause: 'Pause the guide video',
    // the capture guide under the video: four steps, one line each, numbered by the list (2026-10-22: the video shows them; the retake guide keeps the
    // full sentences, LIGHT, CAMERA, FOCUS and STEADY, and says nothing these lines contradict)
    steps: ['Turn away from windows, they reflect', 'Back camera, 2x zoom, 10 cm away', 'Phone light on, in the daytime too', 'Tap the iris to focus, hold still'],
    // the summary of the closed disclosure under the four steps that holds the three lines below (the open eye, the 3-5 shots, the pair): the first screen shows
    // the four steps and the buttons, the rest is one tap away
    moreTips: 'More tips',
    // lashes that hang over the iris cannot be removed by the engine (they come out as dark streaks), so the guide
    // asks for an open eye before the first shot
    stepsOpen: 'Eye wide open. ',
    stepsOpenMore: 'Look straight ahead and lift the upper lid gently with a fingertip, so no lid or lashes cross the iris.',
    stepsShots: 'Take 3-5 shots and send them all.',
    stepsShotsMore: ' Turn a little between shots. We measure every one and use the sharpest; on a real test the best shot had 3.7x the detail of the worst.',
    // the capture screen's first way (the owner's decision of 2026-11-25): the phone's own camera app, then the picker; the page's camera button (capture="environment",
    // the phone's reduced capture mode, visibly softer in his test) is the second, quieter choice
    cameraTip: 'Prefer your own camera app? Set 2x and turn the flash on, then upload the photo here.',
    // the live camera of ?cam=1 (src/try/livecam): the hint inside the view, the torch button, the shutter's label for a screen reader
    liveHint: 'Keep your eye in the circle',
    liveLight: 'Light',
    liveShutter: 'Take the photo',
    // the live camera's burst (2026-11-26): under the hint before the tap (n is the number of pictures one tap takes), during it, and at its end
    liveBurst: (n: number) => `We take ${n} photos. Hold still until the signal.`,
    liveStill: 'Hold still',
    liveDone: 'Done',
    // the tips' second line in a tab with the live camera (?cam=1): it zooms by itself, so only the distance (closer than about 10 cm no phone focuses)
    liveStep: 'Back camera, about 10-15 cm from the eye',
    // the live camera's second line while the middle of the picture is too dark (it never blocks the shutter)
    liveDark: 'Too dark. Turn the light on.',
    // the countdown before the burst (2026-12-10, livecam/logic.ts COUNT_FROM): under the hint before the tap, and the shutter's label while it runs (a tap cancels)
    liveCount: 'After the tap you have 3 seconds to turn the phone to your eye.',
    liveCancel: 'Cancel',
    // automatic capture (2026-12-11, the owner: "daryk automatinį, tinka"; livecam/logic.ts seeEye): the line instead of the countdown's, the reason
    // shown after about 3 s without the moment (too dark, no pupil or too far, not sharp), and the shutter offered after about 12 s
    liveAuto: 'Turn the phone to your eye, about 10-15 cm. When the iris is sharp, it beeps and takes the photos by itself. Hold still.',
    liveWhyDark: 'Too dark, go to a window',
    liveWhyFar: 'Bring the phone closer to your eye',
    liveWhySide: 'Turn the phone straight to your eye',
    liveWhyNone: 'No eye in view. For your own eye, a mirror shows you the screen',
    liveWhyBlur: 'Hold still, a little further away',
    liveOrTap: 'Or tap the button',
    takePhoto: 'Photograph your eye',
    pickShots: 'Upload a photo',
    consent: "Save my eye photo and result to SnapEyes' training memory so restorations get better over time. Anonymous, no name or face. You can ask us to delete it any time.",
  },

  working: {
    finding: 'Finding your iris…',
    // the waiting screens' slideshow (src/try/Slideshow.tsx): its one line
    slidesLine: 'Soon your eye will look like this.',
    locating: 'Locating the iris and pupil',
    measuringSize: 'Measuring size and sharpness',
    checking: (n: number, done: number) => `Checking ${n} photos: ${done} of ${n} done`,
    measuringShot: (k: number, max: number) => `Measuring shot ${k} of ${max}`,
    restoring: 'Restoring your iris…',
    restoringEye: (n: number) => `Restoring eye ${n}…`,
    cut: 'Cropping your iris',
    reflections: 'Removing reflections',
    macro: 'Studio macro restoration (about 30 s)',
    composing: (n: number) => (n > 1 ? `Composing your artwork with ${n} eyes` : 'Composing your artwork'),
    sampleCaption: 'AI-generated sample',
    yourIris: 'Your iris',
    elapsed: (s: number) => `${s}s`,
  },

  quality: {
    retake: 'Retake',
    // a soft photo the customer may go on with after a blur refusal (src/try/soft.ts): the line above the quiet second button, and the button
    soft: { line: 'The photo is soft, so we will rebuild more of the detail.', go: 'Continue with this photo' },
    notCentred: 'This photo is not centred on an iris, so it cannot be restored. Please retake it with one eye filling the frame.',
    // shots the engine blocked (api/analyze.py quality.blocked + block_reason): no work ticket, so never a way
    // forward from them. One entry per reason the server gives; blockOf() in shots.ts picks it.
    blocks: {
      // blur_blocked: too little of the customer's own iris pattern to restore it, the studio would invent one
      too_blurry: {
        title: 'Too blurry to restore your own iris',
        reason: 'We could not see enough of your own iris pattern in this photo to restore it, so it is not used.',
        error: BACK + ' ' + 'This photo is too blurry to restore your own iris. Please retake it following the steps below.',
        retakeLine: BACK + ' ' + 'This shot is too blurry to restore your own iris. Retake it with the phone light on, at 2x: tap the iris to focus and hold the phone steady.',
        thumb: 'blurry',
        steps: [BACK_STEP, LIGHT, FOCUS, STEADY],
      },
      // blocked for the same reason, but the photo is sharp and the iris dark: light is the fix, not focus
      too_dark: {
        title: 'Too dark to see your own iris pattern',
        reason: 'Your iris is dark and there was too little light to see its own pattern, so this photo is not used.',
        error: 'This photo is too dark to see your own iris pattern. Please retake it following the steps below.',
        retakeLine: 'This shot is too dark to see your own iris pattern. Retake it with the phone light (flash) on, or with a second phone lighting the eye from the side. No room lamp.',
        thumb: 'dark',
        steps: [DARK_LIGHT, CAMERA, FOCUS, STEADY],
      },
      // a pupil so wide that too little iris shows around it. Light is the fix: the pupil narrows in bright
      // light, while the flash comes too late to narrow it and puts a reflection on the iris
      pupil_too_large: {
        title: 'Your pupil is too wide to restore your iris',
        reason: 'Your pupil is open so wide in this photo that too little of your iris shows around it, so it is not used.',
        error: 'Your pupil is too wide in this photo to restore your own iris. Please retake it following the steps below.',
        retakeLine: 'Your pupil is too wide in this shot. More light makes it smaller: retake it with the phone light on.',
        thumb: 'pupil',
        steps: [
          'More light makes your pupil smaller: turn the phone light on (in the camera app: flash on), or have someone light the eye from the side with a second phone.',
          'Switch the room lights on as well and give your eye a few seconds before you shoot, so the pupil has time to narrow.',
          CAMERA,
          'Tap the iris on the screen to focus, hold the phone steady and take 3-5 shots.',
        ],
      },
      // an iris too small in the photo (BLOCK_DIAMETER_PX): the model would draw a pattern the photo does not have
      too_small: {
        title: 'Your iris is too small in this photo',
        reason: 'Your iris is so small in this photo that too little of its own pattern shows, so it is not used.',
        error: 'Your iris is too small in this photo to restore it. Please retake it closer, following the steps below.',
        retakeLine: 'Your iris is too small in this shot. Come closer: back camera at 2x, about 10 cm from your eye, so the iris fills about a third of the frame.',
        thumb: 'small',
        steps: [
          'Come closer: back camera at 2x zoom, about 10 cm from the eye, so the iris fills about a third of the frame.',
          LIGHT,
          FOCUS,
          STEADY,
        ],
      },
      // the whole face instead of one eye (api/analyze.py FAR_SHARE, 2026-11-26): only one eye, close; the zoom line and the mirror tip are the capture tips' own words
      too_far: {
        title: 'Eye too far. We need just the eye, close up',
        reason: 'This photo shows the whole face, so your iris is too small to use.',
        error: 'Only one eye in the frame, not the whole face. Back camera, about 10 cm from the eye.',
        retakeLine: 'Only one eye in the frame, not the whole face. Back camera, about 10 cm from the eye.',
        thumb: 'too far',
        steps: ['Only one eye in the frame, not the whole face', 'Back camera, 2x zoom, 10 cm away', 'Alone? A mirror shows you the screen'],
      },
      // an eyelid over part of the iris (api/analyze.py EYELID_BLOCK_PCT): the studio would paint iris over the lid.
      // A sideways glance lets the upper lid slide across the iris, so looking into the lens comes first
      eyelid: {
        title: 'Your eyelid covers part of your iris',
        reason: 'Part of your iris is hidden under your eyelid or lashes in this photo, so it is not used.',
        error: 'Your eyelid covers part of your iris in this photo. Please retake it following the steps below.',
        retakeLine: 'Your eyelid covers part of your iris in this shot. Look straight into the lens, open the eye wide and lift the upper lid gently with a fingertip.',
        thumb: 'eyelid',
        steps: [
          'Look straight into the lens, not at an angle: a sideways glance lets the upper lid slide over the iris.',
          'Open the eye wide and lift the upper lid gently with a fingertip, so no skin, lashes or mascara cross the iris.',
          CAMERA,
          'Tap the iris on the screen to focus, hold the phone steady and take 3-5 shots.',
        ],
      },
    } satisfies Record<BlockReason, BlockCopy>,
    // a reason this page does not know yet (a newer server, or none sent): still never a way forward, and still
    // the guide. Neutral on purpose: it must not claim a cause (blur, darkness) the server did not name
    blockedOther: {
      title: 'Not enough detail to restore your own iris',
      reason: 'We could not see enough of your own iris pattern in this photo to restore it, so it is not used.',
      error: 'This photo does not show enough of your own iris to restore it. Please retake it following the steps below.',
      retakeLine: 'This shot does not show enough of your own iris to restore it. Take another following the capture guide.',
      thumb: 'retake',
      steps: [LIGHT, CAMERA, FOCUS, STEADY],
    } satisfies BlockCopy,
    guideTitle: 'For the retake',
    // a gallery pick where the best photo is still one we cannot use
    noneUsable: (n: number) => (n === 2 ? 'We checked both photos and neither can be used.' : `We checked all ${n} photos and none of them can be used.`),
    // the camera shot collector when its best shot cannot be used
    shotUnusable: 'This shot cannot be used. Take another with the advice above.',
    shotsUnusable: 'None of these shots can be used yet. Take another with the advice above.',
    fullUnusable: (max: number) => `None of these ${max} shots can be used. Take another to start a fresh set.`,
    detectedIris: 'Detected iris',
    pupilNote: 'A reflection on the pupil is fine: we rebuild the pupil as clean darkness.',
    lampFallback: 'Lamp light is tinting the white of your eye, so the colours may come out warmer than they really are.',
    // topTip() when the iris is too small and the server sent no tip of its own for it
    closer: 'Move closer or zoom in so the iris fills more of the frame.',
  },

  // the camera shot collector
  collector: {
    header: (n: number, max: number) => `Shot ${n} of ${max}`,
    shotAlt: (n: number) => `Shot ${n}`,
    bestLabel: (k: number, d?: number) => `shot ${k}${d !== undefined ? ` (Detail ${d})` : ''}`,
    full: (max: number, best: string) => `That is ${max} shots. We will use your best one, ${best}.`,
    more: (left: number) => `Take up to ${left} more. We measure every shot and keep the best one.`,
    sharpEnough: 'This one is sharp enough to use.',
    bestSoFar: 'This is your best shot so far.',
    lampSkipped: (n: number, best: string) => `Lamp light tinted shot ${n}, so we will use ${best}, your best shot in true colour.`,
    bestIs: (best: string) => `Your best so far is ${best}. That is the one we will use.`,
    lastFailed: (note: string) => `That last shot could not be used: ${note} Your best shot so far is kept.`,
    takeAnother: 'Take another',
    useBest: 'Use best shot',
    useThis: 'Use this shot',
    startOver: 'Start over',
  },

  result: {
    beforeAfter: 'Before / after',
    eyes: 'Eyes on this artwork',
    eyeLabel: (i: number) => `Eye ${i}`,
    sampleLabel: 'AI-generated sample',
    yourPhoto: 'Your photo',
    samplePhoto: 'AI-generated sample',
    after: 'Studio macro',
    // CompareSlider's own labels, when a caller passes none
    sliderBefore: 'Your photo',
    sliderAfter: 'Restored',
    sliderLabel: 'Compare your photo and the restored iris',
    sliderValue: 'photo {n} percent',
    // announced once, by a polite live region, when the studio has made the preview (release review, perf-a11y M3)
    previewReady: 'Your preview is ready. Choose a style below.',
    // owner decision 5, word for word. Shown for a real eye only: the sample has no photo of its own.
    transparency: 'Colour from your own photo. Where your phone could not capture the finest fibres, our AI restores them.',
    // the shared library of plates (src/shared/aiMaterial.ts AI_MATERIAL_PAGE, held word for word by scripts/check_texts.mjs item 12), shown under the line above while it is published
    aiMaterial: 'In some styles the powder, liquid, flame or dust around your iris is AI-made material from a shared library, so another customer\'s artwork can contain the same piece. Your iris keeps the colours, the pattern and the layout of your photo; the finest fibres are restored by AI, as described above.',
    sampleNote: 'This eye is the AI-generated sample, not a real photo. With your own photo, the colour comes from your photo.',
    // the engine's colour check (api/enhance qa) failed for this eye: say so, what helps (the owner, 2026-10-20: people light the eye with a torch from the side, so
    // "soft daylight" alone said too little) and that a result the visitor likes is fine to keep
    colourOff: 'Colours may differ slightly from your eye. They are truest with the phone light on or in daylight; if you like it, carry on.',
    // one line under the before/after, only when the pupil measured on the photo is wide (./multi.ts pupilWide): the engine keeps the photo's pupil, so more light is what helps
    pupilWide: 'More light makes the pupil smaller and shows more of your iris.',
    pupilLarge: 'Your pupil is large: with the phone light on it narrows and more of your iris pattern shows.',
    weakPhoto: 'This photo shows little of your iris pattern, so we rebuilt part of it. With the phone light on, the artwork will be truer to your eye.',
    // the summary of the one closed disclosure under the before/after (./ResultView.tsx HowItWorks): the sentence that says where the colour comes from and what the AI
    // restores (transparency), the promise or "nothing painted on top", the shared library (aiMaterial), the camera's quality (did.quality) and the small-photo notes.
    // Folded, never deleted: every sentence counsel may need is still on the page, one tap away
    how: 'How it works',
    // what the studio did to this photo, in plain words (the owner, 2026-10-20), at most three check lines under the before/after of a real eye (./ResultView.tsx
    // WhatWeDid). glare: only when a reflection was found (api/deglare glare_pct); lid: only when an eyelid over the iris was filled from the iris itself (api/deglare
    // lid_pct, api/_lib/lidcap.py); colour is left out while the colour note shows, and steps aside when glare and lid both show. colour says nothing about where the
    // colours come from: the transparency sentence says that, once. nothing (where the promise does not stand) and quality are in the disclosure. quality: the owner
    // asked whether the phone camera's quality is kept: the photo is the camera's own, the restoration gets a crop of at most 1400 px (TryApp process), and a file
    // would be drawn from the restoration (would: ordering is not open yet); the crop's size is a parameter (./crop.ts CROP_MAX_PX)
    did: {
      title: 'What we did',
      glare: 'Removed the reflections.',
      sharp: 'Sharpened the focus and the fine fibres.',
      colour: 'Balanced the light.',
      lid: 'Continued your own iris under the eyelid.',
      nothing: 'Painted nothing on top: no new colours, no pattern from another eye.',
      quality: (crop: number) => `Your phone's own camera takes the photo at full quality. We take a close crop of your eye from it (at most ${crop} px) and restore that; a full-size file of 4096 px would be drawn from this restoration, not stretched from your photo.`,
    },
    retakeEye: (i: number) => `Retake eye ${i}`,
    retakeOnly: 'Retake this eye',
    replaceSample: 'Use your own eye instead',
    removed: (i: number) => `Eye ${i} removed.`,
    undo: 'Undo',
    sampleArtwork: 'Sample artwork',
    sampleBadge: 'AI-generated sample',
    // baked into the preview image itself (the engine's caption title, at most 40 characters), so a saved
    // sample preview carries its label wherever it goes
    sampleTitle: 'AI-generated sample',
    sampleArtworkNote: 'Made only from the AI-generated sample eye, not from a real photo.',
    mixedArtworkNote: 'This artwork contains the AI-generated sample eye, which is not a real photo.',
    upscaled: 'Small photo: upscaled before restoration.',
    badgeMacro: 'Studio macro',
    badgeFallback: 'Faithful upscale only',
    artwork: 'Your artwork',
    composing: 'Composing…',
    // under the picture of the artwork on a wall (the result screen, only where prints are sold): prints are offered on the order page, no price here
    wallLine: 'You can order it as a print once you have the file.',
    composeFailed: 'We could not compose this preview.',
    // under the artwork: the preview is a reduced, watermarked copy (api/compose.py, api/_lib/preview.py), the file is not.
    // previewFile only under an artwork that can be bought (not the AI sample alone); square: the single-eye artwork,
    // the only 4096 x 4096 file (several eyes are 4096 px on the longest side: never promise a square file for all)
    previewReduced: 'Preview reduced and watermarked.',
    previewFile: (square: boolean): string => (square
      ? 'Your file: 4096 px, sharp enough to print up to 60 x 60 cm.'
      : 'Your file: 4096 px on its longest side, sharp enough to print up to 60 cm on that side.'),
    retry: 'Try again',
    layout: 'Layout',
    style: 'Style',
    save: 'Save preview',
    // the saved preview's file name; a sample preview says so in its name too
    fileName: (style: string, n: number, sample: boolean) => `snapeyes-preview-${style}-${n}-${n === 1 ? 'eye' : 'eyes'}${sample ? '-ai-generated-sample' : ''}.jpg`,
    addSecond: 'Add a second eye',
    addAnother: 'Add another eye',
    addHint: (left: number) => `Partner, child, or your other eye. Room for ${left} more ${left === 1 ? 'eye' : 'eyes'} on this artwork.`,
    full: (max: number) => `That is ${max} eyes, the most one artwork holds.`,
    // the day's free previews left, under the result once one was made (the server counts them: api/_lib/previewcap.py); no plural form depends on the numbers
    quota: (left: number, max: number) => `Free previews today: ${left} of ${max} left.`,
    remove: (i: number) => `Remove eye ${i}`,
    startOver: 'Start over',
    confirmStartOver: (n: number) => `Discard all ${n} eyes and start over?`,
    stored: 'Saved to training memory',

    // the Reveal (src/reveal): the photo left of a line through the pupil, the restored iris right of it. The wording of the pills, the slider and the promise is the
    // landing page's (wave-lp reveal.strip, reveal.never); the proof line ("the pixels are identical") is NOT here: it is published only when the automatic test runs
    // on every delivery (decision 10, WP12). No word of the page names the line a "cut" (the owner, 2026-10-20: "what is that cut?"): an eye whose Reveal the server
    // withholds gets the plain before/after slider, with no note about it. The promise and the soft-photo tip are in the closed disclosure (result.how).
    reveal: {
      photo: 'Your photo',
      iris: 'Your iris',
      slider: 'Compare your photo with your restored iris',
      valueText: 'photo {n} percent',
      promise: 'We never recolour your iris or swap it for another eye.',
      softTip: 'Your photo is small, so its half looks soft. Move closer or use 2x zoom for a sharper comparison.',
    },
  },

  // the style picker (./picker.ts, ./StylePicker.tsx): the tiles the server sends for these eyes, the retake state, the options and the words on the
  // artwork. The three groups and their lines are the landing page's (wave-lp styles.groups and styles.groupIntro); the group follows the number of eyes.
  picker: {
    groups: { one: 'Just you', two: 'Two of you', family: 'Family' },
    groupIntro: {
      one: 'Pick an effect below if you like.',
      two: 'For a partner: two irises that meet.',
      family: 'For a family: each iris keeps its own colour.',
    },
    // a group none of whose styles can be bought yet says so once, instead of a "Soon" mark on every tile
    groupSoon: 'Free preview now. Ordering for this group opens soon.',
    // the buy card when no style of this many eyes can be bought yet, and when the selected style opens soon: one line, no price, no date
    countSoon: (n: number) => `Ordering for ${eyes(n)} opens soon.`,
    soonBuy: 'This style opens soon. Choose another to order now.',
    // the buy card when the style on screen opens soon and every style that can be bought is held back by the eyes (those tiles are not shown): no "choose another"; the retake buttons stand in the card under this line
    retakeBuy: (total: number): string => (total === 1
      ? 'Nothing can be ordered with this photo yet. To order, retake your eye.'
      : 'Nothing can be ordered with these photos yet. To order, retake the eyes below.'),
    soonNote: 'This style opens soon.',
    // a style that can be bought whose look on screen opens soon (Universe: Vortex): the same line, naming the look (the look names are English in every language)
    soonLookBuy: (look: string) => `The ${look} look opens soon. Choose another look or style to order now.`,
    soonLookNote: (look: string) => `The ${look} look opens soon.`,
    listLabel: 'Styles for your eyes',
    soon: 'Soon',
    recommended: 'Recommended',
    // the line under the recommended tile, by the key the server sends (api/_lib/styles_registry.py reason): chosen by the colour of the eyes, never by price
    reasons: {
      'reason.solo_powder.own': 'Your own colours, turned to powder',
      'reason.solo_halo.own': 'Your own colours, turned to light',
      'reason.solo_gold.dark_brown': 'Gold makes dark brown eyes glow',
      'reason.solo_radiance.grey': 'Silver light for grey eyes',
      'reason.duo_collision_infinity.own': 'Two irises, one infinity',
      'reason.duo_kiss_collision.own': 'Two worlds, one burst',
      'reason.duo_kiss_collision.dark_brown': 'Two worlds, one burst',
      'reason.duo_kiss_collision.grey': 'Two worlds, one burst',
      'reason.grp_collision.own': 'Everyone in their own colour',
      'reason.grp_collision.dark_brown': 'Everyone in their own colour',
      'reason.grp_collision.grey': 'Everyone in their own colour',
    },
    // the one line under the name of a tile of one eye, by the key line.<style id with "_" for "."> (./StylePicker.tsx): the six of release 1 say what
    // the landing's tiles say, the five looks of the light family (2026-10-20) their own line; a tile with no line shows none
    lines: {
      'line.solo_clean': 'Your restored iris alone on pure black.',
      'line.solo_powder': 'The rim breaks into grains in your eye\'s own colours.',
      'line.solo_universe': 'Your sharp iris in front of the same iris, enlarged and softly out of focus.',
      'line.solo_splash': 'The rim lifts into a crown of liquid.',
      'line.solo_gold': 'A fine gold ring and a halo around the iris.',
      'line.solo_radiance': 'Fine rays of light in the colours of your own iris.',
      'line.solo_supernova': 'Stardust bursts from the rim in your eye\'s own colours.',
      'line.solo_nebula': 'Your iris glows at the heart of a nebula.',
      'line.solo_sparks': 'Sparks lift off the rim in your eye\'s own colours.',
      'line.solo_halo': 'Your iris, lit from behind in its own colour.',
      'line.solo_aurora': 'Curtains of northern light around your iris.',
      'line.solo_echo': 'Your iris inside its own echo, fibres reaching out like a tunnel.',
      'line.solo_galaxy': 'Spiral arms of stars wind out from your iris in its own colours.',
      'line.duo_galaxy': 'Two irises at the heart of one spiral galaxy, each arm in its own colours.',
      'line.grp_galaxy': 'One galaxy for the whole family, one arm in the colours of each person.',
      'line.grp_powder': 'Every iris turns to dust in its own colours, and they mix in the middle.',
    },
    tileAlt: (name: string) => `${name} on your eyes: reduced preview with a watermark`,
    tileMaking: (name: string) => `${name}: the preview is being made`,
    tileFailed: 'Preview not made',
    // the one line that says why the style on screen is not the one the customer chose (a chosen style is kept whenever the eyes can take it)
    changed: {
      eyes: (from: string, to: string, n: number) => `${from} is not available for ${eyes(n)}, so we chose ${to}.`,
      gate: (from: string, to: string, i: number) => `${from} needs a cleaner iris, so we chose ${to} for now. Retake eye ${i} to use ${from}.`,
      reseal: (from: string, to: string, i: number) => `To use ${from}, please make the preview of eye ${i} again. For now we chose ${to}.`,
      pupil: (from: string, to: string) => `${from} does not suit this pupil shape, so we chose ${to}.`,
    },
    // the retake state: the eye chip, the one calm line of a style that only warns, and (where no style can be drawn) the calm line with the retake button; the card
    // with reasons, tips and the e-mail under the list is gone (the owner, 2026-10-22); the e-mail stays where no style exists for this many eyes (noStyles)
    chipRetake: 'Retake',
    chipLabel: (i: number) => `Eye ${i}: a retake is needed`,
    advisory: (list: number[], total: number) => (total === 1
      ? 'An eyelid or lash is still in the ring of your iris. Retake it for a cleaner result.'
      : `${list.length === 1 ? `Eye ${list[0]}` : `Eyes ${andList(list, 'and')}`}: an eyelid or lash is still in the ring. Retake for a cleaner result.`),
    retake: {
      // when no style at all can be drawn for these eyes (the gate holds every style of the list back for them): ONE calm line and the retake button, no reasons and no
      // tips (the owner, 2026-10-22: "we exist to raise the iris quality, not to tell every customer what does not fit"); a style that is held back while others can be
      // drawn is simply not shown
      calm: 'To show the styles, we need one more photo.',
      manual: 'Still stuck? Email your best photos to {link} and we will look at them.',
      noStyles: 'No style can be shown for this number of eyes yet. Remove an eye, or write to us.',
    },
    stack: 'Your two irises differ strongly in colour, so one sits in front of the other.',
    widePupil: 'Your pupils are wide, so the irises touch instead of overlapping.',
    options: {
      swap: 'Swap places',
      rotate: 'Rotate places',
      earlier: 'Move earlier',
      later: 'Move later',
      earlierLabel: (i: number) => `Move eye ${i} earlier on the artwork`,
      laterLabel: (i: number) => `Move eye ${i} later on the artwork`,
      centre: 'Put in the centre',
      centreLabel: (i: number) => `Put eye ${i} in the centre of the artwork`,
      centreNote: 'The first eye is in the centre, the others go round it. Choose an eye above and put it in the centre.',
      look: 'Look',
    },
    // the customer's own words on the artwork: a name per eye, a date and (for an arrangement with a hollow) a family name. Nothing else is ever written on it.
    names: {
      // the one quiet button that opens the words on the artwork (closed until pressed, open while a word is typed)
      open: '+ Add a name or date',
      title: 'Words on the artwork (optional)',
      nameFor: (i: number, total: number) => (total === 1 ? 'Name (optional)' : `Name for eye ${i}`),
      date: 'Date (optional)',
      datePlaceholder: 'For example 14 June 2026',
      family: 'Family name (optional)',
      problem: {
        nameLong: (i: number, max: number) => `The name for eye ${i} is too long: at most ${max} letters.`,
        namesLong: (max: number) => `The names are too long together: at most ${max} letters.`,
        glyph: (chars: string) => `The artwork font cannot draw ${chars}. Please use another letter.`,
        dateLong: (max: number) => `The date is too long: at most ${max} characters.`,
        familyLong: (max: number) => `The family name is too long: at most ${max} letters.`,
      },
    },
  },

  price: {
    title: 'Price for this artwork',
    // the label of the card names the selected style and nothing else (no tile and no hint names a style the customer did not choose); the hints
    // name the price classes, not styles: the one style of the black class (api/_lib/styles_registry.py price_class) and "every other style"
    eyes: (n: number, style: string) => `${eyes(n)} · ${style}`,
    black: (name: string, black: string, art: string) => `1 eye: ${black} for ${name}, ${art} for every other style.`,
    duoOffer: (two: string) => `Add a second eye: ${two} for both.`,
    extra: (two: string, further: string, max: number) => `Two eyes ${two}, then +${further} for each further eye, up to ${max} eyes.`,
    notice: 'Ordering opens soon - your preview is free today.',
    footnote: 'You would receive one digital file, 4096 px on its longest side, without watermark. Prices in euros.',
    footnoteAud: 'You would receive one digital file, 4096 px on its longest side, without watermark. Prices in Australian dollars (A$).',
    footnoteHuf: 'You would receive one digital file, 4096 px on its longest side, without watermark. Prices in Hungarian forints (Ft).',
    footnoteUsd: 'You would receive one digital file, 4096 px on its longest side, without watermark. Prices in US dollars (US$).',
    demo: 'This is a demo with the AI-generated sample eye. Try your own eye to see your price.',
    sampleNotCounted: (k: number) => (k === 1
      ? 'The AI-generated sample eye is not part of an order, so it is not counted.'
      : `The ${k} AI-generated sample eyes are not part of an order, so they are not counted.`),
  },

  // ordering from the result screen (./BuyCard.tsx, ./checkout.ts). The withdrawal waiver and the links under it are
  // src/shared/legal.ts CHECKOUT_LEGAL, word for word the text the server records. The button only opens Stripe's
  // payment page: the binding order is Stripe's own pay button (src/legal/docs/terms.ts "contract", § 312j Abs. 3
  // BGB), so it carries CHECKOUT_LEGAL's continueButton, never "buy" or "order"; "next" says the same as the terms
  // (binding on Stripe's pay button; making starts once the order confirmation email has gone out).
  buy: {
    button: (price: string) => `${CHECKOUT_LEGAL.en.continueButton} · ${price}`,
    waitPreview: 'The preview for this choice is still being made. You can order as soon as you see it.',
    previewFailed: 'Please load the preview for this choice first (Try again above), so you see what you order.',
    steps: {
      sync: 'Checking your order…',
      upload: (i: number, n: number) => (n > 1 ? `Uploading eye ${i} of ${n}…` : 'Uploading your eye…'),
      arrange: 'Arranging your eyes…',
      checkout: 'Opening the secure payment page…',
    },
    // the card shows its own replace button(s) right under this line (./BuyCard.tsx), so the line names none
    sample: (k: number): string => (k === 1
      ? 'The AI-generated sample eye cannot be ordered. Replace it with your own eye to order this artwork.'
      : 'The AI-generated sample eyes cannot be ordered. Replace them with your own eyes to order this artwork.'),
    replaceSampleEye: (i: number) => `Replace eye ${i} with your own`,
    // api/order.py draft: an eye is accepted with its photo's work ticket (15 minutes) or its sealed preview (api/_lib/preview.py SEAL_TTL, 48 hours)
    stale: (list: number[], total: number) => (total === 1
      ? 'Your photo was taken more than 2 days ago. A photo can be ordered within 2 days of taking it, so please take it again to order.'
      : `${list.length === 1 ? `Eye ${list[0]} was` : `Eyes ${andList(list, 'and')} were`} taken more than 2 days ago. A photo can be ordered within 2 days of taking it, so please take ${list.length === 1 ? 'it' : 'them'} again to order.${list.length < total ? ' Your other eyes stay as they are.' : ''}`),
    cancelled: 'Payment cancelled. Nothing was charged. Your artwork is still here: you can change it or order again.',
    cancelledLost: 'Payment cancelled. Nothing was charged. This page could not keep your preview, so please take your photo again.',
    close: 'Close',
    errors: {
      network: 'We could not reach SnapEyes. Please check your internet connection and try again.',
      busy: 'The payment service did not answer. Please try again in a moment.',
      payments: `We could not open the payment page. Please try again later, or write to ${CONTACT_EMAIL}.`,
      too_large: 'The photo of one of your eyes is too large to upload. Please take that eye again.',
      // api/order.py draft: 503 uploads_paused (the daily ceiling on unpaid uploads) and 429 too_many_uploads (30 per
      // order and day, retakes included). Both last until the next day (UTC).
      paused: `New orders are paused for today: the daily upload limit has been reached. Nothing was charged. Please try again tomorrow, or write to ${CONTACT_EMAIL}.`,
      too_many: `This order has reached its upload limit for today (30 uploads, retakes included). Nothing was charged. Please try again tomorrow, or write to ${CONTACT_EMAIL}.`,
      failed: `Something went wrong while preparing your order. Please try again, or write to ${CONTACT_EMAIL}.`,
      closed: 'Ordering is not open yet.',
      // api/checkout.py (WP12): 409 plan_changed (the artwork the server would make is not the one on screen: the preview is made again, nothing was created) and
      // 409 style_unavailable (the style cannot be ordered for these eyes any more)
      plan_changed: 'Your artwork changed just now, so we made the preview again. Please look at it, then press the button again.',
      unavailable: 'This style cannot be ordered for your eyes right now. Please choose another or retake the eye.',
      print_unavailable: 'Prints cannot be ordered right now. You can order the digital file alone.',
      print_changed: 'The price of the print changed just now. Please look at it again, then press the button.',
      voucher: 'Your gift voucher could not be used: it may have been used already or have expired. Please check it again.',
    },
    namesBlocked: 'Please fix the words on the artwork first (see below).',
    footnote: 'Digital file, 4096 px, without watermark. Usually ready in a few minutes; we email you the link.',
  },

  // a gift voucher at the checkout (./GiftField.tsx, api/_lib/voucher.py): only on the euro markets of the EU edition
  gift: {
    open: 'I have a gift voucher',
    label: 'Gift voucher code',
    apply: 'Apply',
    checking: 'Checking the code',
    applied: (value: string) => `Gift voucher: −${value}`,
    remove: 'Remove',
    toPay: (value: string) => `To pay: ${value}`,
    note: 'The voucher is used when you complete the payment. What is left stays on it.',
    errors: {
      format: 'This is not a voucher code. A code has 12 letters and numbers, for example ABCD-EFGH-JKLM.',
      unknown: 'We do not know this code. Please check it.',
      used: 'This voucher has already been used.',
      expired: 'This voucher has expired.',
      currency: 'This voucher can be used for orders in euros only.',
      failed: 'We could not check the code just now. Please try again.',
    },
  },

  // the anonymous feedback box (src/try/Feedback.tsx, api/_lib/feedback.py): six chips and an optional text, on the result screen and on the card that asks for another photo
  feedback: {
    title: { result: 'How does it look to you?', retake: 'Did this help?' },
    hint: { result: 'One tap and, if you like, a few words. It goes to the person who makes these.', retake: 'One tap tells us what got in your way.' },
    chips: {
      result: { love: 'I love it', likeness: 'It does not look like my eye', colour: 'The colours look off', style: 'I wanted another style', price: 'The price is too high', other: 'Something else' },
      retake: { unclear: 'I do not understand what is wrong', fine: 'I think my photo is fine', device: 'My phone cannot do better', only: 'It is the only photo I have', effort: 'It is too much effort', other: 'Something else' },
    },
    textLabel: 'Anything to add? (optional)',
    textHint: 'Please do not write names, e-mail addresses or phone numbers.',
    count: (n: number, max: number) => `${n} of ${max}`,
    send: 'Send',
    sending: 'Sending',
    thanks: 'Thank you. It reached the person who makes these.',
    textDropped: 'Thank you. We counted your answer but did not keep the text, because it looked like it had contact details or a link.',
    textLost: 'Thank you. Your answer reached us, but the text could not be saved.',
    failed: 'It did not go through. Please try again in a moment.',
    privacy: 'Anonymous: no name, no e-mail. A text is deleted after 90 days.',
  },

  study: {
    title: (shot: number, photos: number) => (photos > 1 ? `Family test · photos ${shot - photos + 1}-${shot}` : `Family test · shot ${shot}`),
    light: 'Light for this shot',
    lights: {
      window_daylight: 'Window daylight', room_lamp: 'Room lamp', phone_torch: 'Phone torch', someone_helped: 'Someone helped',
    } satisfies Record<LightAnswer, string>,
    comfort: 'How easy was it? 1 hard, 5 easy',
    skip: 'Skip',
    // the engine logs the answers only with an analyze request, so they wait for the next photo
    thanks: 'Thank you. These answers are sent with your next photo.',
    pending: (shots: number[]) => `Family test: your answers about ${shots.length === 1 ? `shot ${shots[0]}` : `shots ${shots.join(', ')}`} have not been sent yet. They go with your next photo, for example when you add another eye. If you close the page now, they are lost.`,
  },
};

export type TryCopy = typeof en;

// ---------------------------------------------------------------------------------------------------- German
// Formal "Sie" and the landing page's words (src/landing/copy.ts de): Rückkamera, Selfie-Kamera, 2-facher Zoom,
// Aufnahme (shot), Vorschau, Kunstwerk, restaurieren, Fasern, KI, Kunsthintergrund. Numbers with a decimal comma.

const augen = (n: number) => `${n} ${n === 1 ? 'Auge' : 'Augen'}`;

// the capture guide's steps in German: the same rule as above, word for word on the capture screen and in the
// retake cards
const LIGHT_DE = 'Handylicht an (in der Kamera-App: Blitz an). Zu zweit? Das Auge mit einem zweiten Handy von der Seite beleuchten. Keine Zimmerlampe.';
const CAMERA_DE = 'Rückkamera mit 2-fachem Zoom, etwa 10 cm vor dem Auge.';
const FOCUS_DE = 'Tippen Sie auf dem Bildschirm auf die Iris, damit die Kamera darauf scharfstellt.';
const STEADY_DE = 'Halten Sie das Smartphone ruhig (stützen Sie die Ellbogen auf) und machen Sie 3-5 Aufnahmen.';
const BACK_DE = 'Nutzen Sie die Rückkamera, nicht die Frontkamera (Selfie).';
const BACK_STEP_DE = `${BACK_DE} Mit 2-fachem Zoom, etwa 10 cm vor dem Auge.`;
const DARK_LIGHT_DE = 'Mehr Licht bringt eine dunkle Iris zur Geltung: Schalten Sie das Handylicht ein (in der Kamera-App: Blitz an) oder lassen Sie jemanden das Auge mit einem zweiten Handy von der Seite beleuchten. Keine Zimmerlampe.';
const DE_DECIMAL = new Intl.NumberFormat('de-DE', { minimumFractionDigits: 1, maximumFractionDigits: 1 });

const de: TryCopy = {
  lang: 'de',
  meta: {
    title: 'SnapEyes Studio - Ihr Augenfoto als Iris-Kunst',
    description: 'Fotografieren Sie Ihr Auge mit dem Smartphone und sehen Sie Ihre eigene Iris in 1 bis 3 Minuten restauriert und im Stil Ihrer Wahl.',
  },
  switchLabel: 'Sprache',
  dec1: (v: number) => DE_DECIMAL.format(v),

  header: {
    study: 'Familientest',
  },

  errors: {
    tooLarge: 'Dieses Foto ist zu groß. Bitte versuchen Sie es mit einem normalen Kamerafoto.',
    timeout: 'Das hat bei uns zu lange gedauert. Bitte versuchen Sie es erneut.',
    notResponding: 'Das Studio antwortet gerade nicht. Bitte versuchen Sie es gleich noch einmal.',
    requestFailed: (status: number) => `Anfrage fehlgeschlagen (${status})`,
    unreadable: 'Dieses Foto konnte nicht geöffnet werden. Ist es eine HEIC-Datei vom iPhone, kann dieser Browser sie nicht lesen: Bitte wählen Sie ein JPEG oder PNG, oder öffnen Sie snapeyes.com auf Ihrem Smartphone und nehmen Sie das Foto dort auf.',
    noEyeAny: 'Auf keinem dieser Fotos haben wir ein Auge gefunden.',
    noEyeShot: 'Auf dieser Aufnahme haben wir kein Auge gefunden.',
    noEye: 'Kein Auge gefunden',
    keepFailed: 'Beim Speichern Ihrer Aufnahmen ist etwas schiefgelaufen. Bitte machen Sie das Foto erneut.',
  },

  capture: {
    titleA: 'FOTOGRAFIEREN SIE',
    titleB: ' IHR AUGE.',
    lead: 'In 1 bis 3 Minuten sehen Sie es als Kunstwerk. Kostenlos.',
    addTitle: (n: number) => `Auge ${n} hinzufügen`,
    addLead: 'Ihr Partner oder Ihre Partnerin, Ihr Kind oder Ihr anderes Auge. Dieselben Schritte wie zuvor: Machen Sie ein paar Aufnahmen, wir behalten die beste.',
    takeTurns: 'Sie fotografieren sich gegenseitig? Wechseln Sie sich ab: Eine Person hält das Smartphone, die andere schaut geradeaus. Dann tauschen Sie.',
    retakeTitle: (n: number) => `Auge ${n} neu aufnehmen`,
    retakeLead: 'Dieselben Schritte wie zuvor. Ihre neue Aufnahme ersetzt dieses Auge im Kunstwerk, bis dahin bleibt es, wie es ist.',
    back: (n: number) => `Zurück zu Ihrem Kunstwerk (${augen(n)})`,
    pairPhoto: 'Handyfoto',
    pairArt: 'Kunstwerk',
    easyTip: 'Handylicht (Blitz) an. Ihr eigenes Auge: vor dem Spiegel. Zu zweit noch leichter.',
    easyTipLive: 'Ihr eigenes Auge: vor dem Spiegel, dort sehen Sie den Bildschirm. Zu zweit noch leichter.',
    lightAuto: 'Das Handylicht geht von selbst an.',
    lightCare: 'Schauen Sie in die Kamera, nicht ins Licht. Bei kleinen Kindern bitte ausschalten.',
    sampleButton: 'Beispielauge',
    sampleLoadFailed: 'Das Beispielauge konnte nicht geladen werden.',
    videoPlay: 'Anleitungsvideo abspielen',
    videoPause: 'Anleitungsvideo anhalten',
    steps: ['Vom Fenster wegdrehen, es spiegelt sich', 'Rückkamera, 2-fach Zoom, 10 cm Abstand', 'Handylicht an, auch am Tag', 'Auf die Iris tippen, still halten'],
    moreTips: 'Weitere Tipps',
    stepsOpen: 'Auge weit geöffnet. ',
    stepsOpenMore: 'Schauen Sie geradeaus und heben Sie das Oberlid sanft mit einer Fingerspitze an, damit weder Lid noch Wimpern über der Iris liegen.',
    stepsShots: 'Machen Sie 3-5 Aufnahmen und senden Sie alle.',
    stepsShotsMore: ' Drehen Sie sich zwischen den Aufnahmen ein wenig. Wir messen jede und verwenden die schärfste; in einem echten Test hatte die beste Aufnahme 3,7-mal so viele Details wie die schlechteste.',
    cameraTip: 'Lieber mit Ihrer Kamera-App? 2x einstellen, Blitz einschalten und das Foto hier hochladen.',
    // the live camera of ?cam=1 (src/try/livecam): the hint inside the view, the torch button, the shutter's label for a screen reader
    liveHint: 'Halten Sie das Auge im Kreis',
    liveLight: 'Licht',
    liveShutter: 'Foto aufnehmen',
    // the live camera's burst (2026-11-26): under the hint before the tap (n is the number of pictures one tap takes), during it, and at its end
    liveBurst: (n: number) => `Wir machen ${n} Fotos. Bitte stillhalten bis zum Signal.`,
    liveStill: 'Stillhalten',
    liveDone: 'Fertig',
    // the tips' second line in a tab with the live camera (?cam=1): it zooms by itself, so only the distance (closer than about 10 cm no phone focuses)
    liveStep: 'Rückkamera, etwa 10-15 cm vor dem Auge',
    // the live camera's second line while the middle of the picture is too dark (it never blocks the shutter)
    liveDark: 'Zu dunkel. Schalten Sie das Licht ein.',
    liveCount: 'Nach dem Tippen haben Sie 3 Sekunden, um das Handy zum Auge zu drehen.',
    liveCancel: 'Abbrechen',
    liveAuto: 'Drehen Sie das Handy zum Auge, etwa 10-15 cm. Ist die Iris scharf, piept es und fotografiert von selbst. Bitte stillhalten.',
    liveWhyDark: 'Zu dunkel, gehen Sie ans Fenster',
    liveWhyFar: 'Halten Sie das Handy näher ans Auge',
    liveWhySide: 'Richten Sie das Handy gerade auf das Auge',
    liveWhyNone: 'Kein Auge im Bild. Für Ihr eigenes Auge: Im Spiegel sehen Sie den Bildschirm',
    liveWhyBlur: 'Ruhig halten, etwas weiter weg',
    liveOrTap: 'Oder tippen Sie auf den Knopf',
    takePhoto: 'Auge fotografieren',
    pickShots: 'Foto hochladen',
    consent: 'Mein Augenfoto und das Ergebnis im Trainingsspeicher von SnapEyes sichern, damit Restaurierungen mit der Zeit besser werden. Anonym, ohne Namen oder Gesicht. Sie können jederzeit die Löschung verlangen.',
  },

  working: {
    finding: 'Wir suchen Ihre Iris…',
    // the waiting screens' slideshow (src/try/Slideshow.tsx): its one line
    slidesLine: 'Bald sieht auch Ihr Auge so aus.',
    locating: 'Iris und Pupille werden gesucht',
    measuringSize: 'Größe und Schärfe werden gemessen',
    checking: (n: number, done: number) => `${n} Fotos werden geprüft: ${done} von ${n} fertig`,
    measuringShot: (k: number, max: number) => `Aufnahme ${k} von ${max} wird gemessen`,
    restoring: 'Ihre Iris wird restauriert…',
    restoringEye: (n: number) => `Auge ${n} wird restauriert…`,
    cut: 'Ihre Iris wird freigestellt',
    reflections: 'Spiegelungen werden entfernt',
    macro: 'Studio-Makro-Restaurierung (etwa 30 s)',
    composing: (n: number) => (n > 1 ? `Ihr Kunstwerk mit ${n} Augen wird gestaltet` : 'Ihr Kunstwerk wird gestaltet'),
    sampleCaption: 'KI-generiertes Beispiel',
    yourIris: 'Ihre Iris',
    elapsed: (s: number) => `${s} s`,
  },

  quality: {
    retake: 'Neu aufnehmen',
    soft: { line: 'Das Foto ist unscharf, daher rekonstruieren wir mehr Details.', go: 'Mit diesem Foto weitermachen' },
    notCentred: 'Dieses Foto ist nicht auf eine Iris zentriert und kann daher nicht restauriert werden. Bitte nehmen Sie es neu auf, sodass ein Auge das Bild füllt.',
    blocks: {
      too_blurry: {
        title: 'Zu unscharf, um Ihre eigene Iris zu restaurieren',
        reason: 'Auf diesem Foto ist zu wenig von Ihrem eigenen Irismuster zu sehen, um es zu restaurieren. Daher verwenden wir es nicht.',
        error: BACK_DE + ' ' + 'Dieses Foto ist zu unscharf, um Ihre eigene Iris zu restaurieren. Bitte nehmen Sie es mit den Schritten unten neu auf.',
        retakeLine: BACK_DE + ' ' + 'Diese Aufnahme ist zu unscharf, um Ihre eigene Iris zu restaurieren. Nehmen Sie sie mit eingeschaltetem Handylicht und 2-fachem Zoom neu auf: Tippen Sie zum Scharfstellen auf die Iris und halten Sie das Smartphone ruhig.',
        thumb: 'unscharf',
        steps: [BACK_STEP_DE, LIGHT_DE, FOCUS_DE, STEADY_DE],
      },
      too_dark: {
        title: 'Zu dunkel, um Ihr eigenes Irismuster zu erkennen',
        reason: 'Ihre Iris ist dunkel und es war zu wenig Licht, um ihr eigenes Muster zu erkennen. Daher verwenden wir dieses Foto nicht.',
        error: 'Dieses Foto ist zu dunkel, um Ihr eigenes Irismuster zu erkennen. Bitte nehmen Sie es mit den Schritten unten neu auf.',
        retakeLine: 'Diese Aufnahme ist zu dunkel, um Ihr eigenes Irismuster zu erkennen. Nehmen Sie sie mit eingeschaltetem Handylicht (Blitz) neu auf oder beleuchten Sie das Auge mit einem zweiten Handy von der Seite. Keine Zimmerlampe.',
        thumb: 'dunkel',
        steps: [DARK_LIGHT_DE, CAMERA_DE, FOCUS_DE, STEADY_DE],
      },
      pupil_too_large: {
        title: 'Ihre Pupille ist zu weit, um Ihre Iris zu restaurieren',
        reason: 'Ihre Pupille ist auf diesem Foto so weit geöffnet, dass zu wenig von Ihrer Iris zu sehen ist. Daher verwenden wir es nicht.',
        error: 'Ihre Pupille ist auf diesem Foto zu weit, um Ihre eigene Iris zu restaurieren. Bitte nehmen Sie es mit den Schritten unten neu auf.',
        retakeLine: 'Ihre Pupille ist auf dieser Aufnahme zu weit. Mehr Licht macht sie kleiner: Nehmen Sie sie mit eingeschaltetem Handylicht neu auf.',
        thumb: 'Pupille',
        steps: [
          'Mehr Licht macht Ihre Pupille kleiner: Schalten Sie das Handylicht ein (in der Kamera-App: Blitz an) oder lassen Sie jemanden das Auge mit einem zweiten Handy von der Seite beleuchten.',
          'Schalten Sie auch das Licht im Raum ein und geben Sie Ihrem Auge vor der Aufnahme ein paar Sekunden, damit sich die Pupille zusammenziehen kann.',
          CAMERA_DE,
          'Tippen Sie zum Scharfstellen auf die Iris, halten Sie das Smartphone ruhig und machen Sie 3-5 Aufnahmen.',
        ],
      },
      too_small: {
        title: 'Ihre Iris ist auf diesem Foto zu klein',
        reason: 'Ihre Iris ist auf diesem Foto so klein, dass zu wenig von ihrem eigenen Muster zu sehen ist. Daher verwenden wir es nicht.',
        error: 'Ihre Iris ist auf diesem Foto zu klein, um sie zu restaurieren. Bitte nehmen Sie es näher mit den Schritten unten neu auf.',
        retakeLine: 'Ihre Iris ist auf dieser Aufnahme zu klein. Gehen Sie näher heran: Rückkamera mit 2-fachem Zoom, etwa 10 cm vor dem Auge, sodass die Iris etwa ein Drittel des Bildes füllt.',
        thumb: 'klein',
        steps: [
          'Gehen Sie näher heran: Rückkamera mit 2-fachem Zoom, etwa 10 cm vor dem Auge, sodass die Iris etwa ein Drittel des Bildes füllt.',
          LIGHT_DE,
          FOCUS_DE,
          STEADY_DE,
        ],
      },
      // the whole face instead of one eye (api/analyze.py FAR_SHARE, 2026-11-26): only one eye, close; the zoom line and the mirror tip are the capture tips' own words
      too_far: {
        title: 'Auge zu weit weg. Nur das Auge, von nah',
        reason: 'Auf diesem Foto ist das ganze Gesicht, daher ist Ihre Iris zu klein.',
        error: 'Nur ein Auge im Bild, nicht das ganze Gesicht. Rückkamera, etwa 10 cm vor dem Auge.',
        retakeLine: 'Nur ein Auge im Bild, nicht das ganze Gesicht. Rückkamera, etwa 10 cm vor dem Auge.',
        thumb: 'zu weit',
        steps: ['Nur ein Auge im Bild, nicht das ganze Gesicht', 'Rückkamera, 2-fach Zoom, 10 cm Abstand', 'Allein? Im Spiegel sehen Sie den Bildschirm'],
      },
      eyelid: {
        title: 'Ihr Augenlid verdeckt einen Teil Ihrer Iris',
        reason: 'Auf diesem Foto liegt ein Teil Ihrer Iris unter dem Augenlid oder den Wimpern. Daher verwenden wir es nicht.',
        error: 'Ihr Augenlid verdeckt auf diesem Foto einen Teil Ihrer Iris. Bitte nehmen Sie es mit den Schritten unten neu auf.',
        retakeLine: 'Ihr Augenlid verdeckt auf dieser Aufnahme einen Teil Ihrer Iris. Schauen Sie gerade in die Kamera, öffnen Sie das Auge weit und heben Sie das Oberlid sanft mit einer Fingerspitze an.',
        thumb: 'Lid',
        steps: [
          'Schauen Sie gerade in die Kamera, nicht schräg: Bei einem seitlichen Blick schiebt sich das Oberlid über die Iris.',
          'Öffnen Sie das Auge weit und heben Sie das Oberlid sanft mit einer Fingerspitze an, damit weder Haut noch Wimpern oder Wimperntusche über der Iris liegen.',
          CAMERA_DE,
          'Tippen Sie zum Scharfstellen auf die Iris, halten Sie das Smartphone ruhig und machen Sie 3-5 Aufnahmen.',
        ],
      },
    } satisfies Record<BlockReason, BlockCopy>,
    blockedOther: {
      title: 'Zu wenig Details, um Ihre eigene Iris zu restaurieren',
      reason: 'Auf diesem Foto ist zu wenig von Ihrem eigenen Irismuster zu sehen, um es zu restaurieren. Daher verwenden wir es nicht.',
      error: 'Dieses Foto zeigt zu wenig von Ihrer eigenen Iris, um sie zu restaurieren. Bitte nehmen Sie es mit den Schritten unten neu auf.',
      retakeLine: 'Diese Aufnahme zeigt zu wenig von Ihrer eigenen Iris, um sie zu restaurieren. Machen Sie eine weitere nach der Anleitung.',
      thumb: 'nochmal',
      steps: [LIGHT_DE, CAMERA_DE, FOCUS_DE, STEADY_DE],
    } satisfies BlockCopy,
    guideTitle: 'Für die neue Aufnahme',
    noneUsable: (n: number) => (n === 2 ? 'Wir haben beide Fotos geprüft, keines ist verwendbar.' : `Wir haben alle ${n} Fotos geprüft, keines davon ist verwendbar.`),
    shotUnusable: 'Diese Aufnahme ist nicht verwendbar. Machen Sie eine weitere mit den Hinweisen oben.',
    shotsUnusable: 'Noch keine dieser Aufnahmen ist verwendbar. Machen Sie eine weitere mit den Hinweisen oben.',
    fullUnusable: (max: number) => `Keine dieser ${max} Aufnahmen ist verwendbar. Machen Sie eine weitere, um neu zu beginnen.`,
    detectedIris: 'Erkannte Iris',
    pupilNote: 'Eine Spiegelung auf der Pupille ist kein Problem: Wir bauen die Pupille als sauberes Schwarz neu auf.',
    lampFallback: 'Lampenlicht färbt das Weiße Ihres Auges, daher können die Farben wärmer wirken, als sie wirklich sind.',
    closer: 'Gehen Sie näher heran oder zoomen Sie, damit die Iris mehr vom Bild füllt.',
  },

  collector: {
    header: (n: number, max: number) => `Aufnahme ${n} von ${max}`,
    shotAlt: (n: number) => `Aufnahme ${n}`,
    bestLabel: (k: number, d?: number) => `Aufnahme ${k}${d !== undefined ? ` (Detail ${d})` : ''}`,
    full: (max: number, best: string) => `Das sind ${max} Aufnahmen. Wir verwenden Ihre beste, ${best}.`,
    more: (left: number) => `Machen Sie bis zu ${left} weitere. Wir messen jede Aufnahme und behalten die beste.`,
    sharpEnough: 'Diese ist scharf genug.',
    bestSoFar: 'Das ist bisher Ihre beste Aufnahme.',
    lampSkipped: (n: number, best: string) => `Lampenlicht hat Aufnahme ${n} gefärbt, daher verwenden wir ${best}, Ihre beste Aufnahme in echten Farben.`,
    bestIs: (best: string) => `Ihre bisher beste ist ${best}. Diese verwenden wir.`,
    lastFailed: (note: string) => `Die letzte Aufnahme war nicht verwendbar: ${note} Ihre bisher beste Aufnahme bleibt erhalten.`,
    takeAnother: 'Weitere Aufnahme',
    useBest: 'Beste verwenden',
    useThis: 'Diese verwenden',
    startOver: 'Neu beginnen',
  },

  result: {
    beforeAfter: 'Vorher/Nachher',
    eyes: 'Augen auf diesem Kunstwerk',
    eyeLabel: (i: number) => `Auge ${i}`,
    sampleLabel: 'KI-generiertes Beispiel',
    yourPhoto: 'Ihr Foto',
    samplePhoto: 'KI-generiertes Beispiel',
    after: 'Studio-Makro',
    sliderBefore: 'Ihr Foto',
    sliderAfter: 'Restauriert',
    sliderLabel: 'Ihr Foto und die restaurierte Iris vergleichen',
    sliderValue: 'Foto {n} Prozent',
    // announced once, by a polite live region, when the studio has made the preview (release review, perf-a11y M3)
    previewReady: 'Ihre Vorschau ist fertig. Wählen Sie unten einen Stil.',
    // src/landing/copy.ts TRANSPARENCY_DE, word for word
    transparency: 'Die Farbe stammt aus Ihrem eigenen Foto. Wo Ihr Smartphone die feinsten Fasern nicht erfassen konnte, stellt unsere KI sie wieder her.',
    aiMaterial: 'Bei einigen Stilen sind das Pulver, die Flüssigkeit, die Flamme oder der Staub um Ihre Iris KI-erzeugtes Material aus einer gemeinsamen Bibliothek, sodass das Kunstwerk einer anderen Person dasselbe Stück enthalten kann. Ihre Iris behält die Farben, das Muster und die Anordnung Ihres Fotos; die feinsten Fasern werden, wie oben beschrieben, durch KI wiederhergestellt.',
    sampleNote: 'Dieses Auge ist das KI-generierte Beispiel, kein echtes Foto. Mit Ihrem eigenen Foto stammt die Farbe aus Ihrem Foto.',
    colourOff: 'Die Farben können leicht abweichen. Am natürlichsten sind sie mit Handylicht oder bei Tageslicht; gefällt es Ihnen, machen Sie einfach weiter.',
    pupilWide: 'Mehr Licht macht die Pupille kleiner und zeigt mehr von Ihrer Iris.',
    pupilLarge: 'Ihre Pupille ist groß: Mit Handylicht zieht sie sich zusammen, und mehr vom Muster Ihrer Iris wird sichtbar.',
    weakPhoto: 'Auf diesem Foto ist wenig vom Muster Ihrer Iris zu sehen, daher haben wir einen Teil ergänzt. Mit eingeschaltetem Handylicht wird das Kunstwerk Ihrem Auge ähnlicher.',
    how: 'So funktioniert es',
    did: {
      title: 'Was wir gemacht haben',
      glare: 'Spiegelungen entfernt.',
      sharp: 'Schärfe und feine Fasern herausgearbeitet.',
      colour: 'Das Licht ausgeglichen.',
      lid: 'Ihre eigene Iris unter dem Lid fortgesetzt.',
      nothing: 'Nichts darübergemalt: keine neuen Farben, kein Muster eines anderen Auges.',
      quality: (crop: number) => `Die eigene Kamera Ihres Smartphones nimmt das Foto in voller Qualität auf. Davon verwenden wir nur den Bereich Ihres Auges (höchstens ${crop} px) und restaurieren ihn; eine Datei in voller Größe (4096 px) würde aus dieser Restaurierung entstehen, nicht aus Ihrem Foto hochskaliert.`,
    },
    retakeEye: (i: number) => `Auge ${i} neu aufnehmen`,
    retakeOnly: 'Dieses Auge neu aufnehmen',
    replaceSample: 'Stattdessen Ihr eigenes Auge verwenden',
    removed: (i: number) => `Auge ${i} entfernt.`,
    undo: 'Rückgängig',
    sampleArtwork: 'Beispiel-Kunstwerk',
    sampleBadge: 'KI-generiertes Beispiel',
    sampleTitle: 'KI-generiertes Beispiel',
    sampleArtworkNote: 'Nur aus dem KI-generierten Beispielauge erstellt, nicht aus einem echten Foto.',
    mixedArtworkNote: 'Dieses Kunstwerk enthält das KI-generierte Beispielauge, das kein echtes Foto ist.',
    upscaled: 'Kleines Foto: vor der Restaurierung hochskaliert.',
    badgeMacro: 'Studio-Makro',
    badgeFallback: 'Nur originalgetreu vergrößert',
    artwork: 'Ihr Kunstwerk',
    composing: 'Wird gestaltet…',
    wallLine: 'Als Druck bestellen Sie es, sobald Sie die Datei haben.',
    composeFailed: 'Diese Vorschau konnte nicht erstellt werden.',
    previewReduced: 'Vorschau verkleinert und mit Wasserzeichen.',
    previewFile: (square: boolean): string => (square
      ? 'Ihre Datei: 4096 px, scharf genug für einen Druck bis 60 x 60 cm.'
      : 'Ihre Datei: 4096 px an der längsten Seite, scharf genug für einen Druck mit bis zu 60 cm an dieser Seite.'),
    retry: 'Erneut versuchen',
    layout: 'Anordnung',
    style: 'Stil',
    save: 'Vorschau speichern',
    fileName: (style: string, n: number, sample: boolean) => `snapeyes-vorschau-${style}-${n}-${n === 1 ? 'auge' : 'augen'}${sample ? '-ki-generiertes-beispiel' : ''}.jpg`,
    addSecond: 'Zweites Auge hinzufügen',
    addAnother: 'Weiteres Auge hinzufügen',
    addHint: (left: number) => `Partner, Kind oder Ihr anderes Auge. Platz für ${left} ${left === 1 ? 'weiteres Auge' : 'weitere Augen'} auf diesem Kunstwerk.`,
    full: (max: number) => `Das sind ${max} Augen, mehr fasst ein Kunstwerk nicht.`,
    quota: (left: number, max: number) => `Kostenlose Vorschauen heute: noch ${left} von ${max}.`,
    remove: (i: number) => `Auge ${i} entfernen`,
    startOver: 'Neu beginnen',
    confirmStartOver: (n: number) => `Alle ${n} Augen verwerfen und neu beginnen?`,
    stored: 'Im Trainingsspeicher gesichert',

    reveal: {
      photo: 'Ihr Foto',
      iris: 'Ihre Iris',
      slider: 'Ihr Foto mit Ihrer restaurierten Iris vergleichen',
      valueText: 'Foto {n} Prozent',
      promise: 'Wir färben Ihre Iris nie um und tauschen sie nie gegen ein anderes Auge.',
      softTip: 'Ihr Foto ist klein, deshalb wirkt seine Hälfte weich. Gehen Sie näher heran oder nutzen Sie 2x Zoom für einen schärferen Vergleich.',
    },
  },

  picker: {
    groups: { one: 'Nur Sie', two: 'Sie zu zweit', family: 'Familie' },
    groupIntro: {
      one: 'Wenn Sie möchten, wählen Sie unten einen Effekt.',
      two: 'Für Ihren Partner: zwei Iriden, die sich treffen.',
      family: 'Für eine Familie: Jede Iris behält ihre eigene Farbe.',
    },
    groupSoon: 'Die Vorschau ist jetzt kostenlos. Bestellungen für diese Gruppe sind bald möglich.',
    countSoon: (n: number) => `Bestellungen für ${augen(n)} sind bald möglich.`,
    soonBuy: 'Dieser Stil ist bald erhältlich. Wählen Sie einen anderen, um jetzt zu bestellen.',
    retakeBuy: (total: number) => (total === 1
      ? 'Mit diesem Foto lässt sich noch nichts bestellen. Zum Bestellen nehmen Sie Ihr Auge neu auf.'
      : 'Mit diesen Fotos lässt sich noch nichts bestellen. Zum Bestellen nehmen Sie die unten genannten Augen neu auf.'),
    soonNote: 'Dieser Stil ist bald erhältlich.',
    soonLookBuy: (look: string) => `Die Variante ${look} ist bald erhältlich. Wählen Sie eine andere Variante oder einen anderen Stil, um jetzt zu bestellen.`,
    soonLookNote: (look: string) => `Die Variante ${look} ist bald erhältlich.`,
    listLabel: 'Stile für Ihre Augen',
    soon: 'Bald',
    recommended: 'Empfohlen',
    reasons: {
      'reason.solo_powder.own': 'Ihre eigenen Farben, zu Pulver geworden',
      'reason.solo_halo.own': 'Ihre eigenen Farben, zu Licht geworden',
      'reason.solo_gold.dark_brown': 'Gold lässt dunkelbraune Augen leuchten',
      'reason.solo_radiance.grey': 'Silbernes Licht für graue Augen',
      'reason.duo_collision_infinity.own': 'Zwei Iriden, eine Unendlichkeit',
      'reason.duo_kiss_collision.own': 'Zwei Welten, ein Ausbruch',
      'reason.duo_kiss_collision.dark_brown': 'Zwei Welten, ein Ausbruch',
      'reason.duo_kiss_collision.grey': 'Zwei Welten, ein Ausbruch',
      'reason.grp_collision.own': 'Jeder in seiner eigenen Farbe',
      'reason.grp_collision.dark_brown': 'Jeder in seiner eigenen Farbe',
      'reason.grp_collision.grey': 'Jeder in seiner eigenen Farbe',
    },
    lines: {
      'line.solo_clean': 'Ihre restaurierte Iris allein auf reinem Schwarz.',
      'line.solo_powder': 'Der Rand löst sich in Körner in den Farben Ihres Auges auf.',
      'line.solo_universe': 'Ihre Iris gestochen scharf vor derselben Iris, vergrößert und sanft unscharf.',
      'line.solo_splash': 'Der Rand hebt sich zu einer Krone aus Flüssigkeit.',
      'line.solo_gold': 'Ein feiner Goldring und ein Lichthof um die Iris.',
      'line.solo_radiance': 'Feine Lichtstrahlen in den Farben Ihrer eigenen Iris.',
      'line.solo_supernova': 'Sternenstaub sprüht vom Rand in den Farben Ihres Auges.',
      'line.solo_nebula': 'Ihre Iris leuchtet im Herzen eines Sternennebels.',
      'line.solo_sparks': 'Funken steigen vom Rand in den Farben Ihres Auges auf.',
      'line.solo_halo': 'Ihre Iris, von hinten in ihrer eigenen Farbe beleuchtet.',
      'line.solo_aurora': 'Vorhänge aus Nordlicht rund um Ihre Iris.',
      'line.solo_echo': 'Ihre Iris in ihrem eigenen Echo, die Fasern wie ein Tunnel.',
      'line.solo_galaxy': 'Spiralarme aus Sternen winden sich in ihren Farben um Ihre Iris.',
      'line.duo_galaxy': 'Zwei Iriden im Herzen einer Spiralgalaxie, jeder Arm in seinen eigenen Farben.',
      'line.grp_galaxy': 'Eine Galaxie für die ganze Familie, ein Arm in den Farben jedes Menschen.',
      'line.grp_powder': 'Jede Iris wird zu Staub in ihren Farben, in der Mitte mischen sie sich.',
    },
    tileAlt: (name: string) => `${name} an Ihren Augen: verkleinerte Vorschau mit Wasserzeichen`,
    tileMaking: (name: string) => `${name}: Die Vorschau wird erstellt`,
    tileFailed: 'Vorschau nicht erstellt',
    changed: {
      eyes: (from: string, to: string, n: number) => `${from} gibt es nicht für ${augen(n)}, deshalb haben wir ${to} gewählt.`,
      gate: (from: string, to: string, i: number) => `${from} braucht eine sauberere Iris, deshalb haben wir vorerst ${to} gewählt. Nehmen Sie Auge ${i} neu auf, um ${from} zu nutzen.`,
      reseal: (from: string, to: string, i: number) => `Um ${from} zu nutzen, erstellen Sie bitte die Vorschau von Auge ${i} neu. Vorerst haben wir ${to} gewählt.`,
      pupil: (from: string, to: string) => `${from} passt nicht zu dieser Pupillenform, deshalb haben wir ${to} gewählt.`,
    },
    chipRetake: 'Neu aufnehmen',
    chipLabel: (i: number) => `Auge ${i}: Neuaufnahme nötig`,
    advisory: (list: number[], total: number) => (total === 1
      ? 'Ein Lid oder eine Wimper liegt noch im Ring Ihrer Iris. Eine neue Aufnahme gibt ein saubereres Ergebnis.'
      : `${list.length === 1 ? `Auge ${list[0]}` : `Augen ${andList(list, 'und')}`}: Ein Lid oder eine Wimper liegt noch im Ring. Eine neue Aufnahme gibt ein saubereres Ergebnis.`),
    retake: {
      calm: 'Um die Stile zu zeigen, brauchen wir noch ein Foto.',
      manual: 'Kommen Sie nicht weiter? Schicken Sie Ihre besten Fotos an {link}, und wir sehen sie uns an.',
      noStyles: 'Für diese Anzahl von Augen kann noch kein Stil gezeigt werden. Entfernen Sie ein Auge oder schreiben Sie uns.',
    },
    stack: 'Ihre beiden Iriden unterscheiden sich stark in der Farbe, deshalb liegt eine vor der anderen.',
    widePupil: 'Ihre Pupillen sind weit, deshalb berühren sich die Iriden, statt sich zu überlappen.',
    options: {
      swap: 'Plätze tauschen',
      rotate: 'Plätze drehen',
      earlier: 'Weiter nach vorn',
      later: 'Weiter nach hinten',
      earlierLabel: (i: number) => `Auge ${i} im Kunstwerk weiter nach vorn setzen`,
      laterLabel: (i: number) => `Auge ${i} im Kunstwerk weiter nach hinten setzen`,
      centre: 'In die Mitte',
      centreLabel: (i: number) => `Auge ${i} in die Mitte des Kunstwerks setzen`,
      centreNote: 'Das erste Auge steht in der Mitte, die anderen kreisen darum. Wählen Sie oben ein Auge und setzen Sie es in die Mitte.',
      look: 'Variante',
    },
    names: {
      // the one quiet button that opens the words on the artwork (closed until pressed, open while a word is typed)
      open: '+ Name oder Datum hinzufügen',
      title: 'Worte auf dem Kunstwerk (optional)',
      nameFor: (i: number, total: number) => (total === 1 ? 'Name (optional)' : `Name für Auge ${i}`),
      date: 'Datum (optional)',
      datePlaceholder: 'Zum Beispiel 14. Juni 2026',
      family: 'Familienname (optional)',
      problem: {
        nameLong: (i: number, max: number) => `Der Name für Auge ${i} ist zu lang: höchstens ${max} Buchstaben.`,
        namesLong: (max: number) => `Die Namen sind zusammen zu lang: höchstens ${max} Buchstaben.`,
        glyph: (chars: string) => `Die Schrift des Kunstwerks kann ${chars} nicht darstellen. Bitte verwenden Sie einen anderen Buchstaben.`,
        dateLong: (max: number) => `Das Datum ist zu lang: höchstens ${max} Zeichen.`,
        familyLong: (max: number) => `Der Familienname ist zu lang: höchstens ${max} Buchstaben.`,
      },
    },
  },

  price: {
    title: 'Preis für dieses Kunstwerk',
    eyes: (n: number, style: string) => `${augen(n)} · ${style}`,
    black: (name: string, black: string, art: string) => `1 Auge: ${black} für ${name}, ${art} für jeden anderen Stil.`,
    duoOffer: (two: string) => `Mit einem zweiten Auge: ${two} für beide.`,
    extra: (two: string, further: string, max: number) => `Zwei Augen ${two}, dann +${further} für jedes weitere Auge, bis zu ${max} Augen.`,
    // src/landing/copy.ts de.pricing.notice, word for word
    notice: 'Bestellungen sind bald möglich - Ihre Vorschau ist schon heute kostenlos.',
    footnote: 'Sie würden eine digitale Datei ohne Wasserzeichen erhalten, 4096 px an der längsten Seite. Preise in Euro.',
    footnoteAud: 'Sie würden eine digitale Datei ohne Wasserzeichen erhalten, 4096 px an der längsten Seite. Preise in australischen Dollar (A$).',
    footnoteHuf: 'Sie würden eine digitale Datei ohne Wasserzeichen erhalten, 4096 px an der längsten Seite. Preise in ungarischen Forint (Ft).',
    footnoteUsd: 'Sie würden eine digitale Datei ohne Wasserzeichen erhalten, 4096 px an der längsten Seite. Preise in US-Dollar (US$).',
    demo: 'Dies ist eine Demo mit dem KI-generierten Beispielauge. Probieren Sie es mit Ihrem eigenen Auge, um Ihren Preis zu sehen.',
    sampleNotCounted: (k: number) => (k === 1
      ? 'Das KI-generierte Beispielauge ist nicht Teil einer Bestellung und wird daher nicht mitgezählt.'
      : `Die ${k} KI-generierten Beispielaugen sind nicht Teil einer Bestellung und werden daher nicht mitgezählt.`),
  },

  buy: {
    button: (price: string) => `${CHECKOUT_LEGAL.de.continueButton} · ${price}`,
    waitPreview: 'Die Vorschau für diese Auswahl wird noch erstellt. Sie können bestellen, sobald Sie sie sehen.',
    previewFailed: 'Bitte laden Sie zuerst die Vorschau für diese Auswahl (oben „Erneut versuchen“), damit Sie sehen, was Sie bestellen.',
    steps: {
      sync: 'Ihre Bestellung wird geprüft…',
      upload: (i: number, n: number) => (n > 1 ? `Auge ${i} von ${n} wird hochgeladen…` : 'Ihr Auge wird hochgeladen…'),
      arrange: 'Ihre Augen werden angeordnet…',
      checkout: 'Die sichere Zahlungsseite wird geöffnet…',
    },
    sample: (k: number): string => (k === 1
      ? 'Das KI-generierte Beispielauge kann nicht bestellt werden. Ersetzen Sie es durch Ihr eigenes Auge, um dieses Kunstwerk zu bestellen.'
      : 'Die KI-generierten Beispielaugen können nicht bestellt werden. Ersetzen Sie sie durch Ihre eigenen Augen, um dieses Kunstwerk zu bestellen.'),
    replaceSampleEye: (i: number) => `Auge ${i} durch Ihr eigenes ersetzen`,
    stale: (list: number[], total: number) => (total === 1
      ? 'Ihr Foto wurde vor mehr als 2 Tagen aufgenommen. Ein Foto kann innerhalb von 2 Tagen nach der Aufnahme bestellt werden. Bitte nehmen Sie es neu auf, um zu bestellen.'
      : `${list.length === 1 ? `Auge ${list[0]} wurde` : `Die Augen ${andList(list, 'und')} wurden`} vor mehr als 2 Tagen aufgenommen. Ein Foto kann innerhalb von 2 Tagen nach der Aufnahme bestellt werden. Bitte nehmen Sie ${list.length === 1 ? 'es' : 'sie'} neu auf, um zu bestellen.${list.length < total ? ' Ihre anderen Augen bleiben, wie sie sind.' : ''}`),
    cancelled: 'Zahlung abgebrochen. Es wurde nichts berechnet. Ihr Kunstwerk ist noch da: Sie können es ändern oder erneut bestellen.',
    cancelledLost: 'Zahlung abgebrochen. Es wurde nichts berechnet. Diese Seite konnte Ihre Vorschau nicht behalten. Bitte nehmen Sie Ihr Foto erneut auf.',
    close: 'Schließen',
    errors: {
      network: 'Wir konnten SnapEyes nicht erreichen. Bitte prüfen Sie Ihre Internetverbindung und versuchen Sie es erneut.',
      busy: 'Der Zahlungsdienst hat nicht geantwortet. Bitte versuchen Sie es gleich noch einmal.',
      payments: `Wir konnten die Zahlungsseite nicht öffnen. Bitte versuchen Sie es später erneut oder schreiben Sie an ${CONTACT_EMAIL}.`,
      too_large: 'Die Aufnahme eines Ihrer Augen ist zu groß zum Hochladen. Bitte nehmen Sie dieses Auge neu auf.',
      paused: `Neue Bestellungen sind für heute pausiert: Das tägliche Upload-Limit ist erreicht. Es wurde nichts berechnet. Bitte versuchen Sie es morgen erneut oder schreiben Sie an ${CONTACT_EMAIL}.`,
      too_many: `Diese Bestellung hat ihr Upload-Limit für heute erreicht (30 Uploads, Neuaufnahmen eingeschlossen). Es wurde nichts berechnet. Bitte versuchen Sie es morgen erneut oder schreiben Sie an ${CONTACT_EMAIL}.`,
      failed: `Beim Vorbereiten Ihrer Bestellung ist etwas schiefgelaufen. Bitte versuchen Sie es erneut oder schreiben Sie an ${CONTACT_EMAIL}.`,
      closed: 'Bestellungen sind noch nicht möglich.',
      plan_changed: 'Ihr Kunstwerk hat sich gerade geändert, deshalb haben wir die Vorschau neu erstellt. Bitte sehen Sie sie an und drücken Sie den Knopf dann erneut.',
      unavailable: 'Dieser Stil kann für Ihre Augen gerade nicht bestellt werden. Bitte wählen Sie einen anderen oder nehmen Sie das Auge neu auf.',
      print_unavailable: 'Drucke können gerade nicht bestellt werden. Sie können die digitale Datei allein bestellen.',
      print_changed: 'Der Preis des Drucks hat sich gerade geändert. Bitte sehen Sie ihn sich noch einmal an und drücken Sie dann den Knopf.',
      voucher: 'Ihr Geschenkgutschein konnte nicht eingelöst werden: Vielleicht wurde er schon eingelöst oder ist abgelaufen. Bitte prüfen Sie ihn noch einmal.',
    },
    namesBlocked: 'Bitte korrigieren Sie zuerst die Worte auf dem Kunstwerk (siehe unten).',
    footnote: 'Digitale Datei, 4096 px, ohne Wasserzeichen. Meist in wenigen Minuten fertig; den Link senden wir Ihnen per E-Mail.',
  },

  gift: {
    open: 'Ich habe einen Geschenkgutschein',
    label: 'Gutscheincode',
    apply: 'Einlösen',
    checking: 'Der Code wird geprüft',
    applied: (value: string) => `Geschenkgutschein: −${value}`,
    remove: 'Entfernen',
    toPay: (value: string) => `Zu zahlen: ${value}`,
    note: 'Der Gutschein wird eingelöst, wenn Sie die Zahlung abschließen. Was übrig bleibt, bleibt darauf.',
    errors: {
      format: 'Das ist kein Gutscheincode. Ein Code hat 12 Buchstaben und Ziffern, zum Beispiel ABCD-EFGH-JKLM.',
      unknown: 'Diesen Code kennen wir nicht. Bitte prüfen Sie ihn.',
      used: 'Dieser Gutschein wurde bereits eingelöst.',
      expired: 'Dieser Gutschein ist abgelaufen.',
      currency: 'Dieser Gutschein gilt nur für Bestellungen in Euro.',
      failed: 'Wir konnten den Code gerade nicht prüfen. Bitte versuchen Sie es noch einmal.',
    },
  },

  // the anonymous feedback box (src/try/Feedback.tsx, api/_lib/feedback.py)
  feedback: {
    title: { result: 'Wie gefällt Ihnen das Ergebnis?', retake: 'Hat Ihnen das weitergeholfen?' },
    hint: { result: 'Ein Tipp und, wenn Sie möchten, ein paar Worte. Es geht an die Person, die diese Bilder macht.', retake: 'Ein Tipp zeigt uns, was im Weg war.' },
    chips: {
      result: { love: 'Ich liebe es', likeness: 'Es sieht nicht aus wie mein Auge', colour: 'Die Farben stimmen nicht', style: 'Ich wollte einen anderen Stil', price: 'Der Preis ist mir zu hoch', other: 'Etwas anderes' },
      retake: { unclear: 'Ich verstehe nicht, was falsch ist', fine: 'Ich finde mein Foto in Ordnung', device: 'Mein Handy kann es nicht besser', only: 'Es ist das einzige Foto, das ich habe', effort: 'Es ist mir zu aufwendig', other: 'Etwas anderes' },
    },
    textLabel: 'Möchten Sie etwas hinzufügen? (freiwillig)',
    textHint: 'Bitte schreiben Sie keine Namen, E-Mail-Adressen oder Telefonnummern.',
    count: (n: number, max: number) => `${n} von ${max}`,
    send: 'Senden',
    sending: 'Wird gesendet',
    thanks: 'Danke. Es ist bei der Person angekommen, die diese Bilder macht.',
    textDropped: 'Danke. Wir haben Ihre Antwort gezählt, den Text aber nicht gespeichert, weil er Kontaktdaten oder einen Link zu enthalten schien.',
    textLost: 'Danke. Ihre Antwort ist angekommen, der Text konnte aber nicht gespeichert werden.',
    failed: 'Das hat nicht geklappt. Bitte versuchen Sie es gleich noch einmal.',
    privacy: 'Anonym: kein Name, keine E-Mail. Ein Text wird nach 90 Tagen gelöscht.',
  },

  study: {
    title: (shot: number, photos: number) => (photos > 1 ? `Familientest · Fotos ${shot - photos + 1}-${shot}` : `Familientest · Aufnahme ${shot}`),
    light: 'Licht bei dieser Aufnahme',
    lights: {
      window_daylight: 'Tageslicht am Fenster', room_lamp: 'Zimmerlampe', phone_torch: 'Handy-Taschenlampe', someone_helped: 'Jemand hat geholfen',
    } satisfies Record<LightAnswer, string>,
    comfort: 'Wie einfach war es? 1 schwer, 5 leicht',
    skip: 'Überspringen',
    thanks: 'Danke. Diese Antworten werden mit Ihrem nächsten Foto gesendet.',
    pending: (shots: number[]) => `Familientest: Ihre Antworten zu ${shots.length === 1 ? `Aufnahme ${shots[0]}` : `den Aufnahmen ${shots.join(', ')}`} wurden noch nicht gesendet. Sie gehen mit Ihrem nächsten Foto mit, zum Beispiel wenn Sie ein weiteres Auge hinzufügen. Wenn Sie die Seite jetzt schließen, gehen sie verloren.`,
  },
};

export const COPY: Record<Lang, TryCopy> = { en, de, lt, hu, hr, fi, et, lv, fr };

/** The copy of the page's current language (a live binding: importers see every switch). */
export let T: TryCopy = en;

/** Switch T to another language. Only TryApp calls this, right before it re-renders in that language. */
export function setCopyLang(l: Lang): void {
  T = COPY[l];
}

/** The word for a layout id in the page's current language ("Side by side", "Nebeneinander", "Greta", "Egymás mellett"). The words are not in
 *  the dictionaries above: api/_lib/layout_names.py is the one table (src/shared/layouts.ts), for the e-mails and the order page too. */
export const layoutLabel = (id: string): string => layoutName(T.lang, id, id);
