import bpy, os, re
from mathutils import Vector
S = '/workspace/nj-scenes/montclair-state/scripts/'
FILE = os.environ['FILE']
cx0, cx1, cy0, cy1 = map(float, os.environ['CULL'].split(','))
HIDE = ('Context_skirt', 'BD_farfield') + tuple(os.environ.get('HIDEX', '').split())
bpy.ops.wm.open_mainfile(filepath=FILE)
sc = bpy.context.scene
TERR = os.environ.get('NOTERRAIN') != '1'
TRX = re.compile(r'band_to_DTM|terrain|_cut|clamp|LiDAR_patch|regrid|seam_ramp|edge_grade|hump', re.I)
kept = 0
for o in sc.objects:
    if o.type == 'LIGHT':
        o.hide_render = not o.name.endswith('GOLDEN')
        continue
    if o.type == 'CAMERA':
        continue
    if o.hide_render or any(h and o.name.startswith(h) for h in HIDE):
        o.hide_render = True
        continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]
    if max(xs) < cx0 or min(xs) > cx1 or max(ys) < cy0 or min(ys) > cy1:
        o.hide_render = True
        continue
    kept += 1
    for m in o.modifiers:
        if TERR and m.type == 'NODES' and TRX.search(m.name) and 'skirt' not in m.name.lower():
            continue
        m.show_viewport = False; m.show_render = False
print('LIVE_RENDER kept', kept, flush=True)
for f in os.environ.get('CHAIN', '').split():
    exec(open(S + f).read())
exec(open(S + 'ws189/cutrend189.py').read())
