# ws392 insp392a (read-only): rays through the dark speck at the wall top of the east bay join (ws391a close-up 2053 px ~ (220,140) of 704x396).
import bpy, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
cam=Vector((36.29,192.88,146.50)); tgt=Vector((31.23,205.94,154.0))
fw=(tgt-cam).normalized(); right=fw.cross(Vector((0,0,1))).normalized(); up=right.cross(fw).normalized()
W,H=704,396; f=30.0; sw=36.0; 
def ray(px,py):
    x=(px-W/2)/W*sw; y=-(py-H/2)/W*sw
    return (fw*f+right*x+up*y).normalized()
for py in range(128,156,4):
  for px in range(208,236,4):
    d=ray(px,py); st=cam; out=[]
    for _ in range(2):
        h,loc,n,i,ob,m=sc.ray_cast(dg,st,d,distance=80)
        if not h: break
        nn=ob.matrix_world.to_3x3()@n
        mat=''
        try: mat=ob.material_slots[ob.data.polygons[i].material_index].material.name
        except Exception: pass
        out.append('%.2f,%.2f,%.2f %s f%d %s%s'%(*uvz(loc),ob.name[:24],i,mat[:28],' BACK' if nn.dot(d)>0 else '')); st=loc+d*0.003
    print('INSP392A px(%d,%d): %s'%(px,py,' | '.join(out)),flush=True)
