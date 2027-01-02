// The advice pages and what search engines are told (2027-01-01, the owner: "daryk" on the SEO work): src/guides/guides.json with scripts/lib/guides.mjs, the
// footer's links (src/landing/guides.ts), public/sitemap.xml, the IndexNow key. Loaded through Vite's module runner by scripts/run_ts_tests.mjs; returns its results.
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { guidesOf } from '../../src/landing/guides';
import { LANGS, langQuery } from '../../src/shared/lang';
// @ts-expect-error a script of the build, without types
import { guideTexts, readGuides, renderGuide } from '../../scripts/lib/guides.mjs';

type Row = [string, boolean, string?];
interface Guide { key: string; lang: 'en' | 'lt'; slug: string; title: string; description: string; h1: string; updated: string; blocks: Record<string, unknown>[] }
const ORIGIN = 'https://snapeyes.com';
const TOKENS = { black: 'P-BLACK', art: 'P-ART', two: 'P-TWO', further: 'P-MORE', max: 8, giftMin: 'G-MIN', giftMax: 'G-MAX' };

export function run(): Row[] {
  const out: Row[] = [];
  const ok = (name: string, pass: boolean, detail?: string) => out.push([name, pass, detail]);
  const guides: Guide[] = readGuides('.');
  const keys = [...new Set(guides.map((g) => g.key))];
  ok('guides: every page is in both languages, once', keys.length === 3 && keys.every((k) => guides.filter((g) => g.key === k).map((g) => g.lang).sort().join() === 'en,lt'));
  ok('guides: the addresses are short, plain and used once', new Set(guides.map((g) => g.slug)).size === guides.length && guides.every((g) => /^[a-z]+(-[a-z]+)+$/.test(g.slug)));
  ok('guides: no address is a page of the site', guides.every((g) => !existsSync(`${g.slug}.html`) && !existsSync(`public/${g.slug}`)));
  for (const lang of LANGS) {
    const mine = guides.filter((g) => g.lang === lang).map((g) => `/${g.slug}`);
    const links = guidesOf(lang);
    ok(`guides: the footer of ${lang} links to its own pages`, links.map((l) => l.href).join() === mine.join() && links.every((l) => l.label.length > 5 && l.label.length < 34), links.map((l) => l.href).join());
  }
  const titles = [...guides.map((g) => [g.slug, g.title, g.description] as const), ...LANGS.map((l) => { const m = JSON.parse(readFileSync(`src/landing/copy/${l}.json`, 'utf8').replace(/^\uFEFF/, '')).meta; return [`landing ${l}`, m.title, m.description] as const; })];
  for (const [id, t, d] of titles) ok(`search: title and description of ${id} fit a result`, t.length <= 65 && t.endsWith(' | SnapEyes') && d.length >= 110 && d.length <= 160, `${t.length} and ${d.length} letters`);
  ok('search: every title and every description is used once', new Set(titles.map((t) => t[1])).size === titles.length && new Set(titles.map((t) => t[2])).size === titles.length);

  const slugs = new Set(guides.map((g) => `/${g.slug}`));
  for (const g of guides) {
    const html: string = renderGuide(g, guides, TOKENS);
    const other = guides.find((x) => x.key === g.key && x.lang !== g.lang)!;
    const en = g.lang === 'en' ? g : other;
    ok(`${g.slug}: one h1, its language, its own address`, (html.match(/<h1/g) ?? []).length === 1 && html.includes(`<html lang="${g.lang}"`) && html.includes(`<link rel="canonical" href="${ORIGIN}/${g.slug}" />`));
    ok(`${g.slug}: names its pair and the English page as the default`, html.includes(`hreflang="${g.lang}" href="${ORIGIN}/${g.slug}"`) && html.includes(`hreflang="${other.lang}" href="${ORIGIN}/${other.slug}"`) && html.includes(`hreflang="x-default" href="${ORIGIN}/${en.slug}"`));
    ok(`${g.slug}: no figure left open, no mark left over`, !/\{\w+\}/.test(html.replace(/<(script|style)[\s\S]*?<\/\1>/g, '')) && !/\*\*|\]\(/.test(html));
    ok(`${g.slug}: may be indexed`, !/noindex/.test(html));
    const links = [...html.matchAll(/<a [^>]*href="(\/[^"]*)"/g)].map((m) => m[1]);
    const bad = links.filter((h) => !slugs.has(h) && !/^\/(?:\?lang=lt|(?:try|gift|privacy|terms|imprint)\?lang=(?:en|lt))?$/.test(h));
    ok(`${g.slug}: every link is a page of the site, in the page's language`, bad.length === 0 && links.some((h) => h === `/try?lang=${g.lang}`) && links.filter((h) => h.includes('?lang=')).every((h) => h.endsWith(`lang=${g.lang}`)), bad.join());
    const pics = [...html.matchAll(/(?:src|poster)="(\/assets\/[^"]+)"/g)].map((m) => m[1]);
    ok(`${g.slug}: its pictures and its film are in the site`, pics.length >= 2 && pics.every((p) => existsSync(`public${p}`)), pics.filter((p) => !existsSync(`public${p}`)).join());
    ok(`${g.slug}: every picture has a text for those who do not see it`, [...html.matchAll(/<img [^>]*alt="([^"]*)"/g)].every((m) => m[1].length > 5));
    const ld = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)].map((m) => JSON.parse(m[1]));
    ok(`${g.slug}: its data blocks can be read and claim no rating`, ld[0]['@type'] === 'Article' && ld[1]['@type'] === 'BreadcrumbList' && ld.length === (g.key === 'photo' ? 3 : 2) && !/"(?:aggregateRating|review)"/.test(JSON.stringify(ld)));
    ok(`${g.slug}: says enough to be worth reading`, guideTexts(g).map((t: [string, string]) => t[1]).join(' ').split(/\s+/).length > 330);
  }
  let threw = '';
  try { renderGuide(guides[0], guides, { ...TOKENS, black: undefined }); } catch (e) { threw = String(e); }
  ok('guides: a figure the build does not give stops it', threw.includes('{black}'));

  const map = readFileSync('public/sitemap.xml', 'utf8');
  const locs = [...map.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
  const want = [...LANGS.map((l) => `${ORIGIN}/${langQuery(l)}`), ...guides.map((g) => `${ORIGIN}/${g.slug}`)];
  ok('sitemap: the nine landings and the advice pages, nothing else', [...locs].sort().join() === [...want].sort().join(), `${locs.length} addresses`);
  ok('sitemap: every address has a day and its language versions', (map.match(/<lastmod>20\d\d-\d\d-\d\d<\/lastmod>/g) ?? []).length === locs.length && (map.match(/hreflang="x-default"/g) ?? []).length === locs.length);
  const key = /const KEY = '([0-9a-f]{32})'/.exec(readFileSync('scripts/indexnow.mjs', 'utf8'))?.[1] ?? '';
  ok('IndexNow: the key file is the one the script names', !!key && readdirSync('public').includes(`${key}.txt`) && readFileSync(`public/${key}.txt`, 'utf8') === key);
  const head = readFileSync('index.html', 'utf8');
  ok('the proofs of the site\'s owner stay in the head', /<meta name="google-site-verification" content="[^"]{20,}"/.test(head) && /<meta name="msvalidate\.01" content="[0-9A-F]{32}"/.test(head));
  return out;
}
