"""What the Speech Building is made of: {key: (kind, name, colour, roughness, metal)}. The brick is
that of Life Hall, whose annex it joins without a change of colour; the rest are medians of the
photographs, evened out against that brick."""

from lifehall.materials import MATERIALS as LIFE

MATERIALS = {
    "brick": LIFE["brick"],
    "stone": ("concrete", "speech_pale_stone", "#c9c2b2", 0.9, 0),
    "concrete": ("concrete", "speech_dock_concrete", "#c6b598", 0.95, 0),
    "old_concrete": ("concrete", "speech_old_concrete", "#987c57", 0.95, 0),
    "cream": ("concrete", "speech_cream_panel", "#ddd6c4", 0.85, 0),
    "letter": ("metal", "speech_brown_letters", "#6b4b34", 0.6, 0),
    "edge": ("metal", "speech_white_edge", "#e6e4dd", 0.55, 0),
    "white": ("metal", "speech_white_metal", "#e3e4e1", 0.5, 0.05),
    "pale": ("metal", "speech_pale_grey", "#b9bdb8", 0.6, 0.05),
    "olive": ("metal", "speech_olive_frame", "#a5a68e", 0.6, 0.05),
    "brown": ("metal", "speech_brown_window", "#40362e", 0.6, 0.1),
    "black": ("metal", "speech_black_door", "#1e1f20", 0.6, 0.1),
    "dark": ("metal", "speech_dark", "#2c2c2b", 0.7, 0.1),
    "slate": ("metal", "speech_slate_coping", "#6b6a68", 0.7, 0.1),
    "louvre": ("metal", "speech_grey_metal", "#8b8f8f", 0.55, 0.2),
    "grating": ("metal", "speech_grating", "#756e66", 0.8, 0.1),
    "lens": ("glass", "lamp_lens", "#e9e3d2", 0.3, 0),
    "pane": ("glass", "window_sash", "#868c84", 0.4, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
}
