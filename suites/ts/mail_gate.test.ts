// The e-mail before the result on the /try of five languages (the owner's decisions of 2026-12-02, 2026-12-31 and 2027-01-02; src/try/lead.ts, src/try/MailGate.tsx, src/try/mailCopy.ts; the server:
// api/_lib/lead.py, suite v3lead). What this holds: the address rule is the server's; it is asked for on those two pages alone, never on the US market and only
// when /api/health says leads true; what a server or network failure does (the visitor goes on); what is sent and what never is; the card's markup; the way back
// by a letter's link (the address, the eyes, the draft an order uploads); the wiring of /try. Pure page code; returns its results.
import { readFileSync } from 'node:fs';
import { createElement as h } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { MAIL_LANGS, Sender, askLater, asksHere, byLetter, emailOf, EMAIL, eyeOf, giveMail, linkOf, noteLeads, openLink, readLead, keepLead } from '../../src/try/lead';
import { GatedResult, LaterLine, MailCard, ReturnNote } from '../../src/try/MailGate';
import { MAIL as MAILS, mailWords } from '../../src/try/mailCopy';
import { staleEyes } from '../../src/try/checkout';
import { setCopyLang } from '../../src/try/copy';

const MAIL = MAILS.lt;
import type { ApiReply } from '../../src/order/api';
import type { Eye } from '../../src/try/multi';

type Row = [string, boolean, string?];
const read = (p: string) => readFileSync(new URL(`../../${p}`, import.meta.url), 'utf8');
const html = (el: Parameters<typeof renderToStaticMarkup>[0]) => renderToStaticMarkup(el);
const LANGS = ['en', 'de', 'lt', 'hu', 'hr', 'fi', 'et', 'lv', 'fr'] as const;

const reply = (data: Record<string, unknown> | null, status = 200, reason = ''): ApiReply<unknown> =>
  ({ ok: status < 400 && status > 0, status, data, reason, error: '', retry: false, retryAfter: 0 });
interface Call { path: string; body: { lead: Record<string, unknown>; lang: string; market: string } }
function fake(answer: (c: Call) => ApiReply<unknown>) {
  const calls: Call[] = [];
  const api = (async (path: string, o: { body?: unknown }) => { const c = { path, body: o.body as Call['body'] }; calls.push(c); return answer(c); }) as unknown as Parameters<typeof giveMail>[1];
  return { calls, api };
}

/** base64 of an envelope whose expiry (bytes 2 to 5) is `until` seconds: what checkout.ts sealedUntil reads. */
const sealUntil = (until: number) => Buffer.from([2, 1, (until >>> 24) & 255, (until >>> 16) & 255, (until >>> 8) & 255, until & 255, 0, 0, 0]).toString('base64');
const eye = (id: string, more: Partial<Eye> = {}): Eye => ({
  id, before: 'data:image/jpeg;base64,AA', image: 'QQ', thumb: 'data:image/jpeg;base64,AA', sealed: `seal-${id}`, sealedSizes: {}, pad: 1.12, fallback: false, usedSr: false, stored: false, glarePct: 0,
  sample: false, colourOff: false, draft: { crop: `crop-${id}`, ticket: 't', until: 0 }, ...more,
});
const ART = { src: 'x', w: 1, h: 1, layout: 'single' };

export async function run(): Promise<Row[]> {
  const out: Row[] = [];
  const check = (name: string, ok: boolean, detail = '') => out.push([name, ok, detail]);
  const g = globalThis as unknown as Record<string, unknown>;
  const kept = new Map<string, string>();
  const had = g.window;
  g.window = { sessionStorage: { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => { kept.set(k, v); } }, location: { search: '', href: 'https://snapeyes.com/try' } };
  try {
    // ---- the address
    const py = read('api/_lib/pay.py');
    const m = /_EMAIL = re\.compile\(r"(.+?)"\s*\r?\n\s*r"(.+?)"\)/.exec(py);
    check('the page takes an address by the very rule of the server (api/_lib/pay.py _EMAIL)', !!m && EMAIL.source === m[1] + m[2], `${EMAIL.source} / ${m ? m[1] + m[2] : ''}`);
    check('... trimmed, nothing else corrected, no other text', emailOf('  Ona.P@Example.lt ') === 'Ona.P@Example.lt' && ['', 'ona', 'ona@', 'ona@lt', 'a b@c.lt', 'a@b.lt, c@d.lt', `${'x'.repeat(250)}@b.lt`].every((x) => emailOf(x) === null));

    // ---- where it is asked for
    check('until the server says leads true it is asked for nowhere', !asksHere('lt', 'lt') && html(h(LaterLine, { lang: 'lt' })) === '');
    noteLeads('true');
    check('... and only a literal true is a yes', !asksHere('lt', 'lt'));
    noteLeads(true);
    check('then on the Lithuanian, French, Estonian, Latvian and Hungarian page alone, in every market but the US one', asksHere('lt', 'lt') && asksHere('lt', 'eu') && !asksHere('lt', 'us') && asksHere('fr', 'eu') && !asksHere('fr', 'us') && asksHere('hu', 'hu')
      && LANGS.filter((l) => asksHere(l, 'eu')).join() === 'lt,hu,et,lv,fr');
    check('... the server\'s list is the page\'s, and each has its words', /\nLANGS = \("lt", "fr", "et", "lv", "hu"\)/.test(read('api/_lib/lead.py').replace(/\r/g, '')) && MAIL_LANGS.join() === 'lt,fr,et,lv,hu' && Object.keys(MAILS).join() === 'lt,fr,et,lv,hu'
      && (['lt', 'fr', 'et', 'lv', 'hu'] as const).every((l) => mailWords(l) === MAILS[l]) && mailWords('de') === MAILS.lt);
    check('... and the quiet line of a refused photo too', LANGS.filter((l) => html(h(LaterLine, { lang: l })) !== '').join() === 'lt,hu,et,lv,fr');

    // ---- the card
    setCopyLang('lt');
    const card = html(h(MailCard, { button: MAIL.show, onGive: async () => true }));
    check('the card: the question, one labelled e-mail field (type, autocomplete, inputmode, 16 px), the one short line, one button, no checkbox and no other sentence',
      card.includes(MAIL.title) && card.includes(MAIL.line) && card.includes(MAIL.show) && /<input[^>]*type="email"/.test(card) && /autoComplete="email"|autocomplete="email"/.test(card)
      && /inputMode="email"|inputmode="email"/.test(card) && /aria-label="El. pašto adresas"/.test(card) && /class="[^"]*\btext-base\b/.test(card) && !/checkbox/.test(card) && (card.match(/<p /g) ?? []).length === 1, card);
    check('the words are the owner\'s: under the field "Atsiųsime ir į el. paštą."', MAIL.title === 'Kur atsiųsti Jūsų paveikslą?' && MAIL.line === 'Atsiųsime ir į el. paštą.' && MAIL.show === 'Rodyti mano paveikslą'
      && MAIL.later === 'Neišeina dabar? Atsiųsime nuorodą, pabandysite vėliau.');
    const dash = new RegExp('[' + [0x2012, 0x2013, 0x2014, 0x2015].map((c) => String.fromCharCode(c)).join('') + ']');
    check('no dash and no price in the words of either language', Object.values(MAILS).flatMap((m) => Object.values(m)).every((s) => s.length > 2 && !dash.test(s) && !/€|eur|nuolaid/i.test(s)));
    const gate = html(h(GatedResult, { eye: eye('a'), enter: false, onGive: async () => true }));
    check('while it is not given the result shows the before and after and the card, and nothing of the artwork, the styles or the price', gate.includes(MAIL.title) && gate.includes('data:image/jpeg;base64,QQ') && !/data-testid="artwork"|buy-card|price/.test(gate), gate.slice(0, 200));
    setCopyLang('fr');
    const F = MAILS.fr, frCard = html(h(MailCard, { button: F.show, onGive: async () => true })), frGate = html(h(GatedResult, { eye: eye('a'), enter: false, onGive: async () => true }));
    check('the French page has the same card in French, one short line and no checkbox, and not one Lithuanian word', frCard.includes(F.title) && frCard.includes(F.line) && frCard.includes(F.placeholder) && frCard.includes(F.show)
      && (frCard.match(/<p /g) ?? []).length === 1 && !/checkbox/.test(frCard) && frGate.includes(F.title) && frGate.includes(F.show) && Object.values(MAIL).every((w) => !frCard.includes(w) && !frGate.includes(w)), frCard);
    check('... French as the page writes it: a no-break space before ? and !, never a plain one, and the typographic apostrophe', Object.values(F).every((w) => !/ [?!:;]/.test(w) && !/'/.test(w)) && /\u00a0\?$/.test(F.title));
    check('... the notes and the quiet line too', html(h(ReturnNote, { state: 'opening' })).includes(F.opening) && html(h(ReturnNote, { state: 'gone' })).includes(F.gone) && html(h(LaterLine, { lang: 'fr' })).includes(F.laterSend));
    const frGive = fake(() => reply({ ok: true, id: '261231-0123456789abcdef', t: 'a'.repeat(32) }));
    await giveMail('marie@example.fr', frGive.api);
    for (const l of ['et', 'lv', 'hu'] as const) {
      setCopyLang(l);
      const W = MAILS[l], card = html(h(MailCard, { button: W.show, onGive: async () => true })), gate = html(h(GatedResult, { eye: eye('a'), enter: false, onGive: async () => true }));
      const others = (Object.keys(MAILS) as (keyof typeof MAILS)[]).filter((o) => o !== l).flatMap((o) => Object.values(MAILS[o]));
      check(`${l}: the same card and gate in the page's language, one short line, no checkbox, no word of another language`, card.includes(W.title) && card.includes(W.line) && card.includes(W.placeholder) && card.includes(W.show)
        && (card.match(/<p /g) ?? []).length === 1 && !/checkbox/.test(card) && gate.includes(W.title) && gate.includes(W.show) && html(h(LaterLine, { lang: l })).includes(W.laterSend)
        && html(h(ReturnNote, { state: 'gone' })).includes(W.gone) && !Object.values(W).some((w) => others.includes(w)), card);
    }
    setCopyLang('fr');
    check('... and what it sends says French', frGive.calls[0].body.lang === 'fr', JSON.stringify(frGive.calls));
    setCopyLang('lt');
    check('the two notes of a letter\'s link', html(h(ReturnNote, { state: 'opening' })).includes(MAIL.opening) && html(h(ReturnNote, { state: 'gone' })).includes(MAIL.gone));

    // ---- giving it
    const good = fake(() => reply({ ok: true, id: '261202-0123456789abcdef', t: 'a'.repeat(32) }));
    const r1 = await giveMail('ona@example.lt', good.api);
    check('giving it sends the address and the visit to our own route, in Lithuanian', good.calls.length === 1 && good.calls[0].path === '/api/checkout' && good.calls[0].body.lang === 'lt' && good.calls[0].body.lead.do === 'start'
      && good.calls[0].body.lead.email === 'ona@example.lt' && typeof good.calls[0].body.lead.visit === 'string' && r1.lead?.id === '261202-0123456789abcdef' && r1.saved, JSON.stringify(good.calls));
    const fails = await Promise.all([reply(null, 0), reply(null, 500), reply({ ok: false }, 429, 'too_many'), reply({ ok: false }, 503, 'storage_busy'), reply({ ok: true, on: false }), reply({ ok: true, id: null })]
      .map((x) => giveMail('ona@example.lt', fake(() => x).api)));
    check('a failure of the server or the network never holds the visitor back: given, with nothing to add to', fails.every((x) => x.lead !== null && x.lead.id === undefined), JSON.stringify(fails));
    check('... and only a save is counted', fails.map((x) => x.saved).join() === 'false,false,false,false,false,true', JSON.stringify(fails));
    check('only an address that is none keeps the field', (await giveMail('x@y.lt', fake(() => reply({ ok: false }, 400, 'bad_email')).api)).lead === null);
    check('the later line: sent, refused as an address, or failed', (await Promise.all([reply({ ok: true, sent: true }), reply({}, 400, 'bad_email'), reply(null, 0)].map((x) => askLater('o@e.lt', fake(() => x).api)))).join() === 'sent,bad,failed');
    check('the tab remembers that it was given, never the address', readLead() === null && (keepLead({ id: 'i', t: 't' }), readLead()?.id === 'i') && (keepLead({}), JSON.stringify(readLead()) === '{}') && [...kept.keys()].join() === 'snapeyes.lead'
      && !/@/.test([...kept.values()].join()));

    // ---- the eyes and the artwork go to the lead
    const lead = { id: '261202-0123456789abcdef', t: 'a'.repeat(32) };
    const s1 = fake(() => reply({ ok: true }));
    const sender = new Sender(s1.api);
    await sender.push(lead, [eye('a'), eye('b')], undefined, null);
    await sender.push(lead, [eye('a'), eye('b')], ART, 'solo.clean');
    await sender.push(lead, [eye('a'), eye('b')], ART, 'solo.clean');
    await sender.push(lead, [eye('c'), eye('b')], ART, 'solo.clean');
    check('each eye once (its seal and its crop), then the artwork once per set and style; a retaken eye again in its place', s1.calls.map((c) => `${c.body.lead.do}${c.body.lead.eye ?? ''}`).join() === 'eye1,eye2,art,eye1,art'
      && s1.calls[0].body.lead.sealed === 'seal-a' && s1.calls[0].body.lead.crop === 'crop-a' && s1.calls[2].body.lead.eyes === 2 && s1.calls[2].body.lead.style === 'solo.clean', JSON.stringify(s1.calls.map((c) => c.body.lead)));
    check('... no picture of the artwork, no name and no text is ever sent', s1.calls.every((c) => Object.keys(c.body.lead).every((k) => ['do', 'id', 't', 'eye', 'sealed', 'crop', 'pad', 'eyes', 'style', 'layout'].includes(k))));
    const s2 = fake(() => reply({ ok: true }));
    await new Sender(s2.api).push(lead, [eye('a', { sample: true })], ART, 'solo.clean');
    await new Sender(s2.api).push(lead, [eye('a', { draft: null })], ART, 'solo.clean');
    await new Sender(s2.api).push({}, [eye('a')], ART, 'solo.clean');
    check('never the sample eye, an eye without its crop, or anything when the server kept no lead', s2.calls.length === 0);
    const s3 = fake(() => reply(null, 0));
    const sn3 = new Sender(s3.api);
    await sn3.push(lead, [eye('a')], ART, 'solo.clean');
    check('an eye that did not arrive: no artwork is reported, and it is tried again at the next change', s3.calls.map((c) => c.body.lead.do).join() === 'eye' && (await sn3.push(lead, [eye('a')], ART, 'solo.clean'), s3.calls.length === 2));

    // ---- the way back
    const R = `261202-0123456789abcdef.${'b'.repeat(32)}`;
    check('a letter\'s link is read from the address; anything else is none', linkOf(`?lang=lt&r=${R}&utm_source=email`)?.s === 'b'.repeat(32) && ['', '?r=', '?r=x', '?r=261202-0123456789abcdef', `?r=${R}0`, `?r=../${R}`].every((x) => linkOf(x) === null));
    check('a visit by a letter is known by its link or its campaign', byLetter(`?r=${R}`) && byLetter('?lang=lt&utm_source=email&utm_medium=letter&utm_campaign=lead&utm_content=later') && !byLetter('?utm_source=fb&utm_campaign=lead') && !byLetter(''));
    const until = Math.floor(Date.now() / 1000) + 48 * 3600;
    const two = fake((c) => reply({ ok: true, eyes: 2, style: 'solo.clean', layout: 'single', eye: c.body.lead.eye as number, image: 'SU1H', sealed: sealUntil(until), sealed_sizes: { 768: 'x' }, pad: 1.12, crop: 'Q1JPUA' }));
    const opened = await openLink(linkOf(`?r=${R}`)!, 'lt', two.api);
    check('it opens eye by eye, with the style and the arrangement', opened?.eyes.length === 2 && opened.style === 'solo.clean' && opened.layout === 'single' && two.calls.map((c) => c.body.lead.eye).join() === '1,2');
    check('a wrong or an old link, or no connection, opens nothing', (await openLink({ id: 'x', s: 'y' }, 'lt', fake(() => reply({}, 403, 'bad_link')).api)) === null && (await openLink({ id: 'x', s: 'y' }, 'lt', fake(() => reply({ ok: true, on: false })).api)) === null);
    const back = eyeOf(opened!.eyes[0], 'e1', 'data:image/jpeg;base64,AA', 'lt');
    check('an eye that came back can be ordered: its crop and its fresh seal are its draft, with no work ticket (checkout.ts: not one of the eyes to take again)', back.draft?.crop === 'Q1JPUA' && back.draft.ticket === ''
      && back.before === 'data:image/jpeg;base64,Q1JPUA' && !back.sample && staleEyes([back], null, Date.now()).length === 0 && staleEyes([{ ...back, sealed: sealUntil(Math.floor(Date.now() / 1000) - 60) }], null, Date.now()).join() === '1');
    check('the letters\' link and the page\'s reading of it are one form', /r=\{rec\['id'\]\}\.\{secret_of\(rec\)\}/.test(read('api/_lib/lead.py')));

    // ---- the wiring
    const app = read('src/try/TryApp.tsx');
    check('/try: the server\'s word, the card on the waiting screen (never for the sample), the gate on the result, the line on both retake cards, the way back', /noteLeads\(h\.leads\)/.test(app)
      && /step === 'processing' && !working\.sample && lead\.asking && <div[^>]*><MailCard/.test(app) && /step === 'result' && gatedEye && <GatedResult/.test(app) && /eyes\.length > 0 && !gatedEye && \(/.test(app)
      && (app.match(/<LaterLine lang=\{lang\} \/>/g) ?? []).length === 2 && /useLead\(\{ lang, eyes, art, style, restored: RESTORED\.length > 0, onOpened \}\)/.test(app));
    check('the gate asks for nothing when only the sample eye is there', /gatedEye = lead\.asking \? eyes\.find\(\(e\) => e\.id === selectedId && !e\.sample\) \?\? eyes\.find\(\(e\) => !e\.sample\) : undefined/.test(app));
    const lib = read('src/try/lead.ts');
    check('r leaves the address bar when the file loads', /searchParams\.delete\('r'\)/.test(lib) && /replaceState/.test(lib) && /export const LETTER = takeLink\(\)/.test(lib));
    check('the counter knows the three new steps, and the admin page has their words', /'mail' \| 'later' \| 'back'/.test(read('src/shared/counter.ts')) && /mail: 'Paliko el\. paštą'/.test(read('src/admin/traffic.ts')) && /later: /.test(read('src/admin/traffic.ts')) && /back: /.test(read('src/admin/traffic.ts')));
  } finally {
    noteLeads(false);
    setCopyLang('en');
    if (had === undefined) delete g.window; else g.window = had;
  }
  return out;
}
