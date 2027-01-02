"""What Sprague Library is made of: {key: (kind, name, colour, roughness, metal)}. The colours are
means of the photographs taken by day (2020 to 2026), evened out for their light. A brick's colour
is the wall's with its joints, for the viewer draws brick and joint round it: the south block has a
pink-buff brick over an orange-brown one, the north one red brick between pale concrete. The
viewer's light deepens a brick's hue, so the browns here are greyer than in the photographs."""

MATERIALS = {
    # the south block
    "buff": ("brick", "sprague_buff_brick", "#c1a593", 0.9, 0),
    "orange": ("brick", "sprague_orange_brick", "#a17c69", 0.9, 0),
    "soldier": ("brick", "sprague_orange_course", "#a5806d", 0.9, 0),
    "course": ("brick", "sprague_buff_course", "#b89a86", 0.9, 0),
    "purple": ("brick", "sprague_purple_band", "#674444", 0.9, 0),
    "base": ("brick", "sprague_base_brick", "#917260", 0.9, 0),
    "lintel": ("plaster", "sprague_terracotta", "#bd7050", 0.9, 0),
    "coping": ("metal", "sprague_coping", "#c6b5a4", 0.55, 0.1),
    "joint": ("plaster", "sprague_joint", "#d8d2c6", 0.9, 0),
    "frame": ("metal", "sprague_green_frame", "#55735f", 0.55, 0.1),
    "taupe": ("metal", "sprague_taupe", "#ab9f92", 0.6, 0),
    "panel": ("metal", "sprague_pale_panel", "#b6b7b5", 0.6, 0),
    "cream": ("metal", "sprague_cream_panel", "#d8d1c4", 0.6, 0),
    "green": ("metal", "sprague_green_sheet", "#66796f", 0.55, 0.2),
    "reveal": ("metal", "sprague_dark_green", "#44574e", 0.55, 0.2),
    "mint": ("metal", "sprague_mint_panel", "#93a58f", 0.6, 0.1),
    "column": ("brick", "sprague_column_brick", "#5c4640", 0.9, 0),
    "bright_roof": ("rubber", "sprague_bright_roof", "#e4e5e4", 0.9, 0),  # new since 2023
    # the north block
    "red": ("brick", "sprague_red_brick", "#9c7d71", 0.9, 0),
    "concrete": ("plaster", "sprague_concrete", "#a48b76", 0.9, 0),
    "fin": ("plaster", "sprague_pale_concrete", "#c2b2a0", 0.9, 0),
    "steel": ("metal", "sprague_white_steel", "#ddd6cb", 0.6, 0.1),
    "screen": ("metal", "sprague_screen", "#cfc6b8", 0.7, 0.1),
    "fascia": ("metal", "sprague_white_fascia", "#eeeeea", 0.5, 0),
    "white_roof": ("rubber", "sprague_white_roof", "#c9cdcf", 0.9, 0),
    "ribbed": ("metal", "sprague_ribbed_sheet", "#a39b93", 0.55, 0.2),
    # the cafe and the entrance
    "canopy": ("metal", "sprague_canopy_edge", "#8a8581", 0.5, 0.2),
    "soffit": ("metal", "sprague_soffit", "#2a221f", 0.6, 0.1),
    "bronze": ("metal", "sprague_glass_posts", "#7d7873", 0.5, 0.2),
    "alloy": ("metal", "sprague_door_alloy", "#b9b7b2", 0.45, 0.2),
    "grey_door": ("metal", "sprague_grey_door", "#5c666e", 0.6, 0.1),
    "pole": ("metal", "sprague_canopy_column", "#a9aba8", 0.55, 0.2),
    # the walls of its rooms on the first level, as blender/scripted/interior.py has them
    "lining": ("plaster", "interior_wall", "#d6d0c6", 0.9, 0),
    # the panes, and what hangs on the walls and stands on the roof
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "lamp_glass": ("glass", "lamp_downlight", "#e9e3d2", 0.3, 0),
    "blue_glass": ("glass", "sprague_blue_light", "#2f62d8", 0.3, 0),
    "white": ("metal", "sprague_white", "#e6e5e0", 0.5, 0),
    "dark": ("metal", "sprague_dark", "#1f1f20", 0.8, 0),
    "sign_red": ("metal", "sprague_red_sign", "#a3242b", 0.5, 0),
    "cafe_sign": (
        "plastic",
        "sprague_lit_cafe_sign",
        "#f0303a",
        0.6,
        0,
        1,
        0.35,
    ),  # shines by day too
    "cafe_sides": ("plastic", "sprague_cafe_sign_sides", "#5e0d12", 0.95, 0),
    "unit": ("metal", "sprague_roof_unit", "#b9bab0", 0.6, 0.2),
    "duct": ("metal", "sprague_duct", "#c3c6c7", 0.45, 0.4),
}
# letters that stand off their wall: they keep their depth, all others are drawn flat
RAISED = ("white", "dark")
