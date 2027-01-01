# -*- coding: utf-8 -*-
"""SnapEyes iris engine: detection, crop, glare removal, faithful enhancement, composition, storage.
Runs on Vercel Python functions (CPU) and locally. All Gemini calls go through generateContent REST."""
import os, io, json, base64, time, math, re, uuid, hmac, hashlib, secrets, threading
import numpy as np
import requests
from PIL import Image, ImageFilter, ImageDraw, ImageFont, ImageOps
from . import iris_lt, iris_hu, iris_hr, iris_fi, iris_et, iris_lv, iris_fr
from . import catalogue
from . import duration
from . import counter as _counter     # light (re, hmac, threading only): the request's campaign code and classes (run() puts them in ctx())

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "_assets")
BASE = "https://generativelanguage.googleapis.com/v1beta"
VISION_MODEL = os.environ.get("SNAPEYES_VISION_MODEL", "gemini-3.8-flash")
IMAGE_MODEL = os.environ.get("SNAPEYES_IMAGE_MODEL", "gemini-3.1-flash-image")      # the paid 4K master (it follows the approved preview to 0.98 and more, whichever model drew that) and the preview's way out
# The free preview's restoration (2026-12-02, the owner: "are we giving it to Gemini wrongly? should the model be updated, so that the person's colour and the
# iris's pattern come out?"). Eight kept crops of visitors, the photo against the restoration after every lock, pattern match (band-pass correlation in the
# ring, 2-8 / 6-20 px at 512): the old pair 0.52 / 0.60 on average, this one with PROMPT_PREVIEW 0.61 / 0.68 (two draws each); the pupil stays its own size (the old
# model opened one from 0.35 to 0.48 of the iris) and the same stitched collarette is no longer drawn into every eye. thinking "minimal": 12 to 16 s, as
# before; its default took 12 to 30 s and "high" 24 to 36 s, too long for the 52 s budget.
# 2026-12-10, the owner chose its successor after sheets of 8 real visitors' eyes: gemini-nano-banana-3 with the same prompt and thinking "minimal",
# 9 to 14 s a call on the 8 kept crops (its default thinking took up to 32 s, too slow), the same price as 2.1 ($0.0336 per 1K image); the fibre band
# matches the photo better, 0.69 on average against 0.56 for 2.1. 2.1 stays reachable by SNAPEYES_PREVIEW_MODEL, and a failed call still falls back
# to IMAGE_MODEL with the older prompt (enhance._model), as before.
# 2026-12-11, the owner after two photos of his own eye from the live camera (soft, Detail 20 to 26, the usual phone photo): Nano Banana 3 and 2.1 kept the
# photo's softness and drew a mottled iris ("itin blogai pakelia kokybę"), the model of before 2026-12-02 with the artistic prompt drew crisp fibres on the
# photo's own pattern of crypts, and he chose it ("šita geriausiai atrodo"). The softer finish, the tone hold and the bigger iris of 2026-12-10 stay.
# The way out when it fails is Nano Banana 2.1 with PROMPT_PREVIEW (PREVIEW_ALT).
PREVIEW_MODEL = os.environ.get("SNAPEYES_PREVIEW_MODEL", "gemini-3.1-flash-image")
PREVIEW_THINKING = None
PREVIEW_ALT = ("gemini-nano-banana-2.1", "minimal")
GLARE_MIN_PCT = 0.4          # below this share of the iris we do not call the de-glare model
SR_MAX_SIDE = 600            # crops smaller than this get Real-ESRGAN x4 before the enhance step
FIDELITY_FLOOR = 0.75        # low-frequency SSIM below this = model drifted, fall back to the faithful upscale
WORK = 1024                  # working resolution of the iris square

# fine-art finishing applied when the iris is placed on a background (free, deterministic, no model call)
POLISH_DETAIL = 0.70         # unsharp amount: deepens the shadows between the fibres (3-D relief)
POLISH_LIMBAL = 0.95         # how far the outer ring falls towards black (kills the grey crop haze)
POLISH_RIM = 0.45            # accent rim light on the limbus, so the iris sits inside the scene
POLISH_LIMBAL_START = 0.66   # radius (0-1 of the iris) where the outer ring starts falling to black
POLISH_EDGE_FEATHER = 0.16   # how softly the disk dissolves into the background instead of ending on a circle

# studio grade: the fine-art iris look - the iris fills the frame, pure black outside the limbus,
# sculpted local contrast. This is what a macro studio does in post, and none of it needs a model.
STUDIO_FILL = 0.94           # how much of the frame the iris disk occupies
STUDIO_LOCAL = 0.30          # local contrast (large-radius unsharp): sculpts the fibre relief.
                             # Measured against eleven professional prints, 1.20 ran 2.0-2.6x their
                             # angular contrast and burned 7% of the iris to the rails.
STUDIO_MICRO = 0.75          # micro contrast (small-radius unsharp): separates individual fibres
STUDIO_SAT = 0.18            # colour depth. The sculpting runs on luminance, so this number is the only
                             # thing that moves colour: 0.18 lands about 7% above the source, which reads
                             # as depth rather than as a filter.
STUDIO_SCLERA = 0.85         # how hard the pale sclera / eyelid is pushed out of the outer rim
STUDIO_TRIM = 0.92           # cut just inside the detected limbus: that last sliver is where lids and lashes live
# 2026-12-10: the three numbers above stay the grade every MEASUREMENT reads (the sealed profile, the gates) and the retired legacy styles' grade (compose,
# compose_multi: orders made before the v3 cutover re-render as they were sold). The v3 styles DRAW the iris with the owner's softer numbers,
# styles/core.py LOOK (local 0.12, micro 0.40, sat 0.0).

# The engine table of the six styles of today (their background, accent and title). Which ids exist, their names, their layouts and
# their price class are in api/_lib/styles_registry.py (api/_lib/catalogue.py); this table must hold exactly the registry's legacy
# ids, in its order (asserted below at import, and by scripts/check_styles.mjs with the accents).
STYLES = {
    "celestial_gold": {"bg": "bg_celestial_gold.jpg", "accent": (245, 197, 66), "title": "THE UNIVERSE WITHIN"},
    "deep_nebula": {"bg": "bg_deep_nebula.jpg", "accent": (129, 140, 248), "title": "DEEP NEBULA"},
    "emerald_aurora": {"bg": "bg_emerald_aurora.jpg", "accent": (52, 211, 153), "title": "EMERALD AURORA"},
    "obsidian_smoke": {"bg": "bg_obsidian_smoke.jpg", "accent": (203, 213, 225), "title": "OBSIDIAN SMOKE"},
    "supernova": {"bg": "bg_supernova.jpg", "accent": (251, 146, 60), "title": "SUPERNOVA"},
    "studio_black": {"bg": "bg_studio_black.jpg", "accent": (212, 175, 55), "title": "THE UNIVERSE WITHIN"},
}
if tuple(STYLES) != catalogue.legacy_ids():
    raise RuntimeError(f"iris.STYLES {tuple(STYLES)} is not the legacy block of api/_lib/styles_registry.py {catalogue.legacy_ids()}")
# the legacy engine's own fallback for an id it does not know (not catalogue.DEFAULT_STYLE: since the v3 cutover that is a style of the v3 engine, which this table
# has no entry for)
LEGACY_DEFAULT = catalogue.legacy_ids()[0]
# the bare print (pure black, nothing else in the picture): the legacy styles the registry gives no accent colour
BARE_STYLES = frozenset(i for i in catalogue.legacy_ids() if not catalogue.STYLES[i]["accent"])

PROMPT_VISION = (
    "Close-up or selfie photo containing a human eye. Return ONLY JSON, coordinates on a 0-1000 grid relative to the "
    "full image (x right, y down): "
    '{"found":true,"iris_box":[x1,y1,x2,y2],"pupil_box":[x1,y1,x2,y2],"glare_boxes":[[x1,y1,x2,y2],...],'
    '"iris_occluded_by_eyelids_percent":n,"sharpness":"sharp|soft|blurry","eye_open":true}. '
    "iris_box is the tight bounding box of the coloured iris (limbus to limbus). glare_boxes are bright specular "
    "reflections on the cornea inside the iris. If there is no human eye, return {\"found\":false}. Be precise."
)
PROMPT_DEGLARE = (
    "This is an isolated human iris on a black background. Remove ONLY the bright specular reflections (window/flash "
    "glare) and any eyelash shadows, reconstructing the underlying iris fibres so they match the surrounding texture. "
    "Match the sharpness and softness of the surrounding iris exactly: if the surrounding iris is soft or blurry, keep "
    "the rebuilt area equally soft, never sharper or more detailed than its neighbours. Keep everything else exactly as "
    "it is: same framing, same size, same pupil, same colours, same fibres, same black background. The pupil is a "
    "black hole: leave it smooth and deep black, and never draw texture, window frames or shapes inside it. "
    "Photorealistic, no stylisation."
)
PROMPT_ENHANCE = (
    "Use the uploaded image as the sole reference. Perform a true high-resolution upscale and restoration of this "
    "isolated human iris on a black background while preserving the exact iris fibre pattern, crypts, furrows, "
    "pigment spots, colours, pupil size and position, framing, crop and black background. Enhance only genuine "
    "image detail: remove blur, noise, grain, compression artifacts and pixelation while remaining completely "
    "faithful to the source. Do not alter, regenerate, repaint, beautify, stylize, relight, recolor, reshape, "
    "add, remove or reinterpret any element. No generative fill, no hallucinated fibres or texture that is not "
    "visible in the source. The pupil is a black hole: keep it a smooth, even, deep black and never draw texture, "
    "reflections or shapes inside it. "
    "Bring out every fibre, crypt, furrow and pigment spot that is genuinely present in the "
    "source, even if only faintly visible, so the restored iris looks crisp rather than blurry. Do not add or "
    "reconstruct any specular highlights, reflections, glossy spots or bubbles: the source contains none. Output a "
    "visually identical photograph, only sharper, cleaner and more detailed."
)
# The owner's choice of 2026-11-26 after his own phone test ("neryškiai padarė macro editinimą, atrodo lyg kažko trūktų"; of six looks of his eye he
# picked this one): the first prompt left a dim photo dim (his iris: luma 0.37 in the photo, 0.37 restored) and drew wavy, wormy fibres on a soft
# photo. This one asks for the ring flash's exposure and for taut radial strands. On 8 eyes through _draw (today's kept crops and the private
# fixtures, one draw each): brighter and straighter on every eye, the gate passed 4 of 8 against 5 of 8 (fill and lid, the rules a second draw
# answers), low-frequency fidelity 0.36-0.79 against 0.42-0.82. The pupil the model draws smaller is put back by pupil_lock as before.
PROMPT_ARTISTIC = (
    "Photographed with a 100mm f/2.8 macro lens under a bright cross-polarised ring flash, so there is zero corneal "
    "glare and the iris is evenly, generously lit: a luminous, well exposed iris, never dim or underexposed. Render "
    "this isolated human iris to that standard: razor-sharp, long, straight radial stromal fibres running from the "
    "collarette to the limbus, standing in crisp three-dimensional relief with fine shadows between them, deep Fuchs "
    "crypts, contraction furrows and a clearly drawn collarette, a deep velvet black pupil, authentic natural melanin "
    "saturation, luxury fine-art print. No wavy, wormy or squiggly texture: real iris fibres are taut radial strands. "
    "Keep this person's colours, pupil size and position, overall pattern and any pigment spots; do not change the "
    "framing or the black background. Photorealistic macro photograph, no painting style, no text, no added "
    "highlights or reflections."
)
# The free preview's prompt (2026-12-02, with PREVIEW_MODEL): the same person's iris first, the studio look second. The artistic prompt above asks for long
# straight fibres, deep crypts and a clearly drawn collarette whatever the photo shows, and gets one and the same eye for everybody whose photo is soft.
PROMPT_PREVIEW = (
    "Restore this photograph of one person's iris on a black background into a clean, sharp macro photograph of the SAME iris. "
    "It must stay recognisable to its owner: keep every fibre, crypt, furrow, pigment spot and colour zone that can be seen in the "
    "photograph in exactly its place, shape and size, and keep the collarette where the photograph shows it and in the form the photograph shows. "
    "Keep the colours of the photograph and, when it is well lit, its brightness; a dim photograph is exposed as in good daylight, its colours "
    "unchanged. Remove blur, noise and compression blocks. Every white or pale arc, ring, "
    "dot, rectangle or hazy patch is a reflection of a lamp, a window or a phone, and skin and lashes are the eyelid: none of them is part of "
    "the iris, so leave them out completely and continue the neighbouring iris there. Where the photograph is too soft to show fibres, draw fine, quiet, straight radial fibres "
    "that follow its light and dark areas, never a bold invented pattern, no thick white cords, no worm-like wavy threads, no stitched ring. The pupil stays the "
    "same size, shape and place, a smooth deep black. Same framing. No text, no painting style, no new reflections."
)
# The first artistic prompt (until 2026-11-26), kept for the record and for a comparison draw.
PROMPT_ARTISTIC_V1 = (
    "Photographed with a 100mm f/2.8 macro lens under a cross-polarised ring flash, so there is zero corneal "
    "glare. Render this isolated human iris to that standard: razor-sharp trabecular meshwork, Fuchs crypts, "
    "contraction furrows and radial collarette fibres, a deep velvet black pupil, authentic natural melanin "
    "saturation, luxury fine-art print. Keep this person's colours, pupil size and position, overall pattern "
    "and any pigment spots; do not change the framing or the black background. Photorealistic macro "
    "photograph, no painting style, no text, no added highlights or reflections."
)
# The paid 4K master when the client sends the preview it approved (/api/master_eye "preview"): that render is the
# model's input, and this asks for the same picture at full size. 2026-09-29, 8 eyes at 4K: every render kept the
# preview's fibres (fibre-band correlation 0.84-0.98 once registered, against 0.41-0.61 for a new render of the
# photo) and added 4K detail; 215120 came back zoomed 1.10 (preview_register undoes it), 215102's wide pupil was
# drawn narrower (preview_pupil puts it back), and all came back 2-27 luma lighter (preview_lock).
PROMPT_MASTER = (
    "This image is the approved artwork of a human iris on a black background. Upscale this exact image to a "
    "high-resolution macro photograph of the same iris. Keep everything exactly where it is: every fibre, crypt, "
    "furrow, pigment spot and the collarette in the same place and shape, the same pupil size and position, the "
    "same framing and black background, and the same overall brightness, contrast and colours. Change nothing "
    "else. Only add the fine detail a sharper photograph of this same iris would show: crisp individual fibres "
    "and fine trabecular texture at full resolution. The pupil stays a smooth, deep black. No new highlights, "
    "reflections, text or painting style."
)

# ----------------------------------------------------------------------------- http helpers
def read_json(req):
    n = int(req.headers.get("content-length") or 0)
    raw = req.rfile.read(n) if n else b"{}"
    return json.loads(raw.decode("utf-8") or "{}")

def send_json(req, status, obj):
    data = b"" if obj is None else json.dumps(obj).encode("utf-8")
    req.send_response(status)
    req.send_header("Content-Type", "application/json; charset=utf-8")
    req.send_header("Cache-Control", "no-store")
    req.send_header("Content-Length", str(len(data)))
    req.end_headers()
    if data: req.wfile.write(data)

class ClientError(ValueError):
    """Bad input the caller can fix. Its message is written for the customer and is returned as is, so it
    must never carry internals or echo what the caller sent."""

class ModelBusy(RuntimeError):
    """The Gemini model answered 429/500/503 (overloaded) on every attempt. run() answers 503 with a try-again line."""

class ModelDenied(ModelBusy):
    """The Gemini API refused our key (401 or 403, PERMISSION_DENIED, API_KEY_INVALID, a key "reported as leaked", a blocked project): nothing a retry can fix. It is a ModelBusy, so every
    place that answers a busy studio answers it too (a 503 with a sentence, never a bare 500); run() gives it its own sentence and the reason model_denied, and model_state() lets
    /api/health say "denied" (release review, production M5: the owner's key was blocked and every free preview answered a generic 500)."""

# What this instance last saw of the model: the time of the last good answer and of the last refusal of our key. model_state() reads it for /api/health.
_MODEL = {"ok": 0.0, "denied": 0.0}
MODEL_STATE_SECONDS = 900.0

def model_state():
    """"denied" when the last thing this instance saw of the model, in the last 15 minutes, was a refusal of our key; "ok" when it was a good answer; else "unknown" (nothing
    asked since this instance started, or a long time ago). Per instance, in memory: a deployment with several instances may say "unknown" on one and "denied" on another."""
    now = time.time()
    ok, denied = _MODEL["ok"], _MODEL["denied"]
    if denied and now - denied < MODEL_STATE_SECONDS and denied > ok:
        return "denied"
    if ok and now - ok < MODEL_STATE_SECONDS:
        return "ok"
    return "unknown"

def _key_denied(r):
    """Did the Gemini API refuse our key (not a busy model, not a bad request)? A 401 or 403, or the 400 Google answers an invalid or expired key with."""
    if r.status_code in (401, 403):
        return True
    return r.status_code == 400 and any(s in r.text for s in ("API_KEY_INVALID", "API key not valid", "API key expired"))

class UnlockError(PermissionError):
    """A paid endpoint got no valid unlock ticket for this order. run() answers 403 with a sentence for a buyer,
    not the free preview's "take the photo again"."""

class PreviewLimit(Exception):
    """This connection has made its ceiling of free previews today (api/_lib/previewcap.py). run() answers 429 preview_limit with a sentence in
    the page's language that names the ceiling, and the seconds until 00:00 UTC."""
    def __init__(self, n, retry_after):
        super().__init__("preview ceiling reached")
        self.n, self.retry_after = int(n), int(retry_after)

BUDGET = duration.BUDGET_S    # seconds of work we allow inside the Vercel function (duration.py: DURATION_S - 8 = 112 of 120 s; leaves room to encode the reply)
_LOCAL = threading.local()   # per-invocation deadline: one warm container can serve several requests at once

def deadline():
    return getattr(_LOCAL, "deadline", 0.0)

def request():
    """The request this thread serves (set by run()), or None: what api/_lib/previewcap.py tags the connection by."""
    return getattr(_LOCAL, "req", None)

def ctx():
    """What the request this thread serves says about where it came from, as classes (api/_lib/counter.py context: the campaign code, the device class, the browser family,
    the country, the page's language and price market; no user agent, no address). Set by run(); None outside a request or when it could not be read."""
    return getattr(_LOCAL, "ctx", None)

PAGE_LANGS =("de", "lt", "hu", "hr", "fi", "et", "lv", "fr")   # the languages besides English that the customer sentences of run() and the preview
                                 # watermark (WATERMARK_TEXT) come in: api/_lib/pay.py LANGS without "en"

def page_lang():
    """The language of the page this request came from: "de", "lt", "hu" or "hr" when run() parsed a body saying so, else
    "en" (also outside run(): tests, scripts). The preview watermark is drawn in it (WATERMARK_TEXT)."""
    lang = getattr(_LOCAL, "lang", "en")
    return lang if lang in PAGE_LANGS else "en"

def time_left(default=BUDGET):
    d = deadline()
    return default if d <= 0 else d - time.time()

# ----------------------------------------------------------------------------- access control
ALLOWED_HOSTS = ("snapeyes.com", "www.snapeyes.com", "localhost", "127.0.0.1")
TICKET_TTL = 900             # a ticket minted by /api/analyze is good for 15 minutes
TICKET_NONCE_BYTES = 8       # the random part of a ticket: 16 hex characters (64 bits)
_NONCE_RE = re.compile("[0-9a-fA-F]{1,64}")    # what check_ticket takes as a nonce: any hex up to 64 characters (the signature is what makes it good)

def _ticket_secret():
    """Server-only secret; never leaves the process and never appears in a response."""
    raw = os.environ.get("SNAPEYES_TICKET_SECRET", "").strip() or _key()
    return hashlib.sha256(("snapeyes-ticket-v1:" + raw).encode("utf-8")).digest()

def _ticket_sig(msg):
    """The signature of a ticket: HMAC-SHA256 of the text before it under the ticket secret, 32 hex characters."""
    return hmac.new(_ticket_secret(), msg.encode(), hashlib.sha256).hexdigest()[:32]

def mint_ticket(kind="work", ttl=TICKET_TTL):
    """A signed ticket "<kind>.<expiry>.<nonce>.<signature>": the expiry in whole seconds, a random nonce (TICKET_NONCE_BYTES from secrets,
    16 hex characters) and the HMAC of the three fields before it. Only letters, digits, "." and "-" (it travels in JSON and in links as it
    is). The nonce makes every ticket its own string: two of one kind minted in the same second used to be identical, and pay.order_for_ticket
    (one ticket, at most one unpaid order, its marker named by the ticket's hash) then gave two customers the same order and key."""
    msg = kind + "." + str(int(time.time()) + int(ttl)) + "." + secrets.token_hex(TICKET_NONCE_BYTES)
    return msg + "." + _ticket_sig(msg)

def check_ticket(tok, kind="work"):
    """Is tok an unexpired ticket of this kind, signed with this deployment's ticket secret? Constant-time compare. Two forms are good, by the
    same rules: the four fields of mint_ticket, and the three of before the nonce, "<kind>.<expiry>.<signature>" (the HMAC of "<kind>.<expiry>"),
    which tickets minted before that deploy still are for their 15 minutes (the self-calls' internal ones for 5). The number of fields decides
    the form, and the signature covers every field before it, so a new ticket does not pass as an old one by losing its nonce, nor the other
    way round. A nonce that is empty, longer than 64 characters or not hex, or any other number of fields, is no ticket."""
    try:
        if not isinstance(tok, str):
            return False
        f = tok.split(".")
        if len(f) == 4 and _NONCE_RE.fullmatch(f[2]):
            k, exp_s, sig, msg = f[0], f[1], f[3], ".".join(f[:3])
        elif len(f) == 3:
            k, exp_s, sig, msg = f[0], f[1], f[2], ".".join(f[:2])
        else:
            return False
        if k != kind or int(exp_s) < time.time(): return False
        return hmac.compare_digest(sig, _ticket_sig(msg))
    except Exception:
        return False

def _host_of(value):
    m = re.match(r"^[a-z]+://([^/:]+)", str(value or "").strip(), re.I)
    return (m.group(1).lower() if m else "")

# This project's own Vercel hosts, as exact names only. "Anything on .vercel.app" used to pass, and anyone
# can deploy there. No pattern is safe either: a .vercel.app name goes to whoever creates a project of that
# name first, so "snap-eyes-<anything>-foxas1995s-projects" can be registered by a stranger. These two are
# this project's production aliases (snap-eyes.vercel.app serves the same /api/health commit as
# snapeyes.com). A preview or branch page calls its own deployment's API, and that host comes from
# VERCEL_URL / VERCEL_BRANCH_URL in _deployment_hosts().
OWN_VERCEL_HOSTS = ("snap-eyes.vercel.app", "snap-eyes-foxas1995s-projects.vercel.app")

def _deployment_hosts():
    """The hosts Vercel says this very deployment answers on (empty locally)."""
    return {_host_of("https://" + os.environ.get(k, "").strip())
            for k in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL")} - {""}

def origin_ok(req):
    """Block cross-origin drive-by billing. A browser always sends Origin on a cross-site POST, so an
    unknown Origin is rejected. An absent Origin (curl, server-to-server) is allowed here and stopped by
    the ticket check instead."""
    h = _host_of(req.headers.get("origin")) or _host_of(req.headers.get("referer"))
    return (not h) or h in ALLOWED_HOSTS or h in OWN_VERCEL_HOSTS or h in _deployment_hosts()

def json_content_type(req):
    """Requiring application/json forces a CORS preflight for cross-origin browser callers, and that
    preflight fails because we send no Access-Control-Allow-Origin header."""
    ct = str(req.headers.get("content-type") or "").split(";")[0].strip().lower()
    return ct == "application/json"

def _scrub(s):
    """No secret and no full request URL may ever reach the client or the logs."""
    s = re.sub(r"(key=|AIza)[A-Za-z0-9_\-]{10,}", r"\1***", s)
    for name in ("GEMINI_API_KEY", "BLOB_READ_WRITE_TOKEN"):
        v = os.environ.get(name, "").strip()
        if v: s = s.replace(v, "***")
    return s

def _event(req, kind, out=None):
    """The error event of one reply for the owner's admin panel (api/_lib/events.py): best effort, never raises,
    no message text. kind None: the reply of an endpoint's own refusal (a store.Answer, read from out)."""
    try:
        from . import events
        events.error(req, kind) if kind is not None else events.answer(req, out)
    except Exception:  # noqa
        pass

# The customer sentences of run() in the languages besides English (the English ones stay inline where run() says them,
# word for word): a refused download link, an expired photo session, an unreadable image, a busy studio, anything else.
# Lithuanian and Hungarian: api/_lib/iris_lt.py RUN_ERRORS_LT and api/_lib/iris_hu.py ERRORS_HU.
RUN_ERRORS = {
    "de": {
        "unlock": ("Dieser Download-Link ist abgelaufen oder gehört nicht zu dieser Bestellung. Bitte öffnen Sie den Link "
                   "aus Ihrer Bestellung erneut oder schreiben Sie an info@snapeyes.com."),
        "session": "Diese Sitzung ist abgelaufen. Bitte fotografieren Sie Ihr Auge erneut.",
        "unreadable": "Wir konnten dieses Bild nicht lesen. Bitte versuchen Sie es mit einem anderen Foto.",
        "busy": "Unser Studio ist gerade sehr ausgelastet. Bitte versuchen Sie es in einer Minute erneut.",
        "denied": "Unser Studio ist für einen Moment geschlossen. Bitte versuchen Sie es später erneut.",
        "failed": "Bei uns ist etwas schiefgelaufen. Bitte versuchen Sie es erneut.",
        "limit": ("Von dieser Verbindung wurde das heutige Limit kostenloser Vorschauen erreicht ({n} pro Tag). Morgen können Sie weitere erstellen. "
                  "Die bereits erstellten Vorschauen können Sie weiterhin bestellen. Fragen? Schreiben Sie an info@snapeyes.com."),
    },
    "lt": iris_lt.RUN_ERRORS_LT,
    "hu": iris_hu.ERRORS_HU,
    "hr": iris_hr.ERRORS_HR,
    "fi": iris_fi.ERRORS_FI,
    "et": iris_et.ERRORS_ET,
    "lv": iris_lv.ERRORS_LV,
    "fr": iris_fr.ERRORS_FR,
    "fr": iris_fr.ERRORS_FR,
}

def _say(lang, key, english):
    """The sentence of run() for a page language: its RUN_ERRORS entry, else the English one as it is."""
    return RUN_ERRORS.get(lang, {}).get(key, english)

def run(req, fn, gate=True):
    """Wrap a handler body: gate, parse JSON, run, serialise, catch errors."""
    t0 = time.time()
    _LOCAL.deadline = t0 + BUDGET
    # the capture screen sends its page's language ("lang": "de", "lt", "hu" or "hr"): the sentences below then come in it,
    # and so does the preview watermark (page_lang). Known only once the body is parsed, so the gate's refusals and an
    # unreadable body stay English; a ClientError's text is its raiser's, as it is
    lang = "en"
    _LOCAL.lang = "en"            # never the language of the request this thread served before
    _LOCAL.ctx = None             # ... nor its campaign code and classes
    _LOCAL.req = req
    try:
        if gate and not json_content_type(req):
            return send_json(req, 415, {"ok": False, "error": "Send application/json."})
        if gate and not origin_ok(req):
            return send_json(req, 403, {"ok": False, "error": "This API only serves snapeyes.com."})
        body = read_json(req)
        if not isinstance(body, dict):   # [], "x", 5 or null parse as JSON too; every endpoint takes an object
            raise ClientError("Send a JSON object.")
        lang = body.get("lang") if body.get("lang") in PAGE_LANGS else "en"
        _LOCAL.lang = lang
        _LOCAL.ctx = _counter.context(req, body)
        out = fn(body)
        out["ms"] = int((time.time() - t0) * 1000)
        send_json(req, 200, out)
        _event(req, None, out)
    except ClientError as e:
        print("snapeyes client error:", _scrub(repr(e))[:200], flush=True)
        send_json(req, 400, {"ok": False, "error": str(e), "ms": int((time.time() - t0) * 1000)})
        _event(req, "400")
    except PermissionError as e:
        print("snapeyes refused:", _scrub(repr(e))[:200], flush=True)
        if isinstance(e, UnlockError):
            msg = _say(lang, "unlock", "This download link has expired or does not belong to this order. Please open the "
                                       "link from your order again, or write to info@snapeyes.com.")
        else:
            msg = _say(lang, "session", "This session expired. Please take the photo again.")
        send_json(req, 403, {"ok": False, "error": msg, "ms": int((time.time() - t0) * 1000)})
        _event(req, "403")
    except ValueError as e:
        print("snapeyes bad input:", _scrub(repr(e))[:200], flush=True)
        send_json(req, 400, {"ok": False, "error": _say(lang, "unreadable", "We could not read that image. Try another photo."),
                             "ms": int((time.time() - t0) * 1000)})
        _event(req, "400")
    except PreviewLimit as e:
        send_json(req, 429, {"ok": False, "reason": "preview_limit", "limit": e.n, "retry_after": e.retry_after,
                             "error": _say(lang, "limit", "This connection has reached today's limit of free previews ({n} a day). You can make more tomorrow. The previews you have made can still be ordered. Questions? Write to info@snapeyes.com.").replace("{n}", str(e.n)),
                             "ms": int((time.time() - t0) * 1000)})
        try:
            from . import events
            events.error(req, "limit", "preview_limit", 429)
        except Exception:  # noqa
            pass
    except ModelDenied as e:
        print("snapeyes model denied:", _scrub(repr(e))[:300], flush=True)
        send_json(req, 503, {"ok": False, "reason": "model_denied",
                             "error": _say(lang, "denied", "Our studio is closed for a moment. Please try again later."),
                             "ms": int((time.time() - t0) * 1000)})
        try:
            from . import events
            events.error(req, "busy", "model_denied", 503)
        except Exception:  # noqa
            pass
    except ModelBusy as e:
        print("snapeyes model busy:", _scrub(repr(e))[:300], flush=True)
        send_json(req, 503, {"ok": False, "error": _say(lang, "busy", "Our studio is very busy right now. Please try again in a minute."),
                             "ms": int((time.time() - t0) * 1000)})
        _event(req, "busy")
    except Exception as e:  # noqa
        # detail goes to the Vercel log only; the caller gets a sentence, never internals
        print("snapeyes handler error:", _scrub(repr(e))[:600], flush=True)
        send_json(req, 500, {"ok": False, "error": _say(lang, "failed", "Something went wrong on our side. Please try again."),
                             "ms": int((time.time() - t0) * 1000)})
        _event(req, "500")

# ----------------------------------------------------------------------------- image helpers
MAX_PIXELS = 40_000_000      # ~40 MP: larger than any phone photo, so anything bigger is a memory attack
MAX_B64_CHARS = 9_000_000    # ~6.7 MB of image bytes; Vercel rejects the request body above ~4.5 MB anyway
Image.MAX_IMAGE_PIXELS = MAX_PIXELS

def b64_to_pil(s, max_side=None):
    """max_side: refuse (ClientError) an image whose longer side exceeds this, checked from the header before
    a single pixel is decoded. A flat 6000 px JPEG compresses to almost nothing, so the byte cap alone does
    not bound the memory a request can cost."""
    if not isinstance(s, str) or not s: raise ValueError("no image supplied")
    if len(s) > MAX_B64_CHARS: raise ValueError("image too large")
    if "," in s[:64] and s.strip().startswith("data:"): s = s.split(",", 1)[1]
    try:
        im = Image.open(io.BytesIO(base64.b64decode(s)))
    except (OSError, SyntaxError, Image.DecompressionBombError) as e:   # not an image: the caller's 400, not our 500
        raise ValueError("not a readable image") from e
    w, h = im.size
    if w * h > MAX_PIXELS: raise ValueError("image too large")
    if max_side and max(w, h) > max_side:
        raise ClientError(f"Each image may be at most {int(max_side)} pixels on its longer side.")
    try: im = ImageOps.exif_transpose(im)
    except Exception: pass
    try:
        return im.convert("RGB")
    except (OSError, SyntaxError) as e:     # a truncated file fails here, when the pixels are first decoded
        raise ValueError("not a readable image") from e

def pil_to_b64(im, fmt="JPEG", q=92):
    buf = io.BytesIO()
    if fmt.upper() == "JPEG": im.convert("RGB").save(buf, "JPEG", quality=q, subsampling=0)
    else: im.save(buf, fmt)
    return base64.b64encode(buf.getvalue()).decode()

def pil_bytes(im, fmt="JPEG", q=92):
    buf = io.BytesIO(); im.convert("RGB").save(buf, fmt, quality=q) if fmt == "JPEG" else im.save(buf, fmt); return buf.getvalue()

def to_gray(im):
    return np.asarray(im.convert("L"), dtype=np.float32)

def laplacian_var(im, size=256):
    """Sharpness proxy (variance of Laplacian) on a normalised size, so values are comparable across photos."""
    g = to_gray(im.resize((size, size), Image.LANCZOS))
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())

def fibre_detail(im, r_frac=None, size=768):
    """How much real fibre texture this crop carries, measured where the fibres actually are.

    laplacian_var() judges a 256px copy of the whole square, so it cannot tell a sharp iris from a soft one
    and it counts eyelashes and skin at the edge. Measured on four real photos of the same eye, it ranked the
    softest frame highest purely because that frame was the largest. This measures the energy in the fibre
    band inside the iris ring only, at a fixed working size, so two photos taken at different distances are
    directly comparable."""
    r_frac = r_frac or iris_radius_frac()
    g = to_gray(im.resize((size, size), Image.LANCZOS))
    blur = np.asarray(Image.fromarray(g.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0))).astype(np.float32)
    hi = g - blur
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / (r_frac * size)
    ring = (d > 0.30) & (d < 0.92)
    return float(hi[ring].std()) if ring.any() else 0.0

FIBRE_RING = (0.30, 0.92)    # the fibre ring, as a share of the iris radius: inside is pupil, outside limbus and lids
FIBRE_BAND = (1.2, 3.5)      # difference-of-Gaussians sigmas at the 768 working size
FIBRE_GLARE_GROW = 15        # MaxFilter window at 768 around the glare mask: the rim of a reflection is a band-pass edge too
FIBRE_SECTOR_MIN = 0.15      # a 45-degree sector only votes if this share of its ring survives the glare mask

def _grow_mask(m, k):
    """Square dilation of a boolean mask with a k x k window (k odd). Same result as PIL MaxFilter(k) on a
    0/255 mask, done as two 1-D passes because PIL's rank filter costs ~0.3 s at 768."""
    r = k // 2
    out = m
    for ax in (0, 1):
        p = np.pad(out, [(r, r) if a == ax else (0, 0) for a in (0, 1)])
        n = out.shape[ax]
        acc = np.zeros_like(out)
        for s in range(k):
            acc |= np.take(p, np.arange(s, s + n), axis=ax)
        out = acc
    return out

def reflection_core(crop, r_px, boxes):
    """The reflection itself, for measuring how much of the iris it hides: bright, unsaturated pixels inside the
    vision model's glare boxes (the in-box rule of glare_mask, eroded the same way), with none of glare_mask's
    halo or dilation. glare_mask() is built generous for inpainting, and on a pale or brightly exposed iris it
    grows over bright fibres: +1/3 EV took the site's sharp sample eye from 15% to 28% of the ring with the same
    single reflection. Tied to the boxes, the reading follows the reflection, not the exposure. No box, no reflection."""
    S = crop.size[0]
    boxed = _box_mask(S, boxes)
    if not boxed.any(): return boxed
    hsv = np.asarray(crop.convert("HSV")).astype(np.int16)
    v, s = hsv[..., 2], hsv[..., 1]
    yy, xx = np.mgrid[0:S, 0:S]
    dist = np.sqrt((xx - S / 2) ** 2 + (yy - S / 2) ** 2)
    _, thr = _glare_v_threshold(v, dist, r_px)
    core = boxed & (dist < r_px * 0.93) & (v > thr - 15) & (s < 110)
    return np.asarray(Image.fromarray((core * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))) > 0

def fibre_measure(crop, r_frac=None, size=768, boxes=None):
    """Glare-robust fibre detail of a square iris crop: (fibre_score, glare_on_fibres_pct).

    fibre_detail() can be fooled. A crisp reflection is the sharpest thing in a soft photo: a painted 12%
    window glint lifted a soft frame from 4.57 to 6.04, past the old 'good' line. One bright sector (lashes,
    a glint) also moves a whole-ring number. So the glare mask is cut out first (grown, because its rim is
    an edge too), only the fibre band survives (a DoG: finer than 1.2 px is sensor noise and JPEG, coarser
    than 3.5 px is shading and the pupil), and the score is the median over eight 45-degree sectors, so no
    single sector carries it. This band alone is blind to the finest fibres: a x4 digital zoom or a blurred
    frame run through an unsharp mask keeps most of its energy here, so the caller also checks fibre_detail()
    (see analyze.py) before calling a photo good.
    Everything runs on one working copy of `size` px, so the reading does not depend on how large the iris
    was in the photo: the glare mask's filters are fixed pixel windows, and on the crop's own grid the same
    reflection read 10.5% of the ring on a 187 px crop and 18.5% on a 1249 px one. It also keeps the cost
    flat, 0.3-0.4 s for any crop from 320 to 1792 px, instead of growing with the crop.
    boxes: vision glare boxes in crop pixels. glare_on_fibres_pct: share of the fibre ring hidden by the
    reflections the vision model reported (reflection_core), so no box means 0."""
    r_frac = r_frac or iris_radius_frac()
    S = crop.size[0]
    work = crop if S == size else crop.resize((size, size), Image.LANCZOS)
    wboxes = [[c * size / float(S) for c in b] for b in (boxes or [])]
    # the generous inpainting mask only decides which pixels the score ignores: it also catches a reflection
    # the vision model missed, and throwing away a few bright fibres only ever lowers the score
    hard, _, _ = glare_mask(work, r_frac * size, wboxes)
    grown = _grow_mask(hard > 0, FIBRE_GLARE_GROW)
    reflection = reflection_core(work, r_frac * size, wboxes)
    g = Image.fromarray(to_gray(work).astype(np.uint8))
    band = (np.asarray(g.filter(ImageFilter.GaussianBlur(FIBRE_BAND[0]))).astype(np.float32)
            - np.asarray(g.filter(ImageFilter.GaussianBlur(FIBRE_BAND[1]))).astype(np.float32))
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / (r_frac * size)
    ang = (np.degrees(np.arctan2(yy - size / 2, xx - size / 2)) + 360.0) % 360.0
    ring = (d > FIBRE_RING[0]) & (d < FIBRE_RING[1])
    glare_pct = 100.0 * float(reflection[ring].mean()) if ring.any() else 0.0
    keep = ring & ~grown
    sectors = []
    for a0 in range(0, 360, 45):
        sec = ring & (ang >= a0) & (ang < a0 + 45)
        k = keep & sec
        if k.sum() >= max(500, FIBRE_SECTOR_MIN * sec.sum()):
            sectors.append(float(band[k].std()))
    return (float(np.median(sectors)) if sectors else 0.0), glare_pct

def fibre_score(crop, r_frac=None, size=768, boxes=None):
    """The glare-robust fibre detail alone; see fibre_measure()."""
    return fibre_measure(crop, r_frac, size, boxes)[0]

# ----------------------------------------------------------------------------- gemini
def _key():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    # The developer's key file is read ONLY when SNAPEYES_DEV_KEYFILE=1 is set on purpose (the owner's own machine, `python
    # scripts/dev_api.py` for a real model run). No suite, no Preview and no Vercel function sets it: a test that forgot to stub the
    # model must fail with "not configured", not spend money (release review, security M2: a probe once spent one real 4K call this way).
    if not k and os.environ.get("SNAPEYES_DEV_KEYFILE", "").strip() == "1":
        p = r"C:\kuriam\.gemini-key"
        if os.path.exists(p): k = open(p, encoding="utf-8").read().strip()
    if not k: raise RuntimeError("GEMINI_API_KEY is not configured")
    return k

def gemini(model, parts, gen_cfg, timeout=55, retries=1):
    body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": gen_cfg}
    last = ""
    left = retries  # transient-error budget; dropping an unsupported config key does not consume it
    while True:
        # never wait past the invocation deadline: a killed function cannot run the handler's own fallback
        t = min(timeout, time_left(timeout))
        if t < 3: raise RuntimeError(last or f"{model}: out of time budget before the model call")
        # the key goes in a header, never in the URL: a requests exception stringifies the URL
        r = requests.post(f"{BASE}/models/{model}:generateContent", json=body, timeout=t,
                          headers={"x-goog-api-key": _key()})
        if r.status_code == 200:
            _MODEL["ok"] = time.time()
            return r.json()
        last = f"{model} HTTP {r.status_code}: {r.text[:200]}"
        if _key_denied(r):
            _MODEL["denied"] = time.time()
            raise ModelDenied(last)
        # each key is removed from gen_cfg, so each repair can happen at most once -> the loop always terminates.
        # An explicit imageSize is never dropped: without imageConfig the model answers at its 1K default, so a
        # 4K order would quietly come back at 1K. That case falls through and raises instead.
        sized = "imageSize" in (gen_cfg.get("imageConfig") or {})
        if r.status_code == 400 and "imageConfig" in gen_cfg and not sized:
            gen_cfg = {k: v for k, v in gen_cfg.items() if k != "imageConfig"}; body["generationConfig"] = gen_cfg; continue
        if r.status_code == 400 and "thinkingConfig" in gen_cfg:
            gen_cfg = {k: v for k, v in gen_cfg.items() if k != "thinkingConfig"}; body["generationConfig"] = gen_cfg; continue
        # only retry when the sleep plus a real second attempt still fit in the budget; each retry waits longer,
        # because a model under load answers 503 for a few seconds at a time
        if r.status_code in (429, 500, 503) and left > 0 and time_left(99) > 12:
            time.sleep(4 * (retries - left + 1)); left -= 1; continue
        break
    # the model itself was overloaded (a 500 that outlives the retries is Gemini's "high demand" too, seen 2026-09-24):
    # the customer is told to try again in a minute, not that we broke
    if r.status_code in (429, 500, 503): raise ModelBusy(last)
    raise RuntimeError(last)

def gemini_json(model, prompt, im):
    # the vision call is small and fast, so it can afford a second retry (4 s, then 8 s): on 2026-09-24 one
    # analyze answered 500 after a single retry because gemini-3.8-flash said "high demand" twice in a row
    j = gemini(model, [{"text": prompt}, {"inlineData": {"mimeType": "image/jpeg", "data": pil_to_b64(im, "JPEG", 90)}}],
               {"responseMimeType": "application/json", "temperature": 0}, retries=2)
    txt = "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"])
    try: return json.loads(txt)
    except Exception:
        m = re.search(r"\{.*\}", txt, re.S)
        return json.loads(m.group(0)) if m else {}

def gemini_image(prompt, im, size=None, thinking=None, model=None):
    cfg = {"responseModalities": ["IMAGE", "TEXT"], "imageConfig": {"aspectRatio": "1:1"}}
    if size: cfg["imageConfig"]["imageSize"] = size
    if thinking: cfg["thinkingConfig"] = {"thinkingLevel": thinking}
    j = gemini(model or IMAGE_MODEL, [{"text": prompt}, {"inlineData": {"mimeType": "image/png", "data": pil_to_b64(im, "PNG")}}], cfg)
    for p in j["candidates"][0]["content"]["parts"]:
        if "inlineData" in p:
            return Image.open(io.BytesIO(base64.b64decode(p["inlineData"]["data"]))).convert("RGB")
    raise RuntimeError("image model returned no image")

# ----------------------------------------------------------------------------- iris geometry
def refine_circle(gray, cx, cy, r0, hi=1.22):
    """Daugman-style limbus fit: maximise the radial intensity gradient (dark iris -> bright sclera) on the left and
    right sectors, ignoring the eyelid sectors. gray is float32 HxW, coordinates in its pixels. hi: the radius search
    ends at hi x r0 (analyze's overshoot guard, _lib/overshoot.py, refits with a smaller one)."""
    H, W = gray.shape
    ang = np.deg2rad(np.concatenate([np.arange(-55, 56, 3), np.arange(125, 236, 3)]))
    ca, sa = np.cos(ang), np.sin(ang)
    radii = np.arange(max(6.0, r0 * 0.82), r0 * hi, max(1.0, r0 / 120))
    best = (cx, cy, r0, -1e9)
    for dx in np.linspace(-0.1 * r0, 0.1 * r0, 7):
        for dy in np.linspace(-0.1 * r0, 0.1 * r0, 7):
            xs = (cx + dx) + np.outer(radii, ca); ys = (cy + dy) + np.outer(radii, sa)
            ok = (xs >= 0) & (xs <= W - 1) & (ys >= 0) & (ys <= H - 1)
            xi = np.clip(xs, 0, W - 1).astype(int); yi = np.clip(ys, 0, H - 1).astype(int)
            prof = np.where(ok, gray[yi, xi], np.nan)
            if np.isnan(prof).mean() > 0.3: continue
            m = np.nanmean(prof, axis=1)
            m = np.convolve(m, np.ones(3) / 3, mode="same")
            d = np.gradient(m)
            d[:2] = -1e9; d[-2:] = -1e9
            k = int(np.argmax(d))
            if d[k] > best[3]: best = (cx + dx, cy + dy, float(radii[k]), float(d[k]))
    return best[0], best[1], best[2]

LOCK_PUPIL_GAP = 8.0         # ring median minus the pupil core's darker quarter, grey levels
LOCK_SIDE_STEP = 40.0        # sclera band minus iris band, on the brighter of the two side sectors (medians)
LOCK_SIDES = ((-40, 40), (140, 220))   # the side sectors, degrees: eyelids never sit there

def _sector_median(gray, d, ang, r, a0, a1, lo, hi):
    sec = ((ang >= a0 + 360) | (ang < a1)) if a0 < 0 else ((ang >= a0) & (ang < a1))
    m = sec & (d >= lo * r) & (d < hi * r)
    return float(np.median(gray[m])) if m.sum() > 15 else None

def iris_lock_score(gray, cx, cy, r):
    """(locked, side step). Is this circle really centred on an iris?

    Two things only an iris circle has. A dark pupil in the middle: the ring's median against the darker quarter
    of the core, so a catchlight in the pupil cannot lift the core (the old mean read a near-black iris's pupil
    as 24.8 against a ring of 26.2 and refused a perfect circle) and a reflection over half the pupil cannot
    either. And a limbus: just outside the circle, on the left or the right side (lids never sit there), the
    sclera is clearly brighter than the iris just inside. A lash line or a lid crease also has a dark core, and
    the old whole-annulus sclera rule let it through (a circle on the owner's upper lid crease passed); what it
    lacks is that side step. Measured offline on 34 real iris circles, 9 real eyelid/skin circles and 398
    circles moved 1.5-2 radii off the iris (scratchpad wave-c/diag/lock_final.py): old 33/34, 1/9, 83/398;
    this 34/34, 0/9, 12/398. Real iris side steps 54-188, real wrong circles at most 15."""
    H, W = gray.shape
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    core = d < r * 0.30                      # the pupil lives here
    ring = (d > r * 0.55) & (d < r * 0.90)   # the coloured iris
    if core.sum() < 20 or ring.sum() < 40: return False, 0.0
    if float(np.median(gray[ring])) - float(np.percentile(gray[core], 25)) < LOCK_PUPIL_GAP:
        return False, 0.0                    # no dark pupil in the middle
    ang = (np.degrees(np.arctan2(yy - cy, xx - cx)) + 360.0) % 360.0
    steps = []
    for a0, a1 in LOCK_SIDES:
        o = _sector_median(gray, d, ang, r, a0, a1, 1.06, 1.30)
        i = _sector_median(gray, d, ang, r, a0, a1, 0.70, 0.94)
        if o is not None and i is not None: steps.append(o - i)
    step = max(steps) if steps else 0.0
    return step >= LOCK_SIDE_STEP, step

def iris_lock_ok(gray, cx, cy, r):
    return iris_lock_score(gray, cx, cy, r)[0]

CHUNK_PX = 1 << 20           # pixels per row band in the full-frame loops (~12 MB per float32 RGB temporary)

def _row_chunks(n, width, px=CHUNK_PX):
    """(start, stop) row bands of about px pixels. Every per-pixel step is applied band by band with the very
    same numpy expression it had on the whole frame, so the result is identical and only the temporaries
    shrink: at 4096 px a whole-frame float64 RGB temporary is 400 MB, a band is 25 MB."""
    step = max(8, int(px // max(int(width), 1)))
    for r0 in range(0, int(n), step):
        yield r0, min(int(n), r0 + step)

def _radius_grid(S, R, rows=None):
    """Distance of every pixel from the centre of an S x S frame in units of R (float64). The same numbers
    np.mgrid produced, built from one 1-D axis, so no integer grids are allocated. rows=(start, stop) gives a band."""
    y0, y1 = (0, S) if rows is None else rows
    ax = (np.arange(S) - S / 2 + 0.5) ** 2
    return np.sqrt(ax[None, :] + ax[y0:y1, None]) / R

def disk_alpha(S, r, feather=0.035, rows=None):
    """Soft disk of radius r centred in an S x S frame; rows=(start, stop) returns only that band."""
    a = np.clip((1 - _radius_grid(S, r, rows)) / feather, 0, 1)
    return 0.5 - 0.5 * np.cos(a * math.pi)

def circular_crop(im, cx, cy, r, pad=1.12, feather=0.035):
    """Square crop around (cx,cy) of side 2*r*pad with everything outside the iris disk faded to black."""
    S = int(round(2 * r * pad))
    x0, y0 = int(round(cx - S / 2)), int(round(cy - S / 2))
    crop = Image.new("RGB", (S, S), (0, 0, 0)); crop.paste(im, (-x0, -y0))
    arr = np.asarray(crop).astype(np.float32) * disk_alpha(S, r, feather)[..., None]
    return Image.fromarray(arr.astype(np.uint8))

def iris_radius_frac(pad=1.12):
    return 1.0 / (2 * pad)

def mask_disk(square, pad=1.12, feather=0.035):
    """Apply the iris disk mask to a plain square crop coming from the client (everything outside fades to black)."""
    S = square.size[0]
    arr = np.asarray(square.convert("RGB")).astype(np.float32) * disk_alpha(S, iris_radius_frac(pad) * S, feather)[..., None]
    return Image.fromarray(arr.astype(np.uint8))

# ----------------------------------------------------------------------------- glare
def _box_mask(S, boxes):
    """Union of the vision glare boxes (crop pixels) on an S x S grid, each grown a little because the model
    usually marks only the brightest core. Clamped to the grid BEFORE slicing: a box above or left of the crop
    (a glint on the sclera, the skin or the other eye) would otherwise give a negative slice stop, which Python
    counts from the far end, and mark most of the iris. Boxes that miss the grid, or are not finite, add nothing."""
    m = np.zeros((S, S), bool)
    for b in (boxes or []):
        try:
            x1, y1, x2, y2 = [int(round(float(c))) for c in b]
        except (TypeError, ValueError, OverflowError):
            continue
        g = max(4, int(0.25 * max(x2 - x1, y2 - y1)))
        xa, xb, ya, yb = max(0, x1 - g), min(S, x2 + g), max(0, y1 - g), min(S, y2 + g)
        if xb > xa and yb > ya: m[ya:yb, xa:xb] = True
    return m

def _glare_v_threshold(v, dist, r_px):
    """Brightness a specular core must pass: well above this iris's own median (pupil left out), never below 200."""
    ring = (dist < r_px * 0.93) & (dist > r_px * 0.42)
    med_v = float(np.median(v[ring])) if ring.any() else 128.0
    return med_v, max(200.0, med_v + 45.0)

def glare_mask(crop, r_px, extra_boxes=None, parts=None):
    """Specular highlights inside the iris: a bright unsaturated core (relative to the iris itself, plus any boxes the
    vision model reported) grown into the soft halo around it. Returns (hard uint8 mask, feathered float mask, pct).
    parts: _glare_core_halo's result for these same arguments, when the caller already has it."""
    core_np, m, area = parts or _glare_core_halo(crop, r_px, extra_boxes)
    mi = Image.fromarray((_grow_mask(m, 9) * 255).astype(np.uint8))
    hard = np.asarray(mi)
    feather = np.asarray(mi.filter(ImageFilter.GaussianBlur(5))).astype(np.float32) / 255.0
    pct = 100.0 * float((hard > 0).sum()) / area
    return hard, feather, pct

def _glare_core_halo(crop, r_px, extra_boxes=None):
    """glare_mask before its last dilation: (the eroded core, core + halo, the disk area it counts in)."""
    S = crop.size[0]
    hsv = np.asarray(crop.convert("HSV")).astype(np.int16)
    v, s = hsv[..., 2], hsv[..., 1]
    yy, xx = np.mgrid[0:S, 0:S]
    dist = np.sqrt((xx - S / 2) ** 2 + (yy - S / 2) ** 2)
    inside = dist < r_px * 0.93
    ring = inside & (dist > r_px * 0.42)                      # iris statistics without the dark pupil
    med_v, thr = _glare_v_threshold(v, dist, r_px)
    core = ((v > thr) & (s < 100)) & inside
    core |= _box_mask(S, extra_boxes) & inside & (v > thr - 15) & (s < 110)
    core_img = Image.fromarray((core * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))
    core_np = np.asarray(core_img) > 0
    area = max(1.0, float(inside.sum()))
    # contrast-adaptive halo: a pale, blurry iris hides its reflection halo in a few brightness units,
    # a crisp high-contrast iris would swallow bright fibres with the same rule
    rest = ring & ~core_np
    sd = float(v[rest].std()) if rest.any() else 30.0
    halo_thr = med_v + float(np.clip(0.5 * sd, 10.0, 28.0))
    near_px = int(S * (0.05 if sd < 40 else 0.03)) | 1
    # _grow_mask is pixel-identical to PIL MaxFilter on a mask (checked on 84 random masks, borders included),
    # and a 39 px window at 768 costs 0.1 s instead of 1.4 s
    near = _grow_mask(core_np, near_px)
    halo = near & (dist < r_px * 0.97) & (v > halo_thr) & (s < 120)
    m = core_np | halo
    if m.sum() / area > 0.25:           # a real reflection never covers a quarter of the iris: halo grew into bright fibres
        m = core_np                     # fall back to the eroded core, never to an empty mask: discarding it
                                        # would leave the very worst glare untouched in the artwork
    return core_np, m, area

# glare_extent: the whole glint for the fill, not only its bright core. glare_mask looks for the halo only inside a
# square window round the core, so a reflection that reaches further kept a straight-cut remnant (05: a bright
# rectangle under the mask), and the pale disc or ring round a round glint stayed as an outline (09, live 2026-09-26);
# the same window swallowed bright iris next to a glint (09's lower rim: yellow patches filled grey, in blocks).
GLARE_EXT_SMOOTH = 0.002         # the photo is read low-passed this much (share of the side): single fibres out
GLARE_EXT_REF = (0.02, 5.0, 10.0)   # the iris level: radius bins (iris radii), angle bins and angular sigma (degrees)
GLARE_EXT_REF_MIN = 20.0         # ...near in angle where this many pixels support it, else the whole ring at that radius
GLARE_EXT_E = (0.10, 0.24)       # a pixel is glare when its lift passes the clean iris' 90th percentile, clamped here
GLARE_EXT_REACH = (3.0, 0.006, 0.30)   # a glint reaches at most 3 x its core radius + 0.006 of the side, <= 0.30 r
GLARE_EXT_SECTORS = 24           # the profile is read per sector round the core's centre...
GLARE_EXT_GAP = 2                # ...and ends where this many layers in a row are no longer mostly glare
GLARE_EXT_MARGIN = 2             # the shoulder: layers taken past the last glare layer
GLARE_EXT_RIM = 0.97             # nothing past this radius (as glare_mask's halo)
GLARE_EXT_SIDE = 512             # the iris level is read on a copy at most this size


def _polar_tone(arr, w, R, step=None, rmax=1.02):
    """Per pixel of arr (S x S x 3 float): the mean colour of the pixels with weight w at the same radius about the
    frame centre (bins of step[0] iris radii of R px), near in angle (step[1]-degree bins, a Gaussian of step[2] degrees
    round the circle, radius bins mixed 1-2-1). Where fewer than GLARE_EXT_REF_MIN pixels support it, it moves to the
    whole ring's mean at that radius; a radius with no weight at all takes its neighbours'. float32 S x S x 3."""
    step = step or GLARE_EXT_REF
    S = arr.shape[0]
    ax = (np.arange(S) - S / 2 + 0.5) / R
    rho = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    ang = np.degrees(np.arctan2(ax[:, None], ax[None, :])) % 360.0
    nr, na = int(math.ceil(rmax / step[0])) + 1, int(round(360.0 / step[1]))
    fr = np.minimum(rho / step[0], nr - 1e-3)
    fa = ang / step[1]
    idx = (fr.astype(np.int32) * na + fa.astype(np.int32) % na).ravel()
    wv = np.asarray(w, np.float64).ravel()
    den = np.bincount(idx, wv, nr * na).reshape(nr, na)
    num = np.stack([np.bincount(idx, wv * arr[..., c].ravel(), nr * na).reshape(nr, na) for c in range(3)], -1)
    sb = step[2] / step[1]
    t = np.arange(-int(3 * sb), int(3 * sb) + 1)
    k = np.exp(-0.5 * (t / sb) ** 2); k /= k.sum()
    circ = lambda a: sum(kk * np.roll(a, int(o), axis=1) for o, kk in zip(t, k))
    def rad(a):
        p = np.concatenate([a[:1], a, a[-1:]], 0)
        return 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
    den_s, num_s = rad(circ(den)), rad(circ(num))
    ring_d, ring_n = rad(den.sum(1)), rad(num.sum(1))
    has = ring_d > 1.0
    ii = np.arange(nr)
    ring_v = np.stack([np.interp(ii, ii[has], ring_n[has, c] / ring_d[has]) if has.any() else np.zeros(nr)
                       for c in range(3)], -1)
    sup = np.clip(den_s / GLARE_EXT_REF_MIN, 0.0, 1.0)[..., None]
    val = sup * num_s / np.maximum(den_s, 1e-6)[..., None] + (1.0 - sup) * ring_v[:, None, :]
    del den, num, den_s, num_s
    gr = np.clip(rho / step[0] - 0.5, 0.0, nr - 1.0)
    ga = fa - 0.5
    r0 = np.minimum(gr.astype(np.int32), nr - 2); tr = (gr - r0)[..., None]
    a0f = np.floor(ga); ta = (ga - a0f)[..., None]
    a0 = a0f.astype(np.int32) % na; a1 = (a0 + 1) % na
    out = ((1 - tr) * ((1 - ta) * val[r0, a0] + ta * val[r0, a1])
           + tr * ((1 - ta) * val[r0 + 1, a0] + ta * val[r0 + 1, a1]))
    return out.astype(np.float32)


def _glare_lift(sm, tone):
    """How far each pixel of sm (the low-passed photo, float RGB) is lifted towards white light from tone (the iris
    level there, float RGB), 0..1: its luma's share of the way to white, but on a coloured iris no more than its
    colour is diluted (1 - the projection of its Cb/Cr on the tone's, as a share of the tone's, x 1.3 + 0.03; the tone
    counts as coloured from a chroma of 3 Cb/Cr units, fully from 9). A reflection adds light and washes the colour
    out; a bright fibre or a lit patch of the same hue keeps it (09's yellow lower iris)."""
    y, cb, cr = _ycc(sm)
    yt, cbt, crt = _ycc(tone)
    a_y = (y - yt) / np.maximum(255.0 - yt, 20.0)
    c2 = cbt * cbt + crt * crt
    a_c = np.clip(1.0 - (cb * cbt + cr * crt) / np.maximum(c2, 1e-3), 0.0, 1.0)
    wc = np.clip((np.sqrt(c2) - 3.0) / 6.0, 0.0, 1.0)
    return np.clip((1.0 - wc) * a_y + wc * np.minimum(a_y, 1.3 * a_c + 0.03), 0.0, 1.0).astype(np.float32)


def _components(m):
    """8-connected components of a boolean mask: (labels int32, 0 = none, count). Union-find over runs of pixels, one
    Python step per run, not per pixel."""
    parent = []
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    runs, prev = [], []
    rows = np.flatnonzero(m.any(1))
    last = -2
    for y in rows:
        d = np.diff(np.concatenate(([0], m[y].astype(np.int8), [0])))
        st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        if y != last + 1: prev = []
        cur = []
        for x0, x1 in zip(st.tolist(), en.tolist()):
            rid = len(parent); parent.append(rid)
            for px0, px1, pid in prev:
                if px0 <= x1 and px1 >= x0:
                    a, b = find(rid), find(pid)
                    if a != b: parent[max(a, b)] = min(a, b)
            cur.append((x0, x1, rid)); runs.append((y, x0, x1, rid))
        prev, last = cur, y
    lab = np.zeros(m.shape, np.int32)
    roots = {}
    for y, x0, x1, rid in runs:
        r = find(rid)
        lab[y, x0:x1] = roots.setdefault(r, len(roots) + 1)
    return lab, len(roots)


def _dilate8(m):
    """One step of 3 x 3 dilation of a boolean array (edges not wrapped)."""
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]
    p = o.copy()
    p[:, 1:] |= o[:, :-1]; p[:, :-1] |= o[:, 1:]
    return p


def _dilate4(m):
    """One step of cross-shaped dilation of a boolean array."""
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


def glare_extent(crop, r_px, extra_boxes=None, pupil_px=0.0, avoid=None, debug=None, parts=None):
    """The whole glint, for the fill: glare_mask's core grown out along its own radial profile until the photo is back
    at the iris level, instead of a halo searched only inside a square window. Returns (hard uint8, feathered float,
    pct) as glare_mask does (its final 9 px dilation and 5 px feather), and never less than glare_mask's mask.
    The iris level at each pixel: the clean iris at the same radius, near in angle (_polar_tone on a GLARE_EXT_SIDE copy;
    clean = outside every core's reach zone and glare_mask's mask, `avoid` (an eyelid), the pupil (pupil_px x 1.08 +
    0.02 r) and the black past the photo; read twice, the second time without what the first found lifted), so across a
    glint it comes from the iris on both sides of it at that radius. A pixel's lift (_glare_lift) is its share of the way
    to white light, and on a coloured iris no more than its colour is washed out: bright fibres and lit patches of the
    iris' own hue do not count. A pixel is lifted past the clean iris' 90th percentile, clamped to GLARE_EXT_E. Each core
    (8-connected) then grows in layers (alternate 3 x 3 and cross dilations: about round); per GLARE_EXT_SECTORS sector
    round its centre the layers are taken while most of their pixels are lifted, through at most GLARE_EXT_GAP - 1
    layers of dip, plus GLARE_EXT_MARGIN layers of shoulder; a sector's reach is the median of it and its two neighbours
    and never past GLARE_EXT_REACH, nor past GLARE_EXT_RIM. Over a quarter of the iris, glare_mask's own mask instead (its
    rule). No core: glare_mask's result exactly. parts: _glare_core_halo's result for these arguments, when known."""
    S = crop.size[0]
    core, m0, area = parts or _glare_core_halo(crop, r_px, extra_boxes)
    if not core.any():
        return glare_mask(crop, r_px, extra_boxes, parts=(core, m0, area))
    arr = np.asarray(crop.convert("RGB"), np.float32)
    sm = np.asarray(crop.convert("RGB").filter(ImageFilter.GaussianBlur(max(1.0, GLARE_EXT_SMOOTH * S))), np.float32)
    ax = (np.arange(S) - S / 2 + 0.5) / float(r_px)
    rho = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    keep = (pupil_px or 0.0) / float(r_px) * 1.08 + 0.02
    iris = (rho > keep) & (rho < GLARE_EXT_RIM) & (arr.sum(-1) > 12.0)
    # every core's zone: its layers out to its reach cap (alternate 3 x 3 and cross dilations: about round)
    lab, n = _components(core)
    zone = _grow_mask(m0, 9)
    comps = []
    for c in range(1, n + 1):
        ys, xs = np.nonzero(lab == c)
        K = int(min(GLARE_EXT_REACH[2] * r_px, GLARE_EXT_REACH[0] * math.sqrt(ys.size / math.pi)
                    + GLARE_EXT_REACH[1] * S))
        if K < 1: continue
        y0, y1 = max(0, ys.min() - K - 1), min(S, ys.max() + K + 2)
        x0, x1 = max(0, xs.min() - K - 1), min(S, xs.max() + K + 2)
        cur = lab[y0:y1, x0:x1] == c
        layer = np.full(cur.shape, K + 1, np.int16)
        layer[cur] = 0
        for k in range(1, K + 1):
            nxt = _dilate8(cur) if k % 2 else _dilate4(cur)
            layer[nxt & ~cur] = k
            cur = nxt
        zone[y0:y1, x0:x1] |= cur
        comps.append((c, ys, xs, K, (y0, y1, x0, x1), layer))
    # the iris level: the clean iris at the same radius, near in angle, read outside every zone (so across a zone it
    # comes from both its flanks), then again without what that first reading found lifted
    ref = iris & ~zone
    if avoid is not None and np.any(avoid):
        ref &= ~(np.asarray(avoid) > 0)
    thr = GLARE_EXT_E[1]
    nw = min(S, GLARE_EXT_SIDE)                    # the level is smooth: read on a copy this size, drawn back at S
    shrink = lambda p: np.asarray(Image.fromarray(np.ascontiguousarray(p, np.float32)).resize((nw, nw), Image.BOX),
                                  np.float32)
    grow = lambda p: np.asarray(Image.fromarray(p).resize((S, S), Image.BILINEAR), np.float32)
    smn = np.stack([shrink(sm[..., c]) for c in range(3)], -1)
    for _ in range(2):
        tn = _polar_tone(smn, shrink(ref), float(r_px) * nw / S)
        tone = np.stack([grow(tn[..., c]) for c in range(3)], -1) if nw != S else tn
        lift = _glare_lift(sm, tone)
        ring = ref & (rho < 0.93)
        thr = float(np.clip(np.percentile(lift[ring], 90) if ring.sum() > 500 else GLARE_EXT_E[1], *GLARE_EXT_E))
        ref = ref & (lift < thr)
    hot = lift > thr
    m = core.copy()
    reach_log = []
    ns = GLARE_EXT_SECTORS
    for c, ys, xs, K, (y0, y1, x0, x1), layer in comps:
        ok = iris[y0:y1, x0:x1] & (layer >= 1) & (layer <= K)
        cy, cx = float(ys.mean()) - y0, float(xs.mean()) - x0
        gy, gx = np.mgrid[0:y1 - y0, 0:x1 - x0]
        fa = (np.degrees(np.arctan2(gy - cy, gx - cx)) % 360.0) / (360.0 / ns)
        sec = fa.astype(np.int32) % ns
        ix = (sec * (K + 1) + layer.clip(0, K)).ravel()
        okr = ok.ravel()
        cnt = np.bincount(ix[okr], minlength=ns * (K + 1)).reshape(ns, K + 1)
        hit = np.bincount(ix[okr], hot[y0:y1, x0:x1].ravel()[okr].astype(np.float64),
                          minlength=ns * (K + 1)).reshape(ns, K + 1)
        reach = np.zeros(ns)
        for s_ in range(ns):
            lastk, miss = 0, 0
            for k in range(1, K + 1):
                if cnt[s_, k] == 0: break
                if hit[s_, k] >= 0.5 * cnt[s_, k]:
                    lastk, miss = k, 0
                else:
                    miss += 1
                    if miss >= GLARE_EXT_GAP: break
            reach[s_] = lastk
        reach = np.median(np.stack([np.roll(reach, 1), reach, np.roll(reach, -1)]), 0)
        reach = np.where(reach > 0, np.minimum(reach + GLARE_EXT_MARGIN, K), 0.0)
        # the reach between sector centres, linear in angle
        fa = fa - 0.5
        a0 = np.floor(fa).astype(np.int32) % ns
        ta = fa - np.floor(fa)
        rr = (1 - ta) * reach[a0] + ta * reach[(a0 + 1) % ns]
        m[y0:y1, x0:x1] |= ok & (layer <= rr)
        reach_log.append((c, int(ys.size), K, [int(v) for v in reach]))
    m &= rho < GLARE_EXT_RIM
    m |= m0                             # never less than glare_mask: its halo, lashes and lid-margin glints stay
    if m.sum() / area > 0.25:
        m = m0
    if debug is not None:
        debug.update(dict(tone=tone, lift=lift, thr=thr, hot=hot, m0=m0, core=core, m=m, reach=reach_log,
                          ref=ref, zone=zone))
    mi = Image.fromarray((_grow_mask(m, 9) * 255).astype(np.uint8))
    hard = np.asarray(mi)
    feather = np.asarray(mi.filter(ImageFilter.GaussianBlur(5))).astype(np.float32) / 255.0
    pct = 100.0 * float((hard > 0).sum()) / area
    return hard, feather, pct

ROTATION_DONORS = (24, -24, 48, -48, 78, -78, 110, -110)
DONOR_SOFT = 0.03            # eyelid fill only (mirror_prefill with extra donors): donor fade-out ramp, share of the side

BOX_LANE_BYTES = 1 << 21     # float64 scratch per block of rows in _box1 along the rows (2 MB)
BOX_COLUMNS = 64             # columns per block in _box1 down the columns: keeps the block in cache

def _box1(a, r, ax):
    """Running mean of width 2r+1 along one axis of a 2-D plane, reflect-padded, via a float64 cumulative sum.

    Worked in blocks of lanes, so the float64 scratch is a couple of megabytes instead of two copies of the
    whole plane (at 4096 px the old version held ~0.5 GB and spent 0.5 s per call in np.take copies). Every
    lane is padded, summed and differenced in exactly the same order as before, so the result is bit-identical
    (checked on random planes, r = 0 .. n and 1-pixel planes included)."""
    n = a.shape[ax]
    r = int(min(r, max(n - 1, 1)))
    k = 2 * r + 1
    out = np.empty(a.shape, np.float32)
    if ax == 1:
        step = max(1, BOX_LANE_BYTES // (8 * (n + k)))
        buf = np.empty((min(step, a.shape[0]), n + k), np.float64)
        cs = np.empty_like(buf)
        for l0 in range(0, a.shape[0], step):
            l1 = min(a.shape[0], l0 + step)
            b, c, blk = buf[:l1 - l0], cs[:l1 - l0], a[l0:l1]
            b[:, 0] = 0.0
            b[:, 1:r + 1] = blk[:, :r][:, ::-1]
            b[:, r + 1:r + 1 + n] = blk
            b[:, r + 1 + n:] = blk[:, ::-1][:, :r]
            np.cumsum(b, axis=1, out=c)
            np.subtract(c[:, 2 * r + 1:2 * r + 1 + n], c[:, 0:n], out=b[:, :n])
            b[:, :n] /= k
            out[l0:l1] = b[:, :n]
    else:
        m = a.shape[1]
        buf = np.empty((n + k, min(BOX_COLUMNS, max(m, 1))), np.float64)
        cs = np.empty_like(buf)
        for c0 in range(0, m, BOX_COLUMNS):
            c1 = min(m, c0 + BOX_COLUMNS)
            b, c, blk = buf[:, :c1 - c0], cs[:, :c1 - c0], a[:, c0:c1]
            b[0] = 0.0
            b[1:r + 1] = blk[:r][::-1]
            b[r + 1:r + 1 + n] = blk
            b[r + 1 + n:] = blk[::-1][:r]
            np.cumsum(b, axis=0, out=c)
            np.subtract(c[2 * r + 1:2 * r + 1 + n], c[0:n], out=b[:n])
            b[:n] /= k
            out[:, c0:c1] = b[:n]
    return out


def _blur_f(plane, rad):
    """Gaussian-equivalent blur that stays in floating point. PIL cannot blur a float plane, and a weight map
    quantised to 256 steps divides badly, so three box passes stand in for the Gaussian."""
    a = plane.astype(np.float32)
    r = max(1, int(round(rad)))
    for _ in range(3):
        a = _box1(_box1(a, r, 0), r, 1)
    return a


def _rotation_donors(crop, m_img, ones, degrees):
    """(summed donor pixels x weight, summed weight) over rotations of the crop about its centre. A donor pixel's
    weight is 0 where the rotated mask covers it (it is glare or lid itself) or where the frame corner swung in."""
    cands, weights = [], []
    for deg in degrees:
        rot = np.asarray(crop.rotate(deg, resample=Image.BICUBIC)).astype(np.float32)
        rot_m = np.asarray(m_img.rotate(deg, resample=Image.BICUBIC)).astype(np.float32) / 255.0
        # rotation swings the frame corners in; those pixels are not iris and must not donate
        inside = np.asarray(ones.rotate(deg, resample=Image.BICUBIC)).astype(np.float32) / 255.0
        cands.append(rot)
        weights.append(np.clip(inside, 0, 1) * (1.0 - np.clip(rot_m, 0, 1)))
    C = np.stack(cands, 0)
    W = np.stack(weights, 0)[..., None]
    return (C * W).sum(0), W.sum(0)


def _ring_tone(arr, w, S):
    """Per radius (bins of 1% of the side, from the frame centre): the mean colour of the pixels with weight w that
    are not the black outside the disk, drawn back as an S x S x 3 image. Empty bins take their neighbours'."""
    ax = (np.arange(S) - S / 2 + 0.5) ** 2
    k = (np.sqrt(ax[None, :] + ax[:, None]) / max(1.0, 0.01 * S)).astype(np.int32)
    wt = (w * (arr.sum(-1) > 12.0)).ravel()
    nb = int(k.max()) + 1
    den = np.bincount(k.ravel(), wt, nb)
    has = den > 1.0
    out = np.empty((S, S, 3), np.float32)
    idx = np.arange(nb)
    for c in range(3):
        num = np.bincount(k.ravel(), arr[..., c].ravel() * wt, nb)
        prof = np.interp(idx, idx[has], num[has] / den[has]) if has.any() else np.zeros(nb)
        out[..., c] = prof[k]
    return out


def mirror_prefill(crop, feather, extra=()):
    """Fill the reflection from the same radius at a nearby angle.

    An iris is organised radially: brightness, colour and pigment change with distance from the pupil and stay
    comparatively steady around it. The earlier version donated from the point-mirrored side - same radius, opposite
    angle - so an eye with a darker sector across from the highlight got that darkness stamped exactly where the
    highlight had been. Rotating about the pupil centre keeps the radius exact while staying near in angle, and
    several offsets are averaged so a donor that is itself under glare simply does not vote.
    extra: further rotations, used only where every ROTATION_DONORS donor is itself masked (an eyelid can cover
    150 degrees of the rim, and there the fallback below would fill the lid with a blur of the lid); with them, the
    tone of pixels far from any clean one is matched to the clean iris at the same radius (_ring_tone), black
    pixels (outside the photo, where the client's square ran past its edge) never donate, and the donor set changes
    gradually: each donor fades out over DONOR_SOFT round the hole and the far donors join as the near ones' support
    fades (hard switches drew straight seams across a large lid fill, 26: seam step 17.1 -> 12.5, r3/softfill.py).
    Empty, the result is exactly the glare-only fill."""
    arr = np.asarray(crop).astype(np.float32)
    S = crop.size[0]
    a = np.clip(feather, 0.0, 1.0)[..., None]
    if extra:
        f = np.clip(feather, 0, 1).astype(np.float32)
        f = np.maximum(f, np.clip(2.0 * _blur_f(f, DONOR_SOFT * S / 2.0), 0.0, 1.0))   # only ever lowers a weight
        m_img = Image.fromarray((f * 255).astype(np.uint8))
        ones = Image.fromarray(np.where(arr.sum(-1) > 12.0, 255, 0).astype(np.uint8))
        del f
    else:
        m_img = Image.fromarray((np.clip(feather, 0, 1) * 255).astype(np.uint8))
        ones = Image.fromarray(np.full((S, S), 255, np.uint8))

    num, tot = _rotation_donors(crop, m_img, ones, ROTATION_DONORS)
    if extra:
        num2, tot2 = _rotation_donors(crop, m_img, ones, tuple(extra))
        wf = np.clip((0.7 - tot) / 0.7, 0.0, 1.0)
        num = num + num2 * wf
        tot = tot + tot2 * wf
        del num2, tot2, wf
    src = num / np.maximum(tot, 1e-3)
    del num
    blur = np.asarray(crop.filter(ImageFilter.GaussianBlur(S * 0.03))).astype(np.float32)
    src = np.where(tot < 0.35, blur, src)          # nowhere clean to borrow from

    # Match the donor to the local tone of the ring it lands in. The reference has to be measured from the
    # glare-free pixels only: blurring the original would fold the reflection's own brightness into the target
    # and pull the fill towards the very highlight being removed.
    rad = S * 0.05
    w = np.clip(1.0 - np.clip(feather, 0, 1), 0.0, 1.0)
    wb = _blur_f(w, rad)
    ok = wb > 0.02
    if extra:
        # An eyelid leaves pixels far from any clean one, where the old rule kept the donor's own tone: under an
        # upper lid that is often the lit lower iris from the far side, and it showed as a pale blob in the fill.
        # There the target is the mean tone of the clean iris at the same radius, blended in as local support fades.
        ring = _ring_tone(arr, w, S)
        t = np.clip(wb / 0.25, 0.0, 1.0)
        base_lo = np.stack([t * (_blur_f(arr[..., c] * w, rad) / np.maximum(wb, 1e-3)) + (1.0 - t) * ring[..., c]
                            for c in range(3)], -1)
        del ring, t
    else:
        base_lo = np.stack([np.where(ok, _blur_f(arr[..., c] * w, rad) / np.maximum(wb, 1e-3),
                                     _blur_f(src[..., c], rad)) for c in range(3)], -1)
    src_lo = np.stack([_blur_f(src[..., c], rad) for c in range(3)], -1)
    src = src + (base_lo - src_lo)
    return Image.fromarray(np.clip(arr * (1 - a) + src * a, 0, 255).astype(np.uint8))

# glare_fill: the fill the reflection holes get when the model's reply is thrown out (patch_guard) or the call fails,
# and what the model is given. mirror_prefill alone averaged 8 donors, so the hole came out smooth (the render painted
# 09's glint as a pale cream blob), matched its tone to a blur of everything round it (the pupil's dark and the
# reflection's own grey halo included: 09's grey disc) and kept the donors' own colour below that blur (13 grey-violet
# from the lashes' shade, 30 blue-grey from the limbus; wave-l/nodeglare), with no same-radius colour match.
GLARE_FILL_TONE = 0.015          # the donors keep their own tone only below this scale (share of the side)
GLARE_FILL_RING = (0.02, 5.0, 45.0)  # the same-radius tone: radius bins (iris radii), angle bins, angular Gaussian (deg)
GLARE_FILL_SCALES = (0.01, 0.02, 0.04, 0.08, 0.16)   # _local_tone's blurs (share of the side), fine to coarse
GLARE_FILL_SIDE = 256            # ...worked on a copy this size
GLARE_FILL_OUTLIER = 1.5         # _glare_prefill: a donor this many spreads off the donors' mean (or darker than their
                                 # median by this many robust spreads) at a pixel fades out
GLARE_FILL_OUTLIER_MIN = 10.0    # ...but never for less than this many grey levels
GLARE_FILL_LINE = (3.0, 4.0)     # a pixel whose detail (_fine_z) passes the first number of spreads donates less to
                                 # the fill, nothing from the second; read at LID_DETAIL_SPLIT and at...
GLARE_FILL_LINE_SPLIT = 0.012    # ...this share of the side (22's wide dark strokes by the upper limbus drew an X)
GLARE_FILL_LINE_SOFT = 0.004     # those drops blurred by this share of the side: cut hard, a drop switched the donor
                                 # mix along its outline (hard-edged patches, specks and a thin double line by the rim on
                                 # the shifted cuts sC_05, sC_09, sA_19, sC_08 and on 03). Not grown first: grown, the
                                 # drops covered twice the iris and left dark blots and a sharper seam (sA_26, sA_09)
GLARE_FILL_DROP = (2.0, 3.0)     # the same for the fibre band, at LID_DETAIL_SPLIT: a lash, a lid margin, a speck of
                                 # light (22's lashes and lower lid margin were copied as dark strokes, a curved seam)
GLARE_FILL_CLIP = 1.5            # the fibre band's soft clip (spreads; the lid's LID_DETAIL_CLIP is 2.5): a lash lying at
                                 # that radius elsewhere is copied faint, the fibres as they are (22, sample_blue)


def _local_tone(arr, w, n=None, scales=None):
    """Values carried into the holes: normalised blurs of arr (S x S x 3 float, any sign) weighted by w (0..1), from
    the finest scale where it has support (a blur's weight over 0.3) to the coarsest, so a hole's edge takes the iris
    right beside it and a wide hole's middle the iris further round. Worked at n px; float32 S x S x 3."""
    S = arr.shape[0]
    n = min(S, n or GLARE_FILL_SIDE)
    small = lambda p: np.asarray(Image.fromarray(np.ascontiguousarray(p, np.float32)).resize((n, n), Image.BOX),
                                 np.float32)
    ws = small(w)
    a = [small(arr[..., c]) for c in range(3)]
    out = None
    for sc in sorted(scales or GLARE_FILL_SCALES, reverse=True):
        rad = max(1.0, sc * n)
        wb = _blur_f(ws, rad)
        nc = np.stack([_blur_f(p * ws, rad) for p in a], -1) / np.maximum(wb, 1e-4)[..., None]
        if out is None:
            out = nc
        else:
            t = np.clip(wb / 0.3, 0.0, 1.0)[..., None]
            out = t * nc + (1.0 - t) * out
    return np.stack([np.asarray(Image.fromarray(out[..., c]).resize((S, S), Image.BILINEAR), np.float32)
                     for c in range(3)], -1)


def _glare_prefill(crop, feather, tone, tone_rad, r_px=None, pupil_rho=None, hole=None, keep=None):
    """mirror_prefill(crop, feather, LID_EXTRA_DONORS) with its tone target given (tone, S x S x 3 float, matched from
    tone_rad of the side up instead of from 0.05 of it), worked only inside the holes' bounding box (the donors
    rotated with _rotate_box): the same donors, weights and fall-back, at a fraction of the cost for a small hole, except
    that a donor also fades out before the black past the photo inside the iris circle of radius r_px (outside the
    pupil, pupil_rho x 1.08 + 0.02 iris radii: a dark pupil is not the photo's edge). hole (0..1, default feather):
    what does not donate when it is more than the part filled here (the glint lying under a lid); keep (0..1, optional):
    each pixel's weight as a donor. Returns the photo with the fill itself over the holes' whole bounding box, NOT
    blended: glare_fill blends once (blended here as well, the photo and its glint kept 1 - a^2 of the soft edge instead
    of 1 - a), and the fibre band's low-pass (_lid_detail) reads fill on both sides of the feather's last pixel, not the
    glint lying under a lid there (06: a pale arc along the lid's edge)."""
    arr = np.asarray(crop.convert("RGB"), np.float32)
    S = arr.shape[0]
    f = np.clip(np.asarray(feather, np.float32), 0.0, 1.0)
    ys, xs = np.nonzero(f > 0)
    if ys.size == 0:
        return crop.convert("RGB")
    rad = max(1.0, S * tone_rad)
    mg = int(4 * rad) + 4
    box = (max(0, int(xs.min()) - mg), max(0, int(ys.min()) - mg), min(S, int(xs.max()) + 1 + mg),
           min(S, int(ys.max()) + 1 + mg))
    h = f if hole is None else np.maximum(f, np.clip(np.asarray(hole, np.float32), 0.0, 1.0))
    fw = np.maximum(h, np.clip(2.0 * _blur_f(h, DONOR_SOFT * S / 2.0), 0.0, 1.0))
    del h
    m_img = Image.fromarray((fw * 255).astype(np.uint8))
    # the black past the photo (a square cut beyond the photo's edge) does not donate, and a donor fades out over
    # DONOR_SOFT before it: rotated, that edge's hard cut drew straight seams across a large hole (22)
    lit = arr.sum(-1) > 12.0
    ax = (np.arange(S) - S / 2 + 0.5) / float(r_px or S * iris_radius_frac())
    rho2 = ax[None, :] ** 2 + ax[:, None] ** 2
    past = ~lit & (rho2 < 1.0) & (rho2 > ((pupil_rho or 0.0) * 1.08 + 0.02) ** 2)
    fade = np.clip(2.0 * _blur_f(past.astype(np.float32), DONOR_SOFT * S / 2.0), 0.0, 1.0) if past.any() else 0.0
    ow = np.where(lit, 1.0 - fade, 0.0)
    if keep is not None:
        ow = ow * np.clip(keep, 0.0, 1.0)
    ones = Image.fromarray((ow * 255).astype(np.uint8))
    del ow
    del lit, past, fade, rho2
    src_im = crop.convert("RGB")
    def donors(degrees):
        cs, ws = [], []
        for deg in degrees:
            cs.append(np.asarray(_rotate_box(src_im, deg, box, Image.BICUBIC), np.float32))
            rot_m = np.asarray(_rotate_box(m_img, deg, box, Image.BICUBIC), np.float32) / 255.0
            inside = np.asarray(_rotate_box(ones, deg, box, Image.BICUBIC), np.float32) / 255.0
            ws.append(np.clip(inside, 0, 1) * (1.0 - np.clip(rot_m, 0, 1)))
        return cs, ws
    cs, ws = donors(ROTATION_DONORS)
    cs2, ws2 = donors(LID_EXTRA_DONORS)
    tot = sum(ws)
    wf = np.clip((0.7 - tot) / 0.7, 0.0, 1.0)
    cs, ws = cs + cs2, ws + [w * wf for w in ws2]
    del cs2, ws2, wf
    # a donor far off the others at a pixel (a lash, a crypt edge, a speck lying at that radius elsewhere) does not
    # vote there: dropped past GLARE_FILL_OUTLIER x the donors' spread in luma (at least GLARE_FILL_OUTLIER_MIN); and
    # a donor DARKER than the donors' weighted median by that many robust spreads (median absolute deviation) fades
    # as well: where several donors sit on lashes they pull the mean and the spread and stay in. Darker only: fading
    # lighter donors too left a dark majority's spots as blotches (09 with the cut shifted)
    tot = sum(ws)
    mean = sum(c * w[..., None] for c, w in zip(cs, ws)) / np.maximum(tot, 1e-3)[..., None]
    ym = mean @ _W_LUM
    dv = [np.abs(c @ _W_LUM - ym) for c in cs]
    sd = np.sqrt(sum(w * d * d for w, d in zip(ws, dv)) / np.maximum(tot, 1e-3))
    lim = np.maximum(GLARE_FILL_OUTLIER * sd, GLARE_FILL_OUTLIER_MIN)
    Y = np.stack([c @ _W_LUM for c in cs], 0)
    Wt = np.stack(ws, 0)
    med = np.empty(Y.shape[1:], np.float32)
    mad = np.empty(Y.shape[1:], np.float32)
    for r0 in range(0, Y.shape[1], 64):         # in bands of rows: the sort's index arrays stay small
        yb, wb = Y[:, r0:r0 + 64], Wt[:, r0:r0 + 64]
        half = 0.5 * wb.sum(0)[None]
        def wmedian(V):
            o = np.argsort(V, 0)
            i = np.minimum((np.cumsum(np.take_along_axis(wb, o, 0), 0) < half).sum(0), V.shape[0] - 1)
            return np.take_along_axis(np.take_along_axis(V, o, 0), i[None], 0)[0]
        med[r0:r0 + 64] = wmedian(yb)
        mad[r0:r0 + 64] = wmedian(np.abs(yb - med[None, r0:r0 + 64]))
    del Wt
    lim_m = np.maximum(GLARE_FILL_OUTLIER * 1.4826 * mad, GLARE_FILL_OUTLIER_MIN)
    del mad
    # faded out between lim and 2 lim, and the fade softened over a few pixels: a hard per-pixel cut switched donors
    # along sharp lines (22)
    ws = [w * np.clip(_blur_f(np.clip(2.0 - d / lim, 0.0, 1.0)
                              * np.clip(2.0 - np.maximum(med - y, 0.0) / lim_m, 0.0, 1.0), 2.0), 0.0, 1.0)
          for w, d, y in zip(ws, dv, Y)]
    del mean, ym, dv, sd, lim, Y, med, lim_m
    tot = sum(ws)
    num = sum(c * w[..., None] for c, w in zip(cs, ws))
    tot = tot[..., None]
    del cs, ws
    src = num / np.maximum(tot, 1e-3)
    blur = np.asarray(src_im.filter(ImageFilter.GaussianBlur(S * 0.03)).crop(box), np.float32)
    src = np.where(tot < 0.35, blur, src)          # nowhere clean to borrow from
    x0, y0, x1, y1 = box
    base_lo = np.stack([_blur_f(tone[y0:y1, x0:x1, c], rad) for c in range(3)], -1)
    src_lo = np.stack([_blur_f(src[..., c], rad) for c in range(3)], -1)
    src = src + (base_lo - src_lo)
    out = arr.copy()
    out[y0:y1, x0:x1] = src
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def _fine_z(arr, clean, R, split=None):
    """Per pixel of arr (S x S x 3 float): the largest, over its 3 x 3 neighbourhood, of its luma detail below split
    (default LID_DETAIL_SPLIT) of the side, in spreads of the clean iris' (clean, bool) at its radius (median absolute
    detail per 0.02 R, as a Gaussian sigma), as _lid_detail reads them. Lashes, a lid margin and specks of light read
    high, fibres low; 0 off the clean iris. None when too little clean iris is left."""
    S = arr.shape[0]
    if clean.sum() < 500:
        return None
    cw = clean.astype(np.float32)
    sp = max(1.0, (split or LID_DETAIL_SPLIT) * S)
    lum = arr @ _W_LUM
    hy = np.abs(lum - _blur_f(lum * cw, sp) / np.maximum(_blur_f(cw, sp), 1e-3)) * cw
    del lum
    ax = (np.arange(S) - S / 2 + 0.5) / float(R)
    nb = int(1.02 / 0.02) + 1
    rb = np.minimum((np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2) / 0.02).astype(np.int32), nb - 1)
    b, v = rb[clean], hy[clean]
    o = np.lexsort((v, b)); b, v = b[o], v[o]
    lo, hi = np.searchsorted(b, np.arange(nb)), np.searchsorted(b, np.arange(nb), "right")
    med = np.array([v[(l + h) // 2] if h - l >= 50 else np.nan for l, h in zip(lo, hi)])
    del b, v, o
    if not np.isfinite(med).any():
        return None
    ii = np.arange(nb)
    med = np.interp(ii, ii[np.isfinite(med)], med[np.isfinite(med)])
    z = hy / np.maximum(1.4826 * med, 0.5)[rb]
    del hy, rb
    zm = z.copy()
    zm[1:] = np.maximum(zm[1:], z[:-1]); zm[:-1] = np.maximum(zm[:-1], z[1:])
    z = zm.copy()
    z[:, 1:] = np.maximum(z[:, 1:], zm[:, :-1]); z[:, :-1] = np.maximum(z[:, :-1], zm[:, 1:])
    return z


def glare_fill(crop, feather, hard, r_px, pupil_rho=None, avoid=None, base=None, hole=None):
    """The reflection holes (feather 0..1, hard their mask) filled the way an eyelid is: mirror_prefill's donors with
    the far ones (LID_EXTRA_DONORS: soft donor switches, no straight seam across a large hole; every donor at the same
    radius), their tone from GLARE_FILL_TONE of the side up matched to a target, then the fibre band from single donors
    (_lid_detail, the holes as its 'lid', soft-clipped at GLARE_FILL_CLIP). The target is the clean iris' tone at the
    same radius (_polar_tone, the lid path's same-radius match, weighted to the angles near the hole: GLARE_FILL_RING)
    plus the photo's own departure from it carried in from round the hole (_local_tone of photo minus that): a
    collarette or a darker limbus keeps its ring through the hole (the sample eyes' orange collarette, 30's dark limbus),
    and a hole in shade stays in shade instead of taking the ring's colour as a blob (06, 13). The whole ring's median
    instead drew 22's dark band at 0.7 r (lashes over the far side) as a dark arc through the hole (wave-m look/fv_*).
    Lines (_fine_z past GLARE_FILL_LINE / GLARE_FILL_DROP: lashes, a lid margin no rule saw, specks of light) donate
    less or nothing to the fill (the drops softened: GLARE_FILL_LINE_SOFT) and its fibre band, and a donor much darker
    than the others' median fades out.
    Clean iris: out of the holes, the pupil (pupil_rho x 1.08 + 0.02 iris radii), `avoid` (an eyelid) and the black past
    the photo, and `hole` (0..1, default the feather: deglare's lid path passes the reflections and the lid together,
    so the glint lying under the lid neither donates nor counts as iris: it drew a pale grey band along the lid's edge,
    06). Returns base (default: the photo) with the fill blended in ONCE by the feather times the photo's disc:
    base x (1 - a) + fill x a (deglare's lid path passes its lid fill as base)."""
    S = crop.size[0]
    arr = np.asarray(crop.convert("RGB"), np.float32)
    ax = (np.arange(S) - S / 2 + 0.5) / float(r_px)
    rho = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    f = np.clip(np.asarray(feather, np.float32), 0.0, 1.0)
    hf = f if hole is None else np.maximum(f, np.clip(np.asarray(hole, np.float32), 0.0, 1.0))
    clean = (hf <= 0.02) & (arr.sum(-1) > 12.0) & (rho > (pupil_rho or 0.0) * 1.08 + 0.02) & (rho < 0.97)
    if avoid is not None and np.any(avoid):
        clean &= ~(np.asarray(avoid) > 0)
    w = clean.astype(np.float32)
    ring = _polar_tone(arr, w, float(r_px), step=GLARE_FILL_RING)
    tone = ring + _local_tone(arr - ring, w)
    del ring, w
    # lines (a lash, a lid margin no rule saw, a speck of light) donate less, or nothing: the clean iris here is only
    # 'not the holes, not a lid', and 22's lashes and lower lid margin were copied as dark strokes and a curved seam
    # (read out to the photo's edge: the rim band donates to the rim too)
    zc = (hf <= 0.02) & (arr.sum(-1) > 12.0) & (rho > (pupil_rho or 0.0) * 1.08 + 0.02) & (rho < 1.02)
    if avoid is not None and np.any(avoid):
        zc &= ~(np.asarray(avoid) > 0)
    z = _fine_z(arr, zc, float(r_px))
    z2 = _fine_z(arr, zc, float(r_px), split=GLARE_FILL_LINE_SPLIT)
    del zc
    ramp = lambda z_, lo_hi: None if z_ is None else np.clip((lo_hi[1] - z_) / (lo_hi[1] - lo_hi[0]), 0.0, 1.0)
    keep = ramp(z if z2 is None else (z2 if z is None else np.maximum(z, z2)), GLARE_FILL_LINE)
    del z2
    if keep is not None:
        # softened (GLARE_FILL_LINE_SOFT): cut hard, the drops switched the donor mix along their outlines (hard-edged
        # patches, specks and a double line by the rim wherever many donors drop, as on a shifted cut)
        keep = np.clip(_blur_f(keep, max(1.0, GLARE_FILL_LINE_SOFT * S)), 0.0, 1.0)
    filled = _glare_prefill(crop, f, tone, GLARE_FILL_TONE, r_px, pupil_rho, hole=hf, keep=keep)
    del keep, tone, hf
    try:
        fd = _lid_detail(crop, filled, hard, f, r_px, pupil_rho, glare_hard=avoid, clip=GLARE_FILL_CLIP,
                         donor_w=ramp(z, GLARE_FILL_DROP))
    except Exception:
        fd = None
    if fd is None:
        fd = np.asarray(filled, np.float32)
    # the fill goes in only as far as the photo's own disc (disk_alpha, as mask_disk cut it): past it the fill is not
    # faded as the photo is, and blended by the feather alone it drew a thin dark grey ring just outside the iris' edge
    # wherever a hole reaches the rim (own215120, sB_30, sA_sample_amber, 09h). Inside radius 0.965 nothing changes
    a = (f * disk_alpha(S, float(r_px)))[..., None]
    b = arr if base is None else np.asarray(base.convert("RGB"), np.float32)
    return Image.fromarray(np.clip(b * (1 - a) + fd * a, 0, 255).astype(np.uint8))

# ----------------------------------------------------------------------------- veil
# A wide, soft reflection of a window or the sky on the cornea: not a glint (glare_mask, glare_fill) but a low-contrast
# grey, blue or violet veil over a large part of the iris. The render painted it as blue-grey fibres and patches on warm
# eyes (14: the top half of an amber iris came out with blue patches; 27 violet, 11 lavender, 21 and 13 blue-grey), and
# chroma_lock kept that colour, because the deglared crop is its colour reference. A reflection ADDS light: in linear
# light the photo is the iris plus the reflection. veil_fix takes out the least light that explains the shift of a
# broad patch away from the iris colour of its own radius, and nothing else:
#   - the iris colour of each radius (_veil_ring_colour): the median of 10-degree cells round the circle, first of the
#     warmer half (a veil may cover half a ring), then of the cells that do not read as veil (VEIL_CELL), twice;
#   - per pixel of a low-passed copy (VEIL_SIDE, VEIL_BLUR): the most of that colour that fits under the pixel in all
#     three channels (k), and the rest, the minimal veil (one channel empty; on a warm iris red, so what goes is green
#     and blue light: never a colour from outside this iris);
#   - it counts where taking it out moves the colour far (VEIL_DAB: CIELAB a*b* distance, so a blue veil over a shaded,
#     dark part of the iris counts as much as it shows), where it is neutral to blue (VEIL_BLUE: a greener or redder
#     patch is the iris' own), inside the fibre ring (VEIL_RHO: the pupil and its edge stay out), and not where a
#     bright patch at the top or bottom rim is left (VEIL_LID: a lid's skin, lashes over it);
#   - only a broad patch is a veil: the largest connected area must reach VEIL_DETECT of the ring. Then every patch of
#     at least VEIL_COMP is taken, grown a little through its softer edge (VEIL_DAB_SOFT, VEIL_GROW);
#   - how much of it goes rises smoothly with the iris' warmth (VEIL_WARM_IRIS: on a blue or grey iris a veil is the
#     iris' own colour and does no harm) and with the largest patch's size (VEIL_DETECT), so a few per cent more or
#     less of either (the vision model's iris box moves a little from shot to shot) moves the result a little, never
#     all or nothing;
#   - at full size the smoothed veil is taken out, per channel never more than the pixel's own minimal veil (read on
#     the pixel and on its slightly blurred copy, the smaller), and a thin dark line keeps its light (VEIL_DARK): a
#     lash in front of the cornea is not under the veil and a mirrored lash is a gap in it. Taken out anyway, the
#     neighbours' veil left them dark red (21, 27, 13 on the first version: crimson lashes in the render).
# Measured (wave-v veil) on the 22 test photos with saved crops, the owner's four eyes and the two samples: found on
# 11, 13, 14, 21, 27, 28 (largest patch 0.12-0.27 of the ring); every other crop reads 0.043 or less (0.065 at most
# with the crop moved by 4 %) and is byte for byte the one before, as are the owner's eyes and both samples. Composed
# renders, 4-7 before and 4-6 after, the blue share (b* < 5) of the veil: 14 20.9 to 4.1 % (the blue patch at 12
# o'clock gone), 11 23.0 to 2.9, 21 32.9 to 2.4, 27 22.3 to 5.2, 13 8.8 to 4.6; 28's b* deficit against its radius
# -9.8 to -2.7. The rest of the iris keeps its lightness (no photo moved beyond the render's own spread); on 27 the
# lid-shaded top is painted as iris instead of violet, and the red lid above it more often as a scarlet rim. Lashes
# keep their colour (21: no crimson lashes). A synthetic veil added to clean crops: dE00 to the clean crop 9.0 before,
# 5.2 after (median, 46 found of 108; a weak or neutral one is mostly left alone).
VEIL_SIDE = 256                  # the veil is read on a copy this size (a veil is a broad, soft shape)
VEIL_BLUR = 0.010                # ...low-passed this much (share of the side): single fibres and specks out
VEIL_RING = (0.04, 36)           # the iris colour of each radius: bins this wide (iris radii), cells of 360/36 degrees
VEIL_WARM_START = 0.5            # its first pass takes the warmer half of a radius' cells
VEIL_CELL = 0.20                 # a cell whose minimal veil is this share of its radius' luminance, and neutral to blue,
VEIL_ITER = 2                    # is left out of the next pass, this many times
VEIL_WARM_IRIS = (0.30, 0.35)    # the iris' warmth, (R - B) / (R + G + B) in linear light, as the median of the
                                 # warmer half of 36 sectors round the core of the ring (a veil may cover the rest; the
                                 # median of all read 11 at 0.27-0.37 as its crop moved by 4 % and switched the fix off
                                 # on 2 of 7 cuts, this reads 0.38-0.42): the share of the veil taken out, none at or
                                 # below (then nothing is read further), all from. Veiled 11 14 13 21 27 28 read
                                 # 0.35-0.77 (14 0.35-0.36); 04 09 16 24 (hazel, green) 0.19-0.29, 04's hazy
                                 # overexposed shot with a bluish patch among them; the owner's eyes and both samples
                                 # -0.13 to 0.35 with no patch at all
VEIL_RHO = (0.03, 0.10, 0.88, 0.95)   # past the pupil (+ first, full from + second), to the rim (full to third, none past fourth)
VEIL_DAB = (10.0, 20.0)          # a*b* distance the minimal veil moves the colour: none at or below, full from
VEIL_DAB_SOFT = (6.0, 16.0)      # ...and for the softer edge of a found veil
VEIL_BLUE = (0.55, 0.85)         # the minimal veil's blue over its green (linear): none at or below, full from
VEIL_LID = ((50.0, 70.0), (0.70, 0.80), (1.15, 1.40))   # degrees from 12 and 6 o'clock (full within the first), radius,
                                 # and the iris left as a share of its radius' luminance: a bright patch there is a lid
VEIL_DETECT = (0.08, 0.12)       # the largest patch, as a share of the ring: below the first nothing is changed at
                                 # all, from the second the whole veil is taken out, in between that share of it
VEIL_SECTOR = (0.32, 0.42)       # a patch this large is more likely the iris' own colour sector (sectoral heterochromia, a
                                 # blue segment in a brown iris) than a reflection: the veils found so far reach 0.12-0.27
                                 # of the ring; from the first the amount fades out, none from the second
VEIL_COMP = 0.04                 # ...and every patch of at least this share is taken (a smaller one next to a
                                 # veil was a lid's lashes or a lower lid's wet rim: 29 and 21, wave-v truth test)
VEIL_GROW = 0.05                 # a patch grows through its softer edge at most this far (share of the side)
VEIL_WBLUR = 0.008               # the weight is blurred this much (share of the side)
VEIL_PIX_BLUR = 0.0015           # a pixel's own minimal veil is also read on the photo blurred this much (share of
                                 # the side); the smaller of the two is the most it loses
VEIL_DARK = (0.35, 0.70)         # a pixel's luminance as a share of its neighbourhood's (VEIL_DARK_BLUR): at or below
VEIL_DARK_BLUR = 0.008           # the first it keeps all its light (a lash, a mirrored lash, a window bar: 0.07-0.50
                                 # on 11, 13, 21, 27, 28), from the second it loses its full share (the iris round them:
                                 # 0.28-0.87 at the 5th percentile, 0.76-0.94 at the 25th)
_VEIL_W = np.array([0.2126, 0.7152, 0.0722], np.float32)   # linear luminance
_VEIL_XYZ = np.array([[0.412453, 0.357580, 0.180423], [0.212671, 0.715160, 0.072169],
                      [0.019334, 0.119193, 0.950227]], np.float32)
_VEIL_LIN = None


def _veil_linear(arr):
    """sRGB uint8 -> linear float32 through a 256-entry table."""
    global _VEIL_LIN
    if _VEIL_LIN is None:
        a = np.arange(256, dtype=np.float64) / 255.0
        _VEIL_LIN = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype(np.float32)
    return _VEIL_LIN[arr]


def _veil_srgb(lin):
    x = np.clip(lin, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1.0 / 2.4) - 0.055) * 255.0


def _veil_ab(lin):
    """CIELAB a*, b* (D65) of linear RGB."""
    xyz = (lin @ _VEIL_XYZ.T) / np.array([0.95047, 1.0, 1.08883], np.float32)
    f = np.where(xyz > 0.008856, np.cbrt(np.maximum(xyz, 0.0)), 7.787 * xyz + 16.0 / 116.0)
    return 500.0 * (f[..., 0] - f[..., 1]), 200.0 * (f[..., 1] - f[..., 2])


def _veil_ramp(v, a):
    return np.clip((v - a[0]) / (a[1] - a[0]), 0.0, 1.0)


def _veil_min(O, A):
    """The minimal veil: O - k A with k the most of A that fits under O in every channel (>= 0), and k."""
    k = np.min(O / np.maximum(A, 1e-6), -1)
    return np.maximum(O - k[..., None] * A, 0.0), k


def _veil_ring_colour(cell, ok):
    """(iris colour per radius bin, its luminance per bin) from the cells' mean colours, or (None, None)."""
    nb, na = ok.shape
    veil = np.zeros(ok.shape, bool)
    ii = np.arange(nb)
    Ai = Yri = None
    for it in range(VEIL_ITER + 1):
        A = np.full((nb, 3), np.nan, np.float32); Yr = np.full(nb, np.nan, np.float32)
        for k in range(nb):
            m = ok[k] & ~veil[k]
            if m.sum() < max(6, na // 4):
                m = ok[k]
            if m.sum() < 6:
                continue
            cs = cell[k][m]
            if it == 0:
                warm = (cs[:, 0] - cs[:, 2]) / np.maximum(cs.sum(1), 1e-6)
                cs = cs[np.argsort(-warm)[:max(3, int(len(cs) * VEIL_WARM_START))]]
            A[k] = np.median(cs, 0)
            Yr[k] = float(np.median(cell[k][m] @ _VEIL_W))
        has = ~np.isnan(A[:, 0])
        if has.sum() < 2:
            return None, None
        Ai = np.stack([np.interp(ii, ii[has], A[has, c]) for c in range(3)], -1).astype(np.float32)
        Yri = np.interp(ii, ii[has], Yr[has]).astype(np.float32)
        if it == VEIL_ITER:
            break
        Lc, _ = _veil_min(cell, Ai[:, None, :])
        share = (Lc @ _VEIL_W) / np.maximum(Yri[:, None], 1e-6)
        veil = ok & (share > VEIL_CELL) & (Lc[..., 2] > VEIL_BLUE[0] * Lc[..., 1])
    return Ai, Yri


def _veil_on_ring(prof, rho):
    """A per-radius-bin profile read at each rho (linear between bin centres)."""
    nb = prof.shape[0]
    fr = np.clip(rho / VEIL_RING[0] - 0.5, 0.0, nb - 1.001)
    i0 = fr.astype(np.int32); t = (fr - i0).astype(np.float32)
    if prof.ndim == 2:
        t = t[..., None]
    return (1 - t) * prof[i0] + t * prof[np.minimum(i0 + 1, nb - 1)]


def veil_map(crop, r_px, pupil_rho=None, debug=None):
    """The veil to take out, on the VEIL_SIDE grid ({"V": n x n x 3 linear light, "A": iris colour per radius bin}),
    or None; and a dict of numbers (area: the patches taken as a share of the ring, top: the largest, warmth: the
    iris'; amount: the share of the veil taken out, VEIL_WARM_IRIS times VEIL_DETECT)."""
    arr = np.asarray(crop.convert("RGB"))
    S = arr.shape[0]; n = VEIL_SIDE
    lin = _veil_linear(arr)
    lo = np.stack([_blur_f(_resize_plane(lin[..., c], n, Image.BOX), max(1.0, VEIL_BLUR * n)) for c in range(3)], -1)
    ax = (np.arange(n) - n / 2 + 0.5) / (float(r_px) / S * n)
    rho = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2).astype(np.float32)
    ang = (np.degrees(np.arctan2(ax[None, :], -ax[:, None])) % 360.0).astype(np.float32)   # 0 at 12, clockwise
    p0 = 0.30 if pupil_rho is None else float(pupil_rho)
    win = _veil_ramp(rho, (p0 + VEIL_RHO[0], p0 + VEIL_RHO[1])) * (1.0 - _veil_ramp(rho, VEIL_RHO[2:]))
    ring = win > 0.5
    Y = lo @ _VEIL_W
    valid = ring & (Y > 1e-4)
    info = {"area": 0.0, "top": 0.0}
    if valid.sum() < 100:
        return None, info
    nb, na = int(math.ceil(1.0 / VEIL_RING[0])) + 1, VEIL_RING[1]
    cid = np.minimum((rho / VEIL_RING[0]).astype(np.int32), nb - 1) * na + (ang / (360.0 / na)).astype(np.int32) % na
    sec = cid % na                                               # the iris' warmth (VEIL_WARM_IRIS)
    cm = valid & (rho > p0 + 0.1) & (rho < 0.85)
    ns = np.bincount(sec[cm], minlength=na)
    col = np.stack([np.bincount(sec[cm], lo[..., c][cm], na) for c in range(3)], -1)[ns > 10]
    ws = np.sort((col[:, 0] - col[:, 2]) / np.maximum(col.sum(1), 1e-9))
    if len(ws) < 4:
        return None, info
    warmth = float(np.median(ws[len(ws) // 2:]))
    info["warmth"] = round(warmth, 3)
    gate = float(_veil_ramp(warmth, VEIL_WARM_IRIS))
    if gate <= 0.0:
        return None, info
    cnt = np.bincount(cid[valid], minlength=nb * na).reshape(nb, na)
    cell = np.stack([np.bincount(cid[valid], lo[..., c][valid], nb * na).reshape(nb, na) for c in range(3)], -1)
    cell = (cell / np.maximum(cnt, 1)[..., None]).astype(np.float32)
    A, Yr = _veil_ring_colour(cell, cnt >= 3)
    if A is None:
        return None, info
    Ap = _veil_on_ring(A, rho); Yp = _veil_on_ring(Yr, rho)
    Lv, k = _veil_min(lo, Ap)
    a0, b0 = _veil_ab(lo)
    a1, b1 = _veil_ab(np.maximum(lo - Lv, 0.0))
    dab = np.hypot(a0 - a1, b0 - b1)
    blue = _veil_ramp(Lv[..., 2] / np.maximum(Lv[..., 1], 1e-6), VEIL_BLUE)
    left = k * (Ap @ _VEIL_W) / np.maximum(Yp, 1e-6)          # the iris left under it, against its radius
    off = np.abs(((ang + 180.0) % 360.0) - 180.0)              # degrees from 12 o'clock, 0..180
    arc, lr, lb = VEIL_LID
    lid = np.maximum(1.0 - _veil_ramp(off, arc), _veil_ramp(off, (180.0 - arc[1], 180.0 - arc[0])))
    lid = lid * _veil_ramp(rho, lr) * _veil_ramp(left, lb)
    base = blue * win * (1.0 - lid)
    w = _veil_ramp(dab, VEIL_DAB) * base
    lab, nc = _components(w > 0.5)
    if nc == 0:
        return None, info
    sizes = np.bincount(lab.ravel(), minlength=nc + 1).astype(np.float64) / max(1.0, float(ring.sum()))
    sizes[0] = 0.0
    keep = sizes >= VEIL_COMP
    big = keep[lab]
    info.update(area=round(float(big.sum()) / max(1.0, float(ring.sum())), 3), top=round(float(sizes.max()), 3))
    wc = _veil_ramp(dab, VEIL_DAB_SOFT) * base
    if debug is not None:
        debug.update(dab=dab, blue=blue, left=left, lid=lid, w=w, wc=wc, win=win)
    amount = gate * float(_veil_ramp(sizes.max(), VEIL_DETECT)) * (1.0 - float(_veil_ramp(sizes.max(), VEIL_SECTOR)))
    if amount <= 0.0:
        return None, info
    info["amount"] = round(amount, 3)
    sup, grow = big, wc > 0.05
    for _ in range(int(VEIL_GROW * n)):
        g = _dilate8(sup) & grow
        if (g == sup).all():
            break
        sup = g
    wf = _blur_f((np.maximum(w, wc) * sup).astype(np.float32), max(1.0, VEIL_WBLUR * n))
    V = (Lv * (wf * amount)[..., None]).astype(np.float32)
    if debug is not None:
        debug.update(wf=wf, light=float((V @ _VEIL_W)[ring].mean() / max(1e-6, float(np.median(Y[ring])))))
    return {"V": V, "A": A}, info


def veil_fix(crop, r_px, pupil_rho=None, debug=None):
    """(image, veil share of the ring 0..1): crop with the veil (veil_map) taken out, or crop itself (the same object)
    when there is none. Linear light: the smoothed veil at full size, per channel never more than the pixel's own
    minimal veil against the iris colour of its radius (the smaller of the pixel's and of the photo blurred by
    VEIL_PIX_BLUR), and none of it on a pixel much darker than its neighbourhood (VEIL_DARK)."""
    if crop.size[0] != crop.size[1]:
        return crop, 0.0                      # the veil is read on a square crop around the iris (the pipeline's)
    vm, info = veil_map(crop, r_px, pupil_rho, debug=debug)
    if debug is not None:
        debug["info"] = info
    if vm is None:
        return crop, 0.0
    arr = np.asarray(crop.convert("RGB"))
    S = arr.shape[0]
    Vu = np.stack([_resize_plane(vm["V"][..., c], S, Image.BILINEAR) for c in range(3)], -1)
    sel = Vu.max(-1) > 1e-6
    if not sel.any():
        return crop, 0.0
    lin = _veil_linear(arr)
    sm = np.stack([_blur_f(lin[..., c], max(1.0, VEIL_PIX_BLUR * S)) for c in range(3)], -1)
    Y = lin @ _VEIL_W
    dark = _veil_ramp(Y / np.maximum(_blur_f(Y, max(1.0, VEIL_DARK_BLUR * S)), 1e-6), VEIL_DARK)[sel]
    ax = (np.arange(S) - S / 2 + 0.5) / float(r_px)
    rho = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)[sel]
    Ar = _veil_on_ring(vm["A"], rho)
    own = np.minimum(_veil_min(sm[sel], Ar)[0], _veil_min(lin[sel], Ar)[0])
    take = np.minimum(Vu[sel], own) * dark[:, None]
    out = arr.copy()
    out[sel] = np.clip(np.round(_veil_srgb(np.maximum(lin[sel] - take, 0.0))), 0, 255).astype(np.uint8)
    return Image.fromarray(out), float(info["area"])

PUPIL_HAZE_SIZE = (0.80, 1.10)  # the pupil read from colour counts only when its edge is this share of the vision
                                # pupil's radius: 0.84-1.06 on 6 of the 7 test photos where pupil_fill reads one (live
                                # 19: 0.94), 1.11 on 01 (a photo the quality gate stops as too dark)...
PUPIL_HAZE_SHIFT = 0.10         # ...and its centre this close to the vision pupil's (the frame centre), iris radii:
                                # 0.05-0.07 on live 19, 07, 08, 12. Further off, the vision box missed the pupil (18:
                                # 0.13) and the two fills join into one wide blob; the model redrew it centred and
                                # painted the uncovered side as a grey crescent that pupil_lock rightly leaves alone
PUPIL_HAZE_LIFT = 0.20          # ...and only when the photo, where that pupil lies past the vision fill (fill < 0.5,
                                # outside the glare mask), is lifted this share of the way from the fill tone to the
                                # iris just outside: a haze or a reflection left there. 0.33-0.54 on live 19, 07, 08,
                                # 12, 18 (teal or blue haze, a window); 0.07 on the dark rim of 19 at the e2e circle,
                                # which keeps HEAD's fill byte for byte
PUPIL_HAZE_FEATHER = 0.03       # that pupil's edge width (iris radii), centred on it: the photo's own blurred edge
PUPIL_HAZE_CORE = (45.0, 15.0)  # with no reflection on the pupil (glare under 4% of it) the colour pupil is still
                                # read, and filled alone, when the vision pupil's core (inside 0.6 of it, outside the
                                # glare mask) has a median luma of at least the first and a median C* of at least the
                                # second: the whole pupil lifted and tinted by a haze (09: 54 and 23, teal). The other
                                # pupils without a glint in 45 test inputs read 0-40 and 0-12 (20, a grey-teal pupil
                                # the brightness still reads: 40.0 and 11.5), but for 04 (64 and 17, no colour circle)
PUPIL_HAZE_FAR = 0.20           # ...and there the colour pupil is asked even where brightness reads one (it reads the
                                # haze only when centred, 0.02-0.05 wider than it is), and its centre may lie this far
                                # off the frame centre, iris radii: with no vision fill there is no blob to join. The
                                # analyze circle of one photo moves 0.03-0.10 between calls; 09's pupil, 0.08-0.09 off
                                # at its circles, reads 0.10-0.19 at circles moved 0.02-0.07 (0.10 missed most of them)
PUPIL_HAZE_RUFF = (0.05, 0.5, 0.9)   # ...and past that pupil's fitted edge, over the first (iris radii), what is still
                                # the haze: filled fully up to the second share of the way from the haze to the iris,
                                # not at all from the third. A pupil is not quite round, and its edge is blurred: on 09
                                # the haze colour runs on 0.035-0.045 past the circle on the left and right, and the
                                # circle alone left a teal line round the fill at the top
PUPIL_HAZE_CHROMA = 0.3         # ...and there a pixel whose colour is this share haze or more takes the iris' chroma
                                # (_haze_chroma). Cool pixels within 0.06 of the edge on live 09: photo 7880, circle
                                # alone 3729, with the rim 1792, with the chroma too 331

def _haze_rim(arr, y, rho, edge, haze, ring, g):
    """Fill weight just past a haze pupil's fitted edge (rho, edge in iris radii): 1 at the edge, falling to 0 at
    PUPIL_HAZE_RUFF[0] past it, times how much each pixel is still the haze by q, the larger of its colour's a*b*
    distance from the haze's median and its luma above the haze's, each as a share of the iris ring's. The haze's own
    rim (09: a navy band on the left) goes dark with it; iris that differs from the haze in either stays."""
    width, q0, q1 = PUPIL_HAZE_RUFF
    band = (rho > edge - PUPIL_HAZE_FEATHER / 2) & (rho < edge + width) & ~g
    w = np.zeros(rho.shape)
    if not band.any(): return w
    lab_h, lab_r, lab_b = srgb_to_lab(arr[haze]), srgb_to_lab(arr[ring]), srgb_to_lab(arr[band])
    a0, b0 = float(np.median(lab_h[:, 1])), float(np.median(lab_h[:, 2]))
    y0, yr = float(np.median(y[haze])), float(np.median(y[ring]))
    cr = float(np.median(np.hypot(lab_r[:, 1] - a0, lab_r[:, 2] - b0)))
    q = np.maximum(np.hypot(lab_b[:, 1] - a0, lab_b[:, 2] - b0) / max(cr, 1.0), (y[band] - y0) / max(yr - y0, 1.0))
    fade = 0.5 + 0.5 * np.cos(np.clip((rho[band] - edge) / width, 0, 1) * math.pi)
    w[band] = fade * np.clip((q1 - q) / (q1 - q0), 0, 1)
    return w

def _ycc(p):
    """Y, Cb - 128, Cr - 128 of RGB pixels (..., 3): the JPEG / PIL YCbCr that chroma_lock reads."""
    return (0.299 * p[..., 0] + 0.587 * p[..., 1] + 0.114 * p[..., 2],
            -0.168736 * p[..., 0] - 0.331264 * p[..., 1] + 0.5 * p[..., 2],
            0.5 * p[..., 0] - 0.418688 * p[..., 1] - 0.081312 * p[..., 2])

def _haze_chroma(arr, fill, a, rho, edge, haze, ring, g):
    """The haze fill and its rim take the iris ring's chroma, scaled to their darkness ((Y + 4) / (ring Y + 4), at
    least 1 / CHROMA_LIFT_CAP): the pupil becomes a near-black olive (09), which the grade's neutral_pupil takes out.
    The model often draws its own pupil smaller or centred and paints iris over part of the fill (4 of 5 live 09
    renders of a filled input: a crescent up to 0.07 wide), and chroma_lock gives what it paints the input's chroma
    times the model's lift, up to CHROMA_LIFT_CAP: over a grey fill that was a grey crescent, over one with the haze's
    cyan a pale blue one, over this the iris colour. Past the edge, over PUPIL_HAZE_RUFF[0], a pixel's weight is its
    haze share (its Cb/Cr projected on the line from the haze's median to the ring's) over PUPIL_HAZE_CHROMA, fading out
    with the distance: the haze the rim fill leaves there drew a thin cyan arc. Returns (fill, a), those pixels set."""
    width = PUPIL_HAZE_RUFF[0]
    reg = (rho < edge + width) & ~g
    P, A = arr[reg], a[reg][:, None]
    yo, cbo, cro = _ycc(P * (1 - A) + fill[reg] * A)              # the blend as it stands
    _, cbp, crp = _ycc(P)
    _, cbh, crh = (float(np.median(v)) for v in _ycc(arr[haze]))
    yr, cbr, crr = (float(np.median(v)) for v in _ycc(arr[ring]))
    ax, ay = cbr - cbh, crr - crh
    share = np.clip(1 - ((cbp - cbh) * ax + (crp - crh) * ay) / max(ax * ax + ay * ay, 1.0), 0, 1)
    fade = 0.5 + 0.5 * np.cos(np.clip((rho[reg] - edge) / width, 0, 1) * math.pi)
    w = np.maximum(A[:, 0], fade * np.clip(share / PUPIL_HAZE_CHROMA, 0, 1))
    k = np.clip((yo + 4) / (yr + 4), 1 / CHROMA_LIFT_CAP, 1) * w
    cb, cr = cbo * (1 - w) + cbr * k, cro * (1 - w) + crr * k
    fill = np.array(fill, dtype=np.float64)
    fill[reg] = np.stack([yo + 1.402 * cr, yo - 0.344136 * cb - 0.714136 * cr, yo + 1.772 * cb], -1)
    a = a.copy(); a[reg] = 1.0
    return fill, a

PUPIL_DISC_FEATHER = 0.04       # pupil_fill's edge, as a share of the disc's radius, when the disc is the measured pupil (vision disc: 0.22)


def pupil_fill(crop, pr_px, glare_hard=None, feather=0.22, r_frac=None, disc=None):
    """Rebuild the pupil as smooth darkness. A pupil reflects the room, so whatever a reflection covers there is
    not iris detail waiting to be restored - it is a hole, and the honest reconstruction is the dark it hid.
    The fill covers the vision pupil (pr_px, centred on the frame) and, when the brightness finds no pupil edge
    (pupil_circle None) but colour does (pupil_circle_chroma), that pupil too, out to its own edge, if it agrees with
    the vision pupil in size and place (PUPIL_HAZE_SIZE, PUPIL_HAZE_SHIFT) and still shows a haze or a reflection
    past the vision fill (PUPIL_HAZE_LIFT). A haze over the pupil (the sky or the room mirrored on the cornea, blue
    on live 19) is as bright as the iris' shadowed side and reaches past the feather, most where the vision circle
    sits off the pupil (live 19: the pupil 0.05 below it); the model painted that band as a ring of blue-grey iris,
    and pupil_lock could not take it back (no brightness circle on that input either). Where brightness reads the
    pupil, colour is not asked: a colourless reflection over the iris next to it pulls the colour circle out (13:
    0.37 against 0.31, 0.07 up). r_frac: the iris radius as a share of the crop side.
    With no reflection on the pupil the photo is returned as it came (the same object), unless a haze lifts and tints
    the whole pupil (PUPIL_HAZE_CORE; 09: teal, no glint on it). Then only the colour pupil is filled, under the same
    size and lift tests and within PUPIL_HAZE_FAR of the centre: centred on it, out to its own edge and the haze's rim
    past it (_haze_rim), in the iris' hue (_haze_chroma). The model kept such a pupil dark blue, and the grade, which
    darkens a pupil centred on the frame, left a blue crescent where the pupil sits off centre (live 09).
    disc = (dx, dy, radius, limit), in pixels from the frame centre: the pupil's own circle (pupilgeo.pupil_disc, measured
    on this photo) instead of the vision pupil's, which is centred on the frame, with an edge of PUPIL_DISC_FEATHER of its
    radius: the circle is measured, so the window on its rim is painted over, where the vision disc's 22% fade left it lit.
    The fill is then always the plain one (no haze or colour-pupil branch): it only replaces a fill that would have been
    applied anyway.
    Returns (image, how much of the pupil the reflection covered)."""
    S = crop.size[0]
    yy, xx = np.mgrid[0:S, 0:S]
    ox, oy = (0.0, 0.0) if disc is None else (float(disc[0]), float(disc[1]))
    if disc is not None: pr_px = float(disc[2])
    d = np.sqrt((xx - S / 2 + 0.5 - ox) ** 2 + (yy - S / 2 + 0.5 - oy) ** 2)
    inside = d < pr_px
    if pr_px < 4 or not inside.any(): return crop, 0.0
    g = (glare_hard > 0) if glare_hard is not None else np.zeros_like(inside)
    overlap = float(g[inside].mean())
    haze = overlap < 0.04 and disc is None
    if disc is not None: feather = min(feather, PUPIL_DISC_FEATHER)
    if haze:
        core = (d < 0.6 * pr_px) & ~g
        px = np.asarray(crop)[core] if int(core.sum()) > 60 else None
        if px is None or float(np.median(_lum3(px)[:, 0])) < PUPIL_HAZE_CORE[0]:
            return crop, overlap
        lab = srgb_to_lab(px)
        if float(np.median(np.hypot(lab[:, 1], lab[:, 2]))) < PUPIL_HAZE_CORE[1]:
            return crop, overlap
    arr = np.asarray(crop).astype(np.float32)
    # the true pupil colour is the darkest thing still visible inside it; the rim is only a fallback, and both
    # get clamped because a pupil is never bright and never coloured
    dark = inside & (~g)
    if int(dark.sum()) > 60:
        base = np.percentile(arr[dark], 12, axis=0)
    else:
        rim = inside & (d > pr_px * 0.7) & (~g)
        base = (np.percentile(arr[rim], 12, axis=0) if int(rim.sum()) > 60
                else np.array([10.0, 10.0, 14.0], dtype=np.float32))
    base = base * 0.45 + float(base.mean()) * 0.55      # a pupil is neutral, not tinted
    base = np.minimum(base, 30.0)                       # and never bright
    t = np.clip(d / max(pr_px, 1.0), 0, 1)
    fill = base[None, None, :] * (0.40 + 0.60 * t[..., None] ** 2)   # deepest in the centre, lifting towards the rim
    a = np.zeros((S, S)) if haze else np.clip((pr_px - d) / max(pr_px * feather, 1.0), 0, 1)   # a haze: no vision disk
    R = (r_frac or iris_radius_frac()) * S
    pc = pupil_circle_chroma(crop, R / S) if disc is None and (haze or pupil_circle(crop, R / S) is None) else None
    if (pc is not None and PUPIL_HAZE_SIZE[0] <= pc[3] * R / pr_px <= PUPIL_HAZE_SIZE[1]
            and math.hypot(pc[0], pc[1]) <= (PUPIL_HAZE_FAR if haze else PUPIL_HAZE_SHIFT)):
        d2 = np.sqrt((xx - S / 2 + 0.5 - pc[0] * R) ** 2 + (yy - S / 2 + 0.5 - pc[1] * R) ** 2)
        a2 = np.clip((pc[3] * R - d2) / max(PUPIL_HAZE_FEATHER * R, 1.0) + 0.5, 0, 1)
        left = (a2 >= 1) & (a < 0.5) & ~g
        ring = (d2 > (pc[3] + 0.05) * R) & (d2 < (pc[3] + 0.20) * R) & (d < 0.9 * R) & ~g
        if int(left.sum()) > 60 and int(ring.sum()) > 60:
            y, tone = _lum3(arr)[..., 0], float(_lum3(base[None, :])[0, 0])
            if float(np.median(y[left])) - tone >= PUPIL_HAZE_LIFT * max(float(np.median(y[ring])) - tone, 1.0):
                a = np.maximum(a, a2)
                if haze:    # centred on the colour pupil, its rim past the fitted edge too, in the iris' hue
                    t2 = np.clip(d2 / max(pc[3] * R, 1.0), 0, 1)[..., None]
                    fill = np.full(3, float(base.mean())) * (0.40 + 0.60 * t2 ** 2)
                    a = np.maximum(a, _haze_rim(arr, y, d2 / R, pc[3], left, ring, g))
                    fill, a = _haze_chroma(arr, fill, a, d2 / R, pc[3], left, ring, g)
                    haze = False
    if haze: return crop, overlap                       # a haze the colour pupil does not confirm: left as it came
    a = a[..., None]
    return Image.fromarray(np.clip(arr * (1 - a) + fill * a, 0, 255).astype(np.uint8)), overlap

def drop_pupil(mask_hard, mask_soft, pr_px, disc=None):
    """Take the pupil disk out of a glare mask, so the image model is only ever asked to rebuild iris. disc: as in
    pupil_fill, the pupil's own circle (dx, dy, fill radius, radius of the disk taken out: all in pixels, the first two
    from the frame centre) when one was measured."""
    S = mask_hard.shape[0]
    yy, xx = np.mgrid[0:S, 0:S]
    ox, oy = (0.0, 0.0) if disc is None else (float(disc[0]), float(disc[1]))
    lim = pr_px * 1.04 if disc is None else float(disc[-1])        # a measured disc carries its own limit: (dx, dy, fill radius, limit)
    keep = np.sqrt((xx - S / 2 + 0.5 - ox) ** 2 + (yy - S / 2 + 0.5 - oy) ** 2) > lim
    return (mask_hard * keep).astype(np.uint8), mask_soft * keep

def composite(base, patch, alpha):
    a = alpha[..., None]
    out = np.asarray(base).astype(np.float32) * (1 - a) + np.asarray(patch.resize(base.size, Image.LANCZOS)).astype(np.float32) * a
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

# The de-glare model is asked to edit the reflections only, but it often answers with a new iris (20 of the 37
# replies stored from earlier runs): centred, its own pupil and colour, no veil, no lids (14: brown where the photo's
# upper iris is blue-grey; 21, 22: a crisp foreign texture; 09: a cream blob with a dark fleck). Composited into the
# reflection holes, that iris showed as rust and orange blocks shaped like the mask. Such a reply is told apart
# where the model was to change nothing: low-passed, it no longer matches the image it was given (median dE76 over
# the iris away from the holes: 0.99 to 2.66 on the 17 faithful replies, 6.2 to 23.8 on the 20 foreign ones,
# wave-i/glare/work/drift_all.py), and its holes then take the fill the model was given, as when the call fails.
PATCH_SIDE = 256             # the reply and its input are compared on copies this size...
PATCH_BLUR = 2.0             # ...low-passed this much (px): a fibre the model redrew a pixel off is not a change
PATCH_GROW = 0.03            # the comparison stays this far (share of the side) from the holes, inside PATCH_RIM
PATCH_RIM = 0.92             # of the iris radius
PATCH_DRIFT = (3.5, 5.0)     # median dE76: the reply is kept below the first, replaced by the fill from the second

def patch_drift(model_in, patch, hole, r_px):
    """How far the model's reply strays from the image it was given (median dE76, low-passed) over the iris it was
    told to leave alone: inside PATCH_RIM of the radius r_px (pixels of model_in), away from hole (0-1, model_in's
    size: the pixels it was asked to rebuild, or filled before it). 0.0 when too little of the iris is left to read."""
    n, S = PATCH_SIDE, model_in.size[0]
    lo = lambda im: np.asarray(im.convert("RGB").resize((n, n), Image.BOX).filter(ImageFilter.GaussianBlur(PATCH_BLUR)))
    d = srgb_to_lab(lo(model_in)) - srgb_to_lab(lo(patch))
    h = Image.fromarray((np.clip(hole, 0, 1) * 255).astype(np.uint8)).resize((n, n), Image.BOX)
    near = np.asarray(h.filter(ImageFilter.MaxFilter(int(PATCH_GROW * n) | 1))) > 2
    ax = (np.arange(n) - n / 2 + 0.5) ** 2
    ref = (np.sqrt(ax[None, :] + ax[:, None]) < PATCH_RIM * r_px * n / S) & ~near
    if int(ref.sum()) < n * n // 50: return 0.0
    return float(np.median(np.sqrt((d * d).sum(-1))[ref]))

def patch_guard(clean, fill, patch, hole, r_px, share=None):
    """clean (the reply composited into the holes) as it is when the reply is faithful (patch_drift below
    PATCH_DRIFT[0]: the image returned untouched), fill (what the model was given) when it is a new iris, a blend
    of the two between. share (0-1 per pixel, optional): how much of each pixel may move to the fill (deglare with a
    lid: the glare's part of the fill, so the lid and its soft edge stay exactly as with a faithful reply)."""
    lo, hi = PATCH_DRIFT
    w = min(1.0, max(0.0, (patch_drift(fill, patch, hole, r_px) - lo) / (hi - lo)))
    if w <= 0.0: return clean
    if w >= 1.0 and share is None: return fill
    c = np.array(clean.convert("RGB"))
    m = np.full(c.shape[:2], w, np.float32) if share is None else w * np.clip(np.asarray(share, np.float32), 0.0, 1.0)
    k = m > 0                                   # only the pixels that move are worked (a lid frame: ~10% of it)
    v = c[k].astype(np.float32)
    c[k] = np.clip(np.rint(v + (np.asarray(fill.convert("RGB"))[k].astype(np.float32) - v) * m[k][:, None]), 0, 255)
    return Image.fromarray(c)

# ----------------------------------------------------------------------------- eyelids
# An upper lid comes in from the top of the circle, a lower lid from the bottom: a cap of the disk cut off by a
# smooth, fairly flat margin, with skin, the lash line and hanging lashes on the rim side and the lid's shadow just
# below it. Everything here was fitted on the 27 licensed test photos plus the owner's crops and the site's sample
# eye, each re-cut exactly as the client sends it (TryApp.tsx: the unmasked 2 r pad square). Scratchpad
# wave-e/eyelid: annot/gt.json and r4/gt_extra.json (01, 10, 17, 20, the owner's 215106) hold hand-read lids,
# r4/sweep4.py gives the numbers quoted below.
LID_WORK = 160                   # the detector's working side: a lid is a large, smooth shape
LID_BLUR = 1.2                   # Lab blur at LID_WORK, px: fibre texture out, lid margins kept
LID_C0 = (-0.86, -0.05, 0.02)    # margin height on the centre line, iris radii. A lid reaching less than 0.14
                                 # into the circle stays out: the artwork keeps only 0.92 of it (STUDIO_TRIM), and
                                 # nearer the rim the dark limbal ring reads as a margin
LID_C1 = (-0.5, 0.51, 0.1)       # tilt (a head tilted up to ~25 degrees)
LID_C2 = (-0.1, 0.31, 0.1)       # bow. Lid margins are far flatter than the limbus: a curve following the limbal
                                 # ring would need ~0.55, so it is never a candidate
LID_BAND = 0.07                  # the colour step across a margin is read between two bands this wide
LID_EVAL_RIM = 0.90              # ...only inside this radius
LID_TOPK = 3                     # candidate margins kept per side
LID_HYST = 1.10                  # every plain bar below must be passed by this factor (10%): a margin sitting on a bar
                                 # flipped when the same photo was analysed again (13: 21% of the iris, then none)
LID_STEP_MIN = 7.0               # dE76 of the mean colour step across the margin
LID_REGION_DE = 10.0             # dE76 between the cap and the band of iris just below the margin
LID_REL_MAX = 0.45               # rim continuity (_lid_rim): step across the circle over the cap's arc / the same
LID_RIMCOV_MIN = 0.30            # step on the side sectors; or this share of the arc under 0.35 of it...
LID_CAP_DL = 8.0                 # ...either way with the cap at least this much L* above the iris below: a cap as light
                                 # as the iris over a partly covered rim was the sclera crescent and lashes of a circle
                                 # 6-8% high (15: dL 2.8-3.8); the real caps taken on the rim read dL 10-27 (r4 sweep)
LID_DARK_REL = 0.12              # a cap DARKER than the iris below it is taken only when the rim over its arc is almost
                                 # fully covered (rim median at most this). A dark cap is just as often the dark limbal
                                 # ring of a circle placed too high or too large (the sample eye 5-8% high: 0.21-0.28;
                                 # photo 03 8% high: 0.18); a real dark lid with lashes reads 0.02-0.04 (photo 08)
LID_THIN_C0 = -0.70              # a margin whose centre height is nearer the rim than this is a thin rim lid: the case
                                 # where a circle 5-8% off also puts a cap of real iris or limbus under a flat edge
LID_THIN_RIM = (0.20, 0.65, 10.0)   # a thin rim lid needs the rim median at most the first, this share covered AND
                                 # the cap this much L* above the iris below it (skin): the sample eye's circle 6% high
                                 # put its limbal ring under a flat edge with rim 0.18 / 1.0 but only 3.8-6.4 L* up...
LID_THIN_STRONG = (18.0, 23.0, 11.0, 0.40, 0.50)   # ...or a strong, clean margin: step, region dE, L* above the
                                 # iris, rim median at most, rim share covered at least (05's thin upper lid: 22.9, 28.5,
                                 # 13.5, 0.33, 0.60 put a red band in the artwork; the nearest lid-free candidate over the
                                 # sweep, the amber sample 8% high, read 19.1, 22.2, 12.9, 0.48, 0.16)
LID_SKIN_THIN = (18.0, 22.0, 18.0, 5.0)   # ...or strong skin: step, region dE, L* above the iris, and C* above the
                                 # side iris at the same radius (skin is pink; the sclera of an oversize circle is grey)
LID_SKIN = (15.0, 18.0, 15.0)    # no rim evidence needed for bright skin: step, region dE and L* above the iris
LID_DEEP_STEP = 14.5             # the margin that bounds a side's mask (its deepest accepted one), when it reaches past
                                 # LID_THIN_C0, must be a strong step (x LID_HYST: 15.95) or no lid is reported at all.
                                 # A weak step deep in the iris is not a lid margin over iris: it is the lower end of
                                 # lashes hanging over the iris (29: 8.4-10.6 over the sweep4 circles), a lid seen past
                                 # the iris by a circle too large for it, over its wet rim and reflections (21: 7.8-15.6),
                                 # or blur (10: 7.8-9.9). Filled down to it, the fill copied that texture (29: a plaid of
                                 # squares in both renders; 21: a grey band and a straight seam; wave-g/fix-engine/
                                 # resid29_v1_pct_rule.jpg: copied lashes). Real lid margins: 06 21.9-26.1, 26 16.6-19.9,
                                 # 17 18.0-18.3. sweep4: off on 21 in 82 of its 82 fired circles, 29 60 of 75, 10 48 of
                                 # 48, 27 3 of 3; 09 loses 5 of 83 and 19 7 of 75; no other photo changes
LID_DEEPEST = -0.25              # a margin reaching nearer the centre than this (within 0.7 r of the centre line) is not
                                 # a lid: a boundary across the pupil half is a reflection edge (02's sky: 20% real iris)
LID_LIMBUS_MIN = 0.92            # the side sectors' limbus (both sides) inside this: the circle is oversize, and what
                                 # a lid fill would borrow at the rim is sclera (22). No lid is then reported
LID_PUPIL_PAD = (1.15, 0.03)     # the pupil (x 1.15 + 0.03 iris radii) is not read: its edge is not a lid margin (23)
LID_RIM_SCALE = (1.00, 1.04)     # the rim test is read at the side sectors' limbus radius, clamped to this range: never
                                 # inside the circle (reading it at 0.93-0.95 on the sample eye with its circle 6-10%
                                 # too large masked 3.6-4.1% of real iris), at most 1.04 (the client's square reaches
                                 # 1.12 radii, and the outside band needs room)
LID_SHADOW = 0.06                # the mask always reaches this far (iris radii) below the margin: lash line, lashes
LID_SHADOW_THIN = 0.03           # ...below a lid taken by a thin-rim rule only this far (its margin line), with no shadow
                                 # band: with the circle 6-8% low the owner's lower lid (215106) and 20's put 0.06 and
                                 # the band onto real iris (dark crypts). A dark lid with lashes keeps both
LID_SHADOW_MAX = 0.30            # at most this far in all: in 0.03 strips per 0.1-wide column, it goes on while the
LID_SHADOW_DL = 10.0             # iris there is darker than the side sectors at the same radius by this much L* (the
LID_SHADOW_DC = 8.0              # lid's shadow) or greyer by this much C* (a brown eye's lash line: C* 2-8 vs 13-22)
LID_SHADOW_OPEN = 3              # ...and a reach must hold over this many neighbouring 0.1-wide columns
LID_SHADOW_PUPIL = (1.04, 0.02)  # the shadow band is read down to the pupil x 1.04 + 0.02, and never past it
LID_FEATHER = 0.012              # soft edge of the lid mask, share of the frame side
LID_GROW_MAX = 0.10              # the drawn edge then moves on, up to this far (iris radii), over the lid's steep shadow
LID_GROW_STEP = 0.01             # and margin line left just outside it: in 0.01 strips per LID_GROW_COL-wide column at
LID_GROW_COL = 0.05              # LID_GROW_SIDE px, while the strip's median L* is LID_GROW_DL or more below the iris just
LID_GROW_REF = 0.08              # beyond (LID_GROW_REF past the search zone) AND LID_GROW_SIDE_DL or more below the side
LID_GROW_DL = 4.0                # sectors' iris at its radius. They sat just outside the mask and drew a line across the
LID_GROW_SIDE = 512              # iris in the render (19 with the circle 10% off, live 2026-09-24: lid19_3_studio_black)
LID_GROW_SIDE_DL = 5.0
LID_GROW_REF_TOL = 8.0           # a column whose iris just beyond is more than this off the side sectors' does not grow:
                                 # that reference sat on a reflection the glare mask missed, plain iris read 12-38 darker
                                 # and the fill borrowed the reflection (17, circle 6-12% off: a pale blue-grey blob)
LID_GROW_BRIGHT = 12.0           # a pixel this much lighter than the side sectors at its radius is a reflection, and the
LID_GROW_GLARE = 0.02            # glare mask widened by this is glare: neither is read, and a strip mostly made of them
                                 # (or of the pupil) ends the grow there
LID_GROW_WET = 0.03              # a strip LIGHTER than both references by the same margins (the wet rim) moves it at most
                                 # this far. A lid taken by a thin-rim rule alone grows none (its dark columns were crypts)
LID_TONE_BAND = 0.03             # lid_composite: the tone each side of the fill's edge is read over about this (iris radii)
LID_TONE_ALONG = 0.05            # ...averaged along the edge over this
LID_TONE_REACH = 0.08            # ...and the step between them spread over about this each side, half on each side
LID_TONE_MAX = 40.0              # the largest step (8-bit units per channel) it spreads
LID_TONE_NEAR = 0.05             # before that, the photo's own tone within about this of the edge (0.01 r low-pass) is
                                 # taken to the tone just beyond it (LID_TONE_NEAR..2x), fading out over the same: the
                                 # darkest of a shadow or a wet rim hugs the edge, 0.02-0.05 r wide (19: L* 22 at the edge,
                                 # 30 at 0.05 r), and read as a line however the step was spread
LID_DETAIL_SPLIT = 0.005         # lid_composite (_lid_detail): the fill keeps its averaged tone above this scale (share
                                 # of the side, the fibre band's top) and takes its detail below it from single donors,
LID_DETAIL_SECTOR = 12.0         # ONE per this many degrees of the lid, cross-fading over a whole sector (cos^2)
LID_DETAIL_STEP = 6              # the candidate donors: rotations every this many degrees round the circle
LID_DETAIL_COVER = 0.97          # a donor counts for a sector only when this share of it lands on clean iris...
LID_DETAIL_OUTLIER = 3.0         # ...and it has at most LID_DETAIL_SLACK more outliers (detail past this many times the
LID_DETAIL_SLACK = 0.015         # clean iris' spread at that radius: a lash, a glint) than the sector's cleanest donor.
LID_DETAIL_FAR = 0.01            # Its cost: that outlier share, this per 180 degrees of rotation,
LID_DETAIL_FLAT = 0.02           # this x |log| of its detail's strength against the clean iris' (a flat or busy donor),
LID_DETAIL_SWITCH = 0.01         # this for a rotation other than its outer neighbour's,
LID_DETAIL_REUSE = 0.03          # and this for each sector already copying the same source window
LID_DETAIL_CLIP = 2.5            # the donors' detail is soft-clipped at this many spreads
LID_DETAIL_GAIN = 1.5            # the most the mixed detail is lifted back to the clean iris' typical strength
LID_DETAIL_SCORE = 256           # donors are scored on a copy this size
LID_ANGLES = 180                 # 2-degree bins for the rim continuity
LID_EXTRA_DONORS = (140, -140, 180)   # mirror_prefill donors further round, for a lid too wide for the near ones
LID_DRIFT_MAX = 20.0             # lid_drift of the fill above this: no clean iris to borrow from, the lid is left as
                                 # before (studio_grade's trim). The model's recoloured lid patches read 22-26
LID_DRIFT_ARC = 40.0             # lid_drift also compares the fill with the clean iris within this many degrees of the
                                 # lid at the same radius (the lid's own shadow), and keeps the smaller of the two


def _lid_lab(im, n):
    small = np.asarray(im.resize((n, n), Image.BOX if im.size[0] >= 2 * n else Image.LANCZOS), dtype=np.float32)
    lab = srgb_to_lab(small).astype(np.float32)
    return np.stack([_blur_f(lab[..., c], LID_BLUR) for c in range(3)], -1)


def _lid_curves():
    c0 = np.arange(*LID_C0); c1 = np.arange(*LID_C1); c2 = np.arange(*LID_C2)
    return np.stack(np.meshgrid(c0, c1, c2, indexing="ij"), -1).reshape(-1, 3)


def _lid_margins(lab, ys, xs, valid, G, r_frac=None):
    """Score of every candidate margin y = c0 + c1 x + c2 x^2 (in the side's own coordinates: the rim is at the
    top, y < curve is the lid side). Per column, the mean Lab in a LID_BAND band above the curve minus the one below
    it; the score is the length of the mean step (dE76) x sqrt(share of the columns the curve crosses inside
    LID_EVAL_RIM that were usable) x share of usable columns whose own step points the same way. A lid margin is one
    consistent step along its whole length; radial fibres, crypts and a lighting gradient are not. Per-column
    cumulative sums make all 2255 curves one set of gathers (every second column: the step is a mean anyway)."""
    n = lab.shape[0]
    v = valid.astype(np.float32)
    cols = np.arange(0, n, 2)
    lab_c, v_c, xs_c = lab[:, cols], v[:, cols], xs[cols]
    nc = len(cols)
    CS = np.concatenate([np.zeros((1, nc, 3), np.float32), np.cumsum(lab_c * v_c[..., None], 0, dtype=np.float32)], 0)
    CN = np.concatenate([np.zeros((1, nc), np.float32), np.cumsum(v_c, 0, dtype=np.float32)], 0)
    CS = CS.reshape(-1, 3); CN = CN.ravel()
    yb = (G[:, :1] + G[:, 1:2] * xs_c[None] + G[:, 2:3] * xs_c[None] ** 2).astype(np.float32)
    y0, dy = float(ys[0]), float(ys[1] - ys[0])
    ci = np.arange(nc)[None]

    def rows(y):
        # the rows whose centre lies above y, on the uniform grid ys (what searchsorted(ys, y) counts), as flat indices
        return np.clip(np.ceil((y - y0) / dy), 0, n).astype(np.int64) * nc + ci
    k0, k1, k2 = rows(yb - LID_BAND), rows(yb), rows(yb + LID_BAND)
    na = CN[k1] - CN[k0]; nb = CN[k2] - CN[k1]
    need = max(2.0, 0.6 * LID_BAND * (r_frac or iris_radius_frac()) * n)
    use = (na >= need) & (nb >= need)
    step = (CS[k1] - CS[k0]) / np.maximum(na, 1)[..., None] - (CS[k2] - CS[k1]) / np.maximum(nb, 1)[..., None]
    step *= use[..., None]
    ncol = use.sum(1)
    span = ((np.abs(xs_c)[None] < LID_EVAL_RIM)
            & (np.abs(yb) < np.sqrt(np.maximum(LID_EVAL_RIM ** 2 - xs_c[None] ** 2, 0)))).sum(1)
    mean = step.sum(1) / np.maximum(ncol, 1)[:, None]
    mag = np.sqrt((mean ** 2).sum(-1))
    unit = mean / np.maximum(mag, 1e-3)[:, None]
    agree = (((step * unit[:, None, :]).sum(-1) > 0.5 * mag[:, None]) & use).sum(1) / np.maximum(ncol, 1)
    return mag * np.sqrt(ncol / np.maximum(span, 1)) * agree * (ncol >= 3)


def _lid_rim(lab, rho, ang):
    """Per 2-degree angle: how different what lies just inside the circle (0.88-0.97) is from what lies just outside
    it (1.03-1.10), as a share of the same step on the side sectors (+-30 degrees round 0 and 180), where lids never
    reach and the limbus is always visible. Where the iris shows up to the circle there is a limbus: limbal ring
    inside, sclera or a lid margin outside. Where a lid covers the rim, the same skin and lashes run across it and the
    share is small. Needs the unmasked square the client sends; returns None when there is nothing outside the circle
    (a pre-masked crop), and then no lid is ever found by rim evidence."""
    lp = lab[..., 0]
    lstd = np.sqrt(np.maximum(_blur_f(lp * lp, 1.5) - _blur_f(lp, 1.5) ** 2, 0))
    f = np.concatenate([lab, lstd[..., None]], -1)
    NA = LID_ANGLES
    b = (ang // (360.0 / NA)).astype(int) % NA
    fi = np.full((NA, 4), np.nan, np.float32); fo = np.full((NA, 4), np.nan, np.float32)
    for m, dst in (((rho >= 0.88) & (rho < 0.97), fi), ((rho >= 1.03) & (rho < 1.10), fo)):
        bi, vals = b[m], f[m]
        order = np.argsort(bi, kind="stable"); bi, vals = bi[order], vals[order]
        cuts = np.searchsorted(bi, np.arange(NA + 1))
        for i in range(NA):
            if cuts[i + 1] > cuts[i]: dst[i] = np.median(vals[cuts[i]:cuts[i + 1]], 0)
    dark = ~(fo[:, 0] >= 3.0)                  # nothing outside the circle at this angle (a NaN counts as nothing)
    if dark.mean() > 0.85:
        return None
    fi = np.nanmedian(np.stack([np.roll(fi, s, 0) for s in range(-2, 3)]), 0)
    fo = np.nanmedian(np.stack([np.roll(fo, s, 0) for s in range(-2, 3)]), 0)
    step = np.sqrt(((fi - fo) ** 2).sum(-1))
    a = (np.arange(NA) + 0.5) * 360.0 / NA
    side = ((np.abs(((a + 180) % 360) - 180) <= 30) | (np.abs(a - 180) <= 30)) & ~dark
    if side.sum() < 6: return None
    ref = float(np.nanmedian(step[side]))
    if not np.isfinite(ref) or ref < 1e-3: return None
    return np.nan_to_num(step / ref, nan=9.0)


def _lid_side_limbus(lab, rho, ang):
    """The limbus radius on each side sector (+-30 degrees round 0 and 180, where lids never reach): the radius, in
    0.70-1.15 iris radii, where the median L* of 0.025-wide rings climbs the most (iris to sclera). [right, left];
    NaN where a side has too little to read."""
    lp = lab[..., 0]
    edges = np.arange(0.60, 1.20, 0.025)
    mid = edges[1:-1]
    out = []
    for c in (0.0, 180.0):
        sel = np.abs(((ang - c + 180) % 360) - 180) <= 30
        med = np.full(len(edges) - 1, np.nan)
        for i in range(len(edges) - 1):
            m = sel & (rho >= edges[i]) & (rho < edges[i + 1]) & (lp > 2.0)
            if m.sum() >= 4: med[i] = np.median(lp[m])
        g = np.diff(med)
        ok = np.isfinite(g) & (mid >= 0.70) & (mid <= 1.15)
        out.append(float(mid[ok][np.argmax(g[ok])]) if ok.any() else float("nan"))
    return out


def _lid_side_chroma(lab, lc, rho, sides, cut, inner_f):
    """Median C* of the cap's pixels (inner_f) minus the C* of the side sectors' iris at the same radius (median a*
    and b* per 0.05 ring; the cap, glare and pupil left out via cut). NaN when the sides give fewer than 2 rings."""
    edges = np.arange(0.25, 0.951, 0.05)
    prof = np.full((len(edges) - 1, 2), np.nan)
    for k in range(len(edges) - 1):
        sel = (rho >= edges[k]) & (rho < edges[k + 1]) & sides & ~cut
        if sel.sum() >= 6: prof[k] = np.median(lab[..., 1][sel]), np.median(lab[..., 2][sel])
    okb = np.isfinite(prof[:, 0])
    if okb.sum() < 2 or not inner_f.any(): return float("nan")
    mid = (edges[:-1] + 0.025)[okb]
    ra = np.interp(rho[inner_f], mid, prof[okb, 0]); rb = np.interp(rho[inner_f], mid, prof[okb, 1])
    return float(np.median(lc[inner_f] - np.hypot(ra, rb)))


def lid_geometry(crop, r_frac=None, glare_hard=None, debug=None, pupil_rho=None, thin_sides=None):
    """The eyelids in a square iris crop: [(side, xk, bk)], side "top" or "bottom". The lid is the part of the disk
    on the rim side of the curve through (xk, bk), in iris radii from the centre, x right, y down (for the bottom lid
    y is measured upwards): the accepted margins y = c0 + c1 x + c2 x^2, plus LID_SHADOW for the lash line, plus the
    lid's shadow where the iris below is darker than the side sectors. Empty = no lid.

    How a cap is found: per side the LID_TOPK strongest margins (_lid_margins, the pupil left out), each kept only
    when every bar is passed by LID_HYST:
      - the margin stays out of the pupil half (LID_DEEPEST), the step and the cap's difference from the iris just
        below it pass LID_STEP_MIN / LID_REGION_DE, and
      - a cap darker than the iris below needs the rim over its arc almost fully covered (LID_DARK_REL);
      - a thin rim lid (centre height at or nearer the rim than LID_THIN_C0) needs a covered rim (LID_THIN_RIM), a
        strong clean margin (LID_THIN_STRONG) or strong pink skin (LID_SKIN_THIN); it then masks only LID_SHADOW_THIN
        below its margin and grows no shadow band;
      - any other cap needs LID_CAP_DL of lightness over the iris and a covered rim (_lid_rim: the lid runs out
        across the circle, no limbus), or bright skin.
    No lid at all when both side limbi say the circle is oversize (LID_LIMBUS_MIN), nor when a side's deepest accepted
    margin reaches past the thin rim zone with a weak step (LID_DEEP_STEP: hanging lashes, or a circle reaching past
    the iris, not a lid margin over iris). The shadow band below a lid holds
    over LID_SHADOW_OPEN neighbouring columns and never reads past the pupil.
    Measured (wave-e/eyelid/r4, sweep4.py: the live analyze circle and pupil_r of all 36 photos, moved 1-8% up and
    down in 1% steps, 2-8% sideways, 2-12% larger or smaller, combined, and with the pupil 0.7-1.4x; 87 runs each):
    no mask at all on the 9 lid-free eyes (6 test photos, the owner's 215102 and 215120, the blue sample) nor on 13
    and the amber sample (957 runs); the owner's 215106 (a lower-lid sliver) fires 2 of 87 with at most 0.05% of the
    disk outside the hand-read lid inside 0.90 r; 15 fires 0 of 87 (round 3: 9, up to 9.5% of real iris). See
    lid_mask for coverage.
    crop: the square as the client sent it, NOT masked (the rim test reads outside the circle). r_frac: iris radius
    as a share of the side (iris_radius_frac(pad)). glare_hard: the glare mask at any size; those pixels are not
    read. pupil_rho: the pupil radius in iris radii (read from the crop when not given). debug: a list that collects
    the numbers behind each decision. thin_sides: a set that receives each side taken by a thin-rim rule alone."""
    n = LID_WORK
    r_frac = r_frac or iris_radius_frac()
    lab = _lid_lab(crop, n)
    ax = (np.arange(n) - n / 2 + 0.5) / (r_frac * n)
    X, Y = np.meshgrid(ax, ax)
    rho = np.sqrt(X * X + Y * Y)
    ang = (np.degrees(np.arctan2(Y, X)) + 360.0) % 360.0
    glare = np.zeros((n, n), bool)
    if glare_hard is not None and np.any(glare_hard):
        glare = np.asarray(Image.fromarray(np.asarray(glare_hard, np.uint8)).resize((n, n), Image.BILINEAR)) > 60
    limbus = _lid_side_limbus(lab, rho, ang)
    if debug is not None:
        debug.append(dict(limbus=[round(v, 3) for v in limbus]))
    if all(np.isfinite(limbus)) and max(limbus) < LID_LIMBUS_MIN:
        return []
    pr = pupil_rho if pupil_rho else pupil_radius(np.clip(lab[..., 0] * 2.55, 0, 255), rho)
    pupil = rho < max(0.25, (pr or 0.0) * LID_PUPIL_PAD[0] + LID_PUPIL_PAD[1])
    valid = (rho < LID_EVAL_RIM) & ~pupil & ~glare
    # the rim test reads across the limbus the side sectors show, not across the analyze circle: a circle 5% too
    # small put both of its bands on the lid and hid a 40% lid (29)
    lf = [v for v in limbus if np.isfinite(v)]
    rs = float(np.clip(np.median(lf), *LID_RIM_SCALE)) if lf else 1.0
    rel = _lid_rim(lab, rho / rs, ang)
    G = _lid_curves()
    th = np.radians((np.arange(LID_ANGLES) + 0.5) * 360.0 / LID_ANGLES)
    lc = np.hypot(lab[..., 1], lab[..., 2])
    sides = (np.abs(((ang + 180) % 360) - 180) <= 35) | (np.abs(ang - 180) <= 35)
    xd = np.linspace(-0.7, 0.7, 29)
    H = LID_HYST
    accepted = []
    deepest = {}                   # side -> (c0, step) of its deepest accepted margin (LID_DEEP_STEP)
    for top in (True, False):
        if top:
            lab_s, Ys, val_s, glare_s, rho_s, pup_s = lab, Y, valid, glare, rho, pupil
        else:          # the bottom lid is the top lid of the frame flipped upside down
            lab_s, Ys, val_s, glare_s, rho_s, pup_s = lab[::-1], -Y[::-1], valid[::-1], glare[::-1], rho[::-1], pupil[::-1]
        sc = _lid_margins(lab_s, Ys[:, 0], X[0], val_s, G, r_frac)
        kept = []
        for i in np.argsort(-sc)[:600]:
            if sc[i] <= 0 or len(kept) >= LID_TOPK: break
            c = G[i]
            capm = (Ys < c[0] + c[1] * X + c[2] * X * X) & (rho_s < 0.97)
            if capm.sum() < 5 or any((capm & q).sum() / max((capm | q).sum(), 1) > 0.5 for q, _ in kept): continue
            kept.append((capm, i))
        for capm, i in kept:
            c = G[i]
            if float(np.max(c[0] + c[1] * xd + c[2] * xd * xd)) > LID_DEEPEST:
                if debug is not None:
                    debug.append(dict(side="top" if top else "bottom", c=[round(float(v), 2) for v in c], ok=False,
                                      why="deep"))
                continue
            yb = c[0] + c[1] * X + c[2] * X * X
            inner = capm & (rho_s < 0.93) & (rho_s > 0.25) & ~glare_s & ~pup_s
            below = (Ys >= yb) & (Ys < yb + 0.15) & (rho_s < 0.93) & (rho_s > 0.25) & ~glare_s & ~pup_s
            if inner.sum() < 8 or below.sum() < 8: continue
            a, b = lab_s[inner].mean(0), lab_s[below].mean(0)
            dE = float(np.sqrt(((a - b) ** 2).sum())); dL = float(a[0] - b[0])
            xr, yr = 0.97 * rs * np.cos(th), 0.97 * rs * np.sin(th)
            on = (yr if top else -yr) < c[0] + c[1] * xr + c[2] * xr * xr      # the cap's arc of the rim
            if rel is not None and on.any():
                r_med = float(np.median(rel[on])); r_cov = float((rel[on] < 0.35).mean())
            else:
                r_med, r_cov = 9.0, 0.0
            s = float(sc[i])
            dC = None
            thin = c[0] <= LID_THIN_C0 + 1e-6         # the grid's -0.70 is -0.6999...: it counts as thin (15)
            if s < LID_STEP_MIN * H or dE < LID_REGION_DE * H:
                ok, why = False, "weak"
            elif dL < 0:
                ok, why = r_med <= LID_DARK_REL / H, "dark"
            elif thin:
                ok, why = (r_med <= LID_THIN_RIM[0] / H and r_cov >= LID_THIN_RIM[1] * H
                           and dL >= LID_THIN_RIM[2] * H), "thin"
                if not ok and (s >= LID_THIN_STRONG[0] * H and dE >= LID_THIN_STRONG[1] * H
                               and dL >= LID_THIN_STRONG[2] * H and r_med <= LID_THIN_STRONG[3] / H
                               and r_cov >= LID_THIN_STRONG[4] * H):
                    ok, why = True, "thin strong"
                if not ok and s >= LID_SKIN_THIN[0] * H and dE >= LID_SKIN_THIN[1] * H and dL >= LID_SKIN_THIN[2] * H:
                    cap_f = capm if top else capm[::-1]
                    inner_f = inner if top else inner[::-1]
                    dC = _lid_side_chroma(lab, lc, rho, sides, cap_f | glare | pupil, inner_f)
                    ok, why = bool(dC >= LID_SKIN_THIN[3] * H), "thin skin"
            else:
                ok, why = (dL >= LID_CAP_DL * H and (r_med <= LID_REL_MAX / H or r_cov >= LID_RIMCOV_MIN * H)
                           or (s >= LID_SKIN[0] * H and dE >= LID_SKIN[1] * H and dL >= LID_SKIN[2] * H)), "cap"
            if debug is not None:
                debug.append(dict(side="top" if top else "bottom", c=[round(float(v), 2) for v in c],
                                  step=round(s, 1), dE=round(dE, 1), dL=round(dL, 1), rim=round(r_med, 2),
                                  rim_cov=round(r_cov, 2), dC=None if dC is None else round(dC, 1), why=why,
                                  ok=bool(ok)))
            if ok:
                accepted.append(("top" if top else "bottom", tuple(float(v) for v in c), why.startswith("thin")))
                sd = "top" if top else "bottom"
                if sd not in deepest or c[0] > deepest[sd][0]:
                    deepest[sd] = (float(c[0]), s)
    if not accepted:
        return []
    for sd, (c0_, s_) in deepest.items():
        if c0_ > LID_THIN_C0 + 1e-6 and s_ < LID_DEEP_STEP * H:
            if debug is not None:
                debug.append(dict(skip="weak deep margin", at=sd, c0=round(c0_, 2), step=round(s_, 1)))
            return []
    # the lid's shadow, column by column: below the lid's boundary, 0.03-high strips of iris darker than the side
    # sectors at the same radius (the sectors' own profile, lids and glare left out). A lash line is often thicker
    # at one corner, so the reach is read in 0.1-wide columns, smoothed, and drawn as a curve
    lp = lab[..., 0]
    lc = np.hypot(lab[..., 1], lab[..., 2])
    capall = np.zeros((n, n), bool)
    for side, c, _ in accepted:
        yb = c[0] + c[1] * X + c[2] * X * X
        capall |= (Y < yb) if side == "top" else (-Y < yb)
    sides = (np.abs(((ang + 180) % 360) - 180) <= 35) | (np.abs(ang - 180) <= 35)
    edges = np.arange(0.25, 0.951, 0.05)
    prof = np.full((len(edges) - 1, 2), np.nan)
    for i in range(len(edges) - 1):
        sel = (rho >= edges[i]) & (rho < edges[i + 1]) & sides & ~glare & ~capall & ~pupil
        if sel.sum() >= 8: prof[i] = np.median(lp[sel]), np.median(lc[sel])
    okb = np.isfinite(prof[:, 0])
    ref = None
    if okb.sum() >= 3:
        mid = (edges[:-1] + 0.025)[okb]
        ref = (np.interp(rho, mid, prof[okb, 0]), np.interp(rho, mid, prof[okb, 1]))
    # the shadow is read down to the pupil itself (the lid_mask disk), not to the padded pupil of the margin search:
    # a half-closed eye's lash tips hang to the pupil (26)
    pupil_x = rho < max(0.25, (pr or 0.0) * LID_SHADOW_PUPIL[0] + LID_SHADOW_PUPIL[1])
    xk = np.linspace(-1.0, 1.0, 81)
    xbins = np.arange(-0.9, 0.901, 0.1)
    out = []
    for side in ("top", "bottom"):
        caps = [c for s_, c, _ in accepted if s_ == side]
        if not caps: continue
        # a thin rim lid grows no shadow band: below a rim-thin margin the dark columns were the owner's crypts
        # (215106 with its circle 7-8% low), never a lid shadow
        grow = not all(t_ for s_, _, t_ in accepted if s_ == side)
        band = LID_SHADOW if grow else LID_SHADOW_THIN
        if thin_sides is not None and not grow:
            thin_sides.add(side)
        Ys = Y if side == "top" else -Y
        yu = np.max([c[0] + c[1] * X + c[2] * X * X for c in caps], 0) + band   # the lid plus its lash band
        reach = np.zeros(len(xbins) - 1)
        if ref is not None and grow:
            dev, devc = lp - ref[0], lc - ref[1]
            for j in range(len(xbins) - 1):
                colm = (X >= xbins[j]) & (X < xbins[j + 1]) & (rho < 0.95) & (rho > 0.3) & ~glare & ~pupil_x
                t, seen = 0.0, False
                # the band ends at the last strip darker (LID_SHADOW_DL) or greyer (LID_SHADOW_DC) than the sides, as
                # long as no strip before it is back within half of both (one wet, bright margin line between the
                # lashes and the shadow does not stop it)
                while t < LID_SHADOW_MAX - band - 1e-6:
                    strip = colm & (Ys >= yu + t) & (Ys < yu + t + 0.03)
                    if strip.sum() < 3:
                        if seen: break             # the pupil or a reflection ends the band: never read past it
                        t += 0.03; continue        # outside the circle at this column: look further in
                    seen = True
                    d, dc = float(np.median(dev[strip])), float(np.median(devc[strip]))
                    if d > -0.5 * LID_SHADOW_DL and dc > -0.5 * LID_SHADOW_DC: break
                    if d <= -LID_SHADOW_DL or (dc <= -LID_SHADOW_DC and d <= 0): reach[j] = t + 0.03
                    t += 0.03
            nb_ = np.maximum(np.concatenate([[0.0], reach[:-1]]), np.concatenate([reach[1:], [0.0]]))
            reach = np.minimum(reach, nb_ + 0.03)                                     # no lone spikes
            # a lid shadow runs along the lid: the reach must hold over LID_SHADOW_OPEN neighbouring columns
            # (a morphological opening). One or two columns reaching deeper follow dark crypts (215106, 15)
            k_ = LID_SHADOW_OPEN // 2
            win = lambda a, f: np.array([f(a[j:j + 2 * k_ + 1]) for j in range(len(reach))])
            reach = win(np.pad(win(np.pad(reach, k_, mode="edge"), np.min), k_, mode="edge"), np.max)
            reach = np.convolve(np.pad(reach, 2, mode="edge"), np.array([1, 2, 3, 2, 1]) / 9.0, "valid")  # smooth
        xc = 0.5 * (xbins[:-1] + xbins[1:])
        base = np.max([c[0] + c[1] * xk + c[2] * xk * xk for c in caps], 0) + band
        bk = base + np.interp(xk, xc, reach)
        if debug is not None:
            debug.append(dict(side=side, reach=[round(float(v), 2) for v in reach]))
        out.append((side, xk, bk))
    return out


def _lid_edge_grow(crop, r_frac, geom, glare_hard=None, pupil_rho=None, debug=None, thin=()):
    """Move each lid's drawn edge (lid_geometry's xk, bk) on over the lid's own dark structure left just outside it:
    its margin line and the steep part of its shadow (and a wet rim right at the edge). Per LID_GROW_COL-wide column,
    at LID_GROW_SIDE px, 0.01-high strips going away from the lid are read against two references: the iris just
    beyond the search zone in that column (LID_GROW_REF) and the side sectors' iris at the strip's own radius (lids,
    glare and pupil left out, as the shadow reach reads it). The edge moves to the end of the last strip at least
    LID_GROW_DL below the first and LID_GROW_SIDE_DL below the second (or as far above both, within LID_GROW_WET of
    the edge), stopping at the first strip that is not, never past LID_GROW_MAX. Not read: glare (widened by
    LID_GROW_GLARE), pixels LID_GROW_BRIGHT above the side sectors (a reflection the glare mask missed) and the pupil
    disk; a strip mostly made of them ends the column. A column whose own reference is not plain iris
    (LID_GROW_REF_TOL off the side sectors) does not grow, nor does a side in `thin` (taken by a thin-rim rule alone).
    The same opening and smoothing across columns as the shadow reach, and no column moves further than it or a
    neighbour read. No side reference (under 3 bands): unchanged."""
    n = min(LID_GROW_SIDE, crop.size[0])
    im = crop.convert("RGB")
    if im.size[0] != n:
        im = im.resize((n, n), Image.BOX if im.size[0] >= 2 * n else Image.LANCZOS)
    R = r_frac * n
    lp = _blur_f(srgb_to_lab(np.asarray(im, dtype=np.float32))[..., 0], max(1.0, LID_GROW_STEP * R))
    ax = (np.arange(n) - n / 2 + 0.5) / R
    X, Y = np.meshgrid(ax, ax)
    rho = np.sqrt(X * X + Y * Y)
    ang = (np.degrees(np.arctan2(Y, X)) + 360.0) % 360.0
    zone = (rho < 0.95) & (rho > max(0.25, (pupil_rho or 0.0) * 1.04))
    ok = zone & (lp > 1.0)
    if glare_hard is not None and np.any(glare_hard):
        g = np.asarray(Image.fromarray(np.asarray(glare_hard, np.uint8)).resize((n, n), Image.BILINEAR)) > 60
        ok &= ~(_blur_f(g.astype(np.float32), max(1.0, LID_GROW_GLARE * R)) > 0.05)
    cap = np.zeros((n, n), bool)
    for side, xk, bk in geom:
        cap |= (Y if side == "top" else -Y) < np.interp(X, xk, bk)
    sides = (np.abs(((ang + 180) % 360) - 180) <= 35) | (np.abs(ang - 180) <= 35)
    edges = np.arange(0.25, 0.951, 0.05)
    prof = np.full(len(edges) - 1, np.nan)
    for i in range(len(edges) - 1):
        s = ok & sides & ~cap & (rho >= edges[i]) & (rho < edges[i + 1])
        if s.sum() >= 20: prof[i] = np.median(lp[s])
    good = np.isfinite(prof)
    if good.sum() < 3:
        return geom
    dev = lp - np.interp(rho, (edges[:-1] + 0.025)[good], prof[good])     # against the side sectors at its radius
    ok &= dev <= LID_GROW_BRIGHT
    nt = int(round(LID_GROW_MAX / LID_GROW_STEP)); nr = int(round(LID_GROW_REF / LID_GROW_STEP)); nk = nt + nr
    nw = int(round(LID_GROW_WET / LID_GROW_STEP))
    ncol = int(round(2.0 / LID_GROW_COL))
    xc = -1.0 + (np.arange(ncol) + 0.5) * LID_GROW_COL
    ci = np.floor((X + 1.0) / LID_GROW_COL).astype(np.int64)
    k_ = LID_SHADOW_OPEN // 2
    win = lambda a, f: np.array([f(a[j:j + 2 * k_ + 1]) for j in range(ncol)])
    out = []
    for side, xk, bk in geom:
        grow = np.zeros(ncol)
        if side not in thin:
            t = (Y if side == "top" else -Y) - np.interp(X, xk, bk)       # distance past the edge, away from the lid
            ti = np.floor(t / LID_GROW_STEP).astype(np.int64)
            inb = (t >= 0) & (ti < nk) & (ci >= 0) & (ci < ncol)
            nz = np.bincount((ci * nk + ti)[inb & zone], minlength=ncol * nk)   # strip pixels inside the circle
            sel = inb & ok
            key = (ci * nk + ti)[sel]
            order = np.argsort(key, kind="stable")
            key, vals, devs = key[order], lp[sel][order], dev[sel][order]
            cuts = np.searchsorted(key, np.arange(ncol * nk + 1))
            for j in range(ncol):
                b0 = j * nk
                a, b = cuts[b0 + nt], cuts[b0 + nk]
                if b - a < 12:
                    continue
                ref = float(np.median(vals[a:b]))
                if abs(float(np.median(devs[a:b]))) > LID_GROW_REF_TOL:
                    continue                                    # the iris beyond is not plain iris here
                seen = False
                for k in range(nt):
                    a, b = cuts[b0 + k], cuts[b0 + k + 1]
                    if b - a < 3 or b - a < 0.5 * nz[b0 + k]:
                        if seen or nz[b0 + k] >= 3: break        # a reflection, glare or the pupil: never past it
                        continue                                 # outside the circle at this column: look further in
                    seen = True
                    d, ds = float(np.median(vals[a:b])) - ref, float(np.median(devs[a:b]))
                    if d <= -LID_GROW_DL and ds <= -LID_GROW_SIDE_DL:
                        grow[j] = (k + 1) * LID_GROW_STEP
                    elif k < nw and d >= LID_GROW_DL and ds >= LID_GROW_SIDE_DL:
                        grow[j] = (k + 1) * LID_GROW_STEP
                    else:
                        break
            read = win(np.pad(grow, k_, mode="edge"), np.max)
            grow = win(np.pad(win(np.pad(grow, k_, mode="edge"), np.min), k_, mode="edge"), np.max)
            grow = np.convolve(np.pad(grow, 2, mode="edge"), np.array([1, 2, 3, 2, 1]) / 9.0, "valid")
            grow = np.minimum(grow, read)
        if debug is not None:
            debug.append(dict(side=side, grow=[round(float(v), 2) for v in grow], thin=side in thin))
        out.append((side, xk, bk + np.interp(xk, xc, grow)))
    return out


def lid_mask(crop, r_px, glare_hard=None, size=None, debug=None, pupil_rho=None):
    """Eyelid skin, lash line, lashes and lid shadow inside the iris circle of a square crop, as the glare mask gives
    it: (hard uint8 0/255, feathered float32 0..1, pct of the iris disk). crop must be the UNMASKED square (see
    lid_geometry); r_px its iris radius in its own pixels; size the side of the masks returned (default the crop's):
    the lids are found once on a small copy and drawn at whatever size the caller works at. The mask stops at the
    circle (1.02 radii) and never enters the inner 0.25, nor the pupil (pupil_rho x 1.04 iris radii, the disk
    drop_pupil takes out), so pct is final: masked pixels inside the circle over the circle's pixels. No lid: all-zero
    masks and 0.0. Measured at the live analyze circle (wave-e/eyelid/r4, sweep4.py): found on 7 of the 24 photos
    with a hand-read lid (01, 05, 06, 08, 09, 19, 26); left alone, as before: thin rim lids (02, 07, 15, 16, 17, 20,
    25, 30, the owner's 215106 and 215208), lashes over a reflection or without a lid edge (11, 23, 27), a weak margin
    deep in the iris (LID_DEEP_STEP: 29's hanging lashes, 21's circle past the iris, the blurred 10) and the oversize
    circle of 22. A found lid's edge then moves on over the margin line and steep shadow it left just outside
    (_lid_edge_grow, never over plain iris or a reflection); with no lid found nothing here changes."""
    S = int(size or crop.size[0])
    thin = set()
    geom = lid_geometry(crop, r_px / float(crop.size[0]), glare_hard, debug, pupil_rho, thin)
    if not geom:
        return np.zeros((S, S), np.uint8), np.zeros((S, S), np.float32), 0.0
    geom = _lid_edge_grow(crop, r_px / float(crop.size[0]), geom, glare_hard, pupil_rho, debug, thin)
    R = r_px / float(crop.size[0]) * S
    ax = (np.arange(S) - S / 2 + 0.5) / R
    X, Y = np.meshgrid(ax, ax)
    rho = np.sqrt(X * X + Y * Y)
    m = np.zeros((S, S), bool)
    for side, xk, bk in geom:
        yb = np.interp(ax, xk, bk)[None, :]              # the lid's lower boundary, per column
        m |= (Y < yb) if side == "top" else (-Y < yb)
    keep = rho > max(0.25, (pupil_rho or 0.0) * 1.04)
    m &= (rho < 1.02) & keep
    del X, Y
    disk = rho < 1.0
    pct = 100.0 * float((m & disk).sum()) / max(1.0, float(disk.sum()))
    # soft edge outwards only: the whole cap is replaced, and the fill fades into the iris over ~2 LID_FEATHER
    soft = np.clip(2.0 * _blur_f(m.astype(np.float32), max(1.0, LID_FEATHER * S / 2.0)), 0.0, 1.0)
    soft = (np.maximum(soft, m.astype(np.float32)) * keep).astype(np.float32)
    return (m * 255).astype(np.uint8), soft, pct


def _lid_detail(photo, filled, lid_hard, lid_soft, r_px, pupil_rho=None, glare_hard=None, debug=None, split=None,
                clip=None, donor_w=None):
    """The lid fill (mirror_prefill with LID_EXTRA_DONORS) with its fibre band taken from single donors. The fill is an
    average of several rotated donors, so its fine detail cancels out (0.44-0.76 of the clean iris' on 05, 06, 08, 09,
    19, 26) and the render paints the lid area as a smooth zone; one donor per pixel kept the detail but cut wedge
    seams between donors and copied lashes. Two bands instead: at scales above LID_DETAIL_SPLIT of the side the fill
    stays as it was (its tone and colour, matched to the ring); below it the detail is the photo's own luma, rotated
    about the centre (same radius), ONE rotation per LID_DETAIL_SECTOR sector of the lid, neighbouring sectors
    cross-fading over a whole sector with the mix scaled back to one donor's contrast, and laid into each channel in
    the proportion of the fill's local colour. A donor counts for a sector when LID_DETAIL_COVER of its window lands
    on clean iris (no lid, no glare, both widened by 0.03 r, nothing past the photo's edge) and it has at most
    LID_DETAIL_SLACK more outliers (a lash, a glint: detail past LID_DETAIL_OUTLIER times the clean iris' spread at
    that radius) than the sector's cleanest donor; the sectors of each run are then given donors from both ends
    inwards, cheapest first (outliers, distance, strength of the detail against the clean iris', a change of rotation
    from the outer neighbour, and each source window already copied). A sector left without one takes a neighbour's.
    The detail is soft-clipped at LID_DETAIL_CLIP spreads first, so a lash no rule saw comes through faint, and its
    typical strength after the rotation is brought back to the clean iris' (at most x LID_DETAIL_GAIN). Returns the
    new fill, float32 S x S x 3 (only pixels under lid_soft change), or None (no change)."""
    S = photo.size[0]
    lidm = np.asarray(lid_hard) > 0
    soft = np.asarray(lid_soft, np.float32)
    if lidm.shape != (S, S) or soft.shape != (S, S):
        return None
    arr = np.asarray(photo.convert("RGB"), dtype=np.float32)
    fl = filled.convert("RGB")
    fa = np.asarray(fl if fl.size == (S, S) else fl.resize((S, S), Image.LANCZOS), dtype=np.float32)
    R = float(r_px)
    ax = (np.arange(S) - S / 2 + 0.5) / R
    rho = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    keep = max(0.25, (pupil_rho or 0.0) * 1.04)
    # the donors: clean iris of the photo, the lid and glare widened by 0.03 r
    k = max(3, int(round(0.03 * R)) | 1)
    bad = _grow_mask(lidm, k)
    if glare_hard is not None and np.any(glare_hard):
        g = np.asarray(glare_hard) > 0
        if g.shape == (S, S):
            bad |= _grow_mask(g, k)
    clean = (arr.sum(-1) > 12.0) & ~bad & (rho > keep + 0.02) & (rho < 1.0)
    if clean.sum() < 0.05 * np.pi * R * R:
        return None
    cw = clean.astype(np.float32)
    sp = max(1.0, (split or LID_DETAIL_SPLIT) * S)
    # the detail is luma only: the photo's colour detail, laid on a fill of another tone, drew foreign colours
    # (26: an orange iris' crypts on a grey reflection fill came out teal)
    lum = arr @ _W_LUM
    hy = (lum - _blur_f(lum * cw, sp) / np.maximum(_blur_f(cw, sp), 1e-3)) * cw
    del lum
    # the spread of the clean detail per 0.02 r of radius (median absolute value, as a Gaussian sigma)
    nb = int(1.02 / 0.02) + 1
    rb = np.minimum((rho / 0.02).astype(np.int32), nb - 1)
    idx = np.flatnonzero(clean)
    b, v = rb.ravel()[idx], np.abs(hy.ravel()[idx])
    o = np.lexsort((v, b)); b, v = b[o], v[o]
    lo, hi = np.searchsorted(b, np.arange(nb)), np.searchsorted(b, np.arange(nb), "right")
    med = np.array([v[(l + h) // 2] if h - l >= 50 else np.nan for l, h in zip(lo, hi)])
    del idx, b, v, o
    if not np.isfinite(med).any():
        return None
    ii = np.arange(nb)
    med = np.interp(ii, ii[np.isfinite(med)], med[np.isfinite(med)])
    sgb = np.maximum(1.4826 * med, 0.5)
    sig = sgb[rb]
    t = (clip or LID_DETAIL_CLIP) * sig
    x = np.abs(hy) / t
    y = np.where(x < 0.5, x, 0.5 + 0.5 * np.tanh((x - 0.5) / 0.5))
    hf = (hy * np.where(x > 1e-6, y / np.maximum(x, 1e-6), 1.0)).astype(np.float32)
    outl = ((np.abs(hy) > LID_DETAIL_OUTLIER * sig) & clean).astype(np.float32)
    enm = (np.minimum(np.abs(hy) / sig, LID_DETAIL_OUTLIER) * clean).astype(np.float32)
    e_ref = float(enm[clean].mean())
    del hy, x, y, t, sig
    # sectors: cos^2 windows centred every LID_DETAIL_SECTOR degrees (they sum to 1 round the circle)
    sec = float(LID_DETAIL_SECTOR)
    ns = int(round(360.0 / sec))
    win = lambda a, s: np.cos(0.5 * np.pi * np.clip(np.abs((a - (s + 0.5) * sec + 180.0) % 360.0 - 180.0) / sec,
                                                     0.0, 1.0)) ** 2
    # score every candidate rotation per sector on a small copy
    n = min(S, LID_DETAIL_SCORE)
    small = lambda a: np.asarray(Image.fromarray(a).resize((n, n), Image.BOX), dtype=np.float32)
    c_n, o_n, e_n = Image.fromarray(small(cw)), Image.fromarray(small(outl)), Image.fromarray(small(enm))
    axn = (np.arange(n) - n / 2 + 0.5) / (R * n / S)
    rn = np.sqrt(axn[None, :] ** 2 + axn[:, None] ** 2)
    an = np.degrees(np.arctan2(axn[:, None], axn[None, :])) % 360.0
    tg = (np.asarray(Image.fromarray(lidm.astype(np.uint8) * 255).resize((n, n), Image.NEAREST)) > 0) \
        & (rn > keep + 0.02) & (rn < 1.0)
    if tg.sum() < 20:
        return None
    at = an[tg]
    Wn = np.stack([win(at, s) for s in range(ns)], 0)
    ws = Wn.sum(1)
    live = np.flatnonzero(ws >= 3.0)
    degs = [d for d in range(-180, 180, int(LID_DETAIL_STEP)) if d != 0]
    cov = np.zeros((ns, len(degs)), np.float32); out = np.zeros_like(cov); en = np.zeros_like(cov)
    for j, d in enumerate(degs):
        rc = np.asarray(c_n.rotate(d, resample=Image.BILINEAR))[tg]
        ro = np.asarray(o_n.rotate(d, resample=Image.BILINEAR))[tg]
        cov[:, j] = Wn @ rc / np.maximum(ws, 1e-6)
        out[:, j] = Wn @ ro / np.maximum(ws, 1e-6)
        en[:, j] = Wn @ np.asarray(e_n.rotate(d, resample=Image.BILINEAR))[tg] / np.maximum(Wn @ rc, 1e-6)
    choice = {}
    far = LID_DETAIL_FAR * np.abs(np.array(degs, np.float32)) / 180.0
    # a donor counts for a sector when it covers it and is within LID_DETAIL_SLACK of the sector's cleanest; its cost
    # is its outlier share, its distance (FAR) and how far its detail's strength is off the clean iris' (FLAT)
    U = np.full((ns, len(degs)), np.inf)
    for s in live:
        ok = cov[s] >= LID_DETAIL_COVER
        if ok.any():
            ok &= out[s] <= float(out[s][ok].min()) + LID_DETAIL_SLACK
            tex = LID_DETAIL_FLAT * np.abs(np.log(np.maximum(en[s], 1e-3) / max(e_ref, 1e-3)))
            U[s] = np.where(ok, out[s] + far + tex, np.inf)
    # then each run of neighbouring lid sectors is assigned from both ends inwards: a sector pays LID_DETAIL_SWITCH
    # for a rotation other than its outer neighbour's (one rotation over several sectors copies one arc, in order)
    # and LID_DETAIL_REUSE for each source window already taken (otherwise every sector copies the one cleanest spot)
    src = ((np.arange(ns)[:, None] + 0.5) * sec + np.array(degs, np.float32)[None, :]) % 360.0
    used = []
    has = np.isfinite(U).any(1)
    start = 0 if has.all() else int(np.flatnonzero(~has)[0])
    runs, run = [], []
    for s in [(start + i) % ns for i in range(ns)] + [None]:
        if s is not None and has[s]:
            run.append(s)
        elif run:
            runs.append(run); run = []
    for run in runs:
        ends, prev = [0, len(run) - 1], [None, None]
        side = 0
        while ends[0] <= ends[1]:
            s = run[ends[side]]
            ends[side] += 1 if side == 0 else -1
            cst = U[s].copy()
            if prev[side] is not None:
                cst += LID_DETAIL_SWITCH * (np.array(degs) != prev[side])
            for c0 in used:
                cst += LID_DETAIL_REUSE * np.clip(1.0 - np.abs((src[s] - c0 + 180.0) % 360.0 - 180.0) / sec, 0.0, 1.0)
            j = int(np.argmin(cst))
            if np.isfinite(cst[j]):
                choice[int(s)] = degs[j]; used.append(float(src[s, j])); prev[side] = degs[j]
            side ^= 1
    # a sector with no donor of its own (a lid's thin end, a window half off the clean iris) takes its nearest
    # neighbour's, up to two sectors off: where that donor is not clean its weight is 0 and the averaged fill stays,
    # so the detail fades out pixel by pixel instead of stopping at a sector's edge (25 with the circle moved)
    own = dict(choice)
    for s in range(ns):
        if s not in own:
            for dd in (1, -1, 2, -2):
                if (s + dd) % ns in own:
                    choice[s] = own[(s + dd) % ns]; break
    if debug is not None:
        debug.append(dict(choice=choice, cover={int(s): round(float(cov[s].max()), 3) for s in live}, cov=cov,
                          out=out, en=en, e_ref=e_ref, degs=degs, live=live))
    if not choice:
        return None
    # the fibre band of the chosen donors over the lid (its bounding box only), mixed by the sector windows
    zone = (soft > 0) & (rho > keep) & (rho < 1.02)
    ys, xs = np.flatnonzero(zone.any(1)), np.flatnonzero(zone.any(0))
    if ys.size == 0:
        return None
    y0, y1, x0, x1 = int(ys[0]), int(ys[-1]) + 1, int(xs[0]), int(xs[-1]) + 1
    zb = zone[y0:y1, x0:x1]
    T = np.flatnonzero(zb)
    rT = rho[y0:y1, x0:x1].ravel()[T]
    aT = (np.degrees(np.arctan2(ax[y0:y1, None], ax[None, x0:x1])) % 360.0).ravel()[T]
    num = np.zeros(T.size, np.float32)
    den = np.zeros(T.size, np.float32); sq = np.zeros(T.size, np.float32)
    # donor_w (0..1, optional; glare_fill: lines out): each pixel's weight as a donor, on top of the clean map; where
    # it is low the mix fades to the fill's own detail
    ci = Image.fromarray(cw if donor_w is None else (cw * np.clip(np.asarray(donor_w, np.float32), 0.0, 1.0)))
    hi_ = Image.fromarray(hf)
    del hf
    for d in sorted(set(choice.values())):
        A = sum(win(aT, s) for s, dd in choice.items() if dd == d)
        wd = A * np.asarray(_rotate_box(ci, d, (x0, y0, x1, y1), Image.BILINEAR)).ravel()[T]
        num += wd * np.asarray(_rotate_box(hi_, d, (x0, y0, x1, y1), Image.BICUBIC)).ravel()[T]
        den += wd; sq += wd * wd
    del hi_
    dn = np.maximum(den, 1e-4)
    mix = num / dn / np.maximum(np.sqrt(sq) / dn, 0.6)
    g = np.clip(den / 0.5, 0.0, 1.0) * np.clip((rT - keep) / 0.03, 0.0, 1.0) * np.clip((1.0 - rT) / 0.08, 0.0, 1.0)
    # rotation (bicubic) and the cross-fades soften the finest detail: its typical strength is brought back to the
    # clean iris' at the same radius (median |luma| in units of that radius' spread), never down, at most x GAIN
    if (g > 0.5).sum() >= 50:
        zT = np.abs(mix) / sgb[rb[y0:y1, x0:x1].ravel()[T]]
        mix *= float(np.clip(0.6745 / max(float(np.median(zT[g > 0.5])), 1e-3), 1.0, LID_DETAIL_GAIN))
    # the fill's own detail in the same band (read on the box widened by 4 blur radii) is what the mix replaces; the
    # mix goes into each channel in the proportion of the fill's local colour, so the detail keeps the fill's hue
    m_ = int(4 * sp) + 1
    Y0, Y1, X0, X1 = max(0, y0 - m_), min(S, y1 + m_), max(0, x0 - m_), min(S, x1 + m_)
    lo_ = [_blur_f(fa[Y0:Y1, X0:X1, c], sp)[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0].ravel()[T] for c in range(3)]
    ylo = np.maximum(lo_[0] * _W_LUM[0] + lo_[1] * _W_LUM[1] + lo_[2] * _W_LUM[2], 4.0)
    res = fa.copy()
    for c in range(3):
        blk = res[y0:y1, x0:x1, c].ravel()
        blk[T] += g * (mix * np.clip(lo_[c] / ylo, 0.0, 3.0) - (blk[T] - lo_[c]))
        res[y0:y1, x0:x1, c] = blk.reshape(y1 - y0, x1 - x0)
    return res


def _rotate_box(im, deg, box, resample):
    """im.rotate(deg, resample).crop(box), computing only the box (the same affine map PIL's rotate builds)."""
    w, h = im.size
    cx, cy = w / 2.0, h / 2.0
    a = -math.radians(deg)
    m = [round(math.cos(a), 15), round(math.sin(a), 15), 0.0, round(-math.sin(a), 15), round(math.cos(a), 15), 0.0]
    m[2] = m[0] * -cx + m[1] * -cy + cx + m[0] * box[0] + m[1] * box[1]
    m[5] = m[3] * -cx + m[4] * -cy + cy + m[3] * box[0] + m[4] * box[1]
    return im.transform((box[2] - box[0], box[3] - box[1]), Image.Transform.AFFINE, m, resample)


def lid_composite(base, filled, lid_hard, lid_soft, r_px, pupil_rho=None, photo=None, glare_hard=None):
    """composite(base, filled, lid_soft), feathered in tone as well as in alpha. The fill's tone just inside its edge
    is the mean of the band it borrowed from; the photo right outside it is the darkest of the lid's shadow (or its
    wet rim), and that step, sharp over the few pixels of LID_FEATHER, was drawn as a line across the iris (19 with
    the circle 10% off, live 2026-09-24: lid19_3_studio_black.jpg). Two moves, on low frequencies only (the fibres
    on both sides stay), before the usual alpha composite:
      1) the photo within about LID_TONE_NEAR of the edge takes the tone of the photo just beyond that (LID_TONE_NEAR
         to 2x out, averaged along the edge over LID_TONE_ALONG), fading out over the same distance: the narrow dark
         band a shadow or margin line leaves hugging the edge;
      2) the step still left between the fill in a band just inside the edge and that photo in a band just outside
         it (about LID_TONE_BAND deep each) is split: the fill moves half of it one way and the photo half the other,
         each fading over about LID_TONE_REACH, so both meet at the same tone.
    photo: the image whose tone is read outside (default base; deglare passes the crop, so a reflection the model
    rebuilt is not read). The pupil disk (pupil_rho x 1.04), glare and the rim are not read, and nothing moves inside
    the pupil disk or past the rim. Bands and fades are blurs of the mask (no distance transform), worked at 512 px
    at most. No lid pixel: exactly composite(). wave-h/seam: MERGE.md has the numbers."""
    S = base.size[0]
    n = min(512, S)
    m = np.asarray(Image.fromarray(np.asarray(lid_hard, np.uint8)).resize((n, n), Image.NEAREST)) > 0
    if not m.any():
        return composite(base, filled, lid_soft)
    small = lambda im: np.asarray(im.convert("RGB").resize((n, n), Image.BOX) if n != S else im.convert("RGB"),
                                  dtype=np.float32)
    fa, pa = small(filled), small(photo if photo is not None else base)
    R = r_px / float(S) * n
    ax = (np.arange(n) - n / 2 + 0.5) / R
    rho = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    keep = max(0.25, (pupil_rho or 0.0) * 1.04)
    ring = (rho > keep + 0.03) & (rho < 0.95)
    lit = pa.sum(-1) > 12.0                                                    # not the black past the photo
    clean = lit.copy()
    if glare_hard is not None and np.any(glare_hard):
        clean &= ~(np.asarray(Image.fromarray(np.asarray(glare_hard, np.uint8)).resize((n, n), Image.BILINEAR)) > 60)
        ring &= clean
    mf = m.astype(np.float32)
    sa = max(1.0, LID_TONE_ALONG * R)
    gate = np.clip((rho - keep) / 0.03, 0.0, 1.0) * np.clip((1.0 - rho) / 0.05, 0.0, 1.0)
    # 1) the photo next to the edge takes the tone found just beyond it; its fibres (above 0.01 r) stay
    bn = _blur_f(mf, max(1.0, LID_TONE_NEAR * R))
    wf = ((~m) & (bn >= 0.02) & (bn <= 0.16) & ring & lit).astype(np.float32)  # about 1..2 LID_TONE_NEAR out
    cn = np.zeros((n, n, 3), np.float32)
    if wf.sum() >= 20:
        sf = _blur_f(wf, sa)
        fn = np.where(m, 0.0, np.clip(3.0 * _blur_f(mf, max(1.0, LID_TONE_NEAR * R / 2.0)), 0.0, 1.0))
        fn = fn * np.clip(sf / 0.05, 0.0, 1.0) * gate
        near, cw = max(1.0, 0.01 * R), clean.astype(np.float32)
        sn = _blur_f(cw, near)                          # the photo's own tone without its reflections: a patched one
        fn = fn * np.clip(sn / 0.3, 0.0, 1.0)           # is lifted from the iris round it, not pushed down by the glare
        for c in range(3):
            far = _blur_f(pa[..., c] * wf, sa) / np.maximum(sf, 1e-4)
            own = _blur_f(pa[..., c] * cw, near) / np.maximum(sn, 1e-4)
            cn[..., c] = np.clip(far - own, -LID_TONE_MAX, LID_TONE_MAX) * fn
        pa = pa + cn
    # 2) the step left between the fill just inside and that photo just outside, half off each side
    b = _blur_f(mf, max(1.0, LID_TONE_BAND * R))
    wi = (m & (b <= 0.90) & ring).astype(np.float32)                          # inside, near the edge
    wo = ((~m) & (b >= 0.10) & ring & lit).astype(np.float32)                  # outside, near the edge
    cf, cb = np.zeros((n, n, 3), np.float32), cn
    if wi.sum() >= 20 and wo.sum() >= 20:
        si, so = _blur_f(wi, sa), _blur_f(wo, sa)
        sup = np.clip(np.minimum(si, so) / 0.05, 0.0, 1.0)
        k = 2.0 * _blur_f(mf, max(1.0, LID_TONE_REACH * R / 2.0))             # 1 on the edge, 2 deep in, 0 far out
        k_in = np.clip(2.0 - k, 0.0, 1.0) * sup * gate
        k_out = np.clip(k, 0.0, 1.0) * sup * gate
        cb = cn.copy()
        for c in range(3):
            d = _blur_f(fa[..., c] * wi, sa) / np.maximum(si, 1e-4) - _blur_f(pa[..., c] * wo, sa) / np.maximum(so, 1e-4)
            d = 0.5 * np.clip(d, -LID_TONE_MAX, LID_TONE_MAX)
            cf[..., c] = -d * k_in
            cb[..., c] += d * k_out
    up = lambda a: a if n == S else np.stack(
        [np.asarray(Image.fromarray(a[..., c]).resize((S, S), Image.BILINEAR)) for c in range(3)], -1)
    try:                                    # the fibre band from single donors; on any failure the averaged fill as before
        fd = _lid_detail(photo if photo is not None else base, filled, lid_hard, lid_soft, r_px, pupil_rho, glare_hard)
    except Exception:
        fd = None
    if fd is None:
        fd = np.asarray(filled.convert("RGB").resize((S, S), Image.LANCZOS) if filled.size != base.size
                        else filled.convert("RGB"), dtype=np.float32)
    f2 = fd + up(cf)
    b2 = np.asarray(base.convert("RGB"), dtype=np.float32) + up(cb)
    a = np.asarray(lid_soft, np.float32)[..., None]
    return Image.fromarray(np.clip(b2 * (1 - a) + f2 * a, 0, 255).astype(np.uint8))


def lid_drift(crop, im, lid_hard, glare_hard, r_px):
    """How far `im` (the repaired crop) moved the colour of the lid area away from the iris' own colour: per 0.05
    band of radius, dE76 between im's median Lab inside the lid mask and the crop's median Lab of clean iris (no
    lid, no glare), or the clean iris within LID_DRIFT_ARC degrees of the lid when that is nearer, averaged over the
    bands weighted by lid pixels. The fill is borrowed from those same radii, so an honest repair stays near them.
    Measured (wave-e/eyelid drift.py): the model's lid patches read 5.2-16.7 where they looked right and 22.1 / 26.4
    where they recoloured the area (09); /api/deglare uses it as a guard on its own fill (r3/prefill3.py and
    r4/art4.py list the values)."""
    S0 = crop.size[0]
    S = min(S0, 512)                     # medians of whole bands: a half-size copy reads the same and costs a quarter
    k = S / float(S0)
    ax = (np.arange(S) - S / 2 + 0.5) / max(1.0, r_px * k)
    rho = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    blur = ImageFilter.GaussianBlur(3 * k)
    a = srgb_to_lab(np.asarray(crop.resize((S, S), Image.BOX).filter(blur), dtype=np.float32))
    b = srgb_to_lab(np.asarray(im.resize((S, S), Image.BOX).filter(blur), dtype=np.float32))
    lid = np.asarray(Image.fromarray(np.asarray(lid_hard, np.uint8)).resize((S, S), Image.NEAREST)) > 0
    clean = ~lid
    if glare_hard is not None:
        clean &= ~(np.asarray(Image.fromarray(np.asarray(glare_hard, np.uint8)).resize((S, S), Image.NEAREST)) > 0)
    # 2-degree bins of angle, for the clean iris right next to the lid at the same radius
    abin = ((np.degrees(np.arctan2(ax[:, None], ax[None, :])) + 360.0) % 360.0 / 2.0).astype(int) % 180
    near = int(LID_DRIFT_ARC / 2)
    tot, acc = 0, 0.0
    for r0 in np.arange(0.30, 0.95, 0.05):
        band = (rho >= r0) & (rho < r0 + 0.05)
        pl, cl = band & lid, band & clean
        if pl.sum() < 50 * k * k or cl.sum() < 50 * k * k: continue
        fill = np.median(b[pl], 0)
        de = float(np.sqrt(((fill - np.median(a[cl], 0)) ** 2).sum()))
        # ...or against the iris beside the lid (within LID_DRIFT_ARC of it): a lid casts its shadow on the iris round
        # it, and a fill as dark as that shadow is honest (05: 23 against the whole ring, 4-9 L* against 20-23)
        occ = np.zeros(180, bool); occ[np.unique(abin[pl])] = True
        grow = np.zeros(180, bool)
        for s_ in range(-near, near + 1): grow |= np.roll(occ, s_)
        cn = cl & grow[abin]
        if cn.sum() >= 50 * k * k:
            de = min(de, float(np.sqrt(((fill - np.median(a[cn], 0)) ** 2).sum())))
        acc += de * float(pl.sum()); tot += float(pl.sum())
    return acc / tot if tot else 0.0


# ----------------------------------------------------------------------------- fidelity
def _box_mean(a, k):
    p = k // 2
    ap = np.pad(a, p, mode="reflect")
    c = np.cumsum(np.cumsum(ap, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)

def ssim_lowfreq(a_im, b_im, r_frac, sigma=2.0, k=7):
    """Structural similarity after blurring both images to the detail level of the source. 1.0 = same structure."""
    S = min(a_im.size[0], 512)
    a = to_gray(a_im.resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(sigma)))
    b = to_gray(b_im.resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(sigma)))
    mu_a, mu_b = _box_mean(a, k), _box_mean(b, k)
    va = _box_mean(a * a, k) - mu_a ** 2; vb = _box_mean(b * b, k) - mu_b ** 2; cov = _box_mean(a * b, k) - mu_a * mu_b
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    smap = ((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (va + vb + c2))
    yy, xx = np.mgrid[0:S, 0:S]
    inside = np.sqrt((xx - S / 2) ** 2 + (yy - S / 2) ** 2) < r_frac * S * 0.95
    return float(smap[inside].mean())

# ----------------------------------------------------------------------------- pupil lock
# The image model draws the pupil at the size it expects, not the size the photo shows. On the 27 wave-c test
# renders it shrank 4 of the 7 pupils of 0.37 of the iris radius or wider (23: 0.72 -> 0.32, 24: 0.53 -> 0.40,
# 19: 0.39 -> 0.32, 12: 0.40 -> 0.34), none of the 15 narrower ones by more than 0.03, and filled the gap with iris
# the photo does not show (grey on 23: chroma_lock gives it the pupil's colourless chroma). Four renders of the
# owner's 215102 did the same (0.48-0.49 -> 0.30, 0.40, 0.40, 0.43). pupil_lock() puts the photo's pupil back.
PUPIL_LOCK_SIDE = 256        # both images are measured on a copy this size, so a 4096 master reads like its preview
PUPIL_LOCK_SECTORS = 24      # 15-degree sectors, each finds its own pupil edge; one circle is fitted through them
PUPIL_LOCK_EDGE = 0.35       # the edge: where a sector's median climbs this share of the way from the pupil to the iris
PUPIL_LOCK_EDGE_HI = 0.60    # second try when that fails: a room reflected in the top of a pupil sits over the first
                             # level (the owner's 215102: pupil 19, reflection 52, iris 107) and moves those edges in
PUPIL_LOCK_TRUE = 0.50       # the restored disk ends where the photo's edge is half way up: under an even blur the
                             # true edge (0.011-0.028 outside the PUPIL_LOCK_EDGE circle on 12, 19, 23, 24; capped at 0.03)
PUPIL_LOCK_FIT = 0.02        # a circle counts only when half of the sector edges lie this close to it (iris radii):
                             # accepted fits read 0.018 at most, circles pulled by a reflection (215102) or a lid
                             # shadow (26, 09) 0.030-0.049
PUPIL_LOCK_CONTRAST = 25.0   # iris minus pupil, grey levels: below this the pupil is not measured (as pupil_radius)
PUPIL_LOCK_RIM = 0.03        # the render is judged on the photo's pupil this far inside its edge...
PUPIL_LOCK_SHARE = 0.06      # ...and corrected only when it shows iris over more than this share of it,
PUPIL_LOCK_BAND = 0.06       # all the way round: in each of the PUPIL_LOCK_SECTORS sectors of the band this deep
PUPIL_LOCK_EVEN = 0.35       # inside its edge, iris over at least this share. A shrunk pupil leaves iris all round
                             # (lowest sector 0.43-0.93 on the 11 renders locked); a circle that sits off the pupil
                             # leaves a crescent: 0.00 on 26, 07, 09 and the owner's 215102 (the builder's circles),
                             # and at most 0.27 when a correct render's circle is moved 0.03-0.08 and grown to touch it
PUPIL_LOCK_TOL = 0.04        # its own pupil is at least this much smaller (iris radii)...
PUPIL_LOCK_INSIDE = 0.02     # ...and lies inside the photo's, to this much. Not the same centre: a model that shrinks
                             # a pupil also centres it (23 by 0.06), and an off-centre photo pupil must still count.
PUPIL_LOCK_FEATHER = 0.006   # width of the restored edge (iris radii): 3 px at 1024, 11 px on the 4096 master, as
                             # crisp as the model's own pupil edge there
PUPIL_LOCK_RUFF = 0.03       # just outside that edge the render is kept no brighter, against its iris, than the photo
                             # is there against its own, fading out over this width (iris radii): it darkens the band of
                             # the model's colourless fibres a blurred photo edge leaves round the disk (12, 19: L* 33 -> 26)
PUPIL_LOCK_TONE_MAX = 30.0   # the restored pupil is never lighter than this (the ceiling pupil_fill uses)

def _lock_lum(im):
    im = im if im.mode == "RGB" else im.convert("RGB")
    return _lum3(np.asarray(im.resize((PUPIL_LOCK_SIDE, PUPIL_LOCK_SIDE), Image.BOX)))[..., 0]

def _pupil_edges(rows, thr):
    """Each sector's pupil edge (iris radii) at brightness thr, from its radial medians; NaN where none."""
    e = np.full(len(rows), np.nan)
    for k, m in enumerate(rows):
        up = np.nan_to_num(m, nan=-1.0) > thr
        hit = np.nonzero(up[:-1] & up[1:])[0]
        if not len(hit):
            continue
        i = int(hit[0]); r = (i + 0.5) * 0.02
        if i > 0 and m[i - 1] == m[i - 1] and m[i] > m[i - 1]:
            r = (i - 0.5 + (thr - m[i - 1]) / (m[i] - m[i - 1])) * 0.02    # between this bin's centre and the last
        e[k] = r
    return e

def _pupil_fit(e):
    """Circle through the sector edges e, refitted without the sectors a lash, a lid or a glint moved:
    (cx, cy, rho, sectors kept, median distance of all the edges from it) or None."""
    ns = len(e); ok = e == e
    if ok.sum() < ns // 2:
        return None
    t = ((np.arange(ns) + 0.5) / ns * 2 * math.pi - math.pi)[ok]
    p = np.c_[e[ok] * np.cos(t), e[ok] * np.sin(t)]; keep = np.ones(len(p), bool)
    for _ in range(4):
        q = p[keep]
        sol = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q ** 2).sum(1), rcond=None)[0]
        cx, cy = float(sol[0]), float(sol[1]); rho = math.sqrt(max(float(sol[2]) + cx * cx + cy * cy, 1e-9))
        res = np.abs(np.hypot(p[:, 0] - cx, p[:, 1] - cy) - rho)
        keep = res <= max(0.03, 2.5 * float(np.median(res[keep])))
        if keep.sum() < ns // 2:
            return None
    return cx, cy, rho, int(keep.sum()), float(np.median(res))

def pupil_circle(lum, r_frac=None):
    """(cx, cy, rho, edge) of the dark pupil of a square iris image (or its _lock_lum luminance), in iris radii from
    the frame centre, or None when there is no dark centre with a clear, round edge. Unlike pupil_radius() it reads
    out to 0.94 of the iris, so a wide pupil with a thin ring is measured too, and it finds an off-centre pupil (30:
    0.12 right, 0.10 up). rho: where each sector's median brightness climbs PUPIL_LOCK_EDGE of the way from the
    pupil core to the iris; edge: the same circle at PUPIL_LOCK_TRUE. When the rho edges do not make one circle
    (PUPIL_LOCK_FIT), the edges at PUPIL_LOCK_EDGE_HI are tried, which a reflection inside the pupil does not
    reach, and that circle steps back in by the usual distance between the levels; if they do not make one circle
    either, None: a lid shadow is not a pupil."""
    if isinstance(lum, Image.Image):
        lum = _lock_lum(lum)
    r_frac = r_frac or iris_radius_frac()
    n = lum.shape[0]
    ax = (np.arange(n) - n / 2 + 0.5) / (r_frac * n)
    rr = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    ins = rr < 0.94
    v, b = lum[ins], (rr[ins] / 0.02).astype(np.int32)
    s = ((np.arctan2(ax[:, None], ax[None, :])[ins] + math.pi) / (2 * math.pi) * PUPIL_LOCK_SECTORS).astype(np.int32)
    s %= PUPIL_LOCK_SECTORS
    nb, ns = 47, PUPIL_LOCK_SECTORS
    o = np.argsort(b, kind="stable"); bs, vs = b[o], v[o]
    cut = np.searchsorted(bs, np.arange(nb + 1))
    med = np.array([np.median(vs[cut[i]:cut[i + 1]]) if cut[i + 1] - cut[i] > 12 else np.nan for i in range(nb)])
    near = rr[ins] < 0.25
    if not near.any() or np.isnan(med[10:]).all():
        return None
    core, iris = float(np.percentile(v[near], 10)), float(np.nanpercentile(med[10:], 90))
    if core > 45.0 or iris - core < PUPIL_LOCK_CONTRAST:
        return None
    o = np.argsort(s * nb + b, kind="stable"); ks, vs = (s * nb + b)[o], v[o]
    cut = np.searchsorted(ks, np.arange(ns * nb + 1))
    rows = [np.array([np.median(vs[cut[k * nb + i]:cut[k * nb + i + 1]]) if cut[k * nb + i + 1] - cut[k * nb + i] >= 3
                      else np.nan for i in range(nb)]) for k in range(ns)]
    e = _pupil_edges(rows, core + PUPIL_LOCK_EDGE * (iris - core))
    et = _pupil_edges(rows, core + PUPIL_LOCK_TRUE * (iris - core))
    fit = _pupil_fit(e)
    if fit is None or fit[4] > PUPIL_LOCK_FIT:
        e2 = _pupil_edges(rows, core + PUPIL_LOCK_EDGE_HI * (iris - core))
        f2, gap = _pupil_fit(e2), e2 - e
        if f2 is None or f2[4] > PUPIL_LOCK_FIT or f2[3] < 3 * ns // 4 or (gap == gap).sum() < ns // 2:
            return None
        fit = (f2[0], f2[1], f2[2] - float(np.nanpercentile(gap, 25)))   # a reflection sector only widens the gap
        edge = f2[2] - float(np.nanpercentile(e2 - et, 25)) if ((e2 - et) == (e2 - et)).sum() >= ns // 2 else fit[2]
    else:
        edge = fit[2] + float(np.nanmedian(et - e)) if ((et - e) == (et - e)).sum() >= ns // 2 else fit[2]
    cx, cy, rho = fit[:3]
    if not 0.08 <= rho <= 0.95 or math.hypot(cx, cy) > 0.25:
        return None
    return cx, cy, rho, max(rho, min(edge, rho + 0.03))     # a slow climb is a dark inner iris, not the pupil

PUPIL_HAZE_GAIN = 3.0        # colour pupil map: a*b* distance from the pupil's colour, x this, as grey levels, so the
                             # contrast floor (PUPIL_LOCK_CONTRAST 25) asks for an iris 8.3 chroma units off the pupil

def pupil_circle_chroma(im, r_frac=None):
    """pupil_circle() read from colour instead of brightness, on a square iris image. A haze over the pupil (the sky or
    the room mirrored on the cornea: live 19 and wave-c 07, 08, 12, blue or teal) is as bright as the iris in a lid's
    shadow, so the brightness edges scatter and pupil_circle() finds none, but it is colourless or cool while the iris
    keeps its pigment's hue even in shadow (19: a* 0 and b* -5 in the haze, a* +13 in the shadowed iris above it,
    +27 below). The map is every pixel's (a*, b*) distance from the median colour of the frame centre (inside 0.25
    iris radii), x PUPIL_HAZE_GAIN. Small pupils, whose colour does not hold that centre, read None (06, 21, 29)."""
    r_frac = r_frac or iris_radius_frac()
    n = PUPIL_LOCK_SIDE
    lab = srgb_to_lab(np.asarray(im.convert("RGB").resize((n, n), Image.BOX)))
    ax = (np.arange(n) - n / 2 + 0.5) / (r_frac * n)
    c = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2) < 0.25
    a0, b0 = float(np.median(lab[..., 1][c])), float(np.median(lab[..., 2][c]))
    return pupil_circle(np.clip(np.hypot(lab[..., 1] - a0, lab[..., 2] - b0) * PUPIL_HAZE_GAIN, 0, 255), r_frac)

def pupil_lock(out, src, r_frac=None):
    """Keep the photo's pupil in the model's render: the model may sculpt the iris, it may not paint iris where the
    photo shows the pupil. src is the image the model was given. Only when the render shows iris over more than
    PUPIL_LOCK_SHARE of the photo's pupil, all the way round it (PUPIL_LOCK_EVEN), and its own pupil is
    PUPIL_LOCK_TOL smaller and inside the photo's (PUPIL_LOCK_INSIDE), is that disk, out to the photo's true edge,
    taken back to the render's own pupil black (never lighter than PUPIL_LOCK_TONE_MAX) over a PUPIL_LOCK_FEATHER
    edge, with the PUPIL_LOCK_RUFF band outside it; pixels already darker keep their value. Any other render is
    returned as it came, the same object."""
    r_frac = r_frac or iris_radius_frac()
    ys = _lock_lum(src)
    photo = pupil_circle(ys, r_frac)
    if photo is None:
        return out
    cx, cy, rho, edge = photo
    y = _lock_lum(out)
    ax = (np.arange(PUPIL_LOCK_SIDE) - PUPIL_LOCK_SIDE / 2 + 0.5) / (r_frac * PUPIL_LOCK_SIDE)
    d = np.sqrt((ax[None, :] - cx) ** 2 + (ax[:, None] - cy) ** 2)
    disk = d < rho - PUPIL_LOCK_RIM
    ring = (d > rho + 0.05) & (np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2) < 0.90)
    if disk.sum() < 20 or ring.sum() < 50:
        return out
    lo = float(np.percentile(y[disk], 5))
    lit = y > lo + 0.5 * max(float(np.median(y[ring])) - lo, 20.0)
    painted = lit[disk]
    share = float(painted.mean())
    if share <= PUPIL_LOCK_SHARE:
        return out
    band, ns = (d > rho - PUPIL_LOCK_BAND) & (d < rho), PUPIL_LOCK_SECTORS
    sec = ((np.arctan2(ax[:, None] - cy, ax[None, :] - cx) + math.pi) / (2 * math.pi) * ns).astype(np.int32)[band] % ns
    even = float(np.min(np.bincount(sec, weights=lit[band].astype(np.float64), minlength=ns) / np.maximum(np.bincount(sec, minlength=ns), 1)))
    if even < PUPIL_LOCK_EVEN:
        return out
    own = pupil_circle(y, r_frac)
    if own is not None and (own[2] > rho - PUPIL_LOCK_TOL
                            or math.hypot(own[0] - cx, own[1] - cy) + own[2] > rho + PUPIL_LOCK_INSIDE):
        return out
    dark = y[disk][~painted]
    tone = min(float(np.median(dark)) if dark.size > 20 else lo, PUPIL_LOCK_TONE_MAX)
    pcore, pring = float(np.percentile(ys[disk], 10)), float(np.median(ys[ring]))
    S = out.size[0]; R = r_frac * S; w, wr = max(PUPIL_LOCK_FEATHER * R, 1.5), PUPIL_LOCK_RUFF * R
    x0, y0, ep = S / 2 + cx * R, S / 2 + cy * R, edge * R
    c0, r0 = max(0, int(x0 - ep - wr) - 1), max(0, int(y0 - ep - wr) - 1)
    c1, r1 = min(S, int(math.ceil(x0 + ep + wr)) + 2), min(S, int(math.ceil(y0 + ep + wr)) + 2)
    blk = np.array(out.convert("RGB").crop((c0, r0, c1, r1)))
    k = src.size[0] / S                    # the photo, sampled on the render's pixels (the 4096 master's is 1024)
    sp = np.asarray(src.convert("RGB").resize((c1 - c0, r1 - r0), Image.BILINEAR, box=(c0 * k, r0 * k, c1 * k, r1 * k)))
    dx2 = (np.arange(c0, c1) + 0.5 - x0) ** 2
    for a0, a1 in _row_chunks(r1 - r0, c1 - c0):
        dd = np.sqrt(dx2[None, :] + ((np.arange(r0 + a0, r0 + a1) + 0.5 - y0) ** 2)[:, None])
        a = 0.5 - 0.5 * np.cos(np.clip((ep + w / 2 - dd) / w, 0.0, 1.0) * math.pi)
        q = np.clip((_lum3(sp[a0:a1])[..., 0] - pcore) / max(pring - pcore, 1.0), 0.0, 1.0)   # the photo: 0 pupil, 1 iris
        a = np.maximum(a, (0.5 + 0.5 * np.cos(np.clip((dd - ep) / wr, 0.0, 1.0) * math.pi)) * (1.0 - q))
        f = blk[a0:a1].astype(np.float32)
        blk[a0:a1] = np.clip(f - a[..., None] * np.maximum(f - tone, 0.0) + 0.5, 0, 255).astype(np.uint8)
    res = out.convert("RGB")               # a copy: the render passed in is not changed
    res.paste(Image.fromarray(blk), (c0, r0))
    print("snapeyes pupil lock " + json.dumps({"photo": [round(cx, 3), round(cy, 3), round(rho, 3)], "edge": round(edge, 3),
                                               "painted_share": round(share, 3), "lowest_sector": round(even, 2), "tone": round(tone, 1),
                                               "render_rho": None if own is None else round(own[2], 3)}), flush=True)
    return res

# ----------------------------------------------------------------------------- super-resolution (Real-ESRGAN general x4v3, ONNX, CPU)
_SR = None
_SR_LOCK = threading.Lock()        # the lazy build is not atomic: two racing invocations keep two arenas alive
_SR_GATE = threading.Semaphore(1)  # one x4 pass at a time: three concurrent runs exceed the 1024 MB function

def sr_x4(im):
    global _SR
    import onnxruntime as ort
    with _SR_LOCK:
        if _SR is None:
            so = ort.SessionOptions(); so.intra_op_num_threads = 2
            _SR = ort.InferenceSession(os.path.join(ASSETS, "models", "realesr_general_x4v3.onnx"), so, providers=["CPUExecutionProvider"])
    a = (np.asarray(im.convert("RGB")).astype(np.float32) / 255.0).transpose(2, 0, 1)[None]
    with _SR_GATE:
        y = _SR.run(None, {"input": a})[0][0]
    return Image.fromarray((np.clip(y, 0, 1).transpose(1, 2, 0) * 255).astype(np.uint8))

# ----------------------------------------------------------------------------- composition
def _font(name, size, weight=None):
    f = ImageFont.truetype(os.path.join(ASSETS, "fonts", name), size)
    if weight:
        try: f.set_variation_by_name(weight)
        except Exception: pass
    return f

_W_LUM = np.array([0.299, 0.587, 0.114], dtype=np.float32)

def _lum3(a):
    """(a * W_LUM).sum(axis=2, keepdims=True) for RGB pixels (float32, or uint8 taken as float32), without
    numpy's slow reduction over a length-3 axis. numpy sums that axis as (r + g) + b; so does this, with
    the same float32 products, so the result is bit-identical (the 1024 px regression renders prove it)."""
    ch = [a[..., i] if a.dtype == np.float32 else a[..., i].astype(np.float32) for i in range(3)]
    return ((ch[0] * _W_LUM[0] + ch[1] * _W_LUM[1]) + ch[2] * _W_LUM[2])[..., None]

def _soft_shoulders_inplace(arr, toe=18.0, shoulder=208.0, lo=2.0, hi=253.0):
    """soft_shoulders() written into arr itself. The two masks cannot overlap (a value above the shoulder
    stays above it), so each pixel gets exactly the number the copying version gives."""
    hiM = arr > shoulder
    if hiM.any():
        span = max(hi - shoulder, 1e-3)
        arr[hiM] = shoulder + span * (1.0 - np.exp(-(arr[hiM] - shoulder) / span))
    loM = arr < toe
    if loM.any():
        span = max(toe - lo, 1e-3)
        arr[loM] = toe - span * (1.0 - np.exp(-(toe - arr[loM]) / span))
    return arr

def soft_shoulders(arr, toe=18.0, shoulder=208.0, lo=2.0, hi=253.0):
    """Roll the tails off instead of clipping them.

    Sculpting pushes some fibres past the rails, and a clipped fibre is not contrast, it is destroyed detail.
    Measured in the true iris ring, the shipping grade clipped 7.1% of it; eleven professional prints clip
    0.00-0.03%. This maps everything above the shoulder and below the toe asymptotically towards the limits,
    so nothing ever lands on them and the midtones are untouched."""
    out = arr.copy()
    hiM = arr > shoulder
    if hiM.any():
        span = max(hi - shoulder, 1e-3)
        out[hiM] = shoulder + span * (1.0 - np.exp(-(arr[hiM] - shoulder) / span))
    loM = arr < toe
    if loM.any():
        span = max(toe - lo, 1e-3)
        out[loM] = toe - span * (1.0 - np.exp(-(toe - arr[loM]) / span))
    return out

CHROMA_LIFT_CAP = 2.5        # the photo's chroma is scaled by the model's local brightness lift, at most this much
CHROMA_LIFT_SIGMA = 6 / 1024  # low-pass for that lift, as a share of the side (6 px on a 1024 render)
CHROMA_DARK = (50.0, 90.0)    # photo luma (low-passed) where the scaling applies fully / not at all: darkness
                              # compresses a photo's chroma, a normally lit photo already has its true colour
UNLIT_DARK = (14.0, 34.0)     # the render's luma (low-passed): a black pupil at or below the first, no longer one from the second...
UNLIT_GAP = (20.0, 45.0)      # ...and the photo lighter than it by this much there: none at the first, full from the second
REFL_BLUE = (4.0, 10.0)       # Cb/Cr units towards blue-cyan beyond the radial median: none below, full above
REFL_LIFT = (6.0, 20.0)       # luma above the radial median: a reflection always adds light
REFL_IRIS_BLUE = (-2.0, 4.0)  # the iris's own blue-cyan lean: full correction at or below the first, none above the second
REFL_SKY = (11.0, 17.0)       # ...unless the patch is this much bluer than its radius, on an iris of any colour: no iris has the sky's blue beside its own
                              # (2027-01-01, the owner's green eye by a window: the sky over his pupil, 21 units bluer than his iris, came out as blue
                              # fibres; his iris itself reads at most 7 over its radius)
# The rest of a reflection on the lid-shaded top (_shaded_reflection). Each pair: none at or below, full at or above.
REFL_SHADE = (0.0, 6.0)          # the pixel's own blue-cyan lean, (Cb - Cr) / sqrt 2
REFL_SHADE_LIGHT = (-2.0, 0.0)   # the lit core's lean minus the pixel's: a veil is never bluer than the light it comes from
REFL_SHADE_TOP = (0.0, 0.5)      # cosine of the pixel's angle from 12 o'clock: none at 3 and 9 o'clock, full from 10 to 2
REFL_SHADE_RR = (0.40, 0.48)     # its radius: a rendered pupil larger than the photo's stays out (test photo 13)
REFL_SHADE_DARK = (-10.0, -4.0)  # its luma against the median of its radius
REFL_SHADE_CORE = (0.65, 0.85)   # its luma as a share of the iris's median: the photo's pupil edge stays out
REFL_SHADE_IRIS = (-14.0, -8.0)  # the lean of the iris's warmer half: full at or below the first, none above the second
REFL_SHADE_SEED = 24.0           # the lit core: a patch (2% of the side) this much brighter than its radius, and bluer


def _radial_median(plane, rr, mask, edges):
    """Median of `plane` in each radial band (under `mask`), interpolated back onto every pixel."""
    cs, ms = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        sel = mask & (rr >= a) & (rr < b)
        if sel.sum() > 30:
            cs.append((a + b) / 2); ms.append(float(np.median(plane[sel])))
    if len(cs) < 2:
        return np.full(plane.shape, float(np.median(plane[mask])) if mask.any() else 0.0, np.float32)
    return np.interp(rr, cs, ms).astype(np.float32)


def reflection_chroma(y, cb, cr, r_frac=None):
    """How much of each pixel's colour is a reflection of the room rather than the iris, 0..1.

    A window or the sky mirrored on the cornea adds light and pulls the colour towards blue-cyan (or towards
    neutral, which on a brown or green iris is the same direction). chroma_lock copied that colour into the
    artwork as blue and violet fibres (6 of 27 licensed test photos). Pigment is the opposite case: the yellow
    and amber patches of a light eye are also brighter than their surroundings, but they sit on the yellow-red
    side, so they are never touched. Judged against the median of the same radius, so an iris whose colour
    changes from the pupil outwards (a brown ring around a green iris) is not mistaken for a reflection."""
    S = y.shape[0]
    r_frac = r_frac or iris_radius_frac()
    yy, xx = np.ogrid[0:S, 0:S]
    rr = (np.sqrt((xx - S / 2 + 0.5) ** 2 + (yy - S / 2 + 0.5) ** 2) / (r_frac * S)).astype(np.float32)
    iris = (rr > 0.30) & (rr < 0.98)
    edges = np.arange(0.30, 1.00, 0.05)
    dcb = cb - _radial_median(cb, rr, iris, edges)
    dcr = cr - _radial_median(cr, rr, iris, edges)
    lift = y - _radial_median(y, rr, iris, edges)
    blue = (dcb - dcr) / np.sqrt(2.0)                 # projection on the blue-cyan direction (Cb up, Cr down)
    b0, b1 = REFL_BLUE; l0, l1 = REFL_LIFT
    # judged only inside 0.90 of the radius: beyond it lie the pale limbus and sclera, which the artwork trims
    tb = np.clip((blue - b0) / (b1 - b0), 0, 1) * ((rr > 0.30) & (rr < 0.90))
    lit = np.clip((lift - l0) / (l1 - l0), 0, 1)
    w = tb * np.maximum(lit, _shaded_reflection(y, cb, cr, rr, lift, tb))
    # On a blue or grey-blue iris a bluer, brighter patch is as likely its own light fibres as a reflection, and a
    # blue reflection does no harm there anyway. Measured along the same blue-cyan axis: 27 brown test eyes read
    # -47 to -2, the owner's blue-green eye in daylight +18, the site's sample eye +11. Full correction at -2 and
    # below, none from +4 up.
    core = (rr > 0.35) & (rr < 0.88)
    if core.any():
        iris_blue = float((np.median(cb[core]) - np.median(cr[core])) / np.sqrt(2.0))
        w = w * float(np.clip((REFL_IRIS_BLUE[1] - iris_blue) / (REFL_IRIS_BLUE[1] - REFL_IRIS_BLUE[0]), 0.0, 1.0))
        sky = np.clip((blue - REFL_SKY[0]) / (REFL_SKY[1] - REFL_SKY[0]), 0, 1) * ((rr > 0.16) & (rr < 0.90))
        w = np.maximum(w, sky * lit)
    # a reflection is a soft patch, not a pixel: smooth the weight so fibres inside it are treated alike
    return np.clip(_blur_f(w.astype(np.float32), max(1.0, S * 0.006)) * 1.3, 0, 1), rr, iris, edges


def _shaded_reflection(y, cb, cr, rr, lift, tb, n=128):
    """The rest of a reflection that lies on the lid-shaded top of the iris, 0..1. Test photo 14: a lamp over the upper
    half kept 40% of it blue, because only its lit core is brighter than the median of its radius. The rest counts
    as the same reflection when it leans blue-cyan in absolute terms (on an iris that is warm on its warmer half), is
    no bluer than that lit core, and is connected to it through pixels that are the same. A blue sector of the iris
    itself (sectoral heterochromia) is left as before unless it touches a lit core at least as blue as it is. The
    patch-scale tests run on an n x n grid (a reflection is a patch, and it keeps the cost to a few hundredths of a s)."""
    S = y.shape[0]
    ramp = lambda v, a: np.clip((v - a[0]) / (a[1] - a[0]), 0, 1)
    lo = lambda a: _resize_plane(a, n, Image.BOX)
    def grid(m):                      # centred coordinates on an m x m grid: x to the right, y up
        yy, xx = np.ogrid[0:m, 0:m]
        return xx - m / 2 + 0.5, m / 2 - 0.5 - yy
    xl, yl = grid(n)
    top_lo = ramp(yl / np.maximum(np.hypot(xl, yl), 1e-6), REFL_SHADE_TOP)
    seed = (_blur_f(lo(lift), n * 0.02) > REFL_SHADE_SEED) & (_blur_f(lo(tb), n * 0.02) > 0.5) & (top_lo > 0)
    core = lo(((rr > 0.35) & (rr < 0.88)).astype(np.float32)) > 0.5
    if not (core.any() and seed.any()):
        return np.zeros_like(y)
    lean = (cb - cr) / np.sqrt(2.0)
    lean_lo = lo(lean)
    sec = (np.floor(np.arctan2(xl, yl) / (np.pi / 6)) % 12).astype(np.int8)
    med = sorted(float(np.median(lean_lo[core & (sec == k)])) for k in range(12) if (core & (sec == k)).any())
    warm = float(np.median(med[:max(1, len(med) // 2)]))   # the warmer half of 12 sectors: a reflection may cover the rest
    gate = float(np.clip((REFL_SHADE_IRIS[1] - warm) / (REFL_SHADE_IRIS[1] - REFL_SHADE_IRIS[0]), 0.0, 1.0))
    if gate <= 0.0:
        return np.zeros_like(y)
    light = float(np.median(lean_lo[seed]))                # the lit core shows the light's own colour best
    x, yup = grid(S)
    top = ramp(yup / np.maximum(np.hypot(x, yup), 1e-6), REFL_SHADE_TOP)
    own = ramp(lean, REFL_SHADE) * ramp(light - lean, REFL_SHADE_LIGHT) * ramp(rr, REFL_SHADE_RR) * top
    ok = lo(tb * own) > 0.5
    g = seed & ok
    for _ in range(4 * n):            # grow the lit cores through the connected pixels that may be their veil
        h = _grow_mask(g, 3) & ok
        if (h == g).all():
            break
        g = h
    joined = np.clip(_resize_plane(g.astype(np.float32), S, Image.BILINEAR), 0, 1)
    core_y = max(1.0, float(np.median(lo(y)[core])))
    return own * joined * gate * ramp(lift, REFL_SHADE_DARK) * ramp(y / core_y, REFL_SHADE_CORE)


CHROMA_STATS_SIDE = 1024     # the colour correction maps are computed at most at this size, then stretched
# The pupil rim (_pupil_rim): where the model painted iris over the photo's pupil or its blurred edge, the photo's
# colour there is the pupil's (a grey or blue-cyan haze), and the lock put it on the model's bright fibres: a grey or
# blue ring round the pupil of warm eyes (19, 09, 25; the owner's screenshots 2026-09-25). There the colour of the iris
# next to the pupil is used instead. Each pair: none at or below the first, full at or above the second, unless noted.
PUPIL_RIM_REACH = (0.05, 0.09)   # iris radii past the photo pupil's edge: full up to the first, none from the second
PUPIL_RIM_RING = (0.06, 0.16)    # the colour given back: the locked chroma over this ring past that edge, its median
PUPIL_RIM_SECTORS = 24           # in each of these sectors round the photo pupil (one median for the whole ring left
                                 # a paler arc where the iris is yellower than the ring's median, fresh 09), blended
PUPIL_RIM_LOCAL_SHARE = (0.65, 0.95)  # into the whole ring's median when the sector's colour lies at most the first
PUPIL_RIM_LOCAL_ACROSS = (0.0, 0.10)  # share along it (full, none from the second), or across it towards blue-cyan
                                 # (none at the first, full from the second): the haze or a reflection reaches past the
                                 # pupil in that sector, and its colour is not the iris' either
PUPIL_RIM_DARK = (0.60, 0.85)    # the photo's low-passed luma as a share of its ring's: the photo's pupil or its
                                 # blurred edge, whose colour is not the iris' at all, fully at or below the first, not
                                 # at or above the second
PUPIL_RIM_DARK_COUNT = 0.80      # ...and for PUPIL_RIM_COUNT a pixel below this share is the photo's pupil or its edge
PUPIL_RIM_LIT = (0.20, 0.40)     # the render's low-passed luma as a share of its ring's: for PUPIL_RIM_COUNT and
                                 # PUPIL_RIM_CRESCENT a pixel above the middle is iris the render keeps lit
PUPIL_RIM_SHARE = (0.35, 0.65)   # a pixel's chroma along its sector's colour (1 as that colour, 0 neutral, below 0 the
                                 # opposite hue): full at or below the first, none at or above the second
PUPIL_RIM_ACROSS = (0.10, 0.20)  # ...or its chroma across that colour, towards blue-cyan, as a share of it: the teal
                                 # haze of 09 leaves the iris its yellow but turns it cyan (a* -9 against -6)
PUPIL_RIM_GROW = 4 / 1024        # the pixels so chosen, grown by about this much (share of the side): the edge of a
                                 # grey or cyan patch is part grey, and left alone it drew a thin line round the pupil
PUPIL_RIM_TONE = (0.12, 0.40)    # the render's own luma as a share of the ring's low-passed luma: the colour given
                                 # back is neutral at or below the first and whole at or above the second...
PUPIL_RIM_AMONG = (0.60, 0.85)   # ...or when the pixel's low-passed luma is this share of the ring's: a dark fibre gap
                                 # among lit iris keeps the whole colour, as the lock gives it everywhere else, while
                                 # the dark edge of the render's own pupil goes neutral (whole iris colour there read
                                 # as a dark red or navy hairline round the pupil, 18 and 09)
PUPIL_RIM_COUNT = (650.0, 1150.0)  # the guard: pixels (per 1024 x 1024) within 0.07 of the photo pupil's edge,
                                 # photo-dark (PUPIL_RIM_DARK_COUNT), lit in the render and on the far side of neutral
                                 # against the whole ring's median (share < 0). Renders with a visible grey or blue rim
                                 # read 1181-37800, clean ones 0-617, the owner's eyes 0 and the samples 0-103 (wave-k
                                 # trig3.py). A cyan turn alone does not count: the owner's hazel eyes and the amber
                                 # sample show as many such pixels as the arc on a fresh render of 09, which...
PUPIL_RIM_CRESCENT = (1000.0, 1800.0)  # ...the crescent count finds instead: when the render's own pupil does not lie
                                 # inside the photo's (pupil_lock's PUPIL_LOCK_INSIDE test fails, so pupil_lock leaves
                                 # the render as it is), the pixels (per 1024 x 1024) the render keeps lit that lie
                                 # inside the photo pupil's edge and outside the render pupil's, both by
                                 # PUPIL_RIM_CRESCENT_IN. The model re-centred an off-centre pupil and drew iris over
                                 # one side of the photo's: fresh 09 912-3864 (its grey-cyan arc), 18 3306 (a grey
                                 # crescent), other 09 renders 4117-13246; every other render whose pupil is not inside
                                 # the photo's reads 0-852, and a pupil the model only shrank (the owner's 215102 and
                                 # 215208) lies inside it: not counted
PUPIL_RIM_CRESCENT_IN = 0.02     # iris radii
PUPIL_RIM_CRESCENT_OFF = (600.0, 1000.0)  # ...or a thinner crescent (margins PUPIL_RIM_CRESCENT_OFF_IN) counted only
PUPIL_RIM_CRESCENT_OFF_IN = 0.01  # where its colour is off (PUPIL_RIM_SHARE, PUPIL_RIM_ACROSS) against its sector's:
                                 # three fresh 09 draws 1297-2393, 18 5891; every render the other counts leave alone
                                 # 0-280. Below the first of all three nothing changes; the largest ramp is the guard's
                                 # strength


def _chroma_maps(Y, Ys, CB, CR, r_frac=None):
    """(reflection weight or None, iris Cb and Cr of each radius or None, chroma gain), all at the planes' size."""
    w, rr, iris, edges = reflection_chroma(Ys, CB, CR, r_frac)
    if float(w.max()) > 0.01:
        keep = iris & (w < 0.05)
        mcb, mcr = _radial_median(CB, rr, keep, edges), _radial_median(CR, rr, keep, edges)
    else:
        w = mcb = mcr = None
    sig = max(1.0, Y.shape[0] * CHROMA_LIFT_SIGMA)
    Ys_lo = _blur_f(Ys, sig)
    k = np.clip((_blur_f(Y, sig) + 4.0) / (Ys_lo + 4.0), 1.0, CHROMA_LIFT_CAP)
    # only where the photo itself is dark: a well-lit photo already carries its true colour, and scaling it by the
    # model's brightening over-saturated the owner's own eye (ring C 13.6 -> 21.8 against about 17 in his sharp shot)
    d0, d1 = CHROMA_DARK
    k = 1.0 + (k - 1.0) * np.clip((d1 - Ys_lo) / max(d1 - d0, 1e-3), 0.0, 1.0)
    # black holds no colour: where the render is as dark as a pupil and the photo is light, the photo's colour is the reflection's
    Y_lo = _blur_f(Y, sig)
    u0, u1 = UNLIT_DARK; g0, g1 = UNLIT_GAP
    k = k * (1.0 - np.clip((u1 - Y_lo) / (u1 - u0), 0.0, 1.0) * np.clip((Ys_lo - Y_lo - g0) / (g1 - g0), 0.0, 1.0))
    return w, mcb, mcr, k.astype(np.float32)


# The same on a blue, grey or green iris (2026-12-31, the owner's own green eye: a violet arc over the pupil), which _pupil_rim leaves alone: only
# where the PHOTO is dark (its pupil, wider or higher than the one the model drew) and the render shows lit iris. The dark pixels' colour is the
# sensor's noise, a violet that the brightness lift makes up to 2.5 times stronger; there the iris' colour just beyond the dark takes its place.
COOL_RIM_RHO = 0.68              # nothing beyond this radius: a lid's shadow is not the pupil
COOL_RIM_LIT = 0.80              # iris the colour is read from: at least this share of the ring's light in the photo
COOL_RIM_FALL = 0.07             # ...the nearer to the dark edge the more it counts (iris radii)
COOL_RIM_SECTORS = (72, 14.0)    # read per angle, blended over this many degrees
COOL_RIM_OFF = 4.0               # a pixel's colour is off this far (Cb/Cr units) from the iris' there
COOL_RIM_COUNT = (400.0, 900.0)  # the guard: so many such pixels (per 1024 x 1024), none at the first, full from the second


def _cool_rim(Y, Ys, CB, CR, r_frac, strength):
    """(weight, Cb, Cr) for the dark of the photo's pupil under iris the render drew, on a cool iris; None when there is nothing to do."""
    n = Y.shape[0]
    ax = (np.arange(n) - n / 2 + 0.5) / (r_frac * n)
    rr = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2).astype(np.float32)
    ramp = lambda a, lo, hi: np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    sig = max(1.0, n * CHROMA_LIFT_SIGMA)
    yl, ysl = _blur_f(Y, sig), _blur_f(Ys, sig)
    band = (rr > 0.55) & (rr < 0.85)
    ry, rys = max(float(np.median(yl[band])), 1.0), max(float(np.median(ysl[band])), 1.0)
    q = ysl / rys
    dark = (1.0 - ramp(q, *PUPIL_RIM_DARK)) * (1.0 - ramp(rr, COOL_RIM_RHO - 0.06, COOL_RIM_RHO))
    lit = ramp(yl / ry, *PUPIL_RIM_LIT)
    cand = (dark > 0.5) & (lit > 0.5)
    px = (1024.0 / n) ** 2
    if cand.sum() * px < COOL_RIM_COUNT[0]:
        return None
    ns, deg = COOL_RIM_SECTORS
    sec = ((np.arctan2(ax[:, None], ax[None, :]) / (2 * math.pi) % 1.0) * ns).astype(np.int32) % ns
    edge = np.zeros(ns, np.float32)
    np.maximum.at(edge, sec[cand], rr[cand])
    edge = np.maximum(edge, float(np.percentile(rr[cand], 50)))
    free = (q > COOL_RIM_LIT) & (rr < 0.90) & (rr > edge[sec])
    if free.sum() < 200:
        return None
    wt = np.exp(-(rr[free] - edge[sec[free]]) / COOL_RIM_FALL)
    d = np.minimum(np.arange(ns), ns - np.arange(ns)) * 360.0 / ns
    kern = np.fft.rfft(np.exp(-0.5 * (d / deg) ** 2))
    turn = lambda v: np.fft.irfft(np.fft.rfft(np.bincount(sec[free], weights=wt * v, minlength=ns)) * kern, n=ns)
    den = np.maximum(turn(np.ones(int(free.sum()))), 1e-6)
    lu, lv = turn(CB[free] - 128.0) / den, turn(CR[free] - 128.0) / den
    t = (np.arctan2(ax[:, None], ax[None, :]) / (2 * math.pi) % 1.0) * ns - 0.5
    k0 = np.floor(t).astype(np.int32); f = (t - k0).astype(np.float32); k0 %= ns; k1 = (k0 + 1) % ns
    U = (lu[k0] * (1.0 - f) + lu[k1] * f).astype(np.float32)
    V = (lv[k0] * (1.0 - f) + lv[k1] * f).astype(np.float32)
    off = float((cand & (np.hypot(CB - 128.0 - U, CR - 128.0 - V) > COOL_RIM_OFF)).sum()) * px
    gate = float(ramp(off, *COOL_RIM_COUNT)) * strength
    if gate <= 0.0:
        return None
    w = np.clip(_blur_f(dark.astype(np.float32), max(1.0, n * PUPIL_RIM_GROW)) * 1.3, 0.0, 1.0) * gate
    cf = np.maximum(ramp(Y / ry, *PUPIL_RIM_TONE), ramp(yl / ry, *PUPIL_RIM_AMONG))   # neutral on the render's own dark pupil, as in _pupil_rim
    return w.astype(np.float32), (128.0 + U * cf).astype(np.float32), (128.0 + V * cf).astype(np.float32)


def _pupil_rim(src, Y, Ys, CB, CR, r_frac=None):
    """(weight, Cb, Cr) planes for the pupil rim, or None when there is nothing to do. src: the photo; Y, Ys: the
    render's and the photo's luma; CB, CR: the locked chroma, all at one size. Near the photo's pupil (PUPIL_RIM_REACH
    past its edge; pupil_circle, or pupil_circle_chroma for a hazy pupil brightness cannot read), a pixel whose locked
    colour lies less than PUPIL_RIM_SHARE along the colour of the iris ring just beyond at its own angle
    (PUPIL_RIM_RING, PUPIL_RIM_SECTORS), or more than PUPIL_RIM_ACROSS across it towards blue-cyan, or where the photo
    is still its pupil or the pupil's blurred edge (PUPIL_RIM_DARK), takes that colour, grown by PUPIL_RIM_GROW and
    faded to neutral on the render's own dark pupil edge (PUPIL_RIM_TONE): there the photo shows its pupil, its haze or
    a reflection on the cornea, not the iris. Only on a warm iris (reflection_chroma's REFL_IRIS_BLUE measure: a blue
    or grey-blue iris keeps its own colour at the pupil) and only when the render shows such a rim (PUPIL_RIM_COUNT)
    or draws iris over one side of the photo's pupil (PUPIL_RIM_CRESCENT)."""
    r_frac = r_frac or iris_radius_frac()
    n = Y.shape[0]
    ax = (np.arange(n) - n / 2 + 0.5) / (r_frac * n)
    rr = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    core = (rr > 0.35) & (rr < 0.88)
    lean = float((np.median(CB[core]) - np.median(CR[core])) / math.sqrt(2.0))
    warm = float(np.clip((REFL_IRIS_BLUE[1] - lean) / (REFL_IRIS_BLUE[1] - REFL_IRIS_BLUE[0]), 0.0, 1.0))
    if warm <= 0.0:
        return _cool_rim(Y, Ys, CB, CR, r_frac, 1.0) if BOXC_ON else None
    pc = pupil_circle(src, r_frac)
    if pc is None:
        pc = pupil_circle_chroma(src, r_frac)
    if pc is None:
        return None
    d = np.sqrt((ax[None, :] - pc[0]) ** 2 + (ax[:, None] - pc[1]) ** 2) - pc[3]
    ring = (d > PUPIL_RIM_RING[0]) & (d < PUPIL_RIM_RING[1]) & (rr < 0.90)
    if ring.sum() < 50:
        return None
    tcb, tcr = float(np.median(CB[ring])), float(np.median(CR[ring]))
    u, v = tcb - 128.0, tcr - 128.0
    if u * u + v * v < 4.0:
        return None
    ramp = lambda a, lo, hi: np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    sig = max(1.0, n * CHROMA_LIFT_SIGMA)
    yl, ysl = _blur_f(Y, sig), _blur_f(Ys, sig)
    yr = max(float(np.median(yl[ring])), 1.0)
    lit = ramp(yl / yr, *PUPIL_RIM_LIT)
    q = ysl / max(float(np.median(ysl[ring])), 1.0)
    share = ((CB - 128.0) * u + (CR - 128.0) * v) / (u * u + v * v)
    nb = (-v, u) if u + v <= 0.0 else (v, -u)                # across the ring's colour, the side towards +Cb -Cr
    near = 1.0 - ramp(d, *PUPIL_RIM_REACH)
    rim = float(((near > 0.5) & (lit > 0.5) & (q < PUPIL_RIM_DARK_COUNT) & (share < 0.0)).sum()) * (1024.0 / n) ** 2
    gate = float(np.clip((rim - PUPIL_RIM_COUNT[0]) / (PUPIL_RIM_COUNT[1] - PUPIL_RIM_COUNT[0]), 0.0, 1.0))
    do = None
    if gate < 1.0:                                           # the crescent of a re-centred pupil (PUPIL_RIM_CRESCENT)
        own = pupil_circle(_resize_plane(Y, min(n, PUPIL_LOCK_SIDE), Image.BOX), r_frac)
        if own is not None and math.hypot(own[0] - pc[0], own[1] - pc[1]) + own[2] > pc[2] + PUPIL_LOCK_INSIDE:
            do = np.sqrt((ax[None, :] - own[0]) ** 2 + (ax[:, None] - own[1]) ** 2) - own[3]
    if gate <= 0.0 and do is None:
        return None
    # The colour given back is the ring's at the pixel's own angle (PUPIL_RIM_SECTORS round the photo pupil), so it
    # meets the iris beyond without a seam (one median for the whole ring left a paler arc on fresh 09, whose iris is
    # yellower on the left than below); a sector the haze or a reflection turned grey or cyan gives the median.
    ns = PUPIL_RIM_SECTORS
    t = (np.arctan2(ax[:, None] - pc[1], ax[None, :] - pc[0]) + math.pi) / (2 * math.pi) * ns
    sec = t.astype(np.int32) % ns
    lcb, lcr = np.full(ns, tcb), np.full(ns, tcr)
    for k in range(ns):
        m = ring & (sec == k)
        if m.sum() >= 20:
            lcb[k], lcr[k] = float(np.median(CB[m])), float(np.median(CR[m]))
    ls = ((lcb - 128.0) * u + (lcr - 128.0) * v) / (u * u + v * v)
    la = ((lcb - 128.0) * nb[0] + (lcr - 128.0) * nb[1]) / (u * u + v * v)
    g = np.maximum(ramp(la, *PUPIL_RIM_LOCAL_ACROSS), 1.0 - ramp(ls, *PUPIL_RIM_LOCAL_SHARE))
    lcb, lcr = lcb + (tcb - lcb) * g, lcr + (tcr - lcr) * g
    lcb = (np.roll(lcb, 1) + 2.0 * lcb + np.roll(lcb, -1)) / 4.0
    lcr = (np.roll(lcr, 1) + 2.0 * lcr + np.roll(lcr, -1)) / 4.0
    t -= 0.5                                                 # between the two nearest sector centres
    k0 = np.floor(t).astype(np.int32); f = (t - k0).astype(np.float32); k0 %= ns; k1 = (k0 + 1) % ns
    lu = (lcb[k0] * (1.0 - f) + lcb[k1] * f - 128.0).astype(np.float32)
    lv = (lcr[k0] * (1.0 - f) + lcr[k1] * f - 128.0).astype(np.float32)
    # Which pixels take it: judged against that same local colour
    m2 = np.maximum(lu * lu + lv * lv, 4.0)
    share = ((CB - 128.0) * lu + (CR - 128.0) * lv) / m2
    toward = (lu + lv) <= 0.0                                # across it, the side towards +Cb -Cr (blue-cyan)
    across = np.where(toward, (CR - 128.0) * lu - (CB - 128.0) * lv, (CB - 128.0) * lv - (CR - 128.0) * lu) / m2
    coff = np.maximum(1.0 - ramp(share, *PUPIL_RIM_SHARE), ramp(across, *PUPIL_RIM_ACROSS))
    if do is not None:
        cres = float(((lit > 0.5) & (d < -PUPIL_RIM_CRESCENT_IN) & (do > PUPIL_RIM_CRESCENT_IN)).sum())
        thin = (lit > 0.5) & (d < -PUPIL_RIM_CRESCENT_OFF_IN) & (do > PUPIL_RIM_CRESCENT_OFF_IN) & (coff > 0.5)
        cres, thin = cres * (1024.0 / n) ** 2, float(thin.sum()) * (1024.0 / n) ** 2
        gate = max(gate, float(ramp(cres, *PUPIL_RIM_CRESCENT)), float(ramp(thin, *PUPIL_RIM_CRESCENT_OFF)))
    gate *= warm
    if gate <= 0.0:
        return None
    off = np.maximum(coff, 1.0 - ramp(q, *PUPIL_RIM_DARK))
    # grown by a few pixels: the edge of a grey or cyan patch is part grey, and left alone it drew a thin line
    off = np.maximum(off, np.clip(_blur_f(off.astype(np.float32), max(1.0, n * PUPIL_RIM_GROW)) * 2.0, 0.0, 1.0))
    w = (near * off * gate).astype(np.float32)
    # ...and the colour fades to neutral on the dark pixels of the render's own pupil and its edge (PUPIL_RIM_TONE),
    # unless they lie among lit iris (PUPIL_RIM_AMONG): full iris colour on a pupil edge a few pixels wide read as a
    # dark red or navy hairline round the pupil (18, 09)
    cf = np.maximum(ramp(Y / yr, *PUPIL_RIM_TONE), ramp(yl / yr, *PUPIL_RIM_AMONG))
    return w, (128.0 + lu * cf).astype(np.float32), (128.0 + lv * cf).astype(np.float32)


def chroma_lock(ai, src, blur=1.6, amount=1.0, r_frac=None):
    """Keep the structure the model restored, put the client's real colour back.

    The model may move luminance, because that is where the fibres live. It may not move colour, because colour
    is the one thing the client can check against a mirror. Measured on a weak photo the model drifted Cb by
    -10 and Cr by +7 and desaturated by 30%; after this lock the drift is under one unit. The chroma planes are
    blurred slightly so a sub-pixel drift in the model's output cannot show up as colour fringing.

    Two corrections on top (owner decision 2026-09-23, after the 30-photo licensed test set):
    - where the model lifted the brightness, the photo's chroma is scaled by the same local lift (only up, capped),
      because a dark brown iris kept at its dim photo's absolute chroma but rendered brighter reads grey
      (a test eye went from 1.3% to 48.7% colourless ring; with the scaling 9.7%, lightness unchanged);
    - colour that a reflection of the room put on the cornea is replaced by the iris colour of the same radius."""
    if src.size != ai.size:
        src = src.resize(ai.size, Image.LANCZOS)
    y, cb_ai, cr_ai = ai.convert("YCbCr").split()
    ys, cb, cr = src.convert("YCbCr").split()
    if blur:
        cb = cb.filter(ImageFilter.GaussianBlur(blur))
        cr = cr.filter(ImageFilter.GaussianBlur(blur))
    # The correction maps are smooth by construction (blurred weights, radial medians, a low-passed lift), so on a
    # 4096 master they are worked out on a 1024 copy and stretched back: 8.5 s and 1.1 GB became a fraction of that,
    # and a 1024 preview is computed exactly as before.
    f32 = lambda im: np.asarray(im).astype(np.float32)
    if ai.size[0] > CHROMA_STATS_SIDE:
        n = (CHROMA_STATS_SIDE, CHROMA_STATS_SIDE)
        sm = lambda im: f32(im.resize(n, Image.BILINEAR))
        maps = _chroma_maps(sm(y), sm(ys), sm(cb), sm(cr), r_frac)
        up = lambda a: None if a is None else np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize(ai.size, Image.BILINEAR), dtype=np.float32)
        w, mcb, mcr, k = (up(a) for a in maps)
    else:
        w, mcb, mcr, k = _chroma_maps(f32(y), f32(ys), f32(cb), f32(cr), r_frac)
    CB, CR = f32(cb), f32(cr)
    if w is not None:          # 1. reflections: the photo's colour there is the room's, so take the iris colour of that radius
        CB += (mcb - CB) * w
        CR += (mcr - CR) * w
    # 2. the photo's colourfulness, kept where the model lifted a dark photo; and none where the model drew its black pupil over a light place of the
    # photo (k is 0 there: a window mirrored on the edge of the pupil left a navy patch, UNLIT_DARK)
    CB = 128.0 + (CB - 128.0) * k
    CR = 128.0 + (CR - 128.0) * k
    # 3. the pupil rim: where the model drew iris over the photo's pupil, the colour of the iris next to it
    if ai.size[0] > CHROMA_STATS_SIDE:
        sf = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize(n, Image.BILINEAR),
                                  dtype=np.float32)
        rim = _pupil_rim(src, sm(y), sm(ys), sf(CB), sf(CR), r_frac)
        rim = None if rim is None else tuple(up(a) for a in rim)
    else:
        rim = _pupil_rim(src, f32(y), f32(ys), CB, CR, r_frac)
    if rim is not None:
        CB += (rim[1] - CB) * rim[0]
        CR += (rim[2] - CR) * rim[0]
    cb = Image.fromarray(np.clip(CB, 0, 255).astype(np.uint8))
    cr = Image.fromarray(np.clip(CR, 0, 255).astype(np.uint8))
    if amount < 1.0:
        cb = Image.blend(cb_ai, cb, amount)
        cr = Image.blend(cr_ai, cr, amount)
    return Image.merge("YCbCr", (y, cb, cr)).convert("RGB")


# ---- how much lighter than the photo the restoration may be (the owner, 2026-11-27, looking at his own eye before and after: "the colour looks
# quite different to me too, customers who see such changes will not buy", and of the rule: "a darker photo needs more lightening, a light one
# may be lightened only a little, we have to learn to tell which it is"). chroma_lock keeps the photo's colour, but the model also lights the
# iris as a studio would, and the same colour on a lighter iris reads paler: his torch photo's ring went from luma 113 to 153 (L* 48.9 to 64.4,
# colour-only dE00 0.55). How much the model lifts follows no rule: of two photos of his eye with the same ring (luma 113) one came back 1.34
# and one 1.20 times lighter, his older 215120 (135) and the site's sample (101) not at all, his dark 215208 (73) 1.47 and 215102 (89) 1.74
# times. tone_hold reads how light the PHOTO's ring is and allows a lift by that: up to a common level for a dark photo (TONE_HOLD_LEVEL), a
# little for a photo that is light enough already (TONE_HOLD_LIFT); both numbers are the picture he chose (the lift of his torch photo taken
# half way back: 1.17, ring luma 132). A restoration lifted more than allowed has the share of its lift above the fibre scale that takes its
# ring to the allowed one taken out, everywhere by the same share, so the model's light keeps its shape and the fibres their contrast (a
# ratio); the photo's own dark (the pupil, the black round the disc) is never touched. A restoration within the allowance comes back as the
# very object it was given. The paid master takes the tone of its preview (preview_lock), so it follows without a step of its own.
TONE_HOLD_ON = (os.environ.get("SNAPEYES_TONEHOLD") or "on").strip().lstrip("\ufeff").strip().lower() not in ("off", "0", "false", "no")
TONE_HOLD_SIGMA = 16 / 1024     # the lift is read above this scale (a share of the side: 16 px on a 1024 render), the fibres are finer
TONE_HOLD_RING = (0.45, 0.90)   # the iris ring that is measured (QA_RING)
TONE_HOLD_LEVEL = 105.0         # a photo's ring may be lifted to this luma (130 until 2026-12-02; the owner of that day's previews: "the colours still change a lot")...
TONE_HOLD_LIFT = 1.08           # ...or by this factor (1.17 until 2026-12-02), whichever is more
TONE_HOLD_DARK = (20.0, 45.0)   # photo luma (low-passed) where nothing is held / all of it: the pupil keeps the render's own level
TONE_HOLD_SLACK = 0.02          # a ring lift this much over the allowance is left alone
TONE_HOLD_LIT = (30.0, 70.0)    # render luma (low-passed) over the photo's dark: from here to here it is iris the model drew inside the photo's
                                # wider pupil, and it is held by the ring's own factor (2026-12-31, the owner's eye: the iris went from 174 to 110
                                # and the arc over the pupil stayed at 124, a pale crescent); the render's own pupil, below it, keeps its level


def tone_hold(out, src, r_frac=None, parts=False):
    """out with its brightness above the fibre scale held to what the photo src allows (the text above). parts=True: (image, note), the note
    {"ring": the photo ring's luma, "lift": the render's ring lift, "allowed": the lift allowed, "held": the share of the lift taken out, 0 when
    nothing was done}."""
    if src.size != out.size:
        src = src.resize(out.size, Image.LANCZOS)
    r_frac = r_frac or iris_radius_frac()
    y, cb, cr = out.convert("YCbCr").split()
    Y = np.asarray(y).astype(np.float32)
    Ys = np.asarray(src.convert("YCbCr").split()[0]).astype(np.float32)
    n = Y.shape[0]
    sig = max(1.0, n * TONE_HOLD_SIGMA)
    lo_s = _blur_f(Ys, sig)
    lift = (_blur_f(Y, sig) + 4.0) / (lo_s + 4.0)
    yy, xx = np.mgrid[0:n, 0:Y.shape[1]]
    rr = np.sqrt((xx - Y.shape[1] / 2 + 0.5) ** 2 + (yy - n / 2 + 0.5) ** 2) / (r_frac * n)
    ring = (rr > TONE_HOLD_RING[0]) & (rr < TONE_HOLD_RING[1])
    level, got = float(np.median(lo_s[ring])), float(np.median(lift[ring]))
    allowed = max(TONE_HOLD_LIFT, (TONE_HOLD_LEVEL + 4.0) / (level + 4.0))
    note = {"ring": round(level, 1), "lift": round(got, 3), "allowed": round(allowed, 3), "held": 0.0}
    if not TONE_HOLD_ON or got <= allowed + TONE_HOLD_SLACK:
        return (out, note) if parts else out
    held = 1.0 - (allowed - 1.0) / (got - 1.0)
    d0, d1 = TONE_HOLD_DARK
    keep = np.clip((lo_s - d0) / max(d1 - d0, 1e-3), 0.0, 1.0)
    target = 1.0 + (np.maximum(lift, 1.0) - 1.0) * (1.0 - held * keep)
    g = np.where(lift > 1.0, target / lift, 1.0)
    drawn = np.clip((_blur_f(Y, sig) - TONE_HOLD_LIT[0]) / (TONE_HOLD_LIT[1] - TONE_HOLD_LIT[0]), 0.0, 1.0) * (1.0 - keep) * (rr < TONE_HOLD_RING[1])
    g = np.minimum(g, 1.0 - (1.0 - min(1.0, float(np.median(g[ring])))) * drawn)
    y2 = Image.fromarray(np.clip(Y * g, 0, 255).astype(np.uint8))
    res = Image.merge("YCbCr", (y2, cb, cr)).convert("RGB")
    note["held"] = round(held, 3)
    return (res, note) if parts else res


# ---- the colour under a thin lid (the owner, 2026-11-26, looking at a paid visitor's before and after: "where the lid covers a little, the place has
# to be made in the iris's own colour, not the lid's"). A thin lid as light as the iris passes /api/deglare unfilled (lid_mask needs a margin and
# lidcap.py did not find this cap), the model draws iris fibres over it, and chroma_lock puts the photo's colour back there, which is the lid's skin:
# a pink or brown cap in a blue or grey iris (live v-mwxvtun2, gate lid_colour_wedge). lid_recolour keeps the model's luminance (its fibres) and
# gives the cap the chroma of the same eye's iris at the same radius, read on the angles the cap does not touch. The cap must be a lid by its
# evidence in the SOURCE: skin colour (a skin hue off the iris's own colour), skin lighter than the iris, or the dark lash line, from the rim inward
# at the top or the bottom, over a run of angles, with plain iris further in on the same angles. A colour that runs from the pupil to the rim (a
# sector of heterochromia), a spot away from the rim (pigment, a collarette) or a change all round (a darker limbal ring) is no cap. Only a thin
# lid: a cap over LIDC_MAX_PCT of the disc is left as it is (analyze refuses a lid wedge of 11 percent, api/analyze.py EYELID_BLOCK_PCT; what
# passes it is what this is for). No cap: the very object it was given comes back. The second round (the owner's four places on the same eye): the
# cap runs to the lid's real ends and fades out past them, its colour goes on inward under the lashes and the lid's shadow and fades in, and the
# rim is read with the disc mask's fade divided out, so the thinnest sliver of lower lid in the outermost few percent is seen.
LIDC_ON = (os.environ.get("SNAPEYES_LIDCOLOUR") or "on").strip().lstrip("\ufeff").strip().lower() not in ("off", "0", "false", "no")
LIDC_SIDE = 256                  # the source and the render are read at this side
LIDC_RADII = (0.30, 0.995, 56)   # the polar grid: radii (iris radii) from, to, steps...
LIDC_BINS = 180                  # ...and 2-degree angles
LIDC_SKIN_HUE = (10.0, 85.0)     # lid skin: a skin hue (degrees of atan2(b*, a*), as coverage.SKIN_HUE)...
LIDC_SKIN_C = 6.0                # ...at least this chroma...
LIDC_SKIN_DAB = 6.0              # ...at least this far in a*b* from the iris's median colour at its radius...
LIDC_SKIN_DA = 4.0               # ...redder than it by at least this much a* (a yellow or green fleck is not; skin is pink to brown)...
LIDC_SKIN_DL = -2.0              # ...and not darker than it by more than this (a brown collarette or freckle is darker; lid skin is not)
LIDC_LIGHT_DL = 12.0             # or skin this much lighter (L*) than the iris at its radius and warmer than it (a* + b* up by LIDC_LIGHT_WARM),
LIDC_LIGHT_WARM = 4.0            # never a reflection (light and colourless: L* above LIDC_SPEC_L, chroma under LIDC_SPEC_C) nor the bluish white of
LIDC_SPEC_L, LIDC_SPEC_C = 70.0, 8.0   # the eye or of a window (which is cooler than the iris, not warmer)
LIDC_DARK_DL = 14.0              # the lash line and lashes this much darker count as lid inside a cap, never on their own
LIDC_OUTER = (0.80, 0.95)        # a cap angle: at least LIDC_OUT_MIN of this band is lid, LIDC_OUT_SKIN of it skin...
LIDC_OUT_MIN = 0.5
LIDC_OUT_SKIN = 0.4
LIDC_RIM = (0.91, 0.99)          # ...or of this band at the rim, for a thin sliver of lower lid along the rim (the same shares)...
LIDC_EDGE = (0.945, 0.99)        # ...or of this one, for the thinnest sliver (a lower lid in the outermost few percent, read with the fade divided out)
LIDC_INNER = (0.45, 0.62)        # ...and at most LIDC_IN_MAX of this band (plain iris further in: a sector of heterochromia fails here)
LIDC_IN_MAX = 0.25
LIDC_IN_SAME = 0.85              # ...and the same angles further in are not off the ring's colour the same way as the cap: their a*b* step from it,
                                 # along the cap's step, under this share of the cap's own (a sector of heterochromia runs from the pupil to the rim
                                 # in one colour: 1.0 and more; the live lid under its lashes 0.3 to 0.7)
LIDC_AXIS = 75.0                 # the cap's angles lie within this many degrees of straight up or straight down...
LIDC_CENTRE = 45.0               # ...and the middle of its run within this many
LIDC_ARC_MIN = 12.0              # a cap spans at least this many degrees at the rim (a fleck of pigment at the rim is shorter)
LIDC_DEPTH_FRAC = 0.6            # a cap angle reaches in to the innermost radius from which this share of the cells out to the rim are lid
LIDC_GROW = 0.03                 # the mask then reaches this much further in (the lid margin's soft edge)
LIDC_MAX_PCT = 35.0              # a lid over this share of the disc (percent; the lid itself, not the lashes under it) is left alone: no thin lid. The
                                 # live eye that asked for this reads 15.6 with its lower sliver, and analyze refuses a lid wedge of 11 percent by its
                                 # own measure (EYELID_BLOCK_PCT), so what reaches here is what it let through. 20.0 (lidcap.CAP_PCT's bound) until
                                 # 2026-11-27: a half-open eye of that day (v-mwylfr7z, an upper and a lower lid, 22.7 together; coverage.lid_cover
                                 # read 0.0, its sclera veto took the pale lid skin beside the rim for the white of the eye) was let through and kept
                                 # both lids' pink as red bands of fibres top and bottom (the owner: "the eye not fully open and the colours are bad
                                 # again"). Whatever analyze lets through must not keep the lid's colour; the caps lie within LIDC_AXIS of the
                                 # vertical, so the sides always hold the iris the colour is read from
LIDC_FEATHER = 2.0               # soft edge, px at LIDC_SIDE
# the second round (2026-11-26, the owner's four places on v-mwxvtun2 after the first): the cap's ends, the lashes and shadow under it, the rim
LIDC_ENDS = (0.2, 40.0)          # a cap run goes on round the rim while at least this share of the outer or rim band is skin (and the angles further in
                                 # stay plain iris), at most this many degrees past each end of its core...
LIDC_END_FADE = 4                # ...and fades out over this many 2-degree angles beyond its real end
LIDC_SOFT = (3.0, 3.0, 1.0)      # under a cap the colour goes on inward while the cells are faintly skin: chroma, a*b* step from the ring, redder
                                 # a* (or the lash line), the majority of three radii...
LIDC_REACH_MIN = 0.50            # ...but never inside this radius...
LIDC_REACH_FADE = 0.10           # ...and the colour fades in over this much radius at the inner end (no line across the fibres)
LIDC_UNFADE = (0.08, 8.0)        # a crop masked to its disc (mask_disk: faded to black over the last 3.5 percent of the radius) is read with the fade
                                 # divided out where the disc's alpha is at least the first, when the ring just outside the disc is darker than L* the second
# the third round (2026-11-26, the owner's place 4 again: the lower sliver of v-mwxvtun2 goes on pink and cracked past where the cap stopped, about 124
# degrees): a cap or sliver the rules above found goes on along the rim as a thin tail while the rim's outermost band (LIDC_EDGE) still shows faint
# skin, too thin for the width tests above. A tail only ever grows from a rim sliver already found (a run the rim band found), never starts on its own.
LIDC_TAIL = (3.0, 3.0, -8.0)     # faint skin at the rim: at least the first redder (a*) than the ring, the second off it in a*b*, not darker than the third...
LIDC_TAIL_SHIFT = (-60.0, 90.0)  # ...its step from the ring (degrees of atan2(db*, da*)) red to pink or brown, never green or blue (plain iris further
                                 # in, LIDC_IN_MAX; the along test of a cap is not asked of a tail: its outer band is not off the ring at all)
LIDC_TAIL_SHARE = 0.30           # ...in at least this share of the rim band's cells at an angle (one of its three rows at LIDC_SIDE: the thinnest tail)
LIDC_TAIL_GAP = 2                # the tail goes on over at most this many 2-degree angles without it (a stretch of clean rim longer than that ends it)...
LIDC_TAIL_MAX = 60.0             # ...and at most this many degrees past the cap's end
# the fourth round (2027-01-01, a real visitor's blue-grey eye of December with the phone's light: an orange patch under the upper lid): thick dark
# lashes and their shadow lie over most of such a lid, so its skin is darker than the iris and no angle on its own shows enough of it. Read over
# neighbouring angles together: dark lashes and, between them, a colour warmer than the iris, filling the outer band. Dark alone is never a lid (a
# dark sector, a shadow), and plain iris further in is asked as of every cap.
LIDC_LASH_WIN = 5                # angles each side that are read together (2 degrees each)
LIDC_LASH_WARM = (3.0, 6.0)      # between the lashes: redder (a*) than the iris at its radius by the first, warmer (a* + b*) by the second
LIDC_LASH = (0.15, 0.40, 0.75)   # the outer band there: lashes at least the first share, warm at least the second, both together the third
LIDC_LASH_END = 0.30             # such a lid goes on round the rim while this share is warm (as LIDC_ENDS)


def lid_cap_mask(src, r_frac=None, debug=None):
    """(weight float32 LIDC_SIDE x LIDC_SIDE 0..1, pct of the disc) of a thin lid cap in the source square (its iris circle centred, radius
    r_frac of its side), or (None, pct) when there is none or it is no thin lid (see the section above)."""
    if r_frac is None:
        r_frac = iris_radius_frac()
    n = LIDC_SIDE
    rgb = np.asarray(src.convert("RGB").resize((n, n), Image.BILINEAR), np.float32)
    al = disk_alpha(n, r_frac * n, 0.035)
    rr = _radius_grid(n, r_frac * n)
    outside = (rr > 1.02) & (rr < 1.08)
    if outside.any() and float(np.median(rgb[outside].mean(-1))) < LIDC_UNFADE[1]:        # a masked crop: the rim as it was before the fade
        f = al >= LIDC_UNFADE[0]
        rgb[f] = np.clip(rgb[f] / al[f][:, None], 0.0, 255.0)
    lab = srgb_to_lab(rgb).astype(np.float32)
    rs = np.linspace(LIDC_RADII[0], LIDC_RADII[1], LIDC_RADII[2]).astype(np.float32)
    th = np.radians((np.arange(LIDC_BINS) + 0.5) * 360.0 / LIDC_BINS).astype(np.float32)
    R = r_frac * n
    X = n / 2.0 + np.outer(rs, np.cos(th)) * R - 0.5
    Y = n / 2.0 + np.outer(rs, np.sin(th)) * R - 0.5
    P = lab[np.clip(np.round(Y).astype(int), 0, n - 1), np.clip(np.round(X).astype(int), 0, n - 1)]      # radii x angles x Lab
    med = np.median(P, axis=1, keepdims=True)
    dL = P[..., 0] - med[..., 0]
    dab = np.hypot(P[..., 1] - med[..., 1], P[..., 2] - med[..., 2])
    C = np.hypot(P[..., 1], P[..., 2])
    hue = np.degrees(np.arctan2(P[..., 2], P[..., 1]))
    da = P[..., 1] - med[..., 1]
    skin = ((hue >= LIDC_SKIN_HUE[0]) & (hue <= LIDC_SKIN_HUE[1]) & (C >= LIDC_SKIN_C) & (dab >= LIDC_SKIN_DAB) & (da >= LIDC_SKIN_DA)
            & (dL >= LIDC_SKIN_DL)) | ((dL >= LIDC_LIGHT_DL) & (da + (P[..., 2] - med[..., 2]) >= LIDC_LIGHT_WARM)
                                         & ~((P[..., 0] > LIDC_SPEC_L) & (C < LIDC_SPEC_C)))
    ev = (skin | (dL <= -LIDC_DARK_DL)).astype(np.float32)
    band = lambda b: (rs >= b[0]) & (rs <= b[1])
    outer, inner = ev[band(LIDC_OUTER)].mean(0), ev[band(LIDC_INNER)].mean(0)
    outer_skin = skin[band(LIDC_OUTER)].astype(np.float32).mean(0)
    rim, rim_skin = ev[band(LIDC_RIM)].mean(0), skin[band(LIDC_RIM)].astype(np.float32).mean(0)
    edge, edge_skin = ev[band(LIDC_EDGE)].mean(0), skin[band(LIDC_EDGE)].astype(np.float32).mean(0)
    rim, rim_skin = np.maximum(rim, edge), np.maximum(rim_skin, edge_skin)
    deg = np.degrees(th)
    vert = lambda d: np.minimum(np.abs((d - 90.0 + 180.0) % 360.0 - 180.0), np.abs((d - 270.0 + 180.0) % 360.0 - 180.0))
    axis = vert(deg) <= LIDC_AXIS
    sh = P[..., 1:] - med[..., 1:]
    o_sh = np.median(sh[band(LIDC_OUTER)], 0)
    i_sh = np.median(sh[band(LIDC_INNER)], 0)
    o_len = np.maximum(np.hypot(o_sh[:, 0], o_sh[:, 1]), 1e-6)
    along = (i_sh * o_sh).sum(-1) / o_len
    plain_in = (inner <= LIDC_IN_MAX) & (along < LIDC_IN_SAME * o_len)
    cap = (((outer >= LIDC_OUT_MIN) & (outer_skin >= LIDC_OUT_SKIN)) | ((rim >= LIDC_OUT_MIN) & (rim_skin >= LIDC_OUT_SKIN))) & plain_in & axis
    about = lambda a: np.mean([np.roll(a, q) for q in range(-LIDC_LASH_WIN, LIDC_LASH_WIN + 1)], 0)
    dark = dL <= -LIDC_DARK_DL
    warm = ~dark & (da >= LIDC_LASH_WARM[0]) & (da + (P[..., 2] - med[..., 2]) >= LIDC_LASH_WARM[1])
    dark_o, warm_o = (about(a[band(LIDC_OUTER)].astype(np.float32).mean(0)) for a in (dark, warm))
    lashed = (dark_o >= LIDC_LASH[0]) & (warm_o >= LIDC_LASH[1]) & (dark_o + warm_o >= LIDC_LASH[2]) & plain_in & axis
    cap = cap | lashed
    if debug is not None:
        debug.update(lashed=lashed, outer=outer, outer_skin=outer_skin, inner=inner, deg=deg, P=P, med=med, rim=rim, rim_skin=rim_skin, plain_in=plain_in, along=along, o_len=o_len)
    cap = cap | (np.roll(cap, 1) & np.roll(cap, -1))                        # a single missing angle inside a run is closed
    step = 360.0 / LIDC_BINS
    keep = np.zeros_like(cap)
    if cap.any() and not cap.all():                                        # circular runs at least LIDC_ARC_MIN long
        start = int(np.argmin(cap))
        c = np.roll(cap, -start)
        i = 0
        while i < LIDC_BINS:
            if c[i]:
                j = i
                while j < LIDC_BINS and c[j]:
                    j += 1
                mid = ((i + j - 1) / 2.0 + start + 0.5) * step % 360.0
                if (j - i) * step >= LIDC_ARC_MIN and vert(mid) <= LIDC_CENTRE:
                    keep[(np.arange(i, j) + start) % LIDC_BINS] = True
                i = j
            else:
                i += 1
    if not keep.any():
        return None, 0.0
    # the cap's real ends: each run goes on round the rim while the lid does (skin in the outer or rim band, plain iris further in), then fades out
    loose = (((outer_skin >= LIDC_ENDS[0]) | (rim_skin >= LIDC_ENDS[0])) & plain_in & axis)
    if (lashed & keep).any():
        loose = loose | ((warm_o >= LIDC_LASH_END) & plain_in & axis)
    core = keep.copy()
    reach = int(round(LIDC_ENDS[1] / step))
    for a in np.nonzero(core & ~np.roll(core, 1))[0]:                      # the first angle of each run: go back
        for k in range(1, reach + 1):
            b = (a - k) % LIDC_BINS
            if keep[b] or not loose[b]:
                break
            keep[b] = True
    for a in np.nonzero(core & ~np.roll(core, -1))[0]:                     # the last angle of each run: go on
        for k in range(1, reach + 1):
            b = (a + k) % LIDC_BINS
            if keep[b] or not loose[b]:
                break
            keep[b] = True
    # the thin tail along the rim beyond each end (the third round): faint skin in the rim band, short gaps bridged, never a run of its own
    eb = band(LIDC_EDGE)
    # the step from the ring, not the cell's own hue: a faint pink over a blue iris still has a blue hue of its own, its step from the ring is red
    shift = np.degrees(np.arctan2(P[..., 2] - med[..., 2], da))
    faint = ((shift >= LIDC_TAIL_SHIFT[0]) & (shift <= LIDC_TAIL_SHIFT[1]) & (da >= LIDC_TAIL[0]) & (dab >= LIDC_TAIL[1]) & (dL >= LIDC_TAIL[2]))
    tail_ok = (faint[eb].astype(np.float32).mean(0) >= LIDC_TAIL_SHARE) & (inner <= LIDC_IN_MAX) & axis
    tail = np.zeros_like(keep)
    reach_t = int(round(LIDC_TAIL_MAX / step))
    # only a rim sliver grows a tail (a run whose core the rim band found, not the outer band): a wide cap's ends are its own (LIDC_ENDS), and on a warm
    # iris whose rim is redder in places a tail from a wide upper cap ran on round the rim and greyed it (two brown eyes of 2026-11-26)
    outer_ok = (outer >= LIDC_OUT_MIN) & (outer_skin >= LIDC_OUT_SKIN)
    sliver_run = np.zeros_like(keep)
    joined = keep | (np.roll(keep, 1) & np.roll(keep, -1))                 # one cap split by a single angle is still one cap
    if not joined.all():
        s0 = int(np.argmin(joined))
        kk = np.roll(joined, -s0)
        i = 0
        while i < LIDC_BINS:
            if kk[i]:
                j = i
                while j < LIDC_BINS and kk[j]:
                    j += 1
                idx = (np.arange(i, j) + s0) % LIDC_BINS
                cidx = idx[core[idx]]
                if len(cidx) and float(outer_ok[cidx].mean()) < 0.5:
                    sliver_run[idx] = True
                i = j
            else:
                i += 1
    sliver_run &= keep
    ends =[(a, -1) for a in np.nonzero(keep & ~np.roll(keep, 1) & sliver_run)[0]] + [(a, 1) for a in np.nonzero(keep & ~np.roll(keep, -1) & sliver_run)[0]]
    for a, sgn in ends:
        last, gap = 0, 0
        for k in range(1, reach_t + 1):
            b = (a + sgn * k) % LIDC_BINS
            if keep[b]:
                break
            if tail_ok[b]:
                last, gap = k, 0
            else:
                gap += 1
                if gap > LIDC_TAIL_GAP:
                    break
        for k in range(1, last + 1):
            tail[(a + sgn * k) % LIDC_BINS] = True
    tail &= ~keep
    keep = keep | tail
    # how far in each cap angle reaches: the innermost radius from which LIDC_DEPTH_FRAC of the cells out to the rim are lid
    tail_frac = np.cumsum(ev[::-1], 0)[::-1] / np.arange(len(rs), 0, -1, dtype=np.float32)[:, None]
    depth = np.full(LIDC_BINS, 2.0, np.float32)
    soft = ((hue >= LIDC_SKIN_HUE[0]) & (hue <= LIDC_SKIN_HUE[1]) & (C >= LIDC_SOFT[0]) & (dab >= LIDC_SOFT[1]) & (da >= LIDC_SOFT[2])) | (ev > 0)
    soft3 = (np.roll(soft, 1, 0).astype(np.float32) + soft + np.roll(soft, -1, 0)) / 3.0
    depth_lid = np.full(LIDC_BINS, 2.0, np.float32)                        # the lid itself (its share of the disc is what LIDC_MAX_PCT bounds)
    for a in np.nonzero(keep & ~tail)[0]:
        ok = np.nonzero(tail_frac[:, a] >= LIDC_DEPTH_FRAC)[0]
        k = ok[0] if len(ok) else int(np.searchsorted(rs, LIDC_OUTER[0]))
        depth_lid[a] = rs[k] - LIDC_GROW
        while k > 0 and rs[k - 1] >= LIDC_REACH_MIN and soft3[k - 1, a] >= 0.34:     # the lashes and the lid's shadow reaching in under the cap
            k -= 1
        depth[a] = rs[k] - LIDC_GROW
    depth[tail] = depth_lid[tail] = LIDC_EDGE[0] - LIDC_GROW          # a tail is the rim band only
    # the fade beyond each end: the end's depth, the weight going down to nothing over LIDC_END_FADE angles
    wa = keep.astype(np.float32)
    for a in np.nonzero(keep & ~np.roll(keep, 1))[0]:
        for k in range(1, LIDC_END_FADE + 1):
            b = (a - k) % LIDC_BINS
            if not keep[b] and wa[b] < 1.0 - k / (LIDC_END_FADE + 1.0):
                wa[b], depth[b] = 1.0 - k / (LIDC_END_FADE + 1.0), depth[a]
    for a in np.nonzero(keep & ~np.roll(keep, -1))[0]:
        for k in range(1, LIDC_END_FADE + 1):
            b = (a + k) % LIDC_BINS
            if not keep[b] and wa[b] < 1.0 - k / (LIDC_END_FADE + 1.0):
                wa[b], depth[b] = 1.0 - k / (LIDC_END_FADE + 1.0), depth[a]
    ax = (np.arange(n) + 0.5 - n / 2.0) / R
    GX, GY = np.meshgrid(ax, ax)
    rho = np.hypot(GX, GY)
    ang = (np.degrees(np.arctan2(GY, GX)) % 360.0 / step).astype(int) % LIDC_BINS
    inside = (rho >= depth[ang]) & (rho < 1.02)
    m = inside & keep[ang]
    disk = rho < 1.0
    pct = 100.0 * float(((rho >= depth_lid[ang]) & keep[ang] & disk).sum()) / max(1.0, float(disk.sum()))
    if debug is not None:
        debug.update(keep=keep, tail=tail, depth_lid=depth_lid)
    if pct <= 0.0 or pct > LIDC_MAX_PCT:
        return None, pct
    ramp = np.clip((rho - depth[ang] + LIDC_REACH_FADE) / LIDC_REACH_FADE, 0.0, 1.0) * (rho < 1.02)
    mw = (ramp * wa[ang]).astype(np.float32)
    w = np.clip(_blur_f(mw, LIDC_FEATHER) * 1.5, 0.0, 1.0) * (rho < 1.02)
    return np.maximum(np.minimum(w, np.maximum(mw, _blur_f(mw, LIDC_FEATHER))), m.astype(np.float32)).astype(np.float32), pct


def lid_recolour(out, src, r_frac=None):
    """The render out with the chroma of the iris at each radius (read on the render's own uncovered angles) where the source shows a thin lid cap
    (lid_cap_mask), its luminance (the fibres) untouched. The very object out when the switch is off, there is no cap, or anything fails."""
    if not LIDC_ON:
        return out
    try:
        w, _pct = lid_cap_mask(src, r_frac)
        if w is None:
            return out
        if r_frac is None:
            r_frac = iris_radius_frac()
        n = LIDC_SIDE
        y, cb, cr = out.convert("YCbCr").split()
        small = lambda im: np.asarray(im.resize((n, n), Image.BILINEAR), np.float32)
        CBs, CRs = small(cb), small(cr)
        ax = (np.arange(n) + 0.5 - n / 2.0) / (r_frac * n)
        GX, GY = np.meshgrid(ax, ax)
        rho = np.hypot(GX, GY)
        edges = np.linspace(0.0, 1.02, 52)
        rb = np.clip(np.digitize(rho, edges) - 1, 0, len(edges) - 2)
        free = (w < 0.05) & (rho < 1.0)
        ref_cb, ref_cr = np.zeros(len(edges) - 1, np.float32), np.zeros(len(edges) - 1, np.float32)
        have = np.zeros(len(edges) - 1, bool)
        for b in range(len(edges) - 1):
            sel = free & (rb == b)
            if sel.sum() >= 12:
                ref_cb[b], ref_cr[b], have[b] = np.median(CBs[sel]), np.median(CRs[sel]), True
        if not have.any():
            return out
        idx = np.arange(len(have))
        ref_cb = np.interp(idx, idx[have], ref_cb[have]).astype(np.float32)
        ref_cr = np.interp(idx, idx[have], ref_cr[have]).astype(np.float32)
        big = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize(out.size, Image.BILINEAR), np.float32)
        W, RCB, RCR = big(w), big(ref_cb[rb]), big(ref_cr[rb])
        CB, CR = np.asarray(cb, np.float32).copy(), np.asarray(cr, np.float32).copy()
        CB += (RCB - CB) * W
        CR += (RCR - CR) * W
        cb2 = Image.fromarray(np.clip(np.round(CB), 0, 255).astype(np.uint8))
        cr2 = Image.fromarray(np.clip(np.round(CR), 0, 255).astype(np.uint8))
        new = np.asarray(Image.merge("YCbCr", (y, cb2, cr2)).convert("RGB"))
        return Image.fromarray(np.where((W > 0.0)[..., None], new, np.asarray(out.convert("RGB"))))       # every pixel off the cap exactly as it was
    except Exception as e:  # noqa: the render as it was
        print("snapeyes lid_recolour " + json.dumps({"error": _scrub(repr(e))[:160]}), flush=True)
        return out


# ---- the crack-like texture in a thin lower lid's rim sliver (2026-11-26, the owner's place 4 on v-mwxvtun2 after lid_recolour). Where a thin lid lay
# along the rim, the model draws it as dry, cracked skin: thin dark lines across a light band, and lid_recolour only gives that band the iris's colour.
# lid_rim_cracks lifts those lines out of the brightness, only there: on the runs of the thin lid's cap (lid_cap_mask) that are a rim sliver (their
# core angles fail the cap's outer-band evidence, so it was the rim band that found them; the upper cap, where the model drew usable fibres, is left
# alone) and only between RIMC_RADII. In polar form (one pixel per step along the rim and across it) a grey closing along the rim (RIMC_ALONG) and
# then across it (RIMC_ACROSS) fills every dark line narrower than its length; a ramp such as the limbal ring's darkening has no such minimum and
# stays as it is. Only what the closing lifts by more than RIMC_GRAIN times its median there is taken (the grain's own small gaps are kept), and the
# lift is laid back with the cap's own weight (its feathered ends) and a radial ramp at both ends, so there is no seam. Tried first (2026-11-26):
# borrowing the brightness detail of the neighbouring rim on both sides, cross-faded. On the live eye the neighbouring rim is cracked too: the
# borrowed detail carried the cracks back and the cross-fade left a light streak where the two sides met. Luminance only; the chroma is the render's.
RIMC_ON = (os.environ.get("SNAPEYES_RIMCRACKS") or "on").strip().lstrip("\ufeff").strip().lower() not in ("off", "0", "false", "no")
RIMC_BAND = (0.84, 1.0)          # the polar band read (iris radii)...
RIMC_RADII = (0.86, 0.89, 0.975, 0.99)   # ...and the weight across it: up from the first to the second, down from the third to the fourth
RIMC_READ = (0.90, 0.98)         # the cap's weight at an angle is its largest in this band
RIMC_ALONG = 0.02                # the closing along the rim, a share of the iris radius (an odd number of px, at least 5)...
RIMC_ACROSS = 0.012              # ...and across it (at least 3)
RIMC_DEPTH = 0.02                # and never further in than the lid itself at that angle (lid_cap_mask's depth of the lid, not of the lashes under
                                 # it), reached over this much radius: a fixed inner radius took the dark gaps between real fibres on a thin sliver
RIMC_LIGHT = (2.0, 6.0)          # and only where the closed level is lighter than the render's clean ring at its radius: from the first (Y levels), in full the second more
RIMC_GRAIN = 2.5                 # a lift counts from this many times its median in the sliver (the grain's gaps), in full from twice that (1.5 flattened the grain on the live eye, 4 left traces of the cracks)


def _rimc_runfilter(a, k, fn):
    """fn (np.max or np.min) over a window of k along axis 1, wrapped round."""
    h = k // 2
    b = np.concatenate([a[:, -h:], a, a[:, :h]], 1)
    return fn(np.lib.stride_tricks.sliding_window_view(b, k, axis=1), axis=-1)


def _rimc_bilinear(img, y, x):
    H, W = img.shape
    x = np.clip(x, 0, W - 1.001); y = np.clip(y, 0, H - 1.001)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    return (img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx) * (1 - fy) + (img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx) * fy


def rim_sliver_weight(src, r_frac, depth=None):
    """The thin lid cap's weight per 2-degree angle (LIDC_BINS) on its rim-sliver runs only, or None (no cap, or no run of it is a sliver). A dict
    given as depth receives the lid's own inner radius per angle ("lid")."""
    d = {}
    w, _pct = lid_cap_mask(src, r_frac, debug=d)
    if w is None:
        return None
    n = w.shape[0]
    ax = (np.arange(n) + 0.5 - n / 2.0) / (r_frac * n)
    GX, GY = np.meshgrid(ax, ax)
    rho = np.hypot(GX, GY)
    ang = (np.degrees(np.arctan2(GY, GX)) % 360.0 / (360.0 / LIDC_BINS)).astype(int) % LIDC_BINS
    band = (rho >= RIMC_READ[0]) & (rho <= RIMC_READ[1])
    aw = np.zeros(LIDC_BINS, np.float32)
    np.maximum.at(aw, ang[band], w[band])
    on = aw > 0.02
    if on.all() or not on.any():
        return None
    outer_ok = (d["outer"] >= LIDC_OUT_MIN) & (d["outer_skin"] >= LIDC_OUT_SKIN)
    keep = np.zeros(LIDC_BINS, bool)
    start = int(np.argmin(on))
    c = np.roll(on, -start)
    i = 0
    while i < LIDC_BINS:
        if c[i]:
            j = i
            while j < LIDC_BINS and c[j]:
                j += 1
            idx = (np.arange(i, j) + start) % LIDC_BINS
            core = idx[(aw[idx] >= 0.99) & ~d["tail"][idx]]                 # the cap as the rules found it, without the tail it grew
            if len(core) and float(outer_ok[core].mean()) < 0.5:       # its own lid was found by the rim band: a sliver
                keep[idx] = True
            i = j
        else:
            i += 1
    aw = aw * keep
    if depth is not None:
        depth["lid"] = d["depth_lid"]
    return aw if aw.any() else None


def lid_rim_cracks(out, src, r_frac=None):
    """The render out with the thin dark lines lifted out of its brightness in a thin lower lid's rim sliver (see the section above), everything
    else exactly as it was. The very object out when the switch is off, there is no such sliver, or anything fails. No model call."""
    if not RIMC_ON:
        return out
    try:
        if r_frac is None:
            r_frac = iris_radius_frac()
        dep = {}
        aw2 = rim_sliver_weight(src, r_frac, dep)
        if aw2 is None:
            return out
        N = out.size[0]
        R = r_frac * N
        ycc = np.asarray(out.convert("YCbCr"), np.float32).copy()
        Y = ycc[..., 0]
        Nt = int(round(2.0 * np.pi * R))
        Nr = int(round((RIMC_BAND[1] - RIMC_BAND[0]) * R)) + 1
        rr = np.linspace(RIMC_BAND[0], RIMC_BAND[1], Nr, dtype=np.float32)
        tt = (np.arange(Nt, dtype=np.float32) + 0.5) * np.float32(2.0 * np.pi / Nt)
        Yp = _rimc_bilinear(Y, N / 2.0 + np.outer(rr, np.sin(tt)) * R - 0.5, N / 2.0 + np.outer(rr, np.cos(tt)) * R - 0.5).astype(np.float32)
        step = 360.0 / LIDC_BINS
        centres = np.arange(-1, LIDC_BINS + 1, dtype=np.float32) * step + step / 2.0
        aw = np.interp(np.degrees(tt), centres, np.concatenate([[aw2[-1]], aw2, [aw2[0]]])).astype(np.float32)
        dl = np.clip(np.asarray(dep["lid"], np.float32), 0.0, 2.0)
        lid_in = np.interp(np.degrees(tt), centres, np.concatenate([[dl[-1]], dl, [dl[0]]])).astype(np.float32)[None, :]
        r = rr[:, None]
        rw = np.clip(np.minimum((r - RIMC_RADII[0]) / (RIMC_RADII[1] - RIMC_RADII[0]), (RIMC_RADII[3] - r) / (RIMC_RADII[3] - RIMC_RADII[2])), 0.0, 1.0)
        rw = rw * np.clip((r - lid_in) / RIMC_DEPTH, 0.0, 1.0)
        ka = max(5, int(round(RIMC_ALONG * R)) | 1)
        kr = max(3, int(round(RIMC_ACROSS * R)) | 1)
        cl = _rimc_runfilter(_rimc_runfilter(Yp, ka, np.max), ka, np.min)
        cl = _rimc_runfilter(_rimc_runfilter(cl.T, kr, np.max), kr, np.min).T
        core = (aw[None, :] > 0.5) & (rw > 0.5)
        if not core.any():
            return out
        t = max(float(np.median((cl - Yp)[core])), 1.0)
        # cracks are dark lines across a LIGHT band (the lid's skin as the model drew it): the closed level must be lighter than the render's own iris
        # at that radius on the angles the cap does not touch. A dark lash line, the shadow under the lid or a dark sliver keeps its gaps (they are
        # the iris's or the lashes', not cracks)
        clean = aw < 0.02
        ring = np.median(Yp[:, clean], axis=1)[:, None] if clean.sum() >= 12 else np.median(Yp, axis=1)[:, None]
        light = np.clip((cl - ring - RIMC_LIGHT[0]) / RIMC_LIGHT[1], 0.0, 1.0)
        # the closed level and the weight go back to the square (both smooth); the lift is read at each pixel against its own brightness, so a crack
        # one or two pixels wide is lifted by its full depth (a polar lift mapped back is smeared to a fraction of it)
        ax = (np.arange(N, dtype=np.float32) + 0.5 - N / 2.0) / np.float32(R)
        GX, GY = np.meshgrid(ax, ax)
        rho = np.hypot(GX, GY)
        sel = (rho >= RIMC_RADII[0]) & (rho <= RIMC_RADII[3])
        ti = np.mod((np.arctan2(GY[sel], GX[sel]) % (2.0 * np.pi)) / (2.0 * np.pi) * Nt - 0.5, Nt)
        ri = (rho[sel] - RIMC_BAND[0]) / (RIMC_BAND[1] - RIMC_BAND[0]) * (Nr - 1)
        back = lambda a: _rimc_bilinear(np.concatenate([a, a[:, :1]], 1), ri, ti)
        lift = back(cl) - Y[sel]
        dv = lift * np.clip((lift - RIMC_GRAIN * t) / (RIMC_GRAIN * t), 0.0, 1.0) * back(aw[None, :] * rw * light)
        if float(np.abs(dv).max()) < 0.5:
            return out
        Y2 = Y.copy()
        Y2[sel] += dv
        ycc[..., 0] = np.clip(Y2, 0.0, 255.0)
        new = np.asarray(Image.fromarray(np.round(ycc).astype(np.uint8), "YCbCr").convert("RGB"))
        ch = np.zeros(Y.shape, bool)
        ch[sel] = np.abs(dv) >= 0.5
        return Image.fromarray(np.where(ch[..., None], new, np.asarray(out.convert("RGB"))))       # every pixel the lift does not reach exactly as it was
    except Exception as e:  # noqa: the render as it was
        print("snapeyes lid_rim_cracks " + json.dumps({"error": _scrub(repr(e))[:160]}), flush=True)
        return out



# ---- the colour and brightness under a reflection the deglare left (2026-11-26, the owner on his own 215208: "smoke where the window was"; and two
# brown eyes of the same day). Two kinds reach the model: the dim halo round a window reflection whose core deglare filled (a light, flat wash: the
# model draws almost no fibres into it and it stays a white smoke), and a dim room reflection on a dark iris that deglare never saw (no bright core:
# the photo check read 0.1 to 0.8 percent of glare) whose grey chroma_lock keeps. glare_recolour gives such an area the chroma of the same eye's iris
# at its radius (read on the clean angles) and brings a too light area's brightness level down toward the iris's at that radius, never darker; the
# model's fibres (the high-pass of its luminance) are kept. An area is taken only where BOTH show it: the render is paler than its own ring there,
# and the photo has a reflection there (clearly lighter than its ring, or much greyer without being darker), and a light blob is no more colourful
# in the photo than its ring (a reflection lays white over the iris; real light tissue, cream or yellow crypts, is more colourful: 215208 at
# 4 o'clock reads 1.27 of the ring's chroma, its window wash 1.02), in blobs of real size; a pale collarette, a lighter limbal ring and a whitish
# sector are part of the ring's own median at their radius or no lighter than it in the photo. A thin lid's
# cap (lid_cap_mask) is left out explicitly, whatever ran before. Over GLRC_MAX_PCT of the disc is a retake, not a fill: left alone.
GLRC_ON = (os.environ.get("SNAPEYES_GLARECOLOUR") or "on").strip().lstrip("\ufeff").strip().lower() not in ("off", "0", "false", "no")
GLRC_SIDE = 256
GLRC_BAND = (0.30, 0.98)         # the radii read
GLRC_SRC_LIGHT = 12.0            # the photo: a reflection at least this much lighter (L*) than its ring...
GLRC_SRC_GREY = (0.60, -2.0)     # ...or at most this share of the ring's chroma and not darker than it by more than the second (a dim one on a dark iris)
GLRC_OUT_LIGHT = (10.0, 4.0, 0.70)   # the render: at least the first lighter than its ring, or the second lighter and at most the third of its chroma...
GLRC_OUT_GREY = (0.60, -3.0)     # ...or (under a grey reflection) at most this share of its chroma and not darker by more than the second
GLRC_TISSUE_C = 1.10             # a light blob whose median chroma in the photo is over this share of its ring's is light tissue, not a reflection
GLRC_SECTOR = (0.42, 0.92)       # a blob reaching in to the first radius AND out to the second is a sector of the iris itself, not a reflection...
GLRC_SECTOR_IN = ((0.34, 0.55), 0.6)   # ...and so is one whose angles, further in (this band), are off their ring in the photo the same way as the blob:
                                 # along the blob's Lab step at least this share of it (a sector of heterochromia or a whitish wedge runs from the
                                 # pupil to the rim; a reflection lies over part of the radius)
GLRC_MIN_PCT = 0.8               # a blob counts from this share of the disc (light crypt rims are smaller)...
GLRC_MAX_PCT = 33.0              # ...and over this share in all it is a retake, not a fill
GLRC_LID_GROW = 4                # the thin lid's cap, grown by this many px at GLRC_SIDE, is never touched here
GLRC_LEVEL = 0.8                 # a too light area's low-pass brightness moves this share of the way down to the ring's, never below it
GLRC_LOWPASS = 120.0             # the low-pass of the render's luminance: blur radius side / this


def _ring_median(lab, rho, use, band, nb=30):
    """The median Lab at each radius (nb bins over band) over the pixels in use, mapped back onto the frame."""
    edges = np.linspace(band[0], band[1], nb)
    rb = np.clip(np.digitize(rho, edges) - 1, 0, len(edges) - 2)
    med = np.zeros((len(edges) - 1, lab.shape[-1]), np.float32)
    have = np.zeros(len(edges) - 1, bool)
    for b in range(len(edges) - 1):
        s = use & (rb == b)
        if s.sum() > 10:
            med[b], have[b] = np.median(lab[s], 0), True
    if have.any() and not have.all():
        idx = np.arange(len(have))
        med = np.stack([np.interp(idx, idx[have], med[have, c]) for c in range(med.shape[1])], 1).astype(np.float32)
    return med[rb]


def glare_veil_mask(out, src, r_frac=None, strict=True, debug=None):
    """(weight float32 GLRC_SIDE x GLRC_SIDE 0..1, pct of the disc) of the reflection left in the render (see the section above), or (None, pct).
    strict=False drops the light-tissue condition (GLRC_TISSUE_C: the looser variant, for comparison)."""
    if r_frac is None:
        r_frac = iris_radius_frac()
    n = GLRC_SIDE
    ax = (np.arange(n) + 0.5 - n / 2.0) / (r_frac * n)
    X, Y = np.meshgrid(ax, ax)
    rho = np.hypot(X, Y)
    rgb = lambda im: np.asarray(im.convert("RGB").resize((n, n), Image.BILINEAR), np.float32)
    ls = srgb_to_lab(rgb(src)).astype(np.float32)
    lr = srgb_to_lab(rgb(out)).astype(np.float32)
    lr = np.stack([_blur_f(lr[..., c], 2.0) for c in range(3)], -1)          # the render's level, not its fibres
    lid = np.zeros((n, n), bool)
    lw, _ = lid_cap_mask(src, r_frac)
    if lw is not None:
        lid = np.asarray(Image.fromarray(lw).resize((n, n), Image.BILINEAR), np.float32) > 0.05
        for _ in range(GLRC_LID_GROW):
            lid = _dilate8(lid)
    use = (rho > GLRC_BAND[0]) & (rho < GLRC_BAND[1]) & (ls[..., 0] > 6) & ~lid
    Ms = _ring_median(ls, rho, use, GLRC_BAND)
    Mr = _ring_median(lr, rho, use & (lr[..., 0] > 6), GLRC_BAND)
    C = lambda a: np.hypot(a[..., 1], a[..., 2])
    dls, dlr = ls[..., 0] - Ms[..., 0], lr[..., 0] - Mr[..., 0]
    src_light = dls >= GLRC_SRC_LIGHT
    src_grey = (C(ls) <= GLRC_SRC_GREY[0] * C(Ms)) & (dls >= GLRC_SRC_GREY[1])
    pale = ((src_light & ((dlr >= GLRC_OUT_LIGHT[0]) | ((dlr >= GLRC_OUT_LIGHT[1]) & (C(lr) <= GLRC_OUT_LIGHT[2] * C(Mr)))))
            | (src_grey & (C(lr) <= GLRC_OUT_GREY[0] * C(Mr)) & (dlr >= GLRC_OUT_GREY[1])))
    ev = pale & use
    m = (_blur_f(ev.astype(np.float32), 4.0) >= 0.4) & use
    if not m.any():
        return None, 0.0
    cratio = C(ls) / np.maximum(C(Ms), 1e-3)
    abin = (np.degrees(np.arctan2(Y, X)) % 360.0 / 5.0).astype(int) % 72
    lab_c, k = _components(m)
    disk = rho < 1.0
    nd = max(1.0, float(disk.sum()))
    keep = np.zeros_like(m)
    for i in range(1, k + 1):
        comp = lab_c == i
        pct = 100.0 * float(comp.sum()) / nd
        if pct < GLRC_MIN_PCT:
            continue
        if float(rho[comp].min()) <= GLRC_SECTOR[0] and float(rho[comp].max()) >= GLRC_SECTOR[1]:
            continue                                                       # from near the pupil to the rim: a sector of the iris (heterochromia, a whitish wedge)
        bins = np.unique(abin[comp])
        inner = np.isin(abin, bins) & (rho >= GLRC_SECTOR_IN[0][0]) & (rho <= GLRC_SECTOR_IN[0][1]) & (ls[..., 0] > 6)
        if inner.sum() >= 20:
            o = np.median(ls[comp] - Ms[comp], 0)
            i_ = np.median(ls[inner] - Ms[inner], 0)
            ol = float(np.linalg.norm(o))
            if ol > 1e-3 and float(np.dot(i_, o)) / ol >= GLRC_SECTOR_IN[1] * ol:
                continue                                                   # the same step further in: a sector, not a reflection
        if strict and float(np.median(dls[comp])) >= GLRC_SRC_LIGHT and float(np.median(cratio[comp])) > GLRC_TISSUE_C:
            continue                                                       # light and more colourful than the ring in the photo: real tissue
        keep |= comp
    if debug is not None:
        debug.update(candidates=m, kept=keep, cratio=cratio, dls=dls, lid=lid)
    tot = 100.0 * float(keep.sum()) / nd
    if not keep.any() or tot > GLRC_MAX_PCT:
        return None, tot
    w = np.clip(_blur_f(keep.astype(np.float32), 4.0) * 1.6, 0.0, 1.0) * ~lid
    return np.maximum(w, keep).astype(np.float32), tot


def glare_recolour(out, src, r_frac=None, strict=True):
    """The render out with the iris's chroma and, where it is too light, the iris's brightness level at each radius where a reflection the deglare
    left shows (glare_veil_mask), its fibres (the high-pass of its luminance) kept. The very object out when the switch is off, nothing is found, or
    anything fails."""
    if not GLRC_ON:
        return out
    try:
        w, _pct = glare_veil_mask(out, src, r_frac, strict=strict)
        if w is None:
            return out
        if r_frac is None:
            r_frac = iris_radius_frac()
        n = GLRC_SIDE
        y, cb, cr = out.convert("YCbCr").split()
        Yf = np.asarray(y, np.float32)
        Ylow = np.asarray(y.filter(ImageFilter.GaussianBlur(out.size[0] / GLRC_LOWPASS)), np.float32)
        small = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize((n, n), Image.BILINEAR), np.float32)
        CBs, CRs, YLs = small(np.asarray(cb, np.float32)), small(np.asarray(cr, np.float32)), small(Ylow)
        ax = (np.arange(n) + 0.5 - n / 2.0) / (r_frac * n)
        GX, GY = np.meshgrid(ax, ax)
        rho = np.hypot(GX, GY)
        edges = np.linspace(0.0, 1.02, 52)
        rb = np.clip(np.digitize(rho, edges) - 1, 0, len(edges) - 2)
        free = (w < 0.05) & (rho < 1.0) & (YLs > 12.0)
        refs = np.zeros((3, len(edges) - 1), np.float32)
        have = np.zeros(len(edges) - 1, bool)
        for b in range(len(edges) - 1):
            sel = free & (rb == b)
            if sel.sum() >= 12:
                refs[:, b] = np.median(CBs[sel]), np.median(CRs[sel]), np.median(YLs[sel])
                have[b] = True
        if not have.any():
            return out
        idx = np.arange(len(have))
        refs = np.stack([np.interp(idx, idx[have], r[have]) for r in refs]).astype(np.float32)
        big = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize(out.size, Image.BILINEAR), np.float32)
        W, RCB, RCR, RY = big(w), big(refs[0][rb]), big(refs[1][rb]), big(refs[2][rb])
        CB, CR = np.asarray(cb, np.float32).copy(), np.asarray(cr, np.float32).copy()
        CB += (RCB - CB) * W
        CR += (RCR - CR) * W
        Y2 = Yf + np.minimum(RY - Ylow, 0.0) * W * GLRC_LEVEL       # only ever down, and only as far as the ring's level: never darker than the iris there
        new = np.asarray(Image.merge("YCbCr", tuple(Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)) for a in (Y2, CB, CR))).convert("RGB"))
        return Image.fromarray(np.where((W > 0.0)[..., None], new, np.asarray(out.convert("RGB"))))
    except Exception as e:  # noqa: the render as it was
        print("snapeyes glare_recolour " + json.dumps({"error": _scrub(repr(e))[:160]}), flush=True)
        return out


# ---- the colour of a reflection the vision model boxed (2026-12-31, the owner's own green eye by a window: a blue spot, two turquoise panes and
# a violet ring round the pupil in the restoration). reflection_chroma judges a reflection by its blue lean against the iris and so must leave
# blue, grey and green eyes alone (REFL_IRIS_BLUE; his eye leans 8.5, the limit is 4); a window mirrored there kept its colour, and chroma_lock
# painted it on the fibres. Analyze names every reflection by a box, whatever the iris' colour: inside those boxes a patch that is lighter than
# the iris beside it and bluer (or, on a coloured iris, greyer) takes the iris' colour of its own radius from the angles next to the box. Only
# the colour: the light, the fibres and everything outside the boxes stay. A warmer patch (pigment) is never touched.
BOXC_ON = (os.environ.get("SNAPEYES_BOXCHROMA") or "on").strip().lstrip("\ufeff").strip().lower() not in ("off", "0", "false", "no")
BOXC_SIDE = 256                 # the patch is judged on a copy this size
BOXC_GROW = 0.015               # a box is grown by this share of the side: the pane's soft edge...
BOXC_FEATHER = 0.010            # ...and its weight is blurred by this much
BOXC_BAND = (0.30, 0.97)        # radii that are judged; the inner one never inside the pupil's edge + 0.04
BOXC_REF = (0.05, 5.0, 25.0)    # the iris' colour beside it: radius bins (iris radii), angle bins and angular sigma (degrees)
BOXC_LIFT = (2.0, 10.0)         # luma above the iris beside it: a reflection adds light
BOXC_BLUE = (1.5, 4.0)          # Cb/Cr units towards blue-cyan: none at the first, full from the second
BOXC_BLUE_ALONE = (7.0, 12.0)   # ...and so much bluer that it counts without being lighter (what a fill leaves of a blue pane)
BOXC_DARK = 0.70                # the iris' colour is not read where the photo is darker than this share of its ring: the pupil's edge, a lash
BOXC_GREY = (0.25, 0.50, 6.0)   # ...or this share of the iris' own colourfulness lost (an iris of at least the third, Cb/Cr units)
BOXC_MAX = 0.50                 # boxes over more than this share of the ring leave no iris to read the colour from


def box_chroma(crop, r_px, boxes, pupil_rho=None):
    """The crop with the iris' own colour inside the reflection boxes (pixels, [x0, y0, x1, y1]); the very object when nothing is found."""
    if not BOXC_ON or not boxes:
        return crop
    try:
        S, n = crop.size[0], BOXC_SIDE
        k = n / float(S)
        y, cb, cr = crop.convert("YCbCr").split()
        lo = lambda im: _blur_f(np.asarray(im.resize((n, n), Image.BOX), np.float32), 1.2)
        Y, CB, CR = lo(y), lo(cb), lo(cr)
        ax = (np.arange(n) + 0.5 - n / 2.0) / (r_px * k)
        X, YY = np.meshgrid(ax, ax)
        rho = np.hypot(X, YY)
        inner = max(BOXC_BAND[0], (pupil_rho or 0.0) + 0.04)
        ring = (rho > inner) & (rho < BOXC_BAND[1]) & (Y > 12.0)
        inb = np.zeros((n, n), bool)
        g = BOXC_GROW * n
        for b in boxes:
            x0, y0, x1, y1 = (float(v) * k for v in b)
            inb[max(0, int(math.floor(y0 - g))):max(0, int(math.ceil(y1 + g))), max(0, int(math.floor(x0 - g))):max(0, int(math.ceil(x1 + g)))] = True
        free = ring & ~inb & (Y > BOXC_DARK * float(np.median(Y[ring]))) if ring.any() else ring
        if free.sum() < 200 or not (ring & inb).any() or (ring & inb).sum() > BOXC_MAX * ring.sum():
            return crop
        # the iris' colour and light at each radius and angle, read outside the boxes only
        nr, na = int(math.ceil(1.0 / BOXC_REF[0])), int(round(360.0 / BOXC_REF[1]))
        ri = np.clip((rho / BOXC_REF[0]).astype(int), 0, nr - 1)
        ai = ((np.degrees(np.arctan2(YY, X)) % 360.0) / BOXC_REF[1]).astype(int) % na
        idx = ri * na + ai
        d = np.minimum(np.arange(na), na - np.arange(na)) * BOXC_REF[1]
        kern = np.exp(-0.5 * (d / BOXC_REF[2]) ** 2)
        spin = np.fft.rfft(kern)
        def spread(p):                                        # round the circle, then a little across the radii
            h = np.bincount(idx[free], weights=p[free], minlength=nr * na).reshape(nr, na)
            h = np.fft.irfft(np.fft.rfft(h, axis=1) * spin, n=na, axis=1)
            return h + 0.5 * (np.vstack([h[1:], h[-1:] * 0]) + np.vstack([h[:1] * 0, h[:-1]]))
        den = spread(np.ones((n, n), np.float32))
        ok = den > 3.0
        ref = lambda p: np.where(ok, spread(p) / np.maximum(den, 1e-6), np.median(p[free]))[ri, ai].astype(np.float32)
        RY, RCB, RCR = (_blur_f(ref(p), 2.0) for p in (Y, CB, CR))
        ramp = lambda v, a: np.clip((v - a[0]) / (a[1] - a[0]), 0.0, 1.0)
        u, v = RCB - 128.0, RCR - 128.0
        c2 = u * u + v * v
        own = ((CB - 128.0) * u + (CR - 128.0) * v) / np.maximum(c2, 1.0)            # 1: as colourful as the iris beside it, 0: grey
        grey = ramp(1.0 - own, BOXC_GREY[:2]) * (c2 >= BOXC_GREY[2] ** 2)
        lean = ((CB - RCB) - (CR - RCR)) / math.sqrt(2.0)
        w = np.maximum(np.maximum(ramp(lean, BOXC_BLUE), grey) * ramp(Y - RY, BOXC_LIFT), ramp(lean, BOXC_BLUE_ALONE)) * (inb & (rho > inner - 0.04) & (rho < 1.0))
        if float(w.max()) < 0.05:
            return crop
        w = np.clip(_blur_f(w.astype(np.float32), BOXC_FEATHER * n) * 1.4, 0.0, 1.0)
        big = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize((S, S), Image.BILINEAR), np.float32)
        W = big(w)
        CBf, CRf = np.asarray(cb, np.float32), np.asarray(cr, np.float32)
        plane = lambda a: Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8))
        new = Image.merge("YCbCr", (y, plane(CBf + (big(RCB) - CBf) * W), plane(CRf + (big(RCR) - CRf) * W))).convert("RGB")
        return Image.fromarray(np.where((W > 0.004)[..., None], np.asarray(new), np.asarray(crop.convert("RGB"))))
    except Exception as e:  # noqa: the crop as it was
        print("snapeyes box_chroma " + json.dumps({"error": _scrub(repr(e))[:160]}), flush=True)
        return crop


# ---- the red edge of a lid (2026-12-31, the owner's own eye with the phone's light: two orange patches at the foot of the restoration). The wet red
# margin of a lower lid that lid_cap_mask does not take for a cap keeps its colour in the photo, and chroma_lock paints it on the fibres the model drew
# there. An iris has no red of its own: pigment, a freckle and a brown sector go yellow as they go red (Cb falls with Cr), a lid's margin goes red
# alone. rim_red gives such a patch the iris' colour of its own radius beside it, as much of it as the patch is light. Only a patch that comes from
# the rim above or below: the true orange round a pupil (his 215102) is never touched. Colour only, and only for chroma_lock: every step and gate that
# has to see a lid keeps the photo as it was.
RIMR_ON = (os.environ.get("SNAPEYES_RIMRED") or "on").strip().lstrip("\ufeff").strip().lower() not in ("off", "0", "false", "no")
RIMR_RHO = (0.55, 0.65)         # nothing inside the first radius, all from the second
RIMR_AXIS = (65.0, 80.0)        # degrees from straight up or down: all within the first, nothing past the second
RIMR_RED = (2.0, 5.0)           # Cr above the iris beside it: none at the first, full from the second...
RIMR_CB = (0.35, 2.5)           # ...less this many times what Cb falls beyond this share of the Cr step (yellow or brown, not red)
RIMR_BAND = (0.84, 0.97)        # the red must be in this band at its angle...
RIMR_EDGE = (0.25, 0.55)        # ...in this share of it: none at the first, full from the second
RIMR_CORE = (8.0, 0.002)        # and somewhere clearly red: this much, over this share of the disc
RIMR_SIGMA = 40.0               # the iris beside it: angular sigma, degrees


def rim_red(crop, r_frac=None):
    """The crop with the iris' own colour where a lid's red margin lies on it (the text above); the very object when there is none."""
    if not RIMR_ON:
        return crop
    try:
        S, n = crop.size[0], BOXC_SIDE
        r_frac = r_frac or iris_radius_frac()
        y, cb, cr = crop.convert("YCbCr").split()
        lo = lambda im: _blur_f(np.asarray(im.resize((n, n), Image.BOX), np.float32), 1.2)
        Y, CB, CR = lo(y), lo(cb), lo(cr)
        ax = (np.arange(n) + 0.5 - n / 2.0) / (r_frac * n)
        X, YY = np.meshgrid(ax, ax)
        rho = np.hypot(X, YY)
        ramp = lambda v, a: np.clip((v - a[0]) / (a[1] - a[0]), 0.0, 1.0)
        ring = (rho > 0.30) & (rho < 0.98) & (Y > 12.0)
        if ring.sum() < 500:
            return crop
        nr, na = 20, 72
        ri = np.clip((rho * nr).astype(int), 0, nr - 1)
        ai = ((np.degrees(np.arctan2(YY, X)) % 360.0) / 5.0).astype(int) % na

        def red(ry, rcb, rcr):                                  # against the iris beside it, as colourful as a place this dark can be
            q = np.clip(Y / np.maximum(ry, 1.0), 0.35, 1.0)
            dr, db = CR - 128.0 - (rcr - 128.0) * q, CB - 128.0 - (rcb - 128.0) * q
            return dr - RIMR_CB[1] * np.maximum(0.0, -db - RIMR_CB[0] * np.maximum(dr, 0.0))

        rows = [ring & (ri == i) for i in range(nr)]
        med = lambda p: np.array([np.median(p[m]) if m.any() else np.median(p[ring]) for m in rows], np.float32)[ri]
        zone = ramp(rho, RIMR_RHO) * (1.0 - ramp(np.degrees(np.arctan2(np.abs(X), np.abs(YY))), RIMR_AXIS)) * (rho < 1.0)
        cand = (red(med(Y), med(CB), med(CR)) > RIMR_RED[0]) & (zone > 0) & ring
        free = ring & ~(_blur_f(cand.astype(np.float32), 3.0) > 0.08) & (Y > BOXC_DARK * float(np.median(Y[ring])))
        if not cand.any() or free.sum() < 200:
            return crop
        # the iris beside it: per radius, from the angles near by, without the candidates and the dark
        idx = ri * na + ai
        d = np.minimum(np.arange(na), na - np.arange(na)) * 5.0
        spin = np.fft.rfft(np.exp(-0.5 * (d / RIMR_SIGMA) ** 2))

        def spread(p):
            h = np.bincount(idx[free], weights=p[free], minlength=nr * na).reshape(nr, na)
            return np.fft.irfft(np.fft.rfft(h, axis=1) * spin, n=na, axis=1)
        den = spread(np.ones((n, n), np.float32))
        ref = lambda p: _blur_f(np.where(den > 3.0, spread(p) / np.maximum(den, 1e-6), np.median(p[free]))[ri, ai].astype(np.float32), 2.0)
        RY, RCB, RCR = ref(Y), ref(CB), ref(CR)
        p = red(RY, RCB, RCR)
        band = (rho > RIMR_BAND[0]) & (rho < RIMR_BAND[1])
        share = np.bincount(ai[band], weights=(p[band] > RIMR_RED[0]).astype(float), minlength=na) / np.maximum(np.bincount(ai[band], minlength=na), 1)
        share = np.max([np.roll(share, q) for q in (-2, -1, 0, 1, 2)], 0)
        w = ramp(p, RIMR_RED) * zone * _blur_f(ramp(share, RIMR_EDGE)[ai].astype(np.float32), 1.5)
        if float(((p > RIMR_CORE[0]) & (w > 0.5) & ring & (rho < RIMR_BAND[1])).sum()) < RIMR_CORE[1] * float((rho < 1.0).sum()):
            return crop
        q = np.clip(Y / np.maximum(RY, 1.0), 0.35, 1.0)        # a darker place holds less colour: chroma_lock lifts it with the light
        w = np.clip(_blur_f(w.astype(np.float32), 2.0) * 1.5, 0.0, 1.0)
        big = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize((S, S), Image.BILINEAR), np.float32)
        W = big(w)
        mix = lambda ch, r: Image.fromarray(np.clip(np.round(np.asarray(ch, np.float32) * (1.0 - W) + big(128.0 + (r - 128.0) * q) * W), 0, 255).astype(np.uint8))
        new = Image.merge("YCbCr", (y, mix(cb, RCB), mix(cr, RCR))).convert("RGB")
        return Image.fromarray(np.where((W > 0.004)[..., None], np.asarray(new), np.asarray(crop.convert("RGB"))))
    except Exception as e:  # noqa: the crop as it was
        print("snapeyes rim_red " + json.dumps({"error": _scrub(repr(e))[:160]}), flush=True)
        return crop


DARK_BLEND = 24.0        # below this luminance a colour ratio is noise, so the lift is applied as an offset
PUPIL_EDGE_FRAC = 0.25
PUPIL_DARK = (10.0, 30.0)   # pupil colour: full neutral below the first luminance, none above the second
PUPIL_FLAT = (0.50, 0.85)   # reflections in the pupil below the first share of the iris brightness are flattened fully, above the second not at all
PUPIL_STATS_RR = 0.86       # the pupil measurements (pupil_radius, _pupil_params) read nothing beyond 0.84 of the iris radius
PUPIL_GRADE_SHIFT = 0.05    # the grade's pupil (neutral_pupil) is centred on the render's own pupil (pupil_circle
                            # on the luma before sculpting) when that lies this far (iris radii) or more off the frame
                            # centre: a disk centred on the frame overhung an off-centre pupil and pulled the iris next
                            # to it down to the pupil floor (a "bite"), and left the pupil's far edge with its colour.
                            # Nearer: as before


SCLERA_RAMP = (0.70, 0.84)    # the intruder test fades in across this band of the iris radius
LID_SECTORS = 48              # 7.5 degree arcs of the outer band, each judged as lid or iris
LID_BRIGHT = (1.30, 1.55)     # an arc's median brightness vs its radius: iris arcs stay below the first


def pale_intruders(arr, rr):
    """How much of each pixel is eyelid skin or sclera reaching into the frame, 0..1.

    The earlier test compared everything beyond 0.72 of the radius with the INNER iris and switched on with a
    hard edge. A light eye whose outer fibres are cream then had its whole outer ring darkened, with a visible
    circle where the test began - the first thing a customer would notice. Brightness alone cannot separate a
    lid from a cream patch: measured on real irises, the brightest patches reach 1.4-1.5x the median of their own
    radius, and a lid is about 1.7x. What does separate them is shape. A lid comes in from outside and covers a
    broad arc right up to the edge of the frame; a patch of pale fibres is local. So a sector of the outer band
    has to read as lid first, and only inside such sectors are the brighter pixels pushed out, fading in over a
    band of radius instead of starting at a line.

    arr: S x S x 3 pixels (uint8 or float32), rr: _radius_grid() of the frame. Returns a float32 S x S map."""
    p = _pale_intruders(arr, rr)
    return np.zeros(arr.shape[:2], np.float32) if p is None else p


PALE_MAP_MAX = 1024           # the lid map is a heavily blurred field (2.5% of the frame): when the graded output is
                             # larger than this, a frame above this side has it measured on a box-averaged copy this
                             # size and scaled back up. At 4096 px that is 0.8 s instead of 5.5 s. A preview-sized
                             # output (<= this) always gets the exact map, whatever the input size: the reduced one
                             # moved a 1024 artwork from a 1025 px input by up to 11 levels.

def _resize_plane(p, n, resample):
    """A float32 plane resized to n x n in PIL mode F: BOX to average down, BILINEAR to scale back up."""
    return np.asarray(Image.fromarray(np.ascontiguousarray(p, dtype=np.float32)).resize((n, n), resample), dtype=np.float32)


def _pale_intruders(arr, rr=None, R=None, reduce=True):
    """pale_intruders() that returns None when no arc of the outer band reads as lid, which is the usual case.
    The map would then be all zeros and pushing zeros out changes nothing, so studio_grade skips the step.
    Statistics are taken on 1-D pixel lists instead of full-frame masks, and the full-frame part runs in row
    bands; every number is computed with the expression the whole-frame version used.
    rr: the frame's _radius_grid(), or R (iris radius in pixels) to let this build its own. Only with R and
    reduce does a frame larger than PALE_MAP_MAX get the reduced-size measurement."""
    S = arr.shape[0]
    lum = np.empty((S, S), np.float32)
    sat = np.empty((S, S), np.float32)
    exact_ints = arr.dtype == np.uint8
    for r0, r1 in _row_chunks(S, S):
        if exact_ints:
            # uint8 pixels: max, min and the channel sum are exact integers, so taking them per channel in
            # integer arithmetic gives the very floats arr.astype(float32).max/min/mean(axis=2) gave, without
            # numpy's slow reductions over a length-3 axis (1.1 s of the 4096 px grade)
            a8 = arr[r0:r1]
            r_, g_, b_ = a8[..., 0], a8[..., 1], a8[..., 2]
            mx = np.maximum(np.maximum(r_, g_), b_).astype(np.float32)
            mn = np.minimum(np.minimum(r_, g_), b_).astype(np.float32)
            lum[r0:r1] = (r_.astype(np.uint16) + g_ + b_).astype(np.float32) / 3
        else:
            a = np.asarray(arr[r0:r1], dtype=np.float32)
            mx, mn = a.max(axis=2), a.min(axis=2)
            lum[r0:r1] = a.mean(axis=2)
        sat[r0:r1] = (mx - mn) / np.maximum(mx, 1.0)
    full = S                         # the frame the map is returned at
    if R is not None and reduce and S > PALE_MAP_MAX:
        S = PALE_MAP_MAX             # from here on S is the side the map is measured at
        lum = _resize_plane(lum, S, Image.BOX)
        sat = _resize_plane(sat, S, Image.BOX)
    if rr is None or S != full:
        rr = _radius_grid(S, R * S / full)
    rad = max(1.0, S * 0.025)
    if S != full:
        # the box width the full frame would blur with, scaled down, to the nearest odd width: rounding 0.025 S
        # at the small size instead widened the blur 3%, and the lid test's medians moved enough to change the
        # map by up to 0.05 (11 levels on a white pixel, measured on a real 4K render); matched it is 0.017
        want = (2 * max(1, int(round(max(1.0, full * 0.025)))) + 1) * S / full
        rad = float(max(1, int(round((want - 1) / 2))))
    lum_b = _blur_f(lum, rad); del lum
    sat_b = _blur_f(sat, rad); del sat

    starts = np.arange(0.40, 1.00, 0.04)
    span = (rr >= starts[0]) & (rr < starts[-1] + 0.04)      # every pixel any of the bins below can hold
    r_1d, l_1d, s_1d = rr[span], lum_b[span], sat_b[span]
    del span
    centres, ml, ms = [], [], []
    for a in starts:
        sel = (r_1d >= a) & (r_1d < a + 0.04)
        if sel.sum() > 40:
            centres.append(a + 0.02); ml.append(float(np.median(l_1d[sel]))); ms.append(float(np.median(s_1d[sel])))
    del r_1d, l_1d, s_1d
    if len(centres) < 3:
        return None
    # A heavy lid can own a whole radius, so the reference may not climb above the iris because of it. The iris
    # reference is the BRIGHTEST inner radius: the innermost bins can still be pupil on a dilated eye, which is
    # exactly how the old test mistook a light outer ring for sclera. Outer radii of a real iris are no brighter
    # than its brightest inner one, since the limbal ring darkens towards the edge.
    inner = max(m for c, m in zip(centres, ml) if c < 0.80)
    ml = np.minimum(np.array(ml), inner * 1.10)

    # which arcs of the outer band read as lid: broad, bright, and no more colourful than the iris there
    by, bx = np.nonzero((rr > 0.82) & (rr < 0.94))
    rb = rr[by, bx]
    ratio_b = lum_b[by, bx] / np.maximum(np.interp(rb, centres, ml).astype(np.float32), 1.0)
    sratio_b = sat_b[by, bx] / np.maximum(np.interp(rb, centres, ms).astype(np.float32), 1e-3)
    ang_b = (np.degrees(np.arctan2(by - S / 2 + 0.5, bx - S / 2 + 0.5)) + 360.0) % 360.0
    del by, bx, rb, sat_b
    step = 360.0 / LID_SECTORS
    gate = np.zeros(LID_SECTORS, np.float32)
    for i in range(LID_SECTORS):
        sel = (ang_b >= i * step) & (ang_b < (i + 1) * step)
        if sel.sum() > 20:
            r_ = float(np.median(ratio_b[sel])); s_ = float(np.median(sratio_b[sel]))
            gate[i] = np.clip((r_ - LID_BRIGHT[0]) / (LID_BRIGHT[1] - LID_BRIGHT[0]), 0, 1) * np.clip((1.05 - s_) / 0.25, 0, 1)
    gate = np.maximum(gate, 0.5 * (np.roll(gate, 1) + np.roll(gate, -1)) * (gate > 0))   # close pinholes inside a lid
    if not gate.any():
        return None

    out = np.empty((S, S), np.float32)
    lo, hi = SCLERA_RAMP
    sect = np.arange(LID_SECTORS) * step + step / 2
    for r0, r1 in _row_chunks(S, S):
        rc = rr[r0:r1]
        ratio = lum_b[r0:r1] / np.maximum(np.interp(rc, centres, ml).astype(np.float32), 1.0)
        # the angle is taken on full contiguous planes, as before: a broadcast view could take a different
        # (scalar instead of vector) arctan2 loop on some CPUs
        dy = np.empty(rc.shape); dy[:] = (np.arange(r0, r1) - S / 2 + 0.5)[:, None]
        dx = np.empty(rc.shape); dx[:] = (np.arange(S) - S / 2 + 0.5)[None, :]
        ang = (np.degrees(np.arctan2(dy, dx)) + 360.0) % 360.0
        g = np.interp(ang, sect, gate, period=360.0)
        brighter = np.clip((ratio - 1.12) / 0.30, 0.0, 1.0)
        ramp = np.clip((rc - lo) / (hi - lo), 0.0, 1.0)
        out[r0:r1] = (brighter * g * ramp).astype(np.float32)
    if S != full:
        out = _resize_plane(out, full, Image.BILINEAR)
    return out


def pupil_radius(lum, rr):
    """Where the pupil ends, in units of the iris radius, read from the image: the first radius at which the
    median brightness climbs halfway from the centre to the iris. None if the centre is not dark.
    The 0.02 bins are consecutive edges of one arange, so each pixel belongs to exactly one bin: searchsorted
    finds it with the same >= / < comparisons the per-bin masks made, in one pass instead of 42."""
    edges = np.arange(0.0, 0.86, 0.02)
    within = rr < edges[-1]
    r_1d, l_1d = rr[within], lum[within]
    del within
    k = (np.searchsorted(edges, r_1d, side="right") - 1).astype(np.int16)
    counts = np.bincount(k, minlength=len(edges) - 1)
    l_sorted = l_1d[np.argsort(k, kind="stable")]
    meds = np.full(len(edges) - 1, np.nan)
    pos = 0
    for i, c in enumerate(counts[:len(edges) - 1]):
        if c > 12:
            meds[i] = float(np.median(l_sorted[pos:pos + c]))
        pos += int(c)
    core = np.nanmedian(meds[:4])
    iris = np.nanmedian(meds[(edges[:-1] >= 0.6) & (edges[:-1] < 0.84)])
    if not np.isfinite(core) or not np.isfinite(iris) or core > 45.0 or iris - core < 25.0:
        return None
    # a quarter of the way up, not half: on a brown eye with a darker collarette, halfway counted that iris
    # tissue as pupil and greyed it. Erring small only leaves a sliver of rim untouched, which is harmless.
    half = core + PUPIL_EDGE_FRAC * (iris - core)
    above = np.where(meds > half)[0]
    if not len(above):
        return None
    return float(np.clip(edges[above[0]], 0.10, 0.72))


def neutral_pupil(arr, rr, tone):
    """The pupil is a hole, not a surface. Take its colour out, and flatten whatever it reflected.

    `tone` is the neutral luminance the pupil should sit at. Two jobs:
    1. colour: what a phone records in a pupil is sensor noise, and every professional print measured is neutral
       there; gated on darkness so the pigmented ruff keeps its colour.
    2. reflections: a pupil mirrors the room - a window, furniture, the person holding the phone - and the image
       model renders that faithfully. None of it belongs to the eye, so inside the pupil anything brighter than
       its own dark floor is pulled down to it. Gated on brightness relative to the iris, so if the edge estimate
       ever overshoots into iris tissue that tissue is left alone, and the very brightest speck survives as a
       natural catchlight."""
    pp = _pupil_params(tone, rr)
    return arr if pp is None else _pupil_apply(arr, rr, tone, pp)


def _pupil_params(tone, rr):
    """The whole-frame measurements neutral_pupil() needs: (rho, floor, iris_med), or None without a pupil.
    floor and iris_med are None when the core or ring is too small to measure (then nothing is flattened)."""
    rho = pupil_radius(tone, rr)
    if rho is None:
        return None
    floor = iris_med = None
    core = rr < 0.8 * rho
    ring = (rr > 0.60) & (rr < 0.84)
    if core.sum() > 20 and ring.any():
        floor = float(np.percentile(tone[core], 15))
        iris_med = float(np.median(tone[ring]))
    return rho, floor, iris_med


def _pupil_apply(arr, rr, tone, pp):
    """The per-pixel half of neutral_pupil(), for any block of pixels. Outside rr < 1.04 rho it returns arr
    unchanged (as float64), which is why studio_grade only runs it on the pupil's bounding box."""
    rho, floor, iris_med = pp
    lum = tone
    inside = np.clip((rho * 1.04 - rr) / max(rho * 0.10, 1e-3), 0.0, 1.0)      # soft edge at the pupil rim
    lo, hi = PUPIL_DARK
    dark = np.clip((hi - lum) / (hi - lo), 0.0, 1.0)
    w = inside * dark
    if floor is not None:
        rim = np.clip((rho - rr) / max(rho * 0.10, 1e-3), 0.0, 1.0)             # full inside 0.9 rho, none at the rim
        not_iris = np.clip((PUPIL_FLAT[1] * iris_med - lum) / ((PUPIL_FLAT[1] - PUPIL_FLAT[0]) * iris_med), 0.0, 1.0)
        flat = rim * not_iris
        lum = lum - flat * np.maximum(lum - floor, 0.0)
        w = np.maximum(w, flat)
    w = w[..., None]
    return arr * (1.0 - w) + lum[..., None] * w


def _pupilgeo():
    """pupilgeo imports this module, so it is imported where it is used."""
    from . import pupilgeo
    return pupilgeo


def _grade_pupil_circle(lum, R, S, w0):
    """(cx, cy, rho, edge) of the render's own pupil in iris radii from the frame centre, read by pupil_circle from the
    luma of the grade's window before sculpting (lum, starting at frame index w0 on both axes; the sculpting darkens a
    shaded collarette until it joins the pupil), or None."""
    n = lum.shape[0]
    m = min(n, PUPIL_LOCK_SIDE)
    small = np.asarray(Image.fromarray(lum.astype(np.float32), mode="F").resize((m, m), Image.BOX), dtype=np.float32)
    pc = pupil_circle(small, R / n)
    if pc is None:
        return None
    d = (w0 + n / 2.0 - S / 2.0) / R          # the window's centre against the frame's (at most half a pixel)
    return pc[0] + d, pc[1] + d, pc[2], pc[3]


def _grade_pupil_centre(lum, R, S, w0):
    """(cx, cy, edge) of that circle when it lies PUPIL_GRADE_SHIFT or more off the frame centre; else None (the grade
    keeps its frame-centred pupil)."""
    pc = _grade_pupil_circle(lum, R, S, w0)
    return (pc[0], pc[1], pc[3]) if pc is not None and math.hypot(pc[0], pc[1]) >= PUPIL_GRADE_SHIFT else None


def studio_ease(im, r_frac):
    """0..1: how much of the studio sculpting this iris gets. 0 at professional fibre detail, 1 on a soft crop."""
    have = fibre_detail(im, r_frac)
    return float(np.clip((9.0 - have) / 6.0, 0.0, 1.0))


def studio_grade(im, r_frac, out=1024, fill=None, local=None, micro=None, sat=None, sclera=None, trim=None, master_map=False):
    """Turn a masked iris square into the fine-art frame: limbus-tight, pure black outside, sculpted fibres.

    A phone crop carries a slice of sclera or eyelid at the bottom of the disk and sits small inside its frame.
    A studio print does neither: the iris is the whole picture. Everything here is arithmetic on the pixels the
    camera captured, so it deepens what is real instead of inventing what is not.

    Cost: only the square around the trimmed disk ever reaches the output, so steps 2-3 run on that window
    alone (two thirds of the frame); the blurs that feed them still see the whole frame. Every per-pixel step
    runs in row bands (_row_chunks) with the same expression it had on the whole frame, so the picture is
    bit-identical to the whole-frame version whenever out <= PALE_MAP_MAX (every preview), whatever the input
    size. Only a larger output from an input above PALE_MAP_MAX (the 4096 px renders) has its lid map measured
    on a reduced copy.
    At 4096 px: ~5 s and ~0.5 GB instead of ~25 s and 2.7 GB."""
    fill = STUDIO_FILL if fill is None else fill
    # the studio macro render already arrives razor sharp. Sharpening it again is what produced the
    # speckled dark pixels the owner spotted, so the sculpting is scaled down by how much fibre detail
    # the input already carries: none of it at professional levels, all of it on a soft crop.
    if local is None or micro is None:
        ease = studio_ease(im, r_frac)
        local = STUDIO_LOCAL * ease if local is None else local
        micro = STUDIO_MICRO * ease if micro is None else micro
    trim = STUDIO_TRIM if trim is None else trim
    sat = STUDIO_SAT if sat is None else sat
    sclera = STUDIO_SCLERA if sclera is None else sclera

    S = im.size[0]
    R = max(1.0, r_frac * S)
    src_im = im if im.mode == "RGB" else im.convert("RGB")
    src = np.asarray(src_im)                     # uint8; the float32 pixels are rebuilt band by band from it

    # The window: the square around the disk cut at trim x the limbus (step 4), widened if need be to the
    # radius the pupil statistics read (PUPIL_STATS_RR), clipped to the frame. It is the same range for rows and
    # columns; every pixel outside it is thrown away by step 4 and read by nothing. At the default trim it is
    # exactly the step-4 square.
    Rt = R * trim
    side = int(round(2 * Rt))
    x0 = y0 = int(round(S / 2 - Rt))
    w0 = max(0, min(x0, int(math.floor(S / 2 - PUPIL_STATS_RR * R))))
    w1 = min(S, max(x0 + side, int(math.ceil(S / 2 + PUPIL_STATS_RR * R))))
    n = w1 - w0
    ax = (np.arange(S) - S / 2 + 0.5) ** 2       # rr of any block is sqrt(ax[cols] + ax[rows]) / R, as _radius_grid

    # 1. push the pale intruders out of the outer rim: sclera and eyelid are brighter and far less saturated
    #    than iris, so they can be identified without touching the iris itself. No lid found = nothing to do.
    # master_map: the caller draws a master (a 4096 px canvas), so the lid map is measured on the box-averaged copy even when this disc is drawn under
    # PALE_MAP_MAX (the many small irises of a family: the map moved by at most 3 levels on the eyes measured, 2026-10-21); a preview keeps the exact map
    pale = _pale_intruders(src, R=R, reduce=out > PALE_MAP_MAX or bool(master_map)) if sclera > 0 else None

    def pixels(r0, r1, c0=w0, c1=w1):
        """The float32 pixels of rows r0..r1, columns c0..c1 after step 1 (absolute frame indices)."""
        a = src[r0:r1, c0:c1].astype(np.float32)
        if pale is not None:
            a = a * (1.0 - pale[r0:r1, c0:c1] * sclera)[..., None]
        return a

    # 2. sculpt: large-radius unsharp gives the fibres relief, small-radius separates them. This runs on
    #    luminance alone - applied per channel it would pull the channels apart and quietly saturate the
    #    whole iris, which is not enhancement, it is a colour cast. The blurs see the whole frame.
    if pale is None:
        base = src_im                             # step 1 changed nothing: the pixels are the input's own
    else:
        b8 = np.empty(src.shape, np.uint8)
        for r0, r1 in _row_chunks(S, S):
            b8[r0:r1] = np.clip(pixels(r0, r1, 0, S), 0, 255).astype(np.uint8)
        base = Image.fromarray(b8)
        del b8

    def lum_of(img):
        """Luminance of the window of a blurred frame."""
        a8 = np.asarray(img)
        p = np.empty((n, n, 1), np.float32)
        for r0, r1 in _row_chunks(n, n):
            p[r0:r1] = _lum3(a8[w0 + r0:w0 + r1, w0:w1])
        return p

    big = lum_of(base.filter(ImageFilter.GaussianBlur(max(2.0, S * 0.045))))
    sml = lum_of(base.filter(ImageFilter.GaussianBlur(max(1.0, S * 0.004))))
    del base
    lum_all = np.empty((n, n, 1), np.float32)     # luminance of the step-1 pixels of the window, used twice below
    sculpted = np.empty((n, n, 1), np.float32)
    for r0, r1 in _row_chunks(n, n):
        lum = _lum3(pixels(w0 + r0, w0 + r1)) if pale is not None else _lum3(src[w0 + r0:w0 + r1, w0:w1])
        lum_all[r0:r1] = lum
        sculpted[r0:r1] = soft_shoulders(lum + (lum - big[r0:r1]) * local + (lum - sml[r0:r1]) * micro)
    del big, sml

    # 3b (measured first, applied below). The pupil is a hole, not a surface: the colour a phone records there
    #     is sensor noise and a reflection of the room, and every professional print measured is neutral there.
    #     Found from the image itself and gated on darkness, so the pigmented ruff and any iris crypt keep their
    #     colour. Its tone is the luminance before the per-channel guard, which would otherwise lift a black hole
    #     to dark grey. It can only change pixels with rr < 1.04 rho, so it runs on that bounding box alone.
    #     Its statistics only read rr < 0.84, which lies inside the window, so the window gives the same numbers.
    #     A pupil PUPIL_GRADE_SHIFT or more off centre is measured and flattened round its own centre; its rings
    #     then reach past the window on one side, which only leaves them fewer pixels.
    tone = sculpted[..., 0]
    rr = np.sqrt(ax[None, w0:w1] + ax[w0:w1, None]) / R
    pcx = pcy = 0.0
    circ = _grade_pupil_circle(lum_all[..., 0], R, S, w0)
    centre = (circ[0], circ[1], circ[3]) if circ is not None and math.hypot(circ[0], circ[1]) >= PUPIL_GRADE_SHIFT else None
    if centre is not None:                                   # an off-centre pupil: its own centre, not the frame's
        pcx, pcy = centre[0], centre[1]
        xs = (np.arange(w0, w1) - S / 2 + 0.5) / R
        rr = np.sqrt((xs[None, :] - pcx) ** 2 + (xs[:, None] - pcy) ** 2)
    pp = _pupil_params(tone, rr)
    if centre is not None and pp is not None and pp[0] > centre[2]:
        pp = (centre[2],) + pp[1:]                           # and never wider than that pupil's own edge
    wide = None if pp is None else _pupilgeo().grade_pupil(circ, lum_all[..., 0], R, S, w0, pp[0])
    if wide is not None:                                     # a scene lit inside the pupil: the radial median stopped short of its edge
        pcx, pcy = wide[0], wide[1]
        xs = (np.arange(w0, w1) - S / 2 + 0.5) / R
        rr = np.sqrt((xs[None, :] - pcx) ** 2 + (xs[:, None] - pcy) ** 2)
        pp2 = _pupil_params(tone, rr)
        pp = pp if pp2 is None else (wide[2],) + pp2[1:]
    box = None
    if pp is not None:
        pos = np.arange(w0, w1) - S / 2 + 0.5
        rows = np.nonzero(np.abs(pos - pcy * R) <= pp[0] * 1.04 * R + 2.0)[0]
        cols = np.nonzero(np.abs(pos - pcx * R) <= pp[0] * 1.04 * R + 2.0)[0]
        if len(rows) and len(cols):
            box = (int(rows[0]), int(rows[-1]) + 1, int(cols[0]), int(cols[-1]) + 1)   # window indices

    graded = np.empty((n, n, 3), np.uint8)
    for r0, r1 in _row_chunks(n, n):
        a = pixels(w0 + r0, w0 + r1)
        lum = lum_all[r0:r1]
        sc = sculpted[r0:r1]
        # Midtones take the new luminance as a ratio, which keeps every pixel's colour proportions intact. Near
        # black that ratio stops meaning anything: the toe lifts a pupil of luminance 0.9 to 7.5, and a ratio of
        # 8 multiplies whatever faint tint the sensor left there into a navy disc. So dark pixels take the same
        # luminance change as a neutral offset instead, and the two blend smoothly across the shadows.
        #   a = t * (a * ratio) + (1 - t) * (a + (sc - lum)), evaluated in place with the same operand order
        ratio = sc / np.maximum(lum, 1.0)
        t = np.clip(lum / DARK_BLEND, 0.0, 1.0)
        mid = a * ratio
        mid *= t
        a += sc - lum
        a *= 1.0 - t
        a += mid
        del mid, ratio, t
        _soft_shoulders_inplace(a)   # per channel: keeps a saturated dark fibre off zero once saturation is added
        # 3. colour depth, on its own knob, so the number means what it says:  a = grey + (a - grey) * (1 + sat)
        grey = _lum3(a)
        a -= grey
        a *= 1.0 + sat
        a += grey
        if box is not None:
            b0, b1 = max(r0, box[0]), min(r1, box[1])
            if b0 < b1:
                c0, c1 = box[2], box[3]
                blk = _pupil_apply(a[b0 - r0:b1 - r0, c0:c1], rr[b0:b1, c0:c1], tone[b0:b1, c0:c1], pp)
                a[b0 - r0:b1 - r0, c0:c1] = np.clip(blk, 0, 255).astype(np.uint8)
        np.clip(a, 0, 255, out=a)
        graded[r0:r1] = a.astype(np.uint8)
    del sculpted, lum_all, tone, pale, rr

    # 4. limbus-tight framing: scale the disk so it fills the requested share of the frame. The window is the
    #    trimmed square itself unless that square reaches past the frame (a large r_frac: that part stays
    #    black) or a small trim made the window wider than it.
    if (w0, w1) == (x0, x0 + side):
        tight = Image.fromarray(graded)
    else:
        a0, a1 = max(x0, w0), min(x0 + side, w1)      # rows = columns: the part of the square inside the window
        t = np.zeros((side, side, 3), np.uint8)
        if a0 < a1:
            t[a0 - y0:a1 - y0, a0 - x0:a1 - x0] = graded[a0 - w0:a1 - w0, a0 - w0:a1 - w0]
        tight = Image.fromarray(t)
        del t
    del graded
    target = max(8, int(round(out * fill)))
    t8 = np.asarray(tight.resize((target, target), Image.LANCZOS))
    del tight

    # 5. pure black outside the limbus, with only a hairline of softness so the circle stays crisp
    res = np.zeros((out, out, 3), np.uint8)
    off = (out - target) // 2
    for r0, r1 in _row_chunks(target, target):
        disk = t8[r0:r1].astype(np.float32) * disk_alpha(target, target / 2.0, 0.012, rows=(r0, r1))[..., None]
        res[off + r0:off + r1, off:off + target] = np.clip(disk.astype(np.float32), 0, 255).astype(np.uint8)
    return Image.fromarray(res)

# ----------------------------------------------------------------------------- colour QA
QA_RING = (0.45, 0.90)       # iris ring for the colour check: clear of most pupils and of the limbal shadow
QA_SIZE = 256                # both images are compared at this size...
QA_BLUR = 2.0                # ...after a light blur: the model redraws fibres, and a fibre moved by a pixel is not a colour change
QA_RING_DE00_MAX = 10.0      # median ring dE00 above this = the render no longer looks like the photo's eye colour.
                             # Measured 2026-09-23 on ten real renders: with lightness held equal, every render
                             # after chroma_lock is within 0.6-1.3 of its source (3.2-5.9 before the lock), so
                             # what is left is the model relighting the iris: 215120 moved L* -1.6 (2.8, reads
                             # true), 215102 +13.9 (13.2) and 215208 +18.0 (16.0) came back visibly paler
# A master made from the approved preview is the preview at full size (preview_lock gives it the preview's tone: -0.43 to -0.49 L* on the four masters of the A12 run, 2026-10-12) and preview_qa
# checks exactly that, so the check of such a master against the PHOTO reads what the studio look did to the photo, which the customer saw and approved. That look lifts the iris ring: +9.6 L*
# on the median of 22 screened eyes (-3.1 to +17.0, one photo +30.8), so the full dE00 limit above held 7 of the 22 for lightness alone, among them the owner's own d01 (colour-only dE00 1.2,
# L* +16.6, held). With QA_TONE on, a master made from a preview fails this check for a COLOUR that moved (the colour-only dE00 against the photo above QA_RING_DE00_MAX) or a TONE that moved
# further than the studio look moves one (more than QA_TONE_DL_MAX L*: 20 against 17.0 at most on 21 of the 22 eyes, the 22nd at 30.8); a master made without a preview keeps the full limit
# (it is the model's own second opinion of the photo, as above). SNAPEYES_QATONE=off (or 0 / false / no) restores the full limit everywhere. Read once at import.
QA_TONE_DL_MAX = 20.0
# The PREVIEW's own check (/api/enhance), 2026-11-27. The page shows a warning under the result when this check fails ("colours may differ slightly from your eye ... daylight or a
# torch from the side", src/try/multi.ts colourOff), and with the full limit it failed for lightness alone: the owner's own photo taken with the torch read dE00 14.05 of which colour
# only 0.55 and L* +15.6, so the best-lit photo there is was told to find better light; on the live site 9 of 25 previews of the week failed. The preview is now read by the tone
# rule too, with a tighter colour limit than the master's: after chroma_lock a normally lit photo is within 0.5 to 1.3 colour-only (ten renders of 2026-09-23, the owner's two of
# today 0.55 and 0.89), and a dark photo whose colour the lock scaled up with the model's lift read 8.27 (a visitor of 2026-11-26), which is a colour that may really differ.
QA_PREVIEW_HUE_MAX = 5.0
QA_TONE_ON = (os.environ.get("SNAPEYES_QATONE") or "on").strip().lstrip("\ufeff").lower() not in ("off", "0", "false", "no")
# SNAPEYES_GATE2 (DG6 step 2a, 2026-10-13): the three added detectors of the lid rule of the restoration gate (api/_lib/styles/gate.py lid_extra: lid_colour_wedge, lid_lash_lines,
# lid_ring_structure). PREPARED, OFF BY DEFAULT: unset, empty, off, 0, false and no are off; on, 1, yes or true turns them on. Read once at import (BOM safe). It is read here and not in
# gate.py because the style package reads no environment (no os in its modules, test_gate_seal.py); gate.lid asks L.GATE2_ON when it runs, so every path that measures a profile agrees.
GATE2_ON = (os.environ.get("SNAPEYES_GATE2") or "").strip().lstrip("\ufeff").strip().lower() not in ("", "off", "0", "false", "no")
# SNAPEYES_COUNTER (2026-10-20): the anonymous counter of api/_lib/counter.py (a beacon per step of a visit, the campaign code, the classes of device and browser). ON by default,
# because the privacy policy that describes it ships in the same release: unset, empty, on, 1, yes and true are on; off, 0, false and no (any case, BOM safe) turn it off. Read once at
# import, so a change needs a redeploy. Off, the beacon route counts nothing and /api/health and GET /api/checkout say counter false, which is how the pages know to send nothing.
COUNTER_ON = (os.environ.get("SNAPEYES_COUNTER") or "on").strip().lstrip("\ufeff").strip().lower() not in ("off", "0", "false", "no")
# SNAPEYES_FEEDBACK (2026-10-20): the anonymous feedback box of /try (api/_lib/feedback.py: six chips and an optional text of up to 300 characters, kept 90 days). ON by default, because the privacy
# policy that describes it ships in the same release; off, 0, false and no (any case, BOM safe) turn it off. Read once at import. Off, the beacon route keeps nothing and /api/health and
# GET /api/checkout say feedback false, which is how /try knows not to show the box.
FEEDBACK_ON = (os.environ.get("SNAPEYES_FEEDBACK") or "on").strip().lstrip(chr(0xFEFF)).strip().lower() not in ("off", "0", "false", "no")
PUPIL_NEUTRAL_MAX = 1.5      # |Cb| and |Cr| of the pupil core: every professional print measured sits inside this
PUPIL_QA_DARK = 8.0          # an off-centre pupil's core is centred on its pixels this close to its darkest (grey
                             # levels)

def srgb_to_lab(rgb):
    """sRGB (0-255, any shape ending in 3) to CIELAB, D65 / 2 degree: the same conversion as skimage.color.rgb2lab."""
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    lin = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = lin @ np.array([[0.412453, 0.357580, 0.180423],
                          [0.212671, 0.715160, 0.072169],
                          [0.019334, 0.119193, 0.950227]]).T
    xyz = xyz / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)
    return np.stack([116.0 * f[..., 1] - 16.0, 500.0 * (f[..., 0] - f[..., 1]), 200.0 * (f[..., 1] - f[..., 2])], -1)

def ciede2000(lab1, lab2):
    """CIEDE2000 colour difference (kL = kC = kH = 1; Sharma, Wu and Dalal 2005), vectorised over any shape
    ending in 3. numpy only, so the deployed function does not need scikit-image."""
    L1, a1, b1 = np.moveaxis(np.asarray(lab1, np.float64), -1, 0)
    L2, a2, b2 = np.moveaxis(np.asarray(lab2, np.float64), -1, 0)
    p7 = 25.0 ** 7
    c7 = ((np.hypot(a1, b1) + np.hypot(a2, b2)) / 2.0) ** 7
    G = 0.5 * (1.0 - np.sqrt(c7 / (c7 + p7)))
    a1p, a2p = (1.0 + G) * a1, (1.0 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p, h2p = np.arctan2(b1, a1p) % (2 * np.pi), np.arctan2(b2, a2p) % (2 * np.pi)
    grey = (C1p * C2p) == 0                              # a hue difference means nothing for a neutral colour
    dLp, dCp = L2 - L1, C2p - C1p
    dhp = h2p - h1p
    dhp = np.where(dhp > np.pi, dhp - 2 * np.pi, np.where(dhp < -np.pi, dhp + 2 * np.pi, dhp))
    dhp = np.where(grey, 0.0, dhp)
    dHp = 2.0 * np.sqrt(C1p * C2p) * np.sin(dhp / 2.0)
    Lbp, Cbp, hs = (L1 + L2) / 2.0, (C1p + C2p) / 2.0, h1p + h2p
    hbp = np.where(np.abs(h1p - h2p) <= np.pi, hs / 2.0, np.where(hs < 2 * np.pi, (hs + 2 * np.pi) / 2.0, (hs - 2 * np.pi) / 2.0))
    hbp = np.where(grey, hs, hbp)
    T = (1.0 - 0.17 * np.cos(hbp - np.radians(30.0)) + 0.24 * np.cos(2.0 * hbp)
         + 0.32 * np.cos(3.0 * hbp + np.radians(6.0)) - 0.20 * np.cos(4.0 * hbp - np.radians(63.0)))
    dtheta = np.radians(30.0) * np.exp(-(((np.degrees(hbp) - 275.0) / 25.0) ** 2))
    cb7 = Cbp ** 7
    RT = -np.sin(2.0 * dtheta) * 2.0 * np.sqrt(cb7 / (cb7 + p7))
    SL = 1.0 + 0.015 * (Lbp - 50.0) ** 2 / np.sqrt(20.0 + (Lbp - 50.0) ** 2)
    SC = 1.0 + 0.045 * Cbp
    SH = 1.0 + 0.015 * Cbp * T
    return np.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH))

def qa_colour(result, source, r_frac=None, parts=False):
    """Median CIEDE2000 over the iris ring between a result and the source crop it was made from (both
    square iris crops with the same framing). chroma_lock keeps the hue, so what this mostly sees is the
    model moving the tone of the whole iris - a change a customer can check in a mirror.
    parts=True also returns (median dE00 with lightness held equal, median L* shift), which say why."""
    r_frac = r_frac or iris_radius_frac()
    n = QA_SIZE
    def prep(im):
        return np.asarray(im.convert("RGB").resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(QA_BLUR)))
    yy, xx = np.mgrid[0:n, 0:n]
    rr = np.sqrt((xx - n / 2 + 0.5) ** 2 + (yy - n / 2 + 0.5) ** 2) / (r_frac * n)
    ring = (rr > QA_RING[0]) & (rr < QA_RING[1])
    a, b = srgb_to_lab(prep(result)[ring]), srgb_to_lab(prep(source)[ring])
    de = float(np.median(ciede2000(a, b)))
    if not parts:
        return de
    same_l = a.copy(); same_l[:, 0] = b[:, 0]
    return de, float(np.median(ciede2000(same_l, b))), float(np.median(a[:, 0] - b[:, 0]))

def pupil_core_chroma(graded, fill=None, trim=None):
    """(Y, Cb, Cr) of the pupil core of a studio_grade() disk, or None when no dark pupil is found. The core
    and the pupil edge are found exactly as neutral_pupil() finds them, with the radius mapped back from the
    graded frame (disk = fill of the frame, cut at trim of the iris radius) to the source iris. A pupil
    PUPIL_GRADE_SHIFT or more off the frame centre (pupil_circle on the graded luma) is measured round the centre of
    its dark disk (PUPIL_QA_DARK) and within its own edge, as studio_grade flattens it: a core centred on the frame
    took in the iris next to it and failed good off-centre pupils."""
    fill = STUDIO_FILL if fill is None else fill
    trim = STUDIO_TRIM if trim is None else trim
    im = graded.convert("RGB")
    if im.size[0] > 512:
        im = im.resize((512, 512), Image.BOX)             # area average: the core mean is unchanged, the test is faster
    n = im.size[0]
    yy, xx = np.mgrid[0:n, 0:n]
    rr = np.sqrt((xx - n / 2 + 0.5) ** 2 + (yy - n / 2 + 0.5) ** 2) / (n * fill / 2.0) * trim
    ycc = np.asarray(im.convert("YCbCr")).astype(np.float32)
    rf = fill / (2.0 * trim)
    pc = pupil_circle(_resize_plane(ycc[..., 0], min(n, PUPIL_LOCK_SIDE), Image.BOX), rf)
    if pc is not None and math.hypot(pc[0], pc[1]) < PUPIL_GRADE_SHIFT:
        pc = None
    if pc is not None:
        ax = (np.arange(n) - n / 2 + 0.5) / (rf * n)
        rr = np.sqrt((ax[None, :] - pc[0]) ** 2 + (ax[:, None] - pc[1]) ** 2)
        y0 = ycc[..., 0]
        dark = (rr < pc[3]) & (y0 <= float(np.percentile(y0[rr < pc[3]], 5)) + PUPIL_QA_DARK)
        yi, xi = np.nonzero(dark)                         # the centre of the dark disk inside that circle: on a graded
        cx, cy = float(ax[xi].mean()), float(ax[yi].mean())   # disk the sculpted collarette can pull the circle off it
        rr = np.sqrt((ax[None, :] - cx) ** 2 + (ax[:, None] - cy) ** 2)
    rho = pupil_radius(ycc[..., 0], rr)
    if rho is None:
        return None
    if pc is not None:
        rho = min(rho, pc[3])
    core = rr < 0.8 * rho
    if core.sum() < 12:
        return None
    return float(ycc[..., 0][core].mean()), float(ycc[..., 1][core].mean()) - 128.0, float(ycc[..., 2][core].mean()) - 128.0

def pupil_neutral(graded, fill=None, trim=None):
    """Is the pupil core of a graded disk colour-neutral (|Cb|, |Cr| <= 1.5)? None when no pupil is found."""
    c = pupil_core_chroma(graded, fill, trim)
    return None if c is None else bool(abs(c[1]) <= PUPIL_NEUTRAL_MAX and abs(c[2]) <= PUPIL_NEUTRAL_MAX)

def colour_qa(stage, result=None, source=None, r_frac=None, graded=None, tone=False, hue_max=None):
    """Colour QA for one stage of the chain: logged and returned, never raised and never blocking, because
    there are no orders to hold yet. ok is true only when something was measured and nothing measured failed.
    tone: the result is a master made from the approved preview (QA_TONE_*): the lightness the studio look gave it is not held
    against the photo, only a colour that moved or a tone that moved further than that look does; the record then also says
    the two numbers it was judged on (hue_de00, dl). hue_max: the colour-only limit of that rule when it is not the full limit's
    (the preview: QA_PREVIEW_HUE_MAX)."""
    try:
        de, note, colour_ok, extra = None, "", None, {}
        if result is not None and source is not None:
            de, hue_only, dl = qa_colour(result, source, r_frac, parts=True)
            note += f" colour-only dE00 {hue_only:.2f} lightness shift {dl:+.1f}"
            if tone and QA_TONE_ON:
                colour_ok = hue_only <= (QA_RING_DE00_MAX if hue_max is None else hue_max) and abs(dl) <= QA_TONE_DL_MAX
                extra = {"hue_de00": round(hue_only, 2), "dl": round(dl, 2)}
            else:
                colour_ok = de <= QA_RING_DE00_MAX
        core = None if graded is None else pupil_core_chroma(graded)
        pn = None if core is None else bool(abs(core[1]) <= PUPIL_NEUTRAL_MAX and abs(core[2]) <= PUPIL_NEUTRAL_MAX)
        ok = (de is not None or pn is not None) and colour_ok is not False and pn is not False
        qa = {"ring_de00": None if de is None else round(de, 2), "pupil_neutral": pn, "ok": bool(ok), **extra}
        if core is not None:
            note += f" pupil core Y {core[0]:.1f} Cb {core[1]:+.2f} Cr {core[2]:+.2f}"
    except Exception as e:  # noqa: a QA fault must never cost the customer their picture
        qa = {"ring_de00": None, "pupil_neutral": None, "ok": False}
        note = " qa error " + _scrub(repr(e))[:160]
    print("snapeyes qa", stage, json.dumps(qa) + note, flush=True)
    return qa

# ----------------------------------------------------------------------------- the paid master follows its preview
# A paid master rendered from the photo is a second opinion of it, not the picture the customer approved: the
# owner's 215120 came back with its iris ring at luma 150 against the preview's 113 (live smoke test 2026-09-28);
# of 9 such renders of the test eyes 6 came back 3.5-13.5 L* lighter than their previews. When /api/master_eye gets
# the approved preview, that render is the model's input (PROMPT_MASTER), and these steps make the file that
# preview at full size: preview_register() puts the render back on the preview's framing (the model zoomed 215120
# by 1.100), preview_pupil() gives it the preview's pupil to the preview's own edge, preview_lock() gives it the
# preview's tone and colour above the fibre scale while it keeps its own finer detail, and preview_follow() with
# preview_qa() measure what still differs and say when a person should look (needs_review).
PREVIEW_REG_SIDE = (256, 512)       # the registration compares copies this size: the scale search, then its refinement
PREVIEW_REG_SCALES = (0.80, 1.25, 0.01)   # render scale against the preview searched, and its step
PREVIEW_REG_FINE = (0.010, 0.002)   # ...then refined this far either side of the best, in these steps
PREVIEW_REG_BAND = (1.0, 4.0)       # structure compared: difference of blurs of these radii (px at 256, x2 at 512)
PREVIEW_REG_RING = (0.25, 0.90)     # ...inside this ring of the iris radius: pupil edge and collarette in, lids out
PREVIEW_REG_MIN = 0.50              # below this correlation after the search nothing is moved: no match was found
PREVIEW_REG_STILL = (0.002, 0.5)    # a scale within the first of 1 and a shift under the second (px at 1024) is not
                                    # resampled: a bicubic resample of the 4096 frame costs a little sharpness
PREVIEW_PUPIL_REACH = 0.03          # preview_pupil: read this far (iris radii) past the preview's pupil edge...
PREVIEW_PUPIL_FADE = 0.01           # ...fading out over the last this much: a dark crypt further out is never touched
PREVIEW_PUPIL_IRIS = 0.5            # a preview pixel this share of the way from its pupil core to its iris ring
                                    # already counts as iris: only the pupil and its edge ramp pull the render dark
PREVIEW_LOCK_R = 2                  # preview_lock: three box passes of this radius at 1024 (sigma 2.4 px there,
                                    # 10 px at 4096) split the preview's tone from the render's detail
PREVIEW_LOCK_RING = (0.45, 0.90)    # the ring whose mean correction is reported (QA_RING)
PREVIEW_FIBRE_SIGMA = (1.2, 3.5)    # fibre_band_corr: the fibre band (Gaussian sigmas at 1024)...
PREVIEW_FIBRE_RING = (0.30, 0.92)   # ...correlated over this ring of the iris radius
# preview_qa limits, measured 2026-09-29 on 8 masters rendered from their previews (the owner's 215120, 215102,
# 215208, test photos 30, 09, 19, 05, the site sample) against 9 of today's masters (independent renders of the
# same crops, 3 of them of 215120), all through this chain:
PREVIEW_QA_DE00 = 3.0               # median ring dE00 against the preview after the lock: 0.55-0.79 (today's masters,
                                    # which have no lock: 2.1-11.8)
PREVIEW_QA_DL = 3.0                 # median ring L* shift against the preview: -0.43 to -0.53 (today's: -0.8 to +13.5)
PREVIEW_QA_FOLLOW = 0.70            # the render's fibre band against the preview's before the lock (fibre_band_corr
                                    # after preview_register and preview_pupil), at least: 0.84-0.98 from the preview,
                                    # 0.41-0.61 for independent renders (0.78 for the sharp site sample)
PREVIEW_QA_PUPIL = 0.03             # pupil radius and centre (pupil_circle, before the lock) within this many iris
                                    # radii: 0.001-0.005
PREVIEW_QA_PHOTO = 4.0              # the preview's colour-only dE00 against the photo crop: 0.61-1.78 for its own
                                    # photo, 5.0 or more for any other eye of the test set (chroma_lock gave every
                                    # preview its photo's colour, so a larger gap is a preview of another eye)
PREVIEW_RENDER_CHECKS = ("ring_de00", "dl", "follow", "pupil")   # the checks a second render could pass
PREVIEW_QA_SHAPE = 0.97             # pupil_shape: the delivered pupil's solidity (its outline against its convex hull), at least.
                                    # 43 restorations of the test sets (the clean, lid and drive eyes, the owner's four, eight
                                    # 4K restorations) read 0.992-0.999; the owner's 215102 (a room and the photographer mirrored
                                    # on a wide, lit pupil, drawn by the model as a square black blob with black spots: lab order
                                    # lab-261027-9c1f1d48 of 2026-10-27) 0.933, and a lash fringe hanging into the pupil (drv_w12)
                                    # 0.938. Not a render check: the approved preview has the same pupil, a second render does not help
PUPIL_SHAPE_SIDE = 512              # read on a copy this size (a 4096 master reads like its preview)
PUPIL_SHAPE_LEVEL = 0.25            # the outline: where the ray from the dark core's centre first climbs this share of the way to the iris
PUPIL_SHAPE_ANGLES = 180            # rays, one per 2 degrees...
PUPIL_SHAPE_MEDIAN = 9              # ...with a circular median over this many of them: one lash or one glint does not bend the outline


def _reg_plane(im, n):
    """Band-passed luma of im at n x n: the structure the registration aligns (no tone, no fibre grain)."""
    im = im.convert("RGB")
    im = im.resize((n, n), Image.BOX if im.size[0] >= n else Image.LANCZOS)
    y = _lum3(np.asarray(im))[..., 0]
    k = n / PREVIEW_REG_SIDE[0]
    return _blur_f(y, PREVIEW_REG_BAND[0] * k) - _blur_f(y, PREVIEW_REG_BAND[1] * k)


def _reg_weight(n, r_frac):
    ax = (np.arange(n) - n / 2 + 0.5) / (r_frac * n)
    rr = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    lo, hi = PREVIEW_REG_RING
    return (np.clip((hi - rr) / 0.05, 0.0, 1.0) * np.clip((rr - lo) / 0.05, 0.0, 1.0)).astype(np.float32)


def _reg_warp(p, s, tx, ty):
    """Plane p sampled at c + s * (x - c) + (tx, ty), c the frame centre (bilinear, zero outside)."""
    n = p.shape[0]; c = n / 2.0
    return np.asarray(Image.fromarray(np.ascontiguousarray(p, np.float32), "F").transform(
        (n, n), Image.AFFINE, (s, 0.0, c * (1 - s) + tx, 0.0, s, c * (1 - s) + ty), Image.BILINEAR), np.float32)


def _reg_ncc(a, b, w):
    sw = float(w.sum())
    a = a - float((a * w).sum()) / sw
    b = b - float((b * w).sum()) / sw
    return float((a * b * w).sum() / math.sqrt(float((a * a * w).sum()) * float((b * b * w).sum()) + 1e-9))


def _reg_shift(a, b):
    """(dx, dy): a sampled at x + (dx, dy) matches b. Cross-correlation of the two band-passed planes (their black
    surround is zero, so the frame needs no window; a window would pin the pupil edge and the limbus it cuts to
    the frame and pull the peak to no shift), sub-pixel by a parabola through the peak."""
    F = np.fft.rfft2(a) * np.conj(np.fft.rfft2(b))
    r = np.fft.irfft2(F, s=a.shape)
    n = r.shape[0]
    iy, ix = np.unravel_index(int(np.argmax(r)), r.shape)
    def sub(vm, v0, vp):
        d = vm - 2.0 * v0 + vp
        return 0.0 if d >= 0 else 0.5 * (vm - vp) / d
    dx = ix + sub(r[iy, ix - 1], r[iy, ix], r[iy, (ix + 1) % n])
    dy = iy + sub(r[iy - 1, ix], r[iy, ix], r[(iy + 1) % n, ix])
    return (dx if dx < n / 2 else dx - n), (dy if dy < n / 2 else dy - n)


def _reg_best(br, bp, w, scales):
    best = None
    for s in scales:
        dx, dy = _reg_shift(_reg_warp(br, s, 0.0, 0.0), bp)
        v = _reg_ncc(_reg_warp(br, s, s * dx, s * dy), bp, w)
        if best is None or v > best[0]:
            best = (v, float(s), s * dx, s * dy)
    return best


def preview_register(render, preview, r_frac=None):
    """The render put back on the preview's framing: (image, info). A scale (about the frame centre) and a shift
    are searched on band-passed luma, first on PREVIEW_REG_SIDE[0] copies over PREVIEW_REG_SCALES, then refined on
    PREVIEW_REG_SIDE[1] copies. The render is resampled (bicubic) only when the match after the search reaches
    PREVIEW_REG_MIN, beats the match where the render is now, and the move is larger than PREVIEW_REG_STILL;
    otherwise it comes back as it came, the same object. info: scale, shift (px at 1024, where the render's content
    sat against the preview's), the band correlation before and after, and whether it was moved."""
    r_frac = r_frac or iris_radius_frac()
    n0, n1 = PREVIEW_REG_SIDE
    w0 = _reg_weight(n0, r_frac)
    br, bp = _reg_plane(render, n0), _reg_plane(preview, n0)
    lo, hi, st = PREVIEW_REG_SCALES
    v, s, tx, ty = _reg_best(br, bp, w0, np.arange(lo, hi + st / 2, st))
    w1 = _reg_weight(n1, r_frac)
    br, bp = _reg_plane(render, n1), _reg_plane(preview, n1)
    before = _reg_ncc(br, bp, w1)                    # where it is now
    span, fs = PREVIEW_REG_FINE
    grid = np.arange(s - span, s + span + fs / 2, fs)
    vals = []
    for g in grid:
        dx, dy = _reg_shift(_reg_warp(br, g, 0.0, 0.0), bp)
        vals.append((_reg_ncc(_reg_warp(br, g, g * dx, g * dy), bp, w1), float(g), g * dx, g * dy))
    k = int(np.argmax([q[0] for q in vals]))
    v, s, tx, ty = vals[k]
    if 0 < k < len(vals) - 1:                        # a parabola through the best scale and its neighbours
        va, vb, vc = vals[k - 1][0], vals[k][0], vals[k + 1][0]
        d = va - 2 * vb + vc
        if d < 0:
            s2 = s + 0.5 * (va - vc) / d * fs
            dx, dy = _reg_shift(_reg_warp(br, s2, 0.0, 0.0), bp)
            v2 = _reg_ncc(_reg_warp(br, s2, s2 * dx, s2 * dy), bp, w1)
            if v2 > v:
                v, s, tx, ty = v2, float(s2), s2 * dx, s2 * dy
    f = WORK / n1
    tx, ty = tx * f, ty * f                           # px at 1024
    still = abs(s - 1.0) < PREVIEW_REG_STILL[0] and math.hypot(tx, ty) < PREVIEW_REG_STILL[1]
    moved = v >= PREVIEW_REG_MIN and v > before and not still
    info = {"scale": round(s, 4), "shift": [round(tx, 2), round(ty, 2)], "before": round(before, 3),
            "after": round(v, 3), "moved": bool(moved)}
    if not moved:
        return render, info
    S = render.size[0]; c = S / 2.0; g = S / WORK
    out = render.convert("RGB").transform((S, S), Image.AFFINE,
                                          (s, 0.0, c * (1 - s) + tx * g, 0.0, s, c * (1 - s) + ty * g), Image.BICUBIC)
    return out, info


def preview_pupil(out, preview, r_frac=None):
    """The preview's pupil in the render, to the preview's own edge: (image, info). pupil_lock() fits a circle on a
    PUPIL_LOCK_SIDE copy in radial bins of 0.02 iris radii, too coarse for a 4096 edge: when the model had shrunk a
    wide pupil (215102: 0.50 of the iris drawn as 0.35), the disk it painted back ended 8 px outside the preview's
    edge and preview_lock turned the gap into a soft grey ring 20 px wide. Here the pupil is read from the preview itself, upsampled:
    q = 0 where the preview shows its pupil core, 1 from PREVIEW_PUPIL_IRIS of the way to its iris ring, and every
    render pixel within PREVIEW_PUPIL_REACH of the preview's pupil edge is taken towards the preview's pupil black
    by (1 - q), only ever darker (the pupil_lock rule). A render that already has that pupil is left as it is.
    info: the preview's pupil, its core and ring levels and the share of the pupil box that changed (None when the
    preview has no measurable pupil). Returns the same object when there is no such pupil or nothing had to change."""
    r_frac = r_frac or iris_radius_frac()
    pc = pupil_circle(_lock_lum(preview), r_frac)
    if pc is None:
        return out, None
    cx, cy, rho, edge = pc
    pv = preview.convert("RGB")
    n = pv.size[0]
    ly = _lum3(np.asarray(pv))[..., 0]
    ax = (np.arange(n) - n / 2 + 0.5) / (r_frac * n)
    d1 = np.sqrt((ax[None, :] - cx) ** 2 + (ax[:, None] - cy) ** 2)
    core_m = d1 < max(rho - PUPIL_LOCK_RIM, 0.5 * rho)
    ring_m = (d1 > edge + 0.05) & (d1 < edge + 0.15) & (np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2) < 0.90)
    if core_m.sum() < 20 or ring_m.sum() < 50:
        return out, None
    pcore, pring = float(np.percentile(ly[core_m], 10)), float(np.median(ly[ring_m]))
    if pring - pcore < PUPIL_LOCK_CONTRAST:
        return out, None
    S = out.size[0]; R = r_frac * S
    x0, y0 = S / 2 + cx * R, S / 2 + cy * R
    reach = (edge + PREVIEW_PUPIL_REACH) * R
    c0, r0 = max(0, int(x0 - reach) - 2), max(0, int(y0 - reach) - 2)
    c1, r1 = min(S, int(math.ceil(x0 + reach)) + 3), min(S, int(math.ceil(y0 + reach)) + 3)
    k = n / S
    pl = np.asarray(pv.resize((c1 - c0, r1 - r0), Image.BILINEAR, box=(c0 * k, r0 * k, c1 * k, r1 * k)))
    blk = np.array(out.convert("RGB").crop((c0, r0, c1, r1)))
    before = blk.copy()
    dx2 = (np.arange(c0, c1) + 0.5 - x0) ** 2
    fade = max(PREVIEW_PUPIL_FADE * R, 1.0)
    for a0, a1 in _row_chunks(r1 - r0, c1 - c0):
        dd = np.sqrt(dx2[None, :] + ((np.arange(r0 + a0, r0 + a1) + 0.5 - y0) ** 2)[:, None])
        q = np.clip((_lum3(pl[a0:a1])[..., 0] - pcore) / (PREVIEW_PUPIL_IRIS * (pring - pcore)), 0.0, 1.0)
        w = (1.0 - q) * np.clip((reach - dd) / fade, 0.0, 1.0)
        f = blk[a0:a1].astype(np.float32)
        blk[a0:a1] = np.clip(f - w[..., None] * np.maximum(f - pcore, 0.0) + 0.5, 0, 255).astype(np.uint8)
    changed = float(np.mean(np.abs(blk.astype(np.int16) - before.astype(np.int16)) > 8))
    info = {"pupil": [round(cx, 3), round(cy, 3), round(rho, 3)], "core": round(pcore, 1), "ring": round(pring, 1),
            "changed": round(changed, 3)}
    if changed == 0.0:
        return out, info
    res = out.convert("RGB")
    res.paste(Image.fromarray(blk), (c0, r0))
    return res, info


def preview_lock(out, preview, r=PREVIEW_LOCK_R, r_frac=None):
    """The render with the approved preview's look: (image, info). Its luma keeps its own detail finer than r
    (three box passes of radius r at WORK) and takes the preview's luma above it; its colour (Cb, Cr) is the
    preview's, upsampled. The preview's colour is already the photo's (chroma_lock in /api/enhance), so this is the
    lock /api/enhance applied, with the preview as its reference. info: the mean luma correction over
    PREVIEW_LOCK_RING (how far the render's tone was from the preview's) and its 95th percentile of |correction|."""
    S = out.size[0]
    pv = preview.convert("RGB")
    if pv.size != (WORK, WORK):
        pv = pv.resize((WORK, WORK), Image.LANCZOS)
    y = out.convert("YCbCr").getchannel(0)
    py, pcb, pcr = pv.convert("YCbCr").split()
    ym = np.asarray(y.resize((WORK, WORK), Image.BOX), np.float32)
    d = _blur_f(np.asarray(py, np.float32), r) - _blur_f(ym, r)
    ax = (np.arange(WORK) - WORK / 2 + 0.5) / ((r_frac or iris_radius_frac()) * WORK)
    rr = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    ring = d[(rr > PREVIEW_LOCK_RING[0]) & (rr < PREVIEW_LOCK_RING[1])]
    info = {"ring_dy": round(float(ring.mean()), 1), "p95": round(float(np.percentile(np.abs(ring), 95)), 1)}
    up = np.asarray(Image.fromarray(d.astype(np.float32), "F").resize((S, S), Image.BILINEAR), np.float32)
    Y = np.asarray(y)
    Yn = np.empty((S, S), np.uint8)
    for a0, a1 in _row_chunks(S, S):
        Yn[a0:a1] = np.clip(Y[a0:a1].astype(np.float32) + up[a0:a1] + 0.5, 0, 255).astype(np.uint8)
    del up
    res = Image.merge("YCbCr", (Image.fromarray(Yn), pcb.resize((S, S), Image.BILINEAR),
                                pcr.resize((S, S), Image.BILINEAR))).convert("RGB")
    return res, info


def fibre_band_corr(a_im, b_im, r_frac=None):
    """Correlation of the fibre band (difference of Gaussians PREVIEW_FIBRE_SIGMA at 1024) of two square iris
    images over PREVIEW_FIBRE_RING: 1.0 the same fibres in the same places, 0.4-0.6 a second render of the same
    photo, about 0 unrelated or moved fibres (215120's render zoomed 1.10 read 0.04 before preview_register)."""
    r_frac = r_frac or iris_radius_frac()
    def band(im):
        im = im.convert("L")
        if im.size != (WORK, WORK):
            im = im.resize((WORK, WORK), Image.BOX if im.size[0] > WORK else Image.LANCZOS)
        s1, s2 = PREVIEW_FIBRE_SIGMA
        return (np.asarray(im.filter(ImageFilter.GaussianBlur(s1)), np.float32)
                - np.asarray(im.filter(ImageFilter.GaussianBlur(s2)), np.float32))
    ax = (np.arange(WORK) - WORK / 2 + 0.5) / (r_frac * WORK)
    rr = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    m = (rr > PREVIEW_FIBRE_RING[0]) & (rr < PREVIEW_FIBRE_RING[1])
    a, b = band(a_im)[m], band(b_im)[m]
    return float(np.corrcoef(a, b)[0, 1])


def preview_follow(render, preview, r_frac=None):
    """Did the model follow the preview? Read on the render after preview_register and preview_pupil, before
    preview_lock, which copies the preview's tone down to the fibre scale: after it every render reads like the
    preview at 256 px, and a pupil the model drew wider than the preview's (which preview_pupil cannot undo, it only
    darkens) would come back as a smooth ring without fibres. {"follow": fibre_band_corr, "pupil_d": the largest
    difference of pupil radius or centre (pupil_circle, iris radii), 1.0 when the render shows none, None when the
    preview shows none}. Never raises: a fault leaves the numbers None."""
    r_frac = r_frac or iris_radius_frac()
    f = {"follow": None, "pupil_d": None}
    try:
        f["follow"] = round(fibre_band_corr(render, preview, r_frac), 3)
        pr, pp = pupil_circle(_lock_lum(render), r_frac), pupil_circle(_lock_lum(preview), r_frac)
        if pp is not None:
            f["pupil_d"] = 1.0 if pr is None else round(max(abs(pr[2] - pp[2]),
                                                            math.hypot(pr[0] - pp[0], pr[1] - pp[1])), 3)
    except Exception as e:  # noqa: a QA fault must never cost the customer their picture
        print("snapeyes preview follow error", _scrub(repr(e))[:160], flush=True)
    return f


def _hull_area(x, y):
    """Area of the convex hull of the points (x, y) (monotone chain)."""
    pts = sorted(set(zip(np.round(x, 4).tolist(), np.round(y, 4).tolist())))
    if len(pts) < 3:
        return 0.0
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    h = np.array(lo[:-1] + up[:-1])
    return 0.5 * abs(float(np.sum(h[:, 0] * np.roll(h[:, 1], -1) - np.roll(h[:, 0], -1) * h[:, 1])))


def pupil_shape(im, r_frac=None):
    """Is the pupil of a restored iris one round (or oval) dark disc? {"solidity", "rp"} or None when there is no dark centre to read.
    A ray is cast from the centre of the dark core every 2 degrees to where it first climbs PUPIL_SHAPE_LEVEL of the way to the iris, the
    rays are smoothed by a circular median, and solidity is the area of that outline over the area of its convex hull: about 0.99 for
    any round, oval or slit pupil, lower for a pupil with bays and arms (a reflection or a crypt the model drew into it). rp: the outline's
    area-equivalent radius (iris radii). Read on a PUPIL_SHAPE_SIDE copy; never raises for a picture without a pupil (None)."""
    r_frac = r_frac or iris_radius_frac()
    n = PUPIL_SHAPE_SIDE
    im = im if im.mode == "RGB" else im.convert("RGB")
    y = _lum3(np.asarray(im.resize((n, n), Image.BOX)))[..., 0].astype(np.float32)
    ys = (y + np.roll(y, 1, 0) + np.roll(y, -1, 0) + np.roll(y, 1, 1) + np.roll(y, -1, 1)) / 5.0
    R = r_frac * n
    ax = (np.arange(n) - n / 2 + 0.5) / R
    rr = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2)
    core = float(np.percentile(y[rr < 0.25], 5))
    ring = (rr > 0.55) & (rr < 0.85)
    if not ring.any():
        return None
    iris = float(np.median(y[ring]))
    if iris - core < PUPIL_LOCK_CONTRAST:
        return None
    thr = core + PUPIL_SHAPE_LEVEL * (iris - core)
    yy, xx = np.nonzero((y < thr) & (rr < 0.25))
    if len(yy) < 20:
        return None
    cx, cy = float(xx.mean()) + 0.5, float(yy.mean()) + 0.5
    na = PUPIL_SHAPE_ANGLES
    ang = (np.arange(na) + 0.5) * (2 * math.pi / na)
    steps = np.arange(0.0, 0.85 * R, 0.5)
    X = np.clip(cx - 0.5 + np.cos(ang)[:, None] * steps[None, :], 0, n - 1.001)
    Y = np.clip(cy - 0.5 + np.sin(ang)[:, None] * steps[None, :], 0, n - 1.001)
    x0, y0 = np.floor(X).astype(np.int64), np.floor(Y).astype(np.int64)
    fx, fy = X - x0, Y - y0
    prof = (ys[y0, x0] * (1 - fx) * (1 - fy) + ys[y0, x0 + 1] * fx * (1 - fy) + ys[y0 + 1, x0] * (1 - fx) * fy
            + ys[y0 + 1, x0 + 1] * fx * fy)
    up = prof > thr
    run = up[:, :-2] & up[:, 1:-1] & up[:, 2:]
    hit = run.any(1)
    e = np.where(hit, steps[np.argmax(run, axis=1)], steps[-1])
    k = PUPIL_SHAPE_MEDIAN
    pad = np.concatenate([e[-(k // 2):], e, e[:k // 2]])
    e = np.median(np.stack([pad[i:i + na] for i in range(k)], 0), 0)
    px, py = e * np.cos(ang), e * np.sin(ang)
    area = 0.5 * abs(float(np.sum(px * np.roll(py, -1) - np.roll(px, -1) * py)))
    hull = _hull_area(px, py)
    if area <= 0 or hull <= 0:
        return None
    return {"solidity": round(min(1.0, area / hull), 3), "rp": round(math.sqrt(area / math.pi) / R, 3)}


def preview_qa(stage, result, preview, photo=None, r_frac=None, follow=None, reg=None, lock=None):
    """How far the delivered master still is from the preview the customer approved. Logged and returned, never
    raised. follow: preview_follow() of the render before preview_lock (without it those two checks are skipped).
    ok is false when any measured check is past its limit (PREVIEW_QA_*); render_ok looks only at the checks a
    second render could pass (PREVIEW_RENDER_CHECKS), not at a preview that does not match its photo.
    score: the worst of those checks as a share of its limit (1.0 at the limit), for choosing between two renders.
    pupil_shape: the delivered pupil's solidity (pupil_shape(), None when it has no dark centre to read); below PREVIEW_QA_SHAPE the
    check "pupil_shape" fails, so a person looks before it ships (a blob with arms and black spots the restoration drew from a
    reflection on the pupil). It is not a render check: the approved preview carries the same pupil."""
    r_frac = r_frac or iris_radius_frac()
    q = {"ring_de00": None, "dl": None, "follow": None, "pupil_d": None, "photo_de00": None, "pupil_shape": None}
    try:
        de, _, dl = qa_colour(result, preview, r_frac, parts=True)
        q["ring_de00"], q["dl"] = round(de, 2), round(dl, 2)
        if isinstance(follow, dict):
            q["follow"], q["pupil_d"] = follow.get("follow"), follow.get("pupil_d")
        if photo is not None:
            q["photo_de00"] = round(qa_colour(preview, photo, r_frac, parts=True)[1], 2)
        parts = {"ring_de00": q["ring_de00"] / PREVIEW_QA_DE00, "dl": abs(q["dl"]) / PREVIEW_QA_DL}
        if q["follow"] is not None:
            parts["follow"] = (1.0 - q["follow"]) / (1.0 - PREVIEW_QA_FOLLOW)
        if q["pupil_d"] is not None:
            parts["pupil"] = q["pupil_d"] / PREVIEW_QA_PUPIL
        if q["photo_de00"] is not None:
            parts["photo"] = q["photo_de00"] / PREVIEW_QA_PHOTO
        try:
            shape = pupil_shape(result, r_frac)
        except Exception as e:  # noqa: the shape is read for the owner's review; a fault leaves it unmeasured
            shape = None
            print("snapeyes preview qa pupil shape error", stage, _scrub(repr(e))[:160], flush=True)
        if shape is not None:
            q["pupil_shape"] = shape["solidity"]
            parts["pupil_shape"] = (1.0 - shape["solidity"]) / (1.0 - PREVIEW_QA_SHAPE)
        fail = sorted(k for k, v in parts.items() if v > 1.0)
        q["score"] = round(max(parts[k] for k in PREVIEW_RENDER_CHECKS if k in parts), 3)
        q["fail"] = fail
        q["render_ok"] = not any(k in PREVIEW_RENDER_CHECKS for k in fail)
        q["ok"] = not fail
    except Exception as e:  # noqa: a QA fault must never cost the customer their picture
        q.update({"score": None, "fail": ["qa_error"], "render_ok": False, "ok": False})
        print("snapeyes preview qa error", stage, _scrub(repr(e))[:160], flush=True)
    if reg is not None:
        q["register"] = reg
    if lock is not None:
        q["lock"] = lock
    print("snapeyes preview qa", stage, json.dumps(q), flush=True)
    return q

# ----------------------------------------------------------------------------- lamp cast at capture
SCLERA_RING = (1.15, 1.55)   # just outside the limbus, in iris radii: sclera to the sides, lids above and below
SCLERA_SIDES = 0.60          # only |sin(angle)| below this: the left and right wedges, where the sclera is
SCLERA_TOP = 70              # of those, the pixels at or above this luminance percentile...
SCLERA_BLOWN = 245           # ...that are not blown to white (a glint on the tear film has no colour left)...
SCLERA_MAX_SAT = 0.75        # ...and, of those, the less saturated half: the white of the eye, not skin or lashes

def sclera_pixels(im, cx, cy, r):
    """RGB of the white of the eye beside the iris (N x 3 float), or None when too little is visible.
    cx, cy, r in pixels of im. The saturation gate is relative on purpose: under a strong lamp the sclera
    itself is saturated and its red channel clips, and a fixed 'low saturation, unclipped' rule then throws
    away exactly the pixels that show the cast. A clipped channel only understates the cast."""
    W, H = im.size
    R = SCLERA_RING[1] * r
    x0, y0, x1, y1 = max(0, int(cx - R)), max(0, int(cy - R)), min(W, int(cx + R) + 1), min(H, int(cy + R) + 1)
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    a = np.asarray(im.crop((x0, y0, x1, y1)).convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx, dy = xx - cx, yy - cy
    d = np.sqrt(dx ** 2 + dy ** 2) / max(r, 1.0)
    band = (d >= SCLERA_RING[0]) & (d <= SCLERA_RING[1]) & (np.abs(dy) < SCLERA_SIDES * np.maximum(d * r, 1.0))
    px = a[band]
    if len(px) < 200:
        return None
    mx, mn = px.max(1), px.min(1)
    lum = px @ np.array([0.299, 0.587, 0.114], np.float32)
    sat = (mx - mn) / np.maximum(mx, 1.0)
    bright = (lum >= np.percentile(lum, SCLERA_TOP)) & (mn < SCLERA_BLOWN) & (sat < SCLERA_MAX_SAT)
    if bright.sum() < max(60, 0.03 * len(px)):
        return None
    sel = bright & (sat <= np.median(sat[bright]))
    return px[sel]

def sclera_tint(im, cx, cy, r):
    """CIELAB of the white of the eye beside the iris: {"L", "a", "b", "n"}, or None when too little is visible.
    A healthy sclera is a slightly warm white, so a strong b* either way is the light, not the eye."""
    px = sclera_pixels(im, cx, cy, r)
    if px is None:
        return None
    L_, a_, b_ = srgb_to_lab(np.median(px, axis=0))
    return {"L": float(L_), "a": float(a_), "b": float(b_), "n": int(len(px))}

ARTWORK_FOOTER = "SNAPEYES  ·  PRECISION IRIS ART"    # no longer drawn (2026-09-30, owner: our own words on the artwork
                                                        # read as cheap advertising); kept only for code that imports it
CAPTION_MAX_W = 0.90         # no caption line is wider than this share of the artwork's width

def _fitted_font(d, text, name, size, weight, max_w):
    """The font at size, or smaller until text is at most max_w px wide. A line that already fits keeps its
    size exactly, so only a title or names line that would run off the artwork changes."""
    f = _font(name, size, weight)
    w = d.textlength(text, font=f) if text else 0.0
    while w > max_w and size > 6:
        size = max(6, min(size - 1, int(size * max_w / w)))
        f = _font(name, size, weight)
        w = d.textlength(text, font=f)
    return f

def _has_text(title, names):
    """Is there any caption to draw? Only what the customer wrote (names) or an explicit label (the AI-generated
    sample's title): the studio writes nothing of its own on the artwork."""
    return bool((title or "").strip() or (names or "").strip())

def _caption(out, st, title, names, cx, y_title, y_names, y_footer, u):
    """The customer's own words, centred on cx, and an explicit label (title: the AI-generated sample's). u is the
    type scale (the side of a square artwork). A line is made smaller when it would be wider than CAPTION_MAX_W of
    the artwork (a 40-character title is 1068 px at the 1024 px artwork's type size). With only names, they take
    the title's place (Cinzel, in the accent colour); with both, the label sits over the names. y_footer is
    unused since the signature line went (kept for the callers)."""
    d = ImageDraw.Draw(out)
    max_w = CAPTION_MAX_W * out.size[0]
    label = (title or "").strip().upper()
    who = (names or "").strip()
    if label:
        ft = _fitted_font(d, label, "Cinzel.ttf", int(u * 0.042), "Bold", max_w)
        d.text((cx, y_title), label, font=ft, fill=st["accent"], anchor="mm")
        if who:
            fn = _fitted_font(d, who, "PlusJakartaSans.ttf", int(u * 0.026), "Regular", max_w)
            d.text((cx, y_names), who, font=fn, fill=(240, 243, 250), anchor="mm")
    elif who:
        fn = _fitted_font(d, who, "Cinzel.ttf", int(u * 0.042), "Bold", max_w)
        d.text((cx, (y_title + y_names) / 2.0), who, font=fn, fill=st["accent"], anchor="mm")

WATERMARK_ANGLE = -18
# The preview watermark's words, (tile, badge), in the language of the page that asked for the preview (page_lang).
# The German badge ends in the words of the German buy button ("Datei in voller Größe kaufen"). Both German lines
# were measured on every canvas /api/compose makes: the badge's pill is at most 592 px wide on the 1024 px square
# and 391 px on the 473 px wide wallpaper, the tile text 542 px against a 716 px tile step at 1024.
# The Lithuanian and Hungarian pairs (api/_lib/iris_lt.py, iris_hu.py) were measured the same way: narrower than the
# German badge on every canvas (badge pill 561 / 481 px against 592 on the 1024 px square, 374 / 311 against 391 of the
# 469 px on the 473 px wallpaper, tile text 508 / 520 px against 542 of the 716 px step).
# The tile is the site's address alone, the same in every language (the owner, 2026-10-20: "drop PREVIEW, keep SnapEyes.com",
# so that a preview that travels carries the address): it was "SNAPEYES.COM  ·  PREVIEW" and its translations, 495 px against
# the 716 px tile step at 1024, the address alone is 261 px. The badge says what the preview is.
WATERMARK_TILE = "SnapEyes.com"
# The tile's step along a row (share of the type scale u), and for a short text the room left between two words of a row and what counts as
# short. The long words of before took 0.48 to 0.53 u of the 0.70 u step; the address alone takes 0.25 u, and at the old step it covered the
# iris about a third less (the display copy of the site's sample restoration: 1.6 % of the iris ring changed by more than 40 levels, against
# 2.3 % before). So a text under 0.40 u (measured once at the 1024 px type size, so the choice and the step do not move with the size a
# picture is drawn at) is laid closer, its width plus 0.16 u (0.41 u for the address): as much of the iris covered as before (2.3 %). A text
# of 0.40 u or more (every tile of before) keeps the 0.70 u step: the very pixels it had, at every size.
WATERMARK_STEP = (0.7, 0.16, 0.40)
_TILE_WIDTH = {}                  # text -> its width at the 1024 px type size, as a share of u (a handful of texts: the four tiles)


def _tile_width(text):
    w = _TILE_WIDTH.get(text)
    if w is None:
        w = ImageDraw.Draw(Image.new("L", (1, 1))).textlength(text, font=_font("PlusJakartaSans.ttf", int(1024 * 0.036), "Bold")) / 1024.0
        if len(_TILE_WIDTH) < 16:
            _TILE_WIDTH[text] = w
    return w
WATERMARK_TEXT = {
    "en": (WATERMARK_TILE, "WATERMARKED PREVIEW  ·  UNLOCK FULL SIZE"),
    "de": (WATERMARK_TILE, "VORSCHAU MIT WASSERZEICHEN  ·  DATEI IN VOLLER GRÖSSE KAUFEN"),
    "lt": iris_lt.WATERMARK_TEXT_LT,
    "hu": iris_hu.WATERMARK_TEXT_HU,
    "hr": iris_hr.WATERMARK_TEXT_HR,
    "fi": iris_fi.WATERMARK_TEXT_FI,
    "et": iris_et.WATERMARK_TEXT_ET,
    "lv": iris_lv.WATERMARK_TEXT_LV,
    "fr": iris_fr.WATERMARK_TEXT_FR,
    "fr": iris_fr.WATERMARK_TEXT_FR,
}
# The badge while this deployment takes no orders (the owner, 2026-10-20: "UNLOCK FULL SIZE" promised what the site cannot do yet).
# api/compose.py asks the rule the page is told (GET /api/checkout open: pay.ordering_open() and store.configured()) and passes
# soon=True; the badge of an open deployment is the one above. Narrower than the German badge above on every canvas (pill 373,
# 518, 508 and 481 px on the 1024 px square for en, de, lt, hu against 592; 158 to 212 of the 469 px of the 473 px wallpaper).
WATERMARK_SOON = {
    "en": "FREE PREVIEW  ·  ORDERING OPENS SOON",
    "de": "KOSTENLOSE VORSCHAU  ·  BESTELLUNGEN BALD MÖGLICH",
    "lt": iris_lt.WATERMARK_SOON_LT,
    "hu": iris_hu.WATERMARK_SOON_HU,
    "hr": iris_hr.WATERMARK_SOON_HR,
    "fi": iris_fi.WATERMARK_SOON_FI,
    "et": iris_et.WATERMARK_SOON_ET,
    "lv": iris_lv.WATERMARK_SOON_LV,
    "fr": iris_fr.WATERMARK_SOON_FR,
    "fr": iris_fr.WATERMARK_SOON_FR,
}


def watermark_badge(lang=None, soon=False):
    """The badge's words in a page language (the requesting page's when not given): WATERMARK_SOON while ordering is closed (soon), else
    the badge of WATERMARK_TEXT."""
    lang = lang or page_lang()
    if soon:
        return WATERMARK_SOON.get(lang, WATERMARK_SOON["en"])
    return WATERMARK_TEXT.get(lang, WATERMARK_TEXT["en"])[1]

def _watermark_layer(W, H, u, text=WATERMARK_TEXT["en"][0]):
    """The rotated text tile for a W x H artwork. Defined as: draw the tile on a 2W x 2H layer, rotate it
    WATERMARK_ANGLE degrees about its centre (bicubic), crop the central W x H. Built here without the 2W x 2H
    layer: only the window the rotation can sample is drawn (rows of text start on their own grid, so the
    glyphs land on the same pixels), and it is mapped straight into W x H with the matrix PIL.rotate builds,
    shifted to the crop corner. Bit-identical to rotate+crop at 1024, 1024x683, 819x1024, 2048 and 4096 px
    (checked); at 4096 it is 1.6 s and ~110 MB instead of 6.3 s and ~540 MB."""
    ang = -math.radians(WATERMARK_ANGLE % 360.0)
    a, b = round(math.cos(ang), 15), round(math.sin(ang), 15)
    d, e = round(-math.sin(ang), 15), round(math.cos(ang), 15)
    c = a * (-W) + b * (-H) + W                  # rotation about the layer centre (W, H), as PIL.rotate does
    f = d * (-W) + e * (-H) + H
    c += a * (W // 2) + b * (H // 2)             # the output starts at the crop corner
    f += d * (W // 2) + e * (H // 2)
    corners = [(a * (x + 0.5) + b * (y + 0.5) + c, d * (x + 0.5) + e * (y + 0.5) + f) for x in (0, W) for y in (0, H)]
    sx1 = min(2 * W, int(math.ceil(max(p[0] for p in corners))) + 4)
    sy0 = max(0, int(math.floor(min(p[1] for p in corners))) - 4)
    sy1 = min(2 * H, int(math.ceil(max(p[1] for p in corners))) + 4)
    step_y, step_x = int(u * 0.3), int(u * WATERMARK_STEP[0])
    fw = _font("PlusJakartaSans.ttf", int(u * 0.036), "Bold")
    shift = u * 0.35                             # every second row moves this far: the words of a tile are laid like bricks
    tw = _tile_width(text)
    if tw < WATERMARK_STEP[2]:                   # a short text (the address alone) is laid closer: as much of the iris covered as before
        step_x = max(1, int(round(u * (tw + WATERMARK_STEP[1]))))
        shift = step_x / 2.0
    wy0 = (sy0 // step_y) * step_y               # start on a text row, so no row is cut off at the top
    layer = Image.new("RGBA", (max(1, sx1), max(1, sy1 - wy0)), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
    for y in range(0, H * 2, step_y):
        if y + step_y < wy0 or y > sy1:
            continue
        for x in range(0, W * 2, step_x):
            ld.text((x + (y // step_y % 2) * shift, y - wy0), text, font=fw, fill=(255, 255, 255, 40))
    return layer.transform((W, H), Image.AFFINE, (a, b, c, d, e, f - wy0), resample=Image.BICUBIC)

WATERMARK_BADGE = WATERMARK_TEXT["en"][1]   # the English badge (kept under its old name)
# On the iris discs of a preview the tile's words are WATERMARK_IRIS times as opaque (40/255 -> 140/255), over a soft
# dark copy of them (1 px down and right, 1 px blur, WATERMARK_IRIS_SHADOW of their opacity). At the tile's own
# strength the words vanished into the fibres of a pale iris, so a preview handed out a nearly clean iris larger than
# the slider's display copy (api/_lib/preview.py draws that copy at the same strength). Outside the discs no pixel
# changes.
WATERMARK_IRIS = 3.5
WATERMARK_IRIS_SHADOW = 1.0

def _iris_mark(out, layer, discs):
    """out (RGBA, the tile layer already on it) with the tile's words WATERMARK_IRIS times as opaque on each disc
    (cx, cy, r: the visible iris disc, pixel centres at +0.5), fading to the plain tile across 4 px at its rim."""
    W, H = out.size
    m = np.zeros((H, W), np.float32)
    for cx, cy, r in discs:
        ya, yb = max(0, int(cy - r) - 4), min(H, int(math.ceil(cy + r)) + 5)
        xa, xb = max(0, int(cx - r) - 4), min(W, int(math.ceil(cx + r)) + 5)
        if ya >= yb or xa >= xb:
            continue
        dy = (np.arange(ya, yb, dtype=np.float32) + np.float32(0.5 - cy))[:, None]
        dx = (np.arange(xa, xb, dtype=np.float32) + np.float32(0.5 - cx))[None, :]
        w = np.clip((np.float32(r + 2.0) - np.sqrt(dx * dx + dy * dy)) / np.float32(4.0), 0, 1)
        np.maximum(m[ya:yb, xa:xb], w, out=m[ya:yb, xa:xb])
    a = np.asarray(layer.getchannel("A"), np.float32) / np.float32(255.0)
    want = np.minimum(np.float32(1.0), a * (np.float32(1.0) + np.float32(WATERMARK_IRIS - 1.0) * m))
    # white over the tile's own white: 1 - (1 - a)(1 - extra) = want
    extra = np.clip((want - a) / np.maximum(np.float32(1.0) - a, np.float32(1e-6)), 0, 1)
    shade = Image.new("L", (W, H), 0)
    shade.paste(Image.fromarray(np.round(want * m * np.float32(WATERMARK_IRIS_SHADOW * 255.0)).astype(np.uint8)), (1, 1))
    zero, white = Image.new("L", (W, H), 0), Image.new("L", (W, H), 255)
    out = Image.alpha_composite(out, Image.merge("RGBA", (zero, zero, zero, shade.filter(ImageFilter.GaussianBlur(1.0)))))
    return Image.alpha_composite(out, Image.merge("RGBA", (white, white, white,
                                                           Image.fromarray(np.round(extra * 255.0).astype(np.uint8)))))

def _watermark(out, accent, u, tile_u=None, note=None, lang=None, discs=None, soon=False):
    """The preview watermark: a faint rotated tile of the site's address over the whole artwork and a badge
    at the top centre. u is the badge scale; for the square single-eye artwork it is the side. tile_u is the
    tile's scale, u when not given. The badge's pill is cut to its measured text plus a margin, so the words
    stay inside it on every canvas (a fixed 0.28 u pill left 40 px of text outside each end at 1024).
    note: one short line under the badge, for a style that draws no caption (Studio Black), so a saved preview of
    the AI-generated sample eye still says so in its pixels. lang: the words' language (WATERMARK_TEXT), the
    requesting page's (page_lang) when not given; English draws exactly the pixels it always did.
    discs: the artwork's iris discs (cx, cy, r); the tile is drawn WATERMARK_IRIS times as strong on them (_iris_mark).
    soon: ordering is closed, so the badge says so (watermark_badge)."""
    tile = WATERMARK_TEXT.get(lang or page_lang(), WATERMARK_TEXT["en"])[0]
    badge = watermark_badge(lang, soon)
    W, H = out.size
    layer = _watermark_layer(W, H, tile_u or u, tile)
    out = Image.alpha_composite(out.convert("RGBA"), layer)
    if discs:
        out = _iris_mark(out, layer, discs)
    out = out.convert("RGB")
    del layer
    d = ImageDraw.Draw(out); fp = _font("PlusJakartaSans.ttf", int(u * 0.016), "Bold")
    half = min(W / 2.0 - 2.0, d.textlength(badge, font=fp) / 2.0 + u * 0.022)
    d.rounded_rectangle((W / 2.0 - half, u * 0.03, W / 2.0 + half, u * 0.07), radius=int(u * 0.02), fill=(0, 0, 0, 200), outline=accent)
    d.text((W / 2, u * 0.05), badge, font=fp, fill=accent, anchor="mm")
    if note:
        fn, txt = _font("PlusJakartaSans.ttf", int(u * 0.014), "Bold"), str(note).upper()
        hn = min(W / 2.0 - 2.0, d.textlength(txt, font=fn) / 2.0 + u * 0.016)
        d.rounded_rectangle((W / 2.0 - hn, u * 0.077, W / 2.0 + hn, u * 0.107), radius=int(u * 0.015), fill=(0, 0, 0, 200))
        d.text((W / 2, u * 0.092), txt, font=fn, fill=accent, anchor="mm")
    return out

BG_4K_FROM = 1024            # a canvas whose longest side is above this takes its background from bg/4k/

def _style_bg(st, W, H):
    """The style background filling W x H: scaled to cover, centre-cropped. A square is the plain resize.
    Up to BG_4K_FROM px it is the 1024 px file (so every preview is what it always was); above it, the 4096 px
    copy in bg/4k/ when there is one, reduced to the canvas instead of the 1024 px file blown up 4x, which
    smeared every star into a blob next to the crisp iris fibres. Those copies were made once, offline, from the
    1024 px files: Real-ESRGAN x4 luminance with the colour of the LANCZOS 4x, channel means matched to the
    1024 px file. Studio Black is pure black and has none: at any size it is the same black."""
    s = max(W, H)
    path = os.path.join(ASSETS, "bg", st["bg"])
    if s > BG_4K_FROM and os.path.exists(os.path.join(ASSETS, "bg", "4k", st["bg"])):
        path = os.path.join(ASSETS, "bg", "4k", st["bg"])
    bg = Image.open(path).convert("RGB")
    bg = bg.resize((s, s), Image.LANCZOS)
    if (W, H) != (s, s):
        bg = bg.crop(((s - W) // 2, (s - H) // 2, (s - W) // 2 + W, (s - H) // 2 + H))
    return np.asarray(bg)

def _rim_light(arr, acc, jy, jx, Sd, rr):
    """A thin accent highlight on the limbus, strongest towards the upper left, so the iris sits inside the
    scene instead of being pasted on top of it. jy, jx: pixel indices of the block inside its Sd frame."""
    dy = np.empty(rr.shape); dy[:] = jy - Sd / 2      # full contiguous planes, like the old mgrid ones
    dx = np.empty(rr.shape); dx[:] = jx - Sd / 2
    ang = np.arctan2(dy, dx)
    rim = np.exp(-((rr - 0.985) / 0.045) ** 2) * (0.55 + 0.45 * np.cos(ang + 2.4))
    return np.clip(arr + acc * rim[..., None] * POLISH_RIM, 0, 255)

def _alpha_from_rr(rr, feather):
    """disk_alpha() from an already computed radius grid (rr in units of the disk radius)."""
    a = np.clip((1 - rr) / feather, 0, 1)
    return 0.5 - 0.5 * np.cos(a * math.pi)

def _paste_disk(canvas, r0, r1, g8, Sd, Rg, x0, y0, feather, acc):
    """Composite the graded disk (an Sd x Sd frame placed at x0, y0) into canvas rows r0..r1 in place:
    region * (1 - alpha) + arr * alpha, after the accent rim light when acc is given (non-bare styles)."""
    d0, d1 = max(r0, y0), min(r1, y0 + Sd)
    if d0 >= d1:
        return
    jr = (d0 - y0, d1 - y0)
    arr = g8[jr[0]:jr[1]].astype(np.float32)
    rr = _radius_grid(Sd, Rg, jr)
    if acc is not None:
        arr = _rim_light(arr, acc, np.arange(jr[0], jr[1])[:, None], np.arange(Sd)[None, :], Sd, rr)
    alpha = _alpha_from_rr(rr, feather)[..., None]
    region = canvas[d0 - r0:d1 - r0, x0:x0 + Sd]
    mixed = region * (1 - alpha)
    mixed += arr * alpha
    canvas[d0 - r0:d1 - r0, x0:x0 + Sd] = mixed

def compose(iris, style=LEGACY_DEFAULT, title=None, names="", watermark=True, r_frac=None, size=1024, keep=None):
    """The single-eye artwork: a size x size square. The canvas is rendered in row bands with the same
    per-pixel expressions as the whole-canvas version, so the banding itself changes no pixel at any size; the
    float64 canvas and its glow planes (~2 GB at 4096 px) are never held whole. studio_grade is exact for every
    preview-sized disc (see PALE_MAP_MAX). Above BG_4K_FROM px the background comes from the 4096 px file
    (_style_bg)."""
    st = STYLES.get(style, STYLES[LEGACY_DEFAULT])
    bg8 = _style_bg(st, size, size)
    r_frac = r_frac or iris_radius_frac()
    # iris disk with feathered edge; the iris square is assumed centred with radius r_frac*side
    acc = np.array(st["accent"], dtype=np.float32)
    # Studio Black is the bare fine-art print the reference galleries sell: the iris fills the frame on
    # pure black, with nothing else in the picture. The other styles keep the iris large but leave room
    # for the scene and the typography.
    bare = style in BARE_STYLES
    Sd = int(size * (0.96 if bare else 0.80))
    graded = studio_grade(iris, r_frac, out=Sd)
    if keep is not None:
        keep["graded"] = graded   # handed back for the colour QA; changes nothing in the picture
    g8 = np.asarray(graded)
    Rg = max(1.0, Sd * STUDIO_FILL / 2.0)
    text = _has_text(title, names)       # room for a caption only when there is one (else the eye is centred)
    cx, cy = size // 2, int(size * (0.5 if bare or not text else 0.44))
    x0, y0 = cx - Sd // 2, cy - Sd // 2
    x0, y0 = max(0, min(x0, size - Sd)), max(0, min(y0, size - Sd))
    feather = 0.015 if bare else 0.05
    out8 = np.empty((size, size, 3), np.uint8)
    for r0, r1 in _row_chunks(size, size):
        canvas = bg8[r0:r1].astype(np.float32)
        if not bare:
            # soft accent glow behind the iris:  canvas * (1 - g * 0.55) + acc * g * 0.55, same operand order
            dist = np.sqrt((np.arange(size)[None, :] - cx) ** 2 + (np.arange(r0, r1)[:, None] - cy) ** 2) / Rg
            g = (np.clip(1.6 - dist, 0, 1) ** 2 * 0.45)[..., None]
            lit = acc * g
            lit *= 0.55
            canvas = canvas * (1 - g * 0.55)
            canvas += lit
            del dist, g, lit
        _paste_disk(canvas, r0, r1, g8, Sd, Rg, x0, y0, feather, None if bare else acc)
        np.clip(canvas, 0, 255, out=canvas)
        out8[r0:r1] = canvas.astype(np.uint8)
    del bg8
    out = Image.fromarray(out8)
    del out8
    if not bare and text:
        _caption(out, st, title, names, size / 2, size * 0.86, size * 0.905, size * 0.945, size)
    if watermark:
        out = _watermark(out, st["accent"], size, note=title if bare else None, discs=[(x0 + Sd / 2.0, y0 + Sd / 2.0, Rg)])
    return out

# ----------------------------------------------------------------------------- several eyes on one artwork
MULTI_MAX = catalogue.MAX_EYES   # eyes on one artwork (8)
LAYOUTS = catalogue.legacy_layouts_table()   # {n: (layout, ...)}, the first one is the default: the registry's legacy layouts
FORMATS = ("artwork", "wallpaper")   # the canvas: the artwork's own shape (multi_canvas), or a phone screen
MULTI_GAP = 0.06             # space between two neighbouring discs, as a share of the disc diameter
FUSION_OVERLAP = 0.18        # "fusion": the two discs share this much of their diameter
MULTI_SIDE = 0.05            # canvas margins, as a share of the shorter canvas side u
MULTI_TOP = 0.085            # clear of the preview badge (0.03-0.07 of the type scale)
MULTI_CAPTION = 0.185        # the caption band compose() uses: title at 0.14 type scale above the bottom edge
TYPE_WIDE = 0.66             # the type scale is never below this share of the longest side: scaled to the short
                             # side alone, a 21:9 row set its names line at 11 px and its footer at 6 px in a
                             # 1024 px preview. It changes only the rows and the wallpaper (u is larger elsewhere)
WM_DISC = 1.33               # the preview tile is scaled to at most this x the disc diameter: the single-eye
                             # artwork's own ratio (1024 px side, 770 px disc), so each of eight small discs
                             # carries as many rows of the tile as one big eye does, not a gap between two rows
WALL_ASPECT = 9.0 / 19.5     # "wallpaper": a portrait phone screen, width / height
WALL_TOP = 0.20              # wallpaper: the top fifth is left to the lock-screen clock
WALL_FOOT = 0.06             # wallpaper: kept clear under the caption for the home bar and the lock-screen buttons
WALL_FOOT_BARE = 0.12        # wallpaper without text (Studio Black): the same buttons

def layouts_for(n):
    """The layouts n eyes can take, default first."""
    return LAYOUTS.get(int(n), ())

def multi_format(fmt=None):
    """The canvas format: "artwork" when fmt is None, else fmt if it is one of FORMATS."""
    if fmt is None:
        return FORMATS[0]
    if fmt not in FORMATS:
        raise ValueError(f"the format is one of {', '.join(FORMATS)}, not {fmt!r}")
    return fmt

def multi_layout(n, layout=None):
    """The layout n eyes will use: the default for n when layout is None, else layout if n can take it."""
    options = layouts_for(n)
    if not options:
        raise ValueError(f"an artwork holds 1 to {MULTI_MAX} eyes, not {n}")
    if layout is None:
        return options[0]
    if layout not in options:
        raise ValueError(f"{n} eyes can use {', '.join(options)}, not {layout!r}")
    return layout

def multi_canvas(n, layout=None, size=1024, fmt=None):
    """(W, H) of the artwork for n eyes: longest side = size. As an "artwork", side-by-side layouts are
    landscape (the pairs 3:2, rows 2:1 and 21:9) and stacked ones 4:5 portrait. These shapes are made to be
    looked at whole: a phone screen (9:19.5) cut from the middle of them loses eyes, since a pair is wider than
    the screen. The "wallpaper" format is that phone screen itself, WALL_ASPECT portrait for every layout, with
    the eyes laid out for it (see _arrangement) and the lock-screen clock and buttons left clear."""
    layout = multi_layout(n, layout)
    if multi_format(fmt) == "wallpaper":
        return max(8, int(round(size * WALL_ASPECT))), size
    if layout == "single": a, b = 1, 1
    elif layout in ("duo", "fusion"): a, b = 3, 2
    elif layout == "row": a, b = (2, 1) if n == 3 else (21, 9)
    else: a, b = 4, 5                                       # triangle, grid, galaxy
    return (size, max(8, int(round(size * b / a)))) if a >= b else (max(8, int(round(size * a / b))), size)

def _fit(pts, bw, bh):
    """Scale (disc diameter in px) at which unit discs centred on pts fill a bw x bh box, and their bbox centre."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    w, h = max(xs) - min(xs) + 1.0, max(ys) - min(ys) + 1.0
    return min(bw / w, bh / h), ((max(xs) + min(xs)) / 2.0, (max(ys) + min(ys)) / 2.0)

def _ring(k, radius, start):
    """k unit-disc centres on a circle, clockwise from start degrees (-90 = the top)."""
    return [(radius * math.cos(math.radians(start + 360.0 * i / k)), radius * math.sin(math.radians(start + 360.0 * i / k)))
            for i in range(k)]

def _honeycombs(n):
    """Row counts of the symmetric honeycomb clusters of n discs: at least two rows, next rows differing by one
    disc (so each row sits in the gaps of the last), the same read from either end, at most 4 in a row.
    5 -> (2,1,2); 7 -> (1,2,1,2,1), (2,3,2); 8 -> (2,1,2,1,2), (3,2,3); 6 has none."""
    found = []
    def grow(rows, left):
        if left == 0:
            if len(rows) >= 2 and rows == rows[::-1]:
                found.append(tuple(rows))
            return
        for c in ((rows[-1] - 1, rows[-1] + 1) if rows else range(1, 5)):
            if 1 <= c <= min(4, left):
                grow(rows + [c], left - c)
    grow([], n)
    return found

def _cluster(n, bw, bh):
    """The "galaxy" for n (5-8) eyes: of the balanced clusters below, the one whose discs come out largest in a
    bw x bh box; on a tie, the earlier one. In order: one eye in the middle and the rest on a ring as tight as
    their neighbours allow (each ring turned two ways); a ring of all n; the symmetric honeycombs, as rows and
    as columns; the full grids. In the 4:5 artwork that is the ring-and-centre for 5 and 7, a ring of six for 6
    (a centre and five around it gave smaller eyes than seven do) and a honeycomb of three columns (3-2-3) for 8,
    so 6, 7 and 8 eyes all get the same disc size (1029 px at 4096); in the narrow wallpaper it is a 2-1-2
    honeycomb for 5, grids of two columns for 6 and 8 and the ring-and-centre for 7. Eye order: the middle
    first, then clockwise from the top; rows or columns in reading order."""
    p = 1.0 + MULTI_GAP
    cands = []
    k = n - 1
    if k >= 2:
        dc = max(p, p / (2.0 * math.sin(math.pi / k)))
        cands += [[(0.0, 0.0)] + _ring(k, dc, start) for start in (-90.0, -90.0 + 180.0 / k)]
    rn = p / (2.0 * math.sin(math.pi / n))
    cands += [_ring(n, rn, start) for start in (-90.0, -90.0 + 180.0 / n)]
    h = p * math.sqrt(3.0) / 2.0
    for rows in _honeycombs(n):
        pts = [((j - (c - 1) / 2.0) * p, i * h) for i, c in enumerate(rows) for j in range(c)]
        cands += [pts, [(y, x) for x, y in pts]]
    for c in range(2, n):
        if n % c == 0 and n // c >= 2:
            cands.append([((j - (c - 1) / 2.0) * p, i * p) for i in range(n // c) for j in range(c)])
    best = None
    for pts in cands:
        s = _fit(pts, bw, bh)[0]
        if best is None or s > best[0] * (1.0 + 1e-9):
            best = (s, pts)
    return best[1]

def _arrangement(n, layout, bw, bh, wallpaper=False):
    """Disc centres for unit-diameter discs, in eye order. Rows run left to right; the triangle puts the first
    eye on top; the grid is row by row; the galaxy is _cluster(). On a wallpaper the pair, the fusion and the
    row stand upright (top to bottom), so they fit a phone screen; the triangle, the grid and the galaxy
    already do (the galaxy picks its cluster for the narrow box)."""
    p = 1.0 + MULTI_GAP
    if layout == "single":
        pts = [(0.0, 0.0)]
    elif layout == "duo":
        pts = [(-p / 2, 0.0), (p / 2, 0.0)]
    elif layout == "fusion":
        q = 1.0 - FUSION_OVERLAP
        pts = [(-q / 2, 0.0), (q / 2, 0.0)]
    elif layout == "row":
        pts = [((i - (n - 1) / 2.0) * p, 0.0) for i in range(n)]
    elif layout == "triangle":
        h = p * math.sqrt(3.0) / 2.0
        pts = [(0.0, 0.0), (-p / 2, h), (p / 2, h)]
    elif layout == "grid":
        pts = [(-p / 2, -p / 2), (p / 2, -p / 2), (-p / 2, p / 2), (p / 2, p / 2)]
    else:
        return _cluster(n, bw, bh)
    if wallpaper and layout in ("duo", "fusion", "row"):
        pts = [(y, x) for x, y in pts]
    return pts

class _Disc:
    """One graded eye on the canvas: its Sd x Sd graded frame g8 placed at (x0, y0), visible radius Rg."""
    __slots__ = ("g8", "Sd", "Rg", "x0", "y0", "cx", "cy")
    def __init__(self, g8, x0, y0):
        self.g8, self.Sd = g8, g8.shape[0]
        self.Rg = max(1.0, self.Sd * STUDIO_FILL / 2.0)
        self.x0, self.y0 = x0, y0
        self.cx, self.cy = x0 + self.Sd / 2.0, y0 + self.Sd / 2.0

def _grade_disc(iris, r_frac, Sd):
    """studio_grade() for one disc drawn in an Sd x Sd frame. The sculpting strength is read from the iris as
    it came in (a shrunken copy reads softer and would be sharpened harder than the same eye alone), then the
    iris is brought down to 1.5x the pixels its disc can show before grading: the grade is scale-free, and
    five 4096 px irises then cost what five disc-sized ones do."""
    iris = iris if iris.mode == "RGB" else iris.convert("RGB")
    ease = studio_ease(iris, r_frac)
    target = max(8, int(round(Sd * STUDIO_FILL)))
    need = int(math.ceil(1.5 * target / (2.0 * r_frac * STUDIO_TRIM)))
    src = iris if iris.size[0] <= need else iris.resize((need, need), Image.LANCZOS)
    return studio_grade(src, r_frac, out=Sd, local=STUDIO_LOCAL * ease, micro=STUDIO_MICRO * ease)

def _smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)

def _discs_band(canvas, r0, r1, discs, feather, acc, fusion):
    """Composite every disc that reaches canvas rows r0..r1 into that band, in place. Each disc is compose()'s
    disc: its graded frame, compose()'s rim light when acc is given, and its feathered alpha. Discs that touch
    share the few feathered pixels between them by weight. For "fusion" the two discs are cross-faded where they
    overlap, so the fibres of both eyes meet in the middle instead of one disc lying on top of the other. With
    d0, d1 how deep a pixel lies inside each disc (0 outside it), eye 0 gets smoothstep(d0 / (d0 + d1)) and eye
    1 the rest: the whole of the other eye on either disc's edge, half and half along the middle line of the
    lens, and in between a fade across the lens as wide as it is at that height. The fade follows the lens
    shape in any direction (the upright wallpaper fusion too). A left-to-right fade put 30-50% of the other eye
    right on the rim near the lens tips: a 38-level step between two neighbouring pixels on flat test discs.
    Near the tips the lens is only a few pixels wide, so a steep fade there is the geometry, not a seam."""
    W = canvas.shape[1]
    hit = [d for d in discs if d.y0 < r1 and d.y0 + d.Sd > r0]
    if not hit:
        return
    h = r1 - r0
    num = np.zeros((h, W, 3), np.float32)
    den = np.zeros((h, W), np.float32)
    shows = np.ones((h, W), np.float32)           # product of (1 - alpha): how much of the background shows
    ca, sa = math.cos(2.4), math.sin(2.4)
    for d in hit:
        ya, yb = max(r0, d.y0), min(r1, d.y0 + d.Sd)
        xa, xb = max(0, d.x0), min(W, d.x0 + d.Sd)
        if xa >= xb:
            continue
        dy = (np.arange(ya - d.y0, yb - d.y0, dtype=np.float32) + np.float32(0.5 - d.Sd / 2.0))[:, None]
        dx = (np.arange(xa - d.x0, xb - d.x0, dtype=np.float32) + np.float32(0.5 - d.Sd / 2.0))[None, :]
        r = np.sqrt(dx * dx + dy * dy)
        rr = r / np.float32(d.Rg)
        a = _alpha_from_rr(rr, feather).astype(np.float32)
        c = d.g8[ya - d.y0:yb - d.y0, xa - d.x0:xb - d.x0].astype(np.float32)
        if acc is not None:
            # compose()'s accent rim on the limbus, strongest towards the upper left; cos(angle + 2.4) is taken
            # from dx, dy directly instead of through arctan2
            cosang = (dx * np.float32(ca) - dy * np.float32(sa)) / np.maximum(r, np.float32(1e-3))
            rim = np.exp(-((rr - np.float32(0.985)) / np.float32(0.045)) ** 2) * (np.float32(0.55) + np.float32(0.45) * cosang)
            c += acc * (rim * np.float32(POLISH_RIM))[..., None]
            np.clip(c, 0, 255, out=c)
        w = a
        if fusion:
            o = discs[1] if d is discs[0] else discs[0]
            ox = (np.arange(xa, xb, dtype=np.float32) + np.float32(0.5 - (o.x0 + o.Sd / 2.0)))[None, :]
            oy = (np.arange(ya, yb, dtype=np.float32) + np.float32(0.5 - (o.y0 + o.Sd / 2.0)))[:, None]
            deep = np.maximum(np.float32(d.Rg) - r, np.float32(0.0))
            other = np.maximum(np.float32(o.Rg) - np.sqrt(ox * ox + oy * oy), np.float32(0.0))
            w = _smoothstep(deep / np.maximum(deep + other, np.float32(1e-6))).astype(np.float32)
            del ox, oy, deep, other
        sl = (slice(ya - r0, yb - r0), slice(xa, xb))
        num[sl] += w[..., None] * c
        den[sl] += w
        shows[sl] *= 1.0 - a
    # the weights only say how the discs share a pixel, the alphas how much of it they cover. Where no disc has
    # weight, every alpha is 0 too (both vanish on a disc's edge), so the cover is 0 there and the tiny floor
    # only keeps the division finite.
    cover = (1.0 - shows)[..., None]
    col = num / np.maximum(den, np.float32(1e-30))[..., None]
    canvas *= 1.0 - cover
    canvas += col * cover

def _glow_band(canvas, r0, r1, discs, acc):
    """compose()'s soft accent glow behind each disc, clip(1.6 - d/Rg, 0, 1)^2 * 0.45, joined as 1 - prod(1 - g)
    so two glows that meet add up smoothly instead of creasing. In place."""
    W = canvas.shape[1]
    keep = None
    for d in discs:
        reach = 1.6 * d.Rg
        ya, yb = max(r0, int(d.cy - reach) - 1), min(r1, int(d.cy + reach) + 2)
        xa, xb = max(0, int(d.cx - reach) - 1), min(W, int(d.cx + reach) + 2)
        if ya >= yb or xa >= xb:
            continue
        dy = (np.arange(ya, yb, dtype=np.float32) + np.float32(0.5 - d.cy))[:, None]
        dx = (np.arange(xa, xb, dtype=np.float32) + np.float32(0.5 - d.cx))[None, :]
        g = np.clip(np.float32(1.6) - np.sqrt(dx * dx + dy * dy) / np.float32(d.Rg), 0, 1) ** 2 * np.float32(0.45)
        if keep is None:
            keep = np.ones((r1 - r0, W), np.float32)
        keep[ya - r0:yb - r0, xa:xb] *= 1.0 - g
    if keep is None:
        return
    g = (1.0 - keep)[..., None] * np.float32(0.55)
    canvas *= 1.0 - g
    canvas += acc * g

def compose_multi(irises, style=LEGACY_DEFAULT, names="", title=None, watermark=True, r_frac=None, size=1024,
                  layout=None, fmt=None, keep=None):
    """The artwork for 1-8 eyes. irises: masked iris squares, the input compose() takes, in the order they go on
    the canvas. One eye as an "artwork" is exactly compose(). More eyes: each is graded on its own
    (studio_grade) and placed by layout (see LAYOUTS, _arrangement): "duo" two discs side by side, "fusion" two
    discs overlapping by FUSION_OVERLAP and cross-faded where they meet, "triangle" or "row" for three, "grid"
    (2 x 2) or "row" for four, "galaxy" for five to eight (_cluster). fmt: "artwork" (default) or "wallpaper", a
    9:19.5 phone screen (see multi_canvas). The canvas is multi_canvas(): its longest side is size. Styles, glow,
    rim light, title, names line and watermark are compose()'s own; the type is scaled to the shorter canvas
    side but never below TYPE_WIDE of the longest one, the watermark tile to the discs (WM_DISC); Studio Black
    stays bare (no text). Deterministic. keep: gets "graded", the list of graded discs, for the colour QA."""
    irises = list(irises or [])
    n = len(irises)
    layout = multi_layout(n, layout)
    wall = multi_format(fmt) == "wallpaper"
    if n == 1 and not wall:
        return compose(irises[0], style=style, title=title, names=names, watermark=watermark, r_frac=r_frac,
                       size=size, keep=keep)
    st = STYLES.get(style, STYLES[LEGACY_DEFAULT])
    bare = style in BARE_STYLES
    r_frac = r_frac or iris_radius_frac()
    W, H = multi_canvas(n, layout, size, fmt)
    u = min(W, H)
    ut = max(float(u), TYPE_WIDE * max(W, H))             # the type scale: caption and badge
    text = _has_text(title, names)
    lift = WALL_FOOT * H if wall and not bare else 0.0    # the caption band sits this far above the bottom edge
    if bare or not text:                                  # nothing written: no caption band, the discs use the room
        top, bottom = (WALL_TOP * H, WALL_FOOT_BARE * H) if wall else (MULTI_SIDE * u, MULTI_SIDE * u)
    else:
        top, bottom = (WALL_TOP * H if wall else MULTI_TOP * ut), MULTI_CAPTION * ut + lift
    bx0, bx1, by0, by1 = MULTI_SIDE * u, W - MULTI_SIDE * u, top, H - bottom
    pts = _arrangement(n, layout, bx1 - bx0, by1 - by0, wall)
    dia, (mx, my) = _fit(pts, bx1 - bx0, by1 - by0)
    Sd = max(8, int(round(dia / STUDIO_FILL)))            # the graded frame whose visible disc is dia across
    discs = []
    for im, (px, py) in zip(irises, pts):
        cx, cy = (bx0 + bx1) / 2.0 + (px - mx) * dia, (by0 + by1) / 2.0 + (py - my) * dia
        g = _grade_disc(im, r_frac, Sd)
        discs.append(_Disc(np.asarray(g), int(round(cx - Sd / 2.0)), int(round(cy - Sd / 2.0))))
        if keep is not None:
            keep.setdefault("graded", []).append(g)
        del g
    acc = np.array(st["accent"], dtype=np.float32)
    feather = 0.015 if bare else 0.05
    bg8 = _style_bg(st, W, H)
    out8 = np.empty((H, W, 3), np.uint8)
    for r0, r1 in _row_chunks(H, W):
        canvas = bg8[r0:r1].astype(np.float32)
        if not bare:
            _glow_band(canvas, r0, r1, discs, acc)
        _discs_band(canvas, r0, r1, discs, feather, None if bare else acc, layout == "fusion")
        np.clip(canvas, 0, 255, out=canvas)
        out8[r0:r1] = canvas.astype(np.uint8)
    marks = [(d.cx, d.cy, d.Rg) for d in discs]
    del bg8, discs
    out = Image.fromarray(out8)
    del out8
    if not bare and text:
        _caption(out, st, title, names, W / 2.0, H - lift - 0.14 * ut, H - lift - 0.095 * ut, H - lift - 0.055 * ut, ut)
    if watermark:
        out = _watermark(out, st["accent"], ut, tile_u=min(float(u), WM_DISC * dia), note=title if bare else None,
                         discs=marks)
    return out

# ----------------------------------------------------------------------------- storage (Vercel Blob REST; silently skipped when not configured)
def safe_segment(v, n=40):
    """A caller-controlled string never reaches a storage path unfiltered."""
    return re.sub(r"[^A-Za-z0-9_-]", "", str(v or ""))[:n] or "anon"

def store(pathname, data, content_type):
    token = os.environ.get("BLOB_READ_WRITE_TOKEN", "").strip()
    if not token: return None
    if time_left(99) < 6: return None   # a slow blob write must never kill a function that already paid for a generation
    try:
        r = requests.put(f"https://blob.vercel-storage.com/{pathname}", data=data, timeout=6,
                         headers={"authorization": f"Bearer {token}", "x-api-version": "7", "x-content-type": content_type,
                                  "x-add-random-suffix": "0", "x-cache-control-max-age": "31536000"})
        if r.status_code in (200, 201): return r.json().get("url")
    except Exception:
        pass
    return None

def new_id():
    return time.strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:10]
