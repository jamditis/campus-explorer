"""The long south wall of the College behind Morehead Hall: five tall windows whose dark middle row
hides floor 2, the loading dock's red roller door and the door beside it, a base of cast stone, a
string course, downspouts and wedge lamps. Pure. Along this wall `a` is the place u."""

from facade.lines import Line
from facade.lowroof import square_pipe
from facade.masonry import block
from facade.patchwork import Piece, around, box, skin

from . import glazing
from .fittings import wedge_lamps


def wall_line(plan):
    return Line((plan["wall"]["s"], 0.0), 90)


def windows(plan):
    """The openings from west to east; one over the dock's door has its sill under floor 2."""
    n = plan["windows"]
    return [
        {"at": a, "half": n["half"], "head": n["head"], "foot": n["short"].get(str(i), n["foot"])}
        for i, a in enumerate(n["at"])
    ]


def doors(plan):
    """The two openings at the dock: [(a0, a1, z0, z1)]."""
    d = plan["dock"]
    return [(*d[k]["a"], d["sill"], d[k]["head"]) for k in ("roller", "person")]


def _wall(plan, line):
    """The wall with its openings, and a plain raised lintel over each window."""
    w, n = plan["wall"], plan["windows"]
    lintel, pieces, taken = n["lintel"], [], []
    for o in windows(plan):
        a0, a1, z = o["at"] - o["half"], o["at"] + o["half"], o["head"]
        over = lintel["over"]
        pieces.append(
            Piece(
                [(a0 - over, z), (a0, z), (a1, z), (a1 + over, z), (a1 + over, z + lintel["high"])]
                + [(a0 - over, z + lintel["high"])],
                -lintel["out"],
                "wall",
            )
        )
        taken.append(
            [(a0, o["foot"]), (a1, o["foot"]), (a1, z), (a1 + over, z)]
            + [(a1 + over, z + lintel["high"]), (a0 - over, z + lintel["high"]), (a0 - over, z)]
            + [(a0, z)]
        )
    taken += [box(*d) for d in doors(plan)]
    face = box(*w["u"], w["foot"], w["top"])
    pieces += [Piece(r, 0.0, "wall") for r in around(face, taken)]
    return list(skin(line, pieces, w["thick"]).items())


def _between(ends, holes):
    """The stretches of `ends` that the `holes` (a0, a1) leave free."""
    cuts = [ends[0], *(v for h in sorted(holes) for v in h), ends[1]]
    return [p for p in zip(cuts[::2], cuts[1::2], strict=True) if p[1] > p[0]]


def _bands(plan, line):
    """String course between the windows, base and foot of cast stone, and the windows' sills."""
    w, s, p = plan["wall"], plan["string"], plan["plinth"]
    a0, a1 = w["u"]
    made = windows(plan)
    string = []
    for a in _between((a0, a1), [(o["at"] - o["half"], o["at"] + o["half"]) for o in made]):
        string += block(line, a, (-s["out"], 0.0), s["z"])
    base = []
    for a in _between((a0, a1), [d[:2] for d in doors(plan)]):
        base += block(line, a, (-p["out"], 0.0), p["z"])
    base += block(line, (a0, a1), (-p["foot_out"], 0.0), (w["foot"] + 0.02, p["foot"]))
    for o in made:
        z, out = o["foot"], plan["windows"]["sill"]
        a = o["at"] - o["half"] + 0.002, o["at"] + o["half"] - 0.002
        deep = plan["windows"]["frame"]["front"] + 0.04
        string += block(line, a, (-out, deep), (z - 0.035, z + 0.012))
    return [("wall", string), ("base", base)]


def _sashes(plan, line):
    """The windows' frames, their panes, the dark panel before floor 2 and the pale strip on it."""
    n, out, dark, pale = plan["windows"], [], [], []
    m = n["middle"]
    for o in windows(plan):
        rows = [z for z in n["transoms"] if z > o["foot"] + 0.2]
        hole = {"at": o["at"], "half": o["half"], "head": o["head"], "foot": o["foot"]}
        frame = dict(n["frame"], foot=o["foot"])
        out += glazing.sash(line, hole, frame, n["mullions"], rows, n["fin"])
        a = o["at"] - o["half"] + 0.03, o["at"] + o["half"] - 0.03
        dark += block(line, a, m["d"], m["dark"])
        pale += block(line, a, m["d"], m["pale"])
    return out, [("flashing", dark), ("blind", pale)]


def _blinds(plan, line):
    n, faces = plan["windows"], []
    b = n["blind"]
    for o in windows(plan):
        for low, high in b["z"]:
            if low > o["foot"]:
                hole = {"at": o["at"], "half": o["half"], "head": high, "foot": low}
                frame = {"foot": low, "edge": 0.0, "bar": 0.0}
                part = {"d": b["d"], "gap": 0.035, "foot": low}
                faces += glazing.blinds(line, hole, frame, n["mullions"], part)[0][1]
    return [("blind", faces)]


def _dock(plan, line):
    """The roller door: a curtain of slats between guides under a dark head; and the glazed door
    beside it, both shut."""
    d = plan["dock"]
    (a0, a1), top, sill, bar = d["roller"]["a"], d["roller"]["head"], d["sill"], 0.07
    front, slat = d["roller"]["d"], d["roller"]["slat"]
    steel = [
        r
        for a, z in (
            ((a0, a0 + bar), (sill, top)),
            ((a1 - bar, a1), (sill, top)),
            ((a0 + bar, a1 - bar), (top - bar, top)),
        )
        for r in block(line, a, (front - 0.05, front + 0.12), z)
    ]
    n = round((top - bar - sill) / slat)
    ups = [sill + (top - bar - sill) * i / n for i in range(n + 1)]
    edge = [(front + 0.09, ups[0])]
    for z0, z1 in zip(ups, ups[1:], strict=False):
        edge += [(front + 0.02, z0), (front, z0 + 0.3 * (z1 - z0)), (front, z1 - 0.02)]
    edge += [(front + 0.02, ups[-1]), (front + 0.09, ups[-1])]
    ends = [[(*line.at(a, y), z) for y, z in edge] for a in (a0 + bar - 0.01, a1 - bar + 0.01)]
    red = [ends[0], ends[1][::-1]]
    count = len(edge)
    for i in range(count):
        j = (i + 1) % count
        red.append([ends[0][j], ends[0][i], ends[1][i], ends[1][j]])
    (b0, b1), high, deep = d["person"]["a"], d["person"]["head"], d["person"]["d"]
    jamb, stile = 0.05, 0.12
    parts = [((b0, b0 + jamb), (sill, high)), ((b1 - jamb, b1), (sill, high))]
    parts.append(((b0 + jamb, b1 - jamb), (high - jamb, high)))
    leaf = [r for a, z in parts for r in block(line, a, (deep - 0.03, deep + 0.09), z)]
    c0, c1, z0, z1 = b0 + jamb + 0.004, b1 - jamb - 0.004, sill + 0.01, high - jamb - 0.004
    parts = [((c0, c0 + stile), (z0, z1)), ((c1 - stile, c1), (z0, z1))]
    parts += [((c0 + stile, c1 - stile), z) for z in ((z0, z0 + 0.28), (z1 - stile, z1))]
    leaf += [r for a, z in parts for r in block(line, a, (deep, deep + 0.05), z)]
    pane = box(c0 + stile - 0.01, c1 - stile + 0.01, z0 + 0.27, z1 - stile + 0.01)
    glass = [[(*line.at(a, deep + 0.025), z) for a, z in pane]]
    pull = block(line, (c0 + 0.045, c0 + 0.075), (deep - 0.05, deep + 0.01), (138.5, 138.75))
    return [("grille", steel), ("dock", red), ("frame", leaf), ("glass", glass), ("zinc", pull)]


def _spouts(plan, line):
    """The dark red downspouts: a neck back from the gutter, straight down, a shoe at the ground."""
    n, faces = plan["spouts"], []
    near, step = n["off"] + n["wide"] / 2, plan["plinth"]["out"] + n["off"] + n["wide"] / 2
    out, z = n["gutter"]
    for a, foot in n["at"]:
        ways = [(out, z), (out, z - 0.12), (near, n["bend"]), (near, plan["plinth"]["z"][1] + 0.1)]
        ways += [(step, plan["plinth"]["z"][1] - 0.02), (step, foot)]
        faces += square_pipe([(*line.at(a, -o), h) for o, h in ways], n["wide"], (0.0, 1.0))
        for h in (145.0, 142.2, 139.6):  # the straps that hold it
            faces += block(line, (a - 0.075, a + 0.075), (-near - 0.02, 0.02), (h, h + 0.04))
    return [("spout", faces)]


def parts(plan):
    line = wall_line(plan)
    sashes, middle = _sashes(plan, line)
    return [
        ("_south_wall", _wall(plan, line) + _bands(plan, line), []),
        ("_south_windows", sashes, []),
        ("_south_window_middle_UNVERIFIED", middle, []),
        ("_south_blinds_UNVERIFIED", _blinds(plan, line), []),
        ("_dock_doors", _dock(plan, line), []),
        ("_south_downspouts", _spouts(plan, line), []),
        ("_south_lamps", wedge_lamps(line, plan["lamps"]["at"], plan["lamps"]), []),
    ]
