"""Apply plan_pins.json to the chunk plan: objects that sessions placed in another tile than the plan's centre rule.

Sessions on the export box moved objects between tiles by editing chunks.json by hand (ws399, ws408, ws409, ws411 and
others); those edits never reached git, so a plan made on another box put the objects back by the rule and a tile drew
them twice. Each such move is a pin here: {"object name": "tile"} moves it, {"object name": null} leaves it out of
every tile. A pin for an object the .blend no longer has is reported and skipped.
env: WORK (holds chunks.json; rewritten in place)
"""

import json
import os
import sys

WORK = os.environ.get("WORK", "/workspace/nj-scenes/web/build/main")
PREFIX = os.environ.get("PREFIX", "")
pins = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan_pins.json")))
pins = {k: v for k, v in pins.items() if not k.startswith("_")}
path = os.path.join(WORK, "chunks.json")
plan = json.load(open(path))
where = {o: t for t, v in plan.items() for o in v["objects"]}
moved = 0
for obj, tile in pins.items():
    if tile is not None and PREFIX and not tile.startswith(PREFIX):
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
json.dump(plan, open(path, "w"), indent=0)
print("plan pins:", moved, "moved")
