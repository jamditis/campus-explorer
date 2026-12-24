"""The north wing: the body with the ribbed bay and the slot, the projecting grid on the court with
its columns, and the brick stair tower on the east side. Pure; `parts` as in tower.py, the numbers
are in northwing.json."""

from facade import blocks

from . import walls


def parts(p):
    c = p["columns"]
    posts = [f for u in c["u"] for f in blocks.box(c["s"], u, c["z"])]
    return [*walls.shells(p), ("_court_columns", [("white", posts)], [])]
