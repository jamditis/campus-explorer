# n18 (sbx-cenorth): CCIS windows read as glass, not black holes.
# The CCIS window units were copied from Calcia's slot windows: each carries a dark interior box
# (PS_slot_interior_dark) that the copied tinted pane covers only in part, so half of most openings, and whole
# openings in some columns, show a black void from the lawn (Joe: "buildings that have random holes in them").
# The tinted pane material (PS_slot_glass_tinted) does not reach the exported tiles at all, so where it should be
# the web shows the black box behind it.
# Fix: in the named CCIS window objects every interior-dark and tinted-pane face takes the CCIS glass
# (QG_CCIS_glass_pale_reflective_photo, which exports opaque and tagged glass), so each opening reads as one pane.
# No geometry added or removed; no new material, texture or object (the WS374 objects get a slot for the existing
# CCIS glass).
# Calcia's own slot windows keep their dark interior (they read right).
# Run: blender -b <blend> --python n18_ccis_window_voids.py [-- --save OUT.blend]
import bpy, sys
OBJS = [
    'WS374_CCIS_high_block_E_wall_windows_copied_UNVERIFIED',
    'WS374_CCIS_high_block_N_wall_windows_copied_UNVERIFIED',
    'QF_CCIS_windows_red_frames_spandrels_brackets_photo',
    'QF_qe_cover_wall_windows_kept_red_UNVERIFIED',
    'QL_ccis_cover_wall_window_column_UNVERIFIED',
]
FROM = ('PS_slot_interior_dark_UNVERIFIED', 'PS_slot_glass_tinted_UNVERIFIED')
GLASS = bpy.data.materials.get('QG_CCIS_glass_pale_reflective_photo')
if GLASS is None:
    raise SystemExit('FNORTH18 missing material QG_CCIS_glass_pale_reflective_photo')
total = 0
for name in OBJS:
    o = bpy.data.objects.get(name)
    if o is None:
        raise SystemExit(f'FNORTH18 missing object {name}')
    if o.data.users > 1:  # copied windows may share a mesh with Calcia's: edit a copy of our own
        o.data = o.data.copy()
    if GLASS.name not in [s.material.name for s in o.material_slots if s.material]:
        o.data.materials.append(GLASS)
    slots = {s.material.name: i for i, s in enumerate(o.material_slots) if s.material}
    g = slots[GLASS.name]; src = {slots[m] for m in FROM if m in slots}; n = 0
    for p in o.data.polygons:
        if p.material_index in src:
            p.material_index = g; n += 1
    o.data.update(); total += n
    print(f'FNORTH18 {name}: {n} interior and pane faces -> {GLASS.name}')
print(f'FNORTH18 done: {total} faces')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if '--save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--save') + 1], copy=True)
