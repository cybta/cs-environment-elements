"""The old rural mailbox's measures (user, 2026-12-06: three photos of rusty roadside mailboxes), shared by
tools/props/build_mailbox.py (the models) and props/mailbox.py (the lot number stickers it puts on a placed one).

The box's own frame: origin under the middle of its floor, length along Y, the door (front) to -Y. A placed mailbox:
  <root> (empty, on the ground)  Post  and  Box (mailbox_part "box", at BOX_Z[style])
                                             Box > Door (origin on the hinge: opens about local X, plus)
                                             Box > Flag (origin on its pivot: rises about local X, minus)
                                             Box / Door > Number (the stickers, mailbox_part "number")
"""

L, W, HS = 0.48, 0.165, 0.145              # a US "T1" box: length, width, straight side under the arch
R = W / 2                                  # the arch
Y0 = -L / 2                                # the open front
GAP = 0.004                                # the door stands this far out of the box all round
HINGE = (0.0, Y0 - GAP, -GAP)              # the door's origin in the box's frame (its bottom front edge)
FLAG_PIVOT = (W / 2 + 0.006, L / 2 - 0.05, 0.075)   # the back half: the numbers go on the front half

FILE = "street/mailbox_old.blend"
STYLES = [   # key, label, description, root object in FILE, box floor height
    ("PIPE", "Rusty, Pipe Post", "Galvanised gone to rust on a rusty steel pipe (1st photo)", "MailboxPipe", 1.06),
    ("TIMBER", "Black, Timber Post", "Black paint worn to rust, on a rough post with an arm and a brace (2nd photo)",
     "MailboxTimber", 1.08),
    ("STAKE", "Silver, Iron Stake", "Dull galvanised with rust streaks, on a plank and an iron stake (3rd photo)",
     "MailboxStake", 1.02),
]

ATLAS = "mailbox_digits.png"               # props/assets/street/textures: CHARS on white stickers, row by row from the top
CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-#"
COLS, ROWS, ASPECT = 8, 5, 0.8             # the sheet's grid (1024 x 800, cells 128 x 160); a sticker's width / height
SIDE_H, DOOR_H = 0.06, 0.042               # sticker heights
STEP = 0.004                               # between stickers
LIFT = 0.0012                              # off the metal


def clean(text):
    """The characters the sheet has (upper case; others dropped, spaces kept as gaps)."""
    return "".join(c for c in str(text).upper().strip() if c in CHARS or c == " ")


def _row(text, centre, right, normal, h, room):
    """Stickers for `text` centred on `centre`, reading along `right`, facing `normal`, shrunk to fit `room`."""
    n = len(text)
    h = min(h, (room - (n - 1) * STEP) / (n * ASPECT))
    w = h * ASPECT
    start = -(n * w + (n - 1) * STEP) / 2
    verts, faces, uvs = [], [], []
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        k = CHARS.index(ch)
        c0, c1 = (k % COLS) / COLS, (k % COLS + 1) / COLS
        r1 = 1 - (k // COLS) / ROWS
        r0 = r1 - 1 / ROWS
        a0 = start + i * (w + STEP)
        b = len(verts)
        for a, up in ((a0, 0.0), (a0 + w, 0.0), (a0 + w, h), (a0, h)):     # counter-clockwise seen from outside
            verts.append(tuple(centre[k] + normal[k] * LIFT + right[k] * a + (up - h / 2 if k == 2 else 0.0)
                               for k in range(3)))
        faces.append((b, b + 1, b + 2, b + 3))
        uvs += [(c0, r0), (c1, r0), (c1, r1), (c0, r1)]
    return verts, faces, uvs


def _join(rows):
    verts, faces, uvs = [], [], []
    for v, f, u in rows:
        b = len(verts)
        verts += v
        faces += [tuple(i + b for i in face) for face in f]
        uvs += u
    return verts, faces, uvs


def side_stickers(text):
    """(verts, faces, uvs) in the box's frame: the lot number on both sides, on the front half (the flag is behind)."""
    t = clean(text)
    return _join([_row(t, (W / 2, -0.125, HS / 2), (0, 1, 0), (1, 0, 0), SIDE_H, 0.2),
                  _row(t, (-W / 2, -0.125, HS / 2), (0, -1, 0), (-1, 0, 0), SIDE_H, 0.2)])


def door_stickers(text):
    """(verts, faces, uvs) in the door's frame (origin on the hinge): the lot number across the door."""
    t = clean(text)
    c = (0.0 - HINGE[0], Y0 - GAP - HINGE[1], HS * 0.55 - HINGE[2])
    return _join([_row(t, c, (1, 0, 0), (0, -1, 0), DOOR_H, W - 0.02)])
