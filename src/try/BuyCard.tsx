import React, { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Lock, RefreshCcw } from 'lucide-react';
import { T } from './copy';
import { type Eye, billableEyes } from './multi';
import { type BuyState, type RetakeView, lookName } from './picker';
import { RetakeButtons } from './StylePicker';
import { currencyOf, currentMarket, money, priceMinor, type PriceList } from '../shared/markets';
import { listFor } from '../shared/pricing';
import { checkoutLegal, legalEdition, ownConsent, consentBox } from '../shared/legal';
import { LegalParts } from '../shared/LegalLinks';
import { Dot } from '../motion/Tick';
import { stillMotion } from '../motion/flow';
import { INAPP_BOTTOM, inApp } from './livecam/logic';
import { NO_SAVE } from './noSave';
import type { Lang } from '../shared/lang';
import type { OfferedPrint, ServerPrints } from '../shared/prints';
import { FILE_ONLY, PrintRows, type RowChoice, rowCountry, rowPart } from './PrintRows';
import { PRINT_ROWS } from './printCopy';
import { GiftField, giftMarket, type GiftApplied } from './GiftField';
import { voucherPays } from '../shared/gift';

/** The withdrawal-waiver text per language, as GET /api/checkout sends it. */
export type ConsentTexts = Partial<Record<Lang, string>>;

/** Whether this deployment takes orders (/api/health stripe and GET /api/checkout open), with the server's own price
 *  list for this page's market and its withdrawal-waiver text. null: not known yet, shown as closed. */
export interface Ordering {
  open: boolean;
  prices?: Partial<PriceList>;
  // the most eyes an artwork can be ordered with right now (GET /api/checkout orderable_max_eyes: the run-time catalogue's maximum), printed in the hints below;
  // absent: the artwork's own limit
  maxEyes?: number;
  // the EU texts per language (also the Hungarian edition's), and per market where a market has its own (markets.au: the
  // Australian checkbox; markets.us: the US one)
  consent?: ConsentTexts & { version?: string; markets?: Record<string, ConsentTexts | undefined>; print?: ConsentTexts };
  // the prints the server sells now (GET /api/checkout prints: absent while the owner's switch is off) and the visitor's country (to preselect)
  prints?: ServerPrints;
  country?: string;
}

interface Props {
  eyes: Eye[];
  style: string;
  styleName: string;
  ordering: Ordering | null;
  preview: 'ready' | 'composing' | 'failed';   // the preview of exactly this choice: nobody orders what they have not seen
  stale: number[];                              // eyes (1-based) that must be taken again before ordering
  onRetake: (position: number) => void;
  waiver: boolean;
  onWaiver: (v: boolean) => void;
  busy: boolean;
  step: string | null;
  error: string | null;
  onBuy: () => void;
  /** The price changed while the customer looked (the server answered 409 price_changed): the sentence naming the new
   *  price, shown above the button until the next press. */
  priceNote?: string | null;
  /** What the picker says about the selected style and its look (src/try/picker.ts buyState): bought as it is, opens soon (no price, no button; the style, or
   *  its look on screen), or no style of this many eyes can be bought yet (one line). */
  state?: BuyState;
  /** the tile list is still being asked for: the card waits for it (it cannot say what can be bought) */
  loading?: boolean;
  /** the eyes (1-based) whose failing rule only warns on this style: said above the waiver, before the customer ticks it */
  advisory?: number[];
  /** the words on the artwork break a rule (a letter the font cannot draw): the button waits, and says why */
  wordsBlocked?: boolean;
  /** the eyes to photograph again when every style that can be bought is held back for them (state retake): their buttons stand in the card, under its line */
  retake?: RetakeView | null;
  /** a gift voucher the customer entered and the server accepted (./GiftField.tsx; only on the euro markets of the EU edition): the button's total is
   *  the price less the voucher. Without onGift the card offers no voucher field. */
  gift?: GiftApplied | null;
  onGift?: (g: GiftApplied | null) => void;
  /** the order this tab made already, if any: the voucher's check leaves out that order's own reservation (a value voucher, api/_lib/voucher.py) */
  giftOrder?: string | null;
  /** the preview on screen: the small picture of the bar (PayBar) and the picture of a print */
  thumb?: string;
  /** the prints that suit this artwork and can be ordered with it (./PrintRows.tsx cardPrints: none in a market without prints, or while the owner's switch is off),
   *  the visitor's choice and the print box (never ticked in advance) */
  prints?: readonly OfferedPrint[];
  printChoice?: RowChoice;
  onPrintChoice?: (c: RowChoice) => void;
  printConsent?: boolean;
  onPrintConsent?: (v: boolean) => void;
}

// what a card is told when its caller says nothing of the picker (the card of before the picker existed, and the checks that render it alone): the
// selected style can be bought as it is, nothing warns, the words are fine
const NORMAL: BuyState = { kind: 'normal' };

// fx-card: the card arrives once (src/motion/flow.css); nothing inside it (the price, the waiver, the legal links) ever moves on its own
const CARD = 'fx-card bg-[#0b0e17] border border-gold/25 rounded-2xl p-4';

/** The price of this artwork and, where this deployment takes orders, the way to buy it: the withdrawal waiver (never
 *  ticked in advance), the legal links and the button to Stripe's page. Where it does not, today's plain "ordering
 *  opens soon" and no button. The AI-generated sample eye is never priced nor ordered. */
export const BuyCard: React.FC<Props> = (props) => {
  const p = { ...props, state: props.state ?? NORMAL, loading: props.loading ?? false, advisory: props.advisory ?? [], wordsBlocked: props.wordsBlocked ?? false };
  const billable = billableEyes(p.eyes);
  const samples = p.eyes.length - billable;
  const open = !!p.ordering?.open;
  const lang = T.lang;

  if (billable === 0) {
    return (
      <section aria-label={T.price.title} className={CARD}>
        <p className="text-[10px] uppercase tracking-widest text-zinc-400">{T.price.title}</p>
        <p data-testid="price-demo" className="text-sm text-zinc-200 mt-1.5">{T.price.demo}</p>
        {open
          ? <SampleSwap eyes={p.eyes} onRetake={p.onRetake} />
          : <p className="text-sm font-semibold text-emerald-300 mt-3">{T.price.notice}</p>}
      </section>
    );
  }

  const n = billable;
  // the styles that can be bought are all held back by the eyes (they are not shown) and the one on screen only opens soon: one line and, right under it, the
  // retake button of each eye to photograph again; never "choose another" (no other style can be ordered), no price, no button to buy
  if (p.state.kind === 'retake') {
    return (
      <section aria-label={T.price.title} data-testid="buy-retake" className={CARD}>
        <p className="text-[10px] uppercase tracking-widest text-zinc-300">{T.price.title}</p>
        <p data-testid="buy-retake-line" className="text-sm font-semibold text-zinc-100 mt-1.5">{T.picker.retakeBuy(p.eyes.length)}</p>
        <RetakeButtons view={p.retake ?? null} total={p.eyes.length} onRetake={p.onRetake} />
      </section>
    );
  }
  // a style that opens soon, or an eye count no style of can be bought yet: one line, no price, no button, no date (INTEGRATION_SPEC 1.8 rule 2)
  if (p.state.kind === 'soon' || p.state.kind === 'countSoon') {
    return (
      <section aria-label={T.price.title} data-testid="buy-soon" className={CARD}>
        <p className="text-[10px] uppercase tracking-widest text-zinc-300">{T.price.title}</p>
        <p data-testid="buy-soon-line" className="text-sm font-semibold text-emerald-300 mt-1.5">{p.state.kind === 'soon' ? (p.state.look ? T.picker.soonLookBuy(lookName(p.state.look)) : T.picker.soonBuy) : T.picker.countSoon(n)}</p>
      </section>
    );
  }
  // nothing is selected (nothing can be drawn for these eyes: the calm line above, where the picture would be, asks for the retake): no price and no button
  if (!p.loading && p.state.kind === 'none') return null;
  if (p.loading) {
    return (
      <section aria-label={T.price.title} data-testid="buy-wait" className={CARD}>
        <p className="text-[10px] uppercase tracking-widest text-zinc-300">{T.price.title}</p>
        <p className="text-sm text-zinc-200 mt-1.5">{T.buy.waitPreview}</p>
      </section>
    );
  }
  // the page's market (src/shared/markets.ts: the link's m=, or the visitor's earlier choice): its currency and prices,
  // the server's own list for it once ordering is open (the server prices the checkout itself either way)
  const market = currentMarket();
  const currency = currencyOf(market);
  const fmt = (c: number) => money(c, currency, lang);
  // the visitor's own ladder: while a price experiment runs for them, the ladder of their variant (the server's answer,
  // src/shared/pricing.ts), else the standard one; every number on this card, the button's included, comes from it
  const list = listFor(market, open ? p.ordering?.prices : undefined);
  const cents = priceMinor(n, p.style, market, list);
  // the card names the selected style and the price of THAT style; the hints name price classes, and print a number of eyes only as far as this
  // deployment sells (orderable_max_eyes of GET /api/checkout): the pair price is not printed where two eyes cannot be ordered
  const label = T.price.eyes(n, p.styleName);
  // the title row alone (the owner, 2026-11-26: "too many lines around the price"): no eyebrow over it and no paragraph of the other prices under it (the
  // style tiles show each price); the card's name stays for a screen reader (aria-label)
  // with prints to choose from, each row under the title carries its own price (./PrintRows.tsx), and the title row none
  const choice = p.printChoice ?? FILE_ONLY;
  const prints = open && samples === 0 ? (p.prints ?? []).filter((x) => rowCountry(choice, p.ordering?.country, market, x.ship)) : [];
  const head = (
    <>
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-sm font-semibold text-zinc-100">{label}</span>
        {!prints.length && <span data-testid="price" data-price className="font-luxury text-2xl font-bold text-gold-light whitespace-nowrap">{fmt(cents)}</span>}
      </div>
      {samples > 0 && <p className="text-[11px] text-amber-200/90 mt-2">{T.price.sampleNotCounted(samples)}</p>}
    </>
  );

  // ordering is not open on this deployment (no Stripe keys yet): inform, sell nothing
  if (!open) {
    return (
      <section aria-label={T.price.title} className={CARD}>
        {head}
        <p className="text-sm font-semibold text-emerald-300 mt-3">{T.price.notice}</p>
        <p className="text-[11px] text-zinc-400 mt-1">{currency === 'aud' ? T.price.footnoteAud : currency === 'huf' ? T.price.footnoteHuf : currency === 'usd' ? T.price.footnoteUsd : T.price.footnote}</p>
      </section>
    );
  }

  // an artwork with the AI-generated sample eye in it is never for sale
  if (samples > 0) {
    return (
      <section aria-label={T.price.title} className={CARD}>
        {head}
        <SampleSwap eyes={p.eyes} onRetake={p.onRetake} />
      </section>
    );
  }

  // the market's checkout wording (src/shared/legal.ts checkoutLegal: the Australian checkbox for au, the US one for us). The server records
  // a fingerprint of its own waiver text for the market: show exactly that one (it equals checkoutLegal's)
  const legal = checkoutLegal(lang, market);
  const texts = ownConsent(legalEdition(market)) ? p.ordering?.consent?.markets?.[market] : p.ordering?.consent;
  const waiverText = texts?.[lang] || legal.withdrawalConsent;
  // a print chosen with the artwork: its price and its shipping are in the total, and it needs its own box
  const part = rowPart(choice, prints, p.ordering?.country, market);
  const total = cents + (part ? part.price + part.ship : 0);
  // a gift voucher pays for the total up to its value (a value voucher keeps the rest for the next order: the owner's decision of 2026-11-25)
  const giftHere = !!p.onGift && giftMarket(market);
  const gift = giftHere ? p.gift ?? null : null;
  const toPay = gift ? total - voucherPays(total, gift.value) : total;
  // the consent box only where the market's checkout still asks it (the US market; the owner's decision of 2026-11-25: no box anywhere else)
  const box = consentBox(market);
  const blockedBy = p.stale.length ? 'stale' : p.preview !== 'ready' ? p.preview : p.wordsBlocked ? 'words' : box && !p.waiver ? 'waiver' : part && !p.printConsent ? 'print' : null;
  const disabled = p.busy || blockedBy !== null;
  return (
    <section aria-label={T.price.title} data-testid="buy-card" className={CARD}>
      {head}

      {p.stale.length > 0 && (
        <div data-testid="buy-stale" className="mt-3 text-xs text-amber-100 bg-amber-950/30 border border-amber-500/40 rounded-xl p-3">
          <p>{T.buy.stale(p.stale, p.eyes.length)}</p>
          <div className="flex flex-wrap gap-2 mt-2">
            {p.stale.map((i) => (
              <button key={i} type="button" onClick={() => p.onRetake(i)} disabled={p.busy}
                className="min-h-[40px] px-3 rounded-lg border border-amber-400/50 bg-amber-500/10 text-amber-100 text-xs font-semibold flex items-center gap-1.5">
                <RefreshCcw className="w-3.5 h-3.5" /> {p.eyes.length === 1 ? T.result.retakeOnly : T.result.retakeEye(i)}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* a style that only warns on a failing eye: said here, above the waiver, so the purchase is made knowing it (nothing is ticked for the customer) */}
      {p.advisory.length > 0 && (
        <p data-testid="buy-advisory" className="mt-3 text-xs text-amber-100 bg-amber-950/30 border border-amber-500/40 rounded-xl p-3">{T.picker.advisory(p.advisory, p.eyes.length)}</p>
      )}

      {prints.length > 0 && (
        <PrintRows lang={lang} prints={prints} choice={choice} onChoice={(c) => p.onPrintChoice?.(c)} visitor={p.ordering?.country} market={market} file={cents}
          consent={!!p.printConsent} onConsent={(v) => p.onPrintConsent?.(v)} consentText={p.ordering?.consent?.print?.[lang] || legal.printConsent} artSrc={p.thumb} fmt={fmt} busy={p.busy} />
      )}
      {box && (
        <label className="mt-4 flex items-start gap-3 text-xs leading-relaxed text-zinc-200 bg-white/5 border border-white/10 rounded-xl p-3 cursor-pointer">
          <input data-testid="waiver" type="checkbox" checked={p.waiver} disabled={p.busy} onChange={(e) => p.onWaiver(e.target.checked)}
            className="mt-0.5 w-5 h-5 shrink-0 accent-gold" />
          <span>{waiverText}</span>
        </label>
      )}
      <button data-testid="buy" type="button" onClick={p.onBuy} disabled={disabled}
        className={`mt-3 w-full min-h-[48px] px-3 py-3 rounded-xl text-sm font-bold flex items-center justify-center gap-2 text-center ${disabled
          ? 'bg-white/5 border border-white/10 text-zinc-500 cursor-not-allowed'
          : 'fx-gold gold-metal'}`}>
        {p.busy ? <Dot /> : <Lock className="w-4 h-4 shrink-0" />}
        <span>{p.busy && p.step ? p.step : T.buy.button(fmt(toPay))}</span>
      </button>
      {!p.busy && blockedBy === 'waiver' && <p data-testid="buy-hint" className="text-[11px] text-zinc-400 mt-2">{legal.withdrawalConsentMissing}</p>}
      {!p.busy && blockedBy === 'print' && <p data-testid="buy-hint" className="text-xs text-zinc-300 mt-2">{PRINT_ROWS[lang].missing}</p>}
      {!p.busy && blockedBy === 'composing' && <p data-testid="buy-hint" className="text-[11px] text-zinc-400 mt-2">{T.buy.waitPreview}</p>}
      {!p.busy && blockedBy === 'failed' && <p data-testid="buy-hint" className="text-[11px] text-zinc-400 mt-2">{T.buy.previewFailed}</p>}
      {!p.busy && blockedBy === 'words' && <p data-testid="buy-hint" className="text-[11px] text-zinc-400 mt-2">{T.buy.namesBlocked}</p>}
      {p.priceNote && !p.busy && (
        <p role="status" data-testid="buy-price-changed" className="mt-3 text-xs text-amber-100 bg-amber-950/30 border border-amber-500/40 rounded-xl p-3">{p.priceNote}</p>
      )}
      {p.error && (
        <p role="alert" data-testid="buy-error" className="mt-3 text-xs text-rose-200 bg-rose-950/40 border border-rose-500/40 rounded-xl p-3">{p.error}</p>
      )}
      {/* less text (2026-11-25: the paragraph about Stripe's page went, the file line is one short line, the tax sentences are in the terms' price sections;
          2026-11-26: the gold button right under the price, then the file line, then in small print the line with the terms, the privacy
          policy and the withdrawal information (2026-12-02, the owner: the card stands right under the artwork and stays small; the link "I have a gift voucher" is at
          the end of the screen, VoucherRow, and an accepted voucher shows here, beside the price it changes). That line may follow our button: the button only opens Stripe's page, the order is made on Stripe's own pay
          button (§ 312j Abs. 3 BGB, src/shared/legal.ts continueButton), so the terms are read before anything is bought) */}
      <p data-testid="buy-file" className="text-[11px] text-zinc-300 mt-2">{T.buy.footnote}</p>
      {gift && <GiftField market={market} applied={gift} onApplied={(g) => p.onGift?.(g)} fmt={fmt} busy={p.busy} order={p.giftOrder ?? null} />}
      <p data-testid="buy-legal" className="text-[10px] text-zinc-400 mt-2 leading-relaxed"><LegalParts parts={legal.acceptance} lang={lang} /></p>
      <PayBar thumb={p.thumb} price={fmt(toPay)} label={p.busy && p.step ? p.step : legal.continueButton} busy={p.busy} waits={p.busy || blockedBy === 'composing'}
        toCard={blockedBy !== null} note={p.error ?? p.priceNote ?? null} onBuy={p.onBuy} legal={<LegalParts parts={legal.acceptance} lang={lang} />} />
    </section>
  );
};

/** The link "I have a gift voucher" at the end of the result screen (2026-12-02, the owner's order of the screen), under the same conditions as the card's own pay button.
 *  It takes the card's props, so that the two cannot disagree; once a voucher is accepted its line stands in the card and this is gone. */
export const VoucherRow: React.FC<Props> = (p) => {
  const market = currentMarket();
  const sellable = !!p.ordering?.open && p.eyes.length > 0 && billableEyes(p.eyes) === p.eyes.length && (p.state ?? NORMAL).kind === 'normal' && !p.loading;
  if (!sellable || !p.onGift || p.gift || !giftMarket(market)) return null;
  const onGift = p.onGift;
  return <GiftField market={market} applied={null} onApplied={onGift} fmt={(c) => money(c, currencyOf(market), T.lang)} busy={p.busy} order={p.giftOrder ?? null} />;
};

// Facebook's, Messenger's and Instagram's web views hide the bottom of the page they report (src/try/livecam/logic.ts): the bar keeps the camera's own distance there
const BAR_BOTTOM = typeof navigator !== 'undefined' && inApp(navigator.userAgent || '') ? `${INAPP_BOTTOM}px` : 'max(8px, env(safe-area-inset-bottom))';

/** The slim bar at the bottom of the window while the card is out of it (2026-12-02, the owner: 14 visitors saw an artwork and none went on to pay; the button was three
 *  screens down): the artwork's small picture (a way back to it), the price, the pay button and the card's own legal line. It is the card's button, nothing more:
 *  what stops the card's button (the consent box, a photo to take again, words to fix, a preview that failed) brings the customer to the card instead, and an answer that
 *  has something to say does too. It is never there together with the card, nor over the end of the screen (the voucher, the feedback, the legal links: data-testid
 *  result-end and everything under it), nor while something is typed. Outside the card's own box (a portal), because the card arrives with a transform, which
 *  would hold a fixed element. A browser without IntersectionObserver has no bar. */
const PayBar: React.FC<{ thumb?: string; price: string; label: string; busy: boolean; waits: boolean; toCard: boolean; note: string | null; onBuy: () => void; legal: React.ReactNode }> = (p) => {
  const anchor = useRef<HTMLSpanElement>(null);
  const [out, setOut] = useState(false);
  const [typing, setTyping] = useState(false);
  const go = (el: Element | null | undefined) => el?.scrollIntoView({ block: 'center', behavior: stillMotion() ? 'auto' : 'smooth' });
  const card = () => anchor.current?.closest('section');
  useEffect(() => {
    const c = anchor.current?.closest('section');
    if (!c || !('IntersectionObserver' in window)) return;
    const end = document.querySelector('[data-testid=result-end]');
    let seen = true, over = false;
    const io = new IntersectionObserver((es) => {
      for (const e of es) {
        if (e.target === c) seen = e.isIntersecting;
        else over = e.isIntersecting || e.boundingClientRect.top < 0;
      }
      setOut(!seen && !over);
    });
    io.observe(c);
    if (end) io.observe(end);
    // the field that takes the keyboard: focusout says where the focus goes
    const field = (t: EventTarget | null) => t instanceof Element && /^(INPUT|TEXTAREA)$/.test(t.tagName);
    const into = (e: FocusEvent) => setTyping(field(e.target));
    const away = (e: FocusEvent) => setTyping(field(e.relatedTarget));
    document.addEventListener('focusin', into);
    document.addEventListener('focusout', away);
    return () => { io.disconnect(); document.removeEventListener('focusin', into); document.removeEventListener('focusout', away); };
  }, []);
  // an answer with something to say (an error, a new price) is said in the card
  const had = useRef(p.note);
  useEffect(() => {
    if (p.note && p.note !== had.current && out) go(card());
    had.current = p.note;
  }, [p.note, out]);
  return (
    <>
      <span ref={anchor} hidden />
      {out && !typing && createPortal(
        <div data-testid="pay-bar" className="fixed inset-x-2 z-30 mx-auto max-w-xl rounded-2xl border border-gold/40 bg-[#0b0e17] p-2 text-[#f0f3fa] shadow-lg shadow-black/50" style={{ bottom: BAR_BOTTOM }}>
          <div className="flex items-center gap-3">
            <button type="button" aria-label={T.result.artwork} onClick={() => go(document.querySelector('[data-testid=artwork]'))} className="shrink-0 flex items-center gap-2 min-h-[44px]">
              {p.thumb && <img {...NO_SAVE} src={p.thumb} alt="" className="w-11 h-11 rounded-lg object-cover bg-black" />}
              <span data-price className="font-luxury text-lg font-bold text-gold-light whitespace-nowrap">{p.price}</span>
            </button>
            <button type="button" data-testid="pay-bar-buy" disabled={p.waits} onClick={() => (p.toCard ? go(card()) : p.onBuy())}
              className={`flex-1 min-w-0 min-h-[44px] px-2 rounded-xl text-sm leading-tight font-bold flex items-center justify-center gap-2 ${p.waits ? 'bg-white/10 text-zinc-300' : 'gold-metal'}`}>
              {p.busy && <Dot />} <span>{p.label}</span>
            </button>
          </div>
          <p className="text-[10px] tracking-tight leading-tight text-zinc-400 mt-1.5 px-1">{p.legal}</p>
        </div>, document.body)}
    </>
  );
};

/** Why an artwork with the AI-generated sample eye cannot be bought, and the way out right here: one button per sample
 *  eye that retakes it with the customer's own eye. The card never names a button elsewhere on the page, because the
 *  result screen shows the sample's own "use your own eye" button only while that eye is the one selected. */
const SampleSwap: React.FC<{ eyes: Eye[]; onRetake: (position: number) => void }> = ({ eyes, onRetake }) => {
  const at = eyes.flatMap((e, i) => (e.sample ? [i + 1] : []));
  return (
    <div data-testid="buy-sample" className="mt-3">
      <p className="text-sm text-amber-200/90">{T.buy.sample(at.length)}</p>
      <div className="flex flex-wrap gap-2 mt-2">
        {at.map((i) => (
          <button key={i} type="button" data-testid={`buy-sample-swap-${i}`} onClick={() => onRetake(i)}
            className="min-h-[44px] px-3 rounded-xl border border-amber-400/50 bg-amber-500/10 text-amber-100 text-sm font-semibold flex items-center gap-2 text-left">
            <RefreshCcw className="w-4 h-4 shrink-0" /> {at.length === 1 ? T.result.replaceSample : T.buy.replaceSampleEye(i)}
          </button>
        ))}
      </div>
    </div>
  );
};
