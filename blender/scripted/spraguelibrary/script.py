"""The red script "Cafe Diem" on the canopy as box letters: bright faces, dark sides and backs. The
outlines are in script.json, which names their typeface and its license. Pure."""

import json
from pathlib import Path

from kassertheater.letters import plate

RINGS = json.loads(Path(__file__).with_name("script.json").read_text(encoding="utf-8"))["rings"]


def letters(line, a, z, size, off):
    """The words as (faces, sides and backs) on the wall `line`, from `a` along it. A capital is
    `size` high and stands on the level `z`; `off` are the distances of back and front."""
    left, n = min(x for ring in RINGS for x, _ in ring), len(RINGS)
    made = plate(line, a - left * size, (z, z + size), RINGS, off)
    return made[:n], made[n:]
