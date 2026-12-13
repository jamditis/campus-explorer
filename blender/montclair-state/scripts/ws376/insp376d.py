import bpy, collections
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b): b.objects=['WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED']
o=b.objects[0]; mw=o.matrix_world
g={}
for v in o.data.vertices:
    p=uvz(mw@v.co); k=(round(p[0]*2),round(p[1]*2)); g[k]=max(g.get(k,0),p[2])
us=[x for x in range(-2,15)]
print('v\\u '+''.join('%7.2f'%(x/2) for x in us))
for vv in range(96,116):
    print('%5.2f '%(vv/2)+''.join(('%7.2f'%g[(x,vv)]) if (x,vv) in g else '      .' for x in us))
print('dup check', len(o.data.vertices), len(g))
