# -*- coding: utf-8 -*-
"""styles.costs: what a design costs, in seconds and megabytes, before any pixel is drawn. The planner, the checkout capacity check and the
step runner ask this module whether a step can finish inside the time that is left and fit the memory budget; nothing here draws.

The table is MEASURED, not guessed: quiet-core CPU seconds and peak memory of every design the planning spike rendered, at 1024 px
previews and at 4096 px masters made from real 4096 px eyes (baked by scripts/bake_costs.py from the spike's own tables, never rounded).
A Vercel call is modelled as the spike models it (SPIKE.md section 2.4):

    step_need = F x (cpu(design, eyes) + 0.25 s per eye of JPEG decode + 1.5 s per eye of iris finish + 0.17 s of JPEG encode)
                + 4.5 s cold start + 0.31 s per eye of storage read + 0.8 s of upload, record and link

F is STYLE_SLOW_CPU (api/_lib/cpu_probe.py style_slow_cpu(): the environment, default 1.6, bounded 1.0 to 6.0; measured on the real
instance by the admin action cpu_probe). The cold start is charged to every call although a warm call has no such cost: a warm step is
over-estimated by 4.5 s on purpose. Decode and encode are inside the factor (they are CPU too).

A cost key names a design the way the catalogue does: module.design, with .clean for the clean variant and .universe for a design drawn over
a universe fill (cost_key(engine, bg)). A combination the spike did not measure has no row: cpu() raises NoCost, never a guess, and a
planner treats that as a configuration error (a style the table cannot price is not a style that may be sold).

Where this repo's own port of a family has been measured at the working copy the registry allows and the spike's row is not that run, MEASURED (below
the baked block) holds the measurement and can only raise the planner's figure: the spike's trio ran from a 2048 px copy (the scratch code shrinks every
eye to 2048) while the registry gives the trio 4096 px, and a trio master from 4096 px sources needs 53 percent more than the spike's row says. It applies
only when the caller names the working copy (the plan's work_side): side None is the spike's table as baked, the one the plan's section 10.3 pins.

Memory: peaks are the spike's cold peaks with uncapped 4096 px sources; est_mb() takes the 2048 px working copy row where the registry
caps the layout (pairs, families 4 to 8, chain: catalogue.work_side) and adds the plan's Linux allowance of 15 percent. MEM_BUDGET_MB is
70 percent of FUNCTION_MEM_MB (the project's function memory: 2048 until V4 reads the real setting, env STYLE_FUNCTION_MEM_MB).
"""
from __future__ import annotations

import os

from .. import cpu_probe
from .. import duration

# ----------------------------------------------------------------------------- the model's constants
COLD_START_S = 4.5            # seconds outside the handler on a cold instance (SPIKE 2.1, measured on the live function)
DECODE_S_PER_EYE = 0.25       # JPEG decode of one 4096 px eye
FINISH_S_PER_EYE = 1.5        # the iris finish of one master eye (core.finish_iris, 2026-10-27: not in the measured rows; 2.4 s at the slow factor on a 3000 px grade, measured under load)
ENCODE_S = 0.17               # JPEG q95 4:4:4 encode of the finished artwork
STORAGE_READ_S_PER_EYE = 0.31  # an eye read from private storage (estimate: 20 MB/s down, 0.15 s a call)
UPLOAD_S = 0.8                # the artwork upload, the record and the signed link
PREVIEW_DECODE_S_PER_EYE = 0.1
LINUX_ALLOWANCE = 1.15        # peaks were measured on Windows; the plan adds 15 percent for Linux
TILE_AREA_FLOOR = 0.22        # a 480 px tile costs at least this share of the design time of a 1024 px preview (480 squared over 1024 squared)
TILE_OVERHEAD_S = 0.2         # per tile of a batch: atlas and plate loads, the per-design grade the preparation does not share. Calibrated against
                              # the spike's group figures (SPIKE 3.2: six single tiles 4.9 s local in one call, four pair tiles 1.9, a Trio 1.8)

STYLE_STEP_BUDGET = 40.0      # seconds: the planner cuts a master into steps when one would need more (a larger duration limit raises it)
WORK_BUDGET_S = duration.BUDGET_S      # iris.BUDGET: the one duration constant minus the reply margin (api/_lib/duration.py), 52 s of 60


def _env_float(name, default, lo, hi):
    try:
        v = float(os.environ.get(name, "").strip())
    except ValueError:
        return default
    return min(max(v, lo), hi) if v == v else default


FUNCTION_MEM_MB = int(_env_float("STYLE_FUNCTION_MEM_MB", 2048, 512, 10240))
MEM_BUDGET_FRACTION = 0.70
MEM_BUDGET_MB = int(round(FUNCTION_MEM_MB * MEM_BUDGET_FRACTION))     # 1434 at 2 GB


class NoCost(LookupError):
    """The table has no measured row for this design and eye count."""


# BEGIN BAKED (scripts/bake_costs.py)
# MASTER[key][eyes] = (cold cpu s, warm cpu s, cold peak MB, warm peak MB): a 4096 px master from 4096 px eyes, one thread, quiet core
MASTER = {
    "singles.powder": {1: (12.4, 11.2, 729, 931)},
    "singles.splash": {1: (12.1, 12.3, 801, 952)},
    "singles.elements": {1: (16.4, 15.8, 890, 1041)},
    "singles.radiance": {1: (9.3, 8.4, 900, 986)},
    "singles.gold": {1: (12.4, 12.1, 734, 816)},
    "singles.clean": {1: (6.3, 5.6, 620, 706)},
    "collision.infinity": {2: (8.4, 8.2, 645, 823)},
    "collision.infinity.clean": {2: (9.0, 8.1, 642, 810)},
    "collision.infinity.universe": {2: (8.8, 8.4, 895, 1122)},
    "collision.kiss": {2: (7.2, 6.8, 643, 811)},
    "collision.kiss.universe": {2: (8.0, 7.4, 896, 1121)},
    "collision.trio": {3: (15.4, 14.4, 929, 1228)},
    "collision.trio.universe": {3: (16.0, 16.4, 1263, 1576)},
    "collision.family": {4: (9.9, 9.2, 782, 1129), 5: (15.2, 14.5, 909, 1315), 6: (16.4, 15.8, 988, 1481), 7: (19.1, 18.5, 1258, 1827), 8: (20.2, 19.1, 1330, 1969)},
    "collision.family.universe": {6: (18.0, 16.9, 2015, 2554), 8: (22.1, 20.9, 2603, 3293)},
    "collision.chain": {3: (9.7, 9.2, 712, 992), 4: (10.1, 9.1, 772, 1115), 5: (10.2, 9.2, 716, 1104), 6: (11.1, 10.6, 800, 1257)},
    "universe.echo": {1: (12.1, 11.6, 635, 769), 2: (14.8, 13.8, 649, 861), 3: (22.5, 18.1, 1250, 1254), 4: (16.3, 15.9, 770, 1267), 5: (21.9, 21.0, 1069, 1515), 6: (22.8, 22.6, 1107, 1703)},
    "universe.vortex": {1: (10.2, 9.0, 526, 655)},
    "universe.deepfield": {1: (10.1, 9.4, 595, 735)},
    "universe.starfield": {1: (9.4, 8.2, 525, 697)},
}

# CAPPED[key][eyes] = (cpu s, peak MB) with the working copy of every eye cut to 2048 px: what the pairs, families and chain cost
CAPPED = {
    "collision.family": {6: (16.1, 701), 8: (16.8, 945)},
    "collision.family.universe": {6: (15.7, 759), 8: (19.0, 1012)},
    "collision.infinity": {2: (6.3, 547)},
    "collision.kiss": {2: (5.3, 546)},
    "collision.trio": {3: (11.5, 785)},
    "singles.clean": {1: (3.3, 567)},
    "singles.elements": {1: (14.8, 841)},
    "singles.powder": {1: (9.1, 681)},
    "singles.radiance": {1: (6.5, 852)},
    "universe.deepfield": {1: (8.0, 548)},
    "universe.echo": {1: (9.7, 587), 6: (21.3, 815)},
    "universe.vortex": {1: (8.1, 478)},
}

# PREVIEW[key][eyes] = (cold s, warm s with new eyes, warm s with the same eyes (the design alone), per-eye preparation s, peak MB):
# a 1024 px preview, quiet core
PREVIEW = {
    "singles.powder": {1: (1.72, 1.4, 0.88, 0.52, 236)},
    "singles.splash": {1: (1.16, 0.94, 0.51, 0.43, 182)},
    "singles.elements": {1: (1.51, 1.34, 0.83, 0.51, 188)},
    "singles.radiance": {1: (1.07, 0.89, 0.41, 0.48, 167)},
    "singles.gold": {1: (1.11, 0.95, 0.43, 0.52, 165)},
    "singles.clean": {1: (0.72, 0.58, 0.05, 0.53, 164)},
    "collision.infinity": {2: (1.3, 1.08, 0.33, 0.75, 245)},
    "collision.infinity.clean": {2: (0.98, 0.91, 0.11, 0.8, 175)},
    "collision.infinity.universe": {2: (1.37, 1.15, 0.46, 0.69, 242)},
    "collision.kiss": {2: (1.13, 0.92, 0.22, 0.7, 244)},
    "collision.kiss.universe": {2: (1.29, 1.1, 0.37, 0.73, 244)},
    "collision.trio": {3: (2.05, 1.79, 0.52, 1.27, 267)},
    "collision.trio.universe": {3: (2.48, 2.09, 0.86, 1.23, 302)},
    "collision.family": {4: (1.94, 1.57, 0.48, 1.09, 285), 5: (2.41, 2.12, 0.63, 1.49, 295), 6: (2.66, 2.39, 0.66, 1.73, 310), 7: (3.31, 3.0, 0.81, 2.19, 324), 8: (3.33, 3.03, 0.9, 2.13, 337)},
    "collision.family.universe": {6: (3.08, 2.74, 1.05, 1.69, 382), 8: (4.14, 3.91, 1.66, 2.25, 487)},
    "collision.chain": {3: (1.57, 1.24, 0.3, 0.94, 268), 4: (1.75, 1.42, 0.39, 1.03, 283), 5: (1.8, 1.64, 0.37, 1.27, 299), 6: (2.17, 2.02, 0.43, 1.59, 314)},
    "universe.echo": {1: (2.33, 2.07, 0.9, 1.17, 254), 2: (3.47, 3.21, 0.83, 2.38, 402), 3: (5.08, 4.64, 1.68, 2.96, 418), 4: (5.85, 5.2, 1.28, 3.92, 444), 5: (6.6, 6.32, 1.44, 4.88, 532), 6: (7.37, 7.2, 1.45, 5.75, 612)},
    "universe.vortex": {1: (2.69, 2.11, 0.81, 1.3, 281)},
    "universe.deepfield": {1: (2.22, 1.98, 0.73, 1.25, 280)},
    "universe.starfield": {1: (1.42, 1.24, 0.37, 0.87, 228)},
}
# END BAKED

# ADDED = ((cost key, eyes, MASTER row, PREVIEW row), ...): the designs the planning spike never drew, measured on this repository's own code and put in the
# spike's units through the live Radiance, measured in the same runs (one render per fresh process, Windows, one thread, 2026-10-20, scratch on drive D):
#   MASTER: the 4096 px master as the step runner calls it (the family's preview at 4096 with the self check) from the 4096 px restorations of a blue and a dark
#     brown eye; cold cpu = Radiance's 9.3 s x the largest ratio of the look's wall time to Radiance's on the same eye, warm = cold x 8.4 / 9.3 (Radiance's own
#     ratio); the peaks = Radiance's 900 and 986 MB plus the look's largest increase over Radiance's on the same eye, never under Clean Iris's 620 and 706 (the
#     grade of the 4096 px eye is the floor of every single). Measured: Radiance +819 to +822 MB, 10.9 to 12.4 s; Clean Iris +523 to +527 MB; the five looks
#     +458 to +546 MB and 9.5 to 14.0 s, of which the art step 4.9 to 7.8 s (Radiance 6.2 to 6.3)
#   PREVIEW: the 1024 px preview in a fresh process (cold), on new eyes and on the same eyes (the design alone, median of three), each column scaled by
#     Radiance's (1.07 / 1.26, 0.89 / 1.32, 0.41 / 0.58); the eye's preparation is the same work for every design: Radiance's 0.48 s, and warm new = warm same
#     + 0.48. The peaks of these previews were the same for every design (the eye's 2048 px copy dominates): Radiance's 167 MB, rounded up to 170
# lumen.dust (Powder Burst since 2026-10-28) was measured the same way on 2026-10-28 (Windows, one thread, one fresh process per render, the 4096 px masters made from 4096 px copies
#   of the owner's blue green eye and a dark brown one, Radiance and Supernova beside it in every round, with the iris finish and without): the dust's wall time was 0.79 to 0.87 of
#   Radiance's (8 rounds; one round disturbed by another process, its wall 2 s over its CPU, left out), 10.3 to 11.8 s against 12.4 to 14.3; cold = 9.3 x 0.865 = 8.0 s, raised
#   by the ratio of Supernova's row to Supernova measured beside it (10.5 / 9.8: these runs read 7 percent under the runs of 2026-10-20) to 8.6, warm 8.6 x 8.4 / 9.3; the
#   peak 278 MB under Radiance's on the same eye (622 MB against 901): 900 - 278 and 986 - 278. The previews: the largest of six rounds of each column scaled by Radiance's
#   (1.12 cold, 0.40 the design alone, warm new 0.40 + 0.48), the peak Radiance's (151 to 153 MB against 154): 170
# lumen.sparks (the embers of 2026-10-28) was measured the same way beside Radiance and Powder Burst (4 master rounds on the blue green and the dark brown 4096 px eyes, on a
#   machine loaded by other work, so only the ratios count): its CPU time 0.77 to 0.81 of Radiance's (Powder Burst's 0.81 to 0.87), the peak 624 MB against Radiance's 902 (Powder
#   Burst's 623 to 624); the previews 0.65 to 0.86 of Radiance's for the design alone, the peak 153 to 155 MB. The time of the row stays the old look's (an over-estimate by
#   about a fifth), the memory is Powder Burst's: 900 - 278 and 986 - 278
# lumen.galaxy (Spiral Galaxy, 2026-10-30) was measured the same way (scripts as for Halo and Aurora: one fresh process per render, one thread, Windows, the 4096 px masters with the
#   self check from the 4096 px blue green and dark brown eyes, Radiance and Aurora beside it in each of 3 rounds): CPU 10.5 to 12.8 s against Radiance's 14.3 to 16.3 s (CPU ratio
#   0.67 to 0.81, wall ratio 0.61 to 0.87, the 0.87 a round disturbed by another process: wall 15.6 s over its 12.8 s of CPU), Aurora 11.5 to 12.7 s; the peak 619 to 624 MB
#   against Radiance's 901 and Aurora's 640 to 641. Through Radiance's yardstick the master would be 9.3 x 0.87 = 8.1 s; the row takes the largest CPU measured itself, 12.8 s
#   (warm 12.8 x 8.4 / 9.3), and 630 MB over the largest peak (warm + 86, as the rows above): every figure at or above the measurement. The previews (1024 px, 3 rounds): cold
#   2.3 to 4.4 s (Radiance 2.1 to 2.3), new eyes 2.2 to 2.9 s, the design alone 0.99 to 1.17 s (Radiance 0.48 to 0.56), the preparation (new minus same) up to 1.7 s, the
#   peak 302 to 305 MB (Radiance 190 to 191: the 120000 arm stars): the row is the largest of each, rounded up
# Rows here never replace a baked row (the spike's table is what the plan's section 10.3 pins); bake_costs.py leaves this block alone.
ADDED = (
    ("lumen.stardust", 1, (10.5, 9.5, 627, 713), (1.9, 1.58, 1.10, 0.48, 170)),
    ("lumen.nebula", 1, (9.6, 8.7, 620, 706), (2.1, 1.66, 1.18, 0.48, 170)),
    ("lumen.sparks", 1, (9.7, 8.8, 622, 708), (1.1, 0.96, 0.48, 0.48, 170)),   # embers since 2026-10-28 (below)
    ("lumen.halo", 1, (8.9, 8.0, 670, 756), (0.92, 0.79, 0.31, 0.48, 170)),   # corona since 2026-10-29: measured peak 670 MB (Radiance 901)
    ("lumen.aurora", 1, (9.9, 9.0, 640, 726), (1.4, 1.18, 0.70, 0.48, 170)),   # curtains since 2026-10-29: measured peak 640 MB (Radiance 901)
    ("lumen.echo", 1, (9.9, 9.0, 720, 806), (1.4, 1.18, 0.70, 0.48, 170)),   # Iris Echo (2026-10-27): Aurora's row with 100 MB more for the 1536 grid, until measured
    ("lumen.dust", 1, (8.6, 7.8, 622, 708), (1.12, 0.88, 0.40, 0.48, 170)),   # Powder Burst's dust (2026-10-28), measured as above (below)
    ("lumen.galaxy", 1, (12.8, 11.6, 630, 716), (4.5, 2.9, 1.2, 1.7, 310)),   # Spiral Galaxy (2026-10-30), measured beside Radiance and Aurora (above)
    ("universe.lens", 1, (12.3, 11.8, 640, 775), (2.33, 2.07, 0.9, 1.17, 254)),   # Universe's Lens (2026-11-25), measured beside Echo (below)
)
# universe.lens (the Lens look of Universe, ENGINE_V 14) was measured on 2026-11-25 the master step's way (styles.preview at 4096 px with the self check, one fresh process per
#   render, one thread, Windows) beside Echo on the same eyes: from the 4096 px restoration drv_d01 17.6 s CPU and 635 MB (Echo 17.4 s, 630 MB), from the owner's 1024 px one
#   11.8 s and 573 MB (Echo 12.6 s, 567 MB); the 1024 px previews 3.3 to 4.4 s cold, 1.0 to 1.1 s the design alone, 126 to 182 MB (Echo 4.5 to 6.5 s, 262 to 278 MB). The row is
#   Echo's one-eye row with the largest ratio of the masters (1.01, raised to the tenth) and the largest difference of the peaks (+5 MB, rounded up to +5 and +6); the preview is
#   Echo's (an over-estimate)
for _key, _n, _master, _preview in ADDED:
    if _key not in MASTER:
        MASTER[_key] = {_n: _master}
    if _key not in PREVIEW:
        PREVIEW[_key] = {_n: _preview}
# THE ENSEMBLE FAMILY (api/_lib/styles/ensemble: Clean Duo, Radiance Duo, Family Orbit, Light Circle, Radiance Family; 2026-10-20): not in the spike, so not baked. Measured on this
# repository's port the way the master step makes a master (steps._exec_engine: the eyes from 4K restorations at the registry's 2048 px working copy, the family's preview
# at 4096 px WITH the self check), one fresh process per row, OMP_NUM_THREADS=1, on this machine (its yardstick 0.951 of the spike's core: the seconds are the measured CPU
# seconds divided by 0.951, as MEASURED's are), the peak the resident high-water mark of the process. The registry caps every eye count of the family at 2048 px, so the
# MASTER rows are the same 2048 px figures (cold and warm alike: no warm run was measured); PREVIEW is a 1024 px preview from 1024 px eyes in a fresh process (cold, a second
# preview of new eyes, a third of the same eyes, their difference, the high-water mark). The eye sets: two pairs of 4K restorations, and the first n of eight 4K
# restorations for the families (Radiance Family at 8 eyes the slower of two sets). Measured beside them the same way: Family Colours at 8 eyes 26.5 s and 875 MB
# (its baked capped row says 16.8 s), the pairs of today 8 to 10 s.
# The rows of the five GROUPS (Family Orbit, Light Circle, Radiance Family, Nebula Family, Supernova Family) were measured again on 2026-10-21 after the family
# speed work (baseline.md section 48: the exact splat and ramps, a master's lid map, the cosmos masters' grids from six eyes), ONE process at a time and
# before and after alternating, the fastest of two to six samples of a row: the rows above were taken two processes at a time and read 20 to 55 percent
# high. At the default slow factor every plan of three to eight eyes fits the 52 s budget and the memory budget but Supernova Family at eight eyes
# (54.0 s with the laboratory's dense bursts; the next slowest Supernova Family at seven eyes, 48.5 s).
MASTER.update({
    "ensemble.clean_duo": {2: (7.6, 7.6, 484, 484)},
    "ensemble.radiance_duo": {2: (10.8, 10.8, 609, 609)},
    "ensemble.orbit": {3: (13.1, 13.1, 517, 517), 4: (13.6, 13.6, 516, 516), 5: (17.0, 17.0, 611, 611), 6: (16.5, 16.5, 596, 596), 7: (18.3, 18.3, 631, 631), 8: (21.5, 21.5, 678, 678)},
    "ensemble.light_circle": {3: (8.9, 8.9, 508, 508), 4: (12.6, 12.6, 617, 617), 5: (14.0, 14.0, 608, 608), 6: (15.1, 15.1, 619, 619), 7: (15.4, 15.4, 644, 644), 8: (15.8, 15.8, 665, 665)},
    "ensemble.radiance_family": {3: (9.1, 9.1, 575, 575), 4: (12.2, 12.2, 623, 623), 5: (14.1, 14.1, 668, 668), 6: (19.3, 19.3, 906, 906), 7: (19.2, 19.2, 916, 916), 8: (21.9, 21.9, 965, 965)},
})
CAPPED.update({
    "ensemble.clean_duo": {2: (7.6, 484)},
    "ensemble.radiance_duo": {2: (10.8, 609)},
    "ensemble.orbit": {3: (13.1, 517), 4: (13.6, 516), 5: (17.0, 611), 6: (16.5, 596), 7: (18.3, 631), 8: (21.5, 678)},
    "ensemble.light_circle": {3: (8.9, 508), 4: (12.6, 617), 5: (14.0, 608), 6: (15.1, 619), 7: (15.4, 644), 8: (15.8, 665)},
    "ensemble.radiance_family": {3: (9.1, 575), 4: (12.2, 623), 5: (14.1, 668), 6: (19.3, 906), 7: (19.2, 916), 8: (21.9, 965)},
})
PREVIEW.update({
    "ensemble.clean_duo": {2: (1.39, 1.16, 0.25, 0.91, 101)},
    "ensemble.radiance_duo": {2: (1.63, 1.55, 0.64, 0.91, 138)},
    "ensemble.orbit": {3: (2.28, 2.01, 0.77, 1.24, 117), 4: (1.94, 1.72, 0.73, 0.99, 123), 5: (2.83, 2.62, 0.81, 1.81, 131), 6: (2.96, 2.84, 0.8, 2.03, 134), 7: (3.22, 2.93, 0.8, 2.13, 139), 8: (3.83, 3.9, 1.0, 2.9, 146)},
    "ensemble.light_circle": {3: (1.57, 1.31, 0.17, 1.15, 114), 4: (2.19, 1.98, 0.22, 1.76, 124), 5: (2.24, 2.12, 0.22, 1.9, 131), 6: (2.6, 2.55, 0.26, 2.29, 132), 7: (2.71, 2.45, 0.23, 2.23, 139), 8: (2.99, 3.05, 0.3, 2.75, 141)},
    "ensemble.radiance_family": {3: (1.65, 1.4, 0.46, 0.94, 135), 4: (2.19, 2.01, 0.58, 1.44, 142), 5: (2.48, 2.17, 0.62, 1.55, 149), 6: (3.0, 2.78, 0.84, 1.93, 145), 7: (3.27, 3.04, 0.81, 2.23, 147), 8: (3.7, 3.49, 1.04, 2.45, 155)},
})
# The four cosmos looks of the ensemble family (Nebula Duo and Family, Supernova Duo and Family: the light family's effects round several irises), measured the
# same way (two pair sets, the slower kept; the first n of the eight 4K restorations for the families). The two families' rows are the measurements of
# 2026-10-21 after the family speed work (see above): Nebula Family fits the budget at every eye count, Supernova Family up to seven eyes.
MASTER.update({
    "ensemble.nebula_duo": {2: (20.6, 20.6, 466, 466)},
    "ensemble.nebula_family": {3: (9.8, 9.8, 418, 418), 4: (12.0, 12.0, 468, 468), 5: (14.2, 14.2, 514, 514), 6: (18.8, 18.8, 651, 651), 7: (18.7, 18.7, 667, 667), 8: (21.2, 21.2, 716, 716)},
    "ensemble.supernova_duo": {2: (17.9, 17.9, 476, 476)},
    "ensemble.supernova_family": {3: (12.4, 12.4, 461, 461), 4: (15.1, 15.1, 528, 528), 5: (19.9, 19.9, 591, 591), 6: (22.5, 22.5, 713, 713), 7: (23.7, 23.7, 732, 732), 8: (26.7, 26.7, 785, 785)},
})
CAPPED.update({
    "ensemble.nebula_duo": {2: (20.6, 466)},
    "ensemble.nebula_family": {3: (9.8, 418), 4: (12.0, 468), 5: (14.2, 514), 6: (18.8, 651), 7: (18.7, 667), 8: (21.2, 716)},
    "ensemble.supernova_duo": {2: (17.9, 476)},
    "ensemble.supernova_family": {3: (12.4, 461), 4: (15.1, 528), 5: (19.9, 591), 6: (22.5, 713), 7: (23.7, 732), 8: (26.7, 785)},
})
PREVIEW.update({
    "ensemble.nebula_duo": {2: (5.0, 4.62, 2.73, 1.88, 138)},
    "ensemble.nebula_family": {3: (2.65, 2.3, 1.38, 0.92, 145), 4: (3.4, 3.03, 1.74, 1.29, 153), 5: (3.88, 3.59, 1.95, 1.63, 160), 6: (5.62, 5.39, 3.39, 2.01, 184), 7: (6.24, 5.84, 3.72, 2.11, 190), 8: (7.14, 6.57, 4.24, 2.33, 199)},
    "ensemble.supernova_duo": {2: (4.8, 4.46, 3.26, 1.2, 213)},
    "ensemble.supernova_family": {3: (3.97, 3.52, 2.4, 1.12, 221), 4: (5.05, 4.39, 3.16, 1.22, 238), 5: (6.25, 5.9, 4.16, 1.75, 262), 6: (8.23, 7.51, 5.34, 2.17, 259), 7: (10.02, 9.37, 6.72, 2.65, 274), 8: (9.88, 10.37, 8.09, 2.28, 281)},
})

# Galaxy Duo, Galaxy Family and Powder Family (2026-11-02, ensemble.spiral and ensemble.powder_family): NOT measured on real 4K restorations and not on a quiet machine, so the rows
# are LOCAL RATIOS through the Nebula rows above. One fresh process per render, one thread, Windows, the master step's way (the preview at 4096 px with the self check, eyes at the 2048 px
# working copy made from 4096 px enlargements of own215120, drv_w06, drv_w04, amber14e and their mirrors), Nebula Duo or Nebula Family of the same eye count beside it in each of 2 rounds, on
# a machine loaded by other work: the seconds of a row = the Nebula row x the largest CPU ratio of the two rounds (raised to the tenth), the peak = the Nebula row + the largest difference of
# the peaks. Measured CPU (s) against Nebula's: Galaxy Duo 10.14 to 10.83 (10.55 to 11.28); Galaxy Family at 3 eyes 13.78 to 15.16 (11.64 to 12.03), at 8 eyes 35.0 to 37.16 (25.22 to 26.56);
# Powder Family at 3 eyes 13.17 to 14.31, at 8 eyes 35.39 to 36.34; from five eyes these two draw on the 1:1 canvas (Nebula Family's five on 3:2), hence the 1.5 at five eyes. The peaks: Galaxy Duo
# 366 to 367 MB (Nebula 423), Galaxy Family 405 to 707 MB (413 to 703), Powder Family 437 to 767 MB (413 to 703). PREVIEW: each column the Nebula row x the ratio of that column in one fresh process
# (a 1024 px preview from 1024 px eyes: cold, a second of new eyes, a third of the same eyes, their difference), the peak the Nebula row + the difference. Draw one master of each on production
# before trusting the seconds; every plan fits the budgets at the default slow factor.
MASTER.update({
    "ensemble.galaxy_duo": {2: (19.8, 19.8, 410, 410)},
    "ensemble.galaxy_family": {3: (12.4, 12.4, 410, 410), 4: (15.2, 15.2, 449, 449), 5: (22.1, 22.1, 598, 598), 6: (23.8, 23.8, 617, 617), 7: (26.2, 26.2, 676, 676), 8: (29.7, 29.7, 720, 720)},
    "ensemble.powder_family": {3: (11.7, 11.7, 442, 442), 4: (15.3, 15.3, 512, 512), 5: (21.6, 21.6, 664, 664), 6: (23.5, 23.5, 675, 675), 7: (26.8, 26.8, 734, 734), 8: (29.8, 29.8, 780, 780)},
})
CAPPED.update({
    "ensemble.galaxy_duo": {2: (19.8, 410)},
    "ensemble.galaxy_family": {3: (12.4, 410), 4: (15.2, 449), 5: (22.1, 598), 6: (23.8, 617), 7: (26.2, 676), 8: (29.7, 720)},
    "ensemble.powder_family": {3: (11.7, 442), 4: (15.3, 512), 5: (21.6, 664), 6: (23.5, 675), 7: (26.8, 734), 8: (29.8, 780)},
})
PREVIEW.update({
    "ensemble.galaxy_duo": {2: (4.89, 4.72, 2.35, 2.31, 138)},
    "ensemble.galaxy_family": {3: (2.73, 2.44, 1.17, 1.27, 153), 4: (3.7, 3.46, 1.41, 1.99, 168), 5: (5.1, 5.05, 2.36, 2.64, 191), 6: (5.04, 4.61, 2.63, 1.89, 193), 7: (6.84, 5.77, 2.89, 2.71, 208), 8: (7.59, 6.28, 2.9, 3.34, 216)},
    "ensemble.powder_family": {3: (2.6, 2.24, 0.93, 1.31, 204), 4: (3.87, 3.11, 1.28, 1.78, 232), 5: (4.58, 4.42, 1.76, 2.58, 262), 6: (4.76, 4.14, 2.1, 1.87, 276), 7: (5.95, 5.08, 2.23, 2.63, 290), 8: (6.8, 5.72, 2.33, 3.34, 305)},
})

# MEASURED = ((cost key, eyes, working copy side, cpu s, peak MB), ...): quiet-core seconds in the spike's units and the cold peak of a MASTER as the master step
# runs it (preview at 4096 px with the self check) on real calibration restorations, measured on this repo's port (WP7A review fix, 2026-10-05, Windows, one thread;
# this machine's yardstick was 0.951 of the spike's core, so the seconds are the measured ones divided by 0.951). A tuple, edited by hand with a measurement:
#   collision.trio 4096: 23.5 s of render (two runs 23.5 and 23.6) and 3.1 s of self check = 26.6 s, 992 MB   -> 28.0 s (the spike's row: 15.4 s, 929 MB)
#   collision.trio 2048: 16.1 s of render and 3.2 s of self check = 19.3 s, 778 MB                            -> 20.2 s (the spike's capped row: 11.5 s, 785 MB)
#   the join of collision/flow.py (2027-01-02, this machine with other work beside it, so an upper bound: render and self check divided by 0.951): the pair with powder
#   13.8 + 1.8 s, 566 MB; the plain pair, whose irises are a third larger, 16.4 + 2.8 s, 822 MB; the plain chain of four 15.5 + 2.2 s, 473 MB (three eyes: the same row)
# At the slow factor 1.6 the trio from 4096 px sources needs 52.5 s of the 52 s budget (break-even factor 1.58: the spike's 2.80 was the 2048 px copy's), from a
# 2048 px copy 40.0 s (break-even 2.17). The pairs, the families and the chains were measured too (suites/baseline.md section 13) and are also above their spike rows; they are not
# here until the plan freeze re-bakes the whole table in one reviewed change, because the plan's section 10.3 and three suites pin the spike's figures.
MEASURED = (
    ("collision.trio", 3, 4096, 28.0, 992),
    ("collision.trio", 3, 2048, 20.2, 778),
    ("collision.infinity", 2, 4096, 16.4, 566),
    ("collision.infinity", 2, 2048, 16.4, 566),
    ("collision.infinity.clean", 2, 4096, 20.2, 822),
    ("collision.infinity.clean", 2, 2048, 20.2, 822),
    ("collision.chain.clean", 3, 4096, 18.6, 473),
    ("collision.chain.clean", 3, 2048, 18.6, 473),
    ("collision.chain.clean", 4, 4096, 18.6, 473),
    ("collision.chain.clean", 4, 2048, 18.6, 473),
)

# The plain chain (ENGINE_V 17, 2027-01-02) had no row: the chain with its powder is the upper bound of every one (the same irises, and matter on top).
MASTER["collision.chain.clean"] = dict(MASTER["collision.chain"])
PREVIEW["collision.chain.clean"] = dict(PREVIEW["collision.chain"])


# ----------------------------------------------------------------------------- keys
def cost_key(engine, bg="dark", look=None):
    """The cost key of a design from catalogue.engine_for(...): module.design, .clean for the clean variant, .universe for a design drawn over
    a universe fill (bg = "universe"). A universe look other than the default (vortex, deepfield, starfield: the chip of the tile) has a row of
    its own: pass look. legacy designs have no key (the legacy engine has its own estimate in master_compose)."""
    if not engine or engine.get("module") == "legacy":
        raise NoCost("the legacy engine has no row in this table")
    key = f"{engine['module']}.{look if (look and engine['module'] == 'universe') else engine['design']}"
    if engine.get("clean"):
        key += ".clean"
    if bg == "universe":
        key += ".universe"
    return key


def _row(table, key, n):
    rows = table.get(key)
    if not rows or n not in rows:
        raise NoCost(f"no measured row for {key} with {n} eyes")
    return rows[n]


def known(key, n):
    return key in MASTER and n in MASTER[key]


def measured(key, n, side):
    """The port's own measured row (cpu s, peak MB) for a design at a working copy, or None. Only when the working copy is named: side None is the
    spike's table as baked. A side of 2048 or less is the 2048 px row, any other the 4096 px one (the rule cpu() applies to the capped rows)."""
    if side is None:
        return None
    s = 2048 if side <= 2048 else 4096
    for k, e, sd, c, mb in MEASURED:
        if k == key and e == n and sd == s:
            return c, mb
    return None


def slow_factor():
    return cpu_probe.style_slow_cpu()


# ----------------------------------------------------------------------------- the master
def cpu(key, n, side=None):
    """Quiet-core CPU seconds of the master render alone. side: the working copy of an eye the layout allows (the registry's work_side):
    at 2048 or less the capped row is used where the spike measured one, else the uncapped row (an upper bound); where the port was measured at that
    working copy (MEASURED) the larger of the two. side None is the uncapped spike row as baked."""
    if side and side <= 2048 and key in CAPPED and n in CAPPED[key]:
        base = CAPPED[key][n][0]
    else:
        base = _row(MASTER, key, n)[0]
    m = measured(key, n, side)
    return max(base, m[0]) if m else base


def step_need(design, n, size=4096, factor=None, side=None):
    """Seconds a call needs to make the master (or the step) of n eyes of a design on the real instance: the formula in the module
    docstring. design: a cost key. size is the canvas's long side; the table is for 4096, a smaller canvas is refused rather than guessed
    (previews have preview_need). side: the eye working copy cap the registry gives the layout (None: the spike's uncapped row as baked)."""
    if size < 4096:
        raise NoCost("step_need is for the 4096 px master; use preview_need for a preview")
    F = slow_factor() if factor is None else float(factor)
    c = cpu(design, n, side)
    return F * (c + (DECODE_S_PER_EYE + FINISH_S_PER_EYE) * n + ENCODE_S) + COLD_START_S + STORAGE_READ_S_PER_EYE * n + UPLOAD_S


def est_mb(design, n, size=4096, side=None):
    """Peak memory in MB of the master render on Linux: the cold peak of the table (the capped row where the layout caps the working
    copy) times the Linux allowance, rounded up."""
    if size < 4096:
        raise NoCost("est_mb is for the 4096 px master")
    if side and side <= 2048 and design in CAPPED and n in CAPPED[design]:
        peak = CAPPED[design][n][1]
    else:
        peak = _row(MASTER, design, n)[2]
    m = measured(design, n, side)
    if m:
        peak = max(peak, m[1])
    return int(-(-peak * LINUX_ALLOWANCE // 1))


def break_even_factor(design, n, budget=WORK_BUDGET_S, side=None):
    """The slow factor at which step_need reaches the budget: above it the step can never succeed (a configuration error, not busy)."""
    c = cpu(design, n, side)
    fixed = COLD_START_S + STORAGE_READ_S_PER_EYE * n + UPLOAD_S
    return (budget - fixed) / (c + (DECODE_S_PER_EYE + FINISH_S_PER_EYE) * n + ENCODE_S)


def assess(design, n, size=4096, side=None, factor=None, budget=WORK_BUDGET_S, mem_budget=None):
    """Can a step of this design run at all? {need_s, est_mb, ok, why}: why is None, "time" (the need passes the work budget at this factor:
    the step can never finish, a configuration error) or "memory" (the estimate passes the memory budget), "no_cost" when there is no row."""
    try:
        need, mb = step_need(design, n, size, factor, side), est_mb(design, n, size, side)
    except NoCost:
        return {"need_s": None, "est_mb": None, "ok": False, "why": "no_cost"}
    why = "time" if need > budget else ("memory" if mb > (MEM_BUDGET_MB if mem_budget is None else mem_budget) else None)
    return {"need_s": round(need, 2), "est_mb": mb, "ok": why is None, "why": why}


def exceeds_step_budget(need_s, budget=STYLE_STEP_BUDGET):
    """The planner's rule: a master that needs more than the step budget is cut into steps (WP6b); otherwise it is one art step."""
    return need_s > budget


# ----------------------------------------------------------------------------- the legacy engine
# The six legacy styles have no row in the table above (their engine is api/_lib/iris.py, which the spike did not take apart): master_compose
# measured compose_multi at 4096 px on one core, 2026-09-23, 1 eye 6.2 to 10.5 s by style, 8 eyes 11.0 to 16.5 s, and models a call as
# F x (base + per eye) + a reserve for the JPEG encode, the upload, the record and the link. Moved here from master_compose, where it was
# _compose_need, so that one module answers "how long does this master take" for every engine (F is the same STYLE_SLOW_CPU).
LEGACY_BASE_S, LEGACY_PER_EYE_S, LEGACY_RESERVE_S = 10.5, 0.9, 5.0


def legacy_need(n, factor=None):
    """Seconds a call needs to compose n eyes with the legacy engine on the real instance: at the default factor 21.8 s for one eye, 31.9 s for
    eight (of the 52 s budget)."""
    F = slow_factor() if factor is None else float(factor)
    return round(F * (LEGACY_BASE_S + LEGACY_PER_EYE_S * (n - 1)) + LEGACY_RESERVE_S, 1)


# ----------------------------------------------------------------------------- previews and tiles
def preview_need(design, n, size=1024, factor=None, new_eyes=True):
    """Seconds of a warm preview of one design on the real instance: F x (warm render) + 0.1 s per eye of request decode. new_eyes False is
    the design alone on eyes already prepared (a second tile of the same call). size 1024 is the table; 480 scales the design part by the
    pixel count (floored at TILE_AREA_FLOOR), the preparation stays whole: an estimate the first live measurement replaces."""
    F = slow_factor() if factor is None else float(factor)
    _cold, warm_new, warm_same, prep, _mb = _row(PREVIEW, design, n)
    scale = 1.0 if size >= 1024 else max(TILE_AREA_FLOOR, (size / 1024.0) ** 2)
    render = warm_same * scale + (prep if new_eyes else 0.0)
    return F * render + PREVIEW_DECODE_S_PER_EYE * n


def tiles_need(designs, n, size=480, factor=None):
    """Seconds of one call that makes the tiles of several designs on one eye preparation: the preparation once, then each design alone.
    designs: cost keys. The compose handler refuses a call over 40 s (422 too_many_styles)."""
    F = slow_factor() if factor is None else float(factor)
    scale = 1.0 if size >= 1024 else max(TILE_AREA_FLOOR, (size / 1024.0) ** 2)
    prep = max((_row(PREVIEW, d, n)[3] for d in designs), default=0.0)
    return F * (prep + sum(_row(PREVIEW, d, n)[2] * scale + TILE_OVERHEAD_S for d in designs)) + PREVIEW_DECODE_S_PER_EYE * n
