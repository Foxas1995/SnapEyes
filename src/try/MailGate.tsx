import React, { useEffect, useId, useMemo, useRef, useState } from 'react';
import { CompareSlider } from './CompareSlider';
import { Reveal } from '../reveal/Reveal';
import { useRevealFrame } from '../reveal/useRevealFrame';
import { GOLD_BTN, PLAIN_BTN } from '../order/ui';
import { count } from '../shared/counter';
import { currentMarket } from '../shared/markets';
import { T } from './copy';
import type { Art, Eye } from './multi';
import { LETTER, Sender, type Lead, type Opened, askLater, asksHere, emailOf, giveMail, keepLead, leadsOn, onLeads, openLink, readLead } from './lead';
import { mailWords } from './mailCopy';

// The e-mail before the result on the /try of five languages (./lead.ts MAIL_LANGS; the owner's decisions of 2026-12-02, 2026-12-31 and 2027-01-02): the card on the waiting screen, the result screen while it is not
// given, the quiet line on a refused photo, and the hook TryApp holds it all with. The logic and what is kept: ./lead.ts; the words: ./mailCopy.ts; the server
// and the letters: api/_lib/lead.py. Every other language and the US market: none of this renders.
// mailWords(T.lang) is read at render time, as every word of /try (./copy.ts).

const CARD = 'fx-card bg-[#0b0e17] border border-gold/25 rounded-2xl p-4';
// 16 px and more: a smaller field makes an iPhone zoom the page
const FIELD = 'w-full min-w-0 min-h-[48px] px-3 rounded-xl bg-white/5 border border-white/15 text-zinc-100 text-base focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold';

interface FieldProps {
  id: string; value: string; onChange: (v: string) => void; busy: boolean; error: string | null;
}

const MailField: React.FC<FieldProps> = ({ id, value, onChange, busy, error }) => {
  const MAIL = mailWords(T.lang);
  return <input id={id} data-testid="mail-field" type="email" name="email" autoComplete="email" inputMode="email" autoCapitalize="none" spellCheck={false} maxLength={254}
    aria-label={MAIL.label} aria-invalid={error ? true : undefined} aria-describedby={error ? `${id}-e` : undefined} placeholder={MAIL.placeholder}
    value={value} disabled={busy} onChange={(e) => onChange(e.target.value)} className={FIELD} />;
};

const FieldError: React.FC<{ id: string; error: string | null }> = ({ id, error }) =>
  (error ? <p id={`${id}-e`} role="alert" data-testid="mail-error" className="text-xs text-rose-200">{error}</p> : null);

/** The card: the question, the field, one short line, one button. onGive answers false when the address is not one. */
export const MailCard: React.FC<{ button: string; onGive: (email: string) => Promise<boolean> }> = ({ button, onGive }) => {
  const MAIL = mailWords(T.lang);
  const id = useId();
  const [value, setValue] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy) return;
    const email = emailOf(value);
    if (!email) { setError(MAIL.bad); return; }
    setBusy(true); setError(null);
    const ok = await onGive(email);
    setBusy(false);
    if (!ok) setError(MAIL.bad);
  };
  return (
    <section data-testid="mail-card" aria-labelledby={`${id}-t`} className={`${CARD} w-full max-w-md mx-auto text-left`}>
      <h2 id={`${id}-t`} className="font-luxury text-lg font-bold">{MAIL.title}</h2>
      <form noValidate onSubmit={(e) => void submit(e)} className="mt-2 flex flex-col gap-2">
        <MailField id={id} value={value} busy={busy} error={error} onChange={(v) => { setValue(v); setError(null); }} />
        <FieldError id={id} error={error} />
        <p className="text-xs text-zinc-300">{MAIL.line}</p>
        <button type="submit" data-testid="mail-send" disabled={busy} className={GOLD_BTN}>{busy ? MAIL.busy : button}</button>
      </form>
    </section>
  );
};

/** The result screen while the e-mail is not given: the before and after of the eye (the same slider the result leads with) and the card. */
export const GatedResult: React.FC<{ eye: Eye; enter: boolean; onGive: (email: string) => Promise<boolean> }> = ({ eye, enter, onGive }) => {
  const rev = useRevealFrame(eye);
  const R = T.result.reveal;
  const MAIL = mailWords(T.lang);
  return (
    <section data-testid="mail-gate" className={`flex flex-col gap-6 ${enter ? 'fx-step' : ''}`}>
      <div>
        <h2 className="font-luxury text-xl font-bold mb-2">{T.result.beforeAfter}</h2>
        {rev.view === 'cut' ? (
          <div className="mx-auto w-full max-w-[640px]">
            {rev.frame
              ? <Reveal key={eye.id} photo={rev.frame.url} restored={rev.restored} geometry={rev.frame.geometry} labels={{ photo: R.photo, iris: R.iris, slider: R.slider, valueText: R.valueText }} ready={rev.ready} />
              : <div className="aspect-square w-full rounded-2xl bg-black border border-white/10" />}
          </div>
        ) : (
          <CompareSlider key={eye.id} sweepKey={eye.id} before={eye.before} after={`data:image/jpeg;base64,${eye.image}`} beforeLabel={T.result.yourPhoto} afterLabel={T.result.after} />
        )}
      </div>
      <MailCard button={MAIL.show} onGive={onGive} />
    </section>
  );
};

/** On a refused photo, on the pages that ask: the quiet line that sends the link for another day. */
export const LaterLine: React.FC<{ lang: string }> = ({ lang }) => {
  const MAIL = mailWords(lang);
  const id = useId();
  const on = useLeadsOn();
  const [value, setValue] = useState('');
  const [state, setState] = useState<'' | 'busy' | 'sent'>('');
  const [error, setError] = useState<string | null>(null);
  if (!on || !asksHere(lang, currentMarket())) return null;
  if (state === 'sent') return <p role="status" data-testid="later-done" className="text-xs text-zinc-300 text-center">{MAIL.laterDone}</p>;
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (state === 'busy') return;
    const email = emailOf(value);
    if (!email) { setError(MAIL.bad); return; }
    setState('busy'); setError(null);
    const r = await askLater(email);
    if (r === 'sent') { count('later', T.lang, currentMarket()); setState('sent'); return; }
    setState(''); setError(r === 'bad' ? MAIL.bad : MAIL.laterFailed);
  };
  return (
    <form noValidate data-testid="later" onSubmit={(e) => void submit(e)} className="flex flex-col gap-2">
      <p className="text-xs text-zinc-400 text-center">{MAIL.later}</p>
      <div className="flex flex-col min-[420px]:flex-row gap-2">
        <MailField id={id} value={value} busy={state === 'busy'} error={error} onChange={(v) => { setValue(v); setError(null); }} />
        <button type="submit" data-testid="later-send" disabled={state === 'busy'} className={`${PLAIN_BTN} shrink-0`}>{state === 'busy' ? MAIL.busy : MAIL.laterSend}</button>
      </div>
      <FieldError id={id} error={error} />
    </form>
  );
};

/** While a letter's link opens, and when it no longer does. */
export const ReturnNote: React.FC<{ state: 'opening' | 'gone' }> = ({ state }) => (
  <p role="status" data-testid="return-note" className="mb-4 text-sm text-zinc-200 bg-white/5 border border-white/10 rounded-xl p-3 text-center">{mailWords(T.lang)[state]}</p>
);

function useLeadsOn(): boolean {
  const [v, setV] = useState(leadsOn);
  useEffect(() => onLeads(() => setV(leadsOn())), []);
  return v;
}

export interface LeadInput {
  lang: string;
  eyes: Eye[];
  art: Art | undefined;
  style: string | null;
  /** an artwork brought back (Stripe's page): never asked */
  restored: boolean;
  /** puts the artwork of a letter's link on screen */
  onOpened: (o: Opened) => Promise<void>;
}

export interface LeadState {
  /** asked for on this page and not given in this tab */
  asking: boolean;
  /** given on this page load: the waiting screen says thank you */
  thanked: boolean;
  give: (email: string) => Promise<boolean>;
  /** a letter's link is being opened, or could not be */
  back: 'opening' | 'gone' | null;
}

export function useLead(p: LeadInput): LeadState {
  const on = useLeadsOn();
  const [lead, setLead] = useState<Lead | null>(() => readLead() ?? (p.restored ? {} : null));
  const [thanked, setThanked] = useState(false);
  const [back, setBack] = useState<LeadState['back']>(LETTER.link ? 'opening' : null);
  const sender = useMemo(() => new Sender(), []);
  const started = useRef(false);

  // a letter brought the visitor here: counted once, and its artwork is opened once
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (LETTER.back) count('back', T.lang, currentMarket());
    const link = LETTER.link;
    if (!link) return;
    void (async () => {
      const got = await openLink(link, T.lang).catch(() => null);
      if (!got) { setBack('gone'); return; }
      setLead((l) => l ?? {});          // the visitor has our letter: the e-mail is not asked for again
      keepLead(readLead() ?? {});
      await p.onOpened(got);
      setBack(null);
    })();
    // once per page load: what it reads is the address's
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // the eyes and the artwork of this visit go to its lead as they come
  const { lang, eyes, art, style } = p;
  useEffect(() => {
    if (lead?.id && on && asksHere(lang, currentMarket())) void sender.push(lead, eyes, art, style);
  }, [lead, lang, eyes, art, style, on, sender]);

  const give = async (email: string): Promise<boolean> => {
    const r = await giveMail(email);
    if (!r.lead) return false;
    keepLead(r.lead); setLead(r.lead); setThanked(true);
    if (r.saved) count('mail', T.lang, currentMarket());
    return true;
  };
  return { asking: on && lead === null && asksHere(lang, currentMarket()), thanked, give, back };
}
