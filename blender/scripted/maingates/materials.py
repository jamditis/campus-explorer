"""What the main gates are made of: {key: (kind, name, colour, roughness, metal)}. Read in the
photographs of 2012 and 2025 beside the white walls in the same light. The tiles are modelled one by
one, so their clay is a plain surface and not the roof tile pattern of the viewer."""

MATERIALS = {
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "joint": ("plaster", "gates_joint", "#8f897e", 0.95, 0),
    "soffit": ("plaster", "gates_ceiling", "#cfc7b9", 0.93, 0),
    "base": ("plaster", "gates_cast_stone", "#d7c7ae", 0.9, 0),
    "footing": ("concrete", "gates_footing", "#c3b69a", 0.92, 0),
    "tile": ("plaster", "gates_red_clay", "#94392f", 0.72, 0),
    "mortar": ("plaster", "gates_ridge_mortar", "#c06f5c", 0.93, 0),
    "dark": ("wood", "gates_eave_timber", "#2f2520", 0.85, 0),
    "deck": ("wood", "gates_eave_boards", "#241c18", 0.9, 0),
    "gutter": ("metal", "gates_gutter", "#443a32", 0.5, 0.3),
    "strip": ("metal", "gates_eave_strip", "#cfc7a4", 0.6, 0.1),
    "pipe": ("metal", "gates_downspout", "#4f3a31", 0.5, 0.3),
    "black": ("metal", "gates_black", "#17181a", 0.45, 0.3),
    "pane": ("glass", "gates_lantern_pane", "#cfd6d6", 0.08, 0, 0.25),
    "lamp": ("glass", "lamp_frosted", "#efe9da", 0.4, 0),
    "letter": ("metal", "gates_letter", "#26221f", 0.5, 0.2),
    "case": ("metal", "gates_floodlight", "#121316", 0.35, 0.3),
    "beam": ("glass", "lamp_uplight", "#dfe3e2", 0.2, 0),
    "step": ("concrete", "gates_step", "#c4bcae", 0.9, 0),
    "recess": ("plaster", "gates_sign_recess", "#6f6a60", 0.93, 0),
    "screen": ("plastic", "gates_message_screen", "#0d0f12", 0.3, 0),
}
