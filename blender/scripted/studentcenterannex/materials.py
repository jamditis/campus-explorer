"""What the Student Center Annex is made of: {key: (kind, name, colour, roughness, metal)}, read in
the photographs of 2017 to 2026 as the middle tone of a patch in even light."""

MATERIALS = {
    "panel": ("concrete", "annex_precast", "#cfccc4", 0.9, 0),
    "joint": ("concrete", "annex_joint", "#8b8983", 0.95, 0),
    "block": ("plaster", "annex_painted_block", "#dbd8cf", 0.92, 0),
    "coping": ("metal", "annex_coping", "#d2d4d3", 0.5, 0.4),
    "roof": ("concrete", "annex_white_roof", "#d2d3d0", 0.85, 0),
    "upturn": ("concrete", "annex_roof_upturn", "#2c2b2b", 0.9, 0),
    "white": ("metal", "annex_white_frame", "#d9d9d4", 0.45, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "red_door": ("metal", "annex_red_door", "#b8371f", 0.5, 0),
    "sign": ("metal", "annex_red_sign", "#5e1a20", 0.6, 0),
    "sign_white": ("metal", "annex_sign_letter", "#e8e6e0", 0.6, 0),
    "plate": ("metal", "annex_grey_plate", "#55565c", 0.5, 0),
    "ochre": ("metal", "annex_lamp_body", "#8a6a3a", 0.6, 0.2),
    "silver": ("metal", "panzer_silver", "#b5b5ab", 0.35, 0.5),
    # the painted wall: the main model's colours, after the owner's photographs of November 2026
    "arch_line": ("plaster", "annex_mural_arch_line", "#978f98", 0.9, 0),
    "arch_band": ("plaster", "annex_mural_arch_band", "#bbb3bc", 0.9, 0),
    "arch_niche": ("plaster", "annex_mural_arch_niche", "#a9a1aa", 0.9, 0),
    "arch_light": ("plaster", "annex_mural_arch_light", "#d7cfd8", 0.9, 0),
    "letter_red": ("plaster", "annex_mural_red", "#c51230", 0.6, 0),
    "letter_black": ("plaster", "annex_mural_black", "#212123", 0.6, 0),
    "letter_white": ("plaster", "annex_mural_white", "#e7e7e6", 0.6, 0),
    "lamp_lens": ("glass", "lamp_lens", "#e9e6d8", 0.3, 0),
}
