# ws356 f356b (review fix of f356a, built from ws355c instead of f356a): soffit raised to the 4th-floor head line (f356a's soffit at 153.90 hung 0.32 m below the heads at 154.22),
# slab now runs from the wall face out, so the old LiDAR fascia (153.98-154.19, u 17.75-17.84) sits just under the new soffit.
# f356a header kept below for the evidence:
# ws356 f356a: CCIS E face first bay eave deepened to match Joe's photo 09 (deep dark-red soffit + fascia under red tile, curved brackets at the ends).
# Evidence (insp356b/c, evaluated): LiDAR eave ends at u 17.84 (0.6 m past the wall at u 17.2), fascia 153.98-154.19, no soffit.
# Photo 09 full-res crop (x2600-3600 y250-1000): soffit ~75 px and fascia ~30 px against a 2.70 m opening = ~350 px at ~31 deg up -> overhang ~1.1-1.4 m, fascia ~0.27 m.
# Built: closed slab u 17.80..18.55 (overhang 1.33 m from the wall), v 8.40..20.30, soffit 153.90, fascia front 153.90-154.24, tile top sloping to 154.42 at u 17.80.
# Two curved brackets at the ends (v 9.00, 19.95). UNVERIFIED: overhang, fascia height, v extent, bracket shape and count.
import bpy, bmesh, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
def wallu(v): return 17.20+(v-11.05)*(0.03/8.08)
me=bpy.data.meshes.new('WS356_CCIS_E_bay_deep_eave_PH09_UNVERIFIED')
for n in ('QF_CCIS_bracket_darkred_photo','Eave_tile_top_soffit_under'): me.materials.append(bpy.data.materials[n])
bm=bmesh.new(); uvl=bm.loops.layers.uv.verify(); faces=[]
ui,uo,v0,v1,zs,zf,zi=17.24,18.55,8.40,20.30,154.20,154.54,154.70
def box(sec,va,vb,mi_top=None):
    # sec: list of (u,z) closed polygon in the u-z plane, extruded from va to vb
    A=[bm.verts.new(P(u,va,z)) for u,z in sec]; B=[bm.verts.new(P(u,vb,z)) for u,z in sec]
    fs=[bm.faces.new(A),bm.faces.new(list(reversed(B)))]
    for i in range(len(sec)):
        j=(i+1)%len(sec); f=bm.faces.new([A[i],A[j],B[j],B[i]]); fs.append(f)
        if mi_top is not None and i==mi_top: f.material_index=1
    return fs
# slab section (u,z): inner-bottom, outer-bottom, outer-top, inner-top; edge 2 (outer-top -> inner-top) = tile top
A=[bm.verts.new(P(wallu(v0)+0.01,v0,zs)),bm.verts.new(P(uo,v0,zs)),bm.verts.new(P(uo,v0,zf)),bm.verts.new(P(wallu(v0)+0.01,v0,zi))]
B=[bm.verts.new(P(wallu(v1)+0.01,v1,zs)),bm.verts.new(P(uo,v1,zs)),bm.verts.new(P(uo,v1,zf)),bm.verts.new(P(wallu(v1)+0.01,v1,zi))]
fs=[bm.faces.new(A),bm.faces.new(list(reversed(B)))]
for i in range(4):
    j=(i+1)%4; f=bm.faces.new([A[i],A[j],B[j],B[i]]); fs.append(f)
    if i==2: f.material_index=1
faces+=fs
# brackets: curved quarter profile from the wall (u 17.20, z 153.20) to the soffit (u 18.30, z 153.90)
for vc in (9.00,19.95):
    # outline in u-z: wall top -> down the wall 0.70 m -> curved underside out to the soffit at u ~18.30 -> up into the slab
    w=wallu(vc)-0.02
    sec=[(w,zs+0.09),(w,zs-0.695)]+[(w+1.10*math.sin(k*math.pi/12), zs+0.005-0.70*math.cos(k*math.pi/12)**1.6) for k in range(1,7)]+[(w+1.10,zs+0.09)]
    faces+=box(sec,vc-0.11,vc+0.11)
for f in faces:
    for l in f.loops:
        c=l.vert.co; u,v=uvof(c); l[uvl].uv=((v+u)*0.5,c.z*0.5)
bmesh.ops.recalc_face_normals(bm,faces=faces)
bmesh.ops.triangulate(bm,faces=[f for f in faces if len(f.verts)>4])
bm.to_mesh(me); bm.free(); me.update()
ob=bpy.data.objects.new(me.name,me)
bpy.data.objects['QF_CCIS_stucco_skin_recessed_openings_photo'].users_collection[0].objects.link(ob)
bm=bmesh.new(); bm.from_mesh(me); nb=sum(1 for e in bm.edges if not e.is_manifold); bm.free()
print('F356B eave faces',len(me.polygons),'verts',len(me.vertices),'nonmanifold_edges',nb,'coll',ob.users_collection[0].name)
