"""The plantations' soil (user, 2026-12-06: Poly Haven's farm_soil, "it's more natural. for everything inside of the
plantations"): C_bed_soil (props/plantation_mats.py) on the raised beds, seed trays, pots, planters and planting beds.
CC0 from polyhaven.com, the 1K .blend zip; only its pictures are used (the .blend itself is from a newer Blender).

    blender -b --factory-startup --python tools/make_farm_soil_textures.py -- "<farm_soil_1k.blend.zip>"
-> cs_environment_elements/core/assets/neighborhood/farm_soil_{diff,nor,rough}.jpg
   (OpenGL normal map, as Godot and glTF expect; the displacement map is left out: games don't use it)
"""

import os
import shutil
import sys
import tempfile
import zipfile

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "cs_environment_elements", "core", "assets", "neighborhood")


def to_jpg(src, dst):
    img = bpy.data.images.load(src)
    img.colorspace_settings.name = "Non-Color"           # the stored values as they are
    out = bpy.data.images.new("out", *img.size, alpha=False)
    out.colorspace_settings.name = "Non-Color"
    out.pixels.foreach_set(img.pixels[:])
    out.filepath_raw = dst
    out.file_format = "JPEG"
    bpy.context.scene.render.image_settings.quality = 95
    out.save()


def main():
    z = sys.argv[sys.argv.index("--") + 1]
    tmp = tempfile.mkdtemp(prefix="farm_soil_")
    with zipfile.ZipFile(z) as f:
        f.extractall(tmp)
    t = os.path.join(tmp, "textures")
    shutil.copyfile(os.path.join(t, "farm_soil_diff_1k.jpg"), os.path.join(OUT, "farm_soil_diff.jpg"))
    to_jpg(os.path.join(t, "farm_soil_nor_gl_1k.exr"), os.path.join(OUT, "farm_soil_nor.jpg"))
    to_jpg(os.path.join(t, "farm_soil_rough_1k.exr"), os.path.join(OUT, "farm_soil_rough.jpg"))
    print("WROTE", [f for f in os.listdir(OUT) if f.startswith("farm_soil")])


main()
