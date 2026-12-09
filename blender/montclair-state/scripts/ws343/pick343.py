import bpy, math
from mathutils import Vector
from collections import Counter
F='/workspace/nj-scenes/montclair-state/montclair_state_ws343b.blend'
with bpy.data.libraries.load(F) as (a,b): b.objects=[n for n in a.objects if 'CAM' not in n and 'skirt' not in n.lower() and 'OSM' not in n]
keep=[]
for o in b.objects:
    if o is None or o.type!='MESH' or o.hide_render: continue
    tb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(p.x for p in tb)<-100 or min(p.x for p in tb)>-88 or max(p.y for p in tb)<-87 or min(p.y for p in tb)>-76 or min(p.z for p in tb)>136: continue
    if len(o.data.vertices)>600000: print('BIG',o.name); continue
    o.modifiers.clear(); bpy.context.scene.collection.objects.link(o); keep.append(o.name)
print('LINKED',len(keep))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
C=Vector((-92.93,-82.29,134.4)); T=Vector((-97.31,-81.26,133.7)); fov=2*math.atan(18/35); W,H=704,396
f=(T-C).normalized(); r=f.cross(Vector((0,0,1))).normalized(); u=r.cross(f)
th=math.tan(fov/2); cnt=Counter(); ex={}
for py_ in range(290,396,10):
    for px in range(200,704,25):
        x=(2*(px+0.5)/W-1)*th; y=(1-2*(py_+0.5)/H)*th*H/W
        d=(f+r*x+u*y).normalized()
        hit,loc,nrm,fi,ob,_=sc.ray_cast(dg,C,d)
        if hit:
            k=ob.name[:60]; cnt[k]+=1; ex.setdefault(k,[]).append((px,py_,tuple(round(c,2) for c in loc),tuple(round(c,2) for c in nrm)))
for k,n in cnt.most_common(): print('HIT',n,k,ex[k][:4])
