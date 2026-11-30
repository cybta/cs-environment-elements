"""Lean-to greenhouse, after the user's picture of 2026-11-29 (plantation-section.jpg): a honey oak frame glazed all
round, its glass roof sloping down from the back wall to the front, rafter tails and a fascia over the front, a metal
flashing along the top; shelves of seed trays along the back on oak brackets with diagonal braces, the bottom one a
deeper bench on legs with terracotta pots, and a glazed door in the front (its +X end bay) or in the +X end wall.

The back stands against a wall to +Y: oak boards, glass, or open (against the user's own wall or fence).
Length along X, depth along Y, heights at the back and the front. Origin: the ground, the middle.
"""

import math

from mathutils import Vector

from . import plantation_mats as pm
from . import plantation_plants as pp
from .plantation_frame import UP, Kit, face, fit

POST, PLATE, SILL_H = 0.07, 0.07, 0.1
RAFTER_W, RAFTER_D = 0.05, 0.1
OVER = 0.18                  # rafter tails past the front
BAY = 1.0
DOOR_W, DOOR_H = 0.75, 1.95
BACK_T = 0.022               # back wall boards
SHELF_T, SLAT_GAP = 0.025, 0.015
BENCH_Z, SHELF_STEP = 0.72, 0.45      # the bottom bench's top, shelves above it every 45 cm (closer if need be)
PATH = 0.45                  # left clear in front of the shelves
TRAY_X, TRAY_Y = 0.52, 0.32  # a standard seed tray
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))


def V(x, y, z):
    return Vector((x, y, z))


class LeanTo:
    def __init__(self, g):
        self.g = g
        self.L, self.D = g.lt_length, g.lt_depth
        self.Hb, self.Hf = max(g.lt_back, g.lt_front + 0.1), g.lt_front
        self.t = (self.Hb - self.Hf) / self.D
        a = math.atan(self.t)
        self.sin, self.cos = math.sin(a), math.cos(a)
        self.n = Vector((0.0, -self.sin, self.cos))       # the roof's normal: up, leaning to the front
        self.dt = RAFTER_D / self.cos
        self.xe, self.yf, self.yb = self.L / 2 - POST / 2, -self.D / 2 + POST / 2, self.D / 2 - POST / 2
        self.K = Kit(seed=g.seed, panel_lod=pm.GLASS_LOD)
        self.door = g.lt_door
        self.dw = DOOR_W
        if self.door == "FRONT" and self.L - 2 * POST - DOOR_W < 0.3:
            self.door = "END"                             # too short for a door in the front
        if self.door == "END":
            self.dw = min(DOOR_W, self.yb - self.yf - POST - 0.05)
            if self.dw < 0.5:
                self.door = "NONE"
        self.trays = 0

    def zu(self, y):
        """The rafters' underside over y: Hf at the front face, Hb at the back face."""
        return self.Hf + (y + self.D / 2) * self.t

    def zt(self, y):
        return self.zu(y) + self.dt + 0.004

    def build(self):
        self.sills()
        self.front()
        self.ends()
        self.back()
        self.roof()
        if self.g.lt_shelves:
            self.shelves()
        return self.K

    # -- walls ------------------------------------------------------------------------------
    def sills(self):
        K, z = self.K, SILL_H / 2
        for y in (self.yf, self.yb):
            K.beam(V(-self.L / 2, y, z), V(self.L / 2, y, z), SILL_H, POST, UP)
        for s in (-1, 1):
            K.beam(V(s * self.xe, self.yf + POST / 2, z), V(s * self.xe, self.yb - POST / 2, z), SILL_H, POST, UP)

    def post(self, x, y, top):
        self.K.beam(V(x, y, SILL_H), V(x, y, top), POST, POST, X)

    def front(self):
        """Posts every bay (the door's bay at +X kept to the door's width), a top plate, the glass, the door."""
        K, xe, y = self.K, self.xe, self.yf
        top = self.zu(y) - PLATE
        end = xe
        if self.door == "FRONT":
            end = xe - POST - self.dw                     # the door post
        n, bay = fit(end + xe, BAY)
        self.xs = [-xe + k * bay for k in range(n + 1)] + ([xe] if self.door == "FRONT" else [])
        for x in self.xs:
            self.post(x, y, top)
        K.beam(V(-self.L / 2, y, top + PLATE / 2), V(self.L / 2, y, top + PLATE / 2), PLATE, POST, UP)
        K.panel([V(-xe, y, SILL_H), V(end, y, SILL_H), V(end, y, top), V(-xe, y, top)], -Y, pm.GLASS)
        if self.door == "FRONT":
            x0 = end + POST / 2
            self.door_in(lambda u: V(x0 + u, y, 0.0), X, -Y, lambda u: top, hinge_left=False, header=False)

    def door_in(self, at, h, out, top_at, hinge_left, header):
        """A door in a wall: at(u) = the point u along the wall from the opening's left edge (seen from outside), on
        the ground; top_at(u) = the wall's top there. Up to DOOR_H; a header over it (always, or when there is more
        than 12 cm of wall above it) with glass up to the top."""
        dw = self.dw
        lim = min(top_at(0), top_at(dw))
        dh = min(DOOR_H, lim - SILL_H - (PLATE if header else 0.0) - 0.01)
        self.K.door(at(0) + UP * SILL_H, h, out, dw, dh, pm.GLASS, hinge_left)
        z = SILL_H + dh
        if header or lim - z > 0.12:
            self.K.beam(at(0) + UP * (z + PLATE / 2), at(dw) + UP * (z + PLATE / 2), PLATE, POST, UP)
            z += PLATE
            if lim - z > 0.03:
                self.K.panel([at(0) + UP * z, at(dw) + UP * z, at(dw) + UP * top_at(dw), at(0) + UP * top_at(0)], out,
                             pm.GLASS)

    def ends(self):
        """The end walls: posts under the sloping end rafters, glass; the door in the +X one if it goes there."""
        K, yf, yb = self.K, self.yf, self.yb
        for s in (-1, 1):
            x = s * self.xe
            y0 = yf                                       # the glass starts at the front corner post
            if s > 0 and self.door == "END":
                yo = yf + POST / 2                        # hinged on the front corner post
                self.door_in(lambda u: V(x, yo + u, 0.0), Y, X, lambda u: self.zu(yo + u), hinge_left=True,
                             header=True)
                y0 = yo + self.dw + POST / 2
                self.post(x, y0, self.zu(y0 - POST / 2))  # the door's latch post
            n, bay = fit(yb - y0, BAY)
            for k in range(1, n):
                yk = y0 + k * bay
                self.post(x, yk, self.zu(yk - POST / 2))
            K.panel([V(x, y0, SILL_H), V(x, yb, SILL_H), V(x, yb, self.zu(yb)), V(x, y0, self.zu(y0))], X * s,
                    pm.GLASS)

    def back(self):
        K, yb = self.K, self.yb
        top = self.zu(yb) - PLATE
        for x in self.xs:
            self.post(x, yb, top)
        K.beam(V(-self.L / 2, yb, top + PLATE / 2), V(self.L / 2, yb, top + PLATE / 2), PLATE, POST, UP)
        kind = self.g.lt_back_wall
        if kind == "BOARDS":                              # upright boards (the oak cladding sheet) outside the frame
            K.box(V(0, self.D / 2 + BACK_T / 2, self.Hb / 2), X, UP, self.L, self.Hb, BACK_T, pm.WOOD)
        elif kind == "GLASS":
            K.panel([V(-self.xe, yb, SILL_H), V(self.xe, yb, SILL_H), V(self.xe, yb, top), V(-self.xe, yb, top)], Y,
                    pm.GLASS)

    def roof(self):
        K, D = self.K, self.D
        y0, y1 = -D / 2 - OVER, D / 2
        x0, x1 = -self.L / 2 - 0.03, self.L / 2 + 0.03
        for x in self.xs:
            K.beam(V(x, y0, self.zu(y0) + self.dt / 2), V(x, y1, self.zu(y1) + self.dt / 2), RAFTER_D, RAFTER_W,
                   self.n)
        K.panel([V(x0, y0, self.zt(y0)), V(x1, y0, self.zt(y0)), V(x1, y1, self.zt(y1)), V(x0, y1, self.zt(y1))],
                self.n, pm.GLASS)
        K.beam(V(x0, y0 - 0.0125, self.zt(y0) - 0.07), V(x1, y0 - 0.0125, self.zt(y0) - 0.07), 0.13, 0.025, UP)
        for x in (x0 - 0.0125, x1 + 0.0125):              # barge boards along the ends
            K.beam(V(x, y0, self.zt(y0) - 0.07), V(x, y1 + BACK_T, self.zt(y1 + BACK_T) - 0.07), 0.14, 0.025, self.n)
        b = y1 + BACK_T + 0.01                            # flashing over the top, down the back
        zt = self.zt(y1) + 0.006
        face(K.frame, [V(x0, y1 - 0.14, self.zt(y1 - 0.14) + 0.006), V(x1, y1 - 0.14, self.zt(y1 - 0.14) + 0.006),
                       V(x1, b, zt), V(x0, b, zt)], pm.ALU, self.n)
        face(K.frame, [V(x0, b, zt), V(x1, b, zt), V(x1, b, zt - 0.12), V(x0, b, zt - 0.12)], pm.ALU, Y)

    # -- shelves ---------------------------------------------------------------------------
    def shelves(self):
        """Shelves along the back: the bottom one a deeper bench on legs, the rest on brackets with braces."""
        free = self.yb - self.yf - POST - PATH
        sd = min(self.g.lt_shelf_depth, free)
        if sd < 0.2:
            self.K.notes.append("too shallow for shelves")
            return
        top = self.zu(self.yb) - PLATE - 0.4
        n = self.g.lt_shelves
        while n > 1 and (top - BENCH_Z) / (n - 1) < 0.28:
            n -= 1
        step = min(SHELF_STEP, (top - BENCH_Z) / (n - 1)) if n > 1 else 0.0
        if n < self.g.lt_shelves:
            self.K.notes.append(f"room for {n} shelves")
        x0, x1 = -self.xe + POST / 2, self.xe - POST / 2
        yb = self.yb - POST / 2
        for k in range(n):
            z = BENCH_Z + k * step
            d = min(sd + 0.12, free) if k == 0 else sd
            self.shelf(x0, x1, yb, z, d, bench=(k == 0))
            if self.g.lt_seedlings:
                if k == 0:
                    self.bench_load(x0, x1, yb, z, d)
                else:
                    self.trays_on(x0, x1, yb - d / 2, z, d, grow=0.8 + 0.35 * k)

    def shelf(self, x0, x1, yb, z, d, bench):
        K = self.K
        m = max(2, round(d / 0.13))
        w = (d - (m - 1) * SLAT_GAP) / m
        for i in range(m):
            y = yb - w / 2 - i * (w + SLAT_GAP)
            K.beam(V(x0, y, z - SHELF_T / 2), V(x1, y, z - SHELF_T / 2), w, SHELF_T, Y)
        za = z - SHELF_T - 0.035
        for x in self.xs:
            x = min(max(x, x0 + 0.03), x1 - 0.03)
            K.beam(V(x, yb, za), V(x, yb - d + 0.02, za), 0.07, 0.045, UP)            # the bracket's arm
            if bench:
                K.beam(V(x, yb - d + 0.05, 0.0), V(x, yb - d + 0.05, za - 0.035), 0.06, 0.06, X)    # a front leg
            else:
                K.beam(V(x, yb - 0.02, za - 0.32), V(x, yb - d * 0.62, za - 0.03), 0.045, 0.045, X)  # the brace

    def trays_on(self, x0, x1, yc, z, d, grow):
        sy = min(TRAY_Y, d - 0.04)
        n = int((x1 - x0 + 0.03) / (TRAY_X + 0.03))
        rng = self.K.prng
        for i in range(n):
            if rng.random() < 0.12:                       # a gap on the shelf now and then
                continue
            x = (i - (n - 1) / 2) * (TRAY_X + 0.03) + (x0 + x1) / 2
            pp.tray(self.K.plants, rng, V(x, yc, z), TRAY_X, sy, grow * rng.uniform(0.75, 1.25))
            self.trays += 1

    def bench_load(self, x0, x1, yb, z, d):
        """The bench: seed trays along its left half, rows of potted seedlings along the right."""
        mid = (x0 + x1) / 2
        self.trays_on(x0, mid, yb - d / 2, z, d, grow=1.6)
        rng = self.K.prng
        nx, ny = int((x1 - mid - 0.05) / 0.17), max(1, int((d - 0.04) / 0.17))
        for i in range(nx):
            for j in range(ny):
                if rng.random() < 0.15:
                    continue
                pp.pot(self.K.plants, rng, V(mid + 0.12 + i * 0.17, yb - 0.1 - j * 0.17, z),
                       plant=rng.random() < 0.85)


def build(g):
    """-> (Kit, summary) for the Plantation panel (props/plantation.py)."""
    lt = LeanTo(g)
    K = lt.build()
    info = f"{lt.L:.2f} x {lt.D:.2f} m, {lt.Hb:.2f} m at the back, {lt.Hf:.2f} m at the front"
    if lt.door != g.lt_door:
        K.notes.append("door in the end wall" if lt.door == "END" else "no room for a door")
    return K, ", ".join([info] + K.notes)
