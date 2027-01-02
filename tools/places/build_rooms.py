"""Build viewer/rooms.json: room numbers and the volumes of the buildings that have a real interior.

Reads every scripted interior plan (blender/scripted/<area>/interior.json, its rough entries made
into floors by blender/scripted/rough.py) whose objects are in the published tiles, through the
plan's own label rule (blender/scripted/rooms.py `labels`), so no Blender is needed. Each area with
an interior gives one volume: the floor outline, from the lowest floor (the foot of a hall whose
rows step down) up to the top of the shell building that holds it (LID over the highest ceiling when
there is none), with the floor levels and the highest interior ceiling. The name comes from the
viewer place within the outline or from the rough plan when the building marker is outside that part
of the floor.

Coordinates are written in the viewer frame: x east, y up, z = -model y, metres.

Usage:
    python3 tools/places/build_rooms.py --out _site/viewer/rooms.json   # as site.sh runs it
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender" / "scripted"
sys.path.insert(0, str(SCRIPTED))

import auditorium  # noqa: E402
import layout  # noqa: E402
import rooms  # noqa: E402
import rough  # noqa: E402


def tile_names(tiles):
    """Object names in the published tiles (`tiles`: models/main): each .glb's node names, read
    from its JSON chunk only."""
    out = set()
    for f in sorted(Path(tiles).glob("**/*.glb")):
        with open(f, "rb") as h:
            size = struct.unpack("<I", h.read(20)[12:16])[0]
            out.update(n.get("name", "") for n in json.loads(h.read(size)).get("nodes", []))
    return out


def exported(floors, names):
    """Are an interior plan's objects in the tiles? interior.py names each floor's objects
    SW_<floor name>_...; the exporter joins some of them, so any one of them is enough."""
    return any(n.startswith(f"SW_{f['name']}_") for f in floors for n in names)


# The university's own short names (Joe's usage and the building's signs), for search
SHORT = {"College of Communication and Media": "CCOM"}


# The viewer lights only what faces down in a volume's top half metre (rooms-math.js interiorLit:
# above it lie roofs). Without a shell the volume ends this far over the ceiling, so that the walls
# are lit up to it.
LID = 0.5


def wall(outline, inner):
    """The shell's wall from the plan: the least distance from a point of its inner line
    (`inside`) to the outline, metres. The viewer lights nothing nearer the outline than this
    (window reveals, the outer face)."""
    gaps = []
    for x, y in (p[:2] for p in inner):
        best = float("inf")
        for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1], strict=True):
            vx, vy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / ((vx * vx + vy * vy) or 1e-9)))
            best = min(best, ((x - ax - t * vx) ** 2 + (y - ay - t * vy) ** 2) ** 0.5)
        gaps.append(best)
    return round(min(gaps), 2)


def inside(ring, x, y):
    """Is (x, y) inside the closed ring [[x, y], ...]? Even-odd rule."""
    hit = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1], strict=True):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


SIGHT = 7.0  # metres: farther open view does not make a room's first picture better
HALF = 6  # steps of 5 degrees on each side: about what a screen shows


def facing(floors, x, y):
    """The point (model metres) that a visitor who arrives at (x, y) looks at: the way along
    which these floors leave the most open view at eye height. Doorways count as shut, so the
    view stays in the room, and glass counts as wall."""
    lines = []
    for f in floors:
        eye = f["floor"] + 1.6
        lines += [w["path"] for w in f.get("walls", [])]
        lines += [[d["p"], d["q"]] for w in f.get("walls", []) for d in rooms.leaves(w, f["floor"])]
        tall = [t for t in [*f.get("blocks", []), *f.get("items", [])] if t["z0"] < eye < t["z1"]]
        rings = [f.get("inside") or f["outline"], *(t["ring"] for t in tall)]
        lines += [[*ring, ring[0]] for ring in rings]
    sides = [(a, b) for line in lines for a, b in zip(line, line[1:], strict=False)]
    open_ = []
    for k in range(72):
        dx, dy = math.cos(math.radians(k * 5)), math.sin(math.radians(k * 5))
        far = SIGHT
        for a, b in sides:
            ex, ey = b[0] - a[0], b[1] - a[1]
            cross = dx * ey - dy * ex
            if abs(cross) < 1e-12:
                continue
            t = ((a[0] - x) * ey - (a[1] - y) * ex) / cross
            u = ((a[0] - x) * dy - (a[1] - y) * dx) / cross
            if 0 < t < far and 0 <= u <= 1:
                far = t
        open_.append(far)
    best = max(range(72), key=lambda k: sum(open_[(k + i) % 72] for i in range(-HALF, HALF + 1)))
    turn = math.radians(best * 5)
    return x + 3 * math.cos(turn), y + 3 * math.sin(turn)


def _view(ring):
    return [[round(p[0], 2), round(-p[1], 2) + 0.0] for p in ring]


def _lowest(f):
    """A floor's height, or that of the foot of a hall whose rows step down from it."""
    hall = any(s["kind"] == "auditorium" for s in f.get("fitout", []))
    return round(f["floor"] + (auditorium.BOTTOM if hall else 0), 2)


def area(name, floors, places, buildings, short=SHORT, rough_plan=False, part_of=None):
    """Volume and rooms of one area's interior plan (`floors`: the plan's `interiors` list).

    `places`: viewer places ({name, kind, x, z}); `buildings`: the area's shell buildings
    ({ring, top}) in model metres; `part_of`: the name of the building this plan is a part of.
    Returns {"volumes": [one], "rooms": [...]}.
    """
    floors = sorted(floors, key=lambda f: f["level"])
    outline = [p[:2] for p in floors[0]["outline"]]
    building = part_of or next(
        (
            p["name"]
            for p in places
            if p.get("kind") == "building" and inside(outline, p["x"], -p["z"])
        ),
        floors[0].get("building", name),
    )
    cx = sum(p[0] for p in outline) / len(outline)
    cy = sum(p[1] for p in outline) / len(outline)
    tops = [b["top"] for b in buildings if "top" in b and inside(b["ring"], cx, cy)]
    level_y = {f["level"]: f["floor"] for f in floors}
    volume = dict(
        id=name,
        building=building,
        short=short.get(building, ""),
        ring=_view(outline),
        y0=min(_lowest(f) for f in floors),
        y1=max(tops) if tops else max(f["ceiling"] for f in floors) + LID,
        ceiling=max(f["ceiling"] for f in floors),
        levels=[dict(floor=n, y=y) for n, y in sorted({(f["level"], f["floor"]) for f in floors})],
        # closed blocks (stair and lift cores): nobody stands inside one (rooms-math.js standY)
        blocks=[
            dict(ring=_view(b["ring"]), y0=b["z0"], y1=b["z1"])
            for f in floors
            for b in f.get("blocks", [])
            if not b.get("open")  # a stair one can climb
        ],
        unverified=sorted({f["unverified"] for f in floors if f.get("unverified")}),
    )
    if floors[0].get("inside"):
        volume["edge"] = wall(outline, floors[0]["inside"])
    if rough_plan:  # made from a footprint (rough.py), not drawn: lit as a rough interior
        volume["rough"] = True
    out = []
    for lab in rooms.labels(floors):
        level = [f for f in floors if f["level"] == lab["floor"]]
        fx, fy = facing(level, lab["x"], lab["y"])
        out.append(
            dict(
                name=lab["name"],
                x=lab["x"],
                z=round(-lab["y"], 2) + 0.0,
                y=level_y[lab["floor"]],
                face=[round(fx, 2), round(-fy, 2) + 0.0],
                floor=lab["floor"],
                building=building,
                unverified=bool(lab["unverified"]),
            )
        )
    return dict(volumes=[volume], rooms=out)


def plans(scripted=SCRIPTED):
    """Every interior plan as (file, data); a plan that is `part_of` another area's building (its
    folder's name) comes after the others."""
    found = [(p, json.loads(p.read_text())) for p in Path(scripted).glob("*/interior.json")]
    return sorted(found, key=lambda one: ("part_of" in one[1], one[0]))


def town(small):
    """The volumes and the rooms of the small rooms that say where one walks in them (viewer/
    smallrooms.json, tools/town/rooms.py). `map`: the place they are in; it is missing for
    Montclair. Their volumes give no light: a small room has its light while it stands."""
    volumes, rooms = [], []
    for one in json.loads(Path(small).read_text())["rooms"]:
        if "ways" not in one:
            continue
        ways, where = one["ways"], {} if one["place"] == "montclair" else {"map": one["place"]}
        level = ways["levels"][0]
        volumes.append(
            dict(id=one["id"], building=ways["building"], short="", levels=ways["levels"])
            | {key: one[key] for key in ("ring", "y0", "y1", "ceiling", "edge") if key in one}
            | {"blocks": [], "small": True}
            | where
        )
        rooms += [
            dict(name=r["name"], x=r["x"], z=r["z"], y=level["y"], floor=level["floor"])
            | dict(building=ways["building"], unverified=True)
            | where
            for r in ways["rooms"]
        ]
    return volumes, rooms


def build(
    scripted=SCRIPTED,
    places_file=ROOT / "viewer" / "places.json",
    tiles=ROOT / "models" / "main",
    small=ROOT / "viewer" / "smallrooms.json",
):
    """Volumes and rooms of every interior plan whose objects the tiles carry: a plan not yet built
    and exported gives no volume and no room, so the viewer never names an interior it cannot
    show."""
    places = json.loads(Path(places_file).read_text())["places"]
    names = tile_names(tiles)
    out = dict(
        source="blender/scripted/<area>/interior.json: room numbers from the floor signs",
        builder="tools/places/build_rooms.py",
        frame="three.js viewer metres: x east, y up, z = -model y (grid north is -z)",
        volumes=[],
        rooms=[],
        closed=[],
    )
    shut, named = layout.closed(), {}
    for plan, data in plans(scripted):
        floors = rough.expand(data)
        if plan.parent.name in shut:  # a closed building: no volume, no rooms; its outline and door
            entry = shut[plan.parent.name]
            outline = [p[:2] for p in sorted(floors, key=lambda f: f["level"])[0]["outline"]]
            dx, dy, dz = entry["door"]
            out["closed"].append(
                dict(
                    id=plan.parent.name,
                    building=entry["building"],
                    ring=_view(outline),
                    door=[dx, dz, round(-dy, 2) + 0.0],
                )
            )
            continue
        if not floors or not exported(floors, names):
            continue
        buildings = []
        for other in sorted(plan.parent.glob("*.json")):
            buildings += json.loads(other.read_text()).get("buildings", [])
        whole = data.get("part_of")
        if whole and whole not in named:  # its building is not in the tiles
            continue
        one = area(
            plan.parent.name,
            floors,
            places,
            buildings,
            rough_plan=bool(data.get("rough")),
            part_of=named.get(whole),
        )
        named[plan.parent.name] = one["volumes"][0]["building"]
        out["volumes"] += one["volumes"]
        out["rooms"] += one["rooms"]
    volumes, rooms = town(small)
    out["volumes"] += volumes
    out["rooms"] += rooms
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "viewer" / "rooms.json")
    args = parser.parse_args(argv)
    out = build()
    args.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"{args.out}: {len(out['volumes'])} volumes, {len(out['rooms'])} rooms")
    return 0


if __name__ == "__main__":
    sys.exit(main())
