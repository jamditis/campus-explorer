"""A house of the university on Normal Avenue as faces, from its plan file. Pure."""

from . import chimneys, porches, roofs, walls
from .planes import sheds

UNSEEN = "_UNVERIFIED"
SIDES = ("north", "west", "south", "east")


def parts(plan):
    """[(label, [(material key, faces), ...], rods)]: a label ends in `_UNVERIFIED` where the part
    is inferred. What a wall or a porch belongs to stands in its `part`."""
    made, slopes = {}, sheds(plan)

    def put(label, pieces):
        store = made.setdefault(label, {})
        for key, faces in pieces.items():
            store.setdefault(plan["keys"].get(key, key), []).extend(faces)

    roof, pipes = roofs.made(plan, slopes, plan["shingles"])
    put("_roof", roof)
    put("_downspouts" + UNSEEN, {"trim": pipes})
    for k, body in enumerate(plan["bodies"]):
        for look in SIDES:
            n = body.get(look, {})
            if n is None:
                continue
            seen, guessed = walls.wall(body, look, slopes, plan["siding"], k)
            put("_walls", seen)
            put("_walls" + UNSEEN, guessed)
        put(
            "_corner_boards" + UNSEEN,
            {
                plan["siding"].get("corner_key", "trim"): walls.corner_boards(
                    body, slopes, plan["siding"], k
                )
            },
        )
        if body.get("foot", plan["foot"]) is not None:  # a dormer stands on a roof
            put("_foundation" + UNSEEN, {"base": walls.foundation(body, plan["foot"], k)})
    for n in plan.get("chimneys", ()):
        put("_chimneys", chimneys.chimney(n))
    for n in plan.get("porches", ()):
        put(n["part"], porches.made(n))
    return [(label, [(k, f) for k, f in store.items() if f], []) for label, store in made.items()
            if any(store.values())]  # fmt: skip
