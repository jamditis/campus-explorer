"""The mouldings of the south gable as closed bodies sunk a little into its wall: the level bands
that follow the recesses, the hood over the door, the labels over the square windows, the sill and
the coping of the belfry. Pure: faces are rings of (s, u, z) that look out."""

import math

from facade import blocks, lowroof, patchwork
from facade.patchwork import Piece, arc

from .sashes import ROUND

SUNK = 0.03


def cornice(tall, out):
    """A fillet over a cove, the hall's form everywhere, a ring of (out, height under its top)."""
    foot, lip, turn = 0.012, 0.25 * tall, [math.radians(30 * i) for i in range(4)]
    cove = [
        (foot + (out - foot) * (1 - math.cos(t)), (tall - lip) * math.sin(t) - tall) for t in turn
    ]
    return [(-SUNK, -tall), *cove, (out, 0), (-SUNK, 0.004)]


def _level(line, ways, profile, z):
    """A moulding along each of the ways, [[(a, d), ...], ...], its top at z."""
    ring = [(o, z + h) for o, h in profile]
    return [f for way in ways for f in blocks.strip([line.at(*p) for p in way], ring)]


def _both(ways):
    return [*ways, *([(-a, d) for a, d in reversed(w)] for w in ways)]


def bands(line, p):
    """The impost, the string course and the plinth with every return, and the door's impost."""
    half, big, one, win, door = (p[k] for k in ("wall", "big", "single", "arched", "door"))
    half, r, k = half["half"], win["half"], p["sash"]["reveal"] + 0.01
    (pair, at), (b, e), (c, d) = win["at"], (big["half"], big["deep"]), (one["half"], one["deep"])
    ends = [
        [(-half, 0), (-at - c, 0), (-at - c, d), (-at - r, d), (-at - r, d + k)],
        [
            (-at + r, d + k), (-at + r, d), (-at + c, d), (-at + c, 0),
            (-b, 0), (-b, e), (-pair - r, e), (-pair - r, e + k),
        ],
    ]  # fmt: skip
    pier = [(-pair + r, e + k), (-pair + r, e), (pair - r, e), (pair - r, e + k)]
    i, s, f, j = p["impost"], p["string"], p["plinth"], door["impost"]
    out = _level(line, [*_both(ends), pier], cornice(i["tall"], i["out"]), i["z"])
    tall = s["z"][1] - s["z"][0]
    flat = [(-SUNK, -tall), (s["out"] - 0.01, -tall), (s["out"], 0.01 - tall), (s["out"], -0.02)]
    flat += [(s["out"] - 0.012, -0.004), (0, 0), (-SUNK, -0.05)]
    way = [(-half, 0), (-b, 0), (-b, e), (b, e), (b, 0), (half, 0)]
    out += _level(line, [way], flat, s["z"][1])
    foot, rain = f["z"][0] - f["z"][1], f["slope"] - f["z"][1]
    base = [(-SUNK, foot), (f["out"], foot), (f["out"], 0), (0, rain), (-SUNK, rain - 0.02)]
    out += _level(line, _both([[(-half, 0), (-b, 0)]]), base, f["z"][1])  # to the side walls
    side = [[(-b, e), (-door["half"], e), (-door["half"], e + door["reveal"] + 0.01)]]
    return out + _level(line, _both(side), cornice(j["tall"], j["out"]), j["z"])


def _hood(line, way, outward, profile, d=0.0):
    """A moulding along a way (a, z) in the wall's plane; its profile is a ring of (away from the
    way, out of the wall)."""
    path = lowroof.bend(way, outward)
    rows = []
    for (a, z), (x, y), _ in path:
        rows.append([(*line.at(a + r * x, d - o), z + r * y) for r, o in profile])
    return lowroof.tube(rows)


def _away(way):
    """The unit vectors to the left of each piece of a way."""
    out = []
    for (a, z), (b, h) in zip(way, way[1:], strict=False):
        n = math.hypot(b - a, h - z)
        out.append(((z - h) / n, (b - a) / n))
    return out


def door_hood(line, p):
    """The moulding round the door's arch; it stands on the door's impost."""
    door, h = p["door"], p["door"]["hood"]
    r, foot, spring = h["radius"] - h["wide"], door["impost"]["z"], door["crown"] - door["half"]
    way = [(-r, foot), *arc((0, spring), r, 180, 0, ROUND), (r, foot)]
    ring = [(h["wide"] + z, o) for o, z in cornice(h["wide"], h["out"])]
    made = _hood(line, way, _away(way), ring, p["big"]["deep"])
    return made[:-2], made[-2:]


def labels(line, p):
    """Over each square window a cornice whose ends turn down to a small corbel."""
    v, out = p["label"], []
    for at in p["square"]["at"]:
        a0, a1 = at - v["half"], at + v["half"]
        way = [(a0, v["z"][0]), (a0, v["z"][1]), (a1, v["z"][1]), (a1, v["z"][0])]
        ring = [(v["tall"] + z, o) for o, z in cornice(v["tall"], v["out"])]
        out += _hood(line, way, _away(way), ring)
        for a, turn in ((a0, -1), (a1, 1)):
            out += _corbel(line, a + turn * v["tall"] / 2, v["z"][0], v["corbel"])
    return out


def _corbel(line, a, z, rows):
    """A drop of four sides that stands on nothing: [(half its width, how far out, height), ...]
    from its foot."""
    return lowroof.tube([
        [(*line.at(a - w, SUNK), z + h), (*line.at(a + w, SUNK), z + h),
         (*line.at(a + w, -o), z + h), (*line.at(a - w, -o), z + h)]
        for w, o, h in rows
    ])  # fmt: skip


def aprons(line, p):
    """The plain slab under each square window."""
    v, out = p["apron"], []
    z0, z1 = v["z"]
    ring = [(-SUNK, z0), (v["out"], z0), (v["out"], z1 - 0.015), (0.0, z1), (-SUNK, z1 - 0.02)]
    for at in p["square"]["at"]:
        out += blocks.strip([line.at(at - v["half"]), line.at(at + v["half"])], ring)
    return out


def belfry(line, p):
    """The sill that stands out under the bell, and the coping over the little gable."""
    rows = [
        [(*line.at(w, 0.1), z), (*line.at(w, -o), z), (*line.at(-w, -o), z), (*line.at(-w, 0.1), z)]
        for w, o, z in p["sill"]["rows"]
    ]
    c, thick = p["coping"], p["wall"]["thick"]
    (w, z0, z1), t = (c["half"], c["eave"], c["apex"]), c["tall"]
    n = math.hypot(w, z1 - z0)
    x, y = t * (z1 - z0) / n, t * w / n  # square to the slope
    ring = [(w - x, z0 - y), (w, z0), (0, z1), (-w, z0), (x - w, z0 - y), (0, z1 - t * n / w)]
    slab = patchwork.skin(line, [Piece(ring, -c["out"], "wall")], thick + c["out"])["wall"]
    return [*lowroof.tube(rows), *slab]
