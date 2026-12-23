"""What Russ Hall is made of: {key: (kind, name, colour, roughness, metal)}. Stucco, tiles and panes
are the ones of its neighbours; the rest is matched to photographs of 2017, 2023 and 2026."""

MATERIALS = {
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "carving": ("plaster", "russ_carving", "#e9e4d8", 0.88, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "frosted": ("plaster", "russ_frosted_pane", "#b7b4a9", 0.4, 0),
    "lens": ("glass", "lamp_lens", "#d8dcdf", 0.15, 0),
    "tile": ("rooftile", "kasser_clay", "#b5583c", 0.75, 0),
    "frame": ("metal", "russ_frame", "#4a3b2e", 0.6, 0.1),
    "frame_white": ("metal", "russ_frame_white", "#d9d7d0", 0.55, 0),
    "lunette": ("plaster", "russ_lunette", "#6b5a4e", 0.8, 0),
    "panel": ("metal", "russ_panel", "#3e302a", 0.65, 0.1),
    "shade": ("metal", "russ_shade", "#2a1712", 0.9, 0),
    "gutter": ("metal", "russ_copper_green", "#4c655b", 0.6, 0.3),
    "spout": ("metal", "russ_spout_brown", "#4b3127", 0.6, 0.2),
    "spout_dark": ("metal", "russ_spout_dark", "#2c332f", 0.6, 0.3),
    "soffit": ("metal", "russ_soffit", "#33281f", 0.75, 0),
    "shingle": ("plaster", "russ_shingle", "#a05a49", 0.85, 0),
    "letter": ("metal", "russ_letter", "#2b2a2b", 0.5, 0.2),
    "iron": ("metal", "russ_balcony_iron", "#a89d8a", 0.6, 0.3),
    "black": ("metal", "russ_black", "#1f1f20", 0.5, 0.3),
    "cast": ("concrete", "russ_annex_stone", "#ad9d85", 0.9, 0),
    "bronze": ("metal", "russ_bronze", "#6e4a1f", 0.45, 0.6),
    "roofing": ("concrete", "russ_flat_roof", "#5b5b5d", 0.92, 0),
    "flashing": ("metal", "russ_flashing", "#b8c2bd", 0.5, 0.4),
    "unit": ("metal", "russ_roof_unit", "#c5c4be", 0.6, 0.1),
}
