"""What stands at the kerb before a building that a module draws by hand."""

import math

from forms import turned
from shapely.geometry import Point
from shapely.ops import nearest_points


def put(p, kind, spot, off=0.65):
    """A prop of the street kit at the kerb nearest to `spot`, `off` metres from it, its front to
    the street. Returns where it stands."""
    if not getattr(p, "props", None):
        return None
    here = Point(spot)
    edge = nearest_points(p.shape("road"), here)[0]
    far = edge.distance(here)
    if far < 0.1:  # on the road or at its very edge: there is no way to turn it
        return None
    u = ((here.x - edge.x) / far, (here.y - edge.y) / far)
    x, y = edge.x + u[0] * off, edge.y + u[1] * off
    p.props.put(kind, x, y, math.atan2(-u[1], -u[0]), always=True)
    return x, y


def pole(m, p, spot, off=0.65, high=9.5):
    """A wooden pole of its own at the kerb, one that carries what the module hangs on it. Returns
    (x, y, the height of the ground)."""
    here = Point(spot)
    edge = nearest_points(p.shape("road"), here)[0]
    far = max(edge.distance(here), 0.1)
    x, y = (e + (h - e) / far * off for e, h in ((edge.x, here.x), (edge.y, here.y)))
    z = p.z(x, y)
    wood = ("wood", "trim_6d5b48", "#6d5b48")
    turned(m, (x, y), [(0.15, z - 0.3), (0.11, z + high), (0.0, z + high)], wood, 10)
    keep_off(p, (x, y, 0.4))
    return x, y, z


def keep_off(p, *spots):
    """No pole and no sign of the plan's own within `r` of the spots [(x, y, r)]."""
    if getattr(p, "props", None):
        for x, y, r in spots:
            p.props.hold(x, y, r)
