# -*- coding: utf-8 -*-
"""The join of the infinity (api/_lib/styles/collision/flow.py, 2027-01-02): what the owner asked for with three studio pictures, as numbers, on the synthetic irises of
synth_iris.py. Clean Infinity, Collision Infinity and Infinity Chain draw it for a customer; the woven lens of before is held by test_goldens_collision.py.
No network, no model, no real eye:
    section 1  what the pictures asked for: big irises with one pupil size, lit to the rim, no black valley and no step where they join, one in front at the top, the other below
    section 2  the disc: only its light is evened (never its colour), a wide or an off centre pupil is brought to the same circle, a cat's slit keeps its shape
    section 3  every count and canvas the registry offers passes the whole self check
    section 4  the plan, the preview and the master: the same choices, the same picture at twice the size, the older plans drawn as they were
Run by suites/run_main.sh as the entry v3inf (SNAPEYES_REPO names the checkout)."""
import hashlib
import os
import sys

REPO = os.environ.get("SNAPEYES_REPO") or sys.exit("SNAPEYES_REPO is not set: run suites/run_main.sh")
HERE = os.path.dirname(os.path.abspath(__file__))
for k in list(os.environ):
    if k.startswith("SNAPEYES_") and k not in ("SNAPEYES_REPO", "SNAPEYES_SP"):
        os.environ.pop(k)
os.environ["SNAPEYES_TICKET_SECRET"] = "test-only"
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "api"))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import collision_cases as CC  # noqa: E402
import synth_iris as SI  # noqa: E402
from _lib import catalogue as CT  # noqa: E402
from _lib.styles import core as C, collision as CX, pupil as PUPM  # noqa: E402
from _lib.styles.collision import engine as E, flow as FW, scenes as CL  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <- {str(detail)[:700]}"), flush=True)


def section(title):
    print(f"\n== {title}", flush=True)


IR = {}


def eye(name):
    if name not in IR:
        IR[name] = C.Iris(CC.fixture_bytes(name), name)
    return IR[name]


def rgb(r):
    return np.asarray((r.img if hasattr(r, "img") else r).convert("RGB"), np.float32)


def render(design, names, fmt="3:2", size=1024, clean=True, **kw):
    return CX.render(design, [eye(n) for n in names], fmt, size, None, None, "dark", clean, kw.pop("opts", None), None, **kw)


def luma(a):
    return a @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def frame(r, link=0):
    """The coordinates of a contact on the canvas: s along the line of the centres, t up to the side where the first iris is in front, both in R."""
    ru = r.scene.rules[link]
    a, b = r.discs[ru.a], r.discs[ru.b]
    H, W = r.img.size[1], r.img.size[0]
    R = (a.R + b.R) / 2
    ux, uy = (b.cx - a.cx), (b.cy - a.cy)
    d = np.hypot(ux, uy)
    ux, uy = ux / d, uy / d
    side = 1.0 if link % 2 == 0 else -1.0
    X, Y = np.meshgrid(np.arange(W) + 0.5 - (a.cx + b.cx) / 2, np.arange(H) + 0.5 - (a.cy + b.cy) / 2)
    return (X * ux + Y * uy) / R, (X * uy - Y * ux) * side / R, R, d / R


# ============================================================================================ 1
section("1. what the three studio pictures asked for")
check("the production option of the family is the new join, and the three styles that draw it are the plain pair, the pair with powder and the chain (drawn without powder)",
      CX.PRODUCTION["join"] == "flow" and {s: (CT.ENGINE[s]["engine"]["design"], bool(CT.ENGINE[s]["engine"].get("clean"))) for s in ("duo.clean", "duo.collision_infinity", "grp.chain")}
      == {"duo.clean": ("infinity", True), "duo.collision_infinity": ("infinity", False), "grp.chain": ("chain", True)})
PAIRS = (("blue", "green"), ("grey", "amber"), ("blue", "brown"))
new = {p: render("infinity", p) for p in PAIRS}
old = {p: render("infinity", p, opts=CC.WOVEN) for p in PAIRS}


def span(r):
    lit = luma(rgb(r)) > 6
    xs = np.nonzero(lit.any(0))[0]
    return (xs[-1] - xs[0]) / r.img.size[0]


check("the pair fills nine tenths of the width (it filled about seven)", all(0.88 <= span(r) <= 0.93 for r in new.values()) and all(span(r) < 0.80 for r in old.values()),
      ([round(span(r), 3) for r in new.values()], [round(span(r), 3) for r in old.values()]))


def between(r):
    """The darkest place of the way from one pupil to the other, against the light of the two irises: a short smooth of the luminance along the axis."""
    s, t, R, d = frame(r)
    Y = luma(rgb(r))
    half = d / 2
    bins = np.linspace(-(half - 0.36), half - 0.36, 24)
    m = [float(Y[(np.abs(s - c) < 0.02) & (np.abs(t) < 0.10)].mean()) for c in bins]
    body = float(np.median(Y[(np.hypot(s + half, t) > 0.4) & (np.hypot(s + half, t) < 0.9) & (s < -half)])), float(np.median(Y[(np.hypot(s - half, t) > 0.4) & (np.hypot(s - half, t) < 0.9) & (s > half)]))
    return min(m) / min(body)


bt = {p: (round(between(new[p]), 2), round(between(old[p]), 2)) for p in PAIRS}
check("no black valley crosses the way from one pupil to the other: its darkest place keeps at least half of the light of the darker iris", all(a >= 0.5 for a, _ in bt.values()), bt)


def step(r):
    """The largest change of colour over 0.06 R along the join's height, in the middle of the lens: what the eye reads as a cut across the picture."""
    s, t, R, d = frame(r)
    a = rgb(r)
    ts = np.arange(-0.5, 0.5, 0.06)
    m = np.array([a[(np.abs(s) < 0.10) & (np.abs(t - c) < 0.03)].mean(0) for c in ts])
    whole = np.abs(m[-3:].mean(0) - m[:3].mean(0)).max()
    return float(np.abs(np.diff(m, axis=0)).max() / max(whole, 20.0))


st = {p: (round(step(new[p]), 2), round(step(old[p]), 2)) for p in PAIRS}
check("one iris flows into the other: over a sixteenth of the radius the colour never moves more than a third of the whole way (the woven lens crossed most of it at once)",
      all(a <= 0.36 for a, _ in st.values()) and all(a < b for a, b in st.values()), st)


def front(r, link=0):
    """Whose colours the two ends of the lens have: +1 the first iris, -1 the second, at the side where the first should be in front and at the other."""
    s, t, R, d = frame(r, link)
    a = rgb(r)
    ru = r.scene.rules[link]
    col = [np.median(r.discs[k].g[C.zone_mask(r.discs[k]) if hasattr(C, "zone_mask") else np.hypot(*np.meshgrid(*(np.linspace(-1, 1, r.discs[k].g.shape[0]),) * 2)) < 0.8].astype(np.float32), 0) for k in (ru.a, ru.b)]
    half = d / 2
    lens = (np.hypot(s + half, t) < 0.88) & (np.hypot(s - half, t) < 0.88)
    out = []
    for sg in (1, -1):
        m = a[lens & (t * sg > 0.32)].mean(0)
        out.append(1 if np.linalg.norm(m / (m.sum() + 1) - col[0] / (col[0].sum() + 1)) < np.linalg.norm(m / (m.sum() + 1) - col[1] / (col[1].sum() + 1)) else -1)
    return out


ch = render("chain", ("blue", "amber", "green"))
check("the first iris is in front at the top, the second below, and a chain turns over at every link", all(front(r) == [1, -1] for r in new.values()) and front(ch, 0) == [1, -1] and front(ch, 1) == [1, -1]
      and ch.comp.frame(0, ch.scene.rules[0])[4][1] < 0 < ch.comp.frame(1, ch.scene.rules[1])[4][1], ([front(r) for r in new.values()], front(ch, 0), front(ch, 1)))

# ============================================================================================ 2
section("2. the disc of an iris before the join")
wide = render("infinity", ("wide", "green"))


def pupil_radius(r, k):
    d = r.discs[k]
    Y = luma(rgb(r))
    yy, xx = np.ogrid[:Y.shape[0], :Y.shape[1]]
    q = ((xx + 0.5 - d.cx) ** 2 + (yy + 0.5 - d.cy) ** 2) < (0.55 * d.R) ** 2
    side = (xx + 0.5 - d.cx) * (-1 if k == 0 else 1) > 0                       # the half away from the partner
    return float(np.sqrt(2 * (q & side & (Y < 14)).sum() / np.pi) / d.R)


pr = [round(pupil_radius(r, k), 3) for r in (wide, new[("blue", "green")]) for k in (0, 1)]
check("every pupil is drawn at the same size, 0.30 of the iris, a pupil of 0.52 as well: no pair falls back to the Kiss for a wide pupil any more",
      all(abs(v - FW.PUPIL) < 0.025 for v in pr) and wide.info["design_used"] == "infinity" and not wide.info["overlap_fallback"] and abs(wide.info["d_over_R"][0] - FW.D_PAIR) < 0.01, pr)
g = np.asarray(SI.make("green", seed=3).convert("RGB").resize((512, 512), Image.LANCZOS))[28:484, 28:484].copy()
gain = FW._even(g, 0.27)
x, y = FW._grid(g.shape[0])
rho = np.sqrt(x * x + y * y)
check("the light of the rim is lifted by one factor for the three colours, so a colour never changes: the factor is 1 inside 0.66 of the radius and never more than it may be",
      gain.ndim == 2 and float(np.abs(gain[rho < 0.64] - 1).max()) < 0.01 and gain.min() >= 0.999 and gain.max() <= FW.LIFT_MAX ** FW.LIFT + 1e-3, (gain.min(), gain.max()))
off = np.roll(g, (18, -24), (0, 1))
po = PUPM.analyse(off)
op, dark = FW.prepare(off, po)
pn = PUPM.analyse(dark)
check("a pupil that is not in the middle is brought there, and its ragged edge does not set its shape", abs(po["cx"]) > 0.05 and max(abs(pn["cx"]), abs(pn["cy"])) < 0.02 and abs(pn["rp"] - FW.PUPIL) < 0.02, (po["cx"], po["cy"], pn["cx"], pn["cy"], pn["rp"]))
n_ang = len(po["r_theta"])
ang = (np.arange(n_ang) + 0.5) * 2 * np.pi / n_ang
slit = dict(po, cls="slit", cx=0.0, cy=0.0, r_theta=(0.10 * 0.34 / np.sqrt((0.34 * np.cos(ang)) ** 2 + (0.10 * np.sin(ang)) ** 2)).astype(np.float32), rp=0.18)
m = np.ones((400, 400, 3), np.uint8) * 90
xx, yy = FW._grid(400)
m[((xx / 0.10) ** 2 + (yy / 0.34) ** 2) < 1] = 3
_, sd = FW.prepare(m, slit)
blk = luma(sd.astype(np.float32)) < 20
blk &= np.hypot(xx, yy) < 0.6
w_, h_ = (np.nonzero(blk.any(0))[0].size / 400, np.nonzero(blk.any(1))[0].size / 400)
check("a cat's slit stays a slit", h_ / w_ > 2.6, (w_, h_))
bar = C.Iris(SI.png_bytes("dark_brown_bar"), "bar")
try:
    CX.render("infinity", [bar, eye("blue")], "3:2", 256, clean=True)
    refused = None
except E.NotOffered as e:
    refused = e.why
check("a horse's bar pupil is still refused (no iris may lie over it)", refused == "bar_pupil", refused)

# ============================================================================================ 3
section("3. everything the registry offers")
KINDS = ("blue", "brown", "green", "grey", "amber", "wide")
bad, n_all = [], 0
for sid in ("duo.clean", "duo.collision_infinity", "grp.chain"):
    lo, hi = CT.eyes_range(sid)
    for n in range(lo, hi + 1):
        for cv in CX.canvases_for(sid, n):
            pv = CX.preview([eye(k) for k in KINDS[:n]], {"style": sid, "eyes": n, "layout": CT.layouts_for(sid, n)[0], "canvas": cv}, size=512, check=True)
            n_all += 1
            if not pv.selfcheck["ok"] or pv.log.get("join") != "flow":
                bad.append((sid, n, cv, {k: v for k, v in pv.selfcheck["checks"].items() if not v["ok"]}))
check(f"every eye count and canvas ({n_all}) passes the whole self check: the iris outside the join is its prepared disc to the pixel, no pupil is painted over, every iris keeps its share", not bad and n_all >= 16, bad[:3])
check("the chain is offered for three and four eyes, for a customer's set of any quality, and not for five or six (they stay in the laboratory)",
      [CT.ceiling("grp.chain", n) for n in (3, 4, 5, 6)] == ["live", "live", "lab", "lab"] and CT.gate_policy("grp.chain") == "advisory")
t2 = CX.selfcheck(new[("blue", "green")], "infinity", ["x"], None, None)["checks"]["t2"]["ok"]
spoiled = render("infinity", ("blue", "green"))
i8 = spoiled.img8
d0 = spoiled.discs[1]
i8[int(d0.cy) - 6:int(d0.cy) + 6, int(d0.cx) - 6:int(d0.cx) + 6] = 120
check("... and the pupil check can fail: a light painted into a pupil is found", t2 and not CX.selfcheck(spoiled, "infinity", ["x"], None, None)["checks"]["t2"]["ok"])
named = CX.render("chain", [eye(k) for k in KINDS[:3]], "3:2", 512, ["Anna", "Max", "Ona"], None, "dark", True)
check("names join with an infinity sign, under the chain as under the pair", named.info["text"] == ["ANNA \u221e MAX \u221e ONA"], named.info["text"])

# ============================================================================================ 4
section("4. the plan, the preview and the master")
two = [eye("blue"), eye("green")]
spec = {"style": "duo.clean", "eyes": 2, "opts": {}}
rs, rs_eyes = CX.resolve(spec, None), CX.resolve(spec, None, eyes=two)
pv = CX.preview(two, spec, size=512)
check("the plan with the eyes makes the preview's own choices and seed; without them the distance is known all the same (one for every pair)",
      rs_eyes["decided"] and str(pv.seed) == rs_eyes["seed"] and pv.log["frozen"] == rs_eyes["frozen"] and rs["design_used"] == rs_eyes["design_used"] == "infinity" and rs["fallback"] is None
      and abs(rs["d_over_R"] - FW.D_PAIR) < 1e-6, (rs["d_over_R"], rs_eyes["frozen"], pv.log["frozen"]))
big = CX.preview(two, dict(spec, frozen=rs_eyes["frozen"]), size=2048)
small = CX.preview(two, dict(spec, frozen=rs_eyes["frozen"]), size=1024)
A = np.asarray(big.img.convert("RGB").resize(small.img.size, Image.BOX), np.float32)
dm = float(np.abs(A - rgb(small)).mean())
check("the picture at twice the size is the same picture (the mean difference under 1.5 of 255), from the same seed", dm < 1.5 and big.seed == small.seed, dm)
sha = lambda r: hashlib.sha256(np.asarray(r.img.convert("RGB")).tobytes()).hexdigest()
check("the same eyes give the same picture, byte for byte", sha(render("infinity", ("blue", "green"))) == sha(new[("blue", "green")]))
p_stack = CX.render("infinity", two, "3:2", 256, frozen={"fallback": None, "lens": "stack"}, clean=True)
p_kiss = CX.render("infinity", two, "3:2", 256, frozen={"fallback": "overlap_fallback", "hairline": []}, clean=True)
check("a plan that froze the stacked lens or the Kiss geometry of before is drawn with them, never as another picture", p_stack.info["design_used"] == "stack" and p_kiss.info["design_used"] == "kiss"
      and "join" not in p_stack.info and "join" not in p_kiss.info, (p_stack.info["design_used"], p_kiss.info["design_used"]))
check("the sizes of the scenes of before are untouched (the recordings of the woven lens stand on them)", CL.pair_scene("3:2", 1024, 1.3, kind="clean").R[0] != CL.pair_scene("3:2", 1024, 1.3, kind="clean", flow=True).R[0]
      and abs(CL.pair_scene("3:2", 1024, 1.3, kind="clean").R[0] - 0.315 * CL.canvas_size("3:2", 1024)[1]) < 1e-6)

n, m = sum(RESULTS), len(RESULTS)
print(f"\n{n} of {m} passed")
sys.exit(0 if n == m else 1)
