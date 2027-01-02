"""What the Student Center is made of: {key: (kind, name, colour, roughness, metal)}, read in the
photographs of 2016 to 2026 as the middle tone of a patch in even light."""

MATERIALS = {
    "white": ("plaster", "student_center_white", "#dcd8cd", 0.9, 0),
    "groove": ("plaster", "student_center_groove", "#a9a498", 0.95, 0),
    "joint": ("plaster", "student_center_joint", "#8d887d", 0.95, 0),
    "roof": ("concrete", "student_center_roof", "#cfd0cd", 0.85, 0),
    "dark_roof": ("concrete", "student_center_grey_roof", "#6d6d6f", 0.9, 0),
    "frame": ("metal", "student_center_frame", "#2b2725", 0.45, 0.3),
    "bronze": ("metal", "student_center_bronze", "#453a33", 0.5, 0.3),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "red": ("metal", "student_center_red", "#c81a1e", 0.4, 0),
    "banner": ("metal", "student_center_banner", "#b8202c", 0.8, 0),
    "banner_black": ("metal", "student_center_banner_head", "#1d1b1c", 0.8, 0),
    "banner_light": ("metal", "student_center_banner_disc", "#d0303a", 0.8, 0),
    "print_white": ("metal", "student_center_print_white", "#e8e5e1", 0.8, 0),
    "print_grey": ("metal", "student_center_print_grey", "#67646a", 0.8, 0),
    "print_pale": ("metal", "student_center_print_pale", "#9fa9b3", 0.7, 0),
    "beige": ("concrete", "student_center_beige_precast", "#c4ad92", 0.9, 0),
    "beige_joint": ("concrete", "student_center_beige_joint", "#8f7f6c", 0.95, 0),
    "stair": ("concrete", "student_center_stair", "#a9a497", 0.92, 0),
    "gold": ("metal", "student_center_letter", "#9a7440", 0.4, 0.5),
    "letter_dark": ("metal", "student_center_dark_letter", "#4a3531", 0.6, 0.1),
    "iron": ("metal", "russ_black", "#1f1f20", 0.5, 0.3),
    "silver": ("metal", "panzer_silver", "#b5b5ab", 0.35, 0.5),
    "lamp_lens": ("glass", "lamp_lens", "#e9e6d8", 0.3, 0),
}
# letters that stand off their wall: they keep their depth, all others are drawn flat
RAISED = ("gold",)
