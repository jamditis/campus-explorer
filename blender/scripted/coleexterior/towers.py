"""Cole Hall's two belvederes at the front and the three cupolas on the ridge.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from . import belvedere, cupola


def _placed(made, rods, at):
    """The parts of a tower round its own axis, with the axis at `at`."""
    x, y = at
    out = [(k, [[(s + x, u + y, z) for s, u, z in r] for r in f]) for k, f in made.items() if f]
    return out, [(k, r, *((s + x, u + y, z) for s, u, z in ends)) for k, r, *ends in rods]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    v, sides = plan["small"], ("_belvedere_west", "_belvedere_east")
    placed = [(n, *belvedere.parts(plan["belvedere"], k)) for k, n in enumerate(sides)]
    at = [*plan["belvedere"]["at"], *v["at"], plan["middle"]["at"]]
    for name, horns in zip(("_cupola_west", "_cupola_east"), v["horns"], strict=True):
        placed.append((name, *cupola.small({**v, "horns": v["horn"] if horns else None})))
    placed.append(("_cupola_middle", *cupola.middle(plan["middle"])))
    return [(name, *_placed(*made, p)) for (name, *made), p in zip(placed, at, strict=True)]
