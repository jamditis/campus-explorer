import bpy,math,re
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state_ws339b.blend'
with bpy.data.libraries.load(F) as (a,b):
    b.objects=[n for n in a.objects if re.search(r'Cole|COLE|College Hall|CollegeHall',n) and not re.search(r'CAM|WS\d|ColeSign|plaza|Plaza',n)]
for o in b.objects:
    if o.type=='MESH': bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    if o.type!='MESH': continue
    me=o.data; M=o.matrix_world; bad=[];tot=0
    for p in me.polygons:
        v=[M@me.vertices[i].co for i in p.vertices]
        c=sum(v,Vector())/len(v)
        if not(-95<c.x<-70 and -95<c.y<-72): continue
        tot+=1
        if len(v)!=4 or abs(p.normal.z)>0.3: continue
        drift=0
        for i in range(4):
            e=v[(i+1)%4]-v[i]
            if abs(e.z)>0.3: drift=max(drift,math.hypot(e.x,e.y)/abs(e.z))
        if drift>0.03: bad.append((round(c.x,1),round(c.y,1),round(c.z,1),round(drift,2),me.materials[p.material_index].name[:16]))
    print('K339',o.name[:45],'hr',o.hide_render,'faces in area',tot,'skewed',len(bad),bad[:6])
