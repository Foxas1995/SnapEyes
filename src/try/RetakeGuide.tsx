import React from 'react';
import { RefreshCcw } from 'lucide-react';
import { T, type BlockCopy } from './copy';
import { FeedbackBox } from './Feedback';

/** A step for the phone's own camera: 2x ("2-fach" in German) or 10 cm. */
export const ZOOM_WORDS = /2x|2-fach|10 cm/;

/** Shown for a shot the engine blocked (too blurry, pupil too wide, ...): a title that says why and the capture
 *  guide's steps for that reason, once. The server's own message is not repeated here: it lists the same steps.
 *  There is deliberately no way forward from here: the server issued no work ticket. Under the card, outside its
 *  alert, the anonymous feedback box asks whether this helped (src/try/Feedback.tsx; code is the block reason).
 *  The children are the screen's own buttons (retake, the soft offer): they stand between the card and the feedback box, so a phone
 *  shows them without scrolling (the owner, 2026-11-27: the box had pushed them under the first screen).
 *  live: the live camera takes the next photo, and it zooms by itself: a step that says 2x or 10 cm gives way to the camera's own line (2026-12-02, the tips must agree). */
export const RetakeGuide: React.FC<{ block: BlockCopy; code?: string; live?: boolean; children?: React.ReactNode }> = ({ block, code, live = false, children }) => (
  <>
    <div role="alert" data-testid="retake-guide" className="fx-note bg-rose-950/30 border border-rose-500/40 rounded-2xl p-4">
      <p className="text-sm font-bold text-rose-200 flex items-center gap-2">
        <RefreshCcw className="w-4 h-4 shrink-0 text-rose-300" /> {block.title}
      </p>
      <p className="text-[10px] uppercase tracking-widest text-zinc-400 mt-3">{T.quality.guideTitle}</p>
      <ol className="mt-1.5 space-y-1.5 text-xs text-zinc-200">
        {block.steps.map((s) => (live && ZOOM_WORDS.test(s) ? T.capture.liveStep : s)).map((s, i) => (
          <li key={s} className="fx-up flex gap-2" style={{ '--i': i } as React.CSSProperties}>
            <span className="w-4 h-4 shrink-0 rounded-full bg-gold/15 text-gold text-[10px] font-bold flex items-center justify-center">{i + 1}</span>
            <span>{s}</span>
          </li>
        ))}
      </ol>
    </div>
    {children}
    {/* outside the alert: the box changes as it is used, and an alert would read every change aloud */}
    <FeedbackBox where="retake" ctx={code} />
  </>
);
