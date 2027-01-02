"""Every part of the Kasser Theater without its two arcades, and what each is made of. What stands
where is worked out in the modules imported here from the measured numbers in house.json. Pure: a
part is a list of (material key, faces); a face is a ring of (s, u, z) that looks out.
"""

from . import flytower, front, glassroom, hall, roofthings, tower, wings

# key: (kind, name, colour, roughness, metal); shared names are the arcades' and the terrace's too
MATERIALS = {
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "panel": ("metal", "kasser_panel", "#dddcd4", 0.5, 0.05),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "maroon": ("metal", "kasser_maroon", "#7a3c42", 0.58, 0.27),
    "sill": ("metal", "kasser_sill", "#8a7b75", 0.55, 0.2),
    "bronze": ("metal", "kasser_bronze", "#2f2b28", 0.5, 0.4),
    "silver": ("metal", "kasser_silver", "#a9adac", 0.4, 0.6),
    "zinc": ("metal", "kasser_zinc", "#8b9095", 0.5, 0.5),
    "gutter": ("metal", "kasser_gutter", "#676c73", 0.45, 0.5),
    "tile": ("rooftile", "kasser_clay", "#b5583c", 0.75, 0),
    "clay": ("metal", "kasser_vent_lid", "#a8634d", 0.7, 0.1),
    "letter": ("metal", "kasser_letter", "#8a6a4a", 0.5, 0.3),
    "shade": ("metal", "kasser_shade", "#2a1712", 0.9, 0),
    "dark": ("stone", "kasser_flat_roof", "#3a3b3d", 0.95, 0),
}
# letters that stand off their wall: they keep their depth, all others are drawn flat
RAISED = ("letter",)
SEEN = ("east", "west")  # the wings in the photographs; the others are read from the scan


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]. A key that starts with round is smooth;
    rods are thin round bars, (foot, head)."""
    t, g, f, h = (plan[k] for k in ("tower", "glass_room", "front", "hall"))
    w, y, r = (plan[k] for k in ("wings", "fly_tower", "roof_things"))
    south, north = ({k: v for k, v in w.items() if (k in SEEN) == here} for here in (True, False))
    units = [*roofthings.air_unit(r["air_unit"]), *roofthings.vents(r), *roofthings.boxes(r)]
    pipes = [*roofthings.ladders(r), *roofthings.downpipes(r, h)]
    fly = [*flytower.walls(y), *flytower.edges(y), *flytower.roof(y), *flytower.flashings(y, h)]
    return [
        ("_tower", [*tower.walls(t), *tower.fittings(t)], []),
        ("_glass_room", [*glassroom.walls(g, t), *glassroom.brackets(g, t)], []),
        ("_tower_roof", glassroom.roof(g, t), glassroom.rods(g, t)),
        ("_front_wall", [*front.walls(f), *front.coping(f), *front.fittings(f)], front.rods(f)),
        ("_hall", [*hall.walls(h), *hall.eaves(h)], []),
        ("_hall_roof", hall.roof(h), []),
        ("_south_walls", [*wings.walls(south), *wings.fittings(w, plan["flashings"])], []),
        ("_north_walls_UNVERIFIED", [*wings.walls(north), *wings.bases(plan["bases"])], []),
        ("_lids", [*wings.lids(plan["lids"]), *wings.brackets(plan["lids"], False)], []),
        ("_north_brackets_UNVERIFIED", wings.brackets(plan["lids"], True), []),
        ("_fly_tower", fly, []),
        ("_roof_things_UNVERIFIED", [*units, *pipes], []),
    ]
