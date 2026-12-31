# -*- coding: utf-8 -*-
"""POST /api/deglare  {crop: b64 square iris crop, as the client cuts it (not masked), pad, pupil_r, glare_boxes}
Detects specular reflections and eyelids (skin, lash line, lashes, lid shadow inside the iris circle). A reflection
is rebuilt by the image model and blended back (with DEGLARE_MODEL off, only filled: glare_fill); an eyelid is filled
from the same person's iris at the same radius (mirror_prefill), never from the model: the model's lid patches were a
different iris (a new colour band, a straight two-tone seam, sharper than the photo), while /api/enhance re-renders
the whole disc in one pass and restores the fibres over the fill without a seam.
Last, a veil (a wide, soft reflection of a window or the sky over part of the iris, L.veil_fix) loses the light it
added, so the render and its colour lock no longer paint it as blue-grey fibres; with no veil found (veil_pct 0) the
crop is exactly the one before.
Then the colour a boxed reflection put on the iris, on an iris of any colour (L.box_chroma; none found: the crop itself).
Before that, a dark lash curtain over the iris (lash shadow and fringe the eyelid gate does not see, _lib/lashfill.py): measured
on the finished crop, and only where the measurement arms it the thin dark strokes are filled from the same iris at the
same radius; a quiet gate returns the crop untouched and adds no key to the reply.
Reply: {ok, glare_pct, lid_pct, veil_pct, changed, used_sr, pupil_overlap, crop[, curtain][, lid_cap]}. glare_pct and lid_pct are
shares of the iris disk, measured separately, veil_pct a share of the fibre ring; with no eyelid found (lid_pct 0) the
result is exactly the glare-only one. curtain (only when the gate armed): {verdict, ...}, see lashfill.py. lid_cap (only when
the lid filled was a thin one iris.lid_mask leaves alone, _lib/lidcap.py): [[tilt, pct], ...] of the caps coverage.py read."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http.server import BaseHTTPRequestHandler
import numpy as np
from PIL import Image
from _lib import iris as L
from _lib import events as E   # the admin panel's usage events (no personal data)
from _lib import lashfill as LF   # a dark lash curtain over the iris: measured, then repaired from the iris itself
from _lib import rimfix as RF   # the black where the circle left the photo filled (22), a lid fill's highlight and shadow remnant filled (26)
from _lib import lidcap as LC   # a thin lid lid_mask leaves alone (a light iris under a thin lid), as analyze measures it: filled like any lid

# The reflection call to the image model (PROMPT_DEGLARE) is a switch, OFF by default since 2026-09-29: the
# reflection holes keep glare_fill's same-radius fill (the model's input), exactly what they got when the call failed
# or patch_guard found that the model drew a new iris. /api/enhance re-renders the whole disc either way. On 624542e
# (wave-n nodeglare2, 26 glare photos, 48 image calls) the call changed nothing on 12, barely anything on 6, and on
# the 8 it changed visibly the fill alone was better on 11, 14, 30 and 25 and the same on 20, 03, 09 and the blue
# sample; it costs about 10 s and one 1K image call per preview. SNAPEYES_DEGLARE_MODEL=on (or 1/true/yes) brings
# the call back.
DEGLARE_MODEL = (os.environ.get("SNAPEYES_DEGLARE_MODEL") or "off").strip().lstrip("\ufeff").lower() in (
    "on", "1", "true", "yes")

def deglare(body):
    if not L.check_ticket(body.get("ticket")):
        raise PermissionError("expired_or_missing_ticket")
    crop = L.b64_to_pil(body.get("crop"))
    if crop.size[0] != crop.size[1]:
        s = min(crop.size); crop = crop.crop((0, 0, s, s))
    if crop.size[0] > L.WORK: crop = crop.resize((L.WORK, L.WORK), Image.LANCZOS)
    pad = float(body.get("pad") or 1.12)
    raw = crop                          # the square as sent: what lies outside the circle tells a lid from iris
    crop = L.mask_disk(crop, pad)
    used_sr = False
    if crop.size[0] < L.SR_MAX_SIDE:
        # small iris: faithful x4 upscale first, so the reflection patch is rebuilt with more context
        crop = L.sr_x4(crop); used_sr = True
        if crop.size[0] > L.WORK: crop = crop.resize((L.WORK, L.WORK), Image.LANCZOS)
    S = crop.size[0]; r_px = L.iris_radius_frac(pad) * S
    boxes = [[c * S for c in b] for b in (body.get("glare_boxes") or []) if isinstance(b, (list, tuple)) and len(b) == 4]
    parts = L._glare_core_halo(crop, r_px, boxes)      # glare_mask's core and halo, read again by glare_extent below
    hard, feather, pct = L.glare_mask(crop, r_px, boxes, parts=parts)
    mask_src = crop
    try:
        pr = float(body.get("pupil_r") or 0)
    except Exception:
        pr = 0.0
    pupil_ok = 0.04 <= pr <= 0.34
    # eyelids: found on the unmasked square, drawn at the working size, the pupil left out; counted apart from the
    # glare. Only with the analyze pupil (every analyzed photo has one): read from the crop instead, a wide pupil came
    # out at a third of its size (19: 0.16 for 0.46) and the fill reached into it. A crop without a lid takes exactly
    # the glare-only path below
    lid_hard, lid_feather, lid_pct = None, None, 0.0
    cap = None
    if pupil_ok:
        lid_hard, lid_feather, lid_pct = L.lid_mask(raw, L.iris_radius_frac(pad) * raw.size[0], glare_hard=hard,
                                                    size=S, pupil_rho=pr / L.iris_radius_frac(pad))
        if lid_pct <= 0:
            # a thin lid lid_mask leaves alone, as analyze measures it (_lib/lidcap.py): filled like any lid below, so the model
            # never paints the lid skin's colour into a light iris (none found: exactly as before)
            got = LC.cap_mask(raw, pad, pr, S)
            if got is not None:
                lid_hard, lid_feather, lid_pct, cap = got
    # a reflection on the pupil is not recoverable iris detail; rebuild that part as darkness ourselves and
    # keep it out of the model's mask, or it paints window frames inside the eye
    pupil_overlap, pupil_changed, disc = 0.0, False, None
    if pupil_ok:
        pr_px = pr * S
        # the fill paints the vision pupil (a disc on the frame centre); where the photo's own pupil is confirmed and the
        # two discs differ in what they do to the bright pixels, the fill is the photo's own pupil (None: as before)
        from _lib import pupilgeo as PG   # here, not with the imports: other fixes extend that block, and a patch must not clash with them
        disc = PG.pupil_disc(crop, pr_px, hard, L.iris_radius_frac(pad))
        dark, pupil_overlap = L.pupil_fill(crop, pr_px, hard, r_frac=L.iris_radius_frac(pad), disc=disc)
        pupil_changed, crop = dark is not crop, dark     # a glint on the pupil, or a haze over all of it
        hard, feather = L.drop_pupil(hard, feather, pr_px, disc)
        pct = 100.0 * float((hard > 0).sum()) / max(1.0, float((hard.size)))
        pct = round(pct * (S * S) / max(1.0, 3.1416 * r_px * r_px), 2)
    base = crop
    if lid_pct > 0:
        # the lid area from the same radius of this iris: glare and lid pixels do not donate, and a lid too wide for
        # the near donors borrows from further round the circle
        # (the fill then goes in feathered in tone as well as in alpha: lid_composite)
        prho = pr / L.iris_radius_frac(pad)
        filled = L.mirror_prefill(crop, np.maximum(feather, lid_feather), L.LID_EXTRA_DONORS)
        base = L.composite(crop, filled, lid_feather)
        if L.lid_drift(crop, base, lid_hard, hard, r_px) > L.LID_DRIFT_MAX:
            base, lid_pct, cap = crop, 0.0, None    # no clean iris to borrow from: leave the lid to the grade, as before
    if pct < L.GLARE_MIN_PCT:
        if lid_pct > 0:
            base = L.lid_composite(crop, filled, lid_hard, lid_feather, r_px, prho, glare_hard=hard)
        # a veil (L.veil_fix) loses the light it added; none found: base itself comes back
        base, veil = L.veil_fix(base, r_px, pr / L.iris_radius_frac(pad) if pupil_ok else None)
        # where the circle left the photo the square is black, and a lid fill can leave a highlight and its shadow just
        # outside it: filled from this iris' own tone (none found: base itself, byte for byte)
        base, void = RF.fill_void(base, pad, raw)
        rem = 0.0
        if lid_pct > 0:
            base, rem = RF.lid_remnant(base, lid_hard, pad, pr / L.iris_radius_frac(pad) if pupil_ok else None)
        base, curtain = LF.curtain_fix(base, pad, pr / L.iris_radius_frac(pad) if pupil_ok else None, lid_pct, raw, hard)
        toned = L.box_chroma(base, r_px, boxes, pr / L.iris_radius_frac(pad) if pupil_ok else None)   # a boxed reflection's colour is the room's, not the iris'
        boxed, base = toned is not base, toned
        changed = bool(pupil_changed or lid_pct > 0 or veil > 0 or void > 0 or rem > 0 or boxed or (curtain or {}).get("verdict") == "fill")
        RF.log(void, rem)
        E.record("deglare", glare_pct=round(pct, 2), lid_pct=round(lid_pct, 2), changed=changed, used_sr=used_sr, model_call=False)
        return RF.tag({"ok": True, "glare_pct": round(pct, 2), "lid_pct": round(lid_pct, 2), "veil_pct": round(100.0 * veil, 2),
                       "changed": changed, "used_sr": used_sr,
                       "pupil_overlap": round(pupil_overlap, 3), "crop": L.pil_to_b64(base, "JPEG", 95),
                       **({"curtain": curtain} if curtain else {}), **({"lid_cap": cap} if cap and lid_pct > 0 else {})}, void, rem)
    # the reflection holes: the whole glint with its halo, outline ring and soft shoulder (glare_extent), never less than
    # glare_mask's. The gate above and every lid and pupil decision still read glare_mask's, so a crop below the gate is
    # exactly as before. The holes get the lid path's kind of fill (glare_fill: the tone of the iris round them, single
    # donors' fibres): it is the model's input, and what stays wherever patch_guard throws the reply out
    prho = pr / L.iris_radius_frac(pad) if pupil_ok else None
    lid_glare = hard                    # the lid composite reads glare_mask's, as before: the lid itself is unchanged
    hard, feather, _ = L.glare_extent(mask_src, r_px, boxes, pupil_px=pr * S if pupil_ok else 0.0,
                                      avoid=lid_hard if lid_pct > 0 else None, parts=parts)
    if pupil_ok:
        hard, feather = L.drop_pupil(hard, feather, pr * S, disc)
    if lid_pct <= 0:
        prefilled = L.glare_fill(crop, feather, hard, r_px, prho)
        clean = prefilled                       # the switch off, a failed call or a new iris: the fill stays
        if DEGLARE_MODEL:
            try:
                patch = L.gemini_image(L.PROMPT_DEGLARE, prefilled)
                # a reply that redrew the whole iris is not composited: its holes take the fill (patch_guard)
                clean = L.patch_guard(L.composite(crop, patch, feather), prefilled, patch, feather, r_px)
            except Exception:
                clean = prefilled
    else:
        # the model sees the lid already filled and rebuilds only the reflections: the glare is composited exactly as
        # without a lid, then the lid fill goes on top, so the model's pixels never land in the lid and no photo glare
        # survives where a reflection meets the lid's soft edge (21: a bright line along the lower lid). The holes off
        # the lid take glare_fill, blended once onto the lid fill; the lid keeps its own fill
        off_lid = feather * (1.0 - lid_feather)
        prefilled = L.glare_fill(crop, off_lid, ((hard > 0) & (lid_feather < 0.5)).astype(np.uint8), r_px, prho,
                                 avoid=lid_hard, base=filled, hole=np.maximum(feather, lid_feather))
        glared = prefilled                      # as without a lid: the fill borrowed from the same radius everywhere
        if DEGLARE_MODEL:
            try:
                patch = L.gemini_image(L.PROMPT_DEGLARE, prefilled)
                hole = np.maximum(feather, lid_feather)
                glared = L.patch_guard(L.composite(crop, patch, feather), prefilled, patch, hole, r_px,
                                       share=feather / np.maximum(hole, 1e-6))
            except Exception:
                glared = prefilled
        clean = L.lid_composite(glared, filled, lid_hard, lid_feather, r_px, prho, photo=crop, glare_hard=lid_glare)
    # last, as above: a veil loses the light it added (the fills already in place, so a hole inside a veil is treated
    # as the veil round it); none found: clean itself comes back
    clean, veil = L.veil_fix(clean, r_px, prho)
    clean, void = RF.fill_void(clean, pad, raw)    # the black where the circle left the photo (none: clean itself)
    rem = 0.0
    if lid_pct > 0:                         # a lid fill: the highlight and shadow just outside its mask (none: clean itself)
        clean, rem = RF.lid_remnant(clean, lid_hard, pad, prho)
    clean, curtain = LF.curtain_fix(clean, pad, prho, lid_pct, raw, lid_glare)
    clean = L.box_chroma(clean, r_px, boxes, prho)       # as above: a boxed reflection's colour is the room's, not the iris'
    RF.log(void, rem)
    E.record("deglare", glare_pct=round(pct, 2), lid_pct=round(lid_pct, 2), changed=True, used_sr=used_sr, model_call=DEGLARE_MODEL)
    return RF.tag({"ok": True, "glare_pct": round(pct, 2), "lid_pct": round(lid_pct, 2), "veil_pct": round(100.0 * veil, 2),
                   "changed": True, "used_sr": used_sr,
                   "pupil_overlap": round(pupil_overlap, 3), "crop": L.pil_to_b64(clean, "JPEG", 95),
                   **({"curtain": curtain} if curtain else {}), **({"lid_cap": cap} if cap and lid_pct > 0 else {})}, void, rem)

def handle(req): L.run(req, deglare)

class handler(BaseHTTPRequestHandler):
    def do_POST(self): handle(self)
