"""Third round (user, 2026-12-02): villa-modern-1 and villa-gable-2-001 had only the clay pots (the old low-poly cones and blobs
turned orange) in their front beds: the realistic shrubs (nature/shrubs.py) of round one never made it into those files, while
villa-modern-2 / villa-gable-2 have them. This grows a shrub out of every pot of <villa>_ShrubPots (the pots stay, as in Villa 3).

    blender -b --factory-startup "<East Side>/Villas/<villa>.blend" --python villa_touchups_c_2026_12_02.py

Does nothing when the villa already has shrub-* objects. Backup once in East Side/backups/<villa>_before_shrubs_2026-12-02.blend.
"""
import os
import shutil
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402

VILLA = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
kit.VILLA, kit.YARD = VILLA, VILLA + " Yard"
BLOB, CONE = 12, 32


def chunks(ob):
    """[(kind, verts, light)] of the merged pots mesh: blobs (12 verts) and cones (32; first 8 on one z); the blobs after the
    first cone are the ShrubsLight ones (villa_dress writes Shrubs = blobs + cones, then ShrubsLight)."""
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    out, i, light = [], 0, False
    while i < len(vs):
        if len(vs) - i >= CONE and all(abs(vs[i + k].z - vs[i].z) < 1e-5 for k in range(8)) and abs(vs[i + 8].z - vs[i].z) > 1e-3:
            out.append(("CONE", vs[i:i + CONE], False))
            i += CONE
            light = True
        else:
            out.append(("BLOB", vs[i:i + BLOB], light))
            i += BLOB
    return out


def main():
    pots = bpy.data.objects.get(VILLA + "_ShrubPots")
    if pots is None or any(o.name.startswith("shrub-") for o in bpy.data.objects):
        print("NOTHING TO DO in", VILLA)
        return
    kit.pkg.register()
    bpy.context.scene.roomgen_lod.auto = False
    before = {c.name for c in bpy.data.collections}
    k = 0
    for kind, vs, light in chunks(pots):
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
    kit.tidy(before)
    bpy.context.scene.cursor.location = (0, 0, 0)
    src = bpy.data.filepath
    folder = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
    os.makedirs(folder, exist_ok=True)
    backup = os.path.join(folder, VILLA + "_before_shrubs_2026-12-02.blend")
    if not os.path.exists(backup):
        shutil.copy2(src, backup)
    bpy.ops.wm.save_as_mainfile(filepath=src)
    print("SHRUBS saved", VILLA, k)


main()
