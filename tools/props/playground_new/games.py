"""The modern playground's smaller pieces. Each returns {part name: (draw(mesh), origin)}; "" is the fixed part, the
others move (a swing about local X, the merry-go-round about Z, the seesaw about Y, the rider about its spring's foot).
Front -Y, origin on the ground."""
import math

from mathutils import Vector

import tower
from pg_kit import CHAIN, SAND, STEEL, V, X, Y, Z, ellipse, fillet, lerp, smooth_outline

BEAM = 2.22                  # the swings' beam


def swing():
    half = 2.05

    def frame(m):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.post(sx * half, sy * .42, 0, BEAM + .16)
            m.tube([(sx * half, -.42, BEAM), (sx * half, .42, BEAM)], .045, "blue", 8)
        m.post(0, 0, 0, BEAM + .16)
        m.tube([(-half, 0, BEAM), (half, 0, BEAM)], .04, "yellow", 8)
        for x in (-half, 0, half) if m.lod == 0 else ():
            for s in (-1, 1) if x == 0 else (-math.copysign(1, x),):
                m.lathe((x, 0, BEAM), [(.05, .05), (.052, .10), (0, .10)], "blue", 8, X * s)

    def seat(cx):
        def draw(m):
            w, zs = .26, .52
            for s in (-1, 1):
                x = cx + s * w
                top = BEAM - .30
                if m.lod < 2:                                                # the hanger: a yellow drop
                    n = (10, 6)[m.lod]
                    loop = []
                    for i in range(n):
                        a = i * math.tau / n
                        k = .5 - .5 * math.cos(a)                             # 0 at its foot
                        loop.append(V(x + .075 * math.sin(a) * (1 - .55 * k), 0, lerp(top, BEAM - .03, k)))
                    m.tube(loop, .013, "yellow", 5, loop=True)
                else:
                    m.tube([(x, 0, BEAM), (x, 0, top)], .012, "yellow", 3)
                m.chain((x, 0, top), (x, 0, zs + .17))
            n = (8, 5, 3)[m.lod]
            rings = []
            for i in range(n + 1):
                t = 2 * i / n - 1
                z = zs + .17 * t * t
                d = .085 if abs(t) < .9 else .035
                up = V(-.68 * t, 0, 1).normalized()
                p = V(cx + t * w, 0, z)
                rings.append([p - Y * d, p + Y * d, p + Y * d + up * .014, p - Y * d + up * .014])
            m.grid(rings, "black")
        return draw
    return {"": (frame, (0, 0, 0)), "Swing_1": (seat(-1.02), (-1.02, 0, BEAM)), "Swing_2": (seat(1.02), (1.02, 0, BEAM))}


def merry_go_round():
    R, zd = 1.0, .2

    def base(m):
        m.lathe((0, 0, 0), [(.24, 0), (.24, .025), (.09, .05), (.09, zd - .03)], "black", 12)

    def rotor(m):
        m.lathe((0, 0, zd), [(0, -.05), (R - .12, -.045), (R - .01, -.02), (R, 0), (R - .02, .014), (R - .06, .008), (0, .008)], STEEL, 32)
        m.lathe((0, 0, zd), [(.06, 0), (.048, .03), (.048, .58), (0, .58)], STEEL, 10)
        n = (20, 14, 8)[m.lod]
        m.tube([V(.24 * math.cos(i * math.tau / n), .24 * math.sin(i * math.tau / n), zd + .58) for i in range(n)], .022, "blue", 6, loop=True)
        m.lathe((0, 0, zd), [(.075, .565), (.075, .605), (0, .615)], "blue", 10)
        for k in range(3):
            d = V(math.cos(k * math.tau / 3), math.sin(k * math.tau / 3), 0)
            m.tube([V(0, 0, zd + .585), d * .24 + Z * (zd + .58)], .016, "blue", 5)
        for k in range(6):
            a = k * math.tau / 6
            d, s = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
            path = fillet([d * .84 - s * .2 + Z * zd, d * .84 - s * .2 + Z * (zd + .56), d * .84 + s * .2 + Z * (zd + .56), d * .84 + s * .2 + Z * zd],
                          .07, (3, 2, 1)[m.lod])
            m.tube(path, .017, STEEL)
            m.tube([d * .6 + Z * zd, d * .6 + Z * (zd + .27)], .017, STEEL)
            q = [(.46, -.17), (.48, -.20), (.86, -.235), (.88, -.21), (.88, .21), (.86, .235), (.48, .20), (.46, .17)]
            m.plate(Z * (zd + .285), d, s, Z * .036, q if m.lod < 2 else [q[i] for i in (0, 2, 5, 7)], "blue" if k % 2 else "yellow")
    return {"Base": (base, (0, 0, 0)), "Rotor": (rotor, (0, 0, 0))}


def spring_rider():
    z0, z1 = .06, .40

    def base(m):
        m.lathe((0, 0, 0), [(.19, 0), (.19, .02), (.12, .035), (0, .035)], "black", 10)

    def rider(m):
        turns, n = 5, (12, 7, 5)[m.lod]
        path = [V(.085 * math.cos(i * math.tau / n), .085 * math.sin(i * math.tau / n), lerp(z0 - .01, z1, i / (turns * n))) for i in range(turns * n + 1)]
        m.tube(path, .014, "black", 5 if m.lod < 2 else 3, caps=True)
        A = -Y                                                               # forward
        m.lathe((0, 0, 0), [(.11, z1), (.11, z1 + .03), (0, z1 + .03)], "black", 10)
        m.plate(V(0, 0, z1), A, Z, X * .13, [(-.17, .03), (.17, .03), (.19, .09), (.15, .16), (-.15, .16), (-.19, .09)], "navy")
        head = [(.10, .02), (.17, -.07), (.27, -.12), (.33, -.06), (.28, .03), (.27, .14), (.30, .25), (.37, .24), (.43, .30), (.41, .39),
                (.35, .47), (.27, .53), (.22, .50), (.16, .42), (.12, .28)]
        tail = [(-.11, .04), (-.20, -.05), (-.29, -.10), (-.37, -.04), (-.39, .08), (-.37, .22), (-.30, .31), (-.22, .30), (-.17, .21), (-.13, .15)]
        s = (2, 1, 1)[m.lod]
        for o in (head, tail):
            m.plate(V(0, 0, z1), A, Z, X * .05, smooth_outline(o, s), "red")
        if m.lod < 2:
            k = (10, 7)[m.lod]
            for i, p in enumerate((ellipse(.37, .33, .055, .04, k), ellipse(.30, .44, .045, .035, k), ellipse(.31, .34, .03, .07, k), ellipse(.27, -.085, .06, .035, k),
                      ellipse(-.27, .12, .065, .065, k), ellipse(.13, .095, .05, .05, k), ellipse(-.13, .095, .05, .05, k))):
                wide = abs(p[0][0] - .05) < .14 or abs(p[0][0] + .08) < .02
                m.plate(V(0, 0, z1), A, Z, X * ((.155 if wide else .078) + .004 * i), p, "yellow")
            for sg in (-1, 1):
                m.lathe(V(0, 0, z1) + A * .325 + Z * .455, [(.014, .03), (.014, .05), (0, .05)], "black", 6, X * sg)
        else:
            m.plate(V(0, 0, z1), A, Z, X * .078, ellipse(.33, .37, .06, .08, 6), "yellow")
        seat = smooth_outline([(-.16, -.10), (0, -.12), (.13, -.09), (.16, 0), (.13, .09), (0, .12), (-.16, .10), (-.19, 0)], (2, 1, 1)[m.lod])
        m.plate(V(0, 0, z1 + .18), A, X, Z * .035, seat, "blue")
        m.tube([V(-.17, 0, z1 + .33) + A * .20, V(.17, 0, z1 + .33) + A * .20], .015, "yellow", 6, caps=True)
        m.tube([V(-.19, 0, z1 + .03) + A * .06, V(.19, 0, z1 + .03) + A * .06], .015, "yellow", 6, caps=True)
    return {"Base": (base, (0, 0, 0)), "Rider": (rider, (0, 0, z0))}


def slide():
    zt, h = 1.45, .36

    def draw(m):
        y0, y1 = -.1, .62
        for sx in (-1, 1):
            for y in (y0, y1):
                m.post(sx * h, y, 0, zt + .86)
            m.rail(V(sx * h, y0, zt), V(sx * h, y1, zt), .78, 5)
        tower.deck(m, -h, h, y0, y1, zt)
        tower.slide(m, 0, y0 - .02, zt, 2.75, 1, .5)
        tower.hood(m, V(0, y0 - .02, zt), X, Y, .40, .86, -.14, .25, .66, .08, .05)
        # the ladder behind: sloped yellow sides, navy treads, handrails
        foot = y1 + .72
        n = (4, 2, 1)[m.lod]
        for sx in (-1, 1):
            m.tube([(sx * .27, foot, 0), (sx * .27, y1, zt)], .024, "yellow")
            m.tube(fillet([V(sx * h, y1, zt + .80), V(sx * .31, y1 + .18, zt + .74), V(sx * .31, foot + .02, .80), V(sx * .31, foot + .10, 0)], .2, n), .019, "yellow")
        for k in range(5):
            t = (k + 1) / 6
            y, z = lerp(foot, y1, t), zt * t
            m.box((-.27, y - .07, z - .015), (.27, y + .07, z + .015), "navy", .006)
    return {"": (draw, (0, 0, 0))}


def seesaw():
    zp, L = .58, 1.45

    def base(m):
        for s in (-1, 1):
            m.post(0, s * .16, 0, zp + .10, .05)
        m.tube([(0, -.16, zp), (0, .16, zp)], .028, STEEL, 8)
        for s in (-1, 1):                                                    # half tyres under the seats
            n = (8, 5, 3)[m.lod]
            path = [V(s * (L - .12) + .16 * math.cos(math.pi * i / n), 0, .16 * math.sin(math.pi * i / n)) for i in range(n + 1)]
            m.tube(path, .05, "black", 6)

    def beam(m):
        m.tube([(-L, 0, zp), (L, 0, zp)], .048, "yellow", 8, caps=True)
        m.lathe((0, 0, zp), [(.07, -.10), (.07, .10)], "blue", 10, Y)
        for s in (-1, 1):
            seat = smooth_outline([(L - .30, -.10), (L - .12, -.17), (L + .10, -.15), (L + .15, 0), (L + .10, .15), (L - .12, .17), (L - .30, .10)], (2, 1, 1)[m.lod])
            m.plate(Z * (zp + .065), X * s, Y, Z * .04, seat, "red")
            x = s * (L - .42)
            m.tube(fillet([V(x, -.03, zp), V(x, -.17, zp + .20), V(x, -.17, zp + .30), V(x, .17, zp + .30), V(x, .17, zp + .20), V(x, .03, zp)],
                          .06, (2, 1, 1)[m.lod]), .017, "blue")
            m.tube([(x + s * .04, -.22, zp - .12), (x + s * .04, .22, zp - .12)], .016, "blue", 6, caps=True)
            m.tube([(x + s * .04, 0, zp), (x + s * .04, 0, zp - .12)], .018, "blue", 6)
    return {"Base": (base, (0, 0, 0)), "Beam": (beam, (0, 0, zp))}


def monkey_bars():
    L, w, z = 1.5, .42, 2.05

    def draw(m):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.post(sx * L, sy * w, 0, z + .14)
            for k in range(4):                                               # the end ladders
                m.tube([(sx * L, -w, .32 + k * .34), (sx * L, w, .32 + k * .34)], .02, "yellow")
            m.box((min(sx * L, sx * (L - .02)) - .10, -w, .10), (max(sx * L, sx * (L - .02)) + .10, w, .15), "navy", .01)
        for sy in (-1, 1):
            m.tube([(-L, sy * w, z), (L, sy * w, z)], .03, "red", 8)
        for k in range(8):
            x = lerp(-L, L, (k + .75) / 8.5)
            m.tube([(x, -w, z), (x, w, z)], .019, "yellow")
    return {"": (draw, (0, 0, 0))}


def dome():
    R, n = 1.55, 8

    def draw(m):
        rings = []
        for j, e in enumerate((0, 27, 54, 78)):
            a0 = j * math.pi / n
            c, s = math.cos(math.radians(e)), math.sin(math.radians(e))
            rings.append([V(R * c * math.cos(a0 + i * math.tau / n), R * c * math.sin(a0 + i * math.tau / n), R * s + .04) for i in range(n)])
        cols = ("blue", "red", "yellow")
        for j in range(3):
            for i in range(n):
                p = rings[j][i]
                for q in (rings[j + 1][i], rings[j + 1][i - 1]):
                    m.tube([p, q], .021, cols[j], 5)
            for i in range(n):
                m.tube([rings[j + 1][i], rings[j + 1][(i + 1) % n]], .021, cols[j], 5)
        for j, ring in enumerate(rings):
            for p in ring:
                if j == 0:
                    m.lathe((p.x, p.y, 0), [(.075, 0), (.06, .05), (0, .055)], "navy", 8)
                elif m.lod == 0:
                    m.lathe(p - p.normalized() * .028, [(.036, 0), (.042, .05), (0, .058)], "navy", 6, p.normalized())
    return {"": (draw, (0, 0, 0))}


def sandbox():
    """A square of sand in a rounded blue plastic curb (no logs), a red-capped post at each corner. 2.4 m of sand, curb
    15 cm wide and 30 cm high, sand 10 cm under its top."""
    half, rc, t, hc, top = 1.2, .45, .15, .30, .20
    prof = [(0, 0), (0, hc - .03), (.03, hc), (t - .03, hc), (t, hc - .03), (t, 0)]      # the curb's section: d out from its inner edge, up

    def outline(m, off):
        n = m.n(7)
        c, R, pts = half - rc, rc + off, []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(n + 1):
                a = math.radians(a0 + 90 * i / n)
                pts.append((sx * c + R * math.cos(a), sy * c + R * math.sin(a), math.cos(a), math.sin(a)))
        return pts

    def draw(m):
        base = outline(m, 0)
        m.grid([[V(x + nx * d, y + ny * d, z) for d, z in prof] for x, y, nx, ny in base], "blue", closed=True, caps=False, loop=True)
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            k = (half - rc) + (rc + t / 2) * .7071
            m.post(sx * k, sy * k, hc, hc + .32, .045, "blue", "red")
        # the sand: rings of the inner outline closing toward the middle, heaped a little
        shrink = (1.0, .72, .45, .2)
        rings = [[V(x * s, y * s, top + .035 * (1 - s * s)) for x, y, _nx, _ny in outline(m, -.01)] for s in shrink]
        k, verts, faces, uvs = len(rings[0]), [], [], []
        for r in rings:
            verts += r
        verts.append(V(0, 0, top + .035))
        for i in range(len(rings) - 1):
            for j in range(k):
                faces.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))
        for j in range(k):
            faces.append(((len(rings) - 1) * k + j, (len(rings) - 1) * k + (j + 1) % k, len(verts) - 1))
        uvs = [[(verts[i].x / 1.2, verts[i].y / 1.2) for i in f] for f in faces]
        m.put(verts, faces, SAND, uvs)
    return {"": (draw, (0, 0, 0))}


def play_tower():
    return {"": (tower.build, (0, 0, 0))}


PIECES = {"PlayTowerNew": play_tower, "SwingSetNew": swing, "MerryGoRoundNew": merry_go_round, "SpringRiderNew": spring_rider,
          "SlideNew": slide, "SeesawNew": seesaw, "MonkeyBarsNew": monkey_bars, "ClimbingDomeNew": dome, "SandboxNew": sandbox}
