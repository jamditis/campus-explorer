"""The north side of Cole Hall: the ends of both wings with their great arched windows, and the
gable wing toward the Alumni Green.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from facade.corners import Cornered

from . import greengable, wingwall


def end(p):
    """The end of a wing: [(material key, faces), ...]."""
    line = Cornered(p["start"], 180, p["long"])
    pieces = wingwall.hall(p["long"], p["great"], p["blinds"])
    pieces += wingwall.base(p["long"], p["small"], p["foot"])
    return [*wingwall.skin(line, pieces).items(), ("wall", wingwall.plinth(line, 0, p["long"]))]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    ends = [(p["label"], end(p), []) for p in plan["ends"]]
    return [*ends, *greengable.parts(plan["green"])]
