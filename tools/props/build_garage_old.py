"""Old wooden garage (user, 2026-12-06: "an old wooden garage ... like a place where people put their tools and the
things they don't need ... small garage"): Props > Old > Garden & Yard > Old Garage.

A small plank garage on a concrete slab: upright boards with battens over the joints, the gable to the front over a
pair of plank doors (each its own object, hung on strap hinges), a window in the right wall, a corrugated sheet roof
on purlins and rafters (fascia, barge boards, a ridge cap), a concrete apron before the doors. Inside, what an old
garage collects: a workbench with a vise and a tool board over it, a shelf of boxes and paint tins, two old tyres, a
ladder, a rake and a broom, a crate.

  GarageOld     empty: GarageOldBody (closed: one mesh, doors shut, nothing inside)   the weathered fence planks
  GarageOldOpen empty: GarageOldOpenBody, GarageOldOpenDoorL, GarageOldOpenDoorR (opens, the junk inside)
  GarageRed     empty: GarageRedBody, ...                                  the outhouse's red-brown stain
  GarageGreen   empty: GarageGreenBody, ...                                faded green boards, cream trim

The doors' origins are on their hinges; they open outward: the left leaf about local Z minus, the right about Z plus.
Origin: the ground, middle of the garage; front (the doors) to -Y. 3.0 x 4.0 m walls, ridge 2.9 m.
Slots: 0 wood, 1 trim, 2 GalvRoof, 3 CastIron, 4 StepConcrete, 5 GarageCardboard, 6 GaragePaintRed,
7 GaragePaintBlue, 8 GarageRubber, 9 GarageGlass.

    blender -b --factory-startup --python build_garage_old.py      (-- render: previews into render/ too)
Saves cs_environment_elements/props/assets/garden/garage_old.blend (+ textures/garage_green.png, garage_cream.png;
the red uses outhouse_stain.png / outhouse_trim.png, written by build_outhouse.py).
"""
import os, sys, math, random, importlib.util
import bpy, bmesh
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "furniture", "old")
PKG = os.path.normpath(os.path.join(HERE, "..", "..", "cs_environment_elements"))
OUT = os.path.join(PKG, "props", "assets", "garden", "garage_old.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(os.path.join(LIB, "bentwood_lib.py")).read())
exec(open(os.path.join(LIB, "playground_lib.py")).read())
_spec = importlib.util.spec_from_file_location("fence_geom", os.path.join(PKG, "buildings", "fence_geom.py"))
fg = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(fg)
rng = random.Random(7)
WOOD_I = 0
exec(open(os.path.join(HERE, "plank_lib.py")).read())
exec(open(os.path.join(HERE, "outbuild_lib.py")).read())
ROOF_I, IRON_I, CONC_I, BOX_I, RED_I, BLUE_I, RUB_I, GLASS_I = 2, 3, 4, 5, 6, 7, 8, 9
SIMPLE_MATERIALS.update({
    "GarageCardboard": ((0.4, 0.29, 0.17), 0.92, 0.0, None, 0),
    "GaragePaintRed": ((0.42, 0.07, 0.04), 0.55, 0.25, None, 0),
    "GaragePaintBlue": ((0.07, 0.16, 0.3), 0.55, 0.25, None, 0),
    "GarageRubber": ((0.025, 0.025, 0.024), 0.88, 0.0, None, 0),
    "GarageGlass": ((0.07, 0.08, 0.075), 0.22, 0.0, None, 0),     # dusty, dark against the inside
})
STAINS.update({"GarageGreen": "garage_green.png", "GarageCream": "garage_cream.png"})
_plank, BEVEL = plank, 0.0             # light (the yards' rule): no bevels but on the doors (door() sets 0.003)


def plank(lo, hi, grain=0, bevel=None):
    return _plank(lo, hi, grain, BEVEL if bevel is None else bevel)


def trim(lo, hi, grain=2, bevel=None):
    return slot(plank(lo, hi, grain, bevel), TRIM_I)

HW, HD, T = 1.5, 2.0, 0.022            # half width / depth to the boards' outer faces, board thickness
BASE = 0.1                             # the slab's top
H_E = 2.15                             # the side walls' top (the top plate)
K = math.tan(math.radians(25))         # roof pitch
RIDGE = H_E + HW * K
OVER_S, OVER_G = 0.25, 0.2             # roof overhang at the eaves (sides) and the gables (front, back)
DX0, DX1, DZ1 = -1.15, 1.15, 2.0       # the door opening (x) and its head
WY0, WY1, WZ0, WZ1 = -0.35, 0.4, 1.15, 1.75     # the window, right wall
BW = 0.2                               # board width


def slot(fs, i):
    for f in fs:
        f.material_index = i
    return fs


def slope(fs, lift=0.0):
    """Raise every vertex to the roof's slope: z += K (HW - |x|) (+ lift): rafters, purlins, barge boards."""
    for v in {v for f in fs for v in f.verts}:
        v.co.z += K * (HW - abs(v.co.x)) + lift
    return fs


def wall_top(co):                      # the gable walls' boards end under the purlins
    return H_E + 0.1 + K * (HW - abs(co.x)) - 0.001


def sheet_z(x):
    return H_E + 0.15 + K * (HW - abs(x))


def columns(a, b):
    n = max(1, round((b - a) / BW))
    w = (b - a) / n
    return [(a + i * w, a + (i + 1) * w) for i in range(n)]


def gable_wall(y0, y1, door):
    """Front (door) or back wall: upright boards up into the gable, battens over the joints outside."""
    out = y0 if y0 < 0 else y1
    by0, by1 = (out - 0.018, out) if y0 < 0 else (out, out + 0.018)
    cols = columns(-HW, HW)
    for xa, xb in cols:
        spans = [(xa, xb)]
        if door and xb > DX0 and xa < DX1:                 # cut round the door opening
            spans = [(xa, min(xb, DX0)), (max(xa, DX0), min(xb, DX1)), (max(xa, DX1), xb)]
        for sa, sb in spans:
            if sb - sa < 0.01:
                continue
            z0 = DZ1 + 0.12 if door and sa >= DX0 - 1e-6 and sb <= DX1 + 1e-6 else BASE
            clip(plank((sa, y0, z0), (sb - 0.004, y1, RIDGE + 0.2), 2, bevel=0), wall_top)
    for xa, _xb in cols[1:]:                                # battens
        z0 = DZ1 + 0.12 if door and DX0 - 0.05 < xa < DX1 + 0.05 else BASE + 0.02
        clip(trim((xa - 0.025, by0, z0), (xa + 0.025, by1, RIDGE + 0.2)), lambda co: wall_top(co) - 0.02)


def side_wall(sx, window):
    x0, x1 = sorted((sx * HW, sx * (HW - T)))
    bx0, bx1 = sorted((sx * HW, sx * (HW + 0.018)))
    cols = columns(-HD + T, HD - T)
    for ya, yb in cols:
        if window and yb > WY0 and ya < WY1:
            for sa, sb, za, zb in ((ya, yb, BASE, WZ0), (ya, yb, WZ1, H_E),
                                   (ya, min(yb, WY0), WZ0, WZ1), (max(ya, WY1), yb, WZ0, WZ1)):
                if sb - sa > 0.01:
                    plank((x0, sa, za), (x1, sb - 0.004, zb), 2, bevel=0)
        else:
            plank((x0, ya, BASE), (x1, yb - 0.004, H_E), 2, bevel=0)
    for ya, _yb in cols[1:]:
        if window and WY0 - 0.06 < ya < WY1 + 0.06:
            for za, zb in ((BASE + 0.02, WZ0 - 0.06), (WZ1 + 0.06, H_E - 0.02)):
                trim((bx0, ya - 0.025, za), (bx1, ya + 0.025, zb))
        else:
            trim((bx0, ya - 0.025, BASE + 0.02), (bx1, ya + 0.025, H_E - 0.02))


def corners_and_door_trim():
    for sx in (-1, 1):
        for sy in (-1, 1):
            xa, xb = sorted((sx * (HW + 0.02), sx * (HW - 0.09)))
            ya, yb = sorted((sy * HD, sy * (HD + 0.022)))
            clip(trim((xa, ya, BASE), (xb, yb, H_E + 0.15)), lambda co: wall_top(co) - 0.01)
            xa, xb = sorted((sx * HW, sx * (HW + 0.022)))
            ya, yb = sorted((sy * (HD + 0.022), sy * (HD - 0.09)))
            trim((xa, ya, BASE), (xb, yb, H_E - 0.01))
    y0, y1 = -HD - 0.04, -HD - 0.018
    trim((DX0 - 0.1, y0, BASE), (DX0, y1, DZ1))                           # the opening's trim (under the head)
    trim((DX1, y0, BASE), (DX1 + 0.1, y1, DZ1))
    trim((DX0 - 0.1, y0, DZ1), (DX1 + 0.1, y1, DZ1 + 0.13), 0)


def window():
    x0, x1 = HW + 0.018, HW + 0.042
    trim((x0, WY0 - 0.07, WZ0 - 0.06), (x1, WY1 + 0.07, WZ0), 1)            # frame: sill, head, sides
    trim((x0, WY0 - 0.07, WZ1), (x1, WY1 + 0.07, WZ1 + 0.07), 1)
    for ya, yb in ((WY0 - 0.07, WY0), (WY1, WY1 + 0.07)):
        trim((x0, ya, WZ0), (x1, yb, WZ1), 2)
    plank((HW - T, WY0, WZ0 - 0.003), (HW + 0.02, WY1, WZ0), 1)              # reveal boards
    plank((HW - T, WY0, WZ1), (HW + 0.02, WY1, WZ1 + 0.003), 1)
    gx = HW - 0.008
    slot(box((gx - 0.003, WY0, WZ0), (gx, WY1, WZ1)), GLASS_I)
    ym, zm = (WY0 + WY1) / 2, (WZ0 + WZ1) / 2                               # sash bars
    trim((gx, ym - 0.02, WZ0), (gx + 0.03, ym + 0.02, WZ1), 2)
    trim((gx, WY0, zm - 0.02), (gx + 0.03, WY1, zm + 0.02), 1)
    for ya, yb in ((WY0, WY0 + 0.04), (WY1 - 0.04, WY1)):
        trim((gx, ya, WZ0), (gx + 0.03, yb, WZ1), 2)
    for za, zb in ((WZ0, WZ0 + 0.04), (WZ1 - 0.04, WZ1)):
        trim((gx, WY0, za), (gx + 0.03, WY1, zb), 1)


def frame(closed):
    """The framing. Closed (never seen inside): only what shows under the roof's overhang, rafter tails and purlins."""
    if not closed:
        frame_inside()
    for k in range(6):                                                       # rafters
        y = -HD + 0.06 + (2 * HD - 0.12) * k / 5
        for sx in (-1, 1):
            xa, xb = sorted((sx * (HW - 0.1 if closed else 0.025), sx * (HW + OVER_S)))
            slope(plank((xa, y - 0.022, H_E), (xb, y + 0.022, H_E + 0.1), 0))
        if k in (1, 4) and not closed:                                       # collar ties
            plank((-0.5, y + 0.022, H_E + 0.48), (0.5, y + 0.066, H_E + 0.56), 0)
    plank((-0.025, -HD - OVER_G, RIDGE + 0.02), (0.025, HD + OVER_G, RIDGE + 0.12), 1)   # ridge board
    for xp in (0.12, 0.72, 1.32, HW + OVER_S - 0.05):                          # purlins
        for sx in (-1, 1):
            xa, xb = sorted((sx * (xp - 0.03), sx * (xp + 0.03)))
            slope(plank((xa, -HD - OVER_G, H_E + 0.1), (xb, HD + OVER_G, H_E + 0.15), 1), -0.005)


def frame_inside():
    for sx in (-1, 1):                                                       # corner posts, top plates
        for sy in (-1, 1):
            xa, xb = sorted((sx * (HW - T), sx * (HW - T - 0.09)))
            ya, yb = sorted((sy * (HD - T), sy * (HD - T - 0.09)))
            plank((xa, ya, BASE), (xb, yb, H_E), 2, bevel=0.004)
        xa, xb = sorted((sx * (HW - T), sx * (HW - T - 0.09)))
        plank((xa, -HD + T, H_E - 0.09), (xb, HD - T, H_E), 1)
    for xa, xb in ((DX0 - 0.09, DX0), (DX1, DX1 + 0.09)):                   # door posts and header
        plank((xa, -HD + T, BASE), (xb, -HD + T + 0.09, DZ1 + 0.12), 2)
    plank((DX0 - 0.09, -HD + T, DZ1), (DX1 + 0.09, -HD + T + 0.09, DZ1 + 0.12), 0)
    for sx in (-1, 1):                                                       # side wall rails
        xa, xb = sorted((sx * (HW - T), sx * (HW - T - 0.045)))
        plank((xa, -HD + T, 1.05), (xb, HD - T, 1.14), 1)


def corrugated_x(x0, x1, y0, y1, zf, pitch=0.12, amp=0.012, thick=0.0015, per=3):
    """A corrugated sheet with its ribs down the slope (along X), on zf(x); a closed thin shell."""
    before = set(bm.faces)
    n = max(1, round((y1 - y0) / pitch)) * per
    ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
    tile = pitch * 10
    sheet = []
    for dz in (0.0, -thick):
        sheet.append([[bm.verts.new((x, y, zf(x) + amp * (1 + math.sin(2 * math.pi * (y - y0) / pitch)) + dz))
                       for y in ys] for x in (x0, x1)])
    (ta, tb), (ba, bb) = sheet

    def face(vs):
        f = bm.faces.new(vs)
        f.material_index, f.smooth = ROOF_I, True
        for l in f.loops:
            l[uvl].uv = (l.vert.co.y / tile, abs(l.vert.co.x) / tile)
    for i in range(n):
        face((ta[i], tb[i], tb[i + 1], ta[i + 1]))
        face((ba[i], ba[i + 1], bb[i + 1], bb[i]))
        face((ta[i], ta[i + 1], ba[i + 1], ba[i]))
        face((tb[i], bb[i], bb[i + 1], tb[i + 1]))
    face((ta[0], ba[0], bb[0], tb[0]))
    face((ta[n], tb[n], bb[n], ba[n]))
    new = list(set(bm.faces) - before)
    bmesh.ops.recalc_face_normals(bm, faces=new)
    return new


def roof():
    xo, yo = HW + OVER_S, HD + OVER_G
    for sx in (-1, 1):
        a, b = sorted((sx * 0.0, sx * (xo + 0.03)))
        corrugated_x(a, b, -yo - 0.04, yo + 0.04, sheet_z)
        xa, xb = sorted((sx * 0.0, sx * 0.2))                                  # ridge cap
        slot(slope(box((xa, -yo - 0.05, H_E + 0.175), (xb, yo + 0.05, H_E + 0.18))), ROOF_I)
        xa, xb = sorted((sx * xo, sx * (xo + T)))                              # fascia
        trim((xa, -yo, sheet_z(xo) - 0.17), (xb, yo, sheet_z(xo) - 0.01), 1)
        for sy in (-1, 1):                                                     # barge boards
            xa, xb = sorted((sx * 0.0, sx * (xo + T)))
            ya, yb = sorted((sy * yo, sy * (yo + T)))
            slope(trim((xa, ya, H_E + 0.18 - 0.2), (xb, yb, H_E + 0.18), 0))


def slab():
    fs = box((-HW - 0.06, -HD - 0.06, 0.0), (HW + 0.06, HD + 0.06, BASE), bevel=0.01, segs=1)
    uv_box(fs, 1.0)
    slot(fs, CONC_I)
    fs = box((DX0 - 0.2, -HD - 0.95, 0.0), (DX1 + 0.2, -HD - 0.06, BASE - 0.03), bevel=0.012, segs=1)
    uv_box(fs, 1.0)
    slot(fs, CONC_I)


def can(x, y, z, r, h, mat):
    slot(new_faces(tube, [Vector((x, y, z)), Vector((x, y, z + h))], r, sides=10), mat)


def tyre(x, y, z, r=0.32, w=0.19):
    slot(new_faces(tube, [Vector((x + r * math.cos(a), y + r * math.sin(a), z + w / 2))
                          for a in (2 * math.pi * i / 12 for i in range(12))], w / 2, sides=6, closed=True), RUB_I)


def inside():
    yb = HD - T
    # workbench on the back wall, the tool board over it
    x0, x1, y0 = -1.05, 0.75, yb - 0.62
    for i in range(4):
        plank((x0, y0 + i * 0.155, 0.83), (x1, y0 + (i + 1) * 0.155 - 0.004, 0.875), 0)
    for xl in (x0 + 0.05, x1 - 0.12):
        for yl in (y0 + 0.04, yb - 0.1):
            plank((xl, yl, BASE), (xl + 0.07, yl + 0.07, 0.83), 2)
        plank((xl, y0 + 0.04, 0.22), (xl + 0.07, yb - 0.03, 0.3), 1)
    for i in range(3):
        plank((x0 + 0.05, y0 + 0.05 + i * 0.18, 0.3), (x1 - 0.05, y0 + 0.05 + i * 0.18 + 0.17, 0.33), 0)
    slot(box((x0 + 0.1, y0 - 0.08, 0.875), (x0 + 0.26, y0 + 0.08, 0.98), bevel=0.006, segs=1), IRON_I)   # vise
    slot(new_faces(tube, [Vector((x0 + 0.18, y0 - 0.14, 0.93)), Vector((x0 + 0.18, y0 + 0.05, 0.93))], 0.012,
                   sides=6), IRON_I)
    plank((-0.95, yb - 0.025, 1.08), (0.7, yb, 1.68), 0)
    slot(box((-0.85, yb - 0.03, 1.3), (-0.3, yb - 0.026, 1.42)), IRON_I)                 # handsaw
    plank((-0.95, yb - 0.05, 1.29), (-0.84, yb - 0.026, 1.45), 2)
    plank((-0.15, yb - 0.05, 1.22), (-0.12, yb - 0.027, 1.55), 2)                           # hammer
    slot(box((-0.2, yb - 0.06, 1.52), (-0.07, yb - 0.027, 1.56)), IRON_I)
    for i, xs in enumerate((0.1, 0.22, 0.34)):                                             # spanners
        slot(box((xs, yb - 0.035, 1.25 + 0.03 * i), (xs + 0.03, yb - 0.027, 1.48)), IRON_I)
    can(0.45, y0 + 0.2, 0.875, 0.08, 0.16, RED_I)
    can(0.6, y0 + 0.35, 0.875, 0.06, 0.12, BLUE_I)
    slot(box((-0.6, y0 + 0.1, 0.875), (-0.25, y0 + 0.45, 1.05), bevel=0.005, segs=1), BOX_I)
    # shelves on the left wall
    xa, xb = -HW + T, -HW + T + 0.42
    for yy in (-0.75, 0.0, 0.75):
        plank((xa + 0.02, yy, BASE), (xa + 0.07, yy + 0.05, 1.75), 2)
        plank((xb - 0.05, yy, BASE), (xb, yy + 0.05, 1.75), 2)
    for zs in (0.4, 0.95, 1.5):
        plank((xa, -0.78, zs), (xb, 0.83, zs + 0.03), 1)
    items = [(BOX_I, -0.6, 0.43, 0.3, 0.38, 0.28), (BOX_I, -0.15, 0.43, 0.25, 0.36, 0.22), (RED_I, 0.35, 0.43, 0, 0, 0),
             (BLUE_I, 0.55, 0.43, 0, 0, 0), (BOX_I, 0.25, 0.98, 0.32, 0.4, 0.3), (RED_I, -0.55, 0.98, 0, 0, 0),
             (RED_I, -0.38, 0.98, 0, 0, 0), (BLUE_I, -0.2, 0.98, 0, 0, 0), (BOX_I, -0.45, 1.53, 0.4, 0.4, 0.2),
             (BLUE_I, 0.45, 1.53, 0, 0, 0)]
    for m, yy, zz, wy, wx, h in items:
        if m == BOX_I:
            slot(box((xa + 0.03, yy - wy / 2, zz), (xa + 0.03 + wx, yy + wy / 2, zz + h), bevel=0.006, segs=1), BOX_I)
        else:
            can(xa + 0.2, yy, zz, 0.085, 0.19, m)
    # the floor: old tyres, a ladder, a rake and a broom, a crate
    tyre(1.05, 0.55, BASE)
    tyre(1.07, 0.53, BASE + 0.19)
    lx = HW - T - 0.08
    for yy in (-0.95, -0.55):                                                # ladder against the right wall
        shear_x(plank((lx - 0.5, yy, BASE), (lx - 0.45, yy + 0.06, 2.0), 2), BASE, 0.22)
    for i in range(6):
        z = 0.35 + i * 0.28
        dx = 0.22 * (z - BASE)
        plank((lx - 0.5 + dx, -0.92, z), (lx - 0.45 + dx, -0.52, z + 0.035), 1)
    for xx, yy, head in ((1.15, -1.75, IRON_I), (0.95, -1.82, BOX_I)):       # rake, broom in the front corner
        slot(new_faces(tube, [Vector((xx, yy, BASE + 0.12)), Vector((xx + 0.25, yy + 0.08, 1.75))], 0.014,
                       sides=6), 0)
        slot(box((xx - 0.16, yy - 0.03, BASE), (xx + 0.16, yy + 0.03, BASE + 0.12)), head)
    for xc, yc in ((-0.4, 0.9),):
        for i in range(4):
            plank((xc, yc + i * 0.1, BASE), (xc + 0.5, yc + i * 0.1 + 0.09, BASE + 0.32), 0, bevel=0.002)


def door(sign, closed=False):
    """One leaf, built where it hangs; part() moves its origin onto the hinge. sign -1: left leaf, +1: right.
    Closed: the leaf is part of the body and its inside (ledges, braces) is never seen: left out."""
    global BEVEL
    BEVEL = 0.0 if closed else 0.003
    y0 = -HD
    hx = DX0 if sign < 0 else DX1
    w = (DX1 - DX0) / 2 - 0.008
    xa, xb = sorted((hx, hx - sign * w))
    z0, z1 = BASE + 0.02, DZ1 - 0.006
    n = 6
    bw = (xb - xa) / n
    for i in range(n):
        plank((xa + i * bw, y0, z0), (xa + (i + 1) * bw - 0.003, y0 + 0.022, z1), 2)
    yi = y0 + 0.022
    for zb in () if closed else (z0 + 0.15, (z0 + z1) / 2 - 0.05, z1 - 0.25):                 # ledges, a brace between each pair
        plank((xa + 0.04, yi, zb), (xb - 0.04, yi + 0.024, zb + 0.1), 0)
    lo_x = hx + 0.06 if sign < 0 else hx - 0.15                            # braces: hinge side low, latch side high
    for za, zb in () if closed else ((z0 + 0.25, (z0 + z1) / 2 - 0.05), ((z0 + z1) / 2 + 0.05, z1 - 0.25)):
        shear_x(plank((lo_x, yi, za), (lo_x + 0.09, yi + 0.024, zb), 2), za, -sign * (w - 0.21) / (zb - za))
    for zh in (z0 + 0.2, z1 - 0.2):                                         # strap hinges
        a, b = sorted((hx - sign * 0.02, hx - sign * 0.7))
        slot(box((a, y0 - 0.004, zh), (b, y0, zh + 0.035)), IRON_I)
        slot(new_faces(tube, [Vector((hx, y0 - 0.008, zh - 0.025)), Vector((hx, y0 - 0.008, zh + 0.06))], 0.009,
                       sides=6), IRON_I)
    if sign > 0:                                                            # hasp, padlock, a pull handle
        xe = hx - w
        slot(box((xe + 0.02, y0 - 0.006, 1.06), (xe + 0.2, y0, 1.1)), IRON_I)
        slot(box((xe - 0.02, y0 - 0.04, 0.98), (xe + 0.02, y0 - 0.015, 1.04), bevel=0.004, segs=1), IRON_I)
        slot(box((xe + 0.06, y0 - 0.05, 1.18), (xe + 0.08, y0 - 0.04, 1.4)), IRON_I)
        for zh in (1.18, 1.38):
            slot(box((xe + 0.06, y0 - 0.045, zh), (xe + 0.08, y0, zh + 0.02)), IRON_I)
    else:                                                                   # a drop bolt into the slab
        xe = hx + w - 0.06
        slot(box((xe - 0.012, y0 - 0.02, z0 - 0.05), (xe + 0.012, y0 - 0.004, 0.5)), IRON_I)


def build(prefix, wood, trim_mat, closed):
    """Closed (the game's, for now): one mesh, doors shut and built in, nothing inside. Open: the body and two
    door objects on their hinges, the junk inside."""
    global rng, BEVEL
    mats = [wood, trim_mat, "GalvRoof", "CastIron", "StepConcrete", "GarageCardboard", "GaragePaintRed",
            "GaragePaintBlue", "GarageRubber", "GarageGlass"]
    root = bpy.data.objects.new(prefix, None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.6
    bpy.context.scene.collection.objects.link(root)
    rng = random.Random(11)
    begin()
    slab()
    frame(closed)
    gable_wall(-HD, -HD + T, True)
    gable_wall(HD - T, HD, False)
    side_wall(-1, False)
    side_wall(1, True)
    corners_and_door_trim()
    window()
    roof()
    if closed:
        for sign in (-1, 1):
            door(sign, closed=True)
        BEVEL = 0.0
        part(prefix + "Body", mats, root)
        return root
    inside()
    part(prefix + "Body", mats, root)
    for sign, tag in ((-1, "DoorL"), (1, "DoorR")):
        rng = random.Random(20 + sign)
        begin()
        door(sign)
        BEVEL = 0.0
        hinge = Vector((DX0 if sign < 0 else DX1, -HD, 0.0))
        offset_verts(list(bm.faces), hinge)
        part(prefix + tag, mats, root, at=hinge)
    return root


stained_sheet("garage_green.png", (0.1, 0.17, 0.11), (0.36, 0.46, 0.34), (0.06, 0.1, 0.07))
stained_sheet("garage_cream.png", (0.42, 0.4, 0.33), (0.78, 0.75, 0.64), (0.3, 0.27, 0.2))
WOODS = (("Old", fg.MAT_WOOD, fg.MAT_WOOD), ("Red", "OuthouseStain", "OuthouseTrim"), ("Green", "GarageGreen", "GarageCream"))
roots = {}
for tag, wood, tmat in WOODS:
    roots[tag] = build("Garage" + tag, wood, tmat, True)
    roots[tag + "Open"] = build("Garage%sOpen" % tag, wood, tmat, False)
for ob in bpy.data.objects:
    if ob.type == "MESH":
        print(ob.name, "tris", sum(len(p.vertices) - 2 for p in ob.data.polygons))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
print("saved", OUT)

if "render" in sys.argv:
    sys.path.insert(0, HERE)
    import pkg_props as pp
    for k, tag in enumerate(("Old", "Red", "Green")):                      # (after the save: origins stay at 0)
        roots[tag].location.x = 4.5 * k
        roots[tag + "Open"].location.x = 15.0 + 4.5 * k
    bpy.data.objects["GarageRedOpenDoorL"].rotation_euler.z = math.radians(-105)
    bpy.data.objects["GarageRedOpenDoorR"].rotation_euler.z = math.radians(80)
    pp.render([("garage_old_corner.png", (-2.6, -3.6, 2.4), (-1.5, -2.0, 2.15), 40),
               ("garage_old.png", (-3.5, -11.5, 3.6), (4.5, 0, 1.3), 35),
               ("garage_old_back.png", (12.5, 8.5, 4.5), (4.5, 0, 1.2), 35),
               ("garage_old_open.png", (11.5, -11.5, 3.6), (19.5, 0, 1.3), 35),
               ("garage_old_inside.png", (19.6, -4.6, 1.6), (19.5, 0.8, 1.0), 30)], size=(1600, 900))
print("GARAGE DONE")
