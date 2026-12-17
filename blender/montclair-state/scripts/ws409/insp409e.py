# ws409 inspect e (no save): Dickson low block north edge: roof drape verts vs wall outer faces (x -140..-129, y 146..151)
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
r=bpy.data.objects['Dickson Hall roof (LiDAR)']; me=r.data; mw=r.matrix_world
V=sorted([(round((mw@v.co).x,2),round((mw@v.co).y,2),round((mw@v.co).z,2)) for v in me.vertices if -141<(mw@v.co).x<-128 and 146<(mw@v.co).y<151.5])
print('E409R',len(V),V[:200],flush=True)
for nm in ['Dickson Hall walls','Dickson east face skin, buff brick + red pier strips (mref_04 2']:
    o=[x for x in bpy.data.objects if x.name.startswith(nm)][0]; me=o.data; mw=o.matrix_world
    for p in me.polygons:
        vs=[mw@me.vertices[i].co for i in p.vertices]; c=sum(vs,Vector())/len(vs)
        if -141<c.x<-128 and 146<c.y<151.5:
            print('E409W',o.name[:20],'c %.2f %.2f z %.2f..%.2f n %.2f %.2f %.2f'%(c.x,c.y,min(v.z for v in vs),max(v.z for v in vs),p.normal.x,p.normal.y,p.normal.z),flush=True)
