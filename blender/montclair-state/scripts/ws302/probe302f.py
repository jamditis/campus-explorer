# ws302 probe F (#342): after f302b, rays from the #342 camera through a small fan around the view centre, 80 m long, in
# ws302b's Kasser objects: first hit per ray, and rays that leave the building without a hit (daylight sliver in the WIP).
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
F='/workspace/nj-scenes/montclair-state/montclair_state_ws302b.blend'
with bpy.data.libraries.load(F) as (a,b): b.objects=[n for n in a.objects if n.startswith('Alexander Kasser Theater')]
vs=[];fs=[];own=[]
for o in b.objects:
    bpy.context.scene.collection.objects.link(o)
    if o.type!='MESH': continue
    base=len(vs); vs+= [o.matrix_world@v.co for v in o.data.vertices]
    for p in o.data.polygons: fs.append(tuple(base+i for i in p.vertices)); own.append((o.name[:30],p.index))
bv=BVHTree.FromPolygons(vs,fs)
A=Vector((-195.277,-31.444,138.110)); B=Vector((-220.998,-25.067,134.000)); d0=(B-A).normalized()
side=d0.cross(Vector((0,0,1))).normalized(); up=side.cross(d0).normalized()
esc=[]
for i in range(-30,31,2):
    for j in range(-12,13,2):
        d=(d0+side*math.tan(math.radians(i*0.5))+up*math.tan(math.radians(j*0.5))).normalized()
        h=bv.ray_cast(A,d,80)
        if not h[0]: esc.append((i*0.5,j*0.5))
        elif i==0 and j==0: print('P302F centre hit',[round(c,2) for c in h[0]],own[h[2]])
print('P302F escaped rays (deg side, deg up)',len(esc),esc[:40])
