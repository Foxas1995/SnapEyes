// The live camera inside /try (?cam=1 only, loaded lazily so /try's bundle does not grow for anybody else). The rear camera at the highest
// resolution the device gives (asked by the page inside the tap: the `stream` prop), 2x zoom (on the track when it has zoom, otherwise shown and cropped
// by us), continuous focus and tap to focus where the browser offers them, a torch button only when the track has one. One tap on the shutter takes BURST
// pictures over about a second and a half: real stills (ImageCapture.takePhoto, the largest up to about 12 MP the camera offers) where they exist, frames of
// the video otherwise; they go into the page's multi-photo path, which rates each and keeps the sharpest. Any failure gives way to the capture input with no
// error text (onFail); the camera is stopped on close, on unmount and when the page is hidden.
// 2026-11-26, the owner's Android phone in Messenger: `fixed inset-0` followed the layout viewport, which in that web view is about 90 px taller than what is
// visible and can pan, so the shutter fell below the screen. Now the page behind is locked while the view is open, the view is sized from visualViewport, and
// in Facebook's, Messenger's and Instagram's browsers the controls keep out of the top 72 and the bottom 100 px. Pure parts: ./logic.ts.
// 2026-11-27, the owner's own test: with the torch on the pictures are frames of the video (stills came out burnt and dark, logic.ts burstMethod), and the
// burst can be heard: a tick for each picture, two rising tones and a buzz at the end (the screen faces away from whoever photographs their own eye).
// 2026-12-10, the owner, after the live site of 12-02..12-04: people tapped while looking at the screen and the burst caught the room (no_eye) or a face from afar.
// Now the tap starts a countdown (logic.ts COUNT_FROM): a lower tick and a big 3, 2, 1 on the view, then the burst; a second tap during it cancels, and so do
// the close button and a hidden page. Under reduced motion the number does not pop; the ticks still sound.
// 2026-12-11, the owner ("daryk automatinį, tinka"; on for ?auto=1 first, logic.ts AUTO_DEFAULT): automatic capture. Nobody sees the screen with the rear
// camera at the eye, so the page finds the moment itself: about 7 times a second the circle's part of the video is looked at (see.ts seeEye: a round dark
// pupil near the middle, a brighter iris around it, enough light, a sharp edge); good for half a second on end, it buzzes, plays one tone, asks a focus at
// the middle and takes 6 pictures, of which the 4 sharpest go (measured on the phone the same way). Waiting, it says the main reason after about 3 s and
// offers the shutter after about 12 s; the shutter is there all the time and runs the countdown as before. On for everybody since 2026-12-31; the same day the
// detector learned to look past the light's own reflection in the pupil (see.ts withoutLamp), and a switched light restarts the wait.
// 2027-01-01, the owner ("the phone's flashlight is a must ... they can switch it off"): the light comes on by itself as soon as the video plays (logic.ts
// lightSets), the button switches it off and that is remembered (lightOff); a frame is the sharpest of three quick ones (logic.ts LUCKY_LOOKS).
import React, { useEffect, useRef, useState } from 'react';
import { Camera, Check, X, Flashlight } from 'lucide-react';
import {
  AUTO_KEEP, AUTO_MAX_TAKES, AUTO_TAKES, CRISP, FOCUS_WAIT_MS, LOCK_BUZZ, LOCK_TONE, REFOCUS_MS, SEE_EVERY_MS, SEE_SIDE, type Look, type Why,
  eyeCrop, fibres, grayOf, pickSharpest, scoreOf, seeAll, seeStrip, watchStart, watchStep, withEye,
} from './see';
import {
  MAX_TAKES, BURST, BURST_GAP_MS, COUNT_BUZZ, COUNT_FROM, COUNT_STEP_MS, DARK_EVERY_MS, DARK_SIDE, DONE_BUZZ, DONE_TONES, FRAME_WAIT_MS, GRANT_WAIT_MS, LUCKY_GAP_MS, LUCKY_LOOKS, SETTLE_MS, TICK_TONE, TONE_GAIN, TORCH_RETRY_MS, TORCH_WAIT_MS, type Cap, type Facts, type LiveFail,
  type LiveMethod, type ZoomMode,
  burstMethod, centreCrop, chooseStill, chooseZoom, circleCentre, darkHelp, debugLine, failClass, inApp, lightSets, liveCap, meanLuma, photoSettings, takeBurst, tooDark, viewInsets,
} from './logic';
import { openAudio } from './sound';

export interface LiveCameraProps {
  /** the camera, asked by the page inside the tap (getUserMedia keeps the user's gesture; nothing is awaited before it) */
  stream: Promise<MediaStream>;
  hint: string;
  /** the second line while the picture is too dark (instead of burstLine) */
  darkLine: string;
  /** under the hint before the tap: how many pictures one tap takes and to hold still (the number is BURST) */
  burstLine: string;
  /** under the hint before the tap, first: the tap gives COUNT_FROM seconds to turn the phone to the eye */
  countLine: string;
  /** the shutter's label for a screen reader while the countdown runs (a tap cancels it) */
  cancel: string;
  /** during the burst, large, with the count */
  holdStill: string;
  /** when the last picture is in */
  done: string;
  light: string;
  shutter: string;
  close: string;
  debug: boolean;
  /** automatic capture (2026-12-11, logic.ts AUTO_DEFAULT): the page finds the moment and shoots by itself; the shutter stays as the manual way */
  auto?: boolean;
  /** instead of countLine while automatic */
  autoLine?: string;
  /** the reason shown after about 3 s without the moment */
  whyLines?: Record<Why, string>;
  /** after about 12 s without the moment, with the shutter's highlight */
  orTap?: string;
  /** a sound opened by the page inside the tap that opened the view (an iPhone plays nothing otherwise); closed here */
  audio?: AudioContext | null;
  onFrames: (files: File[], cap: Cap) => void;
  onFail: (why: LiveFail) => void;
  /** the camera shows its first picture (the counter's step cam_on) */
  onReady?: () => void;
  onClose: () => void;
}

type Caps = MediaTrackCapabilities & { zoom?: { min?: number; max?: number }; torch?: boolean; focusMode?: string[] };
type Range = { min?: number; max?: number };
type PhotoSettings = { imageWidth?: number; imageHeight?: number; fillLightMode?: string };
interface ImageCaptureLike { takePhoto(settings?: PhotoSettings): Promise<Blob>; getPhotoCapabilities?(): Promise<{ imageWidth?: Range; imageHeight?: Range }> }
declare global { interface Window { ImageCapture?: new (t: MediaStreamTrack) => ImageCaptureLike } }

const timeout = (ms: number) => new Promise<never>((_, rej) => setTimeout(() => rej(Object.assign(new Error('timeout'), { name: 'TimeoutError' })), ms));
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const toBlob = (c: HTMLCanvasElement) => new Promise<Blob | null>((r) => c.toBlob(r, 'image/jpeg', 0.92));

/** One short tone, `at` ms from now; silent where the browser refuses. */
function tone(c: AudioContext | null, hz: number, ms: number, at = 0): void {
  if (!c) return;
  try {
    const o = c.createOscillator(), g = c.createGain();
    const t0 = c.currentTime + at / 1000, t1 = t0 + ms / 1000;
    o.type = 'sine'; o.frequency.value = hz;
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(TONE_GAIN, t0 + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, t1);
    o.connect(g); g.connect(c.destination);
    o.start(t0); o.stop(t1 + 0.02);
  } catch { /* no sound */ }
}
const closeAudio = (c: AudioContext | null, after: number) => { if (c) window.setTimeout(() => { c.close().catch(() => undefined); }, after); };
/** A short buzz where the phone allows it (never during the burst: a shaking phone blurs the next picture). */
const buzz = (p: number | number[]) => { try { navigator.vibrate?.(p); } catch { /* blocked or missing */ } };

/** A picture cropped to its middle for the CSS zoom (a still or a frame), as a JPEG; its canvas is released at once (memory: one still at a time). */
async function cropped(src: CanvasImageSource, w: number, h: number, factor: number): Promise<{ blob: Blob; w: number; h: number } | null> {
  const r = centreCrop(w, h, factor);
  const c = document.createElement('canvas');
  c.width = r.sw; c.height = r.sh;
  const g = c.getContext('2d');
  if (!g) return null;
  g.drawImage(src, r.sx, r.sy, r.sw, r.sh, 0, 0, r.sw, r.sh);
  const blob = await toBlob(c);
  c.width = 0; c.height = 0;
  return blob ? { blob, w: r.sw, h: r.sh } : null;
}

/** The visitor switched the light off: it stays off in every camera view until the page is loaded again. */
let lightOff = false;

/** Asks the track for the light (lightSets, one after the other until one works); true when it is as asked. A browser that does not say counts as yes. */
async function askLight(t: MediaStreamTrack, on: boolean, zoom: { mode: ZoomMode; value: number }): Promise<boolean> {
  const sets = lightSets(on, zoom);
  for (let i = 0; i < sets.length; i++) {
    if (i) await sleep(TORCH_RETRY_MS);
    try {
      // a camera that never answers must not hold the shutter: after TORCH_WAIT_MS the next set is tried
      await Promise.race([t.applyConstraints({ advanced: [sets[i] as MediaTrackConstraintSet] }), sleep(TORCH_WAIT_MS).then(() => { throw new Error('torch'); })]);
      if ((t.getSettings?.() as { torch?: boolean } | undefined)?.torch !== !on) return true;
    } catch { /* the next set */ }
  }
  return false;
}

/** The sharpest of LUCKY_LOOKS frames of the video, cropped for the CSS zoom, as a JPEG with its two measures; the canvases are released at once. */
async function sharpestFrame(v: HTMLVideoElement, factor: number, lumaOf: (c: HTMLCanvasElement) => number, scoreOf: (c: HTMLCanvasElement) => number) {
  const r = centreCrop(v.videoWidth, v.videoHeight, factor);
  let best = document.createElement('canvas'), next = document.createElement('canvas');
  let score = -1;
  for (let i = 0; i < LUCKY_LOOKS; i++) {
    if (i) await sleep(LUCKY_GAP_MS);
    next.width = r.sw; next.height = r.sh;
    const g = next.getContext('2d');
    if (!g) break;
    g.drawImage(v, r.sx, r.sy, r.sw, r.sh, 0, 0, r.sw, r.sh);
    const s = scoreOf(next);
    if (s > score) { score = s; [best, next] = [next, best]; }
  }
  const luma = score < 0 ? 0 : lumaOf(best);
  const blob = score < 0 ? null : await toBlob(best);
  for (const c of [best, next]) { c.width = 0; c.height = 0; }
  return blob ? { blob, w: r.sw, h: r.sh, luma, score } : null;
}

/** The detector's eyes (see.ts): the picture or the video, all of its width, drawn small on one canvas, and the square around an eye found there, twice as large, on the
 *  other. at: what they see, and where the eye is in the picture (parts of its width and height); score: an eye's detail, for keeping the sharpest pictures. null where
 *  nothing can be drawn. */
function looker() {
  const a = document.createElement('canvas'), b = document.createElement('canvas');
  a.width = SEE_SIDE; a.height = SEE_SIDE; b.width = SEE_SIDE; b.height = SEE_SIDE;
  const ga = a.getContext('2d', { willReadFrequently: true }), gb = b.getContext('2d', { willReadFrequently: true });
  if (!ga || !gb) return null;
  ga.imageSmoothingQuality = 'high'; gb.imageSmoothingQuality = 'high';
  const at = (src: CanvasImageSource, w: number, h: number, crop: number): Look & { eyeAt: { x: number; y: number } | null } => {
    const r = seeStrip(w, h, crop), tall = Math.max(SEE_SIDE, Math.round((SEE_SIDE * r.sh) / r.sw));
    if (b.height !== tall) { b.height = tall; gb.imageSmoothingQuality = 'high'; }
    gb.drawImage(src, r.sx, r.sy, r.sw, r.sh, 0, 0, SEE_SIDE, tall);
    const f = seeAll(grayOf(gb.getImageData(0, 0, SEE_SIDE, tall).data), SEE_SIDE, tall);
    // the detail is read around the eye, or in the middle where there is none
    const p = f.eye && f.pupil ? f.pupil : { x: SEE_SIDE / 2, y: tall / 2 }, q = eyeCrop(r, SEE_SIDE, p, w, h), k = r.sw / SEE_SIDE;
    ga.drawImage(src, q.sx, q.sy, q.sw, q.sh, 0, 0, SEE_SIDE, SEE_SIDE);
    const x = r.sx + (p.x + 0.5) * k, y = r.sy + (p.y + 0.5) * k, z = SEE_SIDE / q.sw;
    const crisp = fibres(grayOf(ga.getImageData(0, 0, SEE_SIDE, SEE_SIDE).data), SEE_SIDE, (x - q.sx) * z, (y - q.sy) * z);
    return { eye: f.eye, why: f.why, crisp, at: f.eye ? { x: p.x / SEE_SIDE, y: p.y / SEE_SIDE } : null, eyeAt: f.eye ? { x: x / w, y: y / h } : null };
  };
  return {
    at,
    score: (src: CanvasImageSource, w: number, h: number, crop: number): number => { const s = at(src, w, h, crop); return scoreOf(s.eye, s.crisp); },
    free: () => { for (const c of [a, b]) { c.width = 0; c.height = 0; } },
  };
}

/** What the browser says of the visible area: visualViewport (its height and its top in the layout viewport), innerHeight where it has none. */
function visible(): { top: number; h: number; vvH: number; vvTop: number; inner: number; screen: number } {
  const vv = window.visualViewport;
  const inner = window.innerHeight;
  return { top: vv ? vv.offsetTop : 0, h: vv ? vv.height : inner, vvH: vv ? vv.height : 0, vvTop: vv ? vv.offsetTop : 0, inner, screen: window.screen?.height ?? 0 };
}

const LiveCamera: React.FC<LiveCameraProps> = ({ stream: asked, hint, darkLine, burstLine, countLine, cancel, holdStill, done, light, shutter, close, debug, auto = false,
  autoLine = '', whyLines, orTap = '', audio: given = null, onFrames, onFail, onReady, onClose }) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const doneRef = useRef(false);
  const [zoom, setZoom] = useState<{ mode: ZoomMode; value: number }>({ mode: 'css', value: 2 });
  const [torch, setTorch] = useState<{ has: boolean; on: boolean }>({ has: false, on: false });
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [taken, setTaken] = useState(0);          // the picture of the burst being taken (1 to BURST); 0 before the tap
  const [finished, setFinished] = useState(false);
  const [dark, setDark] = useState(false);          // the middle of the picture is too dark (the second line warns; the shutter stays usable)
  const [settling, setSettling] = useState(false);  // the torch was just switched: the exposure settles
  const [takes, setTakes] = useState<Facts['takes']>(null);
  const [count, setCount] = useState(0);            // the countdown before the burst: COUNT_FROM down to 1; 0 when none runs
  const countRef = useRef<{ timers: number[]; audio: AudioContext | null } | null>(null);
  const numRef = useRef<HTMLParagraphElement>(null);
  const darkRef = useRef(false);                    // the darkness at the start of the burst (the countdown's closure would hold the tap's)
  const [why, setWhy] = useState<Why | null>(null); // automatic: the reason the moment is not found yet (after about 3 s)
  const [offer, setOffer] = useState(false);        // automatic: no moment for about 12 s, the shutter is offered
  const [locked, setLocked] = useState(false);      // automatic: the moment is found, the burst follows
  const lockRef = useRef(false);
  const eyeRef = useRef<{ x: number; y: number } | null>(null);   // where the eye was last (parts of the picture): the focus is asked there
  const crispRef = useRef(false);                   // the moment's eye was clearly sharp already: no new focus, which would only blur it for a while
  const givenRef = useRef<AudioContext | null>(given);   // the page's sound, until a burst takes it (closed on unmount otherwise)
  const capsRef = useRef<Caps | null>(null);
  const want = auto ? AUTO_TAKES : BURST;           // the usable pictures one burst takes (automatic: 6, of which the 4 sharpest go)
  const still = typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  const [view, setView] = useState(visible);
  const [shot, setShot] = useState<Pick<Facts, 'method' | 'video' | 'asked' | 'got'>>({ method: null, video: { w: 0, h: 0 }, asked: null, got: null });
  const app = typeof navigator !== 'undefined' && inApp(navigator.userAgent || '');
  const ins = viewInsets(app);

  /** Ends a running countdown: its timers, and its sound too unless the burst goes on with it. */
  const endCount = (keepSound = false) => {
    const c = countRef.current;
    if (!c) return;
    countRef.current = null;
    c.timers.forEach((id) => window.clearTimeout(id));
    if (!keepSound) closeAudio(c.audio, 0);
    setCount(0);
  };
  const stop = () => { endCount(); streamRef.current?.getTracks().forEach((t) => { try { t.stop(); } catch { /* gone */ } }); streamRef.current = null; };
  const fail = (e: unknown) => { if (doneRef.current) return; doneRef.current = true; stop(); onFail(failClass(e)); };
  const track = () => streamRef.current?.getVideoTracks()[0] ?? null;

  // the page behind is locked while the view is open (no scroll, no pan), and given back as it was on close
  useEffect(() => {
    const html = document.documentElement, body = document.body;
    const was = { html: html.style.overflow, body: body.style.overflow, bodyTouch: body.style.touchAction, x: window.scrollX, y: window.scrollY };
    window.scrollTo(0, 0);
    html.style.overflow = 'hidden'; body.style.overflow = 'hidden'; body.style.touchAction = 'none';
    const vv = window.visualViewport;
    const fit = () => setView(visible());
    vv?.addEventListener('resize', fit); vv?.addEventListener('scroll', fit); window.addEventListener('resize', fit);
    fit();
    return () => {
      vv?.removeEventListener('resize', fit); vv?.removeEventListener('scroll', fit); window.removeEventListener('resize', fit);
      html.style.overflow = was.html; body.style.overflow = was.body; body.style.touchAction = was.bodyTouch;
      window.scrollTo(was.x, was.y);
    };
  }, []);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const stream = await Promise.race([asked, timeout(GRANT_WAIT_MS)]);
        if (!alive) { stream.getTracks().forEach((t) => t.stop()); return; }
        streamRef.current = stream;
        const t = stream.getVideoTracks()[0];
        if (!t) throw Object.assign(new Error('no track'), { name: 'NotFoundError' });
        const caps = ((t.getCapabilities?.() ?? {}) as Caps);
        capsRef.current = caps;
        // the still that will be taken (its pixels decide whether our crop may be 3x: 1.3 MP or more must remain), then the zoom: the track's own up to 3x,
        // otherwise our crop of 2x or 3x; the preview is scaled the same, so the circle shows what will be kept
        // (with the light on the pictures are frames of the video, which are smaller than a still: our crop stays 2x)
        let stillPx = 0;
        const light = caps.torch === true && !lightOff;
        if (window.ImageCapture && !light) {
          try { const sz = chooseStill(await new window.ImageCapture(t).getPhotoCapabilities?.()); stillPx = sz ? sz.w * sz.h : 0; } catch { stillPx = 0; }
        }
        const z = chooseZoom(caps, stillPx);
        if (z.mode === 'track') {
          try { await t.applyConstraints({ advanced: [{ zoom: z.value } as MediaTrackConstraintSet] }); } catch { Object.assign(z, chooseZoom(null, stillPx)); }
        }
        // continuous focus, exposure and white balance, metered at the middle (the circle), each only where the track offers it, each on its own
        const modes = caps as Caps & { exposureMode?: string[]; whiteBalanceMode?: string[] };
        const sup = (navigator.mediaDevices?.getSupportedConstraints?.() ?? {}) as Record<string, boolean>;
        for (const c of [
          Array.isArray(caps.focusMode) && caps.focusMode.includes('continuous') ? { focusMode: 'continuous' } : null,
          Array.isArray(modes.exposureMode) && modes.exposureMode.includes('continuous') ? { exposureMode: 'continuous' } : null,
          Array.isArray(modes.whiteBalanceMode) && modes.whiteBalanceMode.includes('continuous') ? { whiteBalanceMode: 'continuous' } : null,
          sup.pointsOfInterest ? { pointsOfInterest: [{ x: 0.5, y: 0.5 }] } : null,
        ]) {
          if (!c) continue;
          try { await t.applyConstraints({ advanced: [c as unknown as MediaTrackConstraintSet] }); } catch { /* not this one */ }
        }
        setZoom({ ...z });
        setTorch({ has: caps.torch === true, on: false });
        const v = videoRef.current;
        if (!v) throw new Error('no video');
        v.srcObject = stream;
        await Promise.race([
          (async () => { await v.play().catch(() => undefined); for (;;) { if (v.videoWidth > 0 && v.readyState >= 2) return; await sleep(80); } })(),
          timeout(FRAME_WAIT_MS),
        ]);
        if (!alive) return;
        setShot((s) => ({ ...s, video: { w: v.videoWidth, h: v.videoHeight } }));
        if (light) setSettling(true);       // the picture shows at once; the shutter and the detector wait for the light and its exposure
        setReady(true);
        onReady?.();
        if (light) {
          const on = await askLight(t, true, z);
          if (!alive) return;
          setTorch({ has: true, on });
          window.setTimeout(() => { if (alive) setSettling(false); }, SETTLE_MS);
        }
      } catch (e) {
        if (alive) fail(e);
      }
    })();
    const hidden = () => { if (document.visibilityState === 'hidden' && !doneRef.current) { doneRef.current = true; stop(); onClose(); } };
    document.addEventListener('visibilitychange', hidden);
    return () => { alive = false; document.removeEventListener('visibilitychange', hidden); stop(); closeAudio(givenRef.current, 0); givenRef.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /** Tap to focus where the browser offers points of interest (the point in the video's own 0-1 frame). */
  const focusAt = (e: React.PointerEvent<HTMLVideoElement>) => {
    const t = track();
    const sup = (navigator.mediaDevices?.getSupportedConstraints?.() ?? {}) as Record<string, boolean>;
    if (!t || !sup.pointsOfInterest) return;
    const r = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
    t.applyConstraints({ advanced: [{ pointsOfInterest: [{ x, y }], focusMode: 'single-shot' } as unknown as MediaTrackConstraintSet] }).catch(() => undefined);
  };

  /** Automatic: a focus on the eye, where the detector found it (the middle when it says nothing), where the browser offers points of interest; once: with a
   *  single-shot focus, before the burst. */
  const focusEye = (once: boolean) => {
    const t = track();
    const sup = (navigator.mediaDevices?.getSupportedConstraints?.() ?? {}) as Record<string, boolean>;
    const c: Record<string, unknown> = {};
    if (sup.pointsOfInterest) c.pointsOfInterest = [eyeRef.current ?? { x: 0.5, y: 0.5 }];
    if (once && Array.isArray(capsRef.current?.focusMode) && capsRef.current.focusMode.includes('single-shot')) c.focusMode = 'single-shot';
    if (t && Object.keys(c).length) t.applyConstraints({ advanced: [c as unknown as MediaTrackConstraintSet] }).catch(() => undefined);
  };

  // after the torch is switched the shutter waits SETTLE_MS, so the camera's exposure settles before a picture (the owner's burnt and dark stills)
  const toggleTorch = () => {
    const t = track();
    if (!t || !torch.has) return;
    const on = !torch.on;
    lightOff = !on;                       // the visitor's own choice is kept: a retake opens the view the same way
    setSettling(true);
    askLight(t, on, zoom).then((done) => { if (done) setTorch({ has: true, on }); })
      .finally(() => { window.setTimeout(() => setSettling(false), SETTLE_MS); });
  };

  // the darkness warning: twice a second the middle of the video (the picture as it is, with the torch in its current state) is averaged in a 32 x 32
  // canvas; it stops during the burst and when the view closes
  useEffect(() => {
    if (auto) return;                                // automatic: the detector's own look says the darkness
    if (!ready || busy || finished) return;
    const c = document.createElement('canvas');
    c.width = DARK_SIDE; c.height = DARK_SIDE;
    const g = c.getContext('2d', { willReadFrequently: true });
    if (!g) return;
    const id = window.setInterval(() => {
      const v = videoRef.current;
      if (!v || !v.videoWidth) return;
      try {
        const r = centreCrop(v.videoWidth, v.videoHeight, (zoom.mode === 'css' ? zoom.value : 1) * 2);
        g.drawImage(v, r.sx, r.sy, r.sw, r.sh, 0, 0, DARK_SIDE, DARK_SIDE);
        darkRef.current = tooDark(meanLuma(g.getImageData(0, 0, DARK_SIDE, DARK_SIDE).data));
        setDark(darkRef.current);
      } catch { /* a frame that cannot be read: no warning */ }
    }, DARK_EVERY_MS);
    return () => { window.clearInterval(id); c.width = 0; c.height = 0; };
  }, [auto, ready, busy, finished, zoom]);

  // automatic: about 7 times a second the whole width of the video is looked at (see.ts seeAll) and the wait goes on (watchStep); an eye that is there but not
  // sharp yet gets the focus. Not during a countdown (the shutter was pressed), after the moment, during the burst; a cancelled countdown starts the wait again
  const counting = count > 0;
  useEffect(() => {
    if (!auto || !ready || busy || finished || counting || locked || settling) return;     // a switched light: its exposure settles first
    const look = looker();
    if (!look) return;
    let w = watchStart(Date.now()), aimed = -Infinity;
    setWhy(null); setOffer(false);
    const id = window.setInterval(() => {
      const v = videoRef.current;
      if (!v || !v.videoWidth || doneRef.current) return;
      try {
        const seen = look.at(v, v.videoWidth, v.videoHeight, zoom.mode === 'css' ? zoom.value : 1);
        const now = Date.now();
        darkRef.current = seen.why === 'dark';
        setDark(darkRef.current);
        w = watchStep(w, seen, now);
        setWhy(w.why); setOffer(w.orTap);
        if (seen.eyeAt) eyeRef.current = seen.eyeAt;
        if (w.lock) { window.clearInterval(id); crispRef.current = seen.crisp >= CRISP; lockRef.current = true; setLocked(true); }
        else if (seen.eye && seen.crisp < CRISP && now - aimed >= REFOCUS_MS) { aimed = now; focusEye(false); }
      } catch { /* a frame that cannot be read: the next look */ }
    }, SEE_EVERY_MS);
    return () => { window.clearInterval(id); look.free(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auto, ready, busy, finished, counting, locked, settling, zoom]);

  // the moment: one short buzz and one tone (the page's sound, opened in the tap that opened the view), a focus on the eye unless it is sharp, FOCUS_WAIT_MS, the burst
  useEffect(() => {
    if (!locked) return;
    const audio = givenRef.current ?? openAudio();
    givenRef.current = null;
    buzz(LOCK_BUZZ);
    tone(audio, LOCK_TONE.hz, LOCK_TONE.ms);
    if (!crispRef.current) focusEye(true);
    const id = window.setTimeout(() => { void shoot(audio); }, crispRef.current ? LOCK_TONE.ms + 40 : FOCUS_WAIT_MS);
    return () => { window.clearTimeout(id); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [locked]);

  // the shutter: the first tap starts the countdown (the sound is opened inside it: later it would not be allowed to play), a tap during it cancels; the
  // burst starts COUNT_FROM steps later. The torch button waits while it runs, so the torch the burst reads is the one of the tap
  const tapShutter = () => {
    if (countRef.current) { endCount(); return; }
    if (!track() || !videoRef.current || busy || doneRef.current || lockRef.current) return;
    const audio = openAudio();
    const c = { timers: [] as number[], audio };
    countRef.current = c;
    const step = (n: number) => {
      setCount(n);
      buzz(COUNT_BUZZ);      // silent since 2026-12-11 (the owner: no beeps for the countdown; the ticks of the pictures and the end signal stay)
    };
    step(COUNT_FROM);
    for (let i = 1; i < COUNT_FROM; i++) c.timers.push(window.setTimeout(() => step(COUNT_FROM - i), i * COUNT_STEP_MS));
    c.timers.push(window.setTimeout(() => { endCount(true); void shoot(audio); }, COUNT_FROM * COUNT_STEP_MS));
  };

  // the number pops in at each step (Web Animations: no stylesheet rule); under reduced motion it just changes
  useEffect(() => {
    if (!count || still) return;
    numRef.current?.animate?.([{ transform: 'scale(1.6)', opacity: 0.2 }, { transform: 'scale(1)', opacity: 1 }], { duration: 260, easing: 'ease-out' });
  }, [count, still]);

  const shoot = async (audio: AudioContext | null) => {
    const t = track(), v = videoRef.current;
    if (!t || !v || doneRef.current) { closeAudio(audio, 0); return; }
    setBusy(true);
    const darkAtTap = darkRef.current;   // at the start of the burst, after the countdown
    try {
      let method: LiveMethod = burstMethod(!!window.ImageCapture, torch.on);
      const ic = method === 'still' && window.ImageCapture ? new window.ImageCapture(t) : null;
      // the largest still the camera offers, up to about 12 MP, and no flash where the camera lets us say so (the torch stays as the person set it); a plain
      // takePhoto when it says nothing or the asked one is refused, the video's frames when stills fail
      let settings: PhotoSettings | null = null;
      let size: { w: number; h: number } | null = null;
      if (ic?.getPhotoCapabilities) {
        try { const pc = await ic.getPhotoCapabilities(); size = chooseStill(pc); settings = photoSettings(size, (pc as { fillLightMode?: unknown }).fillLightMode); } catch { settings = null; }
      }
      const crop = zoom.mode === 'css' ? zoom.value : 1;          // real zoom on the track: no crop on top of it
      const meter = document.createElement('canvas');
      meter.width = DARK_SIDE; meter.height = DARK_SIDE;
      const mg = meter.getContext('2d', { willReadFrequently: true });
      const lumaOf = (src: CanvasImageSource, w: number, h: number, f = crop): number => {
        if (!mg) return 128;
        const r = centreCrop(w, h, f * 2);
        mg.drawImage(src, r.sx, r.sy, r.sw, r.sh, 0, 0, DARK_SIDE, DARK_SIDE);
        return meanLuma(mg.getImageData(0, 0, DARK_SIDE, DARK_SIDE).data);
      };
      // each picture is scored around its eye, wherever it is (see.ts scoreOf): the sharpest of the quick frames is a picture of the burst, and
      // automatic sends the sharpest AUTO_KEEP of them
      const eyes = looker();
      const rate = (src: CanvasImageSource, w: number, h: number, f = crop): number => (eyes ? eyes.score(src, w, h, f) : 0);
      let got: { w: number; h: number } | null = null;
      let last = 0;
      // the number of usable pictures is fixed before the burst starts (the line under the hint and the count say it): a burnt or black one is thrown away and
      // another taken (at most MAX_TAKES), so the burst may be longer, never shorter, and the count never goes back
      const res = await takeBurst<{ blob: Blob; w: number; h: number; luma: number; score: number }>(async (i) => {
        if (i > 0) await sleep(Math.max(0, BURST_GAP_MS - (Date.now() - last)));
        last = Date.now();
        let pic: { blob: Blob; w: number; h: number; luma: number; score: number } | null = null;
        if (method === 'still' && ic) {
          try {
            let still: Blob;
            if (settings) { try { still = await ic.takePhoto(settings); } catch { settings = null; size = null; still = await ic.takePhoto(); } }
            else still = await ic.takePhoto();
            const bmp = await createImageBitmap(still);                  // one still at a time: measured, cropped, released
            const luma = lumaOf(bmp, bmp.width, bmp.height), score = rate(bmp, bmp.width, bmp.height);
            const c = crop > 1 ? await cropped(bmp, bmp.width, bmp.height, crop) : { blob: still, w: bmp.width, h: bmp.height };
            bmp.close();
            if (c) pic = { ...c, luma, score };
          } catch {
            method = 'frame';       // a browser whose stills fail: the video's frames for the rest of the burst (and the codes say so)
          }
        }
        if (!pic) pic = await sharpestFrame(v, crop, (c) => lumaOf(c, c.width, c.height, 1), (c) => rate(c, c.width, c.height, 1));
        if (pic) { got = { w: pic.w, h: pic.h }; tone(audio, TICK_TONE.hz, TICK_TONE.ms); }      // a picture is in: one tick
        setShot((s) => ({ ...s, method, asked: method === 'still' ? size : null, got }));
        return pic;
      }, (k) => setTaken(k), want, auto ? AUTO_MAX_TAKES : MAX_TAKES);
      meter.width = 0; meter.height = 0;
      eyes?.free();
      setTakes({ n: res.takes, burnt: res.burnt, black: res.black });
      const own = lockRef.current;         // taken by itself, not by the shutter
      const good = own ? withEye(res.kept) : res.kept;
      if (own && !good.length) {           // the phone was turned away after the moment: nothing is sent, the watch goes on with the same sound
        givenRef.current = audio;
        lockRef.current = false;
        setTaken(0); setTakes(null); setBusy(false); setLocked(false);
        return;
      }
      const kept = auto ? pickSharpest(good, AUTO_KEEP) : good;
      const files = kept.map((p, i) => new File([p.blob], `live-${i + 1}.jpg`, { type: 'image/jpeg' }));
      if (!files.length || !got) throw new Error('no frame');
      const size0 = { w: kept[0].w, h: kept[0].h };
      doneRef.current = true;
      stop();
      // the last one is in: "Done" with a check (the page keeps the view a moment while the pictures are already on their way), two rising tones and a buzz
      // where allowed: the phone may come down now
      setFinished(true);
      DONE_TONES.forEach((t) => tone(audio, t.hz, t.ms, t.at + 120));
      buzz([...DONE_BUZZ]);
      closeAudio(audio, 1500);
      onFrames(files, liveCap(method, size0.w, size0.h, zoom.mode, torch.has, darkAtTap, zoom.value, torch.on, own ? 'auto' : 'tap'));
    } catch (e) {
      closeAudio(audio, 0);
      fail(e);
    }
  };

  // too dark: switch the light on, or come closer when it is on already, or find light where the phone gives us none
  const help = darkHelp(torch);
  const darkText = help === 'light' ? darkLine : whyLines?.[help === 'closer' ? 'far' : 'dark'] ?? darkLine;
  const shut = () => { if (doneRef.current) return; doneRef.current = true; stop(); onClose(); };

  // the view is the visible area itself (visualViewport), not the layout viewport; the controls keep inside the part that is surely seen
  const top = `calc(${ins.top}px + env(safe-area-inset-top, 0px))`;
  const bottom = `calc(${ins.bottom}px + env(safe-area-inset-bottom, 0px))`;
  const cy = circleCentre(view.h, ins.top, ins.bottom);
  return (
    <div data-testid="live-camera" role="dialog" aria-modal="true" className="fixed left-0 right-0 z-50 bg-black text-white overflow-hidden"
      style={{ top: view.top, height: view.h, touchAction: 'none', overscrollBehavior: 'contain' }}>
      <video ref={videoRef} playsInline muted autoPlay onPointerDown={focusAt} className="absolute inset-0 w-full h-full object-cover"
        style={zoom.mode === 'css' ? { transform: `scale(${zoom.value})` } : undefined} />
      {/* where the eye goes: in the middle of the part that is surely visible */}
      <div aria-hidden data-testid="live-circle" className={`pointer-events-none absolute left-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 ${locked ? 'border-gold' : 'border-white/80'} shadow-[0_0_0_9999px_rgba(0,0,0,0.35)]`}
        style={{ top: cy, width: 'min(58vw, 46vh)', height: 'min(58vw, 46vh)' }} />
      {/* before the tap: the hint and how many pictures one tap takes; during the burst: "Hold still" with the count; at the end: "Done" with a check.
          Kept clear of the close button on both sides (px-14) and inside the band the in-app browsers surely show */}
      <div data-testid="live-hint" role="status" className="absolute inset-x-0 px-14 text-center drop-shadow" style={{ top: `calc(${top} + 14px)` }}>
        {finished ? (
          <p data-testid="live-done" className="text-2xl font-bold flex items-center justify-center gap-2"><Check className="w-7 h-7 text-emerald-300" /> {done}</p>
        ) : busy && taken > 0 ? (
          <>
            <p className="text-2xl font-bold">{holdStill}</p>
            <p data-testid="live-count" className="text-lg font-semibold tabular-nums">{taken} / {want}</p>
          </>
        ) : auto && locked ? (
          <p data-testid="live-locked" className="text-2xl font-bold">{holdStill}</p>
        ) : auto ? (
          <>
            <p className="text-base font-semibold">{hint}</p>
            {!count && <p data-testid="live-autoline" className="text-sm font-semibold">{autoLine}</p>}
            {!count && why && whyLines && <p data-testid="live-why" className="text-sm font-semibold text-amber-200">{why === 'dark' ? darkText : whyLines[why]}</p>}
            {!count && offer && <p data-testid="live-ortap" className="text-sm font-semibold">{orTap}</p>}
          </>
        ) : (
          <>
            <p className="text-base font-semibold">{hint}</p>
            {!count && <p data-testid="live-countline" className="text-sm font-semibold">{countLine}</p>}
            {dark
              ? <p data-testid="live-dark" className="text-sm font-semibold text-amber-200">{darkText}</p>
              : <p data-testid="live-burst" className="text-sm text-zinc-200">{burstLine}</p>}
          </>
        )}
      </div>
      {/* the countdown: a big number in the middle of the circle */}
      {count > 0 && (
        <p ref={numRef} data-testid="live-countdown" aria-live="assertive" className="pointer-events-none absolute inset-x-0 -translate-y-1/2 text-center text-8xl font-bold tabular-nums drop-shadow-lg"
          style={{ top: cy }}>{count}</p>
      )}
      <button type="button" data-testid="live-close" onClick={shut} aria-label={close} className="absolute right-3 w-11 h-11 rounded-full bg-black/50 flex items-center justify-center"
        style={{ top: `calc(${top} + 10px)` }}>
        <X className="w-6 h-6" />
      </button>
      <div className="absolute inset-x-0 flex items-center justify-center h-28" style={{ bottom }}>
        {torch.has && (
          <button type="button" onClick={toggleTorch} aria-pressed={torch.on} disabled={count > 0}
            className={`absolute left-4 px-3 py-2 rounded-full text-sm font-semibold flex items-center gap-1 ${torch.on ? 'bg-gold text-black' : 'bg-black/50'} ${dark && !torch.on ? 'ring-2 ring-gold' : ''}`}>
            <Flashlight className="w-4 h-4" /> {light}
          </button>
        )}
        <span className="relative w-20 h-20">
          <button type="button" data-testid="live-shutter" onClick={tapShutter} disabled={!ready || busy || settling} aria-label={count ? cancel : shutter}
            className={`w-20 h-20 rounded-full border-4 border-white bg-white/20 flex items-center justify-center active:scale-95 ${busy ? 'disabled:opacity-70' : 'disabled:opacity-40'} ${offer && !count && !locked && !busy ? 'ring-4 ring-gold' : ''}`}>
            {count ? <X className="w-8 h-8" /> : <Camera className="w-8 h-8" />}
          </button>
          {/* the ring around the shutter fills one step per picture (under reduced motion the count above says it alone) */}
          {busy && !still && (
            <svg data-testid="live-ring" aria-hidden viewBox="0 0 100 100" className="pointer-events-none absolute -inset-2 w-24 h-24 -rotate-90">
              <circle cx="50" cy="50" r="46" fill="none" stroke="rgb(212 175 55)" strokeWidth="6" strokeLinecap="round" pathLength={100}
                strokeDasharray="100" strokeDashoffset={100 - (100 * (finished ? want : taken)) / want} style={{ transition: 'stroke-dashoffset 450ms ease-out' }} />
            </svg>
          )}
        </span>
        {debug && (
          <p data-testid="live-facts" className="absolute -bottom-1 inset-x-0 text-center text-[10px] text-zinc-300 drop-shadow">
            {debugLine({ geo: view, ...shot, takes, zoom: zoom.mode, zoomValue: zoom.value, torch: torch.has })}
          </p>
        )}
      </div>
    </div>
  );
};

export default LiveCamera;
