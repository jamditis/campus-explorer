# ws298 (Codex P1 on PR #353): feather the west edge of the ws297 deck regrade. f297a put the full LiDAR change at x -198 with no ramp,
# a seam of up to ~0.4 m against the untouched deck west of it. Each deck vertex with x < -195 now takes
# z = z_release + (z_ws297 - z_release) * k, where k ramps 0 at x -199 to 1 at x -195 (smoothstep). z_release comes from the same mesh in
# montclair_state_ws296.blend (release model-20261202; f297a-c only moved z, so the vertex order is the same). Then the DTM gets the f297b clamp again.
import bpy, os
from mathutils import Vector
SRC='/workspace/nj-scenes/montclair-state/montclair_state_ws296.blend'
with bpy.data.libraries.load(SRC, link=False) as (fr, to): to.meshes=[n for n in fr.meshes if n==bpy.data.objects['COLE_plaza_deck_bs'].data.name]
O=to.meshes[0]; D=bpy.data.objects['COLE_plaza_deck_bs']; me=D.data; mw=D.matrix_world; mi=mw.inverted()
assert len(O.vertices)==len(me.vertices), (len(O.vertices),len(me.vertices))
n=0; mx=0
for v,ov in zip(me.vertices,O.vertices):
    w=mw@v.co; wo=mw@ov.co
    if w.x<-195 and -72<w.y<-60:
        t=max(0.0,min(1.0,(w.x+199)/4.0)); k=t*t*(3-2*t)
        nz=wo.z+(w.z-wo.z)*k
        if abs(nz-w.z)>1e-4:
            mx=max(mx,abs(nz-w.z)); w2=w.copy(); w2.z=nz; v.co=mi@w2; n+=1
me.update(); bpy.data.meshes.remove(O)
print('F298A feathered',n,'max change %.2f'%mx)
src=open('/workspace/nj-scenes/montclair-state/scripts/ws297/f297b.py').read().replace('ws297b.blend','ws298a.blend').replace('F297B','F298A').replace('BOX=(-199,','BOX=(-201,')
exec(compile(src,'f297b','exec'))
