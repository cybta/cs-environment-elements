"""Gives the flower beds already standing in villa-gable-2.blend their LODs, and touches nothing else (user, 2026-12-01):
each "flowers-bed-<name>" mesh becomes the chunks of villa2_garden.planted(), where it stands now (a bed moved by hand
stays moved; a deleted one stays deleted; one edited vertex by vertex is planted anew).

    blender -b --factory-startup "<...>/Villas/villa-gable-2.blend" --python villa2_flower_lods.py -- [out.blend]

Close the file in Blender first. Saves to out.blend, or over the file (backup in East Side/backups).
"""
import os
import shutil
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import villa2_garden as garden     # noqa: E402
import villa2_lot_kit as kit     # noqa: E402

kit.pkg.register()
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src = bpy.data.filepath
out = args[0] if args else src
over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
if bpy.data.collections.get(kit.YARD) is None:
    raise SystemExit("open villa-gable-2.blend first")

found = {}
build = garden.planted
garden.planted = lambda z, name, plants, base: found.update({name: (z, plants, base)})
garden.ground_patch = lambda *a, **k: None
garden.beds()
done, missing = 0, []
for name, (z, plants, base) in found.items():
    ob = bpy.data.objects.get(name)
    if ob is None or ob.type != "MESH":
        missing.append(name)
        continue
    M, me = ob.matrix_world.copy(), ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
    build(z, name, plants, base, M)
    done += 1
print("FLOWER LODS %d beds, not there (deleted or done already): %s" % (done, missing or "none"))
print("FLOWER LODS", garden.counts)
if over and done:
    folder = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
    shutil.copy2(src, os.path.join(folder, "%s_before_flower_lods_%s.blend" % (kit.VILLA, time.strftime("%Y-%m-%d_%H%M"))))
if done:
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=not over)
