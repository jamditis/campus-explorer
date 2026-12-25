"""What stands on the flat roof and the terraces of the Feliciano School of Business: the light
court's floor and rim, the box beside it, the machines behind their louvred screen, vents and the
two pergolas. Pure; the numbers are in rooftop.json."""

from facade import blocks
from facade.lines import steps

from . import porch


def rect(s, u):
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def band(ring, inner, outer, z0, z1):
    """A closed band with a square section round an outline."""
    return blocks.loop(ring, [(inner, z0), (outer, z0), (outer, z1), (inner, z1)])


def parts(plan):
    out = [("_light_court", court(plan), [])]
    out.append(("_court_skylights_UNVERIFIED", skylights(plan["skylights"]), []))
    fence, posts = screen(plan["screen"])
    out.append(("_screen", fence, []))
    out.append(("_screen_posts_UNVERIFIED", posts, []))
    out.append(("_machines", machines(plan), []))
    ribs = [f for m in plan["units"] for f in panel_ribs(plan["unit"], m)]
    out.append(("_machine_ribs_UNVERIFIED", [("unit", ribs)], []))
    for p in plan["pergolas"]:
        out += pergola(plan["pergola"], p)
    return out


def court(plan):
    c, b = plan["court"], plan["box"]
    (s0, s1), (u0, u1), r = c["s"], c["u"], c["rim"]
    floor = blocks.box((s0 - 0.1, s1 + 0.1), (u0 - 0.1, u1 + 0.1), c["floor"])
    ring, box = rect(c["s"], c["u"]), rect(b["s"], b["u"])
    body = blocks.shell(box, *b["z"])
    return [
        ("roof", [*floor, *body["dark"]]),
        ("wall", [*band(ring, 0.0, r["thick"], *r["z"]), *body["wall"]]),
        ("red", [*band(ring, *r["cap"]), *band(box, *b["cap"])]),
    ]


def skylights(n):
    """Glass pyramids on white curbs."""
    walls, glass, bars = [], [], []
    for s, u, top in n["at"]:
        ring = rect((s - n["half"], s + n["half"]), (u - n["half"], u + n["half"]))
        shell = blocks.shell(ring, *n["curb"])
        walls += shell["wall"]
        low = [(*p, n["curb"][1]) for p in ring]
        glass += [[p, q, (s, u, top)] for p, q in zip(low, [*low[1:], low[0]], strict=True)]
        b = n["bar"]
        bars += blocks.loop(ring, [(-b, low[0][2] - 0.02), (0.02, low[0][2] - 0.02),
                                   (0.02, low[0][2] + b), (-b, low[0][2] + b)])  # fmt: skip
    return [("wall", walls), ("glass", glass), ("frame", bars)]


def screen(n):
    """The louvred fence round the machines, open on the court's side, and the posts and rails
    behind its blades."""
    path, (z0, z1), out = [tuple(p) for p in n["path"]], n["z"], n["out"]
    count = round((z1 - z0) / n["blade"])
    front = []
    for i in range(count):
        low, high = (z0 + (z1 - z0) * (i + k) / count for k in (0, 1))
        front += [(out, low), (0.0, high)]
    profile = [(-0.04, z0), *front, (-0.04, z1)]
    red = blocks.strip(path, profile)
    posts, p = [], n["post"]
    for k in range(len(path) - 1):
        line, long = blocks.side(path[k : k + 2], 0)
        for a in steps(0.15, long - 0.15, p["pitch"]):
            (s, u), h = line.at(a, p["in"]), p["wide"] / 2
            posts += blocks.box((s - h, s + h), (u - h, u + h), (161.3, z1 - 0.05))
    ring = [(-0.2, 0.0), (-0.1, 0.0), (-0.1, 0.1), (-0.2, 0.1)]
    for z in n["rails"]:
        posts += blocks.strip(path, [(o, z + h) for o, h in ring])
    return [("screen", red)], [("galvanised", posts)]


def machines(plan):
    n, unit, curb = plan["unit"], [], []
    for m in plan["units"]:
        (s0, s1), (u0, u1), (z0, z1) = m["s"], m["u"], m["z"]
        unit += blocks.box((s0, s1), (u0, u1), (z0, z1 - n["lid"]))
        e = 0.05
        unit += blocks.box((s0 - e, s1 + e), (u0 - e, u1 + e), (z1 - n["lid"], z1))
        c = n["curb"]
        curb += blocks.box((s0 + c, s1 - c), (u0 + c, u1 - c), (161.3, z0 + 0.02))
    small = [f for s, u, z in plan["boxes"] for f in blocks.box(s, u, z)]
    vents = []
    for s, u in plan["vents"]:
        skin, ends = blocks.turned((s, u), [(0.09, 161.3), (0.09, 161.85)], 8)
        vents += [*skin, *ends]
    return [("unit", unit), ("galvanised", [*curb, *small]), ("black", vents)]


def panel_ribs(n, m):
    """The ribs between the panels of a machine's housing."""
    (s, _), (u0, u1), (z0, z1) = m["s"], m["u"], m["z"]
    u, z = (u0 - 0.03, u1 + 0.03), (z0 + 0.05, z1 - n["lid"] + 0.02)
    return [f for a in n["joints"] for f in blocks.box((s + a - 0.03, s + a + 0.03), u, z)]


def pergola(n, p):
    """A pergola of the pieces of the one on the ground (porch.py): two rows of posts, planks from
    row to row, slats across them."""
    z, white = n["post"]["z"][2], []
    for s in n["posts"]:
        for u in p["rows"]:
            white += porch.crown(n["crown"], s, u, z)
        white += porch.planks({**n["beams"], "u": p["beams"]}, s)
    white += porch.slats({**n["slats"], "first": p["first"]})
    (shafts, *feet), label = (
        porch.posts(n["post"], [(s, u) for u in p["rows"] for s in n["posts"]]),
        "_" + p["name"],
    )
    if "feet" in p:
        return [(label, [("white", white), shafts], []), ("_" + p["feet"], feet, [])]
    return [(label, [("white", white), shafts, *feet], [])]
