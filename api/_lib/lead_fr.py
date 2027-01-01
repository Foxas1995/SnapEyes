# -*- coding: utf-8 -*-
"""The French words of the e-mail before the result (api/_lib/lead.py WORDS["fr"]; the owner's decision of 2026-12-31: the step on the French page too).

Key for key the twin of the Lithuanian words in lead.py. French as on the page (src/try/copy.fr.ts): "vous" with nothing that would guess the reader's gender,
a no-break space (U+00A0) before : ; ? ! and a unit, the typographic apostrophe, no en or em dash. No price, no discount, no refund, signed SnapEyes."""

BTN = "Voir mon œuvre"
WORDS = {
    "hello": "Bonjour,",
    "bye": "Bien à vous,\nSnapEyes",
    "why": "Vous recevez cet e-mail parce que vous avez indiqué votre adresse sur snapeyes.com.",
    "stop": "Ne plus recevoir d’e-mails",
    "file": "oeuvre.jpg",
    "texts": {
        "1": ("Votre œil en œuvre d’art",
              ["Voici votre œil en œuvre d’art.", "PIC", "Ouvrez votre œuvre pour découvrir aussi les autres styles. Le lien reste valable 30\u00a0jours."], BTN),
        "2": ("Le même œil, un autre style",
              ["Voyez votre œil dans un autre style.", "PIC", "Tous les styles qui conviennent à votre œil vous attendent ici."], BTN),
        # letter 2 when no second style could be drawn: the first picture, and nothing said of another one
        "2b": ("Quel style préférez-vous\u00a0?",
               ["Votre œil peut aussi se voir dans d’autres styles.", "PIC", "Regardez lequel vous plaît le plus."], BTN),
        "3": ("Et avec un deuxième œil à côté\u00a0?",
              ["Une telle œuvre est aussi une belle idée de cadeau. Et si l’œil d’un proche venait se placer à côté du vôtre, les deux formeraient une seule œuvre.", "PIC",
               "Vous pourrez ajouter le deuxième œil en ouvrant votre œuvre."], BTN),
        "4": ("Votre œuvre encore avant Noël",
              ["Si vous cherchez encore un cadeau de Noël, l’œuvre de votre œil vous attend. Le fichier arrive en général en quelques minutes, donc à temps pour les fêtes.",
               "PIC"], BTN),
        "later": ("Reprenez votre œil en photo",
                  ["Voici le lien, pour quand vous aurez une minute. Trois choses qui aident\u00a0:",
                   "1. La lampe du téléphone allumée. Regardez la caméra, pas la lampe.\n2. La caméra arrière du téléphone, à 10 ou 15\u00a0cm de l’œil.\n3. L’œil et le téléphone immobiles."],
                  "Photographier mon œil"),
    },
    "too_many": "Trop d’essais. Réessayez plus tard.",
    "bad_link": "Ce lien n’est plus valable.",
    "bad_email": "Vérifiez l’adresse e-mail.",
    "unsub_ok": "Nous ne vous enverrons plus d’e-mails.",
    "unsub_bad": "Ce lien n’est pas valable. Écrivez-nous\u00a0: info@snapeyes.com",
    "unsub_failed": "Cela n’a pas fonctionné. Réessayez dans une minute ou écrivez-nous\u00a0: info@snapeyes.com",
}
