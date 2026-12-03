# ws305 f305b (merge208 CHAIN): the young tree in the CCOM tower west bed. The Commons photo "School of Communications.jpg"
# (2021, CC BY-SA 4.0; refs/ccom_school_of_communications_2021.jpg) shows a small airy, fine-leaved deciduous tree standing in
# the bed at the tower's far (north) end, in front of the tower's lower window, its crown about level with that window's
# middle (~3.4 m). Modelled as a copy of the asset's Tree_HoneyLocust_LOD1_Oct_turning core (as WS123's young planter honey
# locust; fine pinnate leaves match the airy crown), scaled to 3.4 m tall, base on the bed. UNVERIFIED: species, height, exact spot.
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG = 'F305B'; OB = bpy.data.objects
bed = OB['CCOM tower west mulch bed (ef)']; bm = bed.data; bw = bed.matrix_world
T = BVHTree.FromPolygons([bw @ v.co for v in bm.vertices], [tuple(p.vertices) for p in bm.polygons])
src = OB['Tree_HoneyLocust_LOD1_Oct_turning']
zs = [v.co.z for v in src.data.vertices]; z0, z1 = min(zs), max(zs)
A = Vector((-20.0, 18.3)); B = Vector((-18.3, 24.99)); L = (B - A).length; u = (B - A) / L; n = Vector((-u.y, u.x))
if n.x > 0: n = -n
p = A + u * (L - 1.8) + n * 1.35  # in front of the tower's lower window, between azaleas 04 and 08
h = T.ray_cast(Vector((p.x, p.y, 170)), Vector((0, 0, -1)))
print(TAG, 'src', src.name, 'h', round(z1 - z0, 2), 'at', tuple(round(v, 2) for v in p), 'bed hit', h[0])
assert h[0] is not None
s = 3.4 / (z1 - z0)
e = src.copy(); e.parent = None
e.name = 'WS305_CCOM_tower_bed_young_tree_HoneyLocust_Commons_UNVERIFIED'
e.scale = (s, s, s); e.rotation_euler = (0, 0, math.radians(37.0))
e.location = (p.x, p.y, h[0].z - z0 * s)
for c in bed.users_collection: c.objects.link(e)
if '_OFF' in globals():
    for m in e.modifiers:
        if (src.name, m.name) in _OFF: _OFF.append((e.name, m.name))
bpy.context.view_layer.update()
print(TAG, 'tree', e.name, tuple(round(v, 2) for v in e.location), 'scale', round(s, 3), 'cols', [c.name for c in e.users_collection])
