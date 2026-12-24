"""What Hawk Crossings is made of: {key: (kind, name, colour, roughness, metal)}. The reds and the
plinth are medians of the photographs, taken over the cream stucco in the same light."""

MATERIALS = {
    # the walls
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "plinth": ("plaster", "hawk_plinth_stucco", "#d8d3c5", 0.93, 0),
    "joint": ("plaster", "hawk_stucco_joint", "#b5afa2", 0.95, 0),
    "soffit": ("metal", "hawk_soffit_panel", "#d3cfc4", 0.7, 0),
    "string": ("plaster", "hawk_red_moulding", "#7a3f3a", 0.85, 0),
    "vent": ("plastic", "hawk_eave_vent", "#8a8b87", 0.7, 0),
    # the windows
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "trim": ("wood", "hawk_white_trim", "#ecebe6", 0.6, 0),
    "sash": ("metal", "hawk_white_sash", "#e3e3df", 0.5, 0),
    "louvre": ("metal", "hawk_unit_louvre", "#4c4a4a", 0.6, 0.2),
    "slat": ("metal", "hawk_unit_slat", "#a9a8a3", 0.5, 0.2),
    # the entrances
    "portal": ("plaster", "hawk_red_stucco", "#a9665a", 0.9, 0),
    "cornice": ("plaster", "hawk_red_cornice", "#96504a", 0.85, 0),
    "frame": ("metal", "hawk_door_frame", "#8a4f47", 0.55, 0),
    "door": ("metal", "hawk_red_door", "#854d43", 0.55, 0),
    "faded": ("metal", "hawk_door_faded", "#95655a", 0.55, 0),
    "step": ("concrete", "hawk_step", "#cfc6b4", 0.9, 0),
    "steel": ("metal", "hawk_lever", "#b7b4ac", 0.35, 0.6),
    "lamp": ("metal", "hawk_lantern", "#2e2c2b", 0.5, 0.3),
    "lamp_glass": ("glass", "lamp_frosted", "#e9e3d2", 0.3, 0),
    # the roofs and what the rain runs down
    "coping": ("metal", "hawk_red_coping", "#a9574f", 0.5, 0.1),
    "pipe": ("metal", "hawk_red_downspout", "#823a35", 0.5, 0.1),
    "roof": ("rubber", "hawk_dark_membrane", "#363b41", 0.9, 0),
    "lining": ("rubber", "hawk_roof_joint", "#1b1d20", 0.9, 0),
    "white": ("plastic", "hawk_white_pipe", "#e2e2de", 0.55, 0),
    "unit": ("metal", "hawk_roof_unit", "#d9dbcd", 0.5, 0.1),
    "fan": ("metal", "hawk_fan_dark", "#4b4d4e", 0.6, 0.2),
    "hatch": ("metal", "hawk_roof_box", "#8a625c", 0.7, 0.1),
    # what hangs on the walls
    "cabinet": ("metal", "hawk_grey_cabinet", "#93999e", 0.5, 0.2),
    "box": ("metal", "hawk_wall_box", "#d6cdb8", 0.55, 0.1),
    "letter": ("metal", "hawk_letter", "#33302e", 0.5, 0.3),
}
