"""What the outside of the College of Communication and Media is made of: {key: (kind, name, colour,
roughness, metal)}. Stucco, tiles and panes are the ones of the neighbours; the rest is read in
the photographs beside the white wall in the same light."""

MATERIALS = {
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "stone": ("concrete", "ccom_cast_stone", "#cdb196", 0.9, 0),
    "base": ("concrete", "ccom_base_stone", "#c3b7a4", 0.92, 0),
    "joint": ("concrete", "ccom_joint", "#8d7763", 0.95, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "tile": ("rooftile", "kasser_clay", "#b5583c", 0.75, 0),
    "frame": ("metal", "ccom_dark_red", "#6d2f2c", 0.5, 0.1),
    "soffit": ("metal", "ccom_soffit", "#5a2b26", 0.7, 0),
    "spout": ("metal", "ccom_downspout", "#4a2420", 0.55, 0.15),
    "flashing": ("metal", "ccom_flashing", "#3a3533", 0.5, 0.3),
    "blind": ("plaster", "ccom_blind", "#cfc8b8", 0.9, 0),
    "deck": ("concrete", "ccom_flat_roof", "#d6d2c6", 0.9, 0),
    "zinc": ("metal", "deck_zinc", "#b4b9bb", 0.5, 0.4),
    "machine": ("metal", "ccom_machine", "#b9b9ad", 0.6, 0.2),
    "grille": ("metal", "ccom_machine_grille", "#5b5e5c", 0.7, 0.2),
    "lamp": ("metal", "ccom_lamp", "#6f7375", 0.5, 0.3),
    "lens": ("glass", "lamp_lens", "#d8dcdf", 0.15, 0),
    "letter": ("metal", "russ_letter", "#2b2a2b", 0.5, 0.2),
    "white": ("metal", "chapin_white_metal", "#e2e1dc", 0.5, 0),
    "alarm": ("metal", "ccom_alarm", "#b3322a", 0.5, 0),
    "brass": ("metal", "ccom_brass", "#b9a77c", 0.4, 0.5),
    "paving": ("brick", "ccom_pavers", "#a06a54", 0.9, 0),
}
