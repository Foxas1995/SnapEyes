"""French ("fr") strings and email texts for api/_lib/withdraw.py, key for key (the twin of withdraw_lv.py).

  STATEMENT_FR        STATEMENT["fr"]: word for word src/order/copy.fr.ts withdraw.statement (the model withdrawal form
                      of Annex I(B) Directive 2011/83/EU in its French text, "Modèle de formulaire de rétractation": "Je ...
                      vous notifie ... par la présente ma ... rétractation du contrat portant sur ...", here for the supply of
                      digital content)
  HOLIDAYS_FR,        France's public holidays (Code du travail, art. L3133-1): 1 Jan, Easter Monday, 1 May, 8 May, Ascension
  EASTER_FR           Day, Whit Monday, 14 Jul, 15 Aug, 1 Nov, 11 Nov, 25 Dec. New against the table of the other languages:
                      8 May, 14 Jul, 11 Nov; period_end() takes the latest end anywhere, so adding them only ever lengthens a
                      period (the consumer's side). withdraw.py must add them to holidays() to count.
                      NOT in the table: Good Friday and 26 December, holidays in Alsace and Moselle only (both are in the table
                      already through other countries), and the days of the overseas departments (abolition of slavery). The owner
                      looks at every lapsed statement by hand, as for the holidays of other countries.
  receipt_fr()        the "fr" branch of receipt_mail(): (subject, blocks)
  unmatched_fr()      the "fr" branch of unmatched_mail(): (subject, blocks)

The receipt is the acknowledgement of receipt on a durable medium (Art. 11a(4) Directive 2011/83/EU, "accusé de réception de la
rétractation sur un support durable"): it names the content of the withdrawal and the date and time it was received. "vous", as the
order page's withdrawal form, without an agreement that would guess the reader's gender. The greeting carries no name (see
pay_fr.py); the name stays in the rows, whose labels end with a no-break space (pay.render_mail writes the colon). No en or em dashes (owner rule).
Stand-alone: the dates and the money come in formatted by pay_fr (when_text_fr, date_text_fr, price_text_fr).
"""
from .pay_fr import (GREETING_FR, QUESTIONS_FR, SIGN_OFF_FR, date_text_fr, quoted_fr, when_text_fr)

STATEMENT_FR = ("Je vous notifie par la présente ma rétractation du contrat portant sur la fourniture du contenu numérique "
                "suivant\u00a0: œuvre SnapEyes, commande {order}.")

HOLIDAYS_FR = ((1, 1), (5, 1), (5, 8), (7, 14), (8, 15), (11, 1), (11, 11), (12, 25))
EASTER_FR = (1, 39, 50)                # Easter Monday (lundi de Pâques), Ascension Day (Ascension), Whit Monday (lundi de Pentecôte)

UNKNOWN_FR = "date inconnue"


def _w(ts):
    return when_text_fr(ts) if ts else UNKNOWN_FR


def receipt_fr(stmt, *, order, name, money, by_day, last_day, seller):
    """The "fr" branch of receipt_mail(). withdraw.py passes what it computes for English: order (or the echoed
    order given), name = echo_name(...), money = _money(stmt, "fr") with price_text_fr in the order's currency,
    by_day = the refund-by day "YYYY-MM-DD", last_day = _last_day(stmt) for a lapsed period, seller =
    seller_lines_fr(pack)."""
    got = when_text_fr(stmt["received_at"], seconds=True)
    rows = [("Reçue le\u00a0", got), ("Commande\u00a0", order), ("Nom\u00a0", name or "-"),
            ("E-mail pour cet accusé de réception\u00a0", stmt["email"])]
    outcome, reason = stmt.get("outcome"), stmt.get("reason")
    by = date_text_fr(by_day)
    if outcome == "withdrawn" and reason in ("payment_settling", "payment_unknown"):
        what = ["Rien ne sera réalisé pour cette commande. Votre paiement était encore en cours de traitement au moment de votre "
                "rétractation. S’il nous parvient, nous vous le remboursons intégralement, par le moyen de paiement que vous avez "
                "utilisé, dans un délai de 14\u00a0jours au plus tard. Cela n’occasionne aucuns frais pour vous."]
    elif outcome == "withdrawn":
        first = ""
        if stmt.get("already") and stmt.get("first_at"):
            first = f" (nous avions déjà reçu votre rétractation le {_w(stmt['first_at'])})"
        what = [f"Votre rétractation prend effet{first}. Votre commande est arrêtée\u00a0: rien ne sera réalisé. Comme indiqué dans nos "
                f"informations sur la rétractation, nous vous remboursons sans retard excessif, au plus tard le {by}, les {money} que "
                f"vous avez payés, par le moyen de paiement que vous avez utilisé. Cela n’occasionne aucuns frais pour vous."]
    elif outcome == "lapsed" and reason == "period_over":
        end = date_text_fr(last_day)
        what = [f"Le délai de rétractation de 14\u00a0jours pour cette commande a pris fin le {end}. Votre droit de rétractation avait donc "
                f"déjà pris fin lorsque votre déclaration nous est parvenue. Nous examinerons quand même votre déclaration "
                f"personnellement et nous vous répondrons par e-mail."]
    elif stmt.get("consent_kind") == "by_terms":   # lapsed: making began on an order placed under the terms (the owner's decision of 2026-11-25, the second one of that day)
        what = [f"Nous avons commencé la réalisation de votre fichier (début\u00a0: {_w(stmt.get('began_at'))}). Selon nos conditions générales de vente, "
                f"qui s’appliquent à votre commande, vous avez accepté en payant que nous commencions immédiatement et qu’il ne soit plus possible "
                f"de se rétracter du contrat une fois que nous avons commencé. Votre droit de rétractation avait donc déjà pris fin lorsque votre "
                f"déclaration nous est parvenue. Votre commande est maintenue, et votre fichier est livré sur votre page de commande.",
                "Nous examinerons quand même votre déclaration personnellement et nous vous répondrons par e-mail. Vos droits légaux "
                "en cas de fichier défectueux restent inchangés."]
    else:   # lapsed: making began after the consent and the confirmation
        what = [f"Lors de votre commande, vous avez accepté expressément que nous commencions immédiatement la réalisation de votre "
                f"fichier et confirmé que vous perdez votre droit de rétractation une fois que nous avons commencé (votre accord\u00a0: "
                f"{_w(stmt.get('consent_at'))}). Nous l’avons confirmé dans notre e-mail de confirmation de commande (envoi\u00a0: "
                f"{_w(stmt.get('confirmation_at'))}), et nous avons commencé la réalisation de votre fichier (début\u00a0: "
                f"{_w(stmt.get('began_at'))}). Votre droit de rétractation avait donc déjà pris fin lorsque votre déclaration nous "
                f"est parvenue. Votre commande est maintenue, et votre fichier est livré sur votre page de commande.",
                "Nous examinerons quand même votre déclaration personnellement et nous vous répondrons par e-mail. Vos droits légaux "
                "en cas de fichier défectueux restent inchangés."]
    moved = []
    if stmt.get("email_given"):
        moved = ["Vous avez indiqué une autre adresse pour cet accusé de réception. Nous l’envoyons à l’adresse e-mail avec laquelle "
                 "vous avez payé, car plusieurs accusés de réception pour cette commande sont déjà partis à d’autres adresses."]
    subject = f"Nous avons reçu votre rétractation\u00a0: commande SnapEyes {order}"
    blocks = [("p", GREETING_FR),
              ("p", "Nous avons reçu votre rétractation. Cet e-mail en accuse réception\u00a0; merci de le conserver.")] + [
              ("p", x) for x in moved] + [
              ("h", "Votre déclaration de rétractation"), ("rows", rows), ("quote", quoted_fr(stmt["text"])),
              ("h", "Ce qui se passe maintenant")] + [("p", x) for x in what] + [
              ("p", QUESTIONS_FR), ("p", SIGN_OFF_FR), ("p", seller)]
    return subject, blocks


def unmatched_fr(stmt, *, given, name, seller):
    """The "fr" branch of unmatched_mail(): the NEUTRAL receipt for a statement that matched no order. It says
    nothing about any order. given = echo_order(...) or "-", name = echo_name(...)."""
    rows = [("Reçue le\u00a0", when_text_fr(stmt["received_at"], seconds=True)),
            ("Numéro de commande indiqué\u00a0", given),
            ("Nom\u00a0", name or "-"),
            ("E-mail pour cet accusé de réception\u00a0", stmt["email"])]
    said = quoted_fr(STATEMENT_FR.format(order=given))
    subject = "Nous avons reçu votre déclaration de rétractation\u00a0: SnapEyes"
    blocks = [("p", GREETING_FR),
              ("p", "Nous avons reçu votre déclaration de rétractation. Cet e-mail en accuse réception\u00a0; merci de le conserver."),
              ("h", "Votre déclaration de rétractation"), ("rows", rows), ("quote", said),
              ("h", "Ce qui se passe maintenant"),
              ("p", "Avec ces indications, nous n’avons pas pu associer automatiquement votre déclaration à une commande. Nous la "
                    "vérifions personnellement et nous vous répondrons par e-mail."),
              ("p", "Si vous avez votre e-mail de confirmation de commande, vous pouvez aussi utiliser le lien de rétractation qu’il "
                    "contient. Ou répondez simplement à cet e-mail en nous indiquant votre numéro de commande."),
              ("p", SIGN_OFF_FR), ("p", seller)]
    return subject, blocks
