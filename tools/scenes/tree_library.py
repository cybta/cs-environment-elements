"""The valley's shared yard trees (user, 2026-12-03: "unify the trees ... up to 4 of each"). Plain Python (no bpy): read by
export_tree_library.py (Blender: builds each variant once) and export_house.py (Blender: maps a villa's trees onto them).

Every villa used to ship its own copy of each tree (66 trees, 34 shapes, 66 impostor pictures). Now the game has these
variants once, in data/models/valley/trees/tree-lib-<variant>.gltf (<lib>_Crown, _LOD1, _LOD2, _LOD3 impostor, at the
origin), and a villa ships only <villa>.trees.json: per tree its name, variant and transform. 4 per species (oak, maple,
pine); the red and autumn maples (their own treegen species, other leaf colours) get one variant each.
A tree is given the variant of its species whose height is nearest, scaled to the tree's height, and turned at random
(a stable hash of building + tree name). Variants within SAME of the nearest height count as just as near, so trees of
one size don't all get the same one.
"""
import json
import math
import os
import zlib

GAME = os.environ.get("CS_GAME", r"C:/cybta/carpentry simulator/data/models/valley")
LIB_DIR = os.path.join(GAME, "trees")
LIB_JSON = os.path.join(LIB_DIR, "library.json")      # {variant: {"kind", "height"}}, written by export_tree_library.py
RES_DIR = "res://data/models/valley/trees"
SAME = 0.08

# variant: (source file, tree in it). A bare name is a villa file in East Side/Villas; one with a "/" is a .blend path under
# the valley folder (source_blend). The oaks and plain maples were grown fresh on 2026-12-08 (build_tree_library.py: bent
# leaf cards on their twigs), heights within 1% of the villa trees they replace, so the trees.json files stay right.
LIBRARY_BLEND = "Trees/tree-library"
VARIANTS = {
    "maple-1": (LIBRARY_BLEND, "tree-maple-1"),                 # 8.76 m
    "maple-2": (LIBRARY_BLEND, "tree-maple-2"),                 # 4.92 m
    "maple-3": (LIBRARY_BLEND, "tree-maple-3"),                 # 4.29 m
    "maple-4": (LIBRARY_BLEND, "tree-maple-4"),                 # 4.66 m
    "maple-red-1": ("villa-gable-2", "tree-maple-red-1"),       # 5.7 m
    "maple-autumn-1": ("villa-gable-2", "tree-maple-autumn-1"),  # 6.9 m
    "oak-1": (LIBRARY_BLEND, "tree-oak-1"),                     # 8.68 m
    "oak-2": (LIBRARY_BLEND, "tree-oak-2"),                     # 6.43 m
    "oak-3": (LIBRARY_BLEND, "tree-oak-3"),                     # 5.82 m
    "oak-4": (LIBRARY_BLEND, "tree-oak-4"),                     # 4.74 m
    "pine-1": ("villa-mediterranean-2", "tree-pine-1"),         # 7.65 m
    "pine-2": ("villa-mediterranean-2", "tree-pine-2"),         # 7.65 m
    "pine-3": ("villa-mediterranean-2", "tree-pine-4"),         # 7.15 m
    "pine-4": ("villa-mediterranean-2", "tree-pine-5"),         # 7.15 m
}

# Heights (library.json) of the villa trees the 2026-12-08 oak / maple variants replaced: a Blender copy of an old variant,
# scaled for its placed height, is rescaled by OLD_HEIGHT / new height (refresh_library_trees.py).
OLD_HEIGHT = {"oak-1": 8.665, "oak-2": 6.455, "oak-3": 5.793, "oak-4": 4.729,
              "maple-1": 8.742, "maple-2": 4.925, "maple-3": 4.263, "maple-4": 4.638}


def source_blend(valley, src):
    """The .blend a VARIANTS source names."""
    if "/" in src:
        return os.path.join(valley, *src.split("/")) + ".blend"
    return os.path.join(valley, "East Side", "Villas", src + ".blend")


def lib_name(variant):
    return "tree-lib-" + variant


def load():
    with open(LIB_JSON, encoding="utf-8") as f:
        return json.load(f)


def pick(lib, kind, height, key):
    """(variant, scale, yaw) for a tree of treegen species `kind`, `height` m tall; key: a stable string (building/tree)."""
    cands = [(abs(v["height"] - height) / height, name, v) for name, v in sorted(lib.items()) if v["kind"] == kind]
    if not cands:
        raise KeyError("no library tree of kind %s" % kind)
    best = min(c[0] for c in cands)
    near = [c for c in cands if c[0] <= best + SAME]
    h = zlib.crc32(key.encode("utf-8"))
    _d, name, v = near[h % len(near)]
    return name, height / v["height"], (h >> 8) % 3600 / 3600.0 * 2.0 * math.pi
