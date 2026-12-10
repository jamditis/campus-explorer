# ws355 f355b: photo 09 shows a large arch moulding over the third-floor pair (apex just under the fourth-floor sill band).
# Add a semicircular cream trim band (centre v 12.40, spring 149.68, radius 1.38-1.48, 4 cm proud of the wall) to the WS355 object.
# UNVERIFIED: band width and projection.
import bpy, bmesh, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
def wallu(v): return 17.20+(v-11.05)*(0.03/8.08)
ob=bpy.data.objects['WS355_CCIS_E_bay_arched_window_heads_PH09_UNVERIFIED']; me=ob.data
mat=bpy.data.materials['QE_CCIS_trim_cream_UNVERIFIED']; me.materials.append(mat); mi=len(me.materials)-1
bm=bmesh.new(); bm.from_mesh(me); uvl=bm.loops.layers.uv.verify()
vc,zc,r0,r1,N=12.40,149.68,1.38,1.48,32
outer=[(vc-r1*math.cos(math.pi*k/N),zc+r1*math.sin(math.pi*k/N)) for k in range(N+1)]
inner=[(vc-r0*math.cos(math.pi*k/N),zc+r0*math.sin(math.pi*k/N)) for k in range(N+1)]
poly=outer+list(reversed(inner)); ub=wallu(vc)-0.01; uf=wallu(vc)+0.04
B=[bm.verts.new(P(ub,v,z)) for v,z in poly]; F=[bm.verts.new(P(uf,v,z)) for v,z in poly]
new=[bm.faces.new(F),bm.faces.new(list(reversed(B)))]
for i in range(len(poly)):
    j=(i+1)%len(poly); new.append(bm.faces.new([B[i],B[j],F[j],F[i]]))
for f in new:
    f.material_index=mi
    for l in f.loops:
        c=l.vert.co; u,v=uvof(c); l[uvl].uv=((v+u)*0.5,c.z*0.5)
bmesh.ops.recalc_face_normals(bm,faces=new)
tri=bmesh.ops.triangulate(bm,faces=[f for f in new if len(f.verts)>4])
bm.to_mesh(me); bm.free(); me.update()
bm=bmesh.new(); bm.from_mesh(me); nb=sum(1 for e in bm.edges if not e.is_manifold); bm.free()
print('F355B moulding added faces',len(me.polygons),'mats',[m.name for m in me.materials],'nonmanifold_edges',nb)
