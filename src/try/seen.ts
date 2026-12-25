// "The visitor saw the price" (the counter's step seen, 2026-12-25). An advertisement is judged by how many people saw their own artwork WITH its price, and until now the page
// only knew that a restoration had come back: the e-mail step, an eye added and an artwork nobody scrolled to all counted the same. The price stands in two places, the buy card and
// the slim bar at the bottom of the window (BuyCard.tsx, both carry data-price): the step is reached when either of them is on screen in a visible tab at two looks half a second apart.
import { useEffect } from 'react';

const EVERY = 500;

/** Is this box, or most of it, inside the window? */
export const inView = (r: { top: number; bottom: number; height: number }, h: number): boolean => r.height > 0 && r.top >= -r.height / 2 && r.bottom <= h + r.height / 2;

const priceOnScreen = (): boolean =>
  document.visibilityState === 'visible' && [...document.querySelectorAll('[data-price]')].some((el) => inView(el.getBoundingClientRect(), window.innerHeight));

/** While on: look twice a second, and report once when the price was there at two looks in a row. */
export function usePriceSeen(on: boolean, report: () => void): void {
  useEffect(() => {
    if (!on) return;
    let before = false;
    const timer = window.setInterval(() => {
      const now = priceOnScreen();
      if (now && before) { window.clearInterval(timer); report(); }
      before = now;
    }, EVERY);
    return () => window.clearInterval(timer);
    // the report is a one-off (src/shared/counter.ts once): a new function on every render must not start the wait again
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on]);
}
