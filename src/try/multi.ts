// Pure helpers for the multi-eye result: layouts the engine accepts, the canvas shape it returns, and the
// capture-study payloads (the price is src/shared/markets.ts priceMinor). No React and no DOM here.
import type { Analysis } from './shots';
import type { Lang } from '../shared/lang';
import { legacyLayoutsFor } from '../shared/styles';
import type { RevealParams } from '../reveal/revealMath';
import type { WideFrame } from '../reveal/wideFrame';

/** api/_lib/iris.py MULTI_MAX: the most eyes one artwork holds. */
export const MAX_EYES = 8;

/** A layout id (api/_lib/styles_registry.py names the ids each style takes, api/_lib/layout_names.py the words: src/shared/layouts.ts). Not a
 *  union: the ids are data of the registry, so a new layout needs no change here. A snapshot kept by an older page may carry an id the
 *  registry no longer offers for the eye count: effectiveLayout() then takes the default. */
export type Layout = string;

/** One finished eye. Only its restored iris and the small crop it came from are kept: the full-size photo
 *  is released as soon as the eye is done, so eight eyes never mean eight 12 MP photos in a phone tab.
 *  The page never holds the clean restoration (api/_lib/preview.py): it shows the display copy and hands the sealed
 *  copies back to the server, which alone can open them. */
export interface Eye {
  id: string;
  before: string;       // data URL: the iris crop cut from the customer's photo (at most 1400 px)
  image: string;        // base64 JPEG: the display copy /api/enhance returned (800 px, the preview watermark across
                        // the iris). From an older server (no sealed below): the clean restoration itself
  thumb: string;        // data URL: a 160 px copy of image for the eye chips
  sealed?: string;      // the clean restoration (1024 px), sealed by the server: what an order's draft uploads
  sealedSizes?: Record<string, string>;   // the same, sealed at the sides composeSide() asks for ("768", "560")
  pad: number;
  fallback: boolean;
  usedSr: boolean;
  stored: boolean;
  glarePct: number;
  lidPct?: number;      // the share of the iris an eyelid covered that /api/deglare filled from the iris itself (its lid_pct; api/_lib/lidcap.py): the result says so
  pupil?: number;       // the pupil's radius on the photo, in iris radii (/api/analyze quality.pupil_size): a wide one gets the one line that more light helps (pupilWide)
  diameterPx?: number;
  detail?: number;      // how much of the iris's own pattern the photo shows, 0 to 100 (/api/analyze quality.detail)...
  fidelity?: number;    // ...and how much of it the restoration kept, 0 to 1 (/api/enhance fidelity): together they say that part of the pattern is ours (weakPhoto)
  sample: boolean;      // the site's AI-generated demo eye, never a customer's
  wm?: Lang;            // the language the preview watermark of `image` is drawn in (the request's): when the page speaks another one, TryApp asks for the display copy again in it (api/enhance.py redisplay)
  colourOff: boolean;   // the engine's own colour check measured this restoration as off from the photo
  // what ordering this eye needs (./checkout.ts): null for the AI-generated sample, which is never ordered, and for
  // an eye brought back after the payment page (it is in the order by then). sealed above is the preview string
  // /api/enhance returned, byte for byte: the draft upload sends exactly that, and the server opens it.
  draft?: EyeDraft | null;
  // The Reveal (src/reveal, work package WP9). reveal: /api/enhance's numbers for it (the pupil, the registration shift, the restored edge, ok): absent for
  // the sample eye, from an older server, or when the server had no time for it; ok false means the cut is withheld (the strip is shown without it).
  // wide: the customer's photo cut to the Reveal's frame in this browser, while the page still held the photo (TryApp.process). It lives in memory only:
  // it is never uploaded and never saved, so the copy kept for the way back from the payment page leaves it out (TryApp.keepForReturn) and the Reveal
  // is then built again from `before`, the tight frame of the client crop.
  reveal?: RevealParams;
  wide?: WideFrame;
}

/** The restoration had to rebuild part of the pattern (2027-01-01). Of the 37 real eyes of December looked at side by side, those whose artwork showed a pattern the
 *  photo did not have read a fidelity under 0.5 (0.23 to 0.49), or a little more with almost no detail in the photo (under 16); the true ones, nearly all taken with
 *  the phone's light, read 0.52 and up. The result says so and offers the photo again with the light on; advice only, never for the sample. */
export const FIDELITY_WEAK = 0.5, FIDELITY_SOFT = 0.7, DETAIL_SOFT = 16;
export function weakPhoto(e: Pick<Eye, 'fidelity' | 'detail' | 'sample'>): boolean {
  if (e.sample || typeof e.fidelity !== 'number') return false;
  return e.fidelity < FIDELITY_WEAK || (typeof e.detail === 'number' && e.detail < DETAIL_SOFT && e.fidelity < FIDELITY_SOFT);
}

/** An eye as it is saved for the way back from the payment page (TryApp.keepForReturn): its draft (the work ticket, spent by then) and the Reveal's frame
 *  (memory only: never saved, never uploaded) stay out; the Reveal's numbers (about 150 bytes) go with it, so the way back builds the Reveal again from
 *  the client crop the copy keeps (`before`). */
export function savedEye(e: Eye): Omit<Eye, 'draft' | 'wide'> {
  const { draft: _draft, wide: _wide, ...rest } = e;
  return rest;
}

/** What an eye needs to be uploaded as a draft: the deglared crop its preview was made from (/api/deglare's crop) and
 *  its work ticket from /api/analyze. until: the local time (ms) after which the ticket is too old to use. */
export interface EyeDraft { crop: string; ticket: string; until: number }

/** The colour QA /api/enhance returns (api/_lib/iris.py colour_qa). All optional: an older server sends none. */
export interface ColourQa { ring_de00?: number | null; pupil_neutral?: boolean | null; ok?: boolean }

/** True only when the engine measured the ring colour and judged it off. A QA that could not measure
 *  (ring_de00 null) says nothing about the eye, so it never raises the note. */
export const colourOff = (qa: ColourQa | null | undefined): boolean =>
  !!qa && qa.ok === false && typeof qa.ring_de00 === 'number' && Number.isFinite(qa.ring_de00);

/** A pupil whose radius is this share of the iris radius or more is wide. The studio keeps the photo's pupil (it never paints iris into it), so the result says in
 *  one line that more light makes it smaller. 0.40 is the radius the engine itself treats as dilated (api/_lib/pupilgeo.py DISC_PUPIL_MAX). Measured on stored
 *  photos (2026-10-20): the owner's own eye 0.42 to 0.51 in three of his four photos (0.30 in the fourth); of 21 test photos 4 read 0.40 or more. */
export const PUPIL_WIDE = 0.40;

/** True when the photo's pupil (quality.pupil_size), or where its edge could not be read the restored one (the Reveal's rho), is PUPIL_WIDE or wider. Never for the
 *  AI-generated sample, which is no photo of the visitor's. */
export function pupilWide(e: Pick<Eye, 'pupil' | 'sample' | 'reveal'>): boolean {
  if (e.sample) return false;
  const r = typeof e.pupil === 'number' && Number.isFinite(e.pupil) ? e.pupil : e.reveal?.rho;
  return typeof r === 'number' && Number.isFinite(r) && r >= PUPIL_WIDE;
}

/** A pupil whose radius (the same share of the iris's diameter) is more than this is LARGE (the owner's decision of 2026-11-25: his own photo had a pupil of
 *  about half the iris and the artwork "looks odd"): the result shows a visible note with a button to photograph the eye again. Advice, never a refusal: the
 *  artwork can still be bought. Read from the same field as PUPIL_WIDE (quality.pupil_size of /api/analyze, else the Reveal's rho). */
export const PUPIL_LARGE = 0.45;

/** True when the eye's pupil is more than PUPIL_LARGE (never for the sample eye). */
export function pupilLarge(e: Pick<Eye, 'pupil' | 'sample' | 'reveal'>): boolean {
  if (e.sample) return false;
  const r = typeof e.pupil === 'number' && Number.isFinite(e.pupil) ? e.pupil : e.reveal?.rho;
  return typeof r === 'number' && Number.isFinite(r) && r > PUPIL_LARGE;
}

/** The eyes an order would be for: the AI-generated sample eye is never one of them. */
export const billableEyes = (list: readonly Eye[]): number => list.filter((e) => !e.sample).length;

/** The sealed iris /api/compose gets for this eye on an artwork of n eyes: the size composeSide(n) asks for (the
 *  server seals those sizes itself, api/_lib/preview.py COMPOSE_SIDES: a sealed iris cannot be shrunk here), else the
 *  nearest one the eye still has (a copy kept for the way back from the payment page may have dropped some), else
 *  null: an eye from an older server, which holds its clean image instead. */
export function sealedFor(e: Pick<Eye, 'sealed' | 'sealedSizes'>, n: number): string | null {
  const side = composeSide(n);
  const sizes = e.sealedSizes ?? {};
  const want = side ? sizes[String(side)] : e.sealed;
  if (want) return want;
  // largest first for a small artwork, smallest first for a crowded one (the request limit)
  const all = [e.sealed, sizes['768'], sizes['560']].filter((x): x is string => typeof x === 'string' && x.length > 0);
  return (side ? all.reverse() : all)[0] ?? null;
}

/** The sealed copies an eye keeps in the smaller copy of an artwork of n eyes saved for the way back from the payment
 *  page (TryApp keepForReturn). The page cannot shrink a sealed iris, so it leaves out the copy this artwork is least
 *  likely to be composed from again (the eyes are in the order by then, so no draft needs the full one): the 560 px
 *  one for one or two eyes, the full 1024 px one for three or more. Whatever the number of eyes becomes on the way
 *  back, sealedFor() then still finds a copy of at least 768 px. */
export function keptSealed(e: Pick<Eye, 'sealed' | 'sealedSizes'>, n: number): Pick<Eye, 'sealed' | 'sealedSizes'> {
  const sizes = e.sealedSizes ?? {};
  if (composeSide(n) && Object.keys(sizes).length) return { sealedSizes: { ...sizes } };
  const { '560': _s560, ...upper } = sizes;
  return { ...(e.sealed ? { sealed: e.sealed } : {}), ...(Object.keys(upper).length ? { sealedSizes: upper } : {}) };
}

/** One composed preview as /api/compose returned it. The rest is what the server said about the picture (api/compose.py): the canvas it drew, the design
 *  and any fallback it took (stack_contrast: one iris in front of the other; overlap_fallback: wide pupils, the irises touch), the identity of its plan
 *  (plan8 and plan8Core, sent back at checkout) and the options that applied (swap, rotate, look: what checkout is told). */
export interface Art {
  src: string; w: number; h: number; layout: string;
  canvas?: string | null; design?: string | null; fallback?: string | null; plan8?: string | null; plan8Core?: string | null; opts?: Record<string, unknown>;
}

/** The layouts n eyes can take, the first one the engine's default for that count: the table the six legacy styles share in the registry
 *  (api/_lib/styles_registry.py; api/_lib/iris.py LAYOUTS reads the same). The picker offers the legacy styles only, so this is its list. */
export const layoutsFor = (n: number): readonly Layout[] => legacyLayoutsFor(n);

/** The layout n eyes will be composed in: the wanted one when n can take it, else the engine's default. */
export function effectiveLayout(n: number, want: Layout | null | undefined): Layout {
  const options = layoutsFor(n);
  return want && options.includes(want) ? want : options[0] ?? 'single';
}

/** api/_lib/iris.py multi_canvas at 1024: (W, H) of the preview before the reply says so. This is the shape of the legacy layouts, which are
 *  the only ones the picker offers; the canvas of a v3 layout comes with the reply of the compose call that draws it. */
export function canvasSize(n: number, layout: Layout): { w: number; h: number } {
  const l = effectiveLayout(n, layout);
  const [a, b] = l === 'single' ? [1, 1] : l === 'duo' || l === 'fusion' ? [3, 2]
    : l === 'row' ? (n === 3 ? [2, 1] : [21, 9]) : [4, 5];
  return a >= b ? { w: 1024, h: Math.max(8, Math.round((1024 * b) / a)) } : { w: Math.max(8, Math.round((1024 * a) / b)), h: 1024 };
}

/** Side in px each restored iris is re-encoded at for /api/compose, or null to send it as it came (1024).
 *  The engine never needs more than 1.5x the pixels a disc shows: about 850 px for a duo, 650 for three or
 *  four discs, 430 for a galaxy, so these keep eight eyes far under the 4.4 MB request limit. */
export function composeSide(n: number): number | null {
  if (n <= 2) return null;
  return n <= 4 ? 768 : 560;
}

// The price of an artwork and how it is written: src/shared/markets.ts priceMinor and money, in the page's market.

// ---- capture study (?study=1): the owner's family test

export type LightAnswer = 'window_daylight' | 'room_lamp' | 'phone_torch' | 'someone_helped';
export const LIGHT_ANSWERS: readonly LightAnswer[] = ['window_daylight', 'room_lamp', 'phone_torch', 'someone_helped'];

/** Where the analysed photo came from. 'sample' is the site's own AI-generated demo eye, not a capture. */
export type ShotOrigin = 'camera' | 'gallery' | 'sample' | 'live';      // live: the page's own camera of ?cam=1 (src/try/livecam)

/** Sent with every /api/analyze request. w and h are the screen in CSS pixels. */
export interface DeviceInfo { ua: string; w: number; h: number; source: ShotOrigin }

/** The two answers about one analysed shot (or one gallery pick), sent with the NEXT analyze request. */
export interface StudyPayload {
  session: string;
  eye: number;          // which eye of the artwork was being captured, 1-based
  shot: number;         // the analysed shot these answers describe, counted over the whole visit, 1-based
  photos: number;       // how many photos that analysis covered (a gallery pick measures several at once)
  source: ShotOrigin;
  outcome: string;      // what the engine said about that shot: good / ok / weak / not_centred / no_eye, or the
                        // block_reason of a blocked shot (too_blurry, pupil_too_large, ...)
  light: LightAnswer | null;
  comfort: number | null;   // 1 hard .. 5 easy
}

/** Answers kept waiting at most: older ones are dropped first. Keeps the "study" object far under the
 *  engine's telemetry limits (24 fields, 1500 characters). */
export const STUDY_PENDING_MAX = 6;

/** What the engine said about one analysed shot, in one word for the study answers. A shot with no eye in it
 *  is never logged by the engine, so this word is the only trace of it. */
export function outcomeOf(a: Analysis | null | undefined): string {
  if (!a) return 'failed';
  if (!a.ok || !a.iris) return a.reason || 'no_eye';
  if (a.quality?.locked === false) return 'not_centred';
  // a blocked shot: the engine's own reason, word for word (a length-bounded text in the engine's telemetry), so
  // a reason this page does not know yet is still told apart in the study; 'blocked' if a server sent none
  if (a.quality?.blocked) return typeof a.quality.block_reason === 'string' && a.quality.block_reason ? a.quality.block_reason.slice(0, 40) : 'blocked';
  return a.quality?.verdict || 'ok';
}

/** The "study" object of an analyze request: the newest waiting answers in the agreed shape, plus every older
 *  answer no logged analyze has carried yet as prev1, prev2, ... (newest first). The engine logs only an
 *  analyze that found an eye, so answers that rode along with a no-eye shot are sent again this way. */
export function studyBody(list: readonly StudyPayload[]): Record<string, unknown> | null {
  const ready = list.filter(studyAnswered).sort((a, b) => b.shot - a.shot).slice(0, STUDY_PENDING_MAX);
  if (!ready.length) return null;
  const [newest, ...older] = ready;
  const out: Record<string, unknown> = { ...newest };
  older.forEach(({ eye, shot, photos, source, outcome, light, comfort }, i) => {
    out[`prev${i + 1}`] = { eye, shot, photos, source, outcome, light, comfort };
  });
  return out;
}

export const studyOn = (search: string): boolean => {
  try { return new URLSearchParams(search).get('study') === '1'; } catch { return false; }
};

export function deviceInfo(source: ShotOrigin): DeviceInfo {
  const ua = typeof navigator !== 'undefined' ? String(navigator.userAgent || '').slice(0, 300) : '';
  const w = typeof screen !== 'undefined' ? screen.width : 0;
  const h = typeof screen !== 'undefined' ? screen.height : 0;
  return { ua, w, h, source };
}

/** A study payload is worth sending only when at least one question was answered. */
export const studyAnswered = (s: StudyPayload | null): s is StudyPayload =>
  !!s && (s.light !== null || s.comfort !== null);
