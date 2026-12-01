"""Trim sheet layout of the dog house: the kids house's kit (kids_house/kit.py) imports this one as `layout` when this
folder comes first on the path. 1024 px square, rows from the bottom, 800 px per metre."""
SIZE = 1024
PPM = 800.0

_ORDER = [            # name, boards, px per board
    ("siding", 4, 80),
    ("shingle", 4, 88),
    ("white_s", 1, 40),
    ("cedar", 1, 80),
    ("stone", 1, 80),
    ("course", 1, 80),        # a row of pavers with its joints, every 32 cm
    ("metal", 1, 16),
    ("plaid", 1, 56),
]
STRIPS = {}
_y = 0
for _n, _b, _p in _ORDER:
    STRIPS[_n] = (_y, _b, _p)
    _y += _b * _p
assert _y == SIZE, _y
STRIPS["ridge"] = (STRIPS["shingle"][0] + 88, 1, 88)      # one course, for the ridge
STRIPS["deck"] = STRIPS["siding"]                  # the kit's inside boards

# the kids house's cutout sheet (shared)
DECAL = (1024, 512)
FOLIAGE = (512, 0, 1024, 300)
TRAIL = (0, 320, 256, 512)
UMBELS = [(512, 320, 680, 488), (680, 320, 848, 488), (848, 320, 1016, 488)]
