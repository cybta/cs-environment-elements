"""The modern playground's big piece: a roofed tower, an upper deck with a spiral slide on its left, a lower deck with a
double slide on its right. Front -Y, origin on the ground in the middle of the tower."""
import math

from pg_kit import V, X, Y, Z, arch, ellipse, fillet, lerp

H = .5                       # half the tower, post to post
DECK, UP, LOW = 1.4, 1.8, .9       # floor heights: tower, upper deck, lower deck
XL = -1.75                   # the upper deck's left edge
LX0, LX1 = 1.1, 2.1          # the lower deck
RS = .75                     # the spiral's radius


def deck(m, x0, x1, y0, y1, z):
    m.box((x0, y0, z - .07), (x1, y1, z), "navy", .012)


# ---------------------------------------------------------------- slides (also used by the single slide)
def straight_frames(m, x, y0, z0, run, zend, flat=.14, out=.36):
    """A slide's centre line towards -Y: a short flat start, the slope, a flat run-out."""
    pts = fillet([V(x, y0, z0), V(x, y0 - flat, z0), V(x, y0 - run + out, zend + .02), V(x, y0 - run, zend)], .3,
                 4 if m.lod == 0 else 2 if m.lod == 1 else 1)
    frames = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        frames.append((p, X, X.cross(d).normalized() if X.cross(d).z > 0 else -X.cross(d).normalized()))
    return frames


def lanes(n, w, wall=.17, ridge=.10):
    """(upper, under) cross-section of n lanes side by side, w wide each."""
    up, W = [], n * w / 2
    up += [(-W - .05, wall - .02), (-W - .02, wall), (-W + .01, wall - .02), (-W + .06, .02)]
    for k in range(n - 1):
        c = -W + (k + 1) * w
        up += [(c - .075, .015), (c - .03, ridge - .02), (c, ridge), (c + .03, ridge - .02), (c + .075, .015)]
    up += [(W - .06, .02), (W - .01, wall - .02), (W + .02, wall), (W + .05, wall - .02)]
    under = [(x, -.035 if abs(x) < W - .03 else wall - .05 if abs(x) > W + .03 else y - .05) for x, y in up]
    under[1], under[-2] = (-W - .045, .05), (W + .045, .05)
    under[2], under[-3] = (-W - .03, -.01), (W + .03, -.01)
    return up, under


def thin(m, up, under):
    """Fewer points across, far away."""
    if m.lod < 2:
        return up, under
    k = [i for i in range(len(up)) if i % 2 == 1 or i in (0, len(up) - 1)]
    return [up[i] for i in k], [under[i] for i in k]


def slide(m, x, y0, z0, run, n, w, zend=.24):
    fr = straight_frames(m, x, y0, z0, run, zend)
    m.shell(fr, *thin(m, *lanes(n, w)), "red")
    for k in range(n) if m.lod < 2 else ():
        c = x + (k - (n - 1) / 2) * w
        m.tube([(c, y0 - run + .12, 0), (c, y0 - run + .12, zend - .02)], .032, "red")


def hood(m, o, a, n, w, h, z0, open_w, open_h, t=.07, scallop=.05):
    """The arch one goes through onto a slide: o at floor height, its width along a, facing n."""
    k = ((18 if scallop else 12), 10, 5)[m.lod]
    m.ring_plate(o, a, Z, n * t, arch(open_w, open_h, 0, k), arch(w, h, z0, k, scallop if m.lod < 2 else 0), "red")


def spiral(m):
    """One full turn anticlockwise round the red pole, from the upper deck's left edge, out to the left."""
    c = V(XL, -RS, 0)
    turn, frames = (24, 15, 10)[m.lod], []
    zb = .40
    for i in range(turn + 1):
        t = i / turn
        a = math.pi / 2 + t * math.tau
        out = V(math.cos(a), math.sin(a), 0)
        e = t * .86 + .14 * (3 * t * t - 2 * t ** 3)
        frames.append((c + out * RS + Z * lerp(UP, zb, e), out, Z))
    for d, z in ((.22, .32), (.45, .27), (.68, .25)) if m.lod < 2 else ((.68, .25),):
        frames.append((V(XL - d, 0, z), Y, Z))

    def prof(t):
        k = min(1, t * 8) * min(1, (1 - t) * 4.5)                       # the outer wall grows, then drops again
        hi = .20 + .18 * k
        up = [(-.31, .19), (-.275, .20), (-.25, .16), (-.16, .02), (.14, .02), (.25, .10), (.285, hi), (.32, hi + .01), (.345, hi - .02)]
        un = [(-.325, .16), (-.31, .05), (-.28, .0), (-.16, -.045), (.15, -.045), (.29, .03), (.325, .10), (.338, hi * .7), (.348, hi - .04)]
        return up, un
    m.shell(frames, lambda t: thin(m, *prof(t))[0], lambda t: thin(m, *prof(t))[1], "red")
    m.lathe((c.x, c.y, 0), [(.06, 0), (.06, UP + .05), (0, UP + .08)], "red", 10)
    for a, z in ((math.pi, 1.45), (math.tau, .78)) if m.lod < 2 else ():                                  # its arms
        d = V(math.cos(a), math.sin(a), 0)
        m.tube([c + Z * z, c + d * (RS - .1) + Z * (z - .03)], .025, "red")
    m.tube([(XL - .58, 0, 0), (XL - .58, 0, .22)], .032, "red")


# ---------------------------------------------------------------- the tower's parts
def roof(m):
    z, e = 3.12, H + .2
    ring = lambda k, zz: [V(-k, -k, zz), V(k, -k, zz), V(k, k, zz), V(-k, k, zz)]
    # red rim: rounded, cut corners
    def rim(k, zz):
        c = .07
        return [V(-k + c, -k, zz), V(k - c, -k, zz), V(k, -k + c, zz), V(k, k - c, zz), V(k - c, k, zz), V(-k + c, k, zz), V(-k, k - c, zz), V(-k, -k + c, zz)]
    rows = [(e - .03, z), (e, z + .035), (e, z + .085), (e - .03, z + .12)] if m.lod < 2 else [(e, z), (e, z + .12)]
    m.grid([rim(k, zz) for k, zz in rows], "red")
    if m.lod < 2:                                                         # three courses, each with a small step
        steps = [(1.0, 0), (.66, .22), (.36, .42), (.06, .62)]
        for (a, za), (b, zb) in zip(steps, steps[1:]):
            E = e - .05
            m.grid([ring(E * a, z + .115 + za - (.02 if a < 1 else 0)), ring(E * a, z + .115 + za), ring(E * b - .012, z + .115 + zb)], "blue")
    else:
        m.grid([ring(e - .05, z + .11), ring(.04, z + .735)], "blue")
    m.ball((0, 0, z + .79), .075, "red")


def ladder(m, x, y, z, half=.24):
    """A climber up to a deck's front edge: two curved yellow rails that become the handrails, rungs between."""
    n = (3, 2, 1)[m.lod]
    for s in (-1, 1):
        path = fillet([V(x + s * half, y - .52, 0), V(x + s * half, y - .42, z * .55), V(x + s * half, y - .10, z),
                       V(x + s * half, y - .10, z + .82), V(x + s * half, y + .04, z + .82)], .16, n)
        m.tube(path, .021, "yellow")
    k = 4
    for i in range(k):
        t = (i + .7) / (k + .2)
        zz = z * t
        yy = lerp(-.52, -.42, zz / (z * .55)) if zz < z * .55 else lerp(-.42, -.10, (zz - z * .55) / (z * .45))
        m.tube([(x - half, y + yy, zz), (x + half, y + yy, zz)], .019, "yellow")


def play_panel(m):
    """The red panel at the tower's back with a yellow bear."""
    y = H
    m.box((-H + .09, y - .02, DECK + .05), (H - .09, y + .02, DECK + 1.02), "red", .008)
    o, t = V(0, 0, 0), Y * .085
    parts = [ellipse(0, .36, .20, .25), ellipse(0, .70, .155, .145)]
    if m.lod < 2:
        parts += [ellipse(s * .125, .82, .058, .058, 8) for s in (-1, 1)] + [ellipse(s * .19, .44, .10, .06, 8) for s in (-1, 1)] + \
                 [ellipse(s * .12, .13, .085, .055, 8) for s in (-1, 1)]
    for k, p in enumerate(parts):
        m.plate(o + V(0, y, DECK + .02), X, Z, t * (1 + .045 * k), p[::1 if m.lod == 0 else 2], "yellow")
    if m.lod == 0:
        for s in (-1, 1):
            m.plate(V(s * .055, y, DECK + .76), X, Z, Y * .15, ellipse(0, 0, .016, .016, 6), "black")
        m.plate(V(0, y, DECK + .695), X, Z, Y * .16, ellipse(0, 0, .03, .02, 8), "black")


def build(m):
    # posts
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.post(sx * H, sy * H, 0, 3.14, cap=None)
            m.post(1.6 + sx * .5, sy * H, 0, LOW + .92)
        if sx < 0:
            for sy in (-1, 1):
                m.post(XL + .06, sy * H, 0, UP + .84, .045)
    roof(m)
    deck(m, -H, H, -H, H, DECK)
    deck(m, XL + .02, -H - .03, -H, H, UP)
    deck(m, LX0, LX1, -H, H, LOW)
    # up to the left deck: one step inside the tower and the riser
    m.box((-H, -H + .06, DECK), (-H + .26, H - .06, DECK + .2), "navy", .01)
    m.box((-H - .03, -H + .06, DECK - .05), (-H, H - .06, UP - .07), "navy")
    # down to the right deck: two treads and their cheeks
    for k in range(2):
        z = DECK - (k + 1) * (DECK - LOW) / 3
        m.box((H + .01 + k * .3, -.4, z - .05), (H + .3 + k * .3, .4, z), "navy", .01)
    for s in (-1, 1):
        a, b = V(H, s * .41, DECK - .10), V(LX0, s * .41, LOW - .05)
        m.grid([[p + V(0, o, d) for o, d in ((-.015, -.1), (.015, -.1), (.015, .1), (-.015, .1))] for p in (a, b)], "navy")
        path = [V(H, s * .44, DECK), V(LX0, s * .44, LOW)]
        m.rail(path[0], path[1], .80, 5)
    # barriers: left deck front and back, right deck back and by the double slide
    for s in (-1, 1):
        m.rail(V(XL + .1, s * H, UP), V(-H - .04, s * H, UP), .80, 9)
    m.rail(V(LX0 + .05, H, LOW), V(LX1 - .05, H, LOW), .80, 8)
    play_panel(m)
    # the tower's front: the climber, barriers beside it
    for s in (-1, 1):
        m.rail(V(s * H, -H, DECK), V(s * .24, -H, DECK), .82, 1)
    ladder(m, 0, -H, DECK)
    # tower sides where they are open to nothing: the left one above the riser is a doorway, the right one the stairs
    spiral(m)
    hood(m, V(XL, 0, UP), Y, X, .50, 1.02, -.12, .31, .80, .09, 0)
    for s in (-1, 1):                                                       # the hood's cheeks, forward along the chute
        k = (4, 3, 2)[m.lod]
        pts = [(-.02, -.1), (-.02, .86)] + [(.02 + .26 * math.sin(i / k * math.pi / 2), .5 + .36 * math.cos(i / k * math.pi / 2)) for i in range(k + 1)] + [(.28, .2), (.1, -.1)]
        m.plate(V(XL, s * .348, UP), -X, Z, Y * .05, pts, "red")
    slide(m, 1.6, -H, LOW, 1.75, 2, .42)
    hood(m, V(1.6, -H - .02, LOW), X, Y, .50, .78, -.22, .37, .60, .09, .10)
    # the right end: two steps and their handrails
    for k in range(2):
        z = LOW - (k + 1) * LOW / 3
        x = LX1 + .02 + k * .3
        m.box((x, -.28, z - .06), (x + .28, .28, z), "navy", .012)
        for s in (-1, 1) if m.lod < 2 else ():
            m.tube([(x + .14, s * .22, 0), (x + .14, s * .22, z - .05)], .022, "navy")
    n = (3, 2, 1)[m.lod]
    for s in (-1, 1):
        m.tube(fillet([V(LX1, s * .33, LOW + .82), V(LX1 + .22, s * .33, LOW + .80), V(LX1 + .70, s * .33, .95), V(LX1 + .70, s * .33, 0)], .18, n), .021, "yellow")
        m.tube(fillet([V(LX1, s * .33, LOW + .40), V(LX1 + .30, s * .33, LOW + .36), V(LX1 + .70, s * .33, .50)], .18, n), .017, "yellow")
        m.rail(V(LX1, s * H, LOW), V(LX1, s * .33, LOW), .80, 1)
        m.tube([(LX1, s * .33, LOW + .02), (LX1, s * .33, LOW + .82)], .019, "yellow")
