"""Runs east_house_entrance.build on a house file that has no yard script (12-17), or to redo only the entrance: removes the old "Entrance" zone,
backs the file up once (backups/east-house-N_before_entrance_2026-12-02.blend) and saves over it. Prints any yard object overlapping the entrance.

    blender -b --factory-startup "<East Side>/houses/east-house-N.blend" --python east_house_entrance_run.py -- N
"""
import os
import shutil
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_lot_kit as kit     # noqa: E402
import east_house_entrance as ent     # noqa: E402

N = int(sys.argv[sys.argv.index("--") + 1])
kit.VILLA = "east-house-%d" % N
kit.YARD = kit.VILLA + " Yard"
kit.pkg.register()
src = bpy.data.filepath
yard = bpy.data.collections.get(kit.YARD)
if yard is not None:
    for c in [c for c in yard.children_recursive if c.name.endswith(" Entrance")]:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
folder = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
os.makedirs(folder, exist_ok=True)
backup = os.path.join(folder, kit.VILLA + "_before_entrance_2026-12-02.blend")
if not os.path.exists(backup):
    shutil.copy2(src, backup)
before = {c.name for c in bpy.data.collections}
ent.build(N, kit)
kit.tidy(before)
bad = ent.check(N, kit)
print("OVERLAPS", N, bad or "none")
bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=src)
print("ENTRANCE saved", src)
