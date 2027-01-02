// The advice pages (src/guides/guides.json, written to dist/<slug>.html by vite.config.ts) as the landing names them: the links of its footer, in the two
// languages that have them. Only the addresses and the short names are here, so the pages' text never travels with the landing's script;
// suites/ts/guides.test.ts holds this list to the pages themselves.
import type { Lang } from '../shared/lang';

export interface GuideLink { href: string; label: string }

const GUIDES: Partial<Record<Lang, readonly GuideLink[]>> = {
  en: [
    { href: '/how-to-take-a-picture-of-your-iris', label: 'How to photograph your iris' },
    { href: '/couples-iris-photo', label: 'Iris art for couples' },
    { href: '/iris-photo-gift', label: 'Iris photo as a gift' },
  ],
  lt: [
    { href: '/kaip-nufotografuoti-akies-rainele', label: 'Kaip nufotografuoti rainelę' },
    { href: '/akiu-paveikslas-porai', label: 'Akių paveikslas porai' },
    { href: '/akies-paveikslas-dovana', label: 'Akies paveikslas dovanų' },
  ],
};

export const guidesOf = (lang: Lang): readonly GuideLink[] => GUIDES[lang] ?? [];
