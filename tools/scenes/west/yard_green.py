"""A West Side yard's flowers and trees, on a yard_plan.Plan after yard_groups has placed the pieces (user,
2026-12-06: lots C4..C20, like C1's garden): flower beds by the veranda either side of the steps, along a cottage
wall and along a fence; a big tree (never over the campfire or the roof), two fruit trees by the kitchen garden, a
bush or two by the fence ("Trees (placed in Godot)", as on C1..C3).
"""
import math

import cottage_lot_kit as ck
from yard_plan import FENCE_GAP, rot2
from yard_groups import SMALL_MIX, VERANDA_MIX


class Green:
    def __init__(self, plan, n, rng):
        self.P, self.n, self.rng = plan, n, rng
        self.seed = n * 100

    def _bed(self, name, pts, mix, take=True):
        self.seed += 1
        ck.flower_bed("Flowers", name, pts, mix, self.seed, n=1, spread=1.0)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        if take:
            self.P.take(cx, cy, 0.0, (min(xs) - cx, max(xs) - cx, min(ys) - cy, max(ys) - cy), 0.1, name, "flowers")

    def veranda(self):
        P = self.P
        d, s = P.veranda, P.steps
        y0, y1 = d[2] - 0.85, d[2] - 0.1
        spans = [(d[0] + 0.1, s[0] - 0.3), (s[1] + 0.3, d[1] - 0.1)] if s else [(d[0] + 0.1, d[1] - 0.1)]
        mix = self.rng.choice(VERANDA_MIX)
        for k, (a, b) in enumerate(spans):
            near_steps = k == 1 or not s            # trimmed from the steps' side till the walk is clear
            while b - a >= 1.0:
                if all(P.clear_of_bands(x, y) for x in (a, (a + b) / 2, b) for y in (y0, y1)):
                    self._bed("veranda-%d" % k, [(a, y0), (b, y0), (b, y1), (a, y1)],
                              mix if b - a > 2 else self.rng.choice(SMALL_MIX))
                    break
                if near_steps:
                    a += 0.25
                else:
                    b -= 0.25

    def wall(self):
        """One bed along a cottage side wall, if that side is free."""
        P = self.P
        w = P.walls
        L = min(3.0, (w[3] - w[2]) - 0.8)
        sides = [(w[1] + 0.45, w[1] + 1.15), (w[0] - 1.15, w[0] - 0.45)]
        self.rng.shuffle(sides)
        for a, b in sides:
            ya, yb = w[2] + 0.3, w[2] + 0.3 + L
            cx, cy = (a + b) / 2, (ya + yb) / 2
            if P.fits(cx, cy, 0.0, (a - cx, b - cx, ya - cy, yb - cy), 0.05):
                self._bed("wall", [(a, ya), (b, ya), (b, yb), (a, yb)], self.rng.choice(SMALL_MIX))
                return

    def fence(self):
        """A bed along a fence, toward the way in."""
        P = self.P
        rect = (-1.6, 1.6, -0.35, 0.35)
        best = None
        for e in P.edges:
            if e.side == "back":
                continue
            k = max(int(e.len / 0.3), 1)
            for i in range(k + 1):
                px, py = e.point(i / k)
                off = 0.35 + FENCE_GAP + 0.06
                x, y = px + e.n[0] * off, py + e.n[1] * off
                if not P.fits(x, y, e.rot, rect, 0.1):
                    continue
                g = math.dist((x, y), P.main.mid) if P.main else 5.0
                s = -0.3 * abs(g - 4.0) + (1.0 if e.side == "front" else 0) + self.rng.uniform(-1, 1)
                if best is None or s > best[0]:
                    best = (s, x, y, e.rot)
        if best:
            _s, x, y, r = best
            pts = [(x + c[0], y + c[1]) for c in (rot2(px, py, r) for px, py in ((-1.6, -0.35), (1.6, -0.35),
                                                                                    (1.6, 0.35), (-1.6, 0.35)))]
            self._bed("fence", pts, self.rng.choice(SMALL_MIX))

    # ------------------------------------------------------------ trees
    def _tree(self, species, x, y, h, canopy, trunk):
        self.seed += 1
        ck.tree(species, x, y, h, canopy, self.seed)
        self.P.trees.append((round(x, 2), round(y, 2), canopy))
        self.P.block_disc(x, y, trunk)

    def _clear(self, x, y, canopy):
        P = self.P
        fire = P.anchors.get("Fire")
        if fire and math.dist((x, y), fire) < canopy / 2 + 1.5:
            return False
        garage = P.anchors.get("Garage")
        if garage and math.dist((x, y), garage) < canopy / 2 + 2.3:              # not into its roof
            return False
        for _n, nx, ny, _r, c in P.near:
            if c and math.dist((x, y), (nx, ny)) < (c + canopy) / 2 * 0.8:
                return False
        for tx, ty, c in P.trees:
            if math.dist((x, y), (tx, ty)) < (c + canopy) / 2 * 0.85:
                return False
        return True

    def _best(self, cands, score):
        best = max(((score(x, y), x, y) for x, y in cands), default=None)
        return best[1:] if best else None

    def trees(self, big="OAK"):
        P, rng = self.P, self.rng
        h, c = (rng.uniform(8.5, 9.5), rng.uniform(7.0, 8.0)) if big == "OAK" else (rng.uniform(7.0, 8.0),
                                                                                     rng.uniform(5.5, 6.5))
        cands = [(x, y) for x, y in P.open_points(0.7) if P.fence_dist(x, y) > 0.8 and P.free_at(x, y, 0.6)
                 and P.house_dist(x, y) > c / 2 - 0.8 and self._clear(x, y, c)]
        b = self._best(cands, lambda x, y: -0.3 * P.fence_dist(x, y) + 0.2 * P.house_dist(x, y) + rng.uniform(-1, 1))
        if b:
            self._tree(big, b[0], b[1], h, c, 0.6)
        c = rng.uniform(5.0, 6.0)                                   # a shade tree in the front yard
        cands = [(x, y) for x, y in P.open_points(0.7) if P.region(x, y) == "front" and P.fence_dist(x, y) > 0.8
                 and P.free_at(x, y, 0.6) and P.house_dist(x, y) > c / 2 - 0.5 and self._clear(x, y, c)]
        b = self._best(cands, lambda x, y: -0.2 * P.fence_dist(x, y) + rng.uniform(-1, 1))
        if b:
            self._tree("MAPLE", b[0], b[1], rng.uniform(6.5, 7.5), c, 0.6)
        veg = P.anchors.get("Veg")
        for _k in range(2):                                         # fruit trees by the kitchen garden
            c = rng.uniform(3.0, 3.3)
            cands = [(x, y) for x, y in P.open_points(0.4) if P.free_at(x, y, 0.45) and P.house_dist(x, y) > 1.3
                     and self._clear(x, y, c) and (veg is None or 1.5 < math.dist((x, y), veg) < 5.0)]
            b = self._best(cands, lambda x, y: -abs(math.dist((x, y), veg) - 2.8 if veg else 0) + rng.uniform(-1, 1))
            if b:
                self._tree("MAPLE", b[0], b[1], rng.uniform(4.0, 4.6), c, 0.45)
        for _k in range(rng.choice((1, 2))):                         # shrubs by the fence (no flowering bushes)
            c = rng.uniform(1.6, 2.0)
            cands = [(x, y) for x, y in P.open_points(0.4) if 0.6 < P.fence_dist(x, y) < 1.4 and P.free_at(x, y, 0.7)
                     and self._clear(x, y, c)]
            b = self._best(cands, lambda x, y: rng.uniform(-1, 1))
            if b:
                self.seed += 1
                ck.shrub(b[0], b[1], c, self.seed)
                P.trees.append((round(b[0], 2), round(b[1], 2), min(c, 1.5)))
                P.block_disc(b[0], b[1], 0.7)
