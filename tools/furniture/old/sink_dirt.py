"""A dirty old Belfast sink and its brass taps (user, 2026-12-08: "the sink should be dirty same for the faucets").

A recipe for appliance_dirt.make_dirty (net=...), aimed by kitchen_pieces.sink_dims (the basin object shares the sink
unit's origin, so object coordinates are unit coordinates):
  ceramic: a patchy grey-yellow film, grime in the inner corners (ambient occlusion), a rust / tea stain round the plug
           and under each spout with a trail between them, a grey water line low on the inner walls, splash runs on
           the inner back wall, fine crazing (Voronoi cracks), grubby runs down the outer apron, chips in the rim
           showing the buff fireclay;
  brass:   tarnished brown-dark, near black in the crevices, hand-polished on the crossheads, green verdigris round the
           foot and in the seams, chalky limescale crust at the spout mouths and the foot;
  iron:    the plug grate, rusty.
Metallic is baked too (verdigris and limescale are not metal).

    import sink_dirt, appliance_dirt
    appliance_dirt.make_dirty(basin_name, None, net=sink_dirt.net(kitchen_pieces.sink_dims()), tex_name=...)
"""
from appliance_dirt import G

IVORY = (0.80, 0.76, 0.66)                   # old fireclay glaze is never paper white
FILM = (0.60, 0.55, 0.45)
GRIME = (0.26, 0.23, 0.18)
STAIN = (0.42, 0.23, 0.09)
LIME = (0.84, 0.82, 0.76)
CRAZE = (0.38, 0.33, 0.27)
FIRECLAY = (0.58, 0.49, 0.38)
TARNISH = (0.19, 0.125, 0.05)
BLACKENED = (0.05, 0.04, 0.025)
VERDIGRIS = (0.28, 0.47, 0.39)


def _dist(g, pos, point, flat=True):
    """Distance from the shading point to `point` (in the XY plane when flat)."""
    sub = g.node("ShaderNodeVectorMath", operation="SUBTRACT")
    g._in(sub.inputs[0], pos)
    sub.inputs[1].default_value = point
    v = sub.outputs[0]
    if flat:
        mul = g.node("ShaderNodeVectorMath", operation="MULTIPLY")
        g._in(mul.inputs[0], v)
        mul.inputs[1].default_value = (1.0, 1.0, 0.0)
        v = mul.outputs[0]
    ln = g.node("ShaderNodeVectorMath", operation="LENGTH")
    g._in(ln.inputs[0], v)
    return ln.outputs["Value"]


def _common(g):
    tc = g.node("ShaderNodeTexCoord")
    pos = tc.outputs["Object"]
    xyz = g.node("ShaderNodeSeparateXYZ")
    g._in(xyz.inputs[0], pos)
    nrm = g.node("ShaderNodeSeparateXYZ")
    g._in(nrm.inputs[0], tc.outputs["Normal"])                     # object space: the unit may stand turned
    return pos, xyz.outputs, nrm.outputs


def _ao(g, dist):
    n = g.node("ShaderNodeAmbientOcclusion", samples=16, only_local=True)
    n.inputs["Distance"].default_value = dist
    return g.mr(n.outputs["AO"], 0.4, 0.97, 1.0, 0.0)


def _ceramic(g, d, base, rough):
    pos, (x, y, z), (nx, ny, nz) = _common(g)
    hw, t = d["sw"] / 2, d["t"]
    ax = g.math("ABSOLUTE", x)
    inside = g.math("MULTIPLY", g.mr(ax, hw - t + 0.002, hw - t + 0.012, 1.0, 0.0),
                    g.math("MULTIPLY", g.mr(y, d["sy0"] + t - 0.012, d["sy0"] + t - 0.002),
                           g.mr(y, d["sy1"] - t + 0.002, d["sy1"] - t + 0.012, 1.0, 0.0)))
    inside = g.math("MULTIPLY", inside, g.mr(z, d["zt"] - 0.02, d["zt"] - 0.008, 1.0, 0.0))
    floor = g.math("MULTIPLY", inside, g.mr(nz, 0.6, 0.9))
    low = g.math("MULTIPLY", inside, g.mr(z, d["floor"] + 0.01, d["floor"] + 0.09, 1.0, 0.0))
    big, mid, fine = g.noise(pos, 7.0, 5.0, 0.6), g.noise(pos, 24.0, 4.0), g.noise(pos, 140.0, 2.0)
    blot = g.mr(big, 0.4, 0.68)
    smap = g.node("ShaderNodeMapping")
    g._in(smap.inputs["Vector"], pos)
    smap.inputs["Scale"].default_value = (45.0, 45.0, 3.0)
    streak = g.mr(g.noise(smap.outputs["Vector"], 1.0, 3.0), 0.5, 0.7)

    # stains: round the plug, a spot under each spout, a trail from each spot to the plug (water runs there)
    dx, dy, _dz = d["drain"]
    stain = g.mr(_dist(g, pos, (dx, dy, 0.0)), 0.034, 0.1, 1.0, 0.0)
    splash = None
    for sx, sy, _sz in d["spouts"]:
        stain = g.math("MAXIMUM", stain, g.mr(_dist(g, pos, (sx, sy, 0.0)), 0.008, 0.06, 0.9, 0.0))
        for k in (0.25, 0.5, 0.75):
            px, py = sx + (dx - sx) * k, sy + (dy - sy) * k
            stain = g.math("MAXIMUM", stain, g.mr(_dist(g, pos, (px, py, 0.0)), 0.006, 0.034, 0.55, 0.0))
        band = g.mr(g.math("ABSOLUTE", g.math("SUBTRACT", x, sx)), 0.01, 0.05, 1.0, 0.0)
        splash = band if splash is None else g.math("MAXIMUM", splash, band)
    stain = g.math("MULTIPLY", g.math("MULTIPLY", stain, floor), g.mr(big, 0.25, 0.6, 0.55, 1.0))
    back_wall = g.math("MULTIPLY", inside, g.mr(ny, -0.85, -0.5, 1.0, 0.0))  # inner back face, looks -Y
    splash = g.math("MULTIPLY", g.math("MULTIPLY", splash, back_wall), g.math("MULTIPLY_ADD", streak, 0.6, 0.15))
    stain = g.math("ADD", stain, splash, clamp=True)

    grime = g.math("ADD", g.math("MULTIPLY", _ao(g, 0.035), 0.9), g.math("MULTIPLY", low, 0.6))
    grime = g.math("MULTIPLY", g.math("ADD", grime, 0.0, clamp=True), g.math("MULTIPLY_ADD", blot, 0.4, 0.6))
    apron = g.math("MULTIPLY", g.mr(ny, -0.85, -0.5, 1.0, 0.0), g.math("SUBTRACT", 1.0, inside))
    runs = g.math("MULTIPLY", g.math("MULTIPLY", streak, g.mr(z, d["zb"], d["zt"], 0.15, 1.0)), g.mr(big, 0.3, 0.7))
    grime = g.math("ADD", grime, g.math("MULTIPLY", apron, g.math("MULTIPLY_ADD", runs, 0.7, 0.12)), clamp=True)
    lime = g.math("MULTIPLY", g.math("MULTIPLY", low, g.mr(z, d["floor"] + 0.005, d["floor"] + 0.035, 1.0, 0.3)),
                  g.mr(mid, 0.35, 0.6))
    vor = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    g._in(vor.inputs["Vector"], pos)
    vor.inputs["Scale"].default_value = 70.0
    craze = g.math("MULTIPLY", g.mr(vor.outputs["Distance"], 0.0, 0.018, 1.0, 0.0),
                   g.math("MULTIPLY_ADD", g.mr(big, 0.35, 0.65), 0.6, g.math("MULTIPLY", inside, 0.25)))
    rim = g.math("MULTIPLY", g.mr(z, d["zt"] - 0.014, d["zt"] - 0.003), g.math("SUBTRACT", 1.0, inside))
    chip = g.math("MULTIPLY", g.mr(fine, 0.66, 0.7), g.math("MULTIPLY_ADD", rim, 0.9, 0.04))

    col = g.mix(g.math("MULTIPLY_ADD", blot, 0.3, 0.5), base, IVORY)
    col = g.mix(g.math("MULTIPLY", g.mr(mid, 0.25, 0.75), 0.55), col, FILM)
    col = g.mix(g.math("MULTIPLY", craze, 0.22), col, CRAZE)
    col = g.mix(grime, col, GRIME)
    col = g.mix(g.math("MULTIPLY", lime, 0.6), col, LIME)
    col = g.mix(stain, col, STAIN)
    col = g.mix(chip, col, FIRECLAY)
    r = g.lerp(g.math("MULTIPLY", g.mr(mid, 0.3, 0.7), 0.4), rough, 0.42)
    r = g.lerp(g.math("MULTIPLY", grime, 0.7), r, 0.65)
    r = g.lerp(lime, r, 0.8)
    r = g.lerp(g.math("MULTIPLY", stain, 0.6), r, 0.5)
    r = g.lerp(chip, r, 0.85)
    return col, r, 0.0


def _brass(g, d, base, rough):
    pos, (x, y, z), (nx, ny, nz) = _common(g)
    w = d["worktop"]
    big, mid, fine = g.noise(pos, 40.0, 5.0, 0.6), g.noise(pos, 120.0, 4.0), g.noise(pos, 400.0, 2.0)
    blot = g.mr(big, 0.35, 0.7)
    polished = g.mr(z, w + 0.14, w + 0.148)                       # the crossheads: hands keep them bright
    tarnish = g.math("MULTIPLY", g.math("MULTIPLY_ADD", blot, 0.4, 0.55), g.math("SUBTRACT", 1.0,
                                                                                 g.math("MULTIPLY", polished, 0.75)))
    crev = _ao(g, 0.012)
    foot = g.mr(z, w + 0.004, w + 0.016, 1.0, 0.0)
    verd = g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", foot, 0.8), g.math("MULTIPLY", crev, 0.55)),
                  g.mr(mid, 0.42, 0.62))
    verd = g.math("MULTIPLY", g.math("ADD", verd, 0.0, clamp=True), g.math("SUBTRACT", 1.0, polished))
    lime = g.math("MULTIPLY", g.mr(z, w + 0.0015, w + 0.006, 1.0, 0.0), 0.8)
    for sx, sy, sz in d["spouts"]:
        lime = g.math("MAXIMUM", lime, g.mr(_dist(g, pos, (sx, sy, sz), flat=False), 0.006, 0.02, 1.0, 0.0))
    lime = g.math("MULTIPLY", lime, g.mr(fine, 0.3, 0.55))
    col = g.mix(g.math("MULTIPLY", tarnish, 0.92), base, TARNISH)
    col = g.mix(g.math("MULTIPLY", crev, 0.85), col, BLACKENED)
    col = g.mix(verd, col, VERDIGRIS)
    col = g.mix(lime, col, LIME)
    r = g.lerp(g.math("MULTIPLY", tarnish, 0.8), rough, 0.62)
    r = g.lerp(g.math("MULTIPLY", polished, 0.6), r, 0.28)
    r = g.lerp(g.math("MAXIMUM", verd, lime), r, 0.9)
    dull = g.math("MAXIMUM", g.math("MAXIMUM", verd, lime), g.math("MULTIPLY", tarnish, 0.4))   # oxide: less shine
    metal = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", dull, 0.95))
    return col, r, metal


def _iron(g, d, base, rough):
    pos, _xyz, _n = _common(g)
    f = g.mr(g.noise(pos, 90.0, 4.0), 0.4, 0.62)
    col = g.mix(f, (0.06, 0.05, 0.045), (0.24, 0.12, 0.05))
    return col, g.lerp(f, 0.55, 0.85), g.lerp(f, 0.5, 0.1)


def net(dims):
    """The recipe for make_dirty, aimed by kitchen_pieces.sink_dims(...)."""
    def recipe(nt, base, rough, metal, mat_name, height):
        g = G(nt)
        n = mat_name.lower()
        if "brass" in n:
            return _brass(g, dims, base, rough)
        if "steel" in n or "iron" in n:
            return _iron(g, dims, base, rough)
        return _ceramic(g, dims, base, rough)
    recipe.metal = True
    return recipe
