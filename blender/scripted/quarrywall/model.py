"""The rock face behind Lot 60 (face.py) as one object, in the stone of the campus's boulders."""

import kit
from quarrywall import face


def build(plan, name):
    b, colour = kit.Builder(name), plan["colour"]
    corners, faces = face.surface(plan)
    # the material of the boulders of the same colour (fixtures.boulder)
    stone = kit.mat("stone", f"boulder_{colour[1:]}", kit.srgb(colour), rough=0.95)
    b.faces(corners, faces, stone, smooth=False)
    return [b.finish(weld=0, recalc=False)]
