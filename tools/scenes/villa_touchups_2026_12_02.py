"""Small changes to the villas' saved files, nothing else touched (the yards were hand-edited since they were built):

  1. the dog house of Villa 2 / Villa 3 stands by the fence door (user, 2026-12-02: "closer to the fence door / gate")
  2. their old log sandbox becomes the modern one (Props > New > Playground > Sandbox, no logs)
  3. the front beds' low-poly shrubs (icosphere blobs and cones of buildings/villa_dress.py: <villa>_Shrubs /
     <villa>_ShrubsLight) become realistic leaf-card shrubs and cypresses (nature/shrubs.py), same spots and sizes

    blender -b --factory-startup "<East Side>/Villas/<villa>.blend" --python villa_touchups_2026_12_02.py

Saves over the file (a backup made once, in East Side/backups) only if something was changed.
"""
import os
import shutil
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

VILLA = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
kit.VILLA, kit.YARD = VILLA, VILLA + " Yard"
DOG = {"villa-gable-2": (-2.3, -9.2, 90.0), "villa-modern-2": (3.4, -11.9, -90.0)}       # x, y, turn: facing the front path
SANDBOX = {"villa-gable-2": (10.4, -3.4), "villa-modern-2": (12.0, -6.2)}
BLOB, CONE = 12, 32          # vertices of villa_dress._blob (a bare icosahedron: subdivisions=1) and _cone (4 rings of 8, no tip)


def dog_house():
    ob = bpy.data.objects.get("dog-house-new-1")
    if VILLA not in DOG or ob is None:
        return False
    ob.location.x, ob.location.y = DOG[VILLA][:2]
    ob.rotation_euler.z = DOG[VILLA][2] * 3.14159265 / 180
    print("dog house at", DOG[VILLA])
    return True


def sandbox():
    old = bpy.data.objects.get("playground-old-sandbox-1")
    if VILLA not in SANDBOX or old is None:
        return False
    x, y = SANDBOX[VILLA]
    for o in [old] + list(old.children_recursive):
        bpy.data.objects.remove(o, do_unlink=True)
    kit.place("Kids", "PLAYGROUND", "new_sandbox", x, y, 0, kit.GROUND)
    print("sandbox (modern) at", (x, y))
    return True


def chunks(ob):
    """[(kind, verts)] of a merged villa_dress mesh: blobs (12 verts) and cones (32; their first 8 share one z)."""
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    out, i = [], 0
    while i < len(vs):
        if len(vs) - i >= CONE and all(abs(vs[i + k].z - vs[i].z) < 1e-5 for k in range(8)) and \
                abs(vs[i + 8].z - vs[i].z) > 1e-3:
            out.append(("CONE", vs[i:i + CONE]))
            i += CONE
        else:
            out.append(("BLOB", vs[i:i + BLOB]))
            i += BLOB
    return out


def shrubs():
    old = [bpy.data.objects.get(VILLA + "_" + n) for n in ("Shrubs", "ShrubsLight")]
    if not any(old):
        return False
    from mathutils import Vector
    k = 0
    for ob, light in zip(old, (False, True)):
        if ob is None:
            continue
        for kind, vs in chunks(ob):
            xs, ys, zs = [v.x for v in vs], [v.y for v in vs], [v.z for v in vs]
            cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
            k += 1
            if kind == "BLOB":
                rx, rz = (max(xs) - min(xs)) / 2, (max(zs) - min(zs)) / 2
                kit.gen("Front Garden", "shrub", cx, cy, (k * 47) % 360, min(zs) + rz * 0.1, kind="ROUND",
                        width=round(2 * rx * 1.1, 2), height=round(2 * rz * 1.15, 2), leaf=6.0, light=light, seed=k)
            else:
                r = max(Vector((v.x - cx, v.y - cy)).length for v in vs)
                kit.gen("Front Garden", "shrub", cx, cy, (k * 61) % 360, min(zs), kind="CYPRESS",
                        width=round(2 * r * 1.05, 2), height=round(max(zs) - min(zs), 2), leaf=6.0, light=False, seed=k)
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if not me.users:
            bpy.data.meshes.remove(me)
    print("shrubs replaced:", k)
    return True


def main():
    kit.pkg.register()
    bpy.context.scene.roomgen_lod.auto = False
    before = {c.name for c in bpy.data.collections}
    changed = [dog_house(), sandbox(), shrubs()]
    if not any(changed):
        print("NOTHING TO DO in", VILLA)
        return
    kit.tidy(before)
    bpy.context.scene.cursor.location = (0, 0, 0)
    src = bpy.data.filepath
    folder = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
    os.makedirs(folder, exist_ok=True)
    backup = os.path.join(folder, VILLA + "_before_touchups_2026-12-02.blend")
    if not os.path.exists(backup):
        shutil.copy2(src, backup)
    bpy.ops.wm.save_as_mainfile(filepath=src)
    print("TOUCHUPS saved", VILLA, changed)


main()
