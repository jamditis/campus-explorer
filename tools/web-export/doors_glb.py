"""A committed tile's door list from its DOOR_* node extras, for a tile exported before the export
wrote one (doors_index.py; build_web.sh writes it on every export since).
  python3 tools/web-export/doors_glb.py models/main/<tile>.glb [--plan BUILDING=PLAN ...]
writes models/main/doors/<tile>.json beside the tile, or nothing when the tile has no doors.
`--plan` gives the interior plan folder for leaves whose extras name none (built before `plan`).
Doorway cuts leave no extras in the tile: their records come only from an export."""

import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doors_index  # noqa: E402


def leaves(glb):
    """[(node name, door dict)] of a GLB's DOOR_* nodes."""
    b = Path(glb).read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    gltf = json.loads(b[20 : 20 + n])
    return [(nd["name"], nd["extras"]["door"]) for nd in gltf.get("nodes", [])
            if nd.get("name", "").startswith("DOOR_") and "door" in nd.get("extras", {})]  # fmt: skip


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("--plan", action="append", default=[], help="BUILDING=PLAN")
    a = ap.parse_args()
    plans = dict(p.split("=", 1) for p in a.plan)
    ls = [
        (name, {**d, "plan": d.get("plan") or plans.get(d.get("building"))})
        for name, d in leaves(a.glb)
    ]
    recs = doors_index.records(ls, [])
    if not recs:
        print(f"{a.glb}: no doors")
        return
    out = Path(a.glb).parent / "doors" / (Path(a.glb).stem + ".json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"doors": recs}, indent=1) + "\n")
    print(f"{out}: {len(recs)} doors")


if __name__ == "__main__":
    main()
