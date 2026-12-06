"""Old-neighbourhood pallets and tyres (no refs: standard sizes). Light meshes, maps from old_yard_tex.py.

  Pallet / PalletBroken        1.2 x 0.8 x 0.144 m Euro-style pallet: 5 deck boards, 3 cross boards, 9 blocks,
                               3 bottom boards (240 triangles); broken: a deck board gone, one snapped and sprung up
  PalletStack                  seven pallets, a little askew (one broken), 1 m high
  PalletsLeaning               two pallets on their long edge, leaning back (to +Y) as against a wall, deck to -Y
  Tyre / TyreStack             an old 195/65 R15 car tyre (0.636 m across) lying flat; four of them stacked
  TyreBuried<Colour>           a tyre stood upright, the bottom third in a low mound of soil (C_world_dirt, the
                               scene's dirt), axle along Y: Black (worn rubber), White, Red, Yellow, Blue, Green
  TyreRowBuried<Black|White|Colours>   five of them in a row along X (2.9 m), the old yard / playground border

Origins: on the floor at the middle. Front: -Y.
Writes cs_environment_elements/props/assets/street/old_yard_props.blend (textures beside the street props'), and
unless RENDER=0, render/old_yard*.png beside this script.
Headless:  blender -b --factory-startup --python build_pallets_tyres.py
"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
LIB = os.path.join(os.path.dirname(HERE), "furniture", "old")
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "cs_environment_elements", "props", "assets", "street"))
TEXDIR = os.path.join(OUT_DIR, "textures")

bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(os.path.join(LIB, "bentwood_lib.py")).read())
exec(open(os.path.join(LIB, "playground_lib.py")).read())
TEX_DIR = TEXDIR

import old_yard_tex as tex     # noqa: E402
import pkg_props               # noqa: E402

# ================================================================ materials
COLOURS = ["White", "Red", "Yellow", "Blue", "Green"]
TEXTURED = {
    "PalletWood": ({"Base Color": "pallet_wood_diff_1k.jpg", "Roughness": "pallet_wood_rough_1k.jpg",
                    "Normal": "pallet_wood_nor_gl_1k.jpg"}, 0.7),
    "TyreRubber": ({"Base Color": "tyre_rubber_diff_1k.jpg", "Roughness": "tyre_rough_1k.jpg",
                    "Normal": "tyre_nor_gl_1k.jpg"}, 0.9),
}
for _c in COLOURS:
    TEXTURED[f"TyrePaint{_c}"] = ({"Base Color": f"tyre_paint_{_c.lower()}_diff_1k.jpg",
                                   "Roughness": "tyre_paint_rough_1k.jpg", "Normal": "tyre_nor_gl_1k.jpg"}, 0.9)
_prev_ensure = ensure_material


def ensure_material(name="OldWornWood"):
    if name.startswith("C_"):
        return pkg_props.nm.ensure(name)                # the scene's own material, shared by name when placed
    if name in TEXTURED and not bpy.data.materials.get(name):
        maps, strength = TEXTURED[name]
        return _textured(name, maps, strength)
    return _prev_ensure(name)


# ================================================================ helpers
def verts_of(faces):
    return {v for f in faces for v in f.verts}


def xform(faces, fn):
    for v in verts_of(faces):
        v.co = fn(v.co.copy())
    return faces


def setmat(faces, slot):
    for f in faces:
        f.material_index = slot
    return set(faces)


def drop_to_floor(faces):
    zmin = min(v.co.z for v in verts_of(faces))
    return xform(faces, lambda p: p - Vector((0, 0, zmin)))


def turn(deg, at=(0, 0, 0), axis="Z", about=(0, 0, 0)):
    m, c = Matrix.Rotation(math.radians(deg), 3, axis), Vector(about)
    return lambda p: m @ (p - c) + c + Vector(at)


def clean():
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")


# ================================================================ pallets
P_TILE = 1.2
DECK = [0.145, 0.1, 0.145, 0.1, 0.145]
DECK_GAP = (0.8 - sum(DECK)) / 4
XS = (-0.5275, 0.0, 0.5275)


def board(lo, hi, along, rng, jiggle=0.6):
    """A plank (box) with the grain along axis `along` (0 = X, 1 = Y), its own patch of the texture, a hair askew."""
    fs = box(lo, hi)
    du, dv = rng.random(), rng.random()
    for f in fs:
        f.normal_update()
        a = max(range(3), key=lambda i: abs(f.normal[i]))
        plane = [i for i in range(3) if i != a]
        if along in plane:
            ua, va = along, plane[0] if plane[1] == along else plane[1]
        else:
            ua, va = plane
        for l in f.loops:
            l[uvl].uv = (l.vert.co[ua] / P_TILE + du, l.vert.co[va] / P_TILE + dv)
    c = (Vector(lo) + Vector(hi)) / 2
    return xform(fs, turn(rng.uniform(-jiggle, jiggle), (rng.uniform(-0.003, 0.003), rng.uniform(-0.003, 0.003), 0),
                          about=c))


def pallet(rng, broken=False):
    fs = set()
    for yc, w in ((-0.35, 0.1), (0.0, 0.145), (0.35, 0.1)):                  # bottom boards, along X
        fs |= board((-0.6, yc - w / 2, 0.0), (0.6, yc + w / 2, 0.022), 0, rng)
    for x in XS:
        for yc, w in ((-0.35, 0.1), (0.0, 0.145), (0.35, 0.1)):              # blocks
            fs |= board((x - 0.0725, yc - w / 2, 0.022), (x + 0.0725, yc + w / 2, 0.1), 1, rng, jiggle=1.5)
        fs |= board((x - 0.0725, -0.4, 0.1), (x + 0.0725, 0.4, 0.122), 1, rng)  # cross boards, along Y
    y = -0.4
    for i, w in enumerate(DECK):                                              # deck boards, along X
        if broken and i == 1:
            y += w + DECK_GAP
            continue
        if broken and i == 3:                                                 # snapped, one half sprung up
            fs |= board((-0.6, y, 0.122), (0.04, y + w, 0.144), 0, rng)
            half = board((0.075, y, 0.122), (0.6, y + w, 0.144), 0, rng)
            fs |= xform(half, turn(-11, axis="Y", about=(0.6, 0, 0.144)))
        else:
            fs |= board((-0.6, y, 0.122), (0.6, y + w, 0.144), 0, rng)
        y += w + DECK_GAP
    return fs


def build_pallets():
    out = []
    begin(); pallet(random.Random(1)); clean()
    out.append(finish("Pallet", material=["PalletWood"]))
    begin(); pallet(random.Random(2), broken=True); clean()
    out.append(finish("PalletBroken", material=["PalletWood"]))
    begin()
    for i in range(7):
        rng = random.Random(10 + i)
        xform(pallet(rng, broken=(i == 4)), turn(rng.uniform(-2.5, 2.5),
                                                 (rng.uniform(-0.025, 0.025), rng.uniform(-0.02, 0.02), i * 0.1445)))
    clean()
    out.append(finish("PalletStack", material=["PalletWood"]))
    begin()
    for i, y in enumerate((0.0, -0.152)):
        fs = xform(pallet(random.Random(20 + i), broken=(i == 1)), turn(78, axis="X"))
        drop_to_floor(fs)
        xform(fs, lambda p, y=y, i=i: p + Vector((0.04 * i, y, 0)))
    ys = [v.co.y for v in bm.verts]
    xform(set(bm.faces), lambda p: p - Vector((0, (min(ys) + max(ys)) / 2, 0)))
    clean()
    out.append(finish("PalletsLeaning", material=["PalletWood"]))
    return out


# ================================================================ tyres
TYRE_PROF = [  # r, w (along the axle), v (texture row across the section)
    (0.190, 0.000, 0.00), (0.194, -0.068, 0.08), (0.215, -0.086, 0.14), (0.250, -0.097, 0.22),
    (0.285, -0.097, 0.30), (0.305, -0.089, 0.35), (0.315, -0.074, 0.40), (0.318, -0.030, 0.46),
    (0.318, 0.030, 0.54), (0.315, 0.074, 0.60), (0.305, 0.089, 0.65), (0.285, 0.097, 0.70),
    (0.250, 0.097, 0.78), (0.215, 0.086, 0.86), (0.194, 0.068, 0.92)]
TYRE_N, TYRE_U = 24, 4                     # segments; texture tiles round the tyre
HALF_W, TYRE_R = 0.097, 0.318
BURY_Z = 0.10                              # the hub's height above the ground when buried


def tyre(rng, slot=0):
    """A tyre round Z (lying), centred at the origin, its own random turn of the tread pattern."""
    u0 = rng.random()
    m = len(TYRE_PROF)
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / TYRE_N), r * math.sin(2 * math.pi * k / TYRE_N), w))
              for k in range(TYRE_N)] for r, w, _v in TYRE_PROF]
    faces = set()
    for i in range(m):
        j = (i + 1) % m
        vi, vj = TYRE_PROF[i][2], (TYRE_PROF[j][2] if j else 1.0)
        for k in range(TYRE_N):
            k2 = (k + 1) % TYRE_N
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[j][k2], rings[j][k]))
            f.smooth = True
            for l, (kk, vv) in zip(f.loops, ((k, vi), (k + 1, vi), (k + 1, vj), (k, vj))):
                l[uvl].uv = (u0 + kk / TYRE_N * TYRE_U, vv)
            faces.add(f)
    return setmat(faces, slot)


def buried(rng, slot, at_x=0.0):
    """A tyre stood up (axle along Y), the hub BURY_Z above the ground; the faces under the ground are dropped."""
    fs = xform(tyre(rng, slot), lambda p: Vector((p.x, p.z, p.y)))
    fs = xform(fs, turn(rng.uniform(-4, 4), (at_x, rng.uniform(-0.015, 0.015), BURY_Z + rng.uniform(-0.02, 0.015))))
    gone = [f for f in fs if all(v.co.z < 0.0 for v in f.verts)]   # under the ground
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    return fs - set(gone)


def mound(half_x, half_y, rng, slot, e=2.0, n=20):
    """A low hump of soil round the tyres' feet; UVs in metres (the scene's dirt maps by metre)."""
    rings = []
    for s, z in ((1.0, -0.015), (0.8, 0.028), (0.5, 0.05)):
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            c, sn = math.cos(a), math.sin(a)
            j = 1 + rng.uniform(-0.06, 0.06) * (s < 1)
            ring.append(bm.verts.new((half_x * s * j * math.copysign(abs(c) ** (2 / e), c),
                                      half_y * s * j * math.copysign(abs(sn) ** (2 / e), sn),
                                      z + rng.uniform(-0.008, 0.008) * (s < 1))))
        rings.append(ring)
    faces = set()
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            faces.add(bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])))
    faces.add(bm.faces.new(rings[-1]))
    faces.add(bm.faces.new(list(reversed(rings[0]))))
    for f in faces:
        f.smooth = True
        for l in f.loops:
            l[uvl].uv = (l.vert.co.x, l.vert.co.y)
    return setmat(faces, slot)


def build_tyres():
    out = []
    begin(); xform(tyre(random.Random(1)), lambda p: p + Vector((0, 0, HALF_W))); clean()
    out.append(finish("Tyre", material=["TyreRubber"]))
    begin()
    for i in range(4):
        rng = random.Random(2 + i)
        shift = Vector((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), HALF_W + i * 2 * HALF_W * 0.98))
        xform(tyre(rng), lambda p, shift=shift: p + shift)
    clean()
    out.append(finish("TyreStack", material=["TyreRubber"]))
    for c in ["Black"] + COLOURS:
        mat = "TyreRubber" if c == "Black" else f"TyrePaint{c}"
        begin(); rng = random.Random(30 + len(out))
        buried(rng, 0); mound(0.42, 0.19, rng, 1); clean()
        out.append(finish(f"TyreBuried{c}", material=[mat, "C_world_dirt"]))
    gap, count = 0.6, 5
    half = (count - 1) / 2 * gap
    for c in ("Black", "White", "Colours"):
        mats = (["TyreRubber"] if c == "Black" else [f"TyrePaint{c}"] if c == "White"
                else [f"TyrePaint{k}" for k in ("Red", "Yellow", "Blue", "Green", "White")])
        begin(); rng = random.Random(50 + len(out))
        for i in range(count):
            buried(rng, i % len(mats), at_x=i * gap - half)
        mound(half + 0.42, 0.2, rng, len(mats), e=5.0, n=28)
        clean()
        out.append(finish(f"TyreRowBuried{c}", material=mats + ["C_world_dirt"]))
    return out


# ================================================================ main
tex.make_all(TEXDIR)
pallets, tyres = build_pallets(), build_tyres()
for ob in bpy.data.objects:
    if ob.type == "MESH":
        ob.data.name = ob.name
pkg_props.save(os.path.join(OUT_DIR, "old_yard_props.blend"))

if os.environ.get("RENDER", "1") != "0":
    for i, ob in enumerate(pallets):
        ob.location = (-4.6 + i * 1.6, 1.4, 0)
    singles, rows = tyres[:8], tyres[8:]
    for i, ob in enumerate(singles):
        ob.location = (-4.4 + i * 0.95, -0.2, 0)
    for i, ob in enumerate(rows):
        ob.location = (-3.4 + i * 3.4, -1.6, 0)
    pkg_props.render([("old_yard.png", (0.0, -10.5, 4.6), (0.0, 0.0, 0.2), 26),
                      ("old_yard_pallets.png", (-2.2, -2.2, 2.2), (-2.2, 1.4, 0.35), 32),
                      ("old_yard_stack.png", (-3.0, -2.2, 1.6), (-3.45, -0.2, 0.35), 40),
                      ("old_yard_tyres.png", (-1.1, -3.6, 1.4), (-1.1, -0.2, 0.25), 32),
                      ("old_yard_rows.png", (0.0, -5.4, 1.9), (0.0, -1.6, 0.15), 32)],
                     ground=(-12, -8, 12, 8), samples=48, size=(1600, 900))
print("YARD PROPS DONE")
