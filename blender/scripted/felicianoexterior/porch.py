"""The white pergola before the low block of the Feliciano School of Business: posts on stone feet
under flat caps, a pair of planks on a curved arm over each, and slats with shaped ends across
them. The two on the roof terraces are made of the same pieces (rooftop.py). Pure; the numbers of
this one are in porch.json."""

from facade import blocks
from facade.lines import Line
from facade.mass import upright
from facade.outline import Outline

SIDES = {"south": 0, "east": 1, "north": 2, "west": 3}


def parts(plan):
    u, z, white = plan["post"]["u"], plan["post"]["z"][2], []
    for s in plan["posts"]:
        white += crown(plan["crown"], s, u, z) + planks(plan["beams"], s)
    return [
        ("_posts", posts(plan["post"], [(s, u) for s in plan["posts"]]), []),
        ("_beams", [("white", white)], []),
        ("_slats", [("white", slats(plan["slats"]))], []),
    ]


def posts(n, places):
    """The posts at the given places: [("wall", their shafts), ("stone", feet), ("cap", caps)]."""
    made = [post(n, *place) for place in places]
    keys = ("wall", "stone", "cap")
    return [(k, [f for one in made for f in one[i]]) for i, k in enumerate(keys)]


def square(s, u, half):
    return [(s - half, u - half), (s + half, u - half), (s + half, u + half), (s - half, u + half)]


def post(n, s, u):
    """The shaft with a joint down the middle of each side, its stone foot and the foot's cap."""
    half, (z0, z1, z2) = n["half"], n["z"]
    body, (wide, deep) = Outline(square(s, u, half), (z1 - 0.05, z2), SIDES), n["joint"]
    for side in SIDES:
        at = s if side in ("south", "north") else u
        body.patch(side, (at - wide / 2, at + wide / 2), (z1 - 0.02, z2 - 0.02), deep, "wall")
    shaft = [f for faces in body.faces("wall", "wall").values() for f in faces]
    e, high = n["band"]  # round its head
    e += half
    shaft += blocks.box((s - e, s + e), (u - e, u + e), (z2 - high, z2 - 0.003))
    f = n["foot"]
    foot = blocks.box((s - f, s + f), (u - f, u + f), (z0, z1 - 0.1))
    ring, cap = square(s, u, f), n["cap"]
    lid = [[(*p, z1 - 0.004) for p in ring]]
    under = [[(*p, z1 - 0.12) for p in ring[::-1]]]
    outer = blocks.loop(ring, [(0.0, z1 - 0.12), *((o, z1 + z) for o, z in cap), (0.0, z1 - 0.004)])
    return shaft, foot, [*(face for face in outer if not inside(face, ring)), *lid, *under]


def inside(face, ring):
    """Whether a face lies on the outline itself, where the cap is open to its lid."""
    (s0, u0), (s1, u1) = ring[0], ring[2]
    return all(s0 <= p[0] <= s1 and u0 <= p[1] <= u1 for p in face)


def crown(n, s, u, z):
    """The flat cap on a post that ends at `z`, and the arm that spreads from its middle."""
    h = n["half"]
    out = blocks.box((s - h, s + h), (u - h, u + h), (z - 0.01, z + n["high"]))
    arm = [(o, v) for o, v in n["arm"]] + [(-o, v) for o, v in reversed(n["arm"])]
    line = Line([s, u], 90)  # `a` runs along u, `d` across it
    return out + upright(line, arm, (-n["thick"] / 2, n["thick"] / 2))


def planks(b, s):
    """The two planks over the posts at `s`: the south end slants, if asked the north one too."""
    line, out = Line([s, 0.0], 90), []
    (u0, u1), (z0, z1), cut = b["u"], b["z"], b["cut"]
    end = [(u1 - cut, z0), (u1, z1 - 0.06), (u1, z1)] if b.get("both") else [(u1, z0), (u1, z1)]
    ring = [(u0 + cut, z0), *end, (u0, z1), (u0, z1 - 0.06)]
    for k in (-1, 1):
        d = sorted((k * b["apart"], k * (b["apart"] + b["thick"])))
        out += upright(line, ring, tuple(d))
    return out


def slats(n):
    """Planks on edge, longer at the top than at the foot."""
    (s0, s1), top, out = n["s"], n["top"], []
    ends = [(s0 + x, top - z) for x, z in n["end"]]
    ring = [*ends[::-1], *((s1 - (s - s0), z) for s, z in ends)][::-1]
    for i in range(n["count"]):
        line = Line([0.0, n["first"] + i * n["pitch"]], 0)
        out += upright(line, ring, (-n["thick"] / 2, n["thick"] / 2))
    return out
