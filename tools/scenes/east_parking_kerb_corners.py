"""One-off (user, 2026-12-03: "fix these corners on the parking lot to be one corner"): rebuilds ONLY the two road-parking-*-kerb meshes of
"East Side Road and env.blend" with east_shop_parking.kerb_strip (the raised kerb one piece, mitred corners) and touches nothing else.

    blender -b --factory-startup "<East Side>/East Side Road and env.blend" --python east_parking_kerb_corners.py

The lots' frames are read back from the existing kerbs (the shops-1-3 lot's offset came from a road scan). Backup in East Side/backups, once.
"""
import os
import shutil
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import east_shop_parking as P                                    # noqa: E402  (main() only runs as a script)

LEVEL = 43.092 + 0.003


def rebuild(ob, F, kerbs):
    flush, raised = kerbs
    bm = bmesh.new()
    P.kerb_strip(bm, F, raised, LEVEL - P.SKIRT, LEVEL + 0.12)
    for u0, v0, u1, v1 in flush:
        P.box(bm, F, u0, v0, u1, v1, LEVEL - P.SKIRT, LEVEL + 0.004)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x / 4.0, lp.vert.co.y / 4.0)
    me = ob.data
    me.clear_geometry()
    bm.to_mesh(me)
    bm.free()
    print("   %s: %d verts, %d faces" % (ob.name, len(me.vertices), len(me.polygons)))


def main():
    src = bpy.data.filepath
    inst = {o.instance_collection.name: o for o in bpy.data.objects if o.instance_collection}
    M1 = inst["east-shops-1-3"].matrix_world.copy()
    M2 = inst["east-shops-4-6"].matrix_world.copy()
    k1 = bpy.data.objects["road-parking-shops-1-3-kerb"]
    k2 = bpy.data.objects["road-parking-shops-4-6-kerb"]
    # old shops-1-3 kerb: first box = west side (u -0.2..0, v 0..DEPTH); its vertex 1 is (u 0, v 0) -> local y = L
    L = (M1.inverted() @ (k1.matrix_world @ k1.data.vertices[1].co)).y
    print("   shops-1-3 lot L = %.3f" % L)
    F1 = P.Frame(M1, (-35.0, L), (1, 0), (0, 1))
    F2 = P.Frame(M2, (-13.5, -6.75), (1, 0), (0, -1))
    rebuild(k1, F1, P.KERBS_1_3)
    rebuild(k2, F2, P.KERBS_4_6)
    folder = os.path.join(os.path.dirname(src), "backups")
    os.makedirs(folder, exist_ok=True)
    backup = os.path.join(folder, "East Side Road and env_before_kerb_corners_2026-12-03.blend")
    if not os.path.exists(backup):
        shutil.copy2(src, backup)
    bpy.ops.wm.save_mainfile()
    print("SAVED", src)


main()
