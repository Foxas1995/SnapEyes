// Privatumo politika (BDAR 13 straipsnis): the Lithuanian twin of `en` in src/legal/docs/privacy.ts,
// same section ids and blocks in the same order. Written from the same facts as the English file (see its header:
// what the code really does on 2026-09-29) and to be kept in step with it. GDPR is "BDAR" (Bendrasis duomenų apsaugos
// reglamentas) and its articles are cited the Lithuanian way ("BDAR 6 straipsnio 1 dalies f punktas").
// Not reviewed by a lawyer. Keep every sentence true when the code or a service changes.
import type { LegalDoc } from '../types';
import { ORDER_EMAIL_SENDER, WITHDRAWAL_ONLINE } from '../../shared/legal';
import { MAIL, SELLER, address, company } from '../facts';

const companyLt = company('lt');
const addressLt = address('lt');
const WITHDRAWAL_ONLINE_LT = WITHDRAWAL_ONLINE.lt;

// What the online withdrawal function keeps (the "withdrawal" section), as WITHDRAW_PRIVACY.en
const WITHDRAW_PRIVACY_LT = `Jei sutarties atsisakote mūsų internetine funkcija (mygtukas „${WITHDRAWAL_ONLINE_LT.button}“, žr. [Teisė atsisakyti sutarties](doc:withdrawal#online)), Jūsų pareiškimą apie sutarties atsisakymą saugome kartu su Jūsų užsakymu: Jūsų vardą ir pavardę, el. pašto adresą, užsakymo numerį, pareiškimo tekstą ir jo gavimo datą bei laiką. Juo naudojamės, kad sustabdytume darbą su Jūsų failu, jei dar nepradėjome, el. paštu atsiųstume Jums gavimo patvirtinimą su pareiškimo turiniu, data ir laiku ir grąžintume pinigus. Be to, kiekvieną pareiškimą gauname el. paštu: po vieną arba, jei pareiškimas neatitinka nė vieno mūsų užsakymo ar susijęs su niekada neapmokėtu užsakymu, vienoje dienos suvestinėje. Jei sutarties atsisakymas įsigalioja, mūsų kasdienis automatinis valymas ištrina Jūsų užsakymo vaizdus, kai nuo sutarties atsisakymo praeina 14 dienų (jei Jūsų mokėjimas dar buvo apdorojamas, tik jam pasibaigus); užsakymo įrašas su Jūsų pareiškimu lieka (žr. [Kiek laiko saugome Jūsų duomenis](#retention)). Jei Jūsų pateikti duomenys neatitinka nė vieno mūsų užsakymo (be nuorodos iš Jūsų užsakymo puslapio ar sutarties atsisakymo nuorodos užsakymo patvirtinimo el. laiške el. pašto adresas turi būti tas, kurį nurodėte apmokėjimo metu), pareiškimą saugome atskirai, patikriname rankiniu būdu, vis tiek el. paštu atsiunčiame Jums gavimo patvirtinimą (laikydamiesi skyriuje [Sutarties atsisakymas internetu](doc:withdrawal#online) nurodytų piktnaudžiavimo prevencijos ribų) ir automatiškai jį ištriname praėjus maždaug 13 mėnesių nuo mėnesio, kurį jį gavome, pabaigos.`;

// The admin log and the admin sign-in guard, as ADMIN_LOG.en
const ADMIN_LOG_LT = {
  log: 'Kai tvarkome užsakymą savo administravimo skydelyje, pavyzdžiui, po kokybės patikros išleidžiame failą, dar kartą išsiunčiame el. laišką, grąžiname pinigus ar ištriname failus, skydelis padaro įrašą mūsų administravimo žurnale: kas padaryta, kada, kokiam užsakymo numeriui ir kuo baigėsi. Administravimo žurnale nėra vaizdų, el. pašto adresų ir nuorodų. Teisinis pagrindas: mūsų teisėtas interesas saugiai ir atsekamai tvarkyti užsakymus (BDAR 6 straipsnio 1 dalies f punktas). Žurnalas automatiškai ištrinamas po 24 mėnesių; įrašai apie užsakymą taip pat saugomi kartu su to užsakymo įrašu tol, kol saugomas pats įrašas (žr. [Kiek laiko saugome Jūsų duomenis](#retention)).',
  signin: 'Mūsų administravimo skydelis skirtas tik mums. Kad niekas negalėtų atspėti jo rakto, po nesėkmingo prisijungimo išsaugoma IP adreso, iš kurio jis atliktas, maiša, sudaryta slaptu raktu, bet niekada ne pats adresas; ji automatiškai ištrinama po 2 dienų. Teisinis pagrindas: mūsų teisėtas interesas užtikrinti savo sistemų saugumą (BDAR 6 straipsnio 1 dalies f punktas).',
};

// The admin panel's usage statistics and its admin log, as OPS.en
const OPS_LT = {
  events:
    'Kad matytume, ar paslauga veikia, kaip greitai ir kiek kainuoja, mūsų serveris mūsų privačioje Supabase saugykloje ES įrašo nedidelius techninius įvykius. Pavyzdžiui: kad nuotrauka buvo patikrinta (su rezultatu, pavyzdžiui, „akis nerasta“, įrenginio rūšimi, pavyzdžiui, iPhone, Android ar kompiuteris, informacija, ar nuotrauka padaryta kamera, ar paimta iš galerijos, ir puslapio kalba), kad buvo pašalinti atspindžiai, kad buvo sukurta peržiūra ar užsakytas failas ir kiek laiko tai užtruko, arba kad užklausa nepavyko (su jos klaidos kodu). Kol bandome kainas, įvykiai taip pat nurodo, kuris kainoraštis (trumpas kodas) buvo parodytas, peržiūrėtas, atidarytas apmokėjimui ar apmokėtas, o apmokėto užsakymo atveju ir sumą. Mūsų administravimo skydelis juos mums rodo, dažniausiai kaip dienos suvestines.',
  counter:
    'Kad matytume, kiek žmonių pasiekia kiekvieną svetainės žingsnį, mūsų serveris taip pat skaičiuoja žingsnius, kuriuos pasiekia puslapis: kad atidarytas pirmasis puslapis, kad atidarytas nuotraukos puslapis, kad paspaustas kameros mygtukas ir ar kamera įsijungė, kad pasirinkta ar padaryta nuotrauka, kad parodyta peržiūra (su sekundėmis, kurių jai prireikė nuo nuotraukos), kad ekrane buvo matoma kūrinio kaina, kad pirkimo kortelėje buvo parodyta, jog užsakymai dar neatidaryti, kad paspaustas pirkimo mygtukas, kad atidarytas užsakymo puslapis, kad atidarytas dovanų kuponų puslapis ir paspaustas jo pirkimo mygtukas ir, lietuviškame, latviškame, estiškame, vengriškame ir prancūziškame puslapiuose, kad nurodytas el. pašto adresas (pats adresas niekada), kad paprašyta nuorodos vėlesniam kartui ir kad apsilankyta per mūsų laiško nuorodą. Kiekvienas skaičiavimas yra nedidelis skaičių ir trumpų kodų įrašas: žingsnis, puslapio kalba, rinka (valiuta), įrenginio rūšis (iPhone, Android ar kompiuteris), naršyklės rūšis (pavyzdžiui, Chrome, Safari arba Facebook ar Instagram programėlės įmontuota naršyklė) ir šalis (dvi raidės, kurias Vercel nustato pagal Jūsų IP adresą). Įrenginiui ir naršyklei nustatyti mūsų serveris akimirkai nuskaito Jūsų naršyklės identifikatorių (user agent), o kad sulaikytų klientą, siunčiantį per daug skaičiavimų, mažiau nei minutę savo atmintyje laiko Jūsų IP adreso maišą, sudarytą raktu, kuris prarandamas, kai serveris paleidžiamas iš naujo; nė vieno iš jų nesaugome. Šiuose skaičiavimuose nenaudojamas slapukas ar lankytojo numeris ir nėra IP adreso, naršyklės identifikatoriaus, puslapio adreso ar nuorodos, iš kurios atėjote, todėl jų su Jumis susieti neįmanoma. Savo administravimo skydelyje matome juos susumuotus pagal dienas.',
  campaign:
    'Jei pas mus patenkate per reklamą ar mūsų nuorodą su kampanijos kodu arba iš kitos svetainės, Jūsų naršyklė laiko tą kodą visą apsilankymo laiką (žr. [Slapukai ir vietinė saugykla](#storage)), o aukščiau minėti skaičiavimai, nuotraukų patikros ir peržiūros, mokėjimo puslapis ir Jūsų užsakymas jį perima, kad matytume, kuri reklama atvedė iki kurio žingsnio, kiek kainavo žingsnis ir kokį užsakymą ji atnešė. Kodas vienodas visiems, kurie sekė ta pačia reklama, ir neišvestas iš Jūsų.',
  feedback:
    'Rezultato ekrane ir kortelėje, kuri prašo kitos nuotraukos, nedidelė atsiliepimų dėžutė siūlo šešis atsakymus (pavyzdžiui, „Man labai patinka“ arba „Spalvos neatrodo teisingos“) ir, jei norite, iki 300 simbolių tekstą. Nieko nesiunčiama, kol nepaspaudžiate „Siųsti“. Dėžutėje nėra lauko Jūsų vardui ar el. pašto adresui: prašome jų nerašyti, taip pat telefono numerių ar nuorodų. Kai paspaudžiate „Siųsti“, mūsų serveris Jūsų atsakymą įrašo kaip dar vieną nedidelį kodų įvykį (atsakymas, stilius, kuris buvo ekrane, arba priežastis, dėl kurios nuotrauka buvo atmesta, akių skaičius, ar buvo tekstas, ir tos pačios detalės kaip aukščiau aprašytuose žingsnių skaičiavimuose: kampanijos kodas, puslapio kalba, rinka, įrenginio ir naršyklės rūšis bei šalis). Tekstas saugomas atskirai, su tais kodais ir daugiau niekuo, ir tik jei praeina patikrą: tekstas, kuriame yra ženklas „@“, telefono numeris, nuoroda arba kuris atrodo kaip šlamštas, nesaugomas (Jūsų atsakymas vis tiek skaičiuojamas). Tekstus skaitome savo administravimo skydelyje; atsakyti negalime, nes nežinome, kas juos parašė. Kiekvienas tekstas automatiškai ištrinamas po 90 dienų, o anksčiau jį galime ištrinti ir patys. Kadangi dėžutėje niekas Jūsų neidentifikuoja, savo tekstą vėliau galėtume rasti tik tada, jei pasakytumėte, kas jame buvo parašyta. Dėžutė nieko neįrašo į Jūsų naršyklę.',
  content:
    '**Šiuose įvykiuose nėra jokio vaizdo, Jūsų įvesto teksto (atsiliepimų dėžutėje parašytas tekstas saugomas atskirai, kaip aprašyta aukščiau), vardo, el. pašto adreso, IP adreso, naršyklės identifikatoriaus (user agent) ir nuorodos.** Nemokamos peržiūros įvykių su Jumis susieti neįmanoma. Tik įvykiuose apie apmokėto užsakymo failo kūrimą yra ir to užsakymo numeris, kad galėtume rasti lėtą ar nepavykusį kūrimą; per mūsų užsakymų įrašus šis numeris susijęs su Jūsų užsakymu.',
  basis:
    'Teisinis pagrindas: mūsų teisėtas interesas patikimai teikti paslaugą, rasti gedimus, kontroliuoti jos sąnaudas ir sužinoti, kas lankytojams nepatinka (BDAR 6 straipsnio 1 dalies f punktas). Įvykiai ir iš jų sudarytos dienos suvestinės automatiškai ištrinami po 12 mėnesių, atsiliepimų dėžutės tekstai po 90 dienų. Bet kada galite nesutikti su tokiu tvarkymu (žr. [Jūsų teisės](#rights)).',
  admin: ADMIN_LOG_LT.log,
  signin: ADMIN_LOG_LT.signin,
  previewcap: 'Kad nemokama peržiūra liktų prieinama visiems, iš vieno interneto ryšio per dieną galima sukurti ribotą peržiūrų skaičių. Kiekvienai peržiūrai mūsų serveris išsaugo IP adreso, iš kurio ji sukurta, ir dienos maišą, sudarytą slaptu raktu, bet niekada ne patį adresą: iš jos adreso atkurti negalima, o kitą dieną tas pats adresas duoda kitą maišą. Šie įrašai automatiškai ištrinami po 2 dienų. Teisinis pagrindas: mūsų teisėtas interesas išlaikyti nemokamą peržiūrą prieinamą ir kontroliuoti jos sąnaudas (BDAR 6 straipsnio 1 dalies f punktas).',
};

const repLt = SELLER.representative ? ` Jai atstovauja ${SELLER.representative}.` : '';
const senderLt = ORDER_EMAIL_SENDER === 'Hostinger' ? [] : [`${ORDER_EMAIL_SENDER}: el. laiškų apie Jūsų užsakymą siuntimas (Jūsų užsakymo puslapio nuoroda, užsakymo patvirtinimas ir, jei atsisakote sutarties, gavimo patvirtinimas), o lietuviškame, latviškame, estiškame, vengriškame ir prancūziškame puslapiuose laiškų su Jūsų peržiūra siuntimas. Šios paslaugos serveriai gali būti už ES ribų.`];
const hostingerLt = ORDER_EMAIL_SENDER === 'Hostinger'
  ? 'Hostinger: mūsų el. paštas, pašto dėžutė info@snapeyes.com, įskaitant el. laiškus apie Jūsų užsakymą.'
  : 'Hostinger: mūsų pašto dėžutė info@snapeyes.com.';

export const lt: LegalDoc = {
  title: 'Privatumo politika',
  description:
    'Kaip SnapEyes tvarko Jūsų akies nuotrauką, Jūsų peržiūrą ir, jei užsisakote, Jūsų užsakymo duomenis: ką tvarkome, kodėl, kokiomis paslaugomis, kiek laiko ir kokias teises turite.',
  lead:
    'Ši politika paaiškina, kas vyksta su Jūsų duomenimis, kai naudojatės svetaine snapeyes.com: nemokama peržiūra ir, jei užsisakote, Jūsų skaitmeniniu kūriniu. Trumpai: Jūsų nuotrauka naudojama Jūsų kūriniui sukurti ir jo kokybei tikrinti, niekada kieno nors tapatybei nustatyti ir niekada DI mokyti. Nemokamas peržiūras saugome iki 30 dienų, kad galėtume tikrinti ir gerinti jų kokybę, tada ištriname. Apmokėtų užsakymų failai saugomi 12 mėnesių, kad galėtumėte juos vėl atsisiųsti, tada ištrinami.',
  toc: true,
  numbered: true,
  sections: [
    {
      id: 'controller',
      title: 'Kas atsako už Jūsų duomenis',
      blocks: [
        `Jūsų duomenų valdytojas yra ${companyLt} (įmonės kodas ${SELLER.code}), ${addressLt}. SnapEyes yra jos prekės ženklas.${repLt}`,
        `Visais privatumo klausimais ir norėdami pasinaudoti bet kuria savo teise, rašykite adresu ${MAIL}. Duomenų apsaugos pareigūno nesame paskyrę.`,
      ],
    },
    {
      id: 'website',
      title: 'Kai lankotės svetainėje',
      blocks: [
        'Kai atidarote svetainės snapeyes.com puslapį, Jūsų naršyklė mūsų prieglobos paslaugų teikėjui Vercel siunčia techninius duomenis, pavyzdžiui, Jūsų IP adresą, datą ir laiką, užklaustą puslapį ir naršyklės tipą (user agent). Vercel šių duomenų reikia puslapiui pateikti ir paslaugai apsaugoti nuo atakų. Jie trumpai saugomi serverio žurnaluose ir tada ištrinami.',
        'Kad galėtume pasiūlyti kainas Jūsų valiuta, mūsų serveris taip pat gali nuskaityti šalį, kurią Vercel nustato pagal Jūsų IP adresą (pavyzdžiui, „AU“). Ji naudojama tam pasiūlymui ir niekada nekeičia Jūsų matomų kainų. Ji nesaugoma su niekuo, kas galėtų Jus atpažinti: vienintelis jos pėdsakas yra dvi šalies raidės mūsų anoniminiuose skaičiavimuose (žr. [Paslaugos statistika ir mūsų administravimo žurnalas](#operations)).',
        'Teisinis pagrindas: mūsų teisėtas interesas turėti saugią ir veikiančią svetainę (BDAR 6 straipsnio 1 dalies f punktas).',
        'Mūsų šriftai teikiami iš mūsų pačių serverio, todėl jokie duomenys nepatenka į Google Fonts ar kitą šriftų paslaugą. Mūsų pačių anoniminė paslaugos statistika aprašyta skyriuje [Paslaugos statistika ir mūsų administravimo žurnalas](#operations). Iš kitų įmonių priemonių šioje svetainėje naudojame vieną, Meta pikselį mūsų reklamai: žr. [Meta pikselis ir mūsų reklama](#meta).',
      ],
    },
    {
      id: 'preview',
      title: 'Jūsų nemokama peržiūra',
      blocks: [
        'Kad sukurtume Jūsų peržiūrą, iš savo naršyklės mūsų serverio funkcijoms siunčiate vieną ar kelias akies nuotraukas. Ten nuotrauka apdorojama atmintyje: randame rainelę, ją iškerpame, patikriname, ar ji pakankamai ryški ir šviesi, pašaliname atspindžius, su Google Gemini API atkuriame smulkias skaidulas ir perteikiame rainelę Jūsų matomais stiliais. Rezultatas grįžta į Jūsų naršyklę. Visi duomenų perdavimai šifruojami (HTTPS).',
        '**Nemokamos peržiūros kopiją saugome iki 30 dienų.** Mūsų serveris mūsų privačioje Supabase saugykloje ES išsaugo: Jūsų siunčiamas nuotraukas (sumažintas, ilgoji kraštinė ne daugiau kaip 1280 pikselių), aplink rainelę iškirptą kvadratą, jo atkūrimą, Jums parodytas peržiūras ir anoniminius kodus: ką parodė mūsų patikros (pavyzdžiui, ar nuotrauką buvo galima panaudoti, o jei ne, kodėl), stilių, laiką ir tą pačią anoniminę informaciją kaip mūsų paslaugos statistikoje (kampanijos kodą, įrenginio ir naršyklės rūšį, kalbą ir šalį). Jas saugome, kad galėtume tikrinti ir gerinti peržiūrų kokybę ir išsiaiškinti, kodėl nuotraukos nepavyksta. Jas matome tik mes, savo administravimo skydelyje. Jos nesiejamos su Jūsų vardu ar IP adresu, o su el. pašto adresu tik tada, jei jį nurodote mūsų lietuviškame, latviškame, estiškame, vengriškame ar prancūziškame puslapyje (žr. toliau), ir, kaip ir visa kita, niekada nenaudojamos kieno nors tapatybei nustatyti, neparduodamos ir nenaudojamos DI mokyti. Mūsų kasdienis valymas jas automatiškai ištrina ne vėliau kaip po 30 dienų. Peržiūra taip pat lieka Jūsų naršyklėje, kol uždarote puslapį (kol esate mokėjimo puslapyje, Jūsų naršyklės skirtuko sesijos saugykloje: žr. [Slapukai ir vietinė saugykla](#storage)), nebent ją išsisaugote patys. Kai pradedate užsakymą, rainelės iškarpą ir patvirtintą peržiūrą dar saugome kartu su užsakymu: žr. [Kai užsisakote](#orders).',
        'Google apdoroja vaizdą, kad jį atkurtų. Naudojamės mokama Google API paslauga, pagal kurios sąlygas Google nenaudoja vaizdų savo produktams tobulinti ar savo modeliams mokyti. Google gali ribotą laiką saugoti užklausas, tik piktnaudžiavimui nustatyti ir įstatymų reikalaujamiems atskleidimams.',
        'Teisinis pagrindas: Jūs prašote sukurti peržiūrą, o tam reikalinga nuotrauka (BDAR 6 straipsnio 1 dalies b punktas, veiksmai, atliekami Jūsų prašymu).',
        `Šios kopijos teisinis pagrindas: mūsų teisėtas interesas tikrinti ir gerinti peržiūrų kokybę ir išsiaiškinti, kodėl nuotraukos nepavyksta (BDAR 6 straipsnio 1 dalies f punktas). Bet kada galite tam prieštarauti arba paprašyti ją ištrinti: parašykite ${MAIL} ir nurodykite apytikslę savo apsilankymo datą ir laiką, kad galėtume ją rasti.`,
        '**Lietuviškame, latviškame, estiškame, vengriškame ir prancūziškame puslapiuose prieš parodydami peržiūrą paprašome Jūsų el. pašto adreso;** kitų kalbų puslapiuose neprašome. Atsiunčiame Jums peržiūros paveikslą su nuoroda, kuri ją vėl atveria, ir ne daugiau kaip tris priminimus. Jei nuotrauka nepavyko ir Jūs to paprašote, atsiunčiame vieną laišką su nuoroda pabandyti dar kartą. Kiekviename laiške yra nuoroda, kuri vienu paspaudimu sustabdo visus laiškus, o užsisakius priminimai liaujasi. Tam 30 dienų savo privačioje Supabase saugykloje ES saugome: Jūsų el. pašto adresą, rainelės iškarpą, atkurtą rainelę užantspauduotą (užšifruotą), Jums siųstus paveikslus, stilių, puslapio kalbą, rinką, tą pačią anoniminę informaciją kaip paslaugos statistikoje ir Jūsų apsilankymo numerį, kuris juos sieja su aukščiau aprašyta kopija. Po 30 dienų mūsų kasdienis valymas juos automatiškai ištrina, o Jūsų prašymu ištriname anksčiau. Laiškai siunčiami per Resend, jų paveikslą sukuria mūsų serveris. Jei atsisakote laiškų, saugome tik slaptu raktu sudarytą Jūsų adreso maišos reikšmę, kad daugiau jam neberašytume; jei užsisakote, tokią reikšmę saugome 60 dienų, kad priminimai liautųsi. Kad tuo nebūtų piktnaudžiaujama, mūsų serveris 2 dienas saugo slaptu raktu sudarytą IP adreso ir dienos maišos reikšmę. Teisinis pagrindas: Jūs prašote peržiūros ir mes ją Jums atsiunčiame (BDAR 6 straipsnio 1 dalies b punktas); priminimams mūsų teisėtas interesas priminti apie Jūsų kūrinį (BDAR 6 straipsnio 1 dalies f punktas). Priminimų galite bet kada atsisakyti vienu paspaudimu bet kuriame laiške arba parašę mums.',
        'Mūsų programa automatiškai nusprendžia, ar nuotrauką galima panaudoti (pavyzdžiui, kai ji per neryški ar per tamsi). Šis sprendimas nesukelia Jums jokių teisinių ar panašiai reikšmingų pasekmių: galite tiesiog padaryti kitą nuotrauką.',
      ],
    },
    {
      id: 'iris',
      title: 'Jūsų rainelė niekada nenaudojama tapatybei nustatyti',
      blocks: [
        'Teoriškai pagal rainelę galima atpažinti žmogų. Mes to nedarome. Niekada nekuriame, nelyginame ir nesaugome rainelės šablono ar kito biometrinio identifikatoriaus, niekada nenaudojame Jūsų vaizdų kieno nors tapatybei nustatyti ar patikrinti, niekada jų neparduodame ir niekada nenaudojame DI mokyti, nei savo, nei kieno nors kito.',
        'Naudokite tik savo akį arba kito žmogaus akį, jei jis su tuo sutiko. Vaiko atveju sutikti turi vienas iš tėvų, globėjas ar rūpintojas.',
        'Jei pridedate kitų žmonių akis (pavyzdžiui, poros kūriniui), jų vaizdus tvarkome tik tam kūriniui, su kuriuo jie sutiko, sukurti. Teisinis pagrindas: Jūsų ir mūsų teisėtas interesas sukurti tą kūrinį (BDAR 6 straipsnio 1 dalies f punktas). Parodykite jiems šią politiką.',
      ],
    },
    {
      id: 'measurements',
      title: 'Techniniai matavimai (be vaizdų)',
      blocks: [
        'Su kiekviena nuotrauka mūsų serveris į savo žurnalus įrašo vieną eilutę, kad galėtume tobulinti fotografavimo patarimus ir paslaugos kokybę. Joje yra nuotraukos matavimai (pavyzdžiui, rainelės dydis pikseliais, ryškumas, šviesumas, šviesos spalvinis atspalvis ir tai, ar nuotrauką buvo galima panaudoti), techniniai duomenys apie Jūsų įrenginį (naršyklės tipas ir versija, ekrano dydis, ar nuotrauka padaryta kamera, ar paimta iš galerijos) ir, jei atsakote į mūsų neprivalomus klausimus apie kadrą, Jūsų atsakymai. Joje nėra vaizdo, vardo ir kontaktinių duomenų.',
        'Šios žurnalo eilutės trumpai saugomos pas mūsų prieglobos paslaugų teikėją ir tada ištrinamos. Teisinis pagrindas: mūsų teisėtas interesas tobulinti paslaugą (BDAR 6 straipsnio 1 dalies f punktas). Bet kada galite nesutikti su tokiu tvarkymu (žr. [Jūsų teisės](#rights)).',
      ],
    },
    {
      id: 'operations',
      title: 'Paslaugos statistika ir mūsų administravimo žurnalas',
      blocks: [OPS_LT.events, OPS_LT.counter, OPS_LT.campaign, OPS_LT.feedback, OPS_LT.content, OPS_LT.basis, OPS_LT.admin, OPS_LT.signin, OPS_LT.previewcap],
    },
    {
      id: 'meta',
      title: 'Meta pikselis ir mūsų reklama',
      blocks: [
        'Reklamuojamės Facebook ir Instagram. Kad sužinotume, kurios mūsų reklamos atveda lankytojų ir užsakymų, ir kad Meta galėtų jas rodyti žmonėms, kuriuos jos greičiausiai sudomins, mūsų puslapiuose naudojamas Meta pikselis, bendrovės Meta Platforms Ireland Limited, Merrion Road, Dublin 4, D04 X2K5, Airija („Meta“) priemonė. Jis veikia mūsų puslapiuose kiekvienam lankytojui; iš anksto Jūsų dėl to neklausiame.',
        'Pikselis praneša Meta, kai atidaromas puslapis, kai atidaromas nuotraukos puslapis, kai Jums parodoma nemokama peržiūra, kai pereinate į mokėjimo puslapį ir kai atliekamas mokėjimas, nurodydamas mokėjimo sumą, valiutą ir tai, ar jis buvo už kūrinį, dovanų kuponą ar spaudinį. Su kiekvienu tokiu pranešimu Jūsų naršyklė, kaip ir su bet kuria užklausa, siunčia Meta Jūsų IP adresą ir naršyklės identifikatorių (user agent), puslapio ir puslapio, iš kurio atėjote, adresą bei toliau aprašytus Meta slapukus. Iš mūsų užsakymo puslapio ir dovanų kuponų puslapio siunčiamas tik puslapio kelias („/order“, „/gift“), niekada visas jo adresas, kuriame yra Jūsų užsakymo raktas ar Jūsų mokėjimo numeris. Jei naudojatės Facebook ar Instagram, Meta gali šiuos pranešimus susieti su Jūsų paskyra.',
        '**Meta niekada nesiunčiame Jūsų nuotraukos, rainelės, akių spalvos, pasirinkto stiliaus, Jūsų pridėtų vardų ar datos, Jūsų kūrinio ar jokio kito vaizdo.** Automatinės pikselio funkcijos, kurios nuskaitytų puslapio mygtukus ir formų laukus, išjungtos.',
        'Meta scenarijus, kurį Jūsų naršyklė iš connect.facebook.net įkelia tik tada, kai jau įkeltas mūsų puslapis, svetainėje snapeyes.com nustato du slapukus: „_fbp“, atsitiktinį numerį, pagal kurį Meta atpažįsta Jūsų naršyklę per vėlesnius apsilankymus, saugomą 90 dienų nuo Jūsų paskutinio apsilankymo, ir tik tada, kai atėjote per nuorodą su Meta paspaudimo numeriu („fbclid“, pavyzdžiui, iš reklamos), „_fbc“, kuriame yra tas numeris, taip pat 90 dienų. Jei atėjote per tokią nuorodą, o Jūsų naršyklėje slapuko „_fbc“ nėra, mūsų puslapis paspaudimo numerį laiko Jūsų naršyklės skirtuko sesijos saugykloje raktu „snapeyes.fbc“, kol skirtuką uždarote. Pranešimai siunčiami į www.facebook.com. Mūsų užsakymo puslapis ir dovanų kuponų puslapis Meta scenarijaus neįkelia: savo pranešimus jie siunčia pavienėmis užklausomis į www.facebook.com.',
        'Kai sumokate už kūrinį, dovanų kuponą ar spaudinį, mūsų serveris apie mokėjimą dar praneša Meta tiesiogiai (per Meta Conversions API), kad jis būtų įskaitytas ir tada, kai pranešimas iš Jūsų naršyklės nepasiekia Meta. Šiame pranešime yra: kad atliktas mokėjimas, kada, jo suma ir valiuta, ar jis buvo už kūrinį, kuponą ar spaudinį, puslapio kelias („/order“ arba „/gift“), el. pašto adreso, kuriuo mokėjote, maiša (SHA-256: iš jos adreso atkurti negalima, tačiau Meta gali ją palyginti su savo naudotojų adresų maišomis), Jūsų šalis (pagal Jūsų mokėjimo duomenis arba pasirinktas kainas) ir slapukų „_fbp“ bei „_fbc“ reikšmės, IP adresas ir naršyklės identifikatorius, kuriuos Jūsų naršyklė turėjo atidarydama mokėjimo puslapį. Abu to paties mokėjimo pranešimai turi tą patį numerį, kad Meta jį įskaitytų vieną kartą. Kad mūsų serveris juos turėtų mokėjimo metu, šios keturios reikšmės kartu su mokėjimo puslapiu keliauja į Stripe mokėjimo metaduomenyse ir lieka su Stripe mokėjimo įrašu (žr. [Kai užsisakote](#orders)); niekur kitur jų nesaugome.',
        'Šiuos pranešimus naudojame tam, kad įvertintume, kurios mūsų reklamos veikia, ir rodytume jas žmonėms, kuriuos jos greičiausiai sudomins. Teisinis pagrindas: mūsų teisėtas interesas vertinti ir nukreipti savo reklamą (BDAR 6 straipsnio 1 dalies f punktas). Už šių duomenų rinkimą mūsų svetainėje ir jų perdavimą Meta mes ir Meta atsakome kaip bendri duomenų valdytojai (BDAR 26 straipsnis) pagal Meta verslo priemonių sąlygas, ir savo teisėmis galite pasinaudoti kreipdamiesi į bet kurį iš mūsų. Ką Meta vėliau daro su duomenimis, Meta sprendžia kaip savarankiškas duomenų valdytojas pagal savo privatumo politiką; Meta gali juos tvarkyti JAV, remdamasi ES ir JAV duomenų privatumo sistema.',
        'Bet kada galite nesutikti su tokiu tvarkymu: parašykite mums (žr. [Jūsų teisės](#rights)). Meta slapukus ir sesijos saugyklą taip pat galite ištrinti ar užblokuoti naršyklės nustatymuose arba naudoti naršyklę ar plėtinį, kurie tokias priemones blokuoja; mūsų svetainė be jų veikia taip pat. Savo Facebook ar Instagram paskyroje (paskyrų centre, reklamos nuostatose) galite pasirinkti, ar Meta gali naudoti informaciją iš kitų svetainių, kad rodytų Jums reklamą.',
      ],
    },
    {
      id: 'orders',
      title: 'Kai užsisakote',
      blocks: [
        'Kai pradedate užsakymą, į mūsų privačią saugyklą įkeliami du kiekvienos akies vaizdai, kad Jūsų failas būtų sukurtas būtent iš to, ką matėte: iš Jūsų nuotraukos iškirptas kvadratas aplink rainelę (su pašalintais atspindžiais) ir Jūsų patvirtinta peržiūra. Kartu saugome trumpą matavimų, atliktų iš tos peržiūros, įrašą (spalvas aplink Jūsų rainelę, spalvos klasę, vyzdžio formą, dvi kokybės reikšmes ir peržiūros kodą). Jame nėra vaizdo, ir jis ištrinamas kartu su vaizdais. **Užsakymo įraše visos Jūsų telefono nuotraukos nesaugome;** nemokamai peržiūrai siųstų nuotraukų kopiją saugome atskirai iki 30 dienų (žr. [Jūsų nemokama peržiūra](#preview)). Užsakymo, kuris neapmokamas per 24 valandas, apmokėti nebegalima. Tada kartą per dieną veikiantis automatinis valymas ištrina jo vaizdus ir įrašus, paprastai per dvi dienas nuo užsakymo ir ne vėliau kaip per 30 dienų.',
        'Kad įkėlimai neviršytų ribų, mūsų serveris kiekvienam įkėlimui dar įrašo nedidelę žymę (jo dydį, dieną ir užsakymo numerį, be vaizdo). Šios žymės automatiškai ištrinamos po kelių dienų.',
        'Kad parduotume ir pristatytume Jūsų kūrinį, tvarkome: užsakymą (užsakymo numerį, datą, akis, stilių, išdėstymą, akių tvarką, Jūsų pridėtus vardus, datą ar užrašą, kalbą, kainą), Jūsų el. pašto adresą (jį įvedate mokėjimo puslapyje), iš Stripe gaunamą mokėjimo būseną, Jūsų sutikimą, kad pradėtume iš karto (žr. [Teisė atsisakyti sutarties](doc:withdrawal)), ir Jūsų užsakymo failus: du minėtus kiekvienos akies vaizdus, kiekvienos akies 4096 px atvaizdą ir baigtą kūrinį su techniniais kokybės įrašais.',
        'Šiuos failus saugome privačioje Supabase saugykloje, esančioje ES. Juos pasiekiate per savo užsakymo puslapį, kurio nuorodą atsiunčiame Jums el. paštu; joje yra privatus raktas, todėl kiekvienas, turintis nuorodą, gali atsisiųsti Jūsų kūrinį. Kiekviena ten sukurta atsisiuntimo nuoroda nustoja galioti po 7 dienų.',
        'Galime peržiūrėti Jūsų užsakymo failus, kad patikrintume jų kokybę, pavyzdžiui, kai mūsų automatinė patikra praneša apie skirtumą nuo Jūsų patvirtintos peržiūros.',
        'Teisinis pagrindas: sutartis su Jumis (BDAR 6 straipsnio 1 dalies b punktas); buhalterinės apskaitos įrašams: mūsų teisinės prievolės (BDAR 6 straipsnio 1 dalies c punktas).',
        'Kai pereinate į mokėjimo puslapį, kartu su Jūsų mokėjimu perduodame Stripe užsakymo duomenis: užsakymo numerį, kainą (o kai taikytas kainų testas, jo pavadinimą, Jūsų kainoraščio kodą ir to kainoraščio kainas), akių skaičių, stilių (ir jo variantą), išdėstymą, akių tvarką, kalbą, Jūsų pridėtus vardus, datą ar užrašą, trumpą kodą, pagal kurį atpažįstamas kūrinio planas, ir jį kuriančios mūsų programinės įrangos versiją, Jūsų sutikimo versiją ir laiką bei, jei atėjote per reklamą, jos kampanijos kodą. Stripe juos saugo su mokėjimo įrašu, o mes juos iš ten nuskaitome, kad sukurtume būtent tą kūrinį, už kurį sumokėjote. Kol apie mokėjimus pranešame Meta, mokėjimas dar perduoda Meta slapukų „_fbp“ ir „_fbc“ reikšmes, jei Jūsų naršyklė jų turi, ir IP adresą bei naršyklės identifikatorių, kuriuos Jūsų naršyklė tuo metu turėjo (žr. [Meta pikselis ir mūsų reklama](#meta)).',
        'Mokėjimas: Jūsų mokėjimą apdoroja Stripe. Viso Jūsų kortelės numerio niekada nematome. Stripe mokėjimo duomenis taip pat tvarko pagal savo privatumo politiką, sukčiavimo prevencijos tikslais ir savo teisinėms prievolėms vykdyti.',
        'Jūsų el. pašto adreso mums reikia, kad atsiųstume Jums užsakymo puslapio nuorodą ir užsakymo patvirtinimą. Be jo galėtumėte prarasti prieigą prie savo failo.',
      ],
    },
    {
      id: 'email',
      title: 'Kai mums rašote',
      blocks: [
        'Jei rašote mums el. laišką, Jūsų adresą ir laišką naudojame, kad Jums atsakytume ir, jei jis susijęs su užsakymu, tą užsakymą sutvarkytume. Teisinis pagrindas: užsakymų atveju BDAR 6 straipsnio 1 dalies b punktas, kitais atvejais mūsų teisėtas interesas Jums atsakyti (BDAR 6 straipsnio 1 dalies f punktas). Jei atsiunčiate mums nuotraukų, pavyzdžiui, savo akies, kad patartume, kaip padaryti geresnį kadrą, jas naudojame tik Jūsų prašymui įvykdyti. Jūsų el. laiškus kartu su nuotraukomis saugome tol, kol jų reikia Jūsų prašymui ir tolesniems veiksmams.',
      ],
    },
    {
      id: 'withdrawal',
      title: 'Kai sutarties atsisakote internetu',
      blocks: [
        WITHDRAW_PRIVACY_LT,
        'Teisinis pagrindas: mūsų teisinė prievolė priimti Jūsų sutarties atsisakymą ir jį Jums patvirtinti (BDAR 6 straipsnio 1 dalies c punktas) ir sutartis su Jumis (BDAR 6 straipsnio 1 dalies b punktas). Pareiškimą kaip įrodymą saugome su Jūsų užsakymo įrašu tol, kol saugomas tas įrašas (žr. [Kiek laiko saugome Jūsų duomenis](#retention)).',
      ],
    },
    {
      id: 'services',
      title: 'Kokiomis paslaugomis naudojamės',
      blocks: [
        'SnapEyes veikia naudojant šias paslaugas:',
        {
          ul: [
            'Vercel: svetainės ir serverio funkcijų, kurios kuria Jūsų peržiūrą ir Jūsų failą, priegloba. Vercel duomenų centrai gali būti už ES ribų, pavyzdžiui, JAV.',
            'Google (Gemini API): DI rainelės atkūrimas ir Jūsų nuotraukos patikros. Google serveriai gali būti už ES ribų.',
            'Supabase: užsakymų failų ir 30 dienų nemokamų peržiūrų kopijų, o lietuviškame, latviškame, estiškame, vengriškame ir prancūziškame puslapiuose nurodytų el. pašto adresų ir užantspauduotų peržiūrų 30 dienų privati saugykla ES regione.',
            'Stripe: mokėjimų apdorojimas, su skyriuje [Kai užsisakote](#orders) nurodytais užsakymo duomenimis.',
            hostingerLt,
            ...senderLt,
            'Meta (Meta Platforms Ireland Limited): Meta pikselis ir pranešimai apie mokėjimus, žr. [Meta pikselis ir mūsų reklama](#meta). Meta gali tvarkyti duomenis JAV.',
          ],
        },
        `Šie paslaugų teikėjai tvarko Jūsų duomenis mūsų vardu ir pagal mūsų nurodymus (Stripe iš dalies kaip savarankiškas duomenų valdytojas, žr. [Kai užsisakote](#orders); Meta, kaip aprašyta skyriuje [Meta pikselis ir mūsų reklama](#meta)). Kai duomenys perduodami už ES ar EEE ribų, tai daroma taikant paslaugų teikėjų siūlomas apsaugos priemones, pavyzdžiui, Europos Komisijos standartines sutarčių sąlygas arba ES ir JAV duomenų privatumo sistemą. Šių apsaugos priemonių kopijos galite paprašyti adresu ${MAIL}.`,
        'Jūsų duomenų neparduodame ir niekam kitam neperduodame, nebent to reikalauja įstatymai.',
      ],
    },
    {
      id: 'retention',
      title: 'Kiek laiko saugome Jūsų duomenis',
      blocks: [
        {
          dl: [
            ['Nemokamos peržiūros', 'Siųstų nuotraukų, rainelės iškarpos, atkūrimo, peržiūrų ir jų anoniminių kodų kopija: automatiškai ištrinama ne vėliau kaip po 30 dienų arba anksčiau, jei paprašote.'],
            ['Prieš peržiūrą nurodyti el. pašto adresai', 'Lietuviškame, latviškame, estiškame, vengriškame ir prancūziškame puslapiuose (žr. [Jūsų nemokama peržiūra](#preview)): el. pašto adresas kartu su rainelės iškarpa, užantspauduota peržiūra ir laiškų paveikslais automatiškai ištrinami po 30 dienų arba anksčiau, jei paprašote. Laiškų atsisakiusio adreso maišos reikšmė lieka, kad daugiau jam neberašytume.'],
            ['Neapmokėti užsakymai', 'Užsakymo, kuris neapmokamas per 24 valandas, apmokėti nebegalima. Mūsų kasdienis automatinis valymas ištrina jo vaizdus ir įrašus, paprastai per dvi dienas nuo užsakymo ir ne vėliau kaip per 30 dienų.'],
            ['Įkėlimų ir pareiškimų žymės', 'Nedideli skaitikliai be vaizdų, vardų ir el. pašto adresų (gavimo patvirtinimų skaitiklyje yra tik trumpa el. pašto adreso maiša), automatiškai ištrinami po kelių dienų; mėnesiniai gavimo patvirtinimų skaitikliai ištrinami praėjus maždaug 40 dienų nuo jų mėnesio pabaigos.'],
            ['Apmokėti užsakymai', 'Jūsų užsakymo failai saugomi 12 mėnesių nuo apmokėjimo, kad galėtumėte juos vėl atsisiųsti iš savo užsakymo puslapio, tada juos ištrina mūsų kasdienis automatinis valymas. Jūsų prašymu juos ištriname anksčiau; po to Jūsų užsakymo puslapis failo nebegali pateikti.'],
            ['Užsakymai, kurių sutarties atsisakyta', 'Jei sutarties atsisakymas įsigalioja, mūsų kasdienis valymas ištrina užsakymo vaizdus, kai nuo sutarties atsisakymo praeina 14 dienų (jei mokėjimas dar buvo apdorojamas, jam pasibaigus).'],
            ['Pareiškimai apie sutarties atsisakymą, neatitinkantys jokio užsakymo', 'Saugomi atskirai, tikrinami rankiniu būdu ir automatiškai ištrinami praėjus maždaug 13 mėnesių nuo mėnesio, kurį juos gavome, pabaigos.'],
            ['Užsakymų įrašai', 'Kai failai ištrinami (po 12 mėnesių, po sutarties atsisakymo arba Jūsų prašymu), apmokėto užsakymo įrašą saugome: užsakymo numerį, datą, kainą, mokėjimą ir bet kokį pinigų grąžinimą, Jūsų el. pašto adresą, reklamos, per kurią atėjote, kampanijos kodą (jei yra), užsakyto kūrinio duomenis (tarp jų gali būti Jūsų pridėti vardai, data ar užrašas ir trumpa Jūsų peržiūrų matavimų santrauka: kiekvienos akies spalvos klasė, vidutinė žiedo spalva ir vyzdžio forma), Jūsų sutikimą, kad pradėtume iš karto, Jūsų pareiškimą apie sutarties atsisakymą (jei sutarties atsisakėte) ir mūsų administravimo žurnalo įrašus apie Jūsų užsakymą. Jokių vaizdų. Jį saugome kaip sutarties įrodymą ir buhalterinei apskaitai tiek laiko, kiek reikalauja Lietuvos buhalterinės apskaitos ir mokesčių teisės aktai.'],
            ['Serverio žurnalai ir matavimai', 'Trumpai saugomi pas mūsų prieglobos paslaugų teikėją, tada ištrinami.'],
            ['Paslaugos statistika', 'Techniniai įvykiai ir jų dienos suvestinės (žr. [Paslaugos statistika ir mūsų administravimo žurnalas](#operations)): automatiškai ištrinami po 12 mėnesių.'],
            ['Atsiliepimų tekstai', 'Neprivalomi atsiliepimų dėžutės tekstai (žr. [Paslaugos statistika ir mūsų administravimo žurnalas](#operations)): automatiškai ištrinami po 90 dienų, o mūsų anksčiau. Patys atsakymai yra tik kodai ir techninių įvykių dalis, saugoma, kaip aprašyta aukščiau.'],
            ['Administravimo žurnalas', 'Ką padarėme su užsakymu savo administravimo skydelyje: automatiškai ištrinama po 24 mėnesių; įrašai apie užsakymą lieka su jo užsakymo įrašu.'],
            ['Nesėkmingi prisijungimai prie mūsų administravimo skydelio', 'IP adreso maiša, sudaryta slaptu raktu, automatiškai ištrinama po 2 dienų.'],
            ['Nemokamos peržiūros iš vieno ryšio', 'IP adreso ir dienos maiša, sudaryta slaptu raktu, automatiškai ištrinama po 2 dienų.'],
            ['Meta slapukai ir pranešimai', '„_fbp“ ir „_fbc“ Jūsų naršyklėje: 90 dienų nuo Jūsų paskutinio apsilankymo, nebent juos ištrinate anksčiau; „snapeyes.fbc“: kol uždarote skirtuką. Su mokėjimu perduotos slapukų reikšmės, IP adresas ir naršyklės identifikatorius: su Stripe mokėjimo įrašu. Kiek laiko Meta saugo savo pranešimus, sprendžia Meta (žr. jos privatumo politiką).'],
            ['El. laiškai', 'Tol, kol jų reikia Jūsų prašymui ir tolesniems veiksmams.'],
          ],
        },
      ],
    },
    {
      id: 'rights',
      title: 'Jūsų teisės',
      blocks: [
        'Bet kuriuo metu turite šias teises:',
        {
          ul: [
            'Teisė susipažinti: sužinoti, kokius Jūsų duomenis turime, ir gauti jų kopiją (BDAR 15 straipsnis).',
            'Teisė reikalauti ištaisyti: kad neteisingi duomenys būtų ištaisyti (BDAR 16 straipsnis).',
            'Teisė reikalauti ištrinti: kad Jūsų duomenys būtų ištrinti, pavyzdžiui, Jūsų užsakymo failai dar nepasibaigus 12 mėnesių (BDAR 17 straipsnis).',
            'Teisė apriboti tvarkymą: kad tvarkymas būtų apribotas, kol aiškinamasi (BDAR 18 straipsnis).',
            'Teisė į duomenų perkeliamumą: gauti mums pateiktus duomenis įprastu, kompiuterio skaitomu formatu (BDAR 20 straipsnis).',
            'Teisė nesutikti: dėl priežasčių, susijusių su Jūsų konkrečia situacija, bet kuriuo metu nesutikti, kad duomenys būtų tvarkomi remiantis mūsų teisėtais interesais (BDAR 21 straipsnis).',
          ],
        },
        `Norėdami pasinaudoti bet kuria iš šių teisių, rašykite adresu ${MAIL}. Atsakome per vieną mėnesį.`,
        'Taip pat turite teisę pateikti skundą priežiūros institucijai. Mūsų priežiūros institucija yra Valstybinė duomenų apsaugos inspekcija (VDAI) Vilniuje, [vdai.lrv.lt](https://vdai.lrv.lt). Taip pat galite kreiptis į tos ES šalies, kurioje gyvenate ar dirbate, priežiūros instituciją.',
      ],
    },
    {
      id: 'storage',
      title: 'Slapukai ir vietinė saugykla',
      blocks: [
        'Mūsų pačių puslapiai slapukų nenustato. Meta pikselis nustato du Meta slapukus, „_fbp“ ir „_fbc“, o mūsų puslapis gali laikyti raktą „snapeyes.fbc“: žr. [Meta pikselis ir mūsų reklama](#meta). Be jo, svetainėje nėra kitų įmonių analitikos, reklamos ar sekimo priemonių.',
        'Kai kalbos jungikliu pasirenkate kalbą, Jūsų naršyklė šį pasirinkimą įsimena savo vietinėje saugykloje raktu „snapeyes.lang“ (reikšmė yra kalbos kodas, pavyzdžiui, „lt“). Jis niekada nesiunčiamas mums ir bet kada galite jį ištrinti naršyklės nustatymuose. Jis būtinas Jūsų pageidaujamai funkcijai, todėl sutikimo nereikia (Direktyvos 2002/58/EB, e. privatumo direktyvos, 5 straipsnio 3 dalis).',
        'Jei pas mus patenkate per nuorodą su kainomis kita valiuta (pavyzdžiui, Australijos doleriais) arba valiutą pasirenkate mūsų valiutos jungikliu ar mūsų pasiūlyme rodyti kainas Jūsų valiuta, Jūsų naršyklė šį pasirinkimą taip pat įsimena savo vietinėje saugykloje raktu „snapeyes.market“ (pavyzdžiui, „au“, arba „eu“, kai atsisakote to pasiūlymo), kad svetainė ir toliau rodytų tas pačias kainas. Mūsų puslapiai jį perduoda savo nuorodose (m=au) ir siunčia kartu su užsakymu, kad Jums būtų taikomos Jūsų matytos kainos. Bet kada galite jį ištrinti naršyklės nustatymuose; jis būtinas Jūsų pageidaujamai funkcijai, todėl ir šiuo atveju sutikimo nereikia (Direktyvos 2002/58/EB, e. privatumo direktyvos, 5 straipsnio 3 dalis).',
        'Kai bandome kainas (tik kartkartėmis ir ribotą laiką), Jūsų naršyklė gali laikyti atsitiktinį anoniminį lankytojo numerį savo vietinėje saugykloje raktu „snapeyes.vid“. Jis sukuriamas tik tada, kai Jūsų peržiūrimai rinkai (valiutai) vyksta kainų testas, ir ištrinamas, vos testas nebevyksta; vėliausiai po 90 dienų jis pakeičiamas nauju. Jį sudaro 32 atsitiktiniai simboliai ir jo sukūrimo diena: jis neišvestas iš Jūsų, jame nėra vardo, el. pašto adreso ar įrenginio duomenų ir jis niekada nesiejamas su užsakymu. Jūsų naršyklė siunčia jį mūsų serveriui užklausos antraštėje (niekada puslapio adrese), kai prašo kainų; mūsų programa jį naudoja tik tam, kad kiekvieną kartą vienodai nustatytų, kurį testo kainoraštį matote, ir jo nesaugo: neturime lankytojų numerių sąrašo. Serveris atsako pasirašytu Jūsų kainoraščio žymėjimu, kurį Jūsų naršyklė grąžina, kai pereinate į mokėjimo puslapį, kad Jums būtų taikomos būtent tos kainos, kurios Jums buvo parodytos (naršyklės atsiųsta kaina ar kainoraštis niekada nenaudojamas). Statistikai mūsų serveris įrašo anoniminius skaičius pagal kainoraštį: kad kainoraštis buvo parodytas, kad buvo sukurta peržiūra, kad atidarytas mokėjimo puslapis ir kad užsakymas apmokėtas (žr. [Paslaugos statistika ir mūsų administravimo žurnalas](#operations)); šiuose skaičiuose lankytojo numerio nėra. Jūsų naršyklė vietinėje saugykloje taip pat įsimena, kuriuos iš šių skaičių jau išsiuntė („snapeyes.expseen“), ir Jūsų paskutinį kainoraštį („snapeyes.pricing“), kad iškart būtų rodomos tos pačios kainos. Koks kainoraštis Jums rodomas, niekada nepriklauso nuo to, kur gyvenate, o tik nuo Jūsų pasirinktos rinkos (valiutos), o kaina, kurią mokate, visada yra ta, kuri Jums parodyta prieš apmokėjimą; Jūsų užsakymo patvirtinime nurodomas taikytas kainoraštis. Šiuos įrašus naudojame tik šiam kainų testui, niekada reklamai ir niekada tam, kad Jus sektume kitose svetainėse. Jei nenorite dalyvauti, [atidarykite šią nuorodą](/?pricetest=off&lang=lt): Jūsų naršyklė tada pasilieka tik žymą „snapeyes.notest“, ištrina lankytojo numerį ir kitus čia minimus įrašus ir rodo bei taiko standartines kainas; [šia nuoroda](/?pricetest=on&lang=lt) vėl dalyvausite. Jei Jūsų naršyklė siunčia signalą „Global Privacy Control“, tai taip pat laikoma šiuo pasirinkimu. Visus šiuos įrašus taip pat bet kada galite ištrinti naršyklės nustatymuose (tada gausite naują atsitiktinę atranką). Teisinis pagrindas: mūsų teisėtas interesas nustatyti sąžiningas kainas (BDAR 6 straipsnio 1 dalies f punktas). Bet kada galite nesutikti (žr. [Jūsų teisės](#rights)).',
        'Jei pas mus patenkate per reklamą ar mūsų nuorodą su kampanijos kodu arba iš kitos svetainės, Jūsų naršyklė trumpą kodą laiko naršyklės skirtuko sesijos saugykloje raktu „snapeyes.c“: adreso parametrus, kuriais pavadinta reklama, tokius, kokius jos kūrėjas įrašė (utm_source, utm_medium, utm_campaign, utm_term ir utm_content: platforma, rūšis, kampanija, grupė ir reklama; pavyzdžiui, „utm_source=fb&utm_medium=rekl&utm_campaign=pavasaris“), arba, jei jų nėra, tik svetainės, iš kurios atėjote, rūšį (pavyzdžiui, „ref=facebook“: Facebook, Instagram, TikTok, Google, tiesioginis atėjimas ar kita svetainė). Sesijos saugykla priklauso tik tam vienam skirtukui ir ištrinama, kai jį uždarote. Kodas vienodas visiems, kurie sekė ta pačia reklama: jis neišvestas iš Jūsų ir jame nėra vardo, el. pašto adreso, įrenginio duomenų ar paspaudimo numerio (adrese esantis paspaudimo numeris „fbclid“ niekada nėra jo dalis; kas vyksta su tuo numeriu, aprašyta skyriuje [Meta pikselis ir mūsų reklama](#meta)). Mūsų puslapiai jį siunčia kartu su savo anoniminiais puslapių skaičiavimais ir užklausomis (nuotraukos patikra, peržiūra, mokėjimo puslapis); užsakymo įraše jis lieka, o Stripe mokėjimo puslapis jį gauna mokėjimo metaduomenyse, kad matytume, kuri reklama atvedė iki kurio žingsnio ir iki užsakymo (žr. [Paslaugos statistika ir mūsų administravimo žurnalas](#operations) ir [Kai užsisakote](#orders)). Naudojame jį tik tam ir niekada reklamai, profiliavimui ar tam, kad Jus sektume kitose svetainėse. Svetainei naudotis jo nereikia: jei jį ištrinsite ar Jūsų naršyklė užblokuos sesijos saugyklą, viskas veiks taip pat, tik šio skaičiavimo trūks. Teisinis pagrindas: mūsų teisėtas interesas žinoti, ar mūsų pačių reklama veikia (BDAR 6 straipsnio 1 dalies f punktas). Bet kada galite nesutikti (žr. [Jūsų teisės](#rights)).',
        'Lietuviškame, latviškame, estiškame, vengriškame ir prancūziškame puslapiuose, kai nurodote el. pašto adresą, puslapis to skirtuko sesijos saugykloje laiko raktą „snapeyes.lead“: kad adresas nurodytas, ir atsitiktinį numerį su raktu, kuriuo puslapis gali pridėti Jūsų peržiūrą. Paties adreso ten nėra, o uždarius skirtuką įrašas dingsta. Jis būtinas, kad puslapis neklaustų dar kartą.',
        'Kai užsisakote, puslapis Jūsų naršyklės skirtuko sesijos saugykloje dar laiko du įrašus. Sesijos saugykla priklauso tik tam skirtukui ir ištrinama, kai jį uždarote:',
        {
          ul: [
            '„snapeyes.order“: kuriamo užsakymo numeris ir jo privatus raktas, kad puslapis galėtų tęsti Jūsų užsakymą, pavyzdžiui, kai grįžtate iš mokėjimo puslapio. Jis pašalinamas, kai tame skirtuke atsidaro Jūsų apmokėto užsakymo puslapis, ir pakeičiamas, kai pradedate naują užsakymą.',
            '„snapeyes.checkout“: tik kol esate mokėjimo puslapyje, Jūsų kūrinys toks, kokį jį palikote (rainelių iškarpos iš Jūsų nuotraukų, peržiūros, keli iš jų išmatuoti skaičiai, stilius ir jo variantas, išdėstymas, akių tvarka, vardai ir data), kad grįžus iš mokėjimo puslapio jis vėl būtų rodomas. Jis pašalinamas, kai tik grįžtate arba kai tame skirtuke atsidaro Jūsų apmokėto užsakymo puslapis.',
          ],
        },
        'Puslapis juos naudoja tik Jūsų užsakymui ir jie tam būtini, todėl sutikimo taip pat nereikia (Direktyvos 2002/58/EB, e. privatumo direktyvos, 5 straipsnio 3 dalis).',
        'Kai mokate, Stripe mokėjimo puslapis gali naudoti savo slapukus, reikalingus saugiam mokėjimui ir sukčiavimo prevencijai; ten taikoma Stripe privatumo ir slapukų politika.',
      ],
    },
    {
      id: 'required',
      title: 'Ar privalote pateikti mums duomenis?',
      blocks: ['Ne. Tačiau be nuotraukos negalime sukurti peržiūros, be el. pašto adreso lietuviškas, latviškas, estiškas, vengriškas ir prancūziškas puslapiai nerodo baigto kūrinio, o be el. pašto adreso ir apmokėjimo negalime įvykdyti užsakymo.'],
    },
    {
      id: 'changes',
      title: 'Šios politikos pakeitimai',
      blocks: ['Šią politiką atnaujiname, kai keičiasi mūsų paslauga ar teisės aktai. Viršuje nurodyta data rodo galiojančią redakciją.'],
    },
  ],
};
