"""The south gable of Cole Hall: its wall with the curved top, the bell, the letters, the main door
and the steps before it.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. Along the wall `a` runs to the east from the gable's middle.
"""

import math

from facade import lowroof, masonry, patchwork
from facade.lines import Line

from . import bell, gable, lettering, maindoor, steps, trim


def blind(a, z):
    """How far down the blind of the window at (a, z) hangs: 1 covers the upper pane, 2 both; one
    window in five has none. A fixed noise, so that no two builds differ; for the windows whose
    blinds the photographs do not show."""
    v = math.sin(12.9898 * a + 78.233 * z) * 43758.5453
    v -= math.floor(v)
    return 0.6 + 1.4 * v if v < 0.8 else None


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    line = Line((plan["middle"], plan["wall"]["u"]), 0)
    back = Line((plan["middle"], plan["wall"]["u"] + plan["big"]["deep"]), 0)
    wall = patchwork.skin(line, gable.wall(plan), plan["wall"]["thick"])
    hood, feet = trim.door_hood(line, plan)
    mould = [*trim.bands(line, plan), *trim.labels(line, plan), *trim.aprons(line, plan)]
    mould += [*trim.belfry(line, plan), *feet]
    ring, rods = bell.parts(line, plan["bell"])
    way = Line((plan["steps"]["middle"], plan["wall"]["u"]), 0)
    lit = Line((plan["lamps"]["middle"], plan["wall"]["u"]), 0)
    treads, risers, mat = steps.flight(way, plan["steps"])
    side = steps.cheeks(way, plan["cheeks"], plan["steps"]["foot"])
    carried = [*steps.lamps(lit, plan["lamps"]), *steps.pots(way, plan["pots"])]
    pots = [piece for piece in carried if piece[0] != "green"]
    plants = [piece for piece in carried if piece[0] == "green"]
    h = plan["horn"]
    horn = masonry.block(line, h["a"], (-h["out"], 0.02), h["z"])
    red, shut = [], []
    for a in plan["inlet"]["couplings"]:
        (s, u), z = line.at(a, -plan["plinth"]["base"]), plan["inlet"]["at"]
        run = [(s, u + plan["inlet"]["deep"] + 0.02, z), (s, u + 0.03, z - 0.03)]
        skin, ends = lowroof.pipe(run, plan["inlet"]["radius"], 12)
        red, shut = red + skin, shut + ends
    v = plan["vent"]
    vent = masonry.block(Line((plan["middle"], v["u"]), 0), v["a"], (-v["out"], 0.02), v["z"])
    small = [("round horn", red), ("horn", shut), ("brownstone", vent)]
    return [
        ("_gable", [*wall.items(), ("wall", mould), ("round wall", hood)], []),
        ("_door", maindoor.fittings(plan["door"], plan["big"]["deep"], line), []),
        (
            "_letters",
            [("letter", lettering.plates(back, plan["letters"])), ("horn", horn), *small],
            [],
        ),
        ("_bell", ring, rods),
        ("_steps", [("tread", treads), ("brownstone", risers), ("mat", mat), ("wall", side)], []),
        (
            "_steps_fittings",
            [*pots, ("iron", steps.rails(way, plan["rails"]))],
            steps.posts(way, plan["rails"]),
        ),
        ("_pot_plants_UNVERIFIED", plants, []),
    ]
