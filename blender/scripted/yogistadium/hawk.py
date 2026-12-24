"""The head of the university's red hawk as thin coloured plates one on the other: on the press
box, on the dugout roofs and on the long board beside the scoreboard. Pure."""

from facade.drawn import drawn

from .shapes import LOW

# plan key, material, how far its face stands before the ground of the sign
LAYERS = (("white", "white", 0.045), ("dark", "sign_dark", 0.06), ("red", "hawk_red", 0.075),
          ("light", "hawk_light", 0.075))  # fmt: skip


def head(line, shapes, at, wide):
    """{material: faces} of a head `wide` metres wide with its middle `at` (a, z) of a wall."""
    out = {}
    for key, name, off in LAYERS:
        own = [[[(x * wide, z * wide) for x, z in ring]] for ring in shapes[key]]
        out[name] = out.get(name, []) + drawn(line, own, (LOW, off), at)
    return out
