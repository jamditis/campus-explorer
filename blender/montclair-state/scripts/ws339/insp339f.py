import bpy,re
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b):
    ln=[n for n in a.objects if re.match(r'(WS4_Globe_lamp_replaces_Lamp_acorn_0(74|08)|Lamp_acorn_0\d\d$)',n)]
    sc=[n for n in a.objects if re.search(r'RZ2|ribbed|precast',n)]
    print('S339names',sc)
    b.objects=ln
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    l=o.matrix_world.translation
    if -110<l.x<-70 and -85<l.y<-50 or 'WS4_Globe' in o.name: print('LP339',o.name,tuple(round(v,1) for v in l),len(o.data.vertices),[m.name for m in o.data.materials],o.parent,len(o.children),[m.type for m in o.modifiers])
