import React, { useEffect, useRef, useState } from 'react';
import { MoveHorizontal } from 'lucide-react';
import { T } from './copy';
import { NO_SAVE, NO_SAVE_BOX, NO_SAVE_IMG_STYLE } from './noSave';
import { stillMotion } from '../motion/flow';
import { SWEEP, SWEEP_PARTIAL_MS, hasSwept, markSwept, sweepAt, sweepNeed, sweepPart, sweepSeen } from '../motion/flowLogic';

interface Props {
  before: string;
  after: string;
  beforeLabel?: string;
  afterLabel?: string;
  /** the eye this slider shows: the one auto sweep that teaches the drag runs once per eye (motion spec 7.5). Without it there is no sweep. */
  sweepKey?: string;
}

// the sweep needs motion, an observer that can say when the slider is in view, and an eye it has not swept yet
const armed = (key?: string): boolean => !!key && typeof window !== 'undefined' && 'IntersectionObserver' in window && !stillMotion() && !hasSwept(key);

/** Before/after slider: both images fill the same square, the "after" layer is clipped at the handle. Works with touch and mouse.
 *  after is the watermarked display copy /api/enhance returns; neither image can be dragged out or long-pressed (./noSave).
 *  Once per eye, 400 ms after it first comes into view, the handle sweeps from 92 to 50 percent (1 s, expo out) to show that it moves; any touch or click
 *  stops it where the customer put the handle, and it never plays again for that eye. While it waits the handle rests at 92 (the photo). In view means 60 percent
 *  of the slider, or, where the slider is taller than the window (a phone held sideways, a page zoomed to 200 percent), 60 percent of what the window can show
 *  of it (sweepNeed): the observer is given that threshold and asked again when the window changes size. The picture is never left half hidden: an observer
 *  that never reports (an in-app browser) puts the handle at 50 after 3.5 s, and a slider that has half of what it needs in the window for 3.5 s counts as seen.
 *  Reduced motion: no sweep, the handle is at 50. */
export const CompareSlider: React.FC<Props> = ({ before, after, beforeLabel = T.result.sliderBefore, afterLabel = T.result.sliderAfter, sweepKey }) => {
  const [waits] = useState(() => armed(sweepKey));
  const [pos, setPos] = useState(waits ? SWEEP.from : 50);
  const [dragging, setDragging] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const stopSweep = useRef<() => void>(() => {});
  const preRef = useRef(0);          // where the cut stood before the touch: a vertical swipe the browser takes for scrolling puts it back

  useEffect(() => {
    const el = box.current;
    if (!waits || !sweepKey || !el) return;
    let done = false;
    let raf = 0, delay = 0, t0 = 0, partial = 0, failsafe = 0;
    let io: IntersectionObserver | null = null;
    const stop = () => {
      done = true;
      clearTimeout(delay); clearTimeout(failsafe); clearTimeout(partial); cancelAnimationFrame(raf);
      io?.disconnect();
      window.removeEventListener('resize', watch);
    };
    const play = (now: number) => {
      t0 ||= now;
      const ms = now - t0;
      setPos(sweepAt(ms));
      if (ms < SWEEP.durationMs && !done) raf = requestAnimationFrame(play); else stop();
    };
    // the slider counts as seen: after a short wait it sweeps, once
    const seen = () => {
      if (done || delay) return;
      clearTimeout(partial);
      io?.disconnect();
      delay = window.setTimeout(() => { if (done) return; markSwept(sweepKey); raf = requestAnimationFrame(play); }, SWEEP.delayMs);
    };
    // the observer for the window as it is now: its threshold is what this slider needs here (a window changing size, a phone turned, a zoom, asks again)
    const watch = () => {
      io?.disconnect();
      if (done || delay) return;
      const need = sweepNeed(el.getBoundingClientRect().height, window.innerHeight);
      io = new IntersectionObserver((es) => {
        clearTimeout(failsafe);   // the observer is alive
        const e = es[es.length - 1];
        if (done || delay || !e) return;
        if (sweepSeen(e.intersectionRatio, need)) { seen(); return; }
        // half of what is needed or more is in the window: after a while that counts too (never half hidden); less than that, or out of the window, waits for the customer
        clearTimeout(partial);
        if (sweepPart(e.intersectionRatio, need)) partial = window.setTimeout(seen, SWEEP_PARTIAL_MS);
      }, { threshold: [0, need / 2, need] });
      io.observe(el);
    };
    failsafe = window.setTimeout(() => { stop(); setPos(SWEEP.to); }, 3500);
    watch();
    window.addEventListener('resize', watch);
    stopSweep.current = () => { markSwept(sweepKey); stop(); };
    return stop;
  }, [waits, sweepKey]);

  // by keyboard too (WCAG 2.1.1): the frame is the slider, with a name and a spoken value; the arrows move the cut by 5 percent, the page keys by 10, Home and End to the
  // two ends; a key press ends the sweep like a touch does (release review, perf-a11y M5)
  const onKey = (e: React.KeyboardEvent) => {
    const step = e.key === 'ArrowLeft' || e.key === 'ArrowDown' ? -5 : e.key === 'ArrowRight' || e.key === 'ArrowUp' ? 5 : e.key === 'PageDown' ? -10 : e.key === 'PageUp' ? 10 : 0;
    const to = e.key === 'Home' ? 0 : e.key === 'End' ? 100 : step ? pos + step : null;
    if (to === null) return;
    e.preventDefault();
    stopSweep.current();
    setPos(Math.max(0, Math.min(100, to)));
  };

  const update = (clientX: number) => {
    const el = box.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setPos(Math.max(0, Math.min(100, pct)));
  };

  return (
    <div
      ref={box}
      role="slider"
      tabIndex={0}
      aria-label={T.result.sliderLabel}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(pos)}
      aria-valuetext={T.result.sliderValue.replace('{n}', String(Math.round(pos)))}
      onKeyDown={onKey}
      className="relative aspect-square w-full overflow-hidden rounded-2xl bg-black border border-white/10 select-none touch-pan-y cursor-ew-resize focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold"
      {...NO_SAVE_BOX}
      // touch-pan-y (2026-12-11, the owner: "when I scroll with my finger on the eye the page does not move"): a vertical swipe scrolls the page; the browser
      // then cancels the pointer, and the cut goes back to where it was before the touch, so a scroll never leaves it moved
      onPointerDown={(e) => { stopSweep.current(); preRef.current = pos; setDragging(true); (e.target as Element).setPointerCapture?.(e.pointerId); update(e.clientX); }}
      onPointerMove={(e) => { if (dragging) update(e.clientX); }}
      onPointerUp={() => setDragging(false)}
      onPointerCancel={() => { setDragging(false); setPos(preRef.current); }}
    >
      <img {...NO_SAVE} src={before} alt={beforeLabel} className="absolute inset-0 w-full h-full object-cover pointer-events-none" />
      <img
        {...NO_SAVE}
        src={after}
        alt={afterLabel}
        className="absolute inset-0 w-full h-full object-cover pointer-events-none"
        style={{ ...NO_SAVE_IMG_STYLE, clipPath: `inset(0 0 0 ${pos}%)` }}
      />
      <span className="absolute top-3 left-3 text-[10px] font-bold tracking-widest uppercase bg-black/70 px-2.5 py-1 rounded-full text-zinc-200">{beforeLabel}</span>
      <span className="absolute top-3 right-3 text-[10px] font-bold tracking-widest uppercase bg-black/70 px-2.5 py-1 rounded-full text-gold">{afterLabel}</span>
      {/* the cut: one pixel of gold with the soft glow the tokens allow (never above .28) */}
      <div className="absolute top-0 bottom-0 w-px bg-gold shadow-[0_0_16px_0_rgb(var(--gold-rgb)/0.28)]" style={{ left: `${pos}%` }}>
        <div className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-10 h-10 rounded-full gold-knob flex items-center justify-center border-2 border-white shadow-lg">
          <MoveHorizontal className="w-5 h-5" />
        </div>
      </div>
    </div>
  );
};
