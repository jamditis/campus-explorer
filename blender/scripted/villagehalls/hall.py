"""A residence hall of the Village at Little Falls whole. The four halls are one design; two of them
are its mirror image. Pure; faces are rings of (s, u, z) in the hall's own frame."""

from facade.relief import merged

from . import entrances, tower, walls, wing
from .numbers import design


def shared(plan):
    """The parts in the frame that the halls share: [(label, [(material key, faces), ...])]."""
    n = design(plan["design"])
    made = [
        ("_base_UNVERIFIED", walls.base(n, plan)),
        ("_walls", [*walls.upper(n, plan), ("wall", walls.courses(n)), *walls.gables(n).items()]),
        ("_portal", [*walls.portal(n, plan), *walls.frame(n).items()]),
        ("_block", list(tower.penthouse(n).items())),
        ("_tower", list(tower.tower(n, plan).items())),
        ("_flat_roof_gear", list(tower.rooftop(n, plan).items())),
    ]
    if "antennas" in plan:
        made.append(("_antennas", list(tower.antennas(n, plan["antennas"]).items())))
    for which, side in enumerate(("_left_wing", "_right_wing")):
        made += [(side + label, pieces) for label, pieces, _ in wing.parts(n, plan, which)]
    return made + [(label, list(p.items())) for label, p in entrances.parts(n, plan)]


def parts(plan):
    """[(label, [(material key, faces), ...], rods)] of a hall in its own frame, at its height."""
    n, up = design(plan["design"]), plan["ridge"]
    long = n["long"] if plan["mirrored"] else None

    def place(ring):
        if long is None:
            return [(s, u, z + up) for s, u, z in ring]
        return [(long - s, u, z + up) for s, u, z in reversed(ring)]

    out = []
    for label, pieces in shared(plan):
        faces = merged(*({key: [place(r) for r in rings]} for key, rings in pieces))
        if label in plan.get("inferred", ()):
            label += "_UNVERIFIED"
        out.append((label, list(faces.items()), []))
    for where in plan["names"]:
        letters = [[(s, u, z + up) for s, u, z in r] for r in entrances.name(n, plan, where)]
        label = f"_{where}_name"
        if label in plan.get("inferred", ()):
            label += "_UNVERIFIED"
        out.append((label, [("letter", letters)], []))
    return out
