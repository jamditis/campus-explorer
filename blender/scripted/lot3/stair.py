"""The open concrete stair at the west wall of the Panzer Athletic Center, over Lot 3: up from the
opening at its south end to a landing, round, and up beside the lane to the landing at the hall's
wall, with solid parapets.

Pure; a part is (label, [(material key, faces), ...], rods), in the field's own frame: s along the
hall's wall, u away from the hall.
"""

from facade.blocks import box


def extruded(profile, u, keys):
    """A closed solid over an outline in (s, z), anticlockwise as one sees it from the hall's side
    of the lane (s to the right), between two values of u: {key: faces}. `keys` names the side at
    the smaller u, the one at the larger u and the band between them."""
    low, high = ([(s, e, z) for s, z in profile] for e in u)
    n = len(profile)
    band = [[low[i], high[i], high[(i + 1) % n], low[(i + 1) % n]] for i in range(n)]
    out = {}
    for key, faces in zip(keys, ([low], [high[::-1]], band), strict=True):
        out.setdefault(key, []).extend(faces)
    return out


def flight(foot, head, risers, thick):
    """The outline in (s, z) of a flight with a straight underside. Its last riser is the edge of
    the floor at `head`."""
    (s0, z0), (s1, z1) = foot, head
    rise, tread = (z1 - z0) / risers, (s1 - s0) / (risers - 1)
    line = [(s0, z0 - thick), (s0, z0)]
    for i in range(1, risers):
        line += [(s0 + (i - 1) * tread, z0 + i * rise), (s0 + i * tread, z0 + i * rise)]
    line.append((s1, z1 - rise - thick))
    return line if s1 < s0 else line[::-1]


def parapet(floor, under, over):
    """The outline of a parapet beside a floor line that runs toward smaller s."""
    return [(s, z + over) for s, z in floor] + [(s, z - under) for s, z in reversed(floor)]


def parts(plan):
    n = plan
    low, high = n["landing"], n["platform"]
    (hall, outer), (inner, middle) = n["u"], n["wall_between"]
    thick, wall, (under, over) = n["slab"], n["wall"], n["parapet"]
    inside = outer - wall
    north, south = low["s"][1], high["s"][0]
    known, guess = {}, {}

    def add(to, made):
        for key, faces in made.items():
            to.setdefault(key, []).extend(faces)

    # the parapet along the lane in one piece, then those over the two ends
    up = ((low["s"][0], low["z"]), (high["s"][1], high["z"]))
    line = [(north, low["z"]), *up, (south, high["z"])]
    add(known, extruded(parapet(line, under, over), (inside, outer), ("tan", "maroon", "maroon")))
    for s, z, out in (
        ((south, south + wall), high["z"], (3, 5)),
        ((north - wall, north), low["z"], (1, 5)),
    ):  # `out`: the side that looks out and the coping
        for i, face in enumerate(box(s, (hall, inside), (z - under, z + over))):
            add(known, {"maroon" if i in out else "tan": [face]})
    # the two landings, the flight beside the lane with its inner parapet, the wall at the south end
    for s, z in (
        ((south + wall, high["s"][1]), high["z"]),
        ((low["s"][0], north - wall), low["z"]),
    ):
        add(known, {"tan": box(s, (hall, inside), (z - thick, z))})
    add(known, extruded(flight(*up, n["up"], thick), (middle, inside), ("tan",) * 3))
    add(known, extruded(parapet(up, under, over), (inner, middle), ("tan",) * 3))
    add(known, {"white": box((south, south + wall), n["end_wall"], (n["foot"], high["z"] - under))})

    # the flight at the hall's wall, the parapet over its well, the posts
    down = ((n["down_foot"], n["ground"]), (low["s"][0], low["z"]))
    add(guess, extruded(flight(*down, n["down"], thick), (hall, inner), ("tan",) * 3))
    s, z = (high["s"][1], high["s"][1] + wall), (high["z"] - under, high["z"] + over)
    add(guess, {"tan": box(s, (hall, inner), z)})
    for at in n["posts"]:
        top = (low if at > low["s"][0] else high)["z"] - under
        add(guess, {"white": box((at - 0.15, at + 0.15), (inside, outer), (n["foot"], top))})
    door = {"door": box(n["door"]["s"], n["door"]["u"], (high["z"], n["door"]["top"]))}
    return [
        ("", list(known.items()), []),
        ("_lower_flight_UNVERIFIED", list(guess.items()), []),
        ("_door_UNVERIFIED", list(door.items()), []),
    ]
