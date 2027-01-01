# -*- coding: utf-8 -*-
"""The iris finish of the v3 engine (api/_lib/styles/core.py finish_iris, the owner's choice of 2026-10-27: "dabar geriau", "manau daug geriau", and no
highlight dots in the pupil). Every style of every family draws its iris from Iris.graded, and graded is the studio grade with this finish on top, so the
golden suites pin the engine with the finish OFF (they set core.IRIS_FINISH = False) and this suite guards the finish itself:

  1. the parameters the owner approved (no gloss; since 2026-12-10 his softer look: core.LOOK and the softer FIN), and the switch: a constant, on
  2. the finish on the drawn grade (core.LOOK) of three synthetic eyes: outside the disc nothing changes, inside it does, the iris is clearer (more local
     contrast) but far softer than the look of 2026-10-27, no colour is added, the limbal band is darker than the grade left it but no dark ring, the pupil
     no lighter; deterministic, a fresh Iris of the same bytes gives the same bytes
  2c. the softer look (2026-12-10): the drawn grade is the grade with LOOK's numbers, measurements keep the old grade, the golden switch turns both off,
     Lens draws from the drawn grade too
  3. a master: a disc above FIN_R_CAP is finished on a reduced copy and the change brought up; it is within a level or so of finishing at full size,
     costs less, and reduced to the preview's size it is the preview's finish drawn finer
  4. the edge mode (FIN "edge", on for Powder Burst only): off by default and then the approved finish to the byte; on, the iris' last band gets no
     bright overshoot from the black round the disc (it read as a glass rim at Powder Burst's limb), the iris inside 0.88 R is unchanged, and a master
     is its preview drawn finer
No network, no image model, no real eye in the repository (the eyes are procedural: synth_iris).
    python test_iris_finish.py   prints PASS/FAIL per check, "N of M passed"; exits 1 on any failure. Run by suites/run_main.sh as v3finish."""
import hashlib
import os
import sys
import time

REPO = os.environ.get("SNAPEYES_REPO") or sys.exit("SNAPEYES_REPO is not set: run suites/run_main.sh")
HERE = os.path.dirname(os.path.abspath(__file__))
API = os.path.join(REPO, "api")
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <- {str(detail)[:700]}"), flush=True)


def section(title):
    print(f"\n== {title}", flush=True)


for k in list(os.environ):
    if k.startswith(("VERCEL", "SNAPEYES_", "STRIPE_", "RESEND_", "CRON_", "LEGAL_", "STYLE_", "GEMINI", "AWS_", "NOW_", "LAMBDA_", "STORE_")):
        if k not in ("SNAPEYES_REPO", "SNAPEYES_SP"):
            os.environ.pop(k)
sys.path.insert(0, API)
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from _lib import iris as L  # noqa: E402
from _lib.styles import core as C  # noqa: E402
import synth_iris as SI  # noqa: E402

EYES = ("blue_round", "dark_brown_round", "grey_round")

# ============================================================================================ 1. the parameters and the switch
section("1. the parameters and the switch")
check("the finish is on", C.IRIS_FINISH is True)
# 2026-12-10: the owner's softer look ("švelniau", chosen on sheets of 8 visitors' eyes: the finish of 2026-10-27 was tuned for the old model's milky
# restorations and over-sharpened, darkened the rim and added colour); pupil_dark, gloss and edge are as he approved them on 2026-10-27
check("the owner's parameters: no gloss in the pupil (\"no dots inside like the competitor\"), a deeper pupil; since 2026-12-10 the softer finish: dehaze 0.25, "
      "micro contrast 0.35 and 0.25, no vibrance, a light limbal shade from 0.86 R",
      C.FIN == {"dehaze": 0.25, "micro": ((0.0044, 0.35), (0.0197, 0.25)), "vib": 0.0, "limb": (0.86, 0.35), "pupil_dark": 0.85, "gloss": 0.0, "edge": 0.0}, C.FIN)
check("the owner's softer grade of the drawn iris (2026-12-10): no added colour, local 0.12 and micro 0.40 times the ease (the measurement grade keeps "
      "iris.STUDIO_SAT 0.18, STUDIO_LOCAL 0.30 and STUDIO_MICRO 0.75)",
      C.LOOK == {"local": 0.12, "micro": 0.40, "sat": 0.0} and (L.STUDIO_SAT, L.STUDIO_LOCAL, L.STUDIO_MICRO) == (0.18, 0.30, 0.75), (C.LOOK, L.STUDIO_SAT))
src_core = open(os.path.join(API, "_lib", "styles", "core.py"), encoding="utf-8").read()
check("the switch is a constant of the module (IRIS_FINISH = True), never read from the environment: a deployment cannot lose the finish; only the golden suites set it False on the module",
      "\nIRIS_FINISH = True " in src_core and "import os" not in src_core and "environ" not in src_core)

# ============================================================================================ 2. the finish on the graded disc
section("2. the finish on the graded disc")
Sd = 1024
R = max(8, int(round(Sd * L.STUDIO_FILL))) / 2.0
ax = np.arange(Sd, dtype=np.float64) + 0.5 - Sd / 2.0
rr = np.sqrt(ax[None, :] ** 2 + ax[:, None] ** 2) / R
outside, inside = rr > 1.0, rr <= 1.0
body, limb, pupil = (rr > 0.40) & (rr < 0.75), (rr > 0.90) & (rr < 0.98), rr < 0.15


def lap_std(a, m):
    g = a.astype(np.float64).mean(axis=2)
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap[m[1:-1, 1:-1]].std())


FIN_1027 = {"dehaze": 0.55, "micro": ((0.0044, 0.90), (0.0197, 0.60)), "vib": 0.35, "limb": (0.78, 0.60)}   # the finish the owner approved on 2026-10-27
C.IRIS_FINISH = False
rows, plain0, old = {}, {}, {}
for n in EYES:
    raw = SI.png_bytes(n)
    ir0 = C.Iris(raw, n)
    plain0[n] = ir0.graded(Sd)                                     # the grade alone as it always was (IRIS_FINISH off): what the measurements read
    pup0 = C.PUP.analyse(C._tight(ir0.graded(C.REF_SIDE))[0])      # the pupil graded() hands the finish (IRIS_FINISH is off here: the plain grade)
    g0 = np.asarray(C.grade_disc(ir0.src, Sd, ir0.ease, look=True))   # the drawn grade (core.LOOK, 2026-12-10)
    g1 = C.finish_iris(g0, pupil=pup0)
    g2 = C.finish_iris(np.array(g0), pupil=pup0)
    rows[n] = (g0, g1, g2)
    old[n] = C.finish_iris(plain0[n], fin=FIN_1027, pupil=pup0)    # the look of 2026-10-27 (the old grade with the old finish), for comparison
C.IRIS_FINISH = True
check("outside the disc not one pixel changes (the styles draw their own ground there)",
      all(np.array_equal(g0[outside], g1[outside]) for g0, g1, _ in rows.values()))
check("inside the disc the finish changes the iris (it is not a no-op)",
      all(float(np.abs(g1[inside].astype(int) - g0[inside].astype(int)).mean()) > 3.0 for g0, g1, _ in rows.values()),
      {n: round(float(np.abs(g1[inside].astype(int) - g0[inside].astype(int)).mean()), 2) for n, (g0, g1, _) in rows.items()})
check("the iris is clearer: the fibres' local contrast in the body rises by at least a third on every eye",
      all(lap_std(g1, body) >= 1.33 * lap_std(g0, body) for g0, g1, _ in rows.values()),
      {n: (round(lap_std(g0, body), 2), round(lap_std(g1, body), 2)) for n, (g0, g1, _) in rows.items()})
check("2026-12-10, the owner's softer look: the fibres' local contrast in the body is at most 0.6 of the look of 2026-10-27 (it over-sharpened the restored iris)",
      all(lap_std(rows[n][1], body) <= 0.6 * lap_std(old[n], body) for n in EYES),
      {n: (round(lap_std(rows[n][1], body), 2), round(lap_std(old[n], body), 2)) for n in EYES})


def chroma(a, m):
    x = a[m].astype(np.float64)
    return float((x.max(axis=1) - x.min(axis=1)).mean())


check("2026-12-10: no colour is added (the owner: the colour differed from the real iris photo): the drawn iris's body has no more chroma than the grade alone (sat 0.18, which every "
      "measurement reads), where the look of 2026-10-27 had a quarter or more above it",
      all(chroma(rows[n][1], body) <= chroma(plain0[n], body) and chroma(old[n], body) >= 1.25 * chroma(plain0[n], body) for n in EYES),
      {n: (round(chroma(rows[n][1], body), 1), round(chroma(plain0[n], body), 1), round(chroma(old[n], body), 1)) for n in EYES})
check("the limbal band (0.90 to 0.98 R) is darker than the grade left it, and the pupil no lighter",
      all(g1[limb].mean() < 0.85 * g0[limb].mean() and g1[pupil].mean() <= g0[pupil].mean() + 0.5 for g0, g1, _ in rows.values()),
      {n: (round(float(g0[limb].mean()), 1), round(float(g1[limb].mean()), 1), round(float(g0[pupil].mean()), 1), round(float(g1[pupil].mean()), 1))
       for n, (g0, g1, _) in rows.items()})
check("2026-12-10: a light limbal shade, not the dark ring of 2026-10-27: the limbal band is at least 1.5 times as bright as it was then",
      all(rows[n][1][limb].mean() >= 1.5 * old[n][limb].mean() for n in EYES),
      {n: (round(float(rows[n][1][limb].mean()), 1), round(float(old[n][limb].mean()), 1)) for n in EYES})
check("the finish returns a new uint8 frame of the same shape and leaves its input as it was",
      all(g1.dtype == np.uint8 and g1.shape == g0.shape and g1 is not g0 for g0, g1, _ in rows.values()))
check("deterministic: the same frame twice gives the same bytes", all(np.array_equal(g1, g2) for _, g1, g2 in rows.values()))
h = [hashlib.sha256(np.ascontiguousarray(C.Iris(SI.png_bytes("blue_round"), f"x{i}").graded(Sd)).tobytes()).hexdigest() for i in range(2)]
check("graded() is the grade with the finish: a fresh Iris of the same bytes gives the same bytes, and they are the finished frame",
      h[0] == h[1] and h[0] == hashlib.sha256(np.ascontiguousarray(rows["blue_round"][1]).tobytes()).hexdigest())
g0b = rows["blue_round"][0]
huge = {"found": True, "cx": 0.0, "cy": 0.0, "r_theta": np.full(64, 0.6, np.float32), "rp": 0.6, "cls": "round", "aspect": 1.0}
with_p = C._finish(g0b, pupil=huge).astype(np.int16)
no_p = C._finish(g0b, fin={"pupil_dark": 0.0}, pupil=huge).astype(np.int16)
bright = (g0b.astype(np.float32).mean(axis=2) > 90) & (rr < 0.6)
check("the pupil darkening follows the engine's pupil and touches only what is dark already: with a pupil read far too large (0.6 R), no iris pixel brighter than 90 "
      "is darkened (a lab master of 2026-10-28 had fibres blackened inside an overestimated disc)",
      bright.sum() > 1000 and int(np.abs(with_p[bright] - no_p[bright]).max()) <= 1, (int(bright.sum()), int(np.abs(with_p[bright] - no_p[bright]).max())))
tiny = np.zeros((40, 40, 3), np.uint8)
check("a thumbnail (a disc under 24 px of radius) is returned as it is", C.finish_iris(tiny) is tiny)

# ============================================================================================ 2b. measurements read the grade WITHOUT the finish
section("2b. measurements read the grade without the finish (the sealed profile is measured so: a master's class and pupil must compare with it)")
from _lib.styles import eye as EY  # noqa: E402
from _lib.styles import pupil as PUP  # noqa: E402
from _lib.styles import steps as STEPS  # noqa: E402
meas = {}
for n in EYES + ("grey_lid",):
    raw = SI.png_bytes(n)
    ir = C.Iris(raw, n)
    plain = np.ascontiguousarray(np.asarray(C.grade_disc(ir.src, C.REF_SIDE, ir.ease)))
    prof = EY.EyeInput(raw, eye_id=ir.eye_id).compute_profile(rules=())
    meas[n] = (np.array_equal(ir.ring, C.ring_colours(plain)), ir.cls, prof.cls,
               STEPS._pupil_measure(ir)["cls"] == PUP.analyse(C._tight(plain)[0])["cls"])
check("the ring colours of an eye are measured on the grade alone (the finish's vibrance would move them)", all(v[0] for v in meas.values()), meas)
check("the colour class an Iris draws with is the sealed profile's for every eye, the grey eye with lid shadow included (with the finish it read as own: class_changed)",
      all(v[1] == v[2] for v in meas.values()), meas)
check("the master's pupil measure (steps._pupil_measure) is taken on the grade alone, as the profile's", all(v[3] for v in meas.values()), meas)
check("graded(finish=False) is the plain grade (as it always was) and graded() the finish on the drawn grade, cached apart",
      np.array_equal(C.Iris(SI.png_bytes("blue_round"), "q").graded(Sd, finish=False), plain0["blue_round"])
      and np.array_equal(C.Iris(SI.png_bytes("blue_round"), "q").graded(Sd), rows["blue_round"][1]))

# ============================================================================================ 2c. the softer look (the owner, 2026-12-10)
section("2c. the softer look: the drawn grade, the measurement grade, the golden switch, Lens, the master")
irq = C.Iris(SI.png_bytes("blue_round"), "q2")
lk = irq.graded(Sd, finish=False, look=True)
check("graded(finish=False, look=True) is the drawn grade without the finish (Universe's Lens draws it): core.LOOK's numbers through iris.studio_grade, "
      "cached apart from the measurement grade",
      np.array_equal(lk, rows["blue_round"][0]) and not np.array_equal(lk, irq.graded(Sd, finish=False))
      and np.array_equal(lk, np.asarray(L.studio_grade(irq.src, C.R_FRAC, out=Sd, local=0.12 * irq.ease, micro=0.40 * irq.ease, sat=0.0))))
C.IRIS_FINISH = False
irg = C.Iris(SI.png_bytes("blue_round"), "q3")
gold = (irg.graded(Sd), irg.graded(Sd, finish=False, look=True), irg.graded(Sd, master_map=True))
C.IRIS_FINISH = True
check("the golden switch (IRIS_FINISH False) turns the look off with the finish: every graded() is the grade as it was, look=True included, so the goldens "
      "pin the engine as before (only the pictures with a new geometry were recorded again)",
      np.array_equal(gold[0], plain0["blue_round"]) and np.array_equal(gold[1], plain0["blue_round"])
      and np.array_equal(gold[2], np.asarray(L.studio_grade(irg.src, C.R_FRAC, out=Sd, local=L.STUDIO_LOCAL * irg.ease, micro=L.STUDIO_MICRO * irg.ease, master_map=True))))
mm = C.Iris(SI.png_bytes("blue_round"), "q4").graded(Sd, master_map=True)
check("a master's grade (master_map, ensemble masters) takes the drawn grade and the finish too: the same numbers with the master's lid map",
      np.array_equal(mm, C.finish_iris(np.asarray(C.grade_disc(irq.src, Sd, irq.ease, master_map=True, look=True)),
                                       pupil=C.PUP.analyse(C._tight(irq.graded(C.REF_SIDE, finish=False))[0]))))
src_lens = open(os.path.join(API, "_lib", "styles", "universe", "lens.py"), encoding="utf-8").read()
src_uni = open(os.path.join(API, "_lib", "styles", "universe", "__init__.py"), encoding="utf-8").read()
check("Universe's Lens (it draws without the finish) draws its disc and its background from the drawn grade, and hands that grade on with its preview",
      "iris.graded(Sd, finish=False, look=True)" in src_lens and "iris.graded(BG_SRC, finish=False, look=True)" in src_lens
      and 'finish=(look != "lens"), look=True)' in src_uni)

# ============================================================================================ 3. a master
section("3. a master (a disc above FIN_R_CAP)")
C.IRIS_FINISH = False
big = C.Iris(SI.png_bytes("blue_round", side=2048), "m", max_side=4096).graded(3000)
C.IRIS_FINISH = True
t0 = time.perf_counter()
fast = C.finish_iris(big)
t_fast = time.perf_counter() - t0
t0 = time.perf_counter()
full = C._finish(big)
t_full = time.perf_counter() - t0
d = np.abs(fast.astype(np.int16) - full.astype(np.int16))
check(f"the reduced finish of a 3000 px frame is the full size finish within a level or so (mean under 1.5, 99th percentile under 8 levels of 255)",
      float(d.mean()) < 1.5 and float(np.percentile(d, 99)) < 8, (round(float(d.mean()), 2), float(np.percentile(d, 99))))
check("it costs less than the full size finish", t_fast < t_full, (round(t_fast, 2), round(t_full, 2)))
Rb = max(8, int(round(3000 * L.STUDIO_FILL))) / 2.0
axb = np.arange(3000, dtype=np.float64) + 0.5 - 1500.0
check("outside the master's disc not one pixel changes", np.array_equal(fast[np.sqrt(axb[None, :] ** 2 + axb[:, None] ** 2) > Rb],
                                                                         big[np.sqrt(axb[None, :] ** 2 + axb[:, None] ** 2) > Rb]))
small = np.asarray(Image.fromarray(fast).resize((Sd, Sd), Image.LANCZOS)).astype(np.int16)
C.IRIS_FINISH = False
prev = C.finish_iris(C.Iris(SI.png_bytes("blue_round", side=2048), "p", max_side=4096).graded(Sd)).astype(np.int16)
C.IRIS_FINISH = True
dm = float(np.abs(small[inside] - prev[inside]).mean())
check("the master reduced to 1024 px is the 1024 px preview's finish drawn finer (mean difference inside the disc under 6 levels)", dm < 6.0, round(dm, 2))

from _lib.styles import costs as CO  # noqa: E402
base = CO.step_need("singles.clean", 1, factor=1.0)
_keep = CO.FINISH_S_PER_EYE
CO.FINISH_S_PER_EYE = 0.0
plain = CO.step_need("singles.clean", 1, factor=1.0)
plain8 = CO.step_need("collision.family", 8, factor=1.0)
CO.FINISH_S_PER_EYE = _keep
check("a master's plan counts the finish: 1.5 s per eye in the table's units (2.4 s at the slow factor 1.6), inside the factor like the decode",
      CO.FINISH_S_PER_EYE == 1.5 and abs(base - plain - 1.5) < 1e-9 and abs(CO.step_need("collision.family", 8, factor=1.0) - plain8 - 12.0) < 1e-9, (base, plain))

# ============================================================================================ 4. the edge mode (Powder Burst's limb, 2026-10-28)
section("4. the edge mode: the micro contrast reads the iris only (Powder Burst keeps no dark limbal ring, so its overshoot read as a glass rim)")
from _lib.styles import lumen as LU  # noqa: E402
DUST = LU.DESIGN_FIN["dust"]
check("off by default: FIN edge is 0 and a finish with edge 0 is the approved finish to the byte (every other style is unchanged)",
      C.FIN["edge"] == 0.0 and all(np.array_equal(C._finish(g0, pupil=None), C._finish(g0, fin={"edge": 0.0}, pupil=None)) for g0, _, _ in rows.values()))
check("only Powder Burst's dust and Spiral Galaxy (2026-10-30: its arms and core glow start at the limb, no dark limbal ring either) turn it on, with their own limb "
      "(no dark limbal ring) and the edge at 0.985 R (the other designs' own finishes, Halo's, Sparks' and Aurora's limbs of ENGINE_V 13, leave the edge off)",
      LU.DESIGN_FIN.get("dust") == {"limb": (0.78, 0.0), "edge": 0.985} == LU.DESIGN_FIN.get("galaxy")
      and all(not f.get("edge") for d, f in LU.DESIGN_FIN.items() if d not in ("dust", "galaxy")), LU.DESIGN_FIN)
rim_b, inner_b = (rr > 0.965) & (rr < 0.984), (rr > 0.90) & (rr < 0.95)
deep = rr < 0.88


def lum(a, m):
    return float(a[m].astype(np.float64).mean())


edge_rows = {}
for n, (g0, _, _) in rows.items():
    edge_rows[n] = (C._finish(g0, fin={"limb": DUST["limb"]}, pupil=None), C._finish(g0, fin=DUST, pupil=None))
old_edge = {n: C._finish(plain0[n], fin=dict(FIN_1027, limb=DUST["limb"]), pupil=None) for n in EYES}     # the grade and the finish of 2026-10-27
# 2026-12-10: with the softer micro contrast of the owner's new finish the overshoot is far smaller (the band is no brighter than the one inside it, edge mode or
# not), so the defect is reproduced as it was found, with the grade and the finish of 2026-10-27; the edge mode stays for Powder Burst and Galaxy
check("the defect, reproduced with the finish of 2026-10-27: without the edge mode and without the dark ring, the last band (0.965 to 0.984 R) of the light eyes "
      "(blue, grey) comes out at least 5 % brighter than the band inside it (0.90 to 0.95 R): the blur of the black round the disc (the real eyes of 2026-10-28: "
      "17 to 40 % at 0.984 R)",
      all(lum(old_edge[n], rim_b) > 1.05 * lum(old_edge[n], inner_b) for n in ("blue_round", "grey_round")), {n: (round(lum(a, rim_b), 1), round(lum(a, inner_b), 1)) for n, a in old_edge.items()})
check("with it the last band is no brighter than the band inside it (to 3 %): no bright rim at the limb",
      all(lum(b, rim_b) <= 1.03 * lum(b, inner_b) for _, b in edge_rows.values()), {n: (round(lum(b, rim_b), 1), round(lum(b, inner_b), 1)) for n, (_, b) in edge_rows.items()})
check("the iris inside 0.88 R is the same to the byte with and without it, and outside the disc nothing changes",
      all(np.array_equal(a[deep], b[deep]) and np.array_equal(b[outside], g0[outside]) for (a, b), (g0, _, _) in zip(edge_rows.values(), rows.values())))
check("the fibres at the limb keep their contrast: the band 0.90 to 0.97 R is at least 90 % as sharp as without the edge mode",
      all(lap_std(b, (rr > 0.90) & (rr < 0.97)) >= 0.9 * lap_std(a, (rr > 0.90) & (rr < 0.97)) for a, b in edge_rows.values()),
      {n: (round(lap_std(a, (rr > 0.90) & (rr < 0.97)), 2), round(lap_std(b, (rr > 0.90) & (rr < 0.97)), 2)) for n, (a, b) in edge_rows.items()})
C.IRIS_FINISH = False
prev_e = C.finish_iris(C.Iris(SI.png_bytes("blue_round", side=2048), "p", max_side=4096).graded(Sd), fin=DUST).astype(np.int16)
C.IRIS_FINISH = True
small_e = np.asarray(Image.fromarray(C.finish_iris(np.array(big), fin=DUST)).resize((Sd, Sd), Image.LANCZOS)).astype(np.int16)
dme = float(np.abs(small_e[inside] - prev_e[inside]).mean())
check("a master with the edge mode reduced to 1024 px is its preview drawn finer (mean difference inside the disc under 6 levels) and has no bright rim either",
      dme < 6.0 and lum(small_e, rim_b) <= 1.03 * lum(small_e, inner_b), (round(dme, 2), round(lum(small_e, rim_b), 1), round(lum(small_e, inner_b), 1)))

section("5. the colour of a reflection (2026-12-31, the owner's own green eye by a window: a blue spot, turquoise panes, a violet arc over the pupil)")
RF = L.iris_radius_frac(1.12)
_ax = (np.arange(1024) + 0.5 - 512.0) / (RF * 1024)
_X, _Y = np.meshgrid(_ax, _ax)
_rho = np.hypot(_X, _Y)


def ycc(im):
    return np.asarray(im.convert("YCbCr"), np.float32)


def pane(im, box, add):
    """The photo with a soft pane of light over a box (fractions of the side): RGB added, clipped, only on the iris."""
    a = np.asarray(im.convert("RGB"), np.float32).copy()
    x0, y0, x1, y1 = (int(v * 1024) for v in box)
    m = np.zeros((1024, 1024), bool)
    m[y0:y1, x0:x1] = True
    m &= (_rho > 0.40) & (_rho < 0.95)
    a[m] = np.clip(a[m] + np.asarray(add, np.float32), 0, 255)
    return Image.fromarray(a.astype(np.uint8)), m


BOX = (0.66, 0.40, 0.80, 0.60)
PXB = [[v * 1024 for v in BOX]]
for kind in ("green", "blue", "grey", "dark_brown"):
    eye0 = SI.make(kind=kind, seed=11).convert("RGB")
    lit, m = pane(eye0, BOX, (8, 45, 70))
    fixed = L.box_chroma(lit, RF * 1024, PXB, 0.27)
    core_ = m & (_rho > 0.45) & (_rho < 0.90)
    d0 = np.abs(ycc(lit)[..., 1:] - ycc(eye0)[..., 1:])[core_].mean()
    d1 = np.abs(ycc(fixed)[..., 1:] - ycc(eye0)[..., 1:])[core_].mean()
    far = np.ones((1024, 1024), bool)
    far[int(BOX[1] * 1024) - 60:int(BOX[3] * 1024) + 60, int(BOX[0] * 1024) - 60:int(BOX[2] * 1024) + 60] = False
    same = np.array_equal(np.asarray(fixed)[far], np.asarray(lit)[far])
    lum = np.abs(ycc(fixed)[..., 0] - ycc(lit)[..., 0]).max()
    check(f"{kind}: a boxed blue-turquoise pane takes the iris' own colour (the colour error falls to under 40 percent), its light stays and nothing changes away from the box",
          d1 < 0.40 * d0 and same and lum <= 2.0, (round(float(d0), 2), round(float(d1), 2), same, float(lum)))
g0 = SI.make(kind="green", seed=11).convert("RGB")
warm_, mw = pane(g0, BOX, (45, 25, -10))
check("a warm patch inside a box (pigment, lighter and yellower than the iris) keeps its colour",
      np.abs(np.asarray(L.box_chroma(warm_, RF * 1024, PXB, 0.27), np.int16) - np.asarray(warm_, np.int16))[mw & (_rho > 0.45) & (_rho < 0.9)].mean() < 1.5)
check("no box, or boxes over most of the iris: the very same picture comes back",
      L.box_chroma(warm_, RF * 1024, [], 0.27) is warm_ and L.box_chroma(warm_, RF * 1024, [[60, 60, 960, 960]], 0.27) is warm_)
# the photo's pupil is wider than the one the model drew: the dark pixels carry the sensor's violet
photo = np.asarray(SI.make(kind="blue", seed=11, pupil_r=0.44).convert("RGB"), np.float32).copy()
photo[_rho < 0.42] = (20, 9, 17)
photo = Image.fromarray(photo.astype(np.uint8))
render = SI.make(kind="blue", seed=11, pupil_r=0.30).convert("RGB")
zone = (_rho > 0.33) & (_rho < 0.40)
want = np.median(ycc(photo)[(_rho > 0.47) & (_rho < 0.55)], 0)
L.BOXC_ON = False
old = L.chroma_lock(render, photo, r_frac=RF)
L.BOXC_ON = True
new = L.chroma_lock(render, photo, r_frac=RF)
e_old, e_new = (float(np.hypot(*(np.median(ycc(x)[zone], 0)[1:] - want[1:]))) for x in (old, new))
check("a cool iris: where the photo is still its pupil and the render draws iris, the colour is the iris' beside it, not the dark's violet",
      e_new < 4.0 and e_old > 2.0 * e_new, (round(e_old, 2), round(e_new, 2)))
out_ = _rho > 0.72
check("...and the iris beyond is untouched, and an eye whose pupil the model kept is as before",
      np.array_equal(np.asarray(new)[out_], np.asarray(old)[out_]) and np.abs(np.asarray(L.chroma_lock(g0, g0, r_frac=RF), np.int16) - np.asarray(g0, np.int16))[(_rho > 0.32) & (_rho < 0.95)].mean() < 2.0)

# a window mirrored on the pupil's edge of a cool iris (2027-01-01, the owner's own eye on his balcony: a navy patch stayed over the pupil): the photo is light and
# sky blue there, the render draws a black pupil and the iris beside it
_yy, _xx = np.mgrid[0:1024, 0:1024]
_wy = 512 - 0.27 * RF * 1024
_win = ((_xx - 512) / 62.0) ** 2 + ((_yy - _wy) / 40.0) ** 2 < 1
in_, by_ = _win & (_rho < 0.28), _win & (_rho > 0.33)
clear_ = (_rho > 0.33) & (_rho < 0.95) & (((_xx - 512) / 110.0) ** 2 + ((_yy - _wy) / 88.0) ** 2 > 1)
for kind in ("blue", "grey"):
    eye_ = SI.make(kind=kind, seed=11, pupil_r=0.30).convert("RGB")
    sky_ = np.asarray(eye_, np.float32).copy()
    sky_[_win] = (142, 178, 242)        # a window adds light: lighter than the iris, and sky blue
    sky_ = Image.fromarray(sky_.astype(np.uint8))
    keep_ = L.REFL_SKY, L.UNLIT_GAP
    L.REFL_SKY, L.UNLIT_GAP = (1e6, 2e6), (1e6, 2e6)
    was = L.chroma_lock(eye_, sky_, r_frac=RF)
    L.REFL_SKY, L.UNLIT_GAP = keep_
    now = L.chroma_lock(eye_, sky_, r_frac=RF)
    _far = lambda im, z: float(np.hypot(*(ycc(im)[..., 1:] - ycc(eye_)[..., 1:])[z].mean(0)))
    check(f"{kind}: a window on the edge of the pupil: the black pupil takes none of its blue, and the iris beside it a small part of it",
          _far(now, in_) < 3.0 and _far(was, in_) > 15.0 and _far(now, by_) < 0.2 * _far(was, by_), [round(_far(a, z), 2) for z in (in_, by_) for a in (was, now)])
    moved = float(np.abs(ycc(now)[..., 1:] - ycc(was)[..., 1:])[clear_].mean())
    check(f"{kind}: ...and the rest of the iris keeps its colour", moved < 0.6, round(moved, 3))

_yl = lambda im: np.asarray(im.convert("L"), np.float32)
pale = Image.fromarray(np.clip(np.asarray(render, np.float32) * 1.6, 0, 255).astype(np.uint8))
held, hnote = L.tone_hold(pale, photo, RF, parts=True)
ring_ = (_rho > 0.50) & (_rho < 0.85)
f_ring, f_zone = (float(np.median(_yl(held)[z]) / np.median(_yl(pale)[z])) for z in (ring_, zone))
pup_ = _rho < 0.22
check("the iris drawn over the photo's pupil is held with the ring (no pale crescent is left), and the render's own pupil keeps its level",
      hnote["held"] > 0.2 and f_ring < 0.92 and abs(f_zone - f_ring) < 0.10 and np.abs(_yl(held)[pup_] - _yl(pale)[pup_]).max() <= 2.0,
      (hnote, round(f_ring, 3), round(f_zone, 3), float(np.abs(_yl(held)[pup_] - _yl(pale)[pup_]).max())))

# a lid's red margin on the lower rim (the owner's eye with the phone's light), and what must not be taken for one
def patch(im, sel, dy, dcb, dcr):
    a = ycc(im).copy()
    a[sel] += np.asarray((dy, dcb, dcr), np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "YCbCr").convert("RGB")


_deg = np.degrees(np.arctan2(_Y, _X))
low = (_rho > 0.78) & (_rho < 1.0) & (_deg > 55) & (_deg < 125)
for kind in ("green", "blue", "grey"):
    eye0 = SI.make(kind=kind, seed=11).convert("RGB")
    lidded = patch(eye0, low, -12, -4, 16)
    fixed = L.rim_red(lidded, RF)
    core_ = low & (_rho > 0.84) & (_rho < 0.95) & (_deg > 65) & (_deg < 115)
    e0, e1 = (float((ycc(x)[..., 2] - ycc(eye0)[..., 2])[core_].mean()) for x in (lidded, fixed))
    away = _rho < 0.55
    check(f"{kind}: a red lid margin on the lower rim takes the iris' colour (under a quarter of its red is left), the inner iris and the light stay",
          e0 > 10.0 and abs(e1) < 0.25 * e0 and np.array_equal(np.asarray(fixed)[away], np.asarray(lidded)[away])
          and np.abs(ycc(fixed)[..., 0] - ycc(lidded)[..., 0]).max() <= 2.0, (round(e0, 1), round(e1, 1)))
eye0 = SI.make(kind="green", seed=11).convert("RGB")
brown_ = patch(eye0, low, -12, -18, 16)
orange_ = patch(eye0, (_rho > 0.30) & (_rho < 0.66) & (_deg < -40) & (_deg > -140), 0, -8, 18)
side_ = patch(eye0, (_rho > 0.78) & (_rho < 1.0) & (np.abs(_deg) < 12), -5, -4, 16)
plain_ = [patch(SI.make(kind=k, seed=q).convert("RGB"), _rho > 9, 0, 0, 0) for k in SI.PALETTES for q in (11, 12)]
check("brown pigment on the rim, orange round the pupil, red at the side and ten plain eyes of every colour: the very same picture comes back",
      all(L.rim_red(x, RF) is x for x in (eye0, brown_, orange_, side_, *plain_)), [L.rim_red(x, RF) is x for x in (eye0, brown_, orange_, side_, *plain_)])

print(f"\n{sum(RESULTS)} of {len(RESULTS)} passed")
sys.exit(0 if all(RESULTS) else 1)
