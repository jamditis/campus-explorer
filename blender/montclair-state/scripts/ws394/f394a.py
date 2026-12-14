# ws394 f394a: the old QG CCIS downpipes at W9 (u -0.40 v 9.21) and NW55 (u -3.77 v 55.88) ended at z 154.42, above what covers them:
# W9 poked a 7 cm red stub up through the brick block coping (coping top 154.35, before close-up renders/test/20261214-0234);
# NW55 ended 1 cm above the WS383 north-eave tile overhang (154.41). insp394a: nothing but these two tops is above 154.27 here;
# the coping underside at W9 is 154.26, the west eave soffit at NW55 154.30, the WS379 hip 154.305.
# Change: the top ring of each of these two pipes (12 verts at 154.422) moves down to 154.27, so the pipe ends just inside the coping
# / under the eave like the other CCIS pipes. W34 (top 154.42 under the frames at 154.45+) is not touched.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
qg=bpy.data.objects['QG_CCIS_red_downpipes_photo_positions_UNVERIFIED']; mw=qg.matrix_world; inv=mw.inverted()
ZT=154.27; moved={}
for vt in qg.data.vertices:
  w=mw@vt.co; u,v,z=uvz(w)
  for nm,u0,v0 in (('W9',-0.40,9.21),('NW55',-3.77,55.88)):
    if abs(u-u0)<0.3 and abs(v-v0)<0.3 and z>154.40:
      vt.co=inv@Vector((w.x,w.y,ZT)); moved[nm]=moved.get(nm,0)+1
qg.data.update()
print('F394A moved',moved,flush=True)
assert moved.get('W9')==12 and moved.get('NW55')==12, moved
