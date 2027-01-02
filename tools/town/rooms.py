"""The rooms behind the doors of a town's buildings: each a small model of its own that the viewer
loads when a walker comes near its door (viewer/smallrooms.js).

usage: python tools/town/rooms.py PLACE_DIR OUT_DIR [NAME ...]

A room is a module in PLACE_DIR/rooms/ with KEY (the name of its door, as doorway.leaves had it) and
`room(p)`, which returns
  door     the door's middle at the floor, in the plan's frame
  ring     the corners of the room's inside, in the plan's frame
  floor, ceiling   heights over the sea
  edge     optional: metres from `ring` to the faces of the walls, which have the light of a room;
           0.2 when it is not given (viewer/rooms-math.js EDGE)
  card     optional: where a card lies in it, as a frame (shaped.Shaped) with x across the card, y
           up it and z out of it
  pictures optional: what hangs on its wall, each (frame, wide, high, name): x of the frame across
           it, y up it, z out of it, from its middle; the file models/kit/art/<name>.webp, and for
           a phone <name>-small.webp when there is one
  open     optional: it is a place outdoors, such as a bench (things.py): no light of a room, no
           door, and `floor` is the height that its things lie on
  ways     optional: its named rooms and how one walks to them, for the search, the labels and the
           directions: `building` (the name of its place on the map), `points` {name: (x, y)},
           `walks` (pairs of them), `rooms` {name of a room: its point}, `street` (the point
           before the door), `inside` (the point behind it) and `stairs` (True: steps lead up to
           the door, so a step-free route does not take it)
  draw(m)  draws it
Writes OUT_DIR/<name>.glb with what viewer/smallrooms.json needs in the scene's extras;
tools/web-export/room_pack.mjs packs them. Ends with an error when a part hangs in the air or is
inside out."""

import argparse
import importlib
import importlib.util
import sys
from pathlib import Path

import boards
import build
import byhand
import loose
import mesh
import outward


def modules(folder, names=()):
    """{name: module} of a place's rooms."""
    out = {}
    for path in sorted((Path(folder) / "rooms").glob("*.py")):
        if not names or path.stem in names:
            spec = importlib.util.spec_from_file_location(f"room_{path.stem}", path)
            out[path.stem] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(out[path.stem])
    return out


def facts(module, room, where):
    """What the viewer needs to know of a room before it loads it, in the viewer's frame."""
    ox, oy = where["origin"]
    at = lambda x, y, z: [round(x + ox, 2), round(z, 2), round(-y - oy, 2)]  # noqa: E731
    low, high = room["floor"], room["ceiling"]
    turned = lambda v: [round(v[0], 5), round(v[2], 5), round(-v[1], 5)]  # noqa: E731
    out = {
        "id": module.KEY,
        "place": where["name"],
        "door": at(*room["door"][:2], low),
        "ring": [at(x, y, 0)[::2] for x, y in room["ring"]],
        "y0": round(low - 0.05, 2),
        "y1": round(high + 0.05, 2),
        "ceiling": round(high, 2),
    }
    if room.get("open"):
        out["open"] = True
    if "edge" in room:
        out["edge"] = room["edge"]

    def stand(q):
        x, y, z = q.at(0, 0, 0)
        return {
            "at": [round(x + ox, 4), round(z, 4), round(-y - oy, 4)],
            "across": turned(q.way(1, 0, 0)),
            "up": turned(q.way(0, 1, 0)),
        }

    if q := room.get("card"):
        out["card"] = stand(q)
    if ways := room.get("ways"):
        names = list(ways["points"])
        spot = {name: at(*p, low) for name, p in ways["points"].items()}
        out["ways"] = {
            "building": ways["building"],
            "levels": [{"floor": 1, "y": round(low, 2)}],
            "nodes": [v for x, _, z in spot.values() for v in (x, z, 1)],
            "edges": [[names.index(a), names.index(b), 0] for a, b in ways["walks"]],
            "entrance": [names.index(ways["inside"]), *at(*ways["street"], low)[::2]],
            "rooms": [
                {"name": name, "node": names.index(p), "x": spot[p][0], "z": spot[p][2]}
                for name, p in ways["rooms"].items()
            ],
        } | ({"stairs": True} if ways.get("stairs") else {})
    if hung := room.get("pictures"):
        out["pictures"] = [stand(q) | {"size": [w, h], "name": name} for q, w, h, name in hung]
    return out


def model(room, where):
    """The room as a mesh, and what is wrong with it."""
    m = mesh.Mesh(where["square"], where["name"], "ROOM")
    with m.inferred():
        room["draw"](m)
    _, past = boards.fit(m)
    wrong = [
        f"hangs in the air: {size} m at {at}"
        for at, size in loose.town(m, lambda x, y: room["floor"])
    ]
    wrong += [f"inside out: {name}, {size} m at {at}" for name, at, size in outward.town(m)]
    wrong += [f"words past their board: {line}" for line in past]
    return m, wrong


def main():
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("place", type=Path)
    ask.add_argument("out", type=Path)
    ask.add_argument("names", nargs="*")
    args = ask.parse_args()
    sys.path.insert(0, str(args.place))
    where = build.read(args.place, "place")
    p = None  # the campus model has this place's ground: its rooms bring their own heights
    if (args.place / "plan.json").exists():
        p = build.Plan(build.read(args.place, "plan"), importlib.import_module("own"))
        byhand.modules(args.place)  # a room imports what it shares with its outside: hand_<name>
    args.out.mkdir(parents=True, exist_ok=True)
    bad = False
    for name, module in modules(args.place, args.names).items():
        room = module.room(p)
        m, wrong = model(room, where)
        for line in wrong:
            print(f"{name}: {line}")
        bad = bad or bool(wrong)
        mesh.write_glb(
            m.square(None, None, where["origin"]),
            args.out / f"{name}.glb",
            {"room": facts(module, room, where)},
            "campus-explorer tools/town/rooms.py",
        )
        print(f"{name}: {m.triangles()} triangles")
    if bad:
        raise SystemExit("some parts are wrong")


if __name__ == "__main__":
    main()
