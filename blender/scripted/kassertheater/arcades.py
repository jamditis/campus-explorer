"""The Kasser Theater's two arcades as meshes: the front porch, and the south arcade on its wall
over the street, with the theatre's name on the terrace's wall beside it. What stands where is
worked out from the measured numbers in arcades.json: in porch.py and porchroof.py for the one, in
gallery.py, galleryfit.py, galleryroof.py, street.py, wallsign.py and deckdoor.py for the other, in
glassbay.py for both. Here the parts get their materials."""

import kit
from facade import lowroof
from kasseraccess import terrace

from . import (
    deckdoor,
    gallery,
    galleryfit,
    galleryroof,
    glassbay,
    porch,
    porchroof,
    street,
    wallsign,
)


def _materials():
    m, c = kit.mat, kit.srgb
    return {
        "wall": m("plaster", "kasser_wall", c("#e6dfd1"), 0.91),
        "base": m("stone", "kasser_base", c("#d0cabf"), 0.88),
        "glass": m("glass", "window", c("#2b3640"), 0.15),
        "maroon": m("metal", "kasser_maroon", c("#7a3c42"), 0.58, metal=0.27),
        "silver": m("metal", "kasser_silver", c("#a9adac"), 0.4, metal=0.6),
        "zinc": m("metal", "kasser_zinc", c("#8b9095"), 0.5, metal=0.5),
        "gutter": m("metal", "kasser_gutter", c("#676c73"), 0.45, metal=0.5),
        "soffit": m("plaster", "kasser_soffit", c("#a98f85"), 0.9),
        "bronze": m("metal", "kasser_bronze", c("#2f2b28"), 0.5, metal=0.4),
        "lens": m("glass", "lamp_uplight", c("#d9d6cc"), 0.35),
        "tile": m("rooftile", "kasser_clay", c("#b5583c"), 0.75),
        "shade": m("metal", "kasser_shade", c("#2a1712"), 0.9),
        "slab": m("concrete", "kasser_slab_1", c("#9c8c7c"), 0.9),
        "groove": m("concrete", "kasser_slab_groove", c("#77746d"), 0.95),
        "coping": m("concrete", "kasser_coping", c("#d6d4d0"), 0.87),
        "pale": m("metal", "kasser_panel", c("#dddcd4"), 0.5, metal=0.05),
        "louvre": m("metal", "kasser_louvre", c("#b9bab6"), 0.6, metal=0.15),
        "cream": m("metal", "kasser_gate", c("#d9d0ba"), 0.6, metal=0.05),
        "brass": m("metal", "kasser_brass", c("#a98b4f"), 0.4, metal=0.7),
        "red": m("metal", "kasser_red", c("#9c2a2c"), 0.55),
        "blue": m("glass", "kasser_blue_lamp", c("#3d6fb0"), 0.3),
        "sign": m("metal", "kasser_sign", c("#1b1b1d"), 0.55),
        "letter": m("metal", "kasser_letter", c("#8a6a4a"), 0.5, metal=0.3),
    }


def build(plan, name):
    m, base = _materials(), name.removesuffix("_UNVERIFIED")

    def at(s, u, z):
        return (*terrace.place(plan, s, u), z)

    made = []

    def part(label, pieces):
        """One object of `pieces`, (material key, faces); a key that starts with round is smooth."""
        b = kit.Builder(base + label)
        for key, faces in pieces:
            *smooth, key = key.split()
            for ring in faces:
                b.faces([at(*p) for p in ring], [range(len(ring))], m[key], smooth=bool(smooth))
        obj = b.finish(recalc=False)
        obj["tile"] = "kassertheater"
        made.append(obj)

    sh = porch.Shape(plan)
    runs, boots, straps = porchroof.pipes(sh)
    part("_front_walls", porch.walls(sh))
    part("_front_lobby", porch.lobby(sh))
    part("_front_vestibule_UNVERIFIED", glassbay.front(sh))
    part("_front_fittings_UNVERIFIED", porch.fittings(sh))
    part("_front_roof", porchroof.covering(sh))
    part("_front_eave", [*porchroof.edges(sh), *porchroof.brackets(sh)])
    part("_front_pipes", [*tubes(runs), ("wall", boots), ("bronze", straps)])
    g = gallery.Gallery(plan)
    part("_south_walls", gallery.walls(g))
    part("_south_lobby", gallery.lobby(g))
    part("_south_vestibule_UNVERIFIED", glassbay.south(g))
    part("_south_floor", gallery.floor(g))
    part("_south_rails_UNVERIFIED", galleryfit.rails(g))
    part("_south_fittings_UNVERIFIED", galleryfit.fittings(g))
    part("_south_roof", galleryroof.covering(g))
    part("_south_eave", [*galleryroof.edges(g), *galleryroof.brackets(g)])
    part("_south_pipes", [*tubes(galleryroof.pipes(g)), ("bronze", galleryroof.straps(g))])
    part("_south_street_wall", street.walls(g))
    part("_south_street_fittings_UNVERIFIED", street.fittings(g))
    part("_south_deck_door_UNVERIFIED", deckdoor.wall(g))
    part("_south_wall_sign_UNVERIFIED", wallsign.sign(plan))
    return made


def tubes(runs):
    """Square downspouts along their runs of points."""
    return [("gutter", [f for run, w in runs for f in lowroof.square_pipe(run, 0.1, w)])]
