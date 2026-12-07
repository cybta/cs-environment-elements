"""A modest old campfire for the yards (user, 2026-12-06: "a small modest fireplace more like a campaign style fireplace"):
Props > Old > Garden & Yard.

  Campfire          a ring of eleven field stones (sooted on the fire side) round a bed of ash and charcoal, four
                    half-burnt logs leant in over the stones (bark outside the ring, charred inside), a few charred
                    stubs in the ash, three spare logs beside it. 1.0 m across the stones, the spare logs out to +X.
  CampfireTripod    the same with a blackened iron tripod over it and a sooty pot hanging on a chain
  StumpSeat         a sawn tree round to sit on, 0.42 m high
  LogBench          a half log, flat side up, on two short rounds: 1.3 m

Origin: the ground, the fire's middle (each seat its own middle). The tripod's open side faces the front (-Y).
Slots: 0 CampfireAtlas (campfire_atlas_1k.png: stone, sooted stone, ash, char, scorch), 1 Firewood (the woodshed's
firewood_atlas_1k.png: end grain, bark, split wood), 2 CastIron (tripod and chain), 3 SootPot.

    blender -b --factory-startup --python build_campfire.py      (-- render: previews into render/ too)
Saves cs_environment_elements/props/assets/garden/campfire.blend (+ textures/campfire_atlas_1k.png).
"""
import os, sys, math, random, importlib.util
import bpy, bmesh
from mathutils import Vector, Matrix, noise

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "furniture", "old")
PKG = os.path.normpath(os.path.join(HERE, "..", "..", "cs_environment_elements"))
GARDEN = os.path.join(PKG, "props", "assets", "garden")
TEX = os.path.join(GARDEN, "textures")
OUT = os.path.join(GARDEN, "campfire.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(os.path.join(LIB, "bentwood_lib.py")).read())
exec(open(os.path.join(LIB, "playground_lib.py")).read())
sys.path.insert(0, HERE)
import campfire_tex     # noqa: E402

ATLAS_I, WOOD_I, IRON_I, POT_I = 0, 1, 2, 3
MATS = ["CampfireAtlas", "Firewood", "CastIron", "SootPot"]
SIMPLE_MATERIALS.update({"SootPot": ((0.028, 0.026, 0.024), 0.62, 0.45, None, 0)})
rng = random.Random(5)

RC = 0.42              # the stones' ring (centre line)
RA = 0.4               # the ash bed


def _image_mat(name, image, rough):
    mat, bsdf = _new_principled(name)
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(TEX, image), check_existing=True)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    return mat


_pg_ensure = ensure_material


def ensure_material(name="OldWornWood"):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    if name == "CampfireAtlas":
        return _image_mat(name, "campfire_atlas_1k.png", 0.92)
    if name == "Firewood":
        return _image_mat(name, "firewood_atlas_1k.png", 0.85)
    return _pg_ensure(name)


def mat(fs, i):
    for f in fs:
        f.material_index = i
    return fs


# ================================================================ stones and ash

def stone(centre, ang, size, seed):
    """A rough field stone: an icosphere pushed about by noise, flattened underneath, sunk 3 cm, its length along
    the ring. Faces turned to the fire take the sooted cell."""
    g = random.Random(seed)
    sx, sy, sz = size
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    vs = res["verts"]
    off = Vector((g.uniform(-50, 50), g.uniform(-50, 50), g.uniform(-50, 50)))
    for v in vs:
        d = v.co.normalized()
        d = Vector([math.copysign(abs(c) ** 0.6, c) for c in d]).normalized()      # a rounded, boxy field stone
        r = 1.0 + 0.1 * noise.noise(d * 1.4 + off) + 0.03 * noise.noise(d * 3.5 + off)
        p = Vector((d.x * sx, d.y * sy, d.z * sz)) * r
        p.z = max(p.z, -0.3 * sz)
        v.co = p
    fs = list({f for v in vs for f in v.link_faces})
    for f in fs:
        f.smooth = True
    zmin = min(v.co.z for v in vs)
    du, dv = g.uniform(0.1, 0.4), g.uniform(0.6, 0.9)
    for f in fs:
        f.normal_update()
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for l in f.loops:
            l[uvl].uv = (du + l.vert.co[a] * 0.4, dv + l.vert.co[b] * 0.4)
    tilt = Matrix.Rotation(g.uniform(-0.15, 0.15), 3, "X") @ Matrix.Rotation(g.uniform(-0.12, 0.12), 3, "Y")
    rot = Matrix.Rotation(ang + math.pi / 2, 3, "Z") @ tilt
    for v in vs:
        v.co = rot @ (v.co - Vector((0, 0, zmin))) + Vector(centre) + Vector((0, 0, -0.03))
    inward = -Vector((math.cos(ang), math.sin(ang), 0))
    for f in fs:
        f.normal_update()
        c = f.calc_center_median()
        f.material_index = ATLAS_I
        if f.normal.dot(inward) > 0.3 and c.z > 0.0:
            for l in f.loops:
                l[uvl].uv.x += 0.5                    # the sooted cell
    return max(v.co.z for v in vs)


def ring():
    """Eleven stones round the fire; returns [(angle, top height)] to rest the logs on."""
    tops = []
    n = 11
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.15, 0.15)) / n
        r = RC + rng.uniform(-0.03, 0.03)
        size = (rng.uniform(0.11, 0.14), rng.uniform(0.08, 0.1), rng.uniform(0.085, 0.11))
        top = stone((r * math.cos(a), r * math.sin(a), 0.0), a, size, 100 + i)
        tops.append((a, top))
    return tops


def ash():
    """The fire bed: a low dome of ash, its edge sunk under the ground; UVs round the ash cell's middle."""
    rings = [(0.0, 0.05), (0.14, 0.04), (0.27, 0.022), (RA, -0.012)]
    segs = 16
    centre = bm.verts.new((0, 0, rings[0][1]))
    prev = None
    loops = []
    for r, z in rings[1:]:
        loop = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            rr = r * (1 + 0.06 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, r * 5))))
            loop.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z + 0.008 * noise.noise(
                Vector((math.cos(a) * 3, math.sin(a) * 3, 1.7))))))
        loops.append(loop)
    fs = []
    for k in range(segs):
        fs.append(bm.faces.new((centre, loops[0][k], loops[0][(k + 1) % segs])))
    for a, b in zip(loops, loops[1:]):
        for k in range(segs):
            k2 = (k + 1) % segs
            fs.append(bm.faces.new((a[k], b[k], b[k2], a[k2])))
    for f in fs:
        f.material_index = ATLAS_I
        f.smooth = True
        for l in f.loops:
            p = l.vert.co
            l[uvl].uv = (0.25 + 0.24 * p.x / RA, 0.25 + 0.24 * p.y / RA)


# ================================================================ logs

def log(a, b, r, parts, cap_a="END", cap_b="CHAR", sides=7, taper=1.0):
    """A log from a to b, radius r (b's end `taper` times that). parts: [(t0, t1, kind)] along it, kind BARK (the
    firewood atlas's bark), SCORCH (bark going to char) or CHAR. Caps: END (end grain) or CHAR: a broken, crumbled
    tip (a fan to a point off the middle, its rim ragged along the log) in the char cell's ashy end.
    The charred length is eaten away unevenly (each of its rings thinner here and there); its UVs run the char cell
    from U .5 (where the scorch ends) to about 1 (the tip), so the ash and crust gather at the burnt end."""
    a, b = Vector(a), Vector(b)
    axis = b - a
    L = axis.length
    d = axis.normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    n1 = d.cross(up).normalized()
    n2 = d.cross(n1).normalized()
    wob = [rng.uniform(0.9, 1.1) for _ in range(sides)]
    spin = rng.uniform(0, 2 * math.pi)
    ts = sorted({t for p in parts for t in p[:2]})
    char_t = min((p[0] for p in parts if p[2] == "CHAR"), default=1.0)
    rings = {}
    for t in ts:
        rr = r * (1 + (taper - 1) * t)
        burnt = t > char_t + 1e-6 or (t <= 1e-6 and cap_a == "CHAR")
        c = a + axis * t
        ring = []
        for k in range(sides):
            ang = spin + 2 * math.pi * k / sides
            jag = rng.uniform(0.8, 1.04) if burnt else 1.0
            along = d * rng.uniform(-0.25, 0.25) * r if burnt and t in (ts[0], ts[-1]) else Vector()
            ring.append(bm.verts.new(c + along + (n1 * math.cos(ang) + n2 * math.sin(ang)) * rr * wob[k] * jag))
        rings[t] = ring

    def char_u(t):
        return 0.5 + 0.47 * (t - char_t) / max(1.0 - char_t, 1e-6)

    for t0, t1, kind in parts:
        A, B = rings[t0], rings[t1]
        for k in range(sides):
            k2 = (k + 1) % sides
            f = bm.faces.new((A[k], A[k2], B[k2], B[k]))
            f.smooth = True
            uv = []
            for t, kk in ((t0, k), (t0, k + 1), (t1, k + 1), (t1, k)):
                if kind == "BARK":
                    uv.append((0.5 + 0.5 * kk / sides, 0.5 + min(0.49, 0.45 * t * L)))
                elif kind == "SCORCH":
                    uv.append((0.5 + 0.5 * (t - t0) / (t1 - t0), 0.005 + 0.24 * kk / sides))
                else:
                    uv.append((char_u(t), 0.255 + 0.24 * kk / sides))
            for l, p in zip(f.loops, uv):
                l[uvl].uv = p
            f.material_index = WOOD_I if kind == "BARK" else ATLAS_I
    for t, kind, rev in ((ts[0], cap_a, True), (ts[-1], cap_b, False)):
        loop = rings[t]
        c = sum((v.co for v in loop), Vector()) / sides
        if kind == "END":
            f = bm.faces.new(list(reversed(loop)) if rev else loop)
            f.smooth = False
            f.material_index = WOOD_I
            for l in f.loops:
                q = l.vert.co - c
                l[uvl].uv = (0.25 + 0.22 * q.dot(n1) / r, 0.75 + 0.22 * q.dot(n2) / r)
            continue
        out = -d if rev else d                                # the broken end: a ragged point
        tip = bm.verts.new(c + out * r * rng.uniform(0.25, 0.6) + (n1 * rng.uniform(-1, 1) + n2 * rng.uniform(-1, 1))
                           * r * 0.2)
        for k in range(sides):
            k2 = (k + 1) % sides
            f = bm.faces.new((loop[k2], loop[k], tip) if rev else (loop[k], loop[k2], tip))
            f.smooth = True
            f.material_index = ATLAS_I
            for l in f.loops:
                if l.vert is tip:
                    l[uvl].uv = (0.985, 0.255 + 0.24 * (k + 0.5) / sides)
                else:
                    kk = k + 1 if l.vert is loop[k2] else k          # (the seam: loop[0] as `sides`)
                    l[uvl].uv = (0.93, 0.255 + 0.24 * kk / sides)


def fire_logs(tops):
    """Four half-burnt logs leant in over the stones from round the ring, their charred ends in the ash."""
    for i, base in enumerate((0.35, 1.95, 3.5, 5.0)):
        a = base + rng.uniform(-0.15, 0.15)
        top = min(tops, key=lambda s: abs((s[0] - a + math.pi) % (2 * math.pi) - math.pi))[1]
        r = rng.uniform(0.042, 0.055)
        d = Vector((math.cos(a), math.sin(a), 0))
        inner = d * rng.uniform(0.04, 0.09) + Vector((0, 0, 0.05 + r * 0.5))
        rest = d * RC + Vector((0, 0, top + r * 0.85))
        out = inner + (rest - inner) * ((0.64 - 0.06) / (RC - 0.06))
        side = Vector((-d.y, d.x, 0)) * rng.uniform(-0.04, 0.04)
        log(out + side, inner, r, [(0.0, 0.34, "BARK"), (0.34, 0.5, "SCORCH"), (0.5, 0.76, "CHAR"),
                                   (0.76, 1.0, "CHAR")], "END", "CHAR", taper=0.72)
    for i in range(4):                                     # charred stubs and coals in the ash
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.05, 0.2)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.04))
        h = rng.uniform(0, math.pi)
        d = Vector((math.cos(h), math.sin(h), 0)) * rng.uniform(0.05, 0.09)
        log(c - d, c + d, rng.uniform(0.02, 0.03), [(0.0, 1.0, "CHAR")], "CHAR", "CHAR", sides=5, taper=0.8)


def spare_logs():
    """Three logs ready to burn beside the fire (+X), one across them."""
    for k, (y, z) in enumerate(((-0.11, 0.0), (0.0, 0.0), (0.11, 0.0), (-0.055, 0.1))):
        r = rng.uniform(0.045, 0.055)
        x0 = 0.68 + rng.uniform(-0.02, 0.02)
        x1 = x0 + rng.uniform(0.38, 0.46)
        dy = rng.uniform(-0.02, 0.02)
        if k == 3:
            log((x0 + 0.04, y + dy, z + r * 2 - 0.01), (x1 - 0.02, y + 0.11 - dy, z + r * 2 - 0.01), r,
                [(0.0, 1.0, "BARK")], "END", "END", sides=8)
        else:
            log((x0, y + dy, r * 0.95), (x1, y - dy, r * 0.95), r, [(0.0, 1.0, "BARK")], "END", "END", sides=8)


# ================================================================ tripod and pot

APEX = Vector((0, 0, 1.18))
POT_Z = 0.34


def tripod():
    for a in (math.pi / 2, math.pi / 2 + 2.1, math.pi / 2 - 2.1):       # one leg at the back, the front open
        foot = Vector((math.cos(a) * 0.66, math.sin(a) * 0.66, -0.04))
        d = (APEX - foot).normalized()
        mat(new_faces(tube, [foot, APEX + d * 0.09], 0.009, sides=6), IRON_I)
    mat(new_faces(tube, [APEX + Vector((0.025, 0, -0.03)), APEX + Vector((-0.025, 0, -0.03))], 0.014, sides=6), IRON_I)
    mat(chain(APEX + Vector((0, 0, -0.04)), Vector((0, 0, POT_Z + 0.3)), wire=0.004, pitch=0.07, width=0.02,
              sides=3), IRON_I)


def pot():
    prof = [(0.0, 0.0), (0.085, 0.0), (0.112, 0.018), (0.12, 0.06), (0.118, 0.14), (0.127, 0.15), (0.121, 0.156),
            (0.109, 0.148), (0.11, 0.06), (0.1, 0.022), (0.0, 0.014)]
    fs = new_faces(lathe, prof, segs=14)
    for v in {v for f in fs for v in f.verts}:
        v.co.z += POT_Z
    mat(fs, POT_I)
    bail = [Vector((math.cos(t) * 0.128, 0, POT_Z + 0.12 + math.sin(t) * 0.18)) for t in
            [math.pi * k / 10 for k in range(11)]]
    mat(new_faces(tube, bail, 0.0045, sides=5), IRON_I)
    for sx in (-1, 1):                                                   # the ears the bail hooks into
        mat(box((sx * 0.128 - 0.008, -0.01, POT_Z + 0.105), (sx * 0.128 + 0.008, 0.01, POT_Z + 0.135)), POT_I)


# ================================================================ seats

def stump(x, y, r, h, seed_spin=0.0):
    """A sawn round standing on end: end grain on top, bark round it, its foot flared and sunk 3 cm."""
    sides = 9
    rings = []
    for z, s in ((-0.03, 1.12), (0.04, 1.04), (h, 1.0)):
        rings.append([bm.verts.new((x + math.cos(seed_spin + 2 * math.pi * k / sides) * r * s * rng.uniform(0.95, 1.05),
                                    y + math.sin(seed_spin + 2 * math.pi * k / sides) * r * s * rng.uniform(0.95, 1.05),
                                    z + (rng.uniform(-0.008, 0.008) if z == h else 0))) for k in range(sides)])
    for i in range(2):
        for k in range(sides):
            k2 = (k + 1) % sides
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            f.smooth, f.material_index = True, WOOD_I
            for l, (kk, zi) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                z = l.vert.co.z + 0.03
                l[uvl].uv = (0.5 + 0.5 * kk / sides, 0.5 + min(0.49, 0.9 * z))
    f = bm.faces.new(rings[-1])
    f.material_index = WOOD_I
    for l in f.loops:
        q = l.vert.co
        l[uvl].uv = (0.25 + 0.22 * (q.x - x) / r, 0.75 + 0.22 * (q.y - y) / r)


def half_log(x0, x1, z, r):
    """A half log along X, flat (split wood) side up at z, the bark round underneath."""
    sides = 6
    pts = [(math.cos(math.pi + math.pi * k / sides) * r, math.sin(math.pi + math.pi * k / sides) * r)
           for k in range(sides + 1)]           # y, dz: the lower half circle, y from -r to +r
    ends = []
    for x in (x0, x1):
        ends.append([bm.verts.new((x, py, z + pz * 0.85)) for py, pz in pts])
    A, B = ends
    for k in range(sides):
        f = bm.faces.new((A[k + 1], A[k], B[k], B[k + 1]))
        f.smooth, f.material_index = True, WOOD_I
        for l, (kk, xx) in zip(f.loops, ((k + 1, 0), (k, 0), (k, 1), (k + 1, 1))):
            l[uvl].uv = (0.5 + 0.5 * kk / sides, 0.5 + 0.35 * xx)
    f = bm.faces.new((A[0], A[sides], B[sides], B[0]))                  # the split top
    f.material_index = WOOD_I
    for l, uv in zip(f.loops, ((0.1, 0.03), (0.35, 0.03), (0.35, 0.47), (0.1, 0.47))):
        l[uvl].uv = uv
    for loop, rev in ((A, False), (B, True)):
        f = bm.faces.new(list(reversed(loop)) if rev else loop)
        f.material_index = WOOD_I
        for l in f.loops:
            q = l.vert.co
            l[uvl].uv = (0.25 + 0.22 * q.y / r, 0.75 + 0.22 * (q.z - z) / (r * 0.85))


# ================================================================ build

def build_fire(name, with_tripod):
    global rng
    rng = random.Random(5)
    begin()
    ash()
    tops = ring()
    fire_logs(tops)
    spare_logs()
    if with_tripod:
        tripod()
        pot()
    return finish(name, material=MATS)


def build_stump():
    global rng
    rng = random.Random(9)
    begin()
    stump(0, 0, 0.18, 0.42, 0.3)
    return finish("StumpSeat", material=MATS[:2])


def build_bench():
    global rng
    rng = random.Random(11)
    begin()
    for x in (-0.45, 0.45):
        stump(x, 0, 0.13, 0.3, x)
    half_log(-0.65, 0.65, 0.44, 0.16)
    return finish("LogBench", material=MATS[:2])


campfire_tex.make(TEX, os.path.join(PKG, "nature", "textures", "rocks"))
obs = [build_fire("Campfire", False), build_fire("CampfireTripod", True), build_stump(), build_bench()]
for ob in obs:
    ob.data.calc_loop_triangles()
    print("TRIS", ob.name, len(ob.data.loop_triangles))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
print("saved", OUT)

if "render" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False:
    sc = bpy.context.scene
    lay = {"Campfire": (-1.2, 0), "CampfireTripod": (1.4, 0), "StumpSeat": (-1.2, 1.3), "LogBench": (1.2, 1.5)}
    for ob in obs:
        ob.location.xy = lay[ob.name]
    g = bpy.data.meshes.new("G")
    g.from_pydata([(-8, -6, 0), (10, -6, 0), (10, 8, 0), (-8, 8, 0)], [], [(0, 1, 2, 3)])
    go = bpy.data.objects.new("PreviewGround", g)
    sc.collection.objects.link(go)
    gm, gb = _new_principled("PreviewSoil")
    gb.inputs["Base Color"].default_value = (0.16, 0.13, 0.09, 1)
    g.materials.append(gm)
    sun = bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(45), 0, math.radians(-30))
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("PreviewWorld")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.52, 0.56, 1)
    cam = bpy.data.objects.new("PreviewCamera", bpy.data.cameras.new("PreviewCamera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    tgt = bpy.data.objects.new("CamTarget", None)
    sc.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
    for fname, at, look, lens in (("campfire.png", (0.2, -4.6, 2.6), (0.1, 0.5, 0.35), 32),
                                  ("campfire_close.png", (-1.3, -1.6, 1.3), (-1.0, 0, 0.1), 35),
                                  ("campfire_top.png", (-1.2, -0.3, 2.2), (-1.2, 0, 0), 35)):
        cam.location, tgt.location, cam.data.lens = at, look, lens
        sc.render.filepath = os.path.join(HERE, "render", fname)
        bpy.ops.render.render(write_still=True)
print("CAMPFIRE DONE")
