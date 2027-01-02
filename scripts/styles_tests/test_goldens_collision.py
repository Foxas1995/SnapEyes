# -*- coding: utf-8 -*-
"""WP7A and WP7B of the v3 engine work: the collision family (Kiss Collision, Clean Infinity, Collision Infinity, Family Colours with the trio, Infinity Chain) in
api/_lib/styles/collision. Step A (WP7A) ported it verbatim with the design gate DG1's smooth planned seam; step B (WP7B, decisions C9 and C8) moved the seed to the
eyes' ids and the plan's seed key (the names are out of it) and made the discrete choices that depend on the pixels once, on the canonical scene, so that a plan can freeze
them and the master obeys. Test I6 (goldens) for the family, the collision share of I7 (T1, T2, T3, T4, T6, T7, T10, T12, T13, T18, T19 of the brief) and the places the
family is reached from: the style package's contract and the master plan.

  1. the family in the repository: its files, the rules of every module, the registry and the family agree, no stage was raised
  2. the golden replay. Step B: the pictures this code makes, recorded on purpose once (data/collision_goldens.json, reviewed with diff_goldens_collision.py), for every pair
     design on three pairs, the canvases, the sizes 512, 1024 and 4096, the words, the stack lens, the laboratory switches, the trio, every layout of the family for four to
     eight eyes and the chain, with their seeds, choices and frozen decisions; the replay can fail. Step A: the pictures the scratch prototype (the DG1 snapshot) made
     (data/stepA/collision_goldens.json), drawn here with opts seed_mode legacy: byte equal, which is the proof that the seed and the place of the decisions are the ONLY
     things step B changed
  3. the hard rules on every picture of the replay: the iris is the graded iris byte for byte outside the seam band and the contact strips (T1, T6), the pupil is untouched
     (T2), the visible share keeps its floor (T3), the words are the customer's (T7), no hearts (T12), the iris size floor and the stacking rule (T18, T19)
  4. the seam of DG1: smooth by construction, the owner's budget E1 (the mixed share at most about 3 percent, the seam band at most 4 percent of an iris), the plan is the
     same at every size, the stack lens is automatic above K 62 and forced it passes T1, T2, T3, a bar pupil is refused
  5. the tests of the brief (T4, T6 flood, T7, T10, T12, T13, T18, T19) on the port
  6. determinism, bounded caches, the guards of render(), the plates (the JET and RIVER plates the prototype fitted are the baked ones, none needs a 4K file)
  7. the contract (resolve, preview, tiles, the watermark) and the master plan end to end
  8. step B: the seed from the eyes' ids and nothing else (a typo in a name moves nothing), resolve() with the eyes is what the render decides (on 16 designed sets and 200
     random ones), a frozen choice is obeyed and one the eyes contradict is refused, the plan through the master plan (a master that contradicts it is held), the work sides
     (the trio at 2048 px), the Trio delta, the layouts the registry offers, the universe fill's bounded float copies
  9. the real calibration eyes (LOCAL: SNAPEYES_CALIB): both recordings, resolve against the render on 14 board pairs, and the port as the scratch plus its edits
     (LOCAL: SNAPEYES_SCRATCH_DG1)
No network, no image model, no real eye in the repository (the eyes are procedural: synth_iris). A golden is exact for this machine class and the pins of requirements.txt;
a mismatch elsewhere means recording again (step B: record_goldens_collision_repo.py; step A: the scratch code there), never changing the port.
    SNAPEYES_SCRATCH_DG1  the wave-dg1/final folder of the scratch tree (the edit check); SNAPEYES_CALIB the calibration restorations' folder
    python test_goldens_collision.py   prints PASS/FAIL per check, "N of M passed"; exits 1 on any failure
Run by suites/run_main.sh as v3coll."""
import ast
import atexit
import gc
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest.mock as mock

REPO = os.environ.get("SNAPEYES_REPO") or sys.exit("SNAPEYES_REPO is not set: run suites/run_main.sh")
HERE = os.path.dirname(os.path.abspath(__file__))
API = os.path.join(REPO, "api")
FAMILY = os.path.join(API, "_lib", "styles", "collision")
STYLES = os.path.join(API, "_lib", "styles")
SCRATCH_DG1 = os.environ.get("SNAPEYES_SCRATCH_DG1") or ""
CALIB = os.environ.get("SNAPEYES_CALIB") or ""

RESULTS = []
LOCAL = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <- {str(detail)[:700]}"), flush=True)


def local(name, ok, detail=""):
    """A check that needs the scratch tree or the real calibration eyes: reported, not counted among the PASS lines (a failure still fails the run)."""
    LOCAL.append(bool(ok))
    print(("LOCAL ok   " if ok else "FAIL LOCAL ") + name + ("" if ok else f"   <- {str(detail)[:700]}"), flush=True)


T_START = time.time()


def section(title):
    print(f"\n== {title}   [{time.time() - T_START:.0f} s since the start]", flush=True)


for k in list(os.environ):
    if k.startswith(("VERCEL", "SNAPEYES_", "STRIPE_", "RESEND_", "CRON_", "LEGAL_", "STYLE_", "GEMINI", "AWS_", "NOW_", "LAMBDA_", "STORE_")):
        if k not in ("SNAPEYES_REPO", "SNAPEYES_SP", "SNAPEYES_SCRATCH_Y3", "SNAPEYES_SCRATCH_DG1", "SNAPEYES_CALIB"):
            os.environ.pop(k)
TMP = tempfile.mkdtemp(prefix="snapeyes_v3coll_")
atexit.register(shutil.rmtree, TMP, ignore_errors=True)   # its own folder only (store, plate cache): gone at exit, green, red or crashed
STORE = os.path.join(TMP, "store")
os.makedirs(STORE)
os.environ.update({"PYTHONIOENCODING": "utf-8", "SNAPEYES_TICKET_SECRET": "wp7a-ticket-secret-for-tests-0123456789abcdef",
                   "SNAPEYES_ADMIN_SECRET": "wp7a-admin-secret-for-tests-0123456789abcdef0123", "STORE_LOCAL_DIR": STORE,
                   "STYLE_PLATE_CACHE": os.path.join(TMP, "cache")})
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.path.insert(0, API)
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import PIL  # noqa: E402
from PIL import Image  # noqa: E402
import synth_iris as SI  # noqa: E402
import collision_cases as CC  # noqa: E402
from _lib import iris as L  # noqa: E402
from _lib import catalogue as CT  # noqa: E402
from _lib import store  # noqa: E402
from _lib import events as EV  # noqa: E402
import _lib.styles as ST  # noqa: E402
from _lib.styles import core as C, selfcheck as SCK, plates as PL, text as TX, costs as CO, seeds as SD, eye as EYE, pupil as PUPM, steps as STP  # noqa: E402
C.IRIS_FINISH = False   # 2026-10-27: these goldens pin the engine UNDER the iris finish (the scratch prototype has none); the finish has its own checks in test_iris_finish.py
CO.FINISH_S_PER_EYE = 0.0   # ... and its seconds: the cost table below is the planning spike's, which had no finish
from _lib.styles import collision as CX  # noqa: E402
from _lib.styles.collision import engine as E, scenes as CL, compositor as CMP, seam_plan as SP, lens_mode as LM, kit as K, jetplates as JP, fill as FL  # noqa: E402

DASH = "[" + "".join(chr(c) for c in (0x2012, 0x2013, 0x2014, 0x2015)) + "]"
GOLD = json.load(open(os.path.join(HERE, "data", "collision_goldens.json"), encoding="utf-8"))
G = GOLD["cases"]
GOLD_A = json.load(open(os.path.join(HERE, "data", "stepA", "collision_goldens.json"), encoding="utf-8"))
G_A = GOLD_A["cases"]
MACHINE_SAME = GOLD["machine"]["numpy"] == np.__version__ and GOLD["machine"]["pillow"] == PIL.__version__
NOTE = "" if MACHINE_SAME else f" (numpy/Pillow differ from the recording {GOLD['machine']}: record again (record_goldens_collision_repo.py; step A on the scratch code), do not change the port)"
FAMILY_FILES = sorted(f for f in os.listdir(FAMILY) if f.endswith(".py"))
COLLISION_STYLES = [i for i in CT.ids() if CT.ENGINE[i]["engine"] and CT.ENGINE[i]["engine"].get("module") == "collision"]


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def raises(fn, exc):
    try:
        fn()
    except exc as e:
        return e
    except Exception as e:  # noqa: BLE001
        return repr(e)
    return False


# ============================================================================================ 1. the family in the repository
section("1. the family in the repository")
check("the family has its modules (the prototype's collision.py is engine.py; the compositor, the scenes, the seam plan, the lens mode and the flowing join of 2027-01-02 are its own; the powder, the "
      "raster, the extras, the fill, the haze, the kit and the JET and RIVER plates), and the style catalogue sees the family built",
      FAMILY_FILES == ["__init__.py", "compositor.py", "engine.py", "extra.py", "fill.py", "flow.py", "haze.py", "jetplates.py", "kit.py", "lens_mode.py", "powder.py", "raster.py",
                       "scenes.py", "seam_plan.py"]
      and CT.engine_built("collision") and ST.family("collision").__name__ == "_lib.styles.collision" and len(COLLISION_STYLES) == 5, (FAMILY_FILES, COLLISION_STYLES))
mods = [os.path.join(FAMILY, f) for f in FAMILY_FILES]
src_all = "".join(read(m) for m in mods)
check("every module of the family has the __future__ import (Python 3.12 is Vercel's default) and parses as 3.12",
      all(re.search(r"^from __future__ import annotations\r?$", read(m), re.M) and ast.parse(read(m), feature_version=(3, 12)) for m in mods), [os.path.basename(m) for m in mods])
check("no module holds a dash, a Windows or scratch path, a secret name, an environment line for threads, a sys.path line or a studio tagline",
      not re.search(DASH, src_all) and not re.search(r"C:\\|wave-g|wave-y2|wave-y3|wave-dg1|GEMINI_API_KEY|SERVICE_KEY|OMP_NUM_THREADS|sys\.path|THE UNIVERSE WITHIN|PRECISE IRIS", src_all),
      re.findall(r"C:\\|wave-g|wave-y2|wave-y3|wave-dg1|GEMINI_API_KEY|OMP_NUM_THREADS|sys\.path", src_all)[:5])
INVISIBLE = re.compile("[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\u00ad\u061c\u180e\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff\ufff9-\ufffb]")
check("no module holds a raw invisible, control or bidirectional character", not any(INVISIBLE.search(read(m)) for m in mods))


def empty_containers(path):
    """Names assigned at module level to an EMPTY dict, list or set: the signature of a cache that grows with the eyes seen."""
    out = []
    for node in ast.parse(read(path)).body:
        v = getattr(node, "value", None)
        empty = (isinstance(v, ast.Dict) and not v.keys) or (isinstance(v, (ast.List, ast.Set)) and not v.elts) or \
            (isinstance(v, ast.Call) and getattr(v.func, "id", "") in ("dict", "list", "set", "defaultdict", "OrderedDict") and not v.args)
        if empty:
            out += [t.id for t in (node.targets if isinstance(node, ast.Assign) else [node.target]) if isinstance(t, ast.Name)]
    return out


check("no module of the family keeps an empty module level dict, list or set (a cache): the caches that were keyed by the eye or the plate are BoundedCache (the scratch "
      "kept _PUP, _GATE, _LST, _cache, _DITHER_TILES and _RAG_THR as plain dicts)",
      not any(empty_containers(m) for m in mods), {os.path.basename(m): empty_containers(m) for m in mods if empty_containers(m)})
check("importing the family reads no file of its own, opens no socket and writes nothing: no open(), no os.environ, no subprocess, no np.load in any module of the family",
      not re.search(r"\bopen\(|os\.environ|subprocess|socket|np\.load|\.save\(", src_all), re.findall(r"\bopen\(|os\.environ|subprocess|socket|np\.load|\.save\(", src_all)[:5])
bad_layouts = []
for sid in COLLISION_STYLES:
    lo, hi = CT.eyes_range(sid)
    for n in range(lo, hi + 1):
        for lay in CT.layouts_for(sid, n):
            try:
                e, design, layout, fmt, clean = CX._setup({"style": sid, "eyes": n, "layout": lay})
                if design == "infinity" or design == "kiss":
                    sc = CL.pair_scene(fmt, 256, 1.3, False, False, "clean" if clean else design)
                elif design == "trio":
                    sc = CL.trio_scene(fmt, 256)
                elif design == "family":
                    sc = CL.family_scene(n, lay, fmt, 256)
                else:
                    sc = CL.chain_scene(n, fmt, 256)
                CL.check(sc)
                if sc.n != n or fmt not in e["canvases"]:
                    bad_layouts.append((sid, n, lay, fmt))
            except Exception as ex:  # noqa: BLE001
                bad_layouts.append((sid, n, lay, repr(ex)[:80]))
check("the registry and the family agree: every style, eye count and layout the registry lists for the five collision styles builds a scene on its default canvas with every iris "
      "inside it, and the default canvas is one the registry lists", not bad_layouts, bad_layouts[:5])
check("the registry's design names are the family's: infinity, kiss, trio, family, chain (Clean Infinity is the infinity design with the clean flag)",
      sorted({CT.engine_for(i, n)["design"] for i in COLLISION_STYLES for n in range(CT.eyes_range(i)[0], CT.eyes_range(i)[1] + 1)}) == sorted(CX.DESIGNS)
      and CT.engine_for("duo.clean", 2)["clean"] == 1 and CT.engine_for("duo.collision_infinity", 2)["clean"] == 0)
cost_rows = {}
for sid in COLLISION_STYLES:
    for n in range(CT.eyes_range(sid)[0], CT.eyes_range(sid)[1] + 1):
        eng = CT.engine_for(sid, n)
        cost_rows[(sid, n)] = CO.assess(CO.cost_key(eng, "dark", None), n, size=4096, side=CT.work_side(sid, n), factor=1.6)
check("every cost row the family needs exists (a master row and a preview row for each design and eye count), and the master of every style fits one call at the slow factor 1.6 "
      "at the working copy the registry gives it (2048 px for every collision style since WP7B, the trio included) except Family Colours with seven eyes (outside release 1, 1447 MB "
      "against the 1434 MB budget)", all(r["need_s"] is not None for r in cost_rows.values())
      and [k for k, r in cost_rows.items() if not r["ok"]] == [("grp.collision", 7)] and cost_rows[("grp.collision", 7)]["why"] == "memory",
      [(k, r["ok"], r["why"]) for k, r in cost_rows.items() if not r["ok"]])
trio4 = CO.assess("collision.trio", 3, side=4096, factor=1.6)
trio2 = CO.assess("collision.trio", 3, side=2048, factor=1.6)
check("the cost table is honest about the Trio (review of WP7A) and WP7B caps it at 2048 px: the spike's row (15.4 s, 929 MB) was a 2048 px copy's, the trio from 4096 px "
      "sources was measured at 26.6 s of render and self check (28.0 s in the spike's units, 992 MB), so at 1.6 it would need 52.5 s and its break-even factor is 1.58 at the 52 s budget (the spike's 2.80): "
      "it did not fit one art step of a 60 s function (it would of a 120 s one); a 2048 px copy needs 40.0 s and fits; the spike's own figures stay what the plan's table pins (no working copy named), and no other design's row moved",
      CT.work_side("grp.collision", 3) == 2048 and CO.measured("collision.trio", 3, 4096) == (28.0, 992) and CO.measured("collision.trio", 3, 2048) == (20.2, 778)
      and CO.cpu("collision.trio", 3) == 15.4 and abs(CO.step_need("collision.trio", 3, factor=1.6) - 32.3) < 0.06 and abs(CO.break_even_factor("collision.trio", 3, budget=52.0) - 2.80) < 0.011
      and 52.0 < trio4["need_s"] < 53.0 and (trio4["ok"] if CO.WORK_BUDGET_S > 53.0 else (trio4["why"] == "time" and not trio4["ok"]))
      and abs(CO.break_even_factor("collision.trio", 3, side=4096, budget=52.0) - 1.58) < 0.01
      and trio2["ok"] and 39.0 < trio2["need_s"] < 41.0 and 1000 < trio4["est_mb"] < CO.MEM_BUDGET_MB
      and all(CO.measured(k, n, sd) is None for k, n, sd in (("collision.family", 8, 2048), ("collision.kiss", 2, 2048), ("singles.powder", 1, 4096), ("collision.trio", 3, None)))
      and CO.cpu("collision.family", 8, 2048) == 16.8, (trio4, trio2))
# WP18 (the catalogue switch): this check said that no stage was raised (every collision style at the laboratory ceiling). The cutover raised Family Colours to a live
# ceiling for three eyes and to preview for four to eight, the three pair designs to preview; the chain stays in the laboratory; the registry's EFFECTIVE_DEFAULT holds
# everything at preview until the owner's tick.
check("the stages: the three pair designs and Family Colours for three to eight eyes have a live ceiling (the owner raised them on 2026-10-27, after the 4K master of each was "
      "drawn on production), and so has the chain for three and four eyes since 2027-01-02 (five and six stay in the laboratory); the default holds them at preview, so nothing is orderable before the owner's tick, and the admin can look at all five",
      all(CT.ceiling(i, 2) == "live" for i in ("duo.collision_infinity", "duo.clean", "duo.kiss_collision"))
      and [CT.ceiling("grp.collision", n) for n in range(3, 9)] == ["live"] * 6
      and [CT.ceiling("grp.chain", n) for n in range(3, 7)] == ["live", "live", "lab", "lab"]
      and all(not CT.orderable(i, n, strict=False) for i in COLLISION_STYLES for n in range(CT.eyes_range(i)[0], CT.eyes_range(i)[1] + 1))
      and all(CT.stage_with(i, n, None) == ("lab" if i == "grp.chain" and n > 4 else "preview") for i in COLLISION_STYLES for n in range(CT.eyes_range(i)[0], CT.eyes_range(i)[1] + 1))
      and all(CT.previewable(i, n) for i in COLLISION_STYLES for n in range(CT.eyes_range(i)[0], CT.eyes_range(i)[1] + 1) if i != "grp.chain" or n < 5)
      and not any(CT.previewable("grp.chain", n) for n in (5, 6))
      and all(CT.previewable(i, n, admin=True) for i in COLLISION_STYLES for n in range(CT.eyes_range(i)[0], CT.eyes_range(i)[1] + 1)),
      [(i, CT.ceiling(i, 3 if i.startswith("grp") else 2), CT.stage_with(i, 3 if i.startswith("grp") else 2, None)) for i in COLLISION_STYLES])
check("the family is the only place that writes the scene keys: they are the registry's ids (part of the prototype's seed, which only opts seed_mode legacy still uses), and scripts/check_styles.mjs allows exactly that file",
      "api/_lib/styles/collision/scenes.py" in read(os.path.join(REPO, "scripts", "check_styles.mjs")) and re.search(r"duo\.clean|grp\.chain", read(os.path.join(FAMILY, "scenes.py")))
      and not any(re.search(r"\b(solo|duo|grp)\.[a-z_]+", read(os.path.join(FAMILY, f))) for f in FAMILY_FILES if f not in ("scenes.py",)))

# ============================================================================================ 2. the golden replay
section("2. the golden replay: the pictures of this code (step B), then the scratch prototype's own (step A, the DG1 snapshot) with the prototype's seed")
FIX = {n: CC.fixture_bytes(n) for n in CC.fixture_names()}
check("the fixtures of the replay are the very bytes of the recording", all(hashlib.sha256(FIX[n]).hexdigest() == GOLD["fixtures"][n] for n in FIX),
      [n for n in FIX if hashlib.sha256(FIX[n]).hexdigest() != GOLD["fixtures"][n]])
print(f"   (recorded on {GOLD['machine']}; running on python {sys.version.split()[0]}, numpy {np.__version__}, Pillow {PIL.__version__})", flush=True)
check("the recording used the plates the owner's boards had: exactly the two retouched JET plates were taken from the baked library (their fits differ from the raw files'), "
      "every other plate from the prototype's own raw and 1K files (step A's recording; step B's names the same two)",
      GOLD["retouched_plates"] == GOLD_A["retouched_plates"] == ["P-CX-JET__medium_left_b75__pro4K__t2", "P-CX-JET__wide_right_b75__pro4K__t1"], GOLD["retouched_plates"])
check("the step B recording is the step B recording: it says step B, holds the frozen decisions of every case, and names the sha256 of the step A file it was made beside",
      GOLD.get("step") == "B" and all("frozen" in g for g in G.values()) and GOLD.get("stepA_file_sha256") and GOLD_A.get("step") is None
      and GOLD["fixtures"] == GOLD_A["fixtures"] and sorted(G) == sorted(G_A), (GOLD.get("step"), GOLD_A.get("step")))

# 2027-01-02: the infinities and the chain of a customer join by collision/flow.py (PRODUCTION join "flow"), held by test_infinity_flow.py. This suite keeps pinning the shared engine (the
# scenes, the powder, the compositor, the words, the plan freeze) through the woven lens of before, which every other value of the option still draws: the recordings are of it.
JOIN_LIVE = CX.PRODUCTION["join"]
CX.PRODUCTION.update(CC.WOVEN)

LAST = {}
SEEN = {"t": [], "plans": {}, "black": {}, "k": {}}
IRISES = {}


def port_render(design, eyes, fmt, size, names, date, bg, clean, opts, layout):
    r = CX.render(design, eyes, fmt, size, names, date, bg, clean, opts, layout)
    LAST["r"] = r
    return r


def legacy_render(design, eyes, fmt, size, names, date, bg, clean, opts, layout):
    """Step A's pictures: the prototype's seed (the bytes of the irises, the design, the scene key and the names), the decisions made in the place and way the prototype made them."""
    return CX.render(design, eyes, fmt, size, names, date, bg, clean, dict(opts or {}, seed_mode="legacy", **CC.PROTOTYPE_FINISH), layout)


def replay(cases, with_checks=True, golden=None, render=None, with_frozen=True):
    """The cases rendered on the port: [(case, record, differences)]. For every picture of 1024 px and less the hard rules of section 3 are measured on the way."""
    golden = G if golden is None else golden
    out = []
    for c in cases:
        rec = CC.render_case(render or port_render, C.Iris, FIX, c, IRISES, with_frozen=with_frozen)
        g = golden[c["key"]]
        diff = [k for k in (("sha", "seed", "facts", "w", "h") + (("frozen",) if with_frozen else ())) if rec[k] != g[k]]
        out.append((c, rec, diff))
        r = LAST["r"]
        plans = list((r.cfg.plans or {}).values()) if render is None else []        # the step A replay (another render function) leaves LAST and SEEN alone
        if plans:
            SEEN["plans"][c["key"]] = (list(plans[0].a), [round(float(v), 6) for v in plans[0].hw_k], round(plans[0].info["K_chosen"], 3))
        if with_checks and c["size"] <= 1024:
            rep = CX.selfcheck(r, c["design"], [c["key"].split(".")[0], r.info.get("design_used", c["design"]), c["layout"] or "x"], c["names"], c["date"])
            SEEN["t"].append((c["key"], rep["ok"], {k: v["ok"] for k, v in rep["checks"].items()}, rep))
        if c["size"] >= 2048:
            IRISES.clear()
            gc.collect()
    return out


t0 = time.time()
ALL = CC.cases()
GROUPS = [
    ("infinity", "the three pairs at 1024 px on 3:2 (a blue and a dark brown, a blue and a green, a grey and an amber)", lambda c: c["design"] == "infinity" and not c["clean"] and c["size"] == 1024
        and c["fmt"] == "3:2" and not c["opts"] and not c["names"] and c["eyes"] in (list(CC.BB), list(CC.BG), list(CC.GA)), 3),
    ("clean infinity", "the three pairs at 1024 px", lambda c: c["design"] == "infinity" and c["clean"] and c["size"] == 1024 and c["fmt"] == "3:2" and not c["names"], 3),
    ("kiss", "the three pairs at 1024 px", lambda c: c["design"] == "kiss" and c["size"] == 1024 and c["fmt"] == "3:2" and not c["names"], 3),
]
for name, what, sel, n_want in GROUPS:
    rows = replay([c for c in ALL if sel(c)])
    bad = [(c["key"], d) for c, _, d in rows if d]
    check(f"{name}: {what} give the recorded pictures, seeds, fronts, edge modes, plates and frozen decisions, byte for byte", len(rows) == n_want and not bad, str(bad) + NOTE)
rest = [c for c in ALL if not any(sel(c) for _, _, sel, _ in GROUPS) and c["size"] < 4096]
for design in CX.DESIGNS:
    rows = replay([c for c in rest if c["design"] == design])
    bad = [(c["key"], d) for c, _, d in rows if d]
    check(f"{design}: the other {len(rows)} cases (the other canvases, sizes, words, layouts and switches) equal the recorded pictures, byte for byte", rows and not bad, str(bad[:4]) + NOTE)
big = [c for c in ALL if c["size"] == 4096]
rows = replay(big)
bad = [(c["key"], d) for c, _, d in rows if d]
check(f"{len(big)} masters at 4096 px (a pair in the three builds, the trio, a family of four) equal the recorded pictures, byte for byte (the 4096 picture is the 1024 picture "
      "sample for sample)", len(rows) == len(big) and not bad, str(bad) + NOTE)
print(f"   (replayed in {time.time() - t0:.0f} s, {len(ALL)} cases)", flush=True)
check("the recording holds exactly the cases of the list and no other", sorted(G) == sorted(c["key"] for c in ALL), sorted(set(G) ^ {c["key"] for c in ALL})[:5])
with mock.patch.dict(CMP.PRESETS["ref"], {"a_in": 0.70}), mock.patch.dict(CMP.PRESETS["ref_deep"], {"a_in": 0.70}):          # Collision Infinity draws the ref_deep edge since pairs phase 1
    moved = CC.render_case(port_render, C.Iris, FIX, [c for c in ALL if c["key"] == "infinity.blue+green.3:2.1024"][0], {})
check("the replay can fail: a change of the strength of the contact edge moves the hash of a pair", moved["sha"] != G["infinity.blue+green.3:2.1024"]["sha"])
check("the production switches of the family are what the recording passed: the contact edge of the owner's reference and the prototype's own defaults for everything else",
      CX.PRODUCTION == dict(CC.PRODUCTION, **CC.WOVEN) and JOIN_LIVE == CC.PRODUCTION["join"] == "flow" and CX.PRODUCTION["edge"] == "ref" and CX.PRODUCTION["zone_c"] is True and CX.PRODUCTION["seam"] == "plan" and CX.PRODUCTION["seam_dust"] is False,
      CX.PRODUCTION)

section("2b. step A: the scratch prototype's own pictures drawn with the prototype's seed (opts seed_mode legacy): the proof that step B changed the seed and the place of the decisions and nothing else")
t0 = time.time()
n_a = 0
for design in CX.DESIGNS:
    rows = replay([c for c in ALL if c["design"] == design], with_checks=False, golden=G_A, render=legacy_render, with_frozen=False)
    bad = [(c["key"], d) for c, _, d in rows if d]
    n_a += len(rows)
    check(f"step A, {design}: the {len(rows)} cases (sizes 512, 1024 and 4096, the other canvases, the words, the switches, the layouts) with the prototype's seed give the scratch prototype's pictures, "
          "seeds, fronts, edge modes, fallbacks and plates, byte for byte", rows and not bad, str(bad[:4]) + NOTE)
print(f"   (step A replayed in {time.time() - t0:.0f} s, {n_a} cases)", flush=True)
# pairs phase 1 (2026-10-14): the recording is step B plus the finish of the pairs, which draws the hairline only where BOTH bands are dark: the clean infinity of a blue iris and a dark brown one
# (a hairline in step A, a dark contour now) moved, and the edge modes of the pairs may only have LOST a hairline since step A, never gained one
# pairs phase 2 (2026-10-14): the clean infinity takes the deeper valley of H10 as well, so every clean infinity picture of the recording that draws the weave moved since step A, too
check("step B really changed the pictures (the replay of step A is not the replay of step B): most cases moved, the clean infinity's among them (the seed dithers pure black; the finish of the pairs "
      "took the hairline of the blue and dark brown pair away and gave the weave the deeper valley of H10), and the facts of every case (design, lens, fronts, fallbacks) are the same",
      sum(1 for k in G if G[k]["sha"] != G_A[k]["sha"]) >= 57 and all(G[k]["sha"] != G_A[k]["sha"] for k in G if k.startswith("infinity.clean."))
      and all(G[k]["facts"].get(c) == G_A[k]["facts"].get(c) for k in G for c in ("design_used", "lens_mode", "lens_K", "overlap_fallback", "fallback", "rules", "d_over_R", "gate_fail", "auto_hairline"))
      and all(set(G[k]["facts"]["edge_modes"]) <= set(G_A[k]["facts"]["edge_modes"]) and (G[k]["facts"]["edge_modes"] == G_A[k]["facts"]["edge_modes"] or k.split(".")[0] in ("infinity", "kiss")) for k in G),
      sum(1 for k in G if G[k]["sha"] != G_A[k]["sha"]))

# ============================================================================================ 3. the hard rules
section("3. the hard rules on every picture of the replay (synthetic eyes)")
FLOWER6 = "family.blue+brown+green+grey+amber+blue2.1:1.512.flower"          # the known defect of the layouts (below)
CASE = {c["key"]: c for c in ALL}
DEFAULT_LAYOUT = {4: "zigzag", 5: "brick", 6: "brick", 7: "ring", 8: "ring"}      # what family_scene draws when the spec names no layout
T3_ONLY = [t for t in SEEN["t"] if not t[1] and "dust" not in t[0] and t[0] != FLOWER6 and {k for k, v in t[2].items() if not v} == {"t3"}]
KNOWN_T3 = [t for t in T3_ONLY if (CASE[t[0]]["design"] == "family" and CASE[t[0]]["layout"] != DEFAULT_LAYOUT[len(CASE[t[0]]["eyes"])])
            or (CASE[t[0]]["design"] == "chain" and all(s + 0.015 >= f for s, f in zip(t[3]["checks"]["t3"]["shares"], t[3]["checks"]["t3"]["floors"])))]
bad = [(t[0], {k: v for k, v in t[2].items() if not v}) for t in SEEN["t"] if not t[1] and "dust" not in t[0] and t[0] != FLOWER6 and t not in KNOWN_T3]
check(f"T1, T2, T3, T6, T7, T12, T18 and T19 on the {len(SEEN['t']) - 1 - len(KNOWN_T3)} pictures of 1024 px and less that are not one of the {len(KNOWN_T3) + 1} known misses below: the iris is "
      "the graded iris byte for byte outside the seam band and the contact strips, the pupil grown by 0.01 R is untouched, every iris keeps its visible share, nothing of the matter lies "
      "on an iris, the words are the customer's, no hearts, the iris size floor and the stacking rule hold", len(SEEN["t"]) >= 50 and not bad, bad[:4])
check("the known T3 misses (the visible share floor, found by this check on synthetic eyes and left as the prototype has it): only Family Colours in a layout that is not the default of its "
      "eye count (a brick of four eyes 0.76 and a flower of eight 0.77 against 0.82: the brief tested the defaults only) and the end irises of a chain by half a point or so (0.895 "
      "against 0.90 with the planned seam leaning toward the first eye); the pairs, the trio and the default layouts of the family all keep their floors, and the self check would hold such "
      "an order for review",
      KNOWN_T3 and len(T3_ONLY) == len(KNOWN_T3) and all(CASE[t[0]]["design"] in ("family", "chain") for t in KNOWN_T3)
      and all(t[3]["checks"]["t3"]["ok"] for t in SEEN["t"] if CASE[t[0]]["design"] in ("infinity", "kiss", "trio")),
      [(t[0], t[3]["checks"]["t3"]["shares"], t[3]["checks"]["t3"]["floors"]) for t in T3_ONLY if t not in KNOWN_T3])
print("   known T3 misses: " + "; ".join(f"{t[0]} {min(t[3]['checks']['t3']['shares']):.3f}" for t in KNOWN_T3), flush=True)
fl6 = [t for t in SEEN["t"] if t[0] == FLOWER6]
check("the one known defect of the layouts, found by this check and left as the prototype has it (step A is verbatim): Family Colours as a flower of SIX eyes puts the five petals 1.94 R apart, "
      "which is no contact (the rule is below 1.90 R) and still an overlap of 0.06 R, so the later petal's rim covers the earlier one's zone A over a few pixels (T1 and T6 fail on at most "
      "a hundred pixels at 0.94 to 0.95 R; every other check holds). The self check finds it, and a paid order of it would be held for review: WP7B does not offer that layout "
      "(section 8), the laboratory still draws it",
      len(fl6) == 1 and not fl6[0][1] and not fl6[0][2]["t1"] and not fl6[0][2]["t6"] and all(v for k, v in fl6[0][2].items() if k not in ("t1", "t6"))
      and 0 < fl6[0][3]["checks"]["t1"]["bad"] < 100, [(t[0], t[2], t[3]["checks"]["t1"]) for t in fl6])
dust = [t for t in SEEN["t"] if "dust" in t[0]]
check("the D15 seam dust (a laboratory switch, off in production) lies on the back iris by design: the check excludes the pixels it touched, and everything else holds",
      len(dust) == 1 and dust[0][1], [t[2] for t in dust])
t1 = [t[3]["checks"]["t1"] for t in SEEN["t"] if t[0] != FLOWER6]
check("T1 in numbers: the largest difference of a pure zone A pixel from the graded iris is 0 on every picture, with five million pixels or more checked in all",
      all(x["max_abs_diff"] == 0 and x["bad"] == 0 for x in t1) and sum(x["checked"] for x in t1) > 5_000_000, (max(x["max_abs_diff"] for x in t1), sum(x["checked"] for x in t1)))
t3 = {t[0]: t[3]["checks"]["t3"] for t in SEEN["t"]}
check("T3 in numbers (the brief's definition: inside 0.985 R): the visible shares of the pairs are 87 percent and more in the woven build and 93 percent and more in the Kiss",
      all(min(v["shares"]) >= 0.87 - 0.004 for k, v in t3.items() if k.startswith(("infinity", "clean"))) and all(min(v["shares"]) >= 0.93 - 0.004 for k, v in t3.items() if k.startswith("kiss")),
      {k: min(v["shares"]) for k, v in t3.items() if k.startswith(("infinity", "clean", "kiss"))})
check("the report of the check is small and JSON safe (it travels in the artwork record): under 6 KB for every picture",
      all(len(json.dumps(t[3])) < 6000 for t in SEEN["t"]), max(len(json.dumps(t[3])) for t in SEEN["t"]))

# ============================================================================================ 4. the seam of DG1
section("4. the seam of DG1: smooth, inside the owner's budget E1, the same at every size, with the stack lens as the safety net")
weave = [k for k in SEEN["plans"] if k.startswith(("infinity", "clean")) and "stack" not in k and ".1:1." not in "" and G[k]["facts"]["lens_mode"] == "weave"]
facts_w = {t[0]: t[3]["checks"]["seam"] for t in SEEN["t"] if t[3]["checks"]["seam"].get("weave")}
check(f"the owner's budget E1 on every woven pair of the replay ({len(facts_w)}): the pixels that are really mixed (0.02 < w < 0.98) are at most about 3 percent of an iris, the seam "
      "band (the blend's support as the integrity test pads it) at most 4 percent",
      len(facts_w) >= 20 and all(f["ok"] and f["mixed"] <= 0.03 and f["support"] <= 0.03 and f["e1"] <= 0.04 for f in facts_w.values()),
      {k: v for k, v in facts_w.items() if not v["ok"]})
print(f"   (mixed {max(f['mixed'] for f in facts_w.values()):.4f}, support {max(f['support'] for f in facts_w.values()):.4f}, band {max(f['e1'] for f in facts_w.values()):.4f}, "
      f"limits 0.03 / 0.03 / 0.04)", flush=True)


def tortuosity(plan, n=400):
    """Length of the planned seam line over its chord, over the stretch of the lens the blend uses (0.92 of its half width): 1.000 is a straight line."""
    s = np.linspace(-0.92 * plan.L, 0.92 * plan.L, n).astype(np.float32)
    c = plan.line(s).astype(np.float64)
    return float(np.hypot(np.diff(s.astype(np.float64)), np.diff(c)).sum() / np.hypot(s[-1] - s[0], c[-1] - c[0])), float(c.max() - c.min())


tw = []
for key, c in ((k, [c for c in ALL if c["key"] == k][0]) for k in ("infinity.blue+brown.3:2.1024", "infinity.blue+green.3:2.1024", "infinity.grey+amber.3:2.1024")):
    rr = CX.render(c["design"], [C.Iris(FIX[n], n) for n in c["eyes"]], c["fmt"], 512)
    pl = list(rr.cfg.plans.values())[0]
    tw.append((key, tortuosity(pl), pl.info["K_chosen"], pl.info["hw_min"], pl.info["hw_max"]))
two_ = [C.Iris(FIX["blue"], "a"), C.Iris(FIX["brown"], "b")]
leg_ = lambda design="infinity", names=None: CX.render(design, two_, "3:2", 128, names, None, "dark", False, {"seed_mode": "legacy"}, None).seed
check("the prototype's seed (opts seed_mode legacy, step A) has the customer's names in it, the very thing step B took out (section 8): other names draw another legacy seed, so do the design "
      "and the eyes' own bytes",
      leg_(names=["Anna", "Max"]) != leg_(names=["Ana", "Max"]) and leg_(names=["Anna", "Max"]) == leg_(names=["Anna", "Max"]) and leg_() != leg_("kiss"), "")
check("the seam is a smooth planned curve, not a torn one: its length over its chord is under 1.02 (the round 2c seam wandered to 1.38 to 1.72, the owner's own references measure 1.03 to "
      "1.22) and it leans at most 0.13 R from end to end", all(t[1][0] < 1.02 and t[1][1] <= SP.EXT_MAX + 1e-6 for t in tw), tw)
check("the blend's half width is inside the planner's bounds (0.040 R for the most alike pair, 0.095 R for the most different, scaled down to the owner's budget, never below half of 0.040)",
      all(0.5 * SP.HW_LO - 1e-6 <= t[3] and t[4] <= SP.HW_HI + 1e-6 for t in tw), [(t[0], t[3], t[4]) for t in tw])
p_a, p_b = SEEN["plans"]["infinity.blue+brown.3:2.512"], SEEN["plans"]["infinity.blue+brown.3:2.4096"]
p_c = SEEN["plans"]["infinity.blue+brown.3:2.1024"]
check("the plan is the same at every size: the seam of the pair at 512, 1024 and 4096 px has the same coefficients, the same half widths and the same colour step (a function of the "
      "canonical grade and the geometry, no random number)", p_a == p_b == p_c, (p_a[0], p_b[0], p_c[0]))
c_a = SP.plan_seam(C.Iris(FIX["blue"], "a"), C.Iris(FIX["brown"], "b"), 1.3, 1.0, 0.0, K.pupil(C.Iris(FIX["blue"], "a")), K.pupil(C.Iris(FIX["brown"], "b")), C)
c_b = SP.plan_seam(C.Iris(FIX["blue"], "a"), C.Iris(FIX["brown"], "b"), 1.3, 1.0, 0.0, K.pupil(C.Iris(FIX["blue"], "a")), K.pupil(C.Iris(FIX["brown"], "b")), C)
check("planning twice gives the identical plan (deterministic: no clock, no random number)", c_a.a == c_b.a and np.array_equal(c_a.hw_k, c_b.hw_k) and c_a.info["K_chosen"] == c_b.info["K_chosen"])
check("the rule of the safety net: a pair is drawn in STACK mode when the colour step across its planned seam is above K 62, and woven otherwise (the net fires on none of the three "
      "synthetic pairs, as on none of the 441 pairs of the 23 gate-passing eyes of the design round)",
      LM.K_STACK == 62.0 and LM.decide({"K_chosen": 61.99}) == "weave" and LM.decide({"K_chosen": 62.01}) == "stack" and LM.decide({"K_chosen": 99}, "weave") == "weave"
      and LM.decide({"K_chosen": 1}, "stack") == "stack" and all(G[k]["facts"]["lens_mode"] == "weave" and G[k]["facts"]["lens_K"] < LM.K_STACK
                                                                for k in G if k.startswith("infinity.") and "stack" not in k and G[k]["facts"]["lens_mode"] is not None), "")
check("the stack lens sits at least 1.57 R apart and at most at the Kiss distance (so that the back iris keeps its 87 percent), and a stack is recorded: design_used stack, fallback "
      "stack_contrast, one iris in front, no weave, no seam plan",
      LM.stack_distance(1.30) == 1.57 and LM.stack_distance(1.65) == 1.65 and LM.stack_distance(1.90) == 1.70
      and all(G[k]["facts"]["design_used"] == "stack" and G[k]["facts"]["fallback"] == "stack_contrast" and G[k]["facts"]["rules"][0][2] in ("front_a", "front_b")
              and abs(G[k]["facts"]["d_over_R"][0] - 1.57) < 0.02 and k not in SEEN["plans"] for k in G if k.endswith(".stack")), [G[k]["facts"] for k in G if k.endswith(".stack")])
stk = [t for t in SEEN["t"] if t[0].endswith(".stack")]
check("forced, the stack lens passes the integrity test, the pupil test and the visible share floor of 87 percent (T1, T2, T3), and has no seam to measure",
      len(stk) == 2 and all(t[1] and t[2]["t1"] and t[2]["t2"] and t[2]["t3"] and t[3]["checks"]["seam"] == {"ok": True, "weave": False} for t in stk), [(t[0], t[2]) for t in stk])
a_, b_ = C.Iris(FIX["green_bar" if "green_bar" in FIX else "blue"], "a"), None
bar = C.Iris(SI.png_bytes("dark_brown_bar"), "bar")
blue = C.Iris(FIX["blue"], "blue")
ex1 = raises(lambda: CX.render("infinity", [bar, blue], "3:2", 256), E.NotOffered)
ex2 = raises(lambda: CX.render("infinity", [blue, bar], "3:2", 256), E.NotOffered)
ex3 = raises(lambda: CX.render("kiss", [blue, bar], "3:2", 256), E.NotOffered)
check("a bar pupil (a horse, a goat) is refused in every design and order, with the reason bar_pupil: the caller answers available false and no picture is made (D17, C9)",
      all(isinstance(x, E.NotOffered) and x.why == "bar_pupil" for x in (ex1, ex2, ex3)), (ex1, ex2, ex3))
kept = CX.render("infinity", [bar, blue], "3:2", 256, opts={"allow_bar": True})
check("... unless a board asks for the flag only (opts allow_bar): the picture is made and info says not_offered", "bar pupil" in kept.info.get("not_offered", ""), kept.info.get("not_offered"))

# ============================================================================================ 5. the tests of the brief
section("5. the tests of the brief on the port")
dark_k = {t[0]: t[3]["checks"]["t4"] for t in SEEN["t"] if t[0].split(".")[0] in ("infinity", "kiss", "trio", "family", "chain") and t[0].endswith(".1024")}
clean_pairs = [c for c in ALL if c["clean"] and c["size"] == 1024 and c["fmt"] == "3:2"]
outside = []
for c in clean_pairs:
    r = CX.render(c["design"], [C.Iris(FIX[n], n) for n in c["eyes"]], c["fmt"], 1024, None, None, "dark", True, None, None)
    img8 = np.asarray(r.img)
    mask = np.ones(img8.shape[:2], bool)
    yy, xx = np.ogrid[:img8.shape[0], :img8.shape[1]]
    for d in r.discs:
        mask &= ((xx - d.cx) ** 2 + (yy - d.cy) ** 2) > (1.03 * d.R) ** 2
    outside.append(float((np.asarray(r.img.convert("L"))[mask] < 3).mean()) if False else float(((img8[mask].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)) < 3.0).mean()))
check("T4 for Clean Infinity: everything outside the irises is pure black (at least 99.9 percent of the pixels more than 1.03 R from an iris have luma under 3)",
      outside and all(o >= 0.999 for o in outside), outside)
print("   T4 measured (the black share, luma under 12, and the brief's range): " + ", ".join(
    f"{k.split('.')[0]} {v['share']:.2f}{'' if v['in_range'] is None else (' ok' if v['in_range'] else ' OUT')}" for k, v in sorted(dark_k.items())), flush=True)
fl = CX.render("infinity", [C.Iris(FIX["blue"], "a"), C.Iris(FIX["brown"], "b")], "3:2", 512, opts={"flood": 5.0})
rep_fl = CX.selfcheck(fl, "infinity", ["x", "infinity", "pair"], [], "")
white = float((np.asarray(fl.img.convert("L")) > 240).mean())
check("T6, no matter on an iris: the whole effect layer flooded with +5 of light turns the background white and still leaves every pure zone A pixel the graded iris",
      white > 0.5 and rep_fl["checks"]["t1"]["bad"] == 0 and rep_fl["checks"]["t6"]["ok"], (white, rep_fl["checks"]["t1"]))
words = CX.render("infinity", [C.Iris(FIX["blue"], "a"), C.Iris(FIX["brown"], "b")], "3:2", 256, ["Anna", "Max"], "12 MAY 2026")
words3 = CX.render("family", [C.Iris(FIX[n], n) for n in ("blue", "brown", "green")], "3:2", 256, ["Anna", "Max", "Lina"], None, "dark", False, None, "diag")
words_kiss = CX.render("kiss", [C.Iris(FIX["blue"], "a"), C.Iris(FIX["brown"], "b")], "3:2", 256, ["Anna", "Max"], None)
none_ = CX.render("infinity", [C.Iris(FIX["blue"], "a"), C.Iris(FIX["brown"], "b")], "3:2", 256)
check("T7, the only text is the customer's: none by default; names drawn in capitals joined by an infinity sign for the infinity designs, an ampersand for a Kiss and a middle dot for "
      "groups; the date as typed; nothing else, in the log or in the source",
      none_.info["text"] == [] and words.info["text"] == ["ANNA \u221e MAX", "12 MAY 2026"] and words_kiss.info["text"] == ["ANNA & MAX"] and words3.info["text"] == ["ANNA \u00b7 MAX \u00b7 LINA"]
      and not re.search(r"SNAPEYES|SUPERNOVA|THE UNIVERSE WITHIN|PRECISION IRIS ART", src_all), (none_.info["text"], words.info["text"], words_kiss.info["text"], words3.info["text"]))
rep_w = CX.selfcheck(words, "infinity", ["x", "infinity", "pair"], ["Anna", "Max"], "12 MAY 2026")
check("... and the check reads the draw log: the names and the date pass T7, a line that is not the customer's would not",
      rep_w["checks"]["t7"]["ok"] and rep_w["checks"]["t7"]["drawn"] == 2 and not SCK.t7_text([{"kind": "names", "text": "THE STUDIO", "px": 9, "baseline": 1}],
                                                                                           CX.customer_strings(["Anna"], ""))["ok"], rep_w["checks"]["t7"])
dk = {k: G[k]["facts"] for k in G if k == "infinity.brown+brown2.3:2.1024"}
check("T10, the contact edge reads: a pair whose two bands are dark (two dark browns) falls back to the hairline contact (edge mode hairline, both band L* under 26), and the "
      "pairs with a light iris keep the dark edge", dk["infinity.brown+brown2.3:2.1024"]["edge_modes"] == {"0": "hairline"}
      and G["infinity.blue+green.3:2.1024"]["facts"]["edge_modes"] == {}, (dk, G["infinity.blue+green.3:2.1024"]["facts"]["edge_modes"]))
check("T10, the hairline retry still fires: with the brief's own edge preset a contact whose edge does not read at 320 px (a step of L* under 8 against the back iris) is drawn again in "
      "hairline mode (info auto_hairline), as the recording says and the replay of that picture reproduced",
      G["infinity.blue+green.3:2.512.brief"]["facts"].get("auto_hairline") == [0] and G["infinity.blue+green.3:2.512.brief"]["facts"]["edge_modes"] == {"0": "hairline"}, G["infinity.blue+green.3:2.512.brief"]["facts"])
hearts = re.compile("heart|love|valentine|cupid", re.I)
check("T12, no hearts: no id, slug, layout id or layout name of the collision styles holds the word, and nothing the render draws does",
      not any(hearts.search(x) for i in COLLISION_STYLES for x in (i, CT.slug_of(i), CT.name_of(i), *[l for n in range(CT.eyes_range(i)[0], CT.eyes_range(i)[1] + 1) for l in CT.layouts_for(i, n)]))
      and not hearts.search(src_all.replace("heart", "") if False else re.sub(r"(?i)hearth", "", src_all)) and all(t[2]["t12"] for t in SEEN["t"]), "")
a_, b_ = C.Iris(FIX["blue"], "a"), C.Iris(FIX["green"], "b")
d1 = CX.render("infinity", [a_, b_], "3:2", 512).info["d_over_R"]
d2 = CX.render("infinity", [a_, b_], "3:2", 512).info["d_over_R"]
orig_pupil = K.pupil


def wide_pupil(ir):
    p = dict(orig_pupil(ir))
    p["r_theta"] = np.full_like(p["r_theta"], 0.52)
    p["cx"], p["cy"], p["rp"] = 0.0, 0.0, 0.52
    return p


with mock.patch.object(K, "pupil", wide_pupil):
    rf = CX.render("infinity", [a_, b_], "3:2", 512)
check("T13, the overlap solver: the distance is deterministic; a pupil that reaches beyond 0.47 R makes Collision Infinity fall back to the Kiss geometry (design kiss, overlap_fallback "
      "logged, d 1.70 R); and the same fallback from the pixels of a wide pupil (the fixture) is in the recording",
      d1 == d2 and rf.info.get("overlap_fallback") is True and rf.info["design_used"] == "kiss" and abs(rf.info["d_over_R"][0] - CL.D_KISS) < 0.02
      and G["infinity.wide+green.3:2.1024"]["facts"]["design_used"] == "kiss" and G["infinity.wide+green.3:2.1024"]["facts"]["overlap_fallback"] is True, (d1, d2, rf.info.get("d_raw")))


def painted_wide(r, kind="dark_brown", seed=51):
    """A synthetic restored iris whose pupil is painted r R wide (the recipe of collision_cases.fixture_bytes for the 0.52 R fixture, any radius): PNG bytes."""
    a = np.asarray(SI.make(kind=kind, pupil="round", seed=seed), np.float32).copy()
    n_ = a.shape[0]
    ax_ = np.arange(n_, dtype=np.float32) + 0.5 - n_ / 2.0
    rr_ = np.sqrt(ax_[None, :] ** 2 + ax_[:, None] ** 2) / np.float32(SI.R_FRAC * n_)
    w_ = np.clip((r - rr_) / 0.02 + 0.5, 0.0, 1.0)[..., None]
    b_ = io.BytesIO()
    Image.fromarray(np.clip(a * (1 - w_) + np.asarray((7, 7, 9), np.float32) * w_ + 0.5, 0, 255).astype(np.uint8), "RGB").save(b_, "PNG", compress_level=3)
    return b_.getvalue()


# the Trio keeps the owner's measured isosceles unless the pupils that meet need more room (A12 triage, finding 2: a dark brown eye with a pupil 0.60 R wide at the base, the front iris
# was cut by the compositor's rule that no pupil is ever covered, T1 and T6 counted 3458 pixels, the master was held for review)
reach_const = lambda r_: (lambda i_, u_: r_)      # noqa: E731
rot_reach = lambda i_, u_: {0: 0.60}.get(i_, 0.30)      # noqa: E731
check("Trio distances: every pupil that fits keeps the measured isosceles (1.53 R and 1.71 R: a reach of up to 0.505 R toward the base partner, 0.685 R toward a flank partner), a wider one opens "
      "the base by the rule of the pair designs (1 + reach + 0.025), a very wide one the flanks too, never above 1.90 R, and the iris that is the base left or right depends on the rotation",
      CL.trio_distances(reach_const(0.30)) == (CL.TRIO_BASE, CL.TRIO_FLANK) and CL.trio_distances(reach_const(0.50)) == (CL.TRIO_BASE, CL.TRIO_FLANK)
      and CL.trio_distances(reach_const(0.504)) == (CL.TRIO_BASE, CL.TRIO_FLANK) and abs(CL.trio_distances(reach_const(0.51))[0] - 1.535) < 1e-9
      and CL.trio_distances(reach_const(0.51))[1] == CL.TRIO_FLANK and abs(CL.trio_distances(reach_const(0.60))[0] - 1.625) < 1e-9 and CL.trio_distances(reach_const(0.60))[1] == CL.TRIO_FLANK
      and all(abs(v_ - 1.725) < 1e-9 for v_ in CL.trio_distances(reach_const(0.70))) and CL.trio_distances(reach_const(0.95)) == (CL.TRIO_D_MAX, CL.TRIO_D_MAX)
      and CL.trio_distances(rot_reach, 0) == (CL.TRIO_BASE, CL.TRIO_FLANK) and abs(CL.trio_distances(rot_reach, 1)[0] - 1.625) < 1e-9 and abs(CL.trio_distances(rot_reach, 2)[0] - 1.625) < 1e-9,
      (CL.trio_distances(reach_const(0.60)), CL.trio_distances(reach_const(0.70)), CL.trio_distances(rot_reach, 0), CL.trio_distances(rot_reach, 1), CL.trio_distances(rot_reach, 2)))
sc_d, sc_w = CL.trio_scene("1:1", 512), CL.trio_scene("1:1", 512, reach=reach_const(0.30))
sc_o = CL.trio_scene("1:1", 512, reach=reach_const(0.60))
check("a Trio scene built with pupils that fit is the scene without them (the same centres, radii, rules and notches: no picture of an ordinary eye moves), and one built with a wide pupil is opened "
      "to the distance of the rule on the base, lower in the box by what the apex lost, and still inside the canvas",
      sc_d.centres == sc_w.centres and sc_d.R == sc_w.R and [(r.a, r.b, r.mode, r.d) for r in sc_d.rules] == [(r.a, r.b, r.mode, r.d) for r in sc_w.rules] and sc_d.box == sc_w.box
      and abs(sc_o.rules[0].d / sc_o.R[0] - 1.625) < 1e-9 and sc_o.rules[1].d / sc_o.R[0] < CL.TRIO_FLANK + 1e-9 and CL.check(sc_o), (sc_o.rules[0].d / sc_o.R[0], sc_o.rules[1].d / sc_o.R[0]))
eyes_tw = [C.Iris(FIX["green"], "tw0", eye_id="0" * 15 + "1"), C.Iris(FIX["blue"], "tw1", eye_id="0" * 15 + "2"), C.Iris(painted_wide(0.60), "tw2", eye_id="0" * 15 + "3")]
reach_tw = PUPM.reach(K.pupil(eyes_tw[2]), (-1.0, 0.0))
spec_tw = {"style": "grp.collision", "eyes": 3, "layout": "trio", "frozen": {"fronts": {"0": "front_a"}, "hairline": []}}      # the base left (the blue eye) in front of the wide pupil
pv_tw = CX.preview(eyes_tw, spec_tw, size=1024, check=True)
ck_tw = pv_tw.selfcheck["checks"]
dR_tw = pv_tw.log["d_over_R"]
check("a Trio whose base right iris has a pupil 0.60 R wide (measured %.3f R) behind the base left iris: the contacts are opened (the base is %.3f R, not 1.53), the front iris is not cut (T1 and T6: "
      "no pixel of its zone A is another iris's), the pupil is not covered (T2), and the whole self check is green; with the measured isosceles the same eyes fail T1 and T6 by the cut"
      % (reach_tw, dR_tw[0]),
      0.58 < reach_tw < 0.70 and dR_tw[0] > 1.60 and ck_tw["t1"]["ok"] and ck_tw["t1"]["bad"] == 0 and ck_tw["t6"]["ok"] and ck_tw["t2"]["ok"] and pv_tw.selfcheck["ok"], (reach_tw, dR_tw, ck_tw["t1"], ck_tw["t2"]))
with mock.patch.object(CL, "trio_distances", lambda reach_, rotate=0: (CL.TRIO_BASE, CL.TRIO_FLANK)):
    pv_tf = CX.preview([C.Iris(FIX["green"], "tw0", eye_id="0" * 15 + "1"), C.Iris(FIX["blue"], "tw1", eye_id="0" * 15 + "2"), C.Iris(painted_wide(0.60), "tw2", eye_id="0" * 15 + "3")],
                       spec_tw, size=1024, check=True)
check("... and that is what the opening is for: without it (the distances of the measured isosceles forced) the same render is cut and the check says so (T1 and T6 count the same pixels, "
      "not zero), so the test above would fail on the old geometry",
      not pv_tf.selfcheck["checks"]["t1"]["ok"] and pv_tf.selfcheck["checks"]["t1"]["bad"] > 100 and pv_tf.selfcheck["checks"]["t1"]["bad"] == pv_tf.selfcheck["checks"]["t6"]["count"], pv_tf.selfcheck["checks"]["t1"])
del eyes_tw, pv_tw, pv_tf
gc.collect()
rows18 = []
for n in range(3, 9):
    sc = CL.family_scene(n, None, None, 1024)
    rows18.append(CL.dfloor_ok(sc))
for n, fmt in ((3, "3:2"), (4, "3:2"), (4, "3:1"), (5, "3:1"), (6, "3:1")):
    rows18.append(CL.dfloor_ok(CL.chain_scene(n, fmt, 1024)))
for fmt in ("3:2", "5:4", "1:1", "4:5", "9:19.5"):
    rows18.append(CL.dfloor_ok(CL.pair_scene(fmt, 1024, 1.3, False, False, "infinity")))
check("T18, the iris size floor: every default layout has an iris of at least 22 percent of the canvas width (the 3:1 chain at least 0.60 of its height)", all(rows18) and len(rows18) == 16, rows18)
rng = np.random.default_rng(7)
bad19, n19 = [], 0
for n, lay in ((4, "zigzag"), (4, "cluster"), (5, "brick"), (6, "brick"), (7, "brick"), (7, "flower"), (8, "brick"), (5, "flower"), (6, "flower")):
    for trial in range(23):
        Ls = rng.uniform(15, 85, size=n)
        sc1, sc2 = CL.family_scene(n, lay, None, 512), CL.family_scene(n, lay, None, 512)
        E.decide_fronts(sc1, lambda k, phi, Ls=Ls: float(Ls[k]))
        E.decide_fronts(sc2, lambda k, phi, Ls=Ls: float(Ls[k]))
        cnt = E.back_counts(sc1)
        n19 += 1
        if (max(cnt.values()) if cnt else 0) > 2 or [r.mode for r in sc1.rules] != [r.mode for r in sc2.rules]:
            bad19.append((n, lay, trial))
check(f"T19, the stacking solver: {n19} random colour sets on the zigzag, cluster, brick and flower layouts of four to eight eyes: no iris is the back one at more than two contacts, and the "
      "answer is deterministic", n19 >= 200 and not bad19, bad19[:5])

# ============================================================================================ 6. determinism, caches, guards, plates
section("6. determinism, bounded caches, the guards of render() and the plates")
a = CC.render_case(port_render, C.Iris, FIX, [c for c in ALL if c["key"] == "kiss.blue+brown.3:2.1024"][0], {})
check("the same eyes twice in one process give the same picture; so does a fresh Iris of the same bytes", a["sha"] == G["kiss.blue+brown.3:2.1024"]["sha"])
code = ("import sys; sys.path.insert(0, %r); sys.path.insert(0, %r); import hashlib, numpy as np, collision_cases as CC; from _lib.styles import core as C, collision as CX; C.IRIS_FINISH = False; "
        "fx = {n: CC.fixture_bytes(n) for n in ('blue', 'brown', 'green')}; "
        "CX.PRODUCTION['join'] = 'woven'; r = CX.render('infinity', [C.Iris(fx['blue'], 'a'), C.Iris(fx['green'], 'b')], '3:2', 512, ['Anna', 'Max']); "
        "t = CX.render('trio', [C.Iris(fx[n], n) for n in ('blue', 'brown', 'green')], '1:1', 512); "
        "print(hashlib.sha256(np.ascontiguousarray(np.asarray(r.img)).tobytes()).hexdigest(), hashlib.sha256(np.ascontiguousarray(np.asarray(t.img)).tobytes()).hexdigest())") % (API, HERE)
hs = []
for seed in ("0", "987"):
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=seed), timeout=300)
    hs.append(p.stdout.split())
here1 = CC.render_case(port_render, C.Iris, FIX, dict(CC.cases()[0], design="infinity", eyes=["blue", "green"], fmt="3:2", size=512, names=["Anna", "Max"], date="", clean=False,
                                                      layout=None, bg="dark", opts={}), {})
check("two fresh processes with different hash seeds draw the identical pair and trio (equal to this process's picture of the pair)",
      len(hs) == 2 and len(hs[0]) == 2 and hs[0] == hs[1] and hs[0][0] == here1["sha"], (hs, here1["sha"][:12]))
eyes_many = [C.Iris(SI.png_bytes_of(kind="blue", pupil="round", seed=100 + i, side=192), f"m{i}") for i in range(70)]
for ir in eyes_many:
    K.pupil(ir)
    E.band_lstar(ir, 0.0)
for ir in eyes_many[:66]:
    K.gate(ir)
check("the caches are bounded: after 70 different eyes the pupil cache holds at most 64, the gate cache 64 and the iris band cache 32 (the scratch kept every eye it had seen)",
      len(K._PUP) <= 64 and len(K._GATE) <= 64 and len(E._LST) <= 32 and len(JP._cache) <= 4 and len(CMP._RAG_THR) <= 8, (len(K._PUP), len(K._GATE), len(E._LST)))
two = [C.Iris(FIX["blue"], "a"), C.Iris(FIX["brown"], "b")]
check("the guards of render(): an unknown design, the wrong number of eyes for a design, an unknown canvas or background and a size outside 64 to 4096 are refused before anything is drawn",
      raises(lambda: CX.render("bond", two), KeyError) is not False and isinstance(raises(lambda: CX.render("trio", two), ValueError), ValueError)
      and isinstance(raises(lambda: CX.render("chain", two), ValueError), ValueError) and isinstance(raises(lambda: CX.render("infinity", two, "7:3"), ValueError), ValueError)
      and isinstance(raises(lambda: CX.render("infinity", two, "3:2", 63), ValueError), ValueError) and isinstance(raises(lambda: CX.render("infinity", two, "3:2", 4097), ValueError), ValueError)
      and isinstance(raises(lambda: CX.render("infinity", two, "3:2", 256, bg="space"), ValueError), ValueError) and isinstance(raises(lambda: CX.render("kiss", [two[0]]), ValueError), ValueError),
      "")
# the registry lists the canvases of a STYLE, the family draws them per eye count and layout (review of WP7A: a chain of five asked for 3:2, the phone column or three
# links asked for 3:1 raised a KeyError, a ring of five to eight on 3:2 fails T18, the brick of seven and eight is always square whatever canvas is asked)
offer_bad, offer_n, offer_cut = [], 0, 0
for sid in COLLISION_STYLES:
    for n in range(CT.eyes_range(sid)[0], CT.eyes_range(sid)[1] + 1):
        for lay in CT.layouts_for(sid, n):
            e_, design_, layout_, dflt_, clean_ = CX._setup({"style": sid, "eyes": n, "layout": lay})
            offered = CX.canvases_for(sid, n, lay)
            if dflt_ not in offered or not set(offered) <= set(CT.ENGINE[sid]["canvases"]):
                offer_bad.append(("default or list", sid, n, lay, dflt_, offered))
            for c in CT.ENGINE[sid]["canvases"]:
                offer_n += 1
                offer_cut += c not in offered
                got = CX._setup({"style": sid, "eyes": n, "layout": lay, "canvas": c})[3]
                if got != (c if c in offered else dflt_):
                    offer_bad.append(("asked", sid, n, lay, c, got))
                if c in offered:
                    sc_ = CX._scene_of(design_, n, layout_, c, bool(clean_))
                    if sc_.fmt != c or not CL.dfloor_ok(sc_) or sc_.n != n:
                        offer_bad.append(("scene", sid, n, lay, c))
                elif CX.builds_on(design_, n, layout_, c, bool(clean_)) and CX.draws_on(design_, n, layout_, c, bool(clean_)):
                    offer_bad.append(("cut but drawn", sid, n, lay, c))
check(f"the canvases the registry lists for a style are drawn per eye count and layout: for each of the {offer_n} (layout, canvas) pairs of the five styles the family either offers the canvas "
      f"(its scene is on that canvas and keeps the T18 floor) or draws the layout's own default canvas instead, which it always offers; {offer_cut} pairs are cut, among them the five that "
      "raised a KeyError (the chain of three on 3:1, of five and six on 3:2 and the phone column), the ring and the flower of five to eight on 3:2 (T18) and the brick of seven and eight "
      "on any canvas but the square one (WP7B: the registry offers fewer layouts than at step A, so 18 of 87 pairs here where 20 of 99 were)", not offer_bad and offer_cut >= 15, offer_bad[:4])
check("... in particular: the chain draws 3:2 and the phone column for three links, every canvas for four, 3:1 only for five and six; a request for another canvas is drawn on the chain's "
      "own default (3:2 up to four links, 3:1 above); a ring of eight is square or portrait, the brick of seven and eight square; the pairs and the trio keep every canvas of the registry",
      CX.canvases_for("grp.chain", 3) == ["3:2", "9:19.5"] and CX.canvases_for("grp.chain", 4) == ["3:2", "3:1", "9:19.5"] and CX.canvases_for("grp.chain", 5) == ["3:1"]
      and CX.canvases_for("grp.chain", 6) == ["3:1"] and CX._setup({"style": "grp.chain", "eyes": 5, "layout": "chain", "canvas": "3:2"})[3] == "3:1"
      and CX._setup({"style": "grp.chain", "eyes": 6, "layout": "chain", "canvas": "9:19.5"})[3] == "3:1"
      and CX._setup({"style": "grp.chain", "eyes": 3, "layout": "chain", "canvas": "3:1"})[3] == "3:2"
      and CX.canvases_for("grp.collision", 8, "ring") == ["1:1", "4:5"] and CX.canvases_for("grp.collision", 7, "brick") == ["1:1"] and CX.canvases_for("grp.collision", 8, "brick") == ["1:1"]
      and CX.canvases_for("grp.collision", 3, "trio") == CT.ENGINE["grp.collision"]["canvases"] and CX.canvases_for("duo.collision_infinity", 2, "pair") == CT.ENGINE["duo.collision_infinity"]["canvases"]
      and CX.canvases_for("duo.kiss_collision", 2, "pair") == CT.ENGINE["duo.kiss_collision"]["canvases"] and CX.canvases_for("duo.clean", 2, "pair") == CT.ENGINE["duo.clean"]["canvases"],
      [(k, CX.canvases_for(*k)) for k in (("grp.chain", 3), ("grp.chain", 4), ("grp.chain", 5), ("grp.chain", 6))])
five = [C.Iris(SI.png_bytes_of(kind=k_, pupil="round", seed=300 + i_, side=160), f"cv{i_}", max_side=160) for i_, k_ in enumerate(("blue", "green", "dark_brown", "grey", "amber"))]
pv_c5 = ST.preview(five, {"style": "grp.chain", "eyes": 5, "layout": "chain", "canvas": "3:2"}, size=128)
brick7 = five + [C.Iris(SI.png_bytes_of(kind="blue", pupil="round", seed=310 + i_, side=160), f"cw{i_}", max_side=160) for i_ in range(2)]
pv_b7 = ST.preview(brick7, {"style": "grp.collision", "eyes": 7, "layout": "brick", "canvas": "3:2"}, size=128)
check("a preview of a chain of five asked for the 3:2 canvas is drawn (it raised a KeyError, a 500 for a canvas the registry lists) on the chain's own 3:1 and says so (the Preview's fmt, "
      "the picture's size); a brick of seven asked for 3:2 says 1:1 and is square (the Preview used to name the canvas asked, the picture was the square one); render() refuses a canvas "
      "the design has no scene on with a ValueError, not a KeyError",
      pv_c5.fmt == "3:1" and pv_c5.img.size == (128, 43) and pv_b7.fmt == "1:1" and pv_b7.img.size == (128, 128)
      and isinstance(raises(lambda: CX.render("chain", five, "3:2", 128), ValueError), ValueError) and isinstance(raises(lambda: CX.render("chain", five[:3], "3:1", 128), ValueError), ValueError)
      and isinstance(raises(lambda: CX.render("chain", five, "9:19.5", 128), ValueError), ValueError), (pv_c5.fmt, pv_c5.img.size, pv_b7.fmt, pv_b7.img.size))
del five, brick7, pv_c5, pv_b7
check("the customer's words are cleaned before they are drawn: the old string \"Anna;Max\" and the lockup line \"Anna \u00b7 Max\" are two names, a letter the artwork font cannot draw is left out, "
      "a name is cut at 24 letters, there are at most eight names and the date at 20 characters",
      CX._words("Anna;Max") == ["Anna", "Max"] and CX._words("Anna \u00b7 Max") == ["Anna", "Max"] and CX._words(["Ana\u4e2d", "x" * 40]) == ["Ana", "x" * 24]
      and len(CX._words([str(i) for i in range(12)])) == 8 and CX._words(None) == [] and CX._words(5) == [] and CX._date("12   MAY\u200b 2026 and some more words") == "12 MAY 2026 and some",
      (CX._words("Anna;Max"), CX._date("12   MAY\u200b 2026 and some more words")))
JET_USED = JP.registry("JET")
RIV_USED = JP.registry("RIVER")
check("the JET and RIVER plates of the prototype are the baked library's: 19 JET and 16 RIVER plates pass the accept rules and are the whole usable set (the prototype's pick list), "
      "sorted by id as the prototype's glob was, and every one has a 1K file in the bundle", len(JET_USED) == 19 and len(RIV_USED) == 16 and all(JP.qa(p) for p in JET_USED + RIV_USED)
      and [p["key"] for p in JET_USED] == sorted(p["key"] for p in JET_USED) and all("pro4K" in p["key"] for p in JET_USED + RIV_USED)
      and all(os.path.isfile(PL.bundle_path(p["key"])) for p in JET_USED + RIV_USED), (len(JET_USED), len(RIV_USED)))
widths = [p["width"] for p in RIV_USED]
reach = [p["reach60"] for p in JET_USED]
check("no collision picture decodes a 4K plate: the largest side a placement needs (a Kiss river 0.75 R wide on the largest 5:4 canvas, a jet scaled up to twice its reach on the "
      "largest iris) is below the 1126 px that the 1K file serves, and a 4K request answers PlateUnavailable (the collision plates have no 4K file)",
      0.75 * 0.27 * 819 / min(widths) < 1024 * JP.MAX_UPSCALE and 2.0 * 0.85 * 0.27 * 819 / min(reach) < 1024 * JP.MAX_UPSCALE
      and isinstance(raises(lambda: JP._plate_lum(JET_USED[0], 4000), PL.PlateUnavailable), PL.PlateUnavailable), (0.75 * 0.27 * 819 / min(widths), 2.0 * 0.85 * 0.27 * 819 / min(reach)))
for nm in ("a plate that is not there", "a plate with the wrong size"):
    pass
with mock.patch.object(PL, "bundle_path", lambda pid: os.path.join(TMP, "nowhere", "x.png")):
    PL.clear_memory()
    JP._cache.clear()
    miss = raises(lambda: JP._plate_lum(JET_USED[0], 500), PL.PlateUnavailable)
PL.clear_memory()
JP._cache.clear()
check("a plate that is missing from the bundle is PlateUnavailable with the plate's id (the step holds the order for the owner: never another plate)",
      isinstance(miss, PL.PlateUnavailable) and miss.plate_id == JET_USED[0]["key"] and miss.why == "missing", miss)

# ============================================================================================ 7. the contract and the master plan
section("7. the contract (resolve, preview, tiles, the watermark) and the master plan")
spec_pair = {"style": "duo.kiss_collision", "eyes": 2, "layout": "pair", "names": ["Anna", "Max"]}
eyes2 = [C.Iris(FIX["blue"], "a"), C.Iris(FIX["brown"], "b")]
pv = ST.preview(eyes2, dict(spec_pair, names=None), size=512, check=True)
check("preview(): a Preview of the family with the clean picture, one disc per iris, the graded frames the colour check reads, the design and canvas drawn, the prototype's seed, the colour "
      "class of each eye, the plates the haze took and a self check that passed",
      pv.img.size == (512, 341) and len(pv.discs) == 2 and len(pv.graded) == 2 and pv.design == "kiss" and pv.fmt == "3:2" and pv.size == 512 and isinstance(pv.seed, int)
      and pv.cls == ["own", "dark_brown"] and pv.log["plates"] and pv.log["design_used"] == "kiss" and pv.selfcheck["ok"] is True and pv.selfcheck["checks"]["t3"]["ok"], (pv.log, pv.cls))
wm = ST.watermarked(pv)
check("the free preview is the clean picture with the preview watermark laid on the discs the family reports: the same size, a different picture, the clean one unchanged",
      wm.size == pv.img.size and np.asarray(wm).tobytes() != np.asarray(pv.img).tobytes())
tl = ST.tiles(eyes2, ["duo.kiss_collision", "duo.clean", "duo.collision_infinity"], {"eyes": 2, "names": None}, 256)
alone = {s: ST.preview(eyes2, {"style": s, "eyes": 2, "names": None}, size=256) for s in tl}
check("tiles(): several styles of one eye count on one eye preparation; the bytes of a tile are the same alone and in the batch (the shared Iris caches only its grades)",
      list(tl) == ["duo.kiss_collision", "duo.clean", "duo.collision_infinity"] and all(np.asarray(tl[s].img).tobytes() == np.asarray(alone[s].img).tobytes() for s in tl)
      and tl["duo.clean"].design == "infinity" and tl["duo.kiss_collision"].design == "kiss", {s: tl[s].design for s in tl})
check("a style that is not of the family, a layout the style does not take and the wrong number of eyes are refused",
      isinstance(raises(lambda: ST.preview(eyes2, {"style": "solo.powder", "eyes": 2}, size=64), (ValueError, ST.EngineNotBuilt)), (ValueError, ST.EngineNotBuilt))
      and isinstance(raises(lambda: CX.preview(eyes2, {"style": "duo.clean", "eyes": 2, "layout": "ring"}, 64), ValueError), ValueError)
      and isinstance(raises(lambda: CX.preview(eyes2[:1], {"style": "duo.clean", "eyes": 2}, 64), ValueError), ValueError), "")
prof2 = [EYE.profile_of_bytes(FIX[n], rules=("lid",)) for n in ("blue", "green")]
pw = EYE.profile_of_bytes(FIX["wide"], rules=("lid",))
rv = CX.resolve({"style": "duo.collision_infinity", "eyes": 2, "layout": "pair"}, prof2)
rvw = CX.resolve({"style": "duo.collision_infinity", "eyes": 2, "layout": "pair"}, [pw, prof2[1]])
rvc = CX.resolve({"style": "duo.clean", "eyes": 2, "layout": "pair", "eye_ids": [p.eye_id for p in prof2]}, [p.rec for p in prof2])
check("resolve() needs no pixel: the design, the canvas, the layout and the seed key of a pair; a wide pupil in the sealed profile turns Collision Infinity into the Kiss geometry "
      "(design_used kiss, fallback overlap_fallback) exactly as the render does it; the eye ids come from the spec or the profiles; the seed of the infinity and the plates are not known "
      "and the plan says decided False (section 8 has the plan with the eyes)",
      rv["design_used"] == "infinity" and rv["fallback"] is None and rv["canvas"] == "3:2" and rv["layout"] == "pair" and rv["size_ratio"] == [1024, 683] and rv["family"] == "collision"
      and rvw["design_used"] == "kiss" and rvw["fallback"] == "overlap_fallback" and rvw["d_over_R"] == CL.D_KISS and rvc["clean"] is True and rvc["eye_ids"] == [p.eye_id for p in prof2]
      and rv["seed"] is None and rv["plates"] is None and rv["seed_from"] == "eye_id" and rv["decided"] is False and rv["frozen"] == {} and rv["steps"] == ["art"] and rv["seed_key"]["design_used"] == "infinity"
      and rv["seed_key"]["layout"] == "pair" and SD.clean_key(rv["seed_key"]) == rv["seed_key"], (rv, rvw))
check("... and what resolve() says is what the render drew: the three pairs and the wide pupil are the same design, the same canvas and the same size as the recording",
      all(G[k]["facts"]["design_used"] == CX.resolve({"style": "duo.collision_infinity", "eyes": 2}, [EYE.profile_of_bytes(FIX[n], rules=("lid",)) for n in ks])["design_used"]
          for k, ks in (("infinity.blue+green.3:2.1024", ("blue", "green")), ("infinity.wide+green.3:2.1024", ("wide", "green")))), "")
every = {}
for sid in COLLISION_STYLES:
    for n in range(CT.eyes_range(sid)[0], CT.eyes_range(sid)[1] + 1):
        for lay in CT.layouts_for(sid, n):
            rr_ = CX.resolve({"style": sid, "eyes": n, "layout": lay}, None)
            every[(sid, n, lay)] = rr_
check("resolve() answers for every style, eye count and layout of the registry: a design the family draws, a canvas the registry lists, the layout asked, a plan the master can freeze",
      all(v["design_used"] in CX.DESIGNS and v["canvas"] in CT.ENGINE[k[0]]["canvases"] and v["layout"] == k[2] and SD.clean_key(v["seed_key"]) for k, v in every.items()) and len(every) == 22,
      [(k, v["canvas"]) for k, v in every.items() if v["canvas"] not in CT.ENGINE[k[0]]["canvases"]][:3])
check("the plan of a pair, a trio, a family of eight and a chain through the master plan (steps.make_plan): the family, the design drawn, the canvas, the work side the registry caps the "
      "masters at (2048 for a pair, the trio, a family and a chain), one art step and a cost the work budget allows (the Trio at 2048 px needs 40 s of the 52 s budget)",
      all((lambda p: p["family"] == "collision" and p["design_used"] == d and p["work_side"] == w and len(p["steps"]) == 1
                     and (p["steps"][0]["need_s"] < CO.WORK_BUDGET_S) == fits)(
          STP.make_plan({"style": s, "eyes": n, "layout": lay}, [{"eye_id": f"{i:016x}", "profile": None} for i in range(1, n + 1)]))
          for s, n, lay, d, w, fits in (("duo.kiss_collision", 2, "pair", "kiss", 2048, True), ("duo.collision_infinity", 2, "pair", "infinity", 2048, True),
                                        ("grp.collision", 3, "trio", "trio", 2048, True), ("grp.collision", 8, "ring", "family", 2048, True), ("grp.chain", 4, "chain", "chain", 2048, True))), "")

# a lab order end to end: two small masters, the master plan's art step, the family at 4096 px
order = "261005-wp7a000001"
for i, nm in ((1, "blue"), (2, "brown")):
    im = Image.open(io.BytesIO(FIX[nm])).convert("RGB").resize((512, 512), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92)
    store.put(f"orders/{order}/eye_{i}.jpg", b.getvalue(), "image/jpeg", upsert=True)
    store.put(f"orders/{order}/eye_{i}.json", store.json_bytes({"created": f"t{i}", "bytes": len(b.getvalue()), "eye_id": f"{i:02x}" * 8}), "application/json", upsert=True)
DELIVERED = []


def fin(r):
    d = {"key": r["key"], "needs_review": bool(r.get("needs_review")), "created_at": int(time.time())}
    DELIVERED.append(r["key"])
    store.put(f"orders/{order}/delivery.json", store.json_bytes(d), "application/json", upsert=True)
    return d


t0 = time.time()
ctx = STP.Ctx(order, {"eyes": 2, "style": "duo.kiss_collision", "layout": "pair", "names": "Anna \u00b7 Max", "title": ""}, by="test", finish=fin)
got = STP.advance(ctx)
art = got["artwork"]
rec_ = json.load(open(os.path.join(STORE, "orders", order, art["key"].split("/")[-1][:-4] + ".json"), encoding="utf-8"))
jpg = Image.open(os.path.join(STORE, "orders", order, art["key"].split("/")[-1]))
check("a master of Kiss Collision through the master plan from two stored 4096 class masters (here 512 px): one art step, the family drew it at 4096 px on the 3:2 canvas, JPEG, the "
      "colour check and the self check are in the record, the names are the lockup the order carries, nothing is held",
      got["final"] and jpg.size == (4096, 2732) and rec_["design_used"] == "kiss" and rec_["selfcheck"]["ok"] is True and rec_["qa"]["ok"] is True and not art["needs_review"]
      and rec_["canvas"] == "3:2" and rec_["facts"]["plates"] and DELIVERED == [art["key"]] and rec_["width"] == 4096, (art, rec_.get("selfcheck")))
print(f"   (the master took {time.time() - t0:.0f} s)", flush=True)
plan_k = json.load(open(os.path.join(STORE, "orders", order, "style", "plan.json"), encoding="utf-8"))
check("a plan made with no pixels to read (this test order has no draft: the paid order's eyes are read from the draft's clean previews) is the plan of the profiles alone: decided False, "
      "nothing frozen, no seed for want of eye ids; the master then decides, and the artwork's record says what it decided (facts.frozen: the front of the one contact, no hairline: "
      "one of the two bands is light) and the seed it drew from",
      plan_k["decided"] is False and plan_k["frozen"] == {} and plan_k["seed"] is None and plan_k["design_used"] == "kiss" and plan_k["work_side"] == 2048
      and rec_["facts"]["frozen"] == {"fronts": {"0": rec_["facts"]["frozen"]["fronts"]["0"]}, "hairline": []} and isinstance(rec_["seed"], str) and rec_["plan8"] == plan_k["plan8"],
      (plan_k.get("frozen"), rec_["facts"].get("frozen")))
STP.advance(STP.Ctx(order, {"eyes": 2, "style": "duo.kiss_collision", "layout": "pair", "names": "Anna \u00b7 Max", "title": ""}, by="test", finish=fin), "rerun")
del jpg
gc.collect()

# ============================================================================================ 8. step B
section("8. step B (WP7B): the seed from the eyes' ids and the seed key, the plan freeze, the work sides, the layouts, the fill")


def seed_of(eyes, design="infinity", fmt="3:2", size=128, names=None, date=None, bg="dark", clean=False, opts=None, layout=None, key=None):
    """The seed a render would draw from (the plan pass stops right after the decisions and the seed: no pixel of the picture is drawn)."""
    return CX.render(design, eyes, fmt, size, names, date, bg, clean, opts, layout, key=key, plan_only=True).seed


ids2 = [e.eye_id for e in two_]
base_seed = seed_of(two_, names=["Anna", "Max"], date="12 MAY 2026")
same = {"another name": seed_of(two_, names=["Ana", "Max"], date="12 MAY 2026"), "no words": seed_of(two_), "another date": seed_of(two_, names=["Anna", "Max"], date="1 JAN 2027"),
        "another canvas": seed_of(two_, fmt="1:1", names=["Anna", "Max"]), "a master's size": seed_of(two_, size=512), "the phone canvas": seed_of(two_, fmt="9:19.5", size=256)}
check("step B, the seed is made from the eyes' ids and the seed key and from nothing else: other names (a typo), another date, another canvas ratio or another size leave it alone "
      "(decision 27: a typo in a name must not reshuffle the powder)", all(v == base_seed for v in same.values()), {k: v for k, v in same.items() if v != base_seed})
k0 = CX.default_key("infinity", 2)
alt_eye = C.Iris(FIX["blue"], "a", eye_id="0123456789abcdef")
diff = {"another eye id": seed_of([alt_eye, two_[1]]), "the other order": seed_of(two_[::-1]), "the kiss design": seed_of(two_, "kiss"), "the clean flag": seed_of(two_, clean=True),
        "the ground": seed_of(two_, bg="universe"), "swap": seed_of(two_, key=dict(k0, opts=dict(k0["opts"], swap=True))),
        "the plates version": seed_of(two_, key=dict(k0, pv=k0["pv"] + 1)), "the style": seed_of(two_, key=dict(k0, style="duo.clean"))}
check("... and another eye id, the order of the eyes, the design, the clean flag, the ground, an option, the plates version or the style each change it (nine seeds, all different)",
      len(set(diff.values()) | {base_seed}) == len(diff) + 1, diff)
check("the default seed key is the design's own style, its default layout, no options and the current plates version, a render with no key (and no seed_mode legacy) uses it, "
      "and a key with a missing or an unknown field is refused",
      seed_of(two_) == seed_of(two_, key=k0) and k0 == CX.seed_key("duo.collision_infinity", "infinity", "pair", False, "dark", {}, None)
      and k0["layout"] == "pair" and k0["pv"] == CT.PLATES_VERSION and CX.default_key("family", 4, "zigzag")["layout"] == "zigzag"
      and CX.default_key("family", 6, "flower")["layout"] == "flower" and CX.default_key("family", 6)["layout"] == "brick"
      and isinstance(raises(lambda: seed_of(two_, key={"style": "x"}), ValueError), ValueError)
      and isinstance(raises(lambda: seed_of(two_, key=dict(k0, extra=1)), ValueError), ValueError), (k0,))
small_png = io.BytesIO()
Image.open(io.BytesIO(FIX["blue"])).convert("RGB").resize((96, 96), Image.LANCZOS).save(small_png, "PNG")
check("a preview and a master of one eye carry the sealed id and so seed alike: the same eye as another image (a smaller copy, other bytes) with the same eye id draws the same "
      "seed, the same bytes under another id do not",
      seed_of([C.Iris(small_png.getvalue(), "m", eye_id=ids2[0]), two_[1]]) == base_seed and seed_of([alt_eye, two_[1]]) != base_seed, "")

# ---- the plan freeze: resolve with the eyes is what the render decides
e4_ = ("blue", "brown", "green", "grey")
e5_ = e4_ + ("amber",)
e8_ = e5_ + ("blue2", "green2", "brown2")
EYEOBJ = {n: C.Iris(FIX[n], n) for n in FIX}


def plan_vs_preview(style, names_, extra=None, size=96):
    """resolve(spec, None, eyes) against a preview of the same eyes that was given no plan: the choices frozen, the seed, the design, the canvas, the fallback."""
    eyes_ = [EYEOBJ[n] if isinstance(n, str) else n for n in names_]
    spec = dict({"style": style, "eyes": len(eyes_)}, **(extra or {}))
    plan = CX.resolve(spec, None, eyes=eyes_)
    pvw = CX.preview(eyes_, spec, size=size)
    bad = [k for k, ok in (("frozen", plan["frozen"] == pvw.log["frozen"]), ("seed", plan["seed"] == str(pvw.seed)), ("design", plan["design_used"] == pvw.design),
                           ("canvas", plan["canvas"] == pvw.fmt), ("fallback", plan["fallback"] == pvw.log.get("fallback")), ("decided", plan["decided"] is True),
                           ("seed_from", plan["seed_from"] == "eye_id")) if not ok]
    return bad, plan


PV_CASES = [
    ("infinity, blue and dark brown", "duo.collision_infinity", ("blue", "brown"), None), ("infinity, blue and green", "duo.collision_infinity", ("blue", "green"), None),
    ("infinity, grey and amber", "duo.collision_infinity", ("grey", "amber"), None), ("clean infinity, blue and green", "duo.clean", ("blue", "green"), None),
    ("kiss, blue and dark brown", "duo.kiss_collision", ("blue", "brown"), None), ("kiss, grey and amber", "duo.kiss_collision", ("grey", "amber"), None),
    ("infinity forced to the stack lens", "duo.collision_infinity", ("blue", "brown"), {"engine_opts": {"lens_mode": "stack"}}),
    ("infinity, a wide pupil", "duo.collision_infinity", ("wide", "green"), None), ("infinity, two dark browns", "duo.collision_infinity", ("brown", "brown2"), None),
    ("swapped pair", "duo.kiss_collision", ("blue", "brown"), {"opts": {"swap": True}}),
    ("trio", "grp.collision", ("blue", "brown", "green"), {"layout": "trio"}), ("trio, rotated", "grp.collision", ("blue", "brown", "green"), {"layout": "trio", "opts": {"rotate": 1}}),
    ("family of four, zigzag", "grp.collision", e4_, {"layout": "zigzag"}), ("family of five, brick", "grp.collision", e5_, {"layout": "brick"}),
    ("family of eight, ring", "grp.collision", e8_, {"layout": "ring"}), ("chain of four", "grp.chain", e4_, {"layout": "chain"})]
rows_pv = {}
for label, style, names_, extra in PV_CASES:
    rows_pv[label] = plan_vs_preview(style, names_, extra)
check(f"resolve() with the eyes is what the render decides, on {len(PV_CASES)} sets (the three pairs in three builds, the forced stack lens, the wide pupil, two dark browns, a swapped pair, the trio, "
      "the family of four, five and eight, a chain): the choices it freezes, the seed, the design drawn, the canvas and the fallback equal the preview's own, and the plan says decided",
      all(not b for b, _ in rows_pv.values()), {k: b for k, (b, _) in rows_pv.items() if b})
pl = {k: p for k, (_, p) in rows_pv.items()}
check("what the plan froze, by case: the wide pupil is the Kiss geometry (fallback overlap_fallback), the forced stack lens is design stack with the fallback stack_contrast and one front, "
      "the pair on two dark browns draws a hairline contact (a pair with one light band does not), the family fixes a front for every contact the scene leaves open",
      pl["infinity, a wide pupil"]["design_used"] == "kiss" and pl["infinity, a wide pupil"]["fallback"] == "overlap_fallback"
      and pl["infinity forced to the stack lens"]["design_used"] == "stack" and pl["infinity forced to the stack lens"]["fallback"] == "stack_contrast"
      and list(pl["infinity forced to the stack lens"]["frozen"]["fronts"]) == ["0"] and pl["infinity, two dark browns"]["frozen"]["hairline"] == [0]
      and pl["infinity, blue and green"]["frozen"] == {"fronts": {}, "hairline": [], "fallback": None, "lens": "weave"}
      and len(pl["family of four, zigzag"]["frozen"]["fronts"]) >= 2 and pl["trio"]["frozen"]["fronts"] != {} and pl["chain of four"]["design_used"] == "chain",
      {k: v["frozen"] for k, v in pl.items()})
rng_ = np.random.default_rng(2026)
KINDS_ = ("blue", "green", "dark_brown", "grey", "amber")


def rand_eye(i):
    return C.Iris(SI.png_bytes_of(kind=KINDS_[int(rng_.integers(5))], pupil=("round", "round", "round", "slit")[int(rng_.integers(4))], seed=int(rng_.integers(1, 10 ** 6)), side=160),
                  f"r{i}", max_side=160)


bad_rand, seen_rand, t_rand = [], {}, time.time()
for i in range(200):
    if i < 100:
        style_r, n_r, extra_r = ("duo.collision_infinity", "duo.clean", "duo.kiss_collision")[i % 3], 2, None
    elif i < 150:
        style_r, n_r, extra_r = "grp.collision", 3, {"layout": "trio" if i % 2 else "diag"}
    elif i < 175:
        style_r, n_r, extra_r = "grp.collision", 4, {"layout": ("zigzag", "cluster", "ring")[i % 3]}
    else:
        style_r, n_r, extra_r = "grp.collision", 5, {"layout": ("brick", "ring")[i % 2]}
    bad_r, plan_r = plan_vs_preview(style_r, [rand_eye(f"{i}_{k}") for k in range(n_r)], extra_r, size=64)
    if bad_r:
        bad_rand.append((i, style_r, n_r, bad_r))
    z = plan_r["frozen"]
    seen_rand[(plan_r["design_used"], z.get("lens"), bool(z.get("hairline")), bool(z.get("fronts")))] = seen_rand.get((plan_r["design_used"], z.get("lens"), bool(z.get("hairline")), bool(z.get("fronts"))), 0) + 1
check("... and on 200 random colour sets (100 pairs in the three builds, 50 trios, 25 families of four and 25 of five; round and slit pupils, the five colours): the frozen choices, the seed, "
      "the design, the canvas and the fallback of resolve() are the preview's own on every one, and the sets are varied (every design, a hairline contact, a fixed front)",
      not bad_rand and {d for d, *_ in seen_rand} >= {"infinity", "kiss", "trio", "family"} and any(h for (_, _, h, _) in seen_rand) and any(f for (_, _, _, f) in seen_rand), (bad_rand[:5], seen_rand))
print(f"   (200 random sets: {len(seen_rand)} kinds of plan, {time.time() - t_rand:.0f} s)", flush=True)
prof_bb = [EYE.profile_of_bytes(FIX[n], rules=("lid",)) for n in ("blue", "brown")]
rv_nopix = CX.resolve({"style": "duo.kiss_collision", "eyes": 2, "layout": "pair", "eye_ids": ids2}, [p.rec for p in prof_bb])
rv_pix = CX.resolve({"style": "duo.kiss_collision", "eyes": 2, "layout": "pair"}, None, eyes=[EYEOBJ["blue"], EYEOBJ["brown"]])
check("resolve() without the eyes says only what a sealed profile can, and flags it (decided False, nothing frozen); for every design that no pixel can turn into another (the kiss, the trio, the "
      "family, the chain) its seed is already the seed the plan pass makes, for the infinity it is not known (a stacked lens would change the key)",
      rv_nopix["decided"] is False and rv_nopix["frozen"] == {} and rv_nopix["seed"] == rv_pix["seed"] and rv_pix["decided"] is True
      and CX.resolve({"style": "duo.collision_infinity", "eyes": 2, "layout": "pair", "eye_ids": ids2}, [p.rec for p in prof_bb])["seed"] is None
      and [p.eye_id for p in prof_bb] == ids2, (rv_nopix["seed"], rv_pix["seed"]))
t0 = time.time()
CX.resolve({"style": "duo.collision_infinity", "eyes": 2, "layout": "pair"}, None, eyes=[C.Iris(FIX["blue"], "a"), C.Iris(FIX["green"], "b")])
t_cold = time.time() - t0
t0 = time.time()
CX.resolve({"style": "duo.collision_infinity", "eyes": 2, "layout": "pair"}, None, eyes=[EYEOBJ["blue"], EYEOBJ["green"]])
t_warm = time.time() - t0
print(f"   (the plan pass of a pair: {t_cold:.2f} s on fresh eyes, {t_warm:.2f} s when the preview has graded them already; no picture is drawn)", flush=True)
check("the plan pass costs no picture: on eyes the preview has already graded it takes well under a second, and it draws nothing (plan_only returns no image)",
      t_warm < 1.0 and CX.render("kiss", two_, "3:2", 128, plan_only=True).img is None, (t_cold, t_warm))

# ---- a frozen choice is obeyed, and a frozen choice the eyes contradict is refused
eyes_k = [EYEOBJ["blue"], EYEOBJ["brown"]]
nat_k = CX.resolve({"style": "duo.kiss_collision", "eyes": 2}, None, eyes=eyes_k)["frozen"]
flip = "front_b" if nat_k["fronts"]["0"] == "front_a" else "front_a"
r_flip = CX.render("kiss", eyes_k, "3:2", 128, frozen={"fronts": {"0": flip}, "hairline": []})
eyes_bg = [EYEOBJ["blue"], EYEOBJ["green"]]
r_fb = CX.render("infinity", eyes_bg, "3:2", 128, frozen={"fallback": "overlap_fallback", "hairline": []})
r_stk = CX.render("infinity", eyes_bg, "3:2", 128, frozen={"fallback": None, "lens": "stack"})
r_hair = CX.render("infinity", eyes_bg, "3:2", 128, frozen={"hairline": [0]})
check("a frozen choice is obeyed over what these eyes would decide (the master of an order is ANOTHER image of the same eyes than its preview): a front the plan froze opposite to the "
      "brighter side, the overlap fallback frozen for pupils that would not need it, the stack lens frozen for a pair that would weave, a hairline frozen where the edge would read",
      r_flip.info["rules"][0][2] == flip and r_flip.frozen == {"fronts": {"0": flip}, "hairline": []} and r_flip.info["edge_modes"] == {}
      and r_fb.info["design_used"] == "kiss" and r_fb.info["overlap_fallback"] is True and r_stk.info["design_used"] == "stack" and r_stk.info["lens_mode_used"] == "stack"
      and r_hair.info["edge_modes"] == {0: "hairline"} and r_hair.frozen["hairline"] == [0], (r_flip.info["rules"], r_flip.frozen, r_stk.info.get("design_used")))
wide_g = [C.Iris(FIX["wide"], "w"), EYEOBJ["green"]]
dc1 = raises(lambda: CX.render("infinity", wide_g, "3:2", 128, frozen={"fallback": None}), E.DesignChanged)
dc2 = raises(lambda: CX.render("infinity", eyes_bg, "3:2", 128, frozen={"fronts": {"0": "front_a"}}), E.DesignChanged)
dc3 = raises(lambda: CX.render("infinity", eyes_bg, "3:2", 128, frozen={"hairline": [5]}), E.DesignChanged)
dc4 = raises(lambda: CX.render("kiss", eyes_k, "3:2", 128, frozen={"fronts": {"0": "front_c"}}), E.DesignChanged)
check("a frozen choice that the eyes contradict is engine.DesignChanged (a ValueError with why design_changed), never another picture: the plan draws the infinity overlap and the pupils reach "
      "past the limit, a front order for contacts the scene does not leave open, a hairline contact that does not exist, a front that is neither iris",
      all(isinstance(x, E.DesignChanged) and x.why == "design_changed" and isinstance(x, ValueError) for x in (dc1, dc2, dc3, dc4)), (dc1, dc2, dc3, dc4))

# ---- the plan through the master plan
eyes2_ = [EYEOBJ["blue"], EYEOBJ["brown"]]
spec_p = {"style": "duo.collision_infinity", "eyes": 2, "layout": "pair"}
recs2_ = [{"eye_id": e.eye_id, "profile": None} for e in eyes2_]
p_pix = STP.make_plan(spec_p, recs2_, irises=eyes2_)
p_pix2 = STP.make_plan(spec_p, recs2_, irises=eyes2_)
p_nopix = STP.make_plan(spec_p, recs2_)
check("steps.make_plan with the eyes' pixels is the whole plan (decided, the choices frozen, the seed from the eye ids, a plan8 that names them) and is the same twice; without the pixels it "
      "is what the profiles can say (decided False, nothing frozen, no seed for the infinity) and another plan8; the registry's work side caps the master (2048)",
      p_pix["decided"] is True and p_pix["frozen"] and p_pix["seed"] and p_pix["plan8"] == p_pix2["plan8"] and p_pix == p_pix2 and p_nopix["decided"] is False and p_nopix["frozen"] == {}
      and p_nopix["seed"] is None and p_pix["plan8"] != p_nopix["plan8"] and p_pix["work_side"] == 2048 and p_pix["seed_from"] == "eye_id", (p_pix["plan8"], p_nopix["plan8"]))
words_p = STP.make_plan(dict(spec_p, names=["Anna", "Max"], date="12 MAY 2026"), recs2_, irises=eyes2_)
check("the customer's words do not change the seed of the plan (a typo is no new picture of the powder); they may move the scene and so the plan8 only through the decisions they move",
      words_p["seed"] == p_pix["seed"] and p_pix["seed_key"] == words_p["seed_key"], (words_p["seed"], p_pix["seed"]))
check("the family's own facts are in the master event and the daily counts: the event field fallback is whitelisted for the master kind and counted per code (master_fallback)",
      EV.FIELDS["master"].get("fallback") == "c" and (lambda a: (EV.add(a, {"kind": "master", "step": "art", "style": "duo.clean", "fallback": "stack_contrast"}), a["master_fallback"])[1])(EV.empty())
      == {"stack_contrast": 1} and EV.empty()["master_fallback"] == {}, "")

import order as ORD  # noqa: E402  (api/order.py: the delivery record)
res_d = {"key": "orders/261005-wp7b000009/artwork_x.jpg", "style": "duo.collision_infinity", "width": 4096, "height": 2732, "bytes": 1, "layout": "pair", "count": 2}
d_fb = STP._for_delivery({"family": "collision", "plan8": "ab12cd34", "design_used": "kiss", "fallback": "overlap_fallback"}, dict(res_d))
d_none = STP._for_delivery({"family": "collision", "plan8": "ab12cd34", "design_used": "infinity", "fallback": None}, dict(res_d))
check("the design drawn and the fallback the plan took are in the order's own record: delivery.json of a v3 order names design_used, plan8 and (when there is one) the fallback, "
      "overlap_fallback or stack_contrast; a legacy order's record is what it always was",
      d_fb["fallback"] == "overlap_fallback" and ORD._write_delivery("261005-wp7b000009", dict(d_fb))["fallback"] == "overlap_fallback"
      and json.load(open(os.path.join(STORE, "orders", "261005-wp7b000009", "delivery.json"), encoding="utf-8"))["design_used"] == "kiss"
      and "fallback" not in ORD._write_delivery("261005-wp7b000008", dict(d_none)) and STP._for_delivery({"family": "legacy", "plan8": "x"}, dict(res_d)) == res_d, (d_fb, d_none))

# ---- work sides, capacity
check("work_side: every collision style is drawn from at most a 2048 px working copy of each eye (the pairs, the chain and the family as before; WP7B caps the trio as well, because from "
      "4096 px sources one art step needs 52.5 s of the 52 s budget, from 2048 px copies 40.0 s), the registry says so for every eye count, and the master plan's cost fits the budget",
      all(CT.work_side(i, n) == 2048 for i in COLLISION_STYLES for n in range(CT.eyes_range(i)[0], CT.eyes_range(i)[1] + 1))
      and STP.capacity(STP.make_plan({"style": "grp.collision", "eyes": 3, "layout": "trio"}, [{"eye_id": f"{i:016x}", "profile": None} for i in range(1, 4)]))["ok"], "")

# ---- the Trio delta: a 2048 px working copy against the full source, on synthetic eyes at half the scale (2048 px sources, 1024 px copies: the same ratio of two)
t0 = time.time()
big_raw = {n: SI.png_bytes_of(kind=k_, pupil="round", seed=900 + i_, side=2048) for i_, (n, k_) in enumerate((("t1", "blue"), ("t2", "dark_brown"), ("t3", "green")))}
tid = ["%016x" % (0xabc000 + i) for i in range(3)]
spec_t = {"style": "grp.collision", "eyes": 3, "layout": "trio"}


def trio_render(side):
    eyes_ = [C.Iris(big_raw[n], n, max_side=side, eye_id=tid[i]) for i, n in enumerate(("t1", "t2", "t3"))]
    pvw = ST.preview(eyes_, spec_t, size=2048)
    out = (np.asarray(pvw.img.convert("RGB")).astype(np.int16), pvw.log["frozen"], pvw.seed, list(pvw.log["plates"]), [tuple(d) for d in pvw.discs])
    del eyes_, pvw
    return out


full_a, fz_a, sd_a, pl_a, discs_a = trio_render(2048)
copy_a, fz_b, sd_b, pl_b, _ = trio_render(1024)
yy_, xx_ = np.mgrid[0:full_a.shape[0], 0:full_a.shape[1]]
rho_ = np.min([np.hypot(xx_ + 0.5 - cx, yy_ + 0.5 - cy) / R for (cx, cy, R) in discs_a], axis=0)
dd_ = np.abs(full_a - copy_a).max(-1)
outside_ = rho_ > 1.06
inside_ = rho_ <= 0.95
luma_ = lambda a: a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
print(f"   (trio delta, synthetic, {time.time() - t0:.0f} s: outside the irises mean {dd_[outside_].mean():.4f} max {int(dd_[outside_].max())}; inside mean {dd_[inside_].mean():.3f}, "
      f"over 2 levels {(dd_[inside_] > 2).mean() * 100:.1f} percent of it; luma inside {luma_(full_a)[inside_].mean():.2f} against {luma_(copy_a)[inside_].mean():.2f})", flush=True)
check("the Trio delta check (decision 34), synthetic proxy: the same eyes drawn from a working copy of half the side (the 4096 to 2048 ratio) make the same plan (the same frozen choices, the same "
      "seed, the same plates), the matter and the ground outside the irises differ by under 0.05 of a level on average, the tone inside the irises is the same (the mean luma differs by "
      "under 0.5 level) and what differs is the iris's own finest detail (scripts/styles_tests/trio_delta.py measures it on real masters: baseline.md section 15)",
      fz_a == fz_b and sd_a == sd_b and pl_a == pl_b and dd_[outside_].mean() < 0.05 and abs(luma_(full_a)[inside_].mean() - luma_(copy_a)[inside_].mean()) < 0.5,
      (fz_a == fz_b, sd_a == sd_b, pl_a == pl_b, float(dd_[outside_].mean()), float(abs(luma_(full_a)[inside_].mean() - luma_(copy_a)[inside_].mean()))))
del full_a, copy_a, big_raw, yy_, xx_, rho_, dd_
gc.collect()

# ---- a paid order's plan: the eyes are the draft's clean previews
order4, order5 = "261005-wp7b000004", "261005-wp7b000005"
raws4, eids4 = [], []
for i, nm in ((1, "blue"), (2, "brown")):
    im = Image.open(io.BytesIO(FIX[nm])).convert("RGB").resize((512, 512), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92)
    raws4.append(b.getvalue())
    eids4.append(hashlib.sha256(b.getvalue()).hexdigest()[:16])
    for o_, sha_ in ((order4, hashlib.sha256(b.getvalue()).hexdigest()), (order5, "0" * 64)):
        store.put(f"orders/{o_}/draft/preview_{i}.jpg", b.getvalue(), "image/jpeg", upsert=True)
        store.put(f"orders/{o_}/draft/eye_{i}.json", store.json_bytes({"eye_id": eids4[-1], "profile": None, "preview": {"path": f"orders/{o_}/draft/preview_{i}.jpg", "type": "image/jpeg",
                                                                                                                   "side": 512, "bytes": len(b.getvalue()), "sha256": sha_}}), "application/json", upsert=True)
spec4 = {"eyes": 2, "style": "duo.collision_infinity", "layout": "pair", "names": "", "title": ""}
plan4 = STP.create_plan(STP.Ctx(order4, spec4, eyes_from="draft"))
ref4 = CX.resolve({"style": "duo.collision_infinity", "eyes": 2, "layout": "pair"}, None, eyes=[C.Iris(raws4[0], "a", eye_id=eids4[0]), C.Iris(raws4[1], "b", eye_id=eids4[1])])
plan5 = STP.create_plan(STP.Ctx(order5, spec4, eyes_from="draft"))
plan4_for = STP.plan_for(STP.Ctx(order4, spec4, eyes_from="draft"))
check("a paid order's plan is made from its draft: the clean previews (their sha256 checked, the sealed id the eye's id) are the eyes of the plan pass, so the plan is decided and equals "
      "resolve() of the very same bytes (the choices, the seed, the eye ids); a preview whose hash is not the draft's is not read at all: the plan is the profiles' alone (decided False), "
      "never an error and never a plan from other pixels; steps.plan_for(ctx) is that plan without storing it (the interface the checkout freezes)",
      plan4["decided"] is True and plan4["frozen"] == ref4["frozen"] and plan4["seed"] == ref4["seed"] and plan4["eye_ids"] == eids4 and plan4["frozen"]["hairline"] == []
      and plan5["decided"] is False and plan5["frozen"] == {} and plan5["seed"] is None and plan5["eye_ids"] == eids4
      and {k: v for k, v in plan4.items() if k != "created_at"} == plan4_for, (plan4.get("frozen"), ref4["frozen"], plan5.get("decided")))

# ---- the review of WP7B: a refusal of the plan pass is a hold, a storage error is not a plan, the options have one seed
order6, order7, order10 = "261005-wp7b000006", "261005-wp7b000007", "261005-wp7b000010"


def put_draft(order_, raws_):
    ids_ = []
    for i_, raw_ in enumerate(raws_, 1):
        sha_ = hashlib.sha256(raw_).hexdigest()
        ids_.append(sha_[:16])
        store.put(f"orders/{order_}/draft/preview_{i_}.jpg", raw_, "image/jpeg", upsert=True)
        store.put(f"orders/{order_}/draft/eye_{i_}.json", store.json_bytes({"eye_id": ids_[-1], "profile": None, "preview": {"path": f"orders/{order_}/draft/preview_{i_}.jpg", "type": "image/jpeg",
                                                                                                                         "side": 512, "bytes": len(raw_), "sha256": sha_}}), "application/json", upsert=True)
    return ids_


def small_jpeg(raw_, side=512):
    b_ = io.BytesIO()
    Image.open(io.BytesIO(raw_)).convert("RGB").resize((side, side), Image.LANCZOS).save(b_, "JPEG", quality=92)
    return b_.getvalue()


bar_raw = SI.png_bytes_of(kind="amber", pupil="bar", seed=5)
put_draft(order6, [small_jpeg(bar_raw), small_jpeg(FIX["blue"])])
held_bar = [raises(lambda: STP.create_plan(STP.Ctx(order6, spec4, eyes_from="draft")), STP.Hold), raises(lambda: STP.plan_for(STP.Ctx(order6, spec4, eyes_from="draft")), STP.Hold)]
held_bar.append(raises(lambda: STP.make_plan(spec4, [{"eye_id": i_, "profile": None} for i_ in ("a" * 16, "b" * 16)],
                                             irises=[C.Iris(bar_raw, "bar", max_side=1024, eye_id="a" * 16), EYEOBJ["blue"]]), STP.Hold))
n_deliv6 = len(DELIVERED)
held_adv = raises(lambda: STP.advance(STP.Ctx(order6, spec4, by="test", eyes_from="draft", finish=fin)), STP.Hold)
check("a bar pupil in the draft of a paid order is a hold, not a bare exception: the plan pass refuses it (engine.NotOffered, why bar_pupil) and make_plan, plan_for, create_plan and the master's advance "
      "all answer Hold design_changed (the caller writes review.json and tells the owner), nothing is stored, nothing is delivered; the deterministic refusal is never a busy retry",
      all(isinstance(h_, STP.Hold) and h_.reason == "design_changed" and "bar" in h_.note for h_ in held_bar + [held_adv]) and not store.exists(f"orders/{order6}/style/plan.json")
      and len(DELIVERED) == n_deliv6 and STP.hold_text("design_changed", order6) and "bar pupil" in STP.HOLDS["design_changed"][0], (held_bar, held_adv))

put_draft(order7, [small_jpeg(FIX["blue"]), small_jpeg(FIX["brown"])])
real_get = store.get
flaky = {"left": 1}


def flaky_get(path_, *a_, **k_):
    if path_.endswith("draft/preview_2.jpg") and flaky["left"] > 0:
        flaky["left"] -= 1
        raise store.StorageError("get: ConnectionError")
    return real_get(path_, *a_, **k_)


with mock.patch.object(store, "get", flaky_get):
    hiccup = raises(lambda: STP.create_plan(STP.Ctx(order7, spec4, eyes_from="draft")), store.StorageError)
    stored_after = store.exists(f"orders/{order7}/style/plan.json")
    plan7 = STP.create_plan(STP.Ctx(order7, spec4, eyes_from="draft"))
check("a storage error while the plan pass reads the draft's previews is a storage error, not a plan: create_plan raises it (store.serve answers 503 storage_busy, the chain asks again) and stores "
      "NOTHING; the next call reads them and stores the whole plan (decided, the choices frozen). A plan made without the pixels is stored for good (upsert=False, the first writer wins) and the master "
      "would then decide from its own eyes, which is what the plan freeze exists to prevent; the facts about the order (a hash that does not match, an image that cannot be decoded) still make the "
      "plan of the profiles' alone",
      isinstance(hiccup, store.StorageError) and not stored_after and plan7["decided"] is True and plan7["frozen"] and store.exists(f"orders/{order7}/style/plan.json"), (hiccup, stored_after, plan7.get("decided")))
put_draft(order10, [small_jpeg(FIX["blue"]), small_jpeg(FIX["brown"])])
store.put(f"orders/{order10}/draft/preview_2.jpg", b"not an image", "image/jpeg", upsert=True)
d10 = store.get_json(f"orders/{order10}/draft/eye_2.json")
d10["preview"]["sha256"] = hashlib.sha256(b"not an image").hexdigest()
store.put(f"orders/{order10}/draft/eye_2.json", store.json_bytes(d10), "application/json", upsert=True)
plan10 = STP.create_plan(STP.Ctx(order10, spec4, eyes_from="draft"))
check("... an image that cannot be decoded (its hash is the draft's) is the same at every retry: the plan of the profiles' alone (decided False, nothing frozen), as a hash that does not match",
      plan10["decided"] is False and plan10["frozen"] == {} and plan10["eye_ids"][0] == plan4["eye_ids"][0], (plan10.get("decided"), plan10.get("frozen")))

three_ = [EYEOBJ["blue"], EYEOBJ["brown"], EYEOBJ["green"]]
five_ = [EYEOBJ[n_] for n_ in e5_]


def plan_with(style_, eyes_, **kw_):
    return CX.resolve(dict({"style": style_, "eyes": len(eyes_), "opts": {}}, **kw_), None, eyes=eyes_)


pair_ = {tuple(sorted(o_.items())): plan_with("duo.kiss_collision", two_, opts=o_)["seed"] for o_ in ({}, {"swap": False}, {"rotate": 0}, {"rotate": 3}, {"look": "echo"}, {"swap": None, "rotate": None, "look": None})}
trio_ = {tuple(sorted(o_.items())): plan_with("grp.collision", three_, layout="trio", opts=o_)["seed"]
         for o_ in ({}, {"swap": True}, {"swap": False}, {"rotate": 0}, {"rotate": 3}, {"rotate": 6})}
rot_ = {r_: plan_with("grp.collision", three_, layout="trio", opts={"rotate": r_}) for r_ in (1, 2, 4, 5, 7)}
fam_ = [plan_with("grp.collision", five_, opts=o_)["seed"] for o_ in ({}, {"rotate": 2, "swap": True})]
trio_pix = {r_: hashlib.sha256(np.asarray(CX.preview(three_, {"style": "grp.collision", "eyes": 3, "layout": "trio", "opts": {"rotate": r_}}, size=96).img).tobytes()).hexdigest() for r_ in (0, 1, 3, 4)}
check("one choice has one seed (the review of WP7B: the seed key holds the options in the form that decides the picture, as the universe family's does): a pair's seed is the same whether the buyer's "
      "options are {}, swap false, rotate 0 or 3, a look, or all unset; a trio's the same for {}, swap, rotate 0, 3 and 6; a family of five's for any swap or rotate; the options that do change the picture still "
      "change the seed (a pair's swap; a trio's rotate 1 and 2, and 4, 5 and 7 are 1 and 2: the same seed and the very same picture), and rotate 3 is the picture of rotate 0",
      len(set(pair_.values())) == 1 and len(set(trio_.values())) == 1 and fam_[0] == fam_[1]
      and plan_with("duo.kiss_collision", two_, opts={"swap": True})["seed"] != pair_[()] and len({rot_[1]["seed"], rot_[2]["seed"], next(iter(trio_.values()))}) == 3
      and rot_[1]["seed"] == rot_[4]["seed"] == rot_[7]["seed"] and rot_[2]["seed"] == rot_[5]["seed"] and trio_pix[1] == trio_pix[4] and trio_pix[0] == trio_pix[3] and trio_pix[0] != trio_pix[1]
      and rot_[1]["seed_key"]["opts"] == {"swap": None, "rotate": 1, "look": None} and plan_with("duo.kiss_collision", two_, opts={"swap": True})["seed_key"]["opts"] == {"swap": True, "rotate": None, "look": None},
      (pair_, trio_, fam_, {k_: v_["seed_key"]["opts"] for k_, v_ in rot_.items()}))
k_def = CX.default_key("infinity", 2)
k_spelled = dict(k_def, opts={"swap": False, "rotate": 0, "look": None})
check("... and a key handed to render() is put in the same form: swap false and rotate 0 draw the seed of the unset options, swap true another one; effective_opts is idempotent",
      seed_of(two_, key=k_def) == seed_of(two_, key=k_spelled) and seed_of(two_, key=k_def) != seed_of(two_, key=dict(k_def, opts={"swap": True, "rotate": None, "look": None}))
      and CX.effective_opts("trio", CX.effective_opts("trio", {"rotate": 4})) == CX.effective_opts("trio", {"rotate": 4}) == {"swap": None, "rotate": 1, "look": None}
      and CX.effective_opts("infinity", {"swap": 1}) == {"swap": None, "rotate": None, "look": None} and CX.effective_opts("stack", {"swap": True})["swap"] is True
      and CX.effective_opts("trio", {"rotate": True})["rotate"] is None and CX.effective_opts("trio", {"rotate": 9})["rotate"] is None and CX.effective_opts("trio", None)["rotate"] is None,
      (CX.effective_opts("trio", {"rotate": 4}),))

# ---- the layouts the registry offers
sweep_bad, sweep_n = [], 0
for sid in COLLISION_STYLES:
    if sid == "grp.chain":
        continue
    for n in range(CT.eyes_range(sid)[0], CT.eyes_range(sid)[1] + 1):
        for lay in CT.layouts_for(sid, n):
            eyes_ = [C.Iris(SI.png_bytes_of(kind=KINDS_[i % 5], pupil="round", seed=520 + i, side=224), f"sw{i}", max_side=224) for i in range(n)]
            pvw = CX.preview(eyes_, {"style": sid, "eyes": n, "layout": lay}, size=320, check=True)      # T3 is measured on pixels: at 224 px one pair misses its floor by a pixel of rounding
            sweep_n += 1
            if not pvw.selfcheck["ok"]:
                sweep_bad.append((sid, n, lay, sorted(k for k, c in pvw.selfcheck["checks"].items() if not c["ok"])))
check(f"every layout the registry offers for the pairs and Family Colours ({sweep_n} style, eye count and layout combinations, five colours, no words) passes the whole self check on its default "
      "canvas: T1, T2, T3, T6, T7, T12, T18, T19 (the infinity chain is held and is the one design with known misses)", not sweep_bad and sweep_n == 18, sweep_bad[:4])
check("the layouts that failed their own checks in step A are no longer offered (the picker never shows a layout whose picture the self check would hold for review): Family Colours as a brick of "
      "four eyes (T3 0.76 against 0.82), as a flower of six (T1 and T6 on 56 pixels of four petals) and as a flower of eight (T3 0.77); the laboratory still draws them (the golden replay)",
      "brick" not in CT.layouts_for("grp.collision", 4) and "flower" not in CT.layouts_for("grp.collision", 6) and "flower" not in CT.layouts_for("grp.collision", 8)
      and CT.layouts_for("grp.collision", 4) == ("zigzag", "cluster", "ring") and CT.layouts_for("grp.collision", 6) == ("brick", "ring")
      and CT.layouts_for("grp.collision", 8) == ("ring", "brick") and "flower" in CT.layouts_for("grp.collision", 5) and "flower" in CT.layouts_for("grp.collision", 7)
      and CT.default_layout("grp.collision", 6) == "brick" and CT.default_layout("grp.collision", 4) == "zigzag", (CT.layouts_for("grp.collision", 4), CT.layouts_for("grp.collision", 6)))

# ---- the universe fill (a laboratory ground): the float copies are bounded
big_im = Image.new("RGB", (3000, 3000), (90, 60, 40))
src_f = FL._fill_source(big_im, FL.FILL_SIDE)
check("the universe fill reads a copy of each source of at most 1536 px (the soft base is drawn on a 576 px grid: a larger source adds memory and no picture), the float copies of all the "
      "sources together are asserted against 700 MB, and the render refuses a fill that would break the limit before anything is drawn (cx_fill.py:113 held 1.73 GB for eight 4096 px eyes)",
      src_f.shape == (FL.FILL_SIDE, FL.FILL_SIDE, 3) and src_f.dtype == np.float32 and FL.FILL_SIDE == 1536 and FL.FILL_FLOAT_MB == 700.0
      and 8 * FL.FILL_SIDE ** 2 * 12 / 1048576.0 < FL.FILL_FLOAT_MB and 8 * 4096 ** 2 * 12 / 1048576.0 > FL.FILL_FLOAT_MB
      and FL._fill_source(Image.new("RGB", (400, 400)), FL.FILL_SIDE).shape == (400, 400, 3), src_f.shape)
with mock.patch.object(FL, "FILL_FLOAT_MB", 0.1):
    guard_ = raises(lambda: CX.render("kiss", two_, "3:2", 128, bg="universe"), ValueError)
check("... and with the limit lowered the same render is a ValueError that names the float copies, not an out of memory", isinstance(guard_, ValueError) and "float copies" in str(guard_), guard_)
del big_im, src_f

# ---- a lab order of the master flow (the admin's laboratory and master_compose: eyes_from master): the plan is made from the stored masters and is the whole plan
order3 = "261005-wp7b000003"
for i, nm in ((1, "blue"), (2, "brown")):
    im = Image.open(io.BytesIO(FIX[nm])).convert("RGB").resize((512, 512), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92)
    store.put(f"orders/{order3}/eye_{i}.jpg", b.getvalue(), "image/jpeg", upsert=True)
    store.put(f"orders/{order3}/eye_{i}.json", store.json_bytes({"created": f"t{i}", "bytes": len(b.getvalue()), "eye_id": f"{i + 2:02x}" * 8}), "application/json", upsert=True)
ctx3 = STP.Ctx(order3, {"eyes": 2, "style": "duo.kiss_collision", "layout": "pair", "names": "", "title": ""}, by="test", lab=True, eyes_from="master", finish=fin)
got3 = STP.advance(ctx3)
plan3 = json.load(open(os.path.join(STORE, "orders", order3, "style", "plan.json"), encoding="utf-8"))
rec3 = json.load(open(os.path.join(STORE, "orders", order3, got3["artwork"]["key"].split("/")[-1][:-4] + ".json"), encoding="utf-8"))
check("a plan made from the stored masters (their shrink to the preview's size) is the WHOLE plan: decided, the choices frozen (the front of the one contact, no hairline: one band "
      "is light), the seed from the eye ids the masters carry; the master obeys it: the artwork's record says what was drawn and it is the plan's (facts.frozen equals plan.frozen, "
      "the seed equals the plan's, the design and the plan8 too)",
      plan3["decided"] is True and plan3["frozen"] and plan3["frozen"]["hairline"] == [] and plan3["frozen"] == rec3["facts"]["frozen"] and plan3["seed"] == rec3["seed"]
      and plan3["seed_from"] == "eye_id" and plan3["eye_ids"] == ["03" * 8, "04" * 8] and plan3["design_used"] == "kiss" and plan3["work_side"] == 2048
      and rec3["plan8"] == plan3["plan8"] and rec3["design_used"] == "kiss" and got3["final"] and got3["fallback"] is None and not got3["artwork"]["needs_review"],
      (plan3.get("frozen"), rec3["facts"].get("frozen"), plan3.get("seed"), rec3.get("seed")))

# ---- a master that contradicts the frozen plan is held, never drawn as another picture
order2 = "261005-wp7b000002"
for i, nm in ((1, "blue"), (2, "green")):
    im = Image.open(io.BytesIO(FIX[nm])).convert("RGB").resize((512, 512), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92)
    store.put(f"orders/{order2}/eye_{i}.jpg", b.getvalue(), "image/jpeg", upsert=True)
    store.put(f"orders/{order2}/eye_{i}.json", store.json_bytes({"created": f"t{i}", "bytes": len(b.getvalue()), "eye_id": f"{i + 4:02x}" * 8}), "application/json", upsert=True)
ctx2 = STP.Ctx(order2, {"eyes": 2, "style": "duo.collision_infinity", "layout": "pair", "names": "", "title": ""}, by="test", lab=True, eyes_from="master", finish=fin)
plan2 = STP.create_plan(ctx2)
wide_im = Image.open(io.BytesIO(FIX["wide"])).convert("RGB").resize((512, 512), Image.LANCZOS)
b = io.BytesIO()
wide_im.save(b, "JPEG", quality=92)
store.put(f"orders/{order2}/eye_2.jpg", b.getvalue(), "image/jpeg", upsert=True)           # the master of eye 2 is another image of the eye (same record, same id), with a wide pupil
n_deliv = len(DELIVERED)
held_ = raises(lambda: STP.advance(ctx2), STP.Hold)
check("a master whose pupils contradict the frozen plan (the plan draws the infinity overlap, the master of eye 2 has a pupil that reaches past the limit) is held design_changed before anything "
      "is drawn or stored, never drawn as the Kiss geometry; nothing is delivered and the hold has its words for the owner's reminder",
      plan2["decided"] is True and plan2["design_used"] == "infinity" and plan2["frozen"]["fallback"] is None and isinstance(held_, STP.Hold) and held_.reason == "design_changed"
      and len(DELIVERED) == n_deliv and STP.hold_text("design_changed", order2) and not [f for f in os.listdir(os.path.join(STORE, "orders", order2)) if f.startswith("artwork_")],
      (held_, plan2.get("frozen")))

# ============================================================================================ 10. pairs design phase 1
section("10. pairs design phase 1 (2026-10-14): the finish of the two-iris designs (antialiased crumble, the hairline only where both bands are dark, finer powder, the deeper valley of Collision Infinity)")


def finish_render(design, names_, fmt, size, opts, clean=False, layout=None):
    return CX.render(design, [EYEOBJ[n] for n in names_], fmt, size, None, None, "dark", clean, dict(CC.PRODUCTION, **CC.WOVEN, **opts), layout)


def pix_sha(r):
    return hashlib.sha256(np.asarray(r.img.convert("RGB")).tobytes()).hexdigest()


OTHERS = [("trio", ("blue", "brown", "green"), "1:1", 384, None), ("family", e4_, "3:2", 384, "zigzag"), ("chain", ("blue", "brown", "green"), "3:2", 384, None)]
check("the finish of the pairs reaches the pair designs only: a trio, a family of four and a chain drawn with the production switches and with the finish switched off (PROTOTYPE_FINISH) "
      "are the same picture, byte for byte", all(pix_sha(finish_render(d, n, f, s, {}, layout=l)) == pix_sha(finish_render(d, n, f, s, CC.PROTOTYPE_FINISH, layout=l)) for d, n, f, s, l in OTHERS),
      [d for d, n, f, s, l in OTHERS if pix_sha(finish_render(d, n, f, s, {}, layout=l)) != pix_sha(finish_render(d, n, f, s, CC.PROTOTYPE_FINISH, layout=l))])
fk_on, fk_off = finish_render("kiss", ("blue", "brown"), "3:2", 512, {}), finish_render("kiss", ("blue", "brown"), "3:2", 512, CC.PROTOTYPE_FINISH)
check("a Kiss pair drawn with the finish is another picture than the prototype's, with the same particles: no random stream moved (the same count of particles, the same design, front and seed)",
      pix_sha(fk_on) != pix_sha(fk_off) and fk_on.info["counts"]["n"] == fk_off.info["counts"]["n"] and fk_on.info["rules"] == fk_off.info["rules"] and fk_on.seed == fk_off.seed
      and fk_on.cfg.crumble_aa == 2.2 and fk_off.cfg.crumble_aa == 0.0, (fk_on.info["counts"], fk_off.info["counts"]))
gx_ = np.tile(np.arange(48, dtype=np.float32) - 23.5, (6, 1))
cov_ = CMP.aa_cover(gx_, 2.2)[2]
cov_steep = CMP.aa_cover(gx_ * 60.0, 2.2)[2]
mid_ = int(((cov_ > 0.02) & (cov_ < 0.98)).sum())
check("aa_cover: an edge drawn from a field is as wide as asked however steep the field is (a ramp of 2 to 3 pixels, the same for a field 60 times steeper), 0 and 1 away from it, "
      "and the pure side of the edge is on the side of the positive field", 2 <= mid_ <= 3 and np.allclose(cov_, cov_steep, atol=2e-3) and cov_[0] == 0.0 and cov_[-1] == 1.0 and abs(float(cov_[23] + cov_[24]) - 1.0) < 1e-3,
      (mid_, cov_[20:28]))
xs_ = (np.arange(520, dtype=np.float32) + 0.5)[None, :] / 736.0
ys_ = (np.arange(520, dtype=np.float32) + 0.5)[:, None] / 736.0
rag_hard, rag_soft = CMP.ragged_field(xs_, ys_, 7, 0.30), CMP.ragged_field(xs_, ys_, 7, 0.30, 8.8)
jumps_ = lambda a, t: int((np.abs(np.diff(a, axis=0)) > t).sum() + (np.abs(np.diff(a, axis=1)) > t).sum())
check("the crumble's broken edge field at 4096 px: the prototype's threshold jumps by more than 0.6 between two neighbouring pixels at thousands of places (the stair steps of the Kiss "
      "edge), the antialiased one nowhere and by more than 0.3 at least ten times less often; the share of the arc that is broken is the same (30 percent, within 5 points)",
      jumps_(rag_hard, 0.6) > 5000 and jumps_(rag_soft, 0.6) == 0 and 10 * jumps_(rag_soft, 0.3) < jumps_(rag_hard, 0.3) and abs(float(rag_soft.mean()) - float(rag_hard.mean())) < 0.05,
      (jumps_(rag_hard, 0.6), jumps_(rag_soft, 0.6), jumps_(rag_hard, 0.3), jumps_(rag_soft, 0.3), float(rag_hard.mean()), float(rag_soft.mean())))
inf_ci, inf_cl, kiss_ = finish_render("infinity", ("blue", "green"), "3:2", 384, {}), finish_render("infinity", ("blue", "green"), "3:2", 384, {}, clean=True), finish_render("kiss", ("blue", "green"), "3:2", 384, {})
check("the deeper valley is the two infinities' alone (phase 1: Collision Infinity, phase 2: Clean Infinity): their compositors take the ref_deep edge (the back iris darkened to 0.02 at the limb), the Kiss and the "
      "families the shared ref edge, and the shared ref preset is what it was (a_in 0.78, zc_a 0.96)", inf_ci.cfg.preset == "ref_deep" and inf_cl.cfg.preset == "ref_deep" and kiss_.cfg.preset == "ref" and CMP.PRESETS["ref"]["zc_a"] == 0.96
      and CMP.PRESETS["ref"]["a_in"] == 0.78 and CMP.PRESETS["ref_deep"]["zc_a"] == 0.98 and {k: v for k, v in CMP.PRESETS["ref_deep"].items() if k != "zc_a"} == {k: v for k, v in CMP.PRESETS["ref"].items() if k != "zc_a"}
      and E.VALLEY_DEEP_STYLES == (("infinity", False), ("infinity", True)), (inf_ci.cfg.preset, inf_cl.cfg.preset, kiss_.cfg.preset))
vl_on, vl_off = finish_render("infinity", ("blue", "green"), "3:2", 512, {}, clean=True), finish_render("infinity", ("blue", "green"), "3:2", 512, {"valley": "ref"}, clean=True)
vl_kiss_on, vl_kiss_off = finish_render("kiss", ("blue", "green"), "3:2", 512, {}), finish_render("kiss", ("blue", "green"), "3:2", 512, {"valley": "ref"})


def limb_dark(r):
    """The darkest point of the valley across the visible front limbs of the weave lens: the luminance across the limb (0.97 to 1.06 R of the front iris's centre) averaged over the angles where the
    front iris is shown just inside the limb and the other iris just outside it, and the smallest value of that profile."""
    Y = np.asarray(r.img.convert("L"), np.float32)
    occ = r.comp.occ
    bx0, by0 = r.comp.box[0], r.comp.box[1]
    mins = []
    for k, d in enumerate(r.discs):
        o = 1 - k
        rows = []
        for th in np.deg2rad(np.arange(0.0, 360.0, 1.0)):
            ux, uy = math.cos(th), math.sin(th)
            pi_, po_ = (d.cx + 0.97 * d.R * ux, d.cy + 0.97 * d.R * uy), (d.cx + 1.03 * d.R * ux, d.cy + 1.03 * d.R * uy)
            try:
                if occ[int(pi_[1]) - by0, int(pi_[0]) - bx0] != k or occ[int(po_[1]) - by0, int(po_[0]) - bx0] != o:
                    continue
            except IndexError:
                continue
            if math.hypot(po_[0] - r.discs[o].cx, po_[1] - r.discs[o].cy) > 0.80 * r.discs[o].R:
                continue
            u = np.arange(0.97, 1.06, 0.002)
            xs_, ys_ = d.cx + u * d.R * ux, d.cy + u * d.R * uy
            rows.append(Y[np.clip(ys_.astype(int), 0, Y.shape[0] - 1), np.clip(xs_.astype(int), 0, Y.shape[1] - 1)])
        if len(rows) >= 20:
            mins.append(float(np.median(np.array(rows), axis=0).min()))
    return float(np.mean(mins)) if mins else None


check("Clean Infinity with the deeper valley: a darker valley on the back iris just outside the front limb than with the shared ref edge (the same picture otherwise: same design, same seed, same plan "
      "of the weave), and the Kiss pair does not move with the valley option", pix_sha(vl_on) != pix_sha(vl_off) and limb_dark(vl_on) is not None and limb_dark(vl_off) is not None and limb_dark(vl_on) < 0.85 * limb_dark(vl_off)
      and vl_on.seed == vl_off.seed and vl_on.info["rules"] == vl_off.info["rules"] and pix_sha(vl_kiss_on) == pix_sha(vl_kiss_off), (limb_dark(vl_on), limb_dark(vl_off)))
hl_light = CX.resolve({"style": "duo.collision_infinity", "eyes": 2, "layout": "pair"}, None, eyes=[EYEOBJ["blue"], EYEOBJ["brown"]])["frozen"]["hairline"]
hl_dark = CX.resolve({"style": "duo.collision_infinity", "eyes": 2, "layout": "pair"}, None, eyes=[EYEOBJ["brown"], EYEOBJ["brown2"]])["frozen"]["hairline"]
hl_old = CX.resolve({"style": "duo.collision_infinity", "eyes": 2, "layout": "pair", "engine_opts": CC.PROTOTYPE_FINISH}, None, eyes=[EYEOBJ["blue"], EYEOBJ["brown"]])["frozen"]["hairline"]
check("the bright hairline is drawn only where both bands of a contact are dark: a blue iris and a dark brown one keep the dark contour (no hairline; the prototype drew one because the back band "
      "is dark), two dark browns keep the hairline", hl_light == [] and hl_dark == [0] and hl_old == [0], (hl_light, hl_dark, hl_old))
fd_on, fd_off = finish_render("infinity", ("blue", "green"), "3:2", 512, {}), finish_render("infinity", ("blue", "green"), "3:2", 512, {"dust": "round2c"})
ydust = lambda r: float(np.asarray(r.img.convert("L"), np.float32)[:60].mean())
check("the finer powder keeps the same particles (the same count, the same seed) and does not dim the picture: the mean light of the top strip, where only powder lies, is within 25 percent",
      fd_on.info["counts"]["n"] == fd_off.info["counts"]["n"] and pix_sha(fd_on) != pix_sha(fd_off) and 0.75 * ydust(fd_off) <= ydust(fd_on) <= 1.25 * ydust(fd_off),
      (fd_on.info["counts"], fd_off.info["counts"], ydust(fd_on), ydust(fd_off)))

# ============================================================================================ 11. the crossfade that follows the texture (pairs design phase 2)
section("11. pairs design phase 2 (2026-10-14): the crossfade of the woven lens follows the texture (collision.PAIR_FINISH seam_follow, seam_plan.texture_plan, blend oklab_tx)")
TEXON, TEXOFF = {}, {"seam_follow": "line"}
OTHERS2 = OTHERS + [("kiss", ("blue", "brown"), "3:2", 384, None), ("infinity", (CC.WIDE_PUPIL, "green"), "3:2", 384, None)]
same_ = [pix_sha(finish_render(d, n, f, s_, TEXON, layout=l)) == pix_sha(finish_render(d, n, f, s_, TEXOFF, layout=l)) for d, n, f, s_, l in OTHERS2]
stk_on, stk_off = finish_render("infinity", ("blue", "green"), "3:2", 384, {"lens_mode": "stack"}, clean=True), finish_render("infinity", ("blue", "green"), "3:2", 384, {"lens_mode": "stack", **TEXOFF}, clean=True)
check("the texture seam reaches the woven lens only: a trio, a family of four, a chain, a Kiss pair, an infinity that fell back to the Kiss geometry (a wide pupil) and the stack lens are the same "
      "picture with it on and off, byte for byte", all(same_) and pix_sha(stk_on) == pix_sha(stk_off), (same_, pix_sha(stk_on) == pix_sha(stk_off)))
tx_on, tx_off = finish_render("infinity", ("blue", "brown"), "3:2", 512, TEXON, clean=True), finish_render("infinity", ("blue", "brown"), "3:2", 512, TEXOFF, clean=True)
pl_on, pl_off = tx_on.cfg.plans[0], tx_off.cfg.plans[0]
check("on a woven pair the switch changes the picture and only the seam plan: the same design, front, seed, lens and distance; off is the straight band (no texture in the plan, the plain cross-fade of "
      "the colours) and on is the texture (blend oklab_tx, both fields in the plan, its band re-fitted)",
      pix_sha(tx_on) != pix_sha(tx_off) and tx_on.seed == tx_off.seed and tx_on.info["rules"] == tx_off.info["rules"] and tx_on.info["d_over_R"] == tx_off.info["d_over_R"]
      and tx_on.info["lens_mode_used"] == tx_off.info["lens_mode_used"] == "weave" and pl_off.tex_c is None and pl_off.tex_f is None and tx_off.cfg.blend == "oklab"
      and pl_on.tex_c is not None and pl_on.tex_f is not None and tx_on.cfg.blend == "oklab_tx" and pl_on.info.get("texture") is True and pl_on.a == pl_off.a, (pl_on.info.get("texture"), tx_on.cfg.blend))
a_on, a_off = np.asarray(tx_on.img.convert("RGB")).astype(np.int16), np.asarray(tx_off.img.convert("RGB")).astype(np.int16)
dpx = np.argwhere(np.abs(a_on - a_off).max(axis=2) > 0)
rule0, ta0, tb0 = tx_on.scene.rules[0], tx_on.tiles[0], tx_on.tiles[1]
vx0, vy0 = rule0.uy, -rule0.ux
xs0, ys0 = dpx[:, 1].astype(np.float32) + 0.5, dpx[:, 0].astype(np.float32) + 0.5
t0_ = ((xs0 - ta0.cx) * vx0 + (ys0 - ta0.cy) * vy0) / ta0.R
s0_ = ((xs0 - 0.5 * (ta0.cx + tb0.cx)) * rule0.ux + (ys0 - 0.5 * (ta0.cy + tb0.cy)) * rule0.uy) / ta0.R
reach_ = max(float(pl_on.hw_k.max()) + pl_on.tex_c_amp, float(pl_off.hw_k.max())) + 0.02
inlens_ = (np.hypot(xs0 - ta0.cx, ys0 - ta0.cy) <= 1.02 * ta0.R) & (np.hypot(xs0 - tb0.cx, ys0 - tb0.cy) <= 1.02 * tb0.R)          # the lens with the feather of the two discs (F3 reaches 1.015 R)
check("the texture changes nothing outside the seam: every pixel that differs between the straight band and the texture lies inside the lens (with the feather of its two discs) and within the reach of "
      "the band of the colours (its half width and the displacement of the colours) of the line of the plan; the pupils and the limbs outside are untouched",
      len(dpx) > 1000 and bool(inlens_.all()) and bool((np.abs(t0_ - pl_on.line(s0_)) <= reach_).all()), (len(dpx), int((~inlens_).sum()), float(np.abs(t0_ - pl_on.line(s0_)).max()), reach_))
rep_on = CX.selfcheck(tx_on, "infinity", ["duo.clean", "infinity", "pair"], None, None)
check("the budgets of the owner's reading A hold with the texture: the mixed share and the support of the band of the colours at most 3 percent of an iris (the plan's own numbers, re-fitted), the "
      "seam band of T1 at most 4, and every check of the self check passes (T1 and T6: every pixel outside the band is the graded iris; T2: the pupils; T3; T19)",
      rep_on["ok"] and rep_on["checks"]["seam"]["ok"] and pl_on.info["mixed_share"] <= SP.MIX_BUDGET + 1e-6 and pl_on.info["support_share"] <= SP.SUPPORT_BUDGET + 1e-6
      and rep_on["checks"]["seam"]["e1"] <= CX.E1_BAND_MAX, {k: v for k, v in rep_on["checks"].items() if not v.get("ok", True)})
ds_ = 0.005
d_pl = tx_on.info["d_over_R"][0]
L_pl = 1.0 - d_pl / 2.0
S_g, T_g = np.meshgrid(np.arange(-L_pl, L_pl, ds_, dtype=np.float32), np.arange(-0.4, 0.4, ds_, dtype=np.float32))
tpc_, hwc_ = pl_on.tp_hw(S_g, T_g)
tph_, hwh_ = pl_on.tp_hf(S_g, T_g)
wl_, wh_ = CMP.blend_w(tpc_, hwc_, pl_on.beta), CMP.blend_w(tph_, hwh_, CMP.Cfg.beta_f)
lens_g = (np.hypot(S_g + d_pl / 2.0, T_g) <= 1.0) & (np.hypot(S_g - d_pl / 2.0, T_g) <= 1.0)
sup_l, sup_h = (wl_ > 0.0) & (wl_ < 1.0) & lens_g, (wh_ > 0.0) & (wh_ < 1.0) & lens_g
gh_l, gh_h = ((wl_ > 0.2) & (wl_ < 0.8) & lens_g).sum(), ((wh_ > 0.2) & (wh_ < 0.8) & lens_g).sum()
check("the fibres switch inside the band of the colours (no pixel of the support of the fibre switch is outside the support of the colours: a pixel outside the band is never touched), and the "
      "switch is sharper than the cross-fade: 2 times fewer lens pixels with both irises' fibres at a weight between 0.2 and 0.8 than with both colours", not bool((sup_h & ~sup_l).any()) and gh_l > 2 * gh_h and sup_h.any(),
      (int((sup_h & ~sup_l).sum()), int(gh_l), int(gh_h)))
ea_, eb_ = EYEOBJ["blue"], EYEOBJ["brown"]
pp_a = SP.plan_seam(ea_, eb_, d_pl, 1.0, 0.0, K.pupil(ea_), K.pupil(eb_), C)
tp_a = SP.texture_plan(pp_a, ea_, eb_, d_pl, 1.0, 0.0, C)
tp_b = SP.texture_plan(pp_a, ea_, eb_, d_pl, 1.0, 0.0, C)
tp_s = finish_render("infinity", ("blue", "brown"), "3:2", 256, TEXON, clean=True).cfg.plans[0]
check("the texture plan is a function of the two irises and the geometry alone: planning twice gives the same fields and half width (no random number, no clock), it does not change the plan it was "
      "made from, the size of the render does not enter (the fields of a 256 px and of a 512 px render are the same), and the colour band keeps the plan's line",
      np.array_equal(tp_a.tex_c.arr, tp_b.tex_c.arr) and np.array_equal(tp_a.tex_f.arr, tp_b.tex_f.arr) and np.array_equal(tp_a.hw_k, tp_b.hw_k) and pp_a.tex_c is None and pp_a.tex_f is None
      and np.array_equal(tp_s.tex_c.arr, pl_on.tex_c.arr) and tp_a.a == pp_a.a and float(np.abs(tp_a.tex_c.arr).max()) <= 1.0 and float(np.abs(tp_a.tex_f.arr).max()) <= 1.0, "")
# ============================================================================================ 12. the tone harmony inside the band (pairs design phase 3)
section("12. pairs design phase 3 (2026-10-20): the tone harmony inside the band of the woven lens (collision.PAIR_FINISH band_tone, compositor._tone_layers, seam_plan.texture_plan tex_tone)")
TONEON, TONEOFF = {"band_tone": 0.30}, {"band_tone": 0.0}
same3_ = [pix_sha(finish_render(d, n, f, s_, {"band_tone": 1.0}, layout=l)) == pix_sha(finish_render(d, n, f, s_, TONEOFF, layout=l)) for d, n, f, s_, l in OTHERS2]
stk3_on, stk3_off = finish_render("infinity", ("blue", "green"), "3:2", 384, {"lens_mode": "stack", "band_tone": 1.0}, clean=True), finish_render("infinity", ("blue", "green"), "3:2", 384, {"lens_mode": "stack", **TONEOFF}, clean=True)
ln3_on, ln3_off = finish_render("infinity", ("blue", "brown"), "3:2", 384, {"seam_follow": "line", "band_tone": 1.0}, clean=True), finish_render("infinity", ("blue", "brown"), "3:2", 384, {"seam_follow": "line", **TONEOFF}, clean=True)
check("the tone harmony reaches the woven lens with the texture only: a trio, a family of four, a chain, a Kiss pair, an infinity that fell back to the Kiss geometry (a wide pupil), the stack lens and "
      "the straight band (seam_follow line) are the same picture at full strength and off, byte for byte; the setting is a share between 0 and 1 and the switch is in the production options of the pairs",
      all(same3_) and pix_sha(stk3_on) == pix_sha(stk3_off) and pix_sha(ln3_on) == pix_sha(ln3_off) and 0.0 <= CX.PAIR_FINISH["band_tone"] <= 1.0 and CX.PRODUCTION["band_tone"] == CX.PAIR_FINISH["band_tone"]
      and CC.PAIR_FINISH["band_tone"] == CX.PAIR_FINISH["band_tone"] and CC.PROTOTYPE_FINISH["band_tone"] == 0.0 and "band_tone" in CX.OPT_KEYS, (same3_, pix_sha(stk3_on) == pix_sha(stk3_off), pix_sha(ln3_on) == pix_sha(ln3_off)))
tn_on, tn_off = finish_render("infinity", ("blue", "brown"), "3:2", 512, TONEON, clean=True), finish_render("infinity", ("blue", "brown"), "3:2", 512, TONEOFF, clean=True)
pn_on, pn_off = tn_on.cfg.plans[0], tn_off.cfg.plans[0]
check("on a woven pair the switch changes the picture and nothing of the plan: the same design, front, seed, lens and distance, the very same seam plan (its line, its half width and both texture fields, so the "
      "mixed share, the support and the seam band of the budgets cannot move), the compositor takes the share and the plan carries the coarse tone field",
      pix_sha(tn_on) != pix_sha(tn_off) and tn_on.seed == tn_off.seed and tn_on.info["rules"] == tn_off.info["rules"] and tn_on.info["d_over_R"] == tn_off.info["d_over_R"]
      and tn_on.info["lens_mode_used"] == tn_off.info["lens_mode_used"] == "weave" and pn_on.a == pn_off.a and np.array_equal(pn_on.hw_k, pn_off.hw_k) and np.array_equal(pn_on.tex_c.arr, pn_off.tex_c.arr)
      and np.array_equal(pn_on.tex_f.arr, pn_off.tex_f.arr) and np.array_equal(pn_on.tex_tone.arr, pn_off.tex_tone.arr) and pn_on.info["mixed_share"] == pn_off.info["mixed_share"]
      and pn_on.info["support_share"] == pn_off.info["support_share"] and tn_on.cfg.band_tone == 0.30 and tn_off.cfg.band_tone == 0.0 and tn_on.cfg.blend == "oklab_tx", (tn_on.cfg.band_tone, tn_off.cfg.band_tone))
t_on, t_off = np.asarray(tn_on.img.convert("RGB")).astype(np.int16), np.asarray(tn_off.img.convert("RGB")).astype(np.int16)
dpx3 = np.argwhere(np.abs(t_on - t_off).max(axis=2) > 0)
rule3, ta3, tb3 = tn_on.scene.rules[0], tn_on.tiles[0], tn_on.tiles[1]
xs3, ys3 = dpx3[:, 1].astype(np.float32) + 0.5, dpx3[:, 0].astype(np.float32) + 0.5
tp3, hw3 = CMP.seam_field(tn_on.cfg, rule3, ta3, tb3, xs3, ys3, 0, fine=True)
w3 = CMP.blend_w(tp3, hw3, tn_on.cfg.beta)
inlens3 = (np.hypot(xs3 - ta3.cx, ys3 - ta3.cy) <= ta3.R) & (np.hypot(xs3 - tb3.cx, ys3 - tb3.cy) <= tb3.R)
check("the tone harmony changes nothing outside the band: every pixel that differs between full strength 0.30 and off lies inside both discs and has a colour weight strictly between 0 and 1 (the support of "
      "the crossfade, the band that T1 and the budgets count), so the pupils, the limbs, the contact edges and both irises outside the band are untouched",
      len(dpx3) > 200 and bool(inlens3.all()) and bool(((w3 > 0.0) & (w3 < 1.0)).all()), (len(dpx3), int((~inlens3).sum()), float(w3.min()) if len(w3) else None, float(w3.max()) if len(w3) else None))
mid3 = (w3 > 0.4) & (w3 < 0.6)
edge3 = (w3 < 0.1) | (w3 > 0.9)
dmag3 = np.abs(t_on - t_off).max(axis=2)[dpx3[:, 0], dpx3[:, 1]].astype(np.float32)
check("it fades out toward the edge of the band: the change in the outer tenths of the colour weight is a small share of the change in the middle (the profile sin^2(pi w) is 0 at both edges and 1 in the middle)",
      mid3.sum() > 30 and edge3.sum() > 30 and float(dmag3[edge3].mean()) < 0.35 * float(dmag3[mid3].mean()), (int(mid3.sum()), int(edge3.sum()), float(dmag3[mid3].mean()), float(dmag3[edge3].mean())))
lab_on, lab_off = SP.srgb_to_oklab(t_on[dpx3[:, 0], dpx3[:, 1]].astype(np.float32)), SP.srgb_to_oklab(t_off[dpx3[:, 0], dpx3[:, 1]].astype(np.float32))
dL3 = lab_on[:, 0] - lab_off[:, 0]
cap3 = 0.30 * float(np.abs(pn_on.tex_tone.arr).max())
check("the pull is toward the lighter iris and within the share: where the picture changes it gets lighter (the mean change of lightness is positive, 99 percent of the pixels are not darker by more than the "
      "rounding of a level), and no pixel is lifted by more than 0.30 of the largest gap of the lens plus the rounding",
      float(dL3.mean()) > 0.0 and float((dL3 > -0.006).mean()) >= 0.99 and float(dL3.max()) <= cap3 + 0.008 and cap3 > 0.05, (float(dL3.mean()), float((dL3 > -0.006).mean()), float(dL3.max()), cap3))
rec_ = {}
orig_tone = CMP.Compositor._tone_layers


def wrap_tone(self, partners, j, wX, AX, aB, Xp, Bp, xs, ys):
    X2, B2 = orig_tone(self, partners, j, wX, AX, aB, Xp, Bp, xs, ys)
    rec_.update(args=(partners, j, wX, AX, aB, xs, ys), X=(Xp, X2), B=(Bp, B2))
    return X2, B2


with mock.patch.object(CMP.Compositor, "_tone_layers", wrap_tone):
    tn_1k = finish_render("infinity", ("blue", "brown"), "3:2", 1024, TONEON, clean=True)
partners_, j_, wX_, AX_, aB_, xs_k, ys_k = rec_["args"]
rng_ = np.random.RandomState(5)
tex_k = rng_.normal(0.0, 10.0, wX_.shape + (1,)).astype(np.float32)          # a fibre texture of +-10 levels of sRGB, white noise: the finest detail there is
dL_seen, dL_tex, n_ch = [], [], 0
for nm_ in ("X", "B"):
    P0_, P1_ = rec_[nm_]
    Pt_ = np.clip(P0_ + tex_k, 0.0, 255.0).astype(np.float32)
    Xt_, Bt_ = orig_tone(tn_1k.comp, partners_, j_, wX_, AX_, aB_, Pt_ if nm_ == "X" else rec_["X"][0], Pt_ if nm_ == "B" else rec_["B"][0], xs_k, ys_k)
    Pt2_ = Xt_ if nm_ == "X" else Bt_
    ch_ = (np.abs(SP.srgb_to_oklab(P1_)[..., 0] - SP.srgb_to_oklab(P0_)[..., 0]) > 1e-6) & (Pt_ > 12.0).all(axis=2) & (Pt_ < 243.0).all(axis=2)
    n_ch += int(ch_.sum())
    dL_seen.append((SP.srgb_to_oklab(P1_)[..., 0] - SP.srgb_to_oklab(P0_)[..., 0])[ch_])
    dL_tex.append((SP.srgb_to_oklab(Pt2_)[..., 0] - SP.srgb_to_oklab(Pt_)[..., 0])[ch_])
dL_seen, dL_tex = np.concatenate(dL_seen), np.concatenate(dL_tex)
check("the fibres keep their contrast and colour: the pull adds the same lightness to a pixel whatever its own value (it is a function of the place in the lens and of the colour weight, never of the iris's "
      "pixels): the lightness added to the two layers of the render and to the same layers with a +-10 level white noise texture on top (away from black and white) agree within 0.004 for 99 percent of the pixels",
      n_ch > 300 and float((np.abs(dL_seen - dL_tex) < 0.004).mean()) >= 0.99 and float(dL_seen.mean()) > 0.003, (n_ch, float((np.abs(dL_seen - dL_tex) < 0.004).mean()), float(dL_seen.mean())))
tn_15, tn_100 = finish_render("infinity", ("blue", "brown"), "3:2", 512, {"band_tone": 0.15}, clean=True), finish_render("infinity", ("blue", "brown"), "3:2", 512, {"band_tone": 1.0}, clean=True)
m_ = lambda r: float(np.abs(np.asarray(r.img.convert("RGB")).astype(np.int16) - t_off).mean())
check("the share is a strength: 0.15, 0.30 and 1.0 change the picture more and more (the mean change per pixel rises with it), and a render with a share of 0 or none draws the old picture",
      0.0 < m_(tn_15) < m_(tn_on) < m_(tn_100) and pix_sha(finish_render("infinity", ("blue", "brown"), "3:2", 512, {"band_tone": None}, clean=True)) == pix_sha(tn_off),
      (m_(tn_15), m_(tn_on), m_(tn_100)))
rep_tn, rep_tf = CX.selfcheck(tn_on, "infinity", ["duo.clean", "infinity", "pair"], None, None), CX.selfcheck(tn_off, "infinity", ["duo.clean", "infinity", "pair"], None, None)
check("the budgets of the owner's reading A and every check of the self check hold with the tone harmony (T1 and T6: every pixel outside the band is the graded iris; T2; T3; T19) and the seam numbers are "
      "the very numbers of the picture without it", rep_tn["ok"] and rep_tn["checks"]["seam"]["ok"] and rep_tn["checks"]["seam"] == rep_tf["checks"]["seam"] and rep_tn["checks"]["seam"]["e1"] <= CX.E1_BAND_MAX
      and pn_on.info["mixed_share"] <= SP.MIX_BUDGET + 1e-6 and pn_on.info["support_share"] <= SP.SUPPORT_BUDGET + 1e-6, {k: v for k, v in rep_tn["checks"].items() if not v.get("ok", True)})
ea3, eb3 = EYEOBJ["blue"], EYEOBJ["brown"]
pp3 = SP.plan_seam(ea3, eb3, tn_on.info["d_over_R"][0], 1.0, 0.0, K.pupil(ea3), K.pupil(eb3), C)
tt_a, tt_b = SP.texture_plan(pp3, ea3, eb3, tn_on.info["d_over_R"][0], 1.0, 0.0, C), SP.texture_plan(pp3, ea3, eb3, tn_on.info["d_over_R"][0], 1.0, 0.0, C)
tt_s = finish_render("infinity", ("blue", "brown"), "3:2", 256, TONEON, clean=True).cfg.plans[0]
tt_r = SP.texture_plan(pp3, eb3, ea3, tn_on.info["d_over_R"][0], 1.0, 0.0, C)
check("the coarse tone field is a function of the two irises and the geometry alone: planning twice gives the same field (no random number, no clock), the plan it was made from has none, the size of the "
      "render does not enter (a 256 px and a 512 px render carry the same field), it is zero where the displacements are (the limbs: it fades out with them) and it changes sign when the irises are "
      "exchanged (lightness of B minus A)", np.array_equal(tt_a.tex_tone.arr, tt_b.tex_tone.arr) and pp3.tex_tone is None and np.array_equal(tt_s.tex_tone.arr, pn_on.tex_tone.arr)
      and bool(np.isfinite(tt_a.tex_tone.arr).all()) and float(np.abs(tt_a.tex_tone.arr).max()) > 0.1 and float(np.sign(tt_a.tex_tone.arr.sum())) == -float(np.sign(tt_r.tex_tone.arr.sum())),
      (float(tt_a.tex_tone.arr.sum()), float(tt_r.tex_tone.arr.sum())))
# ============================================================================================ 13. the tongues of the texture seam rounded (pairs design phase 3, step 2)
section("13. pairs design phase 3, step 2 (2026-10-20): the tongues of the colour crossfade are rounder (collision.PAIR_FINISH tongue, seam_plan.TONGUE_ROUND)")
TGON, TGOFF = {"tongue": "round"}, {"tongue": "thin"}
same4_ = [pix_sha(finish_render(d, n, f, s_, TGON, layout=l)) == pix_sha(finish_render(d, n, f, s_, TGOFF, layout=l)) for d, n, f, s_, l in OTHERS2]
stk4_on, stk4_off = finish_render("infinity", ("blue", "green"), "3:2", 384, {"lens_mode": "stack", **TGON}, clean=True), finish_render("infinity", ("blue", "green"), "3:2", 384, {"lens_mode": "stack", **TGOFF}, clean=True)
ln4_on, ln4_off = finish_render("infinity", ("blue", "brown"), "3:2", 384, {"seam_follow": "line", **TGON}, clean=True), finish_render("infinity", ("blue", "brown"), "3:2", 384, {"seam_follow": "line", **TGOFF}, clean=True)
check("the rounder tongues reach the woven lens with the texture only: a trio, a family of four, a chain, a Kiss pair, an infinity that fell back to the Kiss geometry, the stack lens and the straight band "
      "are the same picture with them and without, byte for byte; the switch is one of the two shapes, in the production options of the pairs and in the tests' copy of them, and the round shape reaches less, "
      "is smoothed more across the fibres and saturates less than the phase 2 shape",
      all(same4_) and pix_sha(stk4_on) == pix_sha(stk4_off) and pix_sha(ln4_on) == pix_sha(ln4_off) and CX.PAIR_FINISH["tongue"] in ("thin", "round") and CX.PRODUCTION["tongue"] == CX.PAIR_FINISH["tongue"]
      and CC.PAIR_FINISH["tongue"] == CX.PAIR_FINISH["tongue"] and CC.PROTOTYPE_FINISH["tongue"] == "thin" and "tongue" in CX.OPT_KEYS and SP.TONGUE_ROUND["c_amp"] < SP.TEXTURE_SEAM["c_amp"]
      and SP.TONGUE_ROUND["c_across"] > SP.TEXTURE_SEAM["c_across"] and SP.TONGUE_ROUND["c_gain"] < SP.TEXTURE_SEAM["c_gain"] and set(SP.TONGUE_ROUND) <= set(SP.TEXTURE_SEAM), (same4_, ))
tg_on, tg_off = finish_render("infinity", ("blue", "brown"), "3:2", 512, TGON, clean=True), finish_render("infinity", ("blue", "brown"), "3:2", 512, TGOFF, clean=True)
pg_on, pg_off = tg_on.cfg.plans[0], tg_off.cfg.plans[0]
check("on a woven pair the switch changes the picture and only the tongues of the colours: the same design, front, seed, lens and distance, the same line of the seam, the very same switch of the fibres "
      "and tone field, another colour field with a smaller reach (0.05 R against 0.065 R), the band re-fitted to the budgets as before",
      pix_sha(tg_on) != pix_sha(tg_off) and tg_on.seed == tg_off.seed and tg_on.info["rules"] == tg_off.info["rules"] and tg_on.info["d_over_R"] == tg_off.info["d_over_R"]
      and tg_on.info["lens_mode_used"] == tg_off.info["lens_mode_used"] == "weave" and pg_on.a == pg_off.a and np.array_equal(pg_on.tex_f.arr, pg_off.tex_f.arr) and np.array_equal(pg_on.tex_tone.arr, pg_off.tex_tone.arr)
      and not np.array_equal(pg_on.tex_c.arr, pg_off.tex_c.arr) and pg_on.tex_c_amp == 0.05 and pg_off.tex_c_amp == 0.065 and pg_on.tex_f_alpha == pg_off.tex_f_alpha, (pg_on.tex_c_amp, pg_off.tex_c_amp))


def contour_per_width(r):
    """Length of the 0.5 contour of the colour weight in the lens over the width of the lens (a straight seam across is 1.0), on the lens grid at 0.005 R (the proxy of DG1's tortuosity of the raw weight)."""
    pl = r.cfg.plans[0]
    d = r.info["d_over_R"][0]
    L = 1.0 - d / 2.0
    S, T = np.meshgrid(np.arange(-L, L, 0.005, dtype=np.float32), np.arange(-0.4, 0.4, 0.005, dtype=np.float32))
    tpc, hwc = pl.tp_hw(S, T)
    b = CMP.blend_w(tpc, hwc, pl.beta) > 0.5
    lens = (np.hypot(S + d / 2.0, T) <= 1.0) & (np.hypot(S - d / 2.0, T) <= 1.0)
    return float(((b[:, 1:] != b[:, :-1]) & lens[:, 1:] & lens[:, :-1]).sum() + ((b[1:, :] != b[:-1, :]) & lens[1:, :] & lens[:-1, :]).sum()) * 0.005 / (2.0 * L)


cw_ = [(contour_per_width(finish_render("infinity", p_, "3:2", 384, TGOFF, clean=True)), contour_per_width(finish_render("infinity", p_, "3:2", 384, TGON, clean=True)))
       for p_ in (("blue", "brown"), ("grey", "amber"), ("blue", "green"), ("brown", "brown2"))]
check("the tongues are rounder: the 0.5 contour of the colour weight in the lens is at most 0.8 of its phase 2 length on four pairs (1.2 to 1.4 against 1.7 to 2.8 times the width of the lens), and never "
      "shorter than a straight seam across", all(1.0 <= b_ <= 0.8 * a_ for a_, b_ in cw_), cw_)
a4_on, a4_off = np.asarray(tg_on.img.convert("RGB")).astype(np.int16), np.asarray(tg_off.img.convert("RGB")).astype(np.int16)
dpx4 = np.argwhere(np.abs(a4_on - a4_off).max(axis=2) > 0)
rule4, ta4, tb4 = tg_on.scene.rules[0], tg_on.tiles[0], tg_on.tiles[1]
vx4, vy4 = rule4.uy, -rule4.ux
xs4, ys4 = dpx4[:, 1].astype(np.float32) + 0.5, dpx4[:, 0].astype(np.float32) + 0.5
t4_ = ((xs4 - ta4.cx) * vx4 + (ys4 - ta4.cy) * vy4) / ta4.R
s4_ = ((xs4 - 0.5 * (ta4.cx + tb4.cx)) * rule4.ux + (ys4 - 0.5 * (ta4.cy + tb4.cy)) * rule4.uy) / ta4.R
reach4 = max(float(pg_on.hw_k.max()) + pg_on.tex_c_amp, float(pg_off.hw_k.max()) + pg_off.tex_c_amp) + 0.02
inlens4 = (np.hypot(xs4 - ta4.cx, ys4 - ta4.cy) <= 1.02 * ta4.R) & (np.hypot(xs4 - tb4.cx, ys4 - tb4.cy) <= 1.02 * tb4.R)
check("the rounder tongues change nothing outside the seam: every pixel that differs lies inside the lens (with the feather of its two discs) and within the reach of the band of the colours (the half width "
      "and the displacement) of the line of the plan",
      len(dpx4) > 500 and bool(inlens4.all()) and bool((np.abs(t4_ - pg_on.line(s4_)) <= reach4).all()), (len(dpx4), int((~inlens4).sum()), float(np.abs(t4_ - pg_on.line(s4_)).max()), reach4))
rep_g = CX.selfcheck(tg_on, "infinity", ["duo.clean", "infinity", "pair"], None, None)
fin_ = finish_render("infinity", ("blue", "brown"), "3:2", 512, {"tongue": "round", "band_tone": 0.30}, clean=True)
rep_f = CX.selfcheck(fin_, "infinity", ["duo.clean", "infinity", "pair"], None, None)
pf_ = fin_.cfg.plans[0]
check("the budgets of the owner's reading A hold with the rounder tongues, alone and with the tone harmony on: the mixed share and the support at most 3 percent of an iris, the seam band of T1 at most 4, "
      "and every check of the self check passes (T1, T2, T3, T6, T19)", rep_g["ok"] and rep_g["checks"]["seam"]["ok"] and rep_f["ok"] and rep_f["checks"]["seam"]["ok"] and pg_on.info["mixed_share"] <= SP.MIX_BUDGET + 1e-6
      and pg_on.info["support_share"] <= SP.SUPPORT_BUDGET + 1e-6 and pf_.info["support_share"] <= SP.SUPPORT_BUDGET + 1e-6 and rep_g["checks"]["seam"]["e1"] <= CX.E1_BAND_MAX and rep_f["checks"]["seam"]["e1"] <= CX.E1_BAND_MAX,
      ({k: v for k, v in rep_g["checks"].items() if not v.get("ok", True)}, {k: v for k, v in rep_f["checks"].items() if not v.get("ok", True)}))
# ============================================================================================ 8. real eyes and the scratch tree (LOCAL)
section("9. LOCAL: the real calibration eyes and the port as the scratch plus its edits")
if CALIB and os.path.isdir(CALIB) and os.path.exists(os.path.join(HERE, "data", "collision_goldens_real.json")):
    REAL = json.load(open(os.path.join(HERE, "data", "collision_goldens_real.json"), encoding="utf-8"))
    fx_real = {n: open(os.path.join(CALIB, f"{n}_2_enhanced.jpg"), "rb").read() for n in CC.REAL_EYES}
    local("the real calibration files are the very files of the recording", all(hashlib.sha256(fx_real[n]).hexdigest() == REAL["eye_files"][n] for n in fx_real),
          [n for n in fx_real if hashlib.sha256(fx_real[n]).hexdigest() != REAL["eye_files"][n]])
    irs, bad_r, reps = {}, [], {}
    for c in CC.real_cases():
        rec = CC.render_case(port_render, C.Iris, fx_real, c, irs, with_frozen=True)
        if any(rec[k] != REAL["cases"][c["key"]][k] for k in ("sha", "seed", "facts", "w", "h", "frozen")):
            bad_r.append(c["key"])
        r = LAST["r"]
        reps[c["key"]] = CX.selfcheck(r, c["design"], [c["design"], r.info.get("design_used", c["design"]), "x"], [], "")
    local(f"{len(REAL['cases'])} real-eye pictures (the eight pairs of the DG1 boards in both builds of the infinity, two Kiss, a trio, a family of four, a chain) equal the step B recording, "
          "byte for byte, with their seeds and frozen decisions", not bad_r and len(REAL["cases"]) == len(CC.real_cases()), bad_r)
    REAL_A = json.load(open(os.path.join(HERE, "data", "stepA", "collision_goldens_real.json"), encoding="utf-8"))
    bad_ra = []
    for c in CC.real_cases():
        rec = CC.render_case(legacy_render, C.Iris, fx_real, c, irs)
        if any(rec[k] != REAL_A["cases"][c["key"]][k] for k in ("sha", "seed", "facts", "w", "h")):
            bad_ra.append(c["key"])
    local(f"step A on the real eyes: the same {len(REAL_A['cases'])} pictures drawn with the prototype's seed equal the scratch prototype's, byte for byte", not bad_ra and len(REAL_A["cases"]) == len(CC.real_cases()), bad_ra)
    pairs14 = list(CC.REAL_PAIRS.values()) + [("drv_w04", "p08f"), ("drv_d02", "own215120"), ("drv_w06", "p09f"), ("p05i", "drv_w04"), ("drv_d01", "drv_w03"), ("lid19b", "p21e")]
    bad_p14, kinds14 = [], set()
    for a_, b_ in pairs14:
        for style_ in ("duo.collision_infinity", "duo.clean", "duo.kiss_collision"):
            ee_ = [irs.get(a_) or C.Iris(fx_real[a_], a_), irs.get(b_) or C.Iris(fx_real[b_], b_)]
            irs[a_], irs[b_] = ee_
            bad_, plan_ = plan_vs_preview(style_, ee_, None, size=256)
            kinds14.add((plan_["design_used"], plan_["frozen"].get("lens")))
            if bad_:
                bad_p14.append((a_, b_, style_, bad_))
    local(f"resolve() with the eyes equals the plan the render used on {len(pairs14)} real pairs in the three pair builds ({len(pairs14) * 3} previews)", not bad_p14 and len(pairs14) == 14, (bad_p14[:3], kinds14))
    seam = {k: v["checks"]["seam"] for k, v in reps.items() if v["checks"]["seam"].get("weave")}
    pairs_ = [s for k, s in seam.items() if k.startswith("infinity.")]
    print(f"   (real pairs, {len(pairs_)} woven: mixed at most {max(s['mixed'] for s in pairs_):.4f}, support {max(s['support'] for s in pairs_):.4f}, seam band "
          f"{max(s['e1'] for s in pairs_):.4f}; largest K {max(s['K'] for s in pairs_):.1f}; limits 0.03, 0.03, 0.04, 62)", flush=True)
    local("on the real pairs the owner's budget E1 holds (mixed at most 3 percent, band at most 4), the stack lens fires on none (K under 62: the largest of the eight is 46.8) and every "
          "check of the self check passes (T1, T2, T3, T6, T7, T12, T18, T19), the T3 floors with the 0.4 point margin the prototype's own test allowed",
          all(s["ok"] and (s["mode"] == "weave" and s["K"] < 62 if k.startswith("infinity.") else True) for k, s in seam.items()) and len(seam) >= 16 and all(v["ok"] for v in reps.values()),
          {k: (v["ok"], {c: x["ok"] for c, x in v["checks"].items() if not x["ok"]}) for k, v in reps.items() if not v["ok"]})
    ks = {k: round(v["K"], 1) for k, v in seam.items() if k.startswith("infinity.") and not k.startswith("infinity.clean")}
    local("the colour steps K of the eight board pairs are the design round's (blue with brown 46.8, blue with yellow 29.9, a blue with copper 33.2 ...)",
          abs(ks["infinity.own215120+p05i.3:2.1024.blue_brown"] - 46.8) < 0.2 and abs(ks["infinity.own215120+drv_w04.3:2.1024.blue_yellow"] - 29.9) < 0.2, ks)
    T4R = {k: v["checks"]["t4"] for k, v in reps.items()}
    off = {k: (v["share"], v["range"]) for k, v in T4R.items() if v["in_range"] is False}
    local("T4 on the real eyes: the black share of the dark designs is inside the brief's range (Collision Infinity 55 to 70 percent, Kiss 60 to 75, trio 50 to 65, family 50 to 65) "
          "or within three points of it (the check measures it and does not bound it: the very dark pair is 0.3 point over, the family of four 1.8)",
          all(lo - 0.03 <= v["share"] <= hi + 0.03 for v in T4R.values() if v["in_range"] is not None for lo, hi in [v["range"]]) and len(off) <= 3, off)
    irs.clear()
else:
    print("   (the real calibration eyes are used only with SNAPEYES_CALIB; their hashes are in data/collision_goldens_real.json)", flush=True)
if SCRATCH_DG1 and os.path.isdir(SCRATCH_DG1):
    p = subprocess.run([sys.executable, os.path.join(HERE, "port_collision.py"), "--check"], capture_output=True, text=True, timeout=120,
                       env=dict(os.environ, SNAPEYES_REPO=REPO, SNAPEYES_SCRATCH_DG1=SCRATCH_DG1))
    local("the committed files of the family are exactly what the listed edits make of the scratch snapshot (port_collision.py --check: 12 files the same, and the source hashes are the "
          "snapshot's)", p.returncode == 0 and p.stdout.count("same ") == 12 and "DIFFERS" not in p.stdout, (p.stdout[-600:], p.stderr[-300:]))
else:
    print("   (the edit check runs only with SNAPEYES_SCRATCH_DG1)", flush=True)

print(f"\n{sum(RESULTS)} of {len(RESULTS)} passed" + (f", {len(LOCAL)} local lines" if LOCAL else ""))
sys.exit(0 if all(RESULTS) and all(LOCAL) else 1)
