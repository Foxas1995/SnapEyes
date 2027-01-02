// Automatic capture in the live camera (2026-12-11, the owner: "daryk automatinį, tinka"; src/try/livecam/see.ts seeEye and the wait, logic.ts autoOn): the detector on
// synthetic pictures (light and dark eyes, in the middle and anywhere else, with the light's reflection, with a window mirrored on the pupil; and things that are no eye), the
// detail it reads, the wait (watchStep), the pictures that may go, the test switch ?auto=1 and its words in every language. The real photos it was measured on are private and
// not here (see.ts has the numbers). Loaded through Vite's module runner by scripts/run_ts_tests.mjs; returns its results.
import { readFileSync } from 'node:fs';
import { AUTO_DEFAULT, AUTO_KEY, TICK_TONE, COUNT_TONE, autoOn } from '../../src/try/livecam/logic';
import {
  AUTO_KEEP, AUTO_MAX_TAKES, AUTO_TAKES, CRISP, CRISP_SOFT, EYE_SCORE, FLANKS_MIN, FOCUS_WAIT_MS, GAP_MS, HINT_AFTER_MS, HINT_EVERY_MS, HOLD_MS, LAST_MS, LOCK_MS, LOCK_TONE,
  REFOCUS_MS, SEE_EVERY_MS, SEE_SIDE, STEADY, TAP_AFTER_MS,
  eyeCrop, fibres, grayOf, pickSharpest, scoreOf, seeAll, seeStrip, watchStart, watchStep, withEye, withoutLamp, type Found, type Look, type Why,
} from '../../src/try/livecam/see';
import { T, setCopyLang } from '../../src/try/copy';

type Row = [string, boolean, string?];
const N = SEE_SIDE;

/** A small seeded random (the frames are the same on every run). */
function rnd(seed: number): () => number {
  let x = seed >>> 0;
  return () => { x = (x * 1664525 + 1013904223) >>> 0; return x / 4294967296; };
}

const W2 = 2 * N, H2 = 568, TALL = H2 / 2;       // a picture twice the strip's size (a phone held upright), so the eye's own square is not enlarged
interface Eye { cx: number; cy: number; pr: number; ir: number; iris?: number; white?: number; skin?: number }
/** An eye drawn on gray pixels: skin with a fine texture, the white (an almond around the iris), an iris ring with radial fibres, a dark pupil. */
function draw(o: Eye | null, seed = 7): Float32Array {
  const r = rnd(seed), g = new Float32Array(W2 * H2), { cx = 0, cy = 0, pr = 0, ir = 0, iris = 115, white = 205, skin = 150 } = o ?? {};
  for (let y = 0; y < H2; y++) {
    for (let x = 0; x < W2; x++) {
      const dx = x + 0.5 - cx, dy = y + 0.5 - cy, d = Math.hypot(dx, dy), a = Math.atan2(dy, dx);
      let v = skin + 10 * (r() - 0.5);
      if (o && d < pr) v = 14 + 4 * r();
      else if (o && d < ir) v = iris + 0.24 * iris * Math.sin(23 * a + d / 3) + 14 * (r() - 0.5);
      else if (o && (dx / (2.3 * ir)) ** 2 + (dy / (0.95 * ir)) ** 2 < 1) v = white + 6 * (r() - 0.5);
      g[y * W2 + x] = v;
    }
  }
  return g;
}
/** A Gaussian blur (separable, edges clamped). */
function blur(g: Float32Array, sigma: number, w = W2, h = H2): Float32Array {
  const rad = Math.ceil(3 * sigma), k: number[] = [];
  let sum = 0;
  for (let i = -rad; i <= rad; i++) { const q = Math.exp(-(i * i) / (2 * sigma * sigma)); k.push(q); sum += q; }
  const kk = k.map((q) => q / sum), tmp = new Float32Array(w * h), out = new Float32Array(w * h);
  const at = (i: number, n: number) => Math.min(n - 1, Math.max(0, i));
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0; for (let i = -rad; i <= rad; i++) s += kk[i + rad] * g[y * w + at(x + i, w)]; tmp[y * w + x] = s; }
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0; for (let i = -rad; i <= rad; i++) s += kk[i + rad] * tmp[at(y + i, h) * w + x]; out[y * w + x] = s; }
  return out;
}
const scale = (g: Float32Array, f: number) => g.map((v) => v * f);
function texture(seed: number, base = 140, amp = 60, soft = 1.2): Float32Array {
  const r = rnd(seed), g = new Float32Array(W2 * H2);
  for (let i = 0; i < g.length; i++) g[i] = base + amp * (r() - 0.5);
  return blur(g, soft);
}
/** A picture read the way the view reads it (LiveCamera.tsx looker): the strip at half the size, then the square around the eye, or the middle. */
function look(g: Float32Array): Found & { crisp: number } {
  const strip = new Float32Array(N * TALL);
  for (let y = 0; y < TALL; y++) for (let x = 0; x < N; x++) { const i = 2 * y * W2 + 2 * x; strip[y * N + x] = (g[i] + g[i + 1] + g[i + W2] + g[i + W2 + 1]) / 4; }
  const f = seeAll(strip, N, TALL), p = f.eye && f.pupil ? f.pupil : { x: N / 2, y: TALL / 2 }, q = eyeCrop(seeStrip(W2, H2, 1), N, p, W2, H2), sq = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) sq[y * N + x] = g[(y + q.sy) * W2 + x + q.sx];
  return { ...f, crisp: fibres(sq, N, 2 * p.x + 1 - q.sx, 2 * p.y + 1 - q.sy) };
}

export async function run(): Promise<Row[]> {
  const out: Row[] = [];
  const check = (name: string, ok: boolean, detail = '') => out.push([name, ok, detail]);
  const show = (s: Found & { crisp: number }) => JSON.stringify({ eye: s.eye, why: s.why, at: s.pupil && [Math.round(s.pupil.x), Math.round(s.pupil.y), Math.round(s.pupil.r * 10) / 10],
    flanks: Math.round(s.flanks * 100) / 100, crisp: Math.round(s.crisp * 1000) / 1000 });
  const C2 = { x: W2 / 2, y: H2 / 2 }, LIGHT: Eye = { cx: C2.x, cy: C2.y, pr: 24, ir: 68 };
  const on = (s: Found, e: Eye, far = 3) => !!s.pupil && Math.hypot(2 * s.pupil.x + 1 - e.cx, 2 * s.pupil.y + 1 - e.cy) < 2 * far;

  // ---- the eye
  const plain = look(draw(LIGHT));
  check('a light eye in the middle, sharp: an eye, its place is right, and its detail is clear', plain.eye && plain.why === null && on(plain, LIGHT) && plain.flanks >= FLANKS_MIN && plain.crisp >= CRISP, show(plain));
  // 2026-12-02..2027-01-02: pupil and iris of a dark brown eye are one dark disc; the old rule took it for a pupil, so its iris "was" three times as wide and it was nearly always at the side
  const browns = [0, -60, 60].map((dx) => ({ e: { ...LIGHT, cx: C2.x + dx, iris: 24, pr: 26, ir: 62 }, s: look(draw({ ...LIGHT, cx: C2.x + dx, iris: 24, pr: 26, ir: 62 })) }));
  check('a dark brown eye (pupil and iris one dark disc), in the middle and to both sides: an eye, not "at the side"', browns.every((b) => b.s.eye && on(b.s, b.e, 5)), browns.map((b) => show(b.s)).join(' '));
  const sizes = [[16, 44], [20, 90], [40, 92]].map(([pr, ir]) => look(draw({ ...LIGHT, pr, ir })));
  check('smaller and larger eyes, a narrow and a wide pupil: found', sizes.every((s) => s.eye), sizes.map(show).join(' '));
  const places = [[-75, 0], [75, 0], [0, -190], [0, 190], [60, 120], [-60, -150], [45, 0]].map(([dx, dy]) => { const e = { ...LIGHT, cx: C2.x + dx, cy: C2.y + dy }; return { e, s: look(draw(e)) }; });
  check('anywhere in the picture (left, right, near its top and its bottom, across): found, and the place is right', places.every((p) => p.s.eye && on(p.s, p.e)), places.map((p) => show(p.s)).join(' '));
  // the owner's four photos of 2027-01-02: sharp, and refused, because the window was mirrored on the upper edge of his pupil
  const mirrored = draw(LIGHT).map((v, i) => { const x = i % W2 - C2.x, y = Math.floor(i / W2) - C2.y; return Math.hypot(x, y) < 24 && y < -4 && x > -14 ? v + 48 + (x > 4 ? 18 : 0) : v; });
  const win = look(mirrored), softEdge = look(draw(LIGHT).map((v, i) => { const d = Math.hypot(i % W2 - C2.x, Math.floor(i / W2) - C2.y); return d > 17 && d < 33 ? 14 + ((v > 60 ? v : 115) - 14) * ((d - 17) / 16) : v; }));
  check('the owner\'s window: one mirrored on the pupil, or a pupil with a soft edge, hides neither the eye nor its detail', win.eye && win.crisp >= CRISP && softEdge.eye && softEdge.crisp >= CRISP, `${show(win)} ${show(softEdge)}`);
  const lamp = (g: Float32Array, r: number, dx = 0, dy = 0, haze = 1.8) => g.map((v, i) => {
    const d = Math.hypot((i % W2) + 0.5 - C2.x - dx, Math.floor(i / W2) + 0.5 - C2.y - dy);
    return d < r ? 252 : v + (252 - v) * 0.4 * Math.exp(-(((d - r) / (haze * r)) ** 2));
  });
  const wide = draw({ ...LIGHT, pr: 34, ir: 74 });
  const lit = [lamp(draw(LIGHT), 4), lamp(draw(LIGHT), 7, 3, 2, 0.8), lamp(wide, 8), lamp(wide, 12, 5, 3, 0.8)].map(look);
  check('with the light on (2026-12-31): its white reflection in the pupil, small to large, in the middle or beside it, does not hide the eye', lit.every((s) => s.eye), lit.map(show).join(' '));
  const flat = new Float32Array(N * N).fill(120);
  check('a square without a reflection is read as it is', withoutLamp(flat, N) === null);

  // ---- what is no eye, and why
  const grey = look(new Float32Array(W2 * H2).fill(128)), rooms = [11, 12, 13].map((s) => look(texture(s))), bushes = [21, 22, 23, 24, 25, 26].map((s) => look(texture(s, 120, 900, 5)));
  check('a flat grey picture, a wall, a sleeve: no eye', [grey, ...rooms].every((s) => !s.eye && s.why === 'none'), [grey, ...rooms].map(show).join(' '));
  check('dark spots everywhere (bushes outside the window, 2027-01-02): hardly ever an eye, and never twice at one place', bushes.filter((s) => s.eye).length <= 1, bushes.map(show).join(' '));
  // it passes the first sign (round, dark, a brighter ring around it on average), and only the second one turns it down
  const edge = look(new Float32Array(W2 * H2).map((_, i) => { const x = i % W2 - C2.x, y = Math.floor(i / W2) - C2.y; return Math.hypot(x, y) < 30 ? 100 : x < 0 && Math.abs(y) < 70 ? 132 : 180; }));
  check('a round dark spot with one bright side only (a shadow, a knob on an edge) is no eye: the second sign', !edge.eye && edge.why === 'none' && edge.step >= 25 && edge.flanks > 0 && edge.flanks < FLANKS_MIN, `${show(edge)} step ${edge.step}`);
  const bar = new Float32Array(W2 * H2).map((_, i) => { const x = i % W2, y = Math.floor(i / W2); return y > 264 && y < 304 && x > 40 && x < 280 ? 20 : 170; });
  const clothes = new Float32Array(W2 * H2).map((_, i) => (Math.hypot(i % W2 - C2.x, Math.floor(i / W2) - C2.y) < 95 ? 22 : 170));
  check('a long dark bar (a lash, a crease) and something dark and large (clothes) are no pupils', !look(bar).eye && !look(clothes).eye, `${show(look(bar))} ${show(look(clothes))}`);
  const cut = [look(draw({ ...LIGHT, cx: 30 })), look(draw({ ...LIGHT, cx: W2 - 30 }))], tiny = look(draw({ ...LIGHT, pr: 7, ir: 21 })), dim = look(scale(draw(LIGHT), 0.25));
  check('an eye cut by the edge of the picture, one from afar, one in the dark: each with its own reason', cut.every((s) => !s.eye && s.why === 'side') && !tiny.eye && tiny.why === 'far' && !dim.eye && dim.why === 'dark', [...cut, tiny, dim].map(show).join(' '));

  // ---- the detail
  const steps = [0, 1, 2, 3.5, 6].map((b) => look(b ? blur(draw(LIGHT), b) : draw(LIGHT)));
  check('blurred more and more the eye is still found and its detail falls: clear, then some, then plainly blurred', steps.every((s) => s.eye) && steps.every((s, i) => !i || s.crisp < steps[i - 1].crisp)
    && steps[0].crisp >= CRISP && steps[4].crisp < CRISP_SOFT, steps.map(show).join(' '));
  const less = look(scale(draw(LIGHT), 0.6));
  check('the detail does not depend on the light: at 60 percent of it nearly the same', Math.abs(less.crisp - plain.crisp) < 0.15 * plain.crisp, `${less.crisp} ${plain.crisp}`);
  check('the strip read: the whole width the view shows, at most 1.78 times as tall, in the middle (a phone held upright, a wide picture, our 2x zoom)',
    JSON.stringify([seeStrip(1080, 1920, 1), seeStrip(1280, 720, 1), seeStrip(1280, 720, 2), seeStrip(1080, 2400, 1)]) === JSON.stringify([{ sx: 0, sy: 0, sw: 1080, sh: 1920 }, { sx: 280, sy: 0, sw: 720, sh: 720 },
      { sx: 460, sy: 180, sw: 360, sh: 360 }, { sx: 0, sy: 239, sw: 1080, sh: 1922 }]), JSON.stringify([seeStrip(1080, 1920, 1), seeStrip(1280, 720, 1), seeStrip(1280, 720, 2), seeStrip(1080, 2400, 1)]));
  const around = eyeCrop(seeStrip(1080, 1920, 1), N, { x: 102, y: 116 }, 1080, 1920), corner = eyeCrop(seeStrip(1080, 1920, 1), N, { x: 158, y: 2 }, 1080, 1920);
  check('the detail is read around the eye: a square half as wide as the picture, inside it', around.sw === 540 && Math.abs(around.sx + 270 - 691.9) <= 1 && Math.abs(around.sy + 270 - 786.4) <= 1 && corner.sx === 540 && corner.sy === 0,
    JSON.stringify([around, corner]));

  const px = new Uint8ClampedArray([255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 100, 100, 100, 255]);
  check('RGBA to gray with the darkness meter\'s weights', Array.from(grayOf(px)).map((v) => Math.round(v)).join() === '76,150,29,100');

  // ---- the wait
  const eye = (crisp: number, x = 0.5, y = 0.9): Look => ({ eye: true, why: null, crisp, at: { x, y } }), miss = (why: Why): Look => ({ eye: false, why, crisp: 0, at: null });
  const walk = (looks: (i: number) => Look, until = 14000) => {
    let w = watchStart(0);
    const seen: { t: number; lock: boolean; why: string | null; orTap: boolean }[] = [];
    for (let i = 0, t = SEE_EVERY_MS; t <= until && !w.lock; i++, t += SEE_EVERY_MS) { w = watchStep(w, looks(i), t); seen.push({ t, lock: w.lock, why: w.why, orTap: w.orTap }); }
    return seen;
  };
  const lockAt = (looks: (i: number) => Look) => walk(looks).find((s) => s.lock)?.t ?? 0;
  const some = (CRISP + CRISP_SOFT) / 2;
  const t = { clear: lockAt(() => eye(CRISP)), some: lockAt(() => eye(some)), poor: lockAt(() => eye(CRISP_SOFT / 2)), none: lockAt(() => miss('none')) };
  check('an eye is always taken in the end: with clear detail after half a second, with some after a second and a half, plainly blurred after five (the phone gives no better); no eye, never',
    LOCK_MS === 500 && HOLD_MS === 1500 && LAST_MS === 5000 && t.clear >= 500 && t.clear < 1000 && t.some >= 1500 && t.some < 2000 && t.poor >= 5000 && t.poor < 5500 && t.none === 0, JSON.stringify(t));
  const blink = lockAt((i) => (i % 5 === 3 ? miss('none') : eye(some))), away = lockAt((i) => (i % 8 < 4 ? miss('none') : eye(some)));
  check('one or two bad looks (a blink) do not end the hold; half a second without the eye does', GAP_MS === 350 && blink > 0 && blink < 2500 && away === 0, JSON.stringify([blink, away]));
  const moving = lockAt((i) => eye(CRISP, 0.3 + 0.2 * (i % 3))), drift = lockAt((i) => eye(CRISP, 0.3 + 0.03 * i));
  check('the phone is being raised: an "eye" that jumps about is not held (2027-01-02, bushes were taken for one); a slow drift of the hand is', STEADY === 0.15 && moving === 0 && drift > 0 && drift < 1000, JSON.stringify([moving, drift]));
  const c = walk((i) => (i < 40 ? miss('far') : eye(CRISP_SOFT / 2, (i % 3) / 2)));
  const hintFrom = c.find((s) => s.why)?.t ?? -1, changes = c.filter((s, i) => i > 0 && s.why !== c[i - 1].why);
  check('no moment: the main reason from 3 s on (far, then blur once an eye is seen without detail), changed at most once a second; the shutter offered from 12 s on',
    HINT_AFTER_MS === 3000 && HINT_EVERY_MS === 1000 && TAP_AFTER_MS === 12000 && hintFrom >= 3000 && hintFrom < 3000 + SEE_EVERY_MS && c.find((s) => s.why)?.why === 'far'
      && c[c.length - 1].why === 'blur' && changes.length === 2 && changes[1].t - changes[0].t >= HINT_EVERY_MS && (c.find((s) => s.orTap)?.t ?? -1) >= 12000 && !c.filter((s) => s.t < 12000).some((s) => s.orTap),
    JSON.stringify({ hintFrom, changes, orTap: c.find((s) => s.orTap)?.t }));
  const d = walk((i) => (i < 30 ? miss('dark') : miss('far')), 5000);
  check('the reason is the most frequent of the looks since the last change (dark, after a dim room)', d.find((s) => s.why)?.why === 'dark', JSON.stringify(d.filter((s) => s.why).map((s) => s.why)));

  // ---- the burst: the pictures that may go, the sharpest of them
  const pics = [0.2, 0.9, 0.5, 0.1, 0.7, 0.6].map((score, i) => ({ score, i }));
  const kept = pickSharpest(pics);
  check('six pictures, the four sharpest sent, in the order they were taken; fewer than four: all', AUTO_TAKES === 6 && AUTO_KEEP === 4 && AUTO_MAX_TAKES >= AUTO_TAKES
    && kept.map((p) => p.i).join() === '1,2,4,5' && pickSharpest(pics.slice(0, 2)).length === 2 && pickSharpest([{ score: 1, i: 0 }, { score: 1, i: 1 }], 1)[0].i === 0,
    JSON.stringify(kept.map((p) => p.i)));
  const score = (g: Float32Array) => { const s = look(g); return scoreOf(s.eye, s.crisp); }, sc = [score(draw(LIGHT)), score(blur(draw(LIGHT), 1.5)), score(blur(draw(LIGHT), 4)), score(texture(11))];
  check('the score of a picture: a sharp eye over a softer one over a blurred one, any eye over a picture with none however sharp', sc[0] > sc[1] && sc[1] > sc[2] && sc[2] > sc[3] && scoreOf(false, 99) < scoreOf(true, 0),
    JSON.stringify(sc.map((v) => Math.round(v * 1000) / 1000)));
  check('the phone turned away during the burst: the pictures without an eye stay behind, and with no eye in any nothing is left to send',
    withEye([{ score: EYE_SCORE + 0.1 }, { score: 0.4 }, { score: EYE_SCORE }]).length === 2 && withEye([{ score: 0.4 }, { score: 0.2 }]).length === 0);

  // ---- the switch: on for everybody since 2026-12-31 (AUTO_DEFAULT, the owner's phone found his eye); ?auto=0 and ?auto=1 are kept for the tab
  const mem = () => { const m = new Map<string, string>(); return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), removeItem: (k: string) => void m.delete(k), m }; };
  const s1 = mem();
  const seq = [autoOn('?auto=1&lang=lt', s1), autoOn('?lang=lt', s1), autoOn('?auto=0', s1), autoOn('', s1)];
  check('the switch: ?auto=1 turns it on for the tab (kept in sessionStorage), ?auto=0 off (kept too); everybody else gets AUTO_DEFAULT, which is on',
    AUTO_DEFAULT === true && seq.join() === 'true,true,false,false' && s1.m.get(AUTO_KEY) === '0' && autoOn('', mem()) && autoOn('?auto=2', mem()) && autoOn('', null) && !autoOn('?auto=0', null),
    JSON.stringify(seq));
  const app = readFileSync('src/try/TryApp.tsx', 'utf8'), cam = readFileSync('src/try/livecam/LiveCamera.tsx', 'utf8'), logic = readFileSync('src/try/livecam/logic.ts', 'utf8');
  check('the page: automatic only where the live camera is on and the switch says so; the sound opened inside the gold button\'s tap and handed to the view',
    app.includes('const AUTO = CAM && typeof window !== \'undefined\' && autoOn(') && app.includes('liveAudioRef.current = AUTO ? openAudio() : null;')
      && app.indexOf('liveAudioRef.current = AUTO ? openAudio()') > app.indexOf('const startCamera = () => {') && app.includes('auto={AUTO}') && app.includes('audio={liveAudioRef.current}')
      && !/from '\.\/livecam\/see'/.test(app) && !logic.includes("from './see'"));   // the detector stays out of /try's own chunk
  check('the view: without auto everything as before (the countdown line, 4 pictures, the darkness meter); with it the detector, the moment\'s buzz and tone, a focus on the eye, then 6 pictures of which the sharpest 4 go',
    cam.includes('const want = auto ? AUTO_TAKES : BURST;') && cam.includes('}, (k) => setTaken(k), want, auto ? AUTO_MAX_TAKES : MAX_TAKES);') && cam.includes('const kept = auto ? pickSharpest(good, AUTO_KEEP) : good;')
      && cam.includes('if (auto) return;') && cam.includes('if (!auto || !ready || busy || finished || counting || locked || settling) return;') && cam.includes('buzz(LOCK_BUZZ);')
      && cam.includes('tone(audio, LOCK_TONE.hz, LOCK_TONE.ms);') && cam.includes('if (!crispRef.current) focusEye(true);') && cam.includes('c.pointsOfInterest = [eyeRef.current ?? { x: 0.5, y: 0.5 }];') && cam.includes('}, crispRef.current ? LOCK_TONE.ms + 40 : FOCUS_WAIT_MS);') && cam.includes("c.focusMode = 'single-shot';")
      && cam.includes('{taken} / {want}') && cam.includes("${offer && !count && !locked && !busy ? 'ring-4 ring-gold' : ''}") && cam.includes('onClick={tapShutter}'));
  check('the view: an eye that is seen without clear detail gets the focus while the watch goes on; a burst the page took itself with no eye in any picture sends nothing and watches again, with the same sound; the facts say who took the pictures',
    REFOCUS_MS === 2000 && cam.includes('seen.crisp < CRISP && now - aimed >= REFOCUS_MS) { aimed = now; focusEye(false); }') && cam.includes('const good = own ? withEye(res.kept) : res.kept;')
      && /if \(own && !good\.length\) \{[^}]*givenRef\.current = audio;\s*lockRef\.current = false;[^}]*setLocked\(false\);\s*return;\s*\}/.test(cam) && cam.includes("own ? 'auto' : 'tap')"));
  check('the moment\'s tone is its own (between the countdown\'s and the picture\'s), short; the focus has about 400 ms', LOCK_TONE.hz > COUNT_TONE.hz && LOCK_TONE.hz !== TICK_TONE.hz
    && LOCK_TONE.ms <= 150 && FOCUS_WAIT_MS >= 300 && FOCUS_WAIT_MS <= 600 && SEE_EVERY_MS >= 120 && SEE_EVERY_MS <= 170);

  // ---- the words, in every language
  const LANGS = ['en', 'de', 'lt', 'hu', 'hr', 'fi', 'et', 'lv', 'fr'] as const;
  const words = LANGS.map((l) => { setCopyLang(l); const c = T.capture; return [c.liveAuto, c.liveWhyDark, c.liveWhyFar, c.liveWhyBlur, c.liveOrTap, c.liveWhySide]; });
  const none = LANGS.map((l) => { setCopyLang(l); return T.capture.liveWhyNone; });
  setCopyLang('en');
  const lt = words[2];
  check('the automatic words in all 8 languages: the line with the distance, four short reasons, the shutter offered; each language its own; the Lithuanian ones as the owner\'s',
    words.every((w) => w.every((x) => typeof x === 'string' && x.length > 1 && !/[\u2013\u2014]/.test(x)) && w[0].includes('10-15') && w[0].length <= 140 && w.slice(1).every((x) => x.length <= 45))
      && new Set(words.map((w) => w.join('|'))).size === LANGS.length
      && lt[0] === 'Atsukite telefoną į akį, apie 10-15 cm. Kai rainelė bus ryški, pyptelės ir nufotografuos pats. Nejudėkite.'
      && lt[1] === 'Per tamsu, prieikite prie lango' && lt[2] === 'Priartinkite telefoną prie akies' && lt[3] === 'Laikykite ramiai, šiek tiek toliau' && lt[4] === 'Arba paspauskite mygtuką' && lt[5] === 'Pasukite telefoną tiesiai į akį',
    JSON.stringify(words.map((w) => w.slice(1))));
  // nothing found: most often somebody alone, who cannot see the screen with the back camera at the eye (the owner's own try, 2027-01-01)
  check('no eye in view: the mirror is the advice, in every language, two short lines', none.every((x) => x.length <= 80 && !/[\u2013\u2014]/.test(x) && /mirror|Spiegel|veidrod|tükör|ogledalo|peili|peegl|spoguļ|miroir/i.test(x)) && new Set(none).size === LANGS.length, none.join(' | '));
  return out;
}
