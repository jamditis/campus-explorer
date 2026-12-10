# ws355 insp355b: per opening (v ranges) list frame/skin/glass z levels and u range, CCIS bay N of the link
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
R=[(10.8,14.0),(16.2,19.4),(20.3,22.2)]
for nm in ['QF_CCIS_stucco_skin_recessed_openings_photo','QF_CCIS_windows_red_frames_spandrels_brackets_photo','QE_CCIS_window_units_entrances_UNVERIFIED']:
    o=bpy.data.objects[nm]; mw=o.matrix_world
    for a,b in R:
        pts=[]
        for vt in o.data.vertices:
            w=mw@vt.co; u,v=uvof(w)
            if 15.5<u<19 and a<v<b and w.z>139.3: pts.append((round(u,2),round(v,2),round(w.z,2)))
        if not pts: continue
        print('R',nm[:20],a,b,'n',len(pts),'u',min(p[0] for p in pts),max(p[0] for p in pts))
        print('  z',sorted(set(p[2] for p in pts)))
        print('  v',sorted(set(p[1] for p in pts)))
# skin faces near the face plane in these ranges
o=bpy.data.objects['QF_CCIS_stucco_skin_recessed_openings_photo']; mw=o.matrix_world
for f in o.data.polygons:
    c=mw@f.center; u,v=uvof(c)
    if 15.5<u<19 and 10<v<23 and c.z>141:
        vs=[mw@o.data.vertices[i].co for i in f.vertices]
        print('F',f.index,'n',len(vs),'norm',[round(x,2) for x in (mw.to_3x3()@f.normal)],'mat',f.material_index,[(round(uvof(p)[0],2),round(uvof(p)[1],2),round(p.z,2)) for p in vs])
