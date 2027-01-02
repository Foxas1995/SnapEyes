import React from 'react';
import type { Lang } from '../shared/lang';
import { type OfferedPrint, countriesByName, countryName, defaultCountry, fits, madeText, printSize, wayText } from '../shared/prints';
import { PrintMock } from './PrintPick';
import { PRINT_ROWS } from './printCopy';

// What the visitor receives, on the buy card (2027-01-02, the owner: the artwork is shown on a wall and only the file could be bought; 30 visitors saw their
// artwork and none paid). Three rows, each with the WHOLE price (a print's has the file and the shipping in it): the file, a canvas, a glossy metal print. The
// file is chosen at the start, so the button and the bar at the bottom keep the artwork's own price until the visitor chooses a print. It takes the place of the
// rule of 2026-11-21 (no print before the file is bought, a big price scares); every other print stays on the order page (src/order/PrintOffer.tsx).

export type RowKind = 'canvas' | 'metal';
/** The visitor's choice: a print, or none (the file alone), and the delivery country they picked ('' : the visitor's own). The kind and not the product: with a
 *  second eye the artwork turns wide, and the canvas chosen is then the wide canvas. */
export interface RowChoice { kind: RowKind | null; country: string }
export const FILE_ONLY: RowChoice = { kind: null, country: '' };

/** The prints of the card: the 40 cm square, or for a wide artwork the 60 x 40 cm. */
const ON_CARD = ['canvas40', 'metal40', 'canvas60x40', 'metal60x40'];
export const cardPrints = (offered: readonly OfferedPrint[], wide: boolean): OfferedPrint[] => fits(offered, wide).filter((p) => ON_CARD.includes(p.id)).sort((a, b) => ON_CARD.indexOf(a.id) - ON_CARD.indexOf(b.id));

/** The country a print goes to: the one picked, else the visitor's own, else the page's market's; '' when prints ship to none of them (then no print is shown,
 *  because its whole price is not known). */
export const rowCountry = (choice: RowChoice, visitor: string | undefined, market: string, ship: Record<string, number>): string =>
  (choice.country && ship[choice.country] ? choice.country : '') || defaultCountry(visitor, ship) || (market === 'lt' ? defaultCountry('LT', ship) : market === 'hr' ? defaultCountry('HR', ship) : '');

/** The print that is chosen, with its country and what it adds to the artwork's price; null for the file alone. */
export function rowPart(choice: RowChoice, prints: readonly OfferedPrint[], visitor: string | undefined, market: string): { product: string; country: string; price: number; ship: number } | null {
  const p = choice.kind ? prints.find((x) => x.kind === choice.kind) : undefined;
  const cc = p ? rowCountry(choice, visitor, market, p.ship) : '';
  return p && cc ? { product: p.id, country: cc, price: p.price, ship: p.ship[cc] } : null;
}

interface Props {
  lang: Lang;
  prints: readonly OfferedPrint[];
  choice: RowChoice;
  onChoice: (c: RowChoice) => void;
  visitor?: string;
  market: string;
  /** the price of the artwork's file */
  file: number;
  consent: boolean;
  onConsent: (v: boolean) => void;
  /** the exact text of the print box (GET /api/checkout consent.print, else src/shared/legal.ts) */
  consentText: string;
  artSrc?: string;
  fmt: (cents: number) => string;
  busy: boolean;
}

export const PrintRows: React.FC<Props> = (p) => {
  const w = PRINT_ROWS[p.lang];
  const rows = p.prints.flatMap((o) => {
    const cc = rowCountry(p.choice, p.visitor, p.market, o.ship);
    return cc ? [{ kind: o.kind as RowKind, o, cc, total: p.file + o.price + o.ship[cc] }] : [];
  });
  const sel = rows.find((r) => r.kind === p.choice.kind);
  const row = (kind: RowKind | null, name: string, small: string | null, price: number) => {
    const on = (sel?.kind ?? null) === kind;
    return (
      <label key={kind ?? 'file'} data-testid={`row-${kind ?? 'file'}`} className={`fx-pick flex items-center gap-3 min-h-[48px] px-3 py-2 rounded-xl border cursor-pointer ${on ? 'border-gold bg-gold/10' : 'border-white/10 bg-white/5'}`}>
        <input type="radio" name="what-you-receive" checked={on} disabled={p.busy} onChange={() => p.onChoice({ ...p.choice, kind })} className="w-5 h-5 shrink-0 accent-gold" />
        <span className="flex-1 min-w-0">
          <span className="block text-sm font-semibold text-zinc-100">{name}</span>
          {small && <span className="block text-xs text-zinc-300">{small}</span>}
        </span>
        <span {...(on ? { 'data-testid': 'price', 'data-price': true } : {})} className={`font-luxury font-bold whitespace-nowrap ${on ? 'text-xl text-gold-light' : 'text-base text-zinc-200'}`}>{p.fmt(price)}</span>
      </label>
    );
  };
  return (
    <div data-testid="print-rows" className="mt-3">
      <div role="radiogroup" aria-label={w.title} className="grid gap-2">
        {row(null, w.file, null, p.file)}
        {rows.map((r) => row(r.kind, w[r.kind], w.all(printSize(r.o.cm, r.o.h)), r.total))}
      </div>
      {sel && (
        <div data-testid="print-part" className="mt-3">
          <div className="flex gap-3 items-start">
            <PrintMock kind={sel.o.kind} wide={!!sel.o.h} src={p.artSrc} alt={w.mock(w[sel.kind])} />
            <div className="flex-1 min-w-0 text-xs text-zinc-300 leading-relaxed">
              <label className="block" htmlFor="row-country">{w.country}</label>
              <select id="row-country" data-testid="row-country" disabled={p.busy} value={sel.cc} onChange={(e) => p.onChoice({ ...p.choice, country: e.target.value })}
                className="mt-1 w-full min-h-[44px] rounded-xl bg-[#0b0e17] border border-white/15 text-sm text-zinc-100 px-3">
                {countriesByName(p.lang, Object.keys(sel.o.ship)).map((cc) => <option key={cc} value={cc}>{countryName(cc, p.lang)}</option>)}
              </select>
              <p data-testid="row-times" className="mt-2">{madeText(sel.o.kind, p.lang)} {wayText(sel.cc, p.lang)}</p>
            </div>
          </div>
          <label className="mt-3 flex items-start gap-3 text-xs leading-relaxed text-zinc-200 cursor-pointer">
            <input data-testid="print-consent" type="checkbox" checked={p.consent} disabled={p.busy} onChange={(e) => p.onConsent(e.target.checked)} className="mt-0.5 w-5 h-5 shrink-0 accent-gold" />
            <span>{p.consentText}</span>
          </label>
        </div>
      )}
    </div>
  );
};
