# ws402 f402a: Life Hall roof band. Heights from geo402a (straight slope from eave to flat top) applied to band verts that already
# sit within 0.4 m of that slope (skips edges where the flat top runs to the wall with no slope), and the membrane faces (material 0)
# outside the two tiled pavilion boxes are flat-shaded so the band reads as planes, not a rounded pillow with a sawtooth shadow.
import bpy, json
from mathutils import Vector
S='/workspace/nj-scenes/montclair-state/scripts/ws402/'
nz={int(k):v for k,v in json.load(open(S+'lh402a_z.json')).items()}
ob=bpy.data.objects['Life Hall roof (LiDAR)']; me=ob.data
assert me.users==1
M=ob.matrix_world; Mi=M.inverted()
U=(0.9777832367586061,-0.20961856290382183); V=(0.20961856290382183,0.9777832367586061)
n=0
for i,z in nz.items():
    w=M@me.vertices[i].co
    if abs(w.z-z)<=0.4:
        w.z=z; me.vertices[i].co=Mi@w; n+=1
def pav(w):
    u=w.x*U[0]+w.y*U[1]; v=w.x*V[0]+w.y*V[1]
    return (v>87.3 and u<13.8) or (u<-5.6 and 61.5<v<75.3)
f=0
for p in me.polygons:
    if p.material_index==0 and not pav(M@p.center):
        p.use_smooth=False; f+=1
me.update()
ob['mx_note_ws402']='band heights regularised (%d verts) + membrane faces flat-shaded (%d)'%(n,f)
print('F402A verts',n,'flat faces',f)
