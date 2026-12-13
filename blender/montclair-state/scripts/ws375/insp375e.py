import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state_ws375a.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=['WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED']
o=b.objects[0]; mw=o.matrix_world
print('MODS',[m.type for m in o.modifiers])
pts=[uvz(mw@v.co) for v in o.data.vertices]
import collections
g=collections.defaultdict(list)
for u,v,z in pts: g[(round(u),round(v))].append(z)
for v in range(46,57):
    print('ROW v%d '%v+' '.join('u%d:%.2f'%(u,max(g[(u,v)])) for u in range(-4,8) if (u,v) in g))
