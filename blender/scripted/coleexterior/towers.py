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
    """[(label, [(material key, faces), ...], rods), ...]

    A label ends in `_UNVERIFIED` where the part is inferred: the belvederes' sides toward the
    hall, the east cupola (the west one again; only its near sides are photographed) and the huts
    inside the cupolas."""
    v, b, mid = plan["small"], plan["belvedere"], plan["middle"]
    placed = []
    for k, (name, at) in enumerate(
        zip(("_belvedere_west", "_belvedere_east"), b["at"], strict=True)
    ):
        made, hall, rods = belvedere.parts(b, k)
        placed += [(name, *_placed(made, rods, at))]
        placed += [(name + "_hall_side_UNVERIFIED", *_placed(hall, [], at))]
    names = ("_cupola_west", "_cupola_east_UNVERIFIED")
    for name, horns, at in zip(names, v["horns"], v["at"], strict=True):
        made = cupola.small({**v, "horns": v["horn"] if horns else None})
        placed.append((name, *_placed(*made, at)))
    placed.append(("_cupola_middle", *_placed(*cupola.middle(mid), mid["at"])))
    huts = [(v["hut"], at) for at in v["at"]] + [(mid["hut"], mid["at"])]
    huts = [piece for hut, at in huts for piece in _placed(cupola.hut(hut), [], at)[0]]
    return [*placed, ("_cupola_huts_UNVERIFIED", huts, [])]
