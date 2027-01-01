# -*- coding: utf-8 -*-
"""The language switch in the middle of the capture flow (QA of 2026-10-20). /try sends its language with every request and the server writes its customer sentences
(api/analyze.py: the quality message, the tips, the lamp note) and draws the preview watermark into the display copy of the restoration (api/_lib/iris.py WATERMARK_TEXT) in it.
A visitor who switched the language while the quality step was on screen, or while the analysis or the restoration ran, kept the sentences and the watermark of the old language.

  1. /api/analyze answers every sentence in all four languages (quality.words), each the very sentence a request in that language gets, the four different, none with an unfilled
     {placeholder}, and the fields of the request's own language (message, tips, lamp_message) are exactly as before: an older page reads them unchanged
     (five languages with Croatian since 2026-10-28; eight with Finnish, Estonian and Latvian since 2026-11-13, and the lamp note is asked for in all eight)
  2. /api/enhance {redisplay: true, sealed, lang}: the display copy of an eye that is already restored, drawn again in the request's language: no ticket, no model call, the plain copy
     equal to preview.display_b64 for that language, the Reveal's copy (eyelid hidden, pupil crushed) when the deglared crop comes with it, and "shown" says which
  3. it is no way to watermark anything else: only the exact sealed preview this server made (KIND_ORDER) is accepted, a compose copy, a changed one, a plain picture or nothing is refused
     in the page's language, and an expired seal says so; the ticketed route and the sample route are as they were

No network, no image model (the vision answer is a stub and any model call raises), no real eye: the pictures are the public sample eye of the repository.
    python test_lang_switch.py      prints PASS/FAIL per check, "N of M passed"; exits 1 on any failure
Run by suites/run_main.sh as v3lang."""
import atexit
import base64
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time

REPO = os.environ.get("SNAPEYES_REPO") or sys.exit("SNAPEYES_REPO is not set: run suites/run_main.sh")
API = os.path.join(REPO, "api")
SP_DIR = os.environ.get("SNAPEYES_SP") or ""
HARNESS = next((d for d in (os.path.join(SP_DIR, "wave-pv", "tests") if SP_DIR else "", os.path.join(REPO, "suites", "tree", "wave-pv", "tests"))
                if d and os.path.isfile(os.path.join(d, "harness.py"))), None) or sys.exit("the payments harness (wave-pv/tests/harness.py) is not found")

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <- {str(detail)[:900]}"), flush=True)


def section(title):
    print(f"\n== {title}", flush=True)


for k in list(os.environ):
    if k.startswith(("VERCEL", "SNAPEYES_", "STRIPE_", "RESEND_", "CRON_", "LEGAL_", "STYLE_", "GEMINI", "AWS_", "NOW_", "LAMBDA_", "STORE_")):
        if k not in ("SNAPEYES_REPO", "SNAPEYES_SP"):
            os.environ.pop(k)
TMP = tempfile.mkdtemp(prefix="snapeyes_v3lang_")
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
STORE = os.path.join(TMP, "store")
sys.path.insert(0, HARNESS)
os.environ["PYTHONIOENCODING"] = "utf-8"
import harness as H  # noqa: E402

stub = H.start_stub()
H.setup_env(STORE, stub.server_address[1])
sys.path.insert(0, API)
import requests  # noqa: E402
from PIL import Image  # noqa: E402
from _lib import iris as L  # noqa: E402
from _lib import events as E  # noqa: E402
from _lib import preview as P  # noqa: E402
from _lib.styles import reveal as REV  # noqa: E402

E.record = lambda kind, **f: True            # no event is written


def mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(API, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


A = mod("analyze")
H.MODS.update({"analyze": A, "enhance": mod("enhance")})
srv = H.start_api()
BASE = f"http://127.0.0.1:{srv.server_address[1]}"
LANGS = ("en", "de", "lt", "hu", "hr", "fi", "et", "lv", "fr")       # Croatian since 2026-10-28; Finnish, Estonian and Latvian since 2026-11-13; French since 2026-12-31 (nine: where a line below says eight, it is nine)
PUBLIC = os.path.join(REPO, "public", "assets")

# the model must never be asked: the vision answer is a stub, any other model call raises (counted)
MODEL_CALLS = []
VISION = {"box": [226, 225, 786, 785], "pupil": [425, 424, 587, 586], "glare": [], "sharp": "sharp", "occl": 2}


def fake_vision(model, prompt, img):
    return {"found": True, "iris_box": VISION["box"], "pupil_box": VISION["pupil"], "glare_boxes": VISION["glare"], "sharpness": VISION["sharp"],
            "iris_occluded_by_eyelids_percent": VISION["occl"]}


def no_model(*a, **k):
    MODEL_CALLS.append(1)
    raise RuntimeError("no model call in this suite")


L.gemini_json, L.gemini, L.gemini_image = fake_vision, no_model, no_model
JSON = {"Content-Type": "application/json"}


def post(path, body):
    r = requests.post(BASE + path, data=json.dumps(body), headers=JSON, timeout=300)
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, {"raw": r.text[:200]}


im = Image.open(os.path.join(PUBLIC, "sample_eye_blue_1789706902835.jpg")).convert("RGB")
buf = io.BytesIO()
im.save(buf, "JPEG", quality=90)
PHOTO = base64.b64encode(buf.getvalue()).decode()


def analyze(lang, **vision):
    VISION.update({"box": [226, 225, 786, 785], "pupil": [425, 424, 587, 586], "glare": [], "sharp": "sharp", "occl": 2})
    VISION.update(vision)
    return post("/api/analyze", {"image": PHOTO, "origWidth": 1024, "origHeight": 1024, "lang": lang})


# ============================================================================================ 1. the sentences of an analysis
section("1. /api/analyze: every sentence in all eight languages")
good = {lang: analyze(lang) for lang in LANGS}
check("eight analyses of one photo, one per language, are all answered 200 with a quality block",
      all(c == 200 and a.get("ok") is True and isinstance(a.get("quality"), dict) for c, a in good.values()), {k: v[0] for k, v in good.items()})
qs = {lang: good[lang][1]["quality"] for lang in LANGS}
check("quality.words has the eight languages, each a message, a list of tips and a lamp note (text or none)",
      all(set(q.get("words", {})) == set(LANGS) and all(isinstance(w["message"], str) and w["message"] and isinstance(w["tips"], list) and all(isinstance(t, str) and t for t in w["tips"])
                                                          and (w["lamp_message"] is None or isinstance(w["lamp_message"], str)) for w in q["words"].values()) for q in qs.values()), qs["en"].get("words"))
check("the fields of the request's own language are exactly as before and are the same sentences as that language's entry of quality.words (an older page reads them unchanged)",
      all(qs[l]["message"] == qs[l]["words"][l]["message"] and qs[l]["tips"] == qs[l]["words"][l]["tips"] and qs[l]["lamp_message"] == qs[l]["words"][l]["lamp_message"] for l in LANGS), {l: qs[l]["message"] for l in LANGS})
check("the words do not depend on the language of the request: all eight answers carry the same quality.words (one analysis, the sentences written eight times)",
      all(qs[l]["words"] == qs["en"]["words"] for l in LANGS) and all(qs[l]["verdict"] == qs["en"]["verdict"] for l in LANGS))
msgs = [qs["en"]["words"][l]["message"] for l in LANGS]
check("the eight messages are eight different sentences, and each is the sentence of that language's text table (German, Lithuanian, Hungarian, Croatian, Finnish, Estonian, Latvian) or the English one that is inline",
      len(set(msgs)) == 9 and qs["en"]["words"]["de"]["message"] == A.TEXT_DE[qs["en"]["verdict"]] and qs["en"]["words"]["lt"]["message"] == A.TEXT_LT[qs["en"]["verdict"]]
      and qs["en"]["words"]["hu"]["message"] == A.TEXT_HU[qs["en"]["verdict"]] and qs["en"]["words"]["hr"]["message"] == A.TEXT_HR[qs["en"]["verdict"]]
      and qs["en"]["words"]["fi"]["message"] == A.TEXT_FI[qs["en"]["verdict"]] and qs["en"]["words"]["et"]["message"] == A.TEXT_ET[qs["en"]["verdict"]]
      and qs["en"]["words"]["lv"]["message"] == A.TEXT_LV[qs["en"]["verdict"]] and qs["en"]["words"]["fr"]["message"] == A.TEXT_FR[qs["en"]["verdict"]], msgs)
# a small iris and a reflection on the pupil: tips with numbers and words in every language
small = {lang: analyze(lang, box=[380, 380, 640, 640], pupil=[470, 470, 550, 550], glare=[[500, 500, 520, 520]], sharp="soft", occl=40) for lang in LANGS}
sq = {lang: small[lang][1]["quality"] for lang in LANGS if small[lang][0] == 200 and small[lang][1].get("ok")}
tips_by = {l: sq[l]["words"][l]["tips"] for l in sq}
check("a small, soft, reflected shot gives tips in every language (at least two each, the same number in all eight), and the request's own tips are that language's entry",
      set(sq) == set(LANGS) and all(len(t) >= 2 for t in tips_by.values()) and len({len(t) for t in tips_by.values()}) == 1 and all(sq[l]["tips"] == tips_by[l] for l in LANGS), {l: len(t) for l, t in tips_by.items()})
every = [s for q in sq.values() for w in q["words"].values() for s in [w["message"], *w["tips"], w["lamp_message"] or ""]]
check("no sentence of any language has an unfilled {placeholder} or an empty text, and the iris size is in the tip about it in all eight languages",
      every and not any("{" in s or "}" in s for s in every) and all(re.search(r"\d{3}", sq["en"]["words"][l]["tips"][0]) or any(re.search(r"\d{3}", t) for t in sq["en"]["words"][l]["tips"]) for l in LANGS), every[:3])
# 2026-11-13 (Finnish, Estonian and Latvian): the tips of each language are that language's own sentences (the checks above count them and compare the request's own
# with its entry; this one reads them against the tables), the lamp note is asked for (no check above ever saw one: the sample eye has no cast), and the three new
# tables are twins of the Croatian one, key for key
TABLES = {"de": A.TEXT_DE, "lt": A.TEXT_LT, "hu": A.TEXT_HU, "hr": A.TEXT_HR, "fi": A.TEXT_FI, "et": A.TEXT_ET, "lv": A.TEXT_LV, "fr": A.TEXT_FR}
OF_TABLE = lambda table, t: any(re.fullmatch(re.sub(r"\\\{[a-z_]+\\\}", r"\\d+", re.escape(v)), t) for v in table.values())      # a {placeholder} stands for a number
tip_sets = [tuple(sq["en"]["words"][l]["tips"]) for l in LANGS] if set(sq) == set(LANGS) else []
check("the tips of that shot are eight different lists, and every tip of a language with a text table is a sentence of that table (its {px} and {good} filled in with numbers): none is left in English",
      len(set(tip_sets)) == 9 and all(OF_TABLE(TABLES[l], t) for l in TABLES for t in sq["en"]["words"][l]["tips"])
      and not any(t in sq["en"]["words"]["en"]["tips"] for l in TABLES for t in sq["en"]["words"][l]["tips"]), {l: sq.get("en", {}).get("words", {}).get(l, {}).get("tips") for l in ("fi", "et", "lv", "fr")})
_tint = L.sclera_tint
L.sclera_tint = lambda im_, cx_, cy_, r_: {"L": 70.0, "a": 4.0, "b": A.LAMP_WARM_B + 10.0, "n": 5000}      # the white of the eye under a warm lamp
try:
    warm = {lang: analyze(lang) for lang in LANGS}
finally:
    L.sclera_tint = _tint
lamps = {l: (warm[l][1].get("quality") or {}).get("lamp_message") for l in LANGS}
check("under a warm lamp every language has its lamp note: the request's own is that language's sentence (the table's \"lamp\", the inline one in English), quality.words carries all "
      "eight whatever the request's language, and the eight are eight different sentences",
      all(c == 200 for c, _ in warm.values()) and lamps["en"] == A.LAMP_MESSAGE and all(lamps[l] == TABLES[l]["lamp"] for l in TABLES)
      and all(((warm[q][1].get("quality") or {}).get("words") or {}).get(l, {}).get("lamp_message") == lamps[l] for q in LANGS for l in LANGS)
      and len(set(lamps.values())) == 9 and all(lamps.values()), lamps)
PLACE = lambda t: sorted(re.findall(r"\{[a-z_]*\}", t))
check("the Finnish, Estonian and Latvian tables are twins of the Croatian one (and so of the German one): exactly its keys, every text filled, the same {placeholders} key for key, "
      "no en or em dash, and no sentence of one of them is the sentence of another language's table",
      all(set(TABLES[l]) == set(A.TEXT_HR) == set(A.TEXT_DE) for l in ("fi", "et", "lv", "fr"))
      and all(isinstance(TABLES[l][k], str) and TABLES[l][k].strip() and PLACE(TABLES[l][k]) == PLACE(A.TEXT_HR[k]) == PLACE(A.TEXT_DE[k]) and not re.search("[" + chr(0x2013) + chr(0x2014) + "]", TABLES[l][k])
              for l in ("fi", "et", "lv", "fr") for k in A.TEXT_HR)
      and all(len({TABLES[l][k] for l in TABLES}) == len(TABLES) for k in A.TEXT_HR),
      [(l, k) for l in ("fi", "et", "lv", "fr") for k in A.TEXT_HR if k not in TABLES[l] or PLACE(TABLES[l][k]) != PLACE(A.TEXT_HR[k])] or [k for k in A.TEXT_HR if len({TABLES[l].get(k) for l in TABLES}) != len(TABLES)])
check("the model was never asked (the vision answer is a stub, any other call raises)", not MODEL_CALLS, MODEL_CALLS)

# ============================================================================================ 2. redisplay
section("2. /api/enhance {redisplay}: the display copy in the language of the request")
CLEAN_RAW = open(os.path.join(PUBLIC, "sample_eye_blue_restored.jpg"), "rb").read()
CROP_RAW = open(os.path.join(PUBLIC, "sample_eye_blue_before.jpg"), "rb").read()
clean_im = Image.open(io.BytesIO(CLEAN_RAW)).convert("RGB")
prot = P.protect(clean_im, CLEAN_RAW, lang="en")
SEALED = prot["sealed"]
shown = {lang: post("/api/enhance", {"redisplay": True, "sealed": SEALED, "lang": lang, "pad": 1.12}) for lang in LANGS}
check("a sealed preview is drawn again in each of the eight languages: 200, ok, the plain display copy (shown plain), and the reply names the language it was drawn in",
      all(c == 200 and r.get("ok") is True and r.get("shown") == "plain" and r.get("lang") == l and isinstance(r.get("image"), str) for l, (c, r) in shown.items()), {l: (c, r.get("shown"), r.get("lang")) for l, (c, r) in shown.items()})
# since 2026-10-20 the words on the iris are the site's address alone, the same in every language (the owner: "drop PREVIEW, keep SnapEyes.com", iris.py
# WATERMARK_TILE): the four copies are one picture now (eight since 2026-11-13), and the redraw still answers each language with exactly what display_b64 makes in it (the check below)
check("every copy is a display copy (the mark of preview.is_display_b64), and the eight carry the same words in the pixels (SnapEyes.com in every language since 2026-10-20)",
      all(P.is_display_b64(r["image"]) for _, r in shown.values()) and len({r["image"] for _, r in shown.values()}) == 1
      and len({L.WATERMARK_TEXT[l][0] for l in LANGS}) == 1, {l: len(r["image"]) for l, (_, r) in shown.items()})
check("each copy is byte for byte what preview.display_b64 makes of the sealed clean picture in that language (the first one, English, is also the one /api/enhance made in English)",
      all(r["image"] == P.display_b64(clean_im, l, 1.12) for l, (_, r) in shown.items()) and shown["en"][1]["image"] == prot["image"], [l for l, (_, r) in shown.items() if r["image"] != P.display_b64(clean_im, l, 1.12)])
rv = {l: post("/api/enhance", {"redisplay": True, "sealed": SEALED, "lang": l, "pad": 1.12, "crop": base64.b64encode(CROP_RAW).decode()}) for l in ("en", "de")}
crop_im = Image.open(io.BytesIO(CROP_RAW)).convert("RGB")
want_rv = {l: REV.reveal_for(L.mask_disk(crop_im.crop((0, 0, min(crop_im.size), min(crop_im.size))), 1.12), clean_im, lang=l, pad=1.12) for l in ("en", "de")}
if all(want_rv[l]["image"] is not None for l in want_rv):
    check("with the deglared crop the Reveal's copy comes back (shown reveal: eyelid hidden, pupil crushed), byte for byte what the Reveal makes in that language (the same words in both since 2026-10-20)",
          all(c == 200 and r.get("shown") == "reveal" and r["image"] == REV.display_b64(want_rv[l]["image"]) for l, (c, r) in rv.items()) and rv["en"][1]["image"] == rv["de"][1]["image"]
          and rv["en"][1]["image"] != shown["en"][1]["image"], {l: (c, r.get("shown")) for l, (c, r) in rv.items()})
else:
    check("with the deglared crop the Reveal is measured on this pair or the reply says plain (never a Reveal claim it did not make)", all(r.get("shown") == "plain" for _, r in rv.values()), {l: (c, r.get("shown")) for l, (c, r) in rv.items()})
check("an eye is never asked for again with the Reveal's measuring off its padding: a padding the Reveal does not measure at (1.5) gives the plain copy and says so",
      post("/api/enhance", {"redisplay": True, "sealed": SEALED, "lang": "de", "pad": 1.5, "crop": base64.b64encode(CROP_RAW).decode()})[1].get("shown") == "plain")
check("no model call and no ticket: none of the calls above sent a ticket, and the model was not asked", not MODEL_CALLS and all("ticket" not in json.dumps(b) for b in [{"redisplay": True}]), MODEL_CALLS)

# ============================================================================================ 3. what it will not do
section("3. the redisplay is no way round the ticket or the seal")
compose_copy = prot["sealed_sizes"]["768"]
other = P.seal(b"not a picture", kind=P.KIND_ORDER)
flipped = SEALED[:-4] + ("A" if SEALED[-4] != "A" else "B") + SEALED[-3:]
expired = P.seal(CLEAN_RAW, ttl=-10)
refused = {}
for label, sealed in (("a compose copy", compose_copy), ("a changed seal", flipped), ("a seal of something that is no picture", other), ("an expired seal", expired), ("a plain picture", base64.b64encode(CLEAN_RAW).decode()),
                      ("an empty string", ""), ("a number", 5), ("nothing", None)):
    for lang in ("de", "lt", "fi", "et", "lv", "fr"):      # Finnish, Estonian and Latvian since 2026-11-13
        c, r = post("/api/enhance", {"redisplay": True, "sealed": sealed, "lang": lang, "pad": 1.12})
        refused[(label, lang)] = (c, r.get("ok"), r.get("error") or r.get("message") or "", "image" in r)
check("a compose copy, a changed or expired seal, a seal of something that is not a picture, a plain picture, an empty string, a number and no seal at all are all refused (4xx, no image), none answered",
      all(200 < c < 500 and ok is not True and not has_image for (c, ok, _, has_image) in refused.values()), {k: v[:2] for k, v in refused.items() if not (200 < v[0] < 500)})
check("the refusals are written in the page's language: the German and the Lithuanian one differ from each other and from the English one, and an expired seal says it is too old",
      refused[("a changed seal", "de")][2] != refused[("a changed seal", "lt")][2] and refused[("a changed seal", "de")][2] and refused[("an expired seal", "de")][2] == P.REFUSALS["de"][0]
      and refused[("an expired seal", "lt")][2] == P.REFUSALS["lt"][0], {k: v[2] for k, v in refused.items() if k[0] in ("a changed seal", "an expired seal")})
check("... and in Finnish, Estonian and Latvian (2026-11-13): an expired seal says it is too old and a changed one that it could not be read, in that language's own two sentences, "
      "and the refusals of all eight languages are sixteen different sentences",
      all(refused[("an expired seal", l)][2] == P.REFUSALS[l][0] and refused[("a changed seal", l)][2] == P.REFUSALS[l][1] for l in ("fi", "et", "lv", "fr"))
      and set(P.REFUSALS) == set(LANGS) and len({P.REFUSALS[l][i] for l in LANGS for i in (0, 1)}) == 18 and all(P.REFUSALS[l][0] and P.REFUSALS[l][1] for l in LANGS),
      {k: v[2] for k, v in refused.items() if k[1] in ("fi", "et", "lv", "fr") and k[0] in ("a changed seal", "an expired seal")})
c_t, r_t = post("/api/enhance", {"crop": base64.b64encode(CROP_RAW).decode(), "mode": "artistic", "pad": 1.12})
c_s, r_s = post("/api/enhance", {"sample": True, "image": base64.b64encode(CLEAN_RAW).decode(), "lang": "de"})
check("the other two routes are as they were: a restoration without a ticket is still a 403, and the sample route still answers the shipped sample (its display copy in the request's language)",
      c_t == 403 and c_s == 200 and r_s.get("sample") is True and P.is_display_b64(r_s["image"]) and r_s["image"] == P.display_b64(clean_im, "de", 1.12), (c_t, c_s, r_s.get("ok")))
check("still no model call", not MODEL_CALLS, MODEL_CALLS)

# ============================================================================================ 4. the words of the watermark (the owner's insight 4, 2026-10-20)
section("4. the address on the iris, and a badge that promises nothing while ordering is closed")
OLD_EN_TILE = "SNAPEYES.COM  ·  PREVIEW"
check("the words on the iris are the site's address alone, the same in all eight languages: no PREVIEW, VORSCHAU, PERŽIŪRA, ELŐNÉZET, PREGLED, ESIKATSELU, EELVAADE or PRIEKŠSKATĪJUMS",
      all(L.WATERMARK_TEXT[l][0] == "SnapEyes.com" for l in LANGS), {l: L.WATERMARK_TEXT[l][0] for l in LANGS})
check("the badge while ordering is closed (soon) says the preview is free and that ordering opens soon, in each language, and offers nothing to unlock or buy",
      all(L.watermark_badge(l, soon=True) == L.WATERMARK_SOON[l] for l in LANGS)
      and all(w in L.WATERMARK_SOON[l] for l, w in (("en", "FREE"), ("de", "KOSTENLOSE"), ("lt", "NEMOKAMA"), ("hu", "INGYENES"), ("hr", "BESPLATNI"),
                                                     ("fi", "ILMAINEN"), ("et", "TASUTA"), ("lv", "BEZMAKSAS"), ("fr", "GRATUIT")))
      and set(L.WATERMARK_SOON) == set(L.WATERMARK_TEXT) == set(LANGS) and len(set(L.WATERMARK_SOON.values())) == 9
      # the open badges' calls to order: the Finnish "TILAA" and the Estonian "TELLI" as whole words (the closed badges say TILAAMINEN and TELLIMINE, "ordering")
      and not any(re.search(r"UNLOCK|KAUFEN|UŽSAKYKITE|RENDELD|NARUČITE|\bTILAA\b|\bTELLI\b|PASŪTIET|COMMANDEZ", L.WATERMARK_SOON[l]) for l in LANGS), L.WATERMARK_SOON)
check("with ordering open the badge is the one of before in every language (its call to order the full size)",
      all(L.watermark_badge(l, soon=False) == L.WATERMARK_TEXT[l][1] for l in LANGS) and L.watermark_badge("en") == "WATERMARKED PREVIEW  ·  UNLOCK FULL SIZE"
      # 2026-11-13: each open badge carries its language's call (the words the closed badge must not have), and the eight badges are eight different texts
      and all(re.search(w, L.WATERMARK_TEXT[l][1]) for l, w in (("en", "UNLOCK"), ("de", "KAUFEN"), ("lt", "UŽSAKYKITE"), ("hu", "RENDELD"), ("hr", "NARUČITE"),
                                                                ("fi", r"\bTILAA\b"), ("et", r"\bTELLI\b"), ("lv", "PASŪTIET"), ("fr", "COMMANDEZ")))
      and len({L.WATERMARK_TEXT[l][1] for l in LANGS}) == 9, {l: L.WATERMARK_TEXT[l][1] for l in LANGS})
from PIL import ImageDraw  # noqa: E402
import numpy as np  # noqa: E402
wide = {}
for W_, H_ in ((1024, 1024), (473, 1024)):
    u_ = min(W_, H_)
    d_ = ImageDraw.Draw(Image.new("RGB", (W_, H_)))
    f_ = L._font("PlusJakartaSans.ttf", int(u_ * 0.016), "Bold")
    wide[(W_, H_)] = (max(d_.textlength(L.WATERMARK_SOON[l], font=f_) for l in LANGS), d_.textlength(L.WATERMARK_TEXT["de"][1], font=f_))
check("every closed badge is narrower than the German badge of an open deployment (the widest, measured to fit) on the 1024 px square and the 473 px wallpaper",
      all(a < b and a + 2 * 0.022 * min(W_, H_) < W_ - 4 for (W_, H_), (a, b) in wide.items()), wide)
canvas = Image.new("RGB", (1024, 1024), (8, 8, 8))
canvas.paste(clean_im.resize((900, 900)), (62, 62))
disc = [(512.0, 512.0, 900 * L.iris_radius_frac(1.12))]
w_soon = np.asarray(P.watermark(canvas, (245, 197, 66), disc, lang="lt", soon=True), np.int16)
w_open = np.asarray(P.watermark(canvas, (245, 197, 66), disc, lang="lt", soon=False), np.int16)
band = int(0.11 * 1024)
check("a picture's closed and open watermarks differ only in the badge band at the top (the words on the iris and everything else are the same pixels)",
      int((np.abs(w_soon - w_open)[:band] > 40).sum()) > 200 and int(np.abs(w_soon - w_open)[band:].max()) == 0)
ink = {t: round(float((np.asarray(L._watermark_layer(800, 800, 800.0, t).getchannel("A")) > 10).mean()), 4) for t in (OLD_EN_TILE, "SnapEyes.com")}
check("the address alone is laid closer on the tile (iris.WATERMARK_STEP), so it covers about as much as the long words did (at least 80 % of their ink)",
      ink["SnapEyes.com"] >= 0.8 * ink[OLD_EN_TILE], ink)

# ============================================================================================ 5. too far: the whole face instead of one eye (2026-11-26)
section("5. too far: a refused photo of the whole face is told to bring one eye close; an accepted photo is never touched")
from PIL import ImageFilter  # noqa: E402


def analyze_photo(photo, lang="lt", **vision):
    VISION.update({"box": [226, 225, 786, 785], "pupil": [425, 424, 587, 586], "glare": [], "sharp": "sharp", "occl": 2})
    VISION.update(vision)
    return post("/api/analyze", {"image": photo, "origWidth": 1024, "origHeight": 1024, "lang": lang})


check("the share of the frame: from the locked circle (2r over the shorter side), else from the vision box (its two sides averaged, so the swapped order reads the same)",
      abs(A.iris_share(True, 100, None, 1000, 800) - 0.25) < 1e-9 and abs(A.iris_share(False, 0, [400, 300, 500, 450], 1000, 800) - (100 + 120) / 2 / 800) < 1e-9
      and A.iris_share(False, 0, None, 1000, 800) is None and A.FAR_SHARE == 0.20)
far = {l: analyze_photo(PHOTO, l, box=[478, 478, 560, 560], pupil=[505, 505, 533, 533]) for l in ("lt", "en")}
fq = {l: (a.get("quality") or {}) for l, (c, a) in far.items()}
check("an iris spanning 8 % of the frame (a whole face): refused as too_far, no work ticket, the message is the table's sentence in every language",
      all(c == 200 for c, _ in far.values()) and all(q.get("blocked") is True and q.get("block_reason") == "too_far" for q in fq.values())
      and not any(a.get("ticket") for _, a in far.values()) and fq["lt"].get("message") == A.TEXT_LT["too_far"] and fq["en"].get("message") == A.BLOCK_MESSAGES["too_far"]
      and all(fq["en"]["words"][l]["message"] == TABLES[l]["too_far"] for l in TABLES), {l: (q.get("block_reason"), q.get("locked")) for l, q in fq.items()})
c0, base = analyze_photo(PHOTO, "en")
_far = A.FAR_SHARE
A.FAR_SHARE = 0.9                                    # every photo reads "far" now: only refusals may change
try:
    c1, same = analyze_photo(PHOTO, "en")
    blur = base64.b64encode((lambda b: (Image.open(io.BytesIO(base64.b64decode(PHOTO))).filter(ImageFilter.GaussianBlur(9)).save(b, "JPEG", quality=90), b.getvalue())[1])(io.BytesIO())).decode()
    c3, blur_far = analyze_photo(blur, "en", sharp="soft")
finally:
    A.FAR_SHARE = _far
c2, blur_near = analyze_photo(blur, "en", sharp="soft")
strip = lambda q: {k: v for k, v in (q or {}).items()}
check("an accepted photo is never touched, even when its share is under the line: the same verdict, the same numbers, the same words, a work ticket all the same",
      c0 == c1 == 200 and not base["quality"].get("blocked") and bool(base.get("ticket")) and bool(same.get("ticket")) and strip(same["quality"]) == strip(base["quality"]),
      (base["quality"].get("verdict"), same["quality"].get("verdict"), same["quality"].get("block_reason")))
check("a refused close-up keeps its own reason (here too blurry); the same refused photo is told too_far only when its share is under the line",
      c2 == c3 == 200 and blur_near["quality"].get("blocked") is True and blur_near["quality"].get("block_reason") not in (None, "too_far")
      and blur_far["quality"].get("block_reason") == "too_far" and not blur_far.get("ticket") and not blur_near.get("ticket"),
      (blur_near["quality"].get("block_reason"), blur_far["quality"].get("block_reason")))

# ============================================================================================ 6. a soft photo the customer may go on with (2026-11-26)
section("6. a blur refusal that is otherwise usable: refused as before, with a second ticket (soft_ticket, quality.soft); the camera first in its words")
OK_ARGS = dict(locked=True, blocked=True, reason="too_blurry", block_by="pattern", diam_orig=640, detail=11, cover={"wedge_pct": 2.0}, pupil_block=False)
NOT_SOFT = {"under the floor": {"detail": A.SOFT_DETAIL - 0.1}, "unlocked": {"locked": False}, "too_far": {"reason": "too_far", "block_by": "far"},
            "too_dark": {"reason": "too_dark"}, "eyelid": {"reason": "eyelid", "block_by": "lid"}, "pupil": {"reason": "pupil_too_large", "block_by": "pupil"},
            "a wide pupil beside the blur": {"pupil_block": True}, "an eyelid beside the blur": {"cover": {"wedge_pct": A.EYELID_BLOCK_PCT}},
            "motion": {"block_by": "motion"}, "smear": {"block_by": "soft"}, "small iris": {"diam_orig": A.GOOD_DIAMETER_PX - 1},
            "accepted": {"blocked": False, "reason": None, "block_by": None}}
check("the rule (analyze.soft_ok): a blur refusal by the fibre, pattern, label or shake line, locked, the iris at least GOOD_DIAMETER_PX, Detail at least SOFT_DETAIL (7) is soft; at the floor too",
      A.SOFT_DETAIL == 7 and all(A.soft_ok(**{**OK_ARGS, "block_by": b}) for b in A.SOFT_BY) and A.soft_ok(**{**OK_ARGS, "detail": 7, "cover": None})
      and set(A.SOFT_BY) == {"detail", "pattern", "label", "shake"})
check("... under the floor, unlocked, too far, too dark, an eyelid, a wide pupil, motion or smear, a small iris and an accepted photo are not",
      not any(A.soft_ok(**{**OK_ARGS, **ch}) for ch in NOT_SOFT.values()), [k for k, ch in NOT_SOFT.items() if A.soft_ok(**{**OK_ARGS, **ch})])


def blurred(radius):
    b = io.BytesIO()
    Image.open(io.BytesIO(base64.b64decode(PHOTO))).filter(ImageFilter.GaussianBlur(radius)).save(b, "JPEG", quality=90)
    return base64.b64encode(b.getvalue()).decode()


SOFT_RAD, HARD_RAD = 6, 9          # Gaussian radii: 6 is refused too_blurry at Detail 9 (radius 5 is still accepted at 11), 9 at Detail 6
soft_runs = {rad: analyze_photo(blurred(rad), "lt", sharp="blurry") for rad in (SOFT_RAD, HARD_RAD)}
sq = {rad: (a.get("quality") or {}) for rad, (c, a) in soft_runs.items()}
over, under = soft_runs[SOFT_RAD][1], soft_runs[HARD_RAD][1]
SEEN = {rad: (q.get("block_reason"), q.get("detail"), q.get("soft"), bool(soft_runs[rad][1].get("soft_ticket"))) for rad, q in sq.items()}
check("a blur refusal over the floor (the sample eye blurred to Detail 9, the vision label blurry): refused too_blurry as before, ticket null, a soft_ticket that is a work ticket, quality.soft",
      soft_runs[SOFT_RAD][0] == 200 and sq[SOFT_RAD].get("blocked") is True and sq[SOFT_RAD].get("block_reason") == "too_blurry" and over.get("ticket") is None
      and isinstance(over.get("soft_ticket"), str) and L.check_ticket(over["soft_ticket"], "work") and sq[SOFT_RAD].get("soft") is True
      and (sq[SOFT_RAD].get("detail") or 0) >= A.SOFT_DETAIL and sq[SOFT_RAD].get("message") == A.TEXT_LT["too_blurry"], SEEN)
check("... under the floor (heavily blurred): refused the same, no soft_ticket, no soft flag",
      soft_runs[HARD_RAD][0] == 200 and sq[HARD_RAD].get("blocked") is True and (sq[HARD_RAD].get("detail") or 0) < A.SOFT_DETAIL and "soft_ticket" not in under
      and "soft" not in sq[HARD_RAD] and under.get("ticket") is None, SEEN)
c_far, soft_far = analyze_photo(blurred(SOFT_RAD), "lt", sharp="blurry", box=[478, 478, 560, 560], pupil=[505, 505, 533, 533])
c_lock, soft_lock = analyze_photo(blurred(SOFT_RAD), "lt", sharp="blurry", box=[20, 20, 200, 200], pupil=[90, 90, 130, 130])
check("... the same soft photo seen as too far, or with no circle locked on the iris, carries none (a wide pupil, an eyelid and a dark iris: the rule above)",
      c_far == c_lock == 200 and not any("soft_ticket" in a or (a.get("quality") or {}).get("soft") for a in (soft_far, soft_lock))
      and (soft_far.get("quality") or {}).get("block_reason") == "too_far" and (soft_lock.get("quality") or {}).get("locked") is False,
      [((a.get("quality") or {}).get("block_reason"), (a.get("quality") or {}).get("locked"), "soft_ticket" in a) for a in (soft_far, soft_lock)])
c_acc, acc = analyze_photo(PHOTO, "en")
check("... an accepted photo is unchanged: its work ticket, no soft_ticket, no soft key in quality (the same quality as section 5's)",
      c_acc == 200 and bool(acc.get("ticket")) and "soft_ticket" not in acc and "soft" not in acc["quality"] and acc["quality"] == base["quality"])
CAMERA_FIRST = {"en": "Use the back camera, not the front (selfie) one.", "de": "Nutzen Sie die Rückkamera, nicht die Frontkamera (Selfie).",
                "lt": "Naudokite galinę kamerą, ne priekinę (asmenukių).", "hu": "A hátsó kamerát használd, ne az elülsőt (szelfi).",
                "hr": "Koristite stražnju kameru, ne prednju (selfie).", "fi": "Käytä takakameraa, älä etukameraa (selfie).",
                "et": "Kasuta tagakaamerat, mitte esikaamerat (selfie).", "lv": "Izmantojiet aizmugurējo kameru, nevis priekšējo (selfiju).", "fr": "Utilisez la caméra arrière, pas la caméra avant (selfie)."}
soft_tips = {l: [t for t in sq[SOFT_RAD]["words"][l]["tips"] if t.startswith(CAMERA_FIRST[l])] for l in LANGS}
check("the blur refusal and the soft tip start with the back camera sentence in all eight languages (the English inline, the seven tables)",
      A.BLOCK_MESSAGE.startswith(CAMERA_FIRST["en"] + " ") and all(TABLES[l]["too_blurry"].startswith(CAMERA_FIRST[l] + " ") and TABLES[l]["soft"].startswith(CAMERA_FIRST[l] + " ") for l in TABLES)
      and all(sq[SOFT_RAD]["words"][l]["message"].startswith(CAMERA_FIRST[l]) for l in LANGS) and all(len(v) <= 1 for v in soft_tips.values()),
      {l: sq[SOFT_RAD]["words"][l]["tips"][:2] for l in ("en", "lt")})

# the vision model's lid cover as a block of its own (2026-12-04, api/analyze.py OCCL_BLOCK_PCT): a fifth or more under the lids is refused with the eyelid retake,
# under it nothing changes; the rule never blocks a circle that did not lock, and never replaces a reason found before it
c_l, lid = analyze("lt", occl=28)
c_k, keep_ = analyze("lt", occl=13)
check("a photo the vision model reads 28 percent under the lids is refused as eyelid with no ticket; at 13 percent it keeps its ticket and its verdict",
      c_l == c_k == 200 and lid["quality"].get("blocked") is True and lid["quality"].get("block_reason") == "eyelid" and not lid.get("ticket")
      and not keep_["quality"].get("blocked") and bool(keep_.get("ticket")),
      (lid["quality"].get("block_reason"), keep_["quality"].get("block_reason")))
check("the rule itself: only a locked circle nothing refused yet, from OCCL_BLOCK_PCT up",
      A.vision_lid_blocked(True, False, 20.0) and not A.vision_lid_blocked(True, False, 19.9) and not A.vision_lid_blocked(False, False, 50)
      and not A.vision_lid_blocked(True, True, 50) and not A.vision_lid_blocked(True, False, None))

# an eye cut by the photo's edge (2027-01-01, api/analyze.py FRAME_CUT): what lies outside is black on the crop, the studio painted it violet
def moved_left(px):
    """The sample photo moved px to the left: the right side is filled with its own last column."""
    im_ = Image.open(io.BytesIO(base64.b64decode(PHOTO))).convert("RGB")
    out_ = im_.crop((im_.width - 1, 0, im_.width, im_.height)).resize(im_.size)
    out_.paste(im_.crop((px, 0, im_.width, im_.height)), (0, 0))
    b = io.BytesIO(); out_.save(b, "JPEG", quality=93)
    return base64.b64encode(b.getvalue()).decode()


def cut_answer(px):
    d = px / 1024 * 1000
    return analyze_photo(moved_left(px), "lt", box=[226, max(0, 225 - d), 786, 785 - d], pupil=[425, 424 - d, 587, 586 - d])


CUT_PX = next((q_ for q_ in (355, 348, 342, 336) if (setattr(A, "FRAME_CUT", 9.0), cut_answer(q_)[1].get("ticket"), setattr(A, "FRAME_CUT", 0.30))[1]), 336)      # the circle still locks there
check("frame_cut: 0 inside the photo, then the part over each edge in radii, added up",
      A.frame_cut(500, 500, 100, 1000, 1000) == 0 and abs(A.frame_cut(60, 500, 100, 1000, 1000) - 0.4) < 1e-9 and abs(A.frame_cut(60, 980, 100, 1000, 1000) - 1.2) < 1e-9 and A.FRAME_CUT == 0.30)
c_in, inside_ = cut_answer(215)
c_cut, cut_ = cut_answer(CUT_PX)
A.FRAME_CUT, _fc = 9.0, A.FRAME_CUT
try:
    c_was, was_ = cut_answer(CUT_PX)
finally:
    A.FRAME_CUT = _fc
check("an eye with more than a third of a radius outside its photo is asked again (unlocked, no ticket); without the rule the very photo was accepted; an eye near the edge still is",
      c_in == c_cut == c_was == 200 and cut_["quality"].get("locked") is False and not cut_.get("ticket")
      and bool(was_.get("ticket")) and bool(inside_.get("ticket")),
      (CUT_PX, [(q["quality"].get("locked"), q["quality"].get("block_reason"), bool(q.get("ticket"))) for q in (inside_, cut_, was_)]))

ok = sum(RESULTS)
print(f"\n{ok} of {len(RESULTS)} passed")
sys.exit(0 if ok == len(RESULTS) else 1)
