"""Materials of the plantation props (props/plantation.py: the gable greenhouse, the lean-to greenhouse and the raised
beds), added to core/neighborhood_materials' recipes so nm.ensure() builds and reuses them like the houses' own.

The builders put faces in slots by the index constants below; compact() keeps only the slots a build used.
Textures: tools/make_greenhouse_textures.py (polycarbonate sheet, solar panel); the soil is the world's dirt, darker.
"""

from ..core import neighborhood_materials as nm

NAMES = [
    "C_villa_cladding",        # WOOD: honey oak boards, mapped one board per member (pergola_build.oak_slat)
    "C_bed_soil",              # SOIL
    "C_leaf_green",            # LEAF
    "C_leaf_dark",             # LEAF_DARK
    "C_leaf_light",            # LEAF_LIGHT: lettuce
    "C_flower_yellow",         # FLOWER_Y
    "C_flower_orange",         # FLOWER_O
    "C_tray_black",            # TRAY: seed trays
    "C_terracotta",            # POT
    "C_polycarbonate",         # POLY: twin-wall sheet, see-through
    "C_greenhouse_glass",      # GLASS: clear, see-through (the houses' window glass shows as a sheet in EEVEE)
    "C_solar_panel",           # SOLAR
    "C_gutter",                # ALU: light metal (panel frames, ridge cap, flashing)
    "C_villa_trim",            # DARK: anthracite steel (hinges, handles)
    "C_stone",                 # STONE: stepping stones
]
(WOOD, SOIL, LEAF, LEAF_DARK, LEAF_LIGHT, FLOWER_Y, FLOWER_O, TRAY, POT, POLY, GLASS, SOLAR, ALU, DARK,
 STONE) = range(len(NAMES))

# The far look of the see-through panels (buildings/lod.py "lod_mat"): opaque, so the culled-away inside does not
# show as a hole; tinted by the plants a greenhouse is full of
POLY_LOD = "C_polycarbonate_lod"
GLASS_LOD = "C_greenhouse_glass_lod"


def _plain(base, rough):
    return lambda n: nm._new(n, base, rough)[0]


def _polycarbonate(name):
    """Milky twin-wall polycarbonate: the sheet picture's colour and alpha (ribs along V), blended, two-sided."""
    mat, nt, bsdf = nm._new(name, (0.88, 0.92, 0.9), 0.3, diffuse=(0.85, 0.9, 0.88, 0.5))
    img = nm._image("polycarbonate_diff.png", False)
    if img is not None:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        coord.location = (-900, 0)
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.location = (-700, 0)
        mapping.inputs["Scale"].default_value = (2.0, 2.0, 1.0)          # the picture is 0.5 m square
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (-450, 0)
        nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Alpha"].default_value = 0.45
    if hasattr(mat, "surface_render_method"):      # 4.2+
        mat.surface_render_method = "BLENDED"
    else:
        mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    return mat


def _clear_glass(name):
    """Greenhouse glass: clear and faintly green-blue, mostly see-through (alpha), glossy, two-sided."""
    mat, nt, bsdf = nm._new(name, (0.8, 0.9, 0.92), 0.04, diffuse=(0.75, 0.88, 0.92, 0.2))
    bsdf.inputs["Alpha"].default_value = 0.16
    if hasattr(mat, "surface_render_method"):      # 4.2+
        mat.surface_render_method = "BLENDED"
    else:
        mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    return mat


nm.RECIPES.setdefault("C_bed_soil", dict(tex="world_dirt", scale=0.5, base=(0.1, 0.07, 0.045), rough=0.95,
                                         tint=(0.5, 0.4, 0.33)))
nm.RECIPES.setdefault("C_solar_panel", dict(tex="solar_panel", base=(0.03, 0.05, 0.12), rough=0.12, matt=True))
for _k, _f in {
    "C_leaf_green": _plain((0.09, 0.25, 0.035), 0.65),
    "C_leaf_dark": _plain((0.035, 0.12, 0.025), 0.7),
    "C_leaf_light": _plain((0.24, 0.48, 0.07), 0.6),
    "C_flower_yellow": _plain((0.95, 0.6, 0.02), 0.7),
    "C_flower_orange": _plain((0.9, 0.28, 0.015), 0.7),
    "C_tray_black": _plain((0.015, 0.015, 0.015), 0.5),
    "C_terracotta": _plain((0.5, 0.19, 0.08), 0.85),
    "C_polycarbonate": _polycarbonate,
    "C_greenhouse_glass": _clear_glass,
    POLY_LOD: _plain((0.6, 0.66, 0.6), 0.35),
    GLASS_LOD: _plain((0.12, 0.17, 0.13), 0.08),
}.items():
    nm._SPECIAL.setdefault(_k, _f)


def compact(parts):
    """Renumber the faces of every Parts in `parts` to the slots they use -> those slots' material names."""
    used = sorted({m for P in parts for m in P.mats})
    remap = {m: i for i, m in enumerate(used)}
    for P in parts:
        P.mats = [remap[m] for m in P.mats]
    return [NAMES[m] for m in used]
