# -*- coding: utf-8 -*-
"""WP1 of the v3 engine work: the style registry (api/_lib/styles_registry.py, styles_engine.py), the catalogue helpers
(api/_lib/catalogue.py), the one price-class predicate, the readers that moved onto them, and the build check
(scripts/check_styles.mjs). Tests I1 (registry and build checks, with a negative test per refusal), I2 (price parity), I3 (legacy
compatibility: the six legacy ids render the same bytes, old specs read), IE1 (the build-check hazards that apply here), IE2 (import
weight) and IE11 (the public catalogue lists only preview and live ids; the override math). Work package 2 added section 8 and the matching
refusals of section 5: the words for the layouts are one table (api/_lib/layout_names.py), with golden strings in four languages for the
legacy ids, the e-mails and the page code reading it, and the build and text checks refusing a second table or a bad word (I1, I15).
No network, no image model, no real eye: a synthetic iris, the engine functions and the compose handler called in-process, the real
check scripts run by Node on copies of the repository with one mutated line each.
    python test_registry.py        prints PASS/FAIL per check, "N of M passed"; exits 1 on any failure
Run by suites/run_main.sh as the entry v3reg (SNAPEYES_REPO names the checkout)."""
import ast
import atexit
import base64
import contextlib
import copy
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys

REPO = os.environ.get("SNAPEYES_REPO") or sys.exit("SNAPEYES_REPO is not set: run suites/run_main.sh")
HERE = os.path.dirname(os.path.abspath(__file__))
API = os.path.join(REPO, "api")
TMP = os.path.join(HERE, "wp1_tmp")
NODE = shutil.which("node") or "node"

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <- {str(detail)[:600]}"), flush=True)


def section(title):
    print(f"\n== {title}", flush=True)


for k in list(os.environ):
    if k.startswith(("VERCEL", "SNAPEYES_", "STRIPE_", "RESEND_", "CRON_", "LEGAL_", "STYLE_", "GEMINI", "AWS_", "NOW_", "LAMBDA_")):
        if k not in ("SNAPEYES_REPO", "SNAPEYES_SP"):
            os.environ.pop(k)
if os.path.isdir(TMP):
    shutil.rmtree(TMP, ignore_errors=True)
os.makedirs(TMP)
atexit.register(shutil.rmtree, TMP, ignore_errors=True)   # its own folder only (store, plate cache): gone at exit, green, red or crashed
os.environ.update({"SNAPEYES_TICKET_SECRET": "wp1-ticket-secret-for-tests-0123456789abcdef", "PYTHONIOENCODING": "utf-8"})
sys.path.insert(0, API)
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from _lib import iris as L  # noqa: E402
from _lib import catalogue as C  # noqa: E402
from _lib import pay, pay_hu, abtest, markets as MK, experiments as XP  # noqa: E402
from _lib import styles_registry as R, styles_engine as X, layout_names as LN  # noqa: E402
import compose as COMPOSE  # noqa: E402

DASH = "[" + "".join(chr(c) for c in (0x2012, 0x2013, 0x2014, 0x2015)) + "]"
LEGACY = ["celestial_gold", "deep_nebula", "emerald_aurora", "obsidian_smoke", "supernova", "studio_black"]   # the order of iris.py

# WP18 (the catalogue switch): this suite runs in the world BEFORE the switch (suites.list `pre`: the older suites use the six legacy styles, which the switch retired, as their
# vehicle; suites/shim/sitecustomize.py puts the catalogue back the way it was, in memory). The checks that compare the page code, the build or a copied FILE of the repository
# with the catalogue therefore ask the catalogue as the committed files make it, from a clean interpreter without the shim: real_world().
_REAL = []


def real_world():
    """The catalogue as the committed registry files make it (the real, post-cutover world), computed in a fresh Python without the pre-cutover shim: the hash, the ceiling per eye
    count, the layouts, the price class and the name of every id, the default style and the example style of each price class, and whether the literals of the two files are
    what Python imports."""
    if not _REAL:
        code = (
            "import json, sys\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "from _lib import catalogue as C, styles_registry as R, styles_engine as X\n"
            "def lit(path, name):\n"
            "    t = open(path, encoding='utf-8').read()\n"
            "    return json.loads(t[t.index('\\n' + name + ' = {') + len(name) + 4:])\n"
            "out = {'hash': C.registry_hash(), 'default': C.DEFAULT_STYLE, 'class_black': C.class_style('black'), 'class_art': C.class_style('art'),\n"
            "       'pub_equal': lit(sys.argv[1] + '/_lib/styles_registry.py', 'STYLES') == R.STYLES, 'eng_equal': lit(sys.argv[1] + '/_lib/styles_engine.py', 'ENGINE') == X.ENGINE,\n"
            "       'styles': {i: {'ceil': [C.ceiling(i, n) for n in range(0, 10)], 'layouts': [list(C.layouts_for(i, n)) for n in range(1, 10)], 'cls': C.price_class(i),\n"
            "                      'black': C.is_black(i), 'name': C.name_of(i)} for i in C.ids()}}\n"
            "print(json.dumps(out))\n")
        env = {k: v for k, v in os.environ.items() if k not in ("SNAPEYES_WORLD", "PYTHONPATH")}
        r = subprocess.run([sys.executable, "-c", code, API], capture_output=True, text=True, encoding="utf-8", env=env, timeout=300)
        _REAL.append(json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {"error": r.stderr[-500:]})
    return _REAL[0]
OLD_NAMES = {"studio_black": "Studio Black", "celestial_gold": "Celestial Gold", "deep_nebula": "Deep Nebula",
             "emerald_aurora": "Emerald Aurora", "obsidian_smoke": "Obsidian Smoke", "supernova": "Supernova"}
OLD_LAYOUTS = {1: ("single",), 2: ("duo", "fusion"), 3: ("triangle", "row"), 4: ("grid", "row"), 5: ("galaxy",), 6: ("galaxy",),
               7: ("galaxy",), 8: ("galaxy",)}
BRANDS = ["Clean Iris", "Powder Burst", "Universe", "Splash", "Celestial Gold", "Radiance", "Clean Infinity", "Clean Family",
          "Kiss Collision", "Collision Infinity", "Family Colours"]


def read(rel, repo=REPO):
    with open(os.path.join(repo, *rel.split("/")), encoding="utf-8", newline="") as f:
        return f.read()


def run_node(args, cwd=REPO, timeout=300):
    r = subprocess.run([NODE] + args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def last_json(text):
    try:
        return json.loads(text.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return None


# ============================================================================================ 1. the registry itself
section("1. the registry: shape, ids, stages, hash")
pub_text = read("api/_lib/styles_registry.py")
eng_text = read("api/_lib/styles_engine.py")
pub_lit = json.loads(pub_text[pub_text.index("\nSTYLES = {") + len("\nSTYLES = "):])
eng_lit = json.loads(eng_text[eng_text.index("\nENGINE = {") + len("\nENGINE = "):])
check("the literal in each file is plain JSON and is what Python imports", pub_lit == R.STYLES and eng_lit == X.ENGINE
      or (real_world().get("pub_equal") is True and real_world().get("eng_equal") is True), real_world().get("error"))
check("both files are ASCII and hold no en or em dash", all(ord(ch) < 128 for ch in pub_text + eng_text) and not re.search(DASH, pub_text + eng_text))
# 2026-10-20: the light family added five styles of one eye at preview (Supernova, Nebula, Sparks, Halo, Aurora), which this world (before the cutover) holds in the
# laboratory like every v3 style that has an engine: 33 ids, 19 in the laboratory (it said 28 and 14); the same day the ensemble family (suites/baseline.md section 45:
# Clean Duo, Family Orbit and Light Circle new ids, Radiance Duo and Radiance Family planned until then): 36 ids, 24 in the laboratory, 6 planned; and its four cosmos
# looks (Nebula Duo, Nebula Family, Supernova Duo, Supernova Family): 40 ids, 28 in the laboratory; 2026-10-27 Iris Echo (solo.echo, the light family): 41 ids, 29;
# 2026-10-30 Spiral Galaxy (solo.galaxy, the light family): 42 ids, 30; 2026-11-02 Galaxy Duo, Galaxy Family, Powder Family (the ensemble family): 45 ids, 33; 2027-01-02 Clean Duo retired (a retirement is final in every world): 32
check("45 ids: the 6 legacy ones live, 32 in the laboratory, 6 planned, Clean Duo retired; nothing of v3 is above the laboratory",
      len(R.STYLES) == 45 and [i for i, d in R.STYLES.items() if d["legacy"] == 1] == LEGACY
      and all(R.STYLES[i]["stage"] == "live" for i in LEGACY)
      and sum(1 for d in R.STYLES.values() if d["stage"] == "lab") == 32 and [i for i, d in R.STYLES.items() if d["stage"] == "retired"] == ["duo.clean_duo"] and sum(1 for d in R.STYLES.values() if d["stage"] == "planned") == 6,
      {d["stage"] for d in R.STYLES.values()})
check("the two literals have the same ids; a planned style has no engine, every other one has",
      set(R.STYLES) == set(X.ENGINE) and all((R.STYLES[i]["stage"] == "planned") == (not X.ENGINE[i]["engine"]) for i in R.STYLES))
check("the legacy ids are in the order api/_lib/iris.py STYLES has always had (iris asserts it at import)", list(L.STYLES) == LEGACY == list(C.legacy_ids()))
check("the legacy engine entries are module legacy, nothing else is", {i for i, e in X.ENGINE.items() if e["engine"].get("module") == "legacy"} == set(LEGACY))
check("the eleven brand names of the catalogue and the held ones are in the registry (English in every language)",
      all(any(d["name"] == b for d in R.STYLES.values()) for b in BRANDS)
      and {d["name"] for d in R.STYLES.values()} >= {"Elements", "Reflection", "Infinity Chain", "Radiance Duo", "Celestial Gold Duo"})
check("the names of the six legacy ids are the old STYLE_NAMES; pay and pay_hu read them from the registry",
      {i: C.name_of(i) for i in LEGACY} == OLD_NAMES and all(pay.STYLE_NAMES[i] == OLD_NAMES[i] and pay_hu.STYLE_NAMES[i] == OLD_NAMES[i] for i in LEGACY)
      and C.name_of("nothing") == "nothing")
check("price classes: studio_black is black and the other five legacy ids art; the v3 clean ids are black",
      [i for i in LEGACY if C.is_black(i)] == ["studio_black"] and C.price_class("solo.clean") == "black" and C.price_class("pet.clean") == "black"
      and C.price_class("solo.powder") == "art" and C.price_class("nothing") == "art" and C.price_class(None) == "art")
check("the owner's price keys are unchanged", pay.PRICE_KEYS == ("one_eye_studio_black", "one_eye_art", "two_eyes", "each_further_eye")
      and all(set(m["prices"]) == set(pay.PRICE_KEYS) for m in MK.MARKETS.values()))
check("no heart and no pet symbol in any id, slug or name",
      not [w for d in R.STYLES.values() for w in re.split(r"[^a-z]+", (d["slug"] + " " + d["name"]).lower()) if w in ("heart", "hearts", "love", "cupid", "paw", "paws", "dog", "cat", "bone")])
check("slugs are unique, except that a legacy id and a v3 id of one name share one (Celestial Gold, and since 2026-10-20 Supernova: 41 ids with Iris Echo, 39 slugs; 42 and 40 with Spiral Galaxy; 45 and 43 with Galaxy Duo, Galaxy Family and Powder Family)",
      len({d["slug"] for d in R.STYLES.values()}) == 43 and [i for i, d in R.STYLES.items() if d["slug"] == "celestial-gold"] == ["solo.gold", "celestial_gold"]
      and [i for i, d in R.STYLES.items() if d["slug"] == "supernova"] == ["solo.supernova", "supernova"])
check("registry hash: 12 hex digits, the hash of the canonical ASCII text",
      re.fullmatch(r"[0-9a-f]{12}", C.registry_hash()) and C.registry_hash() == hashlib.sha256(C.canonical().encode("ascii")).hexdigest()[:12])
check("tile_order is unique per group among legacy ids and among v3 ids",
      len({(d["group"], d["legacy"], d["tile_order"]) for d in R.STYLES.values() if d["tile_order"]}) == sum(1 for d in R.STYLES.values() if d["tile_order"]))

# ============================================================================================ 2. the catalogue helpers
section("2. catalogue helpers on the real registry and on patched copies")


@contextlib.contextmanager
def patched(public=None, engine=None, built=(), override=None):
    """The catalogue with a modified deep copy of the registry (and the engine modules in `built` treated as present)."""
    old = (C.STYLES, C.ENGINE, set(C.ENGINES_BUILT_EXTRA), C._override_source)
    C.STYLES, C.ENGINE = copy.deepcopy(old[0]), copy.deepcopy(old[1])
    C.ENGINES_BUILT_EXTRA.update(built)
    C.set_override_source(override)
    try:
        if public:
            public(C.STYLES)
        if engine:
            engine(C.ENGINE)
        yield
    finally:
        C.STYLES, C.ENGINE = old[0], old[1]
        C.ENGINES_BUILT_EXTRA.clear()
        C.ENGINES_BUILT_EXTRA.update(old[2])
        C.set_override_source(old[3])


check("known: every id, and nothing else (not None, not a list, not a number)",
      all(C.known(i) for i in R.STYLES) and not any(C.known(x) for x in ("nothing", "", None, 3, ["solo.clean"], {"a": 1})))
check("stage_of of a legacy id is live for 1 to 8 eyes and None otherwise; orderable and previewable agree",
      all(C.stage_of(i, n) == "live" and C.orderable(i, n) and C.previewable(i, n) for i in LEGACY for n in range(1, 9))
      and all(C.stage_of(i, n) is None and not C.orderable(i, n) for i in LEGACY for n in (0, 9, True, "3", None)))
built_dirs = {m: os.path.isdir(os.path.join(API, "_lib", "styles", m)) for m in ("singles", "collision", "universe")}
check("engine_built: legacy always, a v3 family exactly when its folder api/_lib/styles/<family> exists",
      C.engine_built("legacy") and all(C.engine_built(m) == built_dirs[m] for m in built_dirs), built_dirs)
check("a laboratory or planned v3 id is never orderable and never previewable for a customer, whatever its engine",
      not any(C.orderable(i, n) or C.previewable(i, n) for i in R.STYLES if not R.STYLES[i]["legacy"] for n in range(1, 9)))
with patched(built=("singles",)):
    check("a laboratory style is previewable for the admin only, and only once its engine module is built",
          C.previewable("solo.powder", 1, admin=True) and not C.previewable("solo.powder", 1) and not C.orderable("solo.powder", 1)
          and C.previewable("solo.universe", 1, admin=True) == built_dirs["universe"])
check("without its engine module even the admin cannot preview a laboratory style",
      C.previewable("solo.powder", 1, admin=True) == built_dirs["singles"])
with patched(public=lambda s: s["grp.collision"].update(stage="lab", stage_by_eyes={"3": "live", "4-6": "preview"}), built=("collision",)):
    check("stage_by_eyes: the ceiling per eye range (3 live, 4 to 6 preview, 7 and 8 the style's own stage, lab)",
          [C.ceiling("grp.collision", n) for n in range(2, 9)] == [None, "live", "preview", "preview", "preview", "lab", "lab"]
          and C.orderable("grp.collision", 3) and not C.orderable("grp.collision", 4) and C.previewable("grp.collision", 5)
          and not C.previewable("grp.collision", 7) and C.previewable("grp.collision", 7, admin=True))
    check("the layouts, the design and the work_side of a style follow the eye count (trio and diag for 3, the family design for 4 to 8)",
          C.layouts_for("grp.collision", 3) == ("trio", "diag") and C.default_layout("grp.collision", 5) == "brick"
          and C.layouts_for("grp.collision", 2) == () and C.engine_for("grp.collision", 3)["design"] == "trio"
          and C.engine_for("grp.collision", 5)["design"] == "family" and C.engine_for("grp.collision", 5)["work_side"] == 2048
          and C.engine_for("grp.collision", 3)["work_side"] == 2048 and C.work_side("grp.collision", 8) == 2048  # WP7B: the trio is capped at 2048 px as the family is
          and C.work_side("grp.clean", 3) == 4096 and C.work_side("grp.clean", 5) == 2048)
RANK = {"planned": 0, "lab": 1, "preview": 2, "live": 3}
eff = {(c, o): C.effective_stage(c, o) for c in ("planned", "lab", "preview", "live", "retired") for o in (None, "planned", "lab", "preview", "live", "retired", "bogus")}
check("effective_stage = min(ceiling, override): an override can only lower, an unknown one is ignored, retired is final",
      all(v == (c if c == "retired" or o not in RANK else min((c, o), key=RANK.get)) for (c, o), v in eff.items())
      and eff[("preview", "live")] == "preview" and eff[("live", "lab")] == "lab" and eff[("retired", "live")] == "retired"
      and C.effective_stage(None, "live") is None, eff)
with patched(override=lambda i, n: "lab" if i == "studio_black" else ("preview" if i == "supernova" and n >= 3 else None)):
    check("stage_of reads the override: lowered where it says so, untouched elsewhere; orderable and previewable follow it",
          C.stage_of("studio_black", 1) == "lab" and not C.orderable("studio_black", 1) and C.previewable("studio_black", 1, admin=True)
          and not C.previewable("studio_black", 1) and C.stage_of("supernova", 2) == "live" and C.stage_of("supernova", 3) == "preview"
          and C.orderable("celestial_gold", 4) and not C.orderable("supernova", 4) and C.previewable("supernova", 4))
check("the override is gone after set_override_source(None): the effective stage is the ceiling", C.stage_of("studio_black", 1) == "live")
with patched(override=lambda i, n: "live"):
    check("an override above the ceiling lowers nothing and raises nothing", C.stage_of("solo.powder", 1) == "lab" and C.stage_of("studio_black", 2) == "live")
check("orderable_max_eyes is 8 and every eye count has the six legacy styles to order", C.orderable_max_eyes() == 8 and C.orderable_ids(3) == tuple(LEGACY))
with patched(public=lambda s: [s[i].update(stage_by_eyes={"4-8": "preview"}) for i in LEGACY]):
    check("orderable_max_eyes follows the stage per eye count: live up to 3 eyes, preview above (the buy card then says up to 3)",
          C.orderable_max_eyes() == 3 and C.orderable_ids(5) == () and C.previewable_ids(5) == tuple(LEGACY))
with patched(public=lambda s: [s[i].update(stage="retired") for i in LEGACY]):
    check("retired ids stay known and renderable, are neither orderable nor previewable, and then nothing can be bought",
          all(C.known(i) and C.renderable(i, 2) and not C.orderable(i, 2) and not C.previewable(i, 2, admin=True) for i in LEGACY)
          and C.orderable_max_eyes() == 0 and C.pick_for(1) is None and C.public_catalogue() == [])
check("renderable: the six legacy ids for every eye count and nothing of v3 until its engine folder exists",
      all(C.renderable(i, n) for i in LEGACY for n in (1, 8)) and C.renderable("solo.powder", 1) == built_dirs["singles"]
      and (C.renderable_ids(2) == tuple(LEGACY) or any(built_dirs.values())))
check("public_catalogue (what a customer's page may be told) lists the six legacy ids at live, no laboratory id, no planned id",
      [e["id"] for e in C.public_catalogue()] == LEGACY and all(set(e["stages"].values()) == {"live"} for e in C.public_catalogue()))


def scenario(s):
    for sid in ("solo.powder", "solo.gold", "solo.radiance", "solo.universe", "duo.kiss_collision", "duo.collision_infinity"):
        s[sid]["stage"] = "live"
    s["solo.elements"]["stage"] = "preview"
    s["solo.universe"].update(pick=["own"], reason={"own": "reason.solo_universe.own"}, tile_order=1)
    s["solo.powder"]["tile_order"] = 2
    s["solo.powder"].update(pick=["own"], reason={"own": "reason.solo_powder.own"})   # the pick of release 1; since 2026-11-26 the registry's own-colour pick is Halo,
    s["solo.halo"].update(pick=[], reason={})                                          # which this scenario does not build


GATE_OK = {"lid": {"ok": True}, "fill": {"ok": True}}
with patched(public=scenario, built=("singles", "universe", "collision")):
    t1 = C.tiles_for(1)
    check("tiles_for(1): the live v3 tiles in tile order, then the legacy ones; a laboratory style is in the admin's list only",
          [t["id"] for t in t1] == ["solo.universe", "solo.powder", "solo.gold", "solo.radiance"] + ["studio_black", "celestial_gold", "deep_nebula", "emerald_aurora", "obsidian_smoke", "supernova"]
          and all(t["available"] and t["why"] is None for t in t1)
          and "solo.splash" not in [t["id"] for t in t1] and "solo.splash" in [t["id"] for t in C.tiles_for(1, admin=True)], [t["id"] for t in t1])
    check("pick_for: the first buyable tile whose pick lists the set's colour class (grey radiance, dark brown gold, own universe), else the default style",
          C.pick_for(1, [{"cls": "grey", "gate": GATE_OK}]) == "solo.radiance" and C.pick_for(1, [{"cls": "dark_brown", "gate": GATE_OK}]) == "solo.gold"
          and C.pick_for(1, [{"cls": "own", "gate": GATE_OK}]) == "solo.universe" and C.pick_for(1) == "solo.universe"
          and C.set_class([{"cls": "own"}, {"cls": "grey"}]) == "grey" and C.set_class([{"cls": "dark_brown"}, {"cls": "own"}]) == "dark_brown"
          and C.set_class(None) == "own" and C.set_class([]) == "own" and C.set_class("x") == "own")
    bad_fill = [{"cls": "own", "gate": {"lid": {"ok": True}, "fill": {"ok": False}}}]
    td = {x["id"]: x for x in C.tiles_for(1, bad_fill)}
    check("a hard style whose gate rule failed is greyed with the reason gate; advisory styles stay available",
          not td["solo.universe"]["available"] and td["solo.universe"]["why"] == "gate" and td["solo.powder"]["available"] and td["solo.gold"]["available"])
    check("a hard style on an eye without a sealed gate value is held back with the reason reseal (a version 1 seal)",
          {x["id"]: x["why"] for x in C.tiles_for(1, [{"cls": "own"}])}["solo.universe"] == "reseal")
    check("the recommended tile is never one the customer cannot buy: a gate-failed pick moves on to the next, and to the default at the end",
          C.pick_for(1, bad_fill) == "solo.powder" and C.pick_for(1, [{"cls": "own"}]) == "solo.powder", (C.pick_for(1, bad_fill), C.pick_for(1, [{"cls": "own"}])))
    pairs = [{"cls": "own", "gate": GATE_OK, "pupil": {"cls": "bar"}}, {"cls": "own", "gate": GATE_OK, "pupil": {"cls": "round"}}]
    d2 = {x["id"]: x for x in C.tiles_for(2, pairs, admin=True)}
    # WP10 review fix: the collision engine raises NotOffered for a bar pupil in EVERY design (Kiss too), so every pair tile of it says bar_pupil; this check used to
    # say "Kiss does not" and so showed a Kiss tile that could not be drawn (the three tiles of the pair are the engine's, so the answer is the engine's)
    check("a bar pupil refuses every pair design of the collision family (bar_pupil: Infinity, Clean Infinity, Kiss); the pair tiles carry their layouts",
          not d2["duo.collision_infinity"]["available"] and d2["duo.collision_infinity"]["why"] == "bar_pupil"
          and not d2["duo.kiss_collision"]["available"] and d2["duo.kiss_collision"]["why"] == "bar_pupil"
          and d2["duo.kiss_collision"]["layouts"] == ["pair"] and C.pick_for(2, [{"cls": "own", "gate": GATE_OK}] * 2) == "duo.kiss_collision",
          {k: (v["available"], v["why"]) for k, v in d2.items()})
    check("public_catalogue lists only ids at preview or live (a laboratory or planned id never reaches a customer's page)",
          {e["id"] for e in C.public_catalogue()} == {"solo.powder", "solo.universe", "solo.gold", "solo.radiance", "duo.kiss_collision", "duo.collision_infinity", "solo.elements", *LEGACY}
          and all(set(e["stages"].values()) <= {"preview", "live"} for e in C.public_catalogue())
          and not any(e["id"] in ("duo.universe", "duo.reflection", "grp.collision", "pet.solo") for e in C.public_catalogue()))
POLICY_TABLE = {         # the gate policy of every id of the registry after the change of 2026-10-14 (the owner's decision: Clean Iris and Celestial Gold, advisory before, are the only two that moved)
    "solo.clean": "hard", "solo.powder": "advisory", "solo.universe": "hard", "solo.splash": "advisory", "solo.elements": "advisory", "solo.radiance": "advisory", "solo.gold": "hard",
    "duo.collision_infinity": "hard", "duo.clean": "advisory", "duo.kiss_collision": "hard", "duo.universe": "hard", "duo.reflection": "hard", "duo.radiance": "advisory", "duo.gold": "advisory",      # Clean Infinity and Radiance Duo: 2027-01-02, a pair is never left without a style
    "grp.collision": "hard", "grp.chain": "advisory", "grp.universe": "hard", "grp.reflection": "hard", "grp.radiance": "hard", "grp.clean": "hard", "pet.solo": "hard", "pet.clean": "hard",
    # 2026-10-20: the five styles of the light family, advisory as Radiance is (light round the limb, nothing over the iris)
    "solo.supernova": "advisory", "solo.nebula": "advisory", "solo.sparks": "advisory", "solo.halo": "advisory", "solo.aurora": "advisory",
    # 2026-10-27: Iris Echo, advisory as the light family is (its echo is drawn round the iris, nothing over it)
    "solo.echo": "advisory",
    # 2026-10-30: Spiral Galaxy, advisory as the light family is (its arms are drawn round the iris, nothing over it)
    "solo.galaxy": "advisory",
    # 2026-10-20: the ensemble family's seven new ids, hard as every pair and family is
    "duo.clean_duo": "advisory", "grp.orbit": "advisory",      # 2027-01-02: the plain one of each count is always shown (test_capfill.py)
     "grp.light_circle": "hard", "duo.nebula": "hard", "duo.supernova": "hard", "grp.nebula": "hard", "grp.supernova": "hard",
    # 2026-11-02: Galaxy Duo, Galaxy Family, Powder Family, hard as every pair and family is
    "duo.galaxy": "hard", "grp.galaxy": "hard", "grp.powder": "hard",
    **{i: "none" for i in LEGACY},
}
check("the gate policy of every id of the registry is the table: Clean Iris and Celestial Gold moved (advisory to hard, 2026-10-14); Universe, the pairs, the families and the pet ids are hard as before, "
      "and so are the nine of the ensemble family (2026-10-20: Radiance Duo and Radiance Family were planned advisory ids, pair and family gates stay hard); Powder Burst, Splash, Elements, Radiance, "
      "the five styles of the light family, Iris Echo, Spiral Galaxy and the planned Celestial Gold Duo still only warn, the six legacy ids have none",
      {i: d["gate"] for i, d in R.STYLES.items()} == POLICY_TABLE and len(POLICY_TABLE) == len(R.STYLES) == 45, {i: d["gate"] for i, d in R.STYLES.items() if POLICY_TABLE.get(i) != d["gate"]})
# 2026-10-14, the owner's decision: Clean Iris and Celestial Gold are HARD (they were advisory: a failing eye only warned and the set could still be bought, so a delivered file kept
# lashes and lid skin at the rim). The rule is the same for every hard style (catalogue._problem); what is new is who it holds back: a one-eye set whose eye fails the lid rule.
# Powder Burst, Splash and Radiance stay advisory, Universe stays hard with the fill rule.
def scenario_lid(s):
    for sid in ("solo.clean", "solo.powder", "solo.splash", "solo.gold", "solo.universe"):
        s[sid]["stage"] = "live"
    s["solo.radiance"]["stage"] = "preview"
    for sid in LEGACY:                      # the world after the cutover: the six old ids are not offered (the pre-cutover shim of this suite keeps them live)
        s[sid]["stage"] = "retired"


def scenario_prod(s):
    # the production catalogue today: the two hard styles are the only ones that can be bought (the 4K plates of Powder Burst and Splash are not in storage, so the owner has not ticked them)
    for sid in ("solo.clean", "solo.gold"):
        s[sid]["stage"] = "live"
    for sid in ("solo.powder", "solo.splash", "solo.radiance"):
        s[sid]["stage"] = "preview"
    for sid in LEGACY:
        s[sid]["stage"] = "retired"


LID_FAIL = [{"cls": "own", "gate": {"lid": {"ok": False, "why": ["lid_sectors_inner"]}, "fill": {"ok": True}}}]
LID_FAIL_BROWN = [{"cls": "dark_brown", "gate": {"lid": {"ok": False, "why": ["lid_ring_outliers"]}, "fill": {"ok": True}}}]
PASS_BROWN = [{"cls": "dark_brown", "gate": GATE_OK}]
with patched(public=scenario_lid, built=("singles", "universe")):
    t_pass = {x["id"]: x for x in C.tiles_for(1, [{"cls": "own", "gate": GATE_OK}])}
    t_lid = {x["id"]: x for x in C.tiles_for(1, LID_FAIL)}
    check("the registry says hard for Clean Iris and Celestial Gold and advisory for Powder Burst, Splash and Radiance; Universe stays hard with the fill rule, and the tile rows carry both",
          all(R.STYLES[i]["gate"] == "hard" for i in ("solo.clean", "solo.gold", "solo.universe")) and all(R.STYLES[i]["gate"] == "advisory" for i in ("solo.powder", "solo.splash", "solo.radiance"))
          and (t_lid["solo.clean"]["gate"], t_lid["solo.clean"]["rule"], t_lid["solo.gold"]["gate"], t_lid["solo.gold"]["rule"]) == ("hard", "lid", "hard", "lid")
          and (t_lid["solo.universe"]["gate"], t_lid["solo.universe"]["rule"]) == ("hard", "fill") and (t_lid["solo.powder"]["gate"], t_lid["solo.splash"]["gate"]) == ("advisory", "advisory"),
          {k: (v["gate"], v["rule"]) for k, v in t_lid.items()})
    check("a one-eye set whose eye fails the lid rule: Clean Iris and Celestial Gold are held back with the reason gate; Powder Burst, Splash and Universe (it reads the fill rule, which passes) and the Soon Radiance "
          "stay available",
          all(not t_lid[i]["available"] and t_lid[i]["why"] == "gate" for i in ("solo.clean", "solo.gold"))
          and all(t_lid[i]["available"] and t_lid[i]["why"] is None for i in ("solo.powder", "solo.splash", "solo.universe", "solo.radiance")),
          {k: (v["available"], v["why"]) for k, v in t_lid.items()})
    check("a one-eye set that passes the lid rule holds nothing back (the same two tiles are available, as before the change), and an eye that fails only the fill rule still holds only Universe",
          all(t_pass[i]["available"] and t_pass[i]["why"] is None for i in ("solo.clean", "solo.gold", "solo.powder", "solo.splash", "solo.universe"))
          and {k: v["why"] for k, v in {x["id"]: x for x in C.tiles_for(1, bad_fill)}.items() if not v["available"]} == {"solo.universe": "gate"})
    check("an eye with no sealed gate value (a version 1 seal) is held back from Clean Iris and Celestial Gold too, with the reason reseal; the advisory styles are not held for it",
          {x["id"]: x["why"] for x in C.tiles_for(1, [{"cls": "own"}])} == {"solo.powder": None, "solo.universe": "reseal", "solo.splash": None, "solo.gold": "reseal", "solo.radiance": None, "solo.clean": "reseal"}
          and C.why_unavailable("solo.clean", 1, LID_FAIL) == "gate" and C.why_unavailable("solo.gold", 1, LID_FAIL_BROWN) == "gate" and C.why_unavailable("solo.powder", 1, LID_FAIL) is None
          and C.why_unavailable("solo.splash", 1, LID_FAIL) is None and C.why_unavailable("solo.clean", 1, [{"cls": "own", "gate": GATE_OK}]) is None and C.why_unavailable("solo.clean", 1) is None)
    p_brown_ok, p_brown_lid = C.tile_list(1, PASS_BROWN), C.tile_list(1, LID_FAIL_BROWN)
    check("the first style of one eye is Clean Iris (2026-12-31, the owner: first without an effect), with no reason line, while the eye passes; where it is not live the pick tables answer: "
          "the recommended tile for dark brown eyes is Celestial Gold while the eye passes and moves on when the eye fails the lid rule (never a held tile, no reason line from the pick table of a style that was "
          "not picked): the first buyable tile, Powder Burst",
          (p_brown_ok["pick"], p_brown_ok["reason"]) == ("solo.clean", None) and (p_brown_lid["pick"], p_brown_lid["reason"]) == ("solo.powder", None)
          and C.pick_for(1, LID_FAIL) == "solo.powder", (p_brown_lid["pick"], p_brown_lid["reason"]))
with patched(public=scenario_prod, built=("singles",)):
    t_prod = C.tile_list(1, LID_FAIL)
    row_prod = {x["id"]: x for x in t_prod["tiles"]}
    check("production today (only Clean Iris and Celestial Gold live, the advisory styles Soon): an eye that fails the lid rule has NO style it can buy: the pick is null, both live tiles are held back with the reason "
          "gate and the Soon ones are still drawn (available), so the page can show a free preview and the retake state; a passing eye is shown Clean Iris first",
          t_prod["pick"] is None and t_prod["reason"] is None and not row_prod["solo.clean"]["available"] and not row_prod["solo.gold"]["available"]
          and row_prod["solo.clean"]["stage"] == row_prod["solo.gold"]["stage"] == "live" and all(row_prod[i]["available"] and row_prod[i]["stage"] == "preview" for i in ("solo.powder", "solo.splash", "solo.radiance"))
          and C.tile_list(1, PASS_BROWN)["pick"] == "solo.clean" and C.tile_list(1, [{"cls": "own", "gate": GATE_OK}])["pick"] == "solo.clean", (t_prod["pick"], {k: (v["stage"], v["available"]) for k, v in row_prod.items()}))
with patched(public=lambda s: s["solo.powder"].update(stage="live"), built=("singles",)):
    check("engine_for: module, design, looks, clean, gate rules, plates, atlas, canvases, the default plan of one art step, fill and work sizes",
          C.engine_for("solo.splash", 1) == {"module": "singles", "design": "splash", "looks": {}, "clean": 0, "gate_rules": "lid", "plates": ["P-SP-CROWN"],
                                             "atlas": ["drops"], "canvases": ["1:1", "4:5", "9:19.5"], "steps": ["art"], "fill_side": 0, "work_side": 4096}
          and C.engine_for("solo.powder", 1) == {"module": "lumen", "design": "dust", "looks": {}, "clean": 0, "gate_rules": "lid", "plates": [],      # Powder Burst since 2026-10-28
                                                 "atlas": [], "canvases": ["1:1", "4:5", "9:19.5"], "steps": ["art"], "fill_side": 0, "work_side": 4096}
          and C.engine_for("solo.powder", 2) is None and C.engine_for("duo.reflection", 2) is None and C.engine_for("nothing", 1) is None
          and C.engine_for("solo.universe", 1)["looks"]["vortex"] == "lab" and C.engine_for("duo.clean", 2)["clean"] == 1
          and C.gate_policy("solo.universe") == "hard" and C.gate_policy("solo.clean") == "hard" and C.gate_policy("solo.gold") == "hard" and C.gate_policy("solo.powder") == "advisory"
          and C.gate_policy("studio_black") == "none"
          and C.gate_policy("nothing") is None)
check("class_style: the first live style of a class (studio_black, celestial_gold)", C.class_style("black") == "studio_black" and C.class_style("art") == "celestial_gold")
with patched(public=lambda s: [s[i].update(stage="retired") for i in LEGACY]):
    check("class_style with every legacy style retired falls back to the first open or planned one of the class",
          C.class_style("black") == "solo.clean" and C.class_style("art") in R.STYLES)
check("legacy_layouts_table is the old LAYOUTS table and iris reads it (the first layout is the default)",
      C.legacy_layouts_table() == OLD_LAYOUTS and L.LAYOUTS == OLD_LAYOUTS and all(L.layouts_for(n) == OLD_LAYOUTS[n] for n in range(1, 9))
      and L.layouts_for(9) == () and L.multi_layout(2) == "duo" and L.multi_layout(8) == "galaxy" and L.MULTI_MAX == 8 == C.MAX_EYES)
check("the layouts of every legacy style through catalogue.layouts_for are the old table", all(C.layouts_for(i, n) == OLD_LAYOUTS[n] for i in LEGACY for n in range(1, 9)))
check("the bare print is exactly studio_black (the registry gives it no accent colour)", L.BARE_STYLES == {"studio_black"})

# ============================================================================================ 3. legacy compatibility (I3)
section("3. legacy compatibility: the six ids render the same bytes, old specs and requests are read as before")


def synth_iris(side=384, seed=1, hue=0):
    """A deterministic masked iris square: radial colour, angular fibres, a black pupil, black outside the limbus."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:side, 0:side].astype(np.float32)
    cx = cy = (side - 1) / 2
    r = np.hypot(xx - cx, yy - cy) / (side / 2)
    th = np.arctan2(yy - cy, xx - cx)
    fib = 0.5 + 0.5 * np.sin(th * 37 + rng.random() * 6) * np.sin(th * 11 + r * 9)
    noise = rng.random((side, side)).astype(np.float32)
    base = np.stack([0.30 + 0.5 * np.cos(r * 3 + hue), 0.25 + 0.4 * np.cos(r * 4 + hue + 1), 0.15 + 0.5 * r * (1 - r) * 4], axis=-1)
    img = base * (0.55 + 0.45 * fib[..., None]) * (0.85 + 0.15 * noise[..., None])
    img[r > 0.92] = 0
    img[r < 0.22] = 0
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


def b64(im):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92)
    return base64.b64encode(b.getvalue()).decode()


def h(im):
    return hashlib.sha256(np.asarray(im.convert("RGB")).tobytes()).hexdigest()[:20]


GOLDENS = {   # recorded on the base commit 90695da (before the registry) with these pins; the work tree gave the same bytes
    "engine celestial_gold 1 single": "3feb2cecea8c4fba70d7", "engine celestial_gold 2 duo": "a7ef0c15b50c4794d7b9",
    "engine celestial_gold 2 fusion": "965db0e2b87923d9808c", "engine celestial_gold 3 row": "c427eec587f4f70fad30",
    "engine celestial_gold 3 triangle": "1837ceebaef2546cf8c7", "engine celestial_gold 4 grid": "4cedec54527d3d9e60c3",
    "engine celestial_gold 4 row": "9fdd34747be0f73a9ecd", "engine celestial_gold 5 galaxy": "63e7a29e4d99ad50cbf7",
    "engine celestial_gold 8 galaxy": "11a6bb5d8eea663d5113", "engine deep_nebula 1 single": "03909f5fcb4be899697f",
    "engine deep_nebula 2 wallpaper": "08fdef5258b8c876fb05", "engine emerald_aurora 1 single": "8b537ab979f646d6a29e",
    "engine obsidian_smoke 1 single": "63a54731fe4ba79ffaa6", "engine studio_black 1 single": "3c8cde68e1493aaf9f04",
    "engine studio_black 2 duo": "8d60f13b523b652dc766", "engine supernova 1 single": "6280a98356566c03edbc",
    "handler celestial_gold 4 row": "224e76a0a87581765466", "handler celestial_gold 4 row fields": "a3b11c33bd15eee2ea56",
    "handler studio_black 1 None": "97731f4a5210e05efce0", "handler studio_black 1 None fields": "fa6946ee5111c6929c9e",
    "handler supernova 2 fusion": "57b2cedc3279eebb461c", "handler supernova 2 fusion fields": "84091a94180d6ee0d499",
}
IR = [synth_iris(seed=s, hue=s) for s in range(1, 9)]
NEW_REPLY_FIELDS = ("tiles", "pick", "size", "opts", "design_used", "fallback", "plan8", "plan8_core", "engine", "selfcheck", "timing")      # the compose API v3's additive fields (WP10; plan8_core: the review of WP12, the plan8 without the pixel choices)
got = {}
replies = {}
# The goldens were recorded with the watermark's words of before ("SNAPEYES.COM  ·  PREVIEW"); since 2026-10-20 the words are the site's address alone (the owner,
# iris.WATERMARK_TILE), which changes every watermarked pixel and has nothing to do with the registry. So the legacy pictures are drawn here with the words they were
# recorded with: what this check proves (the registry left the legacy pixels alone) stays exactly what it was. The words themselves: v3lang section 4.
_WORDS = dict(L.WATERMARK_TEXT)
L.WATERMARK_TEXT["en"] = ("SNAPEYES.COM  ·  PREVIEW", L.WATERMARK_TEXT["en"][1])
with contextlib.redirect_stdout(io.StringIO()):
    for style in L.STYLES:
        got[f"engine {style} 1 single"] = h(L.compose_multi(IR[:1], style=style, names="Anna", size=256))
    for n, layout in ((2, "duo"), (2, "fusion"), (3, "triangle"), (3, "row"), (4, "grid"), (4, "row"), (5, "galaxy"), (8, "galaxy")):
        got[f"engine celestial_gold {n} {layout}"] = h(L.compose_multi(IR[:n], style="celestial_gold", names="A & B", size=256, layout=layout))
    got["engine studio_black 2 duo"] = h(L.compose_multi(IR[:2], style="studio_black", size=256, layout="duo"))
    got["engine deep_nebula 2 wallpaper"] = h(L.compose_multi(IR[:2], style="deep_nebula", size=256, layout="fusion", fmt="wallpaper"))
    for style, n, layout in (("studio_black", 1, None), ("supernova", 2, "fusion"), ("celestial_gold", 4, "row")):
        body = {"irises": [b64(x) for x in IR[:n]], "style": style, "names": "Anna", "pad": 1.12}
        if layout:
            body["layout"] = layout
        rep = COMPOSE.compose(body)
        replies[(style, n)] = rep
        img = Image.open(io.BytesIO(base64.b64decode(rep["image"]))).convert("RGB")
        got[f"handler {style} {n} {layout}"] = h(img)
        got[f"handler {style} {n} {layout} fields"] = hashlib.sha256(
            json.dumps({k: v for k, v in rep.items() if k not in ("image", "qa", "eyes", *NEW_REPLY_FIELDS)}, sort_keys=True).encode()).hexdigest()[:20]   # "eyes": added by WP3, the NEW_REPLY_FIELDS by WP10 (compose API v3): additive (v3gate and v3compose check them); the old fields stay byte for byte
L.WATERMARK_TEXT.clear()
L.WATERMARK_TEXT.update(_WORDS)
diff = {k: (got.get(k), v) for k, v in GOLDENS.items() if got.get(k) != v}
check("the six legacy ids render the same pixels as before the registry (22 results of the engine and of the compose handler, drawn with the watermark's words they were recorded with)", not diff, diff)
rep = replies[("celestial_gold", 4)]
check("compose reply: styles is the six legacy ids in the old order, layouts the old table for the eye count, the layout as chosen",
      rep["styles"] == LEGACY and rep["layouts"] == ["grid", "row"] and rep["layout"] == "row" and replies[("studio_black", 1)]["layouts"] == ["single"]
      and replies[("supernova", 2)]["layout"] == "fusion" and rep["style"] == "celestial_gold" and rep["count"] == 4)
def _refusal(body):
    try:
        COMPOSE.compose(body)
    except Exception as e:  # noqa
        return e
    return None


with contextlib.redirect_stdout(io.StringIO()):
    e_bad = _refusal({"irises": [b64(IR[0])], "style": "solo.powder", "pad": 1.12})
    r_none = COMPOSE.compose({"irises": [b64(IR[0])], "pad": 1.12})
    e_lay = _refusal({"irises": [b64(IR[0]), b64(IR[1])], "style": "supernova", "layout": "grid", "pad": 1.12})
    e_unk = _refusal({"irises": [b64(IR[0])], "style": "nope", "pad": 1.12})
# WP10 (compose API v3): the old check said that a style that is not previewable falls back to the default style and an unknown layout to the first. The
# specification's contract says 422 style_unavailable for a style a customer may not have (a laboratory id), 400 for an id that is not the registry's and
# 400 for a layout the style does not take; a request with no style at all still gets the default style.
check("compose with a style a customer may not have (a laboratory id) is 422 style_unavailable, an unknown id and a layout the style does not take are 400, no style is the default style",
      getattr(e_bad, "status", None) == 422 and e_bad.body["reason"] == "style_unavailable" and e_bad.body["why"] == "stage"
      and isinstance(e_lay, L.ClientError) and isinstance(e_unk, L.ClientError) and r_none["style"] == "celestial_gold")
check("pay.item_name of the six legacy ids in English and German is the old sentence",
      all(pay.item_name({"eyes": n, "style": i, "lang": lg, "market": "eu"}) == exp
          for i in LEGACY for n in (1, 3) for lg, exp in (
              ("en", f"SnapEyes iris artwork, {n} {'eye' if n == 1 else 'eyes'}, {OLD_NAMES[i]}, 4096 px digital file"),
              ("de", f"SnapEyes-Iris-Kunstwerk, {n} {'Auge' if n == 1 else 'Augen'}, {OLD_NAMES[i]}, digitale Datei 4096 px"))))
check("the Lithuanian and Hungarian sentences carry the same brand name",
      all(OLD_NAMES[i] in pay.item_name({"eyes": 2, "style": i, "lang": lg, "market": "eu" if lg == "lt" else "hu"}) for i in LEGACY for lg in ("lt", "hu")))
SPEC = {"eyes": "2", "style": "supernova", "layout": "fusion", "names": "Anna;Max", "title": "T", "lang": "en", "market": "eu"}


class _Reply:
    status_code = 200

    def json(self):
        return {"id": "cs_test_" + "a" * 20, "url": "https://checkout.stripe.com/c/pay/x"}


def stripe_form_hash(markets=("eu", "lt", "au", "hu")):
    """SHA-256 of the Stripe Checkout Session parameters pay.create_session builds for every legacy style x market x language x 1, 2, 3, 8 eyes
    (the four markets of 90695da by default; 2026-10-28: the US, UK and Croatian markets are pinned apart, so the old pin stays exact)."""
    captured, real = [], pay._stripe
    pay._stripe = lambda method, path, params=None, idem=None, timeout=None: (captured.append(sorted((k, v) for k, v in params)), _Reply())[1]
    out = {}
    lay = {1: "single", 2: "fusion", 3: "triangle", 8: "galaxy"}
    try:
        for market in markets:
            for lang in ("en", "de", "lt", "hu"):
                for style in LEGACY:
                    for n in (1, 2, 3, 8):
                        spec = {"eyes": n, "style": style, "layout": lay[n], "names": "Anna", "title": "T", "lang": pay.lang_for(market, lang), "market": market}
                        pay.create_session("260101-abcd", "k" * 40, spec, pay.price_cents(n, style, market), {"version": "2026-09-30.2", "at": "2026-01-01T00:00:00Z"}, 1900000000)
                        out[f"{market} {lang} {style} {n}"] = captured[-1]
    finally:
        pay._stripe = real
    return len(out), hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()[:24]


check("the Stripe Checkout Session parameters of the six legacy ids (item name, amount, metadata: 384 combinations) are byte equal to those of 90695da",
      # 2026-11-25 (the owner's decisions): the payment methods of the market's country (payment_method_types) and the shorter product description and
      # note above the pay button change these parameters on purpose: the pin is the tree with them (the item names, amounts and metadata are as they were)
      # 2026-11-25 (the owner's decision, the second one of that day): no note above the pay button in English and German, the order button sentence alone in
      # Lithuanian and Hungarian, none on the Australian market (c238293cab69cb344b684993 before)
      stripe_form_hash() == (384, "eaf29d138c928f8e7793acee"), stripe_form_hash())
check("the same parameters for the markets of 2026-10-28 (us, uk, hr: 288 combinations) are byte equal to the pin taken when they were added",
      # 2026-11-25 (the owner's second decision of that day): no note in English and German, the order button sentence alone in Croatian (5d7b975b4a5ba539004f44e4 before)
      stripe_form_hash(("us", "uk", "hr")) == (288, "2f9b6de0056432bc445a94e6") and sorted(MK.MARKETS) == ["au", "eu", "hr", "hu", "lt", "uk", "us"], stripe_form_hash(("us", "uk", "hr")))
ok_specs = [pay.spec_from(dict(SPEC, eyes=str(n), style=i, layout=OLD_LAYOUTS[n][-1]), pay.SELECTABLE) for i in LEGACY for n in range(1, 9)]
check("spec_from: every legacy id, 1 to 8 eyes and each layout is read at checkout exactly as before",
      len(ok_specs) == 48 and all(s["layout"] == OLD_LAYOUTS[s["eyes"]][-1] and s["style"] in LEGACY for s in ok_specs)
      and pay.spec_from(dict(SPEC, layout=""), pay.SELECTABLE)["layout"] == "duo" and pay.spec_from(dict(SPEC, layout=None), pay.SELECTABLE)["layout"] == "duo")


def refused(fn):
    try:
        fn()
    except Exception as e:  # noqa: BLE001
        return type(e).__name__ + ": " + str(e)
    return None


def caught(fn):
    try:
        fn()
    except Exception as e:  # noqa: BLE001
        return e
    return None


# WP12 (spec 2.9): a style the registry knows but that cannot be ordered is a 409 style_unavailable (why stage), not the old 400 that named the six ids; an id the
# registry does not know is still that 400 (the next check)
a409 = caught(lambda: pay.spec_from(dict(SPEC, style="duo.kiss_collision"), pay.SELECTABLE))   # a TWO-eye style (solo.powder with two eyes is why eyes)
check("a v3 id that is not live is refused at checkout as 409 style_unavailable (why stage), the body naming the style and the eye count",
      type(a409).__name__ == "Answer" and a409.status == 409 and a409.body["reason"] == "style_unavailable" and a409.body["why"] == "stage"
      and a409.body["style"] == "duo.kiss_collision" and a409.body["eyes"] == 2, a409)
msg = refused(lambda: pay.spec_from(dict(SPEC, style="nothing"), pay.SELECTABLE))
check("an id the registry does not know is the old 400, with the sentence naming the six ids", msg == "ClientError: Choose one of the styles: " + ", ".join(LEGACY) + ".", msg)
check("an unknown style, one that is not text, and a wrong layout are refused as before",
      all(refused(lambda s=s: pay.spec_from(dict(SPEC, style=s), pay.SELECTABLE)) for s in ("nothing", None, 3, ["supernova"], {}))
      and refused(lambda: pay.spec_from(dict(SPEC, layout="grid"), pay.SELECTABLE)) == "ClientError: 2 eyes can use: duo, fusion.")
with patched(override=lambda i, n: "lab" if i == "supernova" else None):
    check("spec_from refuses a legacy id at checkout only when its stage is not live, and still reads it for a paid order",
          refused(lambda: pay.spec_from(SPEC, pay.SELECTABLE)) is not None and pay.spec_from(SPEC)["style"] == "supernova"
          and pay.spec_from(dict(SPEC, style="deep_nebula"), pay.SELECTABLE)["style"] == "deep_nebula")
with patched(public=lambda s: s["supernova"].update(stage="retired")):
    check("a retired id is read from a paid session and refused for a new checkout",
          pay.spec_from(SPEC)["style"] == "supernova" and refused(lambda: pay.spec_from(SPEC, pay.SELECTABLE)) is not None)
check("a paid order is read for any style of the registry that takes its eye count and for no other",
      pay.spec_from(dict(SPEC, style="solo.powder", eyes="1", layout="single"))["style"] == "solo.powder"
      and refused(lambda: pay.spec_from(dict(SPEC, style="nothing"))) is not None
      and refused(lambda: pay.spec_from(dict(SPEC, style="solo.powder", eyes="2"))) is not None)


def built_for(n):
    """The v3 styles whose engine family is in the repository and that take n eyes (WP5A: the singles for one eye; WP7A: the collision family for two to
    eight eyes; a family that lands later joins by itself)."""
    return {i for i in C.ids() if C.ENGINE[i]["engine"] and C.ENGINE[i]["engine"]["module"] != "legacy" and C.engine_built(C.ENGINE[i]["engine"]["module"]) and C.in_range(i, n)}


check("the catalogue says what can be drawn: the six legacy ids for every eye count, and the styles of a v3 family that is in the repository for the eye counts "
      "they take (the singles for one eye, the collision family for two to eight; a paid order's artwork of such a style is made by the master plan's step runner, "
      "WP6a, test_steps.py)",
      all(set(C.renderable_ids(n)) == set(LEGACY) | built_for(n) and [i for i in C.renderable_ids(n) if C.is_legacy(i)] == LEGACY
          for n in range(1, 9)) and C.renderable_ids(9) == ())

# ============================================================================================ 4. price parity (I2)
section("4. price parity: five rules, every id, 1 to 8 eyes, 4 markets, every experiment ladder")
os.makedirs(TMP, exist_ok=True)
PROBE = os.path.join(TMP, "wp1_probe.mjs")
with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
    f.write(r"""
import { createRequire } from 'node:module'; import { join } from 'node:path'; import { pathToFileURL } from 'node:url'; import { readFileSync } from 'node:fs';
const repo = process.argv[2];
const req = createRequire(join(repo, 'package.json'));
const { runnerImport } = await import(pathToFileURL(req.resolve('vite')).href);
const load = async (p) => (await runnerImport(p, { configFile: false, logLevel: 'silent', root: repo })).module;
const M = await load('./src/shared/markets.ts');
const S = await load('./src/shared/styles.ts');
const P = await import(pathToFileURL(join(repo, 'scripts', 'check_prices.mjs')).href);
const E = await import(pathToFileURL(join(repo, 'scripts', 'check_experiments.mjs')).href);
const reg = (await import(pathToFileURL(join(repo, 'scripts', 'styles_source.mjs')).href)).loadRegistry(repo).styles;
const mk = P.parseMarketsSource(readFileSync(join(repo, 'api/_lib/markets.py'), 'utf8')).markets;
const ex = E.parseExperimentsSource(readFileSync(join(repo, 'api/_lib/experiments.py'), 'utf8')).experiments;
const out = { table: [], ladders: [], styles: {} };
for (const id of Object.keys(reg)) {
  for (const m of Object.keys(mk)) for (let n = 1; n <= 8; n++) out.table.push([id, m, n, M.priceMinor(n, id, m), P.priceRule(mk, m, n, reg[id].price_class), E.ladderRule(mk[m].prices, n, reg[id].price_class)]);
  for (const [key, e] of Object.entries(ex)) for (const [name, v] of Object.entries(e.variants)) for (const [m, l] of Object.entries(v.prices)) for (let n = 1; n <= 8; n++)
    out.ladders.push([id, key, name, m, n, M.priceMinor(n, id, m, l), E.ladderRule(l, n, reg[id].price_class)]);
}
for (const id of Object.keys(reg)) {
  out.styles[id] = { ceil: [0,1,2,3,4,5,6,7,8,9].map((n) => S.ceilingStage(id, n)), layouts: [1,2,3,4,5,6,7,8,9].map((n) => [...S.layoutsFor(id, n)]), cls: S.priceClass(id), black: S.isBlack(id), name: S.styleName(id) };
}
out.styles['nothing'] = { cls: S.priceClass('nothing'), black: S.isBlack('nothing'), name: S.styleName('nothing') };
out.misc = { classBlack: S.classStyle('black'), classArt: S.classStyle('art'), def: S.DEFAULT_STYLE, legacy: [...S.LEGACY_IDS], picker: S.legacyStyles(), landing: S.landingStyles(), names: S.STYLE_NAMES, schema: S.STYLES_SCHEMA, pv: S.PLATES_VERSION };
console.log(JSON.stringify(out));
""")
rc, so, se = run_node([PROBE, REPO])
probe = last_json(so)
check("the node probe loads the site's price rule, the two restatements and styles.ts", probe is not None, (rc, se[-600:], so[-300:]))


def expected(sid, eyes, prices):
    if eyes <= 1:
        return prices["one_eye_studio_black"] if R.STYLES[sid]["price_class"] == "black" else prices["one_eye_art"]
    return prices["two_eyes"] + (eyes - 2) * prices["each_further_eye"]


bad = []
n_checked = 0
for sid in R.STYLES:
    for m in MK.MARKETS:
        for eyes in range(1, 9):
            pr = MK.MARKETS[m]["prices"]
            want = expected(sid, eyes, pr)
            n_checked += 1
            if not (pay.price_cents(eyes, sid, m) == abtest.ladder_price(pr, eyes, sid) == want):
                bad.append((sid, m, eyes, pay.price_cents(eyes, sid, m), abtest.ladder_price(pr, eyes, sid), want))
check("pay.price_cents and abtest.ladder_price equal the rule for every id (33 since the light family, 40 with the ensemble family, 41 with Iris Echo, 42 with Spiral Galaxy, 45 with the three of 2026-11-02) x 4 markets x 1 to 8 eyes"
      " (7 markets since 2026-10-28: us, uk and hr added)", not bad and n_checked == 45 * 7 * 8 == 45 * len(MK.MARKETS) * 8, bad[:3])
lad = []
for key, e in XP.EXPERIMENTS.items():
    for name, v in e["variants"].items():
        for m, l in v["prices"].items():
            for sid in R.STYLES:
                for eyes in range(1, 9):
                    if abtest.ladder_price(l, eyes, sid) != expected(sid, eyes, l):
                        lad.append((key, name, m, sid, eyes))
check("abtest.ladder_price equals the rule on every ladder of every price experiment", not lad and XP.EXPERIMENTS, lad[:3])
if probe:
    tbad = [r for r in probe["table"] if not (r[3] == r[4] == r[5] == expected(r[0], r[2], MK.MARKETS[r[1]]["prices"]) == pay.price_cents(r[2], r[0], r[1]))]
    check("the site's priceMinor, check_prices priceRule and check_experiments ladderRule give the server's price for every id x market x 1 to 8 eyes",
          not tbad and len(probe["table"]) == 45 * 7 * 8, tbad[:3])          # 2026-10-28: 7 markets (us, uk, hr added), it was 4; 2026-10-20: 40 ids (the light family, then the ensemble family), it was 28 x 4 x 8 = 896; 41 with Iris Echo (2026-10-27); 42 with Spiral Galaxy (2026-10-30)
    lbad = [r for r in probe["ladders"] if not (r[5] == r[6] == expected(r[0], r[4], XP.EXPERIMENTS[r[1]]["variants"][r[2]]["prices"][r[3]]))]
    check("the same on every experiment ladder (priceMinor fed the ladder, as the server's answer feeds it)", not lbad and probe["ladders"], lbad[:3])
    sbad = []
    for sid in R.STYLES:
        ts, rw = probe["styles"][sid], real_world()["styles"][sid]          # WP18: the page reads the committed file: compared with the catalogue of the committed files
        if ts["ceil"] != rw["ceil"] or ts["layouts"] != rw["layouts"] or ts["cls"] != rw["cls"] or ts["black"] != rw["black"] or ts["name"] != rw["name"]:
            sbad.append(sid)
    check("src/shared/styles.ts reads the registry as catalogue.py does: ceiling per eye count, layouts, price class, name, for every id",
          not sbad and probe["styles"]["nothing"] == {"cls": "art", "black": False, "name": "nothing"}, sbad[:3])
    ms = probe["misc"]
    check("styles.ts: classStyle, DEFAULT_STYLE, the legacy list in engine order, the landing order by tile_order, the accents, schema and plates version",
          ms["classBlack"] == real_world()["class_black"] and ms["classArt"] == real_world()["class_art"] and ms["def"] == real_world()["default"]
          and ms["legacy"] == LEGACY and [s["id"] for s in ms["landing"]] == ["solo.powder", "solo.universe", "solo.splash", "solo.radiance", "solo.clean", "solo.supernova", "solo.nebula", "solo.sparks", "solo.halo", "solo.aurora", "solo.echo", "solo.galaxy"]      # WP18: the landing lists the live one-eye styles of the v3 engine (eleven since 2026-10-27: Iris Echo in, Celestial Gold back in the laboratory; twelve with Spiral Galaxy since 2026-10-30)
          and [s["id"] for s in ms["picker"]] == LEGACY and ms["picker"][0]["accent"] == [245, 197, 66] and ms["picker"][-1]["accent"] is None
          and all(s["accent"] == list(L.STYLES[s["id"]]["accent"]) for s in ms["picker"][:-1])
          and ms["schema"] == R.STYLES_SCHEMA and ms["pv"] == R.PLATES_VERSION and ms["names"] == C.names(), ms["picker"][:1])

# ============================================================================================ 5. the build check
section("5. scripts/check_styles.mjs: the repository passes, and each refusal is exact")
rc, so, se = run_node(["scripts/check_styles.mjs"])
check("npm run check:styles passes on the repository and prints the registry hash (item 11)", rc == 0 and "styles registry ok: 45 ids" in so, (rc, so, se[-500:]))
mh = re.search(r"registry hash ([0-9a-f]{12})", so)
check("the hash the build prints is the hash the server computes (node and Python make the same canonical text)",
      bool(mh) and mh.group(1) == real_world().get("hash"), (mh and mh.group(1), real_world().get("hash")))
rc, so, se = run_node(["scripts/check_prices.mjs"])
check("the price check passes on the repository (the registry's price classes feed it)", rc == 0 and "price check ok" in so, (so, se[-400:]))
rc, so, se = run_node(["scripts/check_texts.mjs"])
check("the text check passes on the repository (the brand names are in ENGLISH_OK)", rc == 0 and "text check ok" in so, (so, se[-400:]))

BASE = os.path.join(TMP, "base")
PROBLEMS = {}


def copy_repo(dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    for d, ign in (("api", ("__pycache__", "_assets")), ("src", ("assets", "__pycache__")), ("scripts", ("__pycache__", "styles_tests"))):
        shutil.copytree(os.path.join(REPO, d), os.path.join(dst, d), ignore=shutil.ignore_patterns(*ign))
    shutil.copy(os.path.join(REPO, "package.json"), os.path.join(dst, "package.json"))
    shutil.copy(os.path.join(REPO, "index.html"), os.path.join(dst, "index.html"))   # WP12: the text check lints the head of index.html


def sub(case, root, rel, old, new):
    """Replace old by new once in a copy's file; a premise that is not found exactly once fails the case for that reason."""
    path = os.path.join(root, *rel.split("/"))
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    if text.count(old) != 1:
        PROBLEMS.setdefault(case, []).append((rel, text.count(old), old[:80]))
        return
    text = text.replace(old, new)
    if crlf:
        text = text.replace("\n", "\r\n")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def append(root, rel, text):
    with open(os.path.join(root, *rel.split("/")), "a", encoding="utf-8", newline="") as f:
        f.write(text)


def put(root, rel, text):
    os.makedirs(os.path.dirname(os.path.join(root, *rel.split("/"))), exist_ok=True)
    with open(os.path.join(root, *rel.split("/")), "w", encoding="utf-8", newline="") as f:
        f.write(text)


def mutate_literal(root, rel, name, fn):
    path = os.path.join(root, *rel.split("/"))
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    at = text.index(f"\n{name} = {{") + 1
    data = json.loads(text[at + len(name) + 3:])
    fn(data)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text[:at] + f"{name} = " + json.dumps(data, indent=1) + "\n")


def pub(fn):
    return lambda case, root: mutate_literal(root, "api/_lib/styles_registry.py", "STYLES", fn)


def eng(fn):
    return lambda case, root: mutate_literal(root, "api/_lib/styles_engine.py", "ENGINE", fn)


def names(fn):
    return lambda case, root: mutate_literal(root, "api/_lib/layout_names.py", "LAYOUT_NAMES", fn)


def reorder(s):
    first = s.pop("celestial_gold")
    s["celestial_gold"] = first      # moved behind the other legacy ids: the order of the legacy block changes


NEG_BATCH = [   # label, mutation(case, root), a sentence the check must say
    ("an unknown field in an entry", pub(lambda s: s["solo.powder"].update(colour="red")), 'style "solo.powder": its fields must be exactly'),
    ("a missing field in an entry", pub(lambda s: s["solo.powder"].pop("gate")), "missing gate"),
    ("eyes outside 1 to 8", pub(lambda s: s["solo.powder"].update(eyes=[0, 1])), "eyes must be [min, max] inside 1 to 8"),
    ("eyes up to 9", pub(lambda s: s["solo.powder"].update(eyes=[1, 9])), "eyes must be [min, max] inside 1 to 8"),
    ("a layouts key outside the eyes", pub(lambda s: s["solo.powder"]["layouts"].update({"3": ["trio"]})), 'layouts key "3" is not an eye count inside 1 to 1'),
    ("layouts that do not cover the eyes", pub(lambda s: s["solo.powder"]["layouts"].pop("1")), "layouts has nothing for 1 eyes"),
    ("a layout id outside the vocabulary", pub(lambda s: s["solo.powder"]["layouts"].update({"1": ["spiral"]})), 'layouts["1"] must be a list of distinct layout ids'),
    ("a stage that is not one of the five", pub(lambda s: s["solo.powder"].update(stage="ready")), "stage must be one of planned, lab, preview, live, retired"),
    ("stage_by_eyes outside the eyes", pub(lambda s: s["solo.powder"].update(stage_by_eyes={"2": "live"})), 'the range "2" is not inside the eyes 1 to 1'),
    ("stage_by_eyes ranges that overlap", pub(lambda s: s["grp.collision"].update(stage_by_eyes={"3-5": "lab", "5-8": "lab"})), "overlaps another range"),
    ("a planned style that has an engine", pub(lambda s: s["solo.powder"].update(stage="planned")), 'style "solo.powder": a planned style has no engine'),
    ("a live style without an engine", eng(lambda e: e["solo.clean"].update(engine={})), "a style at stage live needs an engine"),
    ("a look above its style", pub(lambda s: s["solo.universe"].update(stage="preview")), 'the look "lens" is at stage live, above its style'),
    ("the legacy module on a v3 style", eng(lambda e: e["solo.powder"]["engine"].update(module="legacy")), "the module legacy belongs to the legacy styles"),
    ("null in the literal (not Python)", pub(lambda s: s["solo.powder"].update(name=None)), "null, true and false are not Python"),
    ("true in the literal (not Python)", pub(lambda s: s["solo.powder"].update(legacy=True)), "null, true and false are not Python"),
    ("a float in the literal", pub(lambda s: s["solo.powder"]["work_side"].update({"1": 2048.5})), "whole numbers only"),
    ("a name that is not ASCII", pub(lambda s: s["solo.powder"].update(name="Powder é")), "ASCII only"),
    ("two ids with one slug", pub(lambda s: s["solo.powder"].update(slug=s["solo.splash"]["slug"])), "is also the slug of"),
    ("a heart in a name", pub(lambda s: s["solo.powder"].update(name="Powder Heart")), 'holds the word "heart"'),
    ("a heart in a slug", pub(lambda s: s["solo.powder"].update(slug="love-powder")), 'holds the word "love"'),
    ("a pet symbol in a slug", pub(lambda s: s["solo.powder"].update(slug="dog-powder")), 'holds the pet symbol word "dog"'),
    ("gate none on a v3 style", pub(lambda s: s["solo.powder"].update(gate="none")), "gate none belongs to the legacy styles only"),
    ("an unknown gate", pub(lambda s: s["solo.powder"].update(gate="soft")), "gate must be one of none, advisory, hard"),
    ("a bad price class", pub(lambda s: s["solo.powder"].update(price_class="gold")), "price_class must be black or art"),
    ("work_side that leaves an eye count out", pub(lambda s: s["grp.collision"].update(work_side={"3": 4096})), "work_side must cover every eye count"),
    ("a work_side of 8192", pub(lambda s: s["solo.powder"].update(work_side={"1": 8192})), "must be a size from 512 to 4096"),
    ("a work_side for the legacy engine", pub(lambda s: s["celestial_gold"].update(work_side={"1": 2048})), "the legacy engine has its own limits"),
    ("two tiles with one tile_order", pub(lambda s: s["solo.splash"].update(tile_order=s["solo.powder"]["tile_order"])), "tile_order 1 is also"),
    ("a reason without its class", pub(lambda s: s["solo.halo"].update(reason={})), "reason must have a key for exactly the classes of pick"),
    ("an accent on a v3 style", pub(lambda s: s["solo.powder"].update(accent=[1, 2, 3])), "accent is for the legacy styles only"),
    ("legacy styles with different layouts",
     pub(lambda s: s["supernova"].update(layouts={"1": ["single"], "2": ["duo"], "3": ["row"], "4": ["row"], "5": ["galaxy"], "6": ["galaxy"], "7": ["galaxy"], "8": ["galaxy"]})),
     "the legacy styles must share one layout table"),
    ("an engine entry for an id the registry does not have", eng(lambda e: e.update({"solo.ghost": copy.deepcopy(e["solo.powder"])})),
     'an entry for "solo.ghost", which api/_lib/styles_registry.py does not have'),
    ("a style without an engine entry", eng(lambda e: e.pop("duo.gold")), 'no entry for the style "duo.gold"'),
    ("a fill_side of 4096", eng(lambda e: e["solo.universe"].update(fill_side=4096)), "fill_side must be 0 or a size up to 1536"),
    ("an unknown rule set", eng(lambda e: e["solo.powder"].update(gate_rules="eyelid")), "gate_rules must be one of lid, fill"),
    ("an unknown DEFAULT_STYLE", lambda c, r: sub(c, r, "api/_lib/styles_registry.py", 'DEFAULT_STYLE = "solo.halo"', 'DEFAULT_STYLE = "solo.ghost"'),
     'DEFAULT_STYLE "solo.ghost" is not a style of the registry'),
    ("a v3 id that is not group.name", lambda c, r: sub(c, r, "api/_lib/styles_registry.py", '"solo.powder": {', '"powder": {'), 'style "powder": a v3 id is "'),
    ("a literal that is not JSON any more", lambda c, r: sub(c, r, "api/_lib/styles_registry.py", '"slug": "powder-burst",', '"slug": "powder-burst"'), "cannot be read as JSON"),
    ("a style id written in a Python file of api/", lambda c, r: append(r, "api/_lib/pay.py", '\nLEAK = "studio_black"\n'),
     'api/_lib/pay.py: writes the style id "studio_black" itself'),
    ("a v3 id written in a TypeScript file of src/", lambda c, r: append(r, "src/try/multi.ts", "\nexport const LEAK = 'solo.powder';\n"),
     'src/try/multi.ts: writes the style id "solo.powder" itself'),
    ("a style id written in a script", lambda c, r: put(r, "scripts/leak.mjs", "export const LEAK = 'deep_nebula';\n"), 'scripts/leak.mjs: writes the style id "deep_nebula" itself'),
    ("the engine table of iris.py in another order than the registry",
     lambda c, r: sub(c, r, "api/_lib/iris.py", '    "celestial_gold": {"bg": "bg_celestial_gold.jpg", "accent": (245, 197, 66), "title": "THE UNIVERSE WITHIN"},\n    "deep_nebula": {"bg": "bg_deep_nebula.jpg", "accent": (129, 140, 248), "title": "DEEP NEBULA"},',
                      '    "deep_nebula": {"bg": "bg_deep_nebula.jpg", "accent": (129, 140, 248), "title": "DEEP NEBULA"},\n    "celestial_gold": {"bg": "bg_celestial_gold.jpg", "accent": (245, 197, 66), "title": "THE UNIVERSE WITHIN"},'),
     "api/_lib/iris.py STYLES has the ids deep_nebula, celestial_gold"),
    ("the registry's legacy block in another order than iris.py", pub(reorder), "api/_lib/iris.py STYLES has the ids celestial_gold, deep_nebula"),
    ("an accent in iris.py that the registry does not have", lambda c, r: sub(c, r, "api/_lib/iris.py", '"accent": (245, 197, 66)', '"accent": (245, 197, 67)'),
     'api/_lib/iris.py STYLES "celestial_gold" accent is [245,197,67]'),
    ("a terms row of the black class that no longer names its style",
     lambda c, r: sub(c, r, "src/legal/docs/terms.ts", "['One eye, Clean Iris', eur(PRICE_CENTS.studioBlack, 'en')]", "['One eye, Pure Black', eur(PRICE_CENTS.studioBlack, 'en')]"),
     'the row "One eye, Pure Black" prices the black class, whose one member is "Clean Iris"'),
    ("a Lithuanian terms row that no longer names it",
     lambda c, r: sub(c, r, "src/legal/docs/terms.lt.ts", "['Viena akis, Clean Iris', eurLt(PRICE_CENTS.studioBlack)]", "['Viena akis, Juodas', eurLt(PRICE_CENTS.studioBlack)]"),
     'terms.lt.ts: the row "Viena akis, Juodas"'),
    # WP12: the terms name the black class's one v3 member (the legacy Studio Black retires at the cutover and is not named): a second v3 style of the class
    ("a second style in the black price class", pub(lambda s: s["solo.powder"].update(price_class="black")),
     "the black price class has 2 styles that are not legacy or planned (solo.clean, solo.powder)"),
    # work package 2: the words for the layouts
    # 2026-11-13: eight languages (Finnish, Estonian, Latvian); the rule names all eight, a missing new one is refused like a missing Croatian one; French is the ninth since 2026-12-31, and Swedish a tenth
    ("a layout word missing in one language", names(lambda n: n["single"].pop("hu")), 'layout "single": it must have a word in exactly en, de, lt, hu, hr, fi, et, lv, fr (it has en, de, lt, hr, fi, et, lv, fr)'),
    ("a layout word missing in Croatian", names(lambda n: n["single"].pop("hr")), 'layout "single": it must have a word in exactly en, de, lt, hu, hr, fi, et, lv, fr (it has en, de, lt, hu, fi, et, lv, fr)'),
    ("a layout word missing in Finnish", names(lambda n: n["single"].pop("fi")), 'layout "single": it must have a word in exactly en, de, lt, hu, hr, fi, et, lv, fr (it has en, de, lt, hu, hr, et, lv, fr)'),
    ("a layout word missing in Estonian", names(lambda n: n["galaxy"].pop("et")), 'layout "galaxy": it must have a word in exactly en, de, lt, hu, hr, fi, et, lv, fr (it has en, de, lt, hu, hr, fi, lv, fr)'),
    ("a layout word missing in Latvian", names(lambda n: n["pair"].pop("lv")), 'layout "pair": it must have a word in exactly en, de, lt, hu, hr, fi, et, lv, fr (it has en, de, lt, hu, hr, fi, et, fr)'),
    ("a layout word missing in French", names(lambda n: n["ring"].pop("fr")), 'layout "ring": it must have a word in exactly en, de, lt, hu, hr, fi, et, lv, fr (it has en, de, lt, hu, hr, fi, et, lv)'),
    ("a layout word in a tenth language", names(lambda n: n["single"].update(sv="Ensam")), 'layout "single": it must have a word in exactly en, de, lt, hu, hr, fi, et, lv, fr (it has en, de, lt, hu, hr, fi, et, lv, fr, sv)'),
    ("an empty layout word", names(lambda n: n["duo"].update(lt="")), 'layout "duo": the lt word must be a short text'),
    ("a layout word with a space at its end", names(lambda n: n["duo"].update(de="Nebeneinander ")), 'layout "duo": the de word must be a short text'),
    ("a layout id that is not lower case", names(lambda n: n.update(Spiral=n["duo"])), 'layout "Spiral": a layout id is lower case letters'),
    ("a layout a style takes that has no words", names(lambda n: n.pop("pair")), 'layouts["2"] must be a list of distinct layout ids'),
    # (2026-11-13: the row has its eight words, so that the one thing wrong with it is that no style takes it; the literal's last word is the Latvian one now)
    ("words for a layout no style takes", names(lambda n: n.update(spiral={"en": "Spiral", "de": "Spirale", "lt": "Spirale", "hu": "Spir\u00e1l", "hr": "Spirala",
                                                                            "fi": "Spiraali", "et": "Spiraal", "lv": "Spirāle", "fr": "Spirale"})),
     'has words for the layout "spiral", which no style of api/_lib/styles_registry.py takes'),
    ("a LAYOUT_NAMES literal that is not JSON any more", lambda c, r: sub(c, r, "api/_lib/layout_names.py", '"fr": "Galaxie"}\n}', '"fr": "Galaxie"},\n}'),
     "the LAYOUT_NAMES literal cannot be read as JSON"),
    ("a second layout table in a Python file", lambda c, r: append(r, "api/_lib/pay.py", '\nWORDS = {"single": "Single", "duo": "Side by side"}\n'),
     "api/_lib/pay.py: a table that names layouts again"),
    ("a second layout table in an order page dictionary", lambda c, r: append(r, "src/order/copy.ts", "\nexport const LAYOUTS_AGAIN = { single: 'Single', galaxy: 'Galaxy' };\n"),
     "src/order/copy.ts: a table that names layouts again"),
    ("a second layout table in a picker dictionary, in Lithuanian",
     lambda c, r: sub(c, r, "src/try/copy.lt.ts", "    retry: 'Bandyti dar kartą',\n", "    retry: 'Bandyti dar kartą',\n    layouts: { single: 'Viena akis', duo: 'Greta' },\n"),
     "src/try/copy.lt.ts: a table that names layouts again"),
]
roots = []
for i, (label, fn, needle) in enumerate(NEG_BATCH):
    root = os.path.join(TMP, f"case_{i:02d}")
    copy_repo(root)
    fn(label, root)
    roots.append(root)
control = os.path.join(TMP, "case_control")        # a price key and an asset name are not style ids
copy_repo(control)
put(control, "api/_lib/zz_probe.py", 'KEYS = ("one_eye_studio_black", "one_eye_art")\nF = "bg_studio_black.jpg"\n')
control2 = os.path.join(TMP, "case_control2")       # layout ids as keys with lower case values (a caption mode, a family) are not words
copy_repo(control2)
put(control2, "api/_lib/zz_probe2.py", 'CAPTION = {"single": "full", "duo": "full", "row": "names", "grid": "names"}\n')
untouched = os.path.join(TMP, "case_untouched")
copy_repo(untouched)
BATCH = os.path.join(TMP, "wp1_batch.mjs")
with open(BATCH, "w", encoding="utf-8", newline="\n") as f:
    f.write(r"""
import { join } from 'node:path'; import { pathToFileURL } from 'node:url';
const repo = process.argv[2];
const { checkStyles } = await import(pathToFileURL(join(repo, 'scripts', 'check_styles.mjs')).href);
const out = {};
for (const root of process.argv.slice(3)) { try { out[root] = await checkStyles(root); } catch (e) { out[root] = ['THROWN: ' + e.message]; } }
console.log(JSON.stringify(out));
""")
rc, so, se = run_node([BATCH, REPO] + roots + [control, control2, untouched])
batch = last_json(so)
check("the batch runner ran every copy of the repository", batch is not None and len(batch) == len(roots) + 3, (rc, se[-500:], so[-300:]))
if batch:
    check("a copy of the repository with nothing changed passes", batch[untouched] == [], batch[untouched])
    check("a price key (one_eye_studio_black) and a file name (bg_studio_black.jpg) are not style ids: the word boundary counts _ as a letter", batch[control] == [], batch[control])
    check("layout ids as keys with lower case values (a caption mode per family) are not a table of layout words", batch[control2] == [], batch[control2])
    for (label, fn, needle), root in zip(NEG_BATCH, roots):
        probs = batch[root]
        check(f"check_styles refuses: {label}", not PROBLEMS.get(label) and any(needle in p for p in probs), (PROBLEMS.get(label), needle, probs[:3]))

# --- the refusals that need the page code (styles.ts, markets.ts, the copy dictionaries): the check with Vite's module runner
LOADRUN = os.path.join(TMP, "wp1_loadcheck.mjs")
with open(LOADRUN, "w", encoding="utf-8", newline="\n") as f:
    f.write(r"""
import { createRequire } from 'node:module'; import { join } from 'node:path'; import { pathToFileURL } from 'node:url';
const [repo, root] = process.argv.slice(2);
const req = createRequire(join(repo, 'package.json'));
const { runnerImport } = await import(pathToFileURL(req.resolve('vite')).href);
const { checkStyles } = await import(pathToFileURL(join(repo, 'scripts', 'check_styles.mjs')).href);
const load = async (p) => (await runnerImport(p, { configFile: false, logLevel: 'silent', root })).module;
console.log(JSON.stringify(await checkStyles(root, load)));
""")


def with_load(label, mutate):
    root = os.path.join(TMP, "load_" + re.sub(r"[^a-z0-9]+", "_", label.lower())[:40])
    copy_repo(root)
    mutate(label, root)
    rc2, so2, se2 = run_node([LOADRUN, REPO, root])
    probs = last_json(so2)
    return probs if probs is not None else [f"NO OUTPUT rc={rc2} {se2[-300:]}"]


probs0 = with_load("untouched", lambda c, r: None)
check("with the page code loaded (styles.ts, markets.ts, the copy dictionaries) an untouched copy passes", probs0 == [], probs0[:4])
# the merge of the new landing: its tiles are keyed by tile id and the table src/landing/tileStyle.ts says which registry style each stands for (check item 15); these are the refusals of
# that item on a real copy of the tree
TILE_ROW = "  duo_kiss: { id: 'duo.kiss_collision', eyes: 2 },\n"


def lower(case, root, name):
    """The style of this registry name back at a preview ceiling in a copy (the state before 2026-10-27, when the label rule last had a shown style it could catch)."""
    import re as _re
    m = _re.search(r'"name": "%s",\n(?:[^\n]*\n)*?\s*"stage": "live",' % _re.escape(name), read("api/_lib/styles_registry.py").replace("\r\n", "\n"))
    sub(case, root, "api/_lib/styles_registry.py", m.group(0), m.group(0).replace('"stage": "live",', '"stage": "preview",'))


for label, mutate, needle in [
    ("a gallery tile without a row of the tile table", lambda c, r: sub(c, r, "src/landing/tileStyle.ts", TILE_ROW, ""),
     'the tile "duo_kiss" of the gallery has no row'),
    ("a tile row that names a style the registry does not have", lambda c, r: sub(c, r, "src/landing/tileStyle.ts", "id: 'duo.kiss_collision'", "id: 'duo.kiss'"),
     'the tile "duo_kiss" names the style "duo.kiss"'),
    ("a tile row with more eyes than its style takes", lambda c, r: sub(c, r, "src/landing/tileStyle.ts", "fam_4: { id: 'grp.collision', eyes: 4 }", "fam_4: { id: 'grp.collision', eyes: 9 }"),
     'the tile "fam_4" shows 9 eyes'),
    ("a one-eye tile whose style is of the other price class", lambda c, r: sub(c, r, "src/landing/tileStyle.ts", "clean: { id: 'solo.clean', eyes: 1 }", "clean: { id: 'solo.powder', eyes: 1 }"),
     'the tile "clean" prints the black one-eye price'),
    ("a row for a tile the gallery does not have", lambda c, r: sub(c, r, "src/landing/tileStyle.ts", TILE_ROW, TILE_ROW + "  duo_ghost: { id: 'duo.clean', eyes: 2 },\n"),
     'the row "duo_ghost" names no tile of the gallery'),
    ("a language whose tile copy lacks a tile", lambda c, r: sub(c, r, "src/landing/copy/hu.json", '"fam_trio": {', '"fam_trio_x": {'),
     'landing.hu.styles.items has no entry for the tile "fam_trio"'),
    ("a number of styles in the landing's own words", lambda c, r: sub(c, r, "src/landing/copy/en.json", '"Free watermarked preview"', '"Free watermarked preview in six styles"'),
     "states a number of styles"),
    # release review H-M2 (check item 16): a picture's label names no style that customers see and cannot buy (the tiles say Soon, a label cannot)
    # (the hero's alt text is the globe poster's since 2026-10-22, the owner's choice of the globe of artworks: the plant goes at its end)
    ("a picture label that names a style nobody can buy yet (the hero's alt text)", lambda c, r: (lower(c, r, "Radiance"), sub(c, r, "src/landing/copy/en.json", 'made from our own eye and example photos"', 'made from our own eye and example photos, in the Radiance style"')),
     'landing.en.hero.globeAlt: the label of a picture names the style "Radiance"'),
    ("a picture label in another language names one too (a German artwork alt text names Kiss Collision)", lambda c, r: (lower(c, r, "Kiss Collision"), sub(c, r, "src/landing/copy/de.json", '"Die restaurierte Iris als Kunstwerk"', '"Die restaurierte Iris als Kunstwerk im Stil Kiss Collision"')),
     'landing.de.reveal.eyes[1].artAlt: the label of a picture names the style "Kiss Collision"'),
    ("the wall's artwork button named after a style that is not live (Family Colours)", lambda c, r: (lower(c, r, "Family Colours"), sub(c, r, "src/landing/copy/lt.json", '"eye": "Viena akis",', '"eye": "Family Colours",')),
     'landing.lt.wall.arts.eye: the label of a picture names the style "Family Colours"'),
    ("a written list of art styles in the pricing row", lambda c, r: sub(c, r, "src/landing/copy/en.json", '"One eye in an art style",\n        "b": "{styles}."', '"One eye in an art style",\n        "b": "Radiance, Powder Burst, Universe."'),
     "landing.en.pricing.rows.art.b must be the token {styles}"),
    ("a written list of pairs in the two-eyes row (the landing's old words)", lambda c, r: sub(c, r, "src/landing/copy/en.json", '"Two eyes",\n        "b": "{styles}."', '"Two eyes",\n        "b": "Infinity, Kiss and more."'),
     "landing.en.pricing.rows.two.b must be the token {styles}"),
    ("a style name written in the black row instead of the registry's", lambda c, r: sub(c, r, "src/landing/copy/en.json", '"b": "The {name} style."', '"b": "The Clean Iris style."'),
     "landing.en.pricing.rows.black.b must hold the token {name}"),
    ("a tile name back in the copy (the registry names the tiles)", lambda c, r: sub(c, r, "src/landing/copy/en.json", '"radiance": {\n        "d":', '"radiance": {\n        "n": "Radiance",\n        "d":'),
     'landing.en.styles.items.radiance has the keys "n", "d"'),
    ("a written number of eyes in the combo title", lambda c, r: sub(c, r, "src/landing/copy/en.json", '"Two to {max} eyes on one artwork"', '"Two to eight eyes on one artwork"'),
     "landing.en.styles.comboTitle must hold the token {max}"),
    ("a count in the FAQ answer that is read while ordering is closed", lambda c, r: sub(c, r, "src/landing/copy/en.json", 'and several eyes can share one artwork. Ask first, and for a child you decide as parent or guardian. You can also make it for someone else and give them the file.",', 'and up to 8 eyes share one artwork. Ask first, and for a child you decide as parent or guardian. You can also make it for someone else and give them the file.",'),
     "landing.en.faq.items.other.a prints a number"),
    ("layouts.ts that reads another LAYOUT_NAMES than the file holds",
     lambda c, r: sub(c, r, "src/shared/layouts.ts", "return JSON.parse(src.slice(at + 'LAYOUT_NAMES = '.length)) as Record<string, LayoutWords>;",
                      "return Object.fromEntries(Object.entries(JSON.parse(src.slice(at + 'LAYOUT_NAMES = '.length))).slice(1)) as Record<string, LayoutWords>;"),
     "src/shared/layouts.ts reads another LAYOUT_NAMES than api/_lib/layout_names.py holds"),
    ("styles.ts that reads another STYLES than the file holds",
     lambda c, r: sub(c, r, "src/shared/styles.ts", "styles: JSON.parse(src.slice(at + 'STYLES = '.length)) as Record<string, StyleDef>,",
                      "styles: Object.fromEntries(Object.entries(JSON.parse(src.slice(at + 'STYLES = '.length))).slice(1)) as Record<string, StyleDef>,"),
     "src/shared/styles.ts reads another STYLES than api/_lib/styles_registry.py holds"),
    ("a site price rule that does not use the price class",
     lambda c, r: sub(c, r, "src/shared/markets.ts", "isBlack(style) ? p.one_eye_studio_black : p.one_eye_art", "style === 'x' ? p.one_eye_studio_black : p.one_eye_art"),
     "priceMinor(1, studio_black, eu) = "),
]:
    probs = with_load(label, mutate)
    check(f"check_styles refuses: {label}", not PROBLEMS.get(label) and any(needle in p for p in probs), (PROBLEMS.get(label), needle, probs[:3]))

# --- the landing's RELEASE GATE (scripts/landing_gate.mjs, run by scripts/check_landing_assets.mjs): the page must never promise what the engine cannot sell. It reads the registry, the tile table and the
# page RENDERED in every state of the catalogue (src/landing/shell/gate.tsx), not a legacy engine table. The I1 merge review (M1) found the first gate comparing the 16 tiles with the legacy engine's six ids,
# so a PRODUCTION build (VERCEL_ENV=production) failed for good; I2 replaced the "can every tile be ordered" question by the honest rule (a tile that cannot be bought says Soon and prints no price, a name is the
# registry's): these run the real scripts on the real tree (the pictures, vercel.json and the registry of this checkout), on synthetic registries and tile tables, and on the real page's markup with deliberate defects.
GATE = os.path.join(TMP, "i1_release_gate.mjs")
with open(GATE, "w", encoding="utf-8", newline="\n") as f:
    f.write(r"""
import { createRequire } from 'node:module'; import { join } from 'node:path'; import { pathToFileURL } from 'node:url';
const repo = process.argv[2];
const req = createRequire(join(repo, 'package.json'));
const { runnerImport } = await import(pathToFileURL(req.resolve('vite')).href);
const G = await import(pathToFileURL(join(repo, 'scripts', 'check_landing_assets.mjs')).href);
const L = await import(pathToFileURL(join(repo, 'scripts', 'landing_gate.mjs')).href);
const S = await import(pathToFileURL(join(repo, 'scripts', 'styles_source.mjs')).href);
const load = async (p) => (await runnerImport(p, { configFile: false, logLevel: 'silent', root: repo })).module;
const assets = await load('./src/landing/assets.ts'), data = await load('./src/landing/assets.data.ts'), tiles = await load('./src/landing/tileStyle.ts');
const clone = (v) => JSON.parse(JSON.stringify(v));
const styles = S.loadRegistry(repo).styles;
const rows = clone(tiles.TILE_STYLE);
const gal = data.GALLERY;
const res = {};
const ids = gal.groups.flatMap((g) => gal[g].map((t) => t.id));
res.ids = ids;
res.real = G.releaseGate(styles, rows, gal);
res.expect = Object.fromEntries(ids.map((id) => [id, S.ceilingOf(styles[rows[id].id], rows[id].eyes)]));
const blockedOf = (st, rw, gl = gal) => G.releaseGate(st, rw, gl).blocked.map((b) => `${b.tile}: ${b.reason}`);
let m = clone(styles); m['duo.kiss_collision'].stage = 'retired'; res.retired = blockedOf(m, rows);
m = clone(styles); m['duo.kiss_collision'].stage = 'planned'; res.planned = blockedOf(m, rows); res.plannedTable = G.releaseGate(m, rows, gal).planned;
m = clone(styles); m['grp.collision'].stage_by_eyes = { '3': 'live', '4': 'planned' }; res.perEye = blockedOf(m, rows); res.perEyeTable = G.releaseGate(m, rows, gal).planned;
let r2 = clone(rows); delete r2.duo_kiss; res.noRow = blockedOf(styles, r2);
r2 = clone(rows); r2.duo_kiss.id = 'duo.nope'; res.noStyle = blockedOf(styles, r2);
r2 = clone(rows); r2.duo_kiss.id = 'constructor'; res.protoStyle = blockedOf(styles, r2);
r2 = clone(rows); r2.fam_4.eyes = 9; res.eyes = blockedOf(styles, r2);
const g2 = clone(gal); g2.one.push({ id: '__proto__' }, { id: 'constructor' }); res.protoTile = blockedOf(styles, rows, g2);
res.empty = G.releaseGate({}, {}, undefined);
res.strict = [{}, { VERCEL_ENV: 'production' }, { VERCEL_ENV: 'preview' }, { LANDING_GATE: 'strict' }, { LANDING_GATE: 'soft' }, { VERCEL_ENV: '' }].map((e) => G.gateIsStrict(e));
res.summary = G.gateSummary(res.real);
// the page rendered in every state of the catalogue, and the promise read from its markup
const rendered = await G.renderLanding(load, repo);
const inputs = G.gateInputs(repo);
res.inputs = inputs.map((i) => i.name);
res.renderedErrors = rendered.errors; res.renderedPictures = rendered.pictures;
res.promiseReal = G.promiseGate(rendered, inputs, styles, rows, gal);
const mut = (fn) => { const c = clone(rendered); fn(c); return G.promiseGate(c, inputs, styles, rows, gal); };
const at = (name) => inputs.findIndex((i) => i.name === name);
const tileOf = (c, name, lang, id) => c.scenarios[at(name)].langs[lang].tiles.find((t) => t.id === id);
res.read = {
  tile: L.readTile('<figure class="lp-tile" data-k="onepowder" data-state="sale"><h3>Powder Burst</h3><span class="lp-price"><span>One eye, <b>€7</b></span></span></figure>'),
  soon: L.readTile('<figure data-state="soon"><h3>Kiss Collision</h3><span class="lp-price"><span class="lp-soon">Soon</span></span></figure>'),
  hero: [L.readHero('<ul><li class="lp-price" inert="" style="opacity:0"><a href="#pricing">x 1</a></li></ul>'), L.readHero('<ul><li class="lp-price"><a href="#pricing">x 1</a></li></ul>'), L.readHero('<ul></ul>')],
  table: L.readTable('<div class="lp-ptable"><div class="lp-prow lp-free" data-reveal="rule"><div><b>Preview</b><small>w</small></div><div class="lp-pv">Free</div></div><div class="lp-prow" data-reveal="rule"><div><b>Two eyes</b><small>A &amp; B.</small></div><div class="lp-pv"><span class="lp-soon">Soon</span></div></div></div>'),
  bar: L.readBar('<div><span id="barText">Soon &amp; so.</span></div>'),
  notice: [L.readNotice('<p class="lp-notice" role="note">N</p><p class="lp-pay-open">P</p>'), L.readNotice('<p>x</p>')],
  steps: L.readSteps('<ol><li><div class="lp-step-body"><span class="lp-num">01</span><h3>A</h3><p>One.</p></div></li><li><div class="lp-step-body"><span class="lp-num">02</span><h3>B</h3><p>Two.</p></div></li></ol>'),
  price: [L.readTilePrice('<figure><b>€7</b></figure>'), L.readTilePrice('<figure><span class="lp-soon">Soon</span></figure>')],
  line: [L.readLine('<p>Intro<span class="lp-gline" data-line="more"> More styles soon.</span></p>'), L.readLine('<p>Intro<span class="lp-gline"> x</span></p>'), L.readLine('<p>Intro</p>')],
  combo: [L.readCombo('<div class="lp-combo"><h3>Two to 4 eyes</h3><p><span>Each adds &amp; 1.</span></p><a>x</a></div>'), L.readCombo('<div class="lp-grid"></div>')],
  faq: L.readFaq('<div><details id="faq-a" class="lp-qa"><summary><span>Q&#x27;s?</span><svg></svg></summary><p>Yes, 4 eyes.</p></details><details id="faq-b"><summary><span>R?</span></summary><p>No.</p></details></div>'),
};
res.defects = {
  priceOnSoonTile: mut((c) => { const t = tileOf(c, 'closed', 'en', 'powder'); t.html = t.html.replace(/<span class="lp-soon">Soon<\/span>/, '<span>One eye, <b>9</b></span>'); }),
  noChip: mut((c) => { const t = tileOf(c, 'closed', 'de', 'duo_kiss'); t.html = t.html.replace(/<span class="lp-soon">[^<]*<\/span>/, ''); }),
  foreignChip: mut((c) => { const t = tileOf(c, 'closed', 'lt', 'duo_kiss'); t.html = t.html.replace(/<span class="lp-soon">[^<]*<\/span>/, '<span class="lp-soon">Soon</span>'); }),
  wrongName: mut((c) => { const t = tileOf(c, 'closed', 'en', 'duo_kiss'); t.html = t.html.replace('<h3>Kiss Collision</h3>', '<h3>Kiss</h3>'); }),
  otherRegistryName: mut((c) => { const t = tileOf(c, 'closed', 'en', 'duo_kiss'); t.html = t.html.replace('<h3>Kiss Collision</h3>', '<h3>Splash</h3>'); }),
  stateAttr: mut((c) => { const t = tileOf(c, 'closed', 'en', 'duo_kiss'); t.html = t.html.replace('data-state="soon"', 'data-state="sale"'); }),
  // 2026-10-22 (the owner: the closed table is the price list, every row priced): the price in a row nothing can be bought for is planted where a row still says Soon, in an
  // open state with one style ticked (no pair can be bought there); the closed table gets its own defect, a row that says Soon instead of its price
  tableRowPrice: mut((c) => { const t = c.scenarios[at('one style ticked')].langs.en; t.table = t.table.replace(/(<small>[^<]*<\/small><\/div><div class="lp-pv">)<span class="lp-soon">Soon<\/span>/, '$1<span>€7</span>'); }),
  closedRowSoon: mut((c) => { const t = c.scenarios[at('closed')].langs.en; t.table = t.table.replace(/(<b>Two eyes<\/b><small>[^<]*<\/small><\/div><div class="lp-pv">)[\s\S]*?(<\/div><\/div>)/, '$1<span class="lp-soon">Soon</span>$2'); }),
  tableNamesSoonStyle: mut((c) => { const t = c.scenarios[at('one style ticked')].langs.en; t.table = t.table.replace('Powder Burst.', 'Powder Burst, Radiance.'); }),
  heroShown: mut((c) => { const t = c.scenarios[at('closed')].langs.en; t.hero = t.hero.replace(' inert=""', ''); }),
  openWhileClosed: mut((c) => { c.scenarios[at('closed, every live ceiling ticked')].open = true; }),
  lineWrong: mut((c) => { const v = c.scenarios[at('one style ticked')].langs.en; v.groups.one = v.groups.one.replace('data-line="more"', 'data-line="soon"'); }),
  lineNoGuard: mut((c) => { const v = c.scenarios[at('closed')].langs.en; v.groups.one = v.groups.one.replace('</p><p class="lp-legend"', '<span class="lp-gline"> More styles soon.</span></p><p class="lp-legend"'); }),
  lineWords: mut((c) => { const v = c.scenarios[at('one style ticked')].langs.en; v.groups.one = v.groups.one.replace(/(data-line="more">)[^<]*/, '$1 Everything is for sale.'); }),
  tilePriceValue: mut((c) => { const t = tileOf(c, 'every live ceiling ticked', 'en', 'clean'); t.html = t.html.replace(/<b>[^<]*<\/b>/, '<b>' + (c.expect.en.price['solo.powder']['1'].text) + '</b>'); }),
  tilePriceValueDe: mut((c) => { const t = tileOf(c, 'every live ceiling ticked', 'de', 'fam_trio'); t.html = t.html.replace(/<b>[^<]*<\/b>/, '<b>' + (c.expect.de.price['grp.collision']['4'].text) + '</b>'); }),
  tableValue: mut((c) => { const v = c.scenarios[at('every live ceiling ticked')].langs.en; const art = c.expect.en.price['solo.powder']['1'].text; v.table = v.table.replace(/(<b>One eye on black<\/b><small>[^<]*<\/small><\/div><div class="lp-pv"><span>)[^<]*/, '$1' + art); }),
  heroValue: mut((c) => { const v = c.scenarios[at('one style ticked')].langs.en; v.hero = v.hero.replace(/Digital file from [^<]*/, 'Digital file from ' + c.expect.en.price['solo.clean']['1'].text); }),
  comboShown: mut((c) => { const v = c.scenarios[at('closed')].langs.en; v.groups.two = v.groups.two.replace(/(<div class="lp-combo"><h3>)[^<]*/, '$1Two to 3 eyes on one artwork'); }),
  comboFurther: mut((c) => { const v = c.scenarios[at('every style live, beyond the ceilings')].langs.en; v.groups.two = v.groups.two.replace(/Each further eye adds [^<]*/, 'Each further eye adds ' + c.expect.en.price['solo.powder']['1'].text + '.'); }),
  faqCount: mut((c) => { const v = c.scenarios[at('one style ticked')].langs.en; v.faq = v.faq.replace('and several eyes can share one artwork.', 'and up to 1 eyes share one artwork.'); }),
  faqOpenWhileClosed: mut((c) => { const v = c.scenarios[at('closed')].langs.en; v.faq = v.faq.replace('When can I order?', 'How do I order?'); }),
  barOpenWhileClosed: mut((c) => { const v = c.scenarios[at('closed')].langs.en; v.top = v.top.replace(/(<span id="barText">)[^<]*/, '$1' + v.words.barOpen); }),
  noticeOpenWhileClosed: mut((c) => { const v = c.scenarios[at('closed')].langs.en; v.pricing = v.pricing.replace(/(<p class="lp-notice"[^>]*>)[^<]*/, '$1' + v.words.noticeOpen); }),
  payLineWhileClosed: mut((c) => { const v = c.scenarios[at('closed')].langs.en; v.pricing += '<p class="lp-pay-open">' + v.words.payOpen + '</p>'; }),
  // the third step's words since 2026-11-11 (plainer words): "Choose a style and get a large file." (open: "Choose a style, pay through Stripe and get a large file.")
  stepsPayWhileClosed: mut((c) => { const v = c.scenarios[at('closed')].langs.en; v.how = v.how.replace('Choose a style and get a large file.', 'Choose a style, pay through Stripe and get a large file.'); }),
  barClosedWhileOpen: mut((c) => { const v = c.scenarios[at('one style ticked')].langs.en; v.top = v.top.replace(/(<span id="barText">)[^<]*/, '$1' + v.words.barSoon); }),
  fewerStates: G.promiseGate({ scenarios: rendered.scenarios.slice(1), pictures: [] }, inputs, styles, rows, gal),
  underSell: mut((c) => { const t = tileOf(c, 'one style ticked', 'en', 'powder'); t.html = t.html.replace(/<span class="lp-price">[\s\S]*?<\/span>/, '<span class="lp-price"><span class="lp-soon">Soon</span></span>').replace('data-state="sale"', 'data-state="soon"'); }),
  pictures: G.promiseGate({ ...rendered, pictures: ['powder in own: boom'] }, inputs, styles, rows, gal).pictures,
};
// the whole check on the real tree, in the three environments a build can have
const run = (env, tl, rd = rendered) => {
  for (const k of ['VERCEL_ENV', 'LANDING_GATE']) delete process.env[k];
  Object.assign(process.env, env);
  const r = G.checkLandingAssets(repo, assets, data, tl, rd);
  return { problems: r.problems, notices: r.notices, blocked: r.gate ? r.gate.blocked.length : null };
};
res.local = run({}, tiles);
res.production = run({ VERCEL_ENV: 'production' }, tiles);
res.strictFlag = run({ LANDING_GATE: 'strict' }, tiles);
const shortRows = clone(rows); delete shortRows.duo_kiss;
const short = { TILE_STYLE: shortRows };
res.productionBroken = run({ VERCEL_ENV: 'production' }, short);
res.previewBroken = run({ VERCEL_ENV: 'preview' }, short);
res.noTiles = run({ VERCEL_ENV: 'production' }, undefined);
res.noRendered = run({ VERCEL_ENV: 'production' }, tiles, null);
const badPics = clone(rendered); badPics.pictures = ['powder in own: no file'];
res.picturesPreview = run({ VERCEL_ENV: 'preview' }, tiles, badPics);
const badRender = clone(rendered); badRender.errors = ['the tile powder (closed, en): boom'];
res.renderError = run({ VERCEL_ENV: 'preview' }, tiles, badRender);
console.log(JSON.stringify(res));
""")
rc, so, se = run_node([GATE, REPO])
gate = last_json(so)
check("the release gate script ran on the real tree", gate is not None, (rc, se[-500:], so[-300:]))
if gate:
    real = gate["real"]
    check("release gate: on the real tree every one of the 30 tiles (Clean Duo left and Infinity Chain came on 2027-01-02: 14, the five of the ensemble family since 2026-10-20, the nine of 2026-10-27, less the five and six eye Family Colours tiles the owner took off that day, Spiral Galaxy's of 2026-10-30 and the three of 2026-11-02) is in exactly one of live, preview, lab and planned by the registry's "
          "ceiling for its style and eyes, and none is blocked",
          real["total"] == 30 and len(gate["ids"]) == 30 and real["blocked"] == []
          and sorted(real["live"] + real["preview"] + real["lab"] + real["planned"]) == sorted(gate["ids"])
          and all(gate["expect"][i] == b for b in ("live", "preview", "lab", "planned") for i in real[b]), real)
    check("release gate: the ceiling is read per count of eyes (the Trio and the larger families are one style, grp.collision): changing the ceiling of four eyes alone to planned moves only the four-eye tile to the planned list, and blocks nothing (the five and six eye tiles left on 2026-10-27)",
          gate["perEye"] == [] and gate["perEyeTable"] == ["fam_4"], (gate["perEye"], gate["perEyeTable"]))
    check("release gate: a retired style blocks its tile (a Soon that can never come true would be a lie)", gate["retired"] == ['duo_kiss: "duo.kiss_collision" is retired: it can never be bought again, so its tile could never say Soon honestly'], gate["retired"])
    check("release gate: a style that is only planned (no engine yet) does NOT block its tile: the tile says Soon like every tile that cannot be bought, and the table lists it as planned",
          gate["planned"] == [] and gate["plannedTable"] == ["duo_kiss"], (gate["planned"], gate["plannedTable"]))
    check("release gate: a tile without a row, a row that names a style the registry does not have, and a row with more eyes than the style takes each block their tile",
          gate["noRow"] == ['duo_kiss: src/landing/tileStyle.ts has no row for it'] and gate["noStyle"] == ['duo_kiss: the registry has no style "duo.nope"']
          and len(gate["eyes"]) == 1 and gate["eyes"][0].startswith('fam_4: "grp.collision" takes 3 to 8 eyes, the tile shows 9'), gate)
    check("release gate: hostile ids (a tile called __proto__ or constructor, a row naming the style constructor) block cleanly and never read the prototype",
          len(gate["protoTile"]) == 2 and all("has no row" in b for b in gate["protoTile"]) and gate["protoStyle"] == ['duo_kiss: the registry has no style "constructor"'], gate)
    check("release gate: no gallery means no tiles (the check turns that into a problem), the summary names the groups (30 tiles with a live ceiling since 2027-01-02), and only a production deploy or LANDING_GATE=strict is strict",
          gate["empty"]["total"] == 0 and gate["strict"] == [False, True, False, True, False, False]
          and "30 with a live ceiling" in gate["summary"] and "0 at preview" in gate["summary"] and "0 in the laboratory" in gate["summary"] and "0 only planned" in gate["summary"] and "0 of something that does not exist" in gate["summary"], (gate["strict"], gate["summary"]))
    check("I2: the gate renders the page in nine states of the catalogue (closed, ordering open with nothing ticked, closed with every live ceiling ticked, one style ticked, every live ceiling ticked, every style live beyond the ceilings, every live ceiling ticked with prints sold, closed with the print switch on, the server not reachable), in four languages, with no render error and every tile picture present",
          gate["inputs"] == ["closed", "ordering open, nothing ticked", "closed, every live ceiling ticked", "one style ticked", "every live ceiling ticked", "every style live, beyond the ceilings", "every live ceiling ticked, prints sold", "closed, the print switch on", "server not reachable"]
          and gate["renderedErrors"] == [] and gate["renderedPictures"] == [], (gate["inputs"], gate["renderedErrors"], gate["renderedPictures"]))
    check("I2: on the real tree the page promises nothing it cannot sell in any state of the catalogue (no broken promise, no under-sell)",
          gate["promiseReal"]["promises"] == [] and gate["promiseReal"]["underSells"] == [] and gate["promiseReal"]["pictures"] == [], gate["promiseReal"])
    check("I2: the readers of the markup: a tile (state, name, chip, price), the hero's held line, the rows of the price table with their notes decoded",
          gate["read"]["tile"] == {"state": "sale", "name": "Powder Burst", "chip": None, "price": True}
          and gate["read"]["soon"] == {"state": "soon", "name": "Kiss Collision", "chip": "Soon", "price": False}
          and gate["read"]["hero"][0]["held"] is True and gate["read"]["hero"][1]["held"] is False and gate["read"]["hero"][2] is None
          and len(gate["read"]["table"]) == 2 and gate["read"]["table"][1] == {"title": "Two eyes", "note": "A & B.", "value": "Soon", "soon": True, "price": False}, gate["read"])
    d = gate["defects"]
    has = lambda lst, *words: any(all(w in p for w in words) for p in lst)  # noqa: E731
    check("I2: a tile of a style that cannot be bought that prints a price is a broken promise (and one without the Soon chip, and one with the chip of another language, and one marked for sale)",
          has(d["priceOnSoonTile"]["promises"], 'the tile "powder"', "cannot be bought", "prints a price")
          and has(d["noChip"]["promises"], 'the tile "duo_kiss"', "does not say Soon")
          and has(d["foreignChip"]["promises"], 'the tile "duo_kiss"', 'says "Soon", not "Netrukus"')
          and has(d["stateAttr"]["promises"], 'the tile "duo_kiss"', 'is marked "sale"'), d)
    check("I2: a name that is not the registry's is refused: the old landing word (Kiss), and the name of another style of the registry (Splash) on the Kiss Collision tile",
          has(d["wrongName"]["promises"], 'is called "Kiss"', '"Kiss Collision"') and has(d["wrongName"]["promises"], 'no style name of the registry')
          and has(d["otherRegistryName"]["promises"], 'is called "Splash"') and not has(d["otherRegistryName"]["promises"], 'no style name of the registry'), d)
    check("I2: the price table: a price in a row nothing can be bought for (ordering open), a row of the closed price list that says Soon (2026-10-22), a row that names a style that cannot be bought, the hero's line shown while nothing can be bought for one eye, the page treating a closed deployment as open, and a group line that does not follow the tiles are broken promises",
          has(d["tableRowPrice"]["promises"], "the price table row", "cannot be bought but prints a price")
          and has(d["closedRowSoon"]["promises"], "the price table row", "says Soon", "the table is the price list")
          and has(d["tableNamesSoonStyle"]["promises"], 'names "Radiance", a style that cannot be bought')
          and has(d["heroShown"]["promises"], "no style can be bought for one eye but the hero says")
          and has(d["openWhileClosed"]["promises"], "the page treats ordering as open but the catalogue says closed")
          and has(d["lineWrong"]["promises"], 'the group "one" adds the line "soon"'), d)
    check("review of I2 (M1): the new readers: the price a tile prints, the group line (a span with no kind has the kind ''), the several-eyes card, the FAQ's questions with their ids",
          gate["read"]["price"] == ["€7", None]
          and gate["read"]["line"][0] == {"kind": "more", "text": "More styles soon."} and gate["read"]["line"][1] == {"kind": "", "text": "x"} and gate["read"]["line"][2] is None
          and gate["read"]["combo"][0] == {"title": "Two to 4 eyes", "body": "Each adds & 1."} and gate["read"]["combo"][1] is None
          and gate["read"]["faq"] == [{"id": "a", "q": "Q's?", "a": "Yes, 4 eyes."}, {"id": "b", "q": "R?", "a": "No."}], gate["read"])
    check("review of I2 (M1): the VALUE of a price is held to the server's rule: a tile of Clean Iris that prints the art price, the Trio that prints the price of four eyes, a row of the table, the hero's line and the "
          "further-eye price of the several-eyes card are broken promises when the amount is wrong, in any language",
          has(d["tilePriceValue"]["promises"], 'the tile "clean"', "prints the price", "the server charges")
          and has(d["tilePriceValueDe"]["promises"], 'the tile "fam_trio"', "(de)")
          and has(d["tableValue"]["promises"], "the price table row", "(black)", "the server charges")
          and has(d["heroValue"]["promises"], "the hero says", "the lowest price among the styles that can be bought for one eye is")
          and has(d["comboFurther"]["promises"], "the several-eyes card", "each further eye adds"), d)
    check("review of I2 (M1): the wiring of the chapter is read from its markup: a group line without its guard (a span where there is no line), a line with other words, a several-eyes card that names a count "
          "while none can be bought, an FAQ answer that prints a count the engine cannot sell and a question in its open wording while ordering is closed are broken promises",
          has(d["lineNoGuard"]["promises"], 'the group "one" adds the line ""')
          and has(d["lineWords"]["promises"], 'the group "one" says', "Everything is for sale.")
          and has(d["comboShown"]["promises"], "the several-eyes card", "says")
          and has(d["faqCount"]["promises"], 'the FAQ answer "other"', "one eye at most can be bought")
          and has(d["faqOpenWhileClosed"]["promises"], 'the FAQ question "order"', "not open"), d)
    check("review of I2 (M1): the other places that say whether ordering is open are read too: the notice bar, the pricing notice, its payment line and the third step in the open wording while ordering is closed (and the "
          "bar in the closed wording while it is open) are broken promises; the readers of the bar, the notice and the steps",
          has(d["barOpenWhileClosed"]["promises"], "the notice bar says", "not open")
          and has(d["noticeOpenWhileClosed"]["promises"], "the pricing notice says", "not open")
          and has(d["payLineWhileClosed"]["promises"], "the pricing block says", "not open")
          and has(d["stepsPayWhileClosed"]["promises"], "the third step says", "not open")
          and has(d["barClosedWhileOpen"]["promises"], "the notice bar says", "ordering is open")
          and gate["read"]["bar"] == "Soon & so." and gate["read"]["notice"] == [{"notice": "N", "pay": "P"}, {"notice": None, "pay": None}]
          and gate["read"]["steps"] == ["One.", "Two."], d)
    check("I2: a page that offers LESS than it can sell is a notice, never a broken promise; a gate given another number of states than it asked for refuses; a picture error comes through",
          d["underSell"]["promises"] == [] and has(d["underSell"]["underSells"], 'the tile "powder"', "can be bought but shows no price")
          and has(d["fewerStates"]["promises"], "the gate rendered no state of the catalogue") and d["pictures"] == ['powder in own: boom'], d)
    check("M1 of the I1 merge review: the whole landing asset check on the real tree is green and silent in a local build, in a PRODUCTION build (VERCEL_ENV=production) and with LANDING_GATE=strict: "
          "the owner's tick in the admin page is not needed for a production build, and a tile that cannot be bought yet (preview, laboratory) says Soon, which is all the gate asks",
          all(gate[k]["problems"] == [] and gate[k]["notices"] == [] and gate[k]["blocked"] == 0 for k in ("local", "production", "strictFlag")), {k: gate[k] for k in ("local", "production", "strictFlag")})
    check("release gate: a tile of something that does not exist is an error in a production build and only a notice in a preview build (a tile with no row stands for no style, so its name is wrong too: two RELEASE GATE lines)",
          len(gate["productionBroken"]["problems"]) == 2 and all("RELEASE GATE" in p and "duo_kiss" in p and "must not go live" in p for p in gate["productionBroken"]["problems"])
          and gate["previewBroken"]["problems"] == [] and len(gate["previewBroken"]["notices"]) == 2 and all("duo_kiss" in n for n in gate["previewBroken"]["notices"]), (gate["productionBroken"], gate["previewBroken"]))
    check("release gate: a caller that gives no tile table, or no rendered page, gets a problem, not a silent pass",
          any("TILE_STYLE not found" in x for x in gate["noTiles"]["problems"]) and any("was not given the rendered page" in x for x in gate["noRendered"]["problems"]), (gate["noTiles"], gate["noRendered"]))
    check("I2: a missing tile picture and a render error are problems in EVERY build (a preview too), not matters of promises",
          any("a tile picture is missing: powder in own: no file" in x for x in gate["picturesPreview"]["problems"]) and any("could not be rendered for the gate" in x for x in gate["renderError"]["problems"]), (gate["picturesPreview"], gate["renderError"]))
    check("the legacy engine table is gone: no ENGINE_STYLE in the landing's data, no engine key in scripts/landing_assets.json, no release_gate in the picture builder, no allow-list entry for assets.data.ts",
          "ENGINE_STYLE" not in read("src/landing/assets.data.ts") and "engine" not in json.loads(read("scripts/landing_assets.json"))
          and "release_gate" not in read("scripts/build_landing_assets.py") and "assets.data.ts" not in "\n".join(l for l in read("scripts/check_styles.mjs").split("\n") if l.startswith("  '")))

# --- the deliberate defects of the gate, run for real in a throw-away copy of the tree (scripts/check_landing_gate_defects.mjs --no-build: the gate alone, with VERCEL_ENV=production). `npm run check:gate` adds the
# real production build of each case (about 15 seconds each: not part of the suite); I2 ran it once, all 13 cases as expected (release_reports/I2-align.md); the review of I2 (M1) added
# 14 cases for the wiring of the page and the value of a price, 27 in all (release_reports/I2-align.md, section 11); 2026-10-22 added the closed price list that says Soon, 28 in all;
# 2026-11-21 (the print offer after the purchase: the landing follows the print switch) added four of the print wiring, 32 in all.
rc, so, se = run_node(["scripts/check_landing_gate_defects.mjs", "--no-build"], timeout=900)
check("I2: the 32 cases of the gate's defect test behave as expected with the gate alone in production mode: the honest page and a tile of a planned style that says Soon pass; each of 11 deliberate defects "
      "(a tile that ignores the catalogue, a tile without the Soon chip, a price row that prices or names what cannot be bought, the closed price list that says Soon, a style that is not in the registry, a name from the copy, a missing picture, a price "
      "while ordering is closed, a wrong group line, a hero price while nothing can be bought) fails; so does each of 15 defects of the wiring of the page (the hero, the FAQ, the group line, the several-eyes card, the price "
      "table's sale, ordering's sale, the notice bar, the pricing notice, the print lines, the steps) and each of 3 of the value of a price (the black tile and row, the Trio); the same defect is only a notice in a preview build",
      rc == 0 and "32 of 32 cases as expected" in so and so.count("\nok ") + (1 if so.startswith("ok ") else 0) == 32, (rc, so[-900:], se[-300:]))

# --- I2: the pictures of the landing's tiles (the final round 2c renders of the landing team) and the pictures of the picker's tiles (public/assets/atelier, made by THIS repository's engine,
# scripts/make_style_tiles.py) show the same designs. The seeds of the particles differ (the seed formula changed with the engine: Powder Burst, Splash, Universe and Radiance differ in their
# grains), so the check is not a pixel match: each landing tile must be nearer to the picker's tile of ITS style than to any other style's, by a margin, on the eye the two share. Celestial Gold is the
# approved variant A in both: its landing tile is within a few levels of the engine's tile (the old design of main, a warm halo, was 29 levels away).
import glob as _glob


def _tile_vec(path, width=192):
    im = Image.open(path).convert("RGB")
    return np.asarray(im.resize((width, round(width * im.size[1] / im.size[0])), Image.LANCZOS), dtype=np.float32)


def _landing_tile(name):
    files = _glob.glob(os.path.join(REPO, "public", "assets", "landing", "art", name + "_900.*.webp"))
    return _tile_vec(files[0]) if len(files) == 1 else None


def _atelier_tile(slug):
    p = os.path.join(REPO, "public", "assets", "atelier", f"style-{slug}-800.webp")
    return _tile_vec(p) if os.path.isfile(p) else None


_SINGLES = [("clean_own", "clean-iris"), ("powder_own", "powder-burst"), ("universe_own", "universe"), ("splash_own", "splash"), ("echo_own", "iris-echo"), ("radiance_own", "radiance")]      # 2026-10-27: Iris Echo in Celestial Gold's place
_PAIRS = [("duo_infinity_by", "collision-infinity"), ("duo_kiss_bb", "kiss-collision"), ("duo_clean_by", "clean-infinity")]
_mad = lambda a, b: float(np.abs(a - b).mean())  # noqa: E731


def _nearest(group):
    land = {l: _landing_tile(l) for l, _ in group}
    eng = {a: _atelier_tile(a) for _, a in group}
    if any(v is None for v in list(land.values()) + list(eng.values())):
        return None
    out = {}
    for l, a in group:
        d = sorted((_mad(land[l], eng[b]), b) for _, b in group)
        own = _mad(land[l], eng[a])
        out[l] = {"own": own, "best": d[0][1], "next": min(v for v, b in d if b != a), "want": a}
    return out


_s, _p = _nearest(_SINGLES), _nearest(_PAIRS)
check("I2: every landing tile of one eye is nearer to the picker's tile of its own style than to any other style's (at least 1.25 times nearer than the next): the two sets show the same six designs",
      _s is not None and all(v["best"] == v["want"] and v["own"] * 1.25 < v["next"] for v in _s.values()), _s)
check("I2: the same for the three pairs (Collision Infinity, Kiss Collision, Clean Infinity): each landing pair is the picker's pair of its style",
      _p is not None and all(v["best"] == v["want"] and v["own"] * 1.25 < v["next"] for v in _p.values()), _p)
# a tile whose style the picker does not show (held in the laboratory) has no picture of the engine to compare with, so its landing picture would be a design the engine does not make. The two tiles of the
# held Universe styles (the pair and the family of six) were exactly that (prototype designs: Universe Duo variant B, the collision engine's filled family), and a Soon chip promises the look it sits on:
# the release review (H-M3) took them off the landing. The gap is PINNED at none, so that a tile without a picture of the engine cannot come back unseen.
import re as _re
_rows = _re.findall(r"^  (\w+): \{ id: '([\w.]+)', eyes: (\d+) \}", read("src/landing/tileStyle.ts"), flags=_re.M)
_slug = {i: d["slug"] for i, d in R.STYLES.items()}
_no_engine_picture = sorted(t for t, sid, _n in _rows if not os.path.isfile(os.path.join(REPO, "public", "assets", "atelier", f"style-{_slug.get(sid, 'none')}-800.webp")))
check("I2: every one of the 30 landing tiles (14, the five of the ensemble family since 2026-10-20, the nine of 2026-10-27, less the five and six eye Family Colours tiles, Spiral Galaxy's of 2026-10-30 and the three of 2026-11-02) has a picture of this repository's engine to be compared with (the picker's tile of its style): "
      "no tile stands for a look the engine does not make (the two held Universe tiles are gone)",
      len(_rows) == 30 and _no_engine_picture == [], (len(_rows), _no_engine_picture))
check("I2: Iris Echo (Celestial Gold's place since 2026-10-27) is the same design in the landing's tile and in the picker's tile: the two are within 8 levels of 255 on the shared eye, and the Clean Iris tile is the same picture (under 2 levels)",
      _s is not None and _s["echo_own"]["own"] < 8.0 and _s["clean_own"]["own"] < 2.0, _s and {k: round(_s[k]["own"], 2) for k in ("echo_own", "clean_own")})

# --- the rules of items 4 and 7 that work package 12's texts meet: built, tested on synthetic files, and enforced on the real tree (WP12_RULES)
RULES = os.path.join(TMP, "wp1_rules.mjs")
with open(RULES, "w", encoding="utf-8", newline="\n") as f:
    f.write(r"""
import { join } from 'node:path'; import { pathToFileURL } from 'node:url'; import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
const repo = process.argv[2];
const M = await import(pathToFileURL(join(repo, 'scripts', 'check_styles.mjs')).href);
const S = await import(pathToFileURL(join(repo, 'scripts', 'styles_source.mjs')).href);
const styles = S.loadRegistry(repo).styles;
const res = { enforced: M.WP12_RULES };
const hit = (s) => M.NUMBER_OF_STYLES.test(s);
res.numberYes = ['six styles', 'All 6 styles', 'in allen sechs Stilen', 'Alle 6 Stile', 'Nemokama peržiūra 6 stiliais', 'Visi 6 stiliai', 'hat stílusban', '6 stílusban', 'in six styles. The watermarked', 'seven styles'].map(hit);
res.numberNo = ['any style', 'in the style you choose', 'Choose a style', 'One eye, any style', 'Two eyes (Couple Duo), jeder Stil', 'iki 8 akiu', 'Sechs Augen auf einem Kunstwerk'].map(hit);
let out = []; M.checkNumberOfStyles([['landing', { en: { a: { b: 'All 6 styles' } } }]], out); res.numberCheck = out;
out = []; M.checkRuntimeTokens({ en: { pricing: { rows: { art: { b: 'Celestial Gold, Deep Nebula' } } } }, de: { pricing: { rows: { art: { b: '{styles}.' }, more: { b: 'Zwei bis acht Augen' } } } } }, out); res.tokens = out;
{
  const mk = (...names) => ({ groups: ['one', 'two', 'family'], one: names.map((id) => ({ id, price: 'art' })), two: [], family: [] });
  const rowsAll = { radiance: { id: 'solo.radiance', eyes: 1 }, powder: { id: 'solo.powder', eyes: 1 } };
  const tiny = Object.fromEntries(Object.entries(styles).filter(([id]) => ['solo.radiance', 'solo.powder', 'solo.elements', 'solo.splash'].includes(id)));
  out = []; M.checkLandingTiles(rowsAll, mk('radiance', 'powder'), tiny, {}, out); res.coverage = out;
  out = []; M.checkLandingTiles({ ...rowsAll, splash: { id: 'solo.splash', eyes: 1 } }, mk('radiance', 'powder', 'splash'), tiny, {}, out); res.coverageFull = out;
}
out = []; M.checkCopyDictionaries([['x', { en: { d: { 'solo.powder': 'a', 'solo.clean': 'a', 'solo.splash': 'a', 'solo.gold': 'a', 'solo.universe': 'a', 'solo.radiance': 'a', 'duo.collision_infinity': 'a', 'duo.clean': 'a', 'duo.kiss_collision': 'a', 'grp.collision': 'a', 'solo.elements': 'x' } } }]], styles, out); res.dictExtra = out;
out = []; M.checkCopyDictionaries([['x', { lt: { d: { 'solo.powder': 'a', 'solo.clean': 'a' } } }]], styles, out); res.dictMissing = out;
const dir = mkdtempSync(join(process.argv[3], 'wp1-terms-')); mkdirSync(join(dir, 'src/legal/docs'), { recursive: true });
writeFileSync(join(dir, 'src/legal/docs/terms.ts'), "const rows = [['One eye, Clean Iris', eur(PRICE_CENTS.studioBlack, 'en')], ['Each further eye', `+${eur(1, 'en')}, up to ${MAX_EYES} eyes on one artwork`], ['x', 'up to 8 eyes']];\n");
out = []; M.checkTerms(dir, styles, out, ['src/legal/docs/terms.ts'], true); res.termsOn = out;
out = []; M.checkTerms(dir, styles, out, ['src/legal/docs/terms.ts'], false); res.termsOff = out;
console.log(JSON.stringify(res));
""")
rc, so, se = run_node([RULES, REPO, TMP])                       # the probe's folder is made inside TMP, which the suite removes at exit
rules = last_json(so)
check("the rules of items 4 and 7 (WP12) are built: the number-of-styles pattern catches six, 6, sechs, 6 stiliais, stilus and spares 'any style'",
      bool(rules) and all(rules["numberYes"]) and not any(rules["numberNo"]) and len(rules["numberCheck"]) == 1 and "states a number of styles" in rules["numberCheck"][0],
      rules or (rc, se[-400:]))
check("... the run-time token rule flags a written list of art styles and a written number of eyes and accepts {styles}; the count-free terms rule flags the printed maximum "
      "(the constant and a digit before eyes) only when enforced; it IS enforced now (WP12_RULES)",
      bool(rules) and len(rules["tokens"]) == 2 and "landing.en.pricing.rows.art.b" in rules["tokens"][0] and "landing.de.pricing.rows.more.b" in rules["tokens"][1]
      and any("prints the maximum number of eyes" in p for p in rules["termsOn"]) and any('prints a number of eyes ("8 eyes")' in p for p in rules["termsOn"])
      and not any("number of eyes" in p for p in rules["termsOff"]) and rules["enforced"] is True, rules or (rc, se[-400:]))
check("check_styles refuses: a copy dictionary keyed by style id with an id that is not shown (the rule of item 4, on a synthetic surface: no page dictionary is keyed by style id since the new landing)",
      bool(rules) and any("x.en.d is a dictionary keyed by style id with" in p for p in rules["dictExtra"]), rules.get("dictExtra") if rules else (rc, se[-400:]))
check("I2: item 15 asks that every style the picker shows has a tile on the landing: a style at preview or live with a place in the picker's order and no tile is refused (Splash here), a laboratory style needs none (Elements), and with the tile the problem is gone",
      bool(rules) and len(rules["coverage"]) == 1 and 'no tile of the gallery stands for "solo.splash"' in rules["coverage"][0] and rules["coverageFull"] == [],
      rules.get("coverage") if rules else (rc, se[-400:]))
check("check_styles refuses: a copy dictionary that lacks a shown id in Lithuanian (item 4, synthetic surface)",
      bool(rules) and any("x.lt.d is a dictionary keyed by style id with" in p for p in rules["dictMissing"]), rules.get("dictMissing") if rules else (rc, se[-400:]))

# ============================================================================================ 6. build-check hazards (IE1) that apply to WP1
section("6. build-check hazards: a decimal price in a test file, a function without samples, a brand name equal in two languages")
PRICE_LEAK = "19" + "." + "97"
root = os.path.join(TMP, "ie1_price")
copy_repo(root)
put(root, "scripts/styles_tests/zz_leak.py", f"PRICE = '{PRICE_LEAK}'\n")
rc, so, se = run_node([os.path.join(root, "scripts", "check_prices.mjs")], cwd=root)
check("IE1: a decimal price in a test file under scripts/ is refused by the price check, with the file and the price",
      rc == 1 and "zz_leak.py: writes the price " + PRICE_LEAK in se, (rc, se[-300:]))
TEXTRUN = os.path.join(TMP, "wp1_textcheck.mjs")
with open(TEXTRUN, "w", encoding="utf-8", newline="\n") as f:
    f.write(r"""
import { createRequire } from 'node:module'; import { join } from 'node:path'; import { pathToFileURL } from 'node:url';
const [repo, root] = process.argv.slice(2);
const req = createRequire(join(repo, 'package.json'));
const { runnerImport } = await import(pathToFileURL(req.resolve('vite')).href);
const { checkTexts } = await import(pathToFileURL(join(repo, 'scripts', 'check_texts.mjs')).href);
const load = async (p) => (await runnerImport(p, { configFile: false, logLevel: 'silent', root })).module;
console.log(JSON.stringify(await checkTexts(load, root)));
""")


def text_probs(root):
    rc2, so2, se2 = run_node([TEXTRUN, REPO, root])
    probs = last_json(so2)
    return probs if probs is not None else [f"NO OUTPUT rc={rc2} {se2[-300:]}"]


def add_entry(root, line):
    """One more key before each `save:` of the five /try dictionaries (English and German in copy.ts, Lithuanian, Hungarian, Croatian). The marker was `namesPlaceholder:`
    until WP11 replaced that one free line by the names form (src/try/Words.tsx); `save:` (result.save) is one key per dictionary as well."""
    # 2026-11-13: and the Finnish, Estonian and Latvian ones (eight dictionaries in seven files)
    for rel in ("src/try/copy.ts", "src/try/copy.lt.ts", "src/try/copy.hu.ts", "src/try/copy.hr.ts", "src/try/copy.fi.ts", "src/try/copy.et.ts", "src/try/copy.lv.ts", "src/try/copy.fr.ts"):      # French since 2026-12-31
        path = os.path.join(root, *rel.split("/"))
        text = open(path, encoding="utf-8", newline="").read()
        text, k = re.subn(r"^(\s*)save: ", lambda m: f"{m.group(1)}{line}\n{m.group(1)}save: ", text, flags=re.M)
        assert k >= 1, rel
        open(path, "w", encoding="utf-8", newline="").write(text)


root = os.path.join(TMP, "ie1_brand_ok")
copy_repo(root)
add_entry(root, "brandProbe: 'Kiss Collision',")
p = text_probs(root)
check("IE1: a brand name that is the same words in English and in Lithuanian or Hungarian passes, now that the names are in ENGLISH_OK", p == [], p[:3])
root = os.path.join(TMP, "ie1_brand_bad")
copy_repo(root)
add_entry(root, "brandProbe: 'Frost Collision',")
p = text_probs(root)
check("IE1: ... and an English name that is not listed is refused word for word, in both languages"
      " - 1113: in each of the six languages that have their own dictionary (lt, hu, hr, fi, et, lv), once each",
      sum("brandProbe" in x and "word for word the English or German text" in x for x in p) >= 2
      and all(sum("brandProbe" in x and f"({lg}): word for word the English or German text" in x for x in p) == 1 for lg in ("lt", "hu", "hr", "fi", "et", "lv", "fr")), p[:8])
root = os.path.join(TMP, "ie1_samples")
copy_repo(root)
add_entry(root, "probeFn: (n: number) => `${n}`,")
p = text_probs(root)
check("IE1: a function of a copy dictionary without a SAMPLES entry is refused",
      any("probeFn: no sample arguments in scripts/check_texts.mjs SAMPLES" in x for x in p), p[:3])

# ============================================================================================ 7. hygiene, import weight
section("7. hygiene: no dash, no secret, Python 3.12 syntax, a light import")
NEW_FILES = ["api/_lib/styles_registry.py", "api/_lib/styles_engine.py", "api/_lib/catalogue.py", "api/_lib/layout_names.py", "src/shared/styles.ts",
             "src/shared/layouts.ts", "scripts/styles_source.mjs",
             "scripts/check_styles.mjs", "scripts/check_styles.d.mts", "scripts/styles_tests/test_registry.py"]
check("the new files hold no en or em dash and no secret-looking value",
      all(not re.search(DASH, read(f)) and not re.search(r"(sk_" + "live|sk_" + "test_|whsec" + "_|re" + "_[A-Za-z0-9]{10})", read(f)) for f in NEW_FILES),
      [f for f in NEW_FILES if re.search(DASH, read(f))])
bad312 = []
for f in ("api/_lib/styles_registry.py", "api/_lib/styles_engine.py", "api/_lib/catalogue.py", "api/_lib/layout_names.py", "api/_lib/iris.py", "api/_lib/pay.py",
          "api/_lib/pay_lt.py", "api/_lib/pay_hu.py", "api/_lib/abtest.py", "api/compose.py", "api/master_compose.py", "scripts/test_flow.py"):
    try:
        ast.parse(read(f), feature_version=(3, 12))
    except SyntaxError as e:
        bad312.append((f, str(e)))
check("every Python file this package touched parses as Python 3.12", not bad312, bad312)
check("catalogue.py starts with the __future__ import (the module rule of the v3 work)",
      re.search(r'"""\r?\nfrom __future__ import annotations\r?\n', read("api/_lib/catalogue.py")) is not None)
times, mods = [], []
for _ in range(3):
    code = ("import time, sys; sys.path.insert(0, sys.argv[1]); t = time.perf_counter(); from _lib import catalogue; print(time.perf_counter() - t); "
            "print(sorted(m for m in sys.modules if m.startswith('_lib.')))")
    r = subprocess.run([sys.executable, "-c", code, API], capture_output=True, text=True, encoding="utf-8")
    lines = r.stdout.strip().splitlines()
    times.append(float(lines[0]))
    mods = json.loads(lines[1].replace("'", '"'))
check("IE2: importing the catalogue takes at most 150 ms and loads only the registry files and the layout words besides itself (no engine, no store, no network module)",
      min(times) <= 0.15 and mods == ["_lib.catalogue", "_lib.layout_names", "_lib.styles_engine", "_lib.styles_registry"], (times, mods))
imports = set(re.findall(r"^(?:import|from) ([\w.]+)", read("api/_lib/catalogue.py"), re.M))
check("the catalogue needs no new dependency: it imports the standard library and the registry files (and the layout words) only",
      imports <= {"__future__", "hashlib", "importlib.util", "json", "."} | {"."}, imports)

# ============================================================================================ 8. WP2: the words for the layouts (I1, I15)
section("8. WP2: the words for the layouts are one table: golden strings in four languages, the readers, the page code")
LN_TEXT = read("api/_lib/layout_names.py")
ln_lit = json.loads(LN_TEXT[LN_TEXT.index("\nLAYOUT_NAMES = {") + len("\nLAYOUT_NAMES = "):])
LANGS4 = ("en", "de", "lt", "hu")
LANGS5 = LANGS4 + ("hr",)   # the languages every layout has a word in since Croatian (2026-10-28); the old words below are the four of before
LANGS8 = LANGS5 + ("fi", "et", "lv", "fr")   # ... and since Finnish, Estonian and Latvian (2026-11-13), and French, the ninth (2026-12-31)
OLD_WORDS = {   # the four tables of the e-mails and the eight dictionaries of the pages, as they stood on 1d58fbf: en, de, lt, hu
    "single": ("Single", "Einzeln", "Viena akis", "Egy szem"),
    "duo": ("Side by side", "Nebeneinander", "Greta", "Egymás mellett"),
    "fusion": ("Fusion", "Fusion", "Susiliejimas", "Összeolvadás"),
    "triangle": ("Triangle", "Dreieck", "Trikampis", "Háromszög"),
    "row": ("In a row", "In einer Reihe", "Vienoje eilėje", "Egy sorban"),
    "grid": ("Grid", "Raster", "Tinklelis", "Rács"),
    "galaxy": ("Galaxy", "Galaxie", "Galaktika", "Galaxis"),
}
SPEC_WORDS = {  # the draft words of the integration specification 5.4 (PRODUCT.md 2.1): en, de, lt, hu
    "trio": ("Triangle", "Dreieck", "Trikampis", "Háromszög"),
    "diag": ("Diagonal", "Diagonale", "Įstrižai", "Átlós"),
    "zigzag": ("Zigzag", "Zickzack", "Zigzagas", "Cikcakk"),
    "cluster": ("Cluster", "Gruppe", "Grupė", "Csoport"),
    "brick": ("Rows", "Reihen", "Eilės", "Sorok"),
    "ring": ("Ring", "Ring", "Žiedas", "Gyűrű"),
    "flower": ("Flower", "Blume", "Gėlė", "Virág"),
    "chain": ("Chain", "Kette", "Grandinė", "Lánc"),
}
taken_ids = {x for d in R.STYLES.values() for lst in d["layouts"].values() for x in lst}
check("layout_names.py: the literal is plain JSON and is what Python imports; UTF-8 words (not ASCII), no en or em dash",
      ln_lit == LN.LAYOUT_NAMES == C.LAYOUT_NAMES and any(ord(ch) > 127 for ch in LN_TEXT) and not re.search(DASH, LN_TEXT))
check("17 layout ids (orbit since 2026-10-20) with exactly the five languages each (Croatian since 2026-10-28), short words with no space at either end; the ids are exactly the layouts the registry's styles take"
      " - 1113: exactly the eight languages each (Finnish, Estonian, Latvian), in the order of the languages, and the catalogue's LAYOUT_LANGS is that order",
      len(ln_lit) == 17 and set(ln_lit) == taken_ids and all(set(v) == set(LANGS8) and all(isinstance(w, str) and w == w.strip() and 0 < len(w) <= 40 for w in v.values()) for v in ln_lit.values())
      and all(tuple(v) == LANGS8 for v in ln_lit.values()) and tuple(C.LAYOUT_LANGS) == LANGS8
      and C.layout_ids() == tuple(ln_lit), (sorted(set(ln_lit) ^ taken_ids), len(ln_lit), [i for i, v in ln_lit.items() if tuple(v) != LANGS8][:4]))
# 2026-11-13: golden strings for the three new languages too, as OLD_WORDS and SPEC_WORDS are for the four: the 17 words of each as they were added (51 strings), so a
# word that is changed, swapped between two layouts or lost is seen here; fi, et, lv per id
NEW_WORDS = {
    "single": ("Yksi silmä", "Üks silm", "Viena acs"),
    "pair": ("Pari", "Paar", "Pāris"),
    "trio": ("Kolmio", "Kolmnurk", "Trīsstūris"),
    "diag": ("Vinottain", "Diagonaalis", "Pa diagonāli"),
    "zigzag": ("Siksak", "Siksak", "Zigzags"),
    "cluster": ("Ryhmä", "Kobar", "Grupa"),
    "ring": ("Rengas", "Rõngas", "Gredzens"),
    "brick": ("Rivit", "Read", "Rindas"),
    "flower": ("Kukka", "Lill", "Zieds"),
    "chain": ("Ketju", "Kett", "Ķēde"),
    "orbit": ("Kiertorata", "Orbiit", "Orbīta"),
    "duo": ("Vierekkäin", "Kõrvuti", "Blakus"),
    "fusion": ("Fuusio", "Sulandus", "Saplūšana"),
    "triangle": ("Kolmio", "Kolmnurk", "Trīsstūris"),
    "row": ("Rivissä", "Reas", "Vienā rindā"),
    "grid": ("Ruudukko", "Ruudustik", "Režģis"),
    "galaxy": ("Galaksi", "Galaktika", "Galaktika"),
}
col = lambda lg: tuple(ln_lit[i].get(lg) for i in ln_lit)
same_en_de = {(a_, b_) for a_ in ln_lit for b_ in ln_lit if a_ < b_ and (ln_lit[a_]["en"] == ln_lit[b_]["en"] or ln_lit[a_]["de"] == ln_lit[b_]["de"])}
check("1113: the Finnish, Estonian and Latvian words of the 17 layouts are the ones they were added with (51 strings), layout_name reads each of them (and each Croatian one) from "
      "the table, the eight columns are eight different columns, and within a new language two layouts share a word only where English or German do (trio and triangle)",
      set(NEW_WORDS) == set(ln_lit) and all(C.layout_name(lg, i) == NEW_WORDS[i][k] for i in NEW_WORDS for k, lg in enumerate(("fi", "et", "lv"))) and len(NEW_WORDS) * 3 == 51
      and all(C.layout_name("hr", i) == ln_lit[i]["hr"] and ln_lit[i]["hr"] for i in ln_lit) and len({col(lg) for lg in LANGS8}) == 9
      and all((a_, b_) in same_en_de for lg in ("fi", "et", "lv") for a_ in ln_lit for b_ in ln_lit if a_ < b_ and ln_lit[a_][lg] == ln_lit[b_][lg]),
      ([(i, lg, C.layout_name(lg, i)) for i in NEW_WORDS for k, lg in enumerate(("fi", "et", "lv")) if C.layout_name(lg, i) != NEW_WORDS[i][k]],
       [(lg, a_, b_) for lg in ("fi", "et", "lv") for a_ in ln_lit for b_ in ln_lit if a_ < b_ and ln_lit[a_][lg] == ln_lit[b_][lg] and (a_, b_) not in same_en_de]))
check("the words of the seven legacy layouts are the ones the e-mails and the pages always printed, 7 ids x 4 languages (28 strings)",
      all(C.layout_name(lg, i) == OLD_WORDS[i][k] for i in OLD_WORDS for k, lg in enumerate(LANGS4)) and len(OLD_WORDS) * 4 == 28,
      [(i, lg, C.layout_name(lg, i)) for i in OLD_WORDS for k, lg in enumerate(LANGS4) if C.layout_name(lg, i) != OLD_WORDS[i][k]])
check("the words of the v3 layouts are the drafts of the specification (trio, diag, zigzag, cluster, brick, ring, flower, chain), and pair has all four",
      all(C.layout_name(lg, i) == SPEC_WORDS[i][k] for i in SPEC_WORDS for k, lg in enumerate(LANGS4))
      and [C.layout_name(lg, "pair") for lg in LANGS4] == ["Pair", "Paar", "Pora", "Pár"])
check("layout_name: any other language reads English; an id with no word (or not text) gives the default, which is '' unless the caller passes one",
      C.layout_name("xx", "duo") == "Side by side" and C.layout_name(None, "grid") == "Grid" and C.layout_name(["de"], "grid") == "Grid"
      and C.layout_name("en", "spiral") == "" and C.layout_name("en", None) == "" and C.layout_name("en", 3) == "" and C.layout_name("en", ["duo"]) == ""
      and C.layout_name("lt", "spiral", "spiral") == "spiral" and C.layout_name("lt", "duo", "spiral") == "Greta")
check("no second table: pay.LAYOUT_NAMES, pay_lt.LAYOUT_NAMES_LT and pay_hu.LAYOUT_NAMES_HU are gone; the registry hash is about engine data, not words",
      not hasattr(pay, "LAYOUT_NAMES") and not hasattr(pay.pay_lt, "LAYOUT_NAMES_LT") and not hasattr(pay_hu, "LAYOUT_NAMES_HU")
      and "Nebeneinander" not in C.canonical())

# --- the e-mails: the confirmation prints the same layout words as before, in four languages (and nothing for one eye or an unknown layout)
PACK_PATH = os.path.join(REPO, "dist", "legal", "order-mail.json")
check("the built legal pack the confirmation mail needs is there (npm run build writes dist/legal/order-mail.json)", os.path.isfile(PACK_PATH), PACK_PATH)
MAIL_PHRASE = {"en": ", layout {w}", "de": ", Anordnung {w}", "lt": ", išdėstymas {w}", "hu": ", elrendezés: {w}"}
if os.path.isfile(PACK_PATH):
    with open(PACK_PATH, encoding="utf-8") as f:
        MPACK = json.load(f)
    consent = {"at": "2026-01-01T00:00:00Z", "text": "I agree."}

    def mail_text(lang, n, layout):
        market = "hu" if lang == "hu" else "eu"
        spec = {"eyes": n, "style": "supernova", "layout": layout, "names": "", "title": "", "lang": lang, "market": market}
        paid = {"spec": spec, "market": market, "paid_at": 1900000000, "amount_total": 5000, "currency": "huf" if market == "hu" else "eur"}
        return pay.confirmation_mail("260101-abcd", paid, "k" * 40, MPACK, consent)[1]

    def artwork_row(lang, n, layout):
        """The artwork row of the confirmation: the line that names the style (the item name, then the layout phrase when there is one)."""
        return next(x for x in mail_text(lang, n, layout).splitlines() if "Supernova" in x)

    bad_mail, n_mail = [], 0
    for layout, n in (("duo", 2), ("fusion", 2), ("triangle", 3), ("row", 3), ("row", 4), ("grid", 4), ("galaxy", 5), ("galaxy", 8)):
        for k, lg in enumerate(LANGS4):
            n_mail += 1
            if not artwork_row(lg, n, layout).endswith(MAIL_PHRASE[lg].format(w=OLD_WORDS[layout][k])):
                bad_mail.append((lg, n, layout))
    check("the confirmation e-mail ends its artwork row with the old layout word in en, de, lt and hu for every legacy layout it can carry (32 mails)",
          not bad_mail and n_mail == 32, bad_mail[:4])
    check("one eye: no layout phrase in the artwork row of any language, as before",
          all(MAIL_PHRASE[lg].split("{w}")[0] not in artwork_row(lg, 1, "single") for lg in LANGS4))
    check("a v3 layout is read by the same table (pair prints Pair, Paar, Pora, Pár) and an unknown layout prints no phrase instead of failing",
          all(artwork_row(lg, 2, "pair").endswith(MAIL_PHRASE[lg].format(w=w)) for lg, w in zip(LANGS4, ("Pair", "Paar", "Pora", "Pár")))
          and all(MAIL_PHRASE[lg].split("{w}")[0] not in artwork_row(lg, 2, "spiral") for lg in LANGS4))

# --- the page code: layoutName, the picker's label, the order page's word, the layouts of the picker, the canvas: through Vite's module runner
PROBE2 = os.path.join(TMP, "wp2_probe.mjs")
with open(PROBE2, "w", encoding="utf-8", newline="\n") as f:
    f.write(r"""
import { createRequire } from 'node:module'; import { join } from 'node:path'; import { pathToFileURL } from 'node:url';
const repo = process.argv[2];
const req = createRequire(join(repo, 'package.json'));
const { runnerImport } = await import(pathToFileURL(req.resolve('vite')).href);
const load = async (p) => (await runnerImport(p, { configFile: false, logLevel: 'silent', root: repo })).module;
const LY = await load('./src/shared/layouts.ts');
const S = await load('./src/shared/styles.ts');
const TC = await load('./src/try/copy.ts');
const OC = await load('./src/order/copy.ts');
const M = await load('./src/try/multi.ts');
const out = { names: LY.LAYOUT_NAMES, ids: LY.LAYOUT_IDS, langs: LY.LAYOUT_LANGS };
const ids = [...LY.LAYOUT_IDS, 'spiral', '__proto__', 'constructor', 'toString'];
out.lookup = {};
for (const lang of ['en', 'de', 'lt', 'hu', 'xx', '']) out.lookup[lang] = ids.map((id) => [LY.layoutName(lang, id), LY.layoutName(lang, id, 'raw:' + id), LY.isLayout(id)]);
out.label = {};
for (const lang of ['en', 'de', 'lt', 'hu']) { TC.setCopyLang(lang); out.label[lang] = [...LY.LAYOUT_IDS, 'spiral'].map((id) => TC.layoutLabel(id)); }
// no dictionary of /try or /order holds a layout table any more: no key "layouts", no object with two layout ids as keys
const hits = [];
const walk = (v, path) => {
  if (!v || typeof v !== 'object') return;
  const keys = Object.keys(v);
  if (keys.includes('layouts') || keys.filter((k) => LY.LAYOUT_IDS.includes(k)).length >= 2) hits.push(path);
  for (const k of keys) walk(v[k], path + '.' + k);
};
for (const [name, dict] of [['try', TC.COPY], ['order', OC.ORDER_COPY]]) for (const [lang, c] of Object.entries(dict)) walk(c, name + '.' + lang);
out.tables = hits;
out.layoutsFor = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => [[...M.layoutsFor(n)], [...S.legacyLayoutsFor(n)]]);
out.eff = [[2, 'fusion'], [2, 'grid'], [2, null], [9, 'x'], [3, 'row'], [4, 'row'], [8, 'galaxy'], [1, 'duo'], [2, 'pair']].map(([n, w]) => M.effectiveLayout(n, w));
out.canvas = [[1, 'single'], [2, 'duo'], [2, 'fusion'], [3, 'row'], [3, 'triangle'], [4, 'row'], [4, 'grid'], [5, 'galaxy'], [8, 'galaxy']].map(([n, l]) => M.canvasSize(n, l));
console.log(JSON.stringify(out));
""")
rc, so, se = run_node([PROBE2, REPO])
p2 = last_json(so)
check("the node probe loads layouts.ts, styles.ts, the /try and /order copy and multi.ts", p2 is not None, (rc, se[-600:], so[-300:]))
if p2:
    check("src/shared/layouts.ts reads the very table the server reads (17 ids x 5 languages), in the file's order"
          " - 1113: 17 ids x 8 languages (136 words) - 1231: x 9 languages (153 words)", p2["names"] == C.LAYOUT_NAMES and p2["ids"] == list(C.layout_ids()) and p2["langs"] == list(LANGS8)
          and sum(len(v) for v in p2["names"].values()) == 153, (p2.get("langs"), sum(len(v) for v in p2["names"].values())))
    ids_ = p2["ids"] + ["spiral", "__proto__", "constructor", "toString"]
    lk_bad = []
    for lg in ("en", "de", "lt", "hu", "xx", ""):
        for j, i in enumerate(ids_):
            word, raw, is_l = p2["lookup"][lg][j]
            want = C.layout_name(lg, i)
            if (word, raw, is_l) != (want, want or ("raw:" + i), i in C.LAYOUT_NAMES):
                lk_bad.append((lg, i, word, raw, is_l))
    check("layoutName(lang, id, fallback) is catalogue.layout_name: the same word for every id and language, English for another language, the fallback (never a prototype member) for no word",
          not lk_bad, lk_bad[:4])
    check("the picker's layoutLabel gives the old word in each of the four languages for the seven legacy layouts, the raw id for an unknown one",
          all(p2["label"][lg][p2["ids"].index(i)] == OLD_WORDS[i][k] for i in OLD_WORDS for k, lg in enumerate(LANGS4))
          and all(p2["label"][lg][-1] == "spiral" for lg in LANGS4))
    check("no dictionary of /try or /order holds a layout table any more (no key layouts, no object with two layout ids as keys)", p2["tables"] == [], p2["tables"][:4])
    check("the picker offers the same layouts as before for 0 to 9 eyes, from the registry's legacy table (multi.ts layoutsFor, styles.ts legacyLayoutsFor, iris.py LAYOUTS)",
          all(a == b == list(OLD_LAYOUTS.get(n, ())) for n, (a, b) in enumerate(p2["layoutsFor"])), p2["layoutsFor"][:3])
    check("effectiveLayout as before: the wanted layout when the count takes it, else the engine's default (or single when the count has none)",
          p2["eff"] == ["fusion", "duo", "duo", "single", "row", "row", "galaxy", "single", "duo"], p2["eff"])
    check("canvasSize as before for the legacy layouts (1024 x 1024, 3:2, 2:1, 21:9, 4:5)",
          p2["canvas"] == [{"w": 1024, "h": 1024}, {"w": 1024, "h": 683}, {"w": 1024, "h": 683}, {"w": 1024, "h": 512}, {"w": 819, "h": 1024},
                           {"w": 1024, "h": 439}, {"w": 819, "h": 1024}, {"w": 819, "h": 1024}, {"w": 819, "h": 1024}], p2["canvas"])
rc, so, se = run_node(["scripts/check_styles.mjs"])
check("the build log line says how many layouts are named in five languages"
      " - 1113: in the eight languages", rc == 0 and "17 layouts named in en, de, lt, hu, hr, fi, et, lv" in so, (rc, so, se[-300:]))

# --- the text check reads the layout words: a dash, an English word in Lithuanian, a German word in Hungarian
for label, case_fn, needle in [
    ("an en dash in an English layout word", lambda r: sub("t", r, "api/_lib/layout_names.py", '"en": "Side by side"', '"en": "Side' + chr(0x2013) + 'by side"'), "layout words.duo (en): an en or em dash"),
    ("an em dash in a German layout word", lambda r: sub("t", r, "api/_lib/layout_names.py", '"de": "Nebeneinander"', '"de": "Neben' + chr(0x2014) + 'einander"'), "layout words.duo (de): an en or em dash"),
    ("an English word in a Lithuanian layout word", lambda r: sub("t", r, "api/_lib/layout_names.py", '"lt": "Tinklelis"', '"lt": "Photo tinklelis"'), 'layout words.grid (lt): untranslated English "Photo"'),
    ("a German word in a Hungarian layout word", lambda r: sub("t", r, "api/_lib/layout_names.py", '"hu": "Rács"', '"hu": "Bitte rács"'), 'layout words.grid (hu): untranslated German "Bitte"'),
    ("a layout with an empty word in one language", lambda r: sub("t", r, "api/_lib/layout_names.py", '"hu": "Csoport"', '"hu": ""'), "layout words: \"cluster\" has no hu word"),
    # 2026-11-13: the same three kinds of slip in the new languages
    ("an English word in a Finnish layout word", lambda r: sub("t", r, "api/_lib/layout_names.py", '"fi": "Ruudukko"', '"fi": "Photo ruudukko"'), 'layout words.grid (fi): untranslated English "Photo"'),
    ("a German word in an Estonian layout word", lambda r: sub("t", r, "api/_lib/layout_names.py", '"et": "Ruudustik"', '"et": "Bitte ruudustik"'), 'layout words.grid (et): untranslated German "Bitte"'),
    ("a layout with an empty word in Latvian", lambda r: sub("t", r, "api/_lib/layout_names.py", '"lv": "Grupa"', '"lv": ""'), "layout words: \"cluster\" has no lv word"),
]:
    root = os.path.join(TMP, "wp2_text_" + re.sub(r"[^a-z0-9]+", "_", label.lower())[:36])
    copy_repo(root)
    case_fn(root)
    probs = text_probs(root)
    check(f"the text check refuses: {label}", not PROBLEMS.get("t") and any(needle in p for p in probs), (PROBLEMS.get("t"), needle, probs[:3]))
    PROBLEMS.pop("t", None)

fails = len([r for r in RESULTS if not r])
print(f"\n{len(RESULTS) - fails} of {len(RESULTS)} passed" + (f"; {fails} FAILED" if fails else ""))
sys.exit(1 if fails else 0)
