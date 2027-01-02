# -*- coding: utf-8 -*-
"""The Latvian words of the e-mail before the result (api/_lib/lead.py WORDS["lv"]; 2027-01-02: the step on the Estonian, Latvian and Hungarian pages too, before the
owner's advertisements in those countries). Key for key the twin of the Lithuanian words in lead.py, "jūs" as on the page (src/try/copy.lv.ts), buttons in the infinitive. No en or em dash, no price, no discount, no refund, signed SnapEyes."""

BTN = "Atvērt manu mākslas darbu"
WORDS = {
    "hello": "Labdien!",
    "bye": "Ar cieņu\nSnapEyes",
    "why": "Šo vēstuli saņēmāt, jo vietnē snapeyes.com norādījāt savu e-pasta adresi.",
    "stop": "Vairs nevēlos saņemt vēstules",
    "file": "makslas-darbs.jpg",
    "texts": {
        "1": ("Jūsu acs kā mākslas darbs",
              ["Šeit ir jūsu acs kā mākslas darbs.", "PIC", "Atverot to, varēsiet apskatīt arī citus stilus. Saite ir derīga 30 dienas."], BTN),
        "2": ("Tā pati acs, cits stils",
              ["Apskatiet, kā jūsu acs izskatās citā stilā.", "PIC", "Visi stili, kas piemēroti jūsu acij, gaida šeit."], BTN),
        # letter 2 when no second style could be drawn: the first picture, and nothing said of another one
        "2b": ("Kurš stils jums patīk vislabāk?",
               ["Jūsu aci var apskatīt arī citos stilos.", "PIC", "Apskatiet, kurš jums patīk vislabāk."], BTN),
        "3": ("Un ja blakus būtu vēl viena acs?",
              ["Šāds mākslas darbs ir arī skaista dāvana. Ja blakus jūsu acij būtu tuva cilvēka acs, no abām sanāktu viens mākslas darbs.", "PIC",
               "Otru aci varēsiet pievienot, atverot savu mākslas darbu."], BTN),
        "4": ("Jūsu acs kā mākslas darbs vēl pirms Ziemassvētkiem",
              ["Ja vēl meklējat Ziemassvētku dāvanu, jūsu acs mākslas darbs jūs gaida. Failu parasti saņemsiet dažu minūšu laikā, tātad paspēsiet pirms svētkiem.", "PIC"], BTN),
        "later": ("Nofotografējiet aci vēlreiz",
                  ["Šeit ir saite brīdim, kad jums būs brīva minūte. Trīs lietas, kas palīdz:",
                   "1. Ieslēgts telefona lukturītis. Skatieties kamerā, nevis lukturītī.\n2. Telefona aizmugurējā kamera, 10-15 cm no acs.\n3. Acs un telefons nekustas."], "Fotografēt aci"),
    },
    "too_many": "Pārāk daudz mēģinājumu. Mēģiniet vēlreiz vēlāk.",
    "bad_link": "Šī saite vairs nav derīga.",
    "bad_email": "Pārbaudiet e-pasta adresi.",
    "unsub_ok": "Vairāk vēstuļu nesūtīsim.",
    "unsub_bad": "Šī saite nav derīga. Rakstiet mums: info@snapeyes.com",
    "unsub_failed": "Neizdevās. Mēģiniet vēlreiz pēc minūtes vai rakstiet mums: info@snapeyes.com",
}
