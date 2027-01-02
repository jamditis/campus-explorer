"""The picture on the north wall of room 2012 in the College of Communication and Media
(blender/scripted/ccom), and the label beside it: a New Jersey map that Michael Hoeweler drew for
the 10th anniversary of the Center for Cooperative Media. wall_art.py makes the files."""

import looks
import shaped

KEY = "montclair_office_picture"
# the middle of the picture's foot on the wall (interior.json, the board under it), and the way
# along the wall for somebody who looks at it
FOOT, ALONG = (-4.706, 4.9, 141.97), (0.97171, -0.23616, 0)
WIDE, HIGH, BOARD = 0.984, 1.7, 0.03
LABEL, LABEL_WIDE, LABEL_HIGH = (0.74, 1.28, 0), 0.34, 0.21  # its foot's middle from the picture's
CARD = looks.paint("#e6e4de", "stone")


def room(_):
    wall = lambda m: shaped.Shaped(  # noqa: E731
        m, FOOT, ALONG, (0, 0, 1), shaped.cross(ALONG, (0, 0, 1))
    )
    q = wall(None)
    x, y, _ = LABEL
    return {
        "door": q.at(0, 0, 0)[:2],
        "floor": FOOT[2] + y - 0.005,
        "ceiling": FOOT[2] + HIGH,
        "ring": [q.at(a, 0, b)[:2] for a, b in ((-0.5, 0), (1, 0), (1, 0.3), (-0.5, 0.3))],
        "open": True,
        "pictures": [
            (q.inner((0, HIGH / 2, BOARD + 0.003)), WIDE, HIGH, "hoeweler-2022"),
            (
                q.inner((x, y + LABEL_HIGH / 2, 0.007)),
                LABEL_WIDE,
                LABEL_HIGH,
                "hoeweler-2022-label",
            ),
        ],
        "draw": lambda m: wall(m).box(
            (x - LABEL_WIDE / 2, x + LABEL_WIDE / 2), (y, y + LABEL_HIGH), (0, 0.004), CARD
        ),
    }
