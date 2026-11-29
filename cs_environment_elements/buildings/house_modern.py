"""The House's "Modern" look (user, 2026-11-28, after a picture of a modern two-storey gable house: "more appealing
and look like this on all sides ... the same materials used in the Villas, the wood, the black rocks, the white,
add a terrace"):

- white render; black stacked stone on the ground floor: round the front door, on the wall under the terrace roof,
  and a block on every other side; stone near a corner on both its walls joins up round it; no travertine /
  marble (user: that is for the villas only);
- material changes fall on a window's edge or middle, never part-way across it;
- vertical oak cladding round each side's upper windows (every side, not just the front), and oak on the gable
  ends (house_roof: role "wall_gable");
- the roof is the panel's choice (shape and material); Random material = the picture's black standing-seam metal,
  with oak soffits; black window and door surrounds, a dark front door;
- bathrooms in the beige 60 x 60 tiles, walls and floor (user: "only the beige tiles for these houses");
- optionally a terrace at the back: a travertine-tiled deck under a black steel roof on two posts, oak underneath.

The facade is colour only (house._paint_walls' accent zones): no extra wall geometry, so it costs nothing in a
game. The terrace is a handful of boxes.
"""

from mathutils import Vector

from ..core import neighborhood_materials as nm

STONE_REACH = 1.2        # m of black stone either side of the front door
WOOD_PAD = 0.6           # m of oak beyond the outermost window
WHITE_END = 0.9          # m of white render kept at each end of a long side
WHITE_STRIP = 1.4        # m of white render at one corner of a gable end
MIN_WOOD = 2.4           # m: the narrowest oak (or stone) block on a side
SNAP = 0.35              # m: a material change this near a window moves to its edge or middle
CORNER_JOIN = 2.5        # m: stone this near a corner on both its walls goes round it
TERRACE_DEPTH = 3.2      # m out from the back wall
POST = 0.14              # steel post / beam size
ROOF_T = 0.22            # the terrace roof's thickness


def palette(s, mats):
    """Swap the house palette for the villas' materials (in place). The roof keeps the panel's choice of material
    (Random: the black standing-seam metal of the picture) and of shape (any roof type)."""
    cladding = nm.ensure("C_villa_cladding")
    gable = s.roof_type == "GABLE"
    mats.update({
        "wall_out": nm.ensure("C_villa_render"),              # white render
        "stone": nm.ensure("C_wall_slate"),                    # black stacked stone
        "wood": cladding,
        "wall_gable": cladding,
        "slab_edge": cladding,                                 # the top slab's edge: oak from storey to gable
        "soffit": cladding,
        "reveal": nm.ensure("C_villa_trim"),                   # black window / door surrounds
        "trim": nm.ensure("C_villa_trim"),
        "door_main": nm.ensure("C_door_villa_modern"),
        "deck": nm.ensure("C_terrace_tiles"),
    })
    if s.bath_tiles:                                           # beige 60 x 60 tiles, floor and walls (user)
        mats["wall_wet"] = mats["floor_wet"] = nm.ensure("C_villa_tile_floor")
    if not gable:
        mats["slab_edge"] = mats["wall_out"]                   # oak only where it runs on into a gable
    if s.roof_color == "RANDOM":
        mats["roof"] = nm.ensure("C_roof_metal_seam")
    mats.pop("roof_edge", None)
    nm._add_roof_edge(mats)


def _facades(plan):
    """(axis, coord, length, zone(a, b) -> (x0, y0, x1, y1)) for the four outer walls in plan coordinates."""
    W, D, te = plan.W, plan.D, plan.t_ext
    out = te                                               # zones reach just past the outer face
    return [
        ("X", 0.0, W, lambda a, b: (a, -out - 1.0, b, te / 2 + 0.01)),      # front (street, -Y)
        ("X", D, W, lambda a, b: (a, D - te / 2 - 0.01, b, D + out + 1.0)),  # back
        ("Y", 0.0, D, lambda a, b: (-out - 1.0, a, te / 2 + 0.01, b)),      # left
        ("Y", W, D, lambda a, b: (W - te / 2 - 0.01, a, W + out + 1.0, b)),  # right
    ]


def _openings_on(floor, axis, coord, kinds):
    return sorted((o for o in floor.openings if o.exterior and o.kind in kinds and o.axis == axis
                   and abs(o.coord - coord) < 0.05), key=lambda o: o.s0)


def terrace_place(plan):
    """Where the terrace goes: the garden side with the living room's patio doors (the back if it has them, never
    the street front), centred on them; else the middle of the back wall. -> (facade index into _facades, s0, s1)."""
    fac = _facades(plan)
    best = None
    for i in (1, 2, 3):                                   # back, left, right
        axis, coord, length, _ = fac[i]
        doors = _openings_on(plan.floors[0], axis, coord, ("PATIO",))
        if doors and best is None:
            best = (i, doors[0].s0, doors[-1].s1)
    if best is None:
        W = plan.W
        best = (1, W / 2 - 1.0, W / 2 + 1.0)
    i, a, b = best
    length = fac[i][2]
    w = min(max(b - a + 2.6, 4.0), length - 0.3)
    s0 = min(max((a + b) / 2 - w / 2, 0.15), length - 0.15 - w)
    return i, s0, s0 + w


def _out_box(plan, i, s0, t0, s1, t1, z0, z1):
    """A box given along facade i (s) and out from its outer face (t), in plan coordinates."""
    W, D, te = plan.W, plan.D, plan.t_ext
    if i == 0:
        return (s0, -te / 2 - t1, z0, s1, -te / 2 - t0, z1)
    if i == 1:
        return (s0, D + te / 2 + t0, z0, s1, D + te / 2 + t1, z1)
    if i == 2:
        return (-te / 2 - t1, s0, z0, -te / 2 - t0, s1, z1)
    return (W + te / 2 + t0, s0, z0, W + te / 2 + t1, s1, z1)


def _block(wins, length):
    """One calm block round all a side's openings (never a thin strip), white kept at both ends -> (a, b) or None."""
    if not wins:
        return None
    a, b = wins[0].s0 - WOOD_PAD, max(o.s1 for o in wins) + WOOD_PAD
    grow = max(0.0, max(MIN_WOOD, 0.4 * length) - (b - a)) / 2
    a, b = max(a - grow, WHITE_END), min(b + grow, length - WHITE_END)
    return (a, b) if b - a > 0.8 else None


def _snap(x, ops, length):
    """A material change never cuts a window or door off-centre (user, 2026-11-28: "either outside the window or in
    the middle of the window"): one landing on or near an opening moves to its nearest edge or its middle."""
    if not 0.05 < x < length - 0.05:
        return x
    for o in ops:
        if o.s0 - SNAP < x < o.s1 + SNAP:
            return min((o.s0, (o.s0 + o.s1) / 2, o.s1), key=lambda c: abs(c - x))
    return x


# the four corners: (facade, end) pairs that meet (end 0 = the side's s = 0, end 1 = s = length)
CORNERS = (((0, 0), (2, 0)), ((0, 1), (3, 0)), ((1, 0), (2, 1)), ((1, 1), (3, 1)))


def _join_corners(spans, fac):
    """Black stone on two walls that each stop near their shared corner goes on round it (user, 2026-11-28)."""
    for (fa, ea), (fb, eb) in CORNERS:
        near = []
        for fi, end in ((fa, ea), (fb, eb)):
            length = fac[fi][2]
            cand = [sp for sp in spans[fi] if sp[2] == "stone"
                    and (sp[0] if end == 0 else length - sp[1]) <= CORNER_JOIN]
            near.append(cand)
        if near[0] and near[1]:
            for fi, end, cand in ((fa, ea, near[0]), (fb, eb, near[1])):
                sp = min(cand, key=lambda q: q[0] if end == 0 else -q[1])
                if end == 0:
                    sp[0] = -1.0
                else:
                    sp[1] = fac[fi][2] + 1.0


def accents(s, plan):
    """Facade zones for every floor (first match wins in house._paint_walls), and the wall cuts they need."""
    W, D = plan.W, plan.D
    terrace = terrace_place(plan) if s.house_terrace else None
    gables = set()                          # facade indices under a gable (front/back = 0, 1; sides = 2, 3)
    if s.roof_type == "GABLE":
        along_x = (W >= D) == (s.ridge_dir == "LONG")      # ridge along X: the gables are the side walls
        gables = {2, 3} if along_x else {0, 1}
    fac = _facades(plan)
    for f in plan.floors:
        ground = f.index == 0
        spans = {fi: [] for fi in range(4)}                 # fi -> [[a, b, role]]
        for fi, (axis, coord, length, zone) in enumerate(fac):
            ops = _openings_on(f, axis, coord, ("WINDOW", "PATIO", "DOOR", "ENTRANCE"))
            if ground:
                for o in _openings_on(f, axis, coord, ("ENTRANCE",)):
                    spans[fi].append([max(o.s0 - STONE_REACH, 0.05), min(o.s1 + STONE_REACH, length - 0.05), "stone"])
                if terrace and terrace[0] == fi:
                    spans[fi].append([terrace[1], terrace[2], "stone"])
                if not spans[fi]:                           # black stone at the bottom of every side
                    blk = _block([o for o in ops if o.kind != "ENTRANCE"], length)
                    if blk:
                        spans[fi].append([blk[0], blk[1], "stone"])
            elif fi in gables:
                # gable end: oak over the whole storey (and the gable above it), a white strip at one corner
                if (s.seed + fi) % 2:
                    spans[fi].append([WHITE_STRIP, length + 1.0, "wood"])
                else:
                    spans[fi].append([-1.0, length - WHITE_STRIP, "wood"])
            else:
                blk = _block([o for o in ops if o.kind != "ENTRANCE"], length)
                if blk:
                    spans[fi].append([blk[0], blk[1], "wood"])
            for sp in spans[fi]:
                sp[0], sp[1] = _snap(sp[0], ops, length), _snap(sp[1], ops, length)
        if ground:
            _join_corners(spans, fac)
        zones, cuts = [], []
        for fi, lst in spans.items():
            for a, b, role in lst:
                if b - a > 0.3:
                    zones.append(fac[fi][3](a, b) + (role,))
                    cuts.extend([(fi, a), (fi, b)])
        f.accents = zones + list(f.accents)
        _split_walls(f, plan, cuts)


def _split_walls(f, plan, cuts):
    """Cut the outer wall boxes at the zones' edges: a wall face takes the material of the zone its middle is in
    (house._paint_walls), so without the cuts a long wall piece would go all white or all oak."""
    te = plan.t_ext
    fac = _facades(plan)
    for fi, s in cuts:
        axis, coord, length, _ = fac[fi]
        if not 0.05 < s < length - 0.05:
            continue
        out = []
        for b in f.walls:
            x0, y0, z0, x1, y1, z1 = b
            if axis == "X":
                on = y0 <= coord + te / 2 + 1e-3 and y1 >= coord - te / 2 - 1e-3 and y1 - y0 <= te + 0.02
                if on and x0 + 1e-3 < s < x1 - 1e-3:
                    out += [(x0, y0, z0, s, y1, z1), (s, y0, z0, x1, y1, z1)]
                    continue
            else:
                on = x0 <= coord + te / 2 + 1e-3 and x1 >= coord - te / 2 - 1e-3 and x1 - x0 <= te + 0.02
                if on and y0 + 1e-3 < s < y1 - 1e-3:
                    out += [(x0, y0, z0, x1, s, z1), (x0, s, z0, x1, y1, z1)]
                    continue
            out.append(b)
        f.walls = out


def prepare(s, plan, mats):
    palette(s, mats)
    accents(s, plan)


# --------------------------------------------------------------------------
# Terrace
# --------------------------------------------------------------------------

def build_terrace(s, plan, mats, coll, root, name, center):
    """A covered terrace off the back wall: travertine deck (a step above the sidewalk ring), a flat black roof at
    the upper floor's level on two steel posts and a front beam, oak underneath. Plan coordinates as house.py:
    the ground floor's top at z = 0 (house._onto_ground lifts it all by s.ground_lift afterwards)."""
    from .mesh_utils import _boxes_mesh, _obj, _paint_by_normal

    i, s0, s1 = terrace_place(plan)
    T = TERRACE_DEPTH
    ground = -s.ground_lift - 0.1
    deck = _out_box(plan, i, s0 - 0.3, 0.0, s1 + 0.3, T + 0.3, ground, 0.015)
    _obj(f"{name}_TerraceDeck", _paint_by_normal(_boxes_mesh(f"{name}_TerraceDeck", [deck], center),
                                                   mats["deck"], mats["deck"], mats["deck"]), coll, root)
    top = plan.floors[1].base_z - plan.slab if len(plan.floors) > 1 else plan.ceiling_h
    roof = _out_box(plan, i, s0 - 0.1, 0.0, s1 + 0.1, T + 0.1, top - ROOF_T, top)
    # its top in the house's own roofing (user, 2026-11-28), oak underneath, black edges
    cover = mats["roof_flat"] if s.roof_type in ("NONE", "FLAT", "PARAPET") else mats["roof"]
    _obj(f"{name}_TerraceRoof", _paint_by_normal(_boxes_mesh(f"{name}_TerraceRoof", [roof], center),
                                                   cover, mats["wood"], mats["trim"]), coll, root)
    steel = [_out_box(plan, i, s - POST / 2, T - POST, s + POST / 2, T, 0.015, top - ROOF_T)
             for s in (s0 + POST / 2, s1 - POST / 2)]
    _obj(f"{name}_TerracePosts", _boxes_mesh(f"{name}_TerracePosts", steel, center), coll, root, [mats["trim"]])
