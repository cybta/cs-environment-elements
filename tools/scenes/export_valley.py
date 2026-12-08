"""Exports the valley's quarters to the game from the per-building files (split_valley.py). System Python:

    python export_valley.py [east|west|all] [building name ...]
    python export_valley.py trees        the shared yard trees (tree_library.py), before the villas
    python export_valley.py bridge       the river bridge (Bridge/river-bridge.blend, make_river_bridge.py)

east / west / all (default all): every building file of that side, then its road and env file (which also writes
placements.json). Building names: only those buildings (and no road file), e.g. after fixing one house:
    python export_valley.py east villa-mediterranean-1

Game side (carpentry simulator/data/models/valley):
  <side>/houses/<name>.gltf + .bin   one per building (at the origin), export_house.py
  <side>/env.gltf + .bin             fences, ground, street props, export_env.py
  <side>/placements.json             where each building stands
  textures/                          the pictures, SHARED by every file (one copy in graphics memory)
<side> is east / west. The yard trees of TREES_WITH (Villa 2) go along as tree-<species>-<n> nodes with LODs (export_house.py CS_TREES). Every picture written is checked: a file the run already wrote with other bytes under the
same name is reported (two different pictures with one name would overwrite each other).
"""
import hashlib
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get("BLENDER", r"C:/Program Files/Blender Foundation/Blender 4.4/blender.exe")
VALLEY = os.environ.get("CS_VALLEY", r"C:/cybta/carpentry simulator/ref/3D Models/houses/valey")
GAME = os.environ.get("CS_GAME", r"C:/cybta/carpentry simulator/data/models/valley")
SIDES = {
    "east": ("East Side", ["houses", "shops", "Villas"], "East Side Road and env.blend"),
    "west": ("West Side (old neighborhood)", ["houses"], "West Side Road and env.blend"),
}
TEX = os.path.join(GAME, "textures")
# Buildings whose yard trees ship with them (user, 2026-12-02: first Villa 2, then all six villas; 2026-12-06: the east
# houses too, "4 trees of each ... repeated in all houses and Villas Lots"). CS_TREES_FOR="a,b" overrides.
TREES_WITH = set(os.environ.get("CS_TREES_FOR", ",".join(
    ["villa-gable-2", "villa-gable-2-001", "villa-mediterranean-1", "villa-mediterranean-2", "villa-modern-1",
     "villa-modern-2"] + ["east-house-%d" % n for n in range(7, 18)]
    # 2026-12-07, the West Side's furnished cottage yards ("<cottage> Trees (placed in Godot)") go into the game too
    + ["cottage-painted-%d" % n for n in range(1, 17)] + ["cottage-timber-%d" % n for n in range(1, 5)])).split(","))


def hashes():
    out = {}
    if os.path.isdir(TEX):
        for f in os.listdir(TEX):
            p = os.path.join(TEX, f)
            if os.path.isfile(p) and not f.endswith(".import"):
                out[f] = hashlib.md5(open(p, "rb").read()).hexdigest()
    return out


def run(blend, script, args, label, written, env=None):
    before = hashes()
    t = time.time()
    res = subprocess.run([BLENDER, "-b", "--factory-startup", blend, "--python", os.path.join(HERE, script), "--"]
                         + args, env=dict(os.environ, **(env or {})), capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = [ln for ln in res.stdout.splitlines() + res.stderr.splitlines()
             if ln.startswith("EXPORTED") or "Error" in ln or "Traceback" in ln]
    print("%-28s %4.0f s  %s" % (label, time.time() - t, " | ".join(lines[-3:]) or "(no output!)"))
    after = hashes()
    for f, h in after.items():
        if f in written and written[f][0] != h:
            print("   !! texture %s rewritten with OTHER content (first by %s)" % (f, written[f][1]))
        if before.get(f) != h:                     # only what THIS run wrote (not every file already there)
            written[f] = written[f] if f in written and written[f][0] == h else (h, label)
    return res.returncode == 0


def trees():
    """The shared yard trees (tree_library.VARIANTS): one Blender run per source villa file. Run before the villas (they read
    library.json); only when a variant changes."""
    import tree_library
    written, ok = {}, True
    if os.path.exists(tree_library.LIB_JSON):
        os.remove(tree_library.LIB_JSON)     # rebuilt from scratch: no variant left over
    for src in sorted({s for s, _t in tree_library.VARIANTS.values()}):
        ok &= run(os.path.join(VALLEY, "East Side", "Villas", src + ".blend"), "export_tree_library.py", [], "trees from " + src, written)
    print("DONE" if ok else "DONE WITH ERRORS")


def bridge():
    """The river bridge between the two sides (make_river_bridge.py, export_bridge.py) -> bridge/river-bridge.gltf."""
    written = {}
    ok = run(os.path.join(VALLEY, "Bridge", "river-bridge.blend"), "export_bridge.py",
             [os.path.join(GAME, "bridge", "river-bridge.gltf"), "../textures"], "river bridge", written)
    print("DONE" if ok else "DONE WITH ERRORS")


def main(argv):
    if argv[:1] == ["trees"]:
        return trees()
    if argv[:1] == ["bridge"]:
        return bridge()
    which = argv[0] if argv and argv[0] in ("east", "west", "all") else "all"
    only = set(argv[1:] if argv and argv[0] in ("east", "west", "all") else argv)
    written, ok = {}, True
    for side in (["east", "west"] if which == "all" else [which]):
        folder, groups, road = SIDES[side]
        base = os.path.join(VALLEY, folder)
        out = os.path.join(GAME, side)
        for g in groups:
            d = os.path.join(base, g)
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
                name, ext = os.path.splitext(f)
                if ext != ".blend" or "_before_" in name or (only and name not in only):     # skip the user's backups
                    continue
                ok &= run(os.path.join(d, f), "export_house.py",
                          [os.path.join(out, "houses", name + ".gltf"), "../../textures",
                           os.path.join(HERE, "out", "bake_valley", side)], name, written,
                          {"CS_TREES": "1"} if name in TREES_WITH else None)
        if not only:
            ok &= run(os.path.join(base, road), "export_env.py",
                      [os.path.join(out, "env.gltf"), "../textures", os.path.join(out, "placements.json"),
                       "res://data/models/valley/%s/houses" % side], "%s road and env" % side, written)
    print("DONE" if ok else "DONE WITH ERRORS")


if __name__ == "__main__":
    main(sys.argv[1:])
