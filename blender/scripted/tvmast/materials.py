"""What the TV tower and its yard are made of: {key: (kind, name, colour, roughness, metal)}, with
a sixth value under 1 for what one sees through."""

# colours: medians in a drone photograph of the energy plant with the tower behind it, and in the
# aerials of 2020 and 2025; the building's walls are not seen in any picture
MATERIALS = {
    "orange": ("metal", "tv_mast_orange_red", "#c23c24", 0.6, 0.0),
    "red": ("metal", "tv_mast_red", "#b92d2f", 0.6, 0.0),
    "white": ("metal", "tv_mast_white", "#dfe4e6", 0.6, 0.0),
    "cable": ("metal", "tv_mast_cables", "#4f4a4a", 0.8, 0.1),
    "drum": ("metal", "tv_mast_drum_grey", "#6f7f8c", 0.6, 0.0),
    "panel": ("metal", "tv_mast_panel_antenna", "#d5d6d2", 0.6, 0.0),
    "beacon": ("glass", "lamp_beacon_red", "#8e1b18", 0.3, 0),
    "footing": ("concrete", "tv_mast_footing", "#e6e4dc", 0.9, 0),
    "wall": ("plaster", "tv_transmitter_wall", "#c9c2b0", 0.92, 0),
    "roof": ("rubber", "tv_transmitter_roof", "#b9bcad", 0.92, 0),
    "trim": ("metal", "tv_transmitter_edge", "#8f938c", 0.6, 0.2),
    "door": ("metal", "tv_transmitter_door", "#70706a", 0.6, 0.1),
    "unit": ("metal", "tv_yard_white_unit", "#dfe1df", 0.55, 0.1),
    "grey": ("metal", "tv_yard_grey_steel", "#8d9599", 0.6, 0.3),
    "grate": ("metal", "tv_yard_grating", "#6d7a86", 0.7, 0.2),
    "dish": ("metal", "tv_yard_dish", "#e4e6e6", 0.55, 0.0),
    "wire": ("metal", "tv_yard_fence_wire", "#2f3432", 0.6, 0.2, 0.2),
    "post": ("metal", "tv_yard_fence_post", "#3b403e", 0.6, 0.2),
}
