# -*- coding: utf-8 -*-
"""The covered rim of a restored iris, filled from the iris beside it (api/_lib/capfill.py, api/enhance.py _mend), and the promise that came with it: whatever
the eyes are like, one style of their count can always be shown (the owner, 2027-01-02: two sharp photos, lashes on one, and no picture at all).
No network, no model, no real eye (the irises are the synthetic ones of synth_iris.py):
    section 1  the mask: nothing on a clean iris, the place of the lid and of the lashes, never the pupil
    section 2  the fill: the lid rule passes after it, pixels outside the place stay as they were, the filled ones are the eye's own colours, the limits
    section 3  api/enhance _mend: filled without a second call, filled after one, given up, never on an eye that passes
    section 4  no set of eyes is left without a style, one eye to eight
Run by suites/run_main.sh as the entry v3cap (SNAPEYES_REPO names the checkout)."""
import importlib.util
import os
import sys

REPO = os.environ.get("SNAPEYES_REPO") or sys.exit("SNAPEYES_REPO is not set: run suites/run_main.sh")
HERE = os.path.dirname(os.path.abspath(__file__))
for k in list(os.environ):
    if k.startswith("SNAPEYES_") and k not in ("SNAPEYES_REPO", "SNAPEYES_SP"):
        os.environ.pop(k)
os.environ["SNAPEYES_TICKET_SECRET"] = "test-only"
os.environ["SNAPEYES_GATE2"] = "on"                 # the lash detectors, as on the live site
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "api"))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
import synth_iris as SI  # noqa: E402
from _lib import capfill as CF, catalogue as C, iris as L  # noqa: E402
from _lib.styles import eye as EYE, gate as GATE  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <- {str(detail)[:600]}"), flush=True)


def section(title):
    print(f"\n== {title}", flush=True)


R = L.iris_radius_frac(1.12)
S = 1024
ax = np.arange(S) + 0.5 - S / 2.0
RHO = np.hypot(ax[None, :], ax[:, None]) / (R * S)
TH = np.degrees(np.arctan2(ax[:, None] + 0 * ax[None, :], ax[None, :] + 0 * ax[:, None])) % 360.0


def iris(seed=5, kind="blue"):
    return SI.make(kind, seed=seed).convert("RGB").resize((S, S), Image.LANCZOS)


def covered(im, lid=True, lash=True, at=0.80):
    """The iris with a lid's skin across its foot and lashes with a strip of eye white at its top, inside its disc."""
    a = np.asarray(im, np.float32).copy()
    y = ax[:, None] + 0 * ax[None, :]
    disc = np.clip((1.0 - RHO) / 0.02, 0, 1)[..., None]
    if lid:
        m = np.clip((y - at * R * S) / 6.0, 0, 1)[..., None] * disc
        a = a * (1 - m) + np.array([196.0, 150, 138]) * m
    if lash:
        m = np.clip((-y - 0.86 * R * S) / 6.0, 0, 1)[..., None] * disc
        a = a * (1 - m) + np.array([170.0, 196, 210]) * m
    out = Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))
    if lash:
        d = ImageDraw.Draw(out)
        for i in range(-7, 8):
            x = S / 2 + i * 21
            d.line((x, S / 2 - 1.0 * R * S + 8, x + 9 * (1 if i % 2 else -1), S / 2 - 0.80 * R * S), fill=(24, 16, 14), width=5)
        b = np.asarray(out, np.float32) * (RHO < 1.0)[..., None]
        out = Image.fromarray(b.astype(np.uint8))
    return out


def prof(im):
    import io
    b = io.BytesIO()
    im.save(b, "JPEG", quality=93)
    return EYE.profile_of_bytes(b.getvalue())


def bad(p):
    return {r for r in GATE.RULES if p.gate(r)["ok"] is False}


section("1. the mask")
clean = {k: iris(5 + i, k) for i, k in enumerate(("blue", "grey", "dark_brown", "green"))} if hasattr(SI, "make") else {}
got = {k: CF.rim_mask(im, im, R, 0.3)[1] for k, im in clean.items()}
check("a clean iris (blue, grey, dark brown, green) has nothing to fill: the very same picture comes back",
      all(CF.capfill(im, im, R, 0.3)[0] is im and CF.capfill(im, im, R, 0.3)[1]["verdict"] == "none" for im in clean.values()), got)
eye = clean["blue"]
dirty = covered(eye)
pup = prof(eye).rec["pupil"]["rp"] / 1000.0
depth, info = CF.rim_mask(dirty, dirty, R, pup)
on = depth < 1.05
check("a lid at the foot and lashes at the top are both found, the two sides are not", on[80:100].all() and on[262:278].all() and not on[:20].any() and not on[170:190].any(), info)
check("the mask reaches as deep as the lid does (0.80 of the radius at the foot) and no nearer to the pupil than the module's limit",
      depth[90] < 0.80 and depth.min() >= pup + CF.CF_PUPIL - 1e-6, (depth[90], depth.min(), pup))
wide = CF.rim_mask(dirty, dirty, R, 0.62)[0]
check("a wide pupil pushes the mask out: nothing inside its radius and the limit", wide.min() >= 0.62 + CF.CF_PUPIL - 1e-6, wide.min())

section("2. the fill")
pd = prof(dirty)
filled, fi = CF.capfill(dirty, dirty, R, pup)
pf = prof(filled)
check("the covered iris fails the lid rule (lashes, lid); the filled one passes it", "lid" in bad(pd) and "lid" not in bad(pf) and fi["verdict"] == "fill", (pd.gate("lid"), pf.gate("lid"), fi))
A, B, E0 = (np.asarray(x, np.float32) for x in (dirty, filled, eye))
far = (RHO < 0.55) | ((RHO < 0.98) & (((TH < 20) | ((TH > 170) & (TH < 190)))))
check("outside the place not one pixel moves (the middle of the iris, its two sides, the black round it)", np.array_equal(A[far], B[far]) and np.array_equal(A[RHO > 1.14], B[RHO > 1.14]))
foot = (RHO > 0.86) & (RHO < 0.96) & (TH > 80) & (TH < 100)
d0, d1 = (np.abs(np.median(x[foot], 0) - np.median(E0[foot], 0)).max() for x in (A, B))
check("the filled place has the iris' own colour again (the median of the foot is near the clean iris', the skin was far)", d1 < 22 and d0 > 60, (d0, d1))
again = CF.capfill(filled, filled, R, pup)[1]
check("a filled rim has little left to fill", again["verdict"] == "none" or again["area"] < 0.5 * fi["area"], (again, fi))
half = Image.fromarray(np.where((RHO < 1.0)[..., None] & ((TH > 15) & (TH < 345))[..., None] & (RHO > 0.8)[..., None], 205, np.asarray(eye)).astype(np.uint8))
hi = CF.capfill(half, half, R, pup)
check("a rim that is lid nearly all round has no iris to compare with: left as it is, never filled with skin", hi[0] is half and hi[1]["verdict"] == "too_big", hi[1])
two3 = Image.fromarray(np.where((RHO < 1.0)[..., None] & (np.sin(np.radians(TH * 6)) > 0.06)[..., None] & (RHO > 0.7)[..., None] & (TH < 359)[..., None], 30, np.asarray(eye)).astype(np.uint8))
hi = CF.capfill(two3, two3, R, pup)
check("too few clean degrees left to borrow from: left as it is", hi[0] is two3 and hi[1]["verdict"] in ("too_big", "none"), hi[1])
CF.CF_ON = False
check("SNAPEYES_CAPFILL=off: the same picture, verdict off", CF.capfill(dirty, dirty, R, pup) == (dirty, {"verdict": "off"}))
CF.CF_ON = True

section("3. api/enhance: a restoration that fails the lid rule is mended first")
spec = importlib.util.spec_from_file_location("enhance_cap", os.path.join(REPO, "api", "enhance.py"))
ENH = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ENH)
L.time_left = lambda default=L.BUDGET: 45.0
import base64  # noqa: E402
CALLS = []


def draw_of(im, fid=0.9):
    c = base64.b64decode(L.pil_to_b64(im, "JPEG", 93))
    p, ms = ENH._measure(c, 1.12)
    return ENH.Draw(im, c, p, ms, fid, False, {"ok": True}, None)


first = draw_of(dirty)
ENH._draw = lambda *a, **k: CALLS.append(1) or draw_of(dirty)
d, note = ENH._mend(first, "artistic", dirty, dirty, R, 1.12)
check("lashes and lid on the rim: filled, the rule passes, no second call to the model (code cap1)", note["code"] == "cap1" and not CALLS and "lid" not in bad(d.prof) and d.clean != first.clean
      and note["sev2"] < note["sev1"], note)
check("the codes of the event are codes and numbers, without a time of a second call", ENH._retry_codes(note).get("retry") == "cap1" and ENH._retry_codes(note).get("retry_ms") is None, ENH._retry_codes(note))
low = draw_of(covered(eye, at=0.62), 0.2)
d, note = ENH._mend(low, "artistic", dirty, dirty, R, 1.12)
check("a restoration that does not follow its photo is not filled: the model is asked again, and its answer is filled (code cap2)", len(CALLS) == 1 and note["code"] == "cap2" and "lid" not in bad(d.prof), note)
CALLS.clear()
ENH._draw = lambda *a, **k: CALLS.append(1) or draw_of(eye)
d, note = ENH._mend(low, "artistic", dirty, dirty, R, 1.12)
check("(the first of these two was the worse one, its second is kept and then filled)", GATE.severity(low.prof) > 1.3 * GATE.severity(first.prof), (GATE.severity(low.prof), GATE.severity(first.prof)))
check("a second restoration that passes is kept as it is (code kept2)", note["code"] == "kept2" and not bad(d.prof), note)
CF.CF_ON = False
CALLS.clear()
ENH._draw = lambda *a, **k: CALLS.append(1) or draw_of(dirty)
d, note = ENH._mend(first, "artistic", dirty, dirty, R, 1.12)
check("with the fill off the second restoration decides alone, as before", note["code"] == "kept1" and d is first and len(CALLS) == 1, note)
CF.CF_ON = True
src = open(os.path.join(REPO, "api", "enhance.py"), encoding="utf-8").read()
check("only a restoration that fails the lid rule is mended", "if draw.prof is not None and _failing(draw.prof) & set(RETRY_RULES):\n        draw, retry = _mend(" in src.replace("\r\n", "\n"))

section("4. no set of eyes is left without a style")
fail = {"cls": "own", "gate": {"lid": {"ok": False}, "fill": {"ok": False}}, "pupil": {"cls": "bar"}}
for n in range(1, 9):
    live = [s for s in C.STYLES if C.in_range(s, n) and C.ceiling(s, n) == "live"]
    left = {what: [s for s in live if C._problem(s, ps) is None] for what, ps in
            (("every eye fails both rules, bar pupils", [fail] * n), ("no eye was measured", [{}] * n), ("one eye fails", [{**fail, "gate": {"lid": {"ok": True}, "fill": {"ok": True}}}] * (n - 1) + [fail]))}
    check(f"{n} eye{'s' if n > 1 else ''}: a style can be shown when every eye fails, when one does, and when none was measured", all(left.values()), left)
check("for two eyes it is Clean Infinity, the plain one, and Radiance Duo (the collision family draws no bar pupil), for three and more Family Orbit, and Infinity Chain beside it for three and four; Clean Duo is retired; every other pair and family waits for clean eyes as before",
      sorted(s for s in C.STYLES if C.STYLES[s]["group"] in ("duo", "grp") and C.ceiling(s, max(2, C.STYLES[s]["eyes"][0])) == "live" and C.gate_policy(s) != "hard") == ["duo.clean", "duo.radiance", "grp.chain", "grp.orbit"],
      [(s, C.gate_policy(s)) for s in C.STYLES if C.STYLES[s]["group"] in ("duo", "grp")])

n, m = sum(RESULTS), len(RESULTS)
print(f"\n{n} of {m} passed")
sys.exit(0 if n == m else 1)
