import { createContext, useContext, useSyncExternalStore } from 'react';
import { noteCheckoutInfo, noteInfoUnavailable } from '../shared/pricing';
import { NOTHING_FOR_SALE, fallbackCatalogue, ordersOpen, readCatalogue, saleCatalogue, type RunCatalogue } from '../shared/catalogue';

// Whether this deployment takes orders, by the capture tool's own rule (src/try/TryApp.tsx): /api/health says Stripe
// is set up (and, with a live key, the delivery email too), then GET /api/checkout says "open". The landing page is
// static, and the owner opens ordering by setting the Stripe keys, which does not rebuild it: so it asks at run time
// and swaps its "ordering opens soon" lines for the open ones (src/landing/copy.ts, the *Open variants).
// Until both answers say yes, and whenever either cannot be read (offline, the Vite dev server without the API), the
// page keeps the "soon" lines: it never promises more than /try sells. Asked once per page load, never per component.
// WP18 (review): "open" here also needs a style that can be ordered NOW (the catalogue's orderable_max_eyes is at least 1: ordersOpen in
// src/shared/catalogue.ts). A deployment can take orders (Stripe set up) while the owner has ticked no style, which is the state the cutover
// leaves; every checkout is then refused with 409 style_unavailable, so the page keeps "ordering opens soon" and prints no price.

// The two requests are started from the head of index.html (src/landing/shell/scripts.ts prefetchScript: window.__lpApi), before the
// page's script has loaded, and this takes their answers; startOrdering() lets src/main.tsx wait a moment for them before the first
// render, so an offer of another currency (below) is in the first render and not added above the hero afterwards (a layout shift).
// The same GET /api/checkout answer also names a market the visitor's country may suggest ("suggest", from Vercel's
// x-vercel-ip-country): kept here for the landing page's offer of that currency (./MarketHint.tsx), never applied.
// It is asked WITHOUT any id. While a price test runs for the visitor's market the pricing store (src/shared/pricing.ts)
// asks once more with the visitor's anonymous id in a header and keeps the ladders of the visitor's variant, so this page
// prints the price it will charge; while none runs nothing is created or sent.
// The same answer holds the run-time catalogue (its "styles" at their effective stage, and orderable_max_eyes: src/shared/catalogue.ts): the number of
// eyes, the list of styles a price may stand beside and the several-eyes ladder come from it, never from a text, so that a style the owner takes back in
// the admin page leaves the page without a deploy. Until it is read (and whenever it cannot be) the build-time registry's ceilings stand in for it.
// And it says whether the server sells prints, and in which markets (its "prints", api/_lib/prints.py public_info: there only while the owner's switch is on):
// a print is ordered from the order page after the artwork is delivered, so on such a market the lines that say "we do not print or ship" would be false. They
// take their prints wording there (the FAQ items' aPrints, pricing.notIncludesPrints); everywhere else, and until the answer is read, every line is the line of
// before (the owner's switch does not rebuild the page either).

/** What the page knows about ordering and how it learns it: ONE store per page (`ordering`, below, asking the real server). It is made by a function so that the
 *  build's gate (src/landing/shell/gate.tsx) can make its own with the answers of a state of the catalogue and hand it to the very components it renders
 *  (OrderingContext): the gate then runs THIS asking code, not a copy of its rule, and the components read it through the same hooks the live page uses. */
export interface Ordering {
  /** Ask (once) and apply the answers. */
  start: () => Promise<void>;
  subscribe: (onChange: () => void) => () => void;
  /** This deployment takes orders AND some style can be ordered now. */
  open: () => boolean;
  /** What can be bought RIGHT NOW: the catalogue while this deployment takes orders (open), nothing otherwise. The page prints a price, or a count of eyes, only
   *  for what is in here; a style the catalogue lists as live while ordering is closed still reads Soon, so no price stands beside "Ordering opens soon". */
  sale: () => RunCatalogue;
  /** The server has answered, and nothing can be ordered now (false while the answer is on its way or could not be had). */
  closed: () => boolean;
  suggested: () => string | null;
  /** The markets in which the server sells prints now, while this deployment takes orders (none otherwise, and until the answer is read). The same array until an
   *  answer changes it. */
  printMarkets: () => readonly string[];
  /** A render without a browser (the prerender, hydration) reads the closed page, so the first paint is the same everywhere; the gate's store reads its answers
   *  there too (settled), which is how the build's own render sees a state of the catalogue. */
  settled: boolean;
}

/** One question to the server: the request the head of index.html already made for this path, once (a body can be read once), else a fresh one. */
export type Ask = (path: string, signal?: AbortSignal) => Promise<Response>;

// the request the head of index.html already made for this path, once (a body can be read once)
function takeEarly(path: string): Promise<Response> | undefined {
  const api = (window as unknown as { __lpApi?: Record<string, Promise<Response> | undefined> }).__lpApi;
  const p = api?.[path];
  if (api) delete api[path];
  return p;
}

const NO_MARKETS: readonly string[] = [];

/** The markets GET /api/checkout says prints can be bought in ({prints: {on: true, markets: [...]}}), none while they are off or the answer says nothing. */
export function printMarketsOf(answer: Record<string, unknown> | null | undefined): readonly string[] {
  const p = answer?.prints as { on?: unknown; markets?: unknown } | null | undefined;
  if (!p || typeof p !== 'object' || p.on !== true || !Array.isArray(p.markets)) return NO_MARKETS;
  const out = p.markets.filter((m): m is string => typeof m === 'string');
  return out.length ? out : NO_MARKETS;
}

const askServer: Ask = (path, signal) => takeEarly(path) ?? fetch(path, { headers: { Accept: 'application/json' }, cache: 'no-store', credentials: 'same-origin', signal });

export function createOrdering(ask: Ask, settled = false): Ordering {
  let open = false;
  let suggested: string | null = null;
  let catalogue: RunCatalogue = fallbackCatalogue();
  let sale: RunCatalogue = NOTHING_FOR_SALE;
  let printMarkets: readonly string[] = NO_MARKETS;
  let closed = false;
  let started: Promise<void> | null = null;
  const listeners = new Set<() => void>();

  async function getJson(path: string, needOk: boolean): Promise<Record<string, unknown> | null> {
    const ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    const timer = ctrl ? setTimeout(() => ctrl.abort(), 15_000) : null;
    try {
      const r = await ask(path, ctrl?.signal);
      if (needOk && !r.ok) return null;
      const j: unknown = await r.json();
      return j && typeof j === 'object' && !Array.isArray(j) ? (j as Record<string, unknown>) : null;
    } catch {
      return null;
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  async function check(): Promise<{ known: boolean; open: boolean; suggest: string | null; catalogue: RunCatalogue | null; prints: readonly string[] }> {
    const none = { known: false, open: false, suggest: null, catalogue: null, prints: NO_MARKETS };
    const h = await getJson('/api/health', false);
    if (!h || h.stripe !== true || (h.stripe_live === true && h.email !== true)) { noteInfoUnavailable(); return { ...none, known: h !== null }; }
    const plain = await getJson('/api/checkout', true);
    if (!plain) { noteInfoUnavailable(); return none; }
    const c = ((await noteCheckoutInfo(plain)) ?? plain) as Record<string, unknown>;
    // the catalogue is read from the plain answer (the one without a visitor id), whatever a price test adds to the second one
    return { known: true, open: c.ok !== false && c.open === true, suggest: typeof c.suggest === 'string' ? c.suggest : null, catalogue: readCatalogue(plain), prints: printMarketsOf(plain) };
  }

  function start(): Promise<void> {
    started ??= check().then((v) => {
      if (!v.known && !v.open && v.suggest === null && v.catalogue === null) return;
      if (v.catalogue) catalogue = v.catalogue;
      open = ordersOpen(v.open, catalogue);       // the deployment takes orders AND a style can be ordered now (the build's fallback orders nothing)
      sale = saleCatalogue(v.open, catalogue);    // the same rule, in src/shared/catalogue.ts, as the build's gate reads
      suggested = v.suggest;
      printMarkets = open ? v.prints : NO_MARKETS;   // a print is ordered from the order page of a paid order: without orders there is none to speak of
      closed = v.known && !open;                  // the server answered, and nothing can be ordered (no answer at all is not a "closed")
      listeners.forEach((l) => l());
    });
    return started;
  }

  function subscribe(onChange: () => void): () => void {
    listeners.add(onChange);
    void start();
    return () => { listeners.delete(onChange); };
  }

  return { start, subscribe, open: () => open, closed: () => closed, sale: () => sale, suggested: () => suggested, printMarkets: () => printMarkets, settled };
}

const ordering = createOrdering(askServer);

/** The store the components read: the page's own, unless the build's gate gives them another (src/landing/shell/gate.tsx). */
export const OrderingContext = createContext<Ordering>(ordering);

/** Ask now (once per page load) and resolve when the answers are in or could not be had. src/main.tsx waits for it, for a moment
 *  at most, before the first render. */
export function startOrdering(): Promise<void> {
  return ordering.start();
}

/** true once this deployment is known to take orders AND some style can be ordered now; false until then (and on the server-less dev page, and while the
 *  owner has ticked no style). */
export function useOrderingOpen(): boolean {
  const o = useContext(OrderingContext);
  return useSyncExternalStore(o.subscribe, o.open, () => o.settled && o.open());
}

/** true once the server has answered that nothing can be ordered now. The notice bar says "ordering opens soon" on this alone: while the answer is on its way, or when it could
 *  not be had (a search engine that may not read /api), the bar keeps the neutral sentence of the static first screen (src/landing/shell/render.tsx). */
export function useOrderingClosed(): boolean {
  const o = useContext(OrderingContext);
  return useSyncExternalStore(o.subscribe, o.closed, () => o.settled && !o.open());
}

/** What can be bought now, as the run-time catalogue says it (the number of eyes and the styles that can be ordered now): the catalogue while this deployment
 *  takes orders and some style can be ordered, an empty one otherwise (and until the server has answered, and when it cannot be read). The pricing rows, the
 *  tiles and the hero line print a price only for what is in it. The object changes only when an answer arrives. */
export function useSaleCatalogue(): RunCatalogue {
  const o = useContext(OrderingContext);
  return useSyncExternalStore(o.subscribe, o.sale, () => (o.settled ? o.sale() : NOTHING_FOR_SALE));
}

/** Does the server sell prints in this market now (and take orders)? Then the page's lines about printing take their prints wording: a print can be ordered
 *  from us on the order page once the artwork is ready. false until the server has answered, when it cannot be read, and in every market without prints. */
export function usePrintsOffered(market: string): boolean {
  const o = useContext(OrderingContext);
  const markets = useSyncExternalStore(o.subscribe, o.printMarkets, () => (o.settled ? o.printMarkets() : NO_MARKETS));
  return markets.includes(market);
}

/** The market GET /api/checkout suggests for the visitor's country, or null (src/shared/markets.ts hintMarket decides
 *  whether it may be offered). */
export function useSuggestedMarket(): string | null {
  const o = useContext(OrderingContext);
  return useSyncExternalStore(o.subscribe, o.suggested, () => (o.settled ? o.suggested() : null));
}
