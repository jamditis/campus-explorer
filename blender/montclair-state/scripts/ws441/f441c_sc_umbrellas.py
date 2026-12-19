# n24 (sbx-cenorth): up to four red umbrellas over black tables on the Student Center's two side terraces.
# Coordinator item 6 (Dec. 19, 2026). One shared mesh (umbrella + table, ~150 triangles), one object per umbrella,
# all in Buildings_context. Positions: up to two per side of the front stair, picked from a grid by downward ray
# casts, so they are UNVERIFIED (no photo places them); a side with fewer clear spots 3.2 m apart gets fewer (the
# east side has room for one, so three in all). A spot counts only if the first hit is a paving face at court level (140.6-141.0 m) (so not under a
# roof or on a wall top) and level rays at 1.2 m and 2.2 m find nothing within 1.4 m (walls, rails, pylons).
# Materials: WS_n24_umbrella_red, WS_n24_table_black (plain colours, no images).
# Run: blender -b <blend> --python n24_sc_umbrellas.py [-- --save OUT.blend]
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
NAME = 'WS_n24_SC_terrace_umbrella'
if any(o.name.startswith(NAME) for o in bpy.data.objects):
    raise SystemExit('FNORTH24 umbrellas already added')

def mat(name, rgb, rough):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*rgb, 1)
    return m
RED = mat('WS_n24_umbrella_red', (0.55, 0.04, 0.04), 0.8)
BLK = mat('WS_n24_table_black', (0.03, 0.03, 0.03), 0.5)

bm = bmesh.new()
def cyl(r, z0, z1, seg, mi, caps=True):
    g = bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r, radius2=r, depth=z1 - z0,
                              matrix=Matrix.Translation((0, 0, (z0 + z1) / 2)))
    for f in {f for v in g['verts'] for f in v.link_faces}:
        f.material_index = mi
cyl(0.025, 0.0, 2.35, 6, 1, caps=False)            # pole
cyl(0.45, 0.72, 0.75, 12, 1)                         # table top
cyl(0.30, 0.0, 0.03, 8, 1)                           # foot
# canopy: 8 ribs, apex 2.45 m, rim 2.0 m at 1.25 m radius, both sides drawn (underside seen from the terrace)
apex = bm.verts.new((0, 0, 2.45)); rim = [bm.verts.new((1.25 * math.cos(a), 1.25 * math.sin(a), 2.0))
                                         for a in (i * math.pi / 4 for i in range(8))]
for i in range(8):
    a, b = rim[i], rim[(i + 1) % 8]
    bm.faces.new((apex, a, b)).material_index = 0
apex2 = bm.verts.new((0, 0, 2.43)); rim2 = [bm.verts.new((v.co.x, v.co.y, v.co.z - 0.02)) for v in rim]
for i in range(8):
    bm.faces.new((apex2, rim2[(i + 1) % 8], rim2[i])).material_index = 0
bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.material_index == 1])
me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
me.materials.append(RED); me.materials.append(BLK)
tris = sum(len(p.vertices) - 2 for p in me.polygons)

from mathutils.bvhtree import BVHTree
def local_bvh(x0, x1, y0, y1, z0, z1):
    """BVH of every mesh face whose centre lies in the box (world coords); faces -> (object, material)."""
    V, F, tag = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render: continue
        M = o.matrix_world; me = o.data
        for p in me.polygons:
            c = M @ p.center
            if not (x0 < c.x < x1 and y0 < c.y < y1 and z0 < c.z < z1): continue
            b = len(V); V += [M @ me.vertices[i].co for i in p.vertices]
            F.append(tuple(range(b, b + len(p.vertices))))
            s = o.material_slots[p.material_index].material if o.material_slots else None
            tag.append((o.name[:50], s.name[:35] if s else '-', p.normal.copy()))
    return BVHTree.FromPolygons(V, F), tag
T, TAG = local_bvh(-40, 18, 268, 302, 135, 170)
def ok(x, y):
    loc, n, i, _ = T.ray_cast(Vector((x, y, 175)), Vector((0, 0, -1)))
    if loc is None or not (140.6 < loc.z < 141.0) or abs(n.z) < 0.95:
        return None
    if not any(k in TAG[i][1].lower() for k in ('paving', 'pavers', 'terrace', 'court')):
        return None                                   # on paving only (not a wall coping or a step)
    for h in (1.2, 2.2):
        for k in range(12):
            d = Vector((math.cos(k * math.pi / 6), math.sin(k * math.pi / 6), 0))
            if T.ray_cast(Vector((x, y, loc.z + h)), d, 1.4)[0] is not None:
                return None
    return loc.z
picked = []
for side, (xs, ys) in {'W': ((-35.0, -21.5), (283.0, 297.0)), 'E': ((1.0, 18.0), (270.0, 300.0))}.items():
    cand = []
    x = xs[0]
    while x <= xs[1]:
        y = ys[0]
        while y <= ys[1]:
            z = ok(x, y)
            if z is not None:
                cand.append((y, x, z))
            y += 0.5
        x += 0.5
    cand.sort()                                       # nearest the plaza first (smallest y)
    got = []
    for y, x, z in cand:
        if all((x - a) ** 2 + (y - b) ** 2 > 3.2 ** 2 for a, b, _ in got):
            got.append((x, y, z))
        if len(got) == 2:
            break
    print(f'FNORTH24 side {side}: {len(cand)} clear spots, picked {[(round(a,1), round(b,1), round(c,2)) for a,b,c in got]}')
    picked += got
col = bpy.data.collections['Buildings_context']
for n, (x, y, z) in enumerate(picked):
    ob = bpy.data.objects.new(f'{NAME}_{n + 1}_UNVERIFIED', me); ob.location = (x, y, z); col.objects.link(ob)
print(f'FNORTH24 {len(picked)} umbrellas, shared mesh {tris} triangles')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if '--save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--save') + 1], copy=True)
