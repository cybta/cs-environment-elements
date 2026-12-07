"""Old-neighbourhood clutter (refs: Desktop/ref/old props): burlap sacks and sandbags, 200 L oil drums, galvanised
trash cans. Light, game-ready meshes (about 170..2,000 triangles a piece); procedural maps from old_props_tex.py.

  SackStanding / SackLying     a tied grain sack (0.52 x 0.42 x 0.85 m standing), twine round the neck;
                               lying: along Y, the tied end to +Y
  SackPile                     two standing sacks and one lying in front of them (-Y)
  Sandbag / SandbagStack       a flat sandbag 0.58 x 0.36 x 0.13 m (along X); a 3-2-1 stack of six, 1.7 m long
  Drum<Blue|Red|Green>         200 L steel drum, 0.585 m across, 0.88 m high, paint peeling to rust, two bungs
  DrumRust                     the same, all rust
  BurnBarrel                   an open, burnt-out rusty drum with ash and charred sticks in it
  TrashCanGalv / TrashCanRusty galvanised can with 24 flutes and two side handles, 0.5 m across, 0.72 m with the lid;
                               the lid is a child (TrashCan<..>Lid, origin under the middle of its skirt)
  TrashCanRustyOpen            open, a full black bag inside, the lid leaning against it on the ground

Origins: on the floor at the middle. Front: -Y.
Writes cs_environment_elements/props/assets/street/old_street_props.blend + textures/, and unless RENDER=0,
render/old_props*.png beside this script.
Headless:  blender -b --factory-startup --python build_old_props.py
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

import old_props_tex as tex     # noqa: E402
import pkg_props                # noqa: E402

# ================================================================ materials
SIMPLE_MATERIALS.update({
    "SackTwine": ((0.30, 0.22, 0.13), 0.9, 0.0, None, 0),
    "CanWire": ((0.56, 0.56, 0.56), 0.42, 1.0, None, 0),
    "CanWireRust": ((0.22, 0.12, 0.07), 0.8, 0.3, None, 0),
    "TrashBag": ((0.022, 0.024, 0.026), 0.5, 0.0, None, 0),
    "BurnAsh": ((0.075, 0.07, 0.066), 0.95, 0.0, None, 0),
    "Charcoal": ((0.028, 0.024, 0.021), 0.95, 0.0, None, 0),
})


def _drum(diff, kind):
    return {"Base Color": diff, "Roughness": f"drum_{kind}_rough_1k.jpg", "Normal": f"drum_{kind}_nor_gl_1k.jpg"}


def _can(kind):
    return {"Base Color": f"can_{kind}_diff_1k.jpg", "Roughness": f"can_{kind}_rough_1k.jpg",
            "Metallic": f"can_{kind}_metal_1k.jpg", "Normal": f"can_{kind}_nor_gl_1k.jpg"}


TEXTURED = {
    "SackBurlap": ({"Base Color": "sack_burlap_diff_1k.jpg", "Normal": "sack_burlap_nor_gl_1k.jpg"}, 0.9),
    "DrumBlue": (_drum("drum_paint_blue_diff_1k.jpg", "paint"), 0.6),
    "DrumRed": (_drum("drum_paint_red_diff_1k.jpg", "paint"), 0.6),
    "DrumGreen": (_drum("drum_paint_green_diff_1k.jpg", "paint"), 0.6),
    "DrumRust": (_drum("drum_rust_diff_1k.jpg", "rust"), 0.7),
    "DrumBurnt": (_drum("drum_burnt_diff_1k.jpg", "rust"), 0.7),
    "CanGalv": (_can("galv"), 0.8),
    "CanRust": (_can("rust"), 0.8),
}
_prev_ensure = ensure_material


def ensure_material(name="OldWornWood"):
    if name in TEXTURED and not bpy.data.materials.get(name):
        maps, strength = TEXTURED[name]
        mat = _textured(name, maps, strength)
        if "Roughness" not in maps:
            next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Roughness"].default_value = 0.92
        return mat
    return _prev_ensure(name)


# ================================================================ mesh helpers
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


def lumper(rng, amp, waves=6, lo=7.0, hi=16.0):
    """Smooth random bumps in space (sum of plane waves), about +-amp."""
    ws = []
    for _ in range(waves):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * rng.uniform(lo, hi)
        ws.append((d, rng.uniform(0, 2 * math.pi)))
    return lambda p: amp * sum(math.sin(d.dot(p) + ph) for d, ph in ws) / math.sqrt(waves)


def loft(rings, u_span, vf):
    """Quads between rings of n points (same n, same turning sense). U = k / n * u_span, V = vf(co)."""
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    n, faces = len(vr[0]), []
    for a, b in zip(vr, vr[1:]):
        for k in range(n):
            k2 = (k + 1) % n
            f = bm.faces.new((a[k], a[k2], b[k2], b[k]))
            f.smooth = True
            for l, kk in zip(f.loops, (k, k + 1, k + 1, k)):
                l[uvl].uv = (kk / n * u_span, vf(l.vert.co))
            faces.append(f)
    return vr, set(faces)


def fan(ring, centre, uv):
    """Triangles from a ring of verts to a new centre point; uv(co) -> (u, v)."""
    c = bm.verts.new(centre)
    faces = set()
    for k in range(len(ring)):
        f = bm.faces.new((ring[k], ring[(k + 1) % len(ring)], c))
        f.smooth = True
        for l in f.loops:
            l[uvl].uv = uv(l.vert.co)
        faces.add(f)
    return faces


def lathe_uv(profile, n, vf=lambda z: z, planar=(0.3, 0.5, 1 / 1.84, 1.0), disp=None):
    """Revolve (r, z) round Z, r = 0 -> one centre vertex. Walls: U = k / n, V = vf(z); faces facing up or down are
    mapped flat: (cu + x * su, cv + y * sv). disp(angle, r, z) -> radial offset (dents)."""
    cu, cv, su, sv = planar
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append(bm.verts.new((0, 0, z)))
            continue
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            rr = r + (disp(a, r, z) if disp else 0.0)
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rings.append(ring)
    faces = set()
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            k2 = (k + 1) % n
            if isinstance(A, list) and isinstance(B, list):
                vs, ks = (A[k], A[k2], B[k2], B[k]), (k, k + 1, k + 1, k)
            elif isinstance(B, list):
                vs, ks = (A, B[k2], B[k]), (k + 0.5, k + 1, k)
            else:
                vs, ks = (A[k], A[k2], B), (k, k + 1, k + 0.5)
            f = bm.faces.new(vs)
            f.smooth = True
            f.normal_update()
            flat = abs(f.normal.z) > 0.7
            for l, kk in zip(f.loops, ks):
                p = l.vert.co
                l[uvl].uv = (cu + p.x * su, cv + p.y * sv) if flat else (kk / n, vf(p.z))
            faces.add(f)
    return faces


def clean():
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")


def yaw_move(deg, at):
    m = Matrix.Rotation(math.radians(deg), 3, "Z")
    return lambda p: m @ p + Vector(at)


def drop_to_floor(faces):
    zmin = min(v.co.z for v in verts_of(faces))
    return xform(faces, lambda p: p - Vector((0, 0, zmin)))


# ================================================================ sacks
SACK = [(0.000, 0.255, 0.150), (0.030, 0.262, 0.190), (0.100, 0.245, 0.208), (0.220, 0.228, 0.200),
        (0.330, 0.214, 0.188), (0.440, 0.226, 0.200), (0.555, 0.214, 0.190), (0.630, 0.180, 0.163),
        (0.685, 0.118, 0.106), (0.718, 0.062, 0.056), (0.745, 0.042, 0.040), (0.772, 0.052, 0.046),
        (0.808, 0.078, 0.064), (0.842, 0.090, 0.072)]
NECK_Z, SACK_N, BURLAP_TILE = 0.745, 16, 0.5
BURLAP, TWINE = 0, 1


def superellipse(wx, wy, n, e, z=0.0):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        pts.append(Vector((wx * math.copysign(abs(c) ** (2 / e), c), wy * math.copysign(abs(s) ** (2 / e), s), z)))
    return pts


def sack(seed, lean=0.0, round_bottom=False):
    """A standing tied sack on the floor at the origin (burlap + twine faces); round_bottom: the bottom bulges
    (for one laid down, where the flat bottom would show)."""
    rng = random.Random(seed)
    lump = lumper(rng, 0.011)
    rings = []
    for idx, (z, wx, wy) in enumerate(SACK):
        wx *= 1 + rng.uniform(-0.03, 0.03)
        wy *= 1 + rng.uniform(-0.03, 0.03)
        e = 3.2 if z < 0.05 else (2.6 if z < 0.6 else 2.0)
        pleat = 0.0 if z < 0.64 else (0.07 if abs(z - NECK_Z) < 0.01 else (0.12 if z < NECK_Z else 0.22))
        ring = []
        for k, p in enumerate(superellipse(wx, wy, SACK_N, e, z)):
            if 0.02 < z < 0.66:
                p += Vector((p.x, p.y, 0)).normalized() * lump(p)
            m = 1 + pleat * (1 if k % 2 else -1) * rng.uniform(0.5, 1.0)
            p.x, p.y = p.x * m, p.y * m
            if idx == len(SACK) - 1:
                p.z += rng.uniform(-0.02, 0.016)
            p.x += lean * (z / 0.85) ** 2
            ring.append(p)
        rings.append(ring)
    vr, faces = loft(rings, 3, lambda co: co.z / BURLAP_TILE)          # whole tiles round: no seam
    flat = lambda co: (co.x / BURLAP_TILE + 0.3, co.y / BURLAP_TILE + 0.6)
    if round_bottom:
        faces |= fan(list(reversed(vr[0])), (0, 0, -0.045), flat)
    else:
        bottom = bm.faces.new(list(reversed(vr[0])))
        for l in bottom.loops:
            l[uvl].uv = flat(l.vert.co)
        faces.add(bottom)
    faces |= fan(vr[-1], (lean * 0.98, 0, 0.80), flat)
    burlap = setmat(faces, BURLAP)
    lx = lean * (NECK_Z / 0.85) ** 2
    tie = [(lx + 0.047 * math.cos(a), 0.045 * math.sin(a), NECK_Z + 0.004 * math.sin(3 * a))
           for a in (2 * math.pi * k / 14 for k in range(14))]
    twine = ring_tube(tie, 0.0085, (0, 0, 1), sides=5)
    twine |= bent([(lx + 0.04, -0.03, NECK_Z), (lx + 0.07, -0.05, NECK_Z - 0.03), (lx + 0.075, -0.06, NECK_Z - 0.09)],
                  0.0055, bend=0.02, sides=5)
    return burlap | setmat(twine, TWINE)


def lay_down(faces):
    """Turn a standing sack onto its side: along Y, tied end to +Y, flattened under its weight, on the floor."""
    def fn(p):
        z0 = p.z
        q = Vector((p.x * 1.08, z0 - 0.40, p.y * 0.70))
        if z0 > 0.66:                                    # the neck and tuft droop
            q.z -= (z0 - 0.66) * 0.55
        return q
    xform(faces, fn)
    drop_to_floor(faces)
    xform(faces, lambda p: Vector((p.x, p.y, 0.035 - (0.035 - p.z) * 0.25 if p.z < 0.035 else p.z)))
    return drop_to_floor(faces)


def sandbag(seed):
    """A flat filled sandbag along X on the floor at the origin, 0.58 x 0.36 x ~0.13 m."""
    rng = random.Random(seed)
    lump = lumper(rng, 0.006, lo=9, hi=20)
    L, W, Hh, n = 0.58, 0.178, 0.07, 14
    stations = [(0.015, 0.55), (0.06, 0.86), (0.16, 0.98), (0.5, 1.0), (0.84, 0.98), (0.94, 0.86), (0.985, 0.55)]
    rings = []
    for t, s in stations:
        x = (t - 0.5) * L
        ring = []
        for p in superellipse(W * s ** 0.45 * (1 + rng.uniform(-0.03, 0.03)), Hh * s, n, 2.5):
            q = Vector((x, p.x, p.y))
            q += Vector((0, p.x, p.y)).normalized() * lump(q)
            ring.append(q)
        rings.append(ring)
    vr, faces = loft(rings, 2, lambda co: co.x / BURLAP_TILE)
    end = lambda co: (co.y / BURLAP_TILE + 0.1, co.z / BURLAP_TILE + 0.2)
    faces |= fan(list(reversed(vr[0])), (-L / 2, 0, 0), end)
    faces |= fan(vr[-1], (L / 2, 0, 0), end)
    xform(faces, lambda p: Vector((p.x, p.y, max(p.z, -Hh * 0.72) + (p.z + Hh * 0.72) * 0.08 * (p.z < -Hh * 0.72))))
    xform(faces, lambda p: Vector((p.x, p.y, p.z if p.z < 0.03 else 0.03 + (p.z - 0.03) * 0.9)))
    return setmat(drop_to_floor(faces), BURLAP)


def build_sacks():
    mats = ["SackBurlap", "SackTwine"]
    out = []
    begin(); sack(1, lean=0.015); clean()
    out.append(finish("SackStanding", material=mats))
    begin(); lay_down(sack(2, round_bottom=True)); clean()
    out.append(finish("SackLying", material=mats))
    begin()
    xform(sack(3, lean=0.025), yaw_move(10, (-0.25, 0.06, 0)))
    xform(sack(4, lean=-0.035), yaw_move(-14, (0.26, 0.09, 0)))
    xform(lay_down(sack(5, round_bottom=True)), yaw_move(97, (0.0, -0.40, 0)))
    clean()
    out.append(finish("SackPile", material=mats))
    begin(); sandbag(6); clean()
    out.append(finish("Sandbag", material=mats))
    begin()
    k = 10
    for row, (count, z) in enumerate(((3, 0.0), (2, 0.10), (1, 0.198))):
        for i in range(count):
            x = (i - (count - 1) / 2) * 0.56
            xform(sandbag(k), yaw_move(random.Random(k).uniform(-5, 5), (x, random.Random(k + 50).uniform(-0.02, 0.02), z)))
            k += 1
    clean()
    out.append(finish("SandbagStack", material=mats))
    return out


# ================================================================ oil drums
DR, DH, DRUM_N = 0.2925, 0.88, 24
HOOPS = (0.293, 0.587)


HOOP_W = 0.012                                             # half a rolling hoop's height


def drum_profile(open_top=False):
    """The user's reshaped drum (2026-12-06, in lot C1's drum-old-rusty-1): sharper rolling hoops (+-12 mm, were
    +-24) and one ring above the bottom chime and under the top one (two before), the bottom one drawn in a little."""
    P = [(0.0, 0.012), (DR - 0.016, 0.012), (DR - 0.012, 0.0), (DR - 0.002, 0.0), (DR + 0.003, 0.010),
         (DR - 0.0092, 0.024)]
    for hz in HOOPS:
        P += [(DR - 0.002, hz - HOOP_W), (DR + 0.010, hz), (DR - 0.002, hz + HOOP_W)]
    P += [(DR - 0.0017, DH - 0.022), (DR + 0.003, DH - 0.010), (DR - 0.002, DH), (DR - 0.012, DH - 0.005)]
    if open_top:                                           # inner wall: rings at the outer ones' heights (dents)
        zs = [0.024] + [hz + d for hz in HOOPS for d in (-HOOP_W, 0.0, HOOP_W)] + [DH - 0.022]
        P += [(DR - 0.009, DH - 0.02)] + [(DR - 0.009, z) for z in reversed(zs) if z > 0.06] + [(DR - 0.009, 0.06),
                                                                                             (0.0, 0.06)]
    else:
        P += [(DR - 0.016, DH - 0.016), (DR - 0.03, DH - 0.014), (0.0, DH - 0.012)]
    return P


def denter(seed, amp):
    """Inward dents in the drum wall, the same at any radius (so an inner wall follows the outer one)."""
    rng = random.Random(seed)
    ws = [(rng.randint(1, 4), rng.uniform(0, 6.3), rng.uniform(5, 14), rng.uniform(0, 6.3)) for _ in range(5)]

    def disp(a, r, z):
        if r < DR - 0.02 or not 0.04 < z < DH - 0.04:
            return 0.0
        s = sum(math.sin(m * a + p1) * math.sin(f * z + p2) for m, p1, f, p2 in ws) / 2.2
        return -amp * max(0.0, s) ** 1.5
    return disp


def drum(name, mat, seed, dent=0.007):
    begin()
    lathe_uv(drum_profile(), DRUM_N, disp=denter(seed, dent))
    top = DH - 0.012
    for (x, y), r in (((0.205, 0.035), 0.032), ((-0.2, -0.05), 0.02)):          # the two bungs
        b = lathe_uv([(0.0, top + 0.013), (r, top + 0.013), (r + 0.003, top + 0.005), (r + 0.004, top - 0.003),
                      (0.0, top - 0.003)], 8)
        xform(b, lambda p, x=x, y=y: p + Vector((x, y, 0)))
    clean()
    return finish(name, material=[mat])


def burn_barrel():
    begin()
    lathe_uv(drum_profile(open_top=True), DRUM_N, disp=denter(9, 0.012))
    rng = random.Random(21)
    ash = lathe_uv([(0.0, 0.335), (0.14, 0.32), (DR - 0.012, 0.30), (DR - 0.012, 0.27), (0.0, 0.27)], 12)
    xform(ash, lambda p: p + Vector((0, 0, 0.012 * math.sin(p.x * 31 + 1) * math.cos(p.y * 27) if p.z > 0.29 else 0)))
    setmat(ash, 1)
    for i in range(4):                                     # charred sticks poking out of the ash
        sl = rng.uniform(0.7, 0.85)
        st = box((-sl / 2, -0.018, -0.018), (sl / 2, 0.018, 0.018), bevel=0.006, segs=1)
        tilt = Matrix.Rotation(math.radians(-rng.uniform(60, 72)), 3, "Y")
        turn = Matrix.Rotation(math.radians(i * 95 + rng.uniform(-20, 20)), 3, "Z")
        at = turn @ Vector((rng.uniform(-0.03, 0.03), 0, 0)) + Vector((0, 0, 0.58))
        xform(st, lambda p, m=turn @ tilt, at=at: m @ p + at)
        setmat(st, 2)
    clean()
    return finish("BurnBarrel", material=["DrumBurnt", "BurnAsh", "Charcoal"])


def build_drums():
    return [drum("DrumBlue", "DrumBlue", 3), drum("DrumRed", "DrumRed", 4), drum("DrumGreen", "DrumGreen", 5),
            drum("DrumRust", "DrumRust", 6, dent=0.009), burn_barrel()]


# ================================================================ trash cans
CR0, CR1, CH, CAN_N = 0.212, 0.248, 0.672, 24
LID_Z = 0.648                                              # the lid's origin: under the middle of its skirt
CAN_BASE_UV = (0.6, 0.855, 0.5 / 1.45, 0.5)               # flat faces into the strip V 0.72..0.99 (no flutes)
LID_UV = (0.15, 0.855, 0.5 / 1.45, 0.5)
METAL, WIRE, BAG = 0, 1, 2


def cr(z):
    return CR0 + (CR1 - CR0) * z / CH


def can_profile():
    return [(0.0, 0.014), (cr(0) - 0.012, 0.014), (cr(0) - 0.008, 0.0), (cr(0) + 0.002, 0.0),
            (cr(0.015) + 0.007, 0.015), (cr(0.04) + 0.008, 0.04), (cr(0.062) + 0.001, 0.062),
            (cr(0.075), 0.075), (cr(0.31), 0.31), (cr(0.548), 0.548),
            (cr(0.56) + 0.001, 0.56), (cr(0.572) + 0.008, 0.572), (cr(0.61) + 0.008, 0.61), (cr(0.622) + 0.001, 0.622),
            (cr(0.646), 0.646), (cr(0.656) + 0.008, 0.656), (cr(0.668) + 0.006, 0.668), (cr(CH) - 0.002, CH),
            (cr(0.664) - 0.007, 0.664), (cr(0.05) - 0.006, 0.045), (0.0, 0.045)]


def can_body(bag=False, dent=0.0):
    disp = None
    if dent:
        rng = random.Random(31)
        ws = [(rng.randint(1, 3), rng.uniform(0, 6.3), rng.uniform(6, 12), rng.uniform(0, 6.3)) for _ in range(4)]
        disp = lambda a, r, z: (-dent * max(0.0, sum(math.sin(m * a + p) * math.sin(f * z + q) for m, p, f, q in ws) / 2)
                                if 0.09 < z < 0.53 else 0.0)
    metal = lathe_uv(can_profile(), CAN_N, planar=CAN_BASE_UV, disp=disp)
    wire, clips = set(), set()
    out = cr(0.52) + 0.004
    for s in (-1, 1):                                       # side handles: wire loops hanging from two clips
        for y in (-0.048, 0.048):
            x0, x1 = sorted((s * (out - 0.004), s * (out + 0.006)))
            clips |= box((x0, y - 0.011, 0.505), (x1, y + 0.011, 0.535), bevel=0.003, segs=1)
        loop = [(s * (out + 0.004), -0.048, 0.52), (s * (out + 0.012), -0.048, 0.47),
                (s * (out + 0.012), 0.048, 0.47), (s * (out + 0.004), 0.048, 0.52)]
        wire |= bent(loop, 0.0038, bend=0.012, sides=6, seg=3)
    for f in clips:                                          # clip plates: a clean bit of the lids' strip
        for l in f.loops:
            l[uvl].uv = (0.8 + l.vert.co.y * 0.5, 0.75 + l.vert.co.z * 0.2)
    setmat(metal | clips, METAL)
    setmat(wire, WIRE)
    if bag:                                                  # a full black bag, crumpled at the top
        rng = random.Random(33)
        b = lathe_uv([(0.0, 0.625), (0.06, 0.618), (0.12, 0.60), (0.18, 0.582), (cr(0.56) - 0.009, 0.556),
                      (cr(0.5) - 0.009, 0.5), (0.0, 0.5)], 16)
        lump, fold = lumper(rng, 0.03, lo=14, hi=30), lumper(rng, 0.012, lo=40, hi=70)
        xform(b, lambda p: p + Vector((0, 0, lump(p) + fold(p))) if p.z > 0.54 else p)
        setmat(b, BAG)


def can_lid():
    rt = 0.258
    prof = [(0.0, 0.674), (rt, 0.668), (rt, LID_Z), (rt + 0.006, LID_Z),
            (rt + 0.006, 0.676), (rt - 0.003, 0.687), (0.215, 0.689), (0.205, 0.701), (0.14, 0.704),
            (0.13, 0.716), (0.075, 0.718), (0.0, 0.721)]
    metal = lathe_uv(prof, CAN_N, vf=lambda z: 0.70 + (z - LID_Z) * 0.5, planar=LID_UV)
    clips = set()
    for x in (-0.045, 0.045):
        clips |= box((x - 0.012, -0.012, 0.716), (x + 0.012, 0.012, 0.722), bevel=0.003, segs=1)
    metal |= clips
    for f in clips:
        for l in f.loops:
            l[uvl].uv = (LID_UV[0] + l.vert.co.x * LID_UV[2], LID_UV[1] + l.vert.co.y * LID_UV[3])
    wire = bent([(-0.045, 0, 0.72), (-0.04, 0, 0.742), (0.04, 0, 0.742), (0.045, 0, 0.72)], 0.0045, bend=0.012,
                sides=6, seg=3)
    setmat(metal, METAL)
    setmat(wire, WIRE)
    offset_verts(metal | wire, (0, 0, LID_Z))


def can(name, kind, bag=False, dent=0.0):
    mats = ["CanGalv" if kind == "galv" else "CanRust", "CanWire" if kind == "galv" else "CanWireRust", "TrashBag"]
    begin(); can_body(bag, dent); clean()
    ob = finish(name, material=mats)
    begin(); can_lid(); clean()
    lid = part(name + "Lid", mats, parent=ob, at=(0, 0, LID_Z))
    return ob, lid


def build_cans():
    galv, _ = can("TrashCanGalv", "galv")
    rusty, _ = can("TrashCanRusty", "rust", dent=0.006)
    opn, lid = can("TrashCanRustyOpen", "rust", bag=True, dent=0.006)
    phi, d = math.radians(-32), 0.335                       # the lid on its edge, leaning on the can (ref)
    lid.location = (d * math.cos(phi), d * math.sin(phi), 0.258)
    lid.rotation_euler = (0, math.radians(75), phi)
    return [galv, rusty, opn]


# ================================================================ main
tex.make_all(TEXDIR)
sacks, drums, cans = build_sacks(), build_drums(), build_cans()
for ob in bpy.data.objects:
    if ob.type == "MESH":
        ob.data.name = ob.name
pkg_props.save(os.path.join(OUT_DIR, "old_street_props.blend"))

if os.environ.get("RENDER", "1") != "0":
    for x0, obs, gap in ((-6.5, sacks, 1.25), (0.0, drums, 0.9), (5.5, cans, 0.85)):
        for i, ob in enumerate(obs):
            ob.location = (x0 + (i - (len(obs) - 1) / 2) * gap, 0, 0)
    bpy.data.objects["SandbagStack"].location.x += 0.4
    bpy.data.objects["TrashCanRusty"].rotation_euler.z = math.radians(20)
    pkg_props.render([("old_props.png", (0.0, -12.5, 4.6), (0.0, 0.0, 0.3), 26),
                      ("old_props_sacks.png", (-6.3, -6.2, 2.5), (-6.3, 0.0, 0.25), 40),
                      ("old_props_drums.png", (0.3, -4.8, 2.3), (0.0, 0.0, 0.42), 40),
                      ("old_props_cans.png", (5.8, -2.9, 1.5), (5.5, 0.0, 0.35), 40)],
                     ground=(-12, -8, 12, 8), samples=48, size=(1600, 900))
print("OLD PROPS DONE")
