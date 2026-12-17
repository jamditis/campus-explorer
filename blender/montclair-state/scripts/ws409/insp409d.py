# ws409 inspect c (no save): Finley roof plan map of face levels (L=145.4, H=146.2, s=between), 1.5 m cells; material per level
import bpy, os, collections
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
print('I409D mw identity',[list(r) for r in mw],flush=True)
cell=collections.defaultdict(list); mats=collections.Counter()
for p in me.polygons:
    c=mw@p.center; z=c.z
    k='a' if z<143.3 else ('m' if 145.1<z<145.5 else ('H' if z>145.95 else 's'))
    mats[(k,p.material_index)]+=1
    cell[(int((c.x-65)//1.5),int((c.y-110)//1.5))].append(k)
print('I409D mats',dict(mats),flush=True)
for j in range(27,-1,-1):
    row=''
    for i in range(0,28):
        L=cell.get((i,j))
        row+= '.' if not L else (collections.Counter(L).most_common(1)[0][0])
    print('I409D %6.1f %s'%(110+j*1.5,row),flush=True)
# walls: outline verts at top
w=bpy.data.objects['Speech Building walls']; P=sorted(set((round((w.matrix_world@v.co).x,2),round((w.matrix_world@v.co).y,2)) for v in w.data.vertices if (w.matrix_world@v.co).z>146))
print('I409D wall top xy',P,flush=True)
