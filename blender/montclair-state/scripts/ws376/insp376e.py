import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b): b.objects=['WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED']
o=b.objects[0]; mw=o.matrix_world; me=o.data
P=[uvz(mw@v.co) for v in me.vertices]
print('MW',[round(x,3) for x in mw.translation],o.rotation_euler[:])
for i,p in enumerate(P):
    if p[1]>44 and p[0]>0.8: print('V%d %.3f %.3f %.3f'%(i,*p))
for f in me.polygons:
    c=uvz(mw@f.center)
    if c[1]>44 and max(P[i][0] for i in f.vertices)>2: print('F%d '%f.index+' '.join('V%d'%i for i in f.vertices))
