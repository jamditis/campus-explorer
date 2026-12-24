"""What Montclair Heights station is made of: {key: (kind, name, colour, roughness, metal)}, and
how much one sees of the wire mesh."""

# colours: read in the photographs against the snow and the white letters in the same light
MATERIALS = {
    "brick": ("brick", "montclair_heights_red_brick", "#86472f", 0.9, 0),
    "stone": ("concrete", "montclair_heights_cream_lintel", "#d3cdbc", 0.9, 0),
    "roof": ("metal", "montclair_heights_blue_grey_seam", "#434f5a", 0.5, 0.3),
    "trim": ("metal", "montclair_heights_grey_green_trim", "#454e50", 0.55, 0.2),
    "steel": ("metal", "montclair_heights_dark_steel", "#2b3236", 0.55, 0.3),
    "soffit": ("metal", "montclair_heights_pale_soffit", "#8d8a81", 0.75, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "cabinet": ("metal", "montclair_heights_grey_cabinet", "#8b8d8a", 0.6, 0.2),
    "concrete": ("concrete", "montclair_heights_platform", "#a39d92", 0.93, 0),
    "domes": ("concrete", "montclair_heights_domed_strip", "#b3b3ae", 0.93, 0),
    "line": ("plastic", "montclair_heights_yellow_line", "#c9962f", 0.8, 0),
    "joint": ("concrete", "montclair_heights_joint", "#6f6a62", 0.95, 0),
    "bar": ("metal", "montclair_heights_black_rail", "#1d1f21", 0.5, 0.3),
    "sign": ("sign", "montclair_heights_black_sign", "#17191b", 0.6, 0),
    "cap": ("metal", "montclair_heights_sign_cap", "#b9bfc2", 0.45, 0.4),
    "white": ("sign", "montclair_heights_white_letters", "#dfe1e0", 0.6, 0),
    "red": ("sign", "montclair_heights_poster_red", "#a32531", 0.5, 0),
    "leaf": ("sign", "montclair_heights_poster_green", "#6c9a45", 0.5, 0),
    "photo": ("sign", "montclair_heights_poster_dark_picture", "#3d463f", 0.5, 0),
    "warm": ("sign", "montclair_heights_poster_pale_picture", "#b39a82", 0.5, 0),
    "blue": ("sign", "montclair_heights_blue_machine", "#22338a", 0.5, 0),
    "orange": ("sign", "montclair_heights_orange_front", "#c95a22", 0.5, 0),
    "post": ("metal", "montclair_heights_fence_post", "#6f7372", 0.5, 0.4),
    "mesh": ("metal", "montclair_heights_dark_wire_mesh", "#3a3d3c", 0.7, 0.2, 0.42),
    "timber": ("wood", "montclair_heights_guard_rail", "#7b6a55", 0.95, 0),
    "bowl": ("glass", "lamp_lens_montclair_heights", "#e6e6df", 0.3, 0),
}
