"""French ("fr") strings and email texts for api/_lib/pay.py, key for key (the twin of pay_lv.py).

What is here, and where pay.py uses it once "fr" is in LANGS:
  SELLER_FR            SELLER["fr"]            the seller line of the short emails when the legal pack is missing
  CONSENT_TEXT_FR      CONSENT_TEXT["fr"]      word for word src/shared/legal.ts CHECKOUT_LEGAL.fr.withdrawalConsent
  SUBMIT_NOTE_FR       SUBMIT_NOTE["fr"]       Stripe's note above its pay button (custom_text.submit), with the
                                               order button words of Art. 8(2) Directive 2011/83/EU in its official
                                               French text, "commande avec obligation de paiement"
  ITEM_DESC_FR         ITEM_DESC["fr"]         the Stripe line item's description
  item_name_fr()       item_name() for "fr"
  price_text_fr()      price_text() for "fr": "24,97 €" (EUR); amount_text_fr() the plain one ("24,97 EUR")
  when_text_fr()       when_text() for "fr": "29/09/2026 à 10:15 UTC"
  date_text_fr()       date_text() for "fr": "29/09/2026"
  quoted_fr()          quoted() for "fr": the text in guillemets with no-break spaces inside
  seller_lines_fr()    seller_lines() for "fr"
  confirmation_fr()    the "fr" branch of confirmation_mail(): (subject, blocks) before the legal texts are appended
  ready_fr()           the "fr" branch of ready_mail(): (subject, blocks)
  READY_PRINT_FR       READY_PRINT["fr"]       the ready email's section about a print (heading, paragraph), when the order can buy one

French: France, Belgium and Luxembourg pay in euros, so a price is the euro amount as the French write it, "24,97 €"
(decimal comma, no-break space before the sign, thousands with a no-break space), as src/shared/markets.ts money() does on
the page. Dates are numeric, day/month/year with two-digit day and month ("29/09/2026"). A no-break space (U+00A0, never
the narrow U+202F) stands before : ; ? ! % and € and inside the guillemets; the row labels end with one, because
pay.render_mail writes the colon itself ("Prix\u00a0: 24,97 €"). "vous" without an agreement that would guess the reader's gender; the greeting carries no name.
The withdrawal right is "droit de rétractation" and the online function's label "Se rétracter du contrat ici"
(src/shared/legal.ts WITHDRAWAL_ONLINE.fr; Art. 11a Directive 2011/83/EU).
The confirmation is the durable-medium confirmation of Art. 8(7) Directive 2011/83/EU: it repeats the consent
checkbox word for word and confirms it, before anything is made (as the English one does).
No en or em dashes anywhere (owner rule). Stand-alone on purpose: no import of pay, so it can be reviewed and tested
on its own; pay.py passes in what it has computed.
"""
import calendar
import time
from . import catalogue
from . import words as W

SELLER_FR = "MB «\u00a0Portretizuokis\u00a0», numéro d’entreprise\u00a0: 305605052, Gedimino g. 22A-14, LT-44319 Kaunas, Lituanie"

# The withdrawal waiver, word for word as the checkout shows it (src/shared/legal.ts CHECKOUT_LEGAL.fr). Adding it means a new
# CONSENT_VERSION in pay.py AND src/shared/legal.ts together (old versions keep their texts in CONSENT_TEXTS). Both elements of
# Art. 16(m) Directive 2011/83/EU: the express consent to start before the period ends, and the knowledge of losing the right.
CONSENT_TEXT_FR = ("J’accepte expressément que SnapEyes commence immédiatement la réalisation de mon œuvre numérique, avant la fin "
                   "du délai de rétractation. Je reconnais perdre mon droit de rétractation dès que cette réalisation a commencé.")

# Stripe shows this right above its pay button, the click that makes the order binding: so the statutory words of
# Art. 8(2) Directive 2011/83/EU in French ("commande avec obligation de paiement") stand at that click too.
# the owner's decision of 2026-11-25, the second one of that day: only the order button sentence (its own legal role); nothing about the start or withdrawal (that is in the terms)
SUBMIT_NOTE_FR = "En appuyant sur le bouton de paiement, vous passez une commande avec obligation de paiement."

ITEM_DESC_FR = "Fichier numérique, JPEG, 4096\u00a0px."

STYLE_NAMES = catalogue.names()      # the brand name of every style id, English in every language (api/_lib/styles_registry.py)

# the months, as French writes a date in words ("29 septembre 2026"); the emails write dates in numbers ("29/09/2026"), so
# these are only for a caller that wants the word
MONTHS_FR = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")

NBSP = "\u00a0"


def item_name_fr(spec, layout=True):
    """The Stripe line item and the confirmation's "Article" row: "Œuvre d’iris SnapEyes, 2 yeux, Clean Iris, fichier numérique
    4096 px". The style is as an order prints it (catalogue.style_label: the look is part of it, "Universe, Vortex"); a style of
    the v3 engine with two or more eyes names its layout after the style ("3 yeux, Family Colours, Triangle, ...") unless layout
    is False (the confirmation adds its own "disposition : ..." phrase). The layout word is catalogue.layout_name("fr", ...): English
    until api/_lib/layout_names.py has French words."""
    n, style = int(spec["eyes"]), catalogue.style_label(spec["style"], int(spec["eyes"]), spec.get("opts"))
    word = ""
    if layout and n > 1 and catalogue.known(spec["style"]) and not catalogue.is_legacy(spec["style"]):
        word = catalogue.layout_name("fr", spec.get("layout"))
    eyes = "yeux" if n > 1 else "œil"
    return f"Œuvre d’iris SnapEyes, {n} {eyes}, {style}{', ' + word if word else ''}, fichier numérique 4096\u00a0px"


def _group(n):
    """Thousands with a no-break space ("1 000"); below 10 000 too, as the euro amounts here never reach it."""
    return f"{int(n):,}".replace(",", NBSP)


def price_text_fr(minor, currency="eur"):
    """A price as the French site shows it, in the currency the order was paid in: "24,97 €" (EUR).
    HUF (a French-language order on the forint list, unlikely): Stripe sends it as a two-decimal amount, shown in whole
    forints, "6 990 HUF". Any other currency: "39,00 AUD"."""
    try:
        c = int(minor)
    except (TypeError, ValueError):
        c = 0
    cur = str(currency or "eur").lower()
    if cur == "huf":
        return f"{_group(round(c / 100))}{NBSP}HUF"
    whole, cents = f"{_group(c // 100)}", f"{c % 100:02d}"
    if cur == "eur":
        return f"{whole},{cents}{NBSP}€"
    return f"{whole},{cents}{NBSP}{cur.upper()}"


def amount_text_fr(minor, currency="eur"):
    """The plain amount with the currency code, as amount_text() writes it ("24,97 EUR", "6 990 HUF")."""
    try:
        c = int(minor)
    except (TypeError, ValueError):
        c = 0
    cur = str(currency or "eur").upper()
    if cur == "HUF":
        return f"{_group(round(c / 100))} HUF"
    return f"{_group(c // 100)},{c % 100:02d} {cur}"


def _day(g):
    """"29/09/2026" of a struct_time: two-digit day and month."""
    return f"{g.tm_mday:02d}/{g.tm_mon:02d}/{g.tm_year}"


def when_text_fr(ts, seconds=False):
    """A moment for a customer: "29/09/2026 à 10:15 UTC". ts: unix seconds or an ISO text."""
    if isinstance(ts, str):
        try:
            ts = calendar.timegm(time.strptime(ts.strip()[:19], "%Y-%m-%dT%H:%M:%S"))
        except ValueError:
            return ts
    try:
        g = time.gmtime(float(ts))
    except (TypeError, ValueError, OverflowError):
        return str(ts)
    hm = f"{g.tm_hour:02d}:{g.tm_min:02d}" + (f":{g.tm_sec:02d}" if seconds else "")
    return f"{_day(g)} à {hm} UTC"


def date_text_fr(day_iso):
    """A date for a customer from "YYYY-MM-DD": "29/09/2026"."""
    try:
        g = time.strptime(str(day_iso)[:10], "%Y-%m-%d")
    except ValueError:
        return str(day_iso)
    return _day(g)


def quoted_fr(text):
    return f"«{NBSP}{text}{NBSP}»"


def seller_lines_fr(pack=None, contact="info@snapeyes.com"):
    """The seller as a French email signs: company and code, address, representative and phone when set, email.
    pack: the legal pack (its seller company/address in "fr" once plain.ts LANGS has "fr")."""
    s = (pack or {}).get("seller") if isinstance(pack, dict) else None
    if not isinstance(s, dict) or not isinstance((s.get("company") or {}).get("fr"), str):
        return SELLER_FR.replace(", Gedimino", "\nGedimino") + f"\nE-mail\u00a0: {contact}"
    out = [f"{s['company']['fr']}, numéro d’entreprise\u00a0: {s['code']}", s["address"]["fr"]]
    if s.get("representative"):
        out.append(f"Représentée par\u00a0: {s['representative']}")
    if s.get("phone"):
        out.append(f"Téléphone\u00a0: {s['phone']}")
    out.append(f"E-mail\u00a0: {s.get('email') or contact}")
    return "\n".join(out)


SIGN_OFF_FR = "Bien à vous,\nSnapEyes"
QUESTIONS_FR = "Une question\u00a0? Écrivez à info@snapeyes.com."
GREETING_FR = "Bonjour,"
BUTTON_FR = "Se rétracter du contrat ici"    # src/shared/legal.ts WITHDRAWAL_ONLINE.fr.button (Art. 11a(1) Directive 2011/83/EU)


def confirmation_fr(*, order, spec, n, layout, price, paid_at, consent_at, consent_text, auto, link, wlink,
                    terms_url, updated_day, seller):
    """The "fr" branch of confirmation_mail(): (subject, blocks). pay.py computes what it computes for English
    (link, wlink, price with price_text_fr, layout as catalogue.layout_name("fr", id) gives it, auto = server_starts(pack), the terms URL and
    the pack's "updated" day, seller = seller_lines_fr(pack)) and then appends the rule and the two legal texts.
    The second block begins as pay.INTRO_TERMS["fr"] does ("Merci "): pay.terms_mail knows the intro by its first letters."""
    rows = [("Numéro de commande\u00a0", order),
            ("Date du contrat\u00a0", when_text_fr(paid_at)),
            ("Article\u00a0", item_name_fr(dict(spec, eyes=n), False) + (f", disposition\u00a0: {layout}" if n > 1 and layout else ""))]
    names = W.names_text(spec.get("names"))
    if names:
        rows.append(("Noms sur l’œuvre\u00a0", names))
    if spec.get("title"):
        rows.append(("Titre sur l’œuvre\u00a0", spec["title"]))
    if spec.get("date"):
        rows.append(("Date sur l’œuvre\u00a0", spec["date"]))
    rows += [("Livraison\u00a0", "un fichier numérique (JPEG, 4096\u00a0px sur le côté le plus long) sur votre page de commande\u00a0; ni tirage "
                           "ni cadre ne sont expédiés"),
             ("Prix\u00a0", f"{price}. C’est le prix définitif\u00a0: nous ne sommes pas immatriculés à la TVA, donc aucune TVA n’est "
                      f"facturée."),
             ("Paiement\u00a0", "payé par Stripe")]
    subject = f"Votre commande SnapEyes {order}\u00a0: confirmation de commande"
    blocks = [
        ("p", GREETING_FR),
        ("p", "Merci pour votre commande. Cet e-mail confirme votre contrat avec nous. Merci de le conserver\u00a0: il contient votre "
              "commande, votre accord pour un début immédiat, les informations sur la rétractation avec le modèle de formulaire "
              "de rétractation, et nos conditions générales de vente."),
        ("h", "Votre page de commande"),
        ("link", link),
        ("p", ("Nous commençons la réalisation de votre œuvre juste après l’envoi de cet e-mail\u00a0; vous n’avez pas besoin de garder "
               "une page ouverte. Elle est en général prête en quelques minutes\u00a0: vous téléchargez le fichier sur votre page de "
               "commande, et nous vous écrivons par e-mail dès qu’il est prêt. "
               if auto else
               "Lorsque vous l’ouvrez, nous commençons la réalisation de votre œuvre (elle est en général prête en quelques "
               "minutes), et vous y téléchargez le fichier. ") +
              "Gardez ce lien pour vous\u00a0: toute personne qui l’a peut télécharger votre œuvre."),
        ("h", "Votre commande"),
        ("rows", rows),
        ("h", "Votre accord pour un début immédiat"),
        ("p", f"Avant de payer, le {when_text_fr(consent_at)}, vous avez coché cette case\u00a0:"),
        ("quote", quoted_fr(consent_text)),
        ("p", "Nous confirmons votre accord exprès et votre reconnaissance. Nous ne commençons la réalisation de votre fichier "
              "qu’après l’envoi de cet e-mail. Une fois que nous avons commencé, votre droit de rétractation prend fin."),
        ("h", "Votre droit de rétractation"),
        ("p", "Comme nous commençons la réalisation de votre fichier juste après l’envoi de cet e-mail, votre droit de rétractation "
              "prend en général fin en quelques instants. Tant que nous n’avons pas commencé, vous pouvez vous rétracter du "
              f"contrat avec le bouton «\u00a0{BUTTON_FR}\u00a0» sur la page de rétractation de votre commande\u00a0:"
         if auto else
              f"Tant que nous n’avons pas commencé, vous pouvez vous rétracter du contrat avec le bouton «\u00a0{BUTTON_FR}\u00a0» sur la "
              "page de rétractation de votre commande. Ce lien l’ouvre sans lancer la réalisation de votre fichier "
              "(contrairement au lien de la page de commande ci-dessus)\u00a0:"),
        ("link", wlink),
        ("p", "Vous pouvez aussi vous rétracter par e-mail à info@snapeyes.com ou avec le modèle de formulaire de rétractation. "
              "Les informations complètes sur la rétractation se trouvent plus bas dans cet e-mail."),
        ("h", "Nos conditions générales de vente"),
        ("p", f"Nos conditions générales de vente en vigueur au {date_text_fr(updated_day)} s’appliquent à votre commande. Leur texte "
              f"complet se trouve à la fin de cet e-mail\u00a0; vous pouvez aussi les lire ici\u00a0:"),
        ("link", terms_url),
        ("p", QUESTIONS_FR),
        ("p", SIGN_OFF_FR),
        ("p", seller),
    ]
    return subject, blocks


# the section pay.ready_mail adds when the order can buy a print now (pay.READY_PRINT["fr"]): heading, paragraph, no price
READY_PRINT_FR = ("Votre œuvre en tirage",
                  "Vous pouvez aussi commander votre œuvre en tirage\u00a0: sous verre acrylique, sur métal brillant, sur toile, en affiche "
                  "ou en bloc acrylique. Et aussi en porte-clés. Chaque tirage est fabriqué sur commande et envoyé chez vous. Vous trouvez "
                  "les tirages sur votre page de commande, sous votre œuvre.")


def ready_fr(*, order, link, checked, seller):
    """The "fr" branch of ready_mail(): (subject, blocks)."""
    subject = "Votre œuvre SnapEyes est prête"
    blocks = [("p", GREETING_FR),
              ("p", ("Votre œuvre d’iris est prête et vérifiée." if checked else
                     "Votre œuvre d’iris est prête.") +
                    " Téléchargez-la sur votre page de commande\u00a0:"),
              ("link", link), ("p", f"Commande\u00a0: {order}"), ("p", QUESTIONS_FR),
              ("p", SIGN_OFF_FR), ("p", seller)]
    return subject, blocks
