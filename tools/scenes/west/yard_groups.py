"""The West Side yard's groups of old pieces, placed on a yard_plan.Plan (user, 2026-12-06: lots C4..C20 after the
hand-laid C1..C3; "sometimes we can use this single seat couch from the interior winged armchair").

Each group is a few catalog pieces at fixed offsets (local: front to -Y) that the search moves and turns as one: along
a fence (backed onto it) or anywhere open, scored by where such a thing stands in an old yard (the outhouse in a back
corner, the firewood shed on the back fence, the kitchen garden a little off a side fence, the sitting corner by the
cottage, the campfire away from it, the dog house by the gate). Every spot is checked on the plan's grid: nothing on
the drive, the walk to the steps, a gate's swing, the road file's trees and rocks, or another group.
"""
import math
import random

import bpy
from mathutils import Vector

import cottage_lot_kit as ck
from yard_plan import FENCE_GAP, face_rot, rot2

H_PINK, H_BLUE, ROSE, LAV, YEL = "HYDRANGEA_PINK", "HYDRANGEA_BLUE", "ROSE", "LAVENDER", "COREOPSIS"
GER, MARI, PET, TULR, TULY = "GERANIUM", "MARIGOLD", "PETUNIA", "TULIP_RED", "TULIP_YELLOW"
VERANDA_MIX = [[ROSE, GER, H_PINK, GER, ROSE], [GER, ROSE, H_BLUE, ROSE], [H_PINK, GER, ROSE, LAV], [ROSE, PET, GER]]
SMALL_MIX = [[LAV, YEL, GER], [MARI, PET, TULR, TULY], [H_PINK, ROSE, LAV], [YEL, LAV, MARI], [TULR, GER, PET]]


class M:
    """A member of a group: a catalog piece at (dx, dy) turned drot (deg) in the group's frame."""
    def __init__(self, kind, piece, dx=0.0, dy=0.0, drot=0.0, size=0.3, variant=None, interior=False, optional=False,
                 rect=None, beds=None, ghost=False):
        self.ghost = ghost                    # room kept clear (a door's swing), nothing put
        self.kind, self.piece, self.dx, self.dy, self.drot = kind, piece, dx, dy, drot
        self.size, self.variant, self.interior, self.optional = size, variant, interior, optional
        self.beds = beds                      # raised beds: the generator's settings (built, not a catalog piece)
        self.rect = rect or measure(kind, piece, variant, interior)


_dims = {}


def measure(kind, piece, variant=None, interior=False):
    """A piece's footprint at the origin, rotation 0 (local x0, x1, y0, y1): placed once, measured, removed."""
    key = (kind, piece, variant, interior)
    if key not in _dims:
        from cs_environment_elements import props
        from cs_environment_elements import interior as it
        cat = it.CATALOG if interior else props.CATALOG
        item = cat.find(kind, "OLD", piece)
        variant = variant or ck.DEFAULT_VARIANTS.get(piece)
        if variant:
            item = item.pick(variant)
        coll = ck.kit.zone("_measure")
        ob = ck.kit.library.place(item, cat.folder, coll, Vector((0, 0, 0)), 0.0)
        bpy.context.view_layer.update()
        _dims[key] = ck._rect(ob)
        for o in [ob] + list(ob.children_recursive):
            bpy.data.objects.remove(o, do_unlink=True)
    return _dims[key]


def drop_measure():
    c = bpy.data.collections.get(ck.kit.zone("_measure").name)
    if c is not None:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)


def _world(x, y, rot, m):
    dx, dy = rot2(m.dx, m.dy, rot)
    return x + dx, y + dy, rot + m.drot


def _back(members):
    """The group's back (its largest local y): what is put against a fence."""
    ys = []
    for m in members:
        for px in m.rect[:2]:
            for py in m.rect[2:]:
                ys.append(rot2(px, py, m.drot)[1] + m.dy)
    return max(ys)


class Layout:
    def __init__(self, plan, n, rng):
        self.P, self.n, self.rng = plan, n, rng
        self.log = []

    # ------------------------------------------------------------ candidates
    def along(self, members, sides, grow=0.2, step=0.3):
        back = _back(members) + FENCE_GAP + 0.06 + grow
        for e in self.P.edges:
            if e.side not in sides:
                continue
            k = max(int(e.len / step), 1)
            for i in range(k + 1):
                px, py = e.point(i / k)
                yield px + e.n[0] * back, py + e.n[1] * back, e.rot

    def anywhere(self, rots="house", step=0.5):
        for x, y in self.P.open_points(step):
            if rots == "house":
                rs = (0.0, 90.0, 180.0, -90.0)
            else:
                e = min(self.P.edges, key=lambda e: abs((x - e.a[0]) * e.n[0] + (y - e.a[1]) * e.n[1]))
                rs = (e.rot, e.rot + 180.0)
            for r in rs:
                yield x, y, r

    def noise(self, k=1.0):
        return self.rng.uniform(-k, k)

    def gate_dist(self, x, y):
        m = self.P.main
        return math.dist((x, y), m.mid) if m else 20.0

    # ------------------------------------------------------------ search and place
    def place(self, zone, members, cands, score, grow=0.15, tries=12):
        """The best-scoring spot where the group's needed members fit (its optional ones, as many as fit)."""
        P = self.P
        need = [m for m in members if not m.optional]
        opt = [m for m in members if m.optional]
        scored = sorted(((score(x, y, r), (x, y, r)) for x, y, r in cands), key=lambda s: -s[0])
        found = []
        for s, c in scored:
            if all(P.fits(*_world(*c, m), m.rect, grow) for m in need):
                fit_opt = [m for m in opt if P.fits(*_world(*c, m), m.rect, grow)]
                found.append((s + 0.5 * len(fit_opt), c, fit_opt))
                if len(found) >= tries:
                    break
        if not found:
            self.log.append("%s %s: no room" % (zone, members[0].piece))
            return None
        _s, (x, y, r), fit_opt = max(found, key=lambda f: f[0])
        put = [(m, _world(x, y, r, m)) for m in need + fit_opt]
        for m, (wx, wy, wr) in put:
            self._put(zone, m, wx, wy, wr)
        for m, (wx, wy, wr) in put:
            P.take(wx, wy, wr, m.rect, grow, label=m.piece, kind="ghost" if m.ghost else "item")
        P.anchors[zone] = (x, y)
        return x, y, r

    def _put(self, zone, m, x, y, r):
        if m.ghost:
            return
        if m.beds is not None:
            b = m.beds
            ck.beds(zone, x, y, r, size=(m.rect[1], m.rect[3]), **b)
        elif m.interior:
            ck.interior(zone, m.kind, m.piece, x, y, r, size=m.size)
        else:
            ck.put(zone, m.kind, m.piece, x, y, r, size=m.size, variant=m.variant)

    # ------------------------------------------------------------ the groups
    def mailbox(self, style):
        P = self.P
        op = P.main
        if op is None:
            e = min((e for e in P.edges if e.side == "front"), key=lambda e: -e.len, default=P.edges[0])
            px, py = e.point(0.5)
            x, y, r = px - e.n[0] * 0.75, py - e.n[1] * 0.75, face_rot(-e.n[0], -e.n[1])
        else:
            best = None
            for s in (1, -1):
                off = op.width / 2 + 0.75
                x = op.mid[0] + op.d[0] * s * off - op.n[0] * 0.75
                y = op.mid[1] + op.d[1] * s * off - op.n[1] * 0.75
                clear = min([math.dist((x, y), (nx, ny)) for _n, nx, ny, _r, _c in P.near] + [9.0])
                if best is None or clear > best[0]:
                    best = (clear, x, y)
            _c, x, y = best
            r = face_rot(-op.n[0], -op.n[1])
        ck.mailbox("Gate", style, "C%d" % self.n, x, y, r)
        P.items.append(("mailbox", "mail", [(x - 0.2, y - 0.2), (x + 0.2, y - 0.2), (x + 0.2, y + 0.2), (x - 0.2, y + 0.2)]))

    def outhouse(self):
        mem = [M("GARDEN", "outhouse", size=0.7)]
        verts = self.P.poly

        def score(x, y, r):
            corner = min(math.dist((x, y), v) for v in verts)
            s = -0.6 * corner + 0.15 * self.P.house_dist(x, y) + self.noise(0.8)
            s += {"back": 2.5, "left": 0.8, "right": 0.8}.get(self.P.region(x, y), -3)
            return s - (6 if self.gate_dist(x, y) < 6 else 0)
        return self.place("Back", mem, self.along(mem, ("back", "left", "right"), 0.3), score, grow=0.3)

    def woodshed(self):
        mem = [M("YARD", "woodshed_old", size=1.2),
               M("SACKS", "burn_barrel", -2.05, 0.05, 0, optional=True),
               M("SACKS", "drum_rust", 2.0, 0.1, 0, optional=True),
               M("GARDEN", "garden_shovel", 1.85, -0.75, 30, size=0.1, optional=True),
               M("GARDEN", "garden_fork", 2.25, -0.8, -20, size=0.1, optional=True),
               M("SACKS", "sack_pile", 3.0, 0.1, 0, size=0.5, optional=True)]

        def score(x, y, r):
            s = {"back": 3.0, "left": 1.0, "right": 1.0}.get(self.P.region(x, y), -3)
            return s - 0.15 * self.P.house_dist(x, y) + self.noise(0.6)
        return self.place("Back", mem, self.along(mem, ("back", "left", "right")), score, grow=0.2)

    def vegetables(self, rows, cols, length):
        W, gc, gr = 0.9, 0.8, 0.9
        w = cols * length + (cols - 1) * gc
        d = rows * W + (rows - 1) * gr
        beds = dict(bed_length=length, bed_width=W, bed_height=0.3, bed_rows=rows, bed_cols=cols, bed_gap_cols=gc,
                    bed_gap_rows=gr, bed_stones=False, crop="MIXED", bed_wood="OLD", seed=self.n * 7)
        mem = [M("PLANTATION", "raised_beds", rect=(-w / 2, w / 2, -d / 2, d / 2), beds=beds),
               M("SACKS", "drum_rust", w / 2 + 0.55, d / 2 - 0.3, 0, optional=True),
               M("GARDEN", "watering_can", w / 2 + 0.55, d / 2 - 1.0, 200, size=0.2, optional=True),
               M("SACKS", "sack_standing", -w / 2 - 0.5, 0.0, 15, optional=True)]

        def score(x, y, r):
            P = self.P
            s = -0.8 * abs(P.fence_dist(x, y) - (d / 2 + 1.2)) - 0.15 * abs(P.house_dist(x, y) - 5)
            s += {"back": 1.5, "left": 1.2, "right": 1.2, "front": -2}.get(P.region(x, y), -3)
            return s + self.noise(0.8)
        return self.place("Veg", mem, self.anywhere("house"), score, grow=0.4)

    def washing(self):
        line = M("YARD", "clothesline_laundry", size=0.5)
        mem = [line, M("YARD", "laundry_basket", line.rect[0] - 0.45, line.rect[2] - 0.1, 25, optional=True),
               M("YARD", "wash_tub", line.rect[1] + 0.55, line.rect[2] - 0.1, -10, size=0.4, optional=True)]

        def score(x, y, r):
            P = self.P
            s = -0.5 * abs(P.fence_dist(x, y) - 2.0) - 0.2 * abs(P.house_dist(x, y) - 5)
            s += {"back": 1.5, "left": 1.0, "right": 1.0, "front": -1.0}.get(P.region(x, y), -3)
            return s + self.noise(0.8)
        return self.place("Washing", mem, self.anywhere("fence"), score, grow=0.25)

    def campfire(self, style):
        mem = [M("GARDEN", "campfire", size=0.6, variant=style),
               M("GARDEN", "log_bench", -0.2, 1.75, 0, size=0.6),
               M("GARDEN", "stump_seat", -1.25, -0.7, 0, size=0.2, optional=True),
               M("GARDEN", "stump_seat", -0.3, -1.55, 40, size=0.2, optional=True),
               M("GARDEN", "stump_seat", 1.4, -1.0, 75, size=0.2, optional=True)]
        shed = self.P.anchors.get("Back")

        def score(x, y, r):
            P = self.P
            dh = P.house_dist(x, y)
            s = -1.5 * max(0, 4.5 - dh) - 0.1 * dh
            s += {"back": 1.5, "left": 1.2, "right": 1.2, "front": -3}.get(P.region(x, y), -3)
            if shed and math.dist((x, y), shed) < 3.5:
                s -= 2
            return s + self.noise(1.0)
        return self.place("Fire", mem, self.anywhere("house"), score, grow=0.3)

    def sitting(self, armchair=False):
        mem = [M("YARD", "yard_table_old", size=0.5),
               M("YARD", "yard_bench_old", 0, 0.95, 0, size=0.6),
               M("YARD", "yard_bench_old", 0, -0.95, 180, size=0.6, optional=True)]
        if armchair:
            mem.append(M("SOFA", "old_armchair", 1.5, 0.0, -90, size=0.45, interior=True))
        else:
            mem.append(M("YARD", "yard_stool_old", 1.25, 0.05, 10, size=0.2, optional=True))

        def score(x, y, r):
            P = self.P
            s = -0.6 * abs(P.house_dist(x, y) - 2.2)
            s += {"back": 1.2, "left": 1.0, "right": 1.0, "front": 0.2}.get(P.region(x, y), -3)
            fire = P.anchors.get("Fire")
            if fire and math.dist((x, y), fire) < 4.0:                  # its own corner, not the campfire's
                s -= 3 + 4.0 - math.dist((x, y), fire)
            return s + self.noise(0.8)
        return self.place("Sit", mem, self.anywhere("house"), score, grow=0.2)

    def porch_armchair(self):
        """The old armchair alone by the cottage's back or side wall, looking out, a crate beside it as a table."""
        w = self.P.walls
        mem = [M("SOFA", "old_armchair", size=0.45, interior=True),
               M("GARDEN", "wooden_crate", 0.95, 0.05, 8, optional=True)]
        cands = []
        for k in range(9):
            t = -0.8 + 1.6 * k / 8
            cx, cy = (w[0] + w[1]) / 2, (w[2] + w[3]) / 2
            hx, hy = (w[1] - w[0]) / 2, (w[3] - w[2]) / 2
            cands += [(cx + t * hx, w[3] + 1.05, 180.0), (w[1] + 1.05, cy + t * hy, 90.0), (w[0] - 1.05, cy + t * hy, -90.0)]
        return self.place("Sit", mem, cands, lambda x, y, r: self.noise(1.0), grow=0.1)

    def dog_house(self):
        op = self.P.main
        if op is None:
            return None
        aim = (op.mid[0] + op.n[0] * 2.5, op.mid[1] + op.n[1] * 2.5)
        mem = [M("GARDEN", "dog_house_old", size=0.55)]

        def cands():
            for x, y in self.P.open_points(0.3):
                if 1.2 < self.gate_dist(x, y) < 6.0:
                    yield x, y, face_rot(aim[0] - x, aim[1] - y)
        return self.place("Gate", mem, cands(), lambda x, y, r: -abs(self.gate_dist(x, y) - 3.0) + self.noise(0.5),
                          grow=0.2)

    def trash_can(self):
        mem = [M("BINS", "trash_can_galv", size=0.4)]
        return self.place("Gate", mem, self.anywhere("house", 0.3),
                          lambda x, y, r: -1.5 * abs(self.gate_dist(x, y) - 1.8) - 0.8 * self.P.fence_dist(x, y)
                          + self.noise(0.3), grow=0.15)

    def pallets(self):
        mem = [M("PALLETS", "pallets_leaning", size=0.6),
               M("PALLETS", "tyre_stack", 1.65, -0.25, 0, size=0.35, optional=True),
               M("PALLETS", "tyre", 2.55, -0.35, 0, size=0.35, optional=True)]

        def score(x, y, r):
            s = {"back": 1.0, "left": 1.0, "right": 1.0}.get(self.P.region(x, y), -2)
            return s - (3 if self.gate_dist(x, y) < 4 else 0) + self.noise(1.0)
        return self.place("Back", mem, self.along(mem, ("back", "left", "right")), score, grow=0.2)

    def rain_barrel(self):
        w = self.P.walls
        mem = [M("SACKS", "drum_blue"), M("GARDEN", "watering_can", 0.05, -0.7, 120, size=0.2, optional=True)]
        cands = [(w[1] + 0.7, w[3] - 0.3, 0.0), (w[0] - 0.7, w[3] - 0.3, 0.0), (w[1] - 0.35, w[3] + 0.7, 180.0),
                 (w[0] + 0.35, w[3] + 0.7, 180.0)]                       # the back corners first, then along the walls
        cands += [(w[0] + (w[1] - w[0]) * t, w[3] + 0.7, 180.0) for t in (0.2, 0.35, 0.65, 0.8)]
        cands += [(x, w[2] + (w[3] - w[2]) * t, 0.0) for x in (w[1] + 0.7, w[0] - 0.7) for t in (0.3, 0.5, 0.7)]
        return self.place("House", mem, cands, lambda x, y, r: (2 if cands.index((x, y, r)) < 4 else 0)
                          + self.noise(1.0), grow=0.1)

    def hose(self):
        w = self.P.walls
        mem = [M("GARDEN", "garden_hose")]
        ts = (0.15, 0.3, 0.45, 0.6, 0.75, 0.9)
        cands = [(w[1] + 0.65, w[2] + (w[3] - w[2]) * t, 90.0) for t in ts]
        cands += [(w[0] - 0.65, w[2] + (w[3] - w[2]) * t, -90.0) for t in ts]
        cands += [(w[0] + (w[1] - w[0]) * t, w[3] + 0.65, 180.0) for t in ts]
        return self.place("House", mem, cands, lambda x, y, r: self.noise(1.0), grow=0.1)

    def painted_tyres(self):
        mem = [M("PALLETS", "tyre_row_buried", size=1.4, variant="COLOURS")]

        def score(x, y, r):
            return {"front": 1.5}.get(self.P.region(x, y), 0) - 0.2 * self.gate_dist(x, y) + self.noise(0.5)
        return self.place("Front", mem, self.along(mem, ("front", "left", "right"), 0.1), score, grow=0.1)

    def barrow(self):
        mem = [M("GARDEN", "wheelbarrow", size=0.6), M("RUBBLE", "gravel_pile_small", 1.45, 0.25, 20, size=0.8,
                                                         optional=True)]
        shed = self.P.anchors.get("Back")

        def score(x, y, r):
            d = math.dist((x, y), shed) if shed else self.gate_dist(x, y)
            return -0.4 * abs(d - 3.0) + self.noise(1.0)
        return self.place("Back", mem, self.anywhere("house"), score, grow=0.2)

    def garage(self, variant):
        """The old plank garage (user, 2026-12-06: "we have some empty spaces we can fill it with these small
        garage"): backed onto a fence where 3 x 4 m and its doors' swing fit, facing the drive if it can."""
        g = M("GARDEN", "garage_old", size=1.6, variant=variant)
        x0, x1, y0, _y1 = g.rect
        mem = [g, M(None, "doors' swing", rect=(-1.35, 1.35, y0 - 0.7, y0), ghost=True)]   # (y0: the apron's edge)
        gate = self.P.main.mid if self.P.main else None

        def score(x, y, r):
            s = self.noise(1.0) - 0.15 * abs(self.P.house_dist(x, y) - 4)
            if gate:
                fx, fy = math.sin(math.radians(r)), -math.cos(math.radians(r))
                d = math.dist((x, y), gate)
                s += 1.5 * ((gate[0] - x) * fx + (gate[1] - y) * fy) / max(d, 0.1) - 0.15 * abs(d - 7)
            return s
        return self.place("Garage", mem, self.along(mem, ("back", "left", "right", "front")), score, grow=0.25)

    def crates(self):
        mem = [M("GARDEN", "wooden_crate", 0, 0, 8), M("GARDEN", "wooden_crate", 0.05, 0.68, -6, optional=True)]
        return self.place("House", mem, self.anywhere("house", 0.3),
                          lambda x, y, r: -abs(self.P.house_dist(x, y) - 0.6) + self.noise(0.4), grow=0.1)
