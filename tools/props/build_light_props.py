"""Light versions of the heaviest props (user, 2026-11-30, after counting Villa 2's yard: "yes please, keep the high
res ones just in case we need it"): the hose, the firewood sheds and the wheelie bins.

Each is made by its own builder's functions (build_garden_set.py / build_woodshed.py / build_wheelie_bin.py up to
where they build and save; their textures and the high-res .blends aren't touched) with fewer sides and parts, and
saved beside the high-res file, the objects under the same names:

  garden/hose_light.blend         GardenHose                 4 sides, 22 steps a loop (was 7 and 44)
  garden/woodshed_light.blend     WoodshedNew, WoodshedOld   plain boards, logs with fewer sides, unseen faces removed
  bins/wheelie_bin_light.blend    WheelieBinGreen / Black + lids   2-step corners, simpler wheels, no tread bars

The catalog's normal pieces are these; the high-res ones are its "... (High Detail)" pieces.
Headless:  blender -b --factory-startup --python build_light_props.py
"""
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))


def head(script, stop):
    """The builder's source up to (not including) the line starting with `stop`."""
    with open(os.path.join(HERE, script), encoding="utf-8") as f:
        src = f.read()
    at = src.index("\n" + stop)
    return compile(src[:at], script, "exec")


def save_light(path):
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    print("saved", path)


# ================================================================ hose
exec(head("build_garden_set.py", "PIECES = ["))


def light_hose():
    """build_garden_set.hose() in longer steps and four sides (smooth: it still reads round)."""
    begin()
    r, loops, per = 0.011, 8, 22
    pts = []
    for i in range(loops * per):
        t = i / per
        a = 2 * math.pi * t
        R = 0.24 + 0.025 * math.sin(1.3 * t + 0.5) + 0.01 * t
        c = Vector((0.03 * math.sin(0.7 * t), 0.025 * math.cos(0.45 * t), 0))
        lift = 0.045 * (1 + math.cos(a - 1.7 * t)) / 2 + 0.006 * t
        pts.append(c + Vector((R * math.cos(a), R * 0.82 * math.sin(a), r + lift)))
    end = pts[-1]
    out = Vector((end.x, end.y, 0)).normalized()
    side = Vector((-out.y, out.x, 0))
    for k in (1, 2, 4, 6, 8):
        p = end + out * (0.06 * k) + side * (0.08 * math.sin(k / 3))
        p.z = r + max(0.0, end.z - r) * max(0.0, 1 - k / 3)
        pts.append(p)
    setmat(new_faces(tube, pts, r * 1.12, sides=4), 0)        # 4 corners: a little out, the same width on average
    d = (pts[-1] - pts[-2]).normalized()
    fit = new_faces(lathe, [(0, 0), (0.016, 0.004), (0.016, 0.045), (0.009, 0.075), (0, 0.075)], segs=6)
    setmat(along(fit, pts[-1] - d * 0.01, d), 1)
    return done("GardenHose", ["HoseGreen", "HoseFitting"])


light_hose()
save_light(os.path.join(OUT_DIR, "hose_light.blend"))

# ================================================================ firewood sheds
exec(head("build_woodshed.py", "os.makedirs(TEXW"))
from mathutils.bvhtree import BVHTree     # noqa: E402

_plank = plank
SEGS = {"round": 6, "half": 3, "quarter": 2, "third": 3}


def plank(lo, hi, grain=0, bevel=0.0):
    return _plank(lo, hi, grain, 0.0)


def log(cx, cz, y0, y1, R, kind, spin):
    """build_woodshed.log() with fewer sides (drop_unseen takes the faces hidden between the logs)."""
    a0, a1 = SECTIONS[kind]
    n = SEGS[kind]
    pts = [(math.cos(a0 + (a1 - a0) * i / n) * R, math.sin(a0 + (a1 - a0) * i / n) * R, True)
           for i in range(n + (0 if kind == "round" else 1))]
    if kind != "round":
        pts.append((0.0, 0.0, False))
    c, s = math.cos(spin), math.sin(spin)
    pts = [(c * x - s * z, s * x + c * z, bark) for x, z, bark in pts]
    mx, mz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    front = [bm.verts.new((x + cx - mx, y0, z + cz - mz)) for x, z, _ in pts]
    back = [bm.verts.new((x + cx - mx, y1, z + cz - mz)) for x, z, _ in pts]
    m = len(pts)
    du = rng.uniform(-0.04, 0.04)
    f = bm.faces.new(front[::-1])
    f.material_index = FIRE_I
    for l in f.loops:
        x, z, _ = pts[front.index(l.vert)]
        l[uvl].uv = (0.25 + 0.235 * x / R + du * 0.1, 0.75 + 0.235 * z / R)
    f = bm.faces.new(back)
    f.material_index = FIRE_I
    for l in f.loops:
        x, z, _ = pts[back.index(l.vert)]
        l[uvl].uv = (0.25 + 0.235 * x / R + du * 0.1, 0.75 + 0.235 * z / R)
    sv = rng.random() * 0.4
    for i in range(m):
        j = (i + 1) % m
        f = bm.faces.new((front[i], front[j], back[j], back[i]))
        f.material_index = FIRE_I
        if pts[i][2] and pts[j][2]:
            u0, u1 = 0.5 + 0.5 * i / m, 0.5 + 0.5 * (i + 1) / m
            uvs = ((u0, 0.5), (u1, 0.5), (u1, 0.99), (u0, 0.99))
        else:
            uvs = ((sv, 0.02), (sv + 0.25, 0.02), (sv + 0.25, 0.48), (sv, 0.48))
        for l, uv in zip(f.loops, uvs):
            l[uvl].uv = uv


def viewpoints(count=700):
    """Spots a player's eyes could be: all round, near and far, plus close along the open front."""
    r = random.Random(5)
    out = []
    for k in range(count):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(0.4, 5.0)
        out.append(Vector((math.cos(a) * (1.7 + d), math.sin(a) * (0.9 + d), r.uniform(0.15, 3.2))))
    out += [Vector((r.uniform(-1.6, 1.6), r.uniform(-2.2, -0.75), r.uniform(0.2, 2.4))) for _ in range(count // 2)]
    out += [Vector((r.uniform(-3, 3), r.uniform(-3, 3), r.uniform(3.0, 8.0))) for _ in range(count // 4)]
    return out


def drop_unseen(ob):
    """Delete the faces no viewpoint sees any of."""
    me = ob.data
    co = [v.co.copy() for v in me.vertices]
    tree = BVHTree.FromPolygons(co, [list(p.vertices) for p in me.polygons])
    eyes, r, gone = viewpoints(), random.Random(9), []
    for p in me.polygons:
        c, n = p.center.copy(), p.normal.copy()
        spots = [c] + [c.lerp(co[v], 0.9) for v in p.vertices]
        spots += [c.lerp(co[p.vertices[k]].lerp(co[p.vertices[k - 1]], 0.5), 0.9) for k in range(len(p.vertices))]
        spots += [c.lerp(co[r.choice(list(p.vertices))], r.uniform(0.2, 0.8)) for _ in range(4)]
        if not any(_sees(tree, e, s, n, p.index) for s in spots for e in eyes):
            gone.append(p.index)
    b = bmesh.new()
    b.from_mesh(me)
    b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.faces[i] for i in gone], context="FACES")
    b.to_mesh(me)
    b.free()
    print(ob.name, "unseen faces removed:", len(gone), "-> tris", sum(len(p.vertices) - 2 for p in me.polygons))


def _sees(tree, eye, spot, n, index):
    d = spot - eye
    if d.dot(n) >= 0:
        return False
    hit = tree.ray_cast(eye, d.normalized(), d.length + 0.01)
    return hit[2] == index or (hit[3] is not None and hit[3] > d.length - 0.002)


for name, wood in (("WoodshedNew", "WoodPine"), ("WoodshedOld", fg.MAT_WOOD)):
    rng = random.Random(41)
    drop_unseen(build(name, wood))
save_light(os.path.join(OUT_DIR, "woodshed_light.blend"))

# ================================================================ wheelie bins
exec(head("build_wheelie_bin.py", "plastic_maps()\nBINS"))

_rr = rr


def rr(hx_, hy_, r, n=2, cy=0.0):
    return _rr(hx_, hy_, r, n, cy)


def wheel(cx):
    """One closed lathe (tyre and disc), six spokes and a cap."""
    out = 1 if cx > 0 else -1
    fs = new_faces(lathe, [(0, -0.01), (0.066, -0.01), (0.07, -0.0225), (0.1, -0.014), (0.1, 0.014), (0.07, 0.0225),
                           (0.066, 0.006), (0, 0.006)], segs=14)
    for f in fs:
        f.material_index = HUB if max(v.co.xy.length for v in f.verts) < 0.0675 else RUBBER
    for k in range(6):
        sp = box((0.018, -0.006, 0.0), (0.064, 0.006, 0.016))
        m = Matrix.Rotation(k * math.pi / 3, 3, "Z")
        for v in {v for f in sp for v in f.verts}:
            v.co = m @ v.co
        fs |= setmat(sp, HUB)
    fs |= setmat(new_faces(lathe, [(0, 0.0), (0.022, 0.0), (0.02, 0.022), (0, 0.024)], segs=6), HUB)
    rot = Matrix.Rotation(math.pi / 2, 3, "Y")
    for v in {v for f in fs for v in f.verts}:
        p = rot @ v.co
        v.co = Vector((p.x * out, p.y, p.z)) + Vector((cx, AXLE_Y, AXLE_Z))
    return fs


def body():
    begin()
    plastic = set()
    plastic |= loft([(rr(hx(0) - 0.016, hy(0) - 0.016, 0.04), 0.0), ring(0.02), ring(0.853), ring(0.862, 0.022),
                     ring(RIM_Z, 0.022), ring(RIM_Z + 0.004, 0.012), ring(RIM_Z + 0.004, -0.008), ring(0.05, -0.008)])
    zt, zb = 0.853, 0.765
    for x in (-0.13, 0.13):
        plastic |= gusset(Vector((x, -hy(zb), zb)), Vector((x, -hy(zt), zt)), Vector((x, -hy(zt) - 0.022, zt)), (1, 0, 0))
    for s in (-1, 1):
        for y in (-0.13, 0.1):
            plastic |= gusset(Vector((s * hx(zb), y, zb)), Vector((s * hx(zt), y, zt)),
                              Vector((s * (hx(zt) + 0.022), y, zt)), (0, 1, 0))
    plastic |= new_faces(tube, [Vector((-0.235, BAR.y, BAR.z)), Vector((0.235, BAR.y, BAR.z))], 0.017, sides=6)
    for s in (-1, 1):
        plastic |= box((s * 0.245 - 0.013, HY_T + 0.01, 0.89), (s * 0.245 + 0.013, BAR.y + 0.022, 0.958))
    for x in (-0.15, -0.05, 0.05, 0.15):
        plastic |= box((x - 0.008, HY_T + 0.015, 0.922), (x + 0.008, BAR.y, 0.95))
    plastic |= box((-0.236, 0.15, 0.045), (0.236, 0.262, 0.155))
    plastic |= box((-0.09, 0.235, 0.012), (0.09, 0.325, 0.036))
    setmat(plastic_uv(plastic), PLASTIC)
    setmat(new_faces(tube, [Vector((-0.29, AXLE_Y, AXLE_Z)), Vector((0.29, AXLE_Y, AXLE_Z))], 0.011, sides=5), AXLE)
    wheel(-WHEEL_X)
    wheel(WHEEL_X)


def lid():
    begin()
    plastic = set()
    e = 0.03
    plastic |= loft([(rr(HX_T + e, HY_T + e, 0.06 + e), 0.895), (rr(HX_T + e, HY_T + e, 0.06 + e), 0.945),
                     (rr(HX_T + e - 0.01, HY_T + e - 0.01, 0.05 + e), 0.953)])
    plastic |= loft([(rr(0.215, 0.225, 0.07, cy=-0.025), 0.948), (rr(0.195, 0.205, 0.06, cy=-0.025), 0.984),
                     (rr(0.187, 0.197, 0.055, cy=-0.025), 0.988)])
    yf = -(HY_T + e) + 0.03
    for x0, x1 in ((-0.25, -0.165), (0.165, 0.25)):
        plastic |= new_faces(tube, [Vector(p) for p in ((x0, yf, 0.946), (x0 + 0.004, yf - 0.02, 0.972),
                                                        (x0 + 0.014, yf - 0.022, 0.976), (x1 - 0.014, yf - 0.022, 0.976),
                                                        (x1 - 0.004, yf - 0.02, 0.972), (x1, yf, 0.946))],
                             0.0085, sides=4)
    for x in (-0.2, 0.2):
        plastic |= new_faces(tube, [Vector((x - 0.03, BAR.y, BAR.z)), Vector((x + 0.03, BAR.y, BAR.z))], 0.026, sides=8)
        plastic |= box((x - 0.03, HY_T + 0.02, 0.925), (x + 0.03, BAR.y, 0.95))
    setmat(plastic_uv(plastic), PLASTIC)
    offset_verts(plastic, BAR)


for colour in ("Green", "Black"):
    build(colour)
save_light(os.path.join(OUT_DIR, "wheelie_bin_light.blend"))
print("LIGHT PROPS DONE")
