# ws375 f375d: the slit + small square on the east wall in close-up 0900 (x ~268) is an old window column of the QF photo skin at
# v 39.87..42.57 (upper three floors): its skin face and jambs stand at u 17.29-17.31, sills to u 17.43, i.e. 5-18 cm proud of the
# WS374 wall face (u 17.25), while its frames and glass (u ~17.1) are buried behind the new wall. Same for small stucco boxes of the
# QF window object at v 23.4..25.0. Deletes the faces of those two objects that reach past u 17.26 above the lower storey
# (min z > 140.9) for v 23.6..56.6 (centroid). The lower storey (z < 141) is untouched.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
import bmesh
for name in ('QF_CCIS_stucco_skin_recessed_openings_photo','QF_CCIS_windows_red_frames_spandrels_brackets_photo'):
    o=bpy.data.objects[name]; mw=o.matrix_world
    if o.data.users>1: o.data=o.data.copy()
    bm=bmesh.new(); bm.from_mesh(o.data); kill=[]
    for f in bm.faces:
        vs=[uvz(mw@v.co) for v in f.verts]
        cv=sum(x[1] for x in vs)/len(vs)
        if max(x[0] for x in vs)>17.26 and 23.4<cv<56.6 and min(x[2] for x in vs)>140.9: kill.append(f)
    n0=len(bm.faces); bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    print('F375D',name,n0,'->',n0-len(kill),flush=True)
