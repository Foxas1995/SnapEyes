"""TEXT_FR: the customer-facing sentences of api/analyze.py in French, with exactly the keys of TEXT_DE (the English
ones stay inline in analyze(), word for word; these translate them, not the German) and the same placeholders ({px} and
{good} in "closer"). Polite "vous" and the words of the capture guide (src/try/copy.fr.ts): caméra arrière, caméra avant,
2x, image, iris, fibres, motif, reflet, pupille, paupière, lampe de poche sur le côté, plein jour. The strings write the
no-break space before : ; ? ! and between a number and its unit as \\u00a0. analyze() takes them for a request with
"lang": "fr" (TEXTS in api/analyze.py); a block reason without a key here would stop that request with a KeyError, so
every reason has one ("eyelid" among them; scripts/check_texts.mjs checks it at build time).

Lives in api/_lib/ (not next to api/analyze.py): Vercel turns every .py file directly under api/ into a function.

The capture screen recognises three tips by their words (src/try/shots.ts visibleTips / topTip), and these are the
French ones for its patterns:
  "reflection" says "automatiquement"                      (hidden: it instructs nothing)
  "on_pupil"   says "reflet" and "pupille" (reflet, pupil)  (hidden when the server flags pupil_reflection)
  "closer"     starts "Rapprochez-vous", and no other tip says "rapprochez"  (topTip's pick when the iris is too small)
Until the page matches tip keys instead of words, keep those words in the three tips. The other tips say "en 2x" and "de
plus près", never "zoom" or "rapprochez", so none of the page's patterns catches them; "glare" says "reflet" without
"pupille".
"""

TEXT_FR = {
    "no_eye": "Nous n’avons pas trouvé d’œil sur cette photo. Remplissez l’image avec un œil ouvert et réessayez.",
    "lamp": "La lampe change la couleur de vos yeux. La lumière du jour, près d’une fenêtre, ou une lampe de poche sur "
            "le côté donne des couleurs plus fidèles.",
    "dark_iris": "Votre iris est foncé\u00a0: ses fibres se voient peu. En plein jour, mettez-vous tout près d’une fenêtre, "
                 "la fenêtre sur le côté (pas de soleil direct), ou demandez à quelqu’un de tenir une lampe de poche sur "
                 "le côté, puis reprenez la photo\u00a0: plus de lumière les fait ressortir. Une lampe de bureau à lumière "
                 "chaude change la couleur de vos yeux.",
    "too_blurry": "Utilisez la caméra arrière, pas la caméra avant (selfie). Cette photo est trop floue pour restaurer "
                  "votre propre iris. Nous ne l’avons donc pas utilisée\u00a0: le studio devrait inventer le motif. "
                  "Reprenez-la en 2x, avec une lumière de côté (fenêtre en plein jour ou lampe de poche)\u00a0: touchez "
                  "l’iris à l’écran pour faire la mise au point et tenez le téléphone sans bouger.",
    "too_dark": "Votre iris est foncé et la lumière était trop faible pour voir son motif. Nous n’avons donc pas utilisé "
                "cette photo\u00a0: le studio devrait inventer le motif. Reprenez-la en plein jour, tout près d’une fenêtre "
                "placée sur le côté (pas de soleil direct, pas de lampe d’intérieur, pas de flash), ou avec une lampe de "
                "poche tenue sur le côté. Caméra arrière en 2x\u00a0: touchez l’iris à l’écran pour faire la mise au point "
                "et tenez le téléphone sans bouger.",
    "pupil_too_large": "Votre pupille est très dilatée sur cette photo\u00a0: on ne voit qu’un mince anneau de votre iris, "
                       "trop peu pour créer votre œuvre. Plus de lumière resserre la pupille\u00a0: en plein jour, restez "
                       "une minute tout près d’une fenêtre (pas de soleil direct), puis reprenez la photo avec la fenêtre "
                       "sur le côté. Le soir, allumez tous les plafonniers, attendez une minute et demandez à quelqu’un de "
                       "tenir une lampe de poche sur le côté. Si des gouttes ont dilaté vos pupilles lors d’un examen des "
                       "yeux, attendez que leur effet passe.",
    "too_small": "Votre iris est trop petit sur cette photo\u00a0: son motif se voit trop peu et le studio devrait "
                 "l’inventer. Tenez le téléphone à environ 10\u00a0cm de l’œil, caméra arrière, zoom 2x, pour que l’iris "
                 "occupe environ un tiers de l’image. Touchez l’iris pour faire la mise au point et reprenez la photo.",
    "too_far": "Œil trop loin. Un seul œil dans l’image, pas tout le visage. Caméra arrière, à environ 10\u00a0cm de l’œil.",
    "eyelid": "Votre paupière couvre une partie de l’iris sur cette photo. Nous ne l’avons donc pas utilisée\u00a0: le "
              "studio devrait peindre de l’iris sur la paupière, et cela paraît faux. Reprenez-la en regardant droit "
              "dans l’objectif, pas de biais, l’œil grand ouvert\u00a0: soulevez doucement la paupière du haut du bout du "
              "doigt, sans cils ni mascara devant l’iris.",
    "closer": "Rapprochez-vous ou utilisez le zoom 2x\u00a0: l’iris fait {px}\u00a0px, il nous faut {good}\u00a0px ou plus.",
    "fibres": "Les fibres ne sont pas encore nettes. Touchez l’iris à l’écran pour faire la mise au point, appuyez le "
              "téléphone contre quelque chose de stable et reprenez la photo.",
    "open": "Ouvrez grand l’œil\u00a0: regardez droit devant et soulevez doucement la paupière du haut du bout du doigt, "
            "pour que ni paupière ni cils ne couvrent l’iris. Des cils sur l’iris donnent des traits sombres dans "
            "l’œuvre.",
    "on_pupil": "Le reflet est sur votre pupille. Penchez la tête ou déplacez la lumière sur le côté, sinon nous devrons "
                "refaire la pupille en noir uni.",
    "reflection": "Nous avons trouvé un reflet\u00a0; nous le supprimerons automatiquement.",
    "glare": "Un reflet couvre une partie des fibres de l’iris, et ce qu’il cache doit être reconstitué. Tournez-vous pour "
             "que la fenêtre ou la lampe soit sur le côté, pas juste en face de vous.",
    "soft": "Utilisez la caméra arrière, pas la caméra avant (selfie). La photo est un peu floue\u00a0: passez en 2x, "
            "touchez l’iris pour faire la mise au point et tenez le téléphone sans bouger\u00a0; à cette distance, une "
            "caméra avant ne peut pas faire la mise au point.",
    "no_lock": "Nous n’avons pas pu repérer avec certitude le bord rond de votre iris. Placez un seul œil au milieu de "
               "l’image, avec un peu d’espace autour, et dégagez la paupière.",
    "good": "Très belle photo. Vos propres fibres sont assez nettes pour une œuvre en pleine taille.",
    "ok": "Cela fera une belle œuvre. Une photo de plus près ou plus stable garderait davantage de détails de vos propres "
          "fibres.",
    "weak": "Photo petite ou un peu floue\u00a0: davantage de détails fins seront reconstitués. De plus près et sans "
            "bouger, l’œuvre sera plus fidèle.",
    "glare_ok": "Cela fera une belle œuvre. Une photo sans reflet sur l’iris garderait davantage de détails de vos propres "
                "fibres.",
    "glare_weak": "Un reflet couvre une trop grande partie de votre iris\u00a0: les fibres en dessous devraient être "
                  "reconstituées. Déplacez la lumière sur le côté et reprenez la photo.",
    "unlocked": "Nous avons trouvé un œil, mais pas pu repérer avec certitude le bord de l’iris\u00a0: le recadrage serait "
                "imprécis. Reprenez une photo.",
}
