"""The tower: its outline with the grids, the ribbed bays and the slots, in one body over and one
under the cantilever, the band that hangs under the block in the south-east, the stair shaft in the
court, and the storeys near the ground. Pure; `parts` gives [(label, pieces, rods)], the numbers are
in tower.json."""

from . import walls


def parts(p):
    return walls.shells(p)
