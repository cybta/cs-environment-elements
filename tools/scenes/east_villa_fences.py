"""The villa fences of out/east.blend redone round the USER'S villas (user, 2026-11-26).

The user replaced make_east.py's villas by hand in east.blend (villa-mediterranean-1 / -2, villa-gable-2 /
.001, villa-modern-1 / -2), so this edits the saved file in place; it never runs make_east.py (that would rebuild
over the user's villas). What it does:

- Villas 2-6 share their sides: the wedges between Villa 4 / 5 and 5 / 6 are closed (their back corners merged at
  the middle), so each side between two villas is one fence (SHARE);
- Villa 1, "the house of the president of the republic": a bigger lot, a rectangle square to the user's villa
  round its podium, PRES_SIDE m either side, PRES_BACK m behind it (the pool side), its street front kept; never
  within WATER_CLEAR m of the river (the back / sides shrink if they would be);
- the gates and doors moved to the user's villas: the gate where the villa's own driveway runs out to the street
  (a villa without one, the Mediterranean ones: GATE_OFF m beside the door, on the side with more room), the door in
  line with the villa's front door; driveways (gate -> asphalt) and walks (fence door -> sidewalk) redone;
- the sidewalks re-cut for the new driveways (east-asphalt / east-sidewalks rebuilt with the houses' driveways from
  out/east_built.json), the terrain preview re-levelled (the same 42.99 m level, east/ground.py) over the new lots.

Writes out/east_plan.json (the villa lots; backup first), out/east_built.json (villa driveways / walks), saves
out/east.blend (backup out/east_before_villa_fences_<date>.blend), renders out/east_villas_top.png and
out/east_president_top.png.

Run:  blender -b out/east.blend --python east_villa_fences.py      (DRY=1: print only, nothing saved)
"""
import datetime
import json
import math
import os
import shutil
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
PROJECT = os.environ.get("CS_PROJECT", r"C:/cybta/carpentry simulator")
DRY = os.environ.get("DRY", "0") == "1"
SEED = 1                         # make_east.py's: the fences keep their pillar / infill picks
SHARE = [("Villa 4", "Villa 5"), ("Villa 5", "Villa 6")]
MERGE_MAX = 6.0                  # m: back corners of neighbours this close are merged
PRESIDENT = "Villa 1"
PRES_SIDE = 12.0                 # m of garden either side of the podium
PRES_BACK = 25.0                 # m behind the podium (the pool side)
WATER_CLEAR = 4.0                # m kept from the river
GATE_OFF = 6.5                   # m from the door to the gate, a villa without its own driveway
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import cs_environment_elements as pkg                                   # noqa: E402
pkg.register()
from cs_environment_elements.core import neighborhood_materials as nm   # noqa: E402
from old_neighborhood import lots as lotmod, terrain as tr               # noqa: E402
from old_neighborhood.drawn import inside                               # noqa: E402
from east import fences as ef, ground as eg, surfaces as es              # noqa: E402

ctx = bpy.context
plan_path, built_path = os.path.join(OUT, "east_plan.json"), os.path.join(OUT, "east_built.json")
plan, built = json.load(open(plan_path)), json.load(open(built_path))
lots = {L["name"]: L for L in plan["lots"]}
villa_lots = [L for L in plan["lots"] if L["kind"] == "villa"]
half, walkw = plan["road_width_m"] / 2, plan["sidewalk_width_m"]
asphalt_roads = [(np.array(r, float), half) for r in plan["roads"]]
street_roads = [(np.array(r, float), half + (walkw if w else 0.0)) for r, w in zip(plan["roads"], plan["road_sidewalks"])]
base = tr.Terrain(PROJECT)


def area(poly):
    p = np.asarray(poly, float)
    return 0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))


def mesh_pts(objs):
    pts = []
    for o in objs:
        if o.type == "MESH" and "LOD" not in o.name and o.data.vertices:
            m = o.matrix_world
            pts += [(m @ v.co)[:2] for v in o.data.vertices]
    return np.array(pts, float)


# ---------------------------------------------------------------- the user's villas, one per villa lot
roots = [o for o in bpy.data.objects if o.parent is None and o.name.startswith("villa-") and o.type == "EMPTY"]
villas = {}
for L in villa_lots:
    hit = [o for o in roots if inside(np.array([o.location[:2]]), np.array(L["outline"]))[0]]
    if len(hit) != 1:
        sys.exit("%s: %d user villas on the lot (%s)" % (L["name"], len(hit), [o.name for o in hit]))
    villas[L["name"]] = hit[0]


def villa_parts(root):
    def part(*keys, skip=()):
        for o in root.children_recursive:
            n = o.name.split(".")[0]
            if o.type == "MESH" and any(n.endswith(k) for k in keys) and not any(s in n for s in skip):
                return o
        return None
    a = root.rotation_euler.z
    front = np.array([math.sin(a), -math.cos(a)])            # the villa's local -Y: its entrance side
    door = part("_GF_FrontDoor", "_EntranceDoor")
    drive = part("_Driveway")
    path = part("_FrontPath")
    return dict(front=front, right=np.array([math.cos(a), math.sin(a)]),
                door=mesh_pts([door]).mean(0) if door else None,
                drive=mesh_pts([drive]).mean(0) if drive else None,
                path=mesh_pts([path]) if path else None,
                podium=part("_PodiumTop"), pts=mesh_pts(root.children_recursive))


parts = {n: villa_parts(o) for n, o in villas.items()}

# ---------------------------------------------------------------- 1. villas 2-6 share their sides
for a_name, b_name in SHARE:
    A, B = lots[a_name]["outline"], lots[b_name]["outline"]
    for i, p in enumerate(A):
        j = int(np.argmin([np.hypot(p[0] - q[0], p[1] - q[1]) for q in B]))
        d = math.hypot(p[0] - B[j][0], p[1] - B[j][1])
        if 0.01 < d < MERGE_MAX:
            m = [(p[0] + B[j][0]) / 2, (p[1] + B[j][1]) / 2]
            print("%s / %s: corners %.1f m apart merged at (%.1f, %.1f)" % (a_name, b_name, d, *m))
            A[i], B[j] = list(m), list(m)

# ---------------------------------------------------------------- 2. the president's lot (Villa 1)
P = parts[PRESIDENT]
f, r = P["front"], P["right"]
pod = mesh_pts([P["podium"]]) if P["podium"] else P["pts"]
c0 = np.array(villas[PRESIDENT].location[:2])
u, v = (pod - c0) @ r, (pod - c0) @ (-f)                      # right, back
old = np.array(lots[PRESIDENT]["outline"], float)
v_front = float(((old - c0) @ (-f)).min())                     # the street front stays where it is


def rect(side, back):
    u0, u1, v1 = u.min() - side, u.max() + side, v.max() + back
    return [list(c0 + r * a + (-f) * b) for a, b in ((u0, v_front), (u1, v_front), (u1, v1), (u0, v1))]


def wet(poly, clear):
    p = np.array(poly)
    lo, hi = p.min(0) - clear, p.max(0) + clear
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0], 1.0), np.arange(lo[1], hi[1], 1.0))
    g = np.stack([gx.ravel(), gy.ravel()], -1)
    near = inside(g, p) | np.array([ef.poly_dist(q, list(p)) < clear for q in g])
    return bool(base.water(g[near]).any())


side, back = PRES_SIDE, PRES_BACK
while wet(rect(side, back), WATER_CLEAR) and (side > 3 or back > 5):
    back, side = max(5.0, back - 1.0), max(3.0, side - 0.5) if back <= 5.0 else side
new = rect(side, back)
clash = [i for i, q in enumerate(new) if ef.road_dist(np.array(q), street_roads) < 0.1]
print("%s: lot %.0f -> %.0f m2, %.0f m either side of the podium, %.0f m behind it (pool side)%s" % (
    PRESIDENT, area(old), area(new), side, back, "  CORNERS ON A STREET: %s" % clash if clash else ""))
lots[PRESIDENT]["outline"] = [[round(x, 3), round(y, 3)] for x, y in new]
lots[PRESIDENT]["president"] = True
for L in villa_lots:
    L["area_m2"] = round(area(L["outline"]))
    out = parts[L["name"]]["pts"]
    sticking = int((~inside(out, np.array(L["outline"]))).sum())
    print("%-8s %-24s lot %5d m2%s" % (L["name"], villas[L["name"]].name, L["area_m2"],
                                         "  (%d villa points outside the lot)" % sticking if sticking else ""))

# ---------------------------------------------------------------- ground + where gates and doors go
level = built["ground"]["level_m"]
ter = eg.FlatGround(base, plan, level=level)
print(ter.report)


def to_asphalt(start, front, into=0.3, reach=20.0):
    p0 = np.array(start, float)
    for t in np.arange(0.0, reach, 0.2):
        p = p0 + front * t
        if ef.road_dist(p, asphalt_roads) < -into:
            return p
    return None


def to_walk(start, front, reach=15.0):
    p0 = np.array(start, float)
    for t in np.arange(0.0, reach, 0.1):
        p = p0 + front * t
        if ef.road_dist(p, street_roads) < -0.1:
            return p
    return None


def fence_cross(p0, d, poly, reach=60.0):
    """Where the ray from p0 along d first leaves the outline."""
    p1 = p0 + d * reach
    best = None
    for i in range(len(poly)):
        t = ef.cross(p0, p1, np.array(poly[i]), np.array(poly[(i + 1) % len(poly)]))
        if t is not None:
            a, b = np.array(poly[i]), np.array(poly[(i + 1) % len(poly)])
            q = a + (b - a) * t
            k = float(np.dot(q - p0, d))
            if best is None or k < best[0]:
                best = (k, q)
    return None if best is None else best[1]


infos = {}
for L in villa_lots:
    n, Pv, poly = L["name"], parts[L["name"]], L["outline"]
    f = Pv["front"]
    door0 = Pv["door"] if Pv["door"] is not None else np.array(villas[n].location[:2])
    if Pv["drive"] is not None:                       # the villa's own driveway, out along its front
        g0 = Pv["drive"]
    else:                                             # beside the door, on the side with more front left
        room = []
        for side in (1, -1):
            q = door0 + Pv["right"] * side * GATE_OFF
            fq = fence_cross(q, f, poly)
            if fq is not None and to_asphalt(fq - f * 0.5, f) is not None:
                room.append((min(float(np.hypot(*(np.array(c) - fq))) for c in poly), side))
        side = max(room)[1] if room else 1
        g0 = door0 + Pv["right"] * side * GATE_OFF
    gq = fence_cross(g0, f, poly)
    drive_start = gq - f * 1.0                         # 1 m inside the gate
    drive_end = to_asphalt(drive_start, f)
    dq = fence_cross(door0, f, poly)
    door_end = to_walk(dq - f * 0.3, f) if dq is not None else None
    infos[n] = dict(name="east-%s" % n.lower().replace(" ", "-"), drive_start=drive_start, drive_end=drive_end,
                    door_start=door0, door_end=door_end, gate=gq, door=dq, front=f)
    print("%-8s gate (%.1f, %.1f)%s, door (%.1f, %.1f), %.1f m apart, driveway %.1f m, walk %.1f m%s" % (
        n, *gq, "" if Pv["drive"] is None else " on its driveway", *dq, float(np.linalg.norm(gq - dq)),
        float(np.linalg.norm(drive_end - drive_start)) if drive_end is not None else -1,
        float(np.linalg.norm(door_end - dq)) if door_end is not None else -1,
        "" if drive_end is not None else "  NO ROAD IN FRONT OF THE GATE"))

if DRY:
    print("DRY run: nothing changed")
    sys.exit(0)

# ---------------------------------------------------------------- backups, then out with the old
day = datetime.date.today().isoformat()
src = bpy.data.filepath
shutil.copy2(src, os.path.join(OUT, "east_before_villa_fences_%s.blend" % day))
shutil.copy2(plan_path, os.path.join(OUT, "east_plan_before_villa_fences_%s.json" % day))
shutil.copy2(built_path, os.path.join(OUT, "east_built_before_villa_fences_%s.json" % day))

mats = {}
for name in ("east-asphalt", "east-sidewalks", "terrain-preview"):
    o = bpy.data.objects.get(name)
    mats[name] = ([m.name if m else None for m in o.data.materials], [c.name for c in o.users_collection])         if o else None
gone = [o for o in bpy.data.objects if o.name in mats or (o.name.startswith("east-villa-") and o.name.split(".")[0].endswith(
    ("-fence", "-outline", "-driveway", "-walk")))]
gone += [c for o in list(gone) for c in o.children_recursive]
for c in [c for c in bpy.data.collections if c.name.startswith("east-villa-") and c.name.endswith("-fence")]:
    gone += list(c.all_objects)
    bpy.data.collections.remove(c)
meshes = set()
for name in {o.name for o in gone}:
    o = bpy.data.objects.get(name)
    if o is not None:
        if o.type == "MESH":
            meshes.add(o.data.name)
        bpy.data.objects.remove(o, do_unlink=True)
for name in meshes:                 # only the replaced objects' own meshes: nothing else of the user's is purged
    me = bpy.data.meshes.get(name)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def restore(ob, name):
    m = mats.get(name)
    if not m:
        return
    for k, mn in enumerate(m[0][:len(ob.data.materials)]):
        if mn and bpy.data.materials.get(mn):
            ob.data.materials[k] = bpy.data.materials[mn]
    for cn in m[1]:
        c = bpy.data.collections.get(cn) or ctx.scene.collection
        if ob.name not in c.objects:
            c.objects.link(ob)
    for c in list(ob.users_collection):
        if c.name not in m[1]:
            c.objects.unlink(ob)


# ---------------------------------------------------------------- ground preview, asphalt, sidewalks, paths
C = {k: bpy.data.collections[n] for k, n in (("fences", "ES Fences"), ("ground", "ES Ground"),
                                              ("outlines", "ES Lot Outlines"))}
ctxc = bpy.data.collections["Context (game, not for export)"]
allpts = np.array([p for L in plan["lots"] for p in L["outline"]] + [p for r in plan["roads"] for p in r])
lo, hi = allpts.min(0) - 45, allpts.max(0) + 45
restore(tr.ground_mesh(ter, "terrain-preview", lo[0], lo[1], hi[0], hi[1], 1.0, nm.ensure("C_grass"), ctxc,
                       nm.uv_scale), "terrain-preview")
drives = [(L["name"], np.array(L["driveway"][0]), np.array(L["driveway"][1])) for L in built["lots"]
          if L["kind"] != "villa" and L.get("driveway")]
drives += [(n, i["drive_start"], i["drive_end"]) for n, i in infos.items() if i["drive_end"] is not None]
field = es.Field(plan, [[tuple(a), tuple(b)] for _, a, b in drives])
grid = es.Grid(plan, field, ter)
restore(es.asphalt(grid, field, ter, C["ground"]), "east-asphalt")
restore(es.sidewalks(grid, field, ter, C["ground"]), "east-sidewalks")
for n, i in infos.items():
    if i["drive_end"] is not None:
        es.driveway("%s-driveway" % i["name"], i["drive_start"], i["drive_end"], ter, C["ground"])
    if i["door_end"] is not None:
        es.walk("%s-walk" % i["name"], i["door"] - i["front"] * 0.6, i["door_end"], ter, C["ground"])

# ---------------------------------------------------------------- the villa fences
for idx, L in enumerate(plan["lots"]):
    if L["kind"] != "villa":
        continue
    ef.LotFence(idx, L, plan["lots"], street_roads, infos[L["name"]], SEED).build(ctx, ter, C["outlines"],
                                                                                C["fences"])
C["outlines"].hide_viewport = C["outlines"].hide_render = True

# ---------------------------------------------------------------- record, save, render
json.dump(plan, open(plan_path, "w"), indent=1)
for B in built["lots"]:
    i = infos.get(B["name"])
    if i:
        B["user_villa"] = villas[B["name"]].name
        B["driveway"] = [[round(float(x), 2) for x in p] for p in (i["drive_start"], i["drive_end"])] \
            if i["drive_end"] is not None else None
        B["walk"] = [[round(float(x), 2) for x in p] for p in (i["door"], i["door_end"])] \
            if i["door_end"] is not None else None
built["villa_note"] = ("villas are the user's own (hand-placed 2026-11-26, user_villa); lots, gates and doors "
                       "from east_villa_fences.py; make_east.py would rebuild over them")
json.dump(built, open(built_path, "w"), indent=1)
bpy.ops.wm.save_mainfile()
print("saved", bpy.data.filepath)

sc = ctx.scene
cam = bpy.data.objects.new("VillaTopCam", bpy.data.cameras.new("VillaTopCam"))
sc.collection.objects.link(cam)
cam.data.type, cam.data.clip_end = "ORTHO", 1000
old_cam = sc.camera
sc.camera = cam
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.eevee.taa_render_samples = 16
sc.render.resolution_x = sc.render.resolution_y = 1600
pl = np.array(lots[PRESIDENT]["outline"])
mid = (pl.min(0) + pl.max(0)) / 2
for fn, (cx, cy), scale in (("east_president_top.png", mid, float((pl.max(0) - pl.min(0)).max()) + 20),
                            ("east_villas_top.png", (65, 62), 175)):
    cam.location, cam.rotation_euler, cam.data.ortho_scale = (cx, cy, level + 300), (0, 0, 0), scale
    sc.render.filepath = os.path.join(OUT, fn)
    bpy.ops.render.render(write_still=True)
    print("rendered", fn)
sc.camera = old_cam
bpy.data.objects.remove(cam, do_unlink=True)
print("VILLA FENCES DONE")
