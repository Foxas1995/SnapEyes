// French number agreement and formats, shared by every French copy file (/try, /order, and whichever landing or legal
// file wants them). Prices are written by src/shared/markets.ts money() ("24,97 €").
//
// French has two forms, and the singular covers 0 as well as 1 (0 œil, 1 œil, 2 yeux; 0 photo, 1 photo, 2 photos).
// Nouns do not change with their place in the sentence, so one helper per noun is enough. Numbers come from the page (eyes
// 1-8, shots 1-5, photos up to 8) but every helper handles any whole number.
//
// Typography: a no-break space (U+00A0) before : ; ? ! % € and between a number and its unit, and inside « ». Never the
// narrow one (U+202F), which the page font does not have: Intl fr-FR writes it, so the numbers are put together by hand.

/** The form of a noun after a number: the singular for 0 and 1, the plural from 2 on. */
export const frForm = (n: number, one: string, many: string): string => (Math.abs(n) < 2 ? one : many);

/** "1 œil", "2 yeux" */
export const yeux = (n: number) => `${n} ${frForm(n, 'œil', 'yeux')}`;
/** "1 photo", "3 photos" */
export const photos = (n: number) => `${n} ${frForm(n, 'photo', 'photos')}`;
/** "1 prise", "3 prises" (a shot, one of several) */
export const prises = (n: number) => `${n} ${frForm(n, 'prise', 'prises')}`;
/** "1 lettre", "24 lettres" */
export const lettres = (n: number) => `${n} ${frForm(n, 'lettre', 'lettres')}`;
/** "1 caractère", "20 caractères" */
export const caracteres = (n: number) => `${n} ${frForm(n, 'caractère', 'caractères')}`;

/** Thousands with a no-break space ("12 345"). Written by hand, so every browser prints the same. */
function groupFr(intPart: string): string {
  return intPart.replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0');
}

/** One decimal with a decimal comma: "3,7". */
export const dec1Fr = (v: number) => {
  const [i, f] = Math.abs(v).toFixed(1).split('.');
  return `${v < 0 ? '-' : ''}${groupFr(i ?? '0')},${f ?? '0'}`;
};

/** The parts of a moment in the visitor's own time zone, as Intl fr-FR gives them (two-digit day and month). */
function partsFr(unixSeconds: number): (t: Intl.DateTimeFormatPartTypes) => string {
  const parts = new Intl.DateTimeFormat('fr-FR', {
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', timeZoneName: 'short',
  }).formatToParts(new Date(unixSeconds * 1000));
  return (t) => parts.find((p) => p.type === t)?.value ?? '';
}

/** A day in numbers: "28/10/2026". */
export const dateFr = (unixSeconds: number) => {
  const get = partsFr(unixSeconds);
  return `${get('day')}/${get('month')}/${get('year')}`;
};

/** A moment with its time zone: "28/10/2026 à 14:05 (UTC+1)" (Intl fr-FR names the zone by its distance from UTC). */
export function whenFr(unixSeconds: number): string {
  const get = partsFr(unixSeconds);
  const zone = get('timeZoneName');
  return `${dateFr(unixSeconds)} à ${get('hour')}:${get('minute')}${zone ? ` (${zone})` : ''}`;
}

/** Megabytes with one decimal: "4,2" (the unit, "Mo", is in the sentence). */
export const mbFr = (bytes: number) => dec1Fr(bytes / 1_000_000);
