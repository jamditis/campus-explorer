# ws402 f402b: apply geo402b (crease snapped to a level straight line + straight slope + level top margin) to Life Hall roof, and
# flat-shade the membrane faces outside the tiled pavilion boxes so the band reads as planes.
import bpy, json
from mathutils import Vector
S='/workspace/nj-scenes/montclair-state/scripts/ws402/'
P={int(k):v for k,v in json.load(open(S+'lh402b_xyz.json')).items()}
ob=bpy.data.objects['Life Hall roof (LiDAR)']; me=ob.data; assert me.users==1
M=ob.matrix_world; Mi=M.inverted()
for i,w in P.items(): me.vertices[i].co=Mi@Vector(w)
U=(0.9777832367586061,-0.20961856290382183); V=(0.20961856290382183,0.9777832367586061)
def pav(w):
    u=w.x*U[0]+w.y*U[1]; v=w.x*V[0]+w.y*V[1]
    return (v>87.3 and u<13.8) or (u<-5.6 and 61.5<v<75.3)
f=0
for p in me.polygons:
    if p.material_index==0 and not pav(M@p.center): p.use_smooth=False; f+=1
me.update()
ob['mx_note_ws402']='crease snapped + band straight slope (%d verts), membrane flat-shaded (%d faces)'%(len(P),f)
print('F401 ws402b verts',len(P),'flat',f)
