"""Gable greenhouse, after the user's picture of 2026-11-29 (plantation-tent.jpg): a honey oak frame clad in milky
twin-wall polycarbonate, a low board knee wall round the bottom, a framed door in the front gable, oak barge boards
and fascias, a metal ridge cap, solar panels on one side of the roof (optional) and raised beds inside along both
long walls (optional).

Width across the gables (X), length along the ridge (Y), wall height to the eaves, roof pitch, knee wall height.
Posts and rafters at most BAY apart. Origin: the ground, the middle; the door gable faces the front (-Y).
"""

import math

from mathutils import Vector

from . import plantation_mats as pm
from .plantation_frame import UP, Kit, face, fit

POST = 0.07                  # posts, studs: square
PLATE = 0.07                 # top plates, tie beams, door header
SILL_H = 0.1                 # sill beams on the ground
RAFTER_W, RAFTER_D = 0.05, 0.09
RIDGE_W, RIDGE_D = 0.05, 0.14
OVER = 0.15                  # eaves past the walls
GABLE_OVER = 0.06            # the roof past the gables
BAY = 1.0                    # most between posts and rafters
BOARD_T = 0.022              # knee wall boards
DOOR_W, DOOR_H = 0.8, 1.95
PANEL_W, PANEL_H, PANEL_GAP = 0.99, 1.65, 0.03     # one 60-cell solar panel
PANEL_T, PANEL_LIFT = 0.035, 0.06                  # its frame's depth, how far it stands off the roof
BED_H, PATH = 0.4, 0.6       # the beds inside: height, the path left between them
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))


def V(x, y, z):
    return Vector((x, y, z))


class Greenhouse:
    def __init__(self, g):
        self.g = g
        self.W, self.L, self.Hw = g.gh_width, g.gh_length, g.gh_wall
        self.base = max(g.gh_base, SILL_H)
        a = math.radians(g.gh_pitch)
        self.t, self.sin, self.cos = math.tan(a), math.sin(a), math.cos(a)
        self.dt = RAFTER_D / self.cos                     # a rafter's depth, measured straight up
        self.xw, self.yw = self.W / 2 - POST / 2, self.L / 2 - POST / 2     # the frame's centre lines
        self.dw = min(DOOR_W, self.W - 2 * POST - 0.3)
        self.xd = self.dw / 2 + POST / 2                  # the door posts
        self.dh = min(DOOR_H, self.zu(self.xd + POST / 2) - PLATE - SILL_H - 0.03)
        self.K = Kit(seed=g.seed, panel_lod=pm.POLY_LOD)
        self.solar_n = 0

    def zu(self, x):
        """The underside of the rafters over x (through the walls' outer top edge)."""
        return self.Hw + (self.W / 2 - abs(x)) * self.t

    def zt(self, x):
        """The roof sheet over x (on the rafters)."""
        return self.zu(x) + self.dt + 0.004

    def build(self):
        self.sills()
        self.knee()
        self.walls()
        self.gables()
        self.roof()
        self.K.door(V(-self.dw / 2, -self.yw, SILL_H), X, -Y, self.dw, self.dh)
        if self.g.gh_solar:
            self.solar()
        if self.g.gh_beds:
            self.beds()
        return self.K

    # -- bottom -----------------------------------------------------------------------
    def sills(self):
        K, z = self.K, SILL_H / 2
        for s in (-1, 1):
            K.beam(V(s * self.xw, -self.L / 2, z), V(s * self.xw, self.L / 2, z), SILL_H, POST, UP)
            K.beam(V(-self.xw + POST / 2, s * self.yw, z), V(self.xw - POST / 2, s * self.yw, z), SILL_H, POST, UP)

    def knee(self):
        """Level boards round the outside from the sill to the knee wall's height (not across the door), and a rail
        along its top in the frame, where the panels start."""
        K, W2, L2, t = self.K, self.W / 2, self.L / 2, BOARD_T
        h = self.base - SILL_H
        if h < 0.04:
            self.base = SILL_H
            return
        n = max(1, round(h / 0.15))
        bh = h / n
        for k in range(n):
            z = SILL_H + bh * (k + 0.5)
            K.beam(V(-W2, L2 + t / 2, z), V(W2, L2 + t / 2, z), bh - 0.004, t, UP)              # the back
            for s in (-1, 1):
                K.beam(V(s * (W2 + t / 2), -L2 - t, z), V(s * (W2 + t / 2), L2 + t, z), bh - 0.004, t, UP)
                K.beam(V(s * W2, -L2 - t / 2, z), V(s * (self.xd + POST / 2), -L2 - t / 2, z), bh - 0.004, t, UP)
        zr = self.base - 0.03
        for s in (-1, 1):
            K.beam(V(s * self.xw, -self.yw + POST / 2, zr), V(s * self.xw, self.yw - POST / 2, zr), 0.06, POST * 0.8,
                   UP)
            K.beam(V(s * (self.xw - POST / 2), -self.yw, zr), V(s * (self.xd + POST / 2), -self.yw, zr), 0.06,
                   POST * 0.8, UP)
        K.beam(V(-self.xw + POST / 2, self.yw, zr), V(self.xw - POST / 2, self.yw, zr), 0.06, POST * 0.8, UP)

    # -- walls --------------------------------------------------------------------------
    def walls(self):
        """The long walls: posts every bay, a top plate the whole length, one panel each."""
        K = self.K
        n, bay = fit(2 * self.yw, BAY)
        self.ys = [-self.yw + k * bay for k in range(n + 1)]
        top = self.Hw - PLATE
        for s in (-1, 1):
            x = s * self.xw
            for y in self.ys:
                K.beam(V(x, y, SILL_H), V(x, y, top), POST, POST, X)
            K.beam(V(x, -self.L / 2, self.Hw - PLATE / 2), V(x, self.L / 2, self.Hw - PLATE / 2), PLATE, POST, UP)
            K.panel([V(x, -self.yw, self.base), V(x, self.yw, self.base), V(x, self.yw, top), V(x, -self.yw, top)],
                    X * s)

    def stud(self, x, y, z0=SILL_H):
        self.K.beam(V(x, y, z0), V(x, y, self.zu(abs(x) + POST / 2)), POST, POST, X)

    def gables(self):
        K, xw, xd, base = self.K, self.xw, self.xd, self.base
        zp = self.Hw - PLATE / 2
        y = self.yw                                       # the back: studs every bay, a tie beam, one panel
        n, bay = fit(2 * xw, BAY)
        for k in range(1, n):
            self.stud(-xw + k * bay, y)
        K.beam(V(-xw + POST / 2, y, zp), V(xw - POST / 2, y, zp), PLATE, POST, UP)
        K.panel([V(-xw, y, base), V(xw, y, base), V(xw, y, self.zu(xw)), V(0, y, self.zu(0)),
                 V(-xw, y, self.zu(xw))], Y)
        y = -self.yw                                      # the front: the door's posts and header, studs beside it
        z_door = SILL_H + self.dh + PLATE
        for s in (-1, 1):
            self.stud(s * xd, y)
            n, bay = fit(xw - xd, BAY)
            for k in range(1, n):
                self.stud(s * (xd + k * bay), y)
            if xw - xd > POST + 0.02:
                K.beam(V(s * (xw - POST / 2), y, zp), V(s * (xd + POST / 2), y, zp), PLATE, POST, UP)
            K.panel([V(s * xw, y, base), V(s * xd, y, base), V(s * xd, y, self.zu(xd)), V(s * xw, y, self.zu(xw))],
                    -Y)
        K.beam(V(-xd + POST / 2, y, z_door - PLATE / 2), V(xd - POST / 2, y, z_door - PLATE / 2), PLATE, POST, UP)
        K.panel([V(-xd, y, z_door), V(xd, y, z_door), V(xd, y, self.zu(xd)), V(0, y, self.zu(0)),
                 V(-xd, y, self.zu(xd))], -Y)

    # -- roof ---------------------------------------------------------------------------
    def roof(self):
        """Rafters over every post, a ridge beam, a sheet each side, fascias, barge boards and a metal ridge cap."""
        K, W2, L2 = self.K, self.W / 2, self.L / 2
        y0, y1 = -L2 - GABLE_OVER, L2 + GABLE_OVER
        xe = W2 + OVER
        for s in (-1, 1):
            n = Vector((s * self.sin, 0.0, self.cos))
            for y in self.ys:
                K.beam(V(s * xe, y, self.zu(xe) + self.dt / 2), V(s * RIDGE_W / 2, y, self.zu(0) + self.dt / 2),
                       RAFTER_D, RAFTER_W, n)
            K.panel([V(0, y0, self.zt(0)), V(0, y1, self.zt(0)), V(s * xe, y1, self.zt(xe)),
                     V(s * xe, y0, self.zt(xe))], n)
            K.beam(V(s * (xe + 0.0125), y0, self.zt(xe) - 0.065), V(s * (xe + 0.0125), y1, self.zt(xe) - 0.065), 0.12,
                   0.025, UP)                             # fascia
            for yb in (y0 + 0.0125, y1 - 0.0125):         # barge boards up the gables
                K.beam(V(s * (xe + 0.025), yb, self.zt(xe + 0.025) - 0.07), V(0, yb, self.zt(0) - 0.07), 0.14, 0.025,
                       n)
            cap = [V(0, y0, self.zt(0) + 0.012), V(0, y1, self.zt(0) + 0.012), V(s * 0.11, y1, self.zt(0.11) + 0.004),
                   V(s * 0.11, y0, self.zt(0.11) + 0.004)]
            face(K.frame, cap, pm.ALU, n)
        K.beam(V(0, y0, self.zu(0) + self.dt - RIDGE_D / 2), V(0, y1, self.zu(0) + self.dt - RIDGE_D / 2), RIDGE_D,
               RIDGE_W, UP)

    def solar(self):
        """As many 60-cell panels as fit on one side of the roof, upright (or on their side if the roof is too
        short), in rows on two aluminium rails each."""
        K = self.K
        s = -1 if self.g.gh_solar_side == "LEFT" else 1
        xe = self.W / 2 + OVER
        n = Vector((s * self.sin, 0.0, self.cos))
        u = Vector((-s * self.cos, 0.0, self.sin))        # up the slope
        eave = V(s * xe, 0.0, self.zt(xe))
        avail_s = xe / self.cos - 0.25
        avail_y = self.L + 2 * GABLE_OVER - 0.2
        for pw, ph in ((PANEL_W, PANEL_H), (PANEL_H, PANEL_W)):      # upright, then on its side
            ny = int((avail_y + PANEL_GAP) / (pw + PANEL_GAP))
            ns = int((avail_s + PANEL_GAP) / (ph + PANEL_GAP))
            if ny and ns:
                break
        else:
            self.K.notes.append("the roof is too small for a solar panel")
            return
        upright = pw < ph
        r0 = 0.1 + (avail_s - (ns * ph + (ns - 1) * PANEL_GAP)) / 2
        for i in range(ns):
            r = r0 + ph / 2 + i * (ph + PANEL_GAP)
            for f in (0.25, 0.75):                       # rails under the row
                c = eave + u * (r - ph / 2 + ph * f) + n * (PANEL_LIFT / 2)
                K.box(c, Y, u, ny * (pw + PANEL_GAP), 0.04, PANEL_LIFT, pm.ALU)
            for j in range(ny):
                y = (j - (ny - 1) / 2) * (pw + PANEL_GAP)
                c = eave + u * r + Y * y + n * (PANEL_LIFT + PANEL_T / 2)
                K.box(c, Y, u, pw, ph, PANEL_T, pm.ALU)
                top = c + n * (PANEL_T / 2 + 0.002)
                a, b = pw / 2 - 0.02, ph / 2 - 0.02
                pts = [top - Y * a - u * b, top + Y * a - u * b, top + Y * a + u * b, top - Y * a + u * b]
                if s < 0:
                    pts.reverse()
                K.frame.poly(pts, pm.SOLAR)
                uv = []
                for p in pts:                            # the picture is one upright panel: 6 cells across
                    dy, du = (p - top).dot(Y) / (2 * a) + 0.5, (p - top).dot(u) / (2 * b) + 0.5
                    uv.append((dy, du) if upright else (du, dy))
                K.frame.uvs[-1] = uv
        self.solar_n = ns * ny

    def beds(self):
        """Raised beds along the long walls inside, a path between them up to the door."""
        from . import plantation_beds as pb
        inner = self.W - 2 * POST - 0.06
        bw = min(0.8, (inner - PATH) / 2)
        xs = [-1, 1]
        if bw < 0.35:                                     # too narrow for two: one, along the right wall
            bw, xs = min(0.8, inner - PATH), [1]
            if bw < 0.3:
                return
        bl = 2 * self.yw - POST - 0.1
        crops = pb.crops_for(self.g.crop, len(xs), self.g.seed + 5)
        for s, crop in zip(xs, crops):
            pb.bed(self.K, s * (inner / 2 - bw / 2), 0.0, bl, bw, BED_H, crop, along_y=True)


def build(g):
    """-> (Kit, summary) for the Plantation panel (props/plantation.py)."""
    gh = Greenhouse(g)
    K = gh.build()
    info = (f"{g.gh_width:.2f} x {g.gh_length:.2f} m, eaves {g.gh_wall:.2f} m, ridge {gh.zt(0):.2f} m, "
            f"door {gh.dh:.2f} m")
    if g.gh_solar:
        info += f", {gh.solar_n} solar panels"
    return K, ", ".join([info] + K.notes)


def ridge_height(g):
    return Greenhouse(g).zt(0)
