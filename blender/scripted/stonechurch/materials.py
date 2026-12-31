"""What the stone church is made of: {key: (kind, name, colour, roughness, metal)}. Colours are read
off the photographs of 30 December 2026, taken in low winter sun through a car window, and set by
eye: UNVERIFIED."""

MATERIALS = {
    "mortar": ("stone", "church_mortar", "#7f725e", 0.95, 0),
    "stone_tan": ("stone", "church_stone_tan", "#a08d71", 0.95, 0),
    "stone_brown": ("stone", "church_stone_brown", "#85735c", 0.95, 0),
    "stone_grey": ("stone", "church_stone_grey", "#91877a", 0.95, 0),
    "stone_ochre": ("stone", "church_stone_ochre", "#9a8260", 0.95, 0),
    "stone_dark": ("stone", "church_stone_dark", "#6c6052", 0.95, 0),
    "cap_stone": ("stone", "church_cap_stone", "#8b8171", 0.95, 0),
    "step": ("concrete", "church_steps", "#c1bcae", 0.9, 0),
    "step_side": ("concrete", "church_step_risers", "#857f72", 0.95, 0),
    # timber and what is painted like it
    "brown": ("wood", "church_brown_trim", "#6c5046", 0.8, 0),
    "brown_dark": ("wood", "church_dark_trim", "#4d362d", 0.85, 0),
    "red": ("metal", "church_red_door", "#c4141c", 0.5, 0),
    "steel": ("metal", "church_kick_plate", "#a9abab", 0.4, 0.5),
    "white": ("plaster", "church_white_sash", "#dfe0dc", 0.6, 0),
    # window glass: `window` lights up after dark; the leaded panes are pale from outside
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "leaded": ("glass", "window_church_leaded", "#4a5257", 0.3, 0),
    "lead": ("metal", "church_lead", "#8f9593", 0.7, 0.1),
    "dark": ("wood", "church_belfry_dark", "#1d1917", 0.95, 0),
    # roofs
    "roof_board": ("wood", "church_roof_board", "#5e5f5f", 0.95, 0),
    "shingle_a": ("plaster", "church_shingle_grey", "#85888a", 0.95, 0),
    "shingle_b": ("plaster", "church_shingle_dark", "#74787b", 0.95, 0),
    "spire_board": ("wood", "church_spire_board", "#6a4336", 0.95, 0),
    "spire_a": ("plaster", "church_spire_red", "#886054", 0.9, 0),
    "spire_b": ("plaster", "church_spire_brown", "#745045", 0.9, 0),
    "spire_c": ("plaster", "church_spire_worn", "#967062", 0.9, 0),
    "flat_roof": ("rubber", "church_flat_roof", "#6f7274", 0.95, 0),
    # link and hall
    "stucco": ("plaster", "church_stucco", "#c8b88c", 0.9, 0),
    "unit": ("metal", "church_air_conditioner", "#cfcfc8", 0.6, 0.1),
    # what stands on the ground
    "iron": ("metal", "church_black_iron", "#1b1c1e", 0.6, 0.2),
    "lamp_globe": ("plastic", "lamp_globe_church", "#ebe7da", 0.3, 0),
    "sign_frame": ("wood", "church_sign_frame", "#3b302b", 0.8, 0),
    "sign_board": ("plastic", "church_sign_board", "#dcdfe0", 0.5, 0),
    "alu": ("metal", "signal_aluminium", "#a3a7a8", 0.45, 0.4),
    "signal_yellow": ("metal", "signal_yellow", "#d9a21b", 0.5, 0),
    "lens_dark": ("plastic", "signal_lens_dark", "#2a2b27", 0.4, 0),
    "lens_red": ("plastic", "signal_lens_red", "#e0301e", 0.4, 0),
    "pole": ("wood", "church_utility_pole", "#8b8470", 0.9, 0),
    "transformer": ("metal", "church_transformer", "#a9adad", 0.6, 0.2),
    "cable": ("rubber", "church_cables", "#1d1e20", 0.8, 0),
}
