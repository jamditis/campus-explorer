"""What CarParc Diem is made of: {key: (kind, name, colour, roughness, metal)}, with a sixth value
under 1 for what one sees through. A name that begins with `deck_lit` is a surface that the deck's
own lamps light at night."""

MATERIALS = {
    "wall": ("concrete", "carparc_white", "#e6e2d8", 0.88, 0),
    "inner": ("concrete", "deck_lit_wall_white", "#c9c4b8", 0.9, 0),
    "tile": ("plaster", "carparc_mosaic", "#936256", 0.6, 0),
    "roof": ("metal", "carparc_roof", "#872a2b", 0.5, 0.15),
    "gutter": ("metal", "carparc_gutter", "#782a2e", 0.5, 0.15),
    "soffit": ("metal", "carparc_soffit", "#74353a", 0.7, 0.05),
    "maroon": ("metal", "carparc_maroon", "#6e2223", 0.5, 0.15),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "beam": ("glass", "carparc_pane_before_beam", "#a4ada8", 0.3, 0),
    # filed as metal: the viewer draws glass outside a real interior as a solid pane
    "clear": ("metal", "carparc_clear_pane", "#7b8a8f", 0.15, 0, 0.28),
    "side_door": ("metal", "carparc_side_door", "#351b1c", 0.6, 0.1),
    "rail": ("metal", "carparc_rail", "#1c1d1f", 0.5, 0.2),
    "steel": ("metal", "carparc_steel", "#b9bab6", 0.55, 0.2),
    "post": ("metal", "carparc_post", "#e3e2dd", 0.5, 0.05),
    "slab": ("concrete", "deck_lit_slab", "#96938c", 0.92, 0),
    "tee": ("concrete", "deck_lit_tee", "#b7b2a7", 0.9, 0),
    "ramp_wall": ("concrete", "carparc_ramp_wall", "#b9ad99", 0.9, 0),
    "grey": ("concrete", "carparc_grey", "#aca79c", 0.9, 0),
    "tan": ("concrete", "deck_lit_ramp_wall", "#c3b4a4", 0.9, 0),
    "tube": ("plaster", "deck_lit_tube", "#fff2cc", 0.4, 0),
    "lamp": ("metal", "carparc_lamp_post", "#262728", 0.5, 0.3),
    "lens": ("glass", "lamp_lens", "#d8dcdf", 0.15, 0),
    "bollard": ("metal", "deck_bollard", "#e3b254", 0.6, 0),
    "sign": ("metal", "deck_sign", "#e3e0db", 0.5, 0),
    "case": ("metal", "deck_case_pale", "#c9c4bd", 0.6, 0.1),
    "brass": ("metal", "carparc_brass", "#a98d4b", 0.4, 0.6),
    "strobe": ("metal", "deck_sign_red", "#b8323f", 0.5, 0),
    "lobby": ("plaster", "deck_lit_lobby", "#e9e6df", 0.9, 0),
    "lobby_floor": ("concrete", "deck_lit_slab", "#96938c", 0.92, 0),
}
