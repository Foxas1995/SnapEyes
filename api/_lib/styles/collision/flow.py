# -*- coding: utf-8 -*-
"""styles.collision.flow: the join of the infinity (2027-01-02, the owner, with three studio pictures: "the infinity could look more like this, ours looks rather
odd where they join"). What those pictures have and the woven lens of compositor.py did not:

  - the irises are large, their pupils one size and in the middle, and the disc is lit to its rim, which is crisp;
  - one thin limb is in front at the top, the other at the bottom, each with a soft narrow shadow on the iris behind it (not a black valley);
  - between the two pupils neither is in front: one iris flows into the other, the tone over a wide band and the fibres over a narrower one, and both limbs fade
    away there, so that no line crosses the picture.

prepare() makes the disc (the pupil to PUPIL of the radius by a smooth radial map, the last fifth lifted to the light of the ring before it, never a colour change);
Flow is the compositor that draws the joins. Every length is in R, so a master is its preview (T9). numpy and Pillow only."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from .. import core as C
from . import compositor as CC

F32 = np.float32
D_PAIR = 1.31                # the distance of the centres, measured on the owner's pictures (1.31 R for two, 1.44 R for three)
D_CHAIN = 1.42
PUPIL = 0.30                 # every pupil is drawn at this radius: the limb in front (D_PAIR - 1 = 0.31 R from the other centre) just clears it
CUT = 0.940                  # the disc ends here in the graded iris: its own soft dark edge is left out
LIFT_MAX = 1.9               # the light of the rim: at most this factor, toward the median of the ring 0.5-0.8 R, by the power LIFT
LIFT = 0.75
LIMB = 0.42                  # the darkening at the very rim
SHADOW, REACH = 0.72, 0.20   # the shadow of the limb in front: its strength at the limb, where it ends
BANDS = ((0.13, 0.045), (0.20, 0.15), (0.34, None))      # fibres, structures, tone: (half width of the crossfade, the blur that ends the band)
LEAN = 0.10                  # the join leans by this much, so that it runs from one pupil to the other


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _grid(t):
    ax = (np.arange(t, dtype=F32) + F32(0.5) - F32(t / 2.0)) / F32(t / 2.0)
    return ax[None, :], ax[:, None]


def _even(g, rp):
    """The gain (t, t) float32 that brings the outer part of the disc to the light of its middle ring: luminance only, 1 inside 0.66 R."""
    t = g.shape[0]
    s = min(256, t)
    a = np.asarray(Image.fromarray(g).resize((s, s), Image.BOX), F32)
    Y = a @ np.array([0.2126, 0.7152, 0.0722], F32)
    x, y = _grid(s)
    r = np.sqrt(x * x + y * y)
    w = ((r > rp + 0.03) & (r < 0.985)).astype(F32)
    sig = 0.07 * s / 2.0
    loc = C.blur(Y * w, sig) / np.maximum(C.blur(w, sig), 1e-3)
    ring = (r > 0.5) & (r < 0.8)
    k = np.clip(float(np.median(loc[ring])) / np.maximum(loc, 1e-3), 1.0, LIFT_MAX) ** LIFT
    k = 1.0 + (k - 1.0) * sm(0.66, 0.86, r)
    return np.asarray(Image.fromarray(k.astype(F32), "F").resize((t, t), Image.BILINEAR), F32)


def _edge(pup, th):
    """The radius of the measured pupil at the angles th, smoothed to its first three harmonics (the ragged edge of the fibres is not the shape of the pupil)."""
    rt = np.asarray(pup["r_theta"], np.float64)
    n = len(rt)
    F = np.fft.rfft(rt) / n
    w = np.full(th.shape, F[0].real)
    for k in (1, 2, 3):
        c = F[k] * np.exp(-1j * math.pi * k / n)                      # the samples stand in the middle of their step
        w += 2.0 * (c.real * np.cos(k * th) - c.imag * np.sin(k * th))
    return np.clip(w, 0.12, 0.62)


def prepare(g, pup):
    """The tight graded square g (t, t, 3) uint8 -> (open, g): open the disc for the join (even light, one pupil, no darkening at the rim), g the same with the
    rim's darkening, what a lone part of the disc shows. Beyond the rim the last ring is continued, for the antialiased edge. pup: styles.pupil.analyse of it.
    A slit pupil (a cat's) keeps its shape and its place: it is narrow where the irises meet."""
    t = g.shape[0]
    R = t / 2.0
    rp = float(np.clip(pup.get("rp", PUPIL), 0.12, 0.62))
    lit = np.clip(g.astype(F32) * _even(g, rp)[..., None] + 0.5, 0, 255).astype(np.uint8)
    n = 48                                                           # the radial map as a mesh of quads (bicubic): about a third of a pixel off at a master's size
    e = np.unique(np.round(np.linspace(0, t, n + 1)).astype(int))
    gx, gy = np.meshgrid((e - R) / R, (e - R) / R)
    r = np.hypot(gx, gy)
    rr = np.minimum(r, 1.0)
    if pup.get("cls") == "slit":
        sx, sy = gx * (CUT * rr / np.maximum(r, 1e-6)), gy * (CUT * rr / np.maximum(r, 1e-6))
        sx, sy = np.where(r > 1e-6, sx, 0.0), np.where(r > 1e-6, sy, 0.0)
    else:
        rt = _edge(pup, np.arctan2(gy, gx))
        s = np.where(rr < PUPIL, rr * rt / PUPIL, rt + (rr - PUPIL) * (CUT - rt) / (1.0 - PUPIL))
        f = np.where(r > 1e-6, s / np.maximum(r, 1e-6), 0.0)
        hold = 1.0 - sm(0.0, 1.0, np.maximum(rr - PUPIL, 0.0) / (1.0 - PUPIL))         # the pupil goes to the middle, the rim stays where it is
        sx, sy = gx * f + float(pup.get("cx", 0.0)) * hold, gy * f + float(pup.get("cy", 0.0)) * hold
    sx, sy = sx * R + R, sy * R + R
    mesh = [((int(e[i]), int(e[j]), int(e[i + 1]), int(e[j + 1])), (sx[j, i], sy[j, i], sx[j + 1, i], sy[j + 1, i], sx[j + 1, i + 1], sy[j + 1, i + 1], sx[j, i + 1], sy[j, i + 1]))
            for j in range(len(e) - 1) for i in range(len(e) - 1)]
    op = np.asarray(Image.fromarray(lit).transform((t, t), Image.MESH, mesh, Image.BICUBIC)).copy()
    x, y = _grid(t)
    dark = np.clip(op.astype(F32) * limb(np.sqrt(x * x + y * y))[..., None] + 0.5, 0, 255).astype(np.uint8)
    return op, dark


def limb(rho):
    return (1.0 - LIMB * sm(0.90, 1.005, rho) ** 1.5).astype(F32)


def pupil_after(pup):
    """The pupil of a prepared disc, in the words of styles.pupil.analyse."""
    if pup.get("cls") == "slit":
        return dict(pup, cx=pup["cx"] / CUT, cy=pup["cy"] / CUT, rp=pup["rp"] / CUT, r_theta=np.asarray(pup["r_theta"], F32) / F32(CUT))
    return dict(pup, cx=0.0, cy=0.0, rp=PUPIL, r_theta=np.full(len(pup["r_theta"]), PUPIL, F32), aspect=1.0)


class Flow(CC.Compositor):
    """compositor.Compositor with the joins of this module: the same box, P (premultiplied), A and occ, so that paste() and visible_share() are its own."""

    def set_open(self, opens):
        self.opens = opens
        return self

    def _take(self, k, y0, y1, x0, x1):
        """(open rgb, alpha, rho) of iris k over a window of the box; beyond the rim the disc is mirrored, so that a blur there meets its own tone."""
        tk, op = self.tiles[k], self.opens[k]
        t = op.shape[0]
        bx, by = self.box[0], self.box[1]
        X = (np.arange(x0, x1, dtype=F32) + F32(0.5 + bx - tk.cx)) / F32(tk.R)
        Y = (np.arange(y0, y1, dtype=F32) + F32(0.5 + by - tk.cy)) / F32(tk.R)
        rho = np.sqrt(X[None, :] ** 2 + Y[:, None] ** 2)
        f = np.where(rho > 1.0, np.maximum(2.0 - rho, 0.0) / np.maximum(rho, 1e-6), 1.0).astype(F32)
        ix = np.clip((X[None, :] * f * tk.R + t / 2.0).astype(np.int32), 0, t - 1)
        iy = np.clip((Y[:, None] * f * tk.R + t / 2.0).astype(np.int32), 0, t - 1)
        al = np.zeros((y1 - y0, x1 - x0), F32)
        ya, yb, xa, xb = max(y0, tk.y0 - by), min(y1, tk.y0 - by + tk.T), max(x0, tk.x0 - bx), min(x1, tk.x0 - bx + tk.T)
        if ya < yb and xa < xb:
            al[ya - y0:yb - y0, xa - x0:xb - x0] = tk.a[ya - tk.y0 + by:yb - tk.y0 + by, xa - tk.x0 + bx:xb - tk.x0 + bx]
        return op[iy, ix].astype(F32), al, rho

    def compose(self):
        bx, by, ex, ey = self.box
        h, w = ey - by, ex - bx
        self.P = np.zeros((h, w, 3), F32)
        self.A = np.zeros((h, w), F32)
        self.occ = np.full((h, w), -1, np.int8)
        for k, tk in enumerate(self.tiles):
            s = (slice(tk.y0 - by, tk.y0 - by + tk.T), slice(tk.x0 - bx, tk.x0 - bx + tk.T))
            self.P[s] = self.P[s] * (1.0 - tk.a[..., None]) + tk.rgb * tk.a[..., None]
            self.A[s] = 1.0 - (1.0 - self.A[s]) * (1.0 - tk.a)
            self.occ[s][tk.a > 0.5] = k
        for i, r in enumerate(self.sc.rules):
            self._join(i, r)

    def frame(self, i, rule):
        """The contact i in its own frame: (R, half distance, origin, u, v). u runs from the first iris to the second, v to the side where the first is in front (up in
        a pair that lies flat; a chain turns over at every link)."""
        ta, tb = self.tiles[rule.a], self.tiles[rule.b]
        R = 0.5 * (ta.R + tb.R)
        ux, uy = tb.cx - ta.cx, tb.cy - ta.cy
        d = math.hypot(ux, uy)
        ux, uy = ux / d, uy / d
        side = 1.0 if i % 2 == 0 else -1.0
        return R, 0.5 * d / R, (0.5 * (ta.cx + tb.cx), 0.5 * (ta.cy + tb.cy)), (ux, uy), (uy * side, -ux * side)

    def _box(self, R, mid, u, v, es, et):
        """The window of the box that holds |s| <= es, |t| <= et (in R) and its coordinates s, t."""
        H, W = self.A.shape
        bx, by = self.box[0], self.box[1]
        hx, hy = (abs(u[0]) * es + abs(v[0]) * et) * R, (abs(u[1]) * es + abs(v[1]) * et) * R
        x0, x1 = max(0, int(mid[0] - hx) - bx), min(W, int(math.ceil(mid[0] + hx)) - bx)
        y0, y1 = max(0, int(mid[1] - hy) - by), min(H, int(math.ceil(mid[1] + hy)) - by)
        X = (np.arange(x0, x1, dtype=F32) + F32(0.5 + bx - mid[0])) / F32(R)
        Y = (np.arange(y0, y1, dtype=F32) + F32(0.5 + by - mid[1])) / F32(R)
        return (y0, y1, x0, x1), X[None, :] * F32(u[0]) + Y[:, None] * F32(u[1]), X[None, :] * F32(v[0]) + Y[:, None] * F32(v[1])

    def _rho(self, k, y0, y1, x0, x1):
        tk, bx, by = self.tiles[k], self.box[0], self.box[1]
        X = (np.arange(x0, x1, dtype=F32) + F32(0.5 + bx - tk.cx)) / F32(tk.R)
        Y = (np.arange(y0, y1, dtype=F32) + F32(0.5 + by - tk.cy)) / F32(tk.R)
        return np.sqrt(X[None, :] ** 2 + Y[:, None] ** 2)

    def _join(self, i, rule):
        R, half, mid, u, v = self.frame(i, rule)
        lens = 1.0 - half                                                       # half the width of the lens, in R
        tip = math.sqrt(max(1.0 - half * half, 0.01))
        lean = lambda s, t: t - F32(LEAN) * np.clip(s / F32(lens), -1.0, 1.0)
        hw = BANDS[1][0]
        front = lambda m: sm(0.45, 1.0, m)                                      # how far an iris is in front: 0 in the middle, where neither is
        fall = lambda rho: np.clip(1.0 - np.maximum(rho - 1.0, 0.0) / REACH, 0.0, 1.0) ** 2
        # the shadow of the limb in front on the iris behind it, outside the lens
        w_, s, t = self._box(R, mid, u, v, lens + REACH, tip + REACH)
        m = sm(-hw, hw, lean(s, t))
        ra, rb = self._rho(rule.a, *w_), self._rho(rule.b, *w_)
        sh = np.where(s > 0, 1.0 - SHADOW * front(m) * fall(ra) * (rb < 1.06), 1.0 - SHADOW * front(1.0 - m) * fall(rb) * (ra < 1.06)).astype(F32)
        self.P[w_[0]:w_[1], w_[2]:w_[3]] *= sh[..., None]
        del s, t, m, ra, rb, sh
        # the lens: one iris flows into the other, band by band
        w_, s, t = self._box(R, mid, u, v, lens + 0.10, tip + 0.10)
        t = lean(s, t)
        la, aa, ra = self._take(rule.a, *w_)
        lb, ab, rb = self._take(rule.b, *w_)
        a, b = la, lb
        J = np.zeros_like(a)
        for hw_, sig in BANDS:
            wg = sm(-hw_, hw_, t).astype(F32)[..., None]
            if sig is None:
                J += la * wg + lb * (1.0 - wg)
            else:
                na, nb = C.blur(la, sig * R), C.blur(lb, sig * R)
                J += (la - na) * wg + (lb - nb) * (1.0 - wg)
                la, lb = na, nb
        del la, lb, na, nb, wg
        np.clip(J, 0.0, 255.0, out=J)
        m = sm(-hw, hw, t)
        fa, fb = front(m), front(1.0 - m)
        da, db = limb(ra), limb(rb)
        J *= ((1.0 - (1.0 - da) * fa) * (1.0 - (1.0 - db) * fb) * aa * ab).astype(F32)[..., None]
        J += a * (da * (1.0 - SHADOW * fb * fall(rb)) * aa * (1.0 - ab)).astype(F32)[..., None]
        J += b * (db * (1.0 - SHADOW * fa * fall(ra)) * ab * (1.0 - aa)).astype(F32)[..., None]
        both = (aa > 0) & (ab > 0)
        reg = (slice(w_[0], w_[1]), slice(w_[2], w_[3]))
        self.P[reg][both] = J[both]
        inside = (aa > 0.5) & (ab > 0.5)
        self.occ[reg][inside] = np.where(t[inside] > 0, rule.a, rule.b).astype(np.int8)


def pure_masks(comp, discs, zone=0.95):
    """One boolean (t, t) per disc: the pixels this join leaves as the prepared disc has them (zone A, outside every lens and every shadow): what T1 compares."""
    out = []
    for k, d in enumerate(discs):
        t = d.g.shape[0]
        x, y = _grid(t)
        m = (x * x + y * y) <= zone * zone
        for r in comp.sc.rules:
            if k in (r.a, r.b):
                p = comp.tiles[r.b if k == r.a else r.a]
                m &= ((x * d.R + d.cx - p.cx) ** 2 + (y * d.R + d.cy - p.cy) ** 2) > ((1.0 + REACH + 0.01) * p.R) ** 2
        out.append(m)
    return out


def pupils_dark(img8, discs, pupil_fns, spare=2):
    """T2 of this join: a pupil is never painted over. The number of pixels per iris, inside its pupil less a hundredth of R, that are more than `spare` counts
    brighter than the prepared disc (a shadow may darken a pupil, which is black already)."""
    out = []
    for k, d in enumerate(discs):
        t = d.g.shape[0]
        xs = (np.arange(d.x0, d.x0 + t, dtype=F32) + 0.5)[None, :]
        ys = (np.arange(d.y0, d.y0 + t, dtype=F32) + 0.5)[:, None]
        m = pupil_fns[k](xs, ys, -0.01)
        now = img8[d.y0:d.y0 + t, d.x0:d.x0 + t]
        out.append(int((now[m].astype(np.int16) > d.g[m].astype(np.int16) + spare).any(-1).sum()))
    return out
