"""Apply plan_pins.json to the chunk plan: objects that sessions placed in another tile than the plan's centre rule.

Sessions on the export box moved objects between tiles by editing chunks.json by hand (ws399, ws408, ws409, ws411 and
others); those edits never reached git, so a plan made on another box put the objects back by the rule and a tile drew
them twice. Each such move is a pin here: {"object name": "tile"} moves it, {"object name": null} leaves it out of
every tile. A pin for an object the .blend no longer has is reported and skipped.
  plan_pins.py                  env: WORK (holds chunks.json; rewritten in place), PREFIX
  plan_pins.py --check TILE...  fails when an exported .glb holds an object pinned to no tile (a plan made before its
                                pin, reused with SKIP_PLAN=1)
"""

import json
import os
import re
import struct
import sys
from pathlib import Path


def read_pins():
    pins = json.loads(Path(__file__).with_name("plan_pins.json").read_text())
    return {k: v for k, v in pins.items() if not k.startswith("_")}


def apply(plan, pins, prefix=""):
    """Moves the pinned objects of `plan` in place and returns how many moved."""
    where = {o: t for t, v in plan.items() for o in v["objects"]}
    moved = 0
    for obj, tile in pins.items():
        if tile is not None and prefix and not tile.startswith(prefix):
            continue  # a pin of the other source
        src = where.get(obj)
        if src is None:
            print("plan pin: no object", repr(obj), "in this plan; skipped")
            continue
        if src == tile:
            continue
        plan[src]["objects"].remove(obj)
        if tile is not None:
            if tile not in plan:
                sys.exit(f"plan pin: tile {tile} for {obj!r} is not in the plan")
            plan[tile]["objects"].append(obj)
        print("plan pin:", obj, src, "->", tile)
        moved += 1
    return moved


def names(glb):
    """The names of a .glb's nodes and meshes, without Blender's .001 for a second copy."""
    raw = Path(glb).read_bytes()
    doc = json.loads(raw[20 : 20 + struct.unpack("<I", raw[12:16])[0]])
    found = {n.get("name", "") for key in ("nodes", "meshes") for n in doc.get(key, [])}
    return {re.sub(r"\.\d{3}$", "", n) for n in found}


def back(glb, pins):
    """The objects pinned to no tile that a .glb holds all the same."""
    return sorted(names(glb) & {k for k, tile in pins.items() if tile is None})


def main(args):
    pins = read_pins()
    if args[:1] == ["--check"]:
        bad = [(f, o) for f in args[1:] for o in back(f, pins)]
        for f, o in bad:
            print(f"plan pin: {o!r} is pinned to no tile but stands in {f}: make the plan again")
        return 1 if bad else 0
    path = Path(os.environ.get("WORK", "/workspace/nj-scenes/web/build/main")) / "chunks.json"
    plan = json.loads(path.read_text())
    moved = apply(plan, pins, os.environ.get("PREFIX", ""))
    path.write_text(json.dumps(plan, indent=0))
    print("plan pins:", moved, "moved")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
