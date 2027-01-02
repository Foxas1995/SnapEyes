# -*- coding: utf-8 -*-
"""The Hungarian words of the e-mail before the result (api/_lib/lead.py WORDS["hu"]; 2027-01-02: the step on the Estonian, Latvian and Hungarian pages too, before the
owner's advertisements in those countries). Key for key the twin of the Lithuanian words in lead.py, the informal "te" as on the page (src/try/copy.hu.ts). No en or em dash, no price, no discount, no refund, signed SnapEyes."""

BTN = "Megnézem az alkotásomat"
WORDS = {
    "hello": "Szia!",
    "bye": "Üdvözlettel:\nSnapEyes",
    "why": "Azért kaptad ezt az e-mailt, mert megadtad az e-mail-címedet a snapeyes.com oldalon.",
    "stop": "Nem kérek több e-mailt",
    "file": "alkotas.jpg",
    "texts": {
        "1": ("A szemed műalkotásként",
              ["Íme a szemed műalkotásként.", "PIC", "Nyisd meg, és nézd meg a többi stílusban is. A link 30 napig érvényes."], BTN),
        "2": ("Ugyanaz a szem, másik stílusban",
              ["Nézd meg, milyen a szemed egy másik stílusban.", "PIC", "Itt vár minden stílus, amely illik a szemedhez."], BTN),
        # letter 2 when no second style could be drawn: the first picture, and nothing said of another one
        "2b": ("Melyik stílus tetszik a legjobban?",
               ["A szemedet más stílusokban is megnézheted.", "PIC", "Nézd meg, melyik tetszik a legjobban."], BTN),
        "3": ("És ha lenne mellette még egy szem?",
              ["Egy ilyen alkotás ajándéknak is szép. És ha a szemed mellé egy szeretted szeme kerülne, a kettőből egyetlen alkotás lenne.", "PIC",
               "A második szemet az alkotásod megnyitása után adhatod hozzá."], BTN),
        "4": ("A szemed műalkotásként, még karácsony előtt",
              ["Ha még karácsonyi ajándékot keresel, a szemedből készült alkotás vár rád. A fájl általában néhány perc alatt megérkezik, így az ünnepekre is meglesz.", "PIC"], BTN),
        "later": ("Fotózd le újra a szemed",
                  ["Itt a link, ha lesz egy perced. Három dolog, ami segít:",
                   "1. Legyen bekapcsolva a telefon lámpája. A kamerába nézz, ne a lámpába.\n2. A telefon hátsó kamerájával, 10-15 cm-re a szemedtől.\n3. A szemed és a telefon ne mozogjon."],
                  "Lefotózom a szemem"),
    },
    "too_many": "Túl sok próbálkozás. Próbáld újra később.",
    "bad_link": "Ez a link már nem érvényes.",
    "bad_email": "Ellenőrizd az e-mail-címet.",
    "unsub_ok": "Nem küldünk több e-mailt.",
    "unsub_bad": "Ez a link nem érvényes. Írj nekünk: info@snapeyes.com",
    "unsub_failed": "Nem sikerült. Próbáld újra egy perc múlva, vagy írj nekünk: info@snapeyes.com",
}
