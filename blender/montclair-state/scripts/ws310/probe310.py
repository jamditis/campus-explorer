# ws310 probe: top surface (object, material, z) on a grid in the Kasser facade frame, east/north of the east stair
import bpy, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy.app.handlers import persistent
@persistent
def _off(*a):
    for o in bpy.data.objects:
        for m in o.modifiers: m.show_viewport=False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state.blend')
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z=0): return P0+U*s+NN*d+Vector((0,0,z))
S0,S1,D0,D1=[float(x) for x in os.environ.get('BOX','0,32,-30,6').split(',')]
cs=[W(S0,D0),W(S1,D0),W(S0,D1),W(S1,D1)]
xmn=min(c.x for c in cs);xmx=max(c.x for c in cs);ymn=min(c.y for c in cs);ymx=max(c.y for c in cs)
dg=bpy.context.evaluated_depsgraph_get(); T=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.visible_get() : continue
    if o.hide_render: continue
    vs=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(v.x for v in vs)<xmn or min(v.x for v in vs)>xmx or max(v.y for v in vs)<ymn or min(v.y for v in vs)>ymx: continue
    if len(o.data.polygons)==0: continue
    if max(v.z for v in vs)>200 and 'Kasser' not in o.name: pass
    T.append((o,BVHTree.FromObject(o,dg),o.matrix_world.inverted()))
print('P310 objs',len(T),[o.name[:40] for o,_,_ in T])
st=float(os.environ.get('STEP','1.0'))
d=D0
while d<=D1+1e-6:
    row=[]; s=S0
    while s<=S1+1e-6:
        best=None
        for o,bv,wi in T:
            p=wi@W(s,d,170); dr=(wi.to_3x3()@Vector((0,0,-1))).normalized()
            h=bv.ray_cast(p,dr)
            if h[0] is not None:
                z=(o.matrix_world@h[0]).z
                if best is None or z>best[0]:
                    mn=o.material_slots[o.data.polygons[h[2]].material_index].name if o.material_slots else '-'
                    best=(z,o.name,mn)
        row.append(best); s+=st
    print('P310R d=%.1f'%d,' | '.join('%.2f %s/%s'%(b[0],b[1][:22],b[2][:14]) if b else '-' for b in row))
    d+=st
