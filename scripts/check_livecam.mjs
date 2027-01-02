// The live camera of /try (?cam=1, 2026-11-26, src/try/livecam), in real Chrome with Chrome's fake camera (--use-fake-device-for-media-stream,
// --use-fake-ui-for-media-stream: a test pattern and the permission granted) on the built page and the stand-in API (scripts/lib/flowstub.mjs).
//   npm run build && node scripts/check_livecam.mjs [--dist dist]
//   burst     with ?cam=1 the gold button opens our camera view (its facts line shows what the camera gave), one tap on the shutter sends the frames to
//             /api/analyze as live photos with their codes, the view closes and the camera is stopped; the tab remembers ?cam=1
//   countdown (2026-12-10) the line under the hint says the 3 seconds; after the tap a big 3, 2, 1 with the shutter as its cancel button, then the burst;
//             a second tap during it cancels (nothing sent, the view stays ready)
//   fallback  getUserMedia refused (NotAllowedError) or missing: the capture input is opened instead, with no error text and no camera view
//             (the owner's grey line names the class: cam: denied, cam: unsupported)
//   lock      the page behind is at its top and does not scroll while the view is open, and is given back on close
//   inapp     in Messenger's browser the hint and the close button keep 72 px below the view's top, the shutter 100 px above its bottom
//   still     where the camera offers photo sizes the page asks the largest up to 4096 px and 12 MP
//   dark      a fake camera filming black: the second line says it is too dark, the shutter stays usable
//   light     (2027-01-01) a camera with a light: it comes on by itself when the view opens and its button shows it; the pictures are frames of the video with
//             the code lit; switched off it stays off when the view is opened again, and a camera that never answers does not hold the shutter
//   off       on a computer, and on an Android or an iPhone with ?cam=0, the gold button opens the capture input as before and the camera's chunk is never loaded
//   default   (2026-12-02) an Android and an iPhone without ?cam=1 get the camera view by itself, with no facts line; a refusal opens the capture input with
//             no grey line. The iPhone runs without ImageCapture, as a real one does: its four pictures are frames of the video
//   auto      (2026-12-11, the owner: "daryk automatinį, tinka") Chrome's fake camera plays a video file made here from the sample eye (a temp folder, never
//             the repository): without anything in the address (on for everybody since 2026-12-31) the eye video (1.6 s blurred, then sharp) locks and sends the 4 sharpest of 6 pictures with no shutter press;
//             a video with no eye (skin and lashes) never shoots, says the reason after 3 s and highlights the shutter after 12 s, whose press runs the
//             countdown and the burst as before; an eye that stays blurred is taken all the same while it is held (2027-01-02), and one that is gone when the pictures are taken sends nothing. With ?auto=0 none of it shows (the manual parts above run so).
//             --shots <dir> saves phone screenshots of the automatic view (waiting, with a reason, the shutter offered, at the moment)
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { launch, sleep } from './lib/cdp.mjs';
import { serve } from './lib/static.mjs';
import { flowApi } from './lib/flowstub.mjs';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..');
const args = process.argv.slice(2);
const dist = resolve(args.includes('--dist') ? args[args.indexOf('--dist') + 1] : join(ROOT, 'dist'));
const shots = args.includes('--shots') ? resolve(args[args.indexOf('--shots') + 1]) : null;
const problems = [];
let n = 0;
const ok = (c, cond, m) => { n++; if (!cond) { problems.push(`${c}: ${m}`); console.log(`  FAIL ${c}: ${m}`); } else console.log(`  ok   ${c}: ${m.slice(0, 160)}`); return !!cond; };

// what the page sends and opens, recorded before any of its scripts runs: the analyze bodies, the beacons, the inputs it clicks (not opened: a
// headless browser has no file chooser) and every camera stream it gets
// light: 'yes' gives the fake camera a light (Chrome's has none) that does as asked; 'mute' one that never answers
const SPY = (gum, noStills = false, light = '') => `(() => {
  ${light ? `window.__light = []; window.__lit = false;
  const mp = MediaStreamTrack.prototype, caps0 = mp.getCapabilities, set0 = mp.getSettings, app0 = mp.applyConstraints;
  mp.getCapabilities = function () { return { ...caps0.call(this), torch: true }; };
  mp.getSettings = function () { return { ...set0.call(this), torch: window.__lit }; };
  mp.applyConstraints = function (c) {
    const s = ((c && c.advanced) || []).find((x) => 'torch' in x);
    if (!s) return app0.apply(this, arguments);
    window.__light.push(s.torch);
    if (${light === 'mute'}) return new Promise(() => {});
    window.__lit = s.torch; return Promise.resolve();
  };` : ''}
  ${noStills ? "try { delete window.ImageCapture; } catch (e) {} if (window.ImageCapture) { try { Object.defineProperty(window, 'ImageCapture', { value: undefined, configurable: true }); } catch (e) {} }" : ''}
  window.__sent = []; window.__beacons = []; window.__clicks = []; window.__streams = [];
  const f = window.fetch;
  window.fetch = function (u, o) { try { if (String(u).includes('/api/analyze')) window.__sent.push(JSON.parse(o.body)); } catch (e) {} return f.apply(this, arguments); };
  const sb = navigator.sendBeacon && navigator.sendBeacon.bind(navigator);
  if (sb) navigator.sendBeacon = (u, d) => { try { d.text().then((t) => window.__beacons.push(JSON.parse(t))); } catch (e) {} return sb(u, d); };
  HTMLInputElement.prototype.click = function () { window.__clicks.push({ type: this.type, capture: this.getAttribute('capture'), multiple: this.multiple }); };
  // the stills: what the page asks of ImageCapture (the size) and what the camera offers
  window.__takes = []; window.__photoCaps = null;
  if (window.ImageCapture) {
    const tp = ImageCapture.prototype.takePhoto, gc = ImageCapture.prototype.getPhotoCapabilities;
    ImageCapture.prototype.takePhoto = function (o) { window.__takes.push(o ? { w: o.imageWidth, h: o.imageHeight } : null); return tp.apply(this, arguments); };
    if (gc) ImageCapture.prototype.getPhotoCapabilities = function () { return gc.apply(this, arguments).then((c) => { window.__photoCaps = { w: c.imageWidth, h: c.imageHeight }; return c; }); };
  }
  const md = navigator.mediaDevices;
  ${gum === 'deny' ? "if (md) md.getUserMedia = () => Promise.reject(new DOMException('denied', 'NotAllowedError'));"
    : gum === 'none' ? "try { Object.defineProperty(navigator, 'mediaDevices', { value: undefined, configurable: true }); } catch (e) {}"
    : "if (md && md.getUserMedia) { const g = md.getUserMedia.bind(md); md.getUserMedia = (c) => g(c).then((s) => { window.__streams.push(s); return s; }); }"}
})();`;

const api = flowApi(ROOT);
const site = await serve(dist, { vercelFile: join(ROOT, 'vercel.json'), handler: api.handler });
const origin = `http://127.0.0.1:${site.port}`;
const chrome = await launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] });
const waitFor = async (page, expr, ms = 15000) => { const t0 = Date.now(); for (;;) { let v = false; try { v = await page.eval(expr); } catch { /* busy */ } if (v) return true; if (Date.now() - t0 > ms) return false; await sleep(80); } };
const AND_UA = 'Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36';
const IOS_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1';
const IOS_FB_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/21F90 [FBAN/FBIOS;FBAV/470.0.0.30.109;FBDV/iPhone15,2;]';
const FB_UA = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/131.0.0.0 Mobile Safari/537.36 [FB_IAB/MESSENGER;FBAV/480.0.0.0;]';
async function open(url, gum = 'fake', ua = null, size = [390, 844], noStills = false, light = '') {
  const page = await chrome.page({ width: size[0], height: size[1], mobile: true });
  if (ua) await page.send('Network.setUserAgentOverride', { userAgent: ua });
  await page.send('Page.addScriptToEvaluateOnNewDocument', { source: SPY(gum, noStills, light) });
  await page.goto(origin + url);
  await page.loaded();
  await waitFor(page, "!!document.querySelector('[data-testid=camera-direct]')", 20000);
  await sleep(600);
  return page;
}
const tap = (page, id) => page.eval(`document.querySelector('[data-testid=${id}]').click()`);
const j = async (page, expr) => JSON.parse(await page.eval(`JSON.stringify(${expr})`));

try {
  // ---- burst
  {
    const page = await open('/try?lang=lt&cam=1&auto=0');
    await page.goto(`${origin}/try?lang=lt`);           // the same tab without ?cam=1: it remembers
    await page.loaded();
    await waitFor(page, "!!document.querySelector('[data-testid=camera-direct]')", 20000);
    await sleep(600);
    await page.eval('window.scrollTo(0, 240)');
    await sleep(200);
    const y0 = await page.eval('Math.round(scrollY)');
    await tap(page, 'camera-direct');
    const opened = await waitFor(page, "!!document.querySelector('[data-testid=live-camera]')", 10000);
    ok('burst', opened, 'the gold button opens the camera view (the tab kept ?cam=1)');
    await sleep(300);
    const lock = await j(page, "({ y: Math.round(scrollY), html: document.documentElement.style.overflow, body: document.body.style.overflow })");
    await page.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: 195, y: 400, deltaX: 0, deltaY: 600 });
    await sleep(400);
    const y2 = await page.eval('Math.round(scrollY)');
    ok('lock', y0 > 0 && lock.y === 0 && lock.html === 'hidden' && lock.body === 'hidden' && y2 === 0,
      `the page behind is at its top and does not scroll while the view is open (before ${y0}, open ${JSON.stringify(lock)}, after a wheel ${y2})`);
    const ready = await waitFor(page, "!!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled", 10000);
    const facts = await page.eval("(document.querySelector('[data-testid=live-facts]') || {}).textContent || ''");
    const hint = await page.eval("document.querySelector('[data-testid=live-camera]').textContent");
    ok('burst', ready && /^vv \d+\/\d+ in \d+ sc \d+ . video \d+x\d+ . zoom/.test(facts) && hint.includes('Laikykite akį apskritime'), `the view is ready, shows the hint and the camera's facts: "${facts}"`);
    const before = await page.eval("(document.querySelector('[data-testid=live-burst]') || {}).textContent || ''");
    ok('burst', before === 'Padarysime 4 kadrus. Nejudėkite iki signalo.', `before the tap the second line says how many pictures one tap takes: "${before}"`);
    const countLine = await page.eval("(document.querySelector('[data-testid=live-countline]') || {}).textContent || ''");
    ok('countdown', countLine === 'Paspaudę turėsite 3 sekundes atsukti telefoną į akį.', `before the tap a line under the hint says the 3 seconds: "${countLine}"`);
    ok('auto', !(await page.eval("!!document.querySelector('[data-testid=live-autoline]') || !!document.querySelector('[data-testid=live-why]')")),
      'with ?auto=0 the view has no automatic line and no reason line (the manual way as before)');
    const clicksBefore = (await j(page, 'window.__clicks')).length;
    await tap(page, 'live-shutter');
    // what the person sees during the burst, sampled until the view closes: the count, the shutter, the "Done"
    const seen = { counts: [], disabled: true, done: false, ring: false };
    const down = { numbers: [], enabled: true, labels: new Set(), line: false, sentEarly: false };
    for (let t0 = Date.now(); Date.now() - t0 < 30000;) {
      const s = await j(page, "(() => { const v = document.querySelector('[data-testid=live-camera]'); if (!v) return null; const c = v.querySelector('[data-testid=live-count]'); const b = v.querySelector('[data-testid=live-shutter]'); const n = v.querySelector('[data-testid=live-countdown]'); return { c: c ? c.textContent : null, d: !!(b && b.disabled), done: !!v.querySelector('[data-testid=live-done]'), ring: !!v.querySelector('[data-testid=live-ring]'), n: n ? n.textContent : null, label: b && b.getAttribute('aria-label'), line: !!v.querySelector('[data-testid=live-countline]'), sent: window.__sent.length }; })()");
      if (!s) break;
      if (s.n) {
        if (down.numbers[down.numbers.length - 1] !== s.n) down.numbers.push(s.n);
        if (s.d) down.enabled = false;
        down.labels.add(s.label); down.line = down.line || s.line; down.sentEarly = down.sentEarly || s.sent > 0;
      }
      if (s.c && seen.counts[seen.counts.length - 1] !== s.c) seen.counts.push(s.c);
      if ((s.c || s.done) && !s.d) seen.disabled = false;
      seen.done = seen.done || s.done; seen.ring = seen.ring || s.ring;
      await sleep(60);
    }
    ok('countdown', down.numbers.join() === '3,2,1' && down.enabled && [...down.labels].join() === 'Atšaukti' && !down.line && !down.sentEarly,
      `after the tap a big 3, 2, 1, the shutter usable as its cancel button, the 3 seconds line gone, nothing sent before the burst (${JSON.stringify({ ...down, labels: [...down.labels] })})`);
    ok('burst', seen.counts.join() === '1 / 4,2 / 4,3 / 4,4 / 4' && seen.disabled && seen.done && seen.ring,
      `during the burst the count goes 1 / 4 to 4 / 4 with the ring, the shutter stays disabled, then "Done" shows and the view closes (${JSON.stringify(seen)})`);
    const sent = await waitFor(page, "window.__sent.filter((b) => b.device && b.device.source === 'live').length >= 4 && !document.querySelector('[data-testid=live-camera]')", 30000);
    await sleep(1500);
    const bodies = await j(page, "window.__sent.map((b) => ({ source: b.device && b.device.source, cap: b.device && b.device.cap, w: b.origWidth, h: b.origHeight }))");
    const cap = bodies[0]?.cap ?? {};
    const stills = await j(page, '({ takes: window.__takes, caps: window.__photoCaps })');
    const offered = !!(stills.caps && stills.caps.w && stills.caps.w.max > 0);
    ok('still', !offered || (stills.takes.length >= 3 && !!stills.takes[0] && stills.takes[0].w > 0 && stills.takes[0].w <= 4096 && stills.takes[0].w * stills.takes[0].h <= 12e6),
      `the camera offers stills ${JSON.stringify(stills.caps)}: the page asks the largest up to 4096 px and 12 MP (${JSON.stringify(stills.takes)})`);
    ok('burst', sent && bodies.length === 4 && bodies.every((b) => b.source === 'live' && b.cap && b.cap.how === 'live' && ['still', 'frame'].includes(b.cap.lm) && /^mp\d+$/.test(b.cap.lres) && ['track', 'css'].includes(b.cap.zoom) && ['yes', 'no'].includes(b.cap.torch) && b.w > 0),
      `one tap sent 4 pictures to /api/analyze as live photos with their codes: ${JSON.stringify(bodies.map((b) => [b.w, b.h]))} ${JSON.stringify(cap)}`);
    const after = await j(page, "({ view: !!document.querySelector('[data-testid=live-camera]'), live: window.__streams.flatMap((s) => s.getTracks()).filter((t) => t.readyState !== 'ended').length, streams: window.__streams.length })");
    ok('burst', !after.view && after.live === 0 && after.streams === 1, `the view closed and the camera is stopped: ${JSON.stringify(after)}`);
    const clicks = (await j(page, 'window.__clicks')).length;
    ok('burst', clicks === clicksBefore, 'no input was opened on the way');
    await page.close();
  }
  // a second tap during the countdown cancels it: no burst, nothing sent, the view stays open and ready with its lines back; the close button during a
  // countdown stops it too
  {
    const page = await open('/try?lang=lt&cam=1&auto=0');
    await tap(page, 'camera-direct');
    await waitFor(page, "!!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled", 10000);
    await tap(page, 'live-shutter');
    const counting = await waitFor(page, "!!document.querySelector('[data-testid=live-countdown]')", 2000);
    await sleep(500);
    await tap(page, 'live-shutter');
    await sleep(3500);
    const st = await j(page, "({ view: !!document.querySelector('[data-testid=live-camera]'), n: !!document.querySelector('[data-testid=live-countdown]'), count: !!document.querySelector('[data-testid=live-count]'), sent: window.__sent.length, line: !!document.querySelector('[data-testid=live-countline]'), label: document.querySelector('[data-testid=live-shutter]').getAttribute('aria-label'), ready: !document.querySelector('[data-testid=live-shutter]').disabled })");
    ok('countdown', counting && st.view && !st.n && !st.count && st.sent === 0 && st.line && st.label === 'Fotografuoti' && st.ready,
      `a second tap during the countdown cancels it: no burst, nothing sent, the view ready again (${JSON.stringify(st)})`);
    await tap(page, 'live-shutter');
    await waitFor(page, "!!document.querySelector('[data-testid=live-countdown]')", 2000);
    await page.eval("document.querySelector('[data-testid=live-close]').click()");
    await sleep(3200);
    const st2 = await j(page, "({ view: !!document.querySelector('[data-testid=live-camera]'), sent: window.__sent.length, live: window.__streams.flatMap((s) => s.getTracks()).filter((t) => t.readyState !== 'ended').length })");
    ok('countdown', !st2.view && st2.sent === 0 && st2.live === 0, `the close button during a countdown closes the view, stops the camera and sends nothing (${JSON.stringify(st2)})`);
    await page.close();
  }

  // the close button stops the camera too (a hidden page does the same in the code: not drivable in a headless tab)
  {
    const page = await open('/try?lang=en&cam=1&auto=0');
    await tap(page, 'camera-direct');
    await waitFor(page, "!!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled", 10000);
    await page.eval("document.querySelector('[data-testid=live-close]').click()");
    await sleep(500);
    const st = await j(page, "({ view: !!document.querySelector('[data-testid=live-camera]'), live: window.__streams.flatMap((s) => s.getTracks()).filter((t) => t.readyState !== 'ended').length, sent: window.__sent.length, html: document.documentElement.style.overflow, body: document.body.style.overflow })");
    ok('burst', !st.view && st.live === 0 && st.sent === 0 && st.html === '' && st.body === '', `the close button closes the view, stops the camera and gives the page back, nothing sent: ${JSON.stringify(st)}`);
    await page.close();
  }

  // ---- an in-app browser (Messenger's Android web view reports more height than it shows): the controls keep out of the top 72 and the bottom 100 px
  {
    const page = await open('/try?lang=lt&cam=1&auto=0', 'fake', FB_UA, [360, 740]);
    await tap(page, 'camera-direct');
    await waitFor(page, "!!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled", 10000);
    // the words at the top (before the tap, and the count during the burst) keep clear of the close button and inside the band the web view surely shows:
    // every line's text (its own rectangle, not its box) ends before the button's left edge or below its bottom, and starts 72 px or more below the view's top
    const words = `(() => { const v = document.querySelector('[data-testid=live-camera]').getBoundingClientRect(); const x = document.querySelector('[data-testid=live-close]').getBoundingClientRect(); const out = []; for (const p of document.querySelectorAll('[data-testid=live-hint] p')) { const rg = document.createRange(); rg.selectNodeContents(p); for (const r of rg.getClientRects()) out.push({ t: Math.round(r.top - v.top), b: Math.round(r.bottom - v.top), l: Math.round(r.left), r: Math.round(r.right) }); } return { lines: out, x: { l: Math.round(x.left), b: Math.round(x.bottom - v.top) }, circle: Math.round(document.querySelector('[data-testid=live-camera] > div[aria-hidden]').getBoundingClientRect().top - v.top) }; })()`;
    const clear = (w) => w.lines.length > 0 && w.lines.every((r) => r.t >= 72 && (r.r <= w.x.l || r.t >= w.x.b));
    const w1 = await j(page, words);
    await tap(page, 'live-shutter');
    await waitFor(page, "!!document.querySelector('[data-testid=live-count]')", 5000);
    const w2 = await j(page, words);
    ok('inapp', clear(w1) && clear(w2) && w1.lines.length >= 2 && w2.lines.length >= 2,
      `at 360 x 740 in Messenger's browser the hint, the second line and the count keep 72 px below the top and clear of the close button (before ${JSON.stringify(w1)}, during ${JSON.stringify(w2)})`);
    await waitFor(page, "!document.querySelector('[data-testid=live-camera]')", 20000);
    await page.close();
    // automatic (what everybody gets): its longer line, in the four longest languages, keeps clear too and stays above the circle
    for (const l of ['lt', 'de', 'hu', 'fi']) {
      const p = await open(`/try?lang=${l}`, 'fake', FB_UA, [360, 740]);
      await tap(p, 'camera-direct');
      await waitFor(p, "!!document.querySelector('[data-testid=live-autoline]')", 10000);
      const w = await j(p, words);
      const low = Math.max(...w.lines.map((r) => r.b ?? 0));
      ok('inapp', clear(w) && w.lines.length >= 2, `${l}: the automatic lines at 360 x 740 keep clear of the close button (${JSON.stringify(w)}, lowest ${low})`);
      if (shots) { mkdirSync(shots, { recursive: true }); writeFileSync(join(shots, `inapp_auto_${l}.png`), await p.shot()); }
      await p.close();
    }
    const page2 = await open('/try?lang=lt&cam=1&auto=0', 'fake', FB_UA);
    await tap(page2, 'camera-direct');
    await waitFor(page2, "!!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled", 10000);
    const g = await j(page2, "(() => { const r = (s) => document.querySelector(s).getBoundingClientRect(); const v = r('[data-testid=live-camera]'), h = r('[data-testid=live-hint]'), x = r('[data-testid=live-close]'), s = r('[data-testid=live-shutter]'); return { vTop: Math.round(v.top), vBottom: Math.round(v.bottom), hint: Math.round(h.top - v.top), close: Math.round(x.top - v.top), shutter: Math.round(v.bottom - s.bottom), vv: Math.round(visualViewport.height) }; })()");
    ok('inapp', g.hint >= 72 && g.close >= 72 && g.shutter >= 100 && g.vBottom - g.vTop === g.vv,
      `in Messenger's browser the hint and the close button stand 72 px or more below the view's top and the shutter 100 px or more above its bottom; the view is the visual viewport (${JSON.stringify(g)})`);
    await page2.close();
    const plain = await open('/try?lang=lt&cam=1&auto=0');
    await tap(plain, 'camera-direct');
    await waitFor(plain, "!!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled", 10000);
    const p2 = await j(plain, "(() => { const r = (s) => document.querySelector(s).getBoundingClientRect(); const v = r('[data-testid=live-camera]'), s = r('[data-testid=live-shutter]'); return { shutter: Math.round(v.bottom - s.bottom) }; })()");
    ok('inapp', p2.shutter < 100, `in Chrome the bar is not raised (${JSON.stringify(p2)})`);
    await plain.close();
  }

  // ---- darkness: a fake camera that films black (a one-frame Y4M file, looped by Chrome): the second line warns, the shutter stays usable
  {
    const dir = mkdtempSync(join(tmpdir(), 'livecam-'));
    const y4m = join(dir, 'black.y4m');
    writeFileSync(y4m, Buffer.concat([Buffer.from('YUV4MPEG2 W320 H240 F30:1 Ip A1:1 C420jpeg\nFRAME\n'), Buffer.alloc(320 * 240, 16), Buffer.alloc(160 * 120 * 2, 128)]));
    const dark = await launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', `--use-file-for-fake-video-capture=${y4m}`] });
    try {
      const page = await dark.page({ width: 390, height: 844, mobile: true });
      await page.send('Page.addScriptToEvaluateOnNewDocument', { source: SPY('fake') });
      await page.goto(`${origin}/try?lang=lt&cam=1&auto=0`);
      await page.loaded();
      await waitFor(page, "!!document.querySelector('[data-testid=camera-direct]')", 20000);
      await sleep(600);
      await tap(page, 'camera-direct');
      const warned = await waitFor(page, "!!document.querySelector('[data-testid=live-dark]')", 10000);
      const st = await j(page, "({ line: (document.querySelector('[data-testid=live-dark]') || {}).textContent || '', shutter: !!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled, burst: !!document.querySelector('[data-testid=live-burst]') })");
      ok('dark', warned && st.line === 'Per tamsu, prieikite prie lango' && st.shutter && !st.burst,
        `a black picture: the second line says it is too dark, the shutter stays usable (${JSON.stringify(st)})`);
      await page.close();
    } finally {
      await dark.close();
    }
  }

  // ---- auto (2026-12-11): automatic capture with Chrome's fake camera playing a video file made here from the sample eye (in a temp folder)
  {
    const dir = mkdtempSync(join(tmpdir(), 'livecam-auto-'));
    const W = 1280, H = 720;
    // the frames, drawn by Chrome itself from the repository's sample eye (no ffmpeg): the eye small in the middle of a skin coloured frame, as the
    // fake camera's 2x crop and the detector's square see a real eye from about 12 cm (an iris of about 80 px, 0.45 of the square)
    const maker = await chrome.page({ width: 400, height: 300 });
    await maker.goto(`${origin}/assets/sample_eye_blue_1789706902835.jpg`);
    await maker.loaded();
    const rgba = {};
    for (const kind of ['eye', 'blur', 'skin', 'side']) {
      rgba[kind] = Buffer.from(await maker.eval(`(async () => {
        const img = new Image(); img.src = '/assets/sample_eye_blue_1789706902835.jpg'; await img.decode();
        const c = document.createElement('canvas'); c.width = ${W}; c.height = ${H}; const g = c.getContext('2d');
        g.fillStyle = 'rgb(196,150,128)'; g.fillRect(0, 0, ${W}, ${H});
        if ('${kind}' === 'skin') g.drawImage(img, 0, 0, 300, 300, 0, 0, ${W}, ${H});
        else { const s = 0.15; g.filter = '${kind}' === 'blur' ? 'blur(3px)' : 'none'; g.drawImage(img, ${W / 2} + ('${kind}' === 'side' ? 52 : 0) - 510 * s, ${H / 2} - ('${kind}' === 'side' ? 24 : 0) - 505 * s, 1024 * s, 1024 * s); }
        const px = g.getImageData(0, 0, ${W}, ${H}).data; let s = ''; for (let i = 0; i < px.length; i += 32768) s += String.fromCharCode.apply(null, px.subarray(i, i + 32768));
        return btoa(s);
      })()`), 'base64');
    }
    await maker.close();
    // RGBA to the Y4M's 4:2:0 (BT.601, video range)
    const i420 = (px) => {
      const y = Buffer.alloc(W * H), u = Buffer.alloc((W / 2) * (H / 2)), v = Buffer.alloc((W / 2) * (H / 2));
      for (let i = 0; i < W * H; i++) y[i] = Math.round(16 + 0.257 * px[i * 4] + 0.504 * px[i * 4 + 1] + 0.098 * px[i * 4 + 2]);
      for (let yy = 0; yy < H / 2; yy++) for (let xx = 0; xx < W / 2; xx++) {
        let r = 0, g = 0, b = 0;
        for (const [dx, dy] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { const k = ((yy * 2 + dy) * W + xx * 2 + dx) * 4; r += px[k] / 4; g += px[k + 1] / 4; b += px[k + 2] / 4; }
        u[yy * (W / 2) + xx] = Math.round(128 - 0.148 * r - 0.291 * g + 0.439 * b); v[yy * (W / 2) + xx] = Math.round(128 + 0.439 * r - 0.368 * g - 0.071 * b);
      }
      return Buffer.concat([Buffer.from('FRAME\n'), y, u, v]);
    };
    const frame = { eye: i420(rgba.eye), blur: i420(rgba.blur), skin: i420(rgba.skin), side: i420(rgba.side) };
    const y4m = (name, parts) => { const f = join(dir, `${name}.y4m`); writeFileSync(f, Buffer.concat([Buffer.from(`YUV4MPEG2 W${W} H${H} F5:1 Ip A1:1 C420jpeg\n`), ...parts])); return f; };
    const files = {
      eye: y4m('eye', [...Array(8).fill(frame.blur), ...Array(17).fill(frame.eye)]),     // 1.6 s blurred, then 3.4 s sharp, looped by Chrome
      skin: y4m('skin', [frame.skin]),                                                    // never an eye
      blur: y4m('blur', [frame.blur]),                                                    // an eye, never sharp
      side: y4m('side', [frame.side]),                                                    // a sharp eye a seventh of the view's width right of the middle
    };
    if (shots) mkdirSync(shots, { recursive: true });
    const snap = async (page, name) => { if (shots) writeFileSync(join(shots, `${name}.png`), await page.shot()); };
    const state = "(() => { const v = document.querySelector('[data-testid=live-camera]'); if (!v) return null; const q = (id) => v.querySelector(`[data-testid=${id}]`); const b = q('live-shutter'); return { line: (q('live-autoline') || {}).textContent || '', why: (q('live-why') || {}).textContent || '', orTap: (q('live-ortap') || {}).textContent || '', ring: !!b && b.className.includes('ring-4'), locked: !!q('live-locked'), gold: (q('live-circle') || { className: '' }).className.includes('border-gold'), count: (q('live-count') || {}).textContent || '', countdown: (q('live-countdown') || {}).textContent || '', done: !!q('live-done'), countline: !!q('live-countline'), ready: !!b && !b.disabled, sent: window.__sent.length }; })()";
    const AUTO_LINE = 'Atsukite telefoną į akį, apie 10-15 cm. Kai rainelė bus ryški, pyptelės ir nufotografuos pats. Nejudėkite.';
    const withFile = async (file, fn) => {
      const b = await launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', `--use-file-for-fake-video-capture=${file}`] });
      try { await fn(b); } finally { await b.close(); }
    };
    const openIn = async (b, url, ua) => {
      const page = await b.page({ width: 390, height: 844, mobile: true });
      if (ua) await page.send('Network.setUserAgentOverride', { userAgent: ua });
      await page.send('Page.addScriptToEvaluateOnNewDocument', { source: SPY('fake') });
      await page.goto(origin + url);
      await page.loaded();
      await waitFor(page, "!!document.querySelector('[data-testid=camera-direct]')", 20000);
      await sleep(600);
      await tap(page, 'camera-direct');
      await waitFor(page, "!!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled", 15000);
      return page;
    };
    try {
      // the eye: an Android's own default camera, nothing in the address; nobody touches the shutter
      await withFile(files.eye, async (b) => {
        const page = await openIn(b, '/try?lang=lt', AND_UA);
        const t0 = Date.now();
        const first = await j(page, state);
        ok('auto', first && first.line === AUTO_LINE && !first.countline && !first.why, `with nothing in the address the line instead of the countdown's says what will happen (${JSON.stringify(first)})`);
        const seen = { counts: [], locked: false, gold: false, lockAt: 0, done: false, countdown: false, why: new Set() };
        let lockShot = false;
        for (let t1 = Date.now(); Date.now() - t1 < 30000;) {
          const s = await j(page, state);
          if (!s) break;
          if (s.locked && !seen.locked) { seen.lockAt = Date.now() - t0; if (!lockShot) { lockShot = true; await snap(page, 'auto_3_lock'); } }
          seen.locked = seen.locked || s.locked; seen.gold = seen.gold || s.gold; seen.done = seen.done || s.done; seen.countdown = seen.countdown || !!s.countdown;
          if (s.why) seen.why.add(s.why);
          if (s.count && seen.counts[seen.counts.length - 1] !== s.count) seen.counts.push(s.count);
          await sleep(50);
        }
        const sent = await waitFor(page, "window.__sent.filter((b) => b.device && b.device.source === 'live').length >= 4 && !document.querySelector('[data-testid=live-camera]')", 20000);
        await sleep(1500);
        const bodies = await j(page, "window.__sent.map((b) => ({ source: b.device && b.device.source, how: b.device && b.device.cap && b.device.cap.how, w: b.origWidth }))");
        const takes = await j(page, 'window.__takes.length');
        const left = await j(page, "window.__streams.flatMap((s) => s.getTracks()).filter((t) => t.readyState !== 'ended').length");
        ok('auto', seen.locked && seen.gold && !seen.countdown && seen.counts[seen.counts.length - 1] === '6 / 6' && seen.done,
          `the eye video locks by itself (${seen.lockAt} ms after the view was ready; the first 1.6 s of the file are blurred), the circle turns gold, no countdown, 6 pictures with the count, then "Done" (${JSON.stringify({ ...seen, why: [...seen.why] })})`);
        ok('auto', sent && bodies.length === 4 && bodies.every((x) => x.source === 'live' && x.how === 'live' && x.w > 0) && left === 0,
          `with no shutter press the 4 sharpest of the 6 went to /api/analyze as live photos, the view closed and the camera stopped (${JSON.stringify(bodies)}, stills asked ${takes}, live tracks ${left})`);
        await page.close();
      });
      // no eye: never shoots; the reason after 3 s, the shutter offered after 12 s; its press runs the countdown and the burst (4 of 6)
      await withFile(files.skin, async (b) => {
        const page = await openIn(b, '/try?lang=lt&cam=1', null);
        const t0 = Date.now();
        await sleep(800);
        await snap(page, 'auto_1_waiting');
        const early = await j(page, state);
        await waitFor(page, "!!document.querySelector('[data-testid=live-why]')", 6000);
        const whyAt = Date.now() - t0;
        const mid = await j(page, state);
        await snap(page, 'auto_2_hint');
        await waitFor(page, "!!document.querySelector('[data-testid=live-ortap]')", 15000);
        const tapAt = Date.now() - t0;
        const late = await j(page, state);
        await snap(page, 'auto_4_button');
        ok('auto', early && !early.why && !early.orTap && mid.why === 'Akies nematyti. Savo akį fotografuokite prieš veidrodį, jame matysite ekraną' && whyAt >= 2800 && !mid.orTap && !mid.ring,
          `a video with no eye: nothing at first, after about 3 s the reason "${mid.why}" (${whyAt} ms)`);
        ok('auto', late.orTap === 'Arba paspauskite mygtuką' && late.ring && tapAt >= 11500 && late.sent === 0 && !late.count && !late.locked,
          `after about 12 s (${tapAt} ms) the line offers the shutter and the shutter is highlighted; nothing was taken (${JSON.stringify(late)})`);
        await tap(page, 'live-shutter');
        const down = await waitFor(page, "(document.querySelector('[data-testid=live-countdown]') || {}).textContent === '3'", 3000);
        const sent = await waitFor(page, "window.__sent.filter((b) => b.device && b.device.source === 'live').length >= 4 && !document.querySelector('[data-testid=live-camera]')", 30000);
        await sleep(1200);
        const n = await j(page, 'window.__sent.length');
        ok('auto', down && sent && n === 4, `the shutter, pressed, runs the countdown and the burst as before, and the sharpest 4 of 6 go (${n} sent)`);
        await page.close();
      });
      // a sharp eye at the side of the view (2027-01-01, the owner on his balcony: nothing happened and he pressed the shutter himself): it is found and taken
      await withFile(files.side, async (b) => {
        const page = await openIn(b, '/try?lang=lt', AND_UA);
        const t0 = Date.now();
        const locked = await waitFor(page, `(() => { const s = ${state}; return !!s && (s.locked || !!s.count); })()`, 8000);
        const at = Date.now() - t0;
        const sent = await waitFor(page, "window.__sent.filter((b) => b.device && b.device.source === 'live').length >= 4 && !document.querySelector('[data-testid=live-camera]')", 20000);
        ok('auto', locked && sent && at < 6000, `an eye at the side of the view locks by itself (${at} ms after the view was ready) and its 4 sharpest pictures go`);
        await page.close();
      });
      // the eye, blurred all the time (2027-01-02: this phone gives no better, and the shutter would take the same): the reason first, then it is taken all the same
      await withFile(files.blur, async (b) => {
        const page = await openIn(b, '/try?lang=lt', IOS_UA);
        const t0 = Date.now();
        await sleep(600);
        const early = await j(page, state);
        const locked = await waitFor(page, `(() => { const s = ${state}; return !!s && (s.locked || !!s.count); })()`, 12000);
        const at = Date.now() - t0;
        const sent = await waitFor(page, "window.__sent.filter((b) => b.device && b.device.source === 'live').length >= 4 && !document.querySelector('[data-testid=live-camera]')", 20000);
        const by = await j(page, 'window.__sent.map((b) => b.device && b.device.cap && b.device.cap.by)');
        ok('auto', early && early.sent === 0 && !early.locked && locked && at >= 1300 && at < 9000 && sent && by.every((v) => v === 'auto'),
          `an iPhone with a blurred eye in view: not at once, but it is taken while it is held (${at} ms after the view was ready), and the facts say the page took it (${JSON.stringify(by)})`);
        await page.close();
      });
      // the phone turned away right after the moment (2027-01-02, the owner: "it found something, but I tilted the phone", and bushes were sent): nothing goes, the watch
      // goes on, and the eye is taken when it is back. From the moment on every picture is drawn as plain skin here, until the test turns "the phone" back.
      await withFile(files.eye, async (b) => {
        const page = await openIn(b, '/try?lang=lt', AND_UA);
        await page.eval(`(() => {
          const D = CanvasRenderingContext2D.prototype.drawImage; window.__away = false; window.__gone = 0;
          CanvasRenderingContext2D.prototype.drawImage = function (...a) { if (!window.__away) return D.apply(this, a); this.fillStyle = 'rgb(196,150,128)'; this.fillRect(0, 0, this.canvas.width, this.canvas.height); };
          new MutationObserver(() => { if (!window.__gone && document.querySelector('[data-testid=live-locked]')) { window.__gone = 1; window.__away = true; } }).observe(document.body, { subtree: true, childList: true, attributes: true });
        })()`);
        const locked = await waitFor(page, 'window.__gone === 1', 12000);
        const back = await waitFor(page, `(() => { const s = ${state}; return !!s && !s.locked && !s.count && !s.done; })()`, 15000);
        await sleep(1200);
        const st = await j(page, state);
        ok('auto', locked && back && st && st.sent === 0 && !st.locked && st.line === AUTO_LINE, `an eye that is gone when the pictures are taken: nothing is sent, the view stays and watches again (${JSON.stringify(st)})`);
        await page.eval('window.__away = false');
        const sent = await waitFor(page, "window.__sent.filter((b) => b.device && b.device.source === 'live').length >= 4 && !document.querySelector('[data-testid=live-camera]')", 25000);
        ok('auto', sent && (await j(page, 'window.__sent.length')) === 4, 'and when the eye is back it is found again and its 4 sharpest pictures go');
        await page.close();
      });
    } finally {
      try { rmSync(dir, { recursive: true, force: true }); } catch { /* the temp folder is cleaned by the OS */ }
    }
  }

  // ---- light (2027-01-01, the owner: "the phone's flashlight is a must ... they can switch it off")
  {
    const LIGHT = "[...document.querySelectorAll('[data-testid=live-camera] button[aria-pressed]')][0]";
    const SHUT = "!!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled";
    const page = await open('/try?lang=lt&auto=0', 'fake', AND_UA, [390, 844], false, 'yes');
    await tap(page, 'camera-direct');
    const ready = await waitFor(page, SHUT, 10000);
    const st = await j(page, `({ asked: window.__light, lit: window.__lit, pressed: (${LIGHT} || { getAttribute: () => null }).getAttribute('aria-pressed') })`);
    ok('light', ready && st.lit === true && st.asked[0] === true && st.pressed === 'true', `the light comes on by itself when the view opens, and its button shows it (${JSON.stringify(st)})`);
    await page.eval(`${LIGHT}.click()`);
    await waitFor(page, SHUT, 5000);
    const off = await j(page, `({ lit: window.__lit, pressed: ${LIGHT}.getAttribute('aria-pressed') })`);
    await page.eval("document.querySelector('[data-testid=live-close]').click()");
    await sleep(500);
    const n0 = await page.eval('window.__light.length');
    await tap(page, 'camera-direct');
    await waitFor(page, SHUT, 10000);
    await sleep(900);
    const again = await j(page, `({ lit: window.__lit, more: window.__light.length - ${n0}, pressed: ${LIGHT}.getAttribute('aria-pressed') })`);
    ok('light', off.lit === false && off.pressed === 'false' && again.lit === false && again.more === 0 && again.pressed === 'false',
      `its button switches it off, and it stays off when the view is opened again (${JSON.stringify({ off, again })})`);
    await page.eval(`${LIGHT}.click()`);
    await waitFor(page, `${SHUT} && ${LIGHT}.getAttribute('aria-pressed') === 'true'`, 5000);
    await tap(page, 'live-shutter');
    const sent = await waitFor(page, "window.__sent.filter((b) => b.device && b.device.source === 'live').length >= 4", 30000);
    const caps = await j(page, 'window.__sent.map((b) => b.device && b.device.cap)');
    ok('light', sent && caps.length === 4 && caps.every((c) => c && c.torch === 'yes' && c.lit === 'yes' && c.lm === 'frame'), `with the light on the pictures are frames of the video and say so (${JSON.stringify(caps[0])})`);
    await page.close();
    const mute = await open('/try?lang=lt&auto=0', 'fake', AND_UA, [390, 844], false, 'mute');
    await tap(mute, 'camera-direct');
    const t0 = Date.now();
    const usable = await waitFor(mute, SHUT, 12000);
    const m = await j(mute, `({ asked: window.__light.length, pressed: ${LIGHT}.getAttribute('aria-pressed') })`);
    ok('light', usable && m.asked === 2 && m.pressed === 'false', `a camera that never answers: asked twice, then the shutter is free without the light (${Date.now() - t0} ms, ${JSON.stringify(m)})`);
    await mute.close();
  }

  // ---- fallback
  for (const gum of ['deny', 'none']) {
    const page = await open('/try?lang=lt&cam=1', gum);
    await tap(page, 'camera-direct');
    const got = await waitFor(page, "window.__clicks.some((c) => c.capture === 'environment')", 8000);
    await sleep(300);
    const st = await j(page, "({ view: !!document.querySelector('[data-testid=live-camera]'), clicks: window.__clicks, alert: [...document.querySelectorAll('[role=alert]')].map((e) => e.textContent).join('|'), line: (document.querySelector('[data-testid=cam-fail]') || {}).textContent || '' })");
    ok('fallback', got && !st.view && !st.alert && st.line === `cam: ${gum === 'deny' ? 'denied' : 'unsupported'}`, `${gum === 'deny' ? 'getUserMedia refused' : 'no camera API'}: the capture input opens instead, no view, no error text (${JSON.stringify(st)})`);
    await page.close();
  }

  // ---- off: a computer (this browser's own user agent), and an Android and an iPhone that said ?cam=0
  for (const [who, url, ua] of [['a computer', '/try?lang=lt', null], ['an Android with ?cam=0', '/try?lang=lt&cam=0', AND_UA], ['an iPhone with ?cam=0', '/try?lang=lt&cam=0', IOS_UA]]) {
    const page = await open(url, 'fake', ua);
    await tap(page, 'camera-direct');
    await sleep(800);
    const st = await j(page, "({ view: !!document.querySelector('[data-testid=live-camera]'), clicks: window.__clicks, chunk: performance.getEntriesByType('resource').some((r) => /LiveCamera/.test(r.name)), streams: window.__streams.length, line: !!document.querySelector('[data-testid=cam-fail]') })");
    ok('off', !st.view && st.clicks.length === 1 && st.clicks[0].capture === 'environment' && !st.chunk && st.streams === 0 && !st.line,
      `${who}: the gold button opens the capture input and the camera's chunk is never loaded (${JSON.stringify(st)})`);
    await page.close();
  }

  // ---- default (2026-12-02): an Android and an iPhone get the camera view without ?cam=1, in their own browser and in Facebook's, with no facts line; the
  // burst goes out as live. The iPhone pages have no ImageCapture (a real iPhone has none), so their pictures must be frames of the video
  for (const [who, ua, ios] of [['Android Chrome', AND_UA, false], ["Facebook's Android browser", FB_UA, false], ['iPhone Safari', IOS_UA, true], ["Facebook's iPhone browser", IOS_FB_UA, true]]) {
    const page = await open('/try?lang=lt', 'fake', ua, [390, 844], ios);
    const step = await page.eval("[...document.querySelectorAll('[data-testid=capture-guide] li')].map((e) => e.textContent).join(' | ')");
    await tap(page, 'camera-direct');
    const opened = await waitFor(page, "!!document.querySelector('[data-testid=live-shutter]') && !document.querySelector('[data-testid=live-shutter]').disabled", 10000);
    const st = await j(page, "({ facts: !!document.querySelector('[data-testid=live-facts]'), auto: !!document.querySelector('[data-testid=live-autoline]'), clicks: window.__clicks.length, hint: (document.querySelector('[data-testid=live-camera]') || {}).textContent || '' })");
    ok('default', opened && !st.facts && st.auto && st.clicks === 0 && st.hint.includes('Laikykite akį apskritime') && /apie 10-15\scm/.test(step),
      `${who} without ?cam=1: the gold button opens the camera view with automatic capture on, no facts line, no input opened, the tips say the live distance (${JSON.stringify(st)}; ${step})`);
    await tap(page, 'live-shutter');
    const sent = await waitFor(page, "window.__sent.filter((b) => b.device && b.device.source === 'live').length >= 4 && !document.querySelector('[data-testid=live-camera]')", 30000);
    const caps = await j(page, "window.__sent.map((b) => b.device && b.device.cap && b.device.cap.how)");
    const lms = await j(page, "window.__sent.map((b) => b.device && b.device.cap && b.device.cap.lm)");
    ok('default', sent && caps.length === 4 && caps.every((h) => h === 'live') && (!ios || lms.every((m) => m === 'frame')),
      `${who}: one tap sent 4 live pictures (${JSON.stringify(caps)}${ios ? `, without ImageCapture all frames of the video: ${JSON.stringify(lms)}` : ''})`);
    const left = await j(page, "window.__streams.flatMap((s) => s.getTracks()).filter((t) => t.readyState !== 'ended').length");
    ok('default', left === 0, `${who}: the camera is stopped after the burst (${left} live tracks)`);
    await page.close();
  }
  for (const [gum, dev, ua] of [['deny', 'an Android', AND_UA], ['none', 'an Android', AND_UA], ['deny', 'an iPhone', IOS_UA], ['none', 'an iPhone', IOS_UA]]) {
    const page = await open('/try?lang=lt', gum, ua);
    await tap(page, 'camera-direct');
    const got = await waitFor(page, "window.__clicks.some((c) => c.capture === 'environment')", 8000);
    await sleep(300);
    const st = await j(page, "({ view: !!document.querySelector('[data-testid=live-camera]'), clicks: window.__clicks.length, alert: [...document.querySelectorAll('[role=alert]')].map((e) => e.textContent).join('|'), line: !!document.querySelector('[data-testid=cam-fail]') })");
    ok('default', got && !st.view && !st.alert && !st.line && st.clicks === 1,
      `${dev} whose camera is ${gum === 'deny' ? 'refused' : 'missing'}: the capture input opens instead, no view, no error text and no grey line (${JSON.stringify(st)})`);
    // the second tap goes straight to the capture input
    await tap(page, 'camera-direct');
    await sleep(500);
    const again = await j(page, "({ view: !!document.querySelector('[data-testid=live-camera]'), clicks: window.__clicks.length })");
    ok('default', !again.view && again.clicks === 2, `the next tap goes straight to the capture input (${JSON.stringify(again)})`);
    await page.close();
  }
} finally {
  await chrome.close();
  site.close?.();
}
if (problems.length) { console.log(`\nlive camera check FAILED (${problems.length} of ${n}):\n  ${problems.join('\n  ')}`); process.exit(1); }
console.log(`\nlive camera check ok: ${n} checks (the burst with Chrome's fake camera, automatic capture with ?auto=1, the fallback to the capture input, on by itself on Android and on an iPhone, nothing for a computer)`);
process.exit(0);
