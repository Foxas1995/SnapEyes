# -*- coding: utf-8 -*-
"""The Estonian words of the e-mail before the result (api/_lib/lead.py WORDS["et"]; 2027-01-02: the step on the Estonian, Latvian and Hungarian pages too, before the
owner's advertisements in those countries). Key for key the twin of the Lithuanian words in lead.py, "sina" as on the page (src/try/copy.et.ts). No en or em dash, no price, no discount, no refund, signed SnapEyes."""

BTN = "Vaata oma teost"
WORDS = {
    "hello": "Tere!",
    "bye": "Parimate soovidega\nSnapEyes",
    "why": "Said selle kirja, sest andsid snapeyes.com lehel oma e-posti aadressi.",
    "stop": "Ei soovi enam kirju",
    "file": "kunstiteos.jpg",
    "texts": {
        "1": ("Sinu silm kunstiteosena",
              ["Siin on sinu silm kunstiteosena.", "PIC", "Ava oma teos ja vaata ka teisi stiile. Link kehtib 30 päeva."], BTN),
        "2": ("Sama silm, teine stiil",
              ["Vaata, milline on sinu silm teises stiilis.", "PIC", "Kõik stiilid, mis sinu silmaga sobivad, ootavad sind siin."], BTN),
        # letter 2 when no second style could be drawn: the first picture, and nothing said of another one
        "2b": ("Milline stiil meeldib sulle kõige rohkem?",
               ["Sinu silma saab vaadata ka teistes stiilides.", "PIC", "Vaata, milline sulle kõige rohkem meeldib."], BTN),
        "3": ("Aga kui kõrval oleks veel üks silm?",
              ["Selline teos sobib hästi ka kingituseks. Kui sinu silma kõrvale lisada lähedase silm, saab neist kahest üks teos.", "PIC",
               "Teise silma saad lisada, kui avad oma teose."], BTN),
        "4": ("Sinu silm kunstiteosena veel enne jõule",
              ["Kui otsid veel jõulukingitust, siis sinu silmast tehtud teos ootab sind. Faili saad tavaliselt mõne minutiga, seega jõuab see pühadeks kohale.", "PIC"], BTN),
        "later": ("Pildista silma uuesti",
                  ["Siin on link, kui sul on hetk aega. Kolm asja, mis aitavad:",
                   "1. Telefoni taskulamp sees. Vaata kaamerasse, mitte lampi.\n2. Telefoni tagakaamera, 10-15 cm silmast.\n3. Silm ja telefon paigal."], "Pildista silma"),
    },
    "too_many": "Liiga palju katseid. Proovi hiljem uuesti.",
    "bad_link": "See link enam ei kehti.",
    "bad_email": "Kontrolli e-posti aadressi.",
    "unsub_ok": "Rohkem me sulle kirju ei saada.",
    "unsub_bad": "See link ei kehti. Kirjuta meile: info@snapeyes.com",
    "unsub_failed": "See ei õnnestunud. Proovi minuti pärast uuesti või kirjuta meile: info@snapeyes.com",
}
