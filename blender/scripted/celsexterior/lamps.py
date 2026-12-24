"""The black wall lanterns: an arm on a plate, a cap, six panes that widen upward and a foot.
Pure."""

from facade import blocks, masonry


def lamp(body, v, n):
    line = body.line(v["front"])
    a, _ = body.a(v["front"], v["at"], v["at"])
    z, r, out = v["z"], n["r"], n["out"]
    at = line.at(a, -out)
    iron = masonry.block(line, (a - 0.05, a + 0.05), (-0.02, 0.01), (z - 0.1, z + 0.32))
    iron += masonry.block(line, (a - 0.014, a + 0.014), (-out, -0.01), (z + 0.2, z + 0.228))
    for profile in (
        [(0.35 * r, z - 0.26), (0.62 * r, z - 0.2), (0.7 * r, z - 0.17)],
        [(1.15 * r, z + 0.1), (0.9 * r, z + 0.16), (0.25 * r, z + 0.24)],
    ):
        skin, lids = blocks.turned(at, profile, 6)
        iron += [*skin, *lids]
    skin, lids = blocks.turned(at, [(0.6 * r, z - 0.175), (r, z + 0.105)], 6)
    return iron, [*skin, *lids]


def parts(plan, body):
    made = [lamp(body, v, plan["lamps"]) for v in plan["lamps"]["at"]]
    iron, opal = ([f for part in made for f in part[k]] for k in (0, 1))
    return [("_lanterns", [("iron", iron), ("opal", opal)], [])]
