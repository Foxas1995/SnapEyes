# -*- coding: utf-8 -*-
"""Lashes, lid and eye white left on the rim of a restored iris: taken out, and the place filled with the same iris from beside it.

/api/deglare fills what the eyelid covers (iris.lid_mask) and dark lash curtains (lashfill); what both leave on the crop the model draws again
faithfully, sharp lashes and all. The lid rule of the gate (styles/gate.py) then fails, and with it every style that needs a clean iris: a pair of
eyes had no picture at all (the owner, 2027-01-02, two sharp photos). /api/enhance runs this stage only on a restoration that FAILED the lid rule and
keeps its result only when the rule then passes or fails by less, so an eye that passes is never touched.

Mask (rim_mask): in the crop the model was given, each degree of the rim is read from the limbus inwards against the iris' own colour and light at the same
radius (the median of the ring). Where the rim is not iris (lighter, darker or another colour) the depth is where that ends; the dark thin lines of
the lash detector (the gate's black top-hat) in the restoration count too. Fill (capfill): every masked pixel takes the restored iris at the SAME radius, mirrored
over the edge of the masked sector (from both sides, blended in the middle), moved to the ring's own light and colour: fibres stay
radial, nothing is asked of a model and no other eye is used. Declined (the same object comes back): nothing to mask, less than CF_CLEAN
degrees of clean rim left to borrow from, or a mask over CF_MAX of the disc (then it is a photo to take again).
Numbers only, no switch of its own to remember: SNAPEYES_CAPFILL=off turns the stage off.
"""
import os
import numpy as np
from PIL import Image
from . import iris as L

CF_ON = (os.environ.get("SNAPEYES_CAPFILL") or "on").strip().lstrip("\ufeff").lower() not in ("off", "0", "false", "no")
CF_SIDE = 384              # the mask is read on copies this size
CF_R = (0.56, 0.985)       # iris radii read from the limbus inwards
CF_NR = 44
CF_RIM = 0.90              # a sector counts only when its outermost part (from this radius) is not iris
CF_DL = (13.0, 15.0)       # L* lighter / darker than the ring's median
CF_DC = 12.0               # a, b distance from the ring's median (a warm lamp from one side stays under it)
CF_LINE = 10.0             # depth (L*) of a thin dark line (the gate's own number)
CF_HOLD = 0.55             # a radius still belongs to the covering while this share of the cells outside it is not iris
CF_MINW = 5                # degrees: a narrower sector is a fibre or a spot
CF_JOIN = 10               # sectors closer than this (degrees) are one
CF_GROW = (4, 0.07)        # the mask is grown by this many degrees and this much radius (the seam of an earlier repair lies just inside a covering's edge)
CF_CLOSE = 14              # a shallow gap in a sector narrower than twice this (degrees) is covered as its sides are: a lid's edge is one line
CF_LIGHT = (0.75, 1.22)    # how far the place may be darker or lighter than the ring's median: its own light, read at the mask's inner edge
CF_AXIS = 0.93             # the fill is mirrored about the degree where the covering comes in to this radius
CF_EASE = 24.0             # degrees over which the fill goes from its neighbour's own tone to the ring's: a haze on the rim fades out, it does not stop
CF_SOFT = 0.045            # its soft edge, in radius
CF_TAPER = 0.055           # the mask runs out to the limbus beside a sector by this much radius per degree: no straight seam along a fibre
CF_PUPIL = 0.16            # and never comes nearer to the pupil than this
CF_CLEAN = 100             # degrees of clean rim needed
CF_MAX = 0.40              # the largest share of the disc that may be filled
CF_SKIN = 15.0             # a rim whose median is this much lighter (L*) than the iris inside it is lid all round: there is no iris to compare with
CF_MID = 5.0               # half width (degrees) of the blend between the two mirrored sides


def _lab(im, side):
    return L.srgb_to_lab(np.asarray(im.convert("RGB").resize((side, side), Image.LANCZOS), np.float64))


def _polar(a, r_frac, rs, n=360):
    S = a.shape[0]
    th = np.radians((np.arange(n) + 0.5) * 360.0 / n)
    R = r_frac * S
    X, Y = S / 2.0 + np.outer(rs, np.cos(th)) * R - 0.5, S / 2.0 + np.outer(rs, np.sin(th)) * R - 0.5
    return _bil(a, X, Y)


def _bil(a, X, Y):
    h, w = a.shape[:2]
    x0, y0 = np.clip(np.floor(X).astype(np.int64), 0, w - 2), np.clip(np.floor(Y).astype(np.int64), 0, h - 2)
    fx, fy = np.clip(X - x0, 0, 1), np.clip(Y - y0, 0, 1)
    if a.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy


def _circ_mean(a, k):
    p = k // 2
    c = np.cumsum(np.concatenate([np.zeros(1), a[-p:], a, a[:p]]), 0)
    return (c[k:] - c[:-k]) / k


def _lines(Ls):
    """Black top-hat of a 7 px square: thin dark lines."""
    from PIL import ImageFilter
    im = Image.fromarray(np.clip(Ls * 2.55, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
    cl = im.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
    return (np.asarray(cl, np.float32) - np.asarray(im, np.float32)) / 2.55


def _runs(on):
    """[(start, length)] of the True runs round the circle."""
    n = len(on)
    if on.all():
        return [(0, n)]
    if not on.any():
        return []
    s = int(np.flatnonzero(~on)[0])
    o, out, i = np.roll(on, -s), [], 0
    while i < n:
        if o[i]:
            j = i
            while j < n and o[j]:
                j += 1
            out.append(((i + s) % n, j - i))
            i = j
        else:
            i += 1
    return out


def rim_mask(base, out, r_frac, pupil=None):
    """(depth, info): for each of the 360 degrees the radius from which the rim is covered (1.1 where it is iris). pupil: its radius in iris radii."""
    rs = np.linspace(CF_R[0], CF_R[1], CF_NR)
    lb, lo = _lab(base, CF_SIDE), _lab(out, CF_SIDE)
    pb = _polar(lb, r_frac, rs)
    med = np.median(pb, axis=1, keepdims=True)
    d = pb - med
    inner = (rs > (pupil or 0.0) + 0.08) & (rs < max(0.74, (pupil or 0.0) + 0.16))
    if inner.any() and np.median(med[(rs > 0.86) & (rs < 0.95), 0, 0]) - np.median(med[inner, 0, 0]) > CF_SKIN:
        return np.full(360, 1.1), {"clean": 0, "area": 1.0, "sectors": [(0, 360)]}
    bad = (d[..., 0] > CF_DL[0]) | (d[..., 0] < -CF_DL[1]) | (np.hypot(d[..., 1], d[..., 2]) > CF_DC)
    th = np.maximum(_polar(_lines(lb[..., 0]), r_frac, rs), _polar(_lines(lo[..., 0]), r_frac, rs))
    line = th > CF_LINE
    # a lash line on the rim, or beside a covered one
    k = np.array([_circ_mean(x.astype(float), 9) for x in line])
    k = k - np.median(k, axis=1, keepdims=True)
    bad = bad | (k > 0.22)
    nr = len(rs)
    share = np.cumsum(bad[::-1], 0)[::-1] / (nr - np.arange(nr))[:, None]
    rim = bad[rs >= CF_RIM].mean(0) >= 0.5
    depth = np.full(360, 1.1)
    for t in np.flatnonzero(rim):
        ok = np.flatnonzero(bad[:, t] & (share[:, t] >= CF_HOLD))
        if len(ok):
            depth[t] = rs[ok[0]]
    on = depth < 1.05
    for s, n in _runs(~on):                       # near sectors are one
        if n < CF_JOIN and n < 360:
            on[(s + np.arange(n)) % 360] = True
    for s, n in _runs(on):
        if n < CF_MINW:
            on[(s + np.arange(n)) % 360] = False
    deg = np.where(on, np.minimum(depth, 0.97), 1.1)
    # grown round the circle and inwards, then smoothed: the edge of a lid is a line, not a comb
    g = CF_GROW[0]
    k = CF_CLOSE
    deg = np.min([np.roll(deg, i) for i in range(-k, k + 1)], axis=0)
    deg = np.max([np.roll(deg, i) for i in range(-k, k + 1)], axis=0)
    m = np.min([np.roll(deg, i) for i in range(-g, g + 1)], axis=0)
    w = np.exp(-0.5 * (np.arange(-6, 7) / 3.0) ** 2)
    w /= w.sum()
    v = np.where(m < 1.05, m - CF_GROW[1], 1.02)
    sm = np.minimum(sum(w[i] * np.roll(v, i - 6) for i in range(13)), v + 0.02)
    sm = np.maximum(sm, max(CF_R[0], (pupil or 0.0) + CF_PUPIL))
    if (m < 1.05).any():
        reach = int(np.ceil(0.6 / CF_TAPER))
        sm = np.min([np.roll(sm, i) + CF_TAPER * abs(i) for i in range(-reach, reach + 1)], axis=0)
    sm = np.where(sm < 1.02, sm, 1.1)
    area = float(np.mean(np.clip(1.0 - np.minimum(sm, 1.0) ** 2, 0, 1)))
    return sm, {"clean": int((sm > 1.05).sum()), "area": round(area, 3), "sectors": [(int(s), int(n)) for s, n in _runs(sm < 1.05)]}


def capfill(out, base, r_frac, pupil=None):
    """(image, info): the restoration (square, the iris in the middle, its radius r_frac of the side) with its covered rim filled, or the very same object when nothing was done. info: verdict (fill, none, too_big,
    error), area (share of the disc), clean (degrees), sectors."""
    if not CF_ON:
        return out, {"verdict": "off"}
    try:
        depth, info = rim_mask(base, out, r_frac, pupil)
    except Exception as e:  # noqa: an optional repair never stops a restoration
        return out, {"verdict": "error", "error": type(e).__name__}
    if not info["sectors"]:
        return out, {**info, "verdict": "none"}
    if info["clean"] < CF_CLEAN or info["area"] > CF_MAX:
        return out, {**info, "verdict": "too_big"}
    a = np.asarray(out.convert("RGB"), np.float32)
    S = a.shape[0]
    ax = np.arange(S) + 0.5 - S / 2.0
    R = r_frac * S
    rho = np.hypot(ax[None, :], ax[:, None]) / R
    th = np.degrees(np.arctan2(ax[:, None] + 0 * ax[None, :], ax[None, :] + 0 * ax[:, None])) % 360.0
    i0 = np.floor(th - 0.5).astype(np.int64) % 360
    f = (th - 0.5) % 1.0
    dp = np.where(depth > 1.05, 1.06, depth)
    edge = dp[i0] * (1 - f) + dp[(i0 + 1) % 360] * f
    alpha = np.clip((rho - edge) / CF_SOFT + 0.5, 0, 1)
    alpha = alpha * alpha * (3 - 2 * alpha)
    alpha[rho > 1.12] = 0
    # the ring's own light and colour, from the clean degrees of the restoration
    clean = depth > 1.05
    rr = np.linspace(0.45, 1.10, 66)
    pol = _polar(a, r_frac, rr)
    low = np.stack([np.stack([_circ_mean(pol[i, :, c], 31) for c in range(3)], -1) for i in range(len(rr))])
    ring = np.median(pol[:, clean], axis=1)
    # the light of the place itself: at the mask's inner edge, against the ring there, so the filled part goes on from the iris beside it
    er = np.clip(np.where(depth > 1.05, 0.95, depth) - 0.02, rr[0], rr[-1] - 1e-3)
    ix = ((er - rr[0]) / (rr[1] - rr[0])).astype(np.int64)
    own = np.stack([np.median(pol[max(0, ix[t] - 7):ix[t] + 1, t], axis=0) for t in range(360)])
    ref = np.stack([np.median(ring[max(0, ix[t] - 7):ix[t] + 1], axis=0) for t in range(360)])
    light = (own + 4.0) / (ref + 4.0)
    light = np.stack([_circ_mean(light[:, c], 25) for c in range(3)], -1)
    light = np.clip(light, *CF_LIGHT)
    donor = np.zeros_like(a)
    sect = info["sectors"]
    for j, (s, n) in enumerate(sect):
        prev, nxt = sect[j - 1], sect[(j + 1) % len(sect)]
        left = (s - (prev[0] + prev[1])) % 360 if len(sect) > 1 else 360 - n         # clean degrees before and after the sector
        right = (nxt[0] - (s + n)) % 360 if len(sect) > 1 else 360 - n
        t = (th - s) % 360.0
        inside = (t <= n) & (alpha > 0)
        ys, xs = np.nonzero(inside)
        rp = rho[ys, xs]
        # the mirrors stand where the covering reaches the rim (CF_AXIS), not where its run-out to the limbus ends: the haze of the rim then goes on without a step
        d0 = dp[(s + np.arange(n)) % 360]
        on = np.flatnonzero(d0 < CF_AXIS)
        a0, a1 = (float(on[0]), float(n - 1 - on[-1])) if len(on) else (0.0, 0.0)
        nr = max(n - a0 - a1, 1.0)
        u = t[ys, xs] - a0
        ll, lr = max(1.0, left - 2.0 + a0), max(1.0, right - 2.0 + a1)
        mid = nr * ll / (ll + lr)
        fold = lambda x, m: m - np.abs(x % (2 * m) - m)                              # a mirror in a mirror when the clean part is shorter
        ta = np.where(u < 0, th[ys, xs], s + a0 - 1.0 - fold(u, ll))                # outside the two mirrors the iris is its own
        tb = np.where(u > nr, th[ys, xs], s + a0 + nr + 1.0 + fold(nr - u, lr))
        w = np.clip((u - mid) / (2 * CF_MID) + 0.5, 0, 1)[:, None]
        here = light[np.floor(th[ys, xs]).astype(np.int64) % 360]
        got = []
        for tt, far in ((ta, u), (tb, nr - u)):
            q = np.radians(tt)
            v = _bil(a, S / 2.0 + rp * R * np.cos(q) - 0.5, S / 2.0 + rp * R * np.sin(q) - 0.5)
            ir = np.clip((rp - rr[0]) / (rr[1] - rr[0]), 0, len(rr) - 1.001)
            i1 = ir.astype(np.int64)
            fr = (ir - i1)[:, None]
            kt = np.floor(tt).astype(np.int64) % 360
            lo = low[i1, kt] * (1 - fr) + low[i1 + 1, kt] * fr
            ri = ring[i1] * (1 - fr) + ring[i1 + 1] * fr
            e = np.clip(far / CF_EASE, 0, 1)[:, None]
            e = e * e * (3 - 2 * e)
            got.append(v * (1.0 + e * (np.clip((ri + 4.0) / (lo + 4.0), 0.6, 1.5) * here - 1.0)))
        donor[ys, xs] = got[0] * (1 - w) + got[1] * w
    res = a * (1 - alpha[..., None]) + donor * alpha[..., None]
    return Image.fromarray(np.clip(res + 0.5, 0, 255).astype(np.uint8)), {**info, "verdict": "fill"}
