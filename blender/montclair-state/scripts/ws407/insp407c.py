# ws407 inspect (no save): Dickson Hall objects, roof drape step faces (vertical faces between 145.3 and 152.5) in the building frame.
import bpy, os, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
for o in bpy.data.objects:
    if 'Dickson' in o.name and o.type=='MESH' and len(o.data.vertices)>0:
        P=[o.matrix_world@v.co for v in o.data.vertices]
        print('INSPC obj',o.name[:60],len(P),len(o.data.polygons),'x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f'%(min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P),min(p.z for p in P),max(p.z for p in P)),o.hide_render,[m.name for m in o.data.materials][:4],flush=True)
o=bpy.data.objects['Dickson Hall roof (LiDAR)']; me=o.data; mw=o.matrix_world
print('INSPC roof mw identity',mw.is_identity,flush=True)
for p in me.polygons:
    if abs(p.normal.z)<0.3:
        vs=[mw@me.vertices[i].co for i in p.vertices]
        c=sum(vs,Vector())/len(vs)
        print('INSPC v %.2f %.2f zmin %.2f zmax %.2f n %.2f %.2f A %.2f m %d'%(c.x,c.y,min(v.z for v in vs),max(v.z for v in vs),p.normal.x,p.normal.y,p.area,p.material_index),flush=True)
w=[x for x in bpy.data.objects if x.name.startswith('Dickson Hall walls')]
for x in w:
    me2=x.data; m2=x.matrix_world
    for p in me2.polygons:
        if abs(p.normal.z)<0.3 and p.area>3:
            vs=[m2@me2.vertices[i].co for i in p.vertices]; c=sum(vs,Vector())/len(vs)
            print('INSPC w %.2f %.2f zmin %.2f zmax %.2f n %.2f %.2f A %.2f'%(c.x,c.y,min(v.z for v in vs),max(v.z for v in vs),p.normal.x,p.normal.y,p.area),flush=True)
