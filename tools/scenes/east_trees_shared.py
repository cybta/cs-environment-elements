"""The east lots' yard trees as the SHARED ones in Blender too (user, 2026-12-06: "we previously agreed to have 4 trees of
each (maple, oak and pine) getting repeated in all houses and Villas Lots make sure it is like this in Blender and we
import the trees in Godot").

Every treegen tree (top object "tree-*") of every house / villa becomes a copy of the library variant the game shows for
it (tree_library.VARIANTS: 4 maples, 4 oaks, 4 pines + 1 red, 1 autumn maple): the variant's object copied (its mesh,
geometry-nodes modifiers and treegen settings), put where the tree stood, scaled to the tree's height and turned
exactly as tree_library.pick turns it in the game (same key "<building>/<tree>"), under the tree's own name, in its
collections. It gets "tree_lib" = <variant>, which export_house.py then ships as is (no new pick). The variants' own
source trees (in villa-gable-2, villa-mediterranean-2, villa-modern-2) stay, tagged. Trees already tagged are skipped.

    blender -b --factory-startup --python east_trees_shared.py -- "<East Side>/houses" "<East Side>/Villas" [dry]

Needs data/models/valley/trees/library.json (export_valley.py trees). Backup once per changed file:
East Side/backups/<name>_before_shared_trees_2026-12-06.blend.
"""
import os
import shutil
import sys

import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import east_house7_declutter  # noqa: E402,F401  (registers the add-on: treegen settings)
import tree_library            # noqa: E402

VILLAS = os.path.join(os.environ.get("CS_VALLEY", r"C:/cybta/carpentry simulator/ref/3D Models/houses/valey"),
                      "East Side", "Villas")
SOURCE = {(src, tree): variant for variant, (src, tree) in tree_library.VARIANTS.items()}


def templates(name):
    """{variant: an unlinked copy of its source tree}: appended from the source villas, or copied in this file."""
    out = {}
    by_src = {}
    for variant, (src, tree) in tree_library.VARIANTS.items():
        by_src.setdefault(src, []).append((variant, tree))
    for src, items in by_src.items():
        if src == name:
            for variant, tree in items:
                out[variant] = bpy.data.objects[tree].copy()
            continue
        with bpy.data.libraries.load(os.path.join(VILLAS, src + ".blend"), link=False) as (data_from, data_to):
            data_to.objects = [tree for _v, tree in items]
        for (variant, _tree), ob in zip(items, data_to.objects):
            out[variant] = ob
    return out


def share(name, lib):
    trees = sorted([o for o in bpy.context.scene.objects if o.parent is None and o.name.startswith("tree-")
                    and o.type == "MESH" and o.get("treegen")], key=lambda o: o.name)
    todo = [t for t in trees if not t.get("tree_lib")]
    if not todo:
        print("   %d trees, all shared already" % len(trees))
        return False
    tmpl = templates(name)
    used = {}
    for t in todo:
        own = SOURCE.get((name, t.name))
        if own:
            t["tree_lib"] = own
            used[own] = used.get(own, 0) + 1
            print("   %-22s the source of %s: kept" % (t.name, own))
            continue
        variant, scale, yaw = tree_library.pick(lib, t.treegen.species, t.dimensions.z, "%s/%s" % (name, t.name))
        new = tmpl[variant].copy()                     # shares the variant's mesh; modifiers + treegen settings copied
        for c in t.users_collection:
            c.objects.link(new)
        new.matrix_world = t.matrix_world @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(scale, 4)
        old_name, old_mesh = t.name, t.data
        bpy.data.objects.remove(t, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
        new.name = old_name
        new["tree_lib"] = variant
        used[variant] = used.get(variant, 0) + 1
        print("   %-22s -> %-15s x%.2f" % (old_name, variant, scale))
    for ob in tmpl.values():
        if ob.users == 0:
            bpy.data.objects.remove(ob)
    print("   %d trees from %d variants: %s" % (len(trees), len(used), ", ".join("%s x%d" % kv for kv in sorted(used.items()))))
    return True


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    dry = "dry" in args
    lib = tree_library.load()
    files = []
    for a in args:
        if os.path.isdir(a):
            files += sorted(os.path.join(a, f) for f in os.listdir(a) if f.endswith(".blend") and "_before_" not in f)
        elif a.endswith(".blend"):
            files.append(a)
    for path in files:
        bpy.ops.wm.open_mainfile(filepath=path)
        name = os.path.splitext(os.path.basename(path))[0]
        print("FILE", name)
        if not share(name, lib):
            continue
        if dry:
            print("   DRY: not saved")
            continue
        bak = os.path.join(os.path.dirname(os.path.dirname(path)), "backups", name + "_before_shared_trees_2026-12-06.blend")
        if not os.path.exists(bak):
            shutil.copy2(path, bak)
            print("   BACKUP", bak)
        bpy.ops.wm.save_mainfile()
        print("   SAVED", path)


if __name__ == "__main__":
    main()
