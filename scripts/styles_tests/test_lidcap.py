# -*- coding: utf-8 -*-
"""The thin lid of a light iris, filled like any lid inside /api/deglare (2026-10-20, the owner's insight 2: "the restoration added brown pigment
where my eyelid covered the iris"; api/_lib/lidcap.py has the measurements). iris.lid_mask leaves a thin rim lid alone, so on a blue, grey or
green iris the lid skin went to the image model and iris.chroma_lock kept its colour; now the lid analyze already measures (api/_lib/coverage.py)
is filled from the same iris at the same radius, behind SNAPEYES_LIDCAP (on by default).
    section 1  the switch: SNAPEYES_LIDCAP read once at import in a fresh interpreter (on unless off, 0, false or no, any case, BOM safe), and in
               one file of api/ only
    section 2  coverage.lid_cover is unchanged by the refactor that lets lidcap read the same lids (_lids): equal to a verbatim copy of the
               function as it was, on the fixture crops and on painted synthetic eyes, at two sizes each
    section 3  the owner's own eye (the private fixture founder_215208: a thin lower lid over a grey-green iris): iris.lid_mask finds no lid;
               with the switch on deglare fills the cap (lid_pct, lid_cap in the reply), the colour of the cap is the iris' own at the same radius
               (the photo there is the lid's skin), the mask stays inside 1.02 iris radii and out of the pupil, and the curved part is bounded
    section 4  what does not change: the switch off is the path of before (lid_pct 0, no lid_cap), an eye with no cap (founder_215120) gives the
               same bytes with the switch on and off, and a failure inside the cap leaves the crop as the switch off leaves it
Needs the private fixtures (suites/README.md): run by suites/run_main.sh as the entry v3lidcap, SKIPPED (exit 77) where they are missing.
    python test_lidcap.py       prints PASS/FAIL per check, "N of M passed"; exits 1 on any failure"""
import io
import json
import math
import os
import subprocess
import sys
import time

REPO = os.environ.get("SNAPEYES_REPO") or sys.exit("SNAPEYES_REPO is not set: run suites/run_main.sh")
HERE = os.path.dirname(os.path.abspath(__file__))
API = os.path.join(REPO, "api")
SP = os.environ.get("SNAPEYES_SP") or ""
FIX = os.environ.get("SNAPEYES_FIXTURES") or os.path.join(SP, "wave-b", "try-multi", "fixtures")

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <- {str(detail)[:600]}"), flush=True)


def section(title):
    print(f"\n== {title}", flush=True)


if not os.path.isfile(os.path.join(FIX, "crop_founder_215208.jpg")):
    print("SKIPPED: the private image fixtures are missing (suites/README.md, SNAPEYES_FIXTURES)")
    sys.exit(77)
for k in list(os.environ):
    if k.startswith(("VERCEL", "SNAPEYES_", "STRIPE_", "RESEND_", "CRON_", "LEGAL_", "STYLE_", "GEMINI", "AWS_", "NOW_", "LAMBDA_")):
        if k not in ("SNAPEYES_REPO", "SNAPEYES_SP", "SNAPEYES_FIXTURES"):
            os.environ.pop(k)
os.environ["SNAPEYES_TICKET_SECRET"] = "suite-v3lidcap-local-secret-0123456789"
sys.path.insert(0, API)
sys.path.insert(0, HERE)
os.environ["PYTHONIOENCODING"] = "utf-8"
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import synth_iris as SI  # noqa: E402
from _lib import iris as L  # noqa: E402
from _lib import coverage as CV  # noqa: E402
from _lib import lidcap as LC  # noqa: E402
import deglare as DG  # noqa: E402


def read(rel):
    with open(os.path.join(REPO, *rel.split("/")), encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def fixture(name):
    a = json.load(open(os.path.join(FIX, f"analyze_{name}.json"), encoding="utf-8"))
    crop = Image.open(os.path.join(FIX, f"crop_{name}.jpg")).convert("RGB")
    return crop, {"pad": a["pad"], "pupil_r": a["pupil_r"], "glare_boxes": a.get("glare_boxes_crop") or []}


def run_deglare(crop, body, on=True):
    was = LC.CAP_ON
    LC.CAP_ON = on
    try:
        res = DG.deglare(dict(body, crop=L.pil_to_b64(crop, "JPEG", 95), ticket=L.mint_ticket("work")))
    finally:
        LC.CAP_ON = was
    return res


# ---- coverage.lid_cover as it was before this change (verbatim: api/_lib/coverage.py of e2754c1), the reference of "unchanged"
def lid_cover_ref(im, cx, cy, r, pupil_r=None):
    if r < 4:
        return None
    Q = CV._prep(im, cx, cy, r, pupil_r)
    if Q is None:
        return None
    out = []
    for i in range(CV.NDIR):
        phi = i * 360.0 / CV.NDIR
        cl = CV._classes(Q, phi)
        out.append((phi,) + (CV._cap(Q, phi, *cl) if cl is not None else (0.0, 0.0, 0.0, 0)))
    n = len(out)
    peaks = [i for i in range(n) if out[i][3] > 0 and out[i][3] >= out[i - 1][3] and out[i][3] >= out[(i + 1) % n][3]]
    reach = int(CV.NEAR / (360.0 / n))
    lids = set()
    for p in peaks:
        best = p
        for dj in range(-reach, reach + 1):
            j = (p + dj) % n
            if out[j][3] >= CV.NEAR_FRAC * out[p][3] and out[j][1] > out[best][1]:
                best = j
        lids.add(best)
    if not lids:
        return {"wedge_pct": 0.0, "covered_pct": 0.0, "side": None, "tilt": None, "depth": 0.0}
    lids = sorted(lids)
    i1 = max(lids, key=lambda i: out[i][1])
    other = [i for i in lids if abs((out[i][0] - out[i1][0] + 180) % 360 - 180) >= 90]
    i2 = max(other, key=lambda i: out[i][1]) if other else i1
    cov = np.zeros(len(Q["Xd"]), bool)
    for i in {i1, i2}:
        c, s = math.cos(math.radians(out[i][0])), math.sin(math.radians(out[i][0]))
        cov |= (Q["Xd"] * c + Q["Yd"] * s) > CV.RIM - out[i][4] * CV.DT
    phi = out[i1][0]
    side = "top" if 225 <= phi <= 315 else "bottom" if 45 <= phi <= 135 else "left" if 135 < phi < 225 else "right"
    return {"wedge_pct": round(float(out[i1][1]), 1), "covered_pct": round(float(100.0 * cov.sum() / Q["ndisc"]), 1),
            "side": side, "tilt": int(round(phi)), "depth": round(float(out[i1][2]), 2)}


def painted(kind, lower, seed):
    """A synthetic photo square: synth_iris's iris on a sclera, a lid of textured skin over the upper (or lower) rim with a dark line under its
    margin, carrying on over the sclera outside the circle. Only for the refactor's equality: what coverage reads on it does not matter."""
    side = 480
    iris = np.asarray(SI.make(kind, "round", False, False, seed, side), np.float32)
    R = SI.R_FRAC * side
    ax = (np.arange(side) - side / 2 + 0.5) / R
    X, Y = np.meshgrid(ax, ax)
    rho = np.hypot(X, Y)
    rng = np.random.Generator(np.random.PCG64(seed))
    sclera = np.array([222.0, 214.0, 208.0]) + rng.uniform(-6, 6, (side, side, 1))
    a = np.clip((1.0 - rho) / 0.02, 0, 1)[..., None]
    out = iris * a + sclera * (1 - a)
    tex = rng.uniform(-1, 1, (side, side))
    skin = np.array([150.0, 112.0, 104.0])[None, None, :] * (1.0 + 0.10 * tex[..., None])
    margin = (0.84 - 0.35 * X * X) if lower else -(0.84 - 0.35 * X * X)
    beyond = (Y > margin) if lower else (Y < margin)
    out = np.where(beyond[..., None], skin, out)
    out = np.where(((np.abs(Y - margin) < 0.035) & ~beyond)[..., None], np.array([58.0, 44.0, 40.0]), out)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def lab(im, n=512):
    return L.srgb_to_lab(np.asarray(im.convert("RGB").resize((n, n), Image.BOX), np.float32))


# ======================================================================================================== 1
section("1  the switch")
probe = ("import os, sys; sys.path.insert(0, %r); from _lib import lidcap as LC; print('ON' if LC.CAP_ON else 'OFF')" % API)
cases = {None: "ON", "": "ON", "on": "ON", "1": "ON", "yes": "ON", "anything": "ON", "off": "OFF", "OFF": "OFF", "0": "OFF", "false": "OFF",
         "No": "OFF", "\ufeffoff": "OFF", " off ": "OFF"}
got = {}
for v, want in cases.items():
    env = {k: x for k, x in os.environ.items() if k != "SNAPEYES_LIDCAP"}
    if v is not None:
        env["SNAPEYES_LIDCAP"] = v
    r = subprocess.run([sys.executable, "-c", probe], env=env, capture_output=True, text=True, timeout=120)
    got[repr(v)] = (r.stdout.strip(), want)
check("SNAPEYES_LIDCAP: on when unset, empty or anything else; off for off, 0, false or no (any case, spaces, a BOM), read once at import",
      all(a == b for a, b in got.values()), got)
names = [f for f in sorted(os.listdir(API)) + ["_lib/" + x for x in sorted(os.listdir(os.path.join(API, "_lib")))] if f.endswith(".py")]
users = [f for f in names if "SNAPEYES_LIDCAP" in read("api/" + f)]
check("the switch is read in api/_lib/lidcap.py and nowhere else in api/", users == ["_lib/lidcap.py"], users)
src = read("api/deglare.py")
check("deglare reads the cap only when iris.lid_mask found no lid (lid_pct <= 0), with the analyze pupil, at the working size",
      "if lid_pct <= 0:" in src and "LC.cap_mask(raw, pad, pr, S)" in src)

# ======================================================================================================== 2
section("2  coverage.lid_cover unchanged")
same, diff = 0, []
inputs = [(n, *fixture(n)) for n in ("founder_215208", "founder_215120", "founder_215102", "sample_ai")]
inputs += [(f"painted_{k}_{'lower' if lo else 'upper'}", painted(k, lo, 5 + i), {"pad": 1.12, "pupil_r": 0.13})
           for i, (k, lo) in enumerate([("blue", False), ("grey", True), ("green", False), ("amber", True), ("dark_brown", False)])]
for name, im, b in inputs:
    for scale in (1.0, 0.75):
        x = im if scale == 1.0 else im.resize((int(im.size[0] * scale),) * 2, Image.LANCZOS)
        n = x.size[0]
        a1 = lid_cover_ref(x, n / 2.0, n / 2.0, n * L.iris_radius_frac(b["pad"]), b["pupil_r"])
        a2 = CV.lid_cover(x, n / 2.0, n / 2.0, n * L.iris_radius_frac(b["pad"]), b["pupil_r"])
        if a1 == a2:
            same += 1
        else:
            diff.append((name, scale, a1, a2))
check(f"lid_cover gives the very same answer as the function before the change on {same + len(diff)} squares (4 fixture crops, 5 painted eyes, 2 sizes)",
      not diff and same == 2 * len(inputs), diff)
crop8, body8 = fixture("founder_215208")
n8 = crop8.size[0]
c8 = CV.lid_cover(crop8, n8 / 2.0, n8 / 2.0, n8 * L.iris_radius_frac(body8["pad"]), body8["pupil_r"])
check("on the owner's 215208 coverage reads a thin lower lid (the same 1.9 % analyze read on the photo)",
      c8 and c8["side"] == "bottom" and 1.0 <= c8["wedge_pct"] <= 4.0, c8)

# ======================================================================================================== 3
section("3  the owner's own eye 215208: the thin lower lid is filled from his iris")
S8 = L.WORK
raw8 = crop8.resize((min(n8, L.WORK),) * 2, Image.LANCZOS) if n8 > L.WORK else crop8
lm = L.lid_mask(raw8, L.iris_radius_frac(body8["pad"]) * raw8.size[0], size=raw8.size[0], pupil_rho=body8["pupil_r"] / L.iris_radius_frac(body8["pad"]))
check("iris.lid_mask finds no lid on it (a thin rim lid, left alone on purpose: the reason the skin reached the model)", lm[2] == 0.0, lm[2])
got = LC.cap_mask(crop8, body8["pad"], body8["pupil_r"], 1024)
check("lidcap.cap_mask reads the cap and gives a mask (hard, soft, pct, caps)", got is not None and got[2] > 0 and got[3], None if got is None else got[2:])
if got is not None:
    hard, soft, pct, caps = got
    R = L.iris_radius_frac(body8["pad"]) * 1024
    ax = (np.arange(1024) - 512 + 0.5) / R
    rho = np.hypot(ax[None, :], ax[:, None])
    m = hard > 0
    pr = body8["pupil_r"] / L.iris_radius_frac(body8["pad"])
    check("the mask stays inside 1.02 iris radii and out of the pupil and the inner 0.25 (as lid_mask's)",
          not (m & (rho >= 1.02)).any() and not (m & (rho <= max(0.25, pr * 1.04))).any())
    check("the soft edge only reaches outwards: 1 on the mask, 0 to 1 elsewhere, 0 in the pupil keep",
          float(soft[m].min()) == 1.0 and float(soft.max()) <= 1.0 and float(soft.min()) >= 0.0 and not (soft[rho <= max(0.25, pr * 1.04)] > 0).any())
    check("its share of the disc is between the straight cap and CAP_MAX_GROWTH times it, and under CAP_PCT[1]",
          caps[0][1] * 0.5 <= pct <= LC.CAP_MAX_GROWTH * max(caps[0][1], 1.0) + 2.0 and pct < LC.CAP_PCT[1], (pct, caps))
on = run_deglare(crop8, body8, True)
off = run_deglare(crop8, body8, False)
check("with the switch on the reply says the lid was filled: lid_pct over 0 and lid_cap [[tilt, pct]]",
      on["lid_pct"] > 0 and isinstance(on.get("lid_cap"), list) and on["lid_cap"] and on["lid_cap"][0][0] in range(60, 150), {k: on.get(k) for k in ("lid_pct", "lid_cap")})
check("with the switch off it is the reply of before: lid_pct 0 and no lid_cap", off["lid_pct"] == 0.0 and "lid_cap" not in off, {k: off.get(k) for k in ("lid_pct", "lid_cap")})
# the colour inside the straight cap against the iris at the same radius, at least 60 degrees round from it (the measure of lidcap.py's module text)
tilt, depth = c8["tilt"], c8["depth"]
N = 512
R = N * L.iris_radius_frac(body8["pad"])
ax = (np.arange(N) - N / 2 + 0.5) / R
X, Y = np.meshgrid(ax, ax)
rho, ang = np.hypot(X, Y), np.degrees(np.arctan2(Y, X)) % 360.0
cap = ((X * math.cos(math.radians(tilt)) + Y * math.sin(math.radians(tilt))) > CV.RIM - depth) & (rho > 0.3) & (rho < 0.95)
away = (np.abs((ang - tilt + 180) % 360 - 180) >= 60) & (rho > 0.3) & (rho < 0.95)
bins = np.minimum((rho / 0.05).astype(int), 19)


def off_iris(img):
    a = lab(img, N)
    ref = np.full((20, 3), np.nan)
    for bb in range(20):
        mm = away & (bins == bb) & (a[..., 0] > 3) & (a[..., 0] < 85)
        if mm.sum() >= 30:
            ref[bb] = np.median(a[mm], 0)
    have = np.nonzero(~np.isnan(ref[:, 0]))[0]
    for bb in range(20):
        if np.isnan(ref[bb, 0]):
            ref[bb] = ref[have[np.argmin(np.abs(have - bb))]]
    d = (a - ref[bins])[cap]
    return float(np.hypot(np.median(d[:, 1]), np.median(d[:, 2])))


d_photo = off_iris(crop8)
d_off = off_iris(L.b64_to_pil(off["crop"]))
d_on = off_iris(L.b64_to_pil(on["crop"]))
check(f"the photo's lid skin sits {d_photo:.1f} a*b* off his iris at its radius, the crop deglare sends to the model with the switch off {d_off:.1f} (the brown the restoration kept)",
      d_photo >= 8.0 and d_off >= 8.0, (d_photo, d_off))
check(f"with the switch on the cap of the crop is his iris' own colour: {d_on:.1f} a*b* off it (at most 3)", d_on <= 3.0, d_on)
sample, bs = fixture("sample_ai")
s_on, s_off = run_deglare(sample, bs, True), run_deglare(sample, bs, False)
check("the AI-generated sample's crop (a thin lower lid too) is filled the same way with the switch on, and is the reply of before with it off",
      s_on["lid_pct"] > 0 and s_on.get("lid_cap") and s_off["lid_pct"] == 0.0 and "lid_cap" not in s_off, (s_on.get("lid_cap"), s_off["lid_pct"]))

# ======================================================================================================== 4
section("4  what does not change")
crop0, body0 = fixture("founder_215120")
a_on, a_off = run_deglare(crop0, body0, True), run_deglare(crop0, body0, False)
check("an eye with no cap (founder_215120): the switch on gives the very same bytes and reply as the switch off",
      a_on == a_off and "lid_cap" not in a_on, sorted(set(a_on) ^ set(a_off)))
real = CV._lids
CV._lids = lambda Q: (_ for _ in ()).throw(RuntimeError("probe"))
try:
    broken = run_deglare(crop8, body8, True)
finally:
    CV._lids = real
check("a failure inside the cap leaves the crop as the switch off leaves it (never a failed deglare call)",
      broken["crop"] == off["crop"] and broken["lid_pct"] == 0.0 and "lid_cap" not in broken)
check("the module text says where the brown came from and what the switch does", all(w in read("api/_lib/lidcap.py") for w in ("chroma_lock", "SNAPEYES_LIDCAP=off", "lid_drift")))

# ============================================================================================ 5. the colour under a thin lid in the render (2026-11-26)
section("5  iris.lid_recolour: a thin lid's cap takes the iris's colour of its radius, nothing else moves")


def painted(base, fn):
    """A copy of the synthetic eye with fn(rho, th) -> (weight, rgb) painted over it."""
    a = np.asarray(base, np.float32).copy()
    N = a.shape[0]
    ax = (np.arange(N, dtype=np.float32) + 0.5 - N / 2.0) / np.float32(SI.R_FRAC * N)
    X, Y = np.meshgrid(ax, ax)
    rho, th = np.hypot(X, Y), np.degrees(np.arctan2(Y, X)) % 360.0
    w, rgb = fn(rho, th)
    a = a * (1 - w[..., None]) + np.asarray(rgb, np.float32) * w[..., None]
    return Image.fromarray(np.clip(a * (rho < 1.0)[..., None] + 0.5, 0, 255).astype(np.uint8)), rho, th


def soft(x, k=0.02):
    return np.clip(0.5 + x / k, 0.0, 1.0)


eye0 = L.mask_disk(SI.make("blue", seed=7), 1.12)
# a thin upper lid: pink skin over the top rim from 0.84 iris radii out, 80 degrees wide (about 5 percent of the disc)
lid_im, rho, th = painted(eye0, lambda r, t: (soft(r - 0.84) * soft(t - 230.0, 4.0) * soft(310.0 - t, 4.0), (198, 160, 150)))
w_lid, pct_lid = L.lid_cap_mask(lid_im)
fixed = L.lid_recolour(lid_im, lid_im)
ycc = lambda im: np.asarray(im.convert("YCbCr"), np.float32)
A, B, E0 = ycc(lid_im), ycc(fixed), ycc(eye0)
cap = (rho > 0.88) & (rho < 0.97) & (th > 240) & (th < 300)
far_ = (rho < 1.0) & ((th < 210) | (th > 330))          # every angle the cap does not reach
ref = np.median(E0[(rho > 0.88) & (rho < 0.97) & ~((th > 200) & (th < 340))][:, 1:], 0)
d0 = float(np.median(np.hypot(*(A[cap][:, 1:] - ref).T)))
d1 = float(np.median(np.hypot(*(B[cap][:, 1:] - ref).T)))
check("a thin pink lid over the top rim is found (a few percent of the disc), and its cap takes the iris's chroma of its radius: the distance to it falls to a third or less",
      w_lid is not None and 1.0 <= pct_lid <= L.LIDC_MAX_PCT and fixed is not lid_im and d1 <= d0 / 3.0, (round(pct_lid, 2), round(d0, 1), round(d1, 1)))
check("...the luminance is the render's own everywhere (its fibres), and the colour away from the cap does not move",
      float(np.abs(B[..., 0] - A[..., 0]).max()) <= 1.0 and float(np.abs(B[far_] - A[far_]).max()) == 0.0,
      (float(np.abs(B[..., 0] - A[..., 0]).max()), float(np.abs(B[far_][:, 1:] - A[far_][:, 1:]).max())))
check("a clean eye: the very object comes back (byte for byte)", L.lid_recolour(eye0, eye0) is eye0 and L.lid_cap_mask(eye0)[0] is None)
spot, _, _ = painted(eye0, lambda r, t: (np.exp(-0.5 * ((r * np.cos(np.radians(t - 270.0)) - 0.9) ** 2 + (r * np.sin(np.radians(t - 270.0))) ** 2) / 0.045 ** 2), (170, 120, 60)))
sector, _, _ = painted(eye0, lambda r, t: (soft(r - 0.32) * soft(t - 250.0, 4.0) * soft(290.0 - t, 4.0) * 0.85, (150, 100, 60)))
coll, _, _ = painted(eye0, lambda r, t: (np.exp(-0.5 * ((r - 0.47) / 0.05) ** 2) * 0.8, (140, 95, 55)))
limbal, _, _ = painted(eye0, lambda r, t: (soft(r - 0.88) * 0.6, (40, 45, 60)))
quiet = {n: L.lid_recolour(im, im) is im for n, im in (("pigment spot at the rim", spot), ("sector of heterochromia", sector), ("brown collarette", coll), ("darker limbal ring", limbal))}
check("a pigment spot at the top rim, a brown sector from the pupil to the rim, a brown collarette and a darker limbal ring are no lid: the very object comes back",
      all(quiet.values()), quiet)
# the thinnest lower lid: a light pink sliver in the outermost few percent of the radius, on a crop masked to its disc (faded to black there)
sliver, _, _ = painted(eye0, lambda r, t: (soft(r - 0.955, 0.01) * soft(t - 70.0, 4.0) * soft(110.0 - t, 4.0), (205, 170, 180)))
sliver = L.mask_disk(sliver, 1.12)
ws, ps = L.lid_cap_mask(sliver)
fs = L.lid_recolour(sliver, sliver)
S1, S0 = ycc(fs), ycc(sliver)
band_ = (rho > 0.96) & (rho < 0.985) & (th > 80) & (th < 100)
check("a thin sliver of lower lid in the outermost few percent, on the masked crop (read with the fade divided out), is found and loses its pink",
      ws is not None and fs is not sliver and float(np.median(np.hypot(*(S1[band_][:, 1:] - ref).T))) < float(np.median(np.hypot(*(S0[band_][:, 1:] - ref).T))) - 2.0,
      (round(ps, 2), float(np.median(np.hypot(*(S0[band_][:, 1:] - ref).T))), float(np.median(np.hypot(*(S1[band_][:, 1:] - ref).T)))))
big, _, _ = painted(eye0, lambda r, t: (soft(r - 0.45) * soft(t - 215.0, 4.0) * soft(325.0 - t, 4.0), (198, 160, 150)))
wb, pb = L.lid_cap_mask(big)
check("a deep lid (to 0.45 iris radii, 110 degrees: no thin lid, analyze refuses such a lid) is left as it is", wb is None and L.lid_recolour(big, big) is big, round(pb, 1))
# the fourth round (2027-01-01, a real visitor's eye: an orange patch under the upper lid): thick dark lashes over a shaded lid, darker than the iris
LASH_Y = -0.74          # the lid's lower edge, straight across (iris radii)
lid_y = lambda r, t: r * np.sin(np.radians(t))
lash_w = lambda r, t: (np.cos(np.radians(t) * 90.0) > 0.35).astype(np.float32)          # lashes: dark strokes every 4 degrees, about two fifths of the lid
lid_part, _, _ = painted(eye0, lambda r, t: (soft(LASH_Y - lid_y(r, t)), (92, 62, 48)))
lashed_im, _, _ = painted(lid_part, lambda r, t: (soft(LASH_Y - lid_y(r, t)) * lash_w(r, t), (14, 12, 14)))
lashed_im = L.mask_disk(lashed_im, 1.12)
# what a model may draw there: iris fibres, with the lid's colour put back by the chroma lock
la_out = L.chroma_lock(eye0, lashed_im)
w_la, p_la = L.lid_cap_mask(lashed_im)
la_fix = L.lid_recolour(la_out, lashed_im)
LA, LB = ycc(la_out), ycc(la_fix)
la_zone = (rho < 0.97) & (rho * np.sin(np.radians(th)) < LASH_Y - 0.05)
la0, la1 = (float(np.median(np.hypot(*(a_[la_zone][:, 1:] - ref).T))) for a_ in (LA, LB))
check("a lid in shadow under thick dark lashes is found over its whole width, and the fibres drawn over it lose its orange (the distance to the iris falls to a third or less)",
      w_la is not None and 6.0 <= p_la <= L.LIDC_MAX_PCT and la1 <= la0 / 3.0, (round(p_la, 1), round(la0, 1), round(la1, 1)))
check("...the colour away from it does not move", float(np.abs(LB[(th > 20) & (th < 160) & (rho < 1.0)] - LA[(th > 20) & (th < 160) & (rho < 1.0)]).max()) == 0.0)
only_dark, _, _ = painted(eye0, lambda r, t: (soft(LASH_Y - lid_y(r, t)) * lash_w(r, t), (14, 12, 14)))
brown_dark, _, _ = painted(painted(eye0, lambda r, t: (soft(r - 0.32) * soft(t - 250.0, 4.0) * soft(290.0 - t, 4.0) * 0.85, (110, 72, 44)))[0],
                           lambda r, t: (soft(r - 0.32) * soft(t - 250.0, 4.0) * soft(290.0 - t, 4.0) * lash_w(r, t) * 0.8, (20, 16, 16)))
check("dark strokes alone, and a brown sector with dark strokes that runs from the pupil to the rim, are no lid", L.lid_cap_mask(only_dark)[0] is None and L.lid_cap_mask(brown_dark)[0] is None,
      (L.lid_cap_mask(only_dark)[1], L.lid_cap_mask(brown_dark)[1]))
was = L.LIDC_ON
L.LIDC_ON = False
try:
    check("SNAPEYES_LIDCOLOUR=off: the very object comes back", L.lid_recolour(lid_im, lid_im) is lid_im)
finally:
    L.LIDC_ON = was
t0 = time.time()
for _ in range(3):
    L.lid_recolour(lid_im, lid_im)
ms = (time.time() - t0) / 3 * 1000
check("it costs well under half a second at 1024 px (no model call)", ms < 500, round(ms))
en = read("api/enhance.py")
check("/api/enhance re-colours every restoration after its chroma and pupil locks, on the crop the model was given",
      en.count("out = L.lid_recolour(out, base, r_frac)") == 2)
# a half-open eye (2026-11-27, the live v-mwylfr7z): an upper and a lower lid, over a fifth of the disc together
two_im, rho2, th2 = painted(eye0, lambda r, t: (np.maximum(soft(r - 0.84) * soft(t - 250.0, 4.0) * soft(290.0 - t, 4.0), soft(r - 0.66) * soft(t - 40.0, 4.0) * soft(140.0 - t, 4.0)), (198, 160, 150)))
w_two, pct_two = L.lid_cap_mask(two_im)
fixed_two = L.lid_recolour(two_im, two_im)
A2, B2 = ycc(two_im), ycc(fixed_two)
cap_up, cap_dn = (rho2 > 0.88) & (rho2 < 0.97) & (th2 > 256) & (th2 < 284), (rho2 > 0.74) & (rho2 < 0.97) & (th2 > 52) & (th2 < 128)
ref2 = np.median(E0[(rho > 0.70) & (rho < 0.97) & ((th < 15) | (th > 345) | ((th > 165) & (th < 195)))][:, 1:], 0)
dist = lambda Z, m_: float(np.median(np.hypot(*(Z[m_][:, 1:] - ref2).T)))
was_max = L.LIDC_MAX_PCT
L.LIDC_MAX_PCT = 20.0
try:
    w_old, pct_old = L.lid_cap_mask(two_im)
    same_old = L.lid_recolour(two_im, two_im) is two_im
finally:
    L.LIDC_MAX_PCT = was_max
check("a half-open eye, an upper and a lower lid over %.1f percent of the disc together: both caps take the iris's chroma (the distance to it falls to a third or less on each: %.1f to %.1f, %.1f to %.1f); "
      "with the bound of 20 percent it had until 2026-11-27 the same eye was left with its lids' colour" % (pct_two, dist(A2, cap_up), dist(B2, cap_up), dist(A2, cap_dn), dist(B2, cap_dn)),
      w_two is not None and 20.0 < pct_two <= L.LIDC_MAX_PCT == 35.0 and fixed_two is not two_im and dist(B2, cap_up) <= dist(A2, cap_up) / 3.0 and dist(B2, cap_dn) <= dist(A2, cap_dn) / 3.0
      and w_old is None and abs(pct_old - pct_two) < 0.01 and same_old, (round(pct_two, 2), w_old is None, same_old))

# ============================================================================================ 6. the colour and level under a reflection the deglare left (2026-11-26)
section("6  iris.glare_recolour: a reflection left in the render takes the iris's colour and level, light tissue and the lid stay")


def blob(r0, r1, a0, a1, k=0.03, ka=5.0):
    return lambda r, t: (soft(r - r0, k) * soft(r1 - r, k) * soft(t - a0, ka) * soft(a1 - t, ka))


def mixed(base, wfn, rgb, amt):
    return painted(base, lambda r, t: (wfn(r, t) * amt, rgb))[0]


brown = L.mask_disk(SI.make("amber", seed=11), 1.12)
greeng = L.mask_disk(SI.make("green", seed=12), 1.12)
rf_ = L.iris_radius_frac(1.12)
grey_over = mixed(brown, blob(0.62, 0.92, 150.0, 200.0), (128, 128, 128), 0.75)          # a dim room reflection: grey over a brown iris
wash = mixed(greeng, blob(0.66, 0.96, 300.0, 345.0), (222, 226, 214), 0.75)              # the halo of a window: a light, flat wash
fg = L.glare_recolour(grey_over, grey_over, rf_)
fw = L.glare_recolour(wash, wash, rf_)
lab = lambda im: L.srgb_to_lab(np.asarray(im, np.float32))
Cab = lambda a: np.hypot(a[..., 1], a[..., 2])
gz = (rho > 0.68) & (rho < 0.88) & (th > 160) & (th < 190)
wz = (rho > 0.72) & (rho < 0.92) & (th > 310) & (th < 335)
ring_g = (rho > 0.68) & (rho < 0.88) & ((th < 120) | (th > 240))
ring_w = (rho > 0.72) & (rho < 0.92) & (th > 30) & (th < 250)
Lb, Lg, Lw0, Lw1, Lgr = lab(brown), lab(fg), lab(wash), lab(fw), lab(greeng)
check("a grey overlay on a brown iris is found and takes the iris's colour: its chroma back to within a third of the ring's",
      fg is not grey_over and float(np.median(Cab(Lg)[gz])) >= 0.67 * float(np.median(Cab(Lb)[ring_g])),
      (float(np.median(Cab(lab(grey_over))[gz])), float(np.median(Cab(Lg)[gz])), float(np.median(Cab(Lb)[ring_g]))))
check("a light featureless wash on a green-grey iris is found, its level brought down toward the ring's, never below it",
      fw is not wash and float(np.median(Lw1[..., 0][wz])) < float(np.median(Lw0[..., 0][wz])) - 8.0
      and float(np.median(Lw1[..., 0][wz])) >= float(np.median(Lgr[..., 0][ring_w])) - 3.0,
      (float(np.median(Lw0[..., 0][wz])), float(np.median(Lw1[..., 0][wz])), float(np.median(Lgr[..., 0][ring_w]))))
guards = {
    "pale collarette": mixed(greeng, lambda r, t: np.exp(-0.5 * ((r - 0.47) / 0.04) ** 2), (230, 225, 200), 0.6),
    "light crypt rims": mixed(greeng, lambda r, t: sum(np.exp(-0.5 * ((r * np.cos(np.radians(t - a)) - rr) ** 2 + (r * np.sin(np.radians(t - a))) ** 2) / 0.02 ** 2)
                                                       for a, rr in ((20, 0.7), (110, 0.8), (200, 0.65), (290, 0.75))), (235, 230, 210), 0.8),
    "whitish sector": mixed(greeng, blob(0.33, 0.99, 250.0, 285.0), (215, 218, 210), 0.65),
    "grey sector": mixed(brown, blob(0.33, 0.99, 60.0, 95.0), (120, 120, 120), 0.65),
    "pigment spot": mixed(greeng, lambda r, t: np.exp(-0.5 * ((r * np.cos(np.radians(t - 40)) - 0.75) ** 2 + (r * np.sin(np.radians(t - 40))) ** 2) / 0.05 ** 2), (120, 70, 30), 0.9),
    "lighter limbal ring": mixed(greeng, lambda r, t: soft(r - 0.88), (200, 205, 195), 0.5),
    "light cream tissue (more colourful than the ring)": mixed(greeng, blob(0.62, 0.92, 20.0, 60.0), (235, 215, 120), 0.6),
}
left = {k: L.glare_recolour(im, im, rf_) is im for k, im in guards.items()}
check("a pale collarette, light crypt rims, a whitish and a grey sector, a pigment spot, a lighter limbal ring and light cream tissue are left alone (the very object)",
      all(left.values()), left)
huge = mixed(greeng, blob(0.5, 0.99, 90.0, 300.0), (222, 226, 214), 0.75)
check("a reflection over a third of the disc is a retake, not a fill: left alone", L.glare_recolour(huge, huge, rf_) is huge)
check("a clean eye: the very object comes back", L.glare_recolour(greeng, greeng, rf_) is greeng and L.glare_recolour(eye0, eye0, rf_) is eye0)
# the lid is excluded by its own mask, whatever ran before: the lid eye of section 5, not recoloured first
wl_, _ = L.glare_veil_mask(lid_im, lid_im, rf_)
lidz = np.asarray(Image.fromarray(w_lid).resize(lid_im.size), np.float32) > 0.05 if w_lid is not None else np.zeros(lid_im.size, bool)
glz = np.zeros(lid_im.size[::-1], bool) if wl_ is None else np.asarray(Image.fromarray(wl_).resize(lid_im.size), np.float32) > 0.05
check("the thin lid's cap is excluded explicitly (lid_cap_mask), not left to the lid step having run first", not (glz & lidz).any(), int((glz & lidz).sum()))
was = L.GLRC_ON
L.GLRC_ON = False
try:
    check("SNAPEYES_GLARECOLOUR=off: the very object comes back", L.glare_recolour(wash, wash, rf_) is wash)
finally:
    L.GLRC_ON = was
t0 = time.time()
for _ in range(3):
    L.glare_recolour(wash, wash, rf_)
gms = (time.time() - t0) / 3 * 1000
check("it costs under 0.3 s at 1024 px (no model call)", gms < 300, round(gms))
check("/api/enhance and a master without a preview run it right after the lid step",
      read("api/enhance.py").count("out = L.lid_recolour(out, base, r_frac)   # where a thin lid covered the iris, the iris's colour, never the lid's skin (2026-11-26)\n"
                                   "        out = L.lid_rim_cracks(out, base, r_frac)   # and the cracks the model drew into a thin lower lid's rim sliver lifted out (2026-11-26)\n"
                                   "        out = L.glare_recolour(out, base, r_frac)") == 2
      and "out = L.glare_recolour(out, base, r_frac)" in read("api/master_eye.py"))

# ============================================================================================ 7. the cracks in a thin lower lid's rim sliver (2026-11-26)
section("7  iris.lid_rim_cracks: the dark lines the model drew into a thin lower lid's rim sliver are lifted out; a clean rim, the upper cap and the limbal ring stay")
from PIL import ImageDraw  # noqa: E402


def cracked(im, seed=3, a0=76.0, a1=104.0, r0=0.955, r1=0.972):
    """A render of im with thin dark cracks drawn across the rim band (r0..r1 iris radii, a0..a1 degrees: on the light sliver itself), and the mask of
    the cracks. Cracks over the iris further in than the lid itself are not the step's business (its own depth bound and light test)."""
    rng = np.random.default_rng(seed)
    N = im.size[0]
    R = SI.R_FRAC * N
    m = Image.new("L", im.size, 0)
    dm = ImageDraw.Draw(m)
    for _ in range(9):
        t, r = np.radians(rng.uniform(a0, a1)), rng.uniform(r0, r1)
        pts = []
        for _ in range(7):
            pts.append((N / 2 + r * R * np.cos(t), N / 2 + r * R * np.sin(t)))
            t += np.radians(rng.uniform(-1.6, 1.6)); r = float(np.clip(r + rng.uniform(-0.012, 0.012), r0, r1))
        dm.line(pts, fill=255, width=2)
    k = np.asarray(m, np.float32)[..., None] / 255.0
    a = np.asarray(im, np.float32)
    return Image.fromarray(np.clip(a * (1 - 0.62 * k) + 0.5, 0, 255).astype(np.uint8)), k[..., 0] > 0.5


Yof = lambda im: np.asarray(im.convert("YCbCr"), np.float32)[..., 0]
sl_src = sliver                                         # the photo: the light pink sliver of section 5 (masked crop), no cracks
sl_out, crack = cracked(sliver)                         # the render: the same with the model's cracks in it
lr = L.lid_recolour(sl_out, sl_src)
rc = L.lid_rim_cracks(lr, sl_src)
clean = L.lid_recolour(sliver, sl_src)
gap0 = float((Yof(clean) - Yof(lr))[crack].mean())
gap1 = float((Yof(clean) - Yof(rc))[crack].mean())
S2 = ycc(rc)
cdist = lambda X: float(np.median(np.hypot(*(X[band_][:, 1:] - ref).T)))
check("a cracked pink sliver loses its colour (lid_recolour) and its cracks (lid_rim_cracks): the cracks come up to within a third of the clean sliver's brightness",
      rc is not lr and L.rim_sliver_weight(sl_src, SI.R_FRAC) is not None and gap0 > 20.0 and gap1 <= gap0 / 3.0 and cdist(S2) < cdist(ycc(sl_out)) - 2.0,
      (round(gap0, 1), round(gap1, 1), round(cdist(ycc(sl_out)), 1), round(cdist(S2), 1)))
uncr = (rho < 1.0) & ~crack
ring_band = (rho > 0.90) & (rho < 0.97) & (th > 80) & (th < 100)
check("...only the cracks move: the rest of the sliver stays within a few levels of the render (the grain is kept), and the chroma is the render's",
      float(np.median(np.abs(Yof(rc) - Yof(lr))[ring_band & ~crack])) <= 2.0 and float(np.abs(S2[..., 1:] - ycc(lr)[..., 1:]).max()) <= 2.0,
      (float(np.median(np.abs(Yof(rc) - Yof(lr))[ring_band & ~crack])), float(np.abs(S2[..., 1:] - ycc(lr)[..., 1:]).max())))
away = (rho < 0.85) | ((th < 50) | (th > 130))
check("...and nothing away from the sliver moves (inside 0.85 iris radii, and every angle the sliver's run does not reach: byte for byte)",
      bool((np.asarray(rc)[away] == np.asarray(lr)[away]).all()))
cl_out, _ = cracked(eye0)
check("a clean rim (no lid in the photo) is not touched even with cracks in the render: the very object comes back",
      L.lid_rim_cracks(cl_out, eye0) is cl_out and L.lid_rim_cracks(eye0, eye0) is eye0)
up_out, _ = cracked(lid_im, a0=246.0, a1=294.0)
check("the upper cap (found by the outer band, where the model drew fibres) is no rim sliver: the very object comes back",
      L.rim_sliver_weight(lid_im, SI.R_FRAC) is None and L.lid_rim_cracks(up_out, lid_im) is up_out)
lim_src, _, _ = painted(eye0, lambda r, t: (soft(r - 0.86) * 0.55, (40, 45, 60)))
lim_src, _, _ = painted(lim_src, lambda r, t: (soft(r - 0.955, 0.01) * soft(t - 70.0, 4.0) * soft(110.0 - t, 4.0), (205, 170, 180)))
lim_src = L.mask_disk(lim_src, 1.12)
lim_out, lcrack = cracked(lim_src)
lim_fix = L.lid_rim_cracks(L.lid_recolour(lim_out, lim_src), lim_src)
lim_ref = L.lid_recolour(lim_src, lim_src)
sector = (th > 82) & (th < 98)
prof = lambda im: [float(np.median(Yof(im)[sector & ~lcrack & (rho >= a) & (rho < a + 0.02)])) for a in (0.80, 0.86, 0.90, 0.94)]
pf, pr = prof(lim_fix), prof(lim_ref)
check("a darker limbal ring stays: under the sliver the brightness by radius is the crack-free render's (within 3 levels), still darker at the ring than further in",
      lim_fix is not lim_src and max(abs(x - y) for x, y in zip(pf, pr)) <= 3.0 and pf[2] < pf[0] - 10.0, ([round(x) for x in pf], [round(x) for x in pr]))
was = L.RIMC_ON
L.RIMC_ON = False
try:
    check("SNAPEYES_RIMCRACKS=off: the very object comes back", L.lid_rim_cracks(lr, sl_src) is lr)
finally:
    L.RIMC_ON = was
check("anything that fails gives the render back as it was", L.lid_rim_cracks("not a picture", sl_src) == "not a picture")
t0 = time.time()
for _ in range(3):
    L.lid_rim_cracks(lr, sl_src)
rms = (time.time() - t0) / 3 * 1000
check("it costs under 0.4 s at 1024 px (no model call)", rms < 400, round(rms))
check("/api/enhance (both modes) and a master without a preview run it right after the lid step",
      read("api/enhance.py").count("out = L.lid_recolour(out, base, r_frac)   # where a thin lid covered the iris, the iris's colour, never the lid's skin (2026-11-26)\n        out = L.lid_rim_cracks(out, base, r_frac)") == 2
      and "out = L.lid_rim_cracks(out, base, r_frac)" in read("api/master_eye.py"))

# ============================================================================================ 8. a rim sliver followed to its real ends (2026-11-26)
section("8  the thin tail: a rim sliver goes on along the rim while the outermost band shows faint skin; never from a thin mark alone")
PINK = (205, 170, 180)
# the photo: the sliver of section 5 (70..110 degrees, from 0.955 iris radii) and beyond it a thinner tail (110..135, from 0.975: too thin for the width tests)
tail_src, _, _ = painted(eye0, lambda r, t: (soft(r - 0.955, 0.01) * soft(t - 70.0, 4.0) * soft(110.0 - t, 2.0), PINK))
tail_src, _, _ = painted(tail_src, lambda r, t: (soft(r - 0.975, 0.006) * soft(t - 108.0, 2.0) * soft(135.0 - t, 3.0), PINK))
tail_src = L.mask_disk(tail_src, 1.12)
dt = {}
wt, pt = L.lid_cap_mask(tail_src, debug=dt)
tail_deg = [int(b * 2) for b in np.nonzero(dt.get("tail", np.zeros(1, bool)))[0]]
check("a sliver with a thinner tail beyond it: the sliver is found by the rules and the tail is followed along the rim past its end (110 degrees) to about 135",
      wt is not None and sum(1 for d_ in tail_deg if d_ > 112) >= 6 and 126 <= max(tail_deg) <= 138 and pt <= L.LIDC_MAX_PCT, (tail_deg, round(pt, 2)))
# the render: the model draws the lid as a light band wider than the photo's thin tail, and cracks across it
tail_band, _, _ = painted(tail_src, lambda r, t: (soft(r - 0.945, 0.01) * soft(t - 112.0, 3.0) * soft(132.0 - t, 3.0) * 0.8, PINK))
tail_band = L.mask_disk(tail_band, 1.12)
tail_out, tcrack = cracked(tail_band, seed=5, a0=116.0, a1=128.0, r0=0.955, r1=0.972)
tl = L.lid_recolour(tail_out, tail_src)
tr = L.lid_rim_cracks(tl, tail_src)
tclean = L.lid_recolour(tail_band, tail_src)
tband = (rho > 0.975) & (rho < 0.99) & (th > 118) & (th < 130)
T0, T1 = ycc(tail_out), ycc(tr)
tg0, tg1 = float((Yof(tclean) - Yof(tl))[tcrack].mean()), float((Yof(tclean) - Yof(tr))[tcrack].mean())
check("...the thin pink tail is recoloured (its chroma comes to the ring's) and the cracks drawn over it are lifted (to within a third of the clean render)",
      float(np.median(np.hypot(*(T1[tband][:, 1:] - ref).T))) < float(np.median(np.hypot(*(T0[tband][:, 1:] - ref).T))) - 2.0 and tg0 > 15.0 and tg1 <= tg0 / 3.0,
      (round(float(np.median(np.hypot(*(T0[tband][:, 1:] - ref).T))), 1), round(float(np.median(np.hypot(*(T1[tband][:, 1:] - ref).T))), 1), round(tg0, 1), round(tg1, 1)))
mark, _, _ = painted(eye0, lambda r, t: (soft(r - 0.975, 0.006) * soft(t - 108.0, 2.0) * soft(135.0 - t, 3.0), PINK))
mark = L.mask_disk(mark, 1.12)
mark_out, _ = cracked(mark, seed=5, a0=116.0, a1=130.0, r0=0.93, r1=0.972)
check("the same thin pink mark at the rim with no sliver it could grow from is left alone: no cap, the very object back from both steps",
      L.lid_cap_mask(mark)[0] is None and L.lid_recolour(mark_out, mark) is mark_out and L.lid_rim_cracks(mark_out, mark) is mark_out)
check("the upper cap of section 5 grows no tail (only a rim sliver does), and the guards stay: a darker limbal ring, a pigment spot at the rim and a clean eye come back as the very object",
      not L.lid_cap_mask(lid_im, debug=(du := {}))[0] is None and not du["tail"].any()
      and all(L.lid_recolour(im, im) is im and L.lid_rim_cracks(im, im) is im for im in (limbal, spot, eye0)))

ok = sum(RESULTS)
print(f"\n{ok} of {len(RESULTS)} passed")
sys.exit(0 if ok == len(RESULTS) else 1)
