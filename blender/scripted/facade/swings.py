"""What the viewer must know of a leaf that swings open for a walker (viewer/doors-math.js), for an
object named `DOOR_...`. The export's door index reads it too (tools/web-export/doors_index.py)."""

import math

import massing


def swing(ident, building, hinge, free, into, sill, head):
    """The `door` property of one leaf between its hinge and its free edge, points in plan in the
    model's metres. It turns a quarter toward `into`, a direction that leads inside; the leaves of
    one `ident` open together."""
    at, angle = massing.door_swing(hinge, free, "at", into)
    return {
        "id": ident,
        "building": building,
        "kind": "swing",
        "hinge": [*(round(c, 3) for c in at), sill],
        "axis": [0, 0, 1],
        "open": angle,
        "span": [[round(c, 3) for c in p] for p in (hinge, free)],
        "facing": round(math.degrees(math.atan2(-into[0], -into[1])) % 360.0, 1),
        "sill": sill,
        "head": head,
    }
