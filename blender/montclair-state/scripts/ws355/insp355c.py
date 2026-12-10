# ws355 insp355c: frame/glass max u inside each arch's infill zone (above the arc), and new object bounds
import bpy, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
A=[(11.05,12.23,150.27,0.59),(12.57,13.75,150.27,0.59),(16.43,19.13,154.22,0.75)]
for nm in ['QF_CCIS_windows_red_frames_spandrels_brackets_photo','QE_CCIS_window_units_entrances_UNVERIFIED','QG_CCIS_red_downpipes_photo_positions_UNVERIFIED']:
    o=bpy.data.objects[nm]; mw=o.matrix_world; print('MW',nm[:20],[round(x,3) for x in mw.translation])
    for va,vb,H,h in A:
        w=vb-va; R=(w*w/4+h*h)/(2*h); vc=(va+vb)/2; zc=H-R
        m=-9; n=0; out=0
        for vt in o.data.vertices:
            p=mw@vt.co; u,v=uvof(p)
            if va<v<vb and H-h-0.3<p.z<H+0.3 and 16<u<18.5:
                n+=1; m=max(m,u)
                za=zc+math.sqrt(max(0,R*R-(v-vc)**2))
                if p.z>za and u>17.2: out+=1
        print('C',nm[:20],va,vb,'n',n,'maxu',round(m,3),'verts above arc with u>17.2',out)
ob=bpy.data.objects['WS355_CCIS_E_bay_arched_window_heads_PH09_UNVERIFIED']
us=[uvof(ob.matrix_world@v.co)[0] for v in ob.data.vertices]; print('NEW u',round(min(us),3),round(max(us),3),'verts',len(us))
