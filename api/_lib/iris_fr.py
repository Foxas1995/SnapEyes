"""French ("fr") strings of api/_lib/iris.py: the preview watermark and the engine's error sentences in run() (the twin
of iris_lv.py).

WATERMARK_TEXT_FR  WATERMARK_TEXT["fr"] = (tile, badge). "APERÇU" is the site's word for the preview, "FILIGRANE" for the
                   watermark; the badge is a polite call to order the full size ("COMMANDEZ EN PLEINE TAILLE"), like the
                   English "UNLOCK FULL SIZE". Measured with the engine's own font and sizing (PlusJakartaSans.ttf Bold
                   at 0.016 u, the pill the text plus 0.044 u):
                     badge pill 509 px on the 1024 px square (German 592, Latvian 509, English 411); every canvas
                     scales the same way, so it stays about 14 % narrower than the German badge everywhere;
                     the tile is the site's address alone (iris.py WATERMARK_TILE), the same in every language.
                   Plus Jakarta Sans has every French letter (accents on capitals, Ç, Œ and the small ones, checked with
                   fontTools), so nothing falls back to a box; Cinzel, the font of the caption, has them too. While a
                   deployment takes no orders it still says "commandez", as the English and German badges do.
ERRORS_FR          the sentences run() sends for its refusals (iris.py RUN_ERRORS["fr"]). \\u00a0 is the no-break space
                   before : ; ? !.
page_lang() and run() keep "fr" for a request whose body says "lang": "fr" (once PAGE_LANGS has it).

The style titles on the artwork ("THE UNIVERSE WITHIN", ...) and the signature line ARTWORK_FOOTER stay English: they
are the brand's; no French version is proposed.
"""

# The tile is the site's address alone in every language since 2026-10-20 (iris.py WATERMARK_TILE).
WATERMARK_TEXT_FR = ("SnapEyes.com", "APERÇU AVEC FILIGRANE  ·  COMMANDEZ EN PLEINE TAILLE")
# The badge while ordering is closed (iris.py WATERMARK_SOON): "free preview", then "orders soon" ("FREE PREVIEW  ·
# ORDERING OPENS SOON"). Pill 383 px on the 1024 px square (German 518), so narrower than the German badge everywhere.
WATERMARK_SOON_FR = "APERÇU GRATUIT  ·  COMMANDES BIENTÔT"

ERRORS_FR = {
    # PermissionError that is an UnlockError: a download link that expired or belongs to another order
    "unlock": ("Ce lien de téléchargement a expiré ou n’appartient pas à cette commande. Ouvrez à nouveau le lien de votre "
               "commande ou écrivez à info@snapeyes.com."),
    # any other PermissionError: the photo's work ticket expired
    "session": "Cette session a expiré. Reprenez la photo de votre œil.",
    # ValueError: an image that cannot be read
    "unreadable": "Nous n’avons pas pu lire cette image. Essayez avec une autre photo.",
    # ModelBusy
    "busy": "Notre studio est très occupé en ce moment. Réessayez dans une minute.",
    # ModelDenied: the model refused our key
    "denied": "Notre studio est fermé pour un moment. Réessayez plus tard.",
    # anything else
    "failed": "Un problème est survenu de notre côté. Réessayez.",
    "limit": ("La limite d’aperçus gratuits du jour est atteinte pour cette connexion ({n} par jour). Vous pourrez en créer "
              "d’autres demain. Les aperçus déjà créés peuvent toujours être commandés. Une question\u00a0? Écrivez à "
              "info@snapeyes.com."),
}
