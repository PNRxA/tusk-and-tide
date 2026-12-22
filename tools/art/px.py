"""Pixel-art drawing toolkit (numpy + Pillow only, no anti-aliasing, deterministic).

Quick start
-----------
    from px import *
    c = Canvas(48, 48)                       # flip=True mirrors x (light stays top-left)
    c.part(blob([(10,20),(24,8),(40,22),(26,40)]), "fern", tex=scales())     # smooth closed curve
    c.part(limb([(20,30,5),(18,38,4),(16,44,3)]), "fern")                    # tapered tube through points
    c.mark(ell(24,30,8,6), "bone")           # recolour pixels already drawn, keeping their shading
    c.stamp(20, 18, ["kk", "wk"])            # hand placed pixels (see KEYS); '.' = transparent
    c.px(12, 12, "ember", 5)                 # one pixel, palette ramp + level
    c.line([(3,3),(10,8)], "stone", 0)       # 1px polyline
    c.finish()                               # orphan clean-up + 1px coloured outline
    c.image().save("x.png")

Shapes: blob, poly, ell, rect, limb. Combine with | & -.  In blob(), give a point a third
truthy value, (x, y, 1), to make it a sharp corner.
Every part gets a height field -> normal -> top-left light -> 5 step ramp. Options on part():
  lo/hi clamp ramp levels, amb shifts brightness, puff scales roundness (0 = flat),
  tex=fur()/scales()/feathers()/rock()/bark()/grain(), line="sel"|"full"|None, shadow=px.
"""
import math
from contextlib import contextmanager

import numpy as np
from PIL import Image

from palette import RAMPS

NAMES = list(RAMPS)
RID = {n: i for i, n in enumerate(NAMES)}
LUT = np.array([RAMPS[n] for n in NAMES], dtype=np.uint8)

_L = np.array([-0.52, -0.70, 0.49])
_L = _L / np.linalg.norm(_L)
_LF = np.array([-0.10, -0.80, 0.59])

KEYS = {
    "k": ("stone", 0), "K": ("stone", 1), "w": ("bone", 5), "W": ("bone", 4), "b": ("bone", 3), "B": ("bone", 2),
    "g": ("fern", 3), "G": ("fern", 4), "y": ("gold", 4), "Y": ("gold", 5), "o": ("ember", 3), "O": ("ember", 4),
    "e": ("ember", 5), "r": ("red", 3), "R": ("red", 2), "D": ("red", 1), "p": ("pink", 3), "P": ("pink", 4), "Q": ("pink", 2),
    "u": ("blue", 3), "U": ("blue", 4), "n": ("blue", 1), "c": ("teal", 4), "C": ("teal", 5), "t": ("teal", 3),
    "v": ("violet", 3), "V": ("violet", 4), "m": ("violet", 2), "s": ("steel", 3), "S": ("steel", 4), "f": ("fur", 2), "F": ("fur", 1),
}


# ---------------------------------------------------------------- shapes
class Shape:
    """Lazy vector shape; rasterised by the canvas so transforms never resample pixels."""

    def __init__(self, fn):
        self.fn = fn  # fn(canvas) -> (mask, height|None)

    def __or__(self, o):
        def f(c):
            a, ha = self.fn(c)
            b, hb = o.fn(c)
            if ha is None and hb is None:
                return a | b, None
            ha = _puff(a) if ha is None else ha
            hb = _puff(b) if hb is None else hb
            return a | b, np.maximum(ha, hb)
        return Shape(f)

    def __and__(self, o):
        def f(c):
            a, h = self.fn(c)
            b, _ = o.fn(c)
            return a & b, h
        return Shape(f)

    def __sub__(self, o):
        def f(c):
            a, h = self.fn(c)
            b, _ = o.fn(c)
            return a & ~b, h
        return Shape(f)


def _spline(pts, closed, n=8):
    """Cardinal spline through pts; 3rd component truthy = corner (closed) or radius (open, all lerped)."""
    P = [np.array(p[:2], float) for p in pts]
    N = len(P)
    sharp = [closed and len(p) > 2 and bool(p[2]) for p in pts]
    T = []
    for i in range(N):
        if sharp[i]:
            T.append(np.zeros(2))
        elif closed:
            T.append((P[(i + 1) % N] - P[i - 1]) * 0.5)
        else:
            T.append((P[min(i + 1, N - 1)] - P[max(i - 1, 0)]) * 0.5)
    out = []
    for i in range(N if closed else N - 1):
        j = (i + 1) % N
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append((2 * t3 - 3 * t2 + 1) * P[i] + (t3 - 2 * t2 + t) * T[i] + (-2 * t3 + 3 * t2) * P[j] + (t3 - t2) * T[j])
    if not closed:
        out.append(P[-1])
    return np.array(out)


def _fill(c, V):
    m = np.zeros((c.h, c.w), bool)
    x0, y0 = np.floor(V.min(0)).astype(int)
    x1, y1 = np.ceil(V.max(0)).astype(int) + 1
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, c.w), min(y1, c.h)
    if x1 <= x0 or y1 <= y0:
        return m
    X = np.arange(x0, x1) + 0.5
    A, B = V, np.roll(V, -1, 0)
    for y in range(y0, y1):
        yy = y + 0.5
        cr = (A[:, 1] <= yy) != (B[:, 1] <= yy)
        if not cr.any():
            continue
        a, b = A[cr], B[cr]
        xs = np.sort(a[:, 0] + (yy - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1]))
        m[y, x0:x1] = (np.searchsorted(xs, X) % 2) == 1
    return m


def blob(pts):
    return Shape(lambda c: (_fill(c, c.tf(_spline(pts, True))), None))


def poly(pts):
    return Shape(lambda c: (_fill(c, c.tf(np.array([p[:2] for p in pts], float))), None))


def rect(x, y, w, h):
    return poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])


def ell(cx, cy, rx, ry=None, rot=0):
    ry = rx if ry is None else ry
    a = np.linspace(0, 2 * math.pi, 36, endpoint=False)
    r = math.radians(rot)
    X, Y = rx * np.cos(a), ry * np.sin(a)
    V = np.stack([cx + X * math.cos(r) - Y * math.sin(r), cy + X * math.sin(r) + Y * math.cos(r)], 1)
    return Shape(lambda c: (_fill(c, c.tf(V)), None))


def limb(pts, n=8, smooth=True):
    """Tapered tube through [(x, y, r), ...]."""
    def f(c):
        if smooth and len(pts) > 2:
            S = _spline([p[:2] for p in pts], False, n)
            R = np.interp(np.arange(len(S)) / n, range(len(pts)), [p[2] for p in pts])
        else:
            ks = [np.array(p, float) for p in pts]
            Q = []
            for a, b in zip(ks, ks[1:]):
                m = max(2, int(np.hypot(*(b - a)[:2]) * 1.5))
                Q += [a + (b - a) * k / m for k in range(m)]
            Q.append(ks[-1])
            Q = np.array(Q)
            S, R = Q[:, :2], Q[:, 2]
        # densify
        S = np.concatenate([S, (S[1:] + S[:-1]) / 2])
        R = np.concatenate([R, (R[1:] + R[:-1]) / 2]) * c.scale()
        S = c.tf(S)
        H = np.zeros((c.h, c.w))
        rm = R.max() + 1
        x0, y0 = np.maximum(np.floor(S.min(0) - rm).astype(int), 0)
        x1, y1 = np.ceil(S.max(0) + rm).astype(int) + 1
        x1, y1 = min(x1, c.w), min(y1, c.h)
        if x1 <= x0 or y1 <= y0:
            return H > 0, H
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        D = (X[None] - S[:, 0, None, None]) ** 2 + (Y[None] - S[:, 1, None, None]) ** 2
        q = (R ** 2)[:, None, None] - D
        H[y0:y1, x0:x1] = np.sqrt(np.maximum(q.max(0), 0))
        return H > 0, H
    return Shape(f)


def mask(arr):
    return Shape(lambda c: (arr, None))


def everything():
    return Shape(lambda c: (c.ramp >= 0, None))


def _puff(m):
    """Inflate a mask into a dome (Poisson solve, multigrid initial guess)."""
    ys, xs = np.where(m)
    if len(ys) == 0:
        return np.zeros(m.shape)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sub = np.pad(m[y0:y1, x0:x1], 1).astype(float)

    def solve(M, h2):
        if min(M.shape) > 10:
            H, W = M.shape
            P = np.pad(M, ((0, H % 2), (0, W % 2)))
            C = P.reshape(P.shape[0] // 2, 2, P.shape[1] // 2, 2).mean((1, 3))
            U = solve((C >= 0.5).astype(float), h2 * 4).repeat(2, 0).repeat(2, 1)[:H, :W] * M
            it = 24
        else:
            U = np.zeros(M.shape)
            it = 60
        for _ in range(it):
            Q = np.pad(U, 1)
            U = M * (0.25 * (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]) + h2)
        return U
    u = np.sqrt(solve(sub, 1.0))
    out = np.zeros(m.shape)
    out[y0:y1, x0:x1] = u[1:-1, 1:-1]
    return out


# ---------------------------------------------------------------- noise
def _hash(x, y, s=0):
    x = np.asarray(x).astype(np.int64)
    y = np.asarray(y).astype(np.int64)
    n = (x * 374761393 + y * 668265263 + s * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, scale=8.0, seed=0):
    """Smooth value noise 0..1."""
    x = np.asarray(x, float) / scale
    y = np.asarray(y, float) / scale
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(x, y, scale=16.0, seed=0, oct=3):
    v, a, t = 0, 1.0, 0
    for i in range(oct):
        v = v + a * noise(x, y, scale / 2 ** i, seed + i * 17)
        t += a
        a *= 0.5
    return v / t


# ---------------------------------------------------------------- textures: f(X, Y, v) -> v'
def fur(amp=0.22, dx=1, dy=2, sx=4, sy=5, seed=0, dens=0.75):
    """Short strokes leaning along (dx, dy)."""
    def f(X, Y, v):
        d = np.zeros(X.shape)
        L = max(abs(dx), abs(dy), 1)
        for k in range(L + 1):
            U, V = X - round(dx * k / L), Y - round(dy * k / L)
            row = np.floor(V / sy)
            U2 = U + (row % 2) * (sx // 2)
            col = np.floor(U2 / sx)
            jx = np.floor(_hash(col, row, seed + 1) * sx)
            jy = np.floor(_hash(col, row, seed + 2) * sy)
            on = (U2 - col * sx == jx) & (V - row * sy == jy)
            r = _hash(col, row, seed + 3)
            d = np.where(on & (r < dens), np.where(r < dens * 0.55, -1.0, 1.0), d)
        return v + d * amp
    return f


def scales(amp=0.2, w=4, h=3):
    """Overlapping crescent scales."""
    def f(X, Y, v):
        row = np.floor(Y / h)
        U = np.mod(X + (row % 2) * (w // 2), w)
        V = np.mod(Y, h)
        dark = ((V == h - 1) & (U != 0) & (U != w - 1 if w > 4 else True)) | ((V == h - 2) & (U == 0))
        lite = (V == 0) & (U == w // 2)
        band = np.clip(1.3 - 2.0 * np.abs(v - 0.55), 0.25, 1)
        return v - amp * dark * band + amp * 0.9 * lite * band
    return f


def pebbles(amp=0.22, s=4, seed=0):
    """Croc/ankylosaur style bumpy hide."""
    def f(X, Y, v):
        cx, cy = np.floor(X / s), np.floor(Y / s)
        jx, jy = np.floor(_hash(cx, cy, seed) * (s - 1)), np.floor(_hash(cx, cy, seed + 9) * (s - 1))
        U, V = X - cx * s - jx, Y - cy * s - jy
        return v + amp * ((U == 0) & (V == 0)) - amp * (((U == 1) & (V == 0)) | ((V == 1) & (U >= 0) & (U <= 1)))
    return f


def feathers(amp=0.24, w=6, h=5):
    def f(X, Y, v):
        row = np.floor(Y / h)
        U = np.mod(X + (row % 2) * (w // 2), w) - (w - 1) / 2
        V = np.mod(Y, h)
        edge = np.round(h - 1 - (np.abs(U) / (w / 2)) ** 2 * (h - 2))
        dark = V == edge
        lite = V == edge - 1
        return v - amp * dark + amp * 0.55 * lite * (v > 0.5)
    return f


def rock(size=9, amp=0.5, crack=0.25, seed=0):
    """Voronoi facets: replaces smooth shading with flat planes."""
    def f(X, Y, v):
        gx, gy = np.floor(X / size), np.floor(Y / size)
        best = np.full(X.shape, 1e9)
        sec = np.full(X.shape, 1e9)
        px, py, pid = np.zeros(X.shape), np.zeros(X.shape), np.zeros(X.shape)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                cx, cy = gx + i, gy + j
                qx = (cx + 0.15 + 0.7 * _hash(cx, cy, seed)) * size
                qy = (cy + 0.15 + 0.7 * _hash(cx, cy, seed + 5)) * size
                d = np.hypot(X - qx, (Y - qy) * 1.1)
                closer = d < best
                sec = np.where(closer, best, np.minimum(sec, d))
                best = np.where(closer, d, best)
                px, py = np.where(closer, qx, px), np.where(closer, qy, py)
                pid = np.where(closer, _hash(cx, cy, seed + 11), pid)
        w = v * 0.72 + (pid - 0.5) * amp + 0.17 - ((X - px) + (Y - py)) / size * 0.16
        return np.where(sec - best < 1.0, w - crack, w)
    return f


def bark(amp=0.25, s=3, seed=0):
    def f(X, Y, v):
        n = noise(X + 3 * noise(X, Y, 7, seed + 3), Y, 1.0, seed) * 0
        g = noise(X * 3, Y * 0.6, s * 1.6, seed)
        return v + amp * (g > 0.68) - amp * (g < 0.32) + n
    return f


def grain(amp=0.15, scale=3.0, seed=0):
    def f(X, Y, v):
        n = noise(X, Y, scale, seed)
        return v + amp * (n > 0.72) - amp * (n < 0.28)
    return f


def dither(amp=0.12):
    def f(X, Y, v):
        return v + amp * (np.mod(X + Y, 2) - 0.5)
    return f


# ---------------------------------------------------------------- canvas
def _sh(m, dx, dy, fill=False):
    out = np.full_like(m, fill)
    H, W = m.shape
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    out[yd, xd] = m[ys, xs]
    return out


def grow(m):
    return m | _sh(m, 1, 0) | _sh(m, -1, 0) | _sh(m, 0, 1) | _sh(m, 0, -1)


class Canvas:
    def __init__(self, w, h, flip=False):
        self.w, self.h, self.flip = w, h, flip
        self.ramp = np.full((h, w), -1, np.int16)
        self.lev = np.zeros((h, w), np.int16)
        self.fix = np.zeros((h, w), bool)       # emissive / hand placed: untouched by shading passes
        self.noline = np.zeros((h, w), bool)    # pixels that should not grow an outline
        self.M = np.eye(3)
        self.light = _LF if flip else _L        # right-facing figures get a more frontal light so faces stay lit
        self.anchor = (0, 0)
        yy, xx = np.mgrid[0:h, 0:w]
        self.X, self.Y = xx, yy

    # -- transforms
    @contextmanager
    def at(self, dx=0, dy=0, rot=0, cx=0, cy=0, sx=1, sy=None, shear=0):
        """Move/rotate (deg)/scale/shear about pivot (cx, cy) for everything drawn inside."""
        sy = sx if sy is None else sy
        r = math.radians(rot)
        C, S = math.cos(r), math.sin(r)
        A = np.array([[C * sx, -S * sy + shear, 0], [S * sx, C * sy, 0], [0, 0, 1.0]])
        T1 = np.array([[1, 0, cx + dx], [0, 1, cy + dy], [0, 0, 1.0]])
        T0 = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1.0]])
        old = self.M
        self.M = old @ T1 @ A @ T0
        try:
            yield self
        finally:
            self.M = old

    def scale(self):
        return math.sqrt(abs(self.M[0, 0] * self.M[1, 1] - self.M[0, 1] * self.M[1, 0]))

    def tf(self, V):
        V = np.asarray(V, float)
        W = V @ self.M[:2, :2].T + self.M[:2, 2]
        if self.flip:
            W[:, 0] = self.w - W[:, 0]
        return W

    def pt(self, x, y):
        p = self.tf(np.array([[x + 0.5, y + 0.5]]))[0]
        return int(math.floor(p[0])), int(math.floor(p[1]))

    def ras(self, shape):
        return shape.fn(self)

    # -- drawing
    def part(self, shape, ramp, lo=1, hi=5, amb=0.0, puff=1.0, tex=None, line="sel", shadow=1, flat=None, behind=False, con=1.0,
             fixed=False, tuft=0, tdir=(1, 1), nooutline=False):
        if amb <= -0.25 and hi == 5:
            hi = 3          # limbs on the far side never catch the light
        m, h = self.ras(shape)
        if tuft:
            m = self._tuft(m, tuft, tdir)
            h = None if h is None else h
        if not m.any():
            return m
        ox, oy = self.pt(0, 0)
        if flat is not None:
            L = np.full(m.shape, flat)
        else:
            if h is None or tuft:
                h = _puff(m)
            hp = np.pad(h, 1)
            gx = (hp[1:-1, 2:] - hp[1:-1, :-2]) * 0.5 * puff
            gy = (hp[2:, 1:-1] - hp[:-2, 1:-1]) * 0.5 * puff
            nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
            v = (-gx * self.light[0] - gy * self.light[1] + self.light[2]) * nz
            v = (v + 0.35) / 1.35
            v = 0.55 + (v - 0.55) * con + amb
            if tex is not None:
                for t in (tex if isinstance(tex, (list, tuple)) else [tex]):
                    v = t(self.X - ox, self.Y - oy, v)
            L = np.digitize(v, [0.17, 0.41, 0.74, 0.955]) + 1
            L = np.clip(L, lo, hi)
            L = _despeckle(L, m)
        if behind:
            m = m & (self.ramp < 0)
        else:
            old = self.ramp >= 0
            if shadow and old.any():
                sm = np.zeros_like(m)
                for k in range(1, shadow + 1):
                    sm |= _sh(m, k, k) | _sh(m, 0, k)
                q = sm & ~m & old & ~self.fix
                self.lev[q] = np.maximum(self.lev[q] - 1, 1)
            if line:
                ring = grow(m) & ~m & old
                if line == "sel":
                    dn = ring & (_sh(m, 1, 0) | _sh(m, 0, 1))
                    up = ring & ~dn & ~self.fix
                    self.lev[up] = np.maximum(self.lev[up] - 1, 1)
                    ring = dn
                self.ramp[ring] = RID[ramp]
                self.lev[ring] = 0
        self.ramp[m] = RID[ramp]
        self.lev[m] = L[m]
        self.fix[m] = fixed
        self.noline[m] = nooutline
        return m

    def _tuft(self, m, n, d):
        """Ragged fur/feather silhouette: extend boundary pixels along d."""
        out = m.copy()
        ox, oy = self.pt(0, 0)
        r = _hash(np.floor((self.X - ox)), np.floor((self.Y - oy)), 77)
        edge = m & ~(_sh(m, -1, 0) & _sh(m, 1, 0) & _sh(m, 0, 1) & _sh(m, 0, -1))
        s = edge & (r < 0.33)
        dx = -d[0] if self.flip else d[0]
        L = max(abs(dx), abs(d[1]))
        for k in range(1, n + 1):
            out |= _sh(s, round(dx * k / L), round(d[1] * k / L))
        return out

    def mark(self, shape, ramp=None, d=0, within=None, lev=None):
        """Recolour pixels that are already painted. d shifts their shade level."""
        m, _ = self.ras(shape) if isinstance(shape, Shape) else (shape, None)
        m = m & (self.ramp >= 0) & ~self.fix
        if within is not None:
            m = m & within
        m = m & ((self.lev > 0) if d or ramp else True)
        if ramp:
            self.ramp[m] = RID[ramp]
        if d:
            self.lev[m] = np.clip(self.lev[m] + d, 1, 5)
        if lev is not None:
            self.lev[m] = lev
        return m

    def speckle(self, within, ramp, thresh=0.6, scale=5.0, seed=0, d=0, sx=1.0, sy=1.0):
        """Organic patches (moss, spots) from noise."""
        ox, oy = self.pt(0, 0)
        n = noise((self.X - ox) * sx, (self.Y - oy) * sy, scale, seed)
        return self.mark(n > thresh, ramp, d, within)

    def px(self, x, y, ramp, lev, over=False):
        X, Y = self.pt(x, y)
        if 0 <= X < self.w and 0 <= Y < self.h and not (over and self.ramp[Y, X] < 0):
            self.ramp[Y, X], self.lev[Y, X], self.fix[Y, X] = RID[ramp], lev, True

    def stamp(self, x, y, rows, keys=None, over=False):
        """Hand-drawn pixels, top-left at (x, y); not rotated by transforms, only moved (and mirrored by flip)."""
        X, Y = self.pt(x, y)
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in ". ":
                    continue
                r, l = (keys or {}).get(ch) or KEYS[ch]
                a, b = X + (-i if self.flip else i), Y + j
                if 0 <= a < self.w and 0 <= b < self.h and not (over and self.ramp[b, a] < 0):
                    self.ramp[b, a], self.lev[b, a], self.fix[b, a] = RID[r], l, True

    def line(self, pts, ramp, lev, smooth=False, over=False, fixed=True, w=1):
        V = _spline(pts, False) if smooth else np.array([p[:2] for p in pts], float)
        V = self.tf(V + 0.5)
        for a, b in zip(V, V[1:]):
            x0, y0, x1, y1 = math.floor(a[0]), math.floor(a[1]), math.floor(b[0]), math.floor(b[1])
            n = max(abs(x1 - x0), abs(y1 - y0), 1)
            for k in range(n + 1):
                x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
                for j in range(w):
                    yy = y + j
                    if 0 <= x < self.w and 0 <= yy < self.h and not (over and self.ramp[yy, x] < 0):
                        self.ramp[yy, x], self.lev[yy, x], self.fix[yy, x] = RID[ramp], lev, fixed

    def tooth(self, x, y, l=3, w=2, dx=0, ramp="bone", up=False):
        """Little fang/claw pointing down (or up)."""
        s = -1 if up else 1
        self.part(poly([(x, y), (x + w, y), (x + w / 2 + dx, y + s * l)]), ramp, lo=3, line=None, shadow=0, amb=0.2)

    def blit(self, o, x, y, d=0, ramp=None, mirror=False):
        """Paste another canvas (e.g. a prop) with its top-left at (x, y); d shifts shade, ramp recolours."""
        R, L, F = (a[:, ::-1] if mirror else a for a in (o.ramp, o.lev, o.fix))
        x, y = int(x), int(y)
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + o.w, self.w), min(y + o.h, self.h)
        if x1 <= x0 or y1 <= y0:
            return
        s = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x))
        t = (slice(y0, y1), slice(x0, x1))
        m = R[s] >= 0
        self.ramp[t] = np.where(m, RID[ramp] if ramp else R[s], self.ramp[t])
        self.lev[t] = np.where(m, np.clip(L[s] + d, 0, 5), self.lev[t])
        self.fix[t] = np.where(m, F[s], self.fix[t])

    def fill(self, m, ramp, lev):
        """Flat paint a boolean mask; lev may be an array."""
        self.ramp[m] = RID[ramp]
        self.lev[m] = lev[m] if isinstance(lev, np.ndarray) else lev

    def bands(self, v, ramp, within=None, dith=0.6):
        """Quantise a 0..5 field into ramp levels with ordered (Bayer) dithering between bands."""
        B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47
        L = np.clip(np.floor(v + 0.5 + dith * B[self.Y % 4, self.X % 4]), 0, 5).astype(int)
        m = np.ones(L.shape, bool) if within is None else within
        self.fill(m, ramp, L)

    # -- finishing
    def rim(self, ramp, lev=4, side=1, amount=1.0):
        """Coloured back light on the right-hand (side=1) silhouette edge."""
        m = self.ramp >= 0
        e = m & ~_sh(m, -side, 0) & _sh(m, side, 0) & ~self.fix & ~self.noline
        e &= _hash(self.X, self.Y // 3, 5) < amount
        self.ramp[e] = RID[ramp]
        self.lev[e] = lev

    def ground_shade(self, y0, y1, d=-1):
        """Darken the lower part of the figure for weight."""
        m = (self.Y >= y0) & (self.Y < y1) & ~self.fix & (self.ramp >= 0) & (self.lev > 1)
        self.lev[m] += d

    def finish(self, outline=True, clean=True, lev=0):
        m = self.ramp >= 0
        if clean:
            nb = _sh(m, 1, 0).astype(int) + _sh(m, -1, 0) + _sh(m, 0, 1) + _sh(m, 0, -1)
            lone = m & (nb == 0) & ~self.fix & ~self.noline
            self.ramp[lone] = -1
            m = self.ramp >= 0
        if outline:
            src = m & ~self.noline
            for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
                q = (self.ramp < 0) & _sh(src, dx, dy)
                r = _sh(self.ramp, dx, dy, -1)
                self.ramp[q] = r[q]
                self.lev[q] = lev
        return self

    def rgba(self):
        out = np.zeros((self.h, self.w, 4), np.uint8)
        m = self.ramp >= 0
        out[m, :3] = LUT[self.ramp[m], self.lev[m]]
        out[m, 3] = 255
        return out

    def image(self):
        return Image.fromarray(self.rgba(), "RGBA")


def _despeckle(L, m):
    """Replace single-pixel shade islands with their neighbours."""
    same = np.zeros(L.shape, int)
    A = np.where(m, L, -9)
    N = [_sh(A, dx, dy, -9) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1))]
    for n in N:
        same += n == A
    lone = m & (same == 0)
    out = L.copy()
    st = np.stack(N[:4])
    out[lone] = np.max(st, 0)[lone]
    out[lone & (out < 0)] = L[lone & (out < 0)]
    return out


def sheet(images, width=1560, scale=4, pad=6, bg=(58, 60, 78), labels=None):
    """Contact sheet for eyeballing: images flow into rows of at most `width` pixels, bottoms aligned."""
    from PIL import ImageDraw
    lab = 10 if labels else 0
    rows, row, x = [], [], pad
    for k, im in enumerate(images):
        if row and x + im.width * scale + pad > width:
            rows.append(row)
            row, x = [], pad
        row.append((k, x))
        x += im.width * scale + pad
    rows.append(row)
    hs = [max(images[k].height for k, _ in r) * scale + pad + lab for r in rows]
    S = Image.new("RGB", (width, sum(hs) + pad), bg)
    d = ImageDraw.Draw(S)
    y = pad
    for r, h in zip(rows, hs):
        for k, x in r:
            im = images[k].convert("RGBA")
            big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
            S.paste(big, (x, y + h - pad - lab - big.height), big)
            if labels:
                d.text((x, y + h - pad - lab), labels[k], fill=(220, 220, 220))
        y += h
    return S
