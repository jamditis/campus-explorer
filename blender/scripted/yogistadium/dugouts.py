"""The two dugouts: concrete boxes open to the field under a flat roof that carries a dark panel
with the hawk's head at both ends, a padded rail before them, and the steps beside them from the
seats down to the field.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs along the dugout with the seats on its left, u back from the field.
"""

from facade import blocks
from facade.lines import Line
from facade.mass import extruded

from .hawk import head
from .shapes import LOW, bent


def _laid(faces, s, u, top):
    """Faces drawn on a wall, laid on a roof so that they stand upright seen from the seats."""
    return [[(s - a, u - z, top - d) for a, d, z in ring] for ring in faces]


def shed(p):
    (s0, s1), (u0, u1), r = p["s"], p["u"], p["roof"]
    foot, top, w = p["foot"], r["top"], p["wall"]
    under = top - r["thick"]
    out = {"concrete": blocks.box((s0 - 0.05, s1 + 0.05), (u0, u1), (under, top))}
    for s in (s0, s1 - w):  # the end walls, back a little from the edge of the roof
        out["concrete"] += blocks.box((s, s + w), (u0 + r["over"], u1 - 0.05), (foot, under + LOW))
    out["back"] = blocks.box((s0 + w - LOW, s1 - w + LOW), (u1 - w, u1 - 0.03), (foot, under + LOW))
    b = p["bench"]
    seat = (u1 - w - b["deep"], u1 - w + LOW)
    out["bench"] = blocks.box((s0 + 0.5, s1 - 0.5), seat, (b["z"] - 0.06, b["z"]))
    for i in range(b["legs"]):
        s = s0 + 1 + (s1 - s0 - 2) * i / (b["legs"] - 1)
        out["bench"] += blocks.box(
            (s - 0.04, s + 0.04), (seat[0] + 0.05, seat[1]), (foot, b["z"] - 0.05)
        )
    k = p["board"]
    out["sign_dark"] = blocks.box(k["s"], (u1 - w - 0.05, u1 - w + LOW), k["z"])
    e = r["edge"]
    out["panel"] = blocks.box((s0 + e, s1 - e), (u0 + e, u1 - e), (top - LOW, top + 0.02))
    for s in (s0 + r["hawk"]["in"], s1 - r["hawk"]["in"]):
        for key, faces in head(Line((0, 0), 0), p["hawkhead"], (0, 0), r["hawk"]["wide"]).items():
            middle = (u0 + u1) / 2 + r["hawk"]["down"]
            out[key] = out.get(key, []) + _laid(faces, s, middle, top + 0.01)
    return out


def rail(p):
    """The padded rail between the bench and the field, with a gap to walk through."""
    out, r = [], p["rail"]
    u = p["u"][0] + r["in"]
    for a, b in r["s"]:
        for z, h in ((r["top"], 0.12), (r["mid"], 0.08)):
            out += blocks.box((a, b), (u - h / 2, u + h / 2), (z - h, z))
        n = max(1, round((b - a) / r["posts"]))
        for i in range(n + 1):
            s = a + 0.06 + (b - a - 0.12) * i / n
            out += blocks.box((s - 0.045, s + 0.045), (u - 0.045, u + 0.045), (p["foot"], r["top"]))
    return out


def steps(p, t):
    """A platform level with the front row's walk and the steps from it down to the field."""
    way, n = t["way"], t["risers"]  # way: +1 where the steps go down toward greater s
    high, low = t["z"]
    rise, s = (high - low) / n, t["s"] + way * t["platform"]
    section = [(t["s"], p["foot"]), (t["s"], high), (s, high)]
    for i in range(1, n):
        z = high - i * rise
        section += [(s, z), (s + way * t["tread"], z)]
        s += way * t["tread"]
    section.append((s, p["foot"]))
    if way > 0:
        section.reverse()
    u0, u1 = t["u"]
    faces, rods = _across(section, (u0, u1)), []
    slope = (low - high) / (s - t["s"] - way * t["platform"])
    for u in (u0 + 0.05, u1 - 0.05):
        head_, foot = t["s"] + way * t["platform"], s
        z1 = high + slope * (foot - head_)
        path = [(head_, u, high - 0.05), (head_, u, high + 0.9), (foot, u, z1 + 0.9 + rise),
                (foot, u, p["foot"] + 0.1)]  # fmt: skip
        rods += bent("rail", 0.022, path)
        rods.append(("rail", 0.018, (head_, u, high + 0.45), (foot, u, z1 + 0.45 + rise)))
    return faces, rods


def _across(section, u):
    """A closed solid across the steps from their section, a ring of (s, z)."""
    sides, ends = extruded([(s, z) for s, z in section], u)
    return [[(a, b, z) for b, a, z in ring][::-1] for ring in (*sides, *ends)]


def parts(p):
    faces, rods = [], []
    for t in p["steps"]:
        solid, bars = steps(p, t)
        faces += solid
        rods += bars
    return [
        ("", [*shed(p).items(), ("navy", rail(p))], []),
        ("_steps", [("step", faces)], rods),
    ]
