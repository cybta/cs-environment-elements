"""Textures for build_mailbox.py, into props/assets/street/textures (values written as sRGB like the other scripts).

  mailbox_galv_rust_diff.jpg   galvanised sheet gone heavily to rust from the top down (1st photo)
  mailbox_galv_diff.jpg        dull galvanised, rust streaks down from the top and along the front edge (3rd photo)
  mailbox_black_diff.jpg       black paint faded to grey, rusting through at the bottom and the front (2nd photo)
  mailbox_digits.png           mailbox_geom.CHARS (0-9, A-Z, - #) on an 8 x 5 grid (1024 x 800): black on white
                               stickers, a little grimy

Box UVs (build_mailbox.py): U along the length (0 = the front), V round the profile (0 and 1 = the bottom edges, 0.5 =
the top), so rust runs down V on both sides. The door and the back use U 0.4-0.7, V 0.05-0.43 (rustier at the top).
Call make_all(out_dir, chars, cols, rows).
"""
import math
import os

import numpy as np
import bpy

N = 1024


def fbm(seed, beta=2.0, stretch=1.0, lo=2.0):
    """Tileable fractal noise 0..1; stretch > 1: streaks along V (narrow across U)."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(N) * N
    fx, fy = np.meshgrid(f / stretch, f)
    r = np.sqrt(fx ** 2 + fy ** 2)
    r[0, 0] = 1
    amp = 1 / np.maximum(r, lo) ** (beta / 2)
    amp[0, 0] = 0
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * amp))
    return (n - n.min()) / (n.max() - n.min())


def sm(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def col(c):
    return np.array(c, np.float32)[None, None, :]


def lerp(a, b, t):
    return a + (b - a) * t[..., None]


def save(path, arr, fmt="JPEG"):
    h, w = arr.shape[:2]
    if arr.shape[2] == 3:
        arr = np.dstack((arr, np.ones((h, w), np.float32)))
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = path, fmt
    img.save()
    bpy.data.images.remove(img)
    print("saved", path)


V, U = (np.mgrid[0:N, 0:N] + 0.5) / N          # rows = V, columns = U


def rust_colour(seed):
    fine = fbm(seed, 1.2)
    c = lerp(col((0.27, 0.12, 0.055)), col((0.6, 0.29, 0.11)), sm(0.3, 0.75, fine))
    return c * (0.85 + 0.25 * fbm(seed + 1, 1.0))[..., None]


def rust_mask(seed, amount):
    """Where the metal has rusted: from the top (V 0.5) down in streaks, along the front edge, at the bottom."""
    top = 1 - np.abs(V - 0.5) * 2
    streak = fbm(seed, 2.0, stretch=6.0)
    blot = fbm(seed + 1, 2.2)
    m = top * 0.9 + streak * 0.6 + blot * 0.35
    m += sm(0.07, 0.0, U) * 0.45 + sm(0.04, 0.0, np.minimum(V, 1 - V)) * 0.35
    return sm(1.55 - amount, 1.75 - amount, m)


def galvanised(seed):
    spangle = fbm(seed, 0.6)
    c = col((0.62, 0.63, 0.62)) * (0.9 + 0.14 * spangle)[..., None]
    return lerp(c, col((0.48, 0.47, 0.44)), sm(0.4, 0.8, fbm(seed + 2, 2.0)) * 0.6)      # dull, dirty patches


def boxes(out):
    for name, base, amount, seed in (("mailbox_galv_rust_diff.jpg", "galv", 0.55, 11),
                                     ("mailbox_galv_diff.jpg", "galv", 0.2, 21),
                                     ("mailbox_black_diff.jpg", "black", 0.3, 31)):
        if base == "galv":
            c = galvanised(seed)
        else:
            fade = sm(0.45, 0.85, fbm(seed + 3, 2.4))
            c = lerp(col((0.055, 0.055, 0.06)), col((0.3, 0.28, 0.3)), fade * 0.8)       # sun-faded to grey-violet
        m = rust_mask(seed, amount)
        halo = np.clip(sm(0.0, 0.5, rust_mask(seed, amount + 0.25)) - m, 0, 1)           # brown stain round the rust
        c = lerp(c, col((0.36, 0.25, 0.17)), halo * 0.45)
        c = lerp(c, rust_colour(seed + 5), m)
        save(os.path.join(out, name), c)


def digits(out, chars, cols, rows):
    """Renders `chars` with Blender's own font on a cols x rows grid, then puts each on a grimy white sticker."""
    cw, ch = 128, 160
    sc = bpy.data.scenes.new("DigitAtlas")
    world = bpy.data.worlds.new("DigitWorld")
    world.color = (1, 1, 1)
    sc.world = world
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "FLAT"
    sc.display.shading.color_type = "OBJECT"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = cols * cw, rows * ch
    sc.render.film_transparent = False
    cell_h = ch / cw                                         # in units of a cell's width
    for k, c in enumerate(chars):
        cu = bpy.data.curves.new(f"Char{k}", "FONT")
        cu.body, cu.align_x, cu.align_y = c, "CENTER", "CENTER"
        cu.size = 0.85                                       # (a bold offset breaks some glyphs' fill)
        ob = bpy.data.objects.new(f"Char{k}", cu)
        ob.location = (-(cols - 1) / 2 + k % cols, ((rows - 1) / 2 - k // cols) * cell_h, 0)
        ob.color = (0, 0, 0, 1)
        sc.collection.objects.link(ob)
    cam = bpy.data.objects.new("DigitCam", bpy.data.cameras.new("DigitCam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", float(cols)
    cam.location = (0, 0, 5)
    sc.collection.objects.link(cam)
    sc.camera = cam
    tmp = os.path.join(out, "_digits_render.png")
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True, scene=sc.name)
    img = bpy.data.images.load(tmp)
    w, h = img.size
    ink = 1 - np.array(img.pixels[:], np.float32).reshape(h, w, 4)[..., 0]           # 1 where the character is
    bpy.data.images.remove(img)
    os.remove(tmp)
    fat = ink.copy()                                         # bolder strokes: grow the ink by 4 px
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            if dx * dx + dy * dy <= 16:
                fat = np.maximum(fat, np.roll(np.roll(ink, dy, 0), dx, 1))
    ink = fat
    bpy.data.scenes.remove(sc)
    ys, xs = (np.mgrid[0:h, 0:w] + 0.5)
    cx, cy = (xs % cw) / cw, (ys % ch) / ch
    edge = np.minimum(np.minimum(cx, 1 - cx), np.minimum(cy, 1 - cy))
    dirt = fbm(4, 1.6)[:h, :w]
    paper = 0.93 - 0.1 * sm(0.07, 0.0, edge) - 0.08 * sm(0.6, 1.0, dirt)
    c = np.dstack([paper * k for k in (1.0, 0.985, 0.95)])
    c = lerp(c, col((0.04, 0.04, 0.045)), np.clip(ink, 0, 1))
    c = lerp(c, col((0.25, 0.25, 0.25)), sm(0.012, 0.0, edge))                     # the sticker's cut edge
    save(os.path.join(out, "mailbox_digits.png"), c, "PNG")


def make_all(out, chars, cols, rows):
    os.makedirs(out, exist_ok=True)
    boxes(out)
    digits(out, chars, cols, rows)
