"""Realistic front-garden shrubs for a generated villa (user, 2026-12-02: the villas' low-poly blobs and cones are not
acceptable, Villa 3's leaf-card shrubs are the look). villa_dress._front_garden keeps the old blob / cone shapes only as clay
pots (<villa>_ShrubPots) and records one spot per plant in root["shrub_spots"] (JSON); grow() then builds a nature/shrubs.py
shrub from every spot, parented to the villa root, in the collection "<villa> Front Garden" under the villa's own.
"""
import json
import math

import bpy

SPOTS = "shrub_spots"


def record(root, spots):
    """spots: [{kind, x, y, z, width, height, light}] in the root's local space (z = the plant's foot)."""
    if spots:
        root[SPOTS] = json.dumps(spots)


def grow(context, root, coll):
    """Build the recorded shrubs (nothing when there are none). Called after the building, its ground lift and its LODs."""
    from ..core import naming
    from ..nature import shrubs
    spots = json.loads(root.get(SPOTS, "[]"))
    if not spots:
        return 0
    g = context.scene.cs_shrub
    sub = bpy.data.collections.new(f"{root.name} Front Garden")
    coll.children.link(sub)
    lift = float(root.get("ground_lift", 0.0))
    for k, sp in enumerate(spots, 1):
        for key in list(g.bl_rna.properties.keys()):
            if key not in ("rna_type", "name") and not g.bl_rna.properties[key].is_readonly:
                g.property_unset(key)
        g.kind, g.width, g.height = sp["kind"], round(sp["width"], 2), round(sp["height"], 2)
        g.leaf, g.light, g.seed = 6.0, bool(sp.get("light")), k
        cursor = context.scene.cursor.location.copy()
        context.scene.cursor.location = (0, 0, 0)
        sh, _info = shrubs.build(context, g, name=naming.next_name("shrub"))
        context.scene.cursor.location = cursor
        old = sh.users_collection[0]
        for o in [sh] + list(sh.children_recursive):
            for c in list(o.users_collection):
                c.objects.unlink(o)
            sub.objects.link(o)
        if not old.objects and not old.children:
            bpy.data.collections.remove(old)
        sh.parent = root
        sh.location = (sp["x"], sp["y"], sp["z"] + lift)
        sh.rotation_euler.z = math.radians((k * (47 if sp["kind"] == "ROUND" else 61)) % 360)
    return len(spots)
