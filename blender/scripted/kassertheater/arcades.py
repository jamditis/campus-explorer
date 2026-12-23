"""The Kasser Theater's two arcades as meshes: the front porch, and the south arcade on its wall
over the street, with the theatre's name on the terrace's wall beside it. What stands where is
worked out from the measured numbers in arcades.json: in porch.py and porchroof.py for the one, in
gallery.py, galleryfit.py, galleryroof.py, street.py and wallsign.py for the other, in glassbay.py
for both. Here the parts get their materials."""

from facade import lowroof, mesh
from facade.lines import frame

from . import (
    gallery,
    galleryfit,
    galleryroof,
    glassbay,
    porch,
    porchroof,
    street,
    wallsign,
)
from .parts import MATERIALS as HOUSE

# key: (kind, name, colour, roughness, metal), as in parts.py
MATERIALS = {
    **{k: HOUSE[k] for k in ("wall", "glass", "maroon", "silver", "zinc", "gutter", "bronze")},
    **{k: HOUSE[k] for k in ("tile", "shade", "letter")},
    "pale": HOUSE["panel"],
    "base": ("stone", "kasser_base", "#d0cabf", 0.88, 0),
    "soffit": ("plaster", "kasser_soffit", "#a98f85", 0.9, 0),
    "lens": ("glass", "lamp_uplight", "#d9d6cc", 0.35, 0),
    "slab": ("concrete", "kasser_slab_1", "#9c8c7c", 0.9, 0),
    "groove": ("concrete", "kasser_slab_groove", "#77746d", 0.95, 0),
    "coping": ("concrete", "kasser_coping", "#d6d4d0", 0.87, 0),
    "louvre": ("metal", "kasser_louvre", "#b9bab6", 0.6, 0.15),
    "cream": ("metal", "kasser_gate", "#d9d0ba", 0.6, 0.05),
    "brass": ("metal", "kasser_brass", "#a98b4f", 0.4, 0.7),
    "red": ("metal", "kasser_red", "#9c2a2c", 0.55, 0),
    "blue": ("glass", "kasser_blue_lamp", "#3d6fb0", 0.3, 0),
    "sign": ("metal", "kasser_sign", "#1b1b1d", 0.55, 0),
}


def build(plan, name):
    base = name.removesuffix("_UNVERIFIED")
    made = [(base + label, pieces, []) for label, pieces in _parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "kassertheater")


def _parts(plan):
    """[(label, [(material key, faces), ...]), ...]"""
    sh, g = porch.Shape(plan), gallery.Gallery(plan)
    runs, boots, straps = porchroof.pipes(sh)
    return [
        ("_front_walls", porch.walls(sh)),
        ("_front_lobby", porch.lobby(sh)),
        ("_front_vestibule_UNVERIFIED", glassbay.front(sh)),
        ("_front_fittings_UNVERIFIED", porch.fittings(sh)),
        ("_front_roof", porchroof.covering(sh)),
        ("_front_eave", [*porchroof.edges(sh), *porchroof.brackets(sh)]),
        ("_front_pipes", [*tubes(runs), ("wall", boots), ("bronze", straps)]),
        ("_south_walls", gallery.walls(g)),
        ("_south_lobby", gallery.lobby(g)),
        ("_south_vestibule_UNVERIFIED", glassbay.south(g)),
        ("_south_floor", gallery.floor(g)),
        ("_south_rails_UNVERIFIED", galleryfit.rails(g)),
        ("_south_fittings_UNVERIFIED", galleryfit.fittings(g)),
        ("_south_roof", galleryroof.covering(g)),
        ("_south_eave", [*galleryroof.edges(g), *galleryroof.brackets(g)]),
        ("_south_pipes", [*tubes(galleryroof.pipes(g)), ("bronze", galleryroof.straps(g))]),
        ("_south_street_wall", street.walls(g)),
        ("_south_street_fittings_UNVERIFIED", street.fittings(g)),
        ("_south_wall_sign_UNVERIFIED", wallsign.sign(plan)),
    ]


def tubes(runs):
    """Square downspouts along their runs of points."""
    return [("gutter", [f for run, w in runs for f in lowroof.square_pipe(run, 0.1, w)])]
