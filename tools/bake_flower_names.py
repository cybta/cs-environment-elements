"""The named sheet of every flower in Nature > Bushes > Flowers: each kind's LOD0 rendered, then labelled.

    blender -b --factory-startup --python tools/bake_flower_names.py -- <folder for the single pictures>
    python tools/bake_flower_names.py <the same folder> <out.png>                     (Pillow: puts the sheet together)
"""

import os
import sys

NAMES = {          # kind: (name in the plugin, botanical name)
    "TULIP_RED": ("Red Tulips", "Tulipa"), "TULIP_YELLOW": ("Yellow Tulips", "Tulipa"),
    "HIBISCUS": ("Hibiscus", "Hibiscus rosa-sinensis"), "PETUNIA": ("Petunia", "Petunia x atkinsiana"),
    "HYDRANGEA_BLUE": ("Hydrangea, Blue", "Hydrangea macrophylla"), "HYDRANGEA_WHITE": ("Hydrangea, White", "Hydrangea arborescens"),
    "HYDRANGEA_PINK": ("Hydrangea, Pink", "Hydrangea macrophylla"), "ROSE": ("Pink Hibiscus Bush", "Hibiscus"),
    "LAVENDER": ("Lavender", "Lavandula"), "COREOPSIS": ("Coreopsis", "Coreopsis (tickseed)"),
    "GERANIUM": ("Geranium", "Pelargonium"), "MARIGOLD": ("Marigold", "Tagetes erecta"),
    "CLIMBING_ROSE": ("Pink Climber", "Hibiscus blooms"), "WISTERIA": ("Bougainvillea", "Bougainvillea glabra"),
    "VINE": ("Green Climber", "Leaves only"),
}


def render(folder):
    import bpy
    from mathutils import Vector
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import cs_environment_elements as pkg
    pkg.register()
    from cs_environment_elements.nature import flower_plants as fp, flowers
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.transparent_max_bounces = 64, 32
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = .75
    sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
    sun.data.energy, sun.rotation_euler = 1.8, (.75, .2, .5)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type = "ORTHO"
    for o in (sun, cam):
        sc.collection.objects.link(o)
    sc.camera = cam
    for k in NAMES:
        if k not in fp.PLANTS:
            print("NAMES not in the plugin:", k)
            continue
        P = flowers.parts([(k, 0, 0, 0.0, 1.0, 4)], 0)
        me = P.mesh(k)
        for m in flowers.materials():
            me.materials.append(m)
        me.normals_split_custom_set([tuple(n) for f in P.nors for n in f])
        ob = bpy.data.objects.new(k, me)
        sc.collection.objects.link(ob)
        lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
        hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
        mid = Vector([(a + b) / 2 for a, b in zip(lo, hi)])
        cam.location = mid + Vector((0, -6, 2.2))
        cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = max(hi[0] - lo[0], (hi[2] - lo[2]) + .35 * (hi[1] - lo[1])) * 1.06
        sc.render.filepath = os.path.join(folder, k + ".png")
        bpy.ops.render.render(write_still=True)
        print("NAMES", k, "%d x %d cm" % (round(100 * (hi[0] - lo[0])), round(100 * hi[2])), sum(len(f) - 2 for f in P.faces))
        with open(os.path.join(folder, k + ".txt"), "w") as f:
            f.write("%d x %d cm" % (round(100 * (hi[0] - lo[0])), round(100 * hi[2])))
        bpy.data.objects.remove(ob)


def sheet(folder, out):
    from PIL import Image, ImageDraw, ImageFont
    font = lambda n, s: ImageFont.truetype("C:/Windows/Fonts/" + n, s)
    kinds = [k for k in NAMES if os.path.exists(os.path.join(folder, k + ".png"))]
    cols, w, h, top = 5, 420, 470, 120
    rows = -(-len(kinds) // cols)
    im = Image.new("RGB", (cols * w + 40, top + rows * h + 40), (246, 244, 239))
    d = ImageDraw.Draw(im)
    d.text((40, 34), "Flowers in the plugin", font=font("segoeuib.ttf", 46), fill=(40, 52, 40))
    d.text((im.width - 40, 56), "Nature > Bushes > Flowers", font=font("segoeui.ttf", 26), fill=(110, 118, 108), anchor="ra")
    for i, k in enumerate(kinds):
        x, y = 20 + i % cols * w, top + i // cols * h
        d.rounded_rectangle([x + 10, y + 8, x + w - 10, y + h - 12], 18, fill=(255, 255, 255), outline=(224, 222, 214), width=2)
        pic = Image.open(os.path.join(folder, k + ".png")).convert("RGBA").resize((330, 330), Image.LANCZOS)
        im.paste(pic, (x + (w - 330) // 2, y + 20), pic)
        name, latin = NAMES[k]
        d.text((x + w / 2, y + 358), name, font=font("segoeuib.ttf", 30), fill=(38, 46, 38), anchor="ma")
        d.text((x + w / 2, y + 396), latin, font=font("segoeuii.ttf", 21), fill=(112, 118, 110), anchor="ma")
        size = open(os.path.join(folder, k + ".txt")).read()
        d.text((x + w / 2, y + 424), size, font=font("segoeui.ttf", 18), fill=(150, 152, 146), anchor="ma")
    im.save(out)
    print("wrote", out, len(kinds))


try:
    import bpy      # noqa: F401
    render(sys.argv[sys.argv.index("--") + 1])
except ImportError:
    sheet(sys.argv[1], sys.argv[2])
