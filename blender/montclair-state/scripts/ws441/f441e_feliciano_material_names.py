# f441e_feliciano_material_names.py (sbx-cebase, Dec. 19, 2026): run after f440d_feliciano_walk.py.
# The web export picks a material's category from its name (export_web.py CATS). Two of the rebuilt Feliciano's
# names fell in the wrong one (Codex on #573):
#   Feliciano_window_dark: no category, so the viewer gave its windows no glass treatment (sky, rooms behind);
#     with "glass" in the name it is glazing, still opaque dark as at University Hall and CCIS.
#   Feliciano_bed_leaves_*: "bed_" made the shrubs mulch, with the bark texture; "plant_" names no category.
import bpy

RENAME = {
    "Feliciano_window_dark": "Feliciano_glass_window_dark",
    "Feliciano_bed_leaves_light_plain": "Feliciano_plant_leaves_light_plain",
    "Feliciano_bed_leaves_mid_plain": "Feliciano_plant_leaves_mid_plain",
}
missing = [old for old in RENAME if old not in bpy.data.materials]
if missing:
    raise SystemExit(f"FFELNAME missing (run after f440c and f440d, once): {missing}")
for old, new in RENAME.items():
    m = bpy.data.materials[old]
    m.name = new
    if m.name != new:
        raise SystemExit(f"FFELNAME {new} is taken")
    print(f"FFELNAME {old} -> {new}, {m.users} users", flush=True)
