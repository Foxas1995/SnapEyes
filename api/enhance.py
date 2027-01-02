# -*- coding: utf-8 -*-
"""POST /api/enhance  {crop: b64 clean iris square, mode: "faithful"|"artistic", pad, session, consent, meta}
faithful: Real-ESRGAN x4 for small crops -> Gemini restoration with thinking -> fidelity guard.
artistic: Gemini macro re-interpretation (beautiful, not pixel-faithful).
The page never gets the clean restoration (api/_lib/preview.py): "image" is an 800 px display copy with the preview
watermark across the iris, "sealed" the clean 1024 px JPEG encrypted with the server's key (what /api/compose and the
order draft take back), "sealed_sizes" the clean iris at the sides /api/compose is sent for 3-8 eyes, sealed too.
POST /api/enhance  {sample: true, image: b64}: the AI-generated sample eye's prepared restoration (SAMPLE_SHA256) comes
back the same way, with no ticket and no model call.
The eye profile (api/_lib/styles/eye.py): measured once here on the clean preview bytes (colour class, ring colours, pupil, the two
restoration gates, 1 to 2 s), sealed into all three seals (preview.py, seal v2) and told to the page in "profile" (eye_id, class,
ease, pupil class, the gate's ok per rule; reply field added, nothing else changes). Measured only when EYE.PROFILE_MIN_LEFT seconds
are left after the model call; otherwise the seals carry the eye id alone and "profile" says unknown: true (hard styles then ask
for the preview again). A failing measurement never costs the preview.
The Reveal (api/_lib/styles/reveal.py, work package WP9): the numbers the page needs to put the customer's own photo and this restoration on one
circle with a hard cut through the pupil ("reveal": the pupil, the registration shift of the photo layer, the restored edge, ok, soft, drift, lid;
about 150 bytes), measured on the clean restoration and the deglared crop it was made from, and the display copy built from the restoration with its
eyelid skin hidden and its pupil crushed to black (the sealed copies are untouched: they are the clean preview). ok false means the restored colour
drifted from the photo or the halves do not register: the page then shows the strip without the cut and says why. Measured only with
REVEAL_MIN_LEFT seconds left and for the site's crop padding (the body's "pad" may be anywhere in 1 to 2, and the Reveal's measurements are made at 1.12);
otherwise "reveal" is absent and the display copy is the plain one (the page keeps the plain before and after slider). Either way the display copy's
watermark sits on the iris disc of the request's padding, the one the profile and the seals carry.
No stored wide frame, no card: the browser builds the photo's frame itself (decision C10).
The conditional second restoration (2026-10-12, the owner allowed it for the preview only: the paid 4K master never runs twice): when the first
restoration fails a gate rule of RETRY_RULES and the invocation has RETRY_MIN_LEFT seconds left, the model is asked once more (it is not seeded:
every call is a new draw), the second restoration goes through the same steps and the same profile, and the better of the two is kept: the second
when it fails no rule the first passed and its severity (api/_lib/styles/gate.py severity) is at most RETRY_CLEAR of the first's, else the first.
A passing eye makes no second call and comes back exactly as before, and so does every eye with SNAPEYES_RETRY2=off. Only when a rule failed, the
reply gets "retry" (ran, kept, code, gate1, sev1, sev2, ms) and the event gets retry, gate1, sev1, sev2, retry_ms.
Since 2027-01-02 such a restoration is mended before the model is asked again (_mend, api/_lib/capfill.py): lashes, lid or eye white on its rim are filled from the
iris beside them, and when the rule then passes there is no second call (code cap1); a kept one that still fails gets the same filling (code cap2)."""
import os, sys, io, json, time, base64, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http.server import BaseHTTPRequestHandler
from PIL import Image
from _lib import iris as L
from _lib import pupilgeo as PG   # pupil repairs that start from a measurement of the render or of the photo
from _lib import pupil_seal as PS   # the render's pupil: a halo round it, a colour zone on a photo that is black there
from _lib import events as E   # the admin panel's usage events (no personal data)
from _lib import preview as P
from _lib import previewcap as PC   # the day's ceiling of free previews per connection (api/_lib/previewcap.py)
from _lib import capfill as CAP   # lashes, lid or eye white left on the rim: filled from the iris beside them
from _lib import keep as KP   # the kept copies of the crop and the restoration, 30 days, for the owner's admin page (the owner's decision of 2026-11-26)
from _lib.styles import eye as EYE   # the eye profile: measured here, sealed, read by compose, the order draft and the master
from _lib.styles import gate as GATE   # the gate's severity: how far past its rules an eye is (the second restoration)
from _lib.styles import reveal as REV   # the Reveal's numbers and its display copy (WP9)

# sha256 of public/assets/sample_eye_blue_restored.jpg, the sample eye's restoration the page ships (made by the live engine on
# 2026-09-29, made again on 2026-10-20 by scripts/bake_sample.py: the first file passed the lid rule but failed the fill rule of the
# restoration gate (fill_hard_edges, 127 sectors of 180 against the limit of 120: the fibres of this very detailed iris are read as a hard
# edge inside it), which held the Universe style and raised the "Your eye needs a retake" card for a picture the visitor did not take. The file
# of today is a new draw of the same chain on the same crop and passes BOTH rules (lid 0 / 0 / 10 outliers, fill n_step 95). Replace the file and
# this changes with it (scripts/bake_sample.py prints it); the page then falls back to the studio.
SAMPLE_SHA256 = P.SAMPLE_SHA256      # kept in api/_lib/preview.py: the order draft refuses this file too
SAMPLE_B64_MAX = 600_000

def _measure(clean, pad, memo=False):
    """(profile, ms): the eye's profile measured on the clean preview bytes (what every later step reads back), or (None, None) when
    the invocation has no time left for it or the measurement fails. A preview is never lost to its profile."""
    if not EYE.time_for_profile():
        return None, None
    t0 = time.time()
    try:
        prof = EYE.profile_of_bytes(clean, pad=pad, memo=memo)
    except Exception as e:  # noqa: the page gets its preview; the gate is then unknown until the preview is made again
        print("snapeyes enhance: profile not measured:", L._scrub(repr(e))[:200], flush=True)
        return None, None
    return prof, int((time.time() - t0) * 1000)


def _public(prof, clean):
    """The reply's "profile": the public part of the profile, or just the eye id and unknown: true when it was not measured."""
    return prof.public() if prof is not None else {"eye_id": P.eye_id_of(clean), "v": EYE.PROFILE_V, "unknown": True}


def _codes(prof, ms):
    """The event fields of one eye's profile (codes and numbers only): gate ok / lid / fill / both / unknown, the first reason code of
    a failure, the colour class, the pupil class, the measuring time."""
    if prof is None:
        return {"gate": "unknown", "reason": "none"}
    g = {r: prof.gate(r) for r in ("lid", "fill")}
    failed = [r for r in ("lid", "fill") if g[r]["ok"] is False]
    why = next((c for r in failed for c in g[r]["why"]), None)
    return {"gate": ("both" if len(failed) == 2 else failed[0]) if failed else ("unknown" if any(x["ok"] is None for x in g.values()) else "ok"),
            "reason": why or "none", "cls": prof.cls, "pupil": prof.pupil_cls, "profile_ms": ms}


# The conditional second restoration (module text). SNAPEYES_RETRY2=off, 0, false or no switches it off (read once at import, BOM safe).
RETRY_ON = (os.environ.get("SNAPEYES_RETRY2") or "on").strip().lstrip("\ufeff").lower() not in ("off", "0", "false", "no")
RETRY_RULES = ("lid",)       # the gate rules whose failure asks for it. The seal carries "lid" (read by every style but the three Universe ones: singles, pairs,
                             # groups) and "fill" (the Universe styles). A new draw mends a failed lid rule in 4 of 9 live cases (15 of 31 on the stored bake-off
                             # numbers) and a failed fill rule in 0 of 4 (3 of 20)
RETRY_MIN_LEFT = 32.0        # seconds left in the invocation (after the first profile) that a second restoration needs: the slowest model call of the
                             # 118 flash calls of the bake-off (20.2 s; p90 16.1, p99 19.2), what a draw does after the call (locks, repairs, JPEG, the
                             # profile: 2.3 s at most measured here, 3.8 s at Vercel's slow factor of 1.67), the Reveal and the seals (1.0 s there) and 7 s
                             # of safety. The budget is 52 s and the p90 of a whole enhance about 17 s: a retry starts unless the first draw took over 20 s
OLD_MODEL_MIN_LEFT = 24.0   # seconds left that a call of the older model needs after the preview model failed (its slowest of 118 calls was 20.2 s)
RETRY_CLEAR = 0.8            # when both fail, the second is kept only when its severity is at most this share of the first's

Draw = collections.namedtuple("Draw", "out clean prof ms fid fallback qa tone", defaults=(None,))   # one restoration, from the model call to the measured profile (tone: the note of L.tone_hold, None when it did not run)


def _model(base, way_out=True):
    """The preview model's restoration (L.PREVIEW_MODEL with L.PROMPT_ARTISTIC since 2026-12-11). When it answers with an error and there is time for another call,
    L.PREVIEW_ALT with L.PROMPT_PREVIEW: a preview is not lost to a model that is away.
    way_out False: the second restoration of an eye that already has one (_retry) asks no further model."""
    try:
        return L.gemini_image(L.PROMPT_ARTISTIC, base, thinking=L.PREVIEW_THINKING, model=L.PREVIEW_MODEL)
    except Exception as e:  # noqa
        if not way_out or L.time_left() < OLD_MODEL_MIN_LEFT:
            raise
        print("snapeyes enhance: preview model failed, the other one is asked:", L._scrub(repr(e))[:200], flush=True)
        return L.gemini_image(L.PROMPT_PREVIEW, base, thinking=L.PREVIEW_ALT[1], model=L.PREVIEW_ALT[0])


def _draw(mode, base, source, r_frac, pad, way_out=True):
    """One restoration of the deglared crop: the model call, the locks, the pupil repairs, the colour QA, the clean JPEG and its profile.
    The steps /api/enhance has always had; a second restoration makes them again on the same crop."""
    fallback = False
    if mode == "artistic":
        out = raw = _model(base, way_out)
        # this is the product now, so the colour is locked all the way to the client's own photo:
        # the model may sculpt structure and light, it may not decide what colour their eye is
        out = L.chroma_lock(out, L.rim_red(base, r_frac))   # (a lid's red margin is not the eye's colour: 2026-12-31)
        out = L.pupil_lock(out, base, r_frac)   # nor how wide their pupil is: no iris where the photo shows none
        out = L.lid_recolour(out, base, r_frac)   # where a thin lid covered the iris, the iris's colour, never the lid's skin (2026-11-26)
        out = L.lid_rim_cracks(out, base, r_frac)   # and the cracks the model drew into a thin lower lid's rim sliver lifted out (2026-11-26)
        out = L.glare_recolour(out, base, r_frac)   # where a reflection the deglare left shows, the iris's colour and level (its lid left out)
        fid = L.ssim_lowfreq(base, out, r_frac)
    else:
        out = raw = L.gemini_image(L.PROMPT_ENHANCE, base, thinking="high")
        out = L.chroma_lock(out, L.rim_red(base, r_frac))   # the model restores structure; the colour stays the client's own
        out = L.pupil_lock(out, base, r_frac)
        out = L.lid_recolour(out, base, r_frac)   # where a thin lid covered the iris, the iris's colour, never the lid's skin (2026-11-26)
        out = L.lid_rim_cracks(out, base, r_frac)   # and the cracks the model drew into a thin lower lid's rim sliver lifted out (2026-11-26)
        out = L.glare_recolour(out, base, r_frac)   # where a reflection the deglare left shows, the iris's colour and level (its lid left out)
        fid = L.ssim_lowfreq(base, out, r_frac)
        if fid < L.FIDELITY_FLOOR:
            out, fallback = base, True
    out = out.resize((L.WORK, L.WORK), Image.LANCZOS)
    if not fallback:
        # the last look at the render's pupil: each repair is measured on the render and returns the very same object when it
        # finds nothing, so a right pupil comes back untouched (api/_lib/pupilgeo.py, api/_lib/pupil_seal.py; SNAPEYES_PUPIL=off)
        out = PG.tone_guard(out, base, r_frac)   # a pupil the model drew grey goes back to the photo's dark
        out = PS.seal(out, raw, base, r_frac)    # a smooth halo round a pupil drawn too small; a blue-grey zone on a photo that is black there
        out = PG.edge_guard(out, r_frac)         # blue light on the rim of a warm iris is a window, not the eye
    # how much lighter than the photo it may be, by how light the photo is (2026-11-27): the last step, so every repair above reads the render it was
    # made for. The note goes into the kept copy's JSON
    tone = None
    if not fallback:
        out, tone = L.tone_hold(out, base, r_frac, parts=True)
    # colour QA: how far the render moved the iris colour from the deglared crop it was made from. The pupil
    # is only made neutral later, by the grade in /api/compose, so it is checked there. Logged, never blocking.
    # Judged by the tone rule (2026-11-27): the lightness the studio look gives is not a colour that differs, and the page's warning follows this result
    # (L.QA_PREVIEW_HUE_MAX has the measurements)
    qa = L.colour_qa("enhance", result=out, source=source, r_frac=r_frac, tone=True, hue_max=L.QA_PREVIEW_HUE_MAX)
    # the clean restoration exactly as the page used to receive it (JPEG q93): sealed, never shown. The order's preview
    # and master_eye's preview_sha are these bytes, as before
    clean = base64.b64decode(L.pil_to_b64(out, "JPEG", 93))
    prof, prof_ms = _measure(clean, pad)
    return Draw(out, clean, prof, prof_ms, fid, fallback, qa, tone)


def _failing(prof):
    """The gate rules a profile fails."""
    return {r for r in GATE.RULES if prof.gate(r)["ok"] is False}


def _retry(first, mode, base, source, r_frac, pad):
    """The first restoration fails a rule of RETRY_RULES: (the Draw to use, the note of the retry). With RETRY_MIN_LEFT seconds left the model is
    asked once more and the second restoration is kept when it fails no rule the first passed and its severity is at most RETRY_CLEAR of the
    first's (a restoration that passes is 0.0); otherwise the first stays. A second restoration that fails or cannot be measured costs nothing:
    the first is kept. The note: code (kept1, kept2, time, error), gate1 (the first draw's gate code), sev1, sev2 and ms (what the second took)."""
    note = {"gate1": _codes(first.prof, first.ms)["gate"], "sev1": GATE.severity(first.prof)}
    if L.time_left() < RETRY_MIN_LEFT:
        return first, {**note, "code": "time"}
    t1 = time.time()
    try:
        second = _draw(mode, base, source, r_frac, pad, False)
    except Exception as e:  # noqa: the page gets the first restoration
        print("snapeyes enhance: second restoration not made:", L._scrub(repr(e))[:200], flush=True)
        return first, {**note, "code": "error"}
    note["ms"] = int((time.time() - t1) * 1000)
    if second.prof is None:                         # no time left to measure it, or the measurement failed: it cannot be judged
        return first, {**note, "code": "error"}
    note["sev2"] = GATE.severity(second.prof)
    keep = _failing(second.prof) <= _failing(first.prof) and note["sev2"] <= RETRY_CLEAR * note["sev1"]
    return (second if keep else first), {**note, "code": "kept2" if keep else "kept1"}


CAP_MIN_LEFT = 4.0           # seconds left that the filled rim needs: the fill (0.6 s here), the JPEG, the colour check and the profile, at Vercel's slow factor
CAP_FID_MIN = 0.45           # a restoration that follows its photo less than this is not repaired: its iris is not the photo's anyway


def _cap(d, base, source, r_frac, pad):
    """The restoration with the lashes, lid or eye white on its rim filled from the iris beside them (api/_lib/capfill.py), measured again: a Draw, or None when
    there was nothing to fill, no time, or the filled one does not fail less than it did. Only asked for a restoration that fails the lid rule."""
    if d.prof is None or d.fallback or d.fid < CAP_FID_MIN or L.time_left() < CAP_MIN_LEFT:
        return None
    try:
        out, info = CAP.capfill(d.out, base, r_frac, d.prof.rec["pupil"]["rp"] / 1000.0)
        if info["verdict"] != "fill":
            return None
        clean = base64.b64decode(L.pil_to_b64(out, "JPEG", 93))
        prof, ms = _measure(clean, pad)
        if prof is None or not _failing(prof) <= _failing(d.prof):
            return None
        if "lid" in _failing(prof) and GATE.severity(prof) > RETRY_CLEAR * GATE.severity(d.prof):
            return None
        qa = L.colour_qa("enhance", result=out, source=source, r_frac=r_frac, tone=True, hue_max=L.QA_PREVIEW_HUE_MAX)
        return Draw(out, clean, prof, ms, L.ssim_lowfreq(base, out, r_frac), False, qa, d.tone)
    except Exception as e:  # noqa: an optional repair never costs the preview
        print("snapeyes enhance: rim not filled:", L._scrub(repr(e))[:200], flush=True)
        return None


def _mend(first, mode, base, source, r_frac, pad):
    """A first restoration that fails the lid rule: (the Draw to use, the note). Its rim is filled first (code cap1, no second model call); when that does not
    pass, the model is asked once more (_retry), and the kept one, if it still fails, gets the same filling (code cap2)."""
    filled = _cap(first, base, source, r_frac, pad)
    if filled is not None and "lid" not in _failing(filled.prof):
        return filled, {"gate1": _codes(first.prof, first.ms)["gate"], "sev1": GATE.severity(first.prof), "sev2": GATE.severity(filled.prof), "code": "cap1"}
    draw, note = _retry(first, mode, base, source, r_frac, pad) if RETRY_ON else (first, {})
    if "lid" in _failing(draw.prof):
        again = filled if draw is first else _cap(draw, base, source, r_frac, pad)
        if again is not None:
            note = {**(note or {"gate1": _codes(first.prof, first.ms)["gate"], "sev1": GATE.severity(first.prof)}), "sev2": GATE.severity(again.prof), "was": note.get("code"), "code": "cap2"}
            draw = again
    return draw, note


def _retry_codes(note):
    """The event fields of a retry note (codes and numbers only); none when no rule failed."""
    return {"retry": note["code"], "gate1": note["gate1"], "sev1": note["sev1"], "sev2": note.get("sev2"), "retry_ms": note.get("ms")} if note else {}


def sample(body):
    """The AI-generated sample eye's prepared restoration, sent back by the page as it downloaded it: the display copy
    and the sealed originals, exactly as a real restoration comes back, so the sample shows and composes through the
    same path. Only that one file is accepted: no ticket and no model call, so this is no free watermarking service."""
    s = body.get("image")
    if not isinstance(s, str) or not s or len(s) > SAMPLE_B64_MAX:
        raise L.ClientError("That is not the sample eye.")
    try:
        raw = base64.b64decode(s, validate=True)
    except ValueError:
        raise L.ClientError("That is not the sample eye.") from None
    if hashlib.sha256(raw).hexdigest() != SAMPLE_SHA256:
        raise L.ClientError("That is not the sample eye.")
    prof, _ = _measure(raw, 1.12, memo=True)          # the same file every time: measured once per instance
    return {"ok": True, "mode": "artistic", "sample": True, **P.protect(L.b64_to_pil(s), raw, profile=prof), "profile": _public(prof, raw)}

REDISPLAY_CROP_B64_MAX = 1_600_000       # the deglared crop a Reveal eye's display copy is drawn again from (1024 px, JPEG q95: about 300 kB as text)


def redisplay(body):
    """POST /api/enhance {redisplay: true, sealed, lang[, crop, pad]}: the display copy of an eye that is already restored, drawn again in the language of THIS request.
    The preview watermark is drawn into the pixels of the display copy in the language the request named (api/_lib/iris.py WATERMARK_TEXT), so a visitor who switches the
    page's language after the restoration (or while it ran: the request left in the old language) kept a watermark in the old one. No model call and no ticket: the
    sealed preview this server made (KIND_ORDER: the exact enhance output, authenticated, 48 hours) is what is drawn from, so this is no way to watermark anything else,
    and what it returns is what the page already has of that eye but for the words. crop (the deglared crop /api/enhance was sent, which the page keeps for the eye's draft) lets
    the Reveal's display copy be made again as /api/enhance made it (eyelid hidden, pupil crushed); without it the plain display copy comes back, and the reply says which
    ("shown": "reveal" or "plain") so that the page never swaps a Reveal eye's picture for a plain one."""
    sealed = body.get("sealed")
    try:
        raw = P.unseal(sealed, kinds=(P.KIND_ORDER,))
        clean = Image.open(io.BytesIO(raw)).convert("RGB")
    except P.SealError as e:
        raise L.ClientError(P.refusal(e)) from None
    except Exception:  # noqa: not an image of ours
        raise L.ClientError(P.refusal(P.SealError("not a preview"))) from None
    try:
        pad = float(body.get("pad") or 1.12)
    except (TypeError, ValueError):
        pad = 1.12
    shown = None
    crop_b64 = body.get("crop")
    if isinstance(crop_b64, str) and crop_b64 and len(crop_b64) <= REDISPLAY_CROP_B64_MAX:
        crop = L.b64_to_pil(crop_b64)
        s = min(crop.size)
        crop = crop.crop((0, 0, s, s))
        if s > L.WORK:
            crop = crop.resize((L.WORK, L.WORK), Image.LANCZOS)
        rv = REV.reveal_for(L.mask_disk(crop, pad), clean, pad=pad)        # the same call /api/enhance makes: None when there is no time or the padding is not the site's
        if rv["image"] is not None:
            shown = REV.display_b64(rv["image"])
    if shown is not None:
        return {"ok": True, "image": shown, "shown": "reveal", "lang": L.page_lang()}
    return {"ok": True, "image": P.display_b64(clean, None, pad), "shown": "plain", "lang": L.page_lang()}


def enhance(body):
    """POST /api/enhance (the module text). A failure after the crop's kept copy was started writes its JSON too, with outcome failed and the error's class
    (api/_lib/keep.py: the owner wants to see the failures most of all); the error itself goes on as it always did."""
    box = {}
    try:
        return _enhance(body, box)
    except Exception as e:
        if box.get("kp") is not None:
            box["kp"].done({"outcome": "failed", "error": type(e).__name__})
        raise


def _enhance(body, box):
    t0 = time.time()
    if body.get("sample") is True:
        return sample(body)
    if body.get("redisplay") is True:
        return redisplay(body)
    if not L.check_ticket(body.get("ticket")):
        raise PermissionError("expired_or_missing_ticket")
    cap = PC.check()                    # the day's ceiling of free previews of this connection, before the model is called
    crop = L.b64_to_pil(body.get("crop"))
    # the crop as it arrived is kept (api/_lib/keep.py), written while the model works; the clean restoration and the codes beside it below
    kp = box["kp"] = KP.begin("enhance", body)
    kp.image("before", lambda im=crop: KP.crop_jpeg(im))
    s = min(crop.size); crop = crop.crop((0, 0, s, s))
    if s < 48: raise ValueError("crop too small")
    if s > L.WORK:                      # mask and model both work at WORK; do not allocate more than that
        crop = crop.resize((L.WORK, L.WORK), Image.LANCZOS); s = L.WORK
    mode = body.get("mode")
    if mode not in ("faithful", "artistic"): mode = "faithful"
    pad = float(body.get("pad") or 1.12)
    r_frac = L.iris_radius_frac(pad)
    crop = L.mask_disk(crop, pad)
    source = crop                       # the deglared crop as it arrived: the colour reference for the QA below
    used_sr = bool(body.get("used_sr"))
    if s < L.SR_MAX_SIDE:
        crop = L.sr_x4(crop); used_sr = True
    base = crop.resize((L.WORK, L.WORK), Image.LANCZOS)
    draw, retry = _draw(mode, base, source, r_frac, pad), {}
    if draw.prof is not None and _failing(draw.prof) & set(RETRY_RULES):
        draw, retry = _mend(draw, mode, base, source, r_frac, pad)
    out, clean, prof, prof_ms, fid, fallback, qa, tone = draw
    rv = REV.reveal_for(source, out, pad=pad)    # the Reveal's numbers (about 0.5 s) and the display copy as the Reveal shows it, its watermark on this padding's iris disc; {"params": None} when unmeasured
    prot = P.protect(out, clean, profile=prof)
    if rv["image"] is not None:
        prot["image"] = REV.display_b64(rv["image"])    # the same watermark, over the restoration with its eyelid hidden and its pupil black
    res = {"ok": True, "mode": mode, **prot, "profile": _public(prof, clean), "fidelity": round(fid, 3),
           "used_sr": used_sr, "fallback": fallback, "seconds": round(time.time() - t0, 1), "qa": qa}
    if rv["params"] is not None:
        res["reveal"] = rv["params"]
    if retry:                           # only when a rule failed: ran (a second restoration was made and compared), kept (which one), the note's codes and numbers
        was = retry.pop("was", None) or retry["code"]       # of a filled rim (cap2): what the second restoration before it came to
        res["retry"] = {"ran": was in ("kept1", "kept2"), "kept": "second" if was == "kept2" else "first", **retry}
    # optional training memory (only with consent and when storage is configured)
    if body.get("consent") and body.get("session"):
        sid = L.safe_segment(body["session"])
        meta = {"session": sid, "mode": mode, "fidelity": res["fidelity"], "used_sr": used_sr, "fallback": fallback,
                "input_px": s, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "meta": body.get("meta") or {}}
        u1 = L.store(f"eyes/{sid}/crop_{s}px.jpg", L.pil_bytes(L.b64_to_pil(body["crop"]), "JPEG", 95), "image/jpeg")
        u2 = L.store(f"eyes/{sid}/{mode}.jpg", L.pil_bytes(out, "JPEG", 93), "image/jpeg")
        L.store(f"eyes/{sid}/{mode}.json", json.dumps(meta).encode(), "application/json")
        res["stored"] = bool(u1 and u2)
    kp.image("after", lambda: bytes(clean))
    soft = body.get("soft") is True     # the customer went on with a soft photo the analysis refused (api/analyze.py SOFT_BY): counted, nothing else differs
    kept = kp.done(dict({"outcome": "restored", "mode": mode, "qa_ok": bool(qa.get("ok")), "qa_de": qa.get("ring_de00"), "qa_hue": qa.get("hue_de00"), "qa_dl": qa.get("dl"), "tone": tone, "fallback": fallback, "used_sr": used_sr, "fidelity": res["fidelity"],
                         "reveal": rv["code"], "retry": (retry or {}).get("code"), "soft": soft or None}, **{k: v for k, v in _codes(prof, prof_ms).items() if k != "profile_ms"}))
    PC.mark(cap)                        # one more preview made by this connection today
    quota = PC.left(cap)                # and how many it has left: the page says so under the result (src/try/ResultView.tsx)
    if quota:
        res["previews"] = quota
    E.record("enhance", mode=mode, qa_ok=bool(qa.get("ok")), ring_de00=qa.get("ring_de00"), fallback=fallback, used_sr=used_sr, fidelity=res["fidelity"],
             reveal=rv["code"], **({"reveal_ms": rv["ms"]} if rv["params"] is not None else {}), **_codes(prof, prof_ms), **_retry_codes(retry), kept=kept,
             **({"soft": True} if soft else {}))
    return res

def handle(req): L.run(req, enhance)

class handler(BaseHTTPRequestHandler):
    def do_POST(self): handle(self)
