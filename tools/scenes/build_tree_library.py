"""The game's shared oak and maple variants (tree_library.VARIANTS oak-1..4, maple-1..4), grown fresh with the current
tree generator (user, 2026-12-08: bent leaf cards, sprigs on their twigs, smaller leaves) and saved as

    <valley>/Trees/tree-library.blend        (collection "Library Trees", one tree per variant, in a row along X)

    blender -b --factory-startup --python build_tree_library.py

Each replaces the tree the variant used to come from (a villa's yard tree): same crown width and trunk, a new seed, and its
height fitted so the finished tree stands as tall as the old one (library.json heights, within ~1%). The buildings'
<house>.trees.json scale every placed tree by placed height / variant height, so they stay right without a re-export.
Then: blender -b "<valley>/Trees/tree-library.blend" --python export_tree_library.py
"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import cs_environment_elements as pkg     # noqa: E402
pkg.register()
from cs_environment_elements.nature import core as tcore, species as tspecies   # noqa: E402

VALLEY = os.environ.get("CS_VALLEY", r"C:/cybta/carpentry simulator/ref/3D Models/houses/valey")
OUT = os.path.join(VALLEY, "Trees", "tree-library.blend")

# variant: (species, finished height to match, height, bole, canopy, trunk radius) of the old variant tree, and a new seed
OLD = {
    "oak-1": ("OAK", 8.665, 9.0, 1.4143, 8.0, 0.5143, 101),
    "oak-2": ("OAK", 6.455, 7.0, 1.1, 5.8, 0.4, 102),
    "oak-3": ("OAK", 5.793, 6.0, 0.9429, 5.0, 0.3429, 103),
    "oak-4": ("OAK", 4.729, 4.6, 0.7229, 3.8, 0.2629, 104),
    "maple-1": ("MAPLE", 8.742, 8.5, 1.4733, 6.5, 0.3967, 105),
    "maple-2": ("MAPLE", 4.925, 4.6, 0.7973, 3.4, 0.2147, 106),
    "maple-3": ("MAPLE", 4.263, 4.2, 0.728, 3.2, 0.196, 107),
    "maple-4": ("MAPLE", 4.638, 4.5, 0.78, 3.2, 0.21, 108),
}
# The rest as the old trees had them (their panel defaults then).
SHAPE = dict(density=1.0, strands=6, fluting=0.6, root_length=1.0, twist=0.2094, lean=0.0349, lean_dir=0.0,
             gnarl=0.5, limb_droop=0.5, flare=0.6, flowers=12, leaf_scale=1.0, preview_lod="0", hero=False)


def grow(ctx, name, sp, height, bole, canopy, radius, seed, location):
    values = dict(SHAPE, species=sp, height=height, bole=bole, canopy=canopy, trunk_radius=radius, seed=seed)
    values["tri_min"], values["tri_max"] = tspecies.budget(sp, False)
    ob = tcore.create_tree(ctx, values, location)
    ob.name = name
    return ob


def main():
    ctx = bpy.context
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    coll = bpy.data.collections.new("Library Trees")
    ctx.scene.collection.children.link(coll)
    layer = ctx.view_layer.layer_collection.children[coll.name]
    ctx.view_layer.active_layer_collection = layer
    x = 0.0
    for variant, (sp, target, height, bole, canopy, radius, seed) in OLD.items():
        name = "tree-" + variant
        h = height
        for _ in range(3):                  # the crown top is not exactly `height`: fit it to the old tree's
            k = h / height
            ob = grow(ctx, name, sp, h, bole * k, canopy, radius * k, seed, Vector((x + canopy * 0.5, 0.0, 0.0)))
            ctx.view_layer.update()
            got = ob.dimensions.z
            if abs(got - target) / target < 0.008:
                break
            h *= target / got
            mesh = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(mesh)
        s = ob.treegen
        print("TREE %s %s %.3f m (old %.3f) tris %d/%d/%d" % (name, sp, got, target, s.tri_count, s.tri_lod1, s.tri_lod2))
        x += canopy + 2.0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    print("SAVED", OUT)


main()
