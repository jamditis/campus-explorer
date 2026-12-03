# ws303 probe E (no save): SF_footway_313028550 (the OSM walk from Quad Road to the Student Center north door) against the
# RZ2 ground patch over it: per footway vertex in x -16..6, y 328..366: footway z, ground patch z above (evaluated), gap.
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MAIN = '/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(MAIN) as (a, b): b.objects = [n for n in a.objects if n.startswith(('SF_footway_313028550', 'RZ2_SC_LiDAR_ground'))]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
dg = bpy.context.evaluated_depsgraph_get()
fw = [o for o in b.objects if o.name.startswith('SF_footway')][0]; gp = [o for o in b.objects if o.name.startswith('RZ2')][0]
e = gp.evaluated_get(dg); me = e.to_mesh(); mw = gp.matrix_world
T = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
print('P303E', fw.name, len(fw.data.vertices), len(fw.data.polygons), [m.type for m in fw.modifiers], [m.name if m else '' for m in fw.data.materials])
print('P303E gp', gp.name, len(me.vertices), [m.type for m in gp.modifiers])
mwf = fw.matrix_world
for v in fw.data.vertices:
    w = mwf @ v.co
    if -16 < w.x < 6 and 328 < w.y < 366:
        h = T.ray_cast(Vector((w.x, w.y, 160)), Vector((0, 0, -1)))
        print('P303E V', v.index, round(w.x, 2), round(w.y, 2), round(w.z, 3), 'gp', round(h[0].z, 3) if h[0] else None)
