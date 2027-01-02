# -*- coding: utf-8 -*-
"""The e-mail before the result on the Lithuanian and the French /try and its letters (the owner's decisions of 2026-12-02 and 2026-12-31, api/_lib/lead.py).
Suite v3lead.

  1. the switch and the gates: health "leads"; off by SNAPEYES_LEADS, without the mail key, without the daily clean-up; a foreign Origin and a form post are
     refused as on every route; another language, the US market, a robot: nothing stored, nothing sent
  2. giving the e-mail: the address rule, what is stored (no IP, no user agent, only the secret's hash), the limits per connection and day
  3. the eyes and letter 1: only a seal this server made is taken, the sample eye never; the picture is the kept preview that compose marked plain and of these
     eyes; nothing a page sent (a crop, names on the artwork, an unsealed picture, extra fields) reaches a letter; the headers, the link, once a day
  4. the way back: the secret, a wrong one, another lead's upload token; fresh seals open when the old one has expired, for this route alone (SEAL_TTL stands);
     the eye can be ordered and paid for; deleted or older than 30 days: closed
  5. the later letter: once per address
  6. the daily job: the days of letters 2, 3 and 4 (Christmas), 09:00 UTC, the second style, the cap of four, the newest lead, the letter 1 a closed tab missed,
     the purchase stops, the unsubscribe stops (GET, one-click POST, a wrong token), scheduled letters are cancelled
  7. 30 days: the lead and its pictures go, the unsubscribed hash stays; the clean-up's run calls it
  8. the French page: its letters, links, watermark language and unsubscribe page are French, whole and with nothing Lithuanian in them

No network (Stripe and Resend are the harness's stub), no image model, a painted iris. Run by suites/run_main.sh as v3lead, in the real world.
    python test_lead.py   prints PASS/FAIL per check, "N of M passed"; exits 1 on any failure"""
import atexit
import base64
import calendar
import hashlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import time
from urllib.parse import parse_qs, urlsplit

REPO = os.environ.get("SNAPEYES_REPO") or sys.exit("SNAPEYES_REPO is not set: run suites/run_main.sh")
HERE = os.path.dirname(os.path.abspath(__file__))
API = os.path.join(REPO, "api")
SP = os.environ.get("SNAPEYES_SP") or ""
HARNESS = next((d for d in (os.path.join(SP, "wave-pv", "tests") if SP else "", os.path.join(REPO, "suites", "tree", "wave-pv", "tests"))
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
TMP = tempfile.mkdtemp(prefix="snapeyes_v3lead_")
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
os.environ["PYTHONIOENCODING"] = "utf-8"
sys.path.insert(0, HARNESS)
sys.path.insert(0, HERE)
import harness as H  # noqa: E402

# ---------------------------------------------------------------------------------------------------- the mail service's cancel
CANCELLED = []
_POST = H.StubHandler.do_POST


def _post(self):
    path = urlsplit(self.path).path
    if path.startswith("/emails/") and path.endswith("/cancel"):
        CANCELLED.append(path.split("/")[2])
        return self._send(200, {"id": path.split("/")[2]})
    return _POST(self)


H.StubHandler.do_POST = _post
STORE = os.path.join(TMP, "store")
stub = H.start_stub()
H.setup_env(STORE, stub.server_address[1])
CRON = "lead-cron-secret-for-tests-0123456789abcdef"
os.environ["CRON_SECRET"] = CRON
os.environ["STYLE_PLATE_CACHE"] = os.path.join(TMP, "cache")
sys.path.insert(0, API)
import requests  # noqa: E402
from PIL import Image  # noqa: E402
import synth_iris as SI  # noqa: E402
from _lib import catalogue as CT  # noqa: E402
from _lib import events as E  # noqa: E402
from _lib import iris as L  # noqa: E402
from _lib import keep as KP  # noqa: E402
from _lib import lead as LD  # noqa: E402
from _lib import ops, pay, store  # noqa: E402
from _lib import preview as P  # noqa: E402
from _lib.styles import eye as EYE  # noqa: E402

spec_c = importlib.util.spec_from_file_location("compose", os.path.join(API, "compose.py"))
CMP = importlib.util.module_from_spec(spec_c)
sys.modules["compose"] = CMP             # the daily job imports api/compose.py by this name
spec_c.loader.exec_module(CMP)
H.MODS["compose"] = CMP
api = H.start_api()
BASE = f"http://127.0.0.1:{api.server_address[1]}"
E.WAIT = 10.0
KP.WAIT = 10.0
PACK = json.load(open(os.path.join(REPO, "dist", "legal", "order-mail.json"), encoding="utf-8"))
H.Fake.legal = dict(PACK, making_start="after_confirmation")
pay._LEGAL.update(pack=None, t=0.0, failed=0.0)
NAMES = ["blue_round", "green_round"]
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
IP = ["203.0.113.10"]
DASH = [chr(c) for c in (0x2012, 0x2013, 0x2014, 0x2015)]


def new_ip():
    """Another connection: its limits are its own."""
    IP[0] = f"203.0.113.{int(IP[0].rsplit('.', 1)[1]) + 1}"


def post(path, body, **headers):
    h = {"Content-Type": "application/json", "User-Agent": UA, "X-Real-IP": IP[0], "X-Vercel-Ip-Country": "LT"}
    h.update(headers)
    r = requests.post(BASE + path, data=json.dumps(body), headers=h, timeout=300)
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, {"raw": r.text[:200]}


def call(lead, lang="lt", market="lt", **headers):
    return post("/api/checkout", {"lead": lead, "lang": lang, "market": market, "camp": "utm_source=fb&utm_campaign=kaledos"}, **headers)


def files(top="leads"):
    out = []
    for d, _s, fs in os.walk(os.path.join(STORE, *top.split("/"))):
        out += [os.path.relpath(os.path.join(d, f), STORE).replace(os.sep, "/") for f in fs]
    return sorted(out)


def rj(path):
    try:
        with open(os.path.join(STORE, *path.split("/")), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def wj(path, obj):
    with open(os.path.join(STORE, *path.split("/")), "w", encoding="utf-8") as f:
        json.dump(obj, f)


def rec_of(lid):
    return rj(f"leads/{lid}/lead.json")


def letters(email=None):
    return [m for m in H.Fake.emails if "List-Unsubscribe" in (m[0].get("headers") or {}) and (email is None or m[0]["to"] == [email])]


def rewind(lid, days):
    """Make a lead and the letters of its address `days` older (its folder is named by the day it was made)."""
    rec = rec_of(lid)
    rec["created"] -= int(days * 86400)
    nid = pay.day(rec["created"]) + lid[6:]
    os.rename(os.path.join(STORE, "leads", lid), os.path.join(STORE, "leads", nid))
    rec["id"] = nid
    rec["key_sha"] = LD._sha(LD.secret_of(rec))
    wj(f"leads/{nid}/lead.json", rec)
    by = os.path.join(STORE, "leads", "by", rec["eh"])
    if os.path.isdir(by):
        for n in os.listdir(by):
            m = LD._LOG.fullmatch(n)
            t = calendar.timegm(time.strptime("20" + m.group(1), "%Y%m%d")) - int(days * 86400)
            os.rename(os.path.join(by, n), os.path.join(by, pay.day(t) + n[6:]))
    return nid


_EYES = {}


def sealed_eye(name="blue_round"):
    """(sealed, clean bytes) of a painted iris as /api/enhance hands one out."""
    if name not in _EYES:
        jpeg = SI.jpeg_bytes(name)
        prof = EYE.profile_of_bytes(jpeg, pad=1.12, rules=("lid", "fill"))
        _EYES[name] = (P.protect(Image.open(io.BytesIO(jpeg)).convert("RGB"), jpeg, profile=prof)["sealed"], jpeg)
    return _EYES[name]


CROP = H.jpeg_b64(512, 7)


def start(email, visit="lzlead-0a1b2c3d", kind="result", **kw):
    return call({"do": "start", "kind": kind, "email": email, "visit": visit}, **kw)


def with_eye(email, visit="lzlead-0a1b2c3d", eye="blue_round"):
    c, j = start(email, visit)
    assert c == 200 and j.get("id"), (c, j)
    c2, j2 = call({"do": "eye", "id": j["id"], "t": j["t"], "eye": 1, "sealed": sealed_eye(eye)[0], "crop": CROP, "pad": 1.12})
    assert c2 == 200 and j2.get("stored"), (c2, j2)
    return j["id"], j["t"]


def daily(now=None):
    return LD.daily(True, -1.0, None, 1e9, now)


# ============================================================================================ 1
section("1. the switch and the gates")
hc = requests.get(BASE + "/api/health", timeout=60).json()
check("health says leads true where storage, the mail key and the daily clean-up are there", hc.get("leads") is True, hc.get("leads"))
offs = []
for name, val in (("SNAPEYES_LEADS", "off"), ("SNAPEYES_LEADS", "0"), ("SNAPEYES_LEADS", "FALSE"), ("SNAPEYES_LEADS", "no"), ("RESEND_API_KEY", ""), ("CRON_SECRET", "")):
    old = os.environ.get(name)
    os.environ[name] = val
    offs.append((LD.on(), start("isjungta@example.com")[1].get("on")))
    if old is None:
        os.environ.pop(name)
    else:
        os.environ[name] = old
check("the kill switch (off, 0, false, no), no mail key, no CRON_SECRET: off, the page is told on: false, nothing is stored and nothing sent",
      all(o == (False, False) for o in offs) and files() == [] and not H.Fake.emails, (offs, files()))
c_or = call({"do": "start", "kind": "result", "email": "a@example.com"}, Origin="https://evil.example")
c_ct = requests.post(BASE + "/api/checkout", data="lead=1", headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=60).status_code
check("a foreign Origin is 403 and a form post 415, as on every route", c_or[0] == 403 and c_ct == 415, (c_or, c_ct))
others = [start("kitas@example.com", lang=x) for x in ("en", "de", "hr", "fi")] + [start("kitas@example.com", market="us"),
          start("kitas@example.com", **{"X-Vercel-Ip-Country": "US"}), start("kitas@example.com", **{"User-Agent": "curl/8.0 something long enough"})]
check("every other language, the US market, a visitor in the US and a robot: answered, nothing stored, nothing sent",
      all(c == 200 and j.get("on") is False for c, j in others) and files() == [] and not H.Fake.emails, others)

# ============================================================================================ 2
section("2. giving the e-mail")
bad = [start(e) for e in ("", "ne pastas", "a@b", "a@b.lt\nBcc: x@y.lt", "a@b.lt, c@d.lt", "x" * 250 + "@b.lt", None, {"a": 1})]
check("an address that is not one is a 400 bad_email with a plain Lithuanian sentence, and nothing is stored", all(c == 400 and j.get("reason") == "bad_email"
      and j.get("error") == "Patikrinkite el. pašto adresą." for c, j in bad) and files() == [], bad)
c1, j1 = start("  Ona.Petraite@Example.com ")
r1 = rec_of(j1.get("id")) or {}
check("an address is trimmed and kept as typed: the lead's record holds the e-mail, the language, the market, the campaign codes, the visit, the kind and the time",
      c1 == 200 and r1.get("email") == "Ona.Petraite@Example.com" and r1.get("lang") == "lt" and r1.get("market") == "lt" and r1.get("visit") == "lzlead-0a1b2c3d"
      and r1.get("kind") == "result" and r1["ctx"].get("src") == "fb" and r1["ctx"].get("cmp") == "kaledos" and r1["ctx"].get("cc") == "lt", r1)
blob = json.dumps(r1)
check("... no IP address, no user agent, and of the link's secret only a hash; the page gets an upload token that is not the secret",
      IP[0] not in blob and "Mozilla" not in blob and LD.secret_of(r1) not in blob and r1["key_sha"] == LD._sha(LD.secret_of(r1)) and j1["t"] != LD.secret_of(r1), blob)
check("the same address in other letters is the same address", LD.mail_hash("ONA.petraite@example.COM") == r1["eh"])
check("giving the e-mail alone sends nothing", not H.Fake.emails)
new_ip()
got = [start(f"kiek{i}@example.com")[0] for i in range(LD.CLIENT_MAX + 2)]
check("a connection is held back after CLIENT_MAX starts in ten minutes (429)", got == [200] * LD.CLIENT_MAX + [429] * 2, got)
new_ip()
LD._CLIENTS.clear()
got = []
for i in range(LD.TAG_DAY_MAX + 1):
    LD._CLIENTS.clear()                  # another instance, or ten minutes later: the day's count is in storage
    got.append(start(f"diena{i}@example.com")[0])
check("... and after TAG_DAY_MAX starts in a day, counted in storage by a keyed hash of the connection that is not its address", got == [200] * LD.TAG_DAY_MAX + [429]
      and not any(IP[0] in f for f in files()), got)
# 2027-01-02: a device of the owner (previewcap.mint_own) is not counted and not held back, on the very connection that has just used up its day
n_cap = len(files(f"leads/cap/{pay.day()}"))
got = [post("/api/checkout", {"lead": {"do": "start", "kind": "result", "email": f"savas{i}@example.com"}, "lang": "lt", "market": "lt"}, **{"X-Snapeyes-Own": v})[0]
       for i, v in enumerate([LD.previewcap.mint_own(), LD.previewcap.mint_own(), L.mint_ticket("work"), ""])]
check("the owner's own device still gives its address there, and leaves no mark in the day's count; another ticket, or none, does not (429)",
      got == [200, 200, 429, 429] and len(files(f"leads/cap/{pay.day()}")) == n_cap, got)
new_ip()
LD._CLIENTS.clear()
real_max, LD.DAY_MAX = LD.DAY_MAX, len(files(f"leads/cap/{pay.day()}"))
c_cap = start("pilna@example.com")
LD.DAY_MAX = real_max
check("the whole site's ceiling of a day holds", c_cap[0] == 429, c_cap)

# ============================================================================================ 3
section("3. the eyes and letter 1")
new_ip()
LD._CLIENTS.clear()
VISIT = "lzvisit-a1b2c3d4"
SEALED, CLEAN = sealed_eye()
c, j = start("ruta@example.com", VISIT)
lid, tok = j["id"], j["t"]
sizes = P.protect(Image.open(io.BytesIO(CLEAN)), CLEAN)["sealed_sizes"]
forged = base64.b64encode(os.urandom(4000)).decode()
sample = open(os.path.join(REPO, "public", "assets", "sample_eye_blue_restored.jpg"), "rb").read()
bad_eye = [call(dict({"do": "eye", "id": lid, "t": tok, "eye": 1, "sealed": SEALED, "crop": CROP, "pad": 1.12}, **x))
           for x in ({"t": "0" * 32}, {"t": LD.secret_of(rec_of(lid))}, {"id": "261202-" + "0" * 16}, {"sealed": forged}, {"sealed": sizes["768"]}, {"sealed": P.seal(sample)},
                     {"sealed": H.jpeg_b64(512, 3)}, {"crop": "ne paveikslas"}, {"crop": base64.b64encode(b"<svg/>").decode()}, {"eye": 9}, {"eye": True})]
check("only this page's own token adds an eye (403), only a seal of an order preview this server made is taken (not a forged one, a smaller copy, a plain picture, the sample eye), and "
      "only a picture as its crop", [x[0] for x in bad_eye] == [403] * 3 + [400] * 8 and files(f"leads/{lid}") == [f"leads/{lid}/lead.json"], bad_eye)
c, j = call({"do": "eye", "id": lid, "t": tok, "eye": 1, "sealed": SEALED, "crop": CROP, "pad": 1.12})
check("a good eye is stored: the seal, the crop and a record of their hashes", c == 200 and j["stored"] is True
      and files(f"leads/{lid}") == [f"leads/{lid}/{n}" for n in ("crop_1.jpg", "eye_1.json", "lead.json", "seal_1.bin")] and rec_of(lid)["eyes"] == 1, (c, j, files(f"leads/{lid}")))
tiles = post("/api/compose", {"sealed": [SEALED], "lang": "lt", "visit": VISIT, "styles": []})[1]["tiles"]
style = next(t["id"] for t in tiles if t["available"])
EVIL = "PIRK CIA"
worded = post("/api/compose", {"sealed": [SEALED], "style": style, "lang": "lt", "visit": VISIT, "names": [EVIL]})
plain_img = post("/api/compose", {"irises": [H.jpeg_b64(512, 9)], "style": style, "lang": "lt", "visit": VISIT})
other_eye = post("/api/compose", {"sealed": [sealed_eye(NAMES[1])[0]], "style": style, "lang": "lt", "visit": VISIT})
docs = [rj(f) for f in files("kept") if f.endswith(".json") and "-compose-" in f]
check("compose notes of each kept preview whether it is plain (sealed eyes and no words of the visitor's) and of which eyes: a name on it, or a picture that was not sealed, is not plain",
      worded[0] == 200 and plain_img[0] == 200 and other_eye[0] == 200 and [d.get("plain") for d in docs].count(False) == 2, [(d.get("plain"), d.get("eids")) for d in docs])
before = len(H.Fake.emails)
good = post("/api/compose", {"sealed": [SEALED], "style": style, "lang": "lt", "visit": VISIT})
c, j = call({"do": "art", "id": lid, "t": tok, "eyes": 1, "style": style, "layout": "single", "text": EVIL, "image": CROP, "subject": EVIL, "html": f"<b>{EVIL}</b>"})
m, idem = H.Fake.emails[-1]
pic = base64.b64decode(m["attachments"][0]["content"]) if m.get("attachments") else b""
want = LD._small(base64.b64decode(good[1]["image"]))
check("letter 1 goes once the artwork is on screen: one mail, to the address, from SnapEyes, the subject and the words of ours", c == 200 and j["sent"] is True and len(H.Fake.emails) == before + 1
      and m["to"] == ["ruta@example.com"] and m["from"] == pay.mail_from() and m["subject"] == "Jūsų akies paveikslas" and m["reply_to"] == pay.CONTACT, (c, j, m["subject"]))
check("... with the visitor's own watermarked preview as a small inline picture: the very one compose drew of these eyes without words, never the crop and not the one with a name",
      pic == want and pic != LD._small(base64.b64decode(worded[1]["image"])) and pic != base64.b64decode(CROP) and m["attachments"][0]["content_id"] == "snapeyes-art"
      and 'src="cid:snapeyes-art"' in m["html"] and max(Image.open(io.BytesIO(pic)).size) <= LD.PIC_SIDE and len(m["attachments"]) == 1, (len(pic), len(want)))
check("... nothing the page sent is in it: no text, no subject, no HTML, no name", EVIL not in json.dumps(m, ensure_ascii=False) and CROP[:200] not in json.dumps(m), "")
R1 = rec_of(lid)
link = f"https://snapeyes.com/try?lang=lt&r={lid}.{LD.secret_of(R1)}&utm_source=email&utm_medium=letter&utm_campaign=lead&utm_content=1"
check("... the link in the text and in the HTML, with the campaign the counter sees", link in m["text"] and link.replace("&", "&amp;") in m["html"], m["text"])
off_link = LD.unsub_url(R1["eh"])
check("... one-click unsubscribe: the headers and a link in the text and the HTML", m["headers"] == {"List-Unsubscribe": f"<{off_link}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
      and off_link in m["text"] and off_link in m["html"], m["headers"])
check("... the style and the arrangement are kept for the way back", R1["style"] == style and R1["layout"] == "single", R1)
c, j = call({"do": "art", "id": lid, "t": tok, "eyes": 1, "style": style, "layout": "single"})
n2 = len(letters("ruta@example.com"))
lid_b, tok_b = with_eye("Ruta@example.com", "lzvisit-again000")
c2, j2 = call({"do": "art", "id": lid_b, "t": tok_b, "eyes": 1, "style": style, "layout": "single"})
check("letter 1 goes once a day per address: not for a second call, and not for a new visit with the same address in other letters", j["sent"] is False and j2["sent"] is False
      and len(letters("ruta@example.com")) == n2 == 1, (j, j2, n2))
new_ip()
lid_k, tok_k = with_eye("bekopijos@example.com", "lzvisit-nokept00")
c, j = call({"do": "art", "id": lid_k, "t": tok_k, "eyes": 1, "style": style, "layout": "single"})
mk = letters("bekopijos@example.com")[-1][0]
buf = io.BytesIO()
P.display_image(Image.open(io.BytesIO(CLEAN)), "lt", 1.12).save(buf, "JPEG", quality=85)
check("no kept preview of this visit: the picture is the watermarked display copy the server draws from the stored seal", j["sent"] is True
      and base64.b64decode(mk["attachments"][0]["content"]) == LD._small(buf.getvalue()), j)
noeye = start("beakies@example.com", "lzvisit-noeye000")[1]
c, j = call({"do": "art", "id": noeye["id"], "t": noeye["t"], "eyes": 1, "style": style, "layout": "single"})
check("no eye stored: no letter", c == 200 and j["sent"] is False and not letters("beakies@example.com"), j)
H.Fake.fail_mail.extend([503, 503])
lid_f, tok_f = with_eye("uzimta@example.com", "lzvisit-busy0000")
c, j = call({"do": "art", "id": lid_f, "t": tok_f, "eyes": 1, "style": style, "layout": "single"})
H.Fake.fail_mail.clear()
c2, j2 = call({"do": "art", "id": lid_f, "t": tok_f, "eyes": 1, "style": style, "layout": "single"})
check("a mail service that does not answer never fails the page (200), and the letter is free to go at the next call", c == 200 and j["sent"] is False and j2["sent"] is True, (c, j, j2))
words = json.dumps([LD.WORDS, LD.PAGE], ensure_ascii=False)
check("the letters hold no dash, no price, no discount, no refund, and are signed SnapEyes", not any(d in words for d in DASH) and not any(x in words.lower() for x in ("€", " eur", "nuolaid", "grąžin", "gatav", "réduction", "rembours", "prix"))
      and LD.WORDS["lt"]["bye"] == "Šiltai,\nSnapEyes" and LD.WORDS["fr"]["bye"].endswith(",\nSnapEyes"), words)

# ============================================================================================ 4
section("4. the way back by the link")
new_ip()
LD._CLIENTS.clear()
s = LD.secret_of(R1)
no = [call({"do": "open", "id": lid, "s": x}) for x in ("0" * 32, "", None, s[:-1], tok, LD.unsub_token(R1["eh"]), [s])] + [call({"do": "open", "id": x, "s": s}) for x in (lid_b, "../orders", None)]
check("a wrong secret, the upload token, the unsubscribe token, another lead's number: 403 bad_link, always the same answer", all(c == 403 and j.get("reason") == "bad_link" and "email" not in j for c, j in no), no)
c, j = call({"do": "open", "id": lid, "s": s, "eye": 1})
check("the right one opens the eye: the watermarked copy, the seals, the crop as it was sent, the style and the arrangement; no e-mail, no clean picture",
      c == 200 and j["eyes"] == 1 and j["style"] == style and j["layout"] == "single" and j["crop"] == base64.b64encode(base64.b64decode(CROP)).decode()
      and P.is_display_b64(j["image"]) and P.unseal(j["sealed"]) == CLEAN and set(j["sealed_sizes"]) == {"768", "560"} and "email" not in j
      and base64.b64encode(CLEAN).decode()[:400] not in json.dumps(j), (c, sorted(j)))
old = P.seal(CLEAN, now=time.time() - 25 * 86400, eye_id=P.eye_id_of(CLEAN), profile=EYE.profile_of_bytes(CLEAN, pad=1.12, rules=("lid", "fill")))
raw = base64.b64decode(old)
with open(os.path.join(STORE, "leads", lid, "seal_1.bin"), "wb") as f:
    f.write(raw)
er = rj(f"leads/{lid}/eye_1.json")
wj(f"leads/{lid}/eye_1.json", dict(er, at=int(time.time() - 25 * 86400), seal_sha=hashlib.sha256(raw).hexdigest()))
try:
    P.unseal(old)
    expired = False
except P.SealExpired:
    expired = True
c, j = call({"do": "open", "id": lid, "s": s, "eye": 1})
cmp_old = post("/api/compose", {"sealed": [old], "lang": "lt", "styles": []})
dr_old = post("/api/order", {"action": "draft", "eye": 1, "crop": CROP, "pad": 1.12, "ticket": "", "lang": "lt", "ref": "e1", "sealed": old})
check("25 days later the stored seal has expired for everybody (compose 400, a draft 410, SEAL_TTL is still 48 hours) and the link opens the eye with fresh seals",
      expired and P.SEAL_TTL == 48 * 3600 and cmp_old[0] == 400 and dr_old[0] == 410 and c == 200 and P.unseal(j["sealed"]) == CLEAN, (expired, cmp_old[0], dr_old[0], c))
prof = P.unseal_full(j["sealed"])[1]
check("... the fresh seal carries the eye's id and its sealed profile, so the styles and the gate are the same", prof["eye_id"] == P.eye_id_of(CLEAN) and prof["profile"] is not None, prof)
# the order of a visitor who came back: the owner's tick makes Clean Iris live, the fresh seal is the proof and there is no work ticket (src/try/lead.ts eyeOf: ticket '')
WHO = {"kind": "admin-v1", "exp": int(time.time()) + 3600}
ops.ACTIONS["styles_override"]({"style": "solo.clean", "eyes": 1, "tick": {"L1": True}, "evidence": {"L0": {"mean": 4.02, "min_axis": 3.84, "by": "Art Director"}}}, WHO)
ops.ACTIONS["styles_override"]({"style": "solo.clean", "eyes": 1, "stage": "live", "confirm": True}, WHO)
c_s, shown = post("/api/compose", {"sealed": [j["sealed"]], "style": "solo.clean", "lang": "lt"})
c_d, d = post("/api/order", {"action": "draft", "eye": 1, "crop": j["crop"], "pad": j["pad"], "ticket": "", "lang": "lt", "ref": "e1", "sealed": j["sealed"]})
c_c, co = post("/api/checkout", {"order": d.get("order"), "k": d.get("k"), "eyes": 1, "style": "solo.clean", "names": "", "title": "", "lang": "lt", "market": "lt",
                                 "plan8": shown.get("plan8"), "plan8_core": shown.get("plan8_core")})
check("the artwork is previewed again from the fresh seal, its eye uploaded as a draft without a work ticket, and Stripe's page opens for the plan on screen",
      c_s == 200 and c_d == 200 and c_c == 200 and co.get("url", "").startswith("https://"), (c_s, c_d, d, c_c, co))
er_o = rj(f"orders/{d.get('order')}/draft/eye_1.json") or {}
check("... the order holds the very restoration and the very crop of the visit", er_o.get("eye_id") == P.eye_id_of(CLEAN) and er_o.get("crop", {}).get("sha256") == hashlib.sha256(base64.b64decode(CROP)).hexdigest(), er_o)
gone = rewind(lid, 30.2)
s_gone = LD.secret_of(rec_of(gone))
c, j = call({"do": "open", "id": gone, "s": s_gone})
check("past 30 days the link is closed, before the clean-up has come round to it too", c == 403, (c, j))
os.environ["SNAPEYES_LEADS"] = "off"
c_off = call({"do": "open", "id": lid_k, "s": LD.secret_of(rec_of(lid_k))})
os.environ.pop("SNAPEYES_LEADS")
check("with the kill switch off the link opens nothing", c_off[1].get("on") is False and "image" not in c_off[1], c_off)

# ============================================================================================ 5
section("5. the later letter")
new_ip()
LD._CLIENTS.clear()
n0 = len(H.Fake.emails)
c, j = start("veliau@example.com", kind="later")
ml = H.Fake.emails[-1][0]
check("a refused photo: one letter at once with the link and the three tips, no picture", c == 200 and j.get("sent") is True and len(H.Fake.emails) == n0 + 1
      and ml["subject"] == "Nufotografuokite akį dar kartą" and "Įjungta telefono lemputė" in ml["text"] and "10-15 cm" in ml["text"] and "nejuda" in ml["text"]
      and "https://snapeyes.com/try?lang=lt&utm_source=email&utm_medium=letter&utm_campaign=lead&utm_content=later" in ml["text"] and "attachments" not in ml and "&r=" not in ml["text"], (c, j, ml.get("text")))
for _ in range(2):
    LD._CLIENTS.clear()
    start("VELIAU@example.com", kind="later")
check("... once per address, whoever asks again", len(letters("veliau@example.com")) == 1 and len(H.Fake.emails) == n0 + 1)

# ============================================================================================ 6
section("6. the daily job")
new_ip()
LD._CLIENTS.clear()
for d_ in os.listdir(os.path.join(STORE, "leads")):
    if d_ not in ("off", "paid", "cap"):
        shutil.rmtree(os.path.join(STORE, "leads", d_))
H.Fake.emails.clear()
NINE = 9 * 3600
D0 = calendar.timegm((2026, 12, 5, 0, 0, 0))
D1, D2, D3, D5 = (D0 + i * 86400 + 3 * 3600 + 17 * 60 for i in (1, 2, 3, 5))
day = lambda i: pay.day(D0 + i * 86400)
check("the reminders are due the day after letter 1 and from the third day, one letter a day and each once, not after they are late",
      [LD.due([(day(0), 1)], D0 + NINE), LD.due([(day(0), 1)], D1), LD.due([(day(0), 1), (day(1), 2)], D1), LD.due([(day(0), 1), (day(1), 2)], D2),
       LD.due([(day(0), 1), (day(1), 2)], D3), LD.due([(day(0), 1), (day(1), 2), (day(3), 3)], D5), LD.due([(day(0), 1)], D0 + 9 * 86400), LD.due([], D1),
       LD.due([(day(0), 0)], D1)] == [None, 2, None, None, 3, None, None, None, None])
X = lambda d, h=9, mi=0: calendar.timegm((2026, 12, d, h, mi, 0))
one = [(pay.day(X(10)), 1), (pay.day(X(11)), 2), (pay.day(X(13)), 3)]
check("letter 4 goes once, from 19 December to 23 December 23:59 in Vilnius and not a minute after", [LD.due(one, X(18, 21, 59)), LD.due(one, X(18, 22)), LD.due(one, X(19)), LD.due(one, X(23, 21, 59)),
      LD.due(one, X(23, 22)), LD.due(one, X(24)), LD.due(one + [(pay.day(X(19)), 4)], X(21)), LD.due([(pay.day(X(19)), 1)], X(19)), LD.due([(pay.day(X(19)), 1)], X(20))]
      == [None, 4, 4, 4, None, None, None, None, 4])
check("at most four letters to one address in 30 days, whatever they were", LD.due([(pay.day(X(15 + i)), n) for i, n in enumerate((0, 1, 1, 1))], X(20)) is None
      and not LD._room([("261201", 0), ("261202", 1), ("261203", 2), ("261204", 1)], 1))
check("a run at 03:17 UTC hands its letters over for 09:00 UTC of that day, one in the day sends at once, a night one waits for the morning",
      LD.send_time(D1) == D0 + 86400 + NINE and LD.send_time(D0 + 12 * 3600) is None and LD.send_time(D0 + 20 * 3600) == D0 + 86400 + NINE)

IDS = {}
for who in ("ana", "pirko", "atsisake", "uzdare", "nauja"):
    LD._CLIENTS.clear()
    new_ip()
    IDS[who], t_ = with_eye(f"{who}@example.com", f"lzday-{who}000")
    if who != "uzdare":
        call({"do": "art", "id": IDS[who], "t": t_, "eyes": 1, "style": style, "layout": "single"})
check("(letter 1 went to four, the fifth closed the tab)", len(letters()) == 4, [m[0]["to"] for m in letters()])
c_n2 = with_eye("nauja@example.com", "lzday-nauja222", NAMES[1])
IDS["nauja2"] = c_n2[0]
r_n = rec_of(IDS["nauja"])
wj(f"leads/{IDS['nauja']}/lead.json", dict(r_n, created=r_n["created"] - 60))       # the first visit was a minute before
TOMORROW = (int(time.time()) // 86400 + 1) * 86400 + 3 * 3600 + 17 * 60
# the closed tab: the next run, letter 1 for the morning
n0 = len(H.Fake.emails)
real_styles = LD._styles_for
LD._styles_for = lambda metas, skip: ([i for i in CT.previewable_ids(len(metas), False) if i != skip and not CT.is_legacy(i) and i in ("solo.clean", "solo.echo", "solo.splash")],
                                      CT.tile_list(len(metas), CMP._recs(metas), False))
H.Fake.emails.clear()
os.environ["SNAPEYES_LEADS"] = "off"
res_off = daily(TOMORROW)
os.environ.pop("SNAPEYES_LEADS")
check("with the kill switch off the run deletes and sends nothing", not H.Fake.emails and res_off.get("letters") == 0, res_off)
# one of them pays, one unsubscribes, before the run
pay_before = len(CANCELLED)
new_ip()
opened = call({"do": "open", "id": IDS["pirko"], "s": LD.secret_of(rec_of(IDS["pirko"]))})[1]
d = post("/api/order", {"action": "draft", "eye": 1, "crop": opened["crop"], "pad": 1.12, "ticket": "", "lang": "lt", "ref": "e1", "sealed": opened["sealed"]})[1]
co = post("/api/checkout", {"order": d["order"], "k": d["k"], "eyes": 1, "style": "solo.clean", "names": "", "title": "", "lang": "lt", "market": "lt"})[1]
sid = rj(f"orders/{d['order']}/order.json")["checkout"]["session_id"]
bodyh, sig = H.signed_event(H.pay_session(sid, "PIRKO@example.com"))
wh = requests.post(BASE + "/api/stripe_webhook", data=bodyh, headers={"Content-Type": "application/json", "Stripe-Signature": sig}, timeout=180)
eh_p = LD.mail_hash("pirko@example.com")
check("an order paid with that e-mail (Stripe's, in other letters) is marked by the address's hash alone", wh.status_code == 200 and rj(f"orders/{d['order']}/paid.json")["email"] == "PIRKO@example.com"
      and rj(f"leads/paid/{eh_p}.json") is not None and "example" not in open(os.path.join(STORE, "leads", "paid", eh_p + ".json"), encoding="utf-8").read(), (wh.status_code, co))
eh_a = LD.mail_hash("atsisake@example.com")
wrong = [requests.get(BASE + "/api/checkout?unsub=" + t, timeout=60).status_code for t in ("x", eh_a + "." + "0" * 32, LD.secret_of(rec_of(IDS["ana"])), eh_p + "." + LD.unsub_token(eh_a).split(".")[1])]
page = requests.get(BASE + "/api/checkout?unsub=" + LD.unsub_token(eh_a), timeout=60)
check("a wrong unsubscribe token is a 400 and marks nobody; the right one marks the address's hash and answers a tiny page (no store, no index, no referrer) without the address",
      wrong == [400] * 4 and page.status_code == 200 and "text/html" in page.headers["Content-Type"] and "Daugiau laiškų nesiųsime." in page.text and "no-store" in page.headers["Cache-Control"]
      and page.headers["X-Robots-Tag"] == "noindex" and page.headers["Referrer-Policy"] == "no-referrer" and "@example" not in page.text and [f for f in files("leads/off")] == [f"leads/off/{eh_a}.json"],
      (wrong, page.status_code, files("leads/off")))
H.Fake.emails.clear()
res = daily(TOMORROW)
sent = {m[0]["to"][0]: m[0] for m in H.Fake.emails}
at_iso = pay.iso(LD.send_time(TOMORROW))
check("the next day: letter 2 to the two who are left, letter 1 to the one who closed the tab, none to the buyer and none to the unsubscribed", sorted(sent) == ["ana@example.com", "nauja@example.com", "uzdare@example.com"]
      and res["letters"] == 3, (res, sorted(sent)))
check("... all scheduled for 09:00 UTC, with an idempotency key and the unsubscribe headers", all(m.get("scheduled_at") == at_iso and "List-Unsubscribe" in m["headers"] for m in sent.values())
      and len({m[1] for m in H.Fake.emails}) == 3 and all((m[1] or "").startswith("snapeyes-lead-") for m in H.Fake.emails), [m.get("scheduled_at") for m in sent.values()])
a2 = sent["ana@example.com"]
pic2 = base64.b64decode(a2["attachments"][0]["content"])
check("letter 2 shows the same eye in another style, drawn by the server from the stored seal with the watermark", a2["subject"] == LD.WORDS["lt"]["texts"]["2"][0]
      and pic2 != open(os.path.join(STORE, "leads", IDS["ana"], "art1.jpg"), "rb").read() and pic2 == open(os.path.join(STORE, "leads", IDS["ana"], "art2.jpg"), "rb").read()
      and "utm_content=2" in a2["text"], a2["subject"])
check("the closed tab's letter 1 has a picture composed from the seal", sent["uzdare@example.com"]["subject"] == LD.WORDS["lt"]["texts"]["1"][0] and len(sent["uzdare@example.com"]["attachments"]) == 1)
check("two visits with one address: the letter is about the newest one that has an eye", f"r={IDS['nauja2']}." in sent["nauja@example.com"]["text"] and f"r={IDS['nauja']}." not in sent["nauja@example.com"]["text"],
      sent["nauja@example.com"]["text"])
H.Fake.emails.clear()
res = daily(TOMORROW)
check("the same run again sends nothing (one of a kind a day)", not H.Fake.emails and res["letters"] == 0, res)
n_c = len(CANCELLED)
eh_o = LD.mail_hash("ana@example.com")
rpost = requests.post(BASE + "/api/checkout?unsub=" + LD.unsub_token(eh_o), data="List-Unsubscribe=One-Click", headers={"Content-Type": "application/x-www-form-urlencoded", "Origin": "https://mail.example"}, timeout=60)
check("a mail program's one-click POST unsubscribes, and the letter already scheduled for the morning is cancelled at the mail service", rpost.status_code == 200 and len(CANCELLED) == n_c + 1
      and rj(f"leads/off/{eh_o}.json") is not None, (rpost.status_code, CANCELLED))
LD.on_paid("uzdare@example.com")
check("a payment cancels the scheduled letter of that address too", len(CANCELLED) == n_c + 2, CANCELLED)
LD._CLIENTS.clear()
new_ip()
before = files()
c, j = start("Ana@Example.com", "lzday-ana99999")
c2, j2 = start("ana@example.com", kind="later")
check("an unsubscribed address: the page goes on (200), no lead is stored and no letter goes, whatever asks", c == 200 and j.get("id") is None and c2 == 200 and j2.get("sent") is False
      and [f for f in files() if f not in before and "/cap/" not in f] == [] and not H.Fake.emails, (j, j2))
H.Fake.emails.clear()
res = daily(TOMORROW + 2 * 86400)
sent = {m[0]["to"][0]: m[0] for m in H.Fake.emails}
check("two days later letter 3 to the one left, with the picture and the link; nothing more to the others", sorted(sent) == ["nauja@example.com"] and sent["nauja@example.com"]["subject"] == LD.WORDS["lt"]["texts"]["3"][0], (res, sorted(sent)))
LD._styles_for = lambda metas, skip: ([], None)
LD._CLIENTS.clear()
new_ip()
IDS["vienas"], t_ = with_eye("vienas@example.com", "lzday-vienas00")
call({"do": "art", "id": IDS["vienas"], "t": t_, "eyes": 1, "style": style, "layout": "single"})
H.Fake.emails.clear()
daily(TOMORROW)
mv = [m[0] for m in H.Fake.emails if m[0]["to"] == ["vienas@example.com"]]
check("no second style can be drawn: letter 2 takes the first picture and its words speak of no other one", len(mv) == 1 and mv[0]["subject"] == LD.WORDS["lt"]["texts"]["2b"][0]
      and base64.b64decode(mv[0]["attachments"][0]["content"]) == open(os.path.join(STORE, "leads", IDS["vienas"], "art1.jpg"), "rb").read(), [m["subject"] for m in mv])
LD._styles_for = real_styles

# ============================================================================================ 7
section("7. thirty days")
lid_v = rewind(IDS["vienas"], 29.5)
lid_o = rewind(IDS["uzdare"], 30.1)
off_files, cap_old = files("leads/off"), f"leads/cap/{pay.day(time.time() - 3 * 86400)}/aaaaaaaaaaaa-1.json"
store.put(cap_old, b"{}", "application/json")
store.put(f"leads/paid/{'ab' * 16}.json", store.json_bytes({"t": int(time.time() - 61 * 86400)}), "application/json")
dry = LD.daily(False, -1.0, None, 1e9)
check("a dry run deletes nothing", os.path.isfile(os.path.join(STORE, "leads", lid_o, "lead.json")) and dry["deleted"] == 1, dry)
run = requests.get(BASE + "/api/order?cron=purge", headers={"Authorization": "Bearer " + CRON}, timeout=300).json()
check("the daily clean-up's run deletes a lead made 30 days ago with its eye, its crop and its pictures, keeps one that is younger, and says what it did",
      run.get("ok") and run.get("leads", {}).get("deleted") == 1 and not files(f"leads/{lid_o}") and len(files(f"leads/{lid_v}")) >= 5, (run.get("leads"), files(f"leads/{lid_o}")))
check("... the old day's caps and an old paid mark go, the unsubscribed hashes stay, the area is summed", not os.path.exists(os.path.join(STORE, *cap_old.split("/")))
      and not os.path.exists(os.path.join(STORE, "leads", "paid", "ab" * 16 + ".json")) and files("leads/off") == off_files and (rj("leads/_area.json") or {}).get("bytes", 0) > 0, files("leads/off"))
old_max, os.environ["SNAPEYES_LEADS_MAX_MB"] = os.environ.get("SNAPEYES_LEADS_MAX_MB"), "10"
wj("leads/_area.json", {"bytes": 11 << 20})
LD._AREA.update(t=0.0, full=False)
LD._CLIENTS.clear()
new_ip()
jf = start("pilna@example.com", "lzday-full0000")[1]
c, j = call({"do": "eye", "id": jf["id"], "t": jf["t"], "eye": 1, "sealed": SEALED, "crop": CROP, "pad": 1.12})
check("past the area's cap an eye is not stored and the page is not held up", c == 200 and j["stored"] is False and files(f"leads/{jf['id']}") == [f"leads/{jf['id']}/lead.json"], (c, j))

# ============================================================================================ 8
section("8. the French page")
if old_max is None:
    os.environ.pop("SNAPEYES_LEADS_MAX_MB")
else:
    os.environ["SNAPEYES_LEADS_MAX_MB"] = old_max
LD._AREA.update(t=0.0, full=False)
wj("leads/_area.json", {"bytes": 0})
H.Fake.emails.clear()
FR = {"lang": "fr", "market": "eu", "X-Vercel-Ip-Country": "FR"}
W, LT = LD.WORDS["fr"], LD.WORDS["lt"]
flat = lambda w: [x for v in w.values() for x in (flat(v) if isinstance(v, dict) else [y for z in v for y in (z if isinstance(z, list) else [z])] if isinstance(v, tuple) else [v])]
SAID = [x for x in flat(W) if x != "PIC"]
check("the French words are key for key the Lithuanian ones, each letter with the same parts, and none is the Lithuanian text", W.keys() == LT.keys() and W["texts"].keys() == LT["texts"].keys()
      and all([x == "PIC" for x in W["texts"][k][1]] == [x == "PIC" for x in LT["texts"][k][1]] for k in W["texts"]) and not set(SAID) & {x for x in flat(LT) if x != "PIC"}, SAID)
check("... French as the site writes it: a no-break space before : ; ? and !, before a unit, and the typographic apostrophe", not any(f" {c}" in x for x in SAID for c in ":;?!")
      and not any("'" in x for x in SAID) and not any(x[i - 1] not in "\u00a0" for x in SAID for i, c in enumerate(x) if c in "?!;" and i) and "30\u00a0jours" in json.dumps(SAID, ensure_ascii=False), SAID)
LD._CLIENTS.clear()
new_ip()
c, j = start("pas une adresse", **FR)
check("an address that is not one is refused in French", c == 400 and j.get("reason") == "bad_email" and j.get("error") == W["bad_email"], (c, j))
c, j = start("marie@example.fr", "lzvisit-fr000001", **FR)
lid_m, tok_m = j.get("id"), j.get("t")
c2, j2 = call({"do": "eye", "id": lid_m, "t": tok_m, "eye": 1, "sealed": SEALED, "crop": CROP, "pad": 1.12}, **FR)
c3, j3 = call({"do": "art", "id": lid_m, "t": tok_m, "eyes": 1, "style": style, "layout": "single"}, **FR)
m1 = (letters("marie@example.fr") or [({},)])[-1][0]
RM = rec_of(lid_m) or {}
eh_m = LD.mail_hash("marie@example.fr")
lnk = f"https://snapeyes.com/try?lang=fr&r={lid_m}.{LD.secret_of(RM)}&utm_source=email&utm_medium=letter&utm_campaign=lead&utm_content=1"
FOREIGN = [x for x in flat(LT) if x not in ("PIC",)]
clean = lambda m: not any(x.split("\n")[0] in m["text"] or x.split("\n")[0] in m["html"] for x in FOREIGN)
check("letter 1 of the French page: French whole, its link opens the French page, the mail says it is French", RM.get("lang") == "fr" and j2.get("stored") is True and j3.get("sent") is True
      and m1.get("subject") == W["texts"]["1"][0] and W["hello"] in m1["text"] and W["bye"] in m1["text"] and W["why"] in m1["text"] and lnk in m1["text"] and '<html lang="fr">' in m1["html"]
      and m1["attachments"][0]["filename"] == W["file"] and clean(m1) and " :" not in m1["text"] and LD.WORDS["fr"]["texts"]["1"][2] + "\u00a0:\n" in m1["text"] and W["stop"] + "\u00a0: " in m1["text"], (c, j, j2, j3, m1.get("text")))
fr_off = LD.unsub_url(eh_m, "fr")
check("... its unsubscribe link says the language", fr_off.endswith("&lang=fr") and fr_off in m1["text"] and m1["headers"]["List-Unsubscribe"] == f"<{fr_off}>", m1.get("headers"))
buf = io.BytesIO()
P.display_image(Image.open(io.BytesIO(CLEAN)), "fr", 1.12).save(buf, "JPEG", quality=85)
check("... the picture is the display copy with the watermark of the French page", base64.b64decode(m1["attachments"][0]["content"]) == LD._small(buf.getvalue()))
c, j = call({"do": "open", "id": lid_m, "s": LD.secret_of(RM), "eye": 1}, **FR)
c_b, j_b = call({"do": "open", "id": lid_m, "s": "0" * 32, "eye": 1}, **FR)
check("the link opens the artwork on the French page, a wrong one is refused in French", c == 200 and P.unseal(j["sealed"]) == CLEAN and c_b == 403 and j_b.get("error") == W["bad_link"], (c, c_b, j_b))
c, j = start("paul@example.fr", kind="later", **FR)
ml = (letters("paul@example.fr") or [({},)])[-1][0]
check("the later letter is French too", j.get("sent") is True and ml.get("subject") == W["texts"]["later"][0] and "/try?lang=fr&utm_source=email" in ml["text"] and clean(ml), (c, j, ml.get("text")))
LD._styles_for = lambda metas, skip: ([i for i in CT.previewable_ids(len(metas), False) if i != skip and i == "solo.echo"], CT.tile_list(len(metas), CMP._recs(metas), False))
got_fr = {}
for d_ in (0, 2):
    H.Fake.emails.clear()
    daily(TOMORROW + d_ * 86400)
    for m, _i in letters("marie@example.fr"):
        got_fr[m["subject"]] = m
LD._styles_for = real_styles
check("the reminders are French: letter 2 the next day with the second style, letter 3 on the third day", sorted(got_fr) == sorted([W["texts"]["2"][0], W["texts"]["3"][0]])
      and all("/try?lang=fr&r=" in m["text"] and clean(m) and m.get("attachments") for m in got_fr.values()), list(got_fr))
pg = requests.get(fr_off.replace("https://snapeyes.com", BASE), timeout=60)
bad_pg = requests.get(BASE + "/api/checkout?unsub=x&lang=fr", timeout=60)
odd = requests.get(BASE + "/api/checkout?unsub=x&lang=%3Cscript%3E", timeout=60)
check("the unsubscribe page is French and marks the address; an unknown language falls back and is never printed", pg.status_code == 200 and W["unsub_ok"] in pg.text and '<html lang="fr">' in pg.text
      and '/?lang=fr"' in pg.text and LD.is_off(eh_m) and bad_pg.status_code == 400 and W["unsub_bad"] in bad_pg.text and odd.status_code == 400 and "script" not in odd.text and '<html lang="lt">' in odd.text,
      (pg.status_code, bad_pg.status_code, odd.status_code))
check("a lead of before the French page (no language or an unknown one) stays Lithuanian", LD.lang_of({}) == "lt" and LD.lang_of({"lang": "de"}) == "lt" and LD.lang_of({"lang": "lt"}) == "lt")

# ============================================================================================ 9
section("9. the Estonian, Latvian and Hungarian pages (2027-01-02)")
SAMPLE = {"et": ("EE", "eu", "mari@example.ee"), "lv": ("LV", "eu", "anna@example.lv"), "hu": ("HU", "hu", "eszter@example.hu")}
LETTERS_OF = {"et": "õäöüÕÄÖÜ", "lv": "āčēģīķļņšūžĀČĒĢĪĶĻŅŠŪŽ", "hu": "áéíóöőúüűÁÉÍÓÖŐÚÜŰ"}
for lg, (cc, mk, who) in SAMPLE.items():
    WX = LD.WORDS[lg]
    saidx = [x for x in flat(WX) if x != "PIC"]
    elsewhere = {x for o in LD.LANGS if o != lg for x in flat(LD.WORDS[o]) if x != "PIC"}
    check(f"{lg}: the words are key for key the Lithuanian ones, each letter with the same parts, shared with no other language and written in its own letters", WX.keys() == LT.keys() and WX["texts"].keys() == LT["texts"].keys()
          and all([x == "PIC" for x in WX["texts"][k][1]] == [x == "PIC" for x in LT["texts"][k][1]] for k in WX["texts"]) and not set(saidx) & elsewhere
          and not any(ch.isalpha() and ord(ch) > 127 and ch not in LETTERS_OF[lg] for x in saidx for ch in x) and WX["bye"].endswith("\nSnapEyes"), sorted(set(saidx) & elsewhere))
    H.Fake.emails.clear()
    LD._CLIENTS.clear()
    new_ip()
    HD = {"lang": lg, "market": mk, "X-Vercel-Ip-Country": cc}
    c0, j0 = start("vale", **HD)
    c, j = start(who, f"lzvisit-{lg}000001", **HD)
    lid_x, tok_x = j.get("id"), j.get("t")
    call({"do": "eye", "id": lid_x, "t": tok_x, "eye": 1, "sealed": SEALED, "crop": CROP, "pad": 1.12}, **HD)
    c3, j3 = call({"do": "art", "id": lid_x, "t": tok_x, "eyes": 1, "style": style, "layout": "single"}, **HD)
    mx = (letters(who) or [({},)])[-1][0]
    rx = rec_of(lid_x) or {}
    offx = LD.unsub_url(LD.mail_hash(who), lg)
    cleanx = lambda m: not any(x.split("\n")[0] in m["text"] for x in elsewhere)
    check(f"{lg}: a wrong address is refused and letter 1 comes whole in the page's language, its links open that page", c0 == 400 and j0.get("error") == WX["bad_email"] and rx.get("lang") == lg and j3.get("sent") is True
          and mx.get("subject") == WX["texts"]["1"][0] and all(x in mx["text"] for x in (WX["hello"], WX["bye"], WX["why"], WX["stop"])) and f"/try?lang={lg}&r={lid_x}." in mx["text"]
          and f'<html lang="{lg}">' in mx["html"] and mx["attachments"][0]["filename"] == WX["file"] and offx.endswith(f"&lang={lg}") and mx["headers"]["List-Unsubscribe"] == f"<{offx}>" and cleanx(mx), (c0, j0, c, j, j3, mx.get("text")))
    c, j = start("vela" + who, kind="later", **HD)
    ml = (letters("vela" + who) or [({},)])[-1][0]
    pgx = requests.get(offx.replace("https://snapeyes.com", BASE), timeout=60)
    check(f"{lg}: the later letter and the unsubscribe page are in the page's language too", j.get("sent") is True and ml.get("subject") == WX["texts"]["later"][0] and f"/try?lang={lg}&utm_source=email" in ml["text"] and cleanx(ml)
          and pgx.status_code == 200 and WX["unsub_ok"] in pgx.text and f'<html lang="{lg}">' in pgx.text and LD.is_off(LD.mail_hash(who)), (c, j, pgx.status_code))

print(f"\n{sum(RESULTS)} of {len(RESULTS)} passed")
sys.exit(0 if all(RESULTS) else 1)
