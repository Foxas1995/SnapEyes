// The sentence about AI-made material (owner decision 10, review of 2026-10-04): written here once, in the four languages, and PUBLISHED by the catalogue
// switch (work package WP18, 2026-10-06: AI_MATERIAL_PUBLISHED is true, it is in the terms of every edition and language and LEGAL_UPDATED moved with it).
//
// Why it exists. The plate styles (Powder Burst, Splash, Elements, the Vortex look of Universe) draw their powder, crowns, flames or spirals from a
// finite library of plates, picked by the artwork's seed, so the matter around an iris is not unique to one customer: another artwork can hold the same
// piece. A page or a text that claims an artwork is "unique" would be untrue for those styles (scripts/check_texts.mjs refuses such words in every
// language), and the first draft of this sentence ("your iris itself is never redrawn") was withdrawn because the product restores the iris's finest
// fibres by AI. This is the corrected wording: it says what is shared, what stays the customer's, and that the fibres are restored.
//
// When it is published. In the SAME deploy that makes the first plate style orderable (work package WP18, the catalogue switch), never earlier (before
// that it would describe styles that cannot be bought) and never later. That deploy set AI_MATERIAL_PUBLISHED to true (the cutover raised the ceilings of
// the plate styles to live; the owner's tick in the admin page is what makes the first one orderable, after this text is already in force). Before the flip
// no page, no legal text and no e-mail held the sentence (aiBlocks and aiSentence answered nothing), and the build's text check (check_texts.mjs) held the
// four wordings to the same lint as every other string meanwhile, so that the flip was one line and could not surface an untranslated or dash-bearing
// sentence. Setting it back to false takes the sentence out of every terms text at once (the check refuses a terms text that disagrees with the flag).
//
// The wording is the owner's to confirm ("his exact words are needed"), counsel reads it, and the Lithuanian and Hungarian lines wait for a native
// reader: all three are on the review list (README, "Texts and legal wording").
import type { Lang } from './lang';

export const AI_MATERIAL_PUBLISHED = true;

export const AI_MATERIAL: Readonly<Record<Lang, string>> = {
  en:
    "In some styles the powder, liquid, flame or dust around your iris is AI-made material from a shared library, so another customer's artwork can contain the same piece. Your iris keeps the colours, the pattern and the layout of your photo; the finest fibres are restored by AI, as described above.",
  de:
    'Bei einigen Stilen sind das Pulver, die Flüssigkeit, die Flamme oder der Staub um Ihre Iris KI-erzeugtes Material aus einer gemeinsamen Bibliothek, sodass das Kunstwerk einer anderen Person dasselbe Stück enthalten kann. Ihre Iris behält die Farben, das Muster und die Anordnung Ihres Fotos; die feinsten Fasern werden, wie oben beschrieben, durch KI wiederhergestellt.',
  lt:
    'Kai kuriuose stiliuose milteliai, skystis, liepsna ar dulkės aplink Jūsų rainelę yra DI sukurta medžiaga iš bendros bibliotekos, todėl kito kliento kūrinyje gali būti tas pats elementas. Jūsų rainelė išlaiko Jūsų nuotraukos spalvas, raštą ir išdėstymą; smulkiausias skaidulas, kaip aprašyta aukščiau, atkuria DI.',
  hu:
    'Egyes stílusoknál az Ön íriszét körülvevő púder, folyadék, láng vagy por egy közös könyvtárból származó, mesterséges intelligencia által készített anyag, ezért egy másik vásárló alkotásában ugyanaz a darab is szerepelhet. Az Ön íriszének megmaradnak a fotója színei, mintázata és elrendezése; a legfinomabb rostokat, a fent leírtak szerint, a mesterséges intelligencia állítja helyre.',
  hr:
    'U nekim stilovima prah, tekućina, plamen ili prašina oko vaše šarenice materijal je koji je izradila umjetna inteligencija, iz zajedničke biblioteke, pa slika drugog kupca može sadržavati isti komad. Vaša šarenica zadržava boje, uzorak i raspored s vaše fotografije; najfinija vlakna obnavlja umjetna inteligencija, kako je gore opisano.',
  fi:
    'Joissakin tyyleissä iiristänne ympäröivä jauhe, neste, liekki tai pöly on tekoälyn tekemää materiaalia yhteisestä kirjastosta, joten toisen asiakkaan taideteoksessa voi olla sama pala. Iiriksenne säilyttää valokuvanne värit, kuvion ja asettelun; hienoimmat säikeet entisöidään tekoälyllä, kuten edellä on kuvattu.',
  et:
    'Mõnes stiilis on pulber, vedelik, leek või tolm teie iirise ümber tehisintellekti loodud materjal ühisest kogust, seega võib teise kliendi kunstiteos sisaldada sama tükki. Teie iiris säilitab teie foto värvid, mustri ja paigutuse; kõige peenemad kiud taastab tehisintellekt, nagu eespool kirjeldatud.',
  lv:
    'Dažos stilos pulveris, šķidrums, liesma vai putekļi ap jūsu varavīksneni ir mākslīgā intelekta radīts materiāls no kopīgas bibliotēkas, tāpēc cita klienta mākslas darbā var būt tas pats elements. Jūsu varavīksnene saglabā jūsu fotogrāfijas krāsas, rakstu un izvietojumu; vissmalkākās šķiedras, kā aprakstīts iepriekš, atjauno mākslīgais intelekts.',
  fr:
    'Dans certains styles, la poudre, le liquide, la flamme ou la poussière autour de votre iris sont une matière créée par IA, issue d’une bibliothèque commune\u00a0: l’œuvre d’un autre client peut donc contenir le même élément. Votre iris garde les couleurs, le motif et la disposition de votre photo\u00a0; les fibres les plus fines sont restaurées par IA, comme indiqué plus haut.',
};

/** The same sentence in the register of the PAGES (the landing's Reveal box and the result of /try, release review H-M1: the page said "we never hide what the AI
 *  does" and the shared library was named only in the terms). English, German, Lithuanian and Croatian address the visitor the same way on a page as in a legal text, so
 *  those four are the legal sentence itself; the Hungarian pages say "te" (the legal texts say "Ön"), so the Hungarian page sentence is its own wording.
 *  Nothing at run time reads this table: each page carries the words in its own dictionary (the landing's src/landing/copy/<lang>.json, /try's src/try/copy*.ts),
 *  and scripts/check_texts.mjs (item 12) holds those words equal to it while AI_MATERIAL_PUBLISHED is true. */
export const AI_MATERIAL_PAGE: Readonly<Record<Lang, string>> = {
  en: AI_MATERIAL.en,
  de: AI_MATERIAL.de,
  lt: AI_MATERIAL.lt,
  hr: AI_MATERIAL.hr,
  // the Finnish pages say "sinä" (the legal texts say "te"), so the Finnish page sentence is its own wording, as the Hungarian one
  fi:
    'Joissakin tyyleissä iiristäsi ympäröivä jauhe, neste, liekki tai pöly on tekoälyn tekemää materiaalia yhteisestä kirjastosta, joten toisen asiakkaan taideteoksessa voi olla sama pala. Iiriksesi säilyttää valokuvasi värit, kuvion ja asettelun; hienoimmat säikeet entisöidään tekoälyllä, kuten edellä on kuvattu.',
  // the Estonian pages say "sina" (the legal texts say "teie"), so the Estonian page sentence is its own wording too
  et:
    'Mõnes stiilis on pulber, vedelik, leek või tolm sinu iirise ümber tehisintellekti loodud materjal ühisest kogust, seega võib teise kliendi kunstiteos sisaldada sama tükki. Sinu iiris säilitab sinu foto värvid, mustri ja paigutuse; kõige peenemad kiud taastab tehisintellekt, nagu eespool kirjeldatud.',
  lv: AI_MATERIAL.lv,
  fr: AI_MATERIAL.fr,
  hu:
    'Egyes stílusoknál az íriszedet körülvevő púder, folyadék, láng vagy por egy közös könyvtárból származó, mesterséges intelligencia által készített anyag, ezért egy másik vásárló alkotásában ugyanaz a darab is szerepelhet. Az íriszednek megmaradnak a fotód színei, mintázata és elrendezése; a legfinomabb rostokat, a fent leírtak szerint, a mesterséges intelligencia állítja helyre.',
};

/** The sentence as a block of a legal text: [] until it is published. */
export const aiBlocks = (lang: Lang): string[] => (AI_MATERIAL_PUBLISHED ? [AI_MATERIAL[lang]] : []);

/** The sentence for the end of a line of running text (a space in front of it), '' until it is published. */
export const aiSentence = (lang: Lang): string => (AI_MATERIAL_PUBLISHED ? ` ${AI_MATERIAL[lang]}` : '');
