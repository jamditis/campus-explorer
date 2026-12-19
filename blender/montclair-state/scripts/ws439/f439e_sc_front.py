# n22 (sbx-cenorth): the Student Center front reads like the photo (coordinator items 1-4, Dec. 19, 2026).
# Reference: ~/ce-refs/campus-refs/student-center/collegetour-4720-plaza-main-facade.jpg and Joe's main entrance
# steps photo (Dec. 1, 2026). Replaces n20.
#  1. Steps: neutral grey concrete a shade darker than the plaza, risers darker again, so each step reads
#     (were dark brown-grey; the viewer's concrete texture warms them, hence the slightly cool values).
#  2. Plaza hex pavers (WS316): light warm grey with a faint pink. The hex image does not reach the web, so the
#     colour is set flat.
#  3. "STUDENT CENTER" letters: bronze-gold, and 60 % of their height (scaled about their own centre along world up only,
#     so the letters get thinner and the spacing reads wider).
#  4. Stair rails: white (were black).
# Colours are by eye against the photos in the web render. No geometry added; no new object, material or texture.
# Run: blender -b <blend> --python n22_sc_front.py [-- --save OUT.blend]
import bpy, sys
from mathutils import Vector
COLOURS = {  # material -> linear base colour
    'WS317_SC_front_stair_tread_concrete_grey_PH08': (0.33, 0.34, 0.35),
    'WS317_SC_front_stair_riser_concrete_grey_PH08': (0.27, 0.28, 0.29),
    'WS316_SC_plaza_hex_pavers_tan_PH05_07_08_UNVERIFIED_size': (0.44, 0.39, 0.38),
    'North_SC_letters_dark': (0.36, 0.23, 0.08),
    'WS317_SC_front_stair_handrail_black_steel_PH08': (0.80, 0.80, 0.78),
}
for name, rgb in COLOURS.items():
    m = bpy.data.materials.get(name)
    if m is None:
        raise SystemExit(f'FNORTH22 missing material {name}')
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None
    if b is None:
        m.diffuse_color = (*rgb, 1); print(f'FNORTH22 {name}: viewport colour {rgb}'); continue
    for l in list(b.inputs['Base Color'].links):
        m.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value = (*rgb, 1)
    if name.startswith('North_SC_letters'):
        b.inputs['Metallic'].default_value = 0.6; b.inputs['Roughness'].default_value = 0.35
    print(f'FNORTH22 {name}: {rgb} ({m.users} users)')
letters = bpy.data.materials['North_SC_letters_dark']
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.material_slots:
        continue
    if all(s.material == letters for s in o.material_slots if s.material):  # letter-only objects
        if o.data.users > 1:
            o.data = o.data.copy()
        u = (o.matrix_world.inverted().to_3x3() @ Vector((0, 0, 1))).normalized()  # world up in object space
        hs = [v.co.dot(u) for v in o.data.vertices]; c = (min(hs) + max(hs)) / 2
        for v in o.data.vertices:
            v.co -= u * ((v.co.dot(u) - c) * 0.4)
        o.data.update()
        hs2 = [v.co.dot(u) for v in o.data.vertices]
        print(f'FNORTH22 letters {o.name[:40]}: height {max(hs) - min(hs):.2f} -> {max(hs2) - min(hs2):.2f} (object units)')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if '--save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--save') + 1], copy=True)
