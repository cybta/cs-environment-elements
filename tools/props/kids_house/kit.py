"""Small mesh kit: boxes, prisms and planks that map themselves onto the trim sheet."""
import random
import bpy
from mathutils import Vector
import layout as L

PAD = 3.0                       # px kept clear of a strip's edge (mip bleeding)
MAT_TRIM, MAT_CUT, MAT_GLASS = 0, 1, 2


def strip_v(name, pad=PAD):
    y0, n, p = L.STRIPS[name]
    return (y0 + pad) / L.SIZE, (y0 + n * p - pad) / L.SIZE


class Mesh:
    def __init__(self, seed=1):
        self.v, self.f, self.uv, self.m, self.smooth = [], [], [], [], []
        self.r = random.Random(seed)
        self.panel_off = {}            # grain offset of the last wall panel, per strip

    # ------------------------------------------------------------ raw faces
    def face(self, pts, uvs, mat=MAT_TRIM, smooth=False):
        i = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(list(range(i, i + len(pts))))
        self.uv += [tuple(u) for u in uvs]
        self.m.append(mat)
        self.smooth.append(smooth)

    def poly(self, pts, strip, u_dir, v_dir=None, rows=None, v0=None, flip=False, mat=MAT_TRIM):
        """Flat polygon; U runs along u_dir at true scale.
        v_dir None: the strip's full height is stretched over the polygon.
        v_dir set: true scale, v0 is the world coordinate that sits on the strip's bottom."""
        pts = [Vector(p) for p in pts]
        if flip:
            pts.reverse()
        u_dir = Vector(u_dir).normalized()
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        for k in range(1, len(pts) - 1):
            n = (pts[k] - pts[0]).cross(pts[k + 1] - pts[0])
            if n.length > 1e-9:
                break
        off = self.r.random()
        us = [p.dot(u_dir) * L.PPM / L.SIZE + off for p in pts]
        if v_dir is None:
            w = n.normalized().cross(u_dir)
            vs = [p.dot(w) for p in pts]
            lo, hi = min(vs), max(vs)
            a, b = strip_v(strip)
            y0, _, p_ = L.STRIPS[strip]
            vs = [a + (b - a) * (x - lo) / max(hi - lo, 1e-9) for x in vs]
        else:
            w = Vector(v_dir).normalized()
            y0, _, _ = L.STRIPS[strip]
            a, b = strip_v(strip, 1.0)
            vs = [min(b, max(a, (y0 + (p.dot(w) - v0) * L.PPM) / L.SIZE)) for p in pts]
        self.face(pts, list(zip(us, vs)), mat)

    # ------------------------------------------------------------ solids
    def hexa(self, c, strip, grain, skip=(), strips=None):
        """Box from 8 corners c[x][y][z]. grain = axis (0/1/2) the wood runs along.
        skip: faces to leave out, e.g. '-z', '+y'."""
        axes = [(c[1][0][0] - c[0][0][0]), (c[0][1][0] - c[0][0][0]), (c[0][0][1] - c[0][0][0])]
        quads = {
            '-x': [c[0][1][0], c[0][0][0], c[0][0][1], c[0][1][1]],
            '+x': [c[1][0][0], c[1][1][0], c[1][1][1], c[1][0][1]],
            '-y': [c[0][0][0], c[1][0][0], c[1][0][1], c[0][0][1]],
            '+y': [c[1][1][0], c[0][1][0], c[0][1][1], c[1][1][1]],
            '-z': [c[0][1][0], c[1][1][0], c[1][0][0], c[0][0][0]],
            '+z': [c[0][0][1], c[1][0][1], c[1][1][1], c[0][1][1]],
        }
        for name, q in quads.items():
            if name in skip:
                continue
            ax = 'xyz'.index(name[1])
            u = axes[grain]
            if ax == grain:                       # end grain: run along the longer side
                o = [k for k in range(3) if k != ax]
                u = axes[o[0]] if axes[o[0]].length > axes[o[1]].length else axes[o[1]]
            self.poly(q, (strips or {}).get(name, strip), u)

    def box(self, lo, hi, strip, grain=None, skip=(), strips=None):
        lo, hi = Vector(lo), Vector(hi)
        c = [[[Vector((x, y, z)) for z in (lo.z, hi.z)] for y in (lo.y, hi.y)] for x in (lo.x, hi.x)]
        if grain is None:
            d = hi - lo
            grain = max(range(3), key=lambda k: d[k])
        self.hexa(c, strip, grain, skip, strips)

    def prism(self, prof, ext, strip, u_dir=None, caps=True, side_strip=None, skip=()):
        """Extrude the flat profile (3D points) by vector ext. Sides: one quad per edge."""
        prof = [Vector(p) for p in prof]
        ext = Vector(ext)
        n = Vector()
        for k in range(1, len(prof) - 1):
            n += (prof[k] - prof[0]).cross(prof[k + 1] - prof[0])
        if n.dot(ext) > 0:
            prof.reverse()
        u_dir = Vector(u_dir) if u_dir is not None else None
        if caps:
            e = u_dir or (prof[1] - prof[0])
            if 'back' not in skip:
                self.poly([p + ext for p in reversed(prof)], strip, e)
            self.poly(prof, strip, e)
        k = len(prof)
        for i in range(k):
            if i in skip:
                continue
            a, b = prof[i], prof[(i + 1) % k]
            q = [b, a, a + ext, b + ext]
            side = b - a
            self.poly(q, side_strip or strip, side if side.length > ext.length else ext)

    # ------------------------------------------------------------ walls
    def wall(self, x_dir, origin, outward, width, z0, z1, thick, holes, siding_z0, inside=True, reveal="white_s"):
        """Rectangular wall with rectangular holes (a0, a1, z0, z1) measured along x_dir from origin.
        Outside = siding, split where the 8-board strip repeats; inside = pale boards."""
        x_dir, outward, o = Vector(x_dir), Vector(outward), Vector(origin)
        rep = L.STRIPS["siding"][1] * .1
        irep = L.STRIPS["deck"][1] * .09
        self._panel(x_dir, o, outward, width, z0, z1, holes, "siding", siding_z0, rep)
        if inside:
            self._panel(x_dir, o - outward * thick, -outward, width, z0, z1, holes, "deck", z0, irep)
        for a0, a1, b0, b1 in holes:
            P = lambda a, b, t: o + x_dir * a + Vector((0, 0, b)) - outward * (t * thick)
            for p, q in (((a0, b0), (a1, b0)), ((a1, b0), (a1, b1)), ((a1, b1), (a0, b1)), ((a0, b1), (a0, b0))):
                quad = [P(*p, 0), P(*q, 0), P(*q, 1), P(*p, 1)]
                centre = P((a0 + a1) / 2, (b0 + b1) / 2, .5)
                nn = (quad[1] - quad[0]).cross(quad[2] - quad[0])
                self.poly(quad, reveal, quad[1] - quad[0], flip=nn.dot(centre - quad[0]) < 0)

    def _panel(self, x_dir, o, n, width, z0, z1, holes, strip, zref, rep):
        zs = {z0, z1} | {h[2] for h in holes} | {h[3] for h in holes}
        k = zref
        while k < z1 - 1e-6:
            if k > z0 + 1e-6:
                zs.add(k)
            k += rep
        zs = sorted(z for z in zs if z0 - 1e-6 <= z <= z1 + 1e-6)
        off = self.r.random()
        self.panel_off[strip] = off
        for b0, b1 in zip(zs[:-1], zs[1:]):
            mid = (b0 + b1) / 2
            cuts = sorted([(h[0], h[1]) for h in holes if h[2] < mid < h[3]])
            spans, x = [], 0.0
            for c0, c1 in cuts:
                spans.append((x, c0))
                x = c1
            spans.append((x, width))
            base = zref + rep * int((mid - zref) // rep)
            for s0, s1 in spans:
                if s1 - s0 < 1e-6:
                    continue
                pts = [o + x_dir * s + Vector((0, 0, b)) for s, b in ((s0, b0), (s1, b0), (s1, b1), (s0, b1))]
                fl = (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(n) < 0
                keep = self.r.random
                self.r.random = lambda: off              # grain continuous across the pieces
                self.poly(pts, strip, x_dir, (0, 0, 1), v0=base, flip=fl)
                self.r.random = keep

    # ------------------------------------------------------------ output
    def build(self, name, coll, mats, origin=(0, 0, 0)):
        me = bpy.data.meshes.new(name)
        o = Vector(origin)
        me.from_pydata([tuple(Vector(p) - o) for p in self.v], [], self.f)
        uvl = me.uv_layers.new(name="UVMap")
        for i, u in enumerate(self.uv):
            uvl.data[i].uv = u
        used = sorted(set(self.m))
        for k in used:
            me.materials.append(mats[k])
        for p, k, s in zip(me.polygons, self.m, self.smooth):
            p.material_index = used.index(k)
            p.use_smooth = s
        me.validate()
        me.update()
        ob = bpy.data.objects.new(name, me)
        ob.location = o
        coll.objects.link(ob)
        return ob


def tri_count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


# ---------------------------------------------------------------- materials
def _new(name):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def image(path, noncolor=False):
    img = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        img.colorspace_settings.name = 'Non-Color'
    return img


def mat_textured(name, diff, nor=None, rough=.72, cutout=False, two_sided=False):
    m, b = _new(name)
    t = m.node_tree
    n = t.nodes.new('ShaderNodeTexImage')
    n.image, n.location = image(diff), (-500, 300)
    t.links.new(n.outputs['Color'], b.inputs['Base Color'])
    if cutout:
        n.image.alpha_mode = 'CHANNEL_PACKED'
        g = t.nodes.new('ShaderNodeMath')               # exports as glTF alphaMode MASK
        g.operation, g.location = 'GREATER_THAN', (-220, 60)
        g.inputs[1].default_value = .5
        t.links.new(n.outputs['Alpha'], g.inputs[0])
        t.links.new(g.outputs[0], b.inputs['Alpha'])
    if nor:
        nn = t.nodes.new('ShaderNodeTexImage')
        nn.image, nn.location = image(nor, True), (-700, -150)
        mp = t.nodes.new('ShaderNodeNormalMap')
        mp.location = (-380, -150)
        t.links.new(nn.outputs['Color'], mp.inputs['Color'])
        t.links.new(mp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = .35
    m.use_backface_culling = not two_sided
    return m


def mat_plain(name, srgb, rough=.5, alpha=1.0, metal=0.0, emit=0.0):
    """emit > 0: a pure glow, black base so daylight does not wash it out."""
    m, b = _new(name)
    col = [pow(((c / 255) + .055) / 1.055, 2.4) if c > 10 else c / 255 / 12.92 for c in srgb] + [1]
    b.inputs['Base Color'].default_value = col
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = col
        b.inputs['Base Color'].default_value = (0, 0, 0, 1)
        b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        m.surface_render_method = 'BLENDED'
    m.use_backface_culling = True
    m.diffuse_color = col
    return m
