// French words of the older landing copy that survive the port (see copy.ts): the label of the legal pages' language switch,
// the brand line, and the landing page's transparency promise, which /try (src/try/copy.fr.ts result.transparency) and the
// terms (src/legal/docs/terms.fr.ts) repeat word for word. The landing's own words are src/landing/copy/fr.json: polite
// "vous", without agreements that guess the reader's gender; the terms, privacy and withdrawal texts are formal.
// "AI" is "intelligence artificielle" (IA in the shorter lines).
import type { Copy } from './copy';

export const TRANSPARENCY_FR =
  'Les couleurs viennent de votre propre photo. Là où votre téléphone n’a pas pu saisir les fibres les plus fines, notre IA les restaure.';

export const fr: Copy = { switchLabel: 'Langue', brandTag: '' };
