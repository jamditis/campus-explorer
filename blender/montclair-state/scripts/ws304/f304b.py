# ws304 f304b (merge208 CHAIN): evergreen shrub mass in the Student Center north bed (ws304 f304a's 'S' bed).
# The 2020 NJ ortho (leaf-off, spring) shows a dark green evergreen mass about 6 x 5 m at x -15..-9.5, y 341.5..346.5 inside
# the bed; species unknown, modelled as a loose cluster of 9 Shrub_Yew instances (as the ef CCOM tower bed shrubs:
# copies of the asset's Shrub_Yew core object, scale 1.1-1.5, seeded jitter), base on the ground patch + 1.5 cm (the mulch). UNVERIFIED:
# species, count and size; the ortho blob could be one or two small conifers.
import bpy, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG = 'F304B'; OB = bpy.data.objects
gp = OB['RZ2_SC_LiDAR_ground_patch_UNVERIFIED']; gm = gp.data; gw = gp.matrix_world
T = BVHTree.FromPolygons([gw @ v.co for v in gm.vertices], [tuple(p.vertices) for p in gm.polygons])
col = bpy.data.collections['Shrub_Yew']; bed = OB['WS304_SC_N_planting_beds_mulch_ortho2020_UNVERIFIED']
R = random.Random(304)
src = col.objects['Shrub_Yew']
print(TAG, 'src', src.name, tuple(src.location), tuple(src.scale), [m.type for m in src.modifiers], src.parent)
P = [(-14.2, 342.4), (-12.4, 341.9), (-10.6, 342.3), (-13.4, 344.0), (-11.5, 343.8), (-9.9, 344.2), (-12.6, 345.6), (-10.8, 345.9), (-14.6, 345.2)]
n = 0
for i, (x, y) in enumerate(P):
    x += R.uniform(-0.3, 0.3); y += R.uniform(-0.3, 0.3)
    h = T.ray_cast(Vector((x, y, 170)), Vector((0, 0, -1)))
    if h[0] is None: print(TAG, 'no ground at', x, y); continue
    # a copy of the asset's Shrub_Yew core object (shares its mesh; its lumps + leaf-card modifiers come along) placed
    # directly, not a collection-instance empty: the core sits at (18, -90, 0) inside its collection, so an empty would have
    # to live ~100 m away and subset renders / exports that cull by the object's own bbox would drop it
    e = src.copy(); e.name = 'WS304_SC_N_bed_yew_%02d_Shrub_Yew_ortho2020_UNVERIFIED' % i
    s = R.uniform(1.1, 1.5); e.scale = (s * R.uniform(0.9, 1.1), s * R.uniform(0.9, 1.1), s * R.uniform(0.75, 0.95))
    e.rotation_euler = (0, 0, R.uniform(0, 6.283)); e.location = (x, y, h[0].z + 0.015)
    for c in bed.users_collection: c.objects.link(e)
    # merge208's load handler switched every modifier's viewport bit off and records (object, modifier) in _OFF; the copy
    # inherits the off bits, so register its modifiers too, or poke_restore() would save the yews with them off
    if '_OFF' in globals():
        for m in e.modifiers:
            if (src.name, m.name) in _OFF: _OFF.append((e.name, m.name))
    n += 1
print(TAG, 'yews', n)
