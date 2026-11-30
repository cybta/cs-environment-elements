"""Paints the kids house trim sheet (colour + normal) and the cutout sheet. Runs inside Blender."""
import os
import numpy as np
import bpy
import layout as L


def rng(seed):
    return np.random.default_rng(seed)


def noise(h, w, fy, fx, seed):
    """Smooth value noise, periodic both ways, 0..1."""
    g = rng(seed).random((fy, fx))
    y = np.arange(h) * fy / h
    x = np.arange(w) * fx / w
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    ty, tx = y - y0, x - x0
    ty, tx = (ty * ty * (3 - 2 * ty))[:, None], (tx * tx * (3 - 2 * tx))[None, :]
    y1, x1 = (y0 + 1) % fy, (x0 + 1) % fx
    a = g[np.ix_(y0, x0)] * (1 - tx) + g[np.ix_(y0, x1)] * tx
    b = g[np.ix_(y1, x0)] * (1 - tx) + g[np.ix_(y1, x1)] * tx
    return a * (1 - ty) + b * ty


def grain(h, w, seed):
    """Long wood grain along U, about -1..1."""
    n = (noise(h, w, max(2, h // 4), 10, seed) * .45
         + noise(h, w, max(2, h // 2), 26, seed + 1) * .35
         + noise(h, w, max(2, h // 10), 5, seed + 2) * .5)
    return (n - n.mean()) / (n.std() + 1e-6) * .5


def board(h, w, color, seed, groove=3, amount=.05, knots=2, edge=.06, worn=0.0):
    """One board: colour (h, w, 3) and height in px."""
    r = rng(seed)
    g = grain(h, w, seed)
    yy = np.arange(h)[:, None] + .5
    xx = np.arange(w)[None, :]
    col = np.ones((h, w, 3)) * np.array(color) / 255.0
    col *= (1 + amount * g)[..., None]
    broad = noise(h, w, 2, 7, seed + 5) - .5
    col *= (1 + .07 * broad)[..., None]
    hgt = .5 * g
    for _ in range(knots):
        kx, ky = r.random() * w, h * (.25 + .5 * r.random())
        rx, ry = r.uniform(9, 17), r.uniform(4, 7)
        dx = np.abs(xx - kx)
        dx = np.minimum(dx, w - dx)
        d = np.sqrt((dx / rx) ** 2 + ((yy - ky) / ry) ** 2)
        k = np.clip(1.15 - d, 0, 1)
        ring = np.exp(-((d - 1.25) / .35) ** 2)
        col *= (1 - .16 * k - .06 * ring)[..., None]
    if worn:
        m = np.clip((noise(h, w, 4, 40, seed + 8) - .62) * 5, 0, 1) * worn
        m = m * (.6 + .4 * np.clip(g, 0, 1))
        col = col * (1 - m[..., None]) + np.array([.58, .48, .38]) * m[..., None]
    e = np.minimum(yy, h - yy)
    if groove:
        dark = np.clip(1 - e / groove, 0, 1)
        rim = np.exp(-((e - groove - 2.5) / 2.0) ** 2)
        shade = (1 - .55 * dark) * (1 + edge * rim)
        hgt = hgt - 4 * np.clip(1 - e / (groove + 3), 0, 1) ** 2
    else:
        shade = 1 + edge * np.exp(-(e / 2.2) ** 2)
        hgt = hgt - 3.5 * np.clip(1 - e / 5.0, 0, 1) ** 2
    return col * shade[..., None], hgt


def shingles(h, w, seed):
    r = rng(seed)
    cols = [(218, 141, 107), (223, 149, 115), (210, 131, 98), (214, 136, 103), (228, 156, 123)]
    grey = [(160, 130, 114), (149, 121, 108), (174, 134, 113)]
    widths, total = [], 0
    while total < w - 190:
        q = int(r.integers(76, 138))
        widths.append(q)
        total += q
    widths.append(w - total)
    col, hgt = board(h, w, (255, 255, 255), seed, groove=0, amount=.05, knots=0, edge=0)
    yy = (np.arange(h) / h)[:, None]
    x = 0
    for q in widths:
        weathered = r.random() < .26
        c = np.array(grey[r.integers(len(grey))] if weathered else cols[r.integers(len(cols))]) / 255.
        c = c * r.uniform(.96, 1.04)
        sl = slice(x, x + q)
        tint = np.ones((h, q, 3)) * c
        if weathered:                                    # patchy, orange showing through
            m = np.clip((noise(h, q, 5, 5, seed + x) - .5) * 2.2, 0, 1)[..., None] * .5
            tint = tint * (1 - m) + np.array([.80, .50, .37]) * m
        else:
            m = np.clip((noise(h, q, 6, 4, seed + x) - .7) * 3, 0, 1)[..., None] * .3
            tint = tint * (1 - m) + np.array([.60, .42, .35]) * m
        col[:, sl] *= tint
        ex = np.arange(q) + .5
        ex = np.minimum(ex, q - ex)[None, :]
        gap = np.clip(1 - ex / 2.4, 0, 1)
        col[:, sl] *= (1 - .6 * gap)[..., None]
        hgt[:, sl] += r.uniform(-.8, .8) - 4 * np.clip(1 - ex / 4., 0, 1) ** 2
        x += q
    col *= (1 - .30 * np.clip((yy - .72) / .28, 0, 1) ** 1.5)[..., None]     # shadow of course above
    col *= (1 + .07 * np.exp(-((yy - .05) / .04) ** 2))[..., None]
    return col, hgt


def sheet():
    S = L.SIZE
    col, hgt = np.zeros((S, S, 3)), np.zeros((S, S))
    kinds = {
        "siding": ((100, 141, 144), dict(groove=3, amount=.07, knots=2, edge=.10)),
        "white": ((238, 234, 227), dict(groove=0, amount=.018, knots=2, edge=.02)),
        "white_s": ((240, 236, 229), dict(groove=0, amount=.018, knots=2, edge=.02)),
        "deck": ((232, 226, 216), dict(groove=2, amount=.028, knots=2, edge=.02, worn=.07)),
        "soffit": ((208, 121, 86), dict(groove=2, amount=.05, knots=1, edge=.06)),
        "tongue": ((228, 196, 116), dict(groove=2, amount=.05, knots=1, edge=.06)),
        "yellow": ((231, 199, 119), dict(groove=0, amount=.045, knots=2, edge=.06)),
        "box": ((164, 138, 118), dict(groove=0, amount=.12, knots=3, edge=.08)),
        "metal": ((62, 62, 66), dict(groove=0, amount=.05, knots=0, edge=.25)),
        "ridge": ((222, 146, 112), dict(groove=0, amount=.05, knots=1, edge=.06)),
    }
    seed = 11
    for name, (y0, n, p) in L.STRIPS.items():
        for i in range(n):
            seed += 37
            if name == "shingle":
                c, h = shingles(p, S, seed)
            else:
                base, kw = kinds[name]
                tone = 1 + .05 * (rng(seed).random() - .5) * 2 * (n > 1)
                c, h = board(p, S, np.array(base) * tone, seed, **kw)
            col[y0 + i * p:y0 + (i + 1) * p] = c
            hgt[y0 + i * p:y0 + (i + 1) * p] = h
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * .5
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * .5
    for y0, n, p in L.STRIPS.values():       # no slope across two strips
        dy[y0] = dy[y0 + 1]
        dy[y0 + n * p - 1] = dy[y0 + n * p - 2]
    nor = np.dstack([-dx * .55, -dy * .55, np.ones_like(dx)])
    nor /= np.linalg.norm(nor, axis=2, keepdims=True)
    return np.clip(col, 0, 1), nor * .5 + .5


# ---------------------------------------------------------------- cutout sheet
class Canvas:
    def __init__(self, w, h):
        self.c = np.zeros((h, w, 3)) + np.array([.22, .36, .13])
        self.a = np.zeros((h, w))
        self.y, self.x = np.mgrid[0:h, 0:w].astype(float)

    def stamp(self, box, fn):
        """fn(x, y) -> (colour, alpha) on the pixels of box."""
        x0, y0, x1, y1 = [int(v) for v in box]
        x0, y0 = max(0, x0), max(0, y0)
        sl = (slice(y0, max(y0, y1)), slice(x0, max(x0, x1)))
        if self.x[sl].size == 0:
            return
        c, a = fn(self.x[sl], self.y[sl])
        self.c[sl] = self.c[sl] * (1 - a[..., None]) + c * a[..., None]
        self.a[sl] = np.maximum(self.a[sl], a)


def clip_box(b, rect):
    return (max(b[0], rect[0] + 2), max(b[1], rect[1] + 2), min(b[2], rect[2] - 2), min(b[3], rect[3] - 2))


def leaf(cv, rect, cx, cy, rad, r):
    """Round scalloped geranium leaf with fan veins."""
    rot = r.uniform(0, 6.28)
    base = np.array([[.24, .42, .13], [.31, .50, .17], [.20, .36, .11], [.38, .55, .20]][r.integers(4)])
    sq = r.uniform(.72, 1)

    def fn(x, y):
        dx, dy = (x - cx), (y - cy) / sq
        d = np.hypot(dx, dy) / rad
        th = np.arctan2(dy, dx) + rot
        edge = .93 + .07 * np.abs(np.cos(th * 5.5))
        notch = np.clip(1 - np.abs((th % 6.283) - 3.14) / .22, 0, 1)
        a = np.clip((edge - .55 * notch - d) * rad / 1.5, 0, 1)
        vein = np.clip(1 - np.abs(np.sin(th * 3.5)) * d * rad / 2.2, 0, 1) * (d > .06)
        c = base * (0.72 + .42 * d)[..., None] * (1 + .30 * vein)[..., None]
        c *= (1 - .30 * np.clip((d - edge + .08) / .08, 0, 1))[..., None]
        zone = np.exp(-((d - .58) / .12) ** 2)
        c *= (1 - .16 * zone)[..., None]
        return np.clip(c * (1 + .25 * (dy / rad))[..., None], 0, 1), a
    cv.stamp(clip_box((cx - rad - 2, cy - rad - 2, cx + rad + 3, cy + rad + 3), rect), fn)


def petals(cv, rect, cx, cy, size, shade, r):
    rot = r.uniform(0, 6.28)
    base = np.array([.84, .07, .09]) * shade + np.array([.05, .02, .02]) * r.random()

    def fn(x, y):
        dx, dy = x - cx, y - cy
        d, th = np.hypot(dx, dy) / size, np.arctan2(dy, dx) + rot
        edge = .66 + .34 * np.abs(np.cos(th * 2.5)) ** .5
        a = np.clip((edge - d) * size / 1.2, 0, 1)
        c = base * (.62 + .5 * d)[..., None]
        c *= (1 - .35 * np.clip((d - edge + .16) / .16, 0, 1))[..., None]
        return np.clip(c, 0, 1), a
    cv.stamp(clip_box((cx - size - 2, cy - size - 2, cx + size + 3, cy + size + 3), rect), fn)


def umbel(cv, rect, cx, cy, rad, r, n=70):
    pts = []
    for _ in range(n):
        t, q = r.uniform(0, 6.28), np.sqrt(r.random())
        pts.append((q, np.cos(t) * q, np.sin(t) * q))
    for q, px, py in sorted(pts, reverse=True):          # outer florets first
        shade = .62 + .34 * (1 - q) + .16 * py
        petals(cv, rect, cx + px * rad * .80, cy + py * rad * .74, rad * .24, shade, r)


def stroke(cv, pts, width, r, color=(.90, .90, .86)):
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        len2 = (bx - ax) ** 2 + (by - ay) ** 2 + 1e-6

        def fn(x, y):
            t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / len2, 0, 1)
            d = np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))
            grit = r.random(x.shape) * .55 + .45
            return np.ones(x.shape + (3,)) * np.array(color), np.clip((width - d) / 1.2, 0, 1) * grit
        pad = width + 2
        cv.stamp((min(ax, bx) - pad, min(ay, by) - pad, max(ax, bx) + pad, max(ay, by) + pad), fn)


def circle(cx, cy, rx, ry=None, n=22, wob=0, r=None):
    t = np.linspace(0, 6.283, n)
    k = 1 + (wob * (r.random(n) - .5) if wob else 0)
    return list(zip(cx + np.cos(t) * rx * k, cy + np.sin(t) * (ry or rx) * k))


def chalkboard(cv):
    x0, y0, x1, y1 = L.CHALK
    r = rng(5)
    h, w = y1 - y0, x1 - x0
    dust = noise(h, w, 4, 6, 3) * .05 + noise(h, w, 12, 20, 4) * .035
    streak = np.clip(noise(h, w, 3, 40, 9) - .6, 0, 1) * .05
    cv.c[y0:y1, x0:x1] = np.array([.165, .17, .18]) + (dust + streak)[..., None]
    cv.a[y0:y1, x0:x1] = 1

    def s(p, wd=2.2):
        stroke(cv, p, wd, r)

    # girl: head, curls, dress, arms, legs
    s(circle(130, 205, 27, 29))
    for a in np.linspace(-.35, 3.5, 9):
        s(circle(130 + 31 * np.cos(a), 210 + 32 * np.sin(a), 9, n=10), 1.8)
    s(circle(120, 210, 2.5, n=7))
    s(circle(140, 210, 2.5, n=7))
    s([(117, 196), (123, 190), (131, 188), (138, 190), (143, 197)])
    s([(122, 175), (98, 92), (162, 92), (138, 175), (122, 175)])
    s([(119, 162), (92, 150), (84, 176)])
    s([(141, 162), (170, 148), (182, 172)])
    for hx, hy in ((84, 176), (182, 172)):
        for q in (-6, 0, 6):
            s([(hx, hy), (hx + q, hy + 11)], 1.6)
    s([(118, 92), (116, 48), (103, 45)])
    s([(142, 92), (144, 48), (157, 45)])
    s([(108, 120), (118, 113), (128, 120), (138, 113), (150, 120)], 1.6)
    # sun
    s(circle(395, 225, 36, wob=.06, r=r))
    for a in np.linspace(0, 6.283, 13)[:-1]:
        s([(395 + np.cos(a) * 47, 225 + np.sin(a) * 47), (395 + np.cos(a) * 69, 225 + np.sin(a) * 69)])
    # grass and a flower
    x = 232
    while x < 470:
        hh = r.uniform(14, 34)
        s([(x, 42), (x + 4, 42 + hh), (x + 11, 42)], 1.8)
        x += r.uniform(12, 24)
    s([(300, 42), (302, 100)], 1.8)
    for a in np.linspace(0, 6.283, 6)[:-1]:
        s(circle(302 + 11 * np.cos(a), 110 + 11 * np.sin(a), 7, n=9), 1.6)


def decal():
    w, h = L.DECAL
    cv = Canvas(w, h)
    r = rng(21)
    chalkboard(cv)
    x0, y0, x1, y1 = L.FOLIAGE
    for _ in range(150):
        cx = r.uniform(x0 + 26, x1 - 26)
        top = y0 + 225 + 45 * np.sin((cx - x0) / 37.0)
        leaf(cv, L.FOLIAGE, cx, r.uniform(y0 + 10, top), r.uniform(18, 36), r)
    x0, y0, x1, y1 = L.TRAIL
    for _ in range(46):
        cy = r.uniform(y0 + 22, y1 - 20)
        half = 100 * (cy - y0) / (y1 - y0) + 10
        leaf(cv, L.TRAIL, (x0 + x1) / 2 + r.uniform(-half, half), cy, r.uniform(15, 26), r)
    for u in L.UMBELS:
        x0, y0, x1, y1 = u
        cv.c[y0:y1, x0:x1] = (.55, .04, .06)
        umbel(cv, u, (x0 + x1) / 2, (y0 + y1) / 2, 78, r)
    return np.dstack([np.clip(cv.c, 0, 1), cv.a])


def save(name, arr, folder, fmt, colorspace):
    h, w = arr.shape[:2]
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :arr.shape[2]] = arr
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, w, h, alpha=arr.shape[2] == 4)
    img.colorspace_settings.name = colorspace
    img.alpha_mode = 'CHANNEL_PACKED' if arr.shape[2] == 4 else 'NONE'
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw, img.file_format = os.path.join(folder, name), fmt
    img.save()
    bpy.data.images.remove(img)


def run(folder):
    c, n = sheet()
    save("kids-house_diff.jpg", c, folder, 'JPEG', 'sRGB')
    save("kids-house_nor.png", n, folder, 'PNG', 'Non-Color')
    save("kids-house_decal.png", decal(), folder, 'PNG', 'sRGB')


if __name__ == "__main__":
    import sys
    run(sys.argv[sys.argv.index("--") + 1])
