"""Shape-to-pixels engine for cards, icons and UI.

Shapes are built supersampled in a motif-local space (roughly -20..20, y down), then `paint`
inflates them into a height field, lights it from the top-left and quantises to a 6-tone ramp
[outline, shadow, dark, mid, light, highlight] with a 1px tinted outline.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
import palette

SS = 4
RAMPS = dict(palette.RAMPS)
def _mix(*refs): return tuple(palette.RAMPS[r][i] for r, i in refs)
RAMPS.update(
    green=RAMPS["fern"], orange=RAMPS["ember"], purple=RAMPS["violet"], brown=RAMPS["fur"], void=RAMPS["night"], dark=RAMPS["ash"],
    ice=_mix(("blue", 0), ("blue", 2), ("blue", 3), ("blue", 4), ("blue", 5), ("bone", 5)),
    white=_mix(("steel", 0), ("steel", 2), ("steel", 3), ("steel", 4), ("steel", 5), ("bone", 5)),
    ivory=_mix(("bone", 0), ("bone", 2), ("bone", 3), ("bone", 4), ("bone", 5), ("bone", 5)),
    fire=_mix(("red", 1), ("ember", 2), ("ember", 3), ("ember", 4), ("ember", 5), ("bone", 5)),
    toxic=_mix(("fern", 0), ("fern", 2), ("fern", 3), ("fern", 4), ("fern", 5), ("bone", 5)),
    glow=_mix(("ember", 2), ("ember", 3), ("ember", 4), ("ember", 5), ("bone", 5), ("bone", 5)),
)


def rgb(h):
    if isinstance(h, str): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(h[:3])


def ramp(r):
    return [rgb(x) for x in (RAMPS[r] if isinstance(r, str) else r)]


def tone(r, i): return ramp(r)[i]


def smooth(pts, closed=False, n=10):
    P = [np.array(p, float) for p in pts]; out = []; m = len(P)
    if m < 3 and not closed: closed = False
    for i in range(m if closed else m - 1):
        g = (lambda k: P[k % m]) if closed else (lambda k: P[min(max(k, 0), m - 1)])
        p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2)
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)))
    if not closed: out.append(tuple(P[-1]))
    return out


class Cv:
    """RGBA pixel canvas plus a movable motif-space transform."""

    def __init__(self, w, h, ox=None, oy=None, s=1., rot=0., flip=False):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)
        self.at(w / 2 if ox is None else ox, h / 2 if oy is None else oy, s, rot, flip)

    def at(self, ox, oy, s=1., rot=0., flip=False):
        self.ox, self.oy, self.s, self.rot, self.flip = ox, oy, s, math.radians(rot), flip
        return self

    def sub(self, dx, dy, s=1., rot=0, flip=False):
        """Context: draw something at a nested transform."""
        x, y = self.T(dx, dy); old = (self.ox, self.oy, self.s, self.rot, self.flip); me = self

        class _:
            def __enter__(_s): me.at(x, y, old[2] * s, math.degrees(old[3]) + rot, old[4] ^ flip); return me
            def __exit__(_s, *a): me.ox, me.oy, me.s, me.rot, me.flip = old
        return _()

    @property
    def small(self): return self.s < .62

    def T(self, x, y):
        c, s = math.cos(self.rot), math.sin(self.rot)
        x, y = x * c - y * s, x * s + y * c
        if self.flip: x = -x
        return self.ox + x * self.s, self.oy + y * self.s

    # ---- masks (supersampled bool arrays)
    def P(self, pts):
        im = Image.new("L", (self.w * SS, self.h * SS))
        ImageDraw.Draw(im).polygon([(x * SS - .5, y * SS - .5) for x, y in (self.T(*p) for p in pts)], fill=1, outline=1)
        return np.array(im, bool)

    def B(self, pts): return self.P(smooth(pts, True))

    def E(self, x, y, rx, ry=None, rot=0):
        ry = rx if ry is None else ry; r = math.radians(rot)
        return self.P([(x + rx * math.cos(t) * math.cos(r) - ry * math.sin(t) * math.sin(r),
                        y + rx * math.cos(t) * math.sin(r) + ry * math.sin(t) * math.cos(r)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)])

    def R(self, x0, y0, x1, y1): return self.P([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

    def L(self, pts, *w, curve=True):
        """Stroke through pts; widths are interpolated along it."""
        q = smooth(pts, n=14) if curve and len(pts) > 2 else [tuple(np.array(a) + (np.array(b) - np.array(a)) * t) for a, b in zip(pts, pts[1:]) for t in np.linspace(0, 1, 14)]
        ws = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(w)) if len(w) > 1 else [0], w)
        im = Image.new("L", (self.w * SS, self.h * SS)); d = ImageDraw.Draw(im); prev = None
        for p, wd in zip(q, ws):
            x, y = self.T(*p); x *= SS; y *= SS; r = max(wd * self.s * SS / 2, 1.2)
            d.ellipse([x - r, y - r, x + r, y + r], fill=1)
            if prev: d.line([prev, (x, y)], fill=1, width=int(max(1, 2 * r)))
            prev = (x, y)
        return np.array(im, bool)

    def ring(self, x, y, rx, ry, w): return self.E(x, y, rx, ry) & ~self.E(x, y, max(.1, rx - w), max(.1, ry - w))

    def arc(self, x, y, r, a0, a1, w, w1=None, ry=None):
        t = np.radians(np.linspace(a0, a1, 16)); ry = r if ry is None else ry
        return self.L([(x + r * math.cos(k), y + ry * math.sin(k)) for k in t], w, *([] if w1 is None else [w1]))

    def down(self, m, th=.5):
        return m.reshape(self.h, SS, self.w, SS).mean((1, 3)) >= th

    # ---- painting
    def put(self, nm, col, a=255):
        """Set native mask to a colour; a<255 blends."""
        col = np.array(rgb(col))
        if a >= 255: self.a[nm, :3] = col; self.a[nm, 3] = 255
        else:
            k = a / 255; b = self.a[nm].astype(float)
            b[:, :3] = b[:, :3] * (1 - k) + col * k if len(b) else b[:, :3]
            b[:, 3] = np.maximum(b[:, 3], a); self.a[nm] = b.astype(np.uint8)

    def flat(self, m, col, a=255, th=.5): self.put(self.down(m, th), col, a); return self

    def edge(self, m, col, th=.5):
        n = self.down(m, th); self.put(nd.binary_dilation(n) & ~n, col); return self

    def lum(self, m, r=None, soft=1.):
        d = nd.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1] / SS
        r = min(d.max(), r * self.s if r else 1e9) or 1
        t = np.clip(d / r, 0, 1)
        h = nd.gaussian_filter(r * np.sqrt(1 - (1 - t) ** 2) * SS, soft * SS * min(1, self.s + .3))
        gy, gx = np.gradient(h); n = np.sqrt(gx * gx + gy * gy + 1)
        return (-gx * -.5 + -gy * -.68 + .54) / n / 1.0

    def paint(self, m, r="stone", rr=None, out=True, light=0., soft=.8, lo=1, hi=5, outc=None, th=.5):
        """Shade mask with a ramp. rr = bevel radius (None = fully round)."""
        R = ramp(r); n = self.down(m, th)
        if not n.any(): return self
        if out:
            self.put(nd.binary_dilation(n) & ~n, R[0] if outc is None else outc)
        l = self.lum(m, rr, soft) * m
        w = m.reshape(self.h, SS, self.w, SS).mean((1, 3)); L = l.reshape(self.h, SS, self.w, SS).mean((1, 3)) / np.maximum(w, .01) + light
        i = np.clip(1 + np.digitize(L, [.12, .45, .74, .93]), lo, hi)
        for k in range(1, 6): self.put(n & (i == k), R[k])
        return self

    def dot(self, x, y, col, a=255):
        x, y = self.T(x, y); x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            m = np.zeros((self.h, self.w), bool); m[y, x] = 1; self.put(m, col, a)
        return self

    def shine(self, x, y, r=1.6, col=(255, 255, 255)): return self.flat(self.E(x, y, r, r * .75, -35), col)

    # ---- whole-image helpers
    def img(self): return Image.fromarray(self.a, "RGBA")

    def over(self, other, x=0, y=0):
        im = self.img(); im.alpha_composite(other if isinstance(other, Image.Image) else other.img(), (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))
        self.a = np.array(im); return self

    def outline_all(self, col, a=255):
        n = self.a[..., 3] > 0; self.put(nd.binary_dilation(n) & ~n, col, a); return self


def star_pts(n, r0, r1, rot=-90, cx=0, cy=0):
    return [(cx + (r0 if i % 2 == 0 else r1) * math.cos(math.radians(rot + i * 180 / n)),
             cy + (r0 if i % 2 == 0 else r1) * math.sin(math.radians(rot + i * 180 / n))) for i in range(2 * n)]


def sheet(ims, cols, scale=4, pad=4, bg=(46, 42, 60), labels=None, fscale=1):
    from PIL import ImageFont
    W = max(i.width for i in ims) + pad; H = max(i.height for i in ims) + pad + (8 if labels else 0)
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGBA", (W * cols + pad, H * rows + pad), bg + (255,)); d = ImageDraw.Draw(s); d.fontmode = "1"
    import pathlib
    F = ImageFont.truetype(str(pathlib.Path(__file__).resolve().parents[2] / "godot/assets/fonts/body.ttf"), 8)
    for k, im in enumerate(ims):
        x, y = pad + k % cols * W, pad + k // cols * H
        s.alpha_composite(im.convert("RGBA"), (x, y))
        if labels: d.text((x, y + H - pad - 8), str(labels[k])[:int(W / 3.6)], font=F, fill=(200, 200, 220))
    return s.resize((s.width * scale, s.height * scale), 0)
