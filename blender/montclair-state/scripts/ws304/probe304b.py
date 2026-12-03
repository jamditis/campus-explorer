# ws304 probe A (no save; W73 rest): top surface on a 1 m grid x -32..0, y 326..352 north of the Student Center
# (evaluated near the box; SC L* roofs skipped). Prints top object + material + z, and a legend.
import bpy
from bpy.app.handlers import persistent
from mathutils import Vector
from mathutils.bvhtree import BVHTree
C=Vector((-20,349,0)); R=26
def near(o):
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    return min(v.x for v in bb)-R<=C.x<=max(v.x for v in bb)+R and min(v.y for v in bb)-R<=C.y<=max(v.y for v in bb)+R
import json,os
B=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws205/bbox205.json'))
cx0,cx1,cy0,cy1=-48,6,328,370
want=[n for n,(t,hr,x0,x1,y0,y1,z0,z1,cols) in B.items() if t=='MESH' and not hr and not (x1<cx0 or x0>cx1 or y1<cy0 or y0>cy1) and not n.startswith(('BD_','Q','WS48'))]
want=[n for n in want if not n.startswith(('Context','SC wing','SE_'))]+os.environ.get('ADD','').split()
with bpy.data.libraries.load(os.environ.get('FILE','/workspace/nj-scenes/montclair-state/montclair_state.blend')) as (a,b):
    have=set(a.objects); extra=[n for n in a.objects if n.startswith(('WS3','W30','F30'))]
    b.objects=sorted(set(n for n in want+extra if n in have))
for o in b.objects:
    if o: bpy.context.scene.collection.objects.link(o)
print('P304B appended',len(b.objects),flush=True)
dg=bpy.context.evaluated_depsgraph_get(); T={}; M={}
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render or o.name.startswith('T_') or not near(o): continue
    if o.name.startswith('StudentCenter L'): continue
    e=o.evaluated_get(dg); me=e.to_mesh(); mw=o.matrix_world
    vs=[mw@v.co for v in me.vertices]
    if vs:
        T[o.name]=BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in me.polygons])
        M[o.name]=[(me.materials[p.material_index].name if me.materials and me.materials[p.material_index] else '-') for p in me.polygons]
    e.to_mesh_clear()
leg={}
for y in range(368,329,-1):
    row=[]
    for x in range(-46,5,1):
        hs=[]
        for k,b in T.items():
            h=b.ray_cast(Vector((x+.5,y+.5,160)),Vector((0,0,-1)))
            if h[0] is not None: hs.append((h[0].z,k,M[k][h[2]]))
        hs.sort(reverse=True)
        if not hs: row.append('  ----'); continue
        z,k,m=hs[0]; key=(k,m)
        if key not in leg: leg[key]=chr(65+len(leg)) if len(leg)<26 else chr(97+len(leg)-26)
        row.append('%s%3d'%(leg[key],round((z-139)*100)))
    print('P304B y%d'%y,' '.join(row))
for (k,m),c in leg.items(): print('P304B LEG',c,k,'|',m)
import bpy as _b
with _b.data.libraries.load(os.environ.get('FILE','/workspace/nj-scenes/montclair-state/montclair_state.blend')) as (a2,b2):
    print('P304B MATS',[m for m in a2.materials if any(k in m.lower() for k in ('mulch','bed','planting','shrub'))])
