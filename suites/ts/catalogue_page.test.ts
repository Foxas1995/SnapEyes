// WP12: the run-time catalogue as a page reads it (src/shared/catalogue.ts) and the landing page's pricing copy that takes its list of styles and its number of eyes
// from it: GET /api/checkout's styles and orderable_max_eyes are read, an older answer or a bad one keeps the build's fallback, the tokens {max} and {styles} are filled,
// a style the server holds at preview is not listed, and the pricing rows of the four languages carry the tokens and no written number or list.
// 2026-11-13: eight languages (Finnish, Estonian and Latvian came; Croatian, of 2026-10-28, was never added here): the landing checks and the AI-made material
// sentence are held for all eight, with each language's own words in the patterns.
// Loaded through Vite's module runner by scripts/run_ts_tests.mjs; returns its results, prints nothing.
import { fallbackCatalogue, fillTokens, fromOneEye, liveFor, oneEyeRows, ordersOpen, readCatalogue, severalMax } from '../../src/shared/catalogue';
import en from '../../src/landing/copy/en.json';
import de from '../../src/landing/copy/de.json';
import lt from '../../src/landing/copy/lt.json';
import hu from '../../src/landing/copy/hu.json';
import hr from '../../src/landing/copy/hr.json';
import fi from '../../src/landing/copy/fi.json';
import et from '../../src/landing/copy/et.json';
import lv from '../../src/landing/copy/lv.json';
import fr from '../../src/landing/copy/fr.json';
import { GALLERY } from '../../src/landing/assets.data';
import { TILE_STYLE } from '../../src/landing/tileStyle';
import { landingPrices } from '../../src/landing/priceText';
import { priceList } from '../../src/shared/markets';
import { AI_MATERIAL, AI_MATERIAL_PUBLISHED, aiBlocks, aiSentence } from '../../src/shared/aiMaterial';
import { LEGAL_UPDATED } from '../../src/shared/legal';
import { LANGS } from '../../src/shared/lang';
import { STYLES, styleName, classStyle, EFFECTIVE_DEFAULT, buildStage, ceilingStage, landingStyles } from '../../src/shared/styles';

type R = Array<[string, boolean, string?]>;

export async function run(): Promise<R> {
  const out: R = [];
  const check = (name: string, ok: boolean, detail = '') => out.push([name, ok, detail]);
  const DASH = new RegExp('[' + String.fromCharCode(0x2012, 0x2013, 0x2014, 0x2015) + ']');

  const fb = fallbackCatalogue();
  // WP18: the fallback was "the build's ceilings" (while the legacy styles were live: eight eyes and five art styles). Since the cutover it is the build's reading of the
  // stages with the registry's EFFECTIVE_DEFAULT: the ceilings of the v3 styles are live but held at preview until the owner's tick, the legacy ids are retired, so a page that
  // cannot reach the server promises nothing: no maximum, no list, no id.
  check('the fallback is the build\'s reading of the stages (the ceilings held at the registry\'s effective default): since the cutover nothing is orderable, so no eyes, no art styles, no id',
    fb.max === 0 && fb.styles.length === 0 && fb.one.length === 0 && fb.eyes.length === 0 && EFFECTIVE_DEFAULT === 'preview', JSON.stringify(fb));
  check('buildStage is the ceiling held at the effective default for a style of the v3 engine, never for a retired one: the twelve singles (live ceilings since 2026-10-27, the light family too, Spiral Galaxy since 2026-10-30) and the Trio are live ceilings and preview here, Elements stays lab, a legacy id is retired',
    buildStage('solo.clean', 1) === 'preview' && buildStage('grp.collision', 3) === 'preview' && buildStage('solo.elements', 1) === 'lab' && buildStage('studio_black', 1) === 'retired' && buildStage('solo.clean', 2) === null
    && ceilingStage('solo.clean', 1) === 'live' && landingStyles().map((s) => s.id).join() === 'solo.powder,solo.universe,solo.splash,solo.radiance,solo.clean,solo.supernova,solo.nebula,solo.sparks,solo.halo,solo.aurora,solo.echo,solo.galaxy', landingStyles().map((s) => s.id).join());

  const info = (styles: unknown, max: unknown) => ({ ok: true, open: true, styles, orderable_max_eyes: max });
  const live = (id: string, name: string, stages: Record<string, string>) => ({ id, name, slug: id, group: 'solo', eyes: [1, 8], stages });
  const ids = Object.keys(STYLES);
  const gold = ids.find((id) => STYLES[id].legacy === 0 && STYLES[id].price_class === 'art' && STYLES[id].tile_order > 0 && STYLES[id].eyes[0] === 1)!;
  const clean = ids.find((id) => STYLES[id].price_class === 'black' && STYLES[id].legacy === 0 && STYLES[id].stage !== 'planned')!;
  const goldName = STYLES[gold].name;
  const rc = readCatalogue(info([live(gold, goldName, { '1': 'live' }), live(clean, STYLES[clean].name, { '1': 'live' })], 3));
  check('a catalogue of the server: the number of eyes is its orderable_max_eyes, the list holds the styles of the ART class that are live for one eye (the black class is named by its own row)',
    !!rc && rc.max === 3 && rc.styles.join() === goldName, JSON.stringify(rc));
  const rp = readCatalogue(info([live(gold, goldName, { '1': 'preview' })], 0));
  check('a style the server holds at preview is not in the list (the page shows it as Soon), and nothing orderable is a maximum of 0', !!rp && rp.styles.length === 0 && rp.max === 0, JSON.stringify(rp));
  check('an answer without a catalogue (an older server), with a maximum outside 0 to 8 or of the wrong kind, or that is not an object keeps the fallback (null)',
    readCatalogue({ ok: true }) === null && readCatalogue(info([], 9)) === null && readCatalogue(info([], '3')) === null && readCatalogue(info({}, 3)) === null
    && readCatalogue(null) === null && readCatalogue('x') === null, '');
  const rn = readCatalogue(info([{ id: gold, stages: { '1': 'live' } }, { id: 'unknown.id', stages: { '1': 'live' } }, { id: gold }, 7, null], 2));
  check('malformed entries are skipped, a style without a name takes the registry\'s, an id the registry does not know is not listed', !!rn && rn.styles.join() === goldName && rn.max === 2, JSON.stringify(rn));

  // WP18 review: the landing says "open" and prints a price only where a style can be bought NOW (ordering that takes orders while the owner has ticked nothing sells nothing)
  const none = readCatalogue(info([live(gold, goldName, { '1': 'preview' }), live(clean, STYLES[clean].name, { '1': 'preview' })], 0))!;
  const oneClean = readCatalogue(info([live(clean, STYLES[clean].name, { '1': 'live' }), live(gold, goldName, { '1': 'preview' })], 1))!;
  const oneGold = readCatalogue(info([live(clean, STYLES[clean].name, { '1': 'preview' }), live(gold, goldName, { '1': 'live' })], 1))!;
  const trio = readCatalogue(info([live(gold, goldName, { '1': 'preview', '3': 'live' })], 3))!;
  check('ordersOpen: a deployment that takes orders is "open" for a page only with a style that can be ordered now: no tick (the cutover state, the fallback, a bad answer) is closed, one style is open, a closed deployment stays closed',
    ordersOpen(true, none) === false && ordersOpen(true, fb) === false && ordersOpen(true, { max: 0, styles: [], one: [], eyes: [] }) === false && ordersOpen(true, oneClean) === true && ordersOpen(true, oneGold) === true
    && ordersOpen(true, trio) === true && ordersOpen(false, oneClean) === false && ordersOpen(false, none) === false, JSON.stringify({ none, fb, oneClean }));
  const eur = (id: string) => (STYLES[id].price_class === 'black' ? 3000 : 5000);
  check('fromOneEye: the lowest price among the styles orderable for one eye now (the black class and the art class differ), none when nothing is, a bad price is ignored; never the price of a style that cannot be bought',
    fromOneEye(none, eur) === null && fromOneEye(trio, eur) === null && fromOneEye(oneGold, eur) === eur(gold) && fromOneEye(oneClean, eur) === eur(clean)
    && fromOneEye({ max: 1, styles: [], one: [gold, clean], eyes: [1] }, eur) === Math.min(eur(gold), eur(clean)) && fromOneEye({ max: 1, styles: [], one: [gold, clean], eyes: [1] }, (id) => (id === gold ? NaN : 7)) === 7
    && fromOneEye({ max: 1, styles: [], one: [gold], eyes: [1] }, () => 0) === null, JSON.stringify([fromOneEye(oneGold, eur), eur(gold), eur(clean)]));
  const rowsNone = oneEyeRows(none, classStyle('black'));
  const rowsClean = oneEyeRows(oneClean, classStyle('black'));
  const rowsGold = oneEyeRows(oneGold, classStyle('black'));
  check('oneEyeRows: the one-eye card prints the black class row only while Clean Iris can be ordered and the "any other style" row only while an art style can: nothing ticked prints no row, Clean Iris alone only the black row, an art style alone only the art row',
    !rowsNone.black && !rowsNone.art && rowsClean.black && !rowsClean.art && !rowsGold.black && rowsGold.art, JSON.stringify([rowsNone, rowsClean, rowsGold]));

  // the counts of eyes: read from the stages of every style, so that a price is printed only for a count some style can be ordered for (the several-eyes card, the Trio alone)
  const ladder = readCatalogue(info([live(gold, goldName, { '1': 'preview', '2': 'live', '3': 'live', '4': 'live', '5': 'preview' }), live(clean, STYLES[clean].name, { '1': 'live' })], 4))!;
  const gap = readCatalogue(info([live(gold, goldName, { '2': 'live', '3': 'preview', '4': 'live' })], 4))!;
  check('the catalogue lists the counts of eyes some style can be ordered for now (ascending, from every style): the fallback none, nothing ticked none, Clean Iris alone [1], the Trio alone [3], a ladder of several styles their union',
    fb.eyes.length === 0 && none.eyes.length === 0 && oneClean.eyes.join() === '1' && trio.eyes.join() === '3' && ladder.eyes.join() === '1,2,3,4' && gap.eyes.join() === '2,4', JSON.stringify([none.eyes, oneClean.eyes, trio.eyes, ladder.eyes, gap.eyes]));
  check('severalMax: the ladder of the several-eyes card runs from two eyes up to the count whose every smaller count can be ordered too, and is 0 when two eyes cannot: the Trio alone (three eyes, no pair) and one eye alone are 0 (free preview now, no price for two eyes), two to four is 4, a gap stops it',
    severalMax(none) === 0 && severalMax(oneClean) === 0 && severalMax(trio) === 0 && severalMax(ladder) === 4 && severalMax(gap) === 2 && severalMax({ max: 8, styles: [], one: [], eyes: [2, 3, 4, 5, 6, 7, 8] }) === 8
    && severalMax({ max: 2, styles: [], one: [], eyes: [2] }) === 2 && severalMax({ max: 0, styles: [], one: [], eyes: [] }) === 0, JSON.stringify([severalMax(trio), severalMax(ladder), severalMax(gap)]));

  const cat = { max: 3, styles: ['Powder Burst', 'Splash'], one: [], eyes: [1, 2, 3] };
  check('fillTokens fills {max} and {styles} (a comma list), every occurrence, and never prints 0 for a number of eyes',
    fillTokens('Two to {max} eyes: {styles}; {styles}', cat) === 'Two to 3 eyes: Powder Burst, Splash; Powder Burst, Splash' && fillTokens('{max}', { max: 0, styles: [], one: [], eyes: [] }) === '1'
    && fillTokens('nothing to fill', cat) === 'nothing to fill', fillTokens('Two to {max} eyes: {styles}', cat));

  check('the black price class is named by its one style from the registry (the row of the landing and the terms)', styleName(classStyle('black')).length > 0 && STYLES[classStyle('black')].price_class === 'black', classStyle('black'));
  // the new landing (src/landing/copy/<lang>.json, merged with the registry): its pricing rows take the list of art styles and the number of eyes from the run-time tokens
  const LANDING = { en, de, lt, hu, hr, fi, et, lv, fr };
  check('the landing checks below run for every language of the site (eight since 2026-11-13, nine with French since 2026-12-31)', LANGS.length === 9 && LANGS.every((l) => l in LANDING) && Object.keys(LANDING).length === LANGS.length, LANGS.join());
  for (const lang of ['en', 'de', 'lt', 'hu', 'hr', 'fi', 'et', 'lv', 'fr'] as const) {
    const p = LANDING[lang].pricing;
    check(`landing pricing (${lang}): the art row's note is the token {styles}, the several-eyes row holds {max}, the soon sentence exists, no written list and no old class label`,
      p.rows.art.b.startsWith('{styles}') && p.rows.more.b.includes('{max}') && p.severalSoon.length > 20
      && !/Studio Black|Couple Duo|Celestial|Deep Nebula/.test(JSON.stringify(p)) && !DASH.test(JSON.stringify(p)), JSON.stringify(p.rows).slice(0, 300));
    // 2026-10-22: the notice is the ONE soon sentence above the closed price list ("Ordering opens soon.", 20 characters in English), so it is held to being a sentence
    // of its own (12 characters or more), no longer to the two sentences it had (more than 20)
    check(`landing pricing (${lang}): the several-eyes row prints the maximum it is given ({max}), no written number of eyes, and the notice promises no price (no "planned prices" sentence)`,
      !/\d/.test(p.rows.more.b.replace(/\{[a-zA-Z0-9]+\}/g, '')) && p.notice.length >= 12 && !/\d/.test(p.notice) && !/planned|geplant|planuoj|tervezett|planiran|suunnitel|kavandat|plaanit|plānot/i.test(p.notice), `${p.rows.more.b} | ${p.notice}`);
    const all = JSON.stringify(LANDING[lang]);
    check(`the landing page (${lang}) states no number of styles ("six styles", "6 styles") and names no style it cannot sell in its head lines`,
      !/(\b(six|sechs|šeši|hat)\b|\b6\b)\s+(styles?|stile[ns]?|stili\w*|stíl\w*)/i.test(all) && !/in six|in allen sechs|visais šešiais|mind a hat/i.test(all)
      // Croatian, Finnish, Estonian and Latvian: the same two rules in their words (\b does not see their letters, so the number stands after a space, a quote or a bracket)
      && !/(^|[\s"(])(šest|kuusi|kuuden|kuus|kuue|seši|sešu|sešiem|6)\s+(stil\p{L}*|tyyli\p{L}*|stiili\p{L}*)/iu.test(all) && !/u svih šest|kaikissa kuudessa|kõigis kuues|visos sešos/i.test(all), '');
  }

  // the gallery's tiles and the run-time catalogue (src/landing/tileStyle.ts, src/landing/StyleTile.tsx): a tile carries a price only when its style is LIVE for its number of eyes
  const tiles = [...GALLERY.one, ...GALLERY.two, ...GALLERY.family];
  check('every tile of the style gallery has a row of the tile table and every row has a tile (the build check item 15 says the same about the registry)',
    tiles.length === Object.keys(TILE_STYLE).length && tiles.every((t) => TILE_STYLE[t.id] && STYLES[TILE_STYLE[t.id].id]), tiles.map((t) => t.id).join());
  const trioLive = readCatalogue(info([live('grp.collision', 'Family Colours', { '3': 'live', '4': 'preview' }), live('solo.clean', STYLES['solo.clean'].name, { '1': 'live' })], 3))!;
  check('liveFor: a style is for sale for exactly the counts the server lists as live (the Trio is live at three eyes and only there), unknown ids and counts are not',
    liveFor(trioLive, 'grp.collision', 3) && !liveFor(trioLive, 'grp.collision', 4) && !liveFor(trioLive, 'grp.collision', 2) && liveFor(trioLive, 'solo.clean', 1)
    && !liveFor(trioLive, 'solo.powder', 1) && !liveFor(trioLive, 'nope', 1) && !liveFor(fallbackCatalogue(), 'solo.clean', 1) && !liveFor({ max: 0, styles: [], one: [], eyes: [] } as never, 'solo.clean', 1),
    JSON.stringify(trioLive.by));
  const forSale = (cat: typeof trioLive) => tiles.filter((t) => liveFor(cat, TILE_STYLE[t.id].id, TILE_STYLE[t.id].eyes)).map((t) => t.id).join();
  check('the tiles for sale: with the Trio and Clean Iris live only the Clean Iris tile and the Trio tile are, every other tile (all five pairs, the four other families, five singles) is Soon',
    forSale(trioLive) === 'clean,fam_trio' && forSale(fallbackCatalogue()) === '', forSale(trioLive));
  const ladderList = priceList('eu');
  const lp = landingPrices(ladderList, 'eu', 'en');
  check('landingPrices of / fromOf: the price of a style is by its price class, "from" is the lowest of the styles given and none at all for none',
    lp.of('solo.clean', 1) === lp.black && lp.of('solo.powder', 1) === lp.art && lp.of('grp.collision', 3) === lp.eyes(3) && lp.fromOf([]) === null
    && lp.fromOf(['solo.powder']) === lp.art && lp.fromOf(['solo.clean', 'solo.powder']) === lp.from && lp.eyes(1, 'black') === lp.black && lp.eyes(1, 'art') === lp.art, JSON.stringify([lp.black, lp.art, lp.from]));

  // WP18: published by the cutover: every language gives one block and a sentence that ends with it
  check('the AI-made material sentence is written in every language (four at WP18, Croatian since 2026-10-28, Finnish, Estonian and Latvian since 2026-11-13: eight) and PUBLISHED by the cutover (WP18): one block and the sentence for the end of a line, in every language',
    Object.keys(AI_MATERIAL).sort().join() === [...LANGS].sort().join() && new Set(Object.values(AI_MATERIAL)).size === 9 && ['en', 'de', 'lt', 'hu', 'hr', 'fi', 'et', 'lv', 'fr'].every((l) => typeof (AI_MATERIAL as Record<string, string>)[l] === 'string' && (AI_MATERIAL as Record<string, string>)[l].length > 150
      && aiBlocks(l as 'en').length === 1 && aiBlocks(l as 'en')[0] === (AI_MATERIAL as Record<string, string>)[l] && aiSentence(l as 'en') === ` ${(AI_MATERIAL as Record<string, string>)[l]}`)
    && AI_MATERIAL_PUBLISHED === true && !DASH.test(JSON.stringify(AI_MATERIAL)), '');
  check('one LEGAL_UPDATED moved with this work (2027-01-02, a print can be ordered together with the artwork; 2026-12-31, the French texts of the EU edition, French among the contract languages; 2026-12-25, the camera, the price on screen and the voucher button among the counted steps in the privacy policy; 2026-12-02, the e-mail before the result on the Lithuanian page in the privacy policy; 2026-11-26, the privacy policy says the free previews are kept up to 30 days, the owner\'s decision; 2026-11-25, the privacy policy says the site uses the Meta pixel and reports payments to Meta, the owner\'s decision; 2026-11-24, the list of prints and prices in the terms: the acrylic block joins it, the canvas has a new price; it was 2026-11-21 when a print came to be ordered from the order page after the artwork is delivered: the print paragraphs of the terms, the withdrawal page and the privacy policy, 2026-11-13 for the Finnish, Estonian and Latvian texts of the EU edition, 2026-11-11 for the privacy paragraph of the daily ceiling of free previews, 2026-10-28 for the Croatian texts of the EU edition, 2026-10-20 for the privacy paragraphs of the anonymous counter, 2026-10-06 at WP18, the AI-made material sentence, and 2026-10-05 at WP12)', LEGAL_UPDATED === '2027-01-02', LEGAL_UPDATED);
  return out;
}
