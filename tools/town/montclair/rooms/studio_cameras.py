"""Two robot cameras in Studio A of the College of Communication and Media, on poles from the pipes
of its light grid (blender/scripted/lifehallinside, `light_grid`). Each pans over the news desk and
back while somebody is in the studio. UNVERIFIED: photographs of the studio show cameras on
pedestals; these two, their place and their movement are an invention."""

import math

import looks
import shaped

KEY = "montclair_studio_cameras"
FLOOR, PIPE = 137.55, 4.66  # of the studio, over the sea; the under side of the pipes, over it
# the frame of the light grid: its middle, and the way it looks ahead; the pipes cross where a
# lamp does not hang
GRID, AHEAD = (39.958, 32.576), math.radians(76.17)
HALF = (8.1, 5.1)  # the studio round the grid's middle, to the right and ahead
DESK = (44.4, 31.48, 1.25)  # what they film: over the news desk, in metres over the floor
LOW = 2.34  # the lens hood's foot over the floor
CAMERAS = (("left", (0.922, -1.733), 62, 11, 3), ("right", (0.922, 1.733), -62, 9, 5))

BLACK, GREY = looks.paint("#17181a"), looks.paint("#3a3d41", "metal")
WHITE, GLASS = looks.paint("#d9dadb"), ("glass", "trim_1a2333", "#1a2333")
RED = looks.paint("#ff2a1c")


def spot(s, d):
    """A point of the studio: metres to the right of the grid's middle and ahead of it."""
    c, k = math.cos(AHEAD), math.sin(AHEAD)
    return (GRID[0] + s * k + d * c, GRID[1] - s * c + d * k)


def room(_):
    s, d = HALF
    return {
        "door": (*spot(-4, 0), FLOOR),
        "floor": FLOOR + LOW,
        "ceiling": FLOOR + PIPE,
        "ring": [spot(*q) for q in ((-s, -d), (s, -d), (s, d), (-s, d))],
        "open": True,
        "draw": draw,
    }


def draw(m):
    for name, place, sweep, seconds, rest in CAMERAS:
        x, y = spot(*place)
        aim = math.atan2(DESK[1] - y, DESK[0] - x)
        q = shaped.Shaped(m, (x, y, FLOOR))
        q.box((-0.07, 0.07), (-0.07, 0.07), (PIPE - 0.03, PIPE + 0.05), GREY)
        q.rod((0, 0, 2.66), (0, 0, PIPE), 0.022, GREY)
        q.rod((0, 0, 2.62), (0, 0, 2.68), 0.085, BLACK, 20)
        move = {"id": KEY, "building": KEY, "kind": "swing", "axis": [0, 0, 1], "open": sweep,
                "hinge": [round(x, 4), round(y, 4), FLOOR], "seconds": seconds,
                "rest": rest}  # fmt: skip
        m.named(f"MOVE_{KEY}_{name}", {"move": move})
        head(
            q.inner((0, 0, 0), turn=math.degrees(aim) - sweep / 2 - 90), math.dist((x, y), DESK[:2])
        )
        m.named(None)


def head(q, far):
    """The part that turns, its lens along y: a disc, two arms, and between them the camera, which
    leans down to what it films `far` metres away."""
    q.rod((0, 0, 2.58), (0, 0, 2.625), 0.1, BLACK, 20)
    for x in (-0.105, 0.085):
        q.box((x, x + 0.02), (-0.045, 0.045), (2.4, 2.59), BLACK)
    o = q.inner((0, 0, 2.46), lean=-math.degrees(math.atan2(2.46 - DESK[2], far)))
    o.box((-0.083, 0.083), (-0.1, 0.1), (-0.065, 0.065), WHITE)
    o.rod((0, 0.09, 0), (0, 0.19, 0), 0.055, BLACK, 18)
    o.rod((0, 0.185, 0), (0, 0.192, 0), 0.044, GLASS, 18)
    o.box((0.045, 0.077), (0.095, 0.106), (-0.06, -0.036), RED)  # it is on
