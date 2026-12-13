import bpy, collections
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b): b.objects=['WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED']
o=b.objects[0]; mw=o.matrix_world
g={}
for v in o.data.vertices:
    p=uvz(mw@v.co); g[(round(p[0]*4),round(p[1]*4))]=p[2]
us=[x for x in range(4,28)]
print('v\\u '+''.join('%7.2f'%(x/4) for x in us))
for vv in range(184,226):
    print('%5.2f '%(vv/4)+''.join(('%7.2f'%g[(x,vv)]) if (x,vv) in g else '      .' for x in us))
print('dup check', len(o.data.vertices), len(g))
