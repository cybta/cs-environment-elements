"""Draws out/west_lot_<nn>_plan.json (lot_auto.py) as a top-down picture, 1 m = 25 px, for checking a planned yard
without rendering it: the fence outline, the cottage, gates with their swing, the road file's trees and rocks, the
pieces placed and the trees' canopies.

    python west/draw_plan.py 4 5 6        (-> out/west_lot_04_plan.png ...)
"""
import json
import os
import sys

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
S = 25
COLOURS = {"flowers": (220, 120, 170), "mail": (40, 40, 220), "item": (150, 100, 50), "ghost": (240, 236, 220)}


def draw(n):
    d = json.load(open(os.path.join(OUT, "west_lot_%02d_plan.json" % n)))
    xs = [p[0] for p in d["outline"]]
    ys = [p[1] for p in d["outline"]]
    x0, y1 = min(xs) - 2, max(ys) + 2
    w, h = int((max(xs) + 2 - x0) * S), int((y1 - min(ys) + 2) * S)
    im = Image.new("RGB", (w, h), (225, 215, 185))
    g = ImageDraw.Draw(im)

    def P(p):
        return ((p[0] - x0) * S, (y1 - p[1]) * S)
    g.polygon([P(p) for p in d["outline"]], outline=(90, 60, 30), width=3)
    b = d["body"]
    g.rectangle([P((b[0], b[3])), P((b[1], b[2]))], fill=(110, 130, 160))
    if d["steps"]:
        s = d["steps"]
        g.rectangle([P((s[0], s[3])), P((s[1], s[2]))], fill=(80, 90, 110))
    for o in d["openings"]:
        g.line([P(o["a"]), P(o["b"])], fill=(255, 255, 255), width=5)
        for hx, hy, r in o["leaves"]:
            g.ellipse([P((hx - r, hy + r)), P((hx + r, hy - r))], outline=(255, 255, 255))
    for name, x, y, r, c in d["near"]:
        g.ellipse([P((x - r, y + r)), P((x + r, y - r))], fill=(90, 90, 90))
        if c:
            g.ellipse([P((x - c / 2, y + c / 2)), P((x + c / 2, y - c / 2))], outline=(20, 90, 20), width=2)
    for label, kind, pts in d["items"]:
        g.polygon([P(p) for p in pts], fill=COLOURS.get(kind, COLOURS["item"]), outline=(0, 0, 0))
        cx, cy = sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4
        g.text(P((cx, cy)), label.replace("_old", "").replace("yard_", "")[:12], fill=(0, 0, 0))
    for x, y, c in d["trees"]:
        g.ellipse([P((x - c / 2, y + c / 2)), P((x + c / 2, y - c / 2))], outline=(0, 140, 0), width=3)
        g.ellipse([P((x - 0.2, y + 0.2)), P((x + 0.2, y - 0.2))], fill=(90, 60, 30))
    g.text((8, 8), "C%d %s  skipped: %s" % (n, d["cottage"], ", ".join(d["skipped"]) or "-"), fill=(0, 0, 0))
    path = os.path.join(OUT, "west_lot_%02d_plan.png" % n)
    im.save(path)
    print("drew", path)


for a in sys.argv[1:]:
    draw(int(a))
