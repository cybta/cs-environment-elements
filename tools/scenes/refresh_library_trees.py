"""Swaps the oak and maple yard trees of the valley's house / villa / cottage files for the 2026-12-08 library variants
(user: "replace these too in the Western and the Eastern side of the River"). Started on the library file, it reads
the variants' settings there, then opens each house file named and saves it:

    blender -b --factory-startup "<valley>/Trees/tree-library.blend" --python refresh_library_trees.py -- <house>.blend.. [dry]

Every top-level tree-* OAK / MAPLE of the file (red and autumn maples, pines and bushes stay) becomes a copy of the variant
the game shows for it, grown in this file from the settings in Trees/tree-library.blend (same seed: the same tree):
  - East Side trees are already copies of a variant ("tree_lib", east_trees_shared.py): same variant, same placement,
    rescaled by old / new variant height so the tree keeps its size;
  - West Side cottage trees are their own trees, swapped by the game at export (tree_library.pick): the variant and
    transform come from the game's <cottage>.trees.json, so Blender shows what the game shows; then tagged "tree_lib".
Names, collections, visibility and custom properties are kept. Backup once: <side>/backups/<name>_before_new_trees_2026-12-08.blend.
"""
import json
import os
import shutil
import sys

import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
sys.path.insert(0, HERE)
import cs_environment_elements as pkg     # noqa: E402
pkg.register()
from cs_environment_elements.nature import core as tcore   # noqa: E402
import tree_library as L   # noqa: E402

VALLEY = os.environ.get("CS_VALLEY", r"C:/cybta/carpentry simulator/ref/3D Models/houses/valey")
GAME_HOUSES = os.path.join(L.GAME, "%s", "houses", "%s.trees.json")          # side, building
SPECIES = ("OAK", "MAPLE")
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))       # Blender (Z up) -> Godot (Y up)
NEW = [v for v, (src, _t) in L.VARIANTS.items() if src == L.LIBRARY_BLEND]
DONE = "2026-12-08"          # "tree_lib_grown" on a swapped tree: a second run leaves it alone


def library_values():
    """{variant: treegen values} of the trees in the open Trees/tree-library.blend."""
    assert os.path.normcase(os.path.abspath(bpy.data.filepath)) == os.path.normcase(
        os.path.abspath(L.source_blend(VALLEY, L.LIBRARY_BLEND))), "start Blender on Trees/tree-library.blend"
    return {v: {k: getattr(bpy.data.objects["tree-" + v].treegen, k) for k in tcore.COPIED_PROPS} for v in NEW}


def game_trees(side, building):
    path = GAME_HOUSES % (side, building)
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {t["name"]: t for t in json.load(f)["trees"]}


def placement(t, side, building, json_trees):
    """(variant, matrix of the OLD variant mesh in the file) or (None, reason)."""
    if t.get("tree_lib_grown") == DONE:
        return None, "already the new variant"
    tag = t.get("tree_lib")
    if tag:
        return (tag, t.matrix_world.copy()) if tag in L.OLD_HEIGHT else (None, "tagged %s" % tag)
    entry = json_trees.get(t.name)
    if entry is None:
        return None, "not in the game's trees.json"
    b, o = entry["basis"], entry["origin"]
    g = Matrix(((b[0], b[3], b[6], o[0]), (b[1], b[4], b[7], o[1]), (b[2], b[5], b[8], o[2]), (0, 0, 0, 1)))
    m = C.inverted() @ g @ C
    if (m.translation - t.matrix_world.translation).length > 0.02:
        return None, "trees.json position differs from the file's"
    return entry["variant"], m


def refresh(path, values, dry):
    bpy.ops.wm.open_mainfile(filepath=path)
    building = os.path.splitext(os.path.basename(path))[0]
    side = "west" if "West Side" in path else "east"
    lib = L.load()
    json_trees = game_trees(side, building)
    trees = sorted([o for o in bpy.context.scene.objects if o.parent is None and o.library is None and o.type == "MESH"
                    and o.name.startswith("tree-") and o.treegen.is_tree and o.treegen.species in SPECIES],
                   key=lambda o: o.name)
    plan = []
    for t in trees:
        variant, m = placement(t, side, building, json_trees)
        if variant is None:
            print("   SKIP %-22s %s" % (t.name, m))
        elif variant not in L.OLD_HEIGHT:
            print("   SKIP %-22s variant %s is not a new one" % (t.name, variant))
        else:
            plan.append((t, variant, m))
    print("FILE %s (%s): %d oak/maple trees, %d to swap" % (building, side, len(trees), len(plan)))
    if not plan or dry:
        for t, variant, _m in plan:
            print("   %-22s -> %s" % (t.name, variant))
        return
    templates = {}
    for variant in sorted({v for _t, v, _m in plan}):
        templates[variant] = tcore.create_tree(bpy.context, dict(values[variant]), (0.0, 0.0, 0.0))
    for t, variant, m in plan:
        new = templates[variant].copy()          # shares the variant's skeleton mesh; modifiers + settings copied
        for c in t.users_collection:
            c.objects.link(new)
        new.matrix_world = m @ Matrix.Scale(L.OLD_HEIGHT[variant] / lib[variant]["height"], 4)
        new.hide_render, new.hide_viewport = t.hide_render, t.hide_viewport
        hidden = t.hide_get()
        for key in t.keys():
            if key not in ("treegen", "_RNA_UI"):
                new[key] = t[key]
        name, mesh = t.name, t.data
        bpy.data.objects.remove(t, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        new.name = name
        new["tree_lib"] = variant
        new["tree_lib_grown"] = DONE
        new.hide_set(hidden)
        print("   %-22s -> %-8s %.2f m" % (name, variant, new.dimensions.z))
    for ob in templates.values():
        mesh = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    bak = os.path.join(os.path.dirname(os.path.dirname(path)), "backups", building + "_before_new_trees_2026-12-08.blend")
    if not os.path.exists(bak):
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(path, bak)
        print("   BACKUP", bak)
    bpy.ops.wm.save_mainfile()
    print("   SAVED", path)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    values = library_values()
    for path in [a for a in args if a.endswith(".blend")]:
        refresh(path, values, "dry" in args)


main()
