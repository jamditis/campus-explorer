"""What the Student Recreation Center is made of: {key: (kind, name, colour, roughness, metal)}. The
stucco, the dark red metal and the soffits are those of the College of Communication and Media; the
rest is read in the photographs beside the white wall in the same light."""

from ccom.materials import MATERIALS as COLLEGE

MATERIALS = {key: COLLEGE[key] for key in ("wall", "glass", "frame", "soffit")} | {
    "trim": ("concrete", "recreation_trim", "#d3c0a4", 0.9, 0),
    "base": ("plaster", "recreation_base", "#bba88d", 0.92, 0),
    "beam": ("plaster", "recreation_tan_beam", "#a48560", 0.9, 0),
    "tile": ("rooftile", "recreation_clay", "#a05a3f", 0.75, 0),
    "shade": ("metal", "recreation_shade", "#3a1c17", 0.9, 0),
    "pale": ("glass", "recreation_pale_pane", "#87a199", 0.25, 0),
    "leaf": ("metal", "recreation_door", "#7f2422", 0.5, 0.1),
    "steel": ("metal", "recreation_pull", "#8f8078", 0.35, 0.3),
    "letter": ("metal", "recreation_letter", "#29282a", 0.5, 0.2),
    "lamp": ("metal", "recreation_lantern", "#2c2a28", 0.6, 0.2),
    "lens": ("glass", "lamp_lens", "#e4dccb", 0.3, 0),
    "white": ("concrete", "recreation_white_roof", "#dedfda", 0.9, 0),
    "rafter": ("wood", "recreation_rafter", "#5c463c", 0.9, 0),
    "board": ("wood", "recreation_board", "#8d837b", 0.9, 0),
    "louvre": ("metal", "recreation_louvre", "#9c8973", 0.75, 0),
    "machine": ("metal", "recreation_vent", "#a89c8a", 0.6, 0.2),
}
