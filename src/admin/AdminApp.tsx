// The owner's admin panel (/admin): the login with the admin key (scripts/mint_admin.py), then five pages. The key is
// kept in this browser's localStorage and sent only to /api/admin; nothing here is linked from the public site. The pages: the day to day, the visitors and advertising (Saltiniai, Piltuvas,
// Kodel nepavyksta, Nuotrauku kokybe, Reklamos: the anonymous counter, api/_lib/counter.py) and the tools.
import { useCallback, useEffect, useRef, useState } from 'react';
import type React from 'react';
import { adminCall, dropKey, KEY_RE, loadKey, saveKey } from './api';
import { saveOwn } from '../shared/own';
import type { Me, Reply } from './api';
import { explain, fmtDate } from './format';
import { BTN, GOLD, INPUT, MUTED, Notice, Spinner } from './ui';
import { SummaryPage } from './Summary';
import { OrdersPage } from './Orders';
import { OrderDetailPage } from './OrderDetail';
import { StylesPage } from './Styles';
import { LabPage } from './Lab';
import { StatsPage } from './Stats';
import { TestsPage } from './Tests';
import { ErrorsPage } from './Errors';
import { SourcesPage } from './Sources';
import { FunnelPage } from './Funnel';
import { WhyPage } from './Why';
import { PhotosPage } from './Photos';
import { AdsPage } from './Ads';
import { FeedbackPage } from './Feedback';
import { PreviewsPage } from './Previews';
import { PrintsPage } from './Prints';

export type Call = <T>(action: string, body?: Record<string, unknown>, timeoutMs?: number) => Promise<Reply<T>>;

type Page = 'summary' | 'orders' | 'order' | 'styles' | 'lab' | 'stats' | 'tests' | 'errors' | 'sources' | 'funnel' | 'why' | 'photos' | 'ads' | 'feedback' | 'prints' | 'previews';
type Route = { page: Page; order?: string };

const PAGES = ['orders', 'styles', 'lab', 'stats', 'tests', 'errors', 'sources', 'funnel', 'why', 'photos', 'ads', 'feedback', 'prints', 'previews'] as const;

function readRoute(): Route {
  const raw = (typeof location !== 'undefined' ? location.hash : '').replace(/^#\/?/, '');
  // a malformed hash (a stray "%") must not blank the panel: it simply opens the summary
  let h = '';
  try { h = decodeURIComponent(raw); } catch { h = ''; }
  const m = /^order\/([a-z0-9][a-z0-9-]{3,63})$/.exec(h);
  if (m) return { page: 'order', order: m[1] };
  if ((PAGES as readonly string[]).includes(h)) return { page: h as Page };
  return { page: 'summary' };
}

// the pages in three groups: the day to day, the visitors and the advertising (the counter's pages), and the tools
export const TAB_GROUPS: [string, [Route['page'], string][]][] = [
  ['Kasdien', [['summary', 'Suvestinė'], ['orders', 'Užsakymai'], ['errors', 'Klaidos']]],
  ['Lankytojai ir reklama', [['sources', 'Šaltiniai'], ['funnel', 'Piltuvas'], ['why', 'Kodėl nepavyksta'], ['photos', 'Nuotraukų kokybė'], ['previews', 'Peržiūros'], ['feedback', 'Atsiliepimai'], ['ads', 'Reklamos']]],
  ['Įrankiai', [['styles', 'Stiliai'], ['lab', 'Laboratorija'], ['stats', 'Statistika'], ['tests', 'Kainų testai'], ['prints', 'Spaudiniai']]],
];

const Login: React.FC<{ onIn: (key: string, me: Me) => void; message: string }> = ({ onIn, message }) => {
  // the field keeps its own value: a key the browser filled in by itself sends React no change event, so a button that waited for one stayed
  // grey over a full field (the owner, 2027-01-01); the key is read when the form is sent
  const field = useRef<HTMLInputElement>(null);
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(message);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const k = (field.current?.value || '').trim();
    if (!k) { setErr('Įklijuok raktą.'); return; }
    if (!KEY_RE.test(k)) { setErr('Tai ne administratoriaus raktas. Jis atrodo taip: admin-v1.1790000000.<32 ženklai>.'); return; }
    setBusy(true); setErr('');
    const r = await adminCall<Me>('me', {}, k, 20_000);
    setBusy(false);
    if (r.ok && r.data) { saveKey(k); saveOwn(r.data.own); onIn(k, r.data); } else setErr(explain(r));
  };
  return (
    <main className="min-h-screen flex items-center justify-center px-4 py-10">
      <form onSubmit={submit} className="w-full max-w-md bg-[#0b0e17] border border-white/10 rounded-2xl p-5 flex flex-col gap-4">
        <div>
          <p className="text-xs tracking-[0.2em] uppercase text-[#f5c542]/80">SnapEyes</p>
          <h1 className="text-xl font-bold mt-1" style={{ fontFamily: "'Plus Jakarta Sans', sans-serif" }}>Administravimas</h1>
        </div>
        <p className={`text-sm ${MUTED}`}>
          Įklijuok administratoriaus raktą. Jį sukuria <code className="text-white/80">python scripts/mint_admin.py</code>.
          Raktas lieka tik šioje naršyklėje ir siunčiamas tik šiam puslapiui.
        </p>
        <label className="flex flex-col gap-1 text-sm">
          <span>Raktas</span>
          <div className="flex gap-2">
            <input className={INPUT} type={show ? 'text' : 'password'} ref={field}
              autoComplete="off" spellCheck={false} name="admin-key" aria-label="Administratoriaus raktas" />
            <button type="button" className={BTN} onClick={() => setShow((s) => !s)}>{show ? 'Slėpti' : 'Rodyti'}</button>
          </div>
        </label>
        {err && <Notice>{err}</Notice>}
        <button type="submit" className={GOLD} disabled={busy}>{busy && <Spinner />}Prisijungti</button>
      </form>
    </main>
  );
};

export const AdminApp: React.FC = () => {
  const [key, setKey] = useState(loadKey);
  const [me, setMe] = useState<Me | null>(null);
  const [checking, setChecking] = useState(() => !!loadKey());
  const [message, setMessage] = useState('');
  const [route, setRoute] = useState<Route>(readRoute);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const on = () => setRoute(readRoute());
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);

  const logout = useCallback((why = '') => { dropKey(); setKey(''); setMe(null); setMessage(why); }, []);

  useEffect(() => {
    if (!key || me) return;
    let live = true;
    adminCall<Me>('me', {}, key, 20_000).then((r) => {
      if (!live) return;
      setChecking(false);
      if (r.ok && r.data) { saveOwn(r.data.own); setMe(r.data); }      // this device's own previews are not counted (src/shared/own.ts)
      // only a key the server refuses as such is forgotten; a 429 (wait), a refusal by the platform or a server
      // that is not set up keeps it, so the owner can simply try again
      else if (r.status === 403 && r.reason === 'admin_denied') logout(explain(r));
      else setMessage(explain(r));
    });
    return () => { live = false; };
  }, [key, me, logout, attempt]);

  const call: Call = useCallback(async <T,>(action: string, body: Record<string, unknown> = {}, timeoutMs?: number) => {
    const r = await adminCall<T>(action, body, key, timeoutMs);
    if (r.status === 403 && r.reason === 'admin_denied') logout(explain(r));
    return r;
  }, [key, logout]);

  if (!key || (!me && !checking && !message)) {
    return <Login message={message} onIn={(k, m) => { setKey(k); setMe(m); setMessage(''); }} />;
  }
  if (!me) {
    return (
      <main className="min-h-screen flex flex-col items-center justify-center gap-3 px-4">
        {message ? <Notice>{message}</Notice> : <p className="flex items-center gap-2 text-sm"><Spinner />Tikrinamas raktas...</p>}
        {message && (
          <div className="flex flex-wrap justify-center gap-2">
            <button type="button" className={BTN} onClick={() => { setMessage(''); setChecking(true); setAttempt((a) => a + 1); }}>Bandyti dar kartą</button>
            <button type="button" className={BTN} onClick={() => logout('')}>Įvesti kitą raktą</button>
          </div>
        )}
      </main>
    );
  }
  const active = route.page === 'order' ? 'orders' : route.page;
  return (
    <div className="min-h-screen">
      <header className="border-b border-white/10 bg-[#07090e]/95 sticky top-0 z-40 backdrop-blur">
        <div className="max-w-6xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-2">
          <div className="min-w-0">
            <h1 className="text-sm font-bold"><span className="text-[#f5c542]">SnapEyes</span> administravimas</h1>
            <p className="text-[11px] text-white/50">Raktas galioja iki {fmtDate(me.expires_at)}</p>
          </div>
          <button type="button" className={BTN} onClick={() => logout('Atsijungta.')}>Atsijungti</button>
        </div>
        <nav className="max-w-6xl mx-auto px-4 pb-2 flex flex-col gap-1" aria-label="Skyriai">
          {TAB_GROUPS.map(([group, tabs]) => (
            <div key={group} className="flex flex-wrap items-center gap-1.5">
              <span className="text-[10px] uppercase tracking-widest text-white/40 w-full sm:w-auto sm:min-w-[9.5rem]">{group}</span>
              {tabs.map(([p, label]) => (
                <a key={p} href={`#${p}`} aria-current={active === p ? 'page' : undefined}
                  className={`px-3 py-1.5 rounded-lg text-sm font-semibold border ${active === p ? 'bg-[#f5c542] text-black border-[#f5c542]' : 'border-white/10 text-white/80 hover:bg-white/5'}`}>
                  {label}
                </a>
              ))}
            </div>
          ))}
        </nav>
      </header>
      <main className="max-w-6xl mx-auto px-4 py-5">
        {route.page === 'summary' && <SummaryPage call={call} />}
        {route.page === 'orders' && <OrdersPage call={call} />}
        {route.page === 'order' && route.order && <OrderDetailPage key={route.order} call={call} order={route.order} />}
        {route.page === 'styles' && <StylesPage call={call} />}
        {route.page === 'lab' && <LabPage call={call} />}
        {route.page === 'stats' && <StatsPage call={call} />}
        {route.page === 'tests' && <TestsPage call={call} />}
        {route.page === 'errors' && <ErrorsPage call={call} />}
        {route.page === 'sources' && <SourcesPage call={call} />}
        {route.page === 'funnel' && <FunnelPage call={call} />}
        {route.page === 'why' && <WhyPage call={call} />}
        {route.page === 'photos' && <PhotosPage call={call} />}
        {route.page === 'ads' && <AdsPage call={call} />}
        {route.page === 'feedback' && <FeedbackPage call={call} />}
        {route.page === 'previews' && <PreviewsPage call={call} />}
        {route.page === 'prints' && <PrintsPage call={call} />}
      </main>
    </div>
  );
};
