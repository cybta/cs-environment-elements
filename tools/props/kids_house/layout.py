"""Trim sheet layout shared by the texture painter and the model builder.

The sheet is 2048 px square. Every strip runs the full width, so it tiles along U.
Rows count from the BOTTOM of the image (Blender's convention), 800 px per metre.
"""
SIZE = 2048
PPM = 800.0

_ORDER = [            # name, boards, px per board
    ("siding", 8, 80),
    ("shingle", 4, 104),
    ("white", 1, 80),
    ("white_s", 1, 48),
    ("deck", 4, 72),
    ("soffit", 3, 64),
    ("tongue", 4, 48),
    ("yellow", 1, 64),
    ("box", 1, 64),
    ("metal", 1, 32),
    ("ridge", 1, 32),
]
STRIPS = {}
_y = 0
for _n, _b, _p in _ORDER:
    STRIPS[_n] = (_y, _b, _p)
    _y += _b * _p
assert _y == SIZE, _y

# Cutout sheet 1024 x 512: pixel rectangles (x0, y0, x1, y1), rows from the bottom
DECAL = (1024, 512)
CHALK = (0, 0, 512, 312)
FOLIAGE = (512, 0, 1024, 300)
TRAIL = (0, 320, 256, 512)
UMBELS = [(512, 320, 680, 488), (680, 320, 848, 488), (848, 320, 1016, 488)]
