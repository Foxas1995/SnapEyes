// What the visitor receives, chosen on the buy card (src/try/PrintRows.tsx, 2027-01-02, the owner: the file, a canvas or a metal print, each with its whole price):
// the prints that suit a square and a wide artwork, the country, the whole prices, the file chosen at the start, the print box (never ticked), the button and the
// bar, the markets without prints, the words in nine languages, and that /try sends the print with its checkout.
// Pure page code, loaded through Vite's module runner by scripts/run_ts_tests.mjs; returns its results, prints nothing.
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { readFileSync } from 'node:fs';
import { BuyCard } from '../../src/try/BuyCard';
import { FILE_ONLY, type RowChoice, cardPrints, rowCountry, rowPart } from '../../src/try/PrintRows';
import { PRINT_ROWS } from '../../src/try/printCopy';
import { setCopyLang } from '../../src/try/copy';
import { CHECKOUT_LEGAL } from '../../src/shared/legal';
import { type OfferedPrint, fits, offeredPrints, printCountries, printMargin, printName, printProducts, printShipping, wideArt } from '../../src/shared/prints';
import { money } from '../../src/shared/markets';
import type { Eye } from '../../src/try/multi';

type Row = [string, boolean, string?];
const text = (h: string) => h.replace(/<[^>]*>/g, ' ').replace(/&amp;/g, '&').replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, ' ').trim();
const sp = (x: string) => x.replace(/\s+/g, ' ');
const has = (h: string, id: string) => h.includes(`data-testid="${id}"`);
const DASH = new RegExp('[' + [0x2012, 0x2013, 0x2014, 0x2015].map((c) => String.fromCharCode(c)).join('') + ']');
const LANGS = ['en', 'de', 'lt', 'hu', 'hr', 'fi', 'et', 'lv', 'fr'] as const;
const noop = () => undefined;

export async function run(): Promise<Row[]> {
  const out: Row[] = [];
  const check = (name: string, ok: boolean, detail = '') => out.push([name, ok, detail]);
  const server = { on: true, currency: 'EUR', markets: ['eu', 'lt', 'hr'],
    products: printProducts().map((p) => ({ id: p.id, kind: p.kind, cm: p.cm, price: p.price, ship: Object.fromEntries(printCountries().map((cc) => [cc, printShipping(cc, p.id)])) })) };
  const all = offeredPrints(server, 'eu');
  const square = cardPrints(all, false), wide = cardPrints(all, true);

  // the shape
  check('a wide artwork is 3:2; a square one, a tall one, a panorama and an unknown size are not', wideArt(900, 600) && wideArt(4096, 2731) && !wideArt(800, 800) && !wideArt(600, 900)
    && !wideArt(3000, 1000) && !wideArt(0, 0) && !wideArt(undefined, null));
  check('the card offers a canvas and a metal print that suit the artwork: 40 x 40 cm for a square one, 60 x 40 cm for a wide one', square.map((p) => p.id).sort().join() === 'canvas40,metal40'
    && wide.map((p) => p.id).sort().join() === 'canvas60x40,metal60x40', `${square.map((p) => p.id)} ${wide.map((p) => p.id)}`);
  check('the order page: a square artwork is never offered a wide print; a wide one sees the wide prints first and no square of the same kind, the other kinds stay',
    fits(all, false).every((p) => !p.h) && fits(all, false).length === all.length - 2 && fits(all, true).slice(0, 2).every((p) => p.h === 40) && fits(all, true).every((p) => p.h || !['canvas', 'metal'].includes(p.kind))
      && fits(all, true).some((p) => p.id === 'acrylic40') && fits(all, true).some((p) => p.id === 'keyring'));
  check('the wide prints are named by both sides and earn the floor in every country', sp(printName('canvas60x40', 'lt')) === 'Drobė ant medinio porėmio 60 × 40 cm' && sp(printName('metal60x40', 'en')) === 'Glossy metal print 60 × 40 cm'
    && ['canvas60x40', 'metal60x40'].every((id) => printCountries().every((cc) => (printMargin(id, cc) ?? 0) >= 1500)), printName('canvas60x40', 'lt'));

  // the country
  const ship = square[0].ship;
  check('the country: the one picked, else the visitor\'s, else the market\'s own; none when prints ship to none of them', rowCountry({ kind: null, country: 'DE' }, 'LT', 'eu', ship) === 'DE'
    && rowCountry(FILE_ONLY, 'FR', 'eu', ship) === 'FR' && rowCountry(FILE_ONLY, 'US', 'lt', ship) === 'LT' && rowCountry(FILE_ONLY, undefined, 'hr', ship) === 'HR' && rowCountry(FILE_ONLY, 'US', 'eu', ship) === ''
    && rowCountry({ kind: null, country: 'US' }, 'LT', 'eu', ship) === 'LT');
  const canvas: RowChoice = { kind: 'canvas', country: '' };
  const lt = rowPart(canvas, square, 'LT', 'lt');
  check('the chosen print with its country and what it adds; the same choice is the wide canvas once the artwork is wide; the file alone adds nothing', JSON.stringify(lt) === '{"product":"canvas40","country":"LT","price":4900,"ship":849}'
    && rowPart(canvas, wide, 'LT', 'lt')?.product === 'canvas60x40' && rowPart(FILE_ONLY, square, 'LT', 'lt') === null && rowPart(canvas, [], 'LT', 'lt') === null && rowPart(canvas, square, 'US', 'eu') === null, JSON.stringify(lt));

  // the card
  setCopyLang('en');
  const eyeObj = (id: string): Eye => ({ id, before: 'data:,b', image: 'D', thumb: 'data:,t', pad: 1.12, fallback: false, usedSr: false, stored: false, glarePct: 0, sample: false, colourOff: false }) as Eye;
  const prices = { one_eye_studio_black: 1997, one_eye_art: 2497, two_eyes: 3997, each_further_eye: 1500 };
  const buy = (o: Record<string, unknown> = {}, country = 'LT') => renderToStaticMarkup(createElement(BuyCard, {
    eyes: [eyeObj('e1')], style: 'solo.powder', styleName: 'Powder Burst', ordering: { open: true, prices, maxEyes: 8, prints: server, country, consent: { print: { en: 'SERVER BOX TEXT' } } },
    preview: 'ready', stale: [], onRetake: noop, waiver: true, onWaiver: noop, busy: false, step: null, error: null, onBuy: noop, thumb: 'data:,art',
    state: { kind: 'normal' }, loading: false, advisory: [], wordsBlocked: false, prints: square as OfferedPrint[], printChoice: FILE_ONLY, printConsent: false, ...o,
  } as never));
  const eur = (c: number) => sp(money(c, 'eur', 'en'));
  const open = (h: string) => !/data-testid="buy"[^>]*disabled/.test(h);
  const h0 = buy();
  check('three rows, the file chosen: each has its whole price (the prints with the file and the shipping to the visitor\'s country), the button asks for the file\'s price alone and is open, no country list and no box yet',
    has(h0, 'row-file') && has(h0, 'row-canvas') && has(h0, 'row-metal') && text(h0).includes(eur(2497)) && text(h0).includes(eur(2497 + 4900 + 849)) && text(h0).includes(eur(2497 + 7900 + 849))
      && text(h0).includes(sp(`Continue to payment · ${money(2497, 'eur', 'en')}`)) && open(h0) && !has(h0, 'print-part') && !has(h0, 'print-consent') && (h0.match(/data-testid="price"/g) ?? []).length === 1, text(h0).slice(0, 400));
  const h1 = buy({ printChoice: canvas });
  check('a canvas chosen: its picture with the visitor\'s own artwork, the country, the times, the server\'s box text, not ticked; the total on the button, which waits for the box and says so',
    has(h1, 'print-mock') && /data-kind="canvas"/.test(h1) && h1.includes('src="data:,art"') && /<option[^>]*value="LT"[^>]*selected|<option[^>]*selected[^>]*value="LT"/.test(h1) && has(h1, 'row-times') && text(h1).includes('SERVER BOX TEXT')
      && !/data-testid="print-consent"[^>]*checked/.test(h1) && !open(h1) && text(h1).includes(PRINT_ROWS.en.missing) && text(h1).includes(sp(`Continue to payment · ${money(8246, 'eur', 'en')}`)), text(h1).slice(0, 700));
  check('the box ticked: the button is open', open(buy({ printChoice: canvas, printConsent: true })));
  check('another country changes the prices of the rows', text(buy({ printChoice: { kind: 'metal', country: 'DE' } })).includes(eur(2497 + 7900 + 499)) && text(buy({ printChoice: { kind: 'metal', country: 'DE' } })).includes(eur(2497 + 4900 + 499)));
  check('a voucher pays for the whole: the file, the print and its shipping', text(buy({ printChoice: canvas, printConsent: true, onGift: noop, gift: { code: 'ABCDEFGHJKLM', value: 3000 } })).includes(sp(`Continue to payment · ${money(5246, 'eur', 'en')}`)));
  const two = buy({ eyes: [eyeObj('e1'), eyeObj('e2')], style: 'duo.collision_infinity', styleName: 'Collision Infinity', prints: wide });
  check('two eyes: the wide prints, 60 x 40 cm, on top of the price of two eyes', text(two).includes('60 × 40 cm') && !text(two).includes('40 × 40 cm') && text(two).includes(eur(3997 + 5900 + 849)) && text(two).includes(eur(3997 + 9900 + 849)), text(two).slice(0, 400));
  const none = [buy({ prints: [] }), buy({}, 'US'), buy({ prints: undefined })];
  check('no prints here (the switch off, a market without them, or a visitor from a country they do not ship to): the card of before, one price in its title row',
    none.every((h) => !has(h, 'print-rows') && (h.match(/data-testid="price"/g) ?? []).length === 1 && open(h) && text(h).includes(sp(`Continue to payment · ${money(2497, 'eur', 'en')}`))));
  check('an artwork with the sample eye, or an ordering that is closed, offers none', !has(buy({ eyes: [eyeObj('e1'), { ...eyeObj('e2'), sample: true }] }), 'print-rows') && !has(buy({ ordering: { open: false } }), 'print-rows'));

  // the words
  check('the words: nine languages, none empty, no long dash, no price written in them, the size inside the small line, each language its own', LANGS.every((l) => {
    const w = PRINT_ROWS[l];
    return [w.title, w.file, w.canvas, w.metal, w.country, w.missing].every((s) => s.trim().length > 3) && w.all('SIZE').startsWith('SIZE, ') && w.mock('NAME').includes('NAME') && !DASH.test(JSON.stringify(w) + w.all('') + w.mock('')) && !/[\d€]/.test(w.all('') + w.canvas + w.metal);
  }) && new Set(LANGS.map((l) => PRINT_ROWS[l].all(''))).size === LANGS.length && LANGS.every((l) => !!CHECKOUT_LEGAL[l].printConsent));

  // the page
  const app = readFileSync('src/try/TryApp.tsx', 'utf8');
  const at = app.indexOf('out = await runCheckout');
  check('/try sends the chosen print only with its box ticked, and what the card showed for it; a new artwork starts with the file and an empty box; the counter counts a choice once',
    /print: pp && printConsent \? \{ product: pp\.product, country: pp\.country \} : null, printShown: pp && printConsent \? pp\.price \+ pp\.ship : undefined/.test(app.slice(at, at + 900))
      && /setPrintChoice\(FILE_ONLY\); setPrintConsent\(false\)/.test(app) && /once\('print_pick'/.test(app) && /useState<RowChoice>\(FILE_ONLY\)/.test(app) && /\[printConsent, setPrintConsent\] = useState\(false\)/.test(app));
  return out;
}
