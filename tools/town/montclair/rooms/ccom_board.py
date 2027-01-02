"""The bulletin board on the second floor of the College of Communication and Media
(blender/scripted/ccom): a thumbtack in its cork holds a card beside the words in ink."""

import looks
import shaped

KEY = "montclair_ccom_board"
# the line of the words on the board, from left to right (interior.json, `writing`), and its foot
LEFT, RIGHT, FOOT = (2.835, 3.872), (1.299, 4.245), 142.8
ALONG, UP, TACK = 0.06, 0.08, 0.1165  # where the card hangs, and the tack over its foot

RED = looks.paint("#b3202c", "metal")


def room(_):
    x = shaped.unit((RIGHT[0] - LEFT[0], RIGHT[1] - LEFT[1], 0))
    board = lambda m: shaped.Shaped(  # noqa: E731
        m, (*LEFT, FOOT), x, (0, 0, 1), shaped.cross(x, (0, 0, 1))
    )
    q = board(None)
    return {
        "door": (*q.at(ALONG, 0, 0)[:2], FOOT + UP),
        "floor": FOOT + UP + TACK - 0.005,
        "ceiling": FOOT + 0.9,
        "ring": [q.at(a, 0, b)[:2] for a, b in ((-0.3, 0), (0.5, 0), (0.5, 0.3), (-0.3, 0.3))],
        "open": True,
        "stand": q.at(ALONG + 0.3, 0, 1.0)[:2],
        "card": q.inner((ALONG, UP, 0.004), turn=3),
        "draw": lambda m: draw(board(m)),
    }


def draw(q):
    o = q.inner((ALONG, UP, 0.004), turn=3).inner((0, TACK, 0))
    head = [(0, 0), (0, 0.005), (0.002, 0.005), (0.003, 0.0032), (0.009, 0.0036), (0.0105, 0.005)]
    o.turned((0, 0, 0), (0, 0, 0.012), [*head, (0.012, 0.0044), (0.012, 0)], RED, 20)
