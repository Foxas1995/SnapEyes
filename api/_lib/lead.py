# -*- coding: utf-8 -*-
"""The e-mail before the result on the Lithuanian, French, Estonian, Latvian and Hungarian /try, and the letters that follow (the owner's decisions of 2026-12-02
and, French, 2026-12-31; the other three 2027-01-02, before the advertisements in those countries).

WHY. A visitor photographs an eye, sees a watermarked artwork, leaves, and there is no way to reach them. So on the pages of LANGS ( never the US
market) an e-mail is asked for before the artwork is shown (src/try/MailGate.tsx), the picture is sent to it, and up to three reminders follow. Every other
language and market: nothing of this exists there (submit() answers on: false).

THE ROUTE. POST /api/checkout {lead: {do, ...}, lang, market, camp} (api/checkout.py: a branch, Vercel Hobby allows no new function), behind the same Origin
and JSON gates (iris.run):
  {do: "start", kind: "result" | "later", email, visit}    stores the e-mail: {ok, id, t} (t opens nothing, it only lets this page add its eyes). kind later (a
                                                            refused photo: "photograph your eye again") sends its one letter at once. 400 bad_email, 429 too_many
  {do: "eye", id, t, eye: 1-8, sealed, crop, pad}           one eye of that visit: the sealed preview exactly as /api/enhance gave it and the crop an order needs
  {do: "art", id, t, style, layout, eyes: n}                the artwork is on the visitor's screen: letter 1 goes
  {do: "open", id, s, eye: i}                               the way back by a letter's link: eye i with FRESH seals (below), and the choices
GET or POST /api/checkout?unsub=<hash>.<signature>          one click unsubscribes (the List-Unsubscribe header's target too) and answers a tiny page

WHAT A LETTER HOLDS. Our text (WORDS, in the language of the page the e-mail was given on: the lead's own lang) and a picture this server made, never anything a page sent: the kept copy of the large preview (api/_lib/keep.py),
taken only when compose itself noted that it drew these very sealed eyes (eids) and no words of the visitor's (plain: no names, date, title, no unsealed
picture); else, in the daily job, one composed here from the stored seal; else the watermarked display copy of the sealed iris (preview.display_image). The
crop is stored for an order alone, exactly as a draft's is, and never reaches a letter. So a stranger can make us write to somebody's address at most our own
words and a watermarked picture of an eye the sender had restored, and only within the caps: CLIENT_MAX starts per connection in ten minutes (memory) and
TAG_DAY_MAX a UTC day (storage, a keyed hash of the connection, api/_lib/previewcap.py tag, deleted after two days), DAY_MAX a day for the whole site, letter 1
at most once a day and the "later" letter once in 30 days per address, at most LETTERS_MAX letters per address in 30 days, none after an unsubscribe.

STORED (the private store, api/_lib/store.py); the daily clean-up deletes a lead once KEEP_DAYS (30) days have passed since it was made (purge):
  leads/<yymmdd-16hex>/lead.json    the e-mail, its keyed hash, language, market, campaign codes (as the usage events carry), visit, kind, time, the style on
                                    screen, the number of eyes, a random salt and the hash of the link's secret
  leads/<id>/seal_<i>.bin, crop_<i>.jpg, eye_<i>.json, art1.jpg, art2.jpg
  leads/by/<hash>/<yymmdd>-<n>.json  the letters sent to one address (n: 1 to 4, 0 the later letter), claimed before sending: what the caps and the state read
  leads/off/<hash>.json             an unsubscribed address, as a keyed hash alone, kept so that no later lead writes to it
  leads/paid/<hash>.json            an address that paid for an order (pay.record_paid): reminders stop; PAID_DAYS
  leads/cap/<yymmdd>/               the day's starts; two days
One lead per address is written to: the newest one that has an eye. A new visit within 30 days goes on with the same count of letters (by/<hash>).

THE SECRET of the link (https://snapeyes.com/try?lang=<lt or fr>&r=<id>.<secret>) is an HMAC of the id and the lead's own random salt under the server's key, so it
is as random as the salt and can be put into a later letter although the store holds only its hash; it is compared in constant time. The upload token and the
unsubscribe signature are made the same way for their own purpose and open nothing else. A page that only typed an address never gets the link.

THE SEALS. A sealed preview opens for 48 hours (preview.SEAL_TTL) and that stays so for everybody. _eye() opens a seal THIS module stored, as of the moment it
was stored (it was verified then), and protect() seals the same bytes anew: the one place where an old seal opens, reached only with a lead's secret or by
the daily job. With it and the stored crop the artwork can be ordered for 30 days (api/order.py draft takes the fresh seal without a work ticket).

THE SWITCH. SNAPEYES_LEADS (on unless off, 0, false, no); off too without storage, without the Resend key or without the daily clean-up (events.retention_ok).
/api/health "leads" tells the page: it asks for an e-mail only when true. Unsubscribing and the deletions work with the switch off as well."""
import base64
import calendar
import hashlib
import hmac
import io
import os
import re
import secrets
import threading
import time
from urllib.parse import parse_qs, urlsplit

from . import counter
from . import events as E
from . import iris as L
from . import keep
from . import lead_et
from . import lead_fr
from . import lead_hu
from . import lead_lv
from . import pay
from . import preview as P
from . import previewcap
from . import store

TOP = "leads"
LANGS = ("lt", "fr", "et", "lv", "hu")         # the pages that ask (src/try/lead.ts MAIL_LANGS, the same list; a test holds the two equal)
KEEP_DAYS = 30               # the privacy policy's promise
PAID_DAYS = 60               # how long an address that paid is remembered (longer than any lead lives)
EMAIL_MAX = 254
LETTERS_MAX = 4              # letters to one address in KEEP_DAYS days
CLIENT_MAX = 6               # starts per connection in CLIENT_WINDOW (memory, as the counter's)
CALLS_MAX = 60               # every other call of a connection in CLIENT_WINDOW
CLIENT_WINDOW = 600.0
TAG_DAY_MAX = 12             # starts per connection and UTC day (storage): phones of one operator share an address
DAY_MAX = 300                # starts of the whole site a UTC day: a flood cannot use up the mail service the orders need
UPLOAD_S = 86400             # the page that made the lead may add its eyes for a day
CROP_B64_MAX = 3_000_000     # as api/order.py
AREA_MAX_MB = 300            # the eyes of new leads are not stored past this (SNAPEYES_LEADS_MAX_MB): the bucket holds the paid orders too
AREA_CHECK_S = 300.0
PIC_SIDE = 640               # the picture in a letter
DAILY_SECONDS = 45.0         # the daily run spends at most this long on the letters
COMPOSE_LEFT = 16.0          # below this much of that time letter 2 takes the first picture instead of composing one
SEND_HOUR = 9                # UTC: 11:00 in Lithuania and 10:00 in France in winter, an hour later in summer
# 2026-12-19 00:00 to 2026-12-23 23:59 in Vilnius (UTC+2): the one Christmas letter
XMAS = (calendar.timegm((2026, 12, 18, 22, 0, 0)), calendar.timegm((2026, 12, 23, 21, 59, 0)))
ID_RE = re.compile(r"^[0-9]{6}-[0-9a-f]{16}$")
_HASH = re.compile(r"^[0-9a-f]{32}$")
_LOG = re.compile(r"^([0-9]{6})-([0-4])\.json$")
_VISIT = re.compile(r"^[a-z0-9][a-z0-9-]{5,39}$")
_LOCK = threading.Lock()
_CLIENTS = {}
_AREA = {"t": 0.0, "full": False}


def on():
    """Is it on here: the switch, storage, the mail service and the daily clean-up that deletes after KEEP_DAYS."""
    if str(os.environ.get("SNAPEYES_LEADS", "on")).strip().lower() in ("off", "0", "false", "no"):
        return False
    try:
        return bool(store.configured() and pay.email_configured() and E.retention_ok())
    except Exception:  # noqa
        return False


# ----------------------------------------------------------------------------- hashes and tokens
def _mac(label, text):
    return hmac.new(L._ticket_secret(), ("snapeyes-lead-v1:" + label + ":" + text).encode("utf-8"), hashlib.sha256).hexdigest()


def mail_hash(email):
    """The keyed hash of an address (lower case): what by/, off/ and paid/ are named by."""
    return _mac("mail", email.strip().lower())[:32]


def secret_of(rec):
    return _mac("open", rec["id"] + ":" + rec["salt"])[:32]


def _upload_token(rec):
    return _mac("up", rec["id"] + ":" + rec["salt"])[:32]


def _sha(text):
    return hashlib.sha256(("snapeyes-lead:" + text).encode("utf-8", "replace")).hexdigest()


def unsub_token(eh):
    return eh + "." + _mac("off", eh)[:32]


def lang_of(rec):
    """The language of a lead's letters: the page's the e-mail was given on."""
    return rec.get("lang") if rec.get("lang") in LANGS else "lt"


def unsub_url(eh, lang="lt"):
    return f"{pay.site()}/api/checkout?unsub={unsub_token(eh)}" + ("" if lang == "lt" else f"&lang={lang}")


def back_url(rec, n):
    return f"{pay.site()}/try?lang={lang_of(rec)}&r={rec['id']}.{secret_of(rec)}&utm_source=email&utm_medium=letter&utm_campaign=lead&utm_content={n}"


def again_url(lang="lt"):
    return f"{pay.site()}/try?lang={lang}&utm_source=email&utm_medium=letter&utm_campaign=lead&utm_content=later"


def _days_since(yymmdd, t):
    """Whole UTC days from a yymmdd day to the moment t."""
    return int(t // 86400) - int(calendar.timegm(time.strptime("20" + yymmdd, "%Y%m%d")) // 86400)


# ----------------------------------------------------------------------------- limits
def _client_ok(tag, now, what, limit):
    if not tag:
        return True
    with _LOCK:
        if len(_CLIENTS) > 2000:
            for k in [k for k, v in _CLIENTS.items() if not v or now - v[-1] >= CLIENT_WINDOW]:
                _CLIENTS.pop(k, None)
            if len(_CLIENTS) > 2000:
                _CLIENTS.clear()
        q = [t for t in _CLIENTS.get((tag, what), []) if now - t < CLIENT_WINDOW]
        ok = len(q) < limit
        if ok:
            q.append(now)
        _CLIENTS[(tag, what)] = q
        return ok


def _day_room():
    """May one more lead be started today (this connection's and the site's day caps, counted in storage)? Counts it when yes."""
    req = L.request()
    tag = previewcap.tag(req) if req is not None else "none"
    rows = [r["name"] for r in store.list_folder(f"{TOP}/cap/{pay.day()}", limit=1000, timeout=6.0) if not r["folder"]]
    if len(rows) >= DAY_MAX or sum(1 for n in rows if n.startswith(tag + "-")) >= TAG_DAY_MAX:
        return False
    store.put(f"{TOP}/cap/{pay.day()}/{tag}-{secrets.token_hex(6)}.json", b"{}", "application/json", upsert=False, timeout=6.0)
    return True


def _too_many(lang):
    return store.Answer(429, "too_many", words(lang)["too_many"], False)


def _bad(lang):
    return store.Answer(403, "bad_link", words(lang)["bad_link"], False)


def max_mb():
    v = re.fullmatch(r"[0-9]{1,5}", str(os.environ.get("SNAPEYES_LEADS_MAX_MB", "")).strip())
    return max(10, int(v.group(0))) if v else AREA_MAX_MB


def _area_full():
    """Is the leads' area past its cap, as the daily clean-up last summed it? Looked at every AREA_CHECK_S per instance; a look that fails holds nothing back."""
    now = time.time()
    with _LOCK:
        if now - _AREA["t"] < AREA_CHECK_S:
            return _AREA["full"]
        _AREA["t"] = now
    try:
        b = (store.get_json(f"{TOP}/_area.json", timeout=5.0, retry=False) or {}).get("bytes")
        full = isinstance(b, int) and b > max_mb() * 1024 * 1024
    except Exception:  # noqa
        full = False
    with _LOCK:
        _AREA["full"] = full
    return full


# ----------------------------------------------------------------------------- the records
def _load(lid):
    if not isinstance(lid, str) or not ID_RE.fullmatch(lid):
        return None
    rec = store.get_json(f"{TOP}/{lid}/lead.json", timeout=8.0)
    return rec if isinstance(rec, dict) and rec.get("id") == lid and isinstance(rec.get("salt"), str) and isinstance(rec.get("created"), int) else None


def _save(rec):
    store.put(f"{TOP}/{rec['id']}/lead.json", store.json_bytes(rec), "application/json", upsert=True, timeout=8.0)


def _eq(a, b):
    return isinstance(a, str) and hmac.compare_digest(a.encode("utf-8", "replace"), b.encode("ascii"))


def _mine(q, lang):
    """The lead a page may add to: its id and upload token, within UPLOAD_S of its making."""
    rec = _load(q.get("id"))
    if rec is None or not _eq(q.get("t"), _upload_token(rec)) or time.time() - rec["created"] > UPLOAD_S:
        raise _bad(lang)
    return rec


def is_off(eh):
    return store.exists(f"{TOP}/off/{eh}.json", timeout=6.0)


def has_paid(eh):
    return store.exists(f"{TOP}/paid/{eh}.json", timeout=6.0)


def sent_log(eh):
    """[(yymmdd, n)] of the letters claimed for an address in the last KEEP_DAYS days, oldest first."""
    cut = pay.day(time.time() - KEEP_DAYS * 86400)
    rows = [_LOG.fullmatch(r["name"]) for r in store.list_folder(f"{TOP}/by/{eh}", limit=200, timeout=6.0) if not r["folder"]]
    return sorted((m.group(1), int(m.group(2))) for m in rows if m and m.group(1) >= cut)


def _eye(rec, i):
    """(clean bytes, seal meta, crop bytes, eye record) of a stored eye, or None. The seal is opened as of the moment this module stored it."""
    base = f"{TOP}/{rec['id']}"
    er, seal, crop = pay.parallel([lambda: store.get_json(f"{base}/eye_{i}.json", timeout=8.0),
                                   lambda: store.get(f"{base}/seal_{i}.bin", max_bytes=2 << 20, timeout=10.0),
                                   lambda: store.get(f"{base}/crop_{i}.jpg", max_bytes=4 << 20, timeout=10.0)])
    if not isinstance(er, dict) or not seal or not crop or hashlib.sha256(crop).hexdigest() != er.get("crop_sha") \
            or hashlib.sha256(seal).hexdigest() != er.get("seal_sha"):
        return None
    try:
        clean, meta = P.unseal_full(base64.b64encode(seal).decode("ascii"), now=float(er["at"]), kinds=(P.KIND_ORDER,))
    except (P.SealError, KeyError, TypeError, ValueError):
        return None
    return clean, meta, crop, er


def _eyes(rec):
    n = rec.get("eyes")
    out = []
    for i in range(1, (n if isinstance(n, int) and 1 <= n <= L.MULTI_MAX else 0) + 1):
        e = _eye(rec, i)
        if e is None:
            return []
        out.append(e)
    return out


# ----------------------------------------------------------------------------- the page's calls
def submit(body):
    """POST /api/checkout {lead: {do, ...}}."""
    q = body.get("lead")
    if not isinstance(q, dict):
        raise L.ClientError("Send a JSON object.")
    if not on():
        return {"ok": True, "on": False}
    ctx = L.ctx() or {}
    do, now, lang = q.get("do"), time.time(), body.get("lang")
    if do == "open":
        if not _client_ok(ctx.get("tag"), now, "call", CALLS_MAX):
            raise _too_many(lang)
        return _open(q, lang)
    # the pages of LANGS alone, never the US market, never a robot: everybody else's page does not send this, and one that does is not stored
    if lang not in LANGS or body.get("market") == "us" or keep._us(ctx) or ctx.get("bot"):
        return {"ok": True, "on": False}
    if do == "start":
        return _start(q, ctx, now, lang)
    if not _client_ok(ctx.get("tag"), now, "call", CALLS_MAX):
        raise _too_many(lang)
    if do == "eye":
        return _add_eye(q, lang)
    if do == "art":
        return _art(q, lang)
    raise L.ClientError("Unknown request.")


def _start(q, ctx, now, lang):
    email = q.get("email")
    email = email.strip() if isinstance(email, str) else ""
    if len(email) > EMAIL_MAX or not pay._EMAIL.fullmatch(email):
        raise store.Answer(400, "bad_email", words(lang)["bad_email"], False)
    kind = "later" if q.get("kind") == "later" else "result"
    if not previewcap.own(L.request()) and (not _client_ok(ctx.get("tag"), now, "start", CLIENT_MAX) or not _day_room()):      # the owner's own device is not counted
        raise _too_many(lang)
    eh = mail_hash(email)
    if is_off(eh):
        return {"ok": True, "id": None, "sent": False}   # an unsubscribed address: nothing is stored, the page goes on
    visit = q.get("visit")
    visit = visit.strip().lower() if isinstance(visit, str) and _VISIT.fullmatch(visit.strip().lower()) else None
    camp = {k: v for k, v in counter.attach({}, ctx).items() if isinstance(v, str) and v}
    lid = pay.day(now) + "-" + secrets.token_hex(8)
    rec = {"v": 1, "id": lid, "email": email, "eh": eh, "lang": lang, "market": camp.get("market"), "ctx": camp, "visit": visit, "kind": kind,
           "created": int(now), "iso": pay.iso(now), "salt": secrets.token_hex(16), "eyes": 0, "style": None, "layout": None}
    rec["key_sha"] = _sha(secret_of(rec))
    _save(rec)
    if kind == "later":
        return {"ok": True, "id": None, "sent": _later(rec)}
    return {"ok": True, "id": lid, "t": _upload_token(rec)}


def _crop(s):
    """The bytes of an uploaded crop: a square JPEG or PNG of the sizes a draft takes (api/order.py _image), stored for an order alone."""
    if not isinstance(s, str) or not s or len(s) > CROP_B64_MAX:
        raise L.ClientError("Send the crop as base64 text.")
    try:
        raw = base64.b64decode(s.split(",", 1)[1] if s.startswith("data:") and "," in s[:80] else s)
        im = L.Image.open(io.BytesIO(raw))
        ok = im.format in ("JPEG", "PNG") and 64 <= min(im.size) and max(im.size) <= 2048 and abs(im.size[0] - im.size[1]) <= 2
        if ok:
            im.load()
    except Exception:  # noqa: not an image
        ok = False
    if not ok:
        raise L.ClientError("We could not read the crop.")
    return raw


def _add_eye(q, lang):
    rec = _mine(q, lang)
    i, pad = q.get("eye"), q.get("pad")
    if not isinstance(i, int) or isinstance(i, bool) or not 1 <= i <= L.MULTI_MAX:
        raise L.ClientError("eye is 1 to 8.")
    pad = float(pad) if isinstance(pad, (int, float)) and not isinstance(pad, bool) and 1.0 <= pad <= 2.0 else P.DISPLAY_PAD
    sealed = q.get("sealed")
    try:
        clean, meta = P.unseal_full(sealed, kinds=(P.KIND_ORDER,))
    except P.SealError:
        raise L.ClientError("We could not read this preview.") from None
    if hashlib.sha256(clean).hexdigest() == P.SAMPLE_SHA256:
        raise L.ClientError("The sample eye is not stored.")
    crop = _crop(q.get("crop"))
    if _area_full():
        pay.log("leads: the area is full, an eye is not stored")
        return {"ok": True, "stored": False}
    seal = base64.b64decode(sealed)
    base = f"{TOP}/{rec['id']}"
    pay.parallel([lambda: store.put(f"{base}/seal_{i}.bin", seal, "application/octet-stream", upsert=True, timeout=15.0),
                  lambda: store.put(f"{base}/crop_{i}.jpg", crop, "application/octet-stream", upsert=True, timeout=15.0)])
    # written last: the record only ever names complete files (the hashes say which)
    store.put(f"{base}/eye_{i}.json", store.json_bytes({"at": int(time.time()), "pad": pad, "eye_id": meta["eye_id"], "crop_sha": hashlib.sha256(crop).hexdigest(),
                                                        "seal_sha": hashlib.sha256(seal).hexdigest()}), "application/json", upsert=True, timeout=8.0)
    if not isinstance(rec.get("eyes"), int) or rec["eyes"] < i:
        _save(dict(rec, eyes=i))
    return {"ok": True, "stored": True}


def _art(q, lang):
    from . import catalogue
    rec = _mine(q, lang)
    n = q.get("eyes")
    n = n if isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= L.MULTI_MAX else 0
    style, layout = q.get("style"), q.get("layout")
    rec = dict(rec, eyes=n or rec.get("eyes") or 0, style=style if isinstance(style, str) and catalogue.known(style) else rec.get("style"),
               layout=layout if counter.is_code(layout) else rec.get("layout"))
    _save(rec)
    return {"ok": True, "sent": letter_1(rec)}


def _open(q, lang):
    rec = _load(q.get("id"))
    s = q.get("s")
    want = rec.get("key_sha") if rec else _sha("none")
    # constant time on the hash, the same answer for a wrong secret, a deleted lead and one past its 30 days
    good = hmac.compare_digest(_sha(s if isinstance(s, str) else ""), str(want))
    if rec is None or not good or time.time() - rec["created"] > KEEP_DAYS * 86400:
        raise _bad(lang)
    i = q.get("eye")
    i = i if isinstance(i, int) and not isinstance(i, bool) and 1 <= i <= L.MULTI_MAX else 1
    got = _eye(rec, i) if i <= (rec.get("eyes") or 0) else None
    if got is None:
        raise _bad(lang)
    clean, meta, crop, er = got
    im = L.Image.open(io.BytesIO(clean))
    im.load()
    out = P.protect(im, clean, lang if lang in L.PAGE_LANGS else "en", meta.get("profile"))
    return {"ok": True, "eyes": rec["eyes"], "style": rec.get("style"), "layout": rec.get("layout"), "eye": i,
            "image": out["image"], "sealed": out["sealed"], "sealed_sizes": out["sealed_sizes"], "pad": er["pad"],
            "crop": base64.b64encode(crop).decode("ascii")}


# ----------------------------------------------------------------------------- the pictures of the letters
def _small(jpg):
    im = L.Image.open(io.BytesIO(jpg)).convert("RGB")
    return keep.photo_jpeg(im, PIC_SIDE, 84)


def _kept_art(rec, eids):
    """The newest kept large preview of this visit that compose itself marked as these sealed eyes without any words of the visitor's, or None."""
    if not rec.get("visit") or not eids:
        return None
    visit = "v-" + rec["visit"]
    for day in sorted({time.strftime("%Y-%m-%d", time.gmtime(t)) for t in (time.time(), rec["created"])}, reverse=True):
        rows = [f for f in keep.visit_files(day, visit) if f["step"] == "compose" and f["picture"] == "art"]
        for f in sorted(rows, key=lambda f: f["time"], reverse=True)[:6]:
            doc = store.get_json(f"{keep.TOP}/{day}/{visit}/{f['name'][:-len('-art.jpg')]}.json", timeout=6.0)
            if isinstance(doc, dict) and doc.get("plain") is True and doc.get("eids") == eids:
                raw = store.get(f"{keep.TOP}/{day}/{visit}/{f['name']}", max_bytes=4 << 20, timeout=8.0)
                if raw:
                    return raw
    return None


def _styles_for(metas, skip):
    """(the styles these eyes can be ordered in now, the recommended one first, without `skip`; the tile list)."""
    from . import catalogue
    import compose as CP
    cat = catalogue.tile_list(len(metas), CP._recs(metas), False)
    return [t["id"] for t in cat["tiles"] if t.get("available") and t.get("stage") == "live" and not catalogue.is_legacy(t["id"]) and t["id"] != skip], cat


def _compose(eyes, lang, style=None, skip=None):
    """A watermarked preview of stored eyes, drawn here by compose's own code (1024 px), in `style` or the first style that is not `skip`; (bytes, style) or
    None. Only where the styles' plates are in the function (api/order.py: the daily job)."""
    try:
        import compose as CP
        metas, plains = [e[1] for e in eyes], [e[0] for e in eyes]
        ids, cat = _styles_for(metas, skip)
        style = style if style in ids else (ids[0] if ids else None)
        if style is None:
            return None
        req = CP._request({"style": style, "size": CP.PREVIEW_SIZE, "lang": lang})
        out = CP._one_engine(req, style, len(eyes), plains, metas, cat, True, False, time.time())     # admin True: no usage event and no kept copy for a letter
        return base64.b64decode(out["image"]), style
    except Exception as e:  # noqa: the letter then takes another picture
        pay.log(f"lead: picture not composed: {type(e).__name__}")
        return None


def _display(eyes, lang):
    im = L.Image.open(io.BytesIO(eyes[0][0]))
    buf = io.BytesIO()
    P.display_image(im, lang, eyes[0][3].get("pad") or P.DISPLAY_PAD).save(buf, "JPEG", quality=85)
    return buf.getvalue()


def _picture_1(rec, compose=False):
    """The first letter's picture (a small JPEG) or None; stored beside the lead."""
    path = f"{TOP}/{rec['id']}/art1.jpg"
    have = store.get(path, max_bytes=2 << 20, timeout=8.0)
    if have:
        return have
    eyes = _eyes(rec)
    if not eyes:
        return None
    raw = None
    try:
        raw = _kept_art(rec, [e[1]["eye_id"] for e in eyes])
    except Exception as e:  # noqa
        pay.log(f"lead: kept picture not read: {type(e).__name__}")
    if raw is None and compose:
        got = _compose(eyes, lang_of(rec), rec.get("style"))
        raw = got[0] if got else None
    pic = _small(raw if raw is not None else _display(eyes, lang_of(rec)))
    store.put(path, pic, "image/jpeg", upsert=True, timeout=10.0)
    return pic


# ----------------------------------------------------------------------------- the letters
BTN = "Atverti mano paveikslą"
WORDS = {"fr": lead_fr.WORDS, "et": lead_et.WORDS, "lv": lead_lv.WORDS, "hu": lead_hu.WORDS, "lt": {
    "hello": "Sveiki,",
    "bye": "Šiltai,\nSnapEyes",
    "why": "Šį laišką gavote, nes snapeyes.com nurodėte savo el. pašto adresą.",
    "stop": "Nebenoriu gauti laiškų",
    "file": "paveikslas.jpg",
    "texts": {
        "1": ("Jūsų akies paveikslas",
              ["Štai Jūsų akies paveikslas.", "PIC", "Atvėrę jį galėsite pasižiūrėti ir kitus stilius. Nuoroda galioja 30 dienų."], BTN),
        "2": ("Ta pati akis, kitas stilius",
              ["Pažiūrėkite, kaip Jūsų akis atrodo kitu stiliumi.", "PIC", "Visi stiliai, kurie tinka Jūsų akiai, laukia čia."], BTN),
        # letter 2 when no second style could be drawn: the first picture, and nothing said of another one
        "2b": ("Kuris stilius Jums gražiausias?",
               ["Jūsų akį galima pamatyti ir kitais stiliais.", "PIC", "Pasižiūrėkite, kuris Jums gražiausias."], BTN),
        "3": ("O jei šalia būtų dar viena akis?",
              ["Toks paveikslas gražiai tinka dovanai. O jei šalia Jūsų akies atsidurtų ir artimo žmogaus akis, abi taptų vienu paveikslu.", "PIC",
               "Antrą akį galėsite pridėti atvėrę savo paveikslą."], BTN),
        "4": ("Jūsų akies paveikslas dar iki Kalėdų",
              ["Jei dar ieškote kalėdinės dovanos, Jūsų akies paveikslas laukia. Failą paprastai gausite per kelias minutes, tad spėsite iki švenčių.", "PIC"], BTN),
        "later": ("Nufotografuokite akį dar kartą",
                  ["Štai nuoroda, kai turėsite minutę. Trys dalykai, kurie padeda:",
                   "1. Įjungta telefono lemputė. Žiūrėkite į kamerą, ne į ją.\n2. Galinė telefono kamera, maždaug 10-15 cm nuo akies.\n3. Akis ir telefonas nejuda."], "Fotografuoti akį"),
    },
    "too_many": "Per daug bandymų. Pabandykite vėliau.",
    "bad_link": "Ši nuoroda nebegalioja.",
    "bad_email": "Patikrinkite el. pašto adresą.",
    "unsub_ok": "Daugiau laiškų nesiųsime.",
    "unsub_bad": "Ši nuoroda netinkama. Parašykite mums: info@snapeyes.com",
    "unsub_failed": "Nepavyko. Pabandykite dar kartą po minutės arba parašykite: info@snapeyes.com",
}}


def words(lang):
    return WORDS[lang if lang in LANGS else "lt"]


def letter(key, url, eh, pic=None, lang="lt"):
    """(subject, text, html, what Resend gets besides) of one letter: our own words, the link, the unsubscribe link and the picture this server made."""
    w, off = words(lang), unsub_url(eh, lang)
    subject, lines, btn = w["texts"][key]
    blocks = [("p", w["hello"])]
    for x in lines:
        if x != "PIC":
            blocks.append(("p", x))
        elif pic:
            blocks.append(("pic", "snapeyes-art", subject, url))
    blocks += [("btn", btn, url), ("p", w["bye"]), ("small", w["why"], w["stop"], off)]
    text, html = pay.render_mail(blocks, lang, subject)
    extra = {"headers": {"List-Unsubscribe": f"<{off}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}}
    if pic:
        extra["attachments"] = [{"content": base64.b64encode(pic).decode("ascii"), "filename": w["file"], "content_type": "image/jpeg",
                                 "content_id": "snapeyes-art"}]
    return subject, text, html, extra


def _send(rec, n, key, url, pic, send_at=None):
    """One letter to the lead's address, claimed in by/<hash>/ first (one of a kind a day, whatever asks for it twice). "sent" or why not."""
    eh = rec["eh"]
    day = pay.day(send_at)
    claim = f"{TOP}/by/{eh}/{day}-{n}.json"
    if not pay.claim_once(claim):
        return "done"
    res, got = "failed", {}
    try:
        subject, text, html, extra = letter(key, url, eh, pic, lang_of(rec))
        if send_at:
            extra["scheduled_at"] = pay.iso(send_at)
        idem = f"snapeyes-lead-{eh[:16]}-{n}-{day}"
        res = pay.send_mail(rec["email"], subject, text, idem, html, extra=extra, got=got)
        if res == "transient" and L.time_left() > 8.0:
            time.sleep(1.2)                      # the mail service's own rate limit: once more
            res = pay.send_mail(rec["email"], subject, text, idem, html, extra=extra, got=got)
        if res == "failed" and send_at and pic:
            # Resend's documents do not say whether a letter for later may carry a picture (2026-12-02): refused, it goes without one, under a key of its own
            subject, text, html, extra = letter(key, url, eh, lang=lang_of(rec))
            extra["scheduled_at"] = pay.iso(send_at)
            res = pay.send_mail(rec["email"], subject, text, idem + "-np", html, extra=extra, got=got)
    finally:
        pay._mark(claim, "sent" if res == "sent" else "retry" if res in ("transient", "off") else "failed", result=res, lead=rec["id"],
                  mail=got.get("id"), at=int(send_at or time.time()))
    if res == "sent":
        E.record("letter", what=key if key == "later" else "l" + key, _wait=0.5)
    pay.log(f"lead {rec['id']}: letter {key} {res}" + (" (scheduled)" if send_at else ""))
    return res


def _room(log, n):
    """Is there room for one more letter to this address: LETTERS_MAX in all, the reminders once each."""
    return len(log) < LETTERS_MAX and (n in (0, 1) or all(x != n for _d, x in log))


def letter_1(rec, send_at=None, compose=False):
    """Letter 1 of a lead, at most once a day per address. True when it went now (or is scheduled). Never raises: the page does not wait on a mail."""
    try:
        eh = rec["eh"]
        log = sent_log(eh)
        if rec.get("kind") != "result" or any(d == pay.day(send_at) and n == 1 for d, n in log) or not _room(log, 1) or is_off(eh):
            return False
        pic = _picture_1(rec, compose)
        return bool(pic) and _send(rec, 1, "1", back_url(rec, 1), pic, send_at) == "sent"
    except Exception as e:  # noqa
        pay.log(f"lead {rec.get('id')}: letter 1 not sent: {type(e).__name__}")
        return False


def _later(rec):
    try:
        log = sent_log(rec["eh"])
        if any(n == 0 for _d, n in log) or not _room(log, 0):       # one such letter per address in 30 days
            return True
        return _send(rec, 0, "later", again_url(lang_of(rec)), None) == "sent"
    except Exception as e:  # noqa
        pay.log(f"lead {rec['id']}: the later letter not sent: {type(e).__name__}")
        return False


# ----------------------------------------------------------------------------- stopping
def _cancel(eh):
    """Scheduled letters of an address that did not go yet are cancelled at the mail service (the daily job schedules them for the morning)."""
    for r in store.list_folder(f"{TOP}/by/{eh}", limit=200, timeout=6.0):
        if _LOG.fullmatch(r["name"]):
            cur = store.get_json(f"{TOP}/by/{eh}/{r['name']}", timeout=6.0) or {}
            if cur.get("state") == "sent" and isinstance(cur.get("mail"), str) and isinstance(cur.get("at"), (int, float)) and cur["at"] > time.time():
                pay.log(f"lead: scheduled letter cancelled: {pay.cancel_mail(cur['mail'])}")


def on_paid(email):
    """pay.record_paid: this address paid for an order: the reminders stop. Never raises."""
    try:
        if not isinstance(email, str) or not email or not on():
            return
        eh = mail_hash(email)
        store.put(f"{TOP}/paid/{eh}.json", store.json_bytes({"t": int(time.time())}), "application/json", upsert=True, timeout=5.0, retry=False)
        _cancel(eh)
    except Exception as e:  # noqa: a payment never fails for it
        pay.log(f"lead: paid mark not stored: {type(e).__name__}")


def unsubscribe(token):
    """True when the token is one this server made: the address's hash goes on the list no letter passes."""
    m = re.fullmatch(r"([0-9a-f]{32})\.([0-9a-f]{32})", token) if isinstance(token, str) else None
    if not m or not hmac.compare_digest(unsub_token(m.group(1)), token):
        return False
    store.put(f"{TOP}/off/{m.group(1)}.json", store.json_bytes({"t": int(time.time())}), "application/json", upsert=True, timeout=8.0)
    try:
        _cancel(m.group(1))
    except Exception as e:  # noqa: the mark stands
        pay.log(f"lead: scheduled letters not cancelled: {type(e).__name__}")
    return True


PAGE = ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex"><meta name="referrer" content="no-referrer"><title>SnapEyes</title></head>'
        '<body style="margin:0;padding:48px 20px;background:#07090e;color:#f0f3fa;font-family:Arial,Helvetica,sans-serif;font-size:17px;line-height:1.5;'
        'text-align:center"><p>%s</p><p><a href="/?lang=%s" style="color:#e0c068">snapeyes.com</a></p></body></html>')


def serve_unsub(req, token):
    """GET or POST /api/checkout?unsub=<token> (a person's click, or a mail program's one-click button: RFC 8058 posts a form with no Origin, so this does not
    go through iris.run's gates; nothing but this one mark can be made here)."""
    pay.start_clock()
    if getattr(req, "command", "") == "POST":
        store._drain(req)
    lang = (parse_qs(urlsplit(getattr(req, "path", "") or "").query).get("lang") or [""])[0]      # the letter's own link says it (unsub_url)
    lang = lang if lang in LANGS else "lt"
    w = words(lang)
    try:
        ok = store.configured() and unsubscribe(token)
        code, say = (200, w["unsub_ok"]) if ok else (400, w["unsub_bad"])
    except Exception as e:  # noqa
        pay.log(f"lead: unsubscribe failed: {type(e).__name__}")
        code, say = 503, w["unsub_failed"]
    data = (PAGE % (lang, say, lang)).encode("utf-8")
    req.send_response(code)
    for k, v in (("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(data))), ("Cache-Control", "no-store"),
                 ("X-Robots-Tag", "noindex"), ("Referrer-Policy", "no-referrer"), ("X-Content-Type-Options", "nosniff")):
        req.send_header(k, v)
    req.end_headers()
    req.wfile.write(data)


# ----------------------------------------------------------------------------- the daily job
def send_time(now):
    """When a letter of a run at `now` goes: 09:00 UTC of the day; at once (None) in the hours after it until 18:00; else the next morning."""
    nine = (int(now) // 86400) * 86400 + SEND_HOUR * 3600
    if now < nine - 120:
        return nine
    return None if now < nine + 9 * 3600 else nine + 86400


def due(log, at):
    """Which reminder (2, 3, 4) an address with this log gets at the moment `at`, or None: one letter a day, each once. 2 the day after letter 1 (up to three
    days late), 3 from the third day (up to five days late), 4 once in the days before Christmas, which goes before the other two."""
    ones = [d for d, n in log if n == 1]
    if not ones or any(_days_since(d, at) <= 0 for d, _n in log):
        return None
    since = _days_since(ones[-1], at)
    if XMAS[0] <= at <= XMAS[1] and _room(log, 4):
        return 4
    if 1 <= since <= 4 and _room(log, 2):
        return 2
    if 3 <= since <= 8 and _room(log, 3):
        return 3
    return None


def _remind(rec, n, at, until):
    pic, key = _picture_1(rec), str(n)
    if pic is None:
        return "no_picture"
    if n == 2:
        key = "2b"
        path = f"{TOP}/{rec['id']}/art2.jpg"
        second = store.get(path, max_bytes=2 << 20, timeout=8.0)
        if not second and rec.get("style") and min(until - time.time(), L.time_left()) > COMPOSE_LEFT:      # the style of letter 1 is known, so this one is another
            got = _compose(_eyes(rec), lang_of(rec), skip=rec["style"])
            if got:
                second = _small(got[0])
                store.put(path, second, "image/jpeg", upsert=True, timeout=10.0)
        if second:
            pic, key = second, "2"
    return _send(rec, n, key, back_url(rec, n), pic, at)


def daily(yes=True, stop_left=10.0, say=None, max_seconds=DAILY_SECONDS, now=None):
    """The daily clean-up's step: first the deletions (purge), then the letters that are due. Never raises. {leads, deleted, letters, more}."""
    say = say or (lambda m: None)
    res = {"leads": 0, "deleted": 0, "letters": 0, "more": False}
    try:
        if not store.configured():
            return dict(res, skipped="storage_not_configured")
        t0 = time.time()
        now = t0 if now is None else now
        res.update(purge(yes, stop_left, now))
        if res["deleted"]:
            say(f"clean-up: {res['deleted']} lead(s) older than {KEEP_DAYS} days {'deleted' if yes else 'would be deleted'}")
        if not on() or res["more"]:
            return res
        until = t0 + max_seconds
        at = send_time(now)
        newest = {}
        for lid in [r["name"] for r in store.list_all(TOP) if r["folder"] and ID_RE.fullmatch(r["name"])]:
            if L.time_left() < stop_left or time.time() > until:
                res["more"] = True
                return res
            rec = _load(lid)
            if rec and rec.get("kind") == "result" and (rec.get("eyes") or 0) > 0 and isinstance(rec.get("eh"), str) and _HASH.fullmatch(rec["eh"]):
                if rec["eh"] not in newest or rec["created"] > newest[rec["eh"]]["created"]:
                    newest[rec["eh"]] = rec
        for eh, rec in newest.items():
            if L.time_left() < stop_left or time.time() > until:
                res["more"] = True
                break
            res["leads"] += 1
            try:
                log, off, paid = pay.parallel([lambda: sent_log(eh), lambda: is_off(eh), lambda: has_paid(eh)])
                if off or paid:
                    continue
                if not any(n == 1 and d >= pay.day(rec["created"]) for d, n in log) and 3600 < now - rec["created"] < 3 * 86400:
                    # the tab was closed before the artwork was reported: letter 1 now
                    if not yes:
                        say(f"would send letter 1 of lead {rec['id']}")
                    elif letter_1(rec, at, compose=min(until - time.time(), L.time_left()) > COMPOSE_LEFT):
                        res["letters"] += 1
                    continue
                n = due(log, at or now)
                if n is None:
                    continue
                if not yes:
                    say(f"would send letter {n} of lead {rec['id']}")
                elif _remind(rec, n, at, until) == "sent":
                    res["letters"] += 1
            except Exception as e:  # noqa: one lead never stops the others
                pay.log(f"lead {rec.get('id')}: {type(e).__name__}")
    except Exception as e:  # noqa: the clean-up goes on without this step
        res["error"] = type(e).__name__
    return res


def purge(yes=True, stop_left=10.0, now=None):
    """Delete the leads made KEEP_DAYS days ago or earlier with everything in them, the letters' log with them, the paid marks after PAID_DAYS and the day caps
    after two days; then sum what is left (the area cap). An unsubscribed address's hash stays: it is what keeps the promise."""
    now = time.time() if now is None else now
    res = {"deleted": 0, "more": False}
    total = 0
    cut = pay.day(now - KEEP_DAYS * 86400)
    for r in store.list_all(TOP):
        if not r["folder"] or not ID_RE.fullmatch(r["name"]):
            continue
        if L.time_left() < stop_left:
            return dict(res, more=True)
        folder = f"{TOP}/{r['name']}"
        rows = [f for f in store.list_all(folder) if not f["folder"]]
        gone = r["name"][:6] < cut
        if r["name"][:6] == cut:                      # made 30 days ago today: by its own time
            rec = _load(r["name"])
            gone = rec is None or now - rec["created"] >= KEEP_DAYS * 86400
        if gone:
            if yes and rows:
                store.delete_many([f"{folder}/{f['name']}" for f in rows])
            res["deleted"] += 1
        else:
            total += sum(f["size"] for f in rows if isinstance(f.get("size"), int))
    for r in store.list_all(f"{TOP}/by"):
        if r["folder"] and L.time_left() > stop_left:
            old = [f["name"] for f in store.list_all(f"{TOP}/by/{r['name']}") if _LOG.fullmatch(f["name"]) and f["name"][:6] < cut]
            if yes and old:
                store.delete_many([f"{TOP}/by/{r['name']}/{n}" for n in old])
    for r in store.list_all(f"{TOP}/cap"):
        if r["folder"] and r["name"] < pay.day(now - 86400) and L.time_left() > stop_left:
            names = [f"{TOP}/cap/{r['name']}/{f['name']}" for f in store.list_all(f"{TOP}/cap/{r['name']}")]
            if yes and names:
                store.delete_many(names)
    for r in store.list_all(f"{TOP}/paid"):
        if not r["folder"] and L.time_left() > stop_left:
            t = (store.get_json(f"{TOP}/paid/{r['name']}", timeout=6.0) or {}).get("t")
            if yes and isinstance(t, (int, float)) and now - t > PAID_DAYS * 86400:
                store.delete(f"{TOP}/paid/{r['name']}", timeout=6.0)
    if yes:
        store.put(f"{TOP}/_area.json", store.json_bytes({"bytes": int(total), "t": int(now)}), "application/json", upsert=True, timeout=6.0)
    return res
