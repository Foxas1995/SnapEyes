// The pages an advertisement leads to, as the owner asked on 2026-12-02 (64 visitors opened /try, 14 saw an artwork, none went on to pay): the picture pair of the first
// screen (src/shared/EyePair.tsx), the tips that agree with the live camera (RetakeGuide), the order of the result screen and its pay bar (ResultView, BuyCard), the
// artwork on a wall, the lead of /gift. Pure page code and the page's source. Run by   node scripts/run_ts_tests.mjs
import { existsSync, readFileSync } from 'node:fs';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { COPY, T, setCopyLang } from '../../src/try/copy';
import { GIFT_COPY } from '../../src/gift/copy';
import { EyePair, PAIR_ART, PAIR_PHOTO } from '../../src/shared/EyePair';
import { WALL } from '../../src/try/ResultView';
import { RetakeGuide, ZOOM_WORDS } from '../../src/try/RetakeGuide';

type Row = [string, boolean, string?];
const LANGS = ['en', 'de', 'lt', 'hu', 'hr', 'fi', 'et', 'lv', 'fr'] as const;
const DASH = /[\u2013\u2014]/;
const read = (f: string) => readFileSync(f, 'utf8').replace(/\r\n/g, '\n');

export async function run(): Promise<Row[]> {
  const out: Row[] = [];
  const check = (name: string, ok: boolean, detail = '') => out.push([name, ok, detail]);
  const assets = read('src/landing/assets.ts');
  const landing = (url: string) => { const m = /\/assets\/landing\/(.+)\.([0-9a-f]{10})\.webp$/.exec(url); return !!m && assets.includes(`'${m[1]}': ['${m[2]}'`) && existsSync(`public${url}`); };
  check('the pair: the photo and the artwork of one eye, files of the build, the artwork the landing\'s own with the hash the landing uses, together under 40 kB',
    existsSync(`public${PAIR_PHOTO}`) && landing(PAIR_ART) && readFileSync(`public${PAIR_PHOTO}`).length + readFileSync(`public${PAIR_ART}`).length < 40_000);
  check('the wall: the landing\'s own picture with the hash the landing uses, under 20 kB', landing(WALL.src) && readFileSync(`public${WALL.src}`).length < 20_000);
  const pair = renderToStaticMarkup(createElement(EyePair, { photo: 'P', art: 'A' }));
  check('the pair shows the photo, then the artwork, a word under each, and no other text', pair.indexOf(PAIR_PHOTO) > 0 && pair.indexOf(PAIR_PHOTO) < pair.indexOf(PAIR_ART) && pair.replace(/<[^>]+>/g, '') === 'PA');
  const words = LANGS.flatMap((l) => [COPY[l].capture.pairPhoto, COPY[l].capture.pairArt, COPY[l].result.wallLine, GIFT_COPY[l].tryFirst]);
  check('the new words in every language, short, without a dash, a price or an AI word', words.every((w) => !!w && w.length < 60 && !DASH.test(w) && !/[€\d]/.test(w) && !/\b(AI|DI|KI|MI|TI)\b/.test(w)), words.join(' | '));
  check('what one gets, in one line: the file, its size and that the link comes by email (the terms say a few minutes, never "the same day")',
    LANGS.every((l) => /4096[ \u00a0]px/.test(COPY[l].buy.footnote) && /mail|pašt|pošt|sähköpost|e-post|e-past/i.test(COPY[l].buy.footnote) && COPY[l].buy.footnote.length < 130), LANGS.map((l) => COPY[l].buy.footnote.length).join());

  // the one big tip above the gold button (2026-12-10, the owner, after the live site of 12-02..12-04: alone with the rear camera at the eye, people caught the room)
  const app = read('src/try/TryApp.tsx');
  const tipFile = /const TIP_PHOTO = '(\/assets\/atelier\/[a-z0-9-]+\.webp)';/.exec(app)?.[1] ?? '';
  const tip = app.indexOf('data-testid="two-people-tip"');
  check('the tip: a still of the guide video\'s mirror (a file of the build, under 25 kB), right above the gold button and under the pair, for everybody (not only where the live camera is on)',
    !!tipFile && existsSync(`public${tipFile}`) && readFileSync(`public${tipFile}`).length < 25_000 && tip > app.indexOf('<EyePair ') && tip < app.indexOf('data-testid="camera-direct"')
      && app.includes('{!adding && (\n              <div data-testid="two-people-tip"') && !/camHere && \(\s*<div data-testid="two-people-tip"/.test(app) && app.includes('{camHere ? T.capture.easyTipLive : T.capture.easyTip}</p>'), tipFile);
  // 2027-01-01, the owner's own try (on the balcony nothing was found, before the bathroom mirror it was easy: "I saw my iris in the mirror"): the tip says the mirror for
  // one's own eye, then that two people are easier still. Our camera switches the light on by itself (said in the care line); in the phone's own the tip asks for it
  const MIRROR = /mirror|Spiegel|veidrod|tükör|ogledalo|peili|peegl|spoguļ|miroir/i;
  const tips = LANGS.flatMap((l) => [COPY[l].capture.easyTip, COPY[l].capture.easyTipLive]);
  check('the tip\'s words in every language: short, no dash, no two the same', tips.every((w) => !!w && w.length <= 94 && !DASH.test(w) && MIRROR.test(w)) && new Set(tips).size === 2 * LANGS.length
    && COPY.lt.capture.easyTipLive === 'Savo akį fotografuokite prieš veidrodį, jame matysite ekraną. Dviese dar lengviau.', tips.join(' | '));
  const LAMP = /phone light|Handylicht|lemput|lámp|svjetl\p{L}*|\bvalo|taskulamp|lukturīt|lampe/iu;
  check('the care line in every language: look at the camera, not into the light; off for small children; one line under the buttons',
    LANGS.every((l) => { const c = COPY[l].capture.lightCare; return c.length <= 90 && !DASH.test(c) && (c.match(/\./g) ?? []).length === 2; }) && app.includes('<p data-testid="light-care"')
      && app.indexOf('data-testid="light-care"') > app.indexOf('data-testid="pick-photo"') && app.indexOf('data-testid="light-care"') < app.indexOf('data-testid="photo-notice"'), LANGS.map((l) => COPY[l].capture.lightCare).join(' | '));
  const say = LANGS.map((l) => [COPY[l].capture.easyTip, COPY[l].capture.lightAuto, COPY[l].capture.steps[2], COPY[l].quality.blocks.too_blurry.retakeLine, COPY[l].quality.blocks.too_dark.steps[0], COPY[l].quality.blocks.pupil_too_large.steps[0]]);
  check('the phone\'s own light is the advice everywhere (the tip, the step, a refused photo), in every language', say.every((r) => r.every((x) => LAMP.test(x))), say.flatMap((r, i) => r.filter((x) => !LAMP.test(x)).map((x) => `${LANGS[i]}: ${x}`)).join(' | '));
  check('the pair leaves room for the tip: its width counts 532 px of the window for the rest of the first screen', app.includes("calc((100vh - 532px) * 1.65)"));

  // the tips agree with the live camera
  const left: string[] = [];
  for (const l of LANGS) {
    setCopyLang(l);
    for (const [k, b] of Object.entries({ ...T.quality.blocks, other: T.quality.blockedOther })) {
      const h = renderToStaticMarkup(createElement(RetakeGuide, { block: b, live: true }));
      if (ZOOM_WORDS.test(h.replace(/<[^>]+>/g, ' '))) left.push(`${l} ${k}`);
      if (b.steps.filter((s) => ZOOM_WORDS.test(s)).length > 1) left.push(`${l} ${k}: two steps would be the same line`);
    }
  }
  setCopyLang('en');
  check('where the live camera takes the next photo no retake step says 2x or 10 cm, in any language', left.length === 0, left.join(', '));
  const own = renderToStaticMarkup(createElement(RetakeGuide, { block: COPY.lt.quality.blocks.too_blurry }));
  check('for the phone\'s own camera the steps keep 2x and 10 cm', own.includes('2x priartinimu, maždaug 10 cm'));

  // the result screen
  const rv = read('src/try/ResultView.tsx');
  const body = rv.slice(rv.indexOf('      {artwork}\n'));
  const at = ['{artwork}', '{p.purchase}', '{styles}', '{wall}', '{beforeAfter}', '{more}', 'data-testid="result-end"', '{p.voucher}', '<FeedbackBox where="result"', 'onClick={p.onStartOver}'].map((x) => body.indexOf(x));
  check('the result screen: the artwork, the price and the pay button, the styles, the wall, the before and after, the words and the second eye, the voucher, the feedback', at.every((x, i) => x >= 0 && (!i || x > at[i - 1])), at.join());
  const buy = read('src/try/BuyCard.tsx');
  const bar = buy.slice(buy.indexOf('const PayBar'), buy.indexOf('/** Why an artwork with the AI-generated'));
  check('the pay bar is the card\'s own button: rendered once, by the card that can be bought, with the card\'s legal line; what stops the card\'s button brings the customer to the card; away over the end of the screen and while something is typed',
    (buy.match(/<PayBar /g) ?? []).length === 1 && buy.indexOf('<PayBar ') > buy.indexOf('data-testid="buy-card"') && buy.includes('toCard={blockedBy !== null}') && bar.includes('{p.legal}') && bar.includes('[data-testid=result-end]')
      && bar.includes('(p.toCard ? go(card()) : p.onBuy())') && bar.includes('{out && !typing && createPortal(') && buy.includes('INAPP_BOTTOM') && buy.includes('env(safe-area-inset-bottom)'));
  check('the wall shows the customer\'s own preview only: a square artwork of their own eyes, where prints are sold', rv.includes('const wall = p.printsHere && shown && !samples && !soonSelected && !noPreview && expected.w === expected.h ?'));
  const gift = read('src/gift/GiftApp.tsx');
  check('/gift leads with the artwork and its photo, keeps the three steps, and offers the way to try it first', gift.indexOf('data-testid="gift-hero"') > 0 && gift.indexOf('data-testid="gift-hero"') < gift.indexOf('data-testid="gift-flow"')
    && gift.includes('<a data-testid="gift-try" href={withMarket(`/try?lang=${lang}`)}'));
  return out;
}
