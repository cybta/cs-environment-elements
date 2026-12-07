"""A small door (wicket) in every West Side fence (user, 2026-12-07: "we don't have small doors for all of the fences
can we make sure we have doors for all the fences"). make_old_neighborhood.py (drawn_lots._door_and_path) only put
one where the spot beside the gate was free of the drawn dirt; 14 of the 20 fences got none.

Those fences were built before fences kept their settings (fence_edit), so their settings are recovered by replaying
the lot builder's random draws (SEED 1, drawn_lots: cottage style / area / peel, then the fence's height, unevenness,
gap, peel, gate leaves) on the drawn plan; a rebuild with them gives the same boards, posts, gates and paint (only the
rails differ: the plugin now runs a rail across two bays). Each fence is then rebuilt in place (same root, name,
collection) with its door, and keeps its settings from now on (Edit This Fence works on it).

The doors (DOORS) were picked on the furnished yards as they stood on 2026-12-07: on the road (not toward a
neighbour), clear inside for the leaf's swing and outside for the step (yard pieces, mailboxes, bins, poles, rocks,
tree trunks), beside the gate on its far side from the corner where there was room, else the nearest free side
facing the road. C2's road side was full: its door goes right of the gate, where the old trash can stood
(it moves 1.2 m on toward the corner: `bin` below).

    blender -b --factory-startup "<West Side>/West Side Road and env.blend" --python west/fence_doors.py
    blender -b --factory-startup "<West Side>/houses/cottage-painted-1.blend" --python west/fence_doors.py -- bin

Backs the road file up once (<West Side>/backups) and saves over it. Then rerun probe_lot.py -- <n> norender and
fence_guide.py -- <n> for the lots, so the cottage files' guides show the doors.
"""
import json
import os
import random
import shutil
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.dirname(HERE)
ROOT = os.path.normpath(os.path.join(SCENES, "..", ".."))
OUT = os.path.join(SCENES, "out")
for p in (ROOT, SCENES, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

SEED = 1                 # make_old_neighborhood.py's default, the one the West Side was built with
DOOR_W = 1.0
# lot -> (fence side, door centre in m along the side from its first point, hinge); the gate's side unless noted
DOORS = {
    1: (4, 21.2, "RIGHT"),
    2: (4, 16.1, "RIGHT"),       # right of the gate, where the trash can stood (`bin`)
    3: (4, 8.1, "LEFT"),
    4: (4, 10.8, "RIGHT"),
    5: (3, 8.6, "RIGHT"),
    6: (3, 8.0, "RIGHT"),
    7: (3, 8.4, "RIGHT"),
    8: (2, 8.8, "LEFT"),
    10: (2, 12.6, "RIGHT"),
    11: (2, 3.5, "LEFT"),
    12: (2, 7.8, "LEFT"),        # (8.5 shared the gate's post and pushed it 0.57 m)
    15: (6, 2.1, "LEFT"),        # its gate: 0.24 m toward the corner (see GATE NOTE)
    17: (2, 8.6, "LEFT"),
    20: (2, 8.4, "RIGHT"),       # the gate fills its own short side: the next side along the road
}
BIN = ("bin-old-trash-can-1", 2, 4, 1.2)       # C2's trash can: lot, fence side, metres on toward the corner


def _plan():
    from old_neighborhood.drawn import Plan
    plan = Plan(json.load(open(os.path.join(OUT, "old_neighborhood_drawn.json"))),
                json.load(open(os.path.join(OUT, "old_neighborhood_roads.json"))),
                os.path.join(OUT, "old_neighborhood_Edit.png"))
    plan.push_fences()
    return plan


def recover(g, plan, n):
    """The panel settings `g` <- lot n's fence as make_old_neighborhood.py built it (no door) -> the outline."""
    from cs_environment_elements.buildings.fence_paint import PALETTE, quiet
    from old_neighborhood.drawn import DrawnLot
    from old_neighborhood.drawn_lots import scheme
    L = DrawnLot(n, plan.lots[n], plan.houses[n])
    rng = random.Random(SEED * 1000 + n)                    # LotBuilder's stream
    rng.random(), rng.uniform(52, 72), rng.uniform(0.10, 0.18), rng.uniform(0.10, 0.20), rng.random()   # cottage
    with quiet():
        for p in g.bl_rna.properties:
            if p.identifier != "rna_type":
                g.property_unset(p.identifier)
        g.style, g.seed, g.flip = "OLD", 100 + n, False
        g.skip_sides = ", ".join(str(k) for k in sorted(L.skip))
        g.shared_posts = False
        g.height = rng.choice((1.2, 1.35, 1.5, 1.5, 1.6))
        g.uneven, g.gap = rng.uniform(0.025, 0.06), rng.uniform(0.05, 0.08)
        rng.random(), rng.choice(PALETTE)
        g.paint, g.paint_color = True, scheme(n, SEED)[0]
        g.peel = rng.uniform(0.10, 0.20)
    outline = bpy.data.objects["lot-%02d-outline" % n]
    g.outline = outline
    gate = L.gate
    side_len = float(np.linalg.norm(L.edge[1] - L.edge[0]))
    g.gate, g.gate_side = True, gate["side"]
    g.gate_width = max(2.4, min(gate["width"], 4.0, side_len - 1.0))
    g.gate_pos = (gate["t0"] + gate["t1"]) / 2
    g.gate_leaves = rng.choice((1, 2))
    g.door = False
    return outline, L


def _gates(root):
    """Gate leaf -> its middle (x, y), world."""
    return {o.name: np.mean([(o.matrix_world @ v.co).xy for v in o.data.vertices], axis=0)
            for o in root.children if o.type == "MESH" and "_Gate" in o.name}


def doors():
    import cs_environment_elements as pkg
    pkg.register()
    from cs_environment_elements.buildings import fence_build as fb
    ctx = bpy.context
    ctx.scene.roomgen_lod.auto = False
    g = ctx.scene.house_gen.fence
    plan = _plan()
    for n, (side, c, hinge) in DOORS.items():
        root = bpy.data.objects["fence-old-%d" % n]
        if any(o.name.endswith("_Door") for o in root.children):
            print("C%d: %s has a door already" % (n, root.name))
            continue
        paint = tuple(round(v, 4) for v in root.get("paint", ()))
        gates0 = _gates(root)
        outline, L = recover(g, plan, n)
        a, b = L.poly[side - 1], L.poly[side % len(L.poly)]
        length = float(np.linalg.norm(b - a))
        gs = g.gate_side
        ga, gb = L.poly[gs - 1], L.poly[gs % len(L.poly)]
        gl = float(np.linalg.norm(gb - ga))
        gt = (gb - ga) / gl
        # The gates stay where they were (user, 2026-12-07: "did you change the positions of the gates?"): a door
        # too close shares the gate's post and pushes it along, and today's builder sets a gate on a short corner
        # side a little differently -> put the gate back and take the door further off, until it holds.
        door_moved = side != gs
        pos0, tries = g.gate_pos, 0
        for _ in range(8):
            g.door, g.door_side, g.door_pos, g.door_width, g.door_hinge = True, side, c / length, DOOR_W, hinge
            _, warnings = fb.build(ctx, g, outline, fb.outline_chains(outline, ctx, sync_edit=False), root=root)
            gates1 = _gates(root)
            shift = float(np.mean([(gates1[k] - gates0[k]) @ gt for k in gates0 if k in gates1]))
            if abs(shift) < 0.02:
                break
            if not door_moved:                     # first the door, further off the gate (it may share its post)
                c += (abs(shift) + 0.1) * (1 if c > g.gate_pos * gl else -1)
                door_moved = True
            elif tries < 3:
                g.gate_pos -= shift / gl
                tries += 1
            else:                                  # GATE NOTE: today's builder hangs a gate this near a corner on the
                g.gate_pos = pos0                  # corner post (user, 2026-11-29), not beside it: as near as it gets
                g.door_pos = c / length
                _, warnings = fb.build(ctx, g, outline, fb.outline_chains(outline, ctx, sync_edit=False), root=root)
                gates1 = _gates(root)
                break
        moved = max(float(np.linalg.norm(gates1[k] - gates0[k])) for k in gates0)
        door = next((o for o in root.children if o.name.endswith("_Door")), None)
        want = a + (b - a) * (c / length)
        if door is None:
            print("C%d: NO DOOR on %s %s" % (n, root.name, warnings))
            continue
        mid = np.mean([(door.matrix_world @ v.co).xy for v in door.data.vertices], axis=0)
        repaint = tuple(round(v, 4) for v in root.get("paint", ()))
        print("C%d: %s door on side %d at %.1f / %.1f m (hinge %s), %.2f m from the spot, gate moved %.3f m, "
              "paint %s%s" % (
            n, root.name, side, c, length, hinge, float(np.linalg.norm(mid - want)), moved,
            "kept" if repaint == paint else "CHANGED %s -> %s" % (paint, repaint),
            ", " + "; ".join(warnings) if warnings else ""))
    src = bpy.data.filepath
    folder = os.path.join(os.path.dirname(src), "backups")
    os.makedirs(folder, exist_ok=True)
    backup = os.path.join(folder, "West Side Road and env_before_fence_doors.blend")
    if not os.path.exists(backup):
        shutil.copy2(src, backup)
        print("backup", backup)
    bpy.ops.wm.save_mainfile()
    print("saved", src)


def move_bin():
    """C2's trash can on along the fence toward the corner, off the new door's swing (cottage file, kept as is)."""
    import cottage_lot_kit as ck
    name, n, side, d = BIN
    ck.setup(n)
    ob = bpy.data.objects[name]
    poly = ck.LOT["outline"]
    a, b = np.array(poly[side - 1]), np.array(poly[side % len(poly)])
    t = (b - a) / np.linalg.norm(b - a)
    x, y = ob.location.x + t[0] * d, ob.location.y + t[1] * d
    dz = ob.location.z - ck.ground(ob.location.x, ob.location.y)
    old = ob.location.copy()
    ob.location = (x, y, ck.ground(x, y) + dz)
    print("BIN %s %.2f %.2f %.2f -> %.2f %.2f %.2f" % (name, *old, *ob.location))
    folder = os.path.join(os.path.dirname(os.path.dirname(bpy.data.filepath)), "backups")
    os.makedirs(folder, exist_ok=True)
    backup = os.path.join(folder, "%s_before_fence_doors.blend" % ck.kit.VILLA)
    if not os.path.exists(backup):
        shutil.copy2(bpy.data.filepath, backup)
        print("backup", backup)
    bpy.ops.wm.save_mainfile()


if "bin" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []):
    move_bin()
else:
    doors()
