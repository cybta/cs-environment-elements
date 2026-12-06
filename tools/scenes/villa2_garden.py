"""Villa 2's garden after the user's picture (2026-12-01, Desktop/ref/villa2.jpeg): planting beds with stone edges, filled
with the Flowers generator's plants (each bed in chunks with LODs, planted()), gravel areas, arches, hedges, orchard, boulders, more lights.
Called by east_villa2_lot.py; everything else on the lot stays as it was. Positions were read off the picture, whose
pool and house land on the real ones (villa space: see east_villa2_lot.py).
"""
import math

import bpy
from mathutils import Matrix, Vector

import villa2_lot_kit as kit
from villa2_lot_kit import hedge_line, place, tree
from cs_environment_elements.nature.flower_bed import patch_mesh, scatter, smooth     # after the kit: it sets the path

H_BLUE, H_WHITE, H_PINK, ROSE, LAV, YEL = ("HYDRANGEA_BLUE", "HYDRANGEA_WHITE", "HYDRANGEA_PINK", "ROSE", "LAVENDER", "COREOPSIS")
TULR, TULY, PET, HIB = "TULIP_RED", "TULIP_YELLOW", "PETUNIA", "HIBISCUS"
MULCH = 0.06                  # the soil's top over the ground
counts = {"plants": 0, "tris": 0, "beds": 0}


def ground_patch(z, name, ring, mat, top, edge_mat="C_villa_stone", width=0.09, rise=0.05):
    me = patch_mesh(name, ring, mat, top, kit.GROUND, edge_mat, width, rise)
    ob = bpy.data.objects.new(name, me)
    ob["roomgen_prop_part"] = True
    kit.zone(z).objects.link(ob)
    return ob


# --------------------------------------------------------------------------
# Planting
# --------------------------------------------------------------------------

CHUNK = 7.0                   # m: a long bed's flowers in pieces of about this, each with its own LODs and culling


def chunks(plants):
    """The plants in groups no longer than CHUNK: cut across the longer side, again and again."""
    xs, ys = [p[1] for p in plants], [p[2] for p in plants]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    if max(w, h) <= CHUNK or len(plants) < 8:
        return [plants]
    k = 1 if w >= h else 2
    mid = (min(p[k] for p in plants) + max(p[k] for p in plants)) / 2
    halves = [[p for p in plants if p[k] < mid], [p for p in plants if p[k] >= mid]]
    return [c for half in halves if half for c in chunks(half)]


def planted(z, name, plants, base, matrix=None):
    """[(kind, x, y, turn, scale, seed)] standing `base` over the ground: per chunk an empty <name>-<n> (in its middle)
    with <name>-<n>_Near and _LOD1.._LOD3 (the poster). matrix: where a hand-moved bed stands."""
    if not plants:                                       # a bed the trees / rocks left no room in
        return
    from cs_environment_elements.buildings import lod
    from cs_environment_elements.nature import flower_plants as fp, flowers
    M = matrix or Matrix()
    for c, group in enumerate(chunks(plants)):
        cx = (min(p[1] for p in group) + max(p[1] for p in group)) / 2
        cy = (min(p[2] for p in group) + max(p[2] for p in group)) / 2
        local = [(k, x - cx, y - cy, t, s, seed) for k, x, y, t, s, seed in group]
        root = bpy.data.objects.new("%s-%d" % (name, c + 1), None)
        root.empty_display_size = .2
        root["roomgen_prop_part"] = True
        root.matrix_world = M @ Matrix.Translation((cx, cy, kit.GROUND + base))
        kit.zone(z).objects.link(root)
        thin = local[::2] if len(local) >= flowers.THIN_FROM else local
        for level in range(4):
            poster = level == fp.POSTER
            P = flowers.parts(thin if poster else local, level, 1.15 if poster and thin is not local else 1.0)
            me = P.mesh("%s_%s" % (root.name, "LOD%d" % level if level else "Near"))
            for m in flowers.materials():
                me.materials.append(m)
            me.polygons.foreach_set("material_index", P.mats)
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            lod._drop_unused_materials(me)
            me.normals_split_custom_set([tuple(n) for f in P.nors for n in f])
            ob = bpy.data.objects.new(me.name, me)
            ob.parent = root
            ob["roomgen_prop_part"] = True
            ob["lod"] = level
            kit.zone(z).objects.link(ob)
            ob.hide_viewport = ob.hide_render = level > 0
            counts["lod%d" % level] = counts.get("lod%d" % level, 0) + sum(len(f) - 2 for f in P.faces)
        counts["chunks"] = counts.get("chunks", 0) + 1
    counts["plants"] += len(plants)
    counts["tris"] = counts["lod0"]


ONLY = None                   # a set of bed names: bed() makes only those (villa_touchups_b rebuilds the long ones)


def elongation(P):
    """Long side over short side of a polygon (its principal axes)."""
    c = sum(P, Vector((0, 0))) / len(P)
    sxx = sum((p.x - c.x) ** 2 for p in P)
    syy = sum((p.y - c.y) ** 2 for p in P)
    sxy = sum((p.x - c.x) * (p.y - c.y) for p in P)
    m, d = (sxx + syy) / 2, math.hypot((sxx - syy) / 2, sxy)
    return math.sqrt((m + d) / max(m - d, 1e-6))


def cap_ends(pts):
    """A long bed's short end edges (shorter than 0.77 x both neighbours) get an extra vertex pushed out a little, so the
    smoothing makes a blunt end as wide as the bed instead of a point (user, 2026-12-02: equal edges on all ends)."""
    P = [Vector(p) for p in pts]
    k = len(P)
    if k < 6 or elongation(P) < 2.2:
        return pts
    c = sum(P, Vector((0, 0))) / k
    L = [(P[(i + 1) % k] - P[i]).length for i in range(k)]
    out = []
    for i in range(k):
        out.append(P[i])
        if L[i] < 0.77 * min(L[i - 1], L[(i + 1) % k]):
            m = (P[i] + P[(i + 1) % k]) / 2
            out.append(m + (m - c).normalized() * 0.3 * L[i])
    return out


def bed(name, pts, mix, seed, avoid=(), n=5, z="Beds", **kw):
    if ONLY is not None and name not in ONLY:
        return
    if n > 1:
        pts = cap_ends(pts)
    ring = smooth(pts, n) if n > 1 else [Vector(p) for p in pts]
    counts["beds"] += 1
    ground_patch(z, "bed-" + name, ring, "C_bed_soil", MULCH)
    plants = scatter(ring, mix, seed, avoid, **kw)
    planted(z, "flowers-bed-" + name, plants, MULCH)
    print("   bed %-18s %3d plants" % (name, len(plants)))


TREES = [(-17.2, -6.2, .6), (10.2, -9.0, .5), (-19.4, 22.5, .7), (-.8, 20.9, .45), (12.4, 12.4, .5), (11.6, 7.0, .4)]
BOULDERS = [(-.2, 18.5, .75, 2), (-1.0, 18.2, .5, 5), (-21.15, 5.6, .6, 3), (-24.4, 24.2, .8, 7), (-24.2, 23.3, .5, 8), (-24.6, 20.0, .6, 9),
            (8.2, 12.1, .65, 4), (11.9, 22.5, .55, 6), (-3.8, 31.0, .7, 11), (-3.0, 30.6, .5, 12)]


TRELLIS = [(15.8, 24.2), (16.0, 27.6), (15.5, 19.6)]          # on the right fence's bed


def beds():
    from cs_environment_elements.props import plantation_mats      # noqa: F401   (registers C_bed_soil)
    stones = [(x, y, s * .5) for x, y, s, _k in BOULDERS]
    avoid = TREES + stones
    bed("left", [(-21.1, -1.6), (-21.6, 3.5), (-22.2, 9), (-22.75, 14.2), (-22.9, 16.4), (-20.2, 17.9), (-16.6, 18.6), (-13.6, 18.4), (-13.7, 17.3),
                 (-16.4, 16.5), (-18.8, 14.9), (-20.4, 12.2), (-20.7, 8.4), (-20.4, 4.2), (-19.4, .8), (-19.7, -1.6)],
        [ROSE, H_WHITE, LAV, H_PINK, YEL, ROSE, LAV], 11, avoid)
    bed("island", [(-6.1, 18.9), (-5.7, 21.4), (-3.2, 22.6), (-.3, 22.5), (1.3, 20.8), (1.3, 18.6), (-.5, 17.3), (-3.0, 17.4), (-5.1, 17.2)],
        [LAV, H_BLUE, YEL, ROSE, H_WHITE, LAV], 12, avoid)
    bed("lavender", [(-13.2, 23.7), (-12.4, 25.2), (-9.2, 25.8), (-6.2, 25.9), (-3.7, 25.6), (-3.5, 24.2), (-6.0, 23.8), (-9.2, 23.6), (-11.4, 23.5)],
        [LAV, LAV, YEL, LAV, ROSE, LAV, H_PINK], 13, avoid)
    bed("firepit-back", [(5.3, 22.0), (5.2, 23.2), (8.0, 23.6), (11.0, 23.55), (12.2, 22.9), (12.1, 21.9), (8.6, 21.85)],
        [H_PINK, LAV, YEL, ROSE], 14, avoid)
    bed("firepit-side", [(4.6, 16.8), (4.25, 19.0), (4.6, 21.2), (5.65, 21.2), (5.65, 16.8)], [YEL, LAV, ROSE], 15, avoid)
    bed("maple", [(5.4, 12.8), (6.2, 13.9), (9.0, 14.3), (11.6, 14.4), (14.4, 13.9), (14.7, 11.6), (13.6, 10.4), (10.6, 10.2), (8.2, 10.1), (6.2, 11.0)],
        [H_WHITE, LAV, ROSE, YEL, LAV, H_PINK], 16, avoid)
    bed("right-front", [(11.7, -7.1), (12.6, -7.1), (13.1, -1), (13.55, 4.5), (13.95, 8.4), (12.9, 8.7), (12.35, 5.4), (12.15, 1.5), (12.15, -2.5), (12.0, -5)],
        [LAV, YEL, ROSE, LAV, H_PINK], 17, avoid)
    bed("right-back", [(15.2, 15.6), (15.65, 15.6), (16.1, 22), (16.5, 27), (16.75, 31.4), (15.5, 31.4), (15.1, 26), (15.05, 21)],
        [ROSE, H_PINK, ROSE, LAV], 18, avoid + [(x, y + d, .16) for x, y in TRELLIS for d in (-.6, -.2, .2, .6)])
    bed("left-back", [(-24.3, 17.6), (-25.2, 22), (-25.7, 27), (-26.1, 31.2), (-24.9, 31.0), (-24.0, 27), (-23.5, 22), (-23.2, 18.0)],
        [YEL, LAV, ROSE, YEL, H_WHITE], 19, avoid)
    bed("orchard", [(-5.4, 30.4), (-4.6, 31.7), (-2.4, 31.8), (-1.2, 30.6), (-2.2, 29.4), (-4.4, 29.4)], [YEL, ROSE, LAV], 20, avoid)
    # along the street, behind the hedges
    bed("street-right", [(1.85, -11.33), (7.4, -11.5), (12.3, -11.72), (12.4, -10.9), (9.4, -10.72), (7.2, -10.76), (4, -10.72), (1.85, -10.72)],
        [LAV, YEL, LAV, TULR, TULY], 21, avoid, n=2)
    bed("street-middle", [(-4.5, -11.08), (-1.45, -11.2), (-1.45, -9.9), (-4.5, -9.9)], [H_WHITE, LAV, TULY], 22, avoid, n=1)
    bed("street-left", [(-20.0, -12.3), (-16.6, -11.95), (-13.5, -11.55), (-13.6, -10.5), (-16.6, -10.4), (-19.6, -10.8)],
        [LAV, ROSE, LAV, TULR], 23, avoid, n=2)
    bed("bins", [(-14.6, -8.9), (-13.3, -8.9), (-13.3, -7.2), (-14.6, -7.2)], [H_WHITE, PET], 24, avoid, n=2)
    # by the house: petunias and hibiscus beside the patio's path and the side door
    bed("terrace", [(3.4, 9.3), (4.9, 9.3), (4.9, 10.3), (3.4, 10.3)], [HIB, PET, PET], 25, (), n=1)
    bed("terrace-left", [(.6, 9.3), (1.85, 9.3), (1.85, 10.3), (.6, 10.3)], [HIB, PET, PET], 26, (), n=1)
    if ONLY is None:
        front_beds()


def front_beds():
    """Blue hydrangeas and petunias between the shrubs of the villa's own beds."""
    shrubs = []
    for o in bpy.data.objects:
        if o.name in (kit.VILLA + "_Shrubs", kit.VILLA + "_ShrubsLight", kit.VILLA + "_Bollards", kit.VILLA + "_ShrubPots"):
            shrubs += [(v.co.x, v.co.y, .06) for v in o.data.vertices]
    for k, (a, b) in enumerate(((-4.6, -1.05), (1.4, 4.9))):
        ring = [Vector(p) for p in ((a, -8.22), (b, -8.22), (b, -6.48), (a, -6.48))]
        plants = scatter(ring, [H_BLUE, H_BLUE, PET], 31 + k, shrubs, spread=.9, scale=.9)
        planted("Beds", "flowers-bed-front-%d" % (k + 1), plants, .05)
        print("   front bed %d: %d plants" % (k + 1, len(plants)))


# --------------------------------------------------------------------------
# The rest of the picture
# --------------------------------------------------------------------------

def gravel():
    """Farm soil since 2026-12-06 (user: like the plantations'), names kept (villa_lot_garden.SOIL)."""
    ground_patch("Beds", "gravel-kitchen-garden", [Vector(p) for p in ((1.45, 25.55), (8.35, 25.55), (8.35, 31.3), (1.45, 31.3))],
                 "C_bed_soil", .012, rise=.03)
    ring = [Vector((-21.6 + 2.0 * math.cos(a), 28.5 + 2.0 * math.sin(a))) for a in (k * math.tau / 28 for k in range(28))]
    ground_patch("Beds", "gravel-arbor", ring, "C_bed_soil", .012, rise=.03)


def arches():
    z = "Arches"
    arch = place(z, "GARDEN", "rose_arch", -2.2, 26.3, 0)
    for o in arch.children_recursive:
        if "Gate" in o.name:
            o.rotation_euler.z = math.radians(96)                  # stands open
    place(z, "GARDEN", "wisteria_arbor", -21.9, 28.8, 48, kit.GROUND + .012)
    place(z, "YARD", "bench_modern", -22.02, 28.91, 48, kit.GROUND + .012)
    for x, y, rot in ((3.2, 31.85, 0), (6.6, 31.75, 0), (14.0, 31.75, 0), *((x, y, -86) for x, y in TRELLIS)):
        place(z, "GARDEN", "rose_trellis", x, y, rot)


def hedges():
    z = "Hedges"
    # inside the back fence (y 34.5 at the left end, 33.2 at the right), then the curve round the kitchen garden
    back = lambda x: 33.72 - (x + 26) * 1.3 / 44.2
    xs = (-25.6, -15.2, -4.8, 5.6, 16.0)
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        hedge_line(z, (a, back(a)), (b - .05, back(b)), width=.6, height=1.5, cards=.22, top=1.6, seed=40 + k)
    curve = [(1.15, 32.1), (.65, 31.0), (.42, 29.7), (.42, 28.3), (.62, 27.0), (.95, 26.1)]
    for k, (a, b) in enumerate(zip(curve, curve[1:])):
        d = (Vector(b) - Vector(a)).normalized() * .06
        hedge_line(z, Vector(a) - d, Vector(b) + d, width=.5, height=1.25, cards=.25, top=1.8, ends=False, seed=50 + k)


def rocks():
    """The exporter leaves rock- out (stood in Godot, as the trees): the spots."""
    from cs_environment_elements.nature import rocks as R
    kit._into("Rocks (placed in Godot)")
    s = kit.ctx.scene.treegen_rock
    base = dict(rock_type="BOULDER", elongation=1.3, flatness=s.flatness, roughness=s.roughness, facets=s.facets, strata=s.strata,
                surface=s.surface, moss=s.moss, detail=2)
    for x, y, size, seed in BOULDERS:
        R.create_rock(kit.ctx, dict(base, size=size, seed=seed), Vector((x, y, kit.GROUND + MULCH * .5)))


def lights():
    for x, y, r in ((-18.9, 2.2, -90), (-19.7, 6.4, -90), (-19.7, 10.6, -90), (-17.6, 15.3, 0), (-14.2, 16.6, 0),              # the left bed
                    (-6.7, 17.2, 90), (-3.6, 16.75, 180), (1.75, 22.6, 90), (-1.3, 24.0, 0),                                # island, arch
                    (-3.4, 27.9, 0), (-8.2, 27.9, 0), (-13.0, 27.5, 0), (-17.4, 28.2, 0), (-19.8, 26.6, 90),                  # the curved path
                    (4.0, 24.0, 180), (11.9, 24.0, 180), (5.0, 11.6, 90), (9.0, 9.7, 180), (11.6, -1.0, -90),
                    (-1.35, -9.5, 90), (-12.9, -6.6, -90), (-21.6, 18.5, 90)):
        place("Lights", "YARD", "garden_light", x, y, r)


def extras():
    """New props of these days: the dog house on the right lawn, the spring rider by the sandbox."""
    place("Kids", "GARDEN", "dog_house", -15.8, -6.4, 90)          # under the maple, bottom left
    place("Kids", "PLAYGROUND", "new_spring_rider", 8.5, -0.5, 0)


def trees():
    """Left out of the game export (the user stands trees in Godot): here for the picture and the spots."""
    z = "Trees (placed in Godot)"
    tree(z, "MAPLE", -17.2, -6.2, 8.5, 6.5, 3)
    tree(z, "MAPLE_RED", 10.2, -9.0, 5.6, 4.0, 7)
    tree(z, "OAK", -19.4, 22.5, 9.0, 8.0, 5)
    tree(z, "MAPLE_AUTUMN", 12.4, 12.4, 6.8, 4.8, 4)
    tree(z, "MAPLE_RED", -.8, 20.9, 4.8, 3.6, 8)                     # the picture's pink one
    tree(z, "MAPLE", 11.6, 7.0, 4.6, 3.4, 9)                         # the picture's white one
    for k, (x, y) in enumerate(((-21.4, 31.6), (-16.6, 30.9), (-12.4, 31.0), (-7.6, 30.6))):      # the orchard
        tree(z, "MAPLE", x, y, 4.2 + .3 * (k % 2), 3.2, 12 + k)


def build():
    for fn in (gravel, beds, arches, hedges, rocks, lights, extras, trees):
        print("garden:", fn.__name__)
        fn()
    print("GARDEN %(beds)d beds, %(plants)d plants, %(tris)d flower triangles" % counts)
