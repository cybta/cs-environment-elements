"""Give saved scenes the plantations' new soil (user, 2026-12-06: Poly Haven's farm_soil instead of the darkened world
dirt; props/plantation_mats.py, core/neighborhood_materials.VERSIONS). Opens every .blend given (or every .blend in
a folder given), rebuilds C_bed_soil (and copies of it, C_bed_soil.001 ...) with the new recipe, moves every object
over to it and saves; Blender keeps the old file as .blend1. A file with no bed soil is left alone.

    blender -b --factory-startup --python tools/scenes/fix_bed_soil.py -- "<folder or .blend>" ...
"""

import os
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from cs_environment_elements.core import neighborhood_materials as nm      # noqa: E402
from cs_environment_elements.props import plantation_mats  # noqa: E402,F401   (the C_bed_soil recipe)

NAME = "C_bed_soil"


def files(args):
    for a in args:
        if os.path.isdir(a):
            yield from sorted(os.path.join(a, f) for f in os.listdir(a) if f.endswith(".blend"))
        elif a.endswith(".blend"):
            yield a


def fix(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    olds = [m for m in bpy.data.materials if (m.name == NAME or m.name.startswith(NAME + ".")) and not m.library]
    if not olds:
        print("SKIP (no bed soil)", path)
        return
    if all(m.get("cs_recipe") == nm.VERSIONS[NAME] for m in olds) and len(olds) == 1:
        print("SKIP (already new)", path)
        return
    users = sum(m.users for m in olds)
    copies = [m.name for m in olds if m.name != NAME]
    new = nm.ensure(NAME)                        # rebuilds the old one in place (or makes it if only copies)
    for n in copies:
        m = bpy.data.materials[n]
        m.user_remap(new)
        bpy.data.materials.remove(m)
    print(f"FIXED {path}: {len(olds)} soil material(s), {users} users ->", new.name,
          [n.image.name for n in new.node_tree.nodes if n.type == "TEX_IMAGE"])
    bpy.ops.wm.save_mainfile()


for f in files(sys.argv[sys.argv.index("--") + 1:]):
    fix(f)
