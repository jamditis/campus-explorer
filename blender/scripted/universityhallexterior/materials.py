"""What University Hall is made of: {key: (kind, name, colour, roughness, metal)}. The stucco and
the roof tiles are those of the other white buildings; the other colours are read in the
photographs beside it."""

MATERIALS = {
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "joint": ("plaster", "uhall_joint", "#9a9183", 0.95, 0),
    "trim": ("plaster", "uhall_cast_stone", "#ddcfba", 0.9, 0),
    "stone": ("plaster", "uhall_base_stone", "#c2bdb0", 0.92, 0),
    "weathered": ("plaster", "uhall_weathered_stone", "#a69a89", 0.93, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "frame": ("metal", "uhall_red_brown", "#8a4739", 0.55, 0.1),
    "soffit": ("metal", "uhall_soffit", "#6f392f", 0.7, 0),
    "tile": ("rooftile", "kasser_clay", "#b5583c", 0.75, 0),
    "shade": ("metal", "uhall_shade", "#3a1c17", 0.9, 0),
    "paver": ("pavers", "uhall_red_paving", "#c48a68", 0.9, 0),
    "sheet": ("metal", "uhall_grey_sheet", "#6f747a", 0.6, 0.2),
    "gutter": ("metal", "uhall_dull_gutter", "#938d82", 0.85, 0),
    "dark": ("metal", "uhall_dark_steel", "#3b3d40", 0.6, 0.2),
    "iron": ("metal", "uhall_black_iron", "#1d1e20", 0.55, 0.3),
    "gold": ("metal", "uhall_gold_letter", "#c9a227", 0.4, 0.6),
    "lens": ("glass", "lamp_frosted", "#e4e2da", 0.3, 0),
    "dish": ("metal", "uhall_white_paint", "#dcdedd", 0.5, 0),
    "white": ("rubber", "uhall_white_membrane", "#c9cccd", 0.85, 0),
    "roof": ("rubber", "uhall_membrane", "#3c3d3f", 0.9, 0),
}
# letters that stand off their wall: they keep their depth, all others are drawn flat
RAISED = ("gold",)
