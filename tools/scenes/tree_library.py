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

# variant: (source villa file in East Side/Villas, tree in it)
VARIANTS = {
    "maple-1": ("villa-gable-2", "tree-maple-1"),               # 8.7 m
    "maple-2": ("villa-gable-2", "tree-maple-2"),               # 4.9 m
    "maple-3": ("villa-gable-2", "tree-maple-3"),               # 4.3 m
    "maple-4": ("villa-gable-2", "tree-maple-4"),               # 4.6 m
    "maple-red-1": ("villa-gable-2", "tree-maple-red-1"),       # 5.7 m
    "maple-autumn-1": ("villa-gable-2", "tree-maple-autumn-1"),  # 6.9 m
    "oak-1": ("villa-gable-2", "tree-oak-1"),                   # 8.7 m
    "oak-2": ("villa-mediterranean-2", "tree-oak-5"),           # 6.5 m
    "oak-3": ("villa-mediterranean-2", "tree-oak-6"),           # 5.8 m
    "oak-4": ("villa-modern-2", "tree-oak-9"),                  # 4.7 m
    "pine-1": ("villa-mediterranean-2", "tree-pine-1"),         # 7.65 m
    "pine-2": ("villa-mediterranean-2", "tree-pine-2"),         # 7.65 m
    "pine-3": ("villa-mediterranean-2", "tree-pine-4"),         # 7.15 m
    "pine-4": ("villa-mediterranean-2", "tree-pine-5"),         # 7.15 m
}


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
