// The words of the choice "the file alone, or with a print" on the buy card (./PrintRows.tsx), nine languages (2027-01-02, the owner: the prints are offered
// with the artwork, as the file, a canvas and a metal print, each with its whole price). Short on purpose: the card stands right under the artwork and stays
// small. The names of the countries, the times and the print box's text are not here: src/shared/prints.ts and the server have them.
import type { Lang } from '../shared/lang';

export interface PrintRowWords {
  /** the group's name, for a screen reader */
  title: string;
  file: string;
  canvas: string;
  metal: string;
  /** the small line of a print: its size, and that the price holds the file and the shipping */
  all: (size: string) => string;
  country: string;
  missing: string;
  mock: (name: string) => string;
}

export const PRINT_ROWS: Record<Lang, PrintRowWords> = {
  en: { title: 'What you receive', file: 'Digital file', canvas: 'On canvas', metal: 'On glossy metal', all: (s) => `${s}, file and shipping included`,
    country: 'Delivery country', missing: 'Please tick the box about your print.', mock: (n) => `${n}: a preview of your artwork` },
  de: { title: 'Was Sie erhalten', file: 'Digitale Datei', canvas: 'Auf Leinwand', metal: 'Auf glänzendem Metall', all: (s) => `${s}, mit Datei und Versand`,
    country: 'Lieferland', missing: 'Bitte setzen Sie das Häkchen zu Ihrem Druck.', mock: (n) => `${n}: Vorschau Ihres Kunstwerks` },
  lt: { title: 'Ką gausite', file: 'Skaitmeninis failas', canvas: 'Ant drobės', metal: 'Ant blizgaus metalo', all: (s) => `${s}, su failu ir siuntimu`,
    country: 'Pristatymo šalis', missing: 'Pažymėkite langelį apie spaudinį.', mock: (n) => `${n}: Jūsų kūrinio peržiūra` },
  hu: { title: 'Amit kapsz', file: 'Digitális fájl', canvas: 'Vászonra nyomtatva', metal: 'Fényes fémre nyomtatva', all: (s) => `${s}, fájllal és szállítással`,
    country: 'Szállítási ország', missing: 'Kérjük, jelöld be a nyomatról szóló négyzetet.', mock: (n) => `${n}: az alkotásod előnézete` },
  hr: { title: 'Što dobivate', file: 'Digitalna datoteka', canvas: 'Na platnu', metal: 'Na sjajnom metalu', all: (s) => `${s}, s datotekom i dostavom`,
    country: 'Zemlja dostave', missing: 'Označite kućicu o ispisu.', mock: (n) => `${n}: pregled vašeg djela` },
  fi: { title: 'Mitä saat', file: 'Digitaalinen tiedosto', canvas: 'Canvastauluna', metal: 'Kiiltävällä metallilla', all: (s) => `${s}, tiedosto ja toimitus mukana`,
    country: 'Toimitusmaa', missing: 'Merkitse tulostetta koskeva ruutu.', mock: (n) => `${n}: esikatselu taideteoksestasi` },
  et: { title: 'Mida sa saad', file: 'Digitaalne fail', canvas: 'Lõuendil', metal: 'Läikival metallil', all: (s) => `${s}, koos faili ja saatmisega`,
    country: 'Sihtriik', missing: 'Märgi ära ruut trükitud pildi kohta.', mock: (n) => `${n}: sinu kunstiteose eelvaade` },
  lv: { title: 'Ko jūs saņemsiet', file: 'Digitāls fails', canvas: 'Uz audekla', metal: 'Uz spīdīga metāla', all: (s) => `${s}, ar failu un piegādi`,
    country: 'Piegādes valsts', missing: 'Atzīmējiet lodziņu par izdruku.', mock: (n) => `${n}: jūsu mākslas darba priekšskatījums` },
  fr: { title: 'Ce que vous recevez', file: 'Fichier numérique', canvas: 'Sur toile', metal: 'Sur métal brillant', all: (s) => `${s}, fichier et livraison compris`,
    country: 'Pays de livraison', missing: 'Cochez la case concernant votre tirage.', mock: (n) => `${n}\u00a0: aperçu de votre œuvre` },
};
