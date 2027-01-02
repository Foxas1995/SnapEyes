// The whole landing page as plain text, per language, for readers that do not run its script (Bing's first pass, the robots of AI search, link readers):
// until 2027-01-01 they were given the first screen in English and nothing else, in every language, so no price, no question and no style was ever read.
// vite.config.ts (langPages) loads this file through Vite's module runner and writes the result into each edition (dist/lp/<lang>.html) as <div id="static">.
//
// RULES
//   * the words are the live page's own: the copy files, the registry's style names, the price table component itself. Nothing is written here, so a reader
//     without a script is told exactly what a visitor is shown (scripts/check_langheads.mjs compares every line with the live page in Chrome);
//   * the state is the one the site sells in: ordering open, every live style, prints on sale in the default market (the answer comes in from vite.config.ts);
//   * a visitor whose browser runs scripts never sees it: the decision script marks the root "js" before the body is parsed, css/base.css hides the block and
//     src/main.tsx removes it when the live page takes over. Without a script it stands under the first screen and is the page.
import { renderToStaticMarkup } from 'react-dom/server';
import type { ReactNode } from 'react';
import en from '../copy/en.json';
import de from '../copy/de.json';
import lt from '../copy/lt.json';
import hu from '../copy/hu.json';
import hr from '../copy/hr.json';
import fi from '../copy/fi.json';
import et from '../copy/et.json';
import lv from '../copy/lv.json';
import fr from '../copy/fr.json';
import type { LandingCopy } from '../copy/types';
import { CopyContext } from '../copy/useCopy';
import { makeApi } from '../copy/makeApi';
import { faqEntries } from '../copy/index';
import { fill } from '../copy/format';
import { LangProvider } from '../lang';
import { CONTACT_EMAIL, giftUrl, tryUrl } from '../config';
import { GROUPS, tileCopy, tilesOf } from '../gallery';
import { guidesOf } from '../guides';
import { legalLinkList } from '../links';
import { OrderingContext, createOrdering, type Ask } from '../ordering';
import { PriceTable } from '../PriceTable';
import { LANGS, langQuery, type Lang } from '../../shared/lang';

const COPIES: Record<Lang, LandingCopy> = { en, de, lt, hu, hr, fi, et, lv, fr };

const askWith = (answer: unknown): Ask => async (path) =>
  new Response(JSON.stringify(path === '/api/health' ? { ok: true, stripe: true, stripe_live: true, email: true } : answer), { status: 200, headers: { 'content-type': 'application/json' } });

/** The attributes of the live components (classes, motion hooks) say nothing to a reader of text. */
const plain = (html: string) => html.replace(/\s(?:class|style|data-[\w-]+)="[^"]*"/g, '')
  // two words the page sets apart by its layout need a space once the layout is gone
  .replace(/(<\/(?:b|span|small|strong|em)>)(?=<(?:b|span|small|strong|em)[\s>])/g, '$1 ');

/** tokens: the page's own figures (src/landing/priceText.ts LandingPrices.tokens with max the most eyes one artwork can be ordered with). */
export interface StaticInput { answer: unknown; tokens: Record<Lang, Record<string, string | number>> }

export async function renderStatic({ answer, tokens }: StaticInput): Promise<Record<Lang, string>> {
  const store = createOrdering(askWith(answer), true);
  await store.start();
  if (!store.open()) throw new Error('the static text is made for a site that takes orders: the answer given says it does not');
  const max = store.sale().max;
  const out = {} as Record<Lang, string>;
  for (const lang of LANGS) {
    const c = COPIES[lang];
    const fmt = (s: string) => fill(s, c.facts, { ...tokens[lang], max });
    const wrap = (node: ReactNode) => (
      <OrderingContext.Provider value={store}>
        <LangProvider initial={lang}>
          <CopyContext.Provider value={makeApi(c, lang)}>{node}</CopyContext.Provider>
        </LangProvider>
      </OrderingContext.Provider>
    );
    const guides = guidesOf(lang);
    out[lang] = plain(renderToStaticMarkup(wrap(
      <>
        <h2>{c.how.title}</h2>
        <ol>{c.how.steps.map((s, i) => <li key={i}><b>{s.t}</b> <span>{fmt(('bOpen' in s && s.bOpen) || s.b)}</span></li>)}</ol>
        {guides.length > 0 && <ul>{guides.map((g) => <li key={g.href}><a href={g.href}>{g.label}</a></li>)}</ul>}
        <h2>{c.reveal.title}</h2>
        <p>{c.reveal.intro}</p>
        <h2>{c.styles.title}</h2>
        <p>{c.styles.legend}</p>
        {GROUPS.map((g) => (
          <section key={g}>
            <h3>{c.styles.groups[g]}</h3>
            <ul>{tilesOf(g).map((tile) => { const w = tileCopy(c, tile); return <li key={tile.id}><b>{w.n}</b> <span>{w.d}</span></li>; })}</ul>
          </section>
        ))}
        <p><b>{fmt(c.styles.comboTitle)}</b> <span>{fmt(c.styles.comboBody)}</span></p>
        <h2>{c.pricing.title}</h2>
        <p>{c.pricing.noticeOpen}</p>
        <PriceTable />
        <h3>{c.pricing.includesTitle}</h3>
        <ul>{c.pricing.includes.map((s, i) => <li key={i}>{fmt(s)}</li>)}</ul>
        <p>{c.pricing.notIncludesPrints}</p>
        <p>{c.pricing.payOpen}</p>
        <p><a href={giftUrl(lang)}>{c.pricing.gift}</a></p>
        <p>{c.pricing.footnote}</p>
        <h2>{c.wall.title}</h2>
        <p>{c.wall.intro}</p>
        <h2>{fmt(c.sizes.title)}</h2>
        <ul>{c.sizes.rungs.map((r) => <li key={r.cm}><b>{fill(c.sizes.cm, c.facts, { n: r.cm })}</b> <span>{r.t}</span> <span>{r.b}</span></li>)}</ul>
        <h2>{c.trust.title}</h2>
        <ul>{c.trust.items.map((s, i) => <li key={i}>{s}</li>)}</ul>
        <h3>{c.trust.privacyTitle}</h3>
        <ul>{c.trust.privacy.map((p, i) => <li key={i}><b>{p.t}</b> <span>{p.b}</span></li>)}</ul>
        <h2>{c.faq.title}</h2>
        {faqEntries(c, true, max, true).map((q) => <section key={q.id}><h3>{fmt(q.q)}</h3><p>{fmt(q.a)}</p></section>)}
        <h2>{c.final.title}</h2>
        <p>{c.final.body}</p>
        <p><a href={tryUrl(lang)}>{c.cta}</a></p>
        <p><span>{c.footer.operatedBy}</span> <b>{c.footer.company}</b> <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a></p>
        <nav>{legalLinkList(lang, c.footer).map((l) => <span key={l.key}><a href={l.href}>{l.label}</a> </span>)}</nav>
        <nav>{LANGS.filter((l) => l !== lang).map((l) => <span key={l}><a href={`/${langQuery(l)}`} hrefLang={l} lang={l}>{COPIES[l].langName}</a> </span>)}</nav>
      </>,
    )));
  }
  return out;
}
