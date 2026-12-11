# ws361 f361a: CCIS E face first bay, snow-guard rails from Joe's photo 09 (/tmp/ws356/p09_eave_full.jpg, arch 2.70 m = ~325 px, ~120 px/m):
# dark-red rails with posts sit a little up the tile slope behind both fascias: one across the upper (tall group) eave, one along the left eave.
# Built: WS361_CCIS_E_bay_snow_guard_rails_PH09_UNVERIFIED: square posts (2 cm) every ~0.5 m, two 6-sided tubes (2.4 cm) at 0.07 and 0.16 m above the tiles,
# upper rail on the ws360 hip front plane at u 18.25 (0.30 m behind its eave) v 16.50-19.95, left rail on the ws356 eave top at u 18.05 (0.50 m behind the fascia) v 8.60-15.95.
# Post feet sink 1 cm into the surface (found by ray cast on the eave/roof objects), so nothing floats. UNVERIFIED: post spacing, heights, rail offsets.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
ob=bpy.data.objects; M=bpy.data.materials
def tree(n):
    o=ob[n]; bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t=BVHTree.FromBMesh(bm); bm.free(); return t
TL=tree('WS356_CCIS_E_bay_deep_eave_PH09_UNVERIFIED'); TU=tree('WS360_CCIS_E_bay_tall_group_hip_cross_roof_PH09_UNVERIFIED')
def zat(t,u,v):
    h=t.ray_cast(P(u,v,170),Vector((0,0,-1))); assert h[0] is not None,(u,v); return h[0].z
me=bpy.data.meshes.new('WS361_CCIS_E_bay_snow_guard_rails_PH09_UNVERIFIED'); me.materials.append(M['QF_CCIS_bracket_darkred_photo'])
bm=bmesh.new()
def box(c,hx,hy,z0,z1):
    vs=[bm.verts.new(c+U*a+V*b+Z*z) for z in (z0,z1) for a,b in ((-hx,-hy),(hx,-hy),(hx,hy),(-hx,hy))]
    for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([vs[i] for i in q])
def tube(u,v0,v1,z,r=0.012,n=6):
    ring=lambda v: [bm.verts.new(P(u,v,z)+U*(r*math.cos(2*math.pi*k/n))+Z*(r*math.sin(2*math.pi*k/n))) for k in range(n)]
    a,b=ring(v0),ring(v1)
    for k in range(n): bm.faces.new((a[k],a[(k+1)%n],b[(k+1)%n],b[k]))
    bm.faces.new(a[::-1]); bm.faces.new(b)
rep=[]
for name,t,u,v0,v1 in (('upper',TU,18.25,16.50,19.95),('left',TL,18.05,8.60,15.95)):
    n=max(2,round((v1-v0)/0.5)); zs=[]
    for i in range(n+1):
        v=v0+(v1-v0)*i/n; z=zat(t,u,v); zs.append(z)
        box(P(u,v,0),0.01,0.01,z-0.01,z+0.17)
    zr=max(zs); assert max(zs)-min(zs)<0.03,(name,zs)
    tube(u,v0-0.03,v1+0.03,zr+0.07); tube(u,v0-0.03,v1+0.03,zr+0.16)
    rep.append('%s u %.2f v %.2f-%.2f posts %d surface z %.3f-%.3f'%(name,u,v0,v1,n+1,min(zs),max(zs)))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
nb=sum(1 for e in bm.edges if not e.is_manifold); bm.to_mesh(me); bm.free(); me.update()
o=bpy.data.objects.new(me.name,me); ob['QF_CCIS_stucco_skin_recessed_openings_photo'].users_collection[0].objects.link(o)
print('F361A rails',' ; '.join(rep),'faces',len(me.polygons),'nonmanifold',nb)
assert nb==0
