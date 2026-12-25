"""What the Children's Center is made of: {key: (kind, name, colour, roughness, metal)}. All but the
tan stucco and the roof tile are materials that other buildings of the campus have too.

The tile has a name and a colour of its own because its roof is brighter and more orange than the
roofs of the halls: in the aerials of 2020 and 2025 its red is 7 to 27 % brighter than on Russ Hall,
the Village and the Recreation Center. The viewer gives every pale or dull red roof tile one clay
(fixClayRoofTone in viewer/tone.js); this colour lies outside both of its rules, so it stays."""

# the tan: medians of the photograph of 2016 taken before the west porch (band over the columns,
# tower), held against the white wall beside them in the same light
MATERIALS = {
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "tan": ("plaster", "childrens_center_tan", "#c0a08a", 0.91, 0),
    "frame": ("metal", "partridge_dark_red", "#5c2a28", 0.55, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "tile": ("rooftile", "childrens_center_clay", "#bf7050", 0.75, 0),
    "shade": ("concrete", "partridge_tile_mouth", "#4a2a20", 0.95, 0),
    "dark": ("metal", "hawk_letter", "#33302e", 0.5, 0.3),
    "white": ("metal", "clove_white", "#e9e8e3", 0.5, 0.1),
}
