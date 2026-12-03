"""Second round of small changes to the villas' saved files (user, 2026-12-02), nothing else touched:

  1. the low-poly shrub shapes (the old blobs and cones of buildings/villa_dress.py) are clay pots: orange / brick material.
     LOD0 gets them back as <villa>_ShrubPots (the geometry of <villa>_Shrubs / _ShrubsLight in the first round's backup, the
     realistic shrubs of nature/shrubs.py grow out of them); LOD1-3 still carry them, their shrub slot becomes clay
  2. the entrance step in front of the door covers more space (deeper), Villa 2 and Villa 3
  3. Villa 2's dog house stands under the maple at the bottom left of the lot
  4. bollards in the middle of the parking space (inside the driveway) go
  5. long planting beds with pointed ends are rebuilt with blunt ends of the bed's width (villa2_garden.cap_ends), their
     flowers with them (Villa 2 and Villa 3: the beds that cap_ends changes; the same seeds)

    blender -b --factory-startup "<East Side>/Villas/<villa>.blend" --python villa_touchups_b_2026_12_02.py

Saves over the file (a backup made once, in East Side/backups) only if something was changed.
"""
import os
import shutil
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

SRC = bpy.data.filepath
VILLA = os.path.splitext(os.path.basename(SRC))[0]
kit.VILLA, kit.YARD = VILLA, VILLA + " Yard"
BACKUPS = os.path.join(os.path.dirname(os.path.dirname(SRC)), "backups")
STEP_FRONT = {"villa-gable-2": -8.0, "villa-modern-2": -9.0, "villa-gable-2-001": -8.0, "villa-modern-1": -8.1}          # the entrance step's new front edge (y)
DOG = {"villa-gable-2": (-15.8, -6.4, 90.0)}                          # under tree-maple-1 (-17.2, -6.2)
BEDS = {"villa-gable-2": "villa2_garden", "villa-modern-2": "villa3_garden"}


def clay():
    mat = bpy.data.materials.get("C_clay_pot")
    if mat is None:
        from cs_environment_elements.core import neighborhood_materials as nm
        mat = nm._new("C_clay_pot", (0.56, 0.22, 0.09), 0.78)
        mat = mat[0] if isinstance(mat, tuple) else mat
    return mat


def pots():
    if bpy.data.objects.get(VILLA + "_ShrubPots") is not None:
        return False
    backup = os.path.join(BACKUPS, VILLA + "_before_touchups_2026-12-02.blend")
    names = [VILLA + "_Shrubs", VILLA + "_ShrubsLight"]
    if not os.path.exists(backup):
        return False
    known = set(bpy.data.objects.keys())
    with bpy.data.libraries.load(backup) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    got = [o for o in dst.objects if o is not None]
    if not got:
        return False
    bm = bmesh.new()
    for o in got:
        bm.from_mesh(o.data)
    mesh = bpy.data.meshes.new(VILLA + "_ShrubPots")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(clay())
    for o in [o for o in bpy.data.objects if o.name not in known and o.name != VILLA + "_ShrubPots"]:      # what the load brought
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and not me.users and me is not mesh:
            bpy.data.meshes.remove(me)
    ob = bpy.data.objects.new(VILLA + "_ShrubPots", mesh)
    bpy.data.collections[VILLA].objects.link(ob)
    ob.parent = bpy.data.objects.get(VILLA)
    print("clay pots:", len(mesh.polygons), "faces")
    return True


def lod_clay():
    done = False
    for n in (1, 2, 3):
        o = bpy.data.objects.get("%s_LOD%d" % (VILLA, n))
        if o is None:
            continue
        for i, m in enumerate(o.data.materials):
            if m is not None and m.name in ("C_shrub", "C_shrub_light"):
                o.data.materials[i] = clay()
                done = True
    return done


def step():
    ob = bpy.data.objects.get(VILLA + "_EntranceStep")
    if ob is None or VILLA not in STEP_FRONT:
        return False
    to = STEP_FRONT[VILLA]
    lo = min(v.co.y for v in ob.data.vertices)
    if lo <= to + 1e-4:
        return False
    for v in ob.data.vertices:
        if abs(v.co.y - lo) < 1e-4:
            v.co.y = to
    ob.data.update()
    print("entrance step front edge", lo, "->", to)
    return True


def dog_house():
    ob = bpy.data.objects.get("dog-house-new-1")
    if ob is None or VILLA not in DOG:
        return False
    ob.location.x, ob.location.y, ob.rotation_euler.z = DOG[VILLA][0], DOG[VILLA][1], DOG[VILLA][2] * 3.14159265 / 180
    return True


def bollards():
    b, g, d = (bpy.data.objects.get(VILLA + s) for s in ("_Bollards", "_BollardGlow", "_Driveway"))
    if b is None or g is None or d is None:
        return False
    xs = [v.co.x for v in d.data.vertices]
    x0, x1 = min(xs), max(xs)
    gone = [k for k in range(len(b.data.vertices) // 16)
            if x0 - 0.05 < sum(b.data.vertices[k * 16 + i].co.x for i in range(16)) / 16 < x1 + 0.05]
    if not gone:
        return False
    for ob, per in ((b, 16), (g, 8)):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[k * per + i] for k in gone for i in range(per)], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    print("bollards removed from the parking space:", len(gone))
    return True


def wipe_bed(name):
    names = [o.name for o in bpy.data.objects if o.name == "bed-" + name or o.name.startswith("flowers-bed-%s-" % name)]
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        for c in [c.name for c in o.children_recursive]:
            if bpy.data.objects.get(c) is not None:
                bpy.data.objects.remove(bpy.data.objects[c], do_unlink=True)
        bpy.data.objects.remove(o, do_unlink=True)


def long_beds():
    if VILLA not in BEDS:
        return False
    import importlib
    g = importlib.import_module(BEDS[VILLA])
    import villa2_garden as g2
    real, capped = g2.bed, set()

    def probe(name, pts, mix, seed, avoid=(), n=5, z="Beds", **kw):
        if n > 1 and len(g2.cap_ends(pts)) != len(pts):
            capped.add(name)
    g2.bed = g.bed = probe
    g2.ONLY = set()                      # no front_beds() in this pass
    g.beds()
    g2.bed = g.bed = real
    if not capped:
        return False
    print("beds rebuilt with blunt ends:", sorted(capped))
    for name in capped:
        wipe_bed(name)
    g2.ONLY = capped
    g.beds()
    g2.ONLY = None
    return True


def main():
    kit.pkg.register()
    bpy.context.scene.roomgen_lod.auto = False
    before = {c.name for c in bpy.data.collections}
    changed = [pots(), lod_clay(), step(), dog_house(), bollards(), long_beds()]
    if not any(changed):
        print("NOTHING TO DO in", VILLA)
        return
    kit.tidy(before)
    bpy.context.scene.cursor.location = (0, 0, 0)
    os.makedirs(BACKUPS, exist_ok=True)
    backup = os.path.join(BACKUPS, VILLA + "_before_touchups_b_2026-12-02.blend")
    if not os.path.exists(backup):
        shutil.copy2(SRC, backup)
    bpy.ops.wm.save_as_mainfile(filepath=SRC)
    print("TOUCHUPS_B saved", VILLA, changed)


main()
