// The advice pages (src/guides/guides.json): how to photograph an iris, an artwork for a couple, an artwork as a gift, in English and Lithuanian. The build
// (vite.config.ts langPages) writes each to dist/<slug>.html and vercel.json's cleanUrls serves it at /<slug>.
//
// Plain HTML with the site's fonts and colours: no framework, no stylesheet of the site, one line of script (where the visit came from, below). They are for
// people who search for the subject and for the robots of search engines and AI search, which mostly read a page without running it.
// RULES: every figure of ours is a token filled in by the build from the price ladder and the voucher amounts ({black}, {two}, {giftMin}...), no price is
// written in the texts; every text goes through scripts/check_texts.mjs; the facts are the site's own (no rating, no customer count, no visitor's photo).
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { SITE_ORIGIN, esc } from './langheads.mjs';

export const readGuides = (root) => JSON.parse(readFileSync(join(root, 'src/guides/guides.json'), 'utf8').replace(/^\uFEFF/, ''));
export const guideUrl = (g) => `${SITE_ORIGIN}/${g.slug}`;
/** Every text of a page, as [path, text]: what check_texts.mjs lints. */
export function guideTexts(g) {
  const out = [];
  const walk = (o, p) => {
    if (typeof o === 'string') out.push([p, o]);
    else if (Array.isArray(o)) o.forEach((v, i) => walk(v, `${p}.${i}`));
    else if (o && typeof o === 'object') for (const [k, v] of Object.entries(o)) if (!['img', 'video'].includes(k)) walk(v, `${p}.${k}`);
  };
  for (const k of ['title', 'description', 'h1', 'lead', 'blocks', 'cta']) walk(g[k], `${g.slug}.${k}`);
  return out;
}

const WORDS = {
  en: { home: 'SnapEyes', more: 'Read next', updated: 'Updated', by: 'SnapEyes is operated by MB "Portretizuokis", Kaunas, Lithuania.', legal: [['privacy', 'Privacy policy'], ['terms', 'Terms of sale'], ['imprint', 'Legal notice']], other: 'Lietuviškai', start: 'Home page' },
  lt: { home: 'SnapEyes', more: 'Skaitykite toliau', updated: 'Atnaujinta', by: '„SnapEyes“ valdo MB „Portretizuokis“, Kaunas.', legal: [['privacy', 'Privatumo politika'], ['terms', 'Pardavimo sąlygos'], ['imprint', 'Rekvizitai']], other: 'In English', start: 'Pradinis puslapis' },
};
const PLACES = { en: 'en_GB', lt: 'lt_LT' };

/** **bold** and [text](/address) of a text, the rest escaped. */
const rich = (s) => esc(s).replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/\[([^\]]+)\]\((\/[^)\s]*)\)/g, '<a href="$2">$1</a>');

const CSS = `
@font-face{font-family:Cinzel;src:url('/assets/atelier/fonts/cinzel-var.woff2') format('woff2');font-weight:400 900;font-display:swap}
@font-face{font-family:'Plus Jakarta Sans';src:url('/assets/atelier/fonts/plus-jakarta-sans-var.woff2') format('woff2');font-weight:200 800;font-display:swap}
:root{--gold:#c49a59;--line:rgb(196 154 89/.28);--metal:linear-gradient(115deg,#f4e0a0 0%,#e0bd77 42%,#cba05d 74%,#b98d50 100%)}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:#07090e;color:#c9cedb;font:17px/1.65 'Plus Jakarta Sans',system-ui,sans-serif}
header,main,footer{max-width:760px;margin:0 auto;padding:0 20px}header{display:flex;justify-content:space-between;align-items:center;gap:16px;padding-top:20px;padding-bottom:12px}
header img{display:block;height:64px;width:auto}a{color:#e0bd77;text-underline-offset:3px}a:focus-visible{outline:2px solid #e0bd77;outline-offset:3px;border-radius:4px}
h1,h2{font-family:Cinzel,serif;font-weight:600;color:#fff;text-wrap:balance}h1{font-size:clamp(29px,7vw,44px);line-height:1.15;margin:28px 0 18px}h2{font-size:clamp(22px,5vw,28px);line-height:1.25;margin:48px 0 14px}
.lead{font-size:19px;line-height:1.6;color:#eef1f8}p{margin:0 0 16px}b{color:#fff;font-weight:600}ul,ol{margin:0 0 16px;padding-left:24px}li{margin:0 0 12px}li::marker{color:var(--gold)}
figure{margin:28px 0}figure img,video{display:block;width:100%;height:auto;border-radius:14px;background:#0c0f16}.film{max-width:440px;margin:28px auto}
table{width:100%;border-collapse:collapse;margin:0 0 12px;font-size:16px;line-height:1.45}th,td{text-align:left;vertical-align:top;padding:12px 12px 12px 0;border-bottom:1px solid var(--line)}th{color:#fff;font-weight:600}td:last-child,th:last-child{padding-right:0}
.small{font-size:14px;color:#98a0b3}.cta{margin:56px 0 0;padding:30px 24px;border:1px solid var(--line);border-radius:18px;text-align:center}.cta h2{margin:0 0 10px}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:52px;padding:0 28px;border-radius:999px;background:var(--metal);color:#0e0a07;font-weight:700;text-decoration:none}.alt{display:block;margin-top:16px}
.next{margin-top:44px}.next ul{list-style:none;padding:0}footer{margin-top:56px;padding-top:24px;padding-bottom:48px;border-top:1px solid var(--line);font-size:14px;color:#98a0b3}footer nav{display:flex;flex-wrap:wrap;gap:6px 20px}footer nav a{display:inline-flex;align-items:center;min-height:44px;color:#c9cedb}
`.replace(/\n/g, '');

// where the visit came from, for the site's own anonymous counter (src/shared/counter.ts capture() on /try reads this tab's code): the page's name and the class of the search engine.
// A code the tab already holds (the visitor came through an ad or the home page) is left alone.
const SOURCE = (key) => `(function(){try{var K='snapeyes.c',s=sessionStorage;if(!s[K]){var r=(document.referrer.match(/(google|bing|duckduckgo|facebook|instagram|chatgpt|perplexity)[.]/)||[0,document.referrer?'other':'direct'])[1];s[K]='utm_source=guide&utm_medium='+r+'&utm_content=${key}'}}catch(e){}})()`;

function block(b, lang) {
  if (b.h2) return `<h2>${rich(b.h2)}</h2>`;
  if (b.p) return `<p>${rich(b.p)}</p>`;
  if (b.small) return `<p class="small">${rich(b.small)}</p>`;
  if (b.ul) return `<ul>${b.ul.map((s) => `<li>${rich(s)}</li>`).join('')}</ul>`;
  if (b.ol) return `<ol>${b.ol.map((s) => `<li>${rich(s)}</li>`).join('')}</ol>`;
  if (b.img) return `<figure><img src="/assets/guides/${b.img}.webp" width="${b.w}" height="${b.h}" alt="${esc(b.alt)}" loading="lazy" decoding="async" /></figure>`;
  if (b.video) return `<figure class="film"><video controls muted playsinline preload="none" width="720" height="720" poster="/assets/howto/${b.video}.jpg" aria-label="${esc(b.alt)}"><source src="/assets/howto/${b.video}.mp4" type="video/mp4" /></video></figure>`;
  if (b.table) return `<table><thead><tr>${b.table.head.map((s) => `<th scope="col">${rich(s)}</th>`).join('')}</tr></thead><tbody>${b.table.rows.map((r) => `<tr>${r.map((s) => `<td>${rich(s)}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  throw new Error(`guides: an unknown block in ${lang}: ${JSON.stringify(b).slice(0, 80)}`);
}

/** One page's HTML. all: every page (for the links between them and the other language's address); tokens: the figures the texts name. */
export function renderGuide(guide, all, tokens) {
  const g = JSON.parse(JSON.stringify(guide).replace(/\{([a-zA-Z]+)\}/g, (_, k) => {
    if (tokens[k] === undefined) throw new Error(`guides: ${guide.slug} asks for {${k}}, which the build does not give`);
    return JSON.stringify(String(tokens[k])).slice(1, -1);
  }));
  const w = WORDS[g.lang];
  const url = guideUrl(g);
  const home = g.lang === 'en' ? '/' : `/?lang=${g.lang}`;
  const pair = all.filter((x) => x.key === g.key);
  const other = pair.find((x) => x.lang !== g.lang);
  const next = all.filter((x) => x.lang === g.lang && x.key !== g.key);
  const firstImg = g.blocks.find((b) => b.img);
  const film = g.blocks.find((b) => b.video);
  const image = film ? `${SITE_ORIGIN}/assets/howto/${film.video}.jpg` : `${SITE_ORIGIN}/assets/guides/${firstImg.img}.webp`;
  const org = { '@type': 'Organization', name: 'SnapEyes', url: `${SITE_ORIGIN}/`, logo: `${SITE_ORIGIN}/icon-512.png` };
  const data = [
    { '@context': 'https://schema.org', '@type': 'Article', headline: g.h1, description: g.description, inLanguage: g.lang, image, mainEntityOfPage: url, datePublished: g.updated, dateModified: g.updated, author: org, publisher: org },
    { '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: [{ '@type': 'ListItem', position: 1, name: 'SnapEyes', item: `${SITE_ORIGIN}${home}` }, { '@type': 'ListItem', position: 2, name: g.h1, item: url }] },
    ...(film ? [{ '@context': 'https://schema.org', '@type': 'VideoObject', name: g.h1, description: film.alt, thumbnailUrl: image, uploadDate: `${g.updated}T12:00:00+02:00`, duration: 'PT19S', contentUrl: `${SITE_ORIGIN}/assets/howto/${film.video}.mp4`, inLanguage: g.lang }] : []),
  ];
  const ld = data.map((d) => `<script type="application/ld+json">${JSON.stringify(d).replace(/</g, '\\u003c')}</script>`).join('\n    ');
  return `<!doctype html>
<html lang="${g.lang}">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
    <meta name="color-scheme" content="dark" />
    <meta name="theme-color" content="#07090e" />
    <title>${esc(g.title)}</title>
    <meta name="description" content="${esc(g.description)}" />
    <link rel="canonical" href="${url}" />
    ${pair.map((x) => `<link rel="alternate" hreflang="${x.lang}" href="${guideUrl(x)}" />`).join('\n    ')}
    <link rel="alternate" hreflang="x-default" href="${guideUrl(pair.find((x) => x.lang === 'en'))}" />
    <meta property="og:type" content="article" />
    <meta property="og:site_name" content="SnapEyes" />
    <meta property="og:url" content="${url}" />
    <meta property="og:locale" content="${PLACES[g.lang]}" />
    <meta property="og:title" content="${esc(g.title)}" />
    <meta property="og:description" content="${esc(g.description)}" />
    <meta property="og:image" content="${image}" />
    <meta name="twitter:card" content="summary_large_image" />
    <link rel="icon" href="/favicon.ico" sizes="48x48" />
    <link rel="icon" href="/favicon-32.png" type="image/png" sizes="32x32" />
    <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
    <link rel="manifest" href="/manifest.webmanifest" />
    <link rel="preload" as="font" type="font/woff2" href="/assets/atelier/fonts/cinzel-var.woff2" crossorigin />
    <link rel="preload" as="font" type="font/woff2" href="/assets/atelier/fonts/plus-jakarta-sans-var.woff2" crossorigin />
    ${ld}
    <script>${SOURCE(g.key)}</script>
    <style>${CSS}</style>
  </head>
  <body>
    <header>
      <a href="${home}"><img src="/brand/logo-dark-h96.webp" srcset="/brand/logo-dark-h96.webp 1x, /brand/logo-dark-h96@2x.webp 2x" width="259" height="96" alt="SnapEyes" /></a>
      <a href="/${other.slug}" hreflang="${other.lang}" lang="${other.lang}">${w.other}</a>
    </header>
    <main>
      <h1>${rich(g.h1)}</h1>
      <p class="lead">${rich(g.lead)}</p>
      ${g.blocks.map((b) => block(b, g.lang)).join('\n      ')}
      <section class="cta">
        <h2>${rich(g.cta.h)}</h2>
        <p>${rich(g.cta.p)}</p>
        <a class="btn" href="/try?lang=${g.lang}">${rich(g.cta.b)}</a>
        ${g.cta.gift ? `<a class="alt" href="/gift?lang=${g.lang}">${rich(g.cta.gift)}</a>` : ''}
      </section>
      <nav class="next" aria-label="${esc(w.more)}">
        <h2>${w.more}</h2>
        <ul>${next.map((x) => `<li><a href="/${x.slug}">${esc(x.h1)}</a></li>`).join('')}</ul>
      </nav>
    </main>
    <footer>
      <p>${esc(w.by)} <a href="mailto:info@snapeyes.com">info@snapeyes.com</a></p>
      <p>${w.updated}: <time datetime="${g.updated}">${g.updated}</time></p>
      <nav>
        <a href="${home}">${w.start}</a>
        ${w.legal.map(([id, label]) => `<a href="/${id}?lang=${g.lang}">${esc(label)}</a>`).join('\n        ')}
      </nav>
    </footer>
  </body>
</html>
`;
}
