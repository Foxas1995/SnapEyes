// The e-mail before the result, the page's half without React (api/_lib/lead.py; the owner's decisions of 2026-12-02 and 2026-12-31): on the Lithuanian and the
// French /try an e-mail is asked for before the artwork is shown, the server sends the picture to it, and a letter's link opens the artwork again. No other
// language and not the US market: asksHere() is false there and nothing of this runs.
// WHAT IT KEEPS. sessionStorage "snapeyes.lead", the tab's life: that the e-mail was given, and the number and the upload token of this visit's lead (the token
// only adds this page's eyes to it, it opens nothing). Never the address. A failed save, a refusal or no answer counts as given: the visitor is never held back.
// THE LINK of a letter is /try?lang=<the lead's>&r=<id>.<secret>: r is read once, when this file loads, and leaves the address bar at once, before the Meta pixel or
// anything else of the page starts (main.tsx imports it through TryApp first); the utm_ parameters stay for the counter.
import { callApi } from '../order/api';
import { currentMarket } from '../shared/markets';
import { VISIT } from '../shared/visit';
import { T } from './copy';
import type { Art, Eye } from './multi';

const KEY = 'snapeyes.lead';
/** api/_lib/pay.py _EMAIL, the same rule (a test holds the two equal). */
export const EMAIL = /^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$/;
const EMAIL_MAX = 254;

/** The trimmed address, or null when it is not one. Nothing else is corrected. */
export function emailOf(v: string): string | null {
  const s = v.trim();
  return s.length <= EMAIL_MAX && EMAIL.test(s) ? s : null;
}

/** This visit's lead: {} when the e-mail was given but the server kept nothing (it failed, or the address asked for no letters). */
export interface Lead { id?: string; t?: string }

export interface LetterLink { id: string; s: string }

/** The letter link in an address, or null. */
export function linkOf(search: string): LetterLink | null {
  try {
    const m = /^([0-9]{6}-[0-9a-f]{16})\.([0-9a-f]{32})$/.exec(new URLSearchParams(search).get('r') ?? '');
    return m ? { id: m[1], s: m[2] } : null;
  } catch { return null; }
}

/** Did the visitor come by one of the letters (with or without an artwork to open)? */
export function byLetter(search: string): boolean {
  try {
    const q = new URLSearchParams(search);
    return linkOf(search) !== null || (q.get('utm_source') === 'email' && q.get('utm_campaign') === 'lead');
  } catch { return false; }
}

function takeLink(): { link: LetterLink | null; back: boolean } {
  let out: { link: LetterLink | null; back: boolean } = { link: null, back: false };
  try {
    out = { link: linkOf(window.location.search), back: byLetter(window.location.search) };
    const url = new URL(window.location.href);
    if (url.searchParams.has('r')) {
      url.searchParams.delete('r');
      window.history.replaceState(null, '', url);
    }
  } catch { /* keep the page working without an address or history access */ }
  return out;
}

/** What the address said when the page loaded. */
export const LETTER = takeLink();

// ------------------------------------------------------------------------------------------------ the switch and the tab
let on = false;
const waiting = new Set<() => void>();

/** /api/health "leads": the page asks only when it is true. */
export function noteLeads(v: unknown): void {
  on = v === true;
  waiting.forEach((f) => f());
}
export const leadsOn = (): boolean => on;
export function onLeads(f: () => void): () => void {
  waiting.add(f);
  return () => { waiting.delete(f); };
}

/** The pages that ask (api/_lib/lead.py LANGS, the same list; ./mailCopy.ts has their words). */
export const MAIL_LANGS: readonly string[] = ['lt', 'fr', 'et', 'lv', 'hu'];

/** Is the e-mail asked for on this page at all: a page of MAIL_LANGS, not the US market, and the server takes it. */
export const asksHere = (lang: string, market: string): boolean => on && MAIL_LANGS.includes(lang) && market !== 'us';

/** What this tab knows of its lead; null: the e-mail was not given yet. */
export function readLead(): Lead | null {
  try {
    const o = JSON.parse(window.sessionStorage.getItem(KEY) ?? 'null') as Lead | null;
    return o && typeof o === 'object' ? { ...(typeof o.id === 'string' && typeof o.t === 'string' ? { id: o.id, t: o.t } : {}) } : null;
  } catch { return null; }
}

export function keepLead(l: Lead): void {
  try { window.sessionStorage.setItem(KEY, JSON.stringify(l)); } catch { /* it lives in memory then */ }
}

// ------------------------------------------------------------------------------------------------ the server
type Api = typeof callApi;
const body = (lead: Record<string, unknown>) => ({ lead, lang: T.lang, market: currentMarket() });

/** Give the e-mail. lead null: the address is not one (the only answer that keeps the field); anything else goes on. saved: the server kept it. */
export async function giveMail(email: string, api: Api = callApi): Promise<{ lead: Lead | null; saved: boolean }> {
  const r = await api<{ id?: unknown; t?: unknown; on?: unknown }>('/api/checkout', { body: body({ do: 'start', kind: 'result', email, visit: VISIT }), timeoutMs: 8000 });
  if (!r.ok && r.reason === 'bad_email') return { lead: null, saved: false };
  const d = r.ok ? r.data : null;
  return { lead: d && typeof d.id === 'string' && typeof d.t === 'string' ? { id: d.id, t: d.t } : {}, saved: r.ok && d?.on !== false };
}

/** A refused photo: ask for the link by e-mail. */
export async function askLater(email: string, api: Api = callApi): Promise<'sent' | 'bad' | 'failed'> {
  const r = await api('/api/checkout', { body: body({ do: 'start', kind: 'later', email, visit: VISIT }), timeoutMs: 15_000 });
  return r.ok ? 'sent' : r.reason === 'bad_email' ? 'bad' : 'failed';
}

/** One after the other: the eyes the lead lacks (each request under the server's size limit), then the artwork on screen, once per set of eyes and style. */
export class Sender {
  private chain: Promise<void> = Promise.resolve();
  private slots = new Map<number, string>();
  private arts = new Set<string>();
  private api: Api;
  constructor(api: Api = callApi) { this.api = api; }

  push(lead: Lead, eyes: readonly Eye[], art: Art | undefined, style: string | null): Promise<void> {
    const real = eyes.filter((e) => !e.sample);
    // an eye without its crop or its seal (brought back from the payment page) cannot be stored: nothing is sent for that set
    if (!lead.id || !lead.t || !real.length || !real.every((e) => e.draft && e.sealed)) return this.chain;
    const { id, t } = lead;
    this.chain = this.chain.then(async () => {
      for (const [i, e] of real.entries()) {
        if (this.slots.get(i + 1) === e.id) continue;
        const r = await this.api('/api/checkout', { body: body({ do: 'eye', id, t, eye: i + 1, sealed: e.sealed, crop: e.draft!.crop, pad: e.pad }), timeoutMs: 45_000 });
        if (!r.ok) return;
        this.slots.set(i + 1, e.id);
      }
      const key = `${real.map((e) => e.id).join('.')}|${style}`;
      if (!art || !style || this.arts.has(key) || this.arts.size >= 6) return;
      this.arts.add(key);
      await this.api('/api/checkout', { body: body({ do: 'art', id, t, eyes: real.length, style, layout: art.layout }), timeoutMs: 30_000 });
    }).catch(() => undefined);
    return this.chain;
  }
}

/** One eye a letter's link opened, as /api/checkout answers it. */
export interface OpenedEye { image: string; sealed: string; sealedSizes: Record<string, string>; pad: number; crop: string }
export interface Opened { eyes: OpenedEye[]; style: string | null; layout: string | null }

/** The artwork of a letter's link, or null (a wrong or an old link, no connection). */
export async function openLink(l: LetterLink, lang: string, api: Api = callApi): Promise<Opened | null> {
  const eyes: OpenedEye[] = [];
  let style: string | null = null, layout: string | null = null, n = 1;
  for (let i = 1; i <= n; i++) {
    const r = await api<Record<string, unknown>>('/api/checkout', { body: { lead: { do: 'open', id: l.id, s: l.s, eye: i }, lang, market: currentMarket() }, timeoutMs: 45_000 });
    const d = r.ok ? r.data : null;
    if (!d || typeof d.image !== 'string' || typeof d.sealed !== 'string' || typeof d.crop !== 'string') return null;
    const sizes = d.sealed_sizes && typeof d.sealed_sizes === 'object' ? d.sealed_sizes as Record<string, string> : {};
    eyes.push({ image: d.image, sealed: d.sealed, sealedSizes: sizes, pad: typeof d.pad === 'number' ? d.pad : 1.12, crop: d.crop });
    if (i === 1) {
      n = typeof d.eyes === 'number' && d.eyes >= 1 && d.eyes <= 8 ? Math.floor(d.eyes) : 1;
      style = typeof d.style === 'string' ? d.style : null;
      layout = typeof d.layout === 'string' ? d.layout : null;
    }
  }
  return { eyes, style, layout };
}

/** An opened eye as the page holds one: its crop is the photo side of the slider and what an order uploads, with its fresh seal as the proof (no work ticket:
 *  api/order.py draft takes a sealed preview without one). */
export function eyeOf(e: OpenedEye, id: string, thumb: string, lang: Eye['wm']): Eye {
  return {
    id, before: `data:image/jpeg;base64,${e.crop}`, image: e.image, thumb, sealed: e.sealed, sealedSizes: e.sealedSizes, pad: e.pad,
    fallback: false, usedSr: false, stored: false, glarePct: 0, sample: false, colourOff: false, draft: { crop: e.crop, ticket: '', until: 0 }, wm: lang,
  };
}
