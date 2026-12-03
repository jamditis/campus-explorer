# ws303 probe F (no save; W73): top surface on a 2 m grid x -40..-16, y 320..346 north of the Student Center W wing (evaluated near the box; L0/L1 skipped). Prefix RZ = RZ2 ground patch, Co = Context skirt, SF = footway, MM = other.
import bpy
from bpy.app.handlers import persistent
from mathutils import Vector
from mathutils.bvhtree import BVHTree
C=Vector((-27,333,0)); R=16
def near(o):
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    return min(v.x for v in bb)-R<=C.x<=max(v.x for v in bb)+R and min(v.y for v in bb)-R<=C.y<=max(v.y for v in bb)+R
@persistent
def _off(*a):
    for o in bpy.data.objects:
        if not near(o):
            for m in o.modifiers: m.show_viewport=False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state.blend')
dg=bpy.context.evaluated_depsgraph_get(); T={}
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render or o.name.startswith('T_') or not near(o): continue
    if o.name.startswith('StudentCenter L'): continue
    e=o.evaluated_get(dg); me=e.to_mesh(); mw=o.matrix_world
    vs=[mw@v.co for v in me.vertices]
    if vs: T[o.name]=BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in me.polygons])
    e.to_mesh_clear()
for y in range(346,318,-2):
    row=[]
    for x in range(-40,-14,2):
        hs=[]
        for k,b in T.items():
            h=b.ray_cast(Vector((x,y,150)),Vector((0,0,-1)))
            if h[0] is not None: hs.append((h[0].z,k))
        hs.sort(reverse=True)
        row.append('%s%.1f'%(hs[0][1][:2],hs[0][0]-139) if hs else '----')
    print('P303F y%d'%y,' '.join(row))
