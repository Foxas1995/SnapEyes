// The owner's own devices (2027-01-02, src/shared/own.ts): the pass is taken from the address and kept, goes out with the photo and letter requests and never with a
// payment or an order; anything that is not a pass is neither kept nor sent. The server's side: suites/tree/wave-pv/tests/test_preview.py G9, G10.
import { readFileSync } from 'node:fs';
import * as own from '../../src/shared/own';
import { callApi } from '../../src/order/api';

type Row = [string, boolean, string?];
const GOOD = `own1.1830000000.${'0a'.repeat(8)}.${'1b'.repeat(16)}`;

export async function run(): Promise<Row[]> {
  const rows: Row[] = [];
  const g = globalThis as Record<string, unknown>;
  const keep = { window: g.window, localStorage: g.localStorage, sessionStorage: g.sessionStorage, document: g.document, location: g.location, fetch: g.fetch };
  const store = new Map<string, string>();
  let shown = '';
  try {
    g.localStorage = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => { store.set(k, v); }, removeItem: (k: string) => { store.delete(k); } };
    g.sessionStorage = { getItem: () => null, setItem: () => {} };
    g.document = { cookie: '', referrer: '' };
    g.location = { search: '', pathname: '/try', hash: '' };
    g.window = { location: { hash: `#own=${GOOD}`, pathname: '/try', search: '?lang=lt' }, history: { state: null, replaceState: (_s: unknown, _t: string, u: string) => { shown = u; } }, localStorage: g.localStorage };
    const taken = own.takeOwn();
    rows.push(['the pass of the address is kept and taken out of the address, the rest of it stays', taken && store.get('snapeyes.own') === GOOD && shown === '/try?lang=lt', shown]);
    rows.push(['it goes out as one header', JSON.stringify(own.ownHead()) === JSON.stringify({ 'X-Snapeyes-Own': GOOD })]);
    const sent: Record<string, string>[] = [];
    g.fetch = async (_p: string, init: { headers: Record<string, string> }) => { sent.push(init.headers); return { ok: true, status: 200, text: async () => '{"ok":true}', headers: new Headers() }; };
    await callApi('/api/checkout', { body: { lead: { do: 'start' } } });
    await callApi('/api/checkout', { body: { eyes: [], consent: true } });
    await callApi('/api/order', { body: { action: 'arrange' } });
    await callApi('/api/checkout');
    rows.push(['it goes with a letter, and not with a payment, an order or a price question', sent.map((h) => 'X-Snapeyes-Own' in h).join() === 'true,false,false,false', JSON.stringify(sent)]);
    store.clear();
    const bad = ['', 'own1', GOOD.slice(0, -1), `${GOOD}0`, GOOD.replace('own1', 'work'), null, 7, '<b>'];
    rows.push(['what is not a pass is not kept', bad.every((b) => !own.saveOwn(b)) && store.size === 0]);
    store.set('snapeyes.own', 'x\r\nY: 1');
    rows.push(['and a broken value of the store is not sent; everybody else sends nothing', JSON.stringify(own.ownHead()) === '{}' && (store.clear(), JSON.stringify(own.ownHead()) === '{}')]);
    const src = readFileSync('src/try/TryApp.tsx', 'utf8'), adm = readFileSync('src/admin/AdminApp.tsx', 'utf8');
    rows.push(['the photo requests carry it, and the admin page keeps it at both sign-ins', src.includes("Accept: 'application/json', ...ownHead() }") && adm.split('saveOwn(r.data.own)').length === 3]);
  } finally { Object.assign(g, keep); }
  return rows;
}
