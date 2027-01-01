// Automatic capture's pure part (2026-12-11, the owner: "daryk automatinį, tinka"; the switch and the story are in ./logic.ts AUTO_DEFAULT): the detector that
// looks at the circle's part of the video (seeEye), the wait for the moment (watchStep) and the choice of the sharpest pictures (pickSharpest). No DOM, no
// React, so the ts tests hold it (suites/ts/live_auto.test.ts); a file of its own so it loads with the camera's chunk only (LiveCamera.tsx imports it).
import { centreCrop, tooDark } from './logic';

export const SEE_SIDE = 160;              // the small square the detector reads (the circle's part of the video, drawn this size)
export const SEE_EVERY_MS = 140;          // about 7 looks a second
export const LOCK_MS = 500;               // every look good for this long: the moment
export const FOCUS_WAIT_MS = 400;         // after the focus at the middle is asked, before the first picture
export const HINT_AFTER_MS = 3000;        // no moment this long: the main reason in one short line...
export const HINT_EVERY_MS = 1000;        // ...refreshed at most once a second
export const TAP_AFTER_MS = 12000;        // no moment this long: the shutter is offered (it is on screen all the time)
export const AUTO_TAKES = 6;              // the burst takes this many usable pictures...
export const AUTO_KEEP = 4;               // ...and sends the sharpest this many (measured on the phone, the detector's own sharpness)
export const AUTO_MAX_TAKES = 8;          // burnt and black ones are taken again, as in the manual burst, at most this many in all
export const LOCK_TONE = { hz: 990, ms: 120 };   // the moment is found: one tone between the countdown's and the burst's ticks
export const LOCK_BUZZ = 60;
// The detector's rule, on gray pixels 0..255 of the square (side n). Tuned on the sample eye drawn as the owner's test of 12-11 sees it (an iris about
// 0.6 of the circle) and on its blurred copies; real phones are not tried yet.
export const PUPIL_SPREAD = 30;           // the middle grey minus the darkest spot: less, and nothing is dark enough to be a pupil (a flat or a dark frame)
export const PUPIL_CUT = 0.35;            // the pupil is what is darker than the darkest spot plus this part of the spread, joined to that spot
export const PUPIL_R_MIN = 0.05;          // its radius as a part of the side: smaller is an eye from afar (0.03 until 2027-01-01: it took 18 of the 23 photos the
                                          // server then refused as too far, now 8 of 23, and none of the accepted ones is lost)...
export const WIDE_R_MIN = 0.03;           // ...and of the whole width's side
export const PUPIL_R_MAX = 0.42;          // ...larger is no pupil (a dark corner, a shadow); 0.25 refused the owner's own close eye (0.28) on 2026-12-11
export const PUPIL_OFF = 0.2;             // its centre at most this part of the side from the middle
export const PUPIL_ASPECT = 1.7;          // its box at most this much longer than wide (a lid may cover a little)...
export const PUPIL_FILL = 0.5;            // ...and filled at least this much (a disc fills 0.79 of its box; a lash or a crease far less)
export const RING_STEP = 25;              // the iris ring (1.3 to 2.3 pupil radii) is at least this much brighter than the pupil
export const SHARP_MIN = 0.24;            // the pupil's edge (edgeSharp); 0.17 from 2026-12-11 until the whole width was looked at too (2027-01-01). Together, on 347
                                          // real live photos of 12-02..01-01: 64 of the 84 the server accepted lock at once and 9 more after SOFT_AFTER_MS (before: 50),
                                          // none of the 97 with no eye, 22 of the 93 too blurry (as before), 7 of the 23 from too far (before: 18)
export const LAMP_TOP = 215;              // the light's reflection in the pupil (withoutLamp): white at its top...
export const LAMP_STEP = 25;              // ...at least this much brighter than the dark around it that closes it in...
export const LAMP_R_MAX = 0.2;            // ...its radius, haze and all, at most this part of the side; the dark around it is darker than the middle grey by PUPIL_SPREAD
export const LAMP_CUT = 0.6;              // the pupil's cut on the second look, when the light's haze lies over the pupil too

/** The square the detector reads from a w x h picture: the darkness meter's crop (the middle half of what the view shows, `crop` being our CSS zoom, 1 on
 *  a real zoom), made square on its shorter side. On a phone held upright with the track at 3x this is about the circle the view draws. */
export function seeCrop(w: number, h: number, crop: number): { sx: number; sy: number; sw: number; sh: number } {
  const r = centreCrop(w, h, (crop > 1 ? crop : 1) * 2), side = Math.min(r.sw, r.sh);
  return { sx: Math.round((w - side) / 2), sy: Math.round((h - side) / 2), sw: side, sh: side };
}

// The whole width (2027-01-01, the owner's own try: "on the balcony it did not find my iris at all, so I pressed it myself"; the eye was sharp and close, a
// seventh of the width right of the middle, and the screen said "bring the phone closer"). With the back camera at the eye nobody sees the screen, so the eye
// is seldom in the middle. Besides the middle square the picture's whole width is looked at, in three squares one above the other (wideCrop, WIDE_TOPS).
// Measured on 347 real live photos of 12-02..01-01, see SHARP_MIN.
export const WIDE_TALL = 1.4;             // the strip is the whole width and at most this much as tall...
export const WIDE_SHIFT = 0.2;            // ...its three squares sit this part of the width apart
export const WIDE_OFF = 0.3;              // a pupil this far from the square's middle is still taken (a part of the side)...
export const WIDE_SEARCH = 0.45;          // ...and one up to here is seen, to say that the eye is at the side
export const IRIS_OVER = 3;               // the iris is about this many pupils wide: all of it must be inside the picture, or the eye is at the side
export const WIDE_SHARP = 0.24;           // the edge's sharpness this look asks for (it is drawn half as large as the middle's, so its edges are harder)
export const SURE_SHARP = 0.3;            // a softer edge than this must stay good LOCK_SOFT_MS: the lens may still be finding the eye
export const LOCK_SOFT_MS = 1000;
export const MID_SOFT = 0.17;             // an eye in the middle is read twice as large there: where that look finds it softer than this, the whole-width look (to which a
                                          // soft edge seems hard) may not call it sharp...
export const SOFT_AFTER_MS = 6000;        // ...until the eye has been looked at this long: then it is the best this phone gives (the shutter would take the same picture)

/** The strip the whole-width look reads: all of the width the view shows (crop: our CSS zoom), at most WIDE_TALL times as tall, in the middle. */
export function wideCrop(w: number, h: number, crop: number): { sx: number; sy: number; sw: number; sh: number } {
  const r = centreCrop(w, h, crop > 1 ? crop : 1), side = Math.min(r.sw, r.sh), sh = Math.min(r.sh, Math.round(side * WIDE_TALL));
  return { sx: Math.round((w - side) / 2), sy: Math.round((h - sh) / 2), sw: side, sh };
}

export type Why = 'dark' | 'none' | 'far' | 'side' | 'blur';
export interface Seen { ok: boolean; why: Why | null; luma: number; pupil: { x: number; y: number; r: number } | null; step: number; sharp: number; soft?: boolean }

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

/** The fine detail over the coarse detail in a ring around (cx, cy) from r0 to r1: the root mean square of a Laplacian with neighbours 1 pixel away over
 *  that of one with neighbours 3 pixels away. Both grow with contrast alike, so the ratio does not depend on the light; blur takes the fine one away first.
 *  Noise counts as fine detail too, so it only ranks pictures where no pupil was found (pictureScore); the detector reads the pupil's edge (edgeSharp). */
export function sharpRatio(g: ArrayLike<number>, n: number, cx: number, cy: number, r0: number, r1: number): number {
  let s1 = 0, s3 = 0;
  const y0 = Math.max(3, Math.floor(cy - r1)), y1 = Math.min(n - 4, Math.ceil(cy + r1));
  const x0 = Math.max(3, Math.floor(cx - r1)), x1 = Math.min(n - 4, Math.ceil(cx + r1));
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      const d = Math.hypot(x - cx, y - cy);
      if (d < r0 || d > r1) continue;
      const i = y * n + x, c = 4 * g[i];
      const l1 = c - g[i - 1] - g[i + 1] - g[i - n] - g[i + n];
      const l3 = c - g[i - 3] - g[i + 3] - g[i - 3 * n] - g[i + 3 * n];
      s1 += l1 * l1; s3 += l3 * l3;
    }
  }
  return s3 > 0 ? Math.sqrt(s1 / s3) : 0;
}

/** How sharp the pupil's edge is: along 64 rays from the pupil's centre (0.5 to 1.7 radii, every half pixel, read between pixels), averaged in 16 groups of
 *  4 neighbouring rays (the edge is round, so this keeps the edge and averages the noise away), the steepest rise over 2 pixels as a part of that group's
 *  own step (the mean outside the edge, 1.35 to 1.7 radii, minus the mean inside, 0.5 to 0.65); the median of the 16 (a lash or a reflection spoils a few,
 *  not the median). Neither the light nor the iris's colour matter, only the width of the edge: a hard edge gives 0.5, one blurred by 2 pixels about 0.2. */
export function edgeSharp(g: ArrayLike<number>, n: number, cx: number, cy: number, r: number, step: number): number {
  if (!(step > 0) || !(r > 0)) return 0;
  const at = (x: number, y: number): number => {
    const x0 = Math.max(0, Math.min(n - 2, Math.floor(x))), y0 = Math.max(0, Math.min(n - 2, Math.floor(y)));
    const fx = Math.max(0, Math.min(1, x - x0)), fy = Math.max(0, Math.min(1, y - y0)), i = y0 * n + x0;
    return (g[i] * (1 - fx) + g[i + 1] * fx) * (1 - fy) + (g[i + n] * (1 - fx) + g[i + n + 1] * fx) * fy;
  };
  const RAYS = 64, GROUP = 4, t0 = 0.5 * r, t1 = 1.7 * r, len = Math.max(5, Math.floor((t1 - t0) * 2) + 1);
  const rises: number[] = [];
  for (let gi = 0; gi < RAYS / GROUP; gi++) {
    const prof = new Float64Array(len);
    let inside = true;
    for (let k = 0; k < GROUP && inside; k++) {
      const a = (2 * Math.PI * (gi * GROUP + k)) / RAYS, dx = Math.cos(a), dy = Math.sin(a);
      for (let j = 0; j < len; j++) {
        const t = t0 + j / 2, x = cx + dx * t, y = cy + dy * t;
        if (x < 0 || y < 0 || x > n - 1 || y > n - 1) { inside = false; break; }
        prof[j] += at(x, y) / GROUP;
      }
    }
    if (!inside) continue;
    let best = 0, inner = 0, ni = 0, outer = 0, no = 0;
    for (let j = 2; j + 2 < len; j++) best = Math.max(best, (prof[j + 2] - prof[j - 2]) / 2);
    for (let j = 0; j < len; j++) {
      const t = (t0 + j / 2) / r;
      if (t <= 0.65) { inner += prof[j]; ni += 1; } else if (t >= 1.35) { outer += prof[j]; no += 1; }
    }
    const local = (no ? outer / no : 0) - (ni ? inner / ni : 0);
    if (local >= step / 3) rises.push(best / local);       // a group whose edge is lost (a lid, a reflection) says nothing
  }
  if (!rises.length) return 0;
  rises.sort((a, b) => a - b);
  return rises[Math.floor(rises.length / 2)];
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

/** What the detector sees in the square, the light's reflection taken out first (its own hard edge would also pass for a sharp pupil). wide: the square is
 *  a part of the whole-width strip. */
export function seeEye(g: ArrayLike<number>, n: number, wide = false): Seen {
  const clean = withoutLamp(g, n);
  if (!clean) return lookAt(g, n, wide);
  const first = lookAt(clean, n, wide);
  return first.why === 'none' || first.why === 'far' ? lookAt(clean, n, wide, LAMP_CUT) : first;
}

/** Every look at one picture: the middle square first (gray, n x n), then the whole-width strip (gray, n wide and tall high), its middle before the upper
 *  and the lower part. The first good one wins (soft: an eye found, but not sharp yet, see MID_SOFT); otherwise the look that says the most: an eye at the side, an eye not sharp, an eye from afar. wide is the
 *  eye in the strip (its pixels) where that look found it, for the pictures' score (eyeCrop). */
export function seeAll(mid: ArrayLike<number>, n: number, strip: Float32Array, tall: number): Seen & { wide: Seen['pupil'] } {
  const first = seeEye(mid, n);
  if (first.ok || first.why === 'dark') return { ...first, wide: null };
  const top = (k: number) => Math.max(0, Math.min(tall - n, Math.round((tall - n) / 2 + k * WIDE_SHIFT * n)));
  const tops = [...new Set([top(0), top(-1), top(1)])];
  const RANK: Record<Why, number> = { side: 4, blur: 3, far: 2, none: 1, dark: 0 };     // the middle look's own side says only that the eye is elsewhere: it gives way
  const start: Seen & { wide: Seen['pupil'] } = { ...first, wide: null };
  let best = start;
  for (const y of tops) {
    const s = seeEye(strip.subarray(y * n, (y + n) * n), n, true);
    const at = s.pupil ? { ...s.pupil, y: s.pupil.y + y } : null;
    if (s.ok && at) {
      // the same eye as the middle look's: its own, finer reading of the edge counts
      const same = first.why === 'blur' && first.pupil && Math.hypot(n / 2 + (first.pupil.x - n / 2) / 2 - at.x, tall / 2 + (first.pupil.y - n / 2) / 2 - at.y) < 1.5 * at.r + 2;
      if (!same) return { ...s, wide: at };
      return first.sharp >= MID_SOFT ? { ...s, sharp: first.sharp, wide: at } : { ...s, ok: false, why: 'blur', sharp: first.sharp, soft: true, wide: at };
    }
    if (RANK[s.why as Why] > (best === start && best.why === 'side' ? 1 : RANK[best.why as Why])) best = { ...s, wide: at };
  }
  return best;
}

/** One look at the square: ok when the light is enough, a round pupil sits near the middle with a brighter iris around it, and its edge is
 *  sharp; otherwise the reason (dark: too dark; none: nothing like a pupil; far: a pupil too small; side: an eye cut by the edge of the picture or too near
 *  it; blur: an eye, not sharp). */
function lookAt(g: ArrayLike<number>, n: number, wide = false, part = PUPIL_CUT): Seen {
  let sum = 0;
  for (let i = 0; i < n * n; i++) sum += g[i];
  const luma = sum / (n * n);
  const no = (why: Why, pupil: Seen['pupil'] = null, step = 0, sharp = 0): Seen => ({ ok: false, why, luma, pupil, step, sharp });
  // the light (2026-12-11): the brighter quarter of the square, not its mean, which a big pupil pulls down (the owner's close eye was "too dark" at a
  // mean of 70 in a lit room)
  if (tooDark(quartile(g, n))) return no('dark');
  const s = boxBlur(g, n, 2);
  // the middle grey (a histogram's median) and the darkest spot in the middle disc
  const mid = middle(s, n);
  const c = n / 2, search = (wide ? WIDE_SEARCH : 0.35) * n;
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
  const maxA = Math.PI * (PUPIL_R_MAX * n) ** 2 * 1.5;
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
  if (r > PUPIL_R_MAX * n) return no('none', pupil);
  if (Math.max(bw, bh) / Math.min(bw, bh) > PUPIL_ASPECT || area / (bw * bh) < PUPIL_FILL) return no('none', pupil);
  const off = Math.hypot(px + 0.5 - c, py + 0.5 - c) > (wide ? WIDE_OFF : PUPIL_OFF) * n;
  const cut = wide && (px - IRIS_OVER * r < 0 || px + IRIS_OVER * r > n);
  // the iris ring: brighter than the pupil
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
  if (r < (wide ? WIDE_R_MIN : PUPIL_R_MIN) * n) return no('far', pupil, step);
  if (off || cut) return no('side', pupil, step);
  // sharp: the pupil's edge, on the pixels as they are (not the blurred copy)
  const sharp = edgeSharp(g, n, px, py, r, step);
  if (sharp < (wide ? WIDE_SHARP : SHARP_MIN)) return no('blur', pupil, step, sharp);
  return { ok: true, why: null, luma, pupil, step, sharp };
}

/** The square of a picture around an eye the whole-width look found (pupil: in the strip's pixels, the strip's side n): half the width, as the middle look's,
 *  so the score of a picture does not depend on where the eye was. */
export function eyeCrop(strip: { sx: number; sy: number; sw: number }, n: number, pupil: { x: number; y: number }, w: number, h: number): { sx: number; sy: number; sw: number; sh: number } {
  const k = strip.sw / n, side = Math.round(strip.sw / 2);
  const at = (v: number, max: number) => Math.round(Math.max(0, Math.min(max - side, v - side / 2)));
  return { sx: at(strip.sx + (pupil.x + 0.5) * k, w), sy: at(strip.sy + (pupil.y + 0.5) * k, h), sw: side, sh: side };
}

/** The score of one picture of the burst for keeping the sharpest: an eye's sharpness (seeEye found a pupil with its ring), always above a picture where
 *  none was found, which is scored by the same ratio over the middle disc. The square is the middle's, or the one around the eye (eyeCrop). */
export function pictureScore(g: ArrayLike<number>, n: number): number {
  const s = seeEye(g, n);
  if (s.pupil && s.step >= RING_STEP) return 10 + s.sharp;
  return sharpRatio(g, n, n / 2, n / 2, 0, 0.4 * n);
}

/** The `keep` best scored pictures, in the order they were taken (ties: the earlier one). */
export function pickSharpest<P extends { score: number }>(pics: P[], keep: number = AUTO_KEEP): P[] {
  const best = new Set(pics.map((p, i) => ({ p, i })).sort((a, b) => b.p.score - a.p.score || a.i - b.i).slice(0, keep).map((x) => x.i));
  return pics.filter((_, i) => best.has(i));
}

/** The wait for the moment: every look (seeAll) in turn. lock once all were good for LOCK_MS on end (LOCK_SOFT_MS while the edge is soft); why (the most frequent reason of the looks since the
 *  last change, an eye that was seen before nothing seen) from HINT_AFTER_MS on, changed at most every HINT_EVERY_MS; orTap from TAP_AFTER_MS on. */
const NO_TALLY: Record<Why, number> = { dark: 0, none: 0, far: 0, side: 0, blur: 0 };
export interface Watch { t0: number; okSince: number | null; tally: Record<Why, number>; shownAt: number; why: Why | null; lock: boolean; orTap: boolean }
export const watchStart = (now: number): Watch => ({ t0: now, okSince: null, tally: { ...NO_TALLY }, shownAt: -Infinity, why: null, lock: false, orTap: false });
export function watchStep(w: Watch, look: Pick<Seen, 'ok' | 'why' | 'soft'> & { sharp?: number }, now: number): Watch {
  if (w.lock) return w;
  const okSince = look.ok || (look.soft && now - w.t0 >= SOFT_AFTER_MS) ? (w.okSince ?? now) : null;
  let tally = { ...w.tally }, why = w.why, shownAt = w.shownAt;
  if (!look.ok && look.why) tally[look.why] += 1;
  if (now - w.t0 >= HINT_AFTER_MS && now - shownAt >= HINT_EVERY_MS) {
    const most = (['side', 'blur', 'far', 'dark', 'none'] as Why[]).reduce((a, b) => (tally[b] > tally[a] ? b : a));
    if (tally[most] > 0) why = most;
    tally = { ...NO_TALLY }; shownAt = now;
  }
  return { t0: w.t0, okSince, tally, shownAt, why, lock: okSince !== null && now - okSince >= ((look.sharp ?? 1) < SURE_SHARP ? LOCK_SOFT_MS : LOCK_MS), orTap: now - w.t0 >= TAP_AFTER_MS };
}
