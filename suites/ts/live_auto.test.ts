// Automatic capture in the live camera (2026-12-11, the owner: "daryk automatinį, tinka"; src/try/livecam/see.ts seeEye and the wait, logic.ts autoOn): the detector on
// synthetic frames (a dark disc in a textured ring locks; a flat grey frame, a blurred eye, a dark frame, an eye off the middle and a textured frame with no
// eye do not), the wait (half a second of good looks, the reason after 3 s at most once a second, the shutter offered after 12 s), the sharpest 4 of 6, the
// test switch ?auto=1 and its words in every language. Loaded through Vite's module runner by scripts/run_ts_tests.mjs; returns its results.
import { readFileSync } from 'node:fs';
import { AUTO_DEFAULT, AUTO_KEY, TICK_TONE, COUNT_TONE, autoOn } from '../../src/try/livecam/logic';
import {
  AUTO_KEEP, AUTO_MAX_TAKES, AUTO_TAKES, FOCUS_WAIT_MS, HINT_AFTER_MS, HINT_EVERY_MS, LOCK_MS, LOCK_TONE, SEE_EVERY_MS, SEE_SIDE, TAP_AFTER_MS,
  edgeSharp, grayOf, pickSharpest, pictureScore, seeCrop, seeEye, watchStart, watchStep, withoutLamp, type Seen,
} from '../../src/try/livecam/see';
import { T, setCopyLang } from '../../src/try/copy';

type Row = [string, boolean, string?];
const N = SEE_SIDE;

/** A small seeded random (the frames are the same on every run). */
function rnd(seed: number): () => number {
  let x = seed >>> 0;
  return () => { x = (x * 1664525 + 1013904223) >>> 0; return x / 4294967296; };
}

/** An eye drawn on gray pixels: skin with a fine texture, an iris ring with radial fibres, a dark pupil; centre (cx, cy), pupil radius pr, iris radius ir. */
function eye(o: { cx?: number; cy?: number; pr?: number; ir?: number; skin?: number; iris?: number; pupil?: number; seed?: number } = {}): Float32Array {
  const { cx = N / 2, cy = N / 2, pr = 15, ir = 45, skin = 170, iris = 115, pupil = 14, seed = 7 } = o;
  const r = rnd(seed), g = new Float32Array(N * N);
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      const d = Math.hypot(x + 0.5 - cx, y + 0.5 - cy), a = Math.atan2(y - cy, x - cx);
      let v: number;
      if (d < pr) v = pupil + 4 * r();
      else if (d < ir) v = iris + 28 * Math.sin(23 * a + d / 3) + 14 * (r() - 0.5);
      else v = skin + 10 * (r() - 0.5);
      g[y * N + x] = v;
    }
  }
  return g;
}
/** A Gaussian blur (separable, edges clamped). */
function blur(g: Float32Array, sigma: number): Float32Array {
  const rad = Math.ceil(3 * sigma), k: number[] = [];
  let sum = 0;
  for (let i = -rad; i <= rad; i++) { const w = Math.exp(-(i * i) / (2 * sigma * sigma)); k.push(w); sum += w; }
  const kk = k.map((w) => w / sum), tmp = new Float32Array(N * N), out = new Float32Array(N * N);
  const at = (i: number) => Math.min(N - 1, Math.max(0, i));
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let s = 0; for (let i = -rad; i <= rad; i++) s += kk[i + rad] * g[y * N + at(x + i)]; tmp[y * N + x] = s; }
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let s = 0; for (let i = -rad; i <= rad; i++) s += kk[i + rad] * tmp[at(y + i) * N + x]; out[y * N + x] = s; }
  return out;
}
const scale = (g: Float32Array, f: number) => g.map((v) => v * f);
function texture(seed: number, base = 140, amp = 60): Float32Array {
  const r = rnd(seed), g = new Float32Array(N * N);
  for (let i = 0; i < g.length; i++) g[i] = base + amp * (r() - 0.5);
  return blur(g, 1.2);
}

export async function run(): Promise<Row[]> {
  const out: Row[] = [];
  const check = (name: string, ok: boolean, detail = '') => out.push([name, ok, detail]);
  const show = (s: Seen) => JSON.stringify({ ok: s.ok, why: s.why, luma: Math.round(s.luma), r: s.pupil && Math.round(s.pupil.r * 10) / 10, step: Math.round(s.step), sharp: Math.round(s.sharp * 1000) / 1000 });

  // ---- the detector
  const sharp = seeEye(eye(), N);
  check('a dark round pupil in the middle of a textured, brighter iris ring, in good light and sharp: the detector says ok', sharp.ok && sharp.why === null
    && !!sharp.pupil && Math.abs(sharp.pupil.x + 0.5 - N / 2) < 2 && Math.abs(sharp.pupil.r - 15) < 2, show(sharp));
  const small = seeEye(eye({ pr: 7, ir: 22 }), N), big = seeEye(eye({ pr: 26, ir: 70 }), N);
  const brown = seeEye(eye({ iris: 60, pupil: 12, skin: 175 }), N);
  check('smaller and larger eyes and a dark brown iris (a step of about 45 from the pupil) are found too', small.ok && big.ok && brown.ok, [show(small), show(big), show(brown)].join(' '));
  // SHARP_MIN was set on 300 real live photos on 2026-12-11 (0.17): a softness of 2 pixels of the square passes, as the photos the server accepted did
  const soft = [3, 4].map((s) => seeEye(blur(eye(), s), N));
  check('the same eye blurred by 3 and 4 pixels of the square: found, but not sharp (why blur), so no picture', soft.every((s) => !s.ok && s.why === 'blur' && !!s.pupil), soft.map(show).join(' '));
  const grey = seeEye(new Float32Array(N * N).fill(128), N);
  check('a flat grey frame: no pupil (why far)', !grey.ok && grey.why === 'far', show(grey));
  // the owner's close eye (2026-12-11): a pupil of 0.28 of the square, the mean under 70 only because of the pupil; it locks
  const close = seeEye(eye({ pr: 0.3 * N, ir: 0.48 * N }), N);
  check('a close eye with a big pupil (0.3 of the square) is found, and the big pupil does not make it too dark', close.ok, show(close));
  const dark = seeEye(scale(eye(), 0.35), N);
  check('the same eye in a dim room (a third of the light, mean luma under 70): too dark (why dark)', !dark.ok && dark.why === 'dark', show(dark));
  const off = seeEye(eye({ cx: N / 2 + 45, cy: N / 2 + 25 }), N);
  check('an eye off the middle of the circle: not taken (why far)', !off.ok && off.why === 'far', show(off));
  const room = [11, 12, 13].map((s) => seeEye(texture(s), N));
  check('a textured frame with no eye (a wall, a sleeve): not taken', room.every((s) => !s.ok && s.why === 'far'), room.map(show).join(' '));
  const lash = new Float32Array(N * N).fill(170);
  for (let y = 70; y < 90; y++) for (let x = 20; x < 140; x++) lash[y * N + x] = 20;
  check('a long dark bar (a lash, a crease) is not a pupil', seeEye(lash, N).why === 'far', show(seeEye(lash, N)));
  const noisy = (() => { const r = rnd(3), g = eye(); for (let i = 0; i < g.length; i++) g[i] += 16 * (r() - 0.5); return g; })();
  const noisySoft = (() => { const r = rnd(3), g = blur(eye(), 3); for (let i = 0; i < g.length; i++) g[i] += 16 * (r() - 0.5); return g; })();
  check('noise does not pass for sharpness: a noisy sharp eye is ok, a noisy blurred one is not', seeEye(noisy, N).ok && seeEye(noisySoft, N).why === 'blur',
    `${show(seeEye(noisy, N))} ${show(seeEye(noisySoft, N))}`);
  // the light's reflection in the pupil (2026-12-31, the owner: with the light on it did not find the iris): a white spot with a pale haze, small to large
  const lamp = (g: Float32Array, r: number, dx = 0, dy = 0, haze = 1.8) => g.map((v, i) => {
    const d = Math.hypot((i % N) + 0.5 - N / 2 - dx, Math.floor(i / N) + 0.5 - N / 2 - dy);
    return d < r ? 252 : v + (252 - v) * 0.4 * Math.exp(-(((d - r) / (haze * r)) ** 2));
  });
  const big26 = eye({ pr: 26, ir: 68 });
  const lit = [lamp(eye(), 3), lamp(eye(), 5), lamp(eye(), 7, 2, 1, 0.6), lamp(big26, 6), lamp(big26, 10, 0, 0, 1), lamp(big26, 10, 4, 2, 0.8)].map((g) => seeEye(g, N));
  check('with the light on: a white reflection with its haze in the pupil, small to large, in the middle or beside it, does not hide the eye', lit.every((s) => s.ok), lit.map(show).join(' '));
  const litSoft = seeEye(lamp(blur(eye({ pr: 26, ir: 68 }), 5), 8), N), wall = [21, 22, 23].map((s) => seeEye(lamp(texture(s, 110, 50), 7), N));
  check('the light does not make an eye of anything else: a blurred eye stays blurred, a wall with a bright spot is no eye', !litSoft.ok && wall.every((s) => !s.ok), [litSoft, ...wall].map(show).join(' '));
  const plain = eye();
  check('an eye without a reflection is read as before (nothing is taken out), and an iris inside a dark rim is no reflection', withoutLamp(plain, N) === null && withoutLamp(plain.map((v, i) => {
    const d = Math.hypot((i % N) + 0.5 - N / 2, Math.floor(i / N) + 0.5 - N / 2); return d > 43 && d < 48 ? 40 : v; }), N) === null);
  const e1 = edgeSharp(eye(), N, N / 2, N / 2, 15, 100), e2 = edgeSharp(blur(eye(), 2), N, N / 2, N / 2, 15, 100);
  check('the edge measure does not depend on the light: the same eye at 60 percent light gives the same sharpness', Math.abs(edgeSharp(scale(eye(), 0.6), N, N / 2, N / 2, 15, 60) - e1) < 0.01 && e1 > 2 * e2,
    JSON.stringify([e1, e2]));
  check('the square read: the darkness meter\'s crop made square (1280 x 720 with our 2x: the middle 180 x 180; a real zoom: the middle 360 x 360)',
    JSON.stringify(seeCrop(1280, 720, 2)) === JSON.stringify({ sx: 550, sy: 270, sw: 180, sh: 180 }) && JSON.stringify(seeCrop(1080, 1920, 1)) === JSON.stringify({ sx: 270, sy: 690, sw: 540, sh: 540 }),
    JSON.stringify([seeCrop(1280, 720, 2), seeCrop(1080, 1920, 1)]));
  const px = new Uint8ClampedArray([255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 100, 100, 100, 255]);
  check('RGBA to gray with the darkness meter\'s weights', Array.from(grayOf(px)).map((v) => Math.round(v)).join() === '76,150,29,100');

  // ---- the wait
  const ok: Pick<Seen, 'ok' | 'why'> = { ok: true, why: null }, far: Pick<Seen, 'ok' | 'why'> = { ok: false, why: 'far' };
  const walk = (looks: Pick<Seen, 'ok' | 'why'>[], every = SEE_EVERY_MS) => {
    let w = watchStart(0);
    const seen: { t: number; lock: boolean; why: string | null; orTap: boolean }[] = [];
    looks.forEach((l, i) => { w = watchStep(w, l, (i + 1) * every); seen.push({ t: (i + 1) * every, lock: w.lock, why: w.why, orTap: w.orTap }); });
    return seen;
  };
  const a = walk([far, ok, ok, ok, ok, ok]);
  const lockAt = a.find((s) => s.lock)?.t ?? -1;
  check('the moment: good looks for half a second on end (the first good one at 280 ms, locked at the look 500 ms or more after it)', LOCK_MS === 500 && lockAt === 840 && !a[4].lock,
    JSON.stringify(a.map((s) => s.lock)));
  const b = walk([ok, ok, ok, far, ok, ok, ok, ok, ok]);
  check('one bad look starts the half second again', !b.slice(0, 8).some((s) => s.lock) && b[8].lock, JSON.stringify(b.map((s) => s.lock)));
  const c = walk(Array.from({ length: 100 }, (_, i) => (i < 40 ? far : { ok: false, why: 'blur' as const })));
  const hintFrom = c.find((s) => s.why)?.t ?? -1;
  const changes = c.filter((s, i) => i > 0 && s.why !== c[i - 1].why);
  check('no moment: the main reason from 3 s on (far, then blur after the camera found the eye), changed at most once a second; the shutter offered from 12 s on',
    HINT_AFTER_MS === 3000 && HINT_EVERY_MS === 1000 && TAP_AFTER_MS === 12000 && hintFrom >= 3000 && hintFrom < 3000 + SEE_EVERY_MS && c.find((s) => s.why)?.why === 'far'
      && c[c.length - 1].why === 'blur' && changes.length === 2 && changes[1].t - changes[0].t >= HINT_EVERY_MS && (c.find((s) => s.orTap)?.t ?? -1) >= 12000 && !c.filter((s) => s.t < 12000).some((s) => s.orTap),
    JSON.stringify({ hintFrom, changes, orTap: c.find((s) => s.orTap)?.t }));
  const d = walk([...Array.from({ length: 30 }, () => ({ ok: false, why: 'dark' as const })), ...Array.from({ length: 4 }, () => far)]);
  check('the reason is the most frequent of the looks since the last change (dark, after a dim room)', d.find((s) => s.why)?.why === 'dark', JSON.stringify(d.filter((s) => s.why).map((s) => s.why)));

  // ---- the burst keeps the sharpest
  const pics = [0.2, 0.9, 0.5, 0.1, 0.7, 0.6].map((score, i) => ({ score, i }));
  const kept = pickSharpest(pics);
  check('six pictures, the four sharpest sent, in the order they were taken; fewer than four: all', AUTO_TAKES === 6 && AUTO_KEEP === 4 && AUTO_MAX_TAKES >= AUTO_TAKES
    && kept.map((p) => p.i).join() === '1,2,4,5' && pickSharpest(pics.slice(0, 2)).length === 2 && pickSharpest([{ score: 1, i: 0 }, { score: 1, i: 1 }], 1)[0].i === 0,
    JSON.stringify(kept.map((p) => p.i)));
  const sc = [pictureScore(eye(), N), pictureScore(blur(eye(), 1.5), N), pictureScore(blur(eye(), 3), N), pictureScore(texture(11), N), pictureScore(new Float32Array(N * N).fill(128), N)];
  check('the score of a picture: a sharp eye over a softer one over a blurred one, any eye over a frame with none', sc[0] > sc[1] && sc[1] > sc[2] && sc[2] > sc[3] && sc[3] >= sc[4],
    JSON.stringify(sc.map((v) => Math.round(v * 1000) / 1000)));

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
  check('the view: without auto everything as before (the countdown line, 4 pictures, the darkness meter); with it the detector, the moment\'s buzz and tone, a focus at the middle, then 6 pictures of which the sharpest 4 go',
    cam.includes('const want = auto ? AUTO_TAKES : BURST;') && cam.includes('}, (k) => setTaken(k), want, auto ? AUTO_MAX_TAKES : MAX_TAKES);') && cam.includes('const kept = auto ? pickSharpest(res.kept, AUTO_KEEP) : res.kept;')
      && cam.includes('if (auto) return;') && cam.includes('if (!auto || !ready || busy || finished || counting || locked || settling) return;') && cam.includes('buzz(LOCK_BUZZ);')
      && cam.includes('tone(audio, LOCK_TONE.hz, LOCK_TONE.ms);') && cam.includes('focusMiddle();') && cam.includes('}, FOCUS_WAIT_MS);') && cam.includes("c.focusMode = 'single-shot';")
      && cam.includes('{taken} / {want}') && cam.includes("${offer && !count && !locked && !busy ? 'ring-4 ring-gold' : ''}") && cam.includes('onClick={tapShutter}'));
  check('the moment\'s tone is its own (between the countdown\'s and the picture\'s), short; the focus has about 400 ms', LOCK_TONE.hz > COUNT_TONE.hz && LOCK_TONE.hz !== TICK_TONE.hz
    && LOCK_TONE.ms <= 150 && FOCUS_WAIT_MS >= 300 && FOCUS_WAIT_MS <= 600 && SEE_EVERY_MS >= 120 && SEE_EVERY_MS <= 170);

  // ---- the words, in every language
  const LANGS = ['en', 'de', 'lt', 'hu', 'hr', 'fi', 'et', 'lv', 'fr'] as const;
  const words = LANGS.map((l) => { setCopyLang(l); const c = T.capture; return [c.liveAuto, c.liveWhyDark, c.liveWhyFar, c.liveWhyBlur, c.liveOrTap]; });
  setCopyLang('en');
  const lt = words[2];
  check('the automatic words in all 8 languages: the line with the distance, three short reasons, the shutter offered; each language its own; the Lithuanian ones as the owner\'s',
    words.every((w) => w.every((x) => typeof x === 'string' && x.length > 1 && !/[\u2013\u2014]/.test(x)) && w[0].includes('10-15') && w[0].length <= 140 && w.slice(1).every((x) => x.length <= 40))
      && new Set(words.map((w) => w.join('|'))).size === LANGS.length
      && lt[0] === 'Atsukite telefoną į akį, apie 10-15 cm. Kai rainelė bus ryški, pyptelės ir nufotografuos pats. Nejudėkite.'
      && lt[1] === 'Per tamsu, prieikite prie lango' && lt[2] === 'Priartinkite telefoną prie akies' && lt[3] === 'Laikykite ramiai, šiek tiek toliau' && lt[4] === 'Arba paspauskite mygtuką',
    JSON.stringify(words.map((w) => w.slice(1))));
  return out;
}
