// Automatic capture's pure part (2026-12-11, the owner: "daryk automatinį, tinka"; the switch and the story are in ./logic.ts AUTO_DEFAULT): the detector that
// looks for an eye anywhere in the video (seeAll), the wait for the moment (watchStep) and the choice of the sharpest pictures (pickSharpest). No DOM, no
// React, so the ts tests hold it (suites/ts/live_auto.test.ts); a file of its own so it loads with the camera's chunk only (LiveCamera.tsx imports it).
//
// Written anew on 2027-01-02. The owner at his window: "it does not find it at all". His four photos were sharp, the eye in the middle, the server took them all, and the
// old rule said "not sharp" to every one: it read the sharpness off the pupil's edge, and a window mirrored on that edge (or a pupil that is soft by nature) spoils it.
// Before that, while he raised the phone, it had taken bushes for an eye. And a dark brown eye (pupil and iris one dark disc) was nearly always "at the side".
// So now: (1) finding the eye and its sharpness are two questions; (2) an eye needs two signs, a round dark pupil and brighter flanks on both sides of a circle around it
// (flanks); (3) the sharpness is the fine detail of the iris itself (fibres), which follows the server's own score; (4) it only decides how soon the pictures are taken:
// an eye that is held is always taken in the end, because the burst sends its sharpest pictures and the server judges them; (5) pictures without an eye are not sent
// (LiveCamera.tsx shoot). Measured on 219 real live photos of 12-03..01-02, one look at each (several a second in the view):
//   95 usable eyes: 83 found (the old rule: 55, and 9 more after six seconds), all 28 of the owner's (17); 20 of the 22 people (18);
//   70 photos of rooms, floors and skin: 2 taken for an eye (1).
import { tooDark } from './logic';

export const SEE_SIDE = 160;              // the picture the detector reads is drawn this wide, and as tall as it is (at most SEE_TALL times)
export const SEE_TALL = 1.78;
export const SEE_EVERY_MS = 140;          // about 7 looks a second
export const LOCK_MS = 500;               // an eye with clear detail this long: the moment
export const HOLD_MS = 1500;              // an eye held this long with some detail: the moment too, the lens has had its time
export const LAST_MS = 5000;              // an eye held this long, however soft: this phone gives no better, and the shutter would take the same
export const GAP_MS = 350;                // a blink or a bad look this short does not end the hold...
export const STEADY = 0.15;               // ...but an eye that jumps further than this part of the width between two looks starts it again (the phone is still moving, or it is no eye)
export const FOCUS_WAIT_MS = 400;         // after the focus on the eye is asked, before the first picture
export const REFOCUS_MS = 2000;           // while an eye is seen but not taken yet, the focus is asked there at most this often
export const HINT_AFTER_MS = 3000;        // no moment this long: the main reason in one short line...
export const HINT_EVERY_MS = 1000;        // ...refreshed at most once a second
export const TAP_AFTER_MS = 12000;        // no moment this long: the shutter is offered (it is on screen all the time)
export const AUTO_TAKES = 6;              // the burst takes this many usable pictures...
export const AUTO_KEEP = 4;               // ...and sends the sharpest this many (measured on the phone, the detector's own sharpness)
export const AUTO_MAX_TAKES = 8;          // burnt and black ones are taken again, as in the manual burst, at most this many in all
export const LOCK_TONE = { hz: 990, ms: 120 };   // the moment is found: one tone between the countdown's and the burst's ticks
export const LOCK_BUZZ = 60;
// The detector's rule, on gray pixels 0..255 of a square (side n).
export const PUPIL_SPREAD = 30;           // the middle grey minus the darkest spot: less, and nothing is dark enough to be a pupil (a flat or a dark frame)
export const PUPIL_CUT = 0.35;            // the pupil is what is darker than the darkest spot plus this part of the spread, joined to that spot
export const PUPIL_R_MIN = 0.026;         // its radius as a part of the width: smaller is an eye from afar...
export const PUPIL_R_MAX = 0.24;          // ...larger is no pupil, and no dark iris either (dark clothes, a shadow)
export const PUPIL_ASPECT = 1.7;          // its box at most this much longer than wide (a lid may cover a little)...
export const PUPIL_FILL = 0.5;            // ...and filled at least this much (a disc fills 0.79 of its box; a lash or a crease far less)
export const SEARCH = 0.45;               // the darkest spot is looked for this far from the square's middle
export const RING_STEP = 25;              // the ring around it (1.3 to 2.3 pupil radii) is at least this much brighter than the pupil
export const IRIS_OVER = 3;               // the iris is about this many pupils wide...
export const IRIS_R = 0.2;                // ...but no wider than twice this part of the width (or 1.15 of what was found): a dark brown eye is one dark disc already
export const CUT_LET = 0.25;              // this part of the iris may be outside the picture; more, and the eye is at the side
export const FLANKS_MIN = 0.45;           // the second sign (flanks)
export const CRISP = 0.1;                 // the detail (fibres) of a clearly sharp eye: what the median photo with a server score of 20 or more has
export const CRISP_SOFT = 0.04;           // less is plainly blurred
export const FIBRE_R = 0.2;               // the disc the detail is read from, a part of the square's side
export const LAMP_TOP = 215;              // the light's reflection in the pupil (withoutLamp): white at its top...
export const LAMP_STEP = 25;              // ...at least this much brighter than the dark around it that closes it in...
export const LAMP_R_MAX = 0.2;            // ...its radius, haze and all, at most this part of the side; the dark around it is darker than the middle grey by PUPIL_SPREAD
export const LAMP_CUT = 0.6;              // the pupil's cut on the second look, when the light's haze lies over the pupil too

/** The part of a w x h picture the detector reads (crop: our CSS zoom, 1 on a real zoom): all of the width the view shows, at most SEE_TALL times as tall, in the
 *  middle. With the back camera at the eye nobody sees the screen, so the eye is seldom in the middle. */
export function seeStrip(w: number, h: number, crop: number): { sx: number; sy: number; sw: number; sh: number } {
  const f = crop > 1 ? crop : 1, vw = w / f, vh = h / f, side = Math.round(Math.min(vw, vh)), sh = Math.min(Math.round(vh), Math.round(side * SEE_TALL));
  return { sx: Math.round((w - side) / 2), sy: Math.round((h - sh) / 2), sw: side, sh };
}

/** The square of a picture around an eye (at: its place in the strip's pixels, the strip drawn n wide): half the strip's width, inside the picture. The eye's detail is
 *  read from it, twice as large as in the strip. */
export function eyeCrop(strip: { sx: number; sy: number; sw: number }, n: number, at: { x: number; y: number }, w: number, h: number): { sx: number; sy: number; sw: number; sh: number } {
  const k = strip.sw / n, side = Math.round(strip.sw / 2);
  const from = (v: number, max: number) => Math.round(Math.max(0, Math.min(max - side, v - side / 2)));
  return { sx: from(strip.sx + (at.x + 0.5) * k, w), sy: from(strip.sy + (at.y + 0.5) * k, h), sw: side, sh: side };
}

export type Why = 'dark' | 'none' | 'far' | 'side' | 'blur';
export interface Pupil { x: number; y: number; r: number }
/** What one square shows: eye when a pupil of a fair size with a brighter ring is there and its iris is in the picture; otherwise the reason. */
export interface Seen { eye: boolean; why: Why | null; pupil: Pupil | null; step: number }
/** What the whole strip shows: the eye's place in the strip's pixels, and flanks, its second sign. */
export interface Found extends Seen { flanks: number }

/** RGBA pixels to gray (Rec. 601 luma, as meanLuma). */
export function grayOf(px: ArrayLike<number>): Float32Array {
  const g = new Float32Array(Math.floor(px.length / 4));
  for (let i = 0, j = 0; j < g.length; i += 4, j++) g[j] = 0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2];
  return g;
}

/** A box blur of radius rad (separable, edges clamped): the pupil becomes one solid blob, specks and lashes fade. */
function boxBlur(g: ArrayLike<number>, n: number, rad: number): Float32Array {
  const tmp = new Float32Array(n * n), out = new Float32Array(n * n), w = 2 * rad + 1;
  const at = (i: number) => Math.min(n - 1, Math.max(0, i));
  for (let y = 0; y < n; y++) {
    let s = 0;
    for (let k = -rad; k <= rad; k++) s += g[y * n + at(k)];
    for (let x = 0; x < n; x++) { tmp[y * n + x] = s / w; s += g[y * n + at(x + rad + 1)] - g[y * n + at(x - rad)]; }
  }
  for (let x = 0; x < n; x++) {
    let s = 0;
    for (let k = -rad; k <= rad; k++) s += tmp[at(k) * n + x];
    for (let y = 0; y < n; y++) { out[y * n + x] = s / w; s += tmp[at(y + rad + 1) * n + x] - tmp[at(y - rad) * n + x]; }
  }
  return out;
}

/** The value three quarters of the way up the square's grays (a 64-bin count): how lit the iris, the white and the skin are, whatever the pupil. */
export function quartile(g: ArrayLike<number>, n: number): number {
  const bins = new Uint32Array(64);
  for (let i = 0; i < n * n; i++) bins[Math.max(0, Math.min(63, Math.floor(g[i] / 4)))] += 1;
  let k = 0;
  for (let acc = 0; k < 63; k++) { acc += bins[k]; if (acc >= 0.75 * n * n) break; }
  return k * 4 + 2;
}

/** The middle grey of the square (a histogram's median). */
function middle(g: ArrayLike<number>, n: number): number {
  const hist = new Uint32Array(256);
  for (let i = 0; i < n * n; i++) hist[Math.max(0, Math.min(255, Math.round(g[i])))] += 1;
  let mid = 0;
  for (let acc = 0; mid < 255; mid++) { acc += hist[mid]; if (acc >= (n * n) / 2) break; }
  return mid;
}

/** The square with the light's reflection taken out of the pupil, or null when there is none. The phone's light sits beside the lens, so it shines back
 *  from inside the pupil: a white spot, often with a pale haze, and the pupil is no longer one dark disc (2026-12-31, the owner: "with the light on it does
 *  not find the iris, without it it does"). Every pixel is brought down to the brightest level it can be reached at from the border of the square (a flood
 *  from the border, brightest first); only what is closed in by darker pixels changes. Of that, only a spot that is white at its top (LAMP_TOP), near the
 *  middle, no larger than a pupil and closed in by the dark of a pupil is taken out: an iris inside its dark rim and a window's reflection stay as they are. */
export function withoutLamp(g: ArrayLike<number>, n: number): Float32Array | null {
  const N = n * n, lev = new Int16Array(N).fill(-1), next = new Int32Array(N), head = new Int32Array(256).fill(-1);
  const val = (i: number) => Math.max(0, Math.min(255, Math.round(g[i])));
  const push = (i: number, v: number) => { lev[i] = v; next[i] = head[v]; head[v] = i; };
  for (let k = 0; k < n; k++) for (const i of [k, (n - 1) * n + k, k * n, k * n + n - 1]) if (lev[i] < 0) push(i, val(i));
  for (let v = 255; v >= 0; v--) {
    while (head[v] >= 0) {
      const i = head[v], x = i % n; head[v] = next[i];
      for (const j of [x > 0 ? i - 1 : -1, x < n - 1 ? i + 1 : -1, i - n, i + n]) if (j >= 0 && j < N && lev[j] < 0) push(j, Math.min(v, val(j)));
    }
  }
  const seen = new Uint8Array(N), out = Float32Array.from(g), c = n / 2, dark = middle(g, n) - PUPIL_SPREAD;
  let found = false;
  for (let i0 = 0; i0 < N; i0++) {
    if (seen[i0] || val(i0) - lev[i0] < LAMP_STEP) continue;
    const part = [i0]; seen[i0] = 1;
    let top = 0, sx = 0, sy = 0, rim = 0;
    for (let k = 0; k < part.length; k++) {
      const i = part[k], x = i % n; top = Math.max(top, g[i]); rim = Math.max(rim, lev[i]); sx += x; sy += (i - x) / n;
      for (const j of [x > 0 ? i - 1 : -1, x < n - 1 ? i + 1 : -1, i - n, i + n]) if (j >= 0 && j < N && !seen[j] && val(j) - lev[j] >= LAMP_STEP) { seen[j] = 1; part.push(j); }
    }
    if (top < LAMP_TOP || rim > dark || part.length > Math.PI * (LAMP_R_MAX * n) ** 2) continue;
    if (Math.hypot(sx / part.length + 0.5 - c, sy / part.length + 0.5 - c) > 0.35 * n) continue;
    found = true;
    for (const i of part) out[i] = lev[i];
  }
  return found ? out : null;
}

/** Means over small boxes of a gray picture (w x h), from a running sum: box(x, y, k) is the mean of the (2k + 1) x (2k + 1) square at (x, y), cut at the edges. */
export function boxes(g: ArrayLike<number>, w: number, h: number): (x: number, y: number, k: number) => number {
  const W1 = w + 1, I = new Float64Array(W1 * (h + 1));
  for (let y = 0; y < h; y++) {
    let s = 0;
    for (let x = 0; x < w; x++) { s += g[y * w + x]; I[(y + 1) * W1 + x + 1] = I[y * W1 + x + 1] + s; }
  }
  return (x, y, k) => {
    const cx = Math.max(0, Math.min(w - 1, Math.round(x))), cy = Math.max(0, Math.min(h - 1, Math.round(y)));
    const x0 = Math.max(0, cx - k), x1 = Math.min(w, cx + k + 1), y0 = Math.max(0, cy - k), y1 = Math.min(h, cy + k + 1);
    return (I[y1 * W1 + x1] - I[y0 * W1 + x1] - I[y1 * W1 + x0] + I[y0 * W1 + x0]) / ((x1 - x0) * (y1 - y0));
  };
}

const FLANK_RAYS = [-25, -8, 8, 25, 40].map((a) => [Math.cos((a * Math.PI) / 180), Math.sin((a * Math.PI) / 180)]);   // further down than up: the upper lid hangs lower
/** The second sign of an eye: a dark circle that is brighter outside on its left and on its right alike (the iris between the whites, or the pupil inside a light iris).
 *  Circles of 0.7 to 3.6 pupil radii around the pupil are tried; the weaker side counts most, each side by its second worst and its middle rays (a lash or a
 *  reflection spoils one or two). 0.45 to 1 on most real eyes; a shadow, a bush, a crease have one good side at best. */
export function flanks(box: (x: number, y: number, k: number) => number, w: number, h: number, p: Pupil): number {
  let best = 0;
  for (let R = Math.max(4, 0.7 * p.r); R <= Math.min(3.6 * p.r, 0.36 * w); R *= 1.14) {
    const k = Math.max(1, Math.round(0.09 * R)), reach = 0.5 * Math.max(R, p.r), grid = Math.max(1, 0.17 * R);
    for (let dy = -reach; dy <= reach; dy += grid) {
      for (let dx = -reach; dx <= reach; dx += grid) {
        const x = p.x + dx, y = p.y + dy;
        if (x < 0 || y < 0 || x >= w || y >= h) continue;
        let weak = Infinity, sum = 0;
        for (const side of [-1, 1]) {
          const d = FLANK_RAYS.map(([c, s]) => {
            const out = box(x + side * c * 1.2 * R, y + s * 1.2 * R, k);
            return (out - box(x + side * c * 0.82 * R, y + s * 0.82 * R, k)) / (out + 12);
          }).sort((a, b) => a - b);
          const v = 0.5 * d[1] + 0.25 * (d[2] + d[3]);
          weak = Math.min(weak, v); sum += v;
          if (weak < 0.05) break;
        }
        if (weak >= 0.05) best = Math.max(best, weak + 0.15 * sum);
      }
    }
  }
  return best;
}

/** How much fine detail a disc of the square shows: the mean Laplacian over the mean grey. Of the measures tried on the real photos this one, around the eye, follows the
 *  server's own detail score best (rank correlation 0.84; the pupil's edge, the old measure, 0.44). */
export function fibres(g: ArrayLike<number>, n: number, cx: number, cy: number, rad = FIBRE_R * n): number {
  let lap = 0, sum = 0, k = 0;
  for (let y = Math.max(1, Math.floor(cy - rad)); y <= Math.min(n - 2, cy + rad); y++) {
    for (let x = Math.max(1, Math.floor(cx - rad)); x <= Math.min(n - 2, cx + rad); x++) {
      if (Math.hypot(x - cx, y - cy) > rad) continue;
      const i = y * n + x;
      lap += Math.abs(4 * g[i] - g[i - 1] - g[i + 1] - g[i - n] - g[i + n]); sum += g[i]; k += 1;
    }
  }
  return k ? lap / (sum + 12 * k) : 0;
}

/** What the detector sees in a square, the light's reflection taken out first. */
export function seeEye(g: ArrayLike<number>, n: number): Seen {
  const clean = withoutLamp(g, n);
  if (!clean) return lookAt(g, n);
  const first = lookAt(clean, n);
  return first.why === 'none' || first.why === 'far' ? lookAt(clean, n, LAMP_CUT) : first;
}

/** One look at the strip (gray, n wide and tall high): its middle, upper and lower square in turn. The first one with an eye that has both signs wins; otherwise the
 *  look that says the most: an eye at the side, one from afar, nothing; too dark when the middle is. */
export function seeAll(strip: Float32Array, n: number, tall: number): Found {
  const mid = Math.round((tall - n) / 2), tops = [...new Set([mid, 0, tall - n])];
  const RANK: Record<Why, number> = { side: 3, far: 2, dark: 1, none: 0, blur: 0 };
  let box: ReturnType<typeof boxes> | null = null;
  let best: Found | null = null;
  for (const top of tops) {
    const s = seeEye(strip.subarray(top * n, (top + n) * n), n);
    let f: Found = { ...s, flanks: 0 };
    if (s.pupil && s.why !== 'none') {
      box ??= boxes(strip, n, tall);
      const at = { ...s.pupil, y: s.pupil.y + top };
      const side = flanks(box, n, tall, at);
      f = side >= FLANKS_MIN ? { ...s, pupil: at, flanks: side } : { eye: false, why: 'none', pupil: null, step: s.step, flanks: side };
    }
    if (f.eye) return f;
    if (!best || RANK[f.why as Why] > RANK[best.why as Why]) best = f;
  }
  return best as Found;
}

/** One look at the square: a round dark spot of a pupil's size with a brighter ring around it. Otherwise the reason (dark: too dark; none: nothing like a pupil; far: a
 *  pupil too small; side: an eye cut by the left or the right edge of the picture). */
function lookAt(g: ArrayLike<number>, n: number, part = PUPIL_CUT): Seen {
  const no = (why: Why, pupil: Pupil | null = null, step = 0): Seen => ({ eye: false, why, pupil, step });
  // the light (2026-12-11): the brighter quarter of the square, not its mean, which a big pupil pulls down (the owner's close eye was "too dark" at a
  // mean of 70 in a lit room)
  if (tooDark(quartile(g, n))) return no('dark');
  const s = boxBlur(g, n, 2);
  // the middle grey (a histogram's median) and the darkest spot in the middle disc
  const mid = middle(s, n);
  const c = n / 2, search = SEARCH * n;
  let lo = 256, at = -1;
  for (let y = Math.floor(c - search); y < c + search; y++) {
    for (let x = Math.floor(c - search); x < c + search; x++) {
      if (Math.hypot(x + 0.5 - c, y + 0.5 - c) > search) continue;
      const v = s[y * n + x];
      if (v < lo) { lo = v; at = y * n + x; }
    }
  }
  if (at < 0 || mid - lo < PUPIL_SPREAD) return no('none');
  // the pupil: the dark pixels joined to that spot (4 neighbours), given up once larger than any pupil could be
  const level = lo + part * (mid - lo);
  const maxA = Math.PI * (PUPIL_R_MAX * n) ** 2;
  const seen = new Uint8Array(n * n), stack = new Int32Array(n * n);
  let top = 0, area = 0, sx = 0, sy = 0, sv = 0, bx0 = n, bx1 = 0, by0 = n, by1 = 0;
  stack[top++] = at; seen[at] = 1;
  while (top > 0) {
    const i = stack[--top], x = i % n, y = (i - x) / n;
    area += 1; sx += x; sy += y; sv += s[i];
    if (x < bx0) bx0 = x; if (x > bx1) bx1 = x; if (y < by0) by0 = y; if (y > by1) by1 = y;
    if (area > maxA) return no('none');
    for (const j of [x > 0 ? i - 1 : -1, x < n - 1 ? i + 1 : -1, y > 0 ? i - n : -1, y < n - 1 ? i + n : -1]) {
      if (j >= 0 && !seen[j] && s[j] < level) { seen[j] = 1; stack[top++] = j; }
    }
  }
  const px = sx / area, py = sy / area, r = Math.sqrt(area / Math.PI);
  const bw = bx1 - bx0 + 1, bh = by1 - by0 + 1;
  const pupil = { x: px, y: py, r };
  if (Math.max(bw, bh) / Math.min(bw, bh) > PUPIL_ASPECT || area / (bw * bh) < PUPIL_FILL) return no('none', pupil);
  // the ring: brighter than the pupil
  let rs = 0, rn = 0;
  const r0 = 1.3 * r, r1 = 2.3 * r;
  for (let y = Math.max(0, Math.floor(py - r1)); y <= Math.min(n - 1, Math.ceil(py + r1)); y++) {
    for (let x = Math.max(0, Math.floor(px - r1)); x <= Math.min(n - 1, Math.ceil(px + r1)); x++) {
      const d = Math.hypot(x - px, y - py);
      if (d >= r0 && d <= r1) { rs += s[y * n + x]; rn += 1; }
    }
  }
  const step = rn ? rs / rn - sv / area : 0;
  if (step < RING_STEP) return no('none', pupil, step);
  if (r < PUPIL_R_MIN * n) return no('far', pupil, step);
  const iris = Math.min(IRIS_OVER * r, Math.max(1.15 * r, IRIS_R * n)), let_ = CUT_LET * iris;
  if (px - iris < -let_ || px + iris > n + let_) return no('side', pupil, step);
  return { eye: true, why: null, pupil, step };
}

/** The score of a picture of the burst for keeping the sharpest: an eye's detail, always above a picture where none was found (scored by the detail of its middle). */
export const EYE_SCORE = 10;
export const scoreOf = (eye: boolean, detail: number): number => (eye ? EYE_SCORE : 0) + Math.min(EYE_SCORE - 1, detail);
/** The pictures of an automatic burst that may go: those with an eye, when there is one. None: the phone was turned away (2027-01-02, the owner: "it found something,
 *  but I tilted the phone", and four photos of bushes went out), so nothing is sent and the watch goes on. */
export const withEye = <P extends { score: number }>(pics: P[]): P[] => pics.filter((p) => p.score >= EYE_SCORE);

/** The `keep` best scored pictures, in the order they were taken (ties: the earlier one). */
export function pickSharpest<P extends { score: number }>(pics: P[], keep: number = AUTO_KEEP): P[] {
  const best = new Set(pics.map((p, i) => ({ p, i })).sort((a, b) => b.p.score - a.p.score || a.i - b.i).slice(0, keep).map((x) => x.i));
  return pics.filter((_, i) => best.has(i));
}

/** One look of the watch: an eye with both signs, how much detail it shows (fibres), where it is (parts of the width); why when there is none. */
export interface Look { eye: boolean; why: Why | null; crisp: number; at: { x: number; y: number } | null }
const NO_TALLY: Record<Why, number> = { dark: 0, none: 0, far: 0, side: 0, blur: 0 };
/** since: the eye is held since then; seenAt, at: the last look with it; crispSince: with clear detail on end since then. */
export interface Watch {
  t0: number; since: number | null; seenAt: number; at: { x: number; y: number } | null; crispSince: number | null;
  tally: Record<Why, number>; shownAt: number; why: Why | null; lock: boolean; orTap: boolean;
}
export const watchStart = (now: number): Watch => ({ t0: now, since: null, seenAt: -Infinity, at: null, crispSince: null, tally: { ...NO_TALLY }, shownAt: -Infinity, why: null, lock: false, orTap: false });
/** The wait for the moment: every look in turn. lock: an eye with clear detail for LOCK_MS, or held for HOLD_MS with some, or for LAST_MS at all. why: the most frequent
 *  reason of the looks since the last change (an eye plainly blurred counts as blur), from HINT_AFTER_MS on, changed at most every HINT_EVERY_MS; orTap from TAP_AFTER_MS on. */
export function watchStep(w: Watch, look: Look, now: number): Watch {
  if (w.lock) return w;
  let { since, seenAt, at, crispSince, why, shownAt } = w;
  if (look.eye) {
    const jumped = !!at && !!look.at && Math.hypot(look.at.x - at.x, look.at.y - at.y) > STEADY;
    if (since === null || jumped || now - seenAt > GAP_MS) { since = now; crispSince = null; }
    crispSince = look.crisp >= CRISP ? crispSince ?? now : null;
    seenAt = now; at = look.at;
  } else {
    crispSince = null;
    if (now - seenAt > GAP_MS) { since = null; at = null; }
  }
  const held = since === null ? 0 : now - since;
  const lock = look.eye && ((crispSince !== null && now - crispSince >= LOCK_MS) || (held >= HOLD_MS && look.crisp >= CRISP_SOFT) || held >= LAST_MS);
  let tally = { ...w.tally };
  const reason = look.eye ? (look.crisp < CRISP_SOFT ? 'blur' : null) : look.why;
  if (reason) tally[reason] += 1;
  if (now - w.t0 >= HINT_AFTER_MS && now - shownAt >= HINT_EVERY_MS) {
    const most = (['side', 'blur', 'far', 'dark', 'none'] as Why[]).reduce((a, b) => (tally[b] > tally[a] ? b : a));
    why = tally[most] > 0 ? most : null;
    tally = { ...NO_TALLY }; shownAt = now;
  }
  return { t0: w.t0, since, seenAt, at, crispSince, tally, shownAt, why, lock, orTap: now - w.t0 >= TAP_AFTER_MS };
}
