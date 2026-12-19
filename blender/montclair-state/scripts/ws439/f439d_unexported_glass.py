# n18b (sbx-cenorth): every window pane whose glass never reaches the web reads as glass.
# Class of n18 (CCIS black voids). Compared material names in the release .blend (model-20261217, objects that
# export) with those in every tile on main (Dec. 19, 07:00 ET): these pane materials appear in no tile, and where
# they should be the web shows what is behind (a dark box, a wall or nothing):
#   PS_slot_glass_tinted_UNVERIFIED      Calcia slot windows, Calcia corner bay, CCIS cover-wall windows
#   PW_Dickson_glass_clearer_UNVERIFIED  Dickson window reveals and full-height top row
#   Window_Glass_Dark_Feliciano          Dickson east lower windows (24 objects)
#   TZ_Cole_add_glass_UNVERIFIED         Cole north addition
# Fix: their faces take Dark_glass, which exports opaque and tagged glass. No geometry added or removed; no new
# material, texture or object. Run after n18, which already moved the CCIS windows to the CCIS glass
# (both orders work). Not included: Stair_Glass_Clear (station windscreen, meant to be see-through), and
# frame and wall materials missing by name (likely merged by the optimizer's dedup, not dropped).
# Check in the web after export: Calcia slots, Dickson east, Cole addition.
# Run: blender -b <blend> --python n18b_unexported_glass.py [-- --save OUT.blend]
import bpy, sys
FROM = {'PS_slot_glass_tinted_UNVERIFIED', 'PW_Dickson_glass_clearer_UNVERIFIED', 'Window_Glass_Dark_Feliciano',
        'TZ_Cole_add_glass_UNVERIFIED'}
GLASS = bpy.data.materials.get('Dark_glass')
if GLASS is None:
    raise SystemExit('FNORTH18B missing material Dark_glass')
total = 0
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    names = [s.material.name if s.material else None for s in o.material_slots]
    if not FROM & set(names):
        continue
    if o.data.users > 1:
        o.data = o.data.copy()
    if GLASS.name not in names:
        o.data.materials.append(GLASS); names.append(GLASS.name)
    g = names.index(GLASS.name); src = {i for i, n in enumerate(names) if n in FROM}; n = 0
    for p in o.data.polygons:
        if p.material_index in src:
            p.material_index = g; n += 1
    o.data.update(); total += n
    print(f'FNORTH18B {o.name}: {n} faces -> Dark_glass')
print(f'FNORTH18B done: {total} faces')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if '--save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--save') + 1], copy=True)
