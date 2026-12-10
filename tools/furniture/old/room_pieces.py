"""Old-style furniture for the cottages' rooms, built in code (the interior catalog has no old bed, wardrobe...).

Each builder returns a Mesh built round its own origin: bottom-centre on the floor, front towards -Y, back to +Y
(a bed's head at +Y). Wood is the old furniture's OldWornWood, iron DarkSteel; fabrics come from
room_textures.py. `paint=(r, g, b, peel)` makes a piece painted (the cottages' peeling C_cottage_trim + the
"Paint" colour layer, which the game's peel shader reads) instead of bare wood.
"""
import math
import random

from mathutils import Matrix, Vector

import room_kit as kit
import room_textures as tex
from room_kit import X, Y, Z

WOOD_UV = 0.9                 # OldWornWood tiles per metre


def _wood(paint):
    return kit.material("C_cottage_trim") if paint else kit.material("OldWornWood")


def _brass():
    return kit.flat("BrassOld", (0.64, 0.46, 0.2), 0.34, 1.0)       # aged, hand-polished brass


def _finish(p, name, paint, extra_scale=None):
    sc = {kit.material("OldWornWood"): WOOD_UV}
    sc.update(extra_scale or {})
    me = p.mesh(name, uv_scale=sc)
    if paint:
        from cs_environment_elements.core import paint as cs_paint
        cs_paint.fill(me, paint)
    return me


# ---------------------------------------------------------------------------- bedroom

def _drape(p, mat, x_half, y0, y1, z_top, drop, foot_drop, rows=14, seed=0, foot=True):
    """A blanket / sheet lying over a mattress: flat top, sides falling `drop`, folds along the hem."""
    rng = random.Random(seed)
    phase = rng.random() * 6
    prof = [(-x_half - 0.055, -drop), (-x_half - 0.058, -drop * 0.55), (-x_half - 0.03, -0.05),
            (-x_half + 0.02, -0.004)]
    prof += [(-x_half + 0.02 + (2 * x_half - 0.04) * k / 6, 0.0) for k in range(1, 6)]
    prof += [(-x, z) for x, z in reversed(prof[:4])]
    ys = [y0 + (y1 - y0) * k / rows for k in range(rows + 1)]
    grid = []
    for y in ys:
        row = []
        for x, dz in prof:
            fold = math.sin(y * 9.0 + phase) * 0.018 if dz < -0.1 else 0.0
            sx = x + (fold if x > 0 else -fold) * (-dz / drop)
            row.append((sx, y, z_top + dz + 0.006 * math.sin(y * 5 + x * 3 + phase)))
        grid.append(row)
    if foot:                                   # over the foot end of the mattress
        end = grid[0]
        grid.insert(0, [(x, y0 - 0.012, z - 0.05) for x, _y, z in end])
        grid.insert(0, [(x * 1.01, y0 - 0.022, z - foot_drop) for x, _y, z in end])
    return p.sheet(grid, mat, X)


def bed(width=1.4, length=2.0, head=1.02, paint=None, seed=1):
    """An old wooden bed: turned posts with knobs, panelled head and foot boards, side rails; mattress, sheet,
    patchwork quilt with the sheet turned down over it, two pillows. `head`: the head posts' height (under a
    window: lower)."""
    fab = tex.materials()
    w = _wood(paint)
    p = kit.Piece(seed)
    hw, hl = width / 2, length / 2
    xo, yh, yf = hw + 0.04, hl + 0.04, -hl - 0.04
    for x in (-xo, xo):
        for y, top in ((yh, head), (yf, 0.74)):
            p.box((x - 0.033, y - 0.033, 0), (x + 0.033, y + 0.033, top), w, Z, bevel=0.006)
            p.cyl((x, y, top), (x, y, top + 0.03), 0.026, w, r1=0.034, segs=10)
            p.sphere((x, y, top + 0.06), 0.04, w, segs=10, rings=6, scale=(1, 1, 0.85))
    for y, z0, z1 in ((yh, 0.40, head - 0.08), (yf, 0.36, 0.66)):
        p.box((-xo + 0.03, y - 0.011, z0), (xo - 0.03, y + 0.011, z1), w, X)                    # panel
        p.box((-xo + 0.03, y - 0.024, z1 - 0.02), (xo - 0.03, y + 0.024, z1 + 0.06), w, X, bevel=0.008)
        p.box((-xo + 0.03, y - 0.022, z0 - 0.06), (xo - 0.03, y + 0.022, z0 + 0.01), w, X, bevel=0.006)
        for k in (-1, 1):                                                                        # panel frame
            xs = k * (xo - 0.03) - k * 0.06
            p.box((min(xs, k * (xo - 0.03)), y - 0.018, z0), (max(xs, k * (xo - 0.03)), y + 0.018, z1), w, Z)
        p.box((-0.02, y - 0.018, z0), (0.02, y + 0.018, z1), w, Z)
    for x in (-hw - 0.02, hw + 0.02):
        p.box((x - 0.016, yf + 0.033, 0.20), (x + 0.016, yh - 0.033, 0.36), w, Y, bevel=0.005)
    linen, quilt = fab["linen"], fab["quilt"]
    p.box((-hw, -hl, 0.30), (hw, hl, 0.50), linen, X, bevel=0.045, segs=3, smooth=True)
    top = 0.512
    q_end = hl - 0.46
    _drape(p, quilt, hw, -hl, q_end, top, 0.24, 0.17, seed=seed)
    _drape(p, linen, hw + 0.004, q_end - 0.24, q_end + 0.02, top + 0.012, 0.2, 0.0, rows=4, seed=seed + 1,
           foot=False)
    for x in (-hw * 0.48, hw * 0.48):
        f = p.cushion((0, 0, 0), (width * 0.44, 0.40, 0.15), linen, puff=1.0)
        p.transform(f, Matrix.Translation((x, hl - 0.24, top + 0.07)) @ Matrix.Rotation(math.radians(14), 4, "X")
                    @ Matrix.Rotation(random.Random(seed + x).uniform(-0.05, 0.05), 4, "Z"))
    return _finish(p, "bed-old-%d" % round(width * 100), paint, {quilt: 1 / 1.2, linen: 1.6})


def bed_broken(width=1.4, length=2.0, head=1.02, paint=None, seed=1):
    """The same old bed, stripped and broken (user, 2026-12-08: "broken beds without the mattress, pillows and
    cover"): the bare frame on slats resting on ledgers. One side rail has snapped and both halves dropped to the
    floor at the break (the slats on that side slide down with them), slats are missing, one lies snapped with half
    of it on the floor, the foot board's top rail is cracked and sagging over a broken panel, and one foot post's knob
    lies on the floor by the foot. Same footprint and origin as bed() (it can replace one in place). (Splintered,
    torn-fibre ends were tried and dropped: the user found them ugly.)"""
    w = _wood(paint)
    p = kit.Piece(seed)
    rng = random.Random(seed)
    hw, hl = width / 2, length / 2
    xo, yh, yf = hw + 0.04, hl + 0.04, -hl - 0.04

    def turn(faces, pivot, angle, axis):
        pv = Vector(pivot)
        p.transform(faces, Matrix.Translation(pv) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-pv))

    for x in (-xo, xo):
        for y, top in ((yh, head), (yf, 0.74)):
            p.box((x - 0.033, y - 0.033, 0), (x + 0.033, y + 0.033, top), w, Z, bevel=0.006)
            if x > 0 and y == yf:                                  # the snapped neck; its knob is on the floor
                p.cyl((x, y, top), (x, y, top + 0.012), 0.026, w, r1=0.023, segs=10)
                continue
            p.cyl((x, y, top), (x, y, top + 0.03), 0.026, w, r1=0.034, segs=10)
            p.sphere((x, y, top + 0.06), 0.04, w, segs=10, rings=6, scale=(1, 1, 0.85))
    knob = p.cyl((0, 0, -0.012), (0, 0, 0.03), 0.023, w, r1=0.034, segs=10)
    knob += p.sphere((0, 0, 0.06), 0.04, w, segs=10, rings=6, scale=(1, 1, 0.85))
    p.transform(knob, Matrix.Translation((xo + 0.14, yf - 0.22, 0.04)) @ Matrix.Rotation(0.7, 4, "Z")
                @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Translation((0, 0, -0.04)))

    for y, z0, z1, foot in ((yh, 0.40, head - 0.08, False), (yf, 0.36, 0.66, True)):
        if foot:                                                    # the left panel broken off diagonally
            a, b = -xo + 0.03, -0.02
            p.box((0.02, y - 0.011, z0), (xo - 0.03, y + 0.011, z1), w, X)
            p.quad_box([(a, y - 0.011, z0), (b, y - 0.011, z0), (b, y + 0.011, z0), (a, y + 0.011, z0),
                        (a, y - 0.011, z1 - 0.06), (b, y - 0.011, z1 - 0.19), (b, y + 0.011, z1 - 0.17),
                        (a, y + 0.011, z1 - 0.07)], w, X)
            xc = -0.22                                              # the top rail cracked here, the outer piece sags
            p.box((xc + 0.004, y - 0.024, z1 - 0.02), (xo - 0.03, y + 0.024, z1 + 0.06), w, X, bevel=0.008)
            f = p.box((-xo + 0.03, y - 0.024, z1 - 0.02), (xc - 0.004, y + 0.024, z1 + 0.06), w, X, bevel=0.008)
            turn(f, (-xo + 0.03, y, z1 + 0.02), 0.075, "Y")
        else:
            p.box((-xo + 0.03, y - 0.011, z0), (xo - 0.03, y + 0.011, z1), w, X)
            p.box((-xo + 0.03, y - 0.024, z1 - 0.02), (xo - 0.03, y + 0.024, z1 + 0.06), w, X, bevel=0.008)
        p.box((-xo + 0.03, y - 0.022, z0 - 0.06), (xo - 0.03, y + 0.022, z0 + 0.01), w, X, bevel=0.006)
        for k in (-1, 1):
            xs = k * (xo - 0.03) - k * 0.06
            p.box((min(xs, k * (xo - 0.03)), y - 0.018, z0), (max(xs, k * (xo - 0.03)), y + 0.018, z1), w, Z)
        p.box((-0.02, y - 0.018, z0), (0.02, y + 0.018, z1), w, Z)

    # side rails with the slat ledgers inside; the +x one snapped at yb, both halves down on the floor there
    ya, yz = yf + 0.033, yh - 0.033
    yb, drop, ledger = -hl * 0.15, 0.17, 0.315
    lf, lh = yb - ya, yz - yb
    for sx in (-1, 1):
        x = sx * (hw + 0.02)
        xi = sorted((sx * (hw + 0.004), sx * (hw - 0.022)))
        if sx < 0:
            p.box((x - 0.016, ya, 0.20), (x + 0.016, yz, 0.36), w, Y, bevel=0.005)
            p.box((xi[0], ya, 0.29), (xi[1], yz, ledger), w, Y)
            continue
        for y0, y1, pivot, ang in ((ya, yb - 0.006, ya, -math.atan2(drop, lf)), (yb + 0.006, yz, yz,
                                                                                  math.atan2(drop, lh))):
            f = p.box((x - 0.016, y0, 0.20), (x + 0.016, y1, 0.36), w, Y, bevel=0.005)
            f += p.box((xi[0], y0, 0.29), (xi[1], y1, ledger), w, Y)
            ys, d = (y1, 1) if y1 < yb else (y0, -1)
            for k in range(2):                                      # splinters at the break
                xa, za = x - 0.012 + k * 0.014, 0.22 + k * 0.07
                f += p.quad_box([(xa, ys, za), (xa + 0.008, ys, za), (xa + 0.008, ys, za + 0.04), (xa, ys, za + 0.04),
                                 (xa + 0.002, ys + d * 0.035, za + 0.015), (xa + 0.006, ys + d * 0.035, za + 0.015),
                                 (xa + 0.006, ys + d * 0.035, za + 0.02), (xa + 0.002, ys + d * 0.035, za + 0.02)],
                                w, Y)
            turn(f, (x, pivot, 0.28), ang, "X")

    def right_ledger(y):                                            # the +x ledger's top where a slat crosses it
        frac = (y - ya) / lf if y < yb else (yz - y) / lh
        return ledger - drop * max(0.0, min(1.0, frac))

    def slat(y0, y1, xl, zl, xr, zr, t=0.018):
        p.quad_box([(xl, y0, zl), (xr, y0, zr), (xr, y1, zr), (xl, y1, zl),
                    (xl, y0, zl + t), (xr, y0, zr + t), (xr, y1, zr + t), (xl, y1, zl + t)], w, X)

    xl, xr, n = -hw - 0.002, hw + 0.002, 11
    for k in range(n):
        yc = -hl + 0.07 + (length - 0.14) * k / (n - 1) + rng.uniform(-0.012, 0.012)
        y0, y1 = yc - 0.035, yc + 0.035
        if k in (3, 8):                                             # gone
            continue
        if k == 6:                                                  # snapped: one half hangs, one is on the floor
            slat(y0, y1, xl, ledger, -0.12, ledger - 0.07)
            fx, fy = 0.25, yc + 0.06
            f = p.box((-0.33, -0.035, 0.0), (0.33, 0.035, 0.018), w, X)
            p.transform(f, Matrix.Translation((fx, fy, 0)) @ Matrix.Rotation(0.35, 4, "Z"))
            continue
        slat(y0, y1, xl, ledger + rng.uniform(-0.003, 0.003), xr, right_ledger(yc))
    return _finish(p, "bed-old-broken-%d" % round(width * 100), paint)


def wardrobe(width=1.0, depth=0.55, height=1.95, paint=None, seed=2):
    """Two-door wardrobe: plinth, body, stepped cornice, framed doors with sunk panels, brass knobs."""
    w = _wood(paint)
    p = kit.Piece(seed)
    hw, hd = width / 2, depth / 2
    p.box((-hw + 0.02, -hd + 0.02, 0), (hw - 0.02, hd - 0.02, 0.09), w, X)
    p.box((-hw, -hd, 0.09), (hw, hd, height - 0.09), w, Z, bevel=0.004)
    p.box((-hw - 0.012, -hd - 0.012, height - 0.11), (hw + 0.012, hd + 0.006, height - 0.07), w, X, bevel=0.006)
    p.box((-hw - 0.03, -hd - 0.03, height - 0.07), (hw + 0.03, hd + 0.012, height), w, X, bevel=0.01)
    _doors(p, w, -hw + 0.025, hw - 0.025, 0.13, height - 0.14, -hd, 2)
    for x in (-0.03, 0.03):
        p.sphere((x, -hd - 0.036, height * 0.52), 0.017, _brass(), segs=10, rings=6)
    return _finish(p, "wardrobe-old", paint)


def _doors(p, w, x0, x1, z0, z1, y, n, frame=0.07):
    """n framed doors side by side on the face at y (front -Y)."""
    dw = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * dw + 0.002, x0 + (i + 1) * dw - 0.002
        f = (y - 0.022, y)
        p.box((a, f[0], z0), (a + frame, f[1], z1), w, Z, bevel=0.004)
        p.box((b - frame, f[0], z0), (b, f[1], z1), w, Z, bevel=0.004)
        p.box((a + frame, f[0], z0), (b - frame, f[1], z0 + frame), w, X, bevel=0.004)
        p.box((a + frame, f[0], z1 - frame), (b - frame, f[1], z1), w, X, bevel=0.004)
        mid = (z0 + z1) / 2
        if z1 - z0 > 1.0:                                     # tall doors: a middle rail, two panels
            p.box((a + frame, f[0], mid - frame / 2), (b - frame, f[1], mid + frame / 2), w, X, bevel=0.004)
        p.box((a + frame, y - 0.012, z0 + frame), (b - frame, y, z1 - frame), w, Z)


def _drawers(p, w, x0, x1, z0, z1, y, rows, knobs=2, split_top=False):
    dh = (z1 - z0) / rows
    for r in range(rows):
        za, zb = z0 + r * dh + 0.003, z0 + (r + 1) * dh - 0.003
        parts = [(x0, x1)] if not (split_top and r == rows - 1) else [(x0, (x0 + x1) / 2 - 0.002),
                                                                         ((x0 + x1) / 2 + 0.002, x1)]
        for a, b in parts:
            p.box((a + 0.003, y - 0.02, za), (b - 0.003, y, zb), w, X, bevel=0.005)
            n = knobs if len(parts) == 1 else 1
            for k in range(n):
                kx = a + (b - a) * (k + 1) / (n + 1)
                p.cyl((kx, y - 0.02, (za + zb) / 2), (kx, y - 0.034, (za + zb) / 2), 0.008, _brass(), segs=8)
                p.sphere((kx, y - 0.042, (za + zb) / 2), 0.016, _brass(), segs=10, rings=5,
                         scale=(1, 0.7, 1))


def dresser(width=0.9, depth=0.46, height=0.86, rows=4, paint=None, seed=3):
    """Chest of drawers on bun feet: two small drawers on top, then full-width ones."""
    w = _wood(paint)
    p = kit.Piece(seed)
    hw, hd = width / 2, depth / 2
    for x in (-hw + 0.05, hw - 0.05):
        for y in (-hd + 0.05, hd - 0.05):
            p.cyl((x, y, 0), (x, y, 0.035), 0.03, w, r1=0.045, segs=10)
            p.cyl((x, y, 0.035), (x, y, 0.08), 0.045, w, r1=0.035, segs=10)
    p.box((-hw, -hd, 0.08), (hw, hd, height - 0.03), w, Z, bevel=0.004)
    p.box((-hw - 0.02, -hd - 0.025, height - 0.03), (hw + 0.02, hd + 0.005, height), w, X, bevel=0.008)
    _drawers(p, w, -hw + 0.02, hw - 0.02, 0.11, height - 0.05, -hd, rows, split_top=True)
    return _finish(p, "dresser-old", paint)


def nightstand(width=0.44, depth=0.38, height=0.6, paint=None, seed=4):
    """Bedside table: tapered legs, a drawer under the top, a low shelf."""
    w = _wood(paint)
    p = kit.Piece(seed)
    hw, hd = width / 2, depth / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (hw - 0.03), sy * (hd - 0.03)
            t, b = 0.019, 0.012
            p.quad_box([(x - b, y - b, 0), (x + b, y - b, 0), (x + b, y + b, 0), (x - b, y + b, 0),
                        (x - t, y - t, height - 0.03), (x + t, y - t, height - 0.03), (x + t, y + t, height - 0.03),
                        (x - t, y + t, height - 0.03)], w, Z)
    p.box((-hw, -hd, height - 0.03), (hw, hd, height), w, X, bevel=0.006)
    p.box((-hw + 0.03, -hd + 0.03, height - 0.18), (hw - 0.03, hd - 0.03, height - 0.03), w, X)
    _drawers(p, w, -hw + 0.04, hw - 0.04, height - 0.17, height - 0.04, -hd + 0.03, 1, knobs=1)
    p.box((-hw + 0.02, -hd + 0.02, 0.12), (hw - 0.02, hd - 0.02, 0.14), w, X)
    return _finish(p, "nightstand-old", paint)


# ---------------------------------------------------------------------------- storage

def trunk(width=0.9, depth=0.5, height=0.52, seed=5):
    """A steamer trunk: wooden body and lid, iron bands, corner caps, lock plate, side handles."""
    w, iron = _wood(None), kit.material("DarkSteel")
    p = kit.Piece(seed)
    hw, hd, lid = width / 2, depth / 2, height * 0.76
    p.box((-hw, -hd, 0), (hw, hd, lid), w, X, bevel=0.006)
    p.box((-hw - 0.006, -hd - 0.006, lid + 0.004), (hw + 0.006, hd + 0.006, height), w, X, bevel=0.012)
    t = 0.004
    for x in (-hw * 0.55, hw * 0.55):                               # bands over front, lid and back
        p.box((x - 0.022, -hd - t - 0.006, 0.01), (x + 0.022, -hd + 0.001, height - 0.01), iron, Z)
        p.box((x - 0.022, hd - 0.001, 0.01), (x + 0.022, hd + t + 0.006, height - 0.01), iron, Z)
        p.box((x - 0.022, -hd - t - 0.006, height - 0.001), (x + 0.022, hd + t + 0.006, height + t), iron, Y)
    for z in (0.015, lid - 0.02):
        p.box((-hw - t, -hd - t, z), (hw + t, hd + t, z + 0.03), iron, X)
    for sx in (-1, 1):
        for sy in (-1, 1):
            xs = sorted((sx * (hw + 0.006 + t), sx * (hw - 0.07)))
            ys = sorted((sy * (hd + 0.006 + t), sy * (hd - 0.07)))
            for z0, z1 in ((0, 0.07), (height - 0.07, height + t)):
                p.box((xs[0], ys[0], z0), (xs[1], ys[1], z1), iron, X)
        p.cyl((sx * (hw + 0.03), -0.07, lid * 0.7), (sx * (hw + 0.03), 0.07, lid * 0.7), 0.009, iron, segs=8)
        for y in (-0.07, 0.07):
            p.box((sx * hw - 0.002 * sx, y - 0.012, lid * 0.7 - 0.025),
                  (sx * (hw + 0.034), y + 0.012, lid * 0.7 + 0.025), iron, X)
    p.box((-0.045, -hd - t - 0.007, lid - 0.07), (0.045, -hd - 0.006, lid + 0.05), iron, Z, bevel=0.003)
    return _finish(p, "trunk-old", None)


def suitcase(width=0.64, depth=0.2, height=0.42, colour=(0.17, 0.08, 0.035), seed=6):
    """An old leather suitcase standing on its long edge: seam band, two straps, top handle."""
    leather = kit.flat("Leather%02d%02d%02d" % tuple(int(c * 100) for c in colour), colour, 0.55)
    dark = kit.flat("LeatherStrap", (0.05, 0.03, 0.02), 0.6)
    metal = kit.material("GalvSteel")
    p = kit.Piece(seed)
    hw, hd = width / 2, depth / 2
    p.box((-hw, -hd, 0), (hw, hd, height), leather, X, bevel=0.025, segs=2)
    p.box((-hw - 0.004, -0.012, 0.02), (hw + 0.004, 0.012, height - 0.02), dark, X)
    for x in (-hw * 0.55, hw * 0.55):
        p.box((x - 0.02, -hd - 0.004, 0.01), (x + 0.02, hd + 0.004, height + 0.004), dark, Z)
        p.box((x - 0.024, -hd - 0.008, height * 0.62), (x + 0.024, -hd - 0.002, height * 0.7), metal, X)
    p.cyl((-0.08, 0, height + 0.045), (0.08, 0, height + 0.045), 0.012, dark, segs=8)
    for x in (-0.08, 0.08):
        p.box((x - 0.012, -0.012, height), (x + 0.012, 0.012, height + 0.05), dark, Z)
    return _finish(p, "suitcase-old", None)


def box(width=0.5, depth=0.4, height=0.35, seed=7, open_flaps=False):
    """A cardboard box, taped shut (or with its flaps open)."""
    card = kit.material("GarageCardboard")
    tape = kit.flat("PackingTape", (0.55, 0.42, 0.24), 0.35)
    p = kit.Piece(seed)
    hw, hd = width / 2, depth / 2
    p.box((-hw, -hd, 0), (hw, hd, height), card, X, bevel=0.004)
    if open_flaps:
        for sy in (-1, 1):
            f = p.box((-hw, 0, 0), (hw, hd * 0.95, 0.004), card, X)
            p.transform(f, Matrix.Translation((0, sy * hd, height)) @ Matrix.Rotation(sy * math.radians(70), 4, "X")
                        @ Matrix.Rotation(math.pi if sy < 0 else 0, 4, "Z"))
    else:
        p.box((-0.03, -hd - 0.002, height - 0.08), (0.03, hd + 0.002, height + 0.002), tape, Y)
    return _finish(p, "box-cardboard", None)


def bookshelf(width=0.8, depth=0.28, height=1.5, shelves=4, seed=8):
    """An open bookshelf full of old books (some leaning, a lying stack)."""
    w = _wood(None)
    rng = random.Random(seed)
    books = [kit.flat(n, c, 0.6) for n, c in (("BookRed", (0.32, 0.06, 0.05)), ("BookGreen", (0.08, 0.18, 0.1)),
                                                ("BookBlue", (0.07, 0.1, 0.22)), ("BookBrown", (0.22, 0.12, 0.06)),
                                                ("BookOchre", (0.45, 0.32, 0.1)), ("BookBlack", (0.03, 0.03, 0.03)),
                                                ("BookCream", (0.62, 0.56, 0.42)))]
    p = kit.Piece(seed)
    hw, hd, t = width / 2, depth / 2, 0.02
    for x in (-hw, hw - t):
        p.box((x, -hd, 0), (x + t, hd, height), w, Z, bevel=0.003)
    p.box((-hw - 0.01, -hd - 0.012, height), (hw + 0.01, hd, height + 0.025), w, X, bevel=0.006)
    p.box((-hw + t, -hd + 0.02, 0), (hw - t, hd, 0.07), w, X)
    p.box((-hw + t, hd - 0.008, 0.07), (hw - t, hd, height), w, Z)
    levels = [0.07 + (height - 0.07) * k / shelves for k in range(shelves)]
    for z in levels[1:]:
        p.box((-hw + t, -hd, z - t), (hw - t, hd - 0.008, z), w, X)
    for k, z in enumerate(levels):
        room = (levels[k + 1] - t if k + 1 < len(levels) else height) - z
        x = -hw + t + 0.005
        end = hw - t - 0.005
        stack_at = rng.random() < 0.4
        while x < end - 0.03:
            if stack_at and x > -0.05 and rng.random() < 0.5:           # a lying stack
                sw = rng.uniform(0.16, 0.22)
                zz = z
                for _ in range(rng.randint(2, 4)):
                    bh = rng.uniform(0.025, 0.05)
                    p.box((x, -hd + 0.03, zz), (x + sw, -hd + 0.03 + rng.uniform(0.13, 0.2), zz + bh),
                          rng.choice(books), X, bevel=0.002)
                    zz += bh
                x += sw + 0.01
                stack_at = False
                continue
            bw = rng.uniform(0.022, 0.05)
            bh = min(room - 0.02, rng.uniform(0.16, 0.25))
            bd = rng.uniform(0.13, min(0.21, depth - 0.04))
            lean = 0.0
            if rng.random() < 0.08 and x > end - 0.25:
                lean = math.radians(rng.uniform(8, 16))
                if x + bw + math.sin(lean) * bh > end - 0.005:        # no room to lean: stand it up
                    lean = 0.0
            if x + bw > end:
                break
            f = p.box((0, 0, 0), (bw, bd, bh), rng.choice(books), Z, bevel=0.002)
            # a leaning book rests its top on the one before (to the left)
            p.transform(f, Matrix.Translation((x + (math.sin(lean) * bh), -hd + 0.02 + rng.uniform(0, 0.02), z))
                        @ Matrix.Rotation(-lean, 4, "Y"))
            x += bw + 0.002 + (math.sin(lean) * bh)
            if lean or rng.random() < 0.04:
                x += rng.uniform(0.04, 0.12)
    return _finish(p, "bookshelf-old", None)


def desk(width=1.0, depth=0.55, height=0.76, paint=None, seed=9):
    """A writing table: tapered legs, apron with a drawer."""
    w = _wood(paint)
    p = kit.Piece(seed)
    hw, hd = width / 2, depth / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (hw - 0.05), sy * (hd - 0.05)
            t, b = 0.024, 0.015
            p.quad_box([(x - b, y - b, 0), (x + b, y - b, 0), (x + b, y + b, 0), (x - b, y + b, 0),
                        (x - t, y - t, height - 0.03), (x + t, y - t, height - 0.03),
                        (x + t, y + t, height - 0.03), (x - t, y + t, height - 0.03)], w, Z)
    p.box((-hw, -hd, height - 0.03), (hw, hd, height), w, X, bevel=0.008)
    p.box((-hw + 0.06, -hd + 0.035, height - 0.14), (hw - 0.06, hd - 0.035, height - 0.03), w, X)
    _drawers(p, w, -0.25, 0.25, height - 0.135, height - 0.035, -hd + 0.035, 1)
    return _finish(p, "desk-old", paint)


# ---------------------------------------------------------------------------- floor and walls

def rug(width=1.6, length=1.0, oval=True, seed=10):
    """A braided rag rug (oval: rings round the middle) or a striped rectangular one, 8 mm thick."""
    mat = tex.materials()["rug"]
    p = kit.Piece(seed)
    th = 0.008
    if oval:
        n, rings = 40, 8
        bm = p.bm
        ring_vs = []
        for r in range(1, rings + 2):
            f = min(r, rings) / rings
            z = th if r <= rings else 0.0
            k = 1.005 if r > rings else 1.0
            ring_vs.append([bm.verts.new((math.cos(2 * math.pi * i / n) * width / 2 * f * k,
                                          math.sin(2 * math.pi * i / n) * length / 2 * f * k, z)) for i in range(n)])
        faces = [bm.faces.new(ring_vs[0])]
        for r in range(len(ring_vs) - 1):
            for i in range(n):
                j = (i + 1) % n
                faces.append(bm.faces.new((ring_vs[r][i], ring_vs[r][j], ring_vs[r + 1][j], ring_vs[r + 1][i])))
        p._tag(faces, mat, X)
        me = p.mesh("rug-old-rag")
        uvl = me.uv_layers.active.data
        for poly in me.polygons:
            idx = [me.loops[li].vertex_index for li in poly.loop_indices]
            ii = [k % n for k in idx]
            if max(ii) - min(ii) > n // 2:                     # the faces across the seam: unwrap past 1
                ii = [i + n if i < n // 2 else i for i in ii]
            for li, k, i in zip(poly.loop_indices, idx, ii):
                r = k // n + 1
                uvl[li].uv = (i / n * 6.0, min(r, rings) / rings * 0.75 + (0.06 if r > rings else 0.0))
        return me
    p.box((-width / 2, -length / 2, 0), (width / 2, length / 2, th), mat, Y, bevel=0.003)

    def uv(co, nrm, g):
        return (co.x / 0.6, co.y / length)
    return p.mesh("rug-old-rag-rect", uv_mode={mat: uv})


def rug_rolled(length=1.3, radius=0.085, seed=11):
    mat = tex.materials()["rug"]
    p = kit.Piece(seed)
    p.cyl((-length / 2, 0, radius), (length / 2, 0, radius), radius, mat, segs=12, grain=X)
    p.cyl((-length / 2 - 0.004, 0, radius), (-length / 2 + 0.03, 0, radius), radius * 0.35,
          kit.flat("RugCore", (0.2, 0.14, 0.08), 0.9), segs=8)
    return p.mesh("rug-old-rolled", uv_scale={mat: 1.2})


def picture(width=0.5, height=0.38, seed=12):
    """A framed oil landscape for a wall: built round its back-centre (hang it on the wall, facing -Y)."""
    fab = tex.materials()
    w = _wood(None)
    gold = kit.flat("FrameGilt", (0.38, 0.27, 0.1), 0.5, 0.7)
    p = kit.Piece(seed)
    hw, hh, f = width / 2, height / 2, 0.05
    for a, b in (((-hw, -hh), (hw, -hh + f)), ((-hw, hh - f), (hw, hh)), ((-hw, -hh + f), (-hw + f, hh - f)),
                 ((hw - f, -hh + f), (hw, hh - f))):
        p.box((a[0], -0.03, a[1]), (b[0], 0, b[1]), w, X if b[0] - a[0] > b[1] - a[1] else Z, bevel=0.008)
    for a, b in (((-hw + f, -hh + f), (hw - f, -hh + f + 0.008)), ((-hw + f, hh - f - 0.008), (hw - f, hh - f)),
                 ((-hw + f, -hh + f), (-hw + f + 0.008, hh - f)), ((hw - f - 0.008, -hh + f), (hw - f, hh - f))):
        p.box((a[0], -0.022, a[1]), (b[0], 0, b[1]), gold, X)
    p.box((-hw + f, -0.012, -hh + f), (hw - f, 0, hh - f), fab["painting"], X)

    def uv(co, nrm, g):
        return ((co.x + hw - f) / (width - 2 * f), (co.z + hh - f) / (height - 2 * f))
    return p.mesh("picture-old", uv_scale={kit.material("OldWornWood"): WOOD_UV}, uv_mode={fab["painting"]: uv})
