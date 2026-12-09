import bpy,re
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b):
    b.objects=[n for n in a.objects if 'Cole' in n and 'CAM' not in n]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
X0,X1,Y0,Y1=-88,-83,-92,-79
for o in b.objects:
    if o.type!='MESH': continue
    tb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(p.x for p in tb)<X0 or min(p.x for p in tb)>X1 or max(p.y for p in tb)<Y0 or min(p.y for p in tb)>Y1: continue
    mw=o.matrix_world; n=0
    for f in o.data.polygons:
        c=mw@f.center
        if X0<c.x<X1 and Y0<c.y<Y1: n+=1
    print('OBJ',o.name[:55],'hide_r',o.hide_render,'faces_in',n,'mats',[m.name[:22] for m in o.data.materials if m][:6],'mods',[m.type for m in o.modifiers])
    if o.name.startswith('Susan A. Cole Hall walls'):
        for f in o.data.polygons:
            c=mw@f.center
            if X0<c.x<X1 and Y0<c.y<Y1:
                vs=[mw@o.data.vertices[i].co for i in f.vertices]
                print(' F',f.index,'mi',f.material_index,'n',tuple(round(x,2) for x in f.normal),'v',[tuple(round(x,2) for x in v) for v in vs])
