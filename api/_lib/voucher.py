# -*- coding: utf-8 -*-
"""Gift vouchers (owner's word 2026-11-11, "darom taip kaip siūlai"): someone buys a voucher now, the person they give it to photographs their own eye
later and enters the code at the checkout of /try.

What a voucher is
  - Until the owner's decision of 2026-11-25 (value vouchers), two kinds: "one" (the price of a one-eye artwork in any style, the market's one_eye_art)
    and "two" (the price of a two-eye artwork, two_eyes), the value taken from the market's standard price list. Since then an amount (VALUE VOUCHERS
    below); the lines of this section about one order and the rest not paid out describe the old kinds.
  - Sold and redeemed in euros only, on the markets that read the EU edition of the legal texts (VOUCHER_MARKETS: eu, lt, hr). The legal texts of
    that edition say what a voucher is (src/legal/docs/vouchers.ts); the Australian, the US and the Hungarian (forint) editions sell none.
  - Valid for 12 months (VALID_DAYS), for one order. When the order costs less than the voucher, the rest is not paid out; when it costs more, the
    customer pays the difference on Stripe's page.
  - Withdrawal: an unused voucher can be withdrawn within 14 days of its purchase (the owner refunds it in the Stripe Dashboard and deletes its
    coupon there: a deleted coupon is "unknown" here at once). Nothing of that is automatic.

How it works at Stripe
  - Buying: a Checkout Session (mode payment, euros, one line item, the buyer's email collected by Stripe) whose metadata says kind "voucher",
    voucher_kind, voucher_value, market and lang. No order, no order key. It is made by POST /api/checkout {gift: {amount}, market, lang} (until
    2026-11-25 {gift: {kind}}).
  - Paid (the webhook's checkout.session.completed, or the success page asking GET /api/checkout?gift=<session id>): the code is derived from the
    session id with the server's secret (code_for: the same code every time, so a retried webhook and the success page agree without storing it),
    a Stripe coupon is made for it (amount_off the value, the currency, max_redemptions 1, redeem_by the last day; its id is coupon_id(code), a
    one-way hash of the code), the record vouchers/<coupon id>.json is written once (no email address in it: the buyer's address stays at Stripe),
    and the buyer gets the code by email once (with the terms and the withdrawal information of the EU edition as text, the contract on a durable
    medium). The owner gets a short note.
  - Redeeming: the order's checkout (api/checkout.py) checks the code (for_checkout: the coupon exists at Stripe, is still valid, is in the
    market's currency) and adds discounts[0][coupon] to the order's session; Stripe counts the one redemption when that session completes. A session
    the voucher pays entirely is a no-cost session (payment_status no_payment_required, no PaymentIntent): pay.session_paid accepts it, and
    pay.record_paid checks the amount against the price less the voucher.
  - The code the customer types is never sent to Stripe as a code: only its coupon id is. Codes are 12 characters of a 32-letter alphabet without
    0, O, 1 and I (60 bits): they cannot be guessed, and a malformed one is refused before anything is asked of Stripe.

VALUE VOUCHERS (the owner's decision of 2026-11-25 (value vouchers): "not every person wants acrylic, not every one canvas, not every one a print at all")
  - Every voucher sold from now on is an AMOUNT (AMOUNTS: 30, 60, 100, 120 or 170 EUR), kind "value", and a balance: the person who has the code spends it
    on as many orders as they like (an artwork, a print of it bought later on the order page, another artwork) until it is used up or its 12 months end.
    What is left at the end is not paid out; an order that costs more than the balance is paid for the difference on Stripe's page.
  - The vouchers of the kinds "one" and "two" sold before keep working exactly as they were sold: single use, their coupon applied as it is (a record
    without "ledger" is one of them; nothing of them is migrated). They pay for an artwork only, never for a print bought later.
  - The record vouchers/<coupon id>.json of a value voucher holds kind "value", value and ledger 1. The base coupon is made at Stripe as before (so the
    owner's withdrawal, deleting it in the Dashboard, still makes the code "unknown" at once), but it is never attached to a session.
  - THE LEDGER: the store has no compare-and-swap, only write-once objects, so the spends are an append-only log of write-once entries beside the record:
      vouchers/<coupon id>/s<NNN>.json           a reservation: {n, voucher, coupon, amount, order, use: artwork | print, at, until}, n counted from 1.
                                                 It is written with upsert False: of two checkouts that race for the same n exactly one wins, and the
                                                 other reads the log again and computes the balance anew. Every entry is therefore made by a writer who
                                                 saw every entry before it, so two sessions can never spend the same balance twice.
      vouchers/<coupon id>/s<NNN>.session.json   the Stripe session the reservation was made for (written once the session exists)
      vouchers/<coupon id>/s<NNN>.paid.json      committed: the session was paid (the webhook or the page's own check, record_paid and addon_record)
      vouchers/<coupon id>/s<NNN>.released.json  released: the session expired, was replaced by a newer one of the same order (the checkouts expire the
                                                 earlier sessions first: pay.close_open_sessions, prints._addon_close), or could not be made
    The balance is the value less every entry that is not released: a reservation counts against it until it is committed or released. A reservation
    that is neither past its session's end (until, plus SETTLE_GRACE) is settled when the log is read: its own coupon is asked at Stripe (redeemed: paid;
    not redeemed or gone: released), so a lost webhook or an expiry nobody saw never keeps the balance away for good.
  - THE LATEST CHECKOUT WINS: a checkout that reserves first expires at Stripe the sessions of the voucher's other open reservations (any order: an
    abandoned tab never holds the balance) and releases them (supersede); a paid one is marked paid, never released. A remainder to pay is 0 or at
    least Stripe's minimum charge (pays).
  - Each checkout that uses a value voucher gets a FRESH single-use coupon gift_<24 hex>_sNNN (amount_off = min(balance, the session's total), one
    redemption, redeem_by just after the session's end), attached to that one session. The session's metadata says voucher (that coupon), voucher_value
    (its amount), voucher_base (the voucher's own coupon id) and voucher_n. A coupon applies to the line items only, never to Stripe's shipping rate: when
    the amount is more than the line items, the shipping of the print is made a line item of its own (prints.stripe_params ship_item), so the voucher
    can pay it too. A session the voucher pays in full is a no-cost session (payment_status no_payment_required), for the artwork as for a print."""
import calendar
import hashlib
import hmac
import re
import secrets
import time

from . import iris as L
from . import store
from . import pay
from . import counter

KINDS = {"one": 1, "two": 2}                 # the old kinds (sold until 2026-11-25) and the number of eyes their value pays for: read, never sold again
KIND_PRICE = {"one": "one_eye_art", "two": "two_eyes"}
VALUE = "value"                              # the kind of every voucher sold since the owner's decision of 2026-11-25 (value vouchers): an amount, a balance
AMOUNTS = (3000, 6000, 10000, 12000, 17000)  # the five amounts the gift page sells, in euro cents (src/shared/gift.ts GIFT_AMOUNTS says the same)
SPEND_TRIES = 8                              # how often a checkout reads the ledger again after another checkout took the entry it wanted
SPEND_MAX = 60                               # the most entries one voucher's ledger holds (a voucher is spent long before)
SETTLE_GRACE = 300                           # how long after its session's end a reservation that nobody committed or released is asked about at Stripe
COUPON_MARGIN = 120                          # a fresh coupon stays redeemable this long after its session's end (the session ends first)
MIN_CHARGE = 50                              # Stripe's minimum charge in euros (0.50 EUR, docs.stripe.com/currencies): a remainder to pay is 0 or at least this
VALID_DAYS = 365
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_RE = re.compile(r"^[A-Z2-9]{12}$")
CID_RE = re.compile(r"^gift_[0-9a-f]{24}$")
TOP = "vouchers"
SESSION_TTL = 3600                           # a voucher's payment page stays open an hour (Stripe's minimum is 30 minutes)


def markets():
    """The markets a voucher is sold and redeemed in: selectable, in euros, reading the EU edition of the legal texts."""
    return tuple(m for m in pay.SELECTABLE if pay.market_currency(m) == "eur" and not pay.edition_market(m))


def market_ok(market):
    return isinstance(market, str) and market in markets()


def value_of(kind, market):
    """The value of a voucher of an old kind in this market (the standard price list, the market's smallest unit)."""
    return int(pay.price_list(market)[KIND_PRICE[kind]])


def amount_ok(v):
    return isinstance(v, int) and not isinstance(v, bool) and v in AMOUNTS


# ----------------------------------------------------------------------------- the code
def code_for(sid):
    """The voucher code of a paid voucher session: always the same for the same session (the server's secret over the session id)."""
    d = hmac.new(L._ticket_secret(), ("snapeyes-voucher-v1:" + sid).encode("ascii", "replace"), hashlib.sha256).digest()
    n = int.from_bytes(d[:8], "big")
    return "".join(ALPHABET[(n >> (5 * i)) & 31] for i in range(12))


def normal(code):
    """The code as typed (any case, spaces, dashes) in its plain form, or None when it cannot be a code."""
    if not isinstance(code, str) or len(code) > 40:
        return None
    c = re.sub(r"[\s\-]", "", code).upper()
    return c if CODE_RE.fullmatch(c) and all(ch in ALPHABET for ch in c) else None


def shown(code):
    """The code as people read it: ABCD-EFGH-JKLM."""
    return f"{code[:4]}-{code[4:8]}-{code[8:]}"


def coupon_id(code):
    """The Stripe coupon id of a code (one way: the id does not give the code back)."""
    return "gift_" + hashlib.sha256(("snapeyes-voucher-coupon:" + code).encode("ascii")).hexdigest()[:24]


def record_path(cid):
    return f"{TOP}/{cid}.json"


# ----------------------------------------------------------------------------- the words
NAME = {
    "one": {"en": "SnapEyes gift voucher: iris artwork of one eye",
            "de": "SnapEyes-Geschenkgutschein: Iris-Kunstwerk mit einem Auge",
            "lt": "SnapEyes dovanų kuponas: vienos akies rainelės kūrinys",
            "hu": "SnapEyes ajándékutalvány: íriszalkotás egy szemről",
            "hr": "SnapEyes poklon-bon: umjetnička slika šarenice jednog oka",
            "fi": "SnapEyes-lahjakortti: iiristaideteos yhdestä silmästä",
            "et": "SnapEyesi kinkekaart: ühe silma iirisekunstiteos",
            "lv": "SnapEyes dāvanu karte: vienas acs varavīksnenes mākslas darbs",
            "fr": "Carte cadeau SnapEyes\u00a0: œuvre d’iris avec un œil"},
    "two": {"en": "SnapEyes gift voucher: iris artwork of two eyes",
            "de": "SnapEyes-Geschenkgutschein: Iris-Kunstwerk mit zwei Augen",
            "lt": "SnapEyes dovanų kuponas: dviejų akių rainelės kūrinys",
            "hu": "SnapEyes ajándékutalvány: íriszalkotás két szemről",
            "hr": "SnapEyes poklon-bon: umjetnička slika šarenice dvaju očiju",
            "fi": "SnapEyes-lahjakortti: iiristaideteos kahdesta silmästä",
            "et": "SnapEyesi kinkekaart: kahe silma iirisekunstiteos",
            "lv": "SnapEyes dāvanu karte: divu acu varavīksnenes mākslas darbs",
            "fr": "Carte cadeau SnapEyes\u00a0: œuvre d’iris avec deux yeux"},
    # a value voucher (the owner's decision of 2026-11-25): its amount is the price Stripe shows beside it
    VALUE: {"en": "SnapEyes gift voucher", "de": "SnapEyes-Geschenkgutschein", "lt": "SnapEyes dovanų kuponas", "hu": "SnapEyes ajándékutalvány",
            "hr": "SnapEyes poklon-bon", "fi": "SnapEyes-lahjakortti", "et": "SnapEyesi kinkekaart", "lv": "SnapEyes dāvanu karte",
            "fr": "Carte cadeau SnapEyes"},
}
# the line item's description of a value voucher (the owner's decision of 2026-11-25): what it pays for, how long, who photographs the eye
DESC_VALUE = {
    "en": "For artworks and prints on snapeyes.com, valid for 12 months. The person you give it to photographs their own eye.",
    "de": "Für Kunstwerke und Drucke auf snapeyes.com, 12 Monate gültig. Die beschenkte Person fotografiert ihr eigenes Auge.",
    "lt": "Kūriniams ir spaudiniams snapeyes.com, galioja 12 mėnesių. Apdovanotas žmogus nusifotografuoja savo akį pats.",
    "hu": "Alkotásokra és nyomatokra a snapeyes.com oldalon, 12 hónapig érvényes. A megajándékozott a saját szemét fotózza le.",
    "hr": "Za umjetničke slike i ispise na snapeyes.com, vrijedi 12 mjeseci. Osoba kojoj ga darujete sama fotografira svoje oko.",
    "fi": "Taideteoksiin ja tulosteisiin sivustolla snapeyes.com, voimassa 12 kuukautta. Lahjan saaja kuvaa oman silmänsä.",
    "et": "Kunstiteoste ja trükitud piltide jaoks lehel snapeyes.com, kehtib 12 kuud. Kingisaaja pildistab oma silma ise.",
    "lv": "Mākslas darbiem un izdrukām vietnē snapeyes.com, derīga 12 mēnešus. Apdāvinātais pats nofotografē savu aci.",
    "fr": "Pour des œuvres et des tirages sur snapeyes.com, valable 12\u00a0mois. La personne à qui vous l’offrez photographie son propre œil.",
}
DESC = {
    "en": "A code for one order on snapeyes.com, valid for 12 months. The person you give it to photographs their own eye.",
    "de": "Ein Code für eine Bestellung auf snapeyes.com, 12 Monate gültig. Die beschenkte Person fotografiert ihr eigenes Auge.",
    "lt": "Kodas vienam užsakymui snapeyes.com, galioja 12 mėnesių. Apdovanotas žmogus nusifotografuoja savo akį pats.",
    "hu": "Kód egy rendeléshez a snapeyes.com oldalon, 12 hónapig érvényes. A megajándékozott a saját szemét fotózza le.",
    "hr": "Kod za jednu narudžbu na snapeyes.com, vrijedi 12 mjeseci. Osoba kojoj ga darujete sama fotografira svoje oko.",
    "fi": "Koodi yhteen tilaukseen sivustolla snapeyes.com, voimassa 12 kuukautta. Lahjan saaja kuvaa oman silmänsä.",
    "et": "Kood üheks tellimuseks lehel snapeyes.com, kehtib 12 kuud. Kingisaaja pildistab oma silma ise.",
    "lv": "Kods vienam pasūtījumam vietnē snapeyes.com, derīgs 12 mēnešus. Apdāvinātais pats nofotografē savu aci.",
    "fr": "Un code pour une commande sur snapeyes.com, valable 12\u00a0mois. La personne à qui vous l’offrez photographie son propre œil.",
}
# Stripe's note above the pay button: the code comes by e-mail. Nothing about withdrawal or refunds here (the owner's rule of 2026-11-25: only the legal pages say
# it; the terms keep the voucher's withdrawal paragraph, and the e-mail with the code carries the terms and the withdrawal information)
SUBMIT = {
    "en": "You receive the voucher code by email right after paying.",
    "de": "Den Gutscheincode erhalten Sie direkt nach der Zahlung per E-Mail.",
    "lt": "Kupono kodą gausite el. paštu iškart po apmokėjimo.",
    "hu": "Az utalvány kódját a fizetés után azonnal megkapod e-mailben.",
    "hr": "Kod bona dobit ćete e-poštom odmah nakon plaćanja.",
    "fi": "Saat lahjakortin koodin sähköpostiisi heti maksun jälkeen.",
    "et": "Kinkekaardi koodi saad e-kirjaga kohe pärast maksmist.",
    "lv": "Kartes kodu saņemsiet e-pastā uzreiz pēc samaksas.",
    "fr": "Vous recevez le code de la carte par e-mail juste après le paiement.",
}
# the coupon's name: Stripe shows it beside the discount on its payment page and receipt (at most 40 characters)
COUPON_NAME = {"en": "SnapEyes gift voucher", "de": "SnapEyes-Geschenkgutschein", "lt": "SnapEyes dovanų kuponas",
               "hu": "SnapEyes ajándékutalvány", "hr": "SnapEyes poklon-bon", "fi": "SnapEyes-lahjakortti",
               "et": "SnapEyesi kinkekaart", "lv": "SnapEyes dāvanu karte", "fr": "Carte cadeau SnapEyes"}
# the confirmation e-mail's price row of an order a voucher paid for, in part or entirely: "{price}, gift voucher -{discount}, paid {paid}"
PRICE_ROW = {
    "en": "{price}, gift voucher −{discount}, paid {paid}",
    "de": "{price}, Geschenkgutschein −{discount}, bezahlt {paid}",
    "lt": "{price}, dovanų kuponas −{discount}, sumokėta {paid}",
    "hu": "{price}, ajándékutalvány −{discount}, fizetve {paid}",
    "hr": "{price}, poklon-bon −{discount}, plaćeno {paid}",
    "fi": "{price}, lahjakortti −{discount}, maksettu {paid}",
    "et": "{price}, kinkekaart −{discount}, makstud {paid}",
    "lv": "{price}, dāvanu karte −{discount}, samaksāts {paid}",
    "fr": "{price}, carte cadeau −{discount}, payé {paid}",
}

MAIL = {
    "en": {
        "subject": "Your SnapEyes gift voucher {code}",
        "hello": "Hello,",
        "thanks": "thank you for buying a SnapEyes gift voucher. Here is the code to give:",
        "rows": ("Voucher code", "Value", "For", "Valid until"),
        "how_h": "How the voucher is used",
        "how": ("1. The person you give it to opens snapeyes.com on their phone and photographs their own eye.\n"
                "2. They choose a style and see a free preview.\n"
                "3. At the checkout they tap \"I have a gift voucher\" and enter the code. The voucher pays for the artwork; "
                "if they choose a larger one, they pay only the difference."),
        "rules": ("The voucher can be used once, within 12 months. If the artwork costs less than the voucher, the rest is not paid out. "
                  "Please keep the code safe: anyone who has it can use it."),
        "wd_h": "If you change your mind",
        "wd": ("You can withdraw from this purchase within 14 days, as long as the voucher has not been used: write to info@snapeyes.com "
               "with the voucher code, and we refund the full amount and cancel the code."),
        "bye": "Warm wishes,\nSnapEyes",
        "kind": {"one": "an iris artwork of one eye, any style", "two": "an iris artwork of two eyes, any style"},
        "legal": "Below are our terms of sale and the withdrawal information, as text.",
    },
    "de": {
        "subject": "Ihr SnapEyes-Geschenkgutschein {code}",
        "hello": "Guten Tag,",
        "thanks": "vielen Dank für den Kauf eines SnapEyes-Geschenkgutscheins. Hier ist der Code zum Verschenken:",
        "rows": ("Gutscheincode", "Wert", "Für", "Gültig bis"),
        "how_h": "So wird der Gutschein eingelöst",
        "how": ("1. Die beschenkte Person öffnet snapeyes.com auf dem Smartphone und fotografiert ihr eigenes Auge.\n"
                "2. Sie wählt einen Stil und sieht eine kostenlose Vorschau.\n"
                "3. An der Kasse tippt sie auf „Ich habe einen Geschenkgutschein“ und gibt den Code ein. Der Gutschein bezahlt das "
                "Kunstwerk; wählt sie ein größeres, zahlt sie nur die Differenz."),
        "rules": ("Der Gutschein gilt für eine Bestellung innerhalb von 12 Monaten. Kostet das Kunstwerk weniger als der Gutschein, wird "
                  "der Rest nicht ausgezahlt. Bitte bewahren Sie den Code sicher auf: Wer ihn hat, kann ihn einlösen."),
        "wd_h": "Wenn Sie es sich anders überlegen",
        "wd": ("Sie können diesen Kauf innerhalb von 14 Tagen widerrufen, solange der Gutschein nicht eingelöst ist: Schreiben Sie an "
               "info@snapeyes.com mit dem Gutscheincode, und wir erstatten den vollen Betrag und sperren den Code."),
        "bye": "Herzliche Grüße\nSnapEyes",
        "kind": {"one": "ein Iris-Kunstwerk mit einem Auge, jeder Stil", "two": "ein Iris-Kunstwerk mit zwei Augen, jeder Stil"},
        "legal": "Unten finden Sie unsere AGB und die Widerrufsbelehrung als Text.",
    },
    "lt": {
        "subject": "Jūsų SnapEyes dovanų kuponas {code}",
        "hello": "Laba diena,",
        "thanks": "ačiū, kad pirkote SnapEyes dovanų kuponą. Štai kodas, kurį galite padovanoti:",
        "rows": ("Kupono kodas", "Vertė", "Kam", "Galioja iki"),
        "how_h": "Kaip panaudoti kuponą",
        "how": ("1. Apdovanotas žmogus telefone atsidaro snapeyes.com ir nusifotografuoja savo akį.\n"
                "2. Pasirenka stilių ir pamato nemokamą peržiūrą.\n"
                "3. Kasoje paspaudžia „Turiu dovanų kuponą“ ir įveda kodą. Kuponas apmoka paveikslą; "
                "jei pasirenkamas didesnis, reikia primokėti tik skirtumą."),
        "rules": ("Kuponą galima panaudoti vieną kartą per 12 mėnesių. Jei paveikslas kainuoja mažiau nei kuponas, likutis negrąžinamas. "
                  "Saugokite kodą: juo gali pasinaudoti bet kas, kas jį žino."),
        "wd_h": "Jei persigalvosite",
        "wd": ("Per 14 dienų galite atsisakyti šio pirkimo, jei kuponas dar nepanaudotas: parašykite info@snapeyes.com ir nurodykite kupono kodą. "
               "Grąžinsime visą sumą, o kodą panaikinsime."),
        "bye": "Šiltai,\nSnapEyes",
        "kind": {"one": "vienos akies rainelės kūrinys, bet kuris stilius", "two": "dviejų akių rainelės kūrinys, bet kuris stilius"},
        "legal": "Žemiau pateikiame pardavimo sąlygas ir informaciją apie teisę atsisakyti sutarties.",
    },
    "hu": {
        "subject": "A SnapEyes ajándékutalványod: {code}",
        "hello": "Kedves Vásárlónk!",
        "thanks": "Köszönjük, hogy SnapEyes ajándékutalványt vásároltál. Íme a kód, amelyet ajándékba adhatsz:",
        "rows": ("Utalványkód", "Érték", "Mire szól", "Érvényes eddig"),
        "how_h": "Így lehet felhasználni az utalványt",
        "how": ("1. A megajándékozott megnyitja a snapeyes.com oldalt a telefonján, és lefotózza a saját szemét.\n"
                "2. Kiválaszt egy stílust, és megnéz egy ingyenes előnézetet.\n"
                "3. A pénztárnál a „Van ajándékutalványom” gombra koppint, és beírja a kódot. Az utalvány kifizeti az alkotást; "
                "ha nagyobbat választ, csak a különbözetet kell kifizetnie."),
        "rules": ("Az utalvány egyszer, 12 hónapon belül használható fel. Ha az alkotás kevesebbe kerül, mint az utalvány, a maradékot nem fizetjük ki. "
                  "Kérjük, őrizd meg biztonságban a kódot: bárki felhasználhatja, akinél megvan."),
        "wd_h": "Ha meggondolod magad",
        "wd": ("A vásárlástól 14 napon belül elállhatsz, amíg az utalványt nem használták fel: írj az info@snapeyes.com címre az utalvány kódjával, "
               "és a teljes összeget visszatérítjük, a kódot pedig érvénytelenítjük."),
        "bye": "Üdvözlettel:\nSnapEyes",
        "kind": {"one": "íriszalkotás egy szemről, bármilyen stílusban", "two": "íriszalkotás két szemről, bármilyen stílusban"},
        "legal": "Alább szövegként olvashatók az általános szerződési feltételeink és az elállási tájékoztató.",
    },
    "hr": {
        "subject": "Vaš SnapEyes poklon-bon {code}",
        "hello": "Dobar dan,",
        "thanks": "hvala vam što ste kupili SnapEyes poklon-bon. Ovo je kod koji možete darovati:",
        "rows": ("Kod bona", "Vrijednost", "Za", "Vrijedi do"),
        "how_h": "Kako se bon koristi",
        "how": ("1. Osoba kojoj ga darujete otvori snapeyes.com na mobitelu i fotografira svoje oko.\n"
                "2. Odabere stil i vidi besplatni pregled.\n"
                "3. Na blagajni dodirne „Imam poklon-bon” i upiše kod. Bon plaća umjetničku sliku; "
                "ako odabere veću, plaća samo razliku."),
        "rules": ("Bon se može iskoristiti jednom, u roku od 12 mjeseci. Ako slika košta manje od bona, ostatak se ne isplaćuje. "
                  "Čuvajte kod: svatko tko ga ima može ga iskoristiti."),
        "wd_h": "Ako se predomislite",
        "wd": ("Ugovor o ovoj kupnji možete jednostrano raskinuti u roku od 14 dana dok bon nije iskorišten: pišite na info@snapeyes.com i "
               "navedite kod bona. Vratit ćemo cijeli iznos i poništiti kod."),
        "bye": "Srdačan pozdrav,\nSnapEyes",
        "kind": {"one": "umjetnička slika šarenice jednog oka, bilo koji stil", "two": "umjetnička slika šarenice dvaju očiju, bilo koji stil"},
        "legal": "U nastavku su naši uvjeti prodaje i informacije o pravu na jednostrani raskid ugovora, kao tekst.",
    },
    "fi": {
        "subject": "SnapEyes-lahjakorttisi {code}",
        "hello": "Hei,",
        "thanks": "kiitos, että ostit SnapEyes-lahjakortin. Tässä on koodi, jonka voit antaa lahjaksi:",
        "rows": ("Lahjakortin koodi", "Arvo", "Käyttökohde", "Viimeinen käyttöpäivä"),
        "how_h": "Näin lahjakortti käytetään",
        "how": ("1. Lahjan saaja avaa sivuston snapeyes.com puhelimellaan ja kuvaa oman silmänsä.\n"
                "2. Hän valitsee tyylin ja näkee ilmaisen esikatselun.\n"
                "3. Kassalla hän napauttaa ”Minulla on lahjakortti” ja kirjoittaa koodin. Lahjakortti kattaa taideteoksen hinnan; "
                "jos hän valitsee kalliimman, hän maksaa vain erotuksen."),
        "rules": ("Lahjakortin voi käyttää kerran, 12 kuukauden kuluessa. Jos taideteos maksaa vähemmän kuin lahjakortin arvo, loppuosaa ei makseta takaisin. "
                  "Pidä koodi tallessa: kuka tahansa, jolla se on, voi käyttää sen."),
        "wd_h": "Jos muutat mielesi",
        "wd": ("Voit peruuttaa tämän oston 14 päivän kuluessa, kunhan lahjakorttia ei ole käytetty: kirjoita osoitteeseen info@snapeyes.com "
               "ja kerro lahjakortin koodi, niin palautamme koko summan ja mitätöimme koodin."),
        "bye": "Lämpimin terveisin\nSnapEyes",
        "kind": {"one": "iiristaideteos yhdestä silmästä, mikä tahansa tyyli", "two": "iiristaideteos kahdesta silmästä, mikä tahansa tyyli"},
        "legal": "Alla ovat myyntiehtomme ja tiedot peruuttamisoikeudesta tekstinä.",
    },
    "et": {
        "subject": "Sinu SnapEyesi kinkekaart {code}",
        "hello": "Tere!",
        "thanks": "Aitäh, et ostsid SnapEyesi kinkekaardi. Siin on kood, mille saad kinkida:",
        "rows": ("Kinkekaardi kood", "Väärtus", "Mille jaoks", "Kehtib kuni"),
        "how_h": "Kuidas kinkekaarti kasutada",
        "how": ("1. Kingisaaja avab oma telefonis lehe snapeyes.com ja pildistab oma silma.\n"
                "2. Ta valib stiili ja näeb tasuta eelvaadet.\n"
                "3. Tellimisel puudutab ta valikut „Mul on kinkekaart“ ja sisestab koodi. Kinkekaart tasub kunstiteose eest; "
                "kui ta valib suurema, maksab ta ainult vahe."),
        "rules": ("Kinkekaarti saab kasutada ühe korra, 12 kuu jooksul. Kui kunstiteos maksab kinkekaardist vähem, siis ülejäänud summat välja ei maksta. "
                  "Palun hoia koodi kindlas kohas: igaüks, kellel see on, saab seda kasutada."),
        "wd_h": "Kui muudad meelt",
        "wd": ("Sellest ostust saad taganeda 14 päeva jooksul, kuni kinkekaarti ei ole kasutatud: kirjuta aadressile info@snapeyes.com "
               "ja lisa kinkekaardi kood ning me tagastame kogu summa ja tühistame koodi."),
        "bye": "Soojade soovidega\nSnapEyes",
        "kind": {"one": "ühe silma iirisekunstiteos, mis tahes stiilis", "two": "kahe silma iirisekunstiteos, mis tahes stiilis"},
        "legal": "Allpool on tekstina meie müügitingimused ja taganemisõiguse teave.",
    },
    "lv": {
        "subject": "Jūsu SnapEyes dāvanu karte {code}",
        "hello": "Labdien!",
        "thanks": "Paldies, ka iegādājāties SnapEyes dāvanu karti. Šis ir kods, ko uzdāvināt:",
        "rows": ("Kartes kods", "Vērtība", "Paredzēta", "Derīga līdz"),
        "how_h": "Kā izmantot dāvanu karti",
        "how": ("1. Apdāvinātais savā telefonā atver snapeyes.com un nofotografē savu aci.\n"
                "2. Viņš izvēlas stilu un redz bezmaksas priekšskatījumu.\n"
                "3. Pasūtot viņš pieskaras „Man ir dāvanu karte” un ievada kodu. Karte apmaksā mākslas darbu; "
                "ja viņš izvēlas lielāku, jāpiemaksā tikai starpība."),
        "rules": ("Karti var izmantot vienu reizi, 12 mēnešu laikā. Ja mākslas darbs maksā mazāk nekā kartes vērtība, atlikums netiek izmaksāts. "
                  "Lūdzu, glabājiet kodu drošībā: ikviens, kam tas ir, var to izmantot."),
        "wd_h": "Ja pārdomājat",
        "wd": ("No šī pirkuma varat atteikties 14 dienu laikā, kamēr karte nav izmantota: rakstiet uz info@snapeyes.com, "
               "norādot kartes kodu, un mēs atmaksāsim visu summu un anulēsim kodu."),
        "bye": "Sirsnīgi sveicieni\nSnapEyes",
        "kind": {"one": "vienas acs varavīksnenes mākslas darbs, jebkurš stils", "two": "divu acu varavīksnenes mākslas darbs, jebkurš stils"},
        "legal": "Zemāk teksta veidā ir mūsu pārdošanas noteikumi un informācija par atteikuma tiesībām.",
    },
    # French: the row labels end with a no-break space, which stands before the colon that pay.render_mail writes
    "fr": {
        "subject": "Votre carte cadeau SnapEyes {code}",
        "hello": "Bonjour,",
        "thanks": "Merci d’avoir acheté une carte cadeau SnapEyes. Voici le code à offrir\u00a0:",
        "rows": ("Code de la carte\u00a0", "Valeur\u00a0", "Pour\u00a0", "Valable jusqu’au\u00a0"),
        "how_h": "Comment utiliser la carte cadeau",
        "how": ("1. La personne à qui vous l’offrez ouvre snapeyes.com sur son téléphone et photographie son propre œil.\n"
                "2. Elle choisit un style et voit un aperçu gratuit.\n"
                "3. Au moment de commander, elle appuie sur «\u00a0J’ai une carte cadeau\u00a0» et saisit le code. La carte paie l’œuvre\u00a0; "
                "si elle en choisit une plus grande, elle ne paie que la différence."),
        "rules": ("La carte peut être utilisée une fois, dans les 12\u00a0mois. Si l’œuvre coûte moins que la valeur de la carte, le reste n’est pas versé. "
                  "Gardez le code en lieu sûr\u00a0: toute personne qui l’a peut l’utiliser."),
        "wd_h": "Si vous changez d’avis",
        "wd": ("Vous pouvez vous rétracter de cet achat dans les 14\u00a0jours, tant que la carte n’a pas été utilisée\u00a0: écrivez à "
               "info@snapeyes.com en indiquant le code de la carte, et nous remboursons la totalité du montant et annulons le code."),
        "bye": "Bien à vous,\nSnapEyes",
        "kind": {"one": "une œuvre d’iris avec un œil, tous styles", "two": "une œuvre d’iris avec deux yeux, tous styles"},
        "legal": "Vous trouverez ci-dessous nos conditions générales de vente et les informations sur la rétractation, sous forme de texte.",
    },
}


# the e-mail of a value voucher (the owner's decision of 2026-11-25): MAIL's words, with the third step of "how", the rules and the "For" row of its own
MAIL_VALUE = {
    "en": {"step3": ("3. At the checkout they tap \"I have a gift voucher\" and enter the code. What is left on the voucher pays for a print of the artwork "
                     "on their order page, or for another order."),
           "rules": ("The voucher can be used for several orders, artworks and prints, until its value is spent, within 12 months. What is left after 12 "
                     "months is not paid out. If an order costs more, only the difference is paid. Please keep the code safe: anyone who has it can use it."),
           "kind": "artworks and prints on snapeyes.com"},
    "de": {"step3": ("3. An der Kasse tippt sie auf „Ich habe einen Geschenkgutschein“ und gibt den Code ein. Was auf dem Gutschein bleibt, bezahlt auf "
                     "der Bestellseite einen Druck des Kunstwerks oder eine weitere Bestellung."),
           "rules": ("Der Gutschein gilt für mehrere Bestellungen, Kunstwerke und Drucke, bis sein Wert aufgebraucht ist, innerhalb von 12 Monaten. Was nach "
                     "12 Monaten übrig ist, wird nicht ausgezahlt. Kostet eine Bestellung mehr, wird nur die Differenz bezahlt. Bitte bewahren Sie den Code "
                     "sicher auf: Wer ihn hat, kann ihn einlösen."),
           "kind": "Kunstwerke und Drucke auf snapeyes.com"},
    "lt": {"step3": ("3. Kasoje paspaudžia „Turiu dovanų kuponą“ ir įveda kodą. Kas lieka kupone, užsakymo puslapyje apmoka kūrinio spaudinį arba "
                     "kitą užsakymą."),
           "rules": ("Kuponu galima mokėti už kelis užsakymus, kūrinius ir spaudinius, kol išnaudojama jo vertė, per 12 mėnesių. Po 12 mėnesių likutis "
                     "negrąžinamas. Jei užsakymas kainuoja daugiau, primokamas tik skirtumas. Saugokite kodą: juo gali pasinaudoti bet kas, kas jį žino."),
           "kind": "kūriniai ir spaudiniai snapeyes.com"},
    "hu": {"step3": ("3. A pénztárnál a „Van ajándékutalványom” gombra koppint, és beírja a kódot. Ami az utalványon marad, abból a rendelési oldalon az "
                     "alkotás nyomatát vagy egy újabb rendelést fizetheti ki."),
           "rules": ("Az utalvány több rendeléshez, alkotásokhoz és nyomatokhoz is felhasználható, amíg az értéke el nem fogy, 12 hónapon belül. Ami 12 "
                     "hónap után megmarad, azt nem fizetjük ki. Ha egy rendelés többe kerül, csak a különbözetet kell kifizetni. Kérjük, őrizd meg "
                     "biztonságban a kódot: bárki felhasználhatja, akinél megvan."),
           "kind": "alkotások és nyomatok a snapeyes.com oldalon"},
    "hr": {"step3": ("3. Na blagajni dodirne „Imam poklon-bon” i upiše kod. Ono što ostane na bonu plaća ispis slike na stranici narudžbe ili "
                     "sljedeću narudžbu."),
           "rules": ("Bon se može koristiti za više narudžbi, umjetničke slike i ispise, dok se njegova vrijednost ne potroši, u roku od 12 mjeseci. Ono što "
                     "ostane nakon 12 mjeseci ne isplaćuje se. Ako narudžba košta više, plaća se samo razlika. Čuvajte kod: svatko tko ga ima može ga iskoristiti."),
           "kind": "umjetničke slike i ispisi na snapeyes.com"},
    "fi": {"step3": ("3. Kassalla hän napauttaa ”Minulla on lahjakortti” ja kirjoittaa koodin. Lahjakortille jäävällä summalla voi maksaa taideteoksen "
                     "tulosteen tilaussivulla tai uuden tilauksen."),
           "rules": ("Lahjakorttia voi käyttää useaan tilaukseen, taideteoksiin ja tulosteisiin, kunnes sen arvo on käytetty, 12 kuukauden kuluessa. Mitä "
                     "12 kuukauden jälkeen jää jäljelle, ei makseta takaisin. Jos tilaus maksaa enemmän, maksetaan vain erotus. Pidä koodi tallessa: kuka "
                     "tahansa, jolla se on, voi käyttää sen."),
           "kind": "taideteokset ja tulosteet sivustolla snapeyes.com"},
    "et": {"step3": ("3. Tellimisel puudutab ta valikut „Mul on kinkekaart“ ja sisestab koodi. Kinkekaardile jäänud summaga saab tellimuse lehel tasuda "
                     "kunstiteose trükitud pildi või järgmise tellimuse eest."),
           "rules": ("Kinkekaarti saab kasutada mitme tellimuse, kunstiteoste ja trükitud piltide jaoks, kuni selle väärtus on ära kasutatud, 12 kuu jooksul. "
                     "Mis 12 kuu pärast alles jääb, seda välja ei maksta. Kui tellimus maksab rohkem, tasutakse ainult vahe. Palun hoia koodi kindlas kohas: "
                     "igaüks, kellel see on, saab seda kasutada."),
           "kind": "kunstiteosed ja trükitud pildid lehel snapeyes.com"},
    "lv": {"step3": ("3. Pasūtot viņš pieskaras „Man ir dāvanu karte” un ievada kodu. Ar to, kas paliek kartē, pasūtījuma lapā var samaksāt par "
                     "mākslas darba izdruku vai nākamo pasūtījumu."),
           "rules": ("Karti var izmantot vairākiem pasūtījumiem, mākslas darbiem un izdrukām, līdz tās vērtība ir iztērēta, 12 mēnešu laikā. Tas, kas "
                     "paliek pēc 12 mēnešiem, netiek izmaksāts. Ja pasūtījums maksā vairāk, jāpiemaksā tikai starpība. Lūdzu, glabājiet kodu drošībā: "
                     "ikviens, kam tas ir, var to izmantot."),
           "kind": "mākslas darbi un izdrukas vietnē snapeyes.com"},
    "fr": {"step3": ("3. Au moment de commander, elle appuie sur «\u00a0J’ai une carte cadeau\u00a0» et saisit le code. Ce qui reste sur la carte paie un tirage "
                     "de l’œuvre sur sa page de commande, ou une autre commande."),
           "rules": ("La carte peut servir pour plusieurs commandes, des œuvres et des tirages, jusqu’à ce que sa valeur soit dépensée, dans les 12\u00a0mois. "
                     "Ce qui reste après 12\u00a0mois n’est pas versé. Si une commande coûte plus, seule la différence est à payer. Gardez le code en lieu "
                     "sûr\u00a0: toute personne qui l’a peut l’utiliser."),
           "kind": "des œuvres et des tirages sur snapeyes.com"},
}


def lang_of(v):
    return v if v in pay.LANGS else "en"


# ----------------------------------------------------------------------------- buying
def buy(body):
    """POST /api/checkout {gift: {amount}, market, lang}: the Stripe payment page of a value voucher (amount: one of AMOUNTS, in cents; the owner's
    decision of 2026-11-25 (value vouchers): the old kinds one and two are not sold any more). {ok, url, kind, value, currency, market}."""
    why = pay.ordering_problem()
    if why:
        raise pay.PayNotConfigured(why)
    g = body.get("gift") if isinstance(body.get("gift"), dict) else {}
    value = g.get("amount")
    if not amount_ok(value):
        raise L.ClientError("Choose the voucher's amount: " + ", ".join(str(a // 100) for a in AMOUNTS) + " EUR.")
    kind = VALUE
    market = body.get("market") if body.get("market") is not None else pay.DEFAULT_MARKET
    if not market_ok(market):
        raise store.Answer(409, "voucher_market", "Gift vouchers are sold in euros only.", False, markets=list(markets()))
    lang = lang_of(body.get("lang"))
    now = int(time.time())
    ref = "gift-" + secrets.token_hex(8)
    site = pay.site()
    params = [
        ("mode", "payment"),
        ("success_url", f"{site}/gift?lang={lang}&s={{CHECKOUT_SESSION_ID}}" + (f"&m={market}" if market != pay.DEFAULT_MARKET else "")),
        ("cancel_url", f"{site}/gift?lang={lang}&cancelled=1" + (f"&m={market}" if market != pay.DEFAULT_MARKET else "")),
        ("locale", pay.stripe_locale({"lang": lang, "market": market})),
        ("client_reference_id", ref),
        ("expires_at", str(now + SESSION_TTL)),
        ("adaptive_pricing[enabled]", "false"),
        ("line_items[0][quantity]", "1"),
        ("line_items[0][price_data][currency]", pay.market_currency(market)),
        ("line_items[0][price_data][unit_amount]", str(value)),
        ("line_items[0][price_data][product_data][name]", NAME[kind][lang]),
        ("line_items[0][price_data][product_data][description]", DESC_VALUE[lang]),
        ("custom_text[submit][message]", SUBMIT[lang]),
        ("payment_intent_data[description]", f"SnapEyes gift voucher {ref}"),
        ("payment_intent_data[metadata][voucher]", ref),
    ]
    meta = {"kind": "voucher", "voucher_kind": kind, "voucher_value": str(value), "market": market,
            "currency": pay.market_currency(market), "lang": lang, "ref": ref}
    camp = counter.pack(counter.parse(body.get("camp")))
    if camp:
        meta["src"] = camp
    # the Meta Conversions API's identifiers of this visit (api/_lib/meta.py checkout_meta), only while it is configured
    from . import meta as MC
    meta.update(MC.checkout_meta(body))
    params += [(f"metadata[{k}]", v) for k, v in meta.items()]
    r = pay.create_checkout_session(params, f"snapeyes-voucher-{ref}", "stripe create voucher session",
                                    pay.payment_methods(pay.visitor_country(market), pay.market_currency(market)))
    if r.status_code != 200:
        pay._raise_for(r, "stripe create voucher session")
    try:
        sess = r.json()
    except ValueError:
        raise pay.PayBusy("stripe create voucher session: unreadable reply") from None
    sid, url = (sess.get("id"), sess.get("url")) if isinstance(sess, dict) else (None, None)
    if not (isinstance(sid, str) and pay.SID_RE.fullmatch(sid) and isinstance(url, str) and url.startswith("https://")):
        raise pay.PayError("stripe create voucher session: the reply has no session id or no https url")
    pay.log(f"voucher {ref}: checkout {sid} {kind} {value} ({market}) {lang}")
    return {"ok": True, "url": url, "kind": kind, "value": value, "currency": pay.market_currency(market).upper(), "market": market}


# ----------------------------------------------------------------------------- paid
def is_voucher_session(sess):
    meta = sess.get("metadata") if isinstance(sess, dict) and isinstance(sess.get("metadata"), dict) else {}
    return isinstance(sess, dict) and sess.get("object") == "checkout.session" and meta.get("kind") == "voucher"


def _session_terms(sess):
    """(kind, value, market, lang) the server wrote into a voucher session, or None when they do not hold together."""
    meta = sess.get("metadata") if isinstance(sess.get("metadata"), dict) else {}
    kind, market = meta.get("voucher_kind"), meta.get("market")
    # an old kind is still read: a session of it opened before the owner's decision of 2026-11-25 (value vouchers) may be paid after it
    if (kind not in KINDS and kind != VALUE) or not market_ok(market):
        return None
    try:
        value = int(meta.get("voucher_value"))
    except (TypeError, ValueError):
        return None
    if kind == VALUE and value not in AMOUNTS:
        return None
    if value <= 0 or str(meta.get("currency") or "") != pay.market_currency(market):
        return None
    return kind, value, market, lang_of(meta.get("lang"))


def valid_day(paid_at):
    """The last day a voucher bought at paid_at can be used (YYYY-MM-DD, UTC)."""
    return time.strftime("%Y-%m-%d", time.gmtime(int(paid_at) + VALID_DAYS * 86400))


def redeem_by(day):
    """The end of that day (UTC) as Stripe's redeem_by."""
    return calendar.timegm(time.strptime(day, "%Y-%m-%d")) + 86399


def _coupon(cid, code, value, currency, day, sid, kind, lang):
    """Make the coupon of a voucher at Stripe, once (a coupon with this id that exists already is taken as made: same id, same code)."""
    params = [("id", cid), ("amount_off", str(value)), ("currency", currency), ("duration", "once"), ("max_redemptions", "1"),
              ("redeem_by", str(redeem_by(day))), ("name", COUPON_NAME[lang]),
              ("metadata[voucher_session]", sid), ("metadata[voucher_kind]", kind), ("metadata[code_end]", code[-4:])]
    r = pay._stripe("POST", "/v1/coupons", params, idem=f"snapeyes-voucher-coupon-{sid}")
    if r.status_code == 200:
        return
    try:
        err = (r.json() or {}).get("error") or {}
    except (ValueError, AttributeError):
        err = {}
    if r.status_code == 400 and err.get("code") == "resource_already_exists":
        return
    pay._raise_for(r, "stripe create voucher coupon")


def on_paid(sess, source):
    """A paid voucher session: its coupon, its record and its email, each once. Returns (state, info): state "ready" with {code, kind, value,
    currency, valid_until, mail}; "pending" (not paid yet); "refused" (not a voucher this server sold at its price: the owner is told)."""
    sid = sess.get("id")
    terms = _session_terms(sess)
    if terms is None or not isinstance(sid, str) or not pay.SID_RE.fullmatch(sid):
        pay.log(f"voucher session {str(sid)[:40]}: metadata unreadable, ignored")
        return "refused", {}
    if not pay.session_paid(sess):
        return "pending", {}
    kind, value, market, lang = terms
    currency = pay.market_currency(market)
    cur = str(sess.get("currency") or "").lower()
    if sess.get("amount_total") != value or cur != currency:
        pay.note_once(f"{TOP}/note_mismatch_{pay._order_tag(sid)}.json", "voucher_mismatch",
                      f"SnapEyes: a gift voucher payment does not match its price, please check {sid}",
                      f"Stripe session {sid} of a gift voucher ({kind}) was paid {pay.amount_text(sess.get('amount_total') or 0, 'en', cur)}, "
                      f"but the voucher costs {pay.amount_text(value, 'en', currency)}. No code was issued. Please check it in the "
                      f"Stripe Dashboard and refund it, then write to the buyer.\n")
        return "refused", {}
    if not pay.session_counts(sess):
        pay.log(f"voucher session {sid}: a TEST-mode payment, and this deployment takes no test orders: ignored")
        return "refused", {}
    code = code_for(sid)
    cid = coupon_id(code)
    path = record_path(cid)
    rec = store.get_json(path, timeout=8.0)
    if not isinstance(rec, dict):
        now = int(time.time())
        day = valid_day(now)
        _coupon(cid, code, value, currency, day, sid, kind, lang)
        rec = {"voucher": True, "coupon": cid, "session_id": sid, "kind": kind, "value": value, "currency": currency, "market": market,
               "lang": lang, "paid_at": now, "paid_iso": pay.iso(now), "valid_until": day, "livemode": bool(sess.get("livemode")),
               "source": source, "code_end": code[-4:]}
        if kind == VALUE:
            rec["ledger"] = 1           # a balance: its spends are the write-once entries of vouchers/<coupon id>/ (the module's VALUE VOUCHERS)
        meta = sess.get("metadata") if isinstance(sess.get("metadata"), dict) else {}
        camp = counter.parse(meta.get("src"))
        if camp:
            rec["camp"] = counter.pack(camp)
        try:
            store.put(path, store.json_bytes(rec), "application/json", upsert=False, timeout=8.0)
            pay.log(f"voucher {cid} SOLD via {source}: {kind} {pay.amount_text(value, 'en', currency)} ({market}) live={rec['livemode']}")
            # the Meta Conversions API's Purchase, once (the record was made just now): the event id the gift page's pixel sends too, made from a hash
            # of the session id, which shows the code (api/_lib/meta.py event_id); nothing in test mode or without the token
            from . import meta as MC
            cd = sess.get("customer_details") if isinstance(sess.get("customer_details"), dict) else {}
            MC.purchase("voucher", sess, cd.get("email") or sess.get("customer_email"), sess.get("amount_total"), currency, f"{pay.site()}/gift",
                        MC.country_of(sess, pay.MARKETS.get(market, {}).get("countries")))
        except store.StorageExists:
            rec = store.get_json(path, timeout=8.0) or rec
    # the owner's note, once (claimed: a note Resend could not take is tried again at the next call, the webhook's retry or the success page)
    pay.note_once(f"{TOP}/note_sold_{cid}.json", "voucher_sold",
                  f"SnapEyes: nupirktas dovanų kuponas, {pay.price_text(rec['value'], 'lt', rec['currency'])} (…{code[-4:]})",   # Lithuanian, at a glance, the code's end so Gmail does not thread two together (the owner, 2026-11-26)
                  f"A gift voucher was bought ({rec['kind']}: {pay.amount_text(rec['value'], 'en', rec['currency'])}, "
                  f"{'live' if rec.get('livemode') else 'TEST mode'}), valid until {rec.get('valid_until')}.\nStripe session {sid}, coupon {cid} "
                  f"(code ending {code[-4:]}).\nIf the buyer withdraws within 14 days and the voucher is unused: refund the payment "
                  f"in the Stripe Dashboard and delete the coupon {cid} (Product catalogue, Coupons).\n")
    mail = mail_once(sess, rec, code)
    return "ready", {"code": shown(code), "kind": kind, "value": value, "currency": currency.upper(), "valid_until": rec.get("valid_until"),
                     "mail": mail, "lang": lang}


def mail_once(sess, rec, code):
    """The buyer's email with the code, once (claimed): "sent", "done" (sent before), "off", "bad_address", "transient", "failed",
    "legal_unavailable"."""
    cd = sess.get("customer_details") if isinstance(sess.get("customer_details"), dict) else {}
    to = cd.get("email") or sess.get("customer_email")
    if not pay.email_configured():
        return "off"
    claim = f"{TOP}/{rec['coupon']}.mail.json"
    if not pay.claim_once(claim):
        cur = store.get_json(claim, timeout=6.0)
        return "done" if isinstance(cur, dict) and cur.get("state") == "sent" else "sending"
    try:
        pack = pay.legal_pack()
        docs = pay.pack_docs(pack, rec["lang"], rec["market"]) if pack else None
        if docs is None:
            pay._mark(claim, "retry")
            return "legal_unavailable"
        subject, text, html_body = mail(rec, code, docs)
        res = pay.send_mail(to, subject, text, f"snapeyes-voucher-mail-{rec['session_id']}", html_body)
    except Exception as e:  # noqa: the claim must not stay "sending" for the stale period
        pay._mark(claim, "retry")
        raise e
    pay._mark(claim, "retry" if res == "transient" else ("sent" if res == "sent" else "failed"), result=res)
    if res in ("bad_address", "failed"):
        pay.note_once(f"{TOP}/note_mail_{rec['coupon']}.json", "voucher_mail",
                      "SnapEyes: a gift voucher email could not be sent",
                      f"The email with the gift voucher code (session {rec['session_id']}, coupon {rec['coupon']}) could not be sent ({res}).\n"
                      f"The buyer sees the code on the page they came back to after paying. Please write to them (their address is in the "
                      f"Stripe session).\n")
    return res


def mail(rec, code, docs):
    """(subject, text, html) of the buyer's email: the code, its value, what it pays for, how it is used, the rules, the withdrawal, then the terms
    and the withdrawal information of the EU edition as text."""
    lang = rec["lang"]
    w = MAIL[lang]
    money = pay.price_text(rec["value"], lang, rec["currency"])
    subject = w["subject"].format(code=shown(code))
    how, rules, kind = w["how"], w["rules"], w["kind"].get(rec["kind"])
    if rec["kind"] == VALUE:
        # a value voucher (the owner's decision of 2026-11-25): the same first two steps, its own third step, its own rules and "For" row
        v = MAIL_VALUE[lang]
        how, rules, kind = "\n".join(w["how"].split("\n")[:2] + [v["step3"]]), v["rules"], v["kind"]
    blocks = [("p", w["hello"]), ("p", w["thanks"]),
              ("rows", list(zip(w["rows"], (shown(code), money, kind, pay.date_text(rec["valid_until"], lang))))),
              ("link", f"{pay.site()}/try?lang={lang}"),
              ("h", w["how_h"]), ("p", how), ("p", rules),
              ("h", w["wd_h"]), ("p", w["wd"]),
              ("p", w["bye"]), ("p", w["legal"]),
              ("rule",), ("doc", docs["withdrawal"]["text"]), ("rule",), ("doc", docs["terms"]["text"])]
    text, html_body = pay.render_mail(blocks, lang, subject)
    return subject, text, html_body


def status(sid):
    """GET /api/checkout?gift=<session id>: the success page's question. {ok, state: ready (with the code) | pending | expired | unknown}."""
    if not isinstance(sid, str) or not pay.SID_RE.fullmatch(sid):
        raise L.ClientError("This is not a voucher payment.")
    if not pay.stripe_key():
        raise pay.PayNotConfigured("STRIPE_SECRET_KEY is not set")
    sess = pay.retrieve_session(sid)
    if not is_voucher_session(sess):
        return {"ok": True, "state": "unknown"}
    state, info = on_paid(sess, "gift_page")
    if state == "pending":
        st = "expired" if sess.get("status") == "expired" else "pending"
        return {"ok": True, "state": st}
    if state != "ready":
        return {"ok": True, "state": "unknown"}
    return dict({"ok": True, "state": "ready"}, **info)


# ----------------------------------------------------------------------------- redeeming
def _invalid(why, text):
    return store.Answer(409, "voucher_invalid", text, False, why=why)


def lookup(code, market, order=None, use=None):
    """The voucher of a typed code for an order in this market: {coupon, value, currency, valid_until, ledger}. Raises store.Answer 409 voucher_invalid
    {why: format, unknown, used, expired, currency} when it cannot pay for this order. An old voucher (no ledger): value is its coupon's amount, as
    sold. A value voucher (ledger True, with its record as rec): value is its BALANCE now, without the reservations of this very order and use (order,
    use: "artwork" or "print"), which the checkout releases before it reserves again (it closes the order's earlier sessions first)."""
    c = normal(code)
    if c is None:
        raise _invalid("format", "This is not a voucher code. Please check it.")
    return by_coupon(coupon_id(c), market, order, use)


def by_coupon(cid, market, order=None, use=None):
    """lookup for a voucher known by its coupon id (the print offer reads it from the order's payment)."""
    if not isinstance(cid, str) or not CID_RE.fullmatch(cid):
        raise _invalid("unknown", "We do not know this voucher code. Please check it.")
    r = pay._stripe("GET", f"/v1/coupons/{cid}", timeout=10.0)
    if r.status_code == 404:
        raise _invalid("unknown", "We do not know this voucher code. Please check it.")
    if r.status_code != 200:
        pay._raise_for(r, "stripe retrieve voucher coupon")
    try:
        cp = r.json()
    except ValueError:
        raise pay.PayBusy("stripe retrieve voucher coupon: unreadable reply") from None
    if not isinstance(cp, dict) or cp.get("id") != cid or not isinstance(cp.get("amount_off"), int):
        raise _invalid("unknown", "We do not know this voucher code. Please check it.")
    rb = cp.get("redeem_by")
    until = time.strftime("%Y-%m-%d", time.gmtime(rb)) if isinstance(rb, int) else None
    if (cp.get("metadata") if isinstance(cp.get("metadata"), dict) else {}).get("voucher_kind") == VALUE:
        # a value voucher (the owner's decision of 2026-11-25): its record and its ledger say what is left; its own coupon is never redeemed
        rec = store.get_json(record_path(cid), timeout=8.0)
        if not isinstance(rec, dict) or rec.get("kind") != VALUE or not isinstance(rec.get("value"), int):
            raise pay.PayBusy(f"voucher {cid}: the coupon exists but its record cannot be read yet")
        if cp.get("valid") is False or (isinstance(rb, int) and rb < time.time()) or expired(rec):
            raise _invalid("expired", "This voucher has expired.")
        if str(cp.get("currency") or "").lower() != pay.market_currency(market) or not market_ok(market):
            raise _invalid("currency", "This voucher can be used for orders in euros only.")
        left = balance(rec, settle(cid, entries(cid)), skip=(order, use) if order and use else None, latest=True)
        if left <= 0:
            raise _invalid("used", "This voucher has already been used.")
        return {"coupon": cid, "value": left, "currency": pay.market_currency(market), "valid_until": rec.get("valid_until") or until,
                "ledger": True, "rec": rec}
    times, cap = cp.get("times_redeemed") or 0, cp.get("max_redemptions")
    if isinstance(cap, int) and times >= cap:
        raise _invalid("used", "This voucher has already been used.")
    if cp.get("valid") is False or (isinstance(rb, int) and rb < time.time()):
        raise _invalid("expired", "This voucher has expired.")
    if str(cp.get("currency") or "").lower() != pay.market_currency(market) or not market_ok(market):
        raise _invalid("currency", "This voucher can be used for orders in euros only.")
    return {"coupon": cid, "value": int(cp["amount_off"]), "currency": pay.market_currency(market), "valid_until": until, "ledger": False}


def check(code, market, order=None, use=None):
    """GET /api/checkout?voucher=<code>&m=<market>[&o=<order>[&u=print]]: the checkout's look at a typed code before it opens Stripe. {ok, valid, value,
    currency, valid_until} or the 409 voucher_invalid of lookup. value is what the voucher can pay now (a value voucher's balance); o names the order on
    the page, whose own reservation is not counted (a customer who came back from Stripe's page enters the code again); u=print asks for a print of
    that order (the order page's offer), which a voucher of the old kinds cannot pay (why artwork)."""
    if market is None:
        market = pay.DEFAULT_MARKET
    if not pay.stripe_key():
        raise pay.PayNotConfigured("STRIPE_SECRET_KEY is not set")
    order = order if isinstance(order, str) and store.ORDER_RE.fullmatch(order) else None
    use = "print" if use == "print" else "artwork"
    v = lookup(code, market, order, use if order else None)
    if use == "print" and not v.get("ledger"):
        raise _invalid("artwork", "This gift voucher is for an artwork.")
    return {"ok": True, "valid": True, "value": v["value"], "currency": v["currency"].upper(), "valid_until": v["valid_until"]}


# ----------------------------------------------------------------------------- the ledger of a value voucher (see VALUE VOUCHERS above)
def expired(rec):
    """Has the voucher's last day (UTC) passed?"""
    day = rec.get("valid_until") if isinstance(rec, dict) else None
    return not isinstance(day, str) or time.strftime("%Y-%m-%d", time.gmtime()) > day


def _entry_path(cid, n, mark=""):
    return f"{TOP}/{cid}/s{int(n):03d}{('.' + mark) if mark else ''}.json"


def entries(cid):
    """The ledger of a value voucher, oldest first, each entry with its state (reserved, paid or released) read from its marks. A storage error is
    raised: a balance is never guessed."""
    out = []
    for n in range(1, SPEND_MAX + 1):
        e = store.get_json(_entry_path(cid, n), timeout=6.0)
        if not isinstance(e, dict):
            break
        out.append(dict(e, n=n))
    if out:
        marks = pay.parallel([lambda n=e["n"], m=m: store.exists(_entry_path(cid, n, m), timeout=6.0) for e in out for m in ("paid", "released", "session")])
        for i, e in enumerate(out):
            e["state"] = "paid" if marks[3 * i] else "released" if marks[3 * i + 1] else "reserved"
            e["bound"] = bool(marks[3 * i + 2])     # its Stripe session exists (bind wrote the mark): a later checkout of the voucher may expire it
    return out


def _mark(cid, n, mark, info):
    """A mark of an entry, written once (a second writer of the same mark changes nothing). True when this call wrote it."""
    try:
        store.put(_entry_path(cid, n, mark), store.json_bytes(dict(info, t=int(time.time()), iso=pay.iso())), "application/json", upsert=False, timeout=8.0)
        return True
    except store.StorageExists:
        return False


def settle(cid, es):
    """A reservation whose session ended more than SETTLE_GRACE ago and that nobody committed or released (a lost webhook, an expiry nobody saw) is
    decided by its own coupon at Stripe, which is final once the session cannot be paid any more: redeemed, it was paid; not redeemed or gone, it is
    released. Stripe not answering leaves it reserved (it keeps counting against the balance, so it is never spent twice). Returns es."""
    now = time.time()
    for e in es:
        if e.get("state") != "reserved" or not isinstance(e.get("until"), int) or now < e["until"] + SETTLE_GRACE:
            continue
        try:
            r = pay._stripe("GET", f"/v1/coupons/{e.get('coupon')}", timeout=8.0)
            cp = r.json() if r.status_code == 200 else None
        except Exception as ex:  # noqa: the reservation stays as it is and is asked about again at the next read
            pay.log(f"voucher {cid}: entry {e['n']} not settled ({type(ex).__name__})")
            continue
        if r.status_code == 200 and isinstance(cp, dict) and (cp.get("times_redeemed") or 0) >= 1:
            _mark(cid, e["n"], "paid", {"source": "settle"})
            e["state"] = "paid"
        elif r.status_code in (200, 404):
            _mark(cid, e["n"], "released", {"why": "settle"})
            e["state"] = "released"
    return es


def balance(rec, es, skip=None, latest=False):
    """What is left of a value voucher: its value less every entry that is not released (a reservation counts until it is paid or released). skip
    (order, use): the reservations of that order and use are left out (the checkout releases them before it reserves again). latest: the answer of a
    look before a checkout (the page's check, the print offer): every reservation whose Stripe session exists is left out too, because the latest
    checkout of a voucher wins and expires those sessions first (supersede); a reservation still being made this second (no session yet) counts."""
    used = sum(int(e.get("amount") or 0) for e in es if e.get("state") != "released"
               and not (skip and e.get("state") == "reserved" and e.get("order") == skip[0] and e.get("use") == skip[1])
               and not (latest and e.get("state") == "reserved" and e.get("bound")))
    return max(0, int(rec.get("value") or 0) - used)


def pays(total, left):
    """What a voucher with this much left pays of a total: all of it it can, but never so much that a remainder under Stripe's minimum charge (MIN_CHARGE)
    is left to pay: such a remainder is made MIN_CHARGE and the voucher keeps the difference (the owner's decision of 2026-11-25 (value vouchers); Stripe
    refuses a session whose total is above 0 and under its minimum)."""
    amount = max(0, min(int(left), int(total)))
    if 0 < int(total) - amount < MIN_CHARGE:
        amount = max(0, int(total) - MIN_CHARGE)
    return amount


def supersede(cid, es):
    """The latest checkout of a voucher wins (the owner's decision of 2026-11-25 (value vouchers)): before a checkout reserves, every other reservation of
    the voucher whose Stripe session exists (any order, any use) has that session expired at Stripe and is released. A session that is no longer open
    cannot be expired: paid, its entry is marked paid; completed and still settling, or not readable, the entry stays reserved (never released on a
    guess). A reservation with no session yet (a checkout in flight this second) stays as it is. Returns es with the states as they are now."""
    for e in es:
        if e.get("state") != "reserved" or not e.get("bound"):
            continue
        try:
            sid = (store.get_json(_entry_path(cid, e["n"], "session"), timeout=6.0) or {}).get("session")
            if not (isinstance(sid, str) and pay.SID_RE.fullmatch(sid)):
                continue
            sess = pay.expire_session(sid)
            if not isinstance(sess, dict):
                continue
            if sess.get("status") == "expired":
                _mark(cid, e["n"], "released", {"why": "superseded", "session": sid})
                e["state"] = "released"
                pay.log(f"voucher {cid}: entry {e['n']} superseded by a later checkout: its session {sid} expired, released")
            elif pay.session_paid(sess):
                _mark(cid, e["n"], "paid", {"source": "superseded_check", "session": sid})
                e["state"] = "paid"
        except Exception as ex:  # noqa: the entry stays reserved; it counts against the balance and is settled after its end
            pay.log(f"voucher {cid}: entry {e['n']} not superseded now ({type(ex).__name__})")
    return es


def spend(gift, order, use, total, until, lang="en"):
    """Reserve what a value voucher pays of one checkout (min(balance, total)) and make the fresh single-use coupon of that session. gift: lookup's
    answer (ledger True); until: the session's end (epoch seconds). Returns the spend {coupon, value, base, n, until, left: the balance it was taken
    from} that pay.create_session and
    prints.addon_buy attach to the session; 409 voucher_invalid used when nothing is left. The entry is claimed write-once: a checkout that loses the
    race for an entry reads the ledger again and computes the balance anew (at most SPEND_TRIES times; then it is busy)."""
    cid, rec = gift["coupon"], gift["rec"]
    currency = rec.get("currency") or "eur"
    for _ in range(SPEND_TRIES):
        es = supersede(cid, settle(cid, entries(cid)))
        left = balance(rec, es)
        amount = pays(int(total), left)
        n = len(es) + 1
        if amount <= 0 or n > SPEND_MAX:
            raise _invalid("used", "This voucher has already been used.")
        now = int(time.time())
        entry = {"v": 1, "n": n, "voucher": cid, "coupon": f"{cid}_s{n:03d}", "amount": amount, "currency": currency, "order": order, "use": use,
                 "at": now, "iso": pay.iso(now), "until": int(until)}
        try:
            store.put(_entry_path(cid, n), store.json_bytes(entry), "application/json", upsert=False, timeout=8.0)
            break
        except store.StorageExists:
            continue        # another checkout took entry n a moment ago: read the ledger again
    else:
        raise pay.PayBusy(f"voucher {cid}: the ledger is busy")
    params = [("id", entry["coupon"]), ("amount_off", str(amount)), ("currency", currency), ("duration", "once"), ("max_redemptions", "1"),
              ("redeem_by", str(int(until) + COUPON_MARGIN)), ("name", COUPON_NAME[lang_of(lang)]),
              ("metadata[voucher]", cid), ("metadata[spend]", str(n)), ("metadata[order]", str(order)), ("metadata[use]", str(use))]
    try:
        r = pay._stripe("POST", "/v1/coupons", params, idem=f"snapeyes-voucher-spend-{cid}-{n}")
        ok = r.status_code == 200
        if not ok:
            try:
                err = (r.json() or {}).get("error") or {}
            except (ValueError, AttributeError):
                err = {}
            ok = r.status_code == 400 and err.get("code") == "resource_already_exists"
        if not ok:
            pay._raise_for(r, "stripe create voucher spend coupon")
    except Exception:
        _mark(cid, n, "released", {"why": "coupon_failed"})
        raise
    pay.log(f"voucher {cid}: entry {n} reserves {amount} for the {use} of order {order} until {int(until)}")
    return {"coupon": entry["coupon"], "value": amount, "base": cid, "n": n, "until": int(until), "left": left}


def unspend(sp, why):
    """Give a reservation back (its session could not be made). Never raises: a reservation left is settled after its end anyway."""
    try:
        _mark(sp["base"], sp["n"], "released", {"why": why})
    except Exception as e:  # noqa
        pay.log(f"voucher {sp.get('base')}: entry {sp.get('n')} not released now ({type(e).__name__}); it is settled after its end")


def bind(sp, sid):
    """Note the Stripe session a reservation was made for (the ledger's view shows it). Never raises."""
    try:
        _mark(sp["base"], sp["n"], "session", {"session": sid})
    except Exception as e:  # noqa
        pay.log(f"voucher {sp.get('base')}: entry {sp.get('n')} session not noted ({type(e).__name__})")


def metadata(sp):
    """The session metadata of a value voucher's spend beside voucher and voucher_value: the voucher's own coupon and the entry."""
    return {"voucher_base": sp["base"], "voucher_n": str(int(sp["n"]))} if isinstance(sp, dict) and sp.get("base") else {}


def spend_of(sess):
    """(the voucher's coupon id, entry n) of a session made with a value voucher's spend, or None. The three keys must agree (the server wrote them)."""
    meta = sess.get("metadata") if isinstance(sess, dict) and isinstance(sess.get("metadata"), dict) else {}
    base, n = meta.get("voucher_base"), meta.get("voucher_n")
    if (isinstance(base, str) and CID_RE.fullmatch(base) and isinstance(n, str) and re.fullmatch(r"[0-9]{1,3}", n)
            and meta.get("voucher") == f"{base}_s{int(n):03d}"):
        return base, int(n)
    return None


def commit(sess, source):
    """A PAID session that spent a value voucher: its entry is marked paid, once (pay.record_paid for the artwork, prints.addon_record for a print).
    Never raises: a mark that could not be written now is settled from the coupon at Stripe after the session's end."""
    s = spend_of(sess)
    if not s:
        return
    try:
        meta = sess.get("metadata") or {}
        if _mark(s[0], s[1], "paid", {"session": sess.get("id"), "order": meta.get("order"), "source": source, "amount_total": sess.get("amount_total")}):
            pay.log(f"voucher {s[0]}: entry {s[1]} PAID via {source} (session {sess.get('id')})")
    except Exception as e:  # noqa
        pay.log(f"voucher {s[0]}: entry {s[1]} not marked paid now ({type(e).__name__}); it is settled after its end")


def release_session(sess, why="replaced"):
    """An EXPIRED session that held a value voucher's reservation gives it back (the checkouts expire an order's earlier sessions before they make a
    new one; a paid session is never expired). Never raises."""
    s = spend_of(sess)
    if not s or sess.get("status") != "expired":
        return
    try:
        if _mark(s[0], s[1], "released", {"why": why, "session": sess.get("id")}):
            pay.log(f"voucher {s[0]}: entry {s[1]} released ({why}, session {sess.get('id')})")
    except Exception as e:  # noqa
        pay.log(f"voucher {s[0]}: entry {s[1]} not released now ({type(e).__name__}); it is settled after its end")


def of_order(paid):
    """The value voucher an order's artwork was paid with (paid.json's voucher.base), or None (no voucher, or an old one: it paid once)."""
    v = paid.get("voucher") if isinstance(paid, dict) else None
    base = v.get("base") if isinstance(v, dict) else None
    return base if isinstance(base, str) and CID_RE.fullmatch(base) else None


def offer_balance(paid, order):
    """What the order page's print offer says of the voucher the order was paid with: {balance, valid_until} while something is left and it has not
    expired, else None. Reads the record and the ledger only (the checkout asks Stripe about the voucher itself). Never raises."""
    cid = of_order(paid)
    if not cid:
        return None
    try:
        rec = store.get_json(record_path(cid), timeout=6.0)
        if not isinstance(rec, dict) or rec.get("kind") != VALUE or expired(rec):
            return None
        left = balance(rec, settle(cid, entries(cid)), skip=(order, "print"), latest=True)
        return {"balance": left, "valid_until": rec.get("valid_until")} if left > 0 else None
    except Exception as e:  # noqa: the offer is the offer without it
        pay.log(f"order {order}: the voucher's balance not read ({type(e).__name__})")
        return None


def view(cid):
    """The ledger as the record's spends: [{n, order, use, amount, state, session, at, until}] (the tests and the owner read it)."""
    es = entries(cid)
    ss = pay.parallel([lambda n=e["n"]: store.get_json(_entry_path(cid, n, "session"), timeout=6.0) for e in es]) if es else []
    return [{"n": e["n"], "order": e.get("order"), "use": e.get("use"), "amount": e.get("amount"), "state": e["state"],
             "session": s.get("session") if isinstance(s, dict) else None, "at": e.get("iso"), "until": e.get("until")} for e, s in zip(es, ss)]


def price_row(paid, lang, currency, price_text):
    """The confirmation e-mail's price for an order a voucher paid (paid["voucher"]): "<price>, gift voucher -<discount>, paid <paid>"; None without one."""
    v = paid.get("voucher") if isinstance(paid, dict) else None
    if not isinstance(v, dict):
        return None
    try:
        listed, discount = int(v["price"]), int(v["discount"])
    except (KeyError, TypeError, ValueError):
        return None
    return PRICE_ROW[lang_of(lang)].format(price=price_text(listed, lang, currency), discount=price_text(discount, lang, currency),
                                           paid=price_text(paid.get("amount_total") or 0, lang, currency))
