import type { CSSProperties } from 'react';
import type { Lang } from '../shared/lang';

// The height of each lazy section of the page, so that the empty slot that holds its place until the section is mounted is as tall as the
// section will be (src/App.tsx Slot). Written by `node scripts/measure_slots.mjs --write` from the built page in real Chrome: [phone, tablet,
// desktop] per language, where phone is the layout below 640 px (measured at 375 px), tablet from 640 px (768 px) and desktop from 960 px
// (1280 px), ordering closed, EU market, details closed. The words differ in length between the languages, so each language has its own
// numbers: with one mean for all four a slot was up to 190 px off and the page jumped by that much when a section arrived above the
// reader (a browser without scroll anchoring, Safari, shows it). The numbers only have to be near: a slot is replaced within a moment, and
// a section's real height also depends on the market and on whether ordering is open (`--check` fails above 12 percent). The
// ids are the sections' own: a link to #pricing has its target while the section is on its way.
export const SLOT_HEIGHTS = {
  reveal: { id: 'reveal', h: { en: [1012, 3141, 3234], de: [1043, 3141, 3234], lt: [1043, 3141, 3234], hu: [1043, 3141, 3234], hr: [1043, 3141, 3234], fi: [1043, 3141, 3234], et: [1043, 3141, 3234], lv: [1043, 3141, 3234], fr: [1069, 3141, 3234] } },
  wall: { id: 'wall', h: { en: [1981, 2410, 2486], de: [2065, 2410, 2509], lt: [2039, 2410, 2486], hu: [1981, 2410, 2486], hr: [2012, 2410, 2437], fi: [2012, 2450, 2486], et: [1981, 2382, 2409], lv: [2012, 2410, 2486], fr: [2072, 2410, 2509] } },
  styles: { id: 'styles', h: { en: [1829, 2881, 2183], de: [1852, 2881, 2183], lt: [1860, 2881, 2183], hu: [1883, 2881, 2183], hr: [1860, 2881, 2232], fi: [1860, 2881, 2183], et: [1852, 2933, 2183], lv: [1860, 2881, 2232], fr: [1860, 2933, 2183] } },
  how: { id: 'how', h: { en: [668, 980, 862], de: [723, 980, 935], lt: [700, 980, 912], hu: [723, 980, 862], hr: [723, 980, 862], fi: [700, 980, 862], et: [700, 980, 912], lv: [705, 980, 862], fr: [723, 980, 862] } },
  pricing: { id: 'pricing', h: { en: [1159, 1096, 884], de: [1200, 1157, 884], lt: [1212, 1157, 905], hu: [1180, 1157, 905], hr: [1200, 1136, 903], fi: [1262, 1157, 884], et: [1200, 1157, 905], lv: [1190, 1157, 884], fr: [1224, 1157, 905] } },
  closeups: { id: 'closeups', h: { en: [647, 1625, 983], de: [647, 1625, 983], lt: [621, 1625, 934], hu: [647, 1625, 934], hr: [647, 1625, 934], fi: [647, 1625, 934], et: [621, 1625, 983], lv: [647, 1625, 934], fr: [647, 1666, 983] } },
  trust: { id: 'trust', h: { en: [1257, 1011, 832], de: [1455, 1011, 919], lt: [1294, 968, 881], hu: [1342, 990, 870], hr: [1362, 1028, 832], fi: [1315, 990, 902], et: [1289, 968, 858], lv: [1294, 968, 810], fr: [1477, 1034, 870] } },
  faq: { id: 'faq', h: { en: [1182, 1177, 1128], de: [1225, 1177, 1128], lt: [1211, 1177, 1128], hu: [1225, 1177, 1128], hr: [1270, 1177, 1128], fi: [1225, 1177, 1128], et: [1225, 1177, 1128], lv: [1197, 1177, 1128], fr: [1267, 1177, 1128] } },
  final: { id: 'final', h: { en: [660, 660, 600], de: [660, 684, 600], lt: [660, 660, 600], hu: [660, 660, 600], hr: [660, 660, 600], fi: [660, 660, 600], et: [660, 660, 600], lv: [660, 660, 600], fr: [660, 684, 600] } },
  sizes: { id: 'sizes', h: { en: [605, 829, 629], de: [631, 829, 629], lt: [605, 829, 629], hu: [605, 829, 629], hr: [605, 829, 580], fi: [636, 870, 629], et: [605, 829, 580], lv: [605, 829, 629], fr: [605, 829, 629] } },
  more: { id: 'more', h: { en: [70, 70, 487], de: [70, 70, 510], lt: [70, 70, 487], hu: [70, 70, 487], hr: [70, 70, 487], fi: [70, 70, 487], et: [70, 70, 487], lv: [70, 70, 487], fr: [103, 70, 510] } },
} as const;

export type SlotName = keyof typeof SLOT_HEIGHTS;

/** The style that gives the empty slot (class lp-slot, src/landing/css/base.css) its three heights, in the page's language. */
export function slotStyle(name: SlotName, lang: Lang): CSSProperties {
  const [phone, tablet, desktop] = SLOT_HEIGHTS[name].h[lang];
  return { '--slot-p': `${phone}px`, '--slot-t': `${tablet}px`, '--slot-d': `${desktop}px` } as CSSProperties;
}
