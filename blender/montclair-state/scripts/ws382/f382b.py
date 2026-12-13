# ws382 f382b: the white sliver left at the NW corner after f382a (test 20261213-0042, px ~352,160). ray382a.out/insp382b.out: the camera
# sees the OSM CCIS west wall top (walls f94, top from (u -3.35, v 54.83, 154.672) to (u -3.34, v 56.30, 154.280)) and the QF stucco
# skin wall-top face (f17, flat 154.322, u -3.63..-3.35, v 53.89..56.30) poking up to 7 cm above the WS379 refit tile
# (z = 156.6 - 0.67 (v - 52.5); 154.26 at v 56.0) just inside the WS380 cap (v 56.10..56.76, bottom ~154.18). This is the old OSM NW
# wall corner, ~0.7 m inside the real eave. Lower the walls' vertex at v 54.83 to 154.00 (its top line then stays under the tile to the
# cap) and the skin's two v 56.30 vertices to 154.17 (still touching the cap's underside). Hidden faces only; nothing else moves.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def setz(n,idx,exp,znew):
    o=bpy.data.objects[n]
    if o.data.users>1: o.data=o.data.copy()
    mw=o.matrix_world; mi=mw.inverted()
    for i in idx:
        vt=o.data.vertices[i]; w=mw@vt.co; u,v,z=uvz(w)
        assert abs(u-exp[0])<0.1 and abs(v-exp[1])<0.1 and abs(z-exp[2])<0.02, (n,i,u,v,z)
        w.z=znew; vt.co=mi@w; print('F382B %s v%d u %.2f v %.2f z %.3f -> %.3f'%(n[:30],i,u,v,z,znew),flush=True)
    o.data.update()
setz('Center for Computing and Information Science walls',[188],(-3.35,54.83,154.672),154.00)
setz('QF_CCIS_stucco_skin_recessed_openings_photo',[1],(-3.35,56.30,154.322),154.17)
setz('QF_CCIS_stucco_skin_recessed_openings_photo',[3],(-3.62,56.30,154.322),154.17)
