// The checks of the motion of /try and /order (docs: the motion spec, sections 7, 8, 5.5, 11 and the Artwork Charter 2.2), in real Chrome, against a build
// (dist/) served the way Vercel serves it, with the API of the tools stood in for (scripts/lib/flowstub.mjs: the models are stubbed, nothing leaves this machine,
// every answer takes a moment so that the waiting screens can be looked at). Not part of `vite build` (it needs Chrome and a few minutes); run it after a build:
//   npm run build && npm run check:motion:flow
//   node scripts/check_motion_flow.mjs [--dist dist] [--only reduced,loops,arc,aperture,crossfade,order,slider,arrival,failsafe,failopen,shift,wiring,bundle,retake,guide] [--mutate-css "from@@to"]
// --mutate-css changes every stylesheet of the build on its way to the browser (every occurrence of `from` becomes `to`): a deliberate defect, to see that a check
// really fails. Example: replacing the reduced-motion clamp of the first rule (`:root:has(>body.fx) *{scroll-behavior:auto!important;transition-duration:.01ms!important;transition-delay:0s!important;animation:none!important}`) with
// `.wk-arc{animation:wk-rot 3.2s linear infinite}` takes the safety net away and leaks a loop into reduced motion: the `reduced` check must fail on the arc.
// (Taking the clamp away alone changes nothing: every moving rule is inside prefers-reduced-motion: no-preference anyway, the clamp is the second line of defence.)
// What it checks (each name is a value of --only):
//   reduced    prefers-reduced-motion: reduce, the whole flow of /try (capture, waiting, result) and of /order (making, ready): nothing animates at any moment, the
//              diagram, the checks and the rings are drawn, the arc stands still at 12 o'clock, the preview is there at once and never clipped, the slider rests at 50
//   loops      with motion: nothing loops at rest, the waiting screens hold exactly ONE loop (the arc: 22 percent of a ring, 1.5 px, 3.2 s, linear), a composing frame
//              one (the hairline), and the page never has more than one at any frame of the flow (BR-3)
//   arc        the waiting arc's own numbers, the customer's crop standing still (no filter, no glow, no animation on it), the real steps (a drawn check per finished
//              one, a still dot, the real seconds), the arc paused in a hidden tab
//   aperture   the first display of an artwork opens from the centre, circle(0) to circle(75) in 1.3 s, never before the picture has decoded, the watermarked picture
//              the server sent and no other, the frame's border back to rest; it never plays again for a style change; never on a restored session
//   crossfade  a second style: a second layer of opacity only, no scale, no clip, no blur, gone when it is over
//   order      /order: a ring per eye (dim, the arc, closed in the success colour with its check), the status dot (no spinner), the waiting hairline, the ready reveal
//              (the aperture after the picture has decoded, the hairline that passes once around the button), a page opened already ready (the picture there at the
//              first frame, never faded, only the words fade; the largest paint is the picture)
//   slider     the plain before and after slider sweeps once in every shape of window a customer really has (a phone upright and held sideways, a page zoomed to 200
//              percent, a short window): where the slider is taller than the window the window need only show 60 percent of what it can; a slider that is only part in
//              the window counts as seen after 3.5 s, one that is not in the window waits (review I3, M1)
//   arrival    the aperture is an event that is spent: it runs once, and a style chosen while it runs spends it too, so that the frame never opens again (review I3, m4);
//              a slow decode leaves the frame the composing status and hairline, never a black frame with nothing in it (m1)
//   failsafe   a decode that never comes, a browser that blocks every animation, an IntersectionObserver that never reports, a hidden tab: the picture is there
//              within 3.5 s, the slider is not left half hidden, nothing stays hidden, nothing stays clipped
//   failopen   /try and /order whose own script cannot be loaded (a flaky network, a content blocker, a deploy while the page was open): a message with a way out in
//              the visitor's language (a role=alert box in #root with the support address and a reload button), never a blank page (release review, perf-a11y M2)
//   shift      the layout shifts of the whole flow with motion are the same as with reduced motion (motion adds none: it moves transform, opacity and clip only)
//   wiring     the head script that skips the page transition for an order, a payment or the withdrawal form is in both pages; no html.mo (nothing is hidden until
//              a script reveals it); the landing's engine is not loaded by the tools
//   bundle     the first-load bytes of /try and /order (gzip): the motion adds at most the budget of the spec (CSS +2 kB each) and the numbers are printed
//   retake     (2026-10-14; the calm page of 2026-10-22) a single eye that fails the lid rule while the styles that can be bought are hard: what the visitor reads (the held tile is not
//              shown, no retake card, no warning sign, the buy card's one line with its own retake button) and that the way out works: no price, no waiver, no button to buy, no
//              "choose another", and the retake button opens the capture screen. Not about motion: the stand-in's `lid` eye
//   guide      (2026-10-22) the guide video of the capture screen (src/shared/GuideVideo.tsx): with motion it asks for the page language's file and plays by itself, muted,
//              inline and in a loop, at most 40 percent of the window tall so that the photo button stays on the first screen of a 412 x 915 phone (the steps come after the buttons since 2026-11-26); its
//              button pauses it and it stays paused; a hidden tab stops it. (Under reduced motion it waits with its poster and asks for nothing: the `reduced` check.)
//              Since 2026-12-10 it is below the tip about two people, so the check brings it into view before it expects it to play; 2027-01-01: howto-14
import { readFileSync, existsSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { launch, sleep } from './lib/cdp.mjs';
import { serve } from './lib/static.mjs';
import { flowApi } from './lib/flowstub.mjs';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
const dist = resolve(opt('--dist', join(ROOT, 'dist')));
const only = opt('--only') ? new Set(opt('--only').split(',')) : null;
const wants = (name) => !only || only.has(name);
const PHOTO = join(ROOT, 'public', 'assets', 'sample_eye_blue_1789706902835.jpg');   // the site's own AI-generated sample eye: an image file the file input can take
const KEY = 'a'.repeat(32);

const problems = [];
const fail = (check, msg) => { problems.push(`${check}: ${msg}`); console.log(`  FAIL ${check}: ${msg}`); };
const pass = (check, msg) => console.log(`  ok   ${check}: ${msg}`);
const expect = (check, cond, msg, okMsg = '') => { if (!cond) fail(check, msg); else if (okMsg) pass(check, okMsg); return !!cond; };

const api = flowApi(ROOT);
const mutate = opt('--mutate-css') ? opt('--mutate-css').split('@@') : null;
const handler = (req, res) => {
  const path = req.url.split('?')[0];
  if (mutate && /^\/assets\/[^/]+\.css$/.test(path) && existsSync(join(dist, path))) {
    res.writeHead(200, { 'content-type': 'text/css; charset=utf-8', 'cache-control': 'no-store' });
    res.end(readFileSync(join(dist, path), 'utf8').split(mutate[0]).join(mutate[1]));
    return true;
  }
  return api.handler(req, res);
};
const site = await serve(dist, { vercelFile: join(ROOT, 'vercel.json'), handler });
const origin = `http://127.0.0.1:${site.port}`;
const chrome = await launch();
const errorsOf = new WeakMap();

// ---------------------------------------------------------------------------------------------------- helpers
async function open(path, { width = 375, height = 812, reduceMotion = false, pre = '', ...more } = {}) {
  const page = await chrome.page({ width, height, mobile: width < 800, dpr: 1, reduceMotion, vitals: true, ...more });
  const errors = [];
  errorsOf.set(page, errors);
  page.on((e) => {
    if (e.method === 'Runtime.exceptionThrown') errors.push((e.params.exceptionDetails.exception?.description || e.params.exceptionDetails.text || '').split('\n')[0]);
    else if (e.method === 'Runtime.consoleAPICalled' && e.params.type === 'error') errors.push(e.params.args.map((a) => a.value || a.description || '').join(' '));
  });
  if (pre) await page.send('Page.addScriptToEvaluateOnNewDocument', { source: pre });
  await page.goto(`${origin}${path}`);
  await page.loaded();
  return page;
}
const waitFor = async (page, expr, ms = 20000, step = 40) => {
  const t0 = Date.now();
  for (;;) {
    let v = false;
    try { v = await page.eval(expr); } catch { /* navigating */ }
    if (v) return true;
    if (Date.now() - t0 > ms) return false;
    await sleep(step);
  }
};
async function setFile(page, selector, path) {
  const { root } = await page.send('DOM.getDocument', { depth: 0 });
  const { nodeId } = await page.send('DOM.querySelector', { nodeId: root.nodeId, selector });
  await page.send('DOM.setFileInputFiles', { files: [path], nodeId });
}
/** records `expr` at every frame into window.__rec until stopped; read it back with rec(page) */
const startRec = (page, expr, cap = 900) => page.eval(`window.__rec = []; window.__gen = (window.__gen || 0) + 1; window.__t0 = performance.now(); ((gen, rows) => { (function f() { if (window.__gen !== gen) return; try { rows.push([Math.round(performance.now() - window.__t0), (${expr})]); } catch (e) { rows.push([0, null]); } if (rows.length < ${cap}) requestAnimationFrame(f); })(); })(window.__gen, window.__rec)`);
const rec = async (page) => { await page.eval('window.__gen = (window.__gen || 0) + 1'); return JSON.parse(await page.eval('JSON.stringify(window.__rec)')); };
const ANIMS = `document.getAnimations().map((a) => { const t = a.effect.getComputedTiming(); return { n: a.animationName || ('transition:' + a.transitionProperty), loop: t.iterations === Infinity, dur: t.duration, ease: t.easing, state: a.playState, on: a.effect.target && a.effect.target.className && a.effect.target.className.baseVal !== undefined ? a.effect.target.className.baseVal : (a.effect.target && a.effect.target.className) || '' }; })`;
const anims = async (page) => JSON.parse(await page.eval(`JSON.stringify(${ANIMS})`));
const running = (a) => a.filter((x) => x.state === 'running');

/** The flow of /try up to `stage`: capture, a photo, the two waiting screens, the result and its artwork. Returns when the stage is on screen. */
async function walkTry(page, stage) {
  await sleep(2800);   // the capture screen has finished its own entrance
  if (stage === 'capture') return true;
  await setFile(page, 'input[type=file][multiple]', PHOTO);
  if (stage === 'analyzing') return waitFor(page, "!!document.querySelector('.wk-disc')", 10000);
  if (!(await waitFor(page, "!!document.querySelector('.wk-disc .crop img')", 20000))) return false;
  if (stage === 'processing') return true;
  return waitFor(page, "!!document.querySelector('[data-testid=artwork]')", 30000);
}
const imgInFrame = "(() => { const f = document.querySelector('[data-testid=artwork]'); return f ? [...f.querySelectorAll('img')] : []; })()";

// ---------------------------------------------------------------------------------------------------- reduced
async function checkReduced() {
  console.log('reduced');
  const page = await open('/try?lang=de', { reduceMotion: true });
  await startRec(page, `document.getAnimations().length + '|' + document.documentElement.className`, 2400);
  expect('reduced', await walkTry(page, 'capture'), 'the capture screen did not come');
  // the guide video (it replaced the capture diagram on 2026-10-22) never starts by itself under reduced motion: its poster with a play button, no file asked for
  const cap = await page.eval(`JSON.stringify({ anims: document.getAnimations().length, guide: (() => { const g = document.querySelector('[data-guide]'); if (!g) return null; const v = g.querySelector('video'), b = g.querySelector('button'), i = g.querySelector('img'); return { state: g.dataset.guide, src: v.getAttribute('src'), paused: v.paused, label: b && b.getAttribute('aria-label'), poster: i.complete && i.naturalWidth > 0 }; })(), asked: performance.getEntriesByType('resource').filter((e) => /\\.mp4/.test(e.name)).length })`);
  const c = JSON.parse(cap);
  expect('reduced', c.anims === 0 && c.guide && c.guide.state === 'held' && !c.guide.src && c.guide.paused && !!c.guide.label && c.guide.poster && c.asked === 0, `capture: ${cap}`,
    'the capture screen rests: the guide video waits with its poster and a play button, no video file asked for, nothing animates');
  await setFile(page, 'input[type=file][multiple]', PHOTO);
  expect('reduced', await waitFor(page, "!!document.querySelector('.wk-disc .crop img')", 20000), 'the processing screen did not come');
  await sleep(500);
  const proc = JSON.parse(await page.eval(`JSON.stringify({ anims: document.getAnimations().length, arcAnim: getComputedStyle(document.querySelector('.wk-arc')).animationName, dash: getComputedStyle(document.querySelector('.wk-arc circle')).strokeDasharray, turn: getComputedStyle(document.querySelector('.wk-arc')).rotate, ticks: [...document.querySelectorAll('.wk-tick path')].map((p) => getComputedStyle(p).strokeDashoffset) })`));
  expect('reduced', proc.anims === 0 && proc.arcAnim === 'none' && /^22(px)?,? 78(px)?$/.test(proc.dash) && (proc.turn === 'none' || proc.turn === '0deg') && proc.ticks.every((t) => t === '0px'), `processing: ${JSON.stringify(proc)}`, 'processing: the arc stands still at 12 o\'clock (22 78), the checks are drawn');
  expect('reduced', await waitFor(page, "!!document.querySelector('[data-testid=artwork] img')", 40000), 'the artwork did not come');
  await startRec(page, `(() => { const f = document.querySelector('[data-testid=artwork]'); const i = f && f.querySelector('img'); return i ? [getComputedStyle(i).clipPath, i.className, f.querySelectorAll('img').length].join('|') : 'none'; })()`, 300);
  await sleep(1800);
  const frames = (await rec(page)).map((r) => r[1]);
  expect('reduced', frames.length > 20 && frames.every((f) => f === 'none' || (f.startsWith('none|') && !/fx-open|fx-xfade/.test(f) && f.endsWith('|1'))), `the artwork frames: ${[...new Set(frames)].join(' ; ')}`, `the preview is there at the first frame, one picture, never clipped or faded (${frames.length} frames)`);
  const rest = JSON.parse(await page.eval(`JSON.stringify({ anims: document.getAnimations().length, hair: [...document.querySelectorAll('.fx-hair')].map((h) => getComputedStyle(h).animationName), mo: document.documentElement.classList.contains('mo'), slider: (() => { const s = [...document.querySelectorAll('.cursor-ew-resize')][0]; return s ? [...s.querySelectorAll('img')][1].style.clipPath : 'none present'; })() })`));
  expect('reduced', rest.anims === 0 && !rest.mo && (rest.slider === 'inset(0px 0px 0px 50%)' || rest.slider === 'inset(0 0 0 50%)' || /^none/.test(rest.slider)), `result: ${JSON.stringify(rest)}`, 'the result rests: no animation, the plain slider at 50');
  expect('reduced', (errorsOf.get(page) || []).length === 0, `console errors: ${(errorsOf.get(page) || []).join(' | ')}`);
  await page.close();

  // /order, reduced: making and ready
  api.setOrder({ scenario: 'making', eyes: 2, made: 0 });
  const o = await open(`/order?o=i3check&k=${KEY}&lang=en`, { reduceMotion: true, width: 1280, height: 900 });
  expect('reduced', await waitFor(o, "!!document.querySelector('[data-testid=state-making]')", 20000), 'the making card did not come');
  await sleep(600);
  const mk = JSON.parse(await o.eval(`JSON.stringify({ anims: document.getAnimations().length, arcs: [...document.querySelectorAll('.wk-arc')].map((a) => getComputedStyle(a).animationName), dot: !!document.querySelector('[data-testid=making-line] .fx-dot'), spin: !!document.querySelector('.animate-spin, .animate-pulse') })`));
  expect('reduced', mk.anims === 0 && mk.arcs.length >= 1 && mk.arcs.every((n) => n === 'none') && mk.dot && !mk.spin, `making: ${JSON.stringify(mk)}`, 'making: the arcs stand still, the status is a still dot');
  expect('reduced', await waitFor(o, "!!document.querySelector('[data-testid=eye-1] .wk-ring .on')", 20000), 'eye 1 was not made');
  const ring = JSON.parse(await o.eval(`JSON.stringify({ fresh: !!document.querySelector('.fx-fresh'), anims: document.getAnimations().length, dash: getComputedStyle(document.querySelector('[data-testid=eye-1] .wk-ring .on')).strokeDashoffset })`));
  expect('reduced', ring.anims <= 1 && ring.dash === '0px', `ring: ${JSON.stringify(ring)}`, 'a made eye\'s ring is closed at once (a transition on the progress bar width may run: it ends in .01 ms)');
  await startRec(o, `(() => { const i = document.querySelector('[data-testid=state-ready] img'); return i ? [getComputedStyle(i).clipPath, i.className, getComputedStyle(i).opacity].join('|') : 'none'; })()`, 600);
  expect('reduced', await waitFor(o, "!!document.querySelector('[data-testid=state-ready] img')", 40000), 'the ready card did not come');
  await sleep(1500);
  const fr = (await rec(o)).map((r) => r[1]).filter((f) => f !== 'none');
  expect('reduced', fr.length > 10 && fr.every((f) => f.startsWith('none|') && f.endsWith('|1')) && (await o.eval('document.getAnimations().length')) === 0, `the picture frames: ${[...new Set(fr)].join(' ; ')}`, 'ready: the picture is there at the first frame, never clipped, nothing animates, no ring passes');
  expect('reduced', (errorsOf.get(o) || []).length === 0, `console errors: ${(errorsOf.get(o) || []).join(' | ')}`);
  await o.close();
}

// ---------------------------------------------------------------------------------------------------- retake: one eye that fails the lid rule, every style that can be bought is held back
async function checkRetake() {
  console.log('retake');
  api.setEye('lid');
  try {
    const page = await open('/try?lang=en', { reduceMotion: true });
    expect('retake', await walkTry(page, 'result'), 'the artwork did not come');
    expect('retake', await waitFor(page, "!!document.querySelector('[data-testid=buy-retake]') && document.querySelectorAll('[data-testid=tile-list] li').length >= 2", 20000), 'the buy card and the tiles did not come');
    const facts = () => {
      const q = (s) => document.querySelector(s);
      const all = (s) => [...document.querySelectorAll(s)];
      const txt = (el) => (el ? el.textContent.split(/\s+/).filter(Boolean).join(' ') : '');
      const card = q('[data-testid=buy-retake]');
      return {
        held: all('[data-state=gate]').length, heldLabel: all('[data-testid=held-label]').length, soon: all('[data-state=soon]').length, recommended: !!q('[data-testid=recommended]'),
        retakeCard: !!q('[data-testid=retake-state]') || !!q('#retake-title'), calm: !!q('[data-testid=retake-calm]'), mail: all('a[href^="mailto:"]').filter((a) => !a.closest('footer')).length,
        warn: all('[data-testid=style-picker] svg').filter((s) => /triangle|alert/.test(s.getAttribute('class') || '')).length,
        retakeButton: txt(card && card.querySelector('[data-testid=retake-eye-1]')), buyLine: txt(q('[data-testid=buy-retake-line]')), buyButton: !!q('[data-testid=buy]'), waiver: !!q('[data-testid=waiver]'),
        price: !!q('[data-testid=price]') || !!q('[data-testid=tile-price]'), text: txt(document.body),
      };
    };
    const f = JSON.parse(await page.eval(`JSON.stringify((${facts.toString()})())`));
    // adapted 2026-10-22 (the owner: "we exist to raise the iris quality, not to tell every customer what does not fit"): the held tile with "Retake eye 1 first" and the retake card
    // with its reasons, tip and e-mail were checked here; neither is on the page any more
    expect('retake', f.held === 0 && f.heldLabel === 0 && f.warn === 0 && f.soon >= 2 && !f.recommended, `the tiles: ${JSON.stringify([f.held, f.heldLabel, f.warn, f.soon, f.recommended])}`,
      'the held tile is not shown (no "Retake eye 1 first", no warning sign), the plate styles are drawn with the Soon chip, nothing is recommended');
    expect('retake', !f.retakeCard && !f.calm && f.mail === 0, `the retake card: ${JSON.stringify([f.retakeCard, f.calm, f.mail])}`, 'no retake card under the list and no e-mail route (a style can be drawn)');
    expect('retake', /^Nothing can be ordered with this photo yet\./.test(f.buyLine) && !/see above/i.test(f.buyLine) && f.retakeButton === 'Retake this eye' && !f.buyButton && !f.waiver && !f.price && !/choose another|buy anyway|order anyway/i.test(f.text),
      `the buy card: ${JSON.stringify([f.buyLine, f.retakeButton, f.buyButton, f.waiver, f.price])}`, 'the buy card says it in one line with its own retake button: no price, no waiver, no button to buy, no "choose another"');
    if (process.env.SNAPEYES_SHOTS) { const fs = await import('node:fs'); fs.mkdirSync(process.env.SNAPEYES_SHOTS, { recursive: true }); let i = 0; for (const b of await page.fullShots()) fs.writeFileSync(join(process.env.SNAPEYES_SHOTS, `retake-${++i}.png`), b); }
    await page.eval("document.querySelector('[data-testid=retake-eye-1]').click()");
    expect('retake', await waitFor(page, "!!document.querySelector('input[type=file][multiple]')", 10000), 'the retake button did not open the capture screen', 'the retake button opens the capture screen for the eye');
    expect('retake', (errorsOf.get(page) || []).length === 0, `console errors: ${(errorsOf.get(page) || []).join(' | ')}`);
    await page.close();
  } finally {
    api.setEye('ok');
  }
}

// ---------------------------------------------------------------------------------------------------- loops, arc, aperture, crossfade (one flow with motion)
async function checkTryWithMotion() {
  console.log('loops, arc, aperture, crossfade');
  const page = await open('/try?lang=en');
  await startRec(page, `JSON.stringify(document.getAnimations().filter((a) => a.effect.getComputedTiming().iterations === Infinity && a.playState === 'running').map((a) => a.animationName))`, 2600);
  expect('loops', await walkTry(page, 'capture'), 'the capture screen did not come');
  // rest: nothing loops, nothing runs
  const restA = await anims(page);
  expect('loops', restA.length === 0, `the capture screen is at rest after its entrance, ${restA.length} animation(s) still run: ${restA.map((a) => a.n).join()}`, 'the capture screen is at rest after its own entrance: no animation at all');
  await setFile(page, 'input[type=file][multiple]', PHOTO);
  expect('loops', await waitFor(page, "!!document.querySelector('.wk-disc')", 10000), 'the analysing screen did not come');
  await sleep(150);
  const an = JSON.parse(await page.eval(`JSON.stringify({ bare: !!document.querySelector('.wk-bare'), ticks: document.querySelectorAll('.wk-tick').length, dots: document.querySelectorAll('.fx-dot').length, live: document.querySelector('ul[aria-live]') && document.querySelector('ul[aria-live]').getAttribute('aria-live') })`));
  expect('arc', an.bare && an.ticks === 0 && an.dots === 2 && an.live === 'polite', `analysing: ${JSON.stringify(an)}`, 'analysing: one thin ring with the arc, two steps in hand (two dots, no check yet), announced politely');
  expect('arc', await waitFor(page, "!!document.querySelector('.wk-disc .crop img')", 20000), 'the processing screen did not come');
  await sleep(1300);
  const proc = JSON.parse(await page.eval(`JSON.stringify((() => {
    const arc = document.querySelector('.wk-disc .wk-arc'), circ = arc.querySelector('circle'), crop = document.querySelector('.wk-disc .crop'), img = crop.querySelector('img');
    const cs = getComputedStyle(circ), r = arc.getBoundingClientRect();
    const own = img.getAnimations({ subtree: false }).length + crop.getAnimations({ subtree: false }).length + document.querySelector('.wk-disc').getAnimations({ subtree: false }).length;
    return { pathLength: circ.getAttribute('pathLength'), dash: cs.strokeDasharray, width: cs.strokeWidth, size: Math.round(parseFloat(getComputedStyle(arc).width) || r.width), turn: arc.getAnimations()[0] && { n: arc.getAnimations()[0].animationName, dur: arc.getAnimations()[0].effect.getComputedTiming().duration, ease: arc.getAnimations()[0].effect.getComputedTiming().easing, it: arc.getAnimations()[0].effect.getComputedTiming().iterations === Infinity ? 'inf' : 1 },
      cropFilter: getComputedStyle(img).filter, cropShadow: getComputedStyle(crop).boxShadow, imgShadow: getComputedStyle(img).boxShadow, own, stroke: cs.stroke,
      lines: [...document.querySelectorAll('ul[aria-live] li')].map((l) => [!!l.querySelector('.wk-tick'), !!l.querySelector('.fx-dot'), l.textContent.trim()]), secs: document.querySelector('.tabular-nums').textContent, tnum: getComputedStyle(document.querySelector('.tabular-nums')).fontVariantNumeric,
      spinners: document.querySelectorAll('.animate-spin, .animate-pulse').length, bars: document.querySelectorAll('[role=progressbar]').length };
  })())`));
  expect('arc', proc.pathLength === '100' && /^22(px)?,? 78(px)?$/.test(proc.dash) && proc.width === '1.5px' && proc.size === 172 && proc.turn && proc.turn.n === 'wk-rot' && proc.turn.dur === 3200 && proc.turn.ease === 'linear' && proc.turn.it === 'inf',
    `the arc: ${JSON.stringify(proc)}`, 'the arc is 22 percent of a ring (22 78 of pathLength 100), 1.5 px, 3.2 s, linear, forever');
  expect('arc', proc.cropFilter === 'none' && proc.own === 0 && !/196, 154, 89/.test(proc.cropShadow + proc.imgShadow) && proc.spinners === 0 && proc.bars === 0,
    `the customer's photo: filter ${proc.cropFilter}, shadow ${proc.cropShadow}, animations on it ${proc.own}, spinners ${proc.spinners}, bars ${proc.bars}`, 'the customer\'s own crop stands still: no animation, no filter, no glow, no pulse; no progress bar, no percentage');
  expect('arc', proc.lines.length >= 2 && proc.lines.slice(0, -1).every((l) => l[0] && !l[1]) && proc.lines.at(-1)[1] && !proc.lines.at(-1)[0] && /^\d+ ?s$/.test(proc.secs.trim()) && /tabular/.test(proc.tnum),
    `the steps: ${JSON.stringify(proc.lines)} ${proc.secs} ${proc.tnum}`, 'the real steps: a drawn check for every finished one, a still dot for the one in hand, the real seconds in tabular figures');
  const during = (await anims(page)).filter((a) => a.state === 'running');
  expect('loops', during.filter((a) => a.loop).length === 1 && during.find((a) => a.loop).n === 'wk-rot', `loops while processing: ${during.map((a) => a.n + (a.loop ? ' (loop)' : '')).join()}`, 'processing: exactly one loop, the arc');
  // a hidden tab pauses the arc
  await page.eval(`Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange'))`);
  await sleep(100);
  const hid = JSON.parse(await page.eval(`JSON.stringify({ away: document.documentElement.hasAttribute('data-away'), state: document.querySelector('.wk-arc').getAnimations()[0].playState })`));
  await page.eval(`delete document.hidden; document.dispatchEvent(new Event('visibilitychange'))`);
  await sleep(100);
  const back = JSON.parse(await page.eval(`JSON.stringify({ away: document.documentElement.hasAttribute('data-away'), state: document.querySelector('.wk-arc').getAnimations()[0].playState })`));
  expect('arc', hid.away && hid.state === 'paused' && !back.away && back.state === 'running', `hidden tab: ${JSON.stringify(hid)} back: ${JSON.stringify(back)}`, 'a hidden tab pauses the arc, coming back runs it again');

  // the result: the aperture frame by frame
  await startRec(page, `(() => { const f = document.querySelector('[data-testid=artwork]'); if (!f) return null; const i = f.querySelector('img'); return { img: i ? [getComputedStyle(i).clipPath, i.className, i.getAttribute('src').slice(-24), f.querySelectorAll('img').length] : null, border: getComputedStyle(f).borderTopColor, hair: !!f.querySelector('.fx-hair'), status: [...f.querySelectorAll('[role=status]')].map((s) => s.textContent) }; })()`, 1500);
  expect('aperture', await waitFor(page, "!!document.querySelector('[data-testid=artwork] img')", 40000, 30), 'the artwork did not come');
  await sleep(2000);
  const R = (await rec(page)).filter((r) => r[1]);
  const comp = R.filter((r) => !r[1].img);
  const withImg = R.filter((r) => r[1].img);
  const composing = comp.filter((r) => r[1].hair), gap = comp.filter((r) => !r[1].hair);
  expect('loops', composing.length > 5 && composing.every((r) => r[1].status.length === 1 && r[1].status[0].length > 0) && gap.length === 0,
    `composing frames: ${composing.length} with the hairline, ${gap.length} without (a black frame with no status while the picture decodes): ${[...new Set(comp.map((r) => JSON.stringify([r[1].hair, r[1].status])))].join(' ; ')}`,
    `composing: the hairline and one status line for a screen reader in all ${composing.length} frames before the picture, the decode of the picture included (the frame is never black and mute); then it opens`);
  const clips = withImg.map((r) => parseFloat((/circle\(([\d.]+)%/.exec(r[1].img[0]) || [])[1] ?? NaN)).filter((x) => !Number.isNaN(x));
  const first = withImg[0];
  const opening = withImg.filter((r) => /circle/.test(r[1].img[0]));
  const dur = opening.length ? opening.at(-1)[0] - opening[0][0] : 0;
  expect('aperture', first && /circle\(0%\)/.test(first[1].img[0]) && /fx-open/.test(first[1].img[1]), `the first frame of the picture: ${first && first[1].img.join(' | ')}`, 'the picture is put in with its clip already at circle(0): never a frame of the whole picture before the opening');
  expect('aperture', clips.length > 30 && clips.every((v, i) => i === 0 || v >= clips[i - 1] - 0.01) && Math.max(...clips) > 72 && Math.max(...clips) <= 75.01, `radius series: ${clips.slice(0, 5)} ... ${clips.slice(-3)}, max ${Math.max(...clips)}`, `the aperture opens monotonically from circle(0) to circle(75) (${clips.length} frames)`);
  expect('aperture', dur > 1000 && dur < 1650, `the opening took ${dur} ms`, `the opening takes ${dur} ms (the token says 1300)`);
  const lastImg = withImg.at(-1)[1];
  expect('aperture', lastImg.img[0] === 'none' && !/fx-open|fx-xfade/.test(lastImg.img[1]) && lastImg.img[3] === 1 && withImg.every((r) => r[1].img[3] === 1), `end: ${lastImg.img.join(' | ')}`, 'it ends with no clip left behind and a single picture');
  expect('aperture', withImg.every((r) => r[1].img[2] === withImg[0][1].img[2]) && withImg[0][1].img[2] === api.restoredDataUrl.slice(-24), `the picture's source: ${withImg[0][1].img[2]} against ${api.restoredDataUrl.slice(-24)}`, 'the picture is the one the server sent (the display copy), and no other picture is ever layered with it');
  const colours = [...new Set(withImg.map((r) => r[1].border))];
  const rgba = JSON.parse(await page.eval(`JSON.stringify(${JSON.stringify(colours)}.map((c) => { const x = document.createElement('canvas').getContext('2d', { willReadFrequently: true }); x.clearRect(0, 0, 1, 1); x.fillStyle = c; x.fillRect(0, 0, 1, 1); return [...x.getImageData(0, 0, 1, 1).data]; }))`));
  const byColour = new Map(colours.map((c, i) => [c, rgba[i]]));
  const first_ = byColour.get(withImg[0][1].border), end_ = byColour.get(withImg.at(-1)[1].border), warmest = rgba.reduce((m, p) => (p[0] - p[2] > m[0] - m[2] ? p : m), rgba[0]);
  expect('aperture', first_ && end_ && Math.abs(first_[3] - end_[3]) <= 1 && Math.abs(first_[0] - end_[0]) <= 2 && warmest[3] > first_[3] + 20 && warmest[0] - warmest[2] > 40 && warmest[3] <= 0.30 * 255, `the border: start ${first_}, end ${end_}, warmest ${warmest}`, 'the frame\'s border warms (to the gold ring colour, alpha at most .28) while it opens and is back at rest at the end');
  // the slider: once, from 92 to 50
  await page.eval(`document.querySelector('.cursor-ew-resize').scrollIntoView({ block: 'center' })`);   // since 2026-12-02 it is under the styles, and it waits for the customer
  await sleep(2400);
  const sl = await page.eval(`(() => { const s = document.querySelector('.cursor-ew-resize'); return s ? s.querySelectorAll('img')[1].style.clipPath : null; })()`);
  expect('aperture', sl === 'inset(0px 0px 0px 50%)' || sl === 'inset(0 0 0 50%)', `the plain slider after its one sweep rests at 50: ${sl}`, 'the plain slider has swept once (92 to 50) and rests at 50');
  // a second style: crossfade, no aperture
  await page.eval(`document.querySelector('[data-testid=tile-${api.slugs.second}] button').click()`);
  await startRec(page, `(() => { const f = document.querySelector('[data-testid=artwork]'); const is = f ? [...f.querySelectorAll('img')] : []; return is.map((i) => [i.getAttribute('src').slice(-24), getComputedStyle(i).clipPath, getComputedStyle(i).opacity, getComputedStyle(i).scale, getComputedStyle(i).filter, i.className.replace(/absolute inset-0 w-full h-full object-contain/, '').trim()]); })()`, 900);
  await sleep(3200);
  const X = (await rec(page)).map((r) => r[1]);
  const two = X.filter((f) => f.length === 2);
  const srcs = new Set(X.flat().map((i) => i[0]));
  expect('crossfade', srcs.has(api.secondDataUrl.slice(-24)) && X.at(-1).length === 1 && X.at(-1)[0][0] === api.secondDataUrl.slice(-24), `sources ${[...srcs].join()}, last ${JSON.stringify(X.at(-1))}`, 'a second style\'s picture replaces the first one and only one picture is left');
  expect('crossfade', X.flat().every((i) => i[1] === 'none' && i[3] === 'none' && i[4] === 'none' && !/fx-open/.test(i[5])), `layers: ${[...new Set(X.flat().map((i) => i.slice(1).join('|')))].slice(0, 6).join(' ; ')}`, `crossfade: opacity only (${two.length} frames with two layers): no clip, no scale, no filter, no aperture a second time`);
  const during2 = X.filter((f) => f.length === 2).map((f) => +f[1][2]);
  expect('crossfade', two.length === 0 || (during2.some((o) => o < 1) && during2.every((o, i) => i === 0 || o >= during2[i - 1] - 0.001)), `the new layer's opacity: ${during2.slice(0, 6)}`);
  expect('loops', (errorsOf.get(page) || []).length === 0, `console errors: ${(errorsOf.get(page) || []).join(' | ')}`);
  await page.close();
}

// ---------------------------------------------------------------------------------------------------- the loops of the whole flow, from the first recording
async function checkLoopsAcrossFlow() {
  const page = await open('/try?lang=en');
  await startRec(page, `document.getAnimations().filter((a) => a.effect.getComputedTiming().iterations === Infinity && a.playState === 'running').map((a) => a.animationName).join()`, 2600);
  await walkTry(page, 'result');
  await waitFor(page, "!!document.querySelector('[data-testid=artwork] img')", 40000, 40);
  await sleep(2500);
  const S = (await rec(page)).map((r) => r[1]);
  const most = Math.max(...S.map((s) => (s ? s.split(',').length : 0)));
  expect('loops', most <= 2 && S.filter((s) => s.split(',').length > 1).every((s) => /fx-sweep|wk-rot/.test(s)), `loops at a frame: most ${most}: ${[...new Set(S)].join(' ; ')}`, `across the whole flow no frame has more than the waiting arc and a hairline (${[...new Set(S)].filter(Boolean).join(' ; ')})`);
  expect('loops', S.at(-1) === '', `the last frame still loops: ${S.at(-1)}`, 'at the end of the flow nothing loops any more');
  await page.close();
}

// ---------------------------------------------------------------------------------------------------- order
async function checkOrder() {
  console.log('order');
  api.setOrder({ scenario: 'making', eyes: 3, made: 0 });
  const page = await open(`/order?o=i3check&k=${KEY}&lang=en`, { width: 1280, height: 900 });
  expect('order', await waitFor(page, "!!document.querySelector('[data-testid=state-making]')", 20000), 'the making card did not come');
  await sleep(600);
  const mk = JSON.parse(await page.eval(`JSON.stringify({ eyes: [...document.querySelectorAll('[data-testid^=eye-]')].map((li) => ({ waits: !!li.querySelector('.wk-waits'), arc: !!li.querySelector('.wk-arc'), made: !!li.querySelector('.wk-ring .on') })), dot: !!document.querySelector('[data-testid=making-line] .fx-dot'), spin: document.querySelectorAll('.animate-spin, .animate-pulse').length, bar: getComputedStyle(document.querySelector('[role=progressbar] > div')).backgroundImage, barW: document.querySelector('[role=progressbar] > div').style.width })`));
  expect('order', mk.eyes.length === 3 && mk.eyes.filter((e) => e.arc).length === 2 && mk.eyes.filter((e) => e.waits).length === 1 && mk.dot && mk.spin === 0 && mk.bar === 'none', `making: ${JSON.stringify(mk)}`, 'making: the two eyes in hand have the arc, the third a dim still ring, a still dot in the status line, a flat bar, no spinner');
  const loops = running(await anims(page)).filter((a) => a.loop);
  expect('order', loops.length === 2 && loops.every((a) => a.n === 'wk-rot'), `loops: ${loops.map((a) => a.n).join()}`, 'one arc per eye that is being made and nothing else loops');
  expect('order', await waitFor(page, "!!document.querySelector('[data-testid=eye-1] .wk-ring .on')", 20000, 30), 'eye 1 was not made');
  await sleep(120);
  const fresh = JSON.parse(await page.eval(`JSON.stringify({ fresh: !!document.querySelector('[data-testid=eye-1] .wk-ring.fx-fresh'), drawing: document.getAnimations().filter((a) => a.animationName === 'fx-draw').length, badge: !!document.querySelector('[data-testid=eye-1] .wk-badge'), colour: getComputedStyle(document.querySelector('[data-testid=eye-1] .wk-ring .on')).stroke, arcStill: !!document.querySelector('[data-testid=eye-1] .wk-arc') })`));
  expect('order', fresh.fresh && fresh.drawing >= 2 && fresh.badge && fresh.colour === 'rgb(116, 184, 148)' && !fresh.arcStill, `eye 1 made: ${JSON.stringify(fresh)}`, 'a made eye\'s ring closes in the success colour (--ok) and its check draws; the arc is gone from it');
  // the ready reveal
  await startRec(page, `(() => { const i = document.querySelector('[data-testid=state-ready] img'); const d = document.querySelector('[data-testid=download]'); return { img: i ? [getComputedStyle(i).clipPath, i.className] : null, ring: d ? +getComputedStyle(d, '::after').opacity : null, ringAnim: document.getAnimations().filter((a) => a.animationName === 'fx-pass').length }; })()`, 1500);
  expect('order', await waitFor(page, "!!document.querySelector('[data-testid=state-ready]')", 40000, 30), 'the ready card did not come');
  await sleep(4200);
  const Q = (await rec(page)).map((r) => [r[0], r[1]]).filter((r) => r[1]);
  const imgs = Q.filter((r) => r[1].img);
  const clips = imgs.map((r) => parseFloat((/circle\(([\d.]+)%/.exec(r[1].img[0]) || [])[1] ?? NaN)).filter((x) => !Number.isNaN(x));
  expect('order', imgs.length > 50 && /circle\(0%\)/.test(imgs[0][1].img[0]) && clips.every((v, i) => i === 0 || v >= clips[i - 1] - 0.01) && Math.max(...clips) > 72 && imgs.at(-1)[1].img[0] === 'none' && !/fx-open/.test(imgs.at(-1)[1].img[1]), `ready aperture: ${imgs[0][1].img.join('|')} ... ${imgs.at(-1)[1].img.join('|')} max ${Math.max(...clips)}`, 'ready: the delivered picture opens from circle(0) to circle(75) once it has decoded and leaves no clip behind');
  const opens = imgs.filter((r) => /circle/.test(r[1].img[0]));
  const ringOn = Q.filter((r) => r[1].ring !== null && r[1].ring > 0.05);
  expect('order', ringOn.length > 20 && ringOn[0][0] >= opens[0][0] + 1100 && ringOn.at(-1)[0] - ringOn[0][0] < 1700 && Math.max(...Q.map((r) => r[1].ring || 0)) > 0.5 && Q.at(-1)[1].ring === 0 && Q.at(-1)[1].ringAnim === 0, `ring passes from ${ringOn[0] && ringOn[0][0]} to ${ringOn.at(-1) && ringOn.at(-1)[0]} ms, the opening began at ${opens[0] && opens[0][0]}; at the end ${JSON.stringify(Q.at(-1)[1])}`, 'a hairline passes once around the download button after the aperture and is gone (no loop, no pulse)');
  const live = running(await anims(page));
  expect('order', live.length === 0, `still running at the end: ${live.map((a) => a.n).join()}`, 'at the end of the ready reveal nothing animates');
  expect('order', (errorsOf.get(page) || []).length === 0, `console errors: ${(errorsOf.get(page) || []).join(' | ')}`);
  await page.close();

  // a page opened already ready: the picture is there at once, only the words fade
  api.setOrder({ scenario: 'ready', eyes: 3 });
  const p2 = await open(`/order?o=i3check&k=${KEY}&lang=en`, { width: 375, height: 812, pre: `window.__seen = []; new MutationObserver(() => { const i = document.querySelector('[data-testid=state-ready] img'); if (i && !window.__first) { window.__first = true; (function f() { const c = getComputedStyle(i); window.__seen.push([c.clipPath, c.opacity, c.scale, c.filter, i.className]); if (window.__seen.length < 80) requestAnimationFrame(f); })(); } }).observe(document, { childList: true, subtree: true });` });
  expect('order', await waitFor(p2, "!!document.querySelector('[data-testid=state-ready] img')", 20000), 'the ready card did not come');
  await sleep(1500);
  const seen = JSON.parse(await p2.eval('JSON.stringify(window.__seen)'));
  const words = JSON.parse(await p2.eval(`JSON.stringify({ soft: [...document.querySelectorAll('.fx-soft')].map((e) => e.tagName), pass: !!document.querySelector('.fx-pass'), lcp: window.__lcp.slice(-1)[0] && window.__lcp.slice(-1)[0][1], cls: window.__cls })`));
  expect('order', seen.length > 30 && seen.every((s) => s[0] === 'none' && s[1] === '1' && s[2] === 'none' && s[3] === 'none' && !/fx-/.test(s[4])), `the picture on a page opened ready: ${[...new Set(seen.map((s) => s.join('|')))].join(' ; ')}`, 'opened already ready: the picture is at its first frame untouched (no clip, no fade, no scale, no filter: Artwork Charter AC-1)');
  expect('order', words.soft.length >= 4 && !words.pass && /^IMG/.test(words.lcp || ''), `words: ${JSON.stringify(words)}`, `opened already ready: only the words around it fade (${words.soft.join()}), no ring passes, the largest paint is the picture (${words.lcp})`);
  await p2.close();

  // a pending card waits: a hairline along its top edge
  api.setOrder({ scenario: 'pending', eyes: 2, pendingMs: 60000 });
  const p3 = await open(`/order?o=i3check&k=${KEY}&lang=en`, { width: 375, height: 812 });
  expect('order', await waitFor(p3, "!!document.querySelector('[data-testid=state-pending]')", 20000), 'the pending card did not come');
  await sleep(400);
  const pend = JSON.parse(await p3.eval(`JSON.stringify({ hair: !!document.querySelector('[data-testid=state-pending] .fx-hair'), anim: document.getAnimations().filter((a) => a.animationName === 'fx-sweep').map((a) => a.effect.getComputedTiming().duration), h: Math.round(document.querySelector('.fx-hair').getBoundingClientRect().height) })`));
  expect('order', pend.hair && pend.anim.length === 1 && pend.anim[0] === 2000 && pend.h === 1, `pending: ${JSON.stringify(pend)}`, 'a pending card has a 1 px hairline that sweeps its top edge in 2 s');
  await p3.close();

  // a card held for the owner's check holds calm text only: no motion at all (spec 8)
  api.setOrder({ scenario: 'review', eyes: 2 });
  const p4 = await open(`/order?o=i3check&k=${KEY}&lang=en`, { width: 375, height: 812 });
  expect('order', await waitFor(p4, "!!document.querySelector('[data-testid=state-review]')", 20000), 'the review card did not come');
  await sleep(900);
  const rv = JSON.parse(await p4.eval(`JSON.stringify({ anims: document.getAnimations().map((a) => a.animationName || a.transitionProperty), fx: document.querySelector('[data-testid=state-review]').closest('.fx-step') !== null })`));
  expect('order', rv.anims.length === 0 && !rv.fx, `review: ${JSON.stringify(rv)}`, 'the review card (held for the owner) is calm text: no animation, no step transition');
  await p4.close();
}

// ---------------------------------------------------------------------------------------------------- slider
// The plain before and after slider of the result rests at 92 (the customer's photo) and sweeps once to 50 when it has been SEEN. Seen is 60 percent of the slider in
// the window, or, where the slider is taller than the window (it is a square as wide as the page: a phone held sideways, a page zoomed to 200 percent, a short
// window), 60 percent of what the window can show of it. Review I3, M1: the observer was asked for 60 percent of the slider flat, which such a window can never show,
// and the handle stayed at 92 for ever, the restored picture hidden under the photo.
async function checkSlider() {
  console.log('slider');
  const CLIP = `(() => { const s = document.querySelector('.cursor-ew-resize'); return s ? s.querySelectorAll('img')[1].style.clipPath : null; })()`;
  const pct = (c) => { const m = /(\d+(?:\.\d+)?)%/.exec(c || ''); return m ? Number(m[1]) : Number.NaN; };
  // 1. every shape of window a customer really has: in the end the handle rests at 50, and where the slider is in the window at once nothing needs scrolling
  for (const [w, h, label, atOnce] of [[375, 812, 'a phone upright', true], [667, 375, 'a phone held sideways', true], [844, 390, 'a large phone held sideways', true], [640, 360, 'a desktop page zoomed to 200 percent', true], [1280, 500, 'a short laptop window', false], [320, 568, 'a small phone upright', true]]) {
    const page = await open('/try?lang=en', { width: w, height: h });
    const came = (await walkTry(page, 'result')) && (await waitFor(page, "!!document.querySelector('.cursor-ew-resize')", 40000, 50));
    expect('slider', came, `${label}: the slider did not come`);
    if (!came) { await page.close(); continue; }
    const geo = JSON.parse(await page.eval(`JSON.stringify((() => { const r = document.querySelector('.cursor-ew-resize').getBoundingClientRect(); return { h: Math.round(r.height), top: Math.round(r.top), vh: innerHeight }; })())`));
    await sleep(2400);
    // 2026-12-02 (the owner's order of the result screen): the artwork, the price and the styles come before the slider, so no window has it at once: it waits at 92, and
    // sweeps when the customer comes to it (until then `atOnce` windows swept by themselves; there the sweep is now asked for within 2.4 s of the scroll)
    const waits = pct(await page.eval(CLIP));
    expect('slider', geo.top >= geo.vh && waits === 92, `${label} (${w}x${h}): the slider's top is at ${geo.top} of a window ${geo.vh} px tall and its handle at ${waits} before anybody came to it`, `${label} (${w}x${h}): the slider is under the first screen and waits at 92`);
    if (atOnce) {
      await page.eval(`document.querySelector('.cursor-ew-resize').scrollIntoView({ block: 'center' })`);
      await sleep(2400);   // 400 ms to wait, 1 s to sweep, and a margin
      const at = pct(await page.eval(CLIP));
      expect('slider', at === 50, `${label} (${w}x${h}, slider ${geo.h} px tall, window ${geo.vh}): the handle is at ${at} 2.4 s after the slider was scrolled to`, `${label} (${w}x${h}, slider ${geo.h} px in a window ${geo.vh} px tall): once the customer comes to it, it sweeps and rests at 50`);
    }
    // the customer scrolls the slider into the middle of the window and looks at it: it rests at 50 (it never stays at 92)
    await page.eval(`document.querySelector('.cursor-ew-resize').scrollIntoView({ block: 'center' })`);
    const rests = await waitFor(page, `(() => { const s = document.querySelector('.cursor-ew-resize'); return !!s && /(^|[^0-9.])50%/.test(s.querySelectorAll('img')[1].style.clipPath); })()`, 6000, 100);
    expect('slider', rests, `${label}: the handle is at ${pct(await page.eval(CLIP))} six seconds after the slider was scrolled into the middle of the window`, atOnce ? '' : `${label} (${w}x${h}, slider ${geo.h} px in a window ${geo.vh} px tall): scrolled into view it sweeps and rests at 50`);
    expect('slider', (errorsOf.get(page) || []).length === 0, `console errors: ${(errorsOf.get(page) || []).join(' | ')}`);
    await page.close();
  }
  // 2. an observer that reports a slider that is only PART in the window (a bar over it, a browser that reports another height): it counts as seen after 3.5 s; one that is
  // out of the window altogether is not seen, and waits for the customer
  const fake = (ratio, inter) => `window.IntersectionObserver = class { constructor(cb) { this.cb = cb; } observe(el) { setTimeout(() => this.cb([{ target: el, isIntersecting: ${inter}, intersectionRatio: ${ratio} }], this), 60); } unobserve() {} disconnect() {} takeRecords() { return []; } };`;
  for (const [ratio, inter, label] of [[0.4, true, 'part of the slider in the window (40 percent where 60 are needed)'], [0.1, true, 'a few pixels of the slider in the window (10 percent)'], [0, false, 'the slider outside the window']]) {
    const page = await open('/try?lang=en', { pre: fake(ratio, inter) });
    await walkTry(page, 'result');
    expect('slider', await waitFor(page, "!!document.querySelector('.cursor-ew-resize')", 40000, 50), `${label}: the slider did not come`);
    await sleep(2200);
    const early = pct(await page.eval(CLIP));
    await sleep(5000);
    const late = pct(await page.eval(CLIP));
    if (ratio >= 0.3) expect('slider', early === 92 && late === 50, `${label}: ${early} after 2.2 s, ${late} after 7.2 s`, `${label}: the handle waits at 92 for 3.5 s, then the slider counts as seen and sweeps to 50 (${early} then ${late})`);
    else expect('slider', early === 92 && late === 92, `${label}: ${early} after 2.2 s, ${late} after 7.2 s`, `${label}: nothing sweeps that nobody looks at (${early} then ${late})`);
    await page.close();
  }
  // 3. a window that GROWS: at 375x220 the slider is only part in the window (about 30 percent of it where 38 percent are needed), so by the part-visible rule alone it would
  // count as seen after 3.5 s and sweep at 4.9 s; a window that grows to a phone upright shows all of it and it sweeps at once
  {
    const page = await open('/try?lang=en', { width: 375, height: 220 });
    await walkTry(page, 'result');
    expect('slider', await waitFor(page, "!!document.querySelector('.cursor-ew-resize')", 40000, 50), 'the small window: the slider did not come');
    await page.eval(`window.scrollTo(0, Math.round(document.querySelector('.cursor-ew-resize').getBoundingClientRect().top + scrollY) - 110)`);   // about 110 px of it are in the window (2026-12-02: it is far down the page now)
    await sleep(300);
    const small = pct(await page.eval(CLIP));
    await page.send('Emulation.setDeviceMetricsOverride', { width: 375, height: 812, deviceScaleFactor: 1, mobile: true });
    await sleep(2200);
    const grown = pct(await page.eval(CLIP));
    expect('slider', small === 92 && grown === 50, `a window that grows: ${small} in the small window, ${grown} 2.2 s after it grew`, `a window that grows shows the slider at once: ${small} in the small window, ${grown} 2.2 s after it grew (not after 3.5 s)`);
    await page.close();
  }
  // 4. a phone turned sideways BEFORE the slider was seen (it was out of the window, a spacer of 2000 px over the page keeps it there): the threshold the observer was given for
  // the upright window (60 percent of the slider) can never be reached in the sideways one (the slider is taller than the window), so only the new threshold lets it
  // count as seen when it is scrolled into the middle: within 2.4 s, long before the part-visible rule (3.5 s) could do it
  {
    const spacer = `document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = 'body::before{content:"";display:block;height:2000px}'; document.head.appendChild(s); });`;
    const page = await open('/try?lang=en', { width: 375, height: 812, pre: spacer });
    await walkTry(page, 'result');
    expect('slider', await waitFor(page, "!!document.querySelector('.cursor-ew-resize')", 40000, 50), 'the turned phone: the slider did not come');
    await sleep(900);
    const upright = pct(await page.eval(CLIP));
    await page.send('Emulation.setDeviceMetricsOverride', { width: 667, height: 375, deviceScaleFactor: 1, mobile: true });
    await sleep(300);
    await page.eval(`document.querySelector('.cursor-ew-resize').scrollIntoView({ block: 'center' })`);
    await sleep(2400);
    const turned = pct(await page.eval(CLIP));
    expect('slider', upright === 92 && turned === 50, `a phone turned before the slider was seen: ${upright} while out of the window, ${turned} 2.4 s after it was scrolled into the middle of the sideways window`, `a phone turned sideways before the slider was seen: it waits at ${upright}, and the new window's threshold lets it count as seen (${turned} 2.4 s after it was scrolled into the middle)`);
    await page.close();
  }
}

// ---------------------------------------------------------------------------------------------------- arrival
// The aperture is an EVENT of one arrival. It runs once and the arrival is then spent (TryApp `arriving`, ArtImage `arrive`), however it ends: by its own animationend, by
// a style chosen while it runs (the end event never comes: review I3, m4, the next mount of the frame would open again), by a decode that came late. And the frame
// is never black and mute while a large picture decodes (m1).
async function checkArrival() {
  console.log('arrival');
  // what ResultView told ArtImage: the `arrive` prop of the component that holds the picture of the frame (React keeps its props on the fibre, also in a production build)
  const ARRIVE = `(() => { const img = document.querySelector('[data-testid=artwork] img'); if (!img) return null; const k = Object.keys(img).find((x) => x.startsWith('__reactFiber$')); for (let f = k ? img[k] : null; f; f = f.return) { const p = f.memoizedProps; if (p && typeof p === 'object' && 'arrive' in p && 'onOpened' in p) return p.arrive; } return null; })()`;
  // 1. the opening runs to its end
  let page = await open('/try?lang=en');
  await walkTry(page, 'result');
  expect('arrival', await waitFor(page, "!!document.querySelector('[data-testid=artwork] img')", 40000, 20), 'the artwork did not come');
  const during = await page.eval(ARRIVE);
  await sleep(2800);
  const after = await page.eval(ARRIVE);
  expect('arrival', during === true && after === false, `the arrival while the aperture runs: ${during}, 2.8 s later: ${after}`, 'the arrival is true while the aperture opens and spent when it has ended');
  await page.close();
  // 2. a style chosen while the aperture runs: the arrival is spent all the same, one picture is left, nothing is clipped
  page = await open('/try?lang=en');
  await walkTry(page, 'result');
  expect('arrival', await waitFor(page, "!!document.querySelector('[data-testid=artwork] img')", 40000, 20), 'the artwork did not come');
  await sleep(250);
  const cutAt = await page.eval(`getComputedStyle(document.querySelector('[data-testid=artwork] img')).clipPath`);
  await page.eval(`document.querySelector('[data-testid=tile-${api.slugs.second}] button').click()`);
  await sleep(3200);
  const end = JSON.parse(await page.eval(`JSON.stringify({ arrive: ${ARRIVE}, imgs: document.querySelectorAll('[data-testid=artwork] img').length, cls: document.querySelector('[data-testid=artwork] img').className, clip: getComputedStyle(document.querySelector('[data-testid=artwork] img')).clipPath })`));
  expect('arrival', /circle/.test(cutAt) && end.arrive === false && end.imgs === 1 && !/fx-open|fx-xfade/.test(end.cls) && end.clip === 'none',
    `a style chosen while the aperture ran (clip then ${cutAt}): ${JSON.stringify(end)}`, 'a style chosen while the aperture runs spends the arrival (its end event never comes): one picture, no clip, the frame will not open again');
  expect('arrival', (errorsOf.get(page) || []).length === 0, `console errors: ${(errorsOf.get(page) || []).join(' | ')}`);
  await page.close();
  // 3. a slow decode (1.8 s): until the picture is in, the frame keeps the composing status and the hairline, never a black frame with nothing in it
  page = await open('/try?lang=en', { pre: 'const d = HTMLImageElement.prototype.decode; HTMLImageElement.prototype.decode = function () { return new Promise((res, rej) => setTimeout(() => d.call(this).then(res, rej), 1800)); };' });
  await startRec(page, `(() => { const f = document.querySelector('[data-testid=artwork]'); if (!f) return null; return { imgs: f.querySelectorAll('img').length, hair: !!f.querySelector('.fx-hair'), status: [...f.querySelectorAll('[role=status]')].length }; })()`, 2400);
  await walkTry(page, 'result');
  expect('arrival', await waitFor(page, "!!document.querySelector('[data-testid=artwork] img')", 40000, 20), 'the artwork did not come with a slow decode');
  await sleep(2000);
  const F = (await rec(page)).filter((r) => r[1]);
  const empty = F.filter((r) => r[1].imgs === 0);
  const bare = empty.filter((r) => !r[1].hair || r[1].status !== 1);
  const span = empty.length ? empty.at(-1)[0] - empty[0][0] : 0;
  expect('arrival', empty.length > 60 && bare.length === 0 && span > 2000, `frames of the frame with no picture: ${empty.length} over ${span} ms, ${bare.length} of them without the hairline or without exactly one status: ${JSON.stringify(bare.slice(0, 3))}`,
    `a decode of 1.8 s: the frame keeps the hairline and one status line in all ${empty.length} frames without a picture (${span} ms), never black and mute`);
  expect('arrival', F.at(-1)[1].imgs === 1 && F.at(-1)[1].status === 0 && !F.at(-1)[1].hair, `at the end: ${JSON.stringify(F.at(-1)[1])}`, 'when the picture is in, the status and the hairline are gone');
  await page.close();
}

// ---------------------------------------------------------------------------------------------------- failsafe
async function checkFailsafe() {
  console.log('failsafe');
  // 1. a decode that never comes: the preview is there anyway within 3.5 s, whole, and the arrival is spent
  let page = await open('/try?lang=en', { pre: 'HTMLImageElement.prototype.decode = () => new Promise(() => {});' });
  await walkTry(page, 'result');
  await startRec(page, `(() => { const f = document.querySelector('[data-testid=artwork]'); const i = f && f.querySelector('img'); return i ? [getComputedStyle(i).clipPath, i.className, f.querySelectorAll('img').length].join('|') : null; })()`, 1200);
  const came = await waitFor(page, "!!document.querySelector('[data-testid=artwork] img')", 40000, 50);
  await sleep(2600);
  const F1 = (await rec(page)).filter((r) => r[1]).map((r) => r[1]);
  expect('failsafe', came && F1.length > 10 && F1.every((f) => f.startsWith('none|') && f.endsWith('|1') && !/fx-open/.test(f)), `after a decode that never comes: ${[...new Set(F1)].join(' ; ')}`, 'a decode that never comes: the preview is put in anyway, whole, with no clip');
  expect('failsafe', (errorsOf.get(page) || []).length === 0, `console errors: ${(errorsOf.get(page) || []).join(' | ')}`);
  await page.close();

  // 2. every animation blocked by the browser: the preview comes, the arrival is spent (no second layer, no clip left)
  page = await open('/try?lang=en', { pre: "const s = document.createElement('style'); s.textContent = '*, *::before, *::after { animation: none !important; transition: none !important }'; document.addEventListener('DOMContentLoaded', () => document.head.appendChild(s));" });
  await walkTry(page, 'result');
  expect('failsafe', await waitFor(page, "!!document.querySelector('[data-testid=artwork] img')", 40000, 50), 'with animation blocked the preview did not come');
  await sleep(2800);
  const blocked = JSON.parse(await page.eval(`JSON.stringify({ imgs: document.querySelectorAll('[data-testid=artwork] img').length, cls: document.querySelector('[data-testid=artwork] img').className, clip: getComputedStyle(document.querySelector('[data-testid=artwork] img')).clipPath })`));
  expect('failsafe', blocked.imgs === 1 && !/fx-open|fx-xfade/.test(blocked.cls) && blocked.clip === 'none', `animation blocked: ${JSON.stringify(blocked)}`, 'every animation blocked: the preview is there, one picture, no class of the opening left on it (the timer settles what the event never did)');
  await page.close();

  // 3. an IntersectionObserver that never reports: the plain slider is not left at 92 percent
  page = await open('/try?lang=en', { pre: 'window.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} takeRecords() { return []; } };' });
  await walkTry(page, 'result');
  expect('failsafe', await waitFor(page, "!!document.querySelector('.cursor-ew-resize')", 40000, 50), 'the slider did not come');
  const at0 = await page.eval(`[...document.querySelectorAll('.cursor-ew-resize img')][1].style.clipPath`);
  await sleep(4200);
  const at4 = await page.eval(`[...document.querySelectorAll('.cursor-ew-resize img')][1].style.clipPath`);
  expect('failsafe', /92%/.test(at0) && /50%/.test(at4), `the slider with a dead observer: ${at0} then ${at4}`, 'a dead IntersectionObserver: the slider waits at 92 and is at 50 after 3.5 s, never left half hidden');
  expect('failsafe', !(await page.eval("document.documentElement.classList.contains('mo') || document.documentElement.classList.contains('mo-fail')")), 'html.mo is set on a tool: something is hidden until a script reveals it');
  await page.close();

  // 4. /order: a decode that never comes, the file is delivered
  api.setOrder({ scenario: 'making', eyes: 1, made: 0 });
  page = await open(`/order?o=i3check&k=${KEY}&lang=en`, { width: 375, height: 812, pre: 'HTMLImageElement.prototype.decode = () => new Promise(() => {});' });
  expect('failsafe', await waitFor(page, "!!document.querySelector('[data-testid=state-ready]')", 40000, 50), 'the ready card did not come');
  // the download link is there, focusable and visible, from the first frame of the ready card: the reveal never delays it
  const link = JSON.parse(await page.eval(`JSON.stringify((() => { const a = document.querySelector('[data-testid=download]'); const r = a.getBoundingClientRect(); const c = getComputedStyle(a); return { href: a.getAttribute('href').length > 0, h: Math.round(r.height), vis: c.visibility, op: c.opacity, hidden: !!a.closest('[aria-hidden=true], [hidden]'), img: !!document.querySelector('[data-testid=state-ready] img') }; })())`));
  expect('failsafe', link.href && link.h >= 44 && link.vis === 'visible' && link.op === '1' && !link.hidden, `the download link at the first frame of the ready card: ${JSON.stringify(link)}`, `the download link is there, visible and at least 44 px high at the first frame of the ready card, before the picture (${link.img ? 'the picture was already in' : 'the picture was not in yet'})`);
  const t1 = Date.now();
  const imgCame = await waitFor(page, "!!document.querySelector('[data-testid=state-ready] img')", 8000, 50);
  const waited = Date.now() - t1;
  expect('failsafe', imgCame && waited < 4500, `ready with a decode that never comes: the picture after ${waited} ms`, `ready, a decode that never comes: the delivered picture is there ${waited} ms after the card (the failsafe is 3.5 s)`);
  await page.close();
}

// ---------------------------------------------------------------------------------------------------- failopen
async function checkFailOpen() {
  console.log('failopen');
  const cases = [['/try?lang=de', '*/assets/try-*.js', 'Diese Seite konnte nicht geladen werden'], [`/order?o=i3check&k=${KEY}&lang=lt`, '*/assets/order-*.js', 'Šio puslapio nepavyko įkelti'],
    ['/try?lang=hu', '*/assets/try-*.js', 'Az oldal nem töltődött be'], ['/order?o=i3check&k=' + KEY + '&lang=hr', '*/assets/order-*.js', 'Ova se stranica nije mogla učitati'],
    ['/order?o=i3check&k=' + KEY + '&lang=en', '*/assets/order-*.js', 'This page could not be loaded']];
  for (const [path, block, words] of cases) {
    const page = await chrome.page({ width: 375, height: 812, mobile: true, dpr: 1 });
    // the browser has fetched these files before in this run: a cached one is never asked for again and the block would not touch it
    await page.send('Network.setCacheDisabled', { cacheDisabled: true });
    await page.send('Network.setBlockedURLs', { urls: [block] });
    const stopped = [];
    page.on((e) => { if (e.method === 'Network.loadingFailed' && e.params.blockedReason) stopped.push(e.params.requestId); });
    await page.goto(`${origin}${path}`);
    await page.loaded();
    const came = await waitFor(page, "!!document.querySelector('#root [role=alert]')", 15000, 100);
    const info = came ? JSON.parse(await page.eval(`JSON.stringify((() => { const a = document.querySelector('#root [role=alert]'); const b = a.querySelector('button'); const r = b.getBoundingClientRect(); return { text: a.innerText, mail: !!a.querySelector('a[href="mailto:info@snapeyes.com"]'), button: b.innerText, h: Math.round(r.height), vis: getComputedStyle(a).color } })())`)) : null;
    expect('failopen', stopped.length > 0, `${path}: the block stopped no request, so this proves nothing`);
    expect('failopen', came && info.text.includes(words) && info.mail && info.button.length > 2 && info.h >= 44, `${path} with ${block} blocked: ${came ? JSON.stringify(info) : 'no message after 15 s (a blank page)'}`,
      `${path} with its script blocked: "${info?.text?.slice(0, 60)}" with the support address and a ${info?.h} px reload button`);
    await page.close();
  }
}

// ---------------------------------------------------------------------------------------------------- shift
async function checkShift() {
  console.log('shift');
  // The clamp of the reduced-motion rule gives every transition .01 ms: a style change of an element (the buy card's link when the preview arrives, a line of text that
  // changes class) starts one that ends in the frame it starts in. Whether the sampler's tick (getAnimations() flushes the style) lands in that frame is chance, so
  // the sampler leaves out what lasts 1 ms or less (review I3 fix: the gate failed on a build that changed nothing about reduced motion, and passed on its parent).
  // What can move the layout is a property that has layout (width, height, margin, padding, top, left, font size, border width): the motion of the tools animates none of them
  // (a sampler collects every property any animation or transition of the flow touches, at 50 ms) except the width of the progress bar's fill, which is the bar's own and
  // stands inside a box of fixed size. The numbers of the layout shifts of the whole flow with and without motion are printed (the page's own shifts, a new screen under the
  // old one, vary by a few hundredths from one run to the next, so they only gate a motion that would add a real one: .06).
  const LAYOUT = /^(width|height|min-|max-|margin|padding|top|left|right|bottom|inset|font|line-height|letter-spacing|border-(top|right|bottom|left)?-?width|gap|flex|grid|display|position)/;
  const SAMPLER = `window.__props = new Set(); setInterval(() => { for (const a of document.getAnimations()) { if (a.effect && a.effect.getComputedTiming().duration <= 1) continue; const t = a.effect && a.effect.target; const cls = t && t.className && t.className.baseVal !== undefined ? t.className.baseVal : (t && t.className) || ''; const props = a.transitionProperty ? [a.transitionProperty] : (a.effect && a.effect.getKeyframes ? a.effect.getKeyframes().flatMap((k) => Object.keys(k)).filter((k) => !['offset', 'easing', 'composite', 'computedOffset'].includes(k)) : []); for (const p of props) window.__props.add(p + ' @ ' + String(cls).split(' ').filter((c) => /^(fx|wk)-/.test(c)).join('.')); } }, 50);`;
  const flow = async (reduceMotion) => {
    const page = await open('/try?lang=en', { reduceMotion, pre: SAMPLER });
    await walkTry(page, 'result');
    await waitFor(page, "!!document.querySelector('[data-testid=artwork] img')", 40000, 50);
    await sleep(3500);
    const cls = await page.eval('window.__cls');
    const props = JSON.parse(await page.eval('JSON.stringify([...window.__props])'));
    await page.close();
    api.setOrder({ scenario: 'making', eyes: 2, made: 0 });
    const o = await open(`/order?o=i3check&k=${KEY}&lang=en`, { reduceMotion, width: 375, height: 812, pre: SAMPLER });
    await waitFor(o, "!!document.querySelector('[data-testid=state-ready] img')", 40000, 50);
    await sleep(3200);
    const ocls = await o.eval('window.__cls');
    props.push(...JSON.parse(await o.eval('JSON.stringify([...window.__props])')));
    await o.close();
    return { cls, ocls, props: [...new Set(props)] };
  };
  const a = await flow(false), b = await flow(true);
  const layout = a.props.filter((p) => LAYOUT.test(p.split(' @ ')[0]) && !/^width @ .*fx-bar/.test(p));
  expect('shift', a.props.length >= 8 && layout.length === 0 && b.props.length === 0, `properties touched by the motion: ${a.props.join(' | ')}; layout properties: ${layout.join(' | ')}; with reduced motion: ${b.props.join(' | ')}`,
    `the motion touches no property that has layout (${a.props.map((p) => p.split(' @ ')[0]).filter((p, i, l) => l.indexOf(p) === i).join(', ')}), and nothing at all under reduced motion`);
  expect('shift', Math.abs(a.cls - b.cls) < 0.06 && Math.abs(a.ocls - b.ocls) < 0.06, `/try ${a.cls.toFixed(4)} with motion, ${b.cls.toFixed(4)} without; /order ${a.ocls.toFixed(4)} with, ${b.ocls.toFixed(4)} without`,
    `the layout shifts of the whole flow with and without motion: /try ${a.cls.toFixed(3)} against ${b.cls.toFixed(3)}, /order ${a.ocls.toFixed(3)} against ${b.ocls.toFixed(3)} (the page's own, unchanged by the motion)`);
}

// ---------------------------------------------------------------------------------------------------- wiring
async function checkWiring() {
  console.log('wiring');
  for (const f of ['try.html', 'order.html']) {
    const html = readFileSync(join(dist, f), 'utf8');
    expect('wiring', html.includes('skipTransition') && html.includes('(o|k|s|checkout|session_id|withdraw)=') && /<body class="fx /.test(html), `${f}: the page transition script or the body class is missing`, `${f}: the head script skips the page transition for an order, a payment or the withdrawal form; the body carries fx`);
    const mods = [...html.matchAll(/(?:src|href)="(\/assets\/[^"]+\.js)"/g)].map((m) => m[1]);
    const engine = readFileSync(join(ROOT, 'src', 'motion', 'motion.ts'), 'utf8').includes('reveals');
    let loadsEngine = false;
    const seen = new Set();
    const walk = (f2) => { if (seen.has(f2) || !existsSync(join(dist, f2))) return; seen.add(f2); const t = readFileSync(join(dist, f2), 'utf8'); if (/mo-fail/.test(t)) loadsEngine = true; for (const m of t.matchAll(/(?:import|from)\s*["']\.\/([^"']+\.js)["']/g)) walk('assets/' + m[1]); };
    mods.forEach((m) => walk(m.slice(1)));
    expect('wiring', engine && !loadsEngine, `${f} loads the landing's engine (mo-fail found in its first-load scripts)`, `${f}: the landing's motion engine is not among its first-load scripts`);
  }
  const page = await open('/try?lang=en');
  expect('wiring', !(await page.eval("document.documentElement.classList.contains('mo')")), 'html.mo on /try');
  await page.close();
}

// ---------------------------------------------------------------------------------------------------- guide
async function checkGuide() {
  console.log('guide');
  const page = await open('/try?lang=lt', { width: 412, height: 915 });
  expect('guide', await walkTry(page, 'capture'), 'the capture screen did not come');
  // the first screen as it opens: the photo button on it, the steps after it (measured before the guide is brought into view)
  const shot = await page.eval("(() => { const b = [...document.querySelectorAll('button')].find((x) => /fx-gold/.test(x.className)); return b ? Math.round(b.getBoundingClientRect().bottom) : -1; })()");
  const steps = await page.eval("Math.round(document.querySelector('[data-testid=capture-guide]').getBoundingClientRect().top)");
  // since 2026-12-10 the tip about two people stands above the gold button, so the guide starts lower and less than half of it may be on the first screen of
  // 412 x 915: it plays when it is in view (its own rule), so the check brings it there
  await page.eval("document.querySelector('[data-guide]').scrollIntoView({ block: 'center' })");
  const ok = await waitFor(page, "(() => { const v = document.querySelector('[data-guide] video'); return !!v && !v.paused && v.currentTime > 0.3; })()", 10000);
  const st = JSON.parse(await page.eval(`JSON.stringify((() => { const g = document.querySelector('[data-guide]'), v = g.querySelector('video'), b = g.querySelector('button'), r = g.getBoundingClientRect(); return { state: g.dataset.guide, src: v.getAttribute('src'), muted: v.muted, inline: v.playsInline, loop: v.loop, label: b.getAttribute('aria-label'), frame: v.readyState >= 2, w: Math.round(r.width), h: Math.round(r.height) }; })())`));
  expect('guide', ok && st.state === 'auto' && st.src === '/assets/howto/howto-14-lt.mp4' && st.muted && st.inline && st.loop && st.frame, `playing: ${JSON.stringify(st)}`, `the Lithuanian guide (howto-14, 2027-01-01) plays by itself, muted, inline, in a loop (${st.w} x ${st.h} px)`);
  expect('guide', st.h <= Math.round(915 * 0.4) + 1 && shot > 0 && shot <= 915 && steps >= shot, `the guide is ${st.h} px tall, the photo button ends at ${shot} px of 915, the steps start at ${steps} px`,
    `the guide is ${st.h} px tall and the photo button ends at ${shot} px: both on the first screen, the steps come after the buttons (${steps} px)`);
  await page.eval("document.querySelector('[data-guide] button').click()");
  await sleep(400);
  const p1 = JSON.parse(await page.eval(`JSON.stringify((() => { const g = document.querySelector('[data-guide]'), v = g.querySelector('video'); return { state: g.dataset.guide, paused: v.paused, label: g.querySelector('button').getAttribute('aria-label') }; })())`));
  await page.eval('window.scrollTo(0, 2000)'); await sleep(300); await page.eval("document.querySelector('[data-guide]').scrollIntoView({ block: 'center' })"); await sleep(700);
  const p2 = await page.eval("document.querySelector('[data-guide] video').paused");
  expect('guide', p1.state === 'held' && p1.paused && p2 && p1.label !== st.label, `pause: ${JSON.stringify(p1)}, paused after a scroll: ${p2}`, 'its button pauses it, the label turns to play, and it stays paused after a scroll');
  await page.eval("document.querySelector('[data-guide] button').click()");
  const again = await waitFor(page, "!document.querySelector('[data-guide] video').paused", 5000);
  await page.eval(`Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange'))`);
  await sleep(300);
  expect('guide', again && (await page.eval("document.querySelector('[data-guide] video').paused")), `played again: ${again}; it still plays in a hidden tab`, 'pressed again it plays, and a hidden tab stops it');
  expect('guide', (errorsOf.get(page) || []).length === 0, `console errors: ${(errorsOf.get(page) || []).join(' | ')}`);
  await page.close();
}

// ---------------------------------------------------------------------------------------------------- bundle
// The first-load bytes of the two pages (gzip level 6: the html's scripts and stylesheets and their static imports) on the commit before the motion of the tools
// (5c9054c, measured the same way). The budget is the spec's (section 10: CSS +2 kB each for /try and /order); the JS has no number in the spec, so this gate says
// +4 kB. A change of a module that /try and /order share with other work (src/shared) moves the base: re-measure it on the commit before, as scripts/check_budget.mjs says.
// The release review fixes of /try (2026-10-07: the focus that follows the step, the alert for an error, the keyboard slider, the plain message when the script cannot load, the
// contrast classes) moved the base of /try by +1,961 B JS; the motion keeps the +2,598 B it had.
// The visitor counter and admin v2 phase A (the counter, the campaign code on every request, the feedback box of the result and the retake card) and the QA follow-up fixes
// (the server's sentences in four languages and the watermark redrawn on a language switch, the sample eye, the polish) moved the base again, measured on 88f8141 against
// the tree with both (2026-10-20): /try +4,483 B JS and +245 B CSS, /order +414 B JS and +245 B CSS (the shared stylesheet). None of it is motion.
// The owner's insights of 2026-10-20 (the card "What we did to your photo" with the quality line, the colour note that says what helps, in four languages) moved the
// base of /try by +1,144 B JS, measured on e2754c1 against the tree with them (162,238 to 163,382 B; the CSS +9 B and /order -13 B are left in the budget). None of it is motion.
// The light family (2026-10-20: five styles of one eye at preview, one line under every one-eye tile in four languages) moved it by +1,108 B JS on /try and +110 B JS on
// /order, measured on e2754c1 against v3-singles5 (162,238 to 163,346 B and 111,209 to 111,319 B). None of it is motion.
// The owner's evening of 2026-10-20 (the plain slider for an eye whose Reveal is withheld, the strip and its note gone, the result's text folded into one disclosure,
// the calm first screen, the pupil line; four languages) moved the base of /try by -1,373 B JS, measured on b96c04c against the tree with it (164,524 to 163,151 B;
// the CSS 13,214 B and /order 111,318 B unchanged). None of it is motion.
// The owner's phone of 2026-10-22 (the calm flow: no verdict, Detail meter, tips list or shot notes on the quality step, no held tile and no retake card in the picker, no
// tagline in the header, the dead words of four languages) moved the base of /try by -3,730 B JS, measured on 2638331 against the tree with it (159,650 to 155,920 B;
// the CSS -24 B of both pages and /order -1 B are left in the budget). None of it is motion.
// The gold of the logo (2026-10-22, palette A: the root's gold tokens and the metal of the primary buttons in src/index.css, the utilities that replace the hex ones,
// the class gold-metal on the gold buttons) moved the base of both pages by +494 B CSS (the shared stylesheet), measured on 9facf04 against the tree with it
// (12,978 to 13,472 B each; the JS +10 B of /try and -4 B of /order are left in the budget). It is colour, not motion.
// Croatian, the fifth language (2026-10-28: the /try and /order dictionaries in Croatian, which both pages bundle as they bundle the other four, the Croatian checkout
// wording and legal labels, the price note) moved the base of /try by +8,838 B JS and of /order by +3,953 B JS, measured on b9d23d0 against the tree with it (158,081 to
// 166,919 B and 108,420 to 112,373 B; the CSS +26 B of both pages, the narrower language buttons of five languages, is left in the budget). It is words, not motion.
// The prints (2026-10-28: the print choice of the buy card with its country list, shipping line, picture and box, src/try/PrintPick.tsx; the order page's print line; the
// offer, the rate table and the words of the products and the 27 countries, src/shared/prints.ts, a chunk both pages load; the print words of five languages) moved the base
// of /try by +5,366 B JS and of /order by +4,052 B JS, and both by +261 B CSS (the utilities of the choice and of the admin's print page in the shared stylesheet), measured
// on 1a2fdca against the tree with them (167,795 to 173,161 B, 113,138 to 117,190 B, 13,521 to 13,782 B). It is a product, not motion.
// The gift vouchers (2026-11-11: the field "I have a gift voucher" of the buy card, src/try/GiftField.tsx, its words and errors in five languages, the voucher in the
// checkout request; src/order/api.ts and src/order/ui.ts now chunks of their own that the gift page shares) moved the base of /try by +3,068 B JS and of /order by +794 B JS,
// and both by +74 B CSS (the utilities of the field and of the gift page in the shared stylesheet), measured on b0616af against the tree with them (173,941 to 177,009 B,
// 117,398 to 118,192 B, 13,782 to 13,856 B). It is a product, not motion.
// Finnish, Estonian and Latvian (2026-11-13: the /try and /order dictionaries in the three languages, which both pages bundle as they bundle the other five, their
// checkout wording, legal labels, print and voucher words, and the language menu that replaces the row of buttons, src/shared/LangMenu.tsx) moved the base of /try by
// +29,190 B JS and of /order by +13,127 B JS, and both by +135 B CSS (the menu's utilities in the shared stylesheet), measured on 33e948d against the tree with them.
// It is words and a menu, not motion.
// The print offered after the purchase (2026-11-21: the print choice left /try's buy card with its words of eight languages and the print module, src/shared/prints.ts; the
// order page gained the offer card under a delivered artwork, src/order/PrintOffer.tsx with the picker src/try/PrintPick.tsx, the watch after Stripe's page, src/order/printAddon.ts,
// and their words in eight languages) moved the base of /try by -5,390 B JS and of /order by +7,903 B JS, measured on e98e5ea against the tree with it (206,475 to 201,085 B
// and 131,323 to 139,226 B; the CSS of both pages is 13,986 B before and after: the card uses the utilities the buy card had). It is a product, not motion.
// The acrylic block (2026-11-24: a fourth print, 20 x 20 cm; the order page's offer names it and says what it is in eight languages, src/order/copy*.ts offer.lead, its
// picture in the picker, src/try/PrintPick.tsx, and its rows in the print tables both /order and the legal pages load, src/shared/prints.ts) moved the base of /order by
// +483 B JS, measured on 04fcad4 against the tree with it (139,224 to 139,707 B; /try 201,087 to 201,084 B, left in the budget; the CSS of both pages is 13,986 B before
// and after). It is a product, not motion.
// The final list of prints (the same day: twelve SKUs in the tables, a line per kind in eight languages under the picker's list, the pictures of the metal print and
// the keyring) moved the base of /order by +2,024 B JS (139,707 to 141,731 B, measured on d7bf2d6 against the tree with it; /try 201,084 to 201,087 B, left in the
// budget) and of both pages by +94 B CSS (the utilities of the new pictures in the shared stylesheet: 13,986 to 14,080 B). It is a product, not motion.
// The times of the prints (the same day: the table of production and delivery times and its words in eight languages, the two lines of the picker) moved the base
// of /order by +709 B JS (141,731 to 142,440 B, measured on 20fca7d against the tree with them; /try and the CSS of both pages did not move). A product's facts.
// The keyring offered (2026-11-25: its short sentence in the order page's lead in eight languages) moved the base of /order by +117 B JS (142,440 to 142,557 B,
// measured on b4c2829 against the tree with it; /try and the CSS did not move). A product's words.
// The Meta pixel (2026-11-25, the owner's decision: src/shared/metaPixel.ts in the chunk both tools load, the two cookie values of src/order/api.ts, the events of
// /try and /order) and the owner's phone test of the same day (the line about the phone's own camera and the large pupil's note in eight languages, the buy card
// without its paragraph about Stripe's page and with one short file line, the payment methods: server only) moved the base of /try by +632 B JS (201,087 to
// 201,719 B) and of /order by +1,707 B JS (142,557 to 144,264 B: the pixel's module, its Purchase and InitiateCheckout calls), and of both pages by +36 B CSS (the
// utilities of the pupil's note: 14,080 to 14,116 B), measured on 26c0c28 against the tree with them. Advertising measurement and words, not motion.
// The live camera of the photo step (2026-11-26, behind ?cam=1: its switch, its codes for the counter and its words in eight languages in the page's own chunk; the
// view itself is a chunk loaded only when the camera opens) moved the base of /try by +1,970 B JS (201,393 to 203,363 B) and of both pages by +197 B CSS (the
// utilities of the camera view in the shared stylesheet: 14,282 to 14,479 B), measured on c85de06 against the tree with it. A product, not motion.
// The owner's phone test of 2026-11-26 (calm): the waiting screens' slideshow of finished artworks (its small component and its line in eight languages; the
// pictures themselves load only while the page waits), the words on the artwork behind one button and less text around the price, moved the base of /try by
// +1,077 B JS (203,363 to 204,440 B) and of both pages by +66 B CSS (14,479 to 14,545 B: with the result screen's gap-6, missing from the stylesheet till now), measured on 5d918ac against the tree with it (/order -1 B JS, left in the
// budget). The slideshow's fade and slow zoom are motion, but its JS is a product's (which pictures, when to load them); the budget is kept for the motion work.
// The live camera's second round (2026-11-26, behind ?cam=1: the camera asked inside the tap, the camera chunk fetched early for ?cam=1 only, the owner's grey
// line with the reason it gave way) moved the base of /try by +637 B JS (204,440 to 205,077 B) and of both pages by +4 B CSS (14,545 to 14,549 B), measured on
// 61fbfd5 against the tree with it (/order -7 B JS, left in the budget). A product, not motion.
// The live camera's third round (2026-11-26, behind ?cam=1 except the mirror tip: the burst's line, count and ring, the darkness meter and its line, the flash
// off and the burnt or black stills replaced, 3x zoom, the live tab's distance line, all in the camera's chunk where possible; in the page's own chunk the new
// words in eight languages and the tips' merged line) moved the base of /try by +1,167 B JS (205,077 to 206,244 B) and of both pages by +35 B CSS (14,549 to
// 14,584 B), measured on ec3da6e against the tree with it (/order -12 B JS, left in the budget). Words and a product, not motion.
// The refusal of a photo of the whole face (2026-11-26, too_far: its title, line, thumb word and three steps in eight languages in the page's own chunk)
// moved the base of /try by +711 B JS (206,245 to 206,956 B), measured on e3c5b79 against the tree with it (the CSS and /order did not move). Words, not motion.
// The soft photo and the camera-first blur refusal (2026-11-26: src/try/soft.ts, the offer under the retake after the visit's second blur refusal, its line and
// button and the back camera sentence in eight languages, all in the page's own chunk) moved the base of /try by +1,138 B JS (207,057 to 208,195 B), measured on
// 981a8d1 against the tree with it (the CSS and /order did not move). A product and words, not motion.
// The e-mail before the result on the Lithuanian page (2026-12-02, the owner's decision: src/try/lead.ts, MailGate.tsx and mailCopy.ts, the card of the waiting screen,
// the gate of the result, the line on a refused photo and the way back by a letter's link, all in the page's own chunk) moved the base of /try by +3,478 B JS (208,475 to
// 211,953 B), measured on 7f3f796 against the tree with it (the CSS +14 B of both pages and /order -74 B JS are left in the budget). A product, not motion.
// The pages an advertisement leads to (2026-12-02, the owner: the picture pair of the first screen, the price and the pay button right under the artwork with the bar that
// holds them, PayBar of src/try/BuyCard.tsx, the artwork on a wall, the tips that agree with the live camera, their words in eight languages) moved the base of /try by
// +2,527 B JS (208,475 to 211,002 B) and of both pages by +71 B CSS (14,592 to 14,663 B), measured on 7f3f796 against the tree with it (/order -3 B JS, left in the
// budget). A product and words, not motion.
// The photo step of 2026-12-10 (the owner, after the live site of 12-02..12-04: the tip about two people above the gold button with its still, the short guide
// video shown to everybody, the countdown's words in eight languages in the page's own chunk; the countdown itself is in the camera's chunk, not a first load)
// moved the base of /try by +608 B JS (214,574 to 215,182 B) and of both pages by +64 B CSS (14,677 to 14,741 B: the utilities of the tip and of the big
// number), measured on 6420895 against the tree with it. A product and words, not motion.
// Automatic capture in the live camera (2026-12-11, the owner: "daryk automatinį, tinka"; on for ?auto=1 first: its words in eight languages, the switch and the
// sound opened inside the gold button's tap in the page's own chunk; the detector is in the camera's chunk, not a first load) moved the base of /try by +852 B JS
// (215,200 to 216,052 B), measured on 58b5cc4 against the tree with it (the CSS and /order did not move). A product and words, not motion.
// The same change's utilities (the highlighted shutter and the gold circle at the lock) moved both pages' CSS by +8 B (14,797 to 14,805 B gzip, measured on 58b5cc4
// against the tree with it).
// French, the site's ninth language (2026-12-31, EU edition only: the words of /try and /order, the print words, the checkout wording and the AI-material sentence, all in the
// chunks both tools load, as the eight languages before it) moved the base of /try by +9,372 B JS (216,230 to 225,602 B) and of /order by +5,510 B JS (146,097 to 151,607 B),
// measured on e284b79 against the tree with it (the CSS of both pages is 14,803 B before and after). Words, not motion.
// The e-mail before the result on the French page too (2026-12-31, the owner's decision: its fifteen French words and lines, src/try/mailCopy.ts, in the page's own chunk) moved
// the base of /try by +365 B JS (225,602 to 225,967 B), measured on 14db68d against the tree with it (the CSS and /order did not move). Words, not motion.
// The phone's light (2027-01-01, the owner: "the phone's flashlight is a must"): the advice in nine languages, the line to look at the camera and not at the light, the note
// and the button under a weak result, all in the page's own chunk (the light itself is in the camera's chunk, not a first load), moved the base of /try by +584 B JS (225,967
// to 226,551 B), measured on 00994a2 against the tree with it (the CSS and /order did not move). Words and a product, not motion.
// The mirror first (2027-01-01, the owner's own try: on the balcony nothing was found, before the bathroom mirror it was easy): the tip, the two new reasons in the camera and
// the line about the window in nine languages, in the page's own chunk, moved the base of /try by +628 B JS (226,551 to 227,179 B), measured on 91c092d against the tree with it
// (the CSS and /order did not move). Words, not motion.
// The print chosen together with the artwork (2027-01-02, the owner: the choice of a file, a canvas or a metal print on the buy card): the rows, the words and sizes of the prints
// (prints-*.js, until now the order page's only) and the picture of a print, which /try and /order now share, moved the base of /try by +11,102 B JS (227,185 to 238,287 B) and of both
// pages by +13 B CSS (14,803 to 14,816 B), measured on a3d2e26 against the tree with it (/order +587 B JS, left in the budget). A product, not motion.
// The pass of the owner's own devices (2027-01-02, src/shared/own.ts) moved the base of /try by +489 B JS (227,185 to 227,674 B), measured on a3d2e26 against the tree with it
// (/order +389 B JS, left in the budget; the CSS did not move). Not motion.
// The e-mail before the result on the Estonian, Latvian and Hungarian pages too (2027-01-02: fifteen words and lines in each, src/try/mailCopy.ts, in the page's own chunk) moved the
// base of /try by +789 B JS (238,767 to 239,556 B), measured on d39cf2b against the tree with it (the CSS and /order did not move). Words, not motion.
const BEFORE = { try: { js: 152765 + 1961 + 4483 + 1144 + 1108 - 1373 - 3730 + 8838 + 5366 + 3068 + 29190 - 5390 + 632 + 1970 + 1077 + 637 + 1167 + 711 + 1138 + 3478 + 2527 + 608 + 852 + 9372 + 365 + 584 + 628 + 11102 + 489 + 789, css: 10975 + 245 + 494 + 261 + 74 + 135 + 94 + 36 + 197 + 66 + 4 + 35 + 71 + 64 + 8 + 13 }, order: { js: 108723 + 414 + 110 + 3953 + 4052 + 794 + 13127 + 7903 + 483 + 2024 + 709 + 117 + 1707 + 5510, css: 10975 + 245 + 494 + 261 + 74 + 135 + 94 + 36 + 197 + 66 + 4 + 35 + 71 + 64 + 8 + 13 } };
function firstLoad(page) {
  const html = readFileSync(join(dist, page), 'utf8');
  const seen = new Map();
  const add = (href) => {
    const f = href.replace(/^\//, '');
    if (seen.has(f) || !existsSync(join(dist, f))) return;
    const buf = readFileSync(join(dist, f));
    seen.set(f, buf);
    if (f.endsWith('.js')) for (const m of buf.toString('utf8').matchAll(/(?:import|from)\s*["']\.\/([^"']+\.js)["']/g)) add(`assets/${m[1]}`);
  };
  for (const m of html.matchAll(/(?:src|href)="(\/assets\/[^"]+\.(?:js|css))"/g)) add(m[1]);
  const sum = { js: 0, css: 0 };
  for (const [f, b] of seen) sum[f.endsWith('.js') ? 'js' : 'css'] += gzipSync(b, { level: 6 }).length;
  return sum;
}
function checkBundle() {
  console.log('bundle');
  for (const [name, page] of [['try', 'try.html'], ['order', 'order.html']]) {
    const now = firstLoad(page), was = BEFORE[name];
    const dj = now.js - was.js, dc = now.css - was.css;
    expect('bundle', dc <= 2048, `${page}: CSS ${now.css} B gzip, ${dc >= 0 ? '+' : ''}${dc} B over the page before the motion (budget +2048)`, `${page}: JS ${now.js} B gzip (${dj >= 0 ? '+' : ''}${dj} B), CSS ${now.css} B gzip (${dc >= 0 ? '+' : ''}${dc} B, budget +2048) over the page before the motion`);
    expect('bundle', dj <= 4096, `${page}: JS ${now.js} B gzip, ${dj >= 0 ? '+' : ''}${dj} B over the page before the motion (budget +4096)`);
  }
}

// ---------------------------------------------------------------------------------------------------- run
try {
  if (wants('reduced')) await checkReduced();
  if (wants('loops') || wants('arc') || wants('aperture') || wants('crossfade')) { await checkTryWithMotion(); await checkLoopsAcrossFlow(); }
  if (wants('order')) await checkOrder();
  if (wants('slider')) await checkSlider();
  if (wants('arrival')) await checkArrival();
  if (wants('failsafe')) await checkFailsafe();
  if (wants('failopen')) await checkFailOpen();
  if (wants('shift')) await checkShift();
  if (wants('wiring')) await checkWiring();
  if (wants('bundle')) checkBundle();
  if (wants('retake')) await checkRetake();
  if (wants('guide')) await checkGuide();
} finally {
  await chrome.close();
  await site.close();
}
console.log(problems.length ? `\nmotion flow check FAILED (${problems.length})` : '\nmotion flow check ok');
process.exit(problems.length ? 1 : 0);
