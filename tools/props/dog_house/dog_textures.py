"""Paints the dog house's trim sheet (colour + normal) with the kids house's board painter. Runs inside Blender."""
import numpy as np

import gen_textures as gt
import layout as L


def siding(h, w, seed, tone):
    """A lapped cedar board: in the shadow of the board above along its top, a dark line under its bottom edge."""
    col, hgt = gt.board(h, w, np.array((206, 139, 82)) * tone, seed, groove=2, amount=.11, knots=3, edge=.08)
    t = ((np.arange(h) + .5) / h)[:, None]
    col *= (1 - .38 * np.clip((t - .84) / .16, 0, 1) ** 1.5 + .05 * (1 - t))[..., None]
    return col, hgt + 5 * (1 - t)


def shingles(h, w, seed):
    """One course of weathered cedar shingles, 7-12 cm wide."""
    r = gt.rng(seed)
    cols = [(150, 117, 94), (168, 132, 106), (133, 106, 88), (181, 148, 124), (143, 121, 106), (160, 121, 92)]
    edges = [0]
    while edges[-1] < w - 150:
        edges.append(edges[-1] + int(r.integers(56, 96)))
    edges += [(edges[-1] + w) // 2, w]
    col, hgt = gt.board(h, w, (255, 255, 255), seed, groove=0, amount=.04, knots=0, edge=0)
    yy = (np.arange(h) / h)[:, None]
    for x0, x1 in zip(edges, edges[1:]):
        q, sl = x1 - x0, slice(x0, x1)
        streak = gt.noise(h, q, 3, max(2, q // 7), seed + x0)                # the grain runs up the slope
        tint = np.array(cols[r.integers(len(cols))]) / 255 * r.uniform(.92, 1.08)
        col[:, sl] *= tint * (.86 + .28 * streak)[..., None]
        ex = np.arange(q) + .5
        ex = np.minimum(ex, q - ex)[None, :]
        col[:, sl] *= (1 - .62 * np.clip(1 - ex / 2.6, 0, 1))[..., None]
        hgt[:, sl] += r.uniform(-1.5, 1.5) - 4 * np.clip(1 - ex / 4., 0, 1) ** 2
    col *= (1 - .42 * np.clip((yy - .74) / .26, 0, 1) ** 1.5)[..., None]     # shadow of the course above
    col *= (1 + .10 * np.exp(-((yy - .05) / .05) ** 2))[..., None]
    return col, hgt


def stone(h, w, seed, joints):
    n = gt.noise(h, w, 4, 40, seed) * .5 + gt.noise(h, w, 16, 180, seed + 1) * .3 + gt.noise(h, w, h // 2, w // 2, seed + 2) * .35
    n = (n - n.mean()) / n.std()
    col = np.ones((h, w, 3)) * np.array((158, 143, 126)) / 255 * (1 + .07 * n)[..., None]
    hgt = n * .9
    e = np.minimum(np.arange(h) + .5, h - np.arange(h) - .5)[:, None]
    edge = np.clip(1 - e / 6, 0, 1)
    if joints:
        k = w // joints
        x = np.arange(w) % k + .5
        tone = np.repeat(gt.rng(seed).uniform(.86, 1.08, joints), k)[:w]
        col *= tone[None, :, None]
        edge = np.maximum(edge, np.clip(1 - np.minimum(x, k - x)[None, :] / 5, 0, 1))
    col *= (1 - (.6 if joints else .18) * edge ** 1.5)[..., None]
    return col, hgt - 5 * edge ** 2


def plaid(h, w):
    """Brown check, the same over and over both ways, so rows of it join."""
    x, y = np.arange(w) % 64 / 64, (np.arange(h) / h)
    band = lambda t: .5 * ((t > .1) & (t < .45)) + .9 * ((t > .68) & (t < .74))
    v = np.clip(band(x)[None, :] * .5 + band(y)[:, None] * .5, 0, 1)[..., None]
    col = np.array([.74, .67, .57]) * (1 - v) + np.array([.22, .15, .11]) * v
    weave = ((np.arange(w)[None, :] + np.arange(h)[:, None]) % 3 == 0) * 1.0
    return col * (1 - .08 * weave)[..., None], weave * .6


def run(folder):
    S = L.SIZE
    col, hgt = np.zeros((S, S, 3)), np.zeros((S, S))
    seed = 23
    for name, (y0, n, p) in L.STRIPS.items():
        if name in ("deck", "ridge"):
            continue
        for i in range(n):
            seed += 41
            if name == "siding":
                c, h = siding(p, S, seed, (1.0, .93, 1.06, .97)[i])
            elif name == "shingle":
                c, h = shingles(p, S, seed)
            elif name == "cedar":
                c, h = gt.board(p, S, (198, 132, 76), seed, groove=0, amount=.11, knots=3, edge=.10)
            elif name == "white_s":
                c, h = gt.board(p, S, (238, 235, 228), seed, groove=0, amount=.018, knots=1, edge=.02)
            elif name == "metal":
                c, h = gt.board(p, S, (38, 29, 23), seed, groove=0, amount=.06, knots=0, edge=.25)
            elif name == "plaid":
                c, h = plaid(p, S)
            else:
                c, h = stone(p, S, seed, 4 if name == "course" else 0)
            col[y0 + i * p:y0 + (i + 1) * p], hgt[y0 + i * p:y0 + (i + 1) * p] = c, h
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * .5
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * .5
    for y0, n, p in L.STRIPS.values():                       # no slope across two strips
        dy[y0], dy[y0 + n * p - 1] = dy[y0 + 1], dy[y0 + n * p - 2]
    nor = np.dstack([-dx * .5, -dy * .5, np.ones_like(dx)])
    nor /= np.linalg.norm(nor, axis=2, keepdims=True)
    gt.save("dog-house_diff.jpg", np.clip(col, 0, 1), folder, "JPEG", "sRGB")
    gt.save("dog-house_nor.png", nor * .5 + .5, folder, "PNG", "Non-Color")
