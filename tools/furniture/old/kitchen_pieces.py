"""Old kitchen units in worn wood (user, 2026-12-08: "add some old wood weared cabinets to the kitchen").

Same conventions as room_pieces.py: a Mesh round its own origin, front towards -Y, back to +Y. Floor units stand
with their bottom-centre on the origin; the wall cupboard hangs from its back-bottom-centre (the wall point). The
carcass and fronts are OldWornWood with framed doors, old iron pulls and knobs (DarkSteel); the worktop is scrubbed
pine boards (the cottages' C_cottage_lining, so no new pictures), 4 cm thick and 3 cm proud of the fronts, flush at
the sides so units side by side make one worktop. The sink unit carries a white Belfast sink, its apron proud of the
doors, and two brass pillar taps on the worktop behind it.
"""
import math

import room_kit as kit
import room_pieces as rp
from room_kit import X, Y, Z

TOP = 0.04                    # worktop thickness
PLINTH = 0.1                  # toe kick height (set back 6 cm)
WORKTOP_UV = 1.0


def _iron():
    return kit.material("DarkSteel")


def _ceramic():
    return kit.flat("OldCeramic", (0.80, 0.78, 0.72), 0.22)


def _pull(p, x, z, y, length=0.1):
    """An iron bar pull on a front whose face is at y (front -Y)."""
    for dx in (-length / 2, length / 2):
        p.cyl((x + dx, y, z), (x + dx, y - 0.026, z), 0.005, _iron(), segs=6)
    p.cyl((x - length / 2 - 0.01, y - 0.026, z), (x + length / 2 + 0.01, y - 0.026, z), 0.0065, _iron(), segs=8,
          grain=X)


def _knob(p, x, z, y):
    p.cyl((x, y, z), (x, y - 0.018, z), 0.006, _iron(), segs=6)
    p.sphere((x, y - 0.026, z), 0.014, _iron(), segs=8, rings=5, scale=(1, 0.75, 1))


def _drawer(p, w, x0, x1, z0, z1, y):
    p.box((x0 + 0.003, y - 0.02, z0 + 0.003), (x1 - 0.003, y, z1 - 0.003), w, X, bevel=0.005)
    _pull(p, (x0 + x1) / 2, (z0 + z1) / 2, y - 0.02, min(0.12, (x1 - x0) * 0.35))


def _door_set(p, w, x0, x1, z0, z1, y):
    """One door (or two past 0.65 m) with a knob each by the meeting / free edge."""
    n = 2 if x1 - x0 > 0.65 else 1
    rp._doors(p, w, x0, x1, z0, z1, y, n, frame=0.06)
    dw = (x1 - x0) / n
    for i in range(n):
        kx = x0 + (i + 1) * dw - 0.045 if (n == 1 or i == 0) else x0 + i * dw + 0.045
        _knob(p, kx, z1 - 0.09 if z1 - z0 < 1.0 else (z0 + z1) / 2, y - 0.022)


def _worktop(p, x0, x1, y0, y1, z):
    p.box((x0, y0, z), (x1, y1, z + TOP), kit.material("C_cottage_lining"), X, bevel=0.003)


def _carcass(p, w, hw, hd, top):
    p.box((-hw + 0.012, -hd + 0.06, 0), (hw - 0.012, hd, PLINTH), w, X)
    p.box((-hw, -hd, PLINTH), (hw, hd, top), w, Z, bevel=0.003)


def base_unit(width=0.6, depth=0.6, height=0.9, fronts="drawer_door", worktop=True, seed=20):
    """A floor unit: 'drawers' (three), 'doors', or 'drawer_door' (a drawer over the door(s))."""
    w = kit.material("OldWornWood")
    p = kit.Piece(seed)
    hw, hd = width / 2, depth / 2
    top = height - TOP if worktop else height
    _carcass(p, w, hw, hd, top)
    x0, x1, z0, z1, y = -hw + 0.018, hw - 0.018, PLINTH + 0.015, top - 0.015, -hd
    if fronts == "drawers":
        hs = [0.32, 0.3, 0.38]                                   # shallow at the top, deep at the bottom
        zz = z1
        for f in hs:
            h = (z1 - z0) * f
            _drawer(p, w, x0, x1, zz - h, zz, y)
            zz -= h
    elif fronts == "doors":
        _door_set(p, w, x0, x1, z0, z1, y)
    else:
        _drawer(p, w, x0, x1, z1 - 0.16, z1, y)
        _door_set(p, w, x0, x1, z0, z1 - 0.165, y)
    if worktop:
        _worktop(p, -hw, hw, -hd - 0.03, hd, top)
    return p.mesh("kitchen-old-%s-%d" % (fronts.replace("_", "-"), round(width * 100)),
                  uv_scale={w: rp.WOOD_UV, kit.material("C_cottage_lining"): WORKTOP_UV})


# A Victorian pillar tap, turned brass: (radius, height) from the worktop up. Flange with a rounded edge, an ogee
# rising into a slightly waisted stem, a collar bead, the domed headgear shroud, the spindle.
_TAP_BODY = [(0.0, 0.0), (0.025, 0.0), (0.0262, 0.0015), (0.0262, 0.0035), (0.0248, 0.0058), (0.021, 0.0078),
             (0.0168, 0.0105), (0.0142, 0.0145), (0.0128, 0.021), (0.0121, 0.032), (0.0117, 0.05), (0.0119, 0.066),
             (0.0128, 0.08), (0.0145, 0.0855), (0.0163, 0.0875), (0.0166, 0.0905), (0.0152, 0.093), (0.0146, 0.0945),
             (0.0168, 0.097), (0.0178, 0.102), (0.0179, 0.113), (0.0172, 0.12), (0.0152, 0.1255), (0.0115, 0.1295),
             (0.0068, 0.1312), (0.0058, 0.1325), (0.0058, 0.141)]
_TAP_HUB = [(0.0058, 0.0), (0.0088, 0.0), (0.0106, 0.002), (0.0112, 0.0055), (0.0108, 0.0095), (0.0092, 0.0125),
            (0.0068, 0.0142)]
_TAP_BUTTON = [(0.0068, 0.0142), (0.0064, 0.0158), (0.0052, 0.0168), (0.003, 0.0174), (0.0, 0.0176)]


def _bezier(p0, p1, p2, p3, n):
    out = []
    for k in range(n + 1):
        t = k / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append(tuple(a * p0[i] + b * p1[i] + c * p2[i] + d * p3[i] for i in range(3)))
    return out


def _tap(p, x, y, z, brass, turn=0.0):
    """A crosshead pillar tap standing on the worktop at (x, y, z), its spout curving down towards -Y. `turn`: the
    handle's angle (radians), so a pair never looks stamped out."""
    p.lathe(_TAP_BODY, brass, (x, y, z), segs=20, close=(False, False))
    hz = z + 0.141
    p.lathe(_TAP_HUB, brass, (x, y, hz), segs=16, close=(True, False))
    p.lathe(_TAP_BUTTON, _ceramic(), (x, y, hz), segs=16, close=(False, False))
    # the spout: out of the stem, a gentle rise, then bending down over the basin; thinner in the middle, a small
    # flared nozzle, a dark bore
    path = _bezier((x, y - 0.004, z + 0.07), (x, y - 0.055, z + 0.079), (x, y - 0.098, z + 0.074),
                   (x, y - 0.106, z + 0.043), 14)
    radii = [0.0088 - 0.0018 * math.sin(math.pi * k / 14) for k in range(15)]
    radii[-1], radii[-2] = 0.0084, 0.0079
    p.tube(path, radii, brass, segs=14, caps=(False, True))
    tip = path[-1]
    p.cyl(tip, (tip[0], tip[1] - 0.0003, tip[2] - 0.0008), 0.0058, _iron(), segs=12)
    p.sphere((x, y - 0.006, z + 0.07), 0.0118, brass, segs=14, rings=8, scale=(1, 1.1, 1.2))     # where it joins
    # the crosshead: four tapered arms drooping a little, each with a ball end
    for k in range(4):
        a = turn + k * math.pi / 2
        d = (math.cos(a), math.sin(a))
        arm = [(x + d[0] * r, y + d[1] * r, hz + 0.0068 - 0.06 * (r - 0.006) ** 2 * 40) for r in
               (0.006, 0.014, 0.022, 0.03, 0.035)]
        p.tube(arm, [0.0046, 0.0042, 0.0038, 0.0035, 0.0034], brass, segs=10, caps=(False, False))
        e = arm[-1]
        p.sphere((e[0] + d[0] * 0.004, e[1] + d[1] * 0.004, e[2]), 0.0063, brass, segs=12, rings=8)


TAPS = ((-0.1, 0.35), (0.1, 0.12))           # (x, handle turn) of the sink's two taps


def sink_dims(width=0.6, depth=0.6, height=0.9):
    """Where the sink unit's basin, plug and taps are (unit space): what the dirt bake (sink_dirt.py) aims at."""
    hd = depth / 2
    sw, sd, sh, t = min(0.56, width - 0.08), 0.42, 0.25, 0.035
    sy0 = -hd - 0.025
    sy1 = sy0 + sd
    zb = height - sh
    ty = sy1 + 0.045                                               # close behind the sink: the spouts reach over it
    return {"sw": sw, "t": t, "sy0": sy0, "sy1": sy1, "zb": zb, "zt": height + 0.004, "floor": zb + t,
            "drain": (0.0, (sy0 + sy1) / 2, zb + t), "ty": ty, "worktop": height,
            "taps": [(tx, ty, height) for tx, _turn in TAPS],
            "spouts": [(tx, ty - 0.106, height + 0.043) for tx, _turn in TAPS]}


def sink_unit(width=0.6, depth=0.6, height=0.9, seed=21, split=False):
    """A sink cupboard: Belfast sink (apron front), worktop round it, two pillar taps behind, doors below.
    split: (cabinet, basin) meshes instead of one, the basin being the ceramic sink, its plug and the taps (same
    origin), so it can be dirtied alone (a bake of the whole unit would blur the wood)."""
    w, cer, brass = kit.material("OldWornWood"), _ceramic(), rp._brass()
    p = kit.Piece(seed)
    b = kit.Piece(seed + 100) if split else p
    hw, hd = width / 2, depth / 2
    d = sink_dims(width, depth, height)
    sw, t, sy0, sy1, zb, zt = d["sw"], d["t"], d["sy0"], d["sy1"], d["zb"], d["zt"]
    shelf = zb - 0.005
    _carcass(p, w, hw, hd, shelf)
    for sx in (-1, 1):                                             # sides and back up to the worktop
        xa = sorted((sx * hw, sx * (hw - 0.02)))
        p.box((xa[0], -hd, shelf), (xa[1], hd, height - TOP), w, Z)
    p.box((-hw + 0.02, hd - 0.02, shelf), (hw - 0.02, hd, height - TOP), w, X)
    if width > 0.65:
        _door_set(p, w, -hw + 0.018, hw - 0.018, PLINTH + 0.015, shelf - 0.012, -hd)
    else:
        rp._doors(p, w, -hw + 0.018, hw - 0.018, PLINTH + 0.015, shelf - 0.012, -hd, 2, frame=0.055)
    if width <= 0.65:
        for kx in (-0.04, 0.04):
            _knob(p, kx, shelf - 0.1, -hd - 0.022)
    # the sink: five ceramic slabs, rounded
    for lo, hi in (((-sw / 2, sy0, zb), (sw / 2, sy0 + t, zt)), ((-sw / 2, sy1 - t, zb), (sw / 2, sy1, zt)),
                   ((-sw / 2, sy0 + t, zb), (-sw / 2 + t, sy1 - t, zt)),
                   ((sw / 2 - t, sy0 + t, zb), (sw / 2, sy1 - t, zt)),
                   ((-sw / 2 + t, sy0 + t, zb), (sw / 2 - t, sy1 - t, zb + t))):
        b.box(lo, hi, cer, X, bevel=0.008, segs=2)
    dx, dy, dz = d["drain"]
    b.lathe([(0.0, 0.0006), (0.022, 0.0006), (0.031, 0.0012), (0.033, 0.0026), (0.03, 0.0036), (0.022, 0.0032),
             (0.0, 0.0024)], _iron(), (dx, dy, dz), segs=20, close=(False, False))
    # worktop round it
    _worktop(p, -hw, -sw / 2, -hd - 0.03, hd, height - TOP)
    _worktop(p, sw / 2, hw, -hd - 0.03, hd, height - TOP)
    _worktop(p, -sw / 2, sw / 2, sy1, hd, height - TOP)
    for tx, turn in TAPS:
        _tap(b, tx, d["ty"], height, brass, turn)
    name = "kitchen-old-sink-%d" % round(width * 100)
    cab = p.mesh(name, uv_scale={w: rp.WOOD_UV, kit.material("C_cottage_lining"): WORKTOP_UV})
    return (cab, b.mesh(name + "-basin")) if split else cab


def wall_cupboard(width=0.6, depth=0.32, height=0.7, seed=22):
    """A wall cupboard hung from its back-bottom-centre: framed door(s), a small cornice, a bottom lip."""
    w = kit.material("OldWornWood")
    p = kit.Piece(seed)
    hw = width / 2
    p.box((-hw, -depth, 0), (hw, 0, height), w, Z, bevel=0.003)
    p.box((-hw - 0.02, -depth - 0.025, height), (hw + 0.02, 0, height + 0.035), w, X, bevel=0.006)
    p.box((-hw - 0.008, -depth - 0.01, -0.02), (hw + 0.008, 0, 0), w, X, bevel=0.004)
    _door_set(p, w, -hw + 0.018, hw - 0.018, 0.02, height - 0.02, -depth)
    return p.mesh("kitchen-old-wall-%d" % round(width * 100), uv_scale={w: rp.WOOD_UV})


def pantry(width=0.8, depth=0.55, height=2.05, seed=23):
    """A tall larder cupboard: doors below, two drawers at hand height, tall doors above, a cornice."""
    w = kit.material("OldWornWood")
    p = kit.Piece(seed)
    hw, hd = width / 2, depth / 2
    _carcass(p, w, hw, hd, height - 0.06)
    p.box((-hw - 0.02, -hd - 0.025, height - 0.06), (hw + 0.02, hd, height), w, X, bevel=0.008)
    x0, x1, y = -hw + 0.018, hw - 0.018, -hd
    _door_set(p, w, x0, x1, PLINTH + 0.015, 0.82, y)
    mid = (x0 + x1) / 2
    _drawer(p, w, x0, mid - 0.002, 0.83, 1.0, y)
    _drawer(p, w, mid + 0.002, x1, 0.83, 1.0, y)
    _door_set(p, w, x0, x1, 1.01, height - 0.075, y)
    return p.mesh("kitchen-old-pantry-%d" % round(width * 100), uv_scale={w: rp.WOOD_UV})
