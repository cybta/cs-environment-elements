"""Lebanese Cedar: a thick fluted trunk with surface roots, wide flat limbs and layered pads of foliage.

The pads are dense (user, 2026-12-10, after a ChatGPT reference tree, ref/tree-gen in git history): every secondary branch carries
short arms fanned out to both sides, each with a herringbone of small arched spray cards (cedar-spray.png).
The trunk and every main limb get a shape guide, so the tree can be bent with splines afterwards (rig.py).
"""

import math
import random

import numpy as np

from .skeleton import GOLDEN_ANGLE, UP, Skeleton, Warp, horizontal, lerp, rot_z, smooth_joint


TRUNK = 0                # the trunk's shape guide


def grow_cedar(p, rng):
    H = p["height"]
    D = p["canopy"]
    r0 = p["trunk_radius"]
    density = p["density"]
    gnarl = 2.0 * p["gnarl"]             # 1.0 at the default setting
    fluting = p["fluting"]
    root_length = p["root_length"]
    bole = min(p["bole"], 0.6 * H)
    top = 0.78 * H                       # where the trunk dissolves into the top limbs
    card = D * 0.095                     # pad scale: sets the limb reach and the pad heights
    reach_max = max(D * 0.5 - 0.75 * card, 0.1 * D)
    sk = Skeleton(Warp(p, top))
    # The foliage draws from its own generator, so the trunk and limbs of a seed stay the same
    # whatever is done to the pads.
    leaf_rng = random.Random(p["seed"] * 7919 + 17)

    ph1, ph2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)

    def axis(z):
        t = max(z, 0.0) / top
        a = 0.35 * r0 * t * gnarl
        return np.array([math.sin(ph1 + 2.6 * t) * a, math.cos(ph2 + 2.1 * t) * a, z])

    def trunk_r(z):
        t = min(max(z / top, 0.0), 1.0)
        return r0 * (0.74 * (1.0 - 0.66 * t ** 1.2) + 0.26 * math.exp(-max(z, 0.0) / (0.05 * H)))

    n_limbs = max(4, round(15 * density))

    def limb_height(i):
        return lerp(bole, top * 0.97, (i / (n_limbs - 1)) ** 0.85)

    # Trunk strands: each one is a single chain that starts as a root tip, runs up the
    # outside of the trunk as a flute and then peels away as one of the main limbs.
    # They leave at different heights, spread over the lower 80% of the limbs.
    n_strands = min(p["strands"], n_limbs)
    span = 0.8 * (n_limbs - 1)
    strand_limbs = sorted({round(k * span / max(n_strands - 1, 1)) for k in range(n_strands)})
    slots = [k * 2.0 * math.pi / max(len(strand_limbs), 1) for k in range(len(strand_limbs))]
    rng.shuffle(slots)                   # neighbouring strands should not leave one after another
    turn = rng.uniform(0, 6.28)
    strand_az = {i: turn + slot + rng.uniform(-0.2, 0.2) for i, slot in zip(strand_limbs, slots)}
    last_peel = limb_height(strand_limbs[-1]) if strand_limbs else 0.0
    strand_scale = min(max(0.42 * math.sqrt(6.0 / max(len(strand_limbs), 1)), 0.3), 0.55)

    def strand_r(z):
        return trunk_r(z) * strand_scale

    def core_r(z):
        """The core shrinks behind the strands while they are attached, so they read as flutes."""
        if not strand_limbs:
            return trunk_r(z)
        attached = min(max((last_peel - z) / max(last_peel - bole, 1e-3), 0.0), 1.0)
        return trunk_r(z) * (1.0 - 0.25 * fluting * attached)

    def flute_point(az, z, phase):
        a = az + 0.2 * gnarl * math.sin(7.0 * z / top + phase)
        return axis(z) + np.array([math.cos(a), math.sin(a), 0.0]) * trunk_r(z) * (0.58 + 0.2 * fluting)

    def root(az, end, end_r):
        """A surface root running in to `end` on the trunk. Returns it tip first, without
        `end` itself, and adds its side forks to the skeleton."""
        out = np.array([math.cos(az), math.sin(az), 0.0])
        side = np.array([-out[1], out[0], 0.0])
        length = r0 * rng.uniform(1.5, 2.4) * root_length
        wiggle = rng.uniform(-0.25, 0.25)
        phase = rng.uniform(0, 6.28)
        low = -0.12 * r0

        def at(s):
            pos = end + out * (length * s) + side * (
                wiggle * length * s * s + math.sin(s * 5.0 + phase) * 0.06 * length * gnarl * s)
            pos[2] = low + (end[2] - low) * (1.0 - s) ** 1.6
            return pos, lerp(end_r, 0.07 * r0, s ** 0.7)

        n = 7
        for k, s in enumerate((3 / n, 5 / n)):       # on the root's own points, so the fork starts buried
            origin, radius = at(s)
            sign = 1.0 if (k == 0) == (wiggle > 0) else -1.0
            d = rot_z(out, sign * math.radians(rng.uniform(30.0, 55.0)))
            fork_length = length * ((1.0 - s) * rng.uniform(0.7, 1.0) + 0.15)
            pts, radii = [], []
            for u in (0.0, 0.35, 0.7, 1.0):
                pos = origin + d * (fork_length * u)
                pos[2] = lerp(origin[2], low, u ** 0.6)
                pts.append(pos)
                radii.append(radius * 0.55 * (1.0 - u) + 0.03 * r0 * u)
            sk.branch(pts, radii, 2)        # roots stay planted when the trunk is bent: no guide

        samples = [at(j / n) for j in range(n, 0, -1)]
        return [pos for pos, _ in samples], [radius for _, radius in samples]

    def strand_base(az, z0, phase):
        """The root and flute part of a strand, tip first, stopping just short of height z0, and
        how many of its points are root."""
        z_start = min(0.43 * r0, 0.5 * z0) if root_length > 0.0 else -0.25
        count = max(2, math.ceil((z0 - z_start) / (top / 12)) + 1)
        zs = [lerp(z_start, z0, k / (count - 1)) for k in range(count - 1)]
        pts = [flute_point(az, z, phase) for z in zs]
        radii = [strand_r(z) for z in zs]
        if root_length > 0.0:
            root_pts, root_radii = root(az, pts[0], radii[0])
            return root_pts + pts, root_radii + radii, len(root_pts)
        return pts, radii, 0

    # Shape guide 0 runs up the trunk: bending it bends the trunk and carries every limb along.
    sk.guide("Trunk", [axis(top * k / 4) for k in range(5)])

    # Trunk core, ending in a short tapered stub that the top limbs hide.
    zs = [-0.25] + [top * i / 12 for i in range(13)]
    pts = [axis(z) for z in zs]
    radii = [core_r(z) for z in zs]
    pts.append(axis(top) + np.array([0.0, 0.0, radii[-1] * 0.8]))
    radii.append(0.02)
    sk.branch(pts, radii, 0, bind=TRUNK)

    # Without strands the roots attach to the core instead.
    if not strand_limbs and root_length > 0.0:
        n_roots = rng.randint(5, 7)
        for i in range(n_roots):
            az = i * 2 * math.pi / n_roots + rng.uniform(-0.3, 0.3)
            end = np.array([math.cos(az) * 0.25 * r0, math.sin(az) * 0.25 * r0, 0.43 * r0])
            pts, radii = root(az, end, 0.5 * r0)
            sk.branch(pts + [end], radii + [0.5 * r0], 1, bind=[None] * len(pts) + [TRUNK])

    twig_r = 0.0028 * D                  # arm thickness at its base
    spray = 0.022 * D                    # spray card length added to every card (see spray_arm)

    def spray_arm(origin, direction, span, side_index, guide):
        """A short arm leaving `origin` to one side of `direction` (sides alternate with
        side_index), arching up and back down, with a herringbone of arched spray cards along it."""
        d = horizontal(direction)
        across = np.array([-d[1], d[0], 0.0]) * (1.0 if side_index % 2 == 0 else -1.0)
        e = horizontal(d * leaf_rng.uniform(0.22, 0.94) + across)
        arch = leaf_rng.uniform(0.13, 0.41)

        def arm(u):
            return origin + e * (span * u) + UP * (span * (arch * math.sin(3.0 * u) - 0.14 * u))

        sk.branch([arm(u) for u in (0.0, 0.45, 1.0)], [twig_r, twig_r * 0.6, twig_r * 0.15], 3, bind=guide)
        n_cards = max(3, round(6 * math.sqrt(density)))
        side = np.array([-e[1], e[0], 0.0])
        for z in range(n_cards):
            u = 0.06 + 0.91 * z / n_cards
            h = horizontal(e * 0.7 + side * ((-1) ** z) * leaf_rng.uniform(0.44, 1.25))
            size = span * leaf_rng.uniform(0.5, 0.8) * (1.0 - 0.43 * u) + spray
            pitch = math.radians(leaf_rng.uniform(-6.0, 14.0))
            flip = -1.0 if leaf_rng.random() < 0.5 else 1.0
            sk.leaf(arm(u), h * math.cos(pitch) + UP * math.sin(pitch),
                    (size * leaf_rng.uniform(0.75, 1.05) * flip, size, size),
                    roll=leaf_rng.uniform(-0.6, 0.6), bind=guide)

    for i in range(n_limbs):
        t = i / (n_limbs - 1)
        z0 = limb_height(i)
        strand = i in strand_az
        z_pad = lerp(bole + 0.07 * H, H - 0.75 * card, t)       # height of this limb's pad
        az = strand_az[i] if strand else i * GOLDEN_ANGLE + rng.uniform(-0.35, 0.35)
        reach = reach_max * lerp(1.0, 0.5, t ** 1.6) * (1.0 if i == 0 else rng.uniform(0.86, 1.0))
        rise = max(z_pad - z0, 0.0)
        out = np.array([math.cos(az), math.sin(az), 0.0])
        side = np.array([-out[1], out[0], 0.0])
        phase = rng.uniform(0, 6.28)
        if strand:
            base = flute_point(az, z0, phase)
            reach -= float(np.linalg.norm((base - axis(z0))[:2]))
        else:
            base = axis(z0)             # on the trunk axis: the swollen base stays inside the bark
        sway = reach * rng.uniform(0.03, 0.07) * gnarl
        base_r = trunk_r(z0) * lerp(0.42, 0.6, t)

        # Limb: leaves the trunk angled up, then flattens out; low limbs sag at the tip.
        n = 11
        limb, limb_r = [], []
        for j in range(n + 1):
            s = j / n
            ease = 1.0 - (1.0 - min(s / 0.6, 1.0)) ** 2
            pos = base + out * (reach * s) + side * (math.sin(s * 4.7 + phase) * sway * s)
            pos[2] = z0 + rise * ease - 0.08 * p["limb_droop"] * reach * s * s * (1.0 - t) \
                + math.sin(s * 9.0 + phase) * 0.012 * reach * s * gnarl
            limb.append(pos)
            # The base swells (flare) so the limb widens into the trunk instead of
            # leaving it as a cut cylinder.
            swell = 1.0 + 1.1 * p["flare"] * max(1.0 - s / 0.3, 0.0) ** 2
            limb_r.append(base_r * (0.92 * (1.0 - s) ** 0.9 + 0.08) * swell)
        if strand:
            pts, radii, rooted = strand_base(az, z0, phase)
            joint = len(pts)
            chain, chain_r = smooth_joint(pts + limb, radii + limb_r, joint)
            limb, limb_r = chain[joint:], chain_r[joint:]
        guide = sk.guide("Limb %02d" % (i + 1), [limb[round(k * n / 4)] for k in range(5)],
                         parent=("pin", TRUNK, limb[0]))
        if strand:                      # root and flute follow the trunk, the limb its own guide
            sk.branch(chain, chain_r, 0, bind=[None] * rooted + [TRUNK] * (joint - rooted) + [guide] * len(limb))
        else:
            sk.branch(limb, limb_r, 1, bind=guide)

        def limb_at(s):
            f = min(max(s, 0.0), 1.0) * n
            k = min(int(f), n - 1)
            return (limb[k] + (limb[k + 1] - limb[k]) * (f - k),
                    horizontal(limb[k + 1] - limb[k]),
                    lerp(limb_r[k], limb_r[k + 1], f - k))

        # Arms of sprays along the outer limb itself.
        for k in range(5):
            s = lerp(0.48, 1.0, (k + leaf_rng.uniform(0.1, 0.9)) / 5)
            origin, tangent, _ = limb_at(s)
            spray_arm(origin, tangent, reach * 0.28 * (1.2 - 0.5 * s), k + i, guide)

        # Secondary branches fan out sideways in the limb's plane to shape the pad.
        n_sec = max(3, round(lerp(9, 6, t) * math.sqrt(density)))
        for k in range(n_sec):
            s = lerp(0.22, 0.95, (k + rng.uniform(0.2, 0.8)) / n_sec)
            sign = 1.0 if (k + i) % 2 == 0 else -1.0
            origin, tangent, parent_r = limb_at(s)
            angle = sign * math.radians(rng.uniform(45.0, 75.0))
            length = reach * lerp(0.5, 0.2, (s - 0.22) / 0.73) * rng.uniform(0.8, 1.15)
            steps = 5
            pos = origin.copy()
            lift = 1.0 + 0.35 * p["flare"]
            sec, sec_r, sec_dir = [pos.copy()], [(parent_r * 0.55 + 0.012) * lift], []
            for j in range(steps):
                u = (j + 1) / steps
                d = rot_z(tangent, angle * (1.0 - 0.35 * u))
                pos = pos + d * (length / steps) + UP * (0.03 * length / steps)
                sec.append(pos.copy())
                sec_r.append(parent_r * 0.55 * (1.0 - u) ** 0.8 * (1.0 + 0.35 * p["flare"] * (1.0 - u) ** 2)
                             + 0.012)
                sec_dir.append(d)
            sk.branch(sec, sec_r, 2, bind=guide)

            # Arms fanned out to both sides along the branch, shorter towards its tip: the pad.
            n_arm = max(3, round(lerp(7, 5, t) * math.sqrt(density)))
            for j in range(n_arm):
                ta = (j + leaf_rng.uniform(0.15, 0.85)) / n_arm
                f = lerp(0.18, 1.0, ta) * steps
                q = min(int(f), steps - 1)
                origin = sec[q] + (sec[q + 1] - sec[q]) * (f - q)
                # Short outer branches still get wide arms: the pad is a broad plate, not a strip.
                span = (0.5 * length + 0.12 * reach) * leaf_rng.uniform(0.55, 0.9) * (1.0 - 0.45 * ta)
                spray_arm(origin, sec_dir[q], span, j + k, guide)
    return sk
