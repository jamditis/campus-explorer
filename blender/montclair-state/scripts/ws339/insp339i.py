import bpy,math
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state_ws339b.blend'
with bpy.data.libraries.load(F) as (a,b): b.objects=['Susan A. Cole Hall walls']
o=b.objects[0]; bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
me=o.data; M=o.matrix_world
for p in me.polygons:
    v=[M@me.vertices[i].co for i in p.vertices]; c=sum(v,Vector())/len(v)
    if -99<c.x<-80 and -95<c.y<-80:
        print('W339',p.index,me.materials[p.material_index].name[:14],'n',tuple(round(x,2) for x in p.normal),[tuple(round(x,2) for x in q) for q in v])
print('W339 uv layers',[u.name for u in me.uv_layers])
