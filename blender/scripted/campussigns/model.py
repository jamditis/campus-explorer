"""The signs that tell a visitor of the campus where they are, each at the place and with the words
that signs.json gives: every sign is one mesh."""

from facade import mesh
from facade.lines import frame

from . import posts, slabs, walls
from .materials import MATERIALS
from .shapes import Stand

KINDS = {
    "slab": lambda stand, v: slabs.slab(stand, v["high"], slabs.faces(v)),
    "board": posts.board,
    "blades": posts.blades,
    "plate": posts.plate,
    "wall": walls.wall,
    "names": walls.names,
    "marquee": walls.marquee,
}


def pieces(plan):
    made = []
    for v in plan["signs"]:
        faces = KINDS[v["kind"]](Stand(tuple(v["at"]), v["looks"]), v)
        mark = "_UNVERIFIED" if v.get("unverified") else ""
        made.append(
            (v["name"].replace(" ", "_") + mark, [(k, f) for k, f in faces.items() if f], [])
        )
    return made


def build(plan, _name):
    made = [("SW_Campus_sign_" + label, parts, rods) for label, parts, rods in pieces(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "campussigns", join=True)
