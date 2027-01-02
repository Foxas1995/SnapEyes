// The owner's own devices (2027-01-02, the owner: the day's limit of free previews must not stop his own tries). Such a device holds a pass signed by the server
// (api/_lib/previewcap.py mint_own) and sends it as a header with its photos and letters; the server then counts neither. It is no key to anything else. The
// pass comes from the admin page after a sign-in (src/admin/AdminApp.tsx) or from a link with #own=<pass>, which is taken out of the address at once.
const KEY = 'snapeyes.own';
const RE = /^own1\.\d{9,11}\.[0-9a-f]{16}\.[0-9a-f]{32}$/;

export function saveOwn(pass: unknown): boolean {
  if (typeof pass !== 'string' || !RE.test(pass)) return false;
  try { localStorage.setItem(KEY, pass); } catch { return false; }
  return true;
}

/** The header of a request from such a device; nothing for everybody else. */
export function ownHead(): Record<string, string> {
  try { const p = localStorage.getItem(KEY); return p && RE.test(p) ? { 'X-Snapeyes-Own': p } : {}; } catch { return {}; }
}

/** The pass of the page's own address (#own=...), kept and taken out of the address. True when one was taken. */
export function takeOwn(): boolean {
  const { hash, pathname, search } = window.location;
  if (!hash.startsWith('#own=')) return false;
  window.history.replaceState(window.history.state, '', pathname + search);
  return saveOwn(hash.slice(5));
}

/** Taken when this file is first read, before anything else of the page looks at its address. */
export const OWN_TAKEN = typeof window !== 'undefined' && !!window.location?.hash && takeOwn();
