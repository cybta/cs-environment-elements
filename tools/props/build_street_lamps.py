"""The modern bridge's street lamp as placeable props (user, 2026-11-29: "the street lamps used on the bridge as
individual lamps"). Same geometry as the bridge (buildings/bridge_modern.street_lamp) and the same materials.

  StreetLampBridge        8 m round steel pole, one arm reaching 2 m out to -Y (over the road), flat dark head
  StreetLampBridgeDouble  the same with a second arm to +Y (a median / plaza lamp)

Origin: the pole's foot on the ground. Slots: 0 C_bridge_steel (galvanised pole and arm), 1 C_villa_trim (base
plate, head), 2 C_lamp_glow (the lens under the head).

Saves cs_environment_elements/props/assets/lamps/street_lamps.blend and, unless RENDER=0, render/street_lamps.png.
Headless:  blender -b --factory-startup --python build_street_lamps.py
"""
import os
import sys

import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pkg_props as pp   # noqa: E402
from cs_environment_elements.buildings import bridge_modern as bmod   # noqa: E402

MATS = ["C_bridge_steel", "C_villa_trim", "C_lamp_glow"]

obs = []
for name, double in (("StreetLampBridge", False), ("StreetLampBridgeDouble", True)):
    P = pp.parts(7)
    bmod.street_lamp(P, P.rng, Vector((0, 0, 0)), Vector((0, -1, 0)), Vector((1, 0, 0)), double, mats=(0, 1, 2))
    obs.append(pp.to_object(P, name, MATS))

pp.save(os.path.join(pp.ASSETS, "lamps", "street_lamps.blend"))

if os.environ.get("RENDER", "1") != "0":
    obs[1].location.x = 3.0
    pp.render([("street_lamps.png", (9.0, -11.0, 3.5), (1.5, -0.5, 4.2), 30),
               ("street_lamps_head.png", (3.5, -4.5, 8.6), (1.5, -1.4, 7.9), 40)])
print("STREET LAMPS DONE")
