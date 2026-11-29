"""Rebuilds the east side's asphalt (east-asphalt) in out/east.blend in place, from the plan and the driveways as
built, with the current east/surfaces.py rules (2026-11-28: the bare-ground slivers between a parking pad and the
street / sidewalk / back road paved, PAD_GAP / PAD_SLIT). Nothing else changes: the sidewalks, driveways, walks,
fences and the user's villas stay as they are; the new object keeps the old one's name, materials and collections.
    blender -b out/east.blend --python east_resurface.py          (DRY=1: report only)
Backup: out/east_before_resurface_<date>.blend. Then re-export: export_east.py.
"""
import datetime
import json
import os
import shutil
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
PROJECT = os.environ.get("CS_PROJECT", r"C:/cybta/carpentry simulator")
DRY = os.environ.get("DRY", "0") == "1"
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import cs_environment_elements as pkg                     # noqa: E402
pkg.register()
from old_neighborhood import terrain as tr                # noqa: E402
from east import ground as eg, surfaces as es             # noqa: E402

plan = json.load(open(os.path.join(OUT, "east_plan.json")))
built = json.load(open(os.path.join(OUT, "east_built.json")))
ter = eg.FlatGround(tr.Terrain(PROJECT), plan, level=built["ground"]["level_m"])
drives = [[tuple(L["driveway"][0]), tuple(L["driveway"][1])] for L in built["lots"] if L.get("driveway")]
field = es.Field(plan, drives)
grid = es.Grid(plan, field, ter)

old = bpy.data.objects["east-asphalt"]
mats = [m for m in old.data.materials]
colls = list(old.users_collection)
before = len(old.data.polygons)
old.name = "east-asphalt-old"
new = es.asphalt(grid, field, ter, colls[0])
for k, m in enumerate(mats[:len(new.data.materials)]):
    new.data.materials[k] = m
for c in colls[1:]:
    c.objects.link(new)
print("east-asphalt: %d -> %d faces" % (before, len(new.data.polygons)))
if DRY:
    sys.exit(0)
me = old.data
bpy.data.objects.remove(old, do_unlink=True)
if me.users == 0:
    bpy.data.meshes.remove(me)
path = bpy.data.filepath
backup = os.path.join(OUT, "east_before_resurface_%s.blend" % datetime.date.today().isoformat())
if not os.path.exists(backup):
    shutil.copy2(path, backup)
bpy.ops.wm.save_mainfile()
print("saved", path, "(backup", backup + ")")
