// The live camera's sound (moved here from LiveCamera.tsx on 2026-12-11 so /try can open it too). Automatic capture (logic.ts AUTO_DEFAULT) plays its
// tone and the burst's ticks with no tap of the shutter, and an iPhone lets a page sound only from a context opened inside a tap: so /try opens one inside
// the tap on its gold button (src/try/TryApp.tsx startCamera) and hands it to the view. Tiny on purpose: /try's own bundle carries it.

/** An audio context opened inside a tap (later it would not be allowed to play), or null where there is none. */
export function openAudio(): AudioContext | null {
  try {
    const A = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!A) return null;
    const c = new A();
    void c.resume?.().catch(() => undefined);
    return c;
  } catch { return null; }
}
