# ws362 f362a: CCIS E face first bay, roof detail from Joe's photo 09 (/tmp/ws356/p09_top.jpg, zoom /tmp/ws362/p09_roofzoom.png):
# revised in ws362 after test 0645: barrels split into lapped 0.36 m tiles (course steps), tone darkened to the main roof's; ws362a = first pass (f362a_pass1.py)
# (1) the left eave top was a flat slab with a tile tint; the photo shows barrel tiles running down to the fascia with rounded ends -> rows of barrel (cover) tiles
#     over the ws356 eave top, u 17.25 -> 18.58 (3 cm past the fascia), every 0.22 m along v 8.50-16.05, closed rounded ends at the fascia.
# (2) ridge cap tiles on the ws360 hip: half-round caps along both front hips and the ridge.
# (3) lightning-rod air terminals: the photo shows thin silver spikes standing at the snow-guard rail ends -> 4 rods (r 8 mm, 0.45 m over the tiles) on small base plates.
# New material WS362_CCIS_barrel_tile_terracotta (colour from photo 09 tiles, noise tone variation). UNVERIFIED: tile pitch 0.22 m, cap radius, rod height and count.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
ob=bpy.data.objects; M=bpy.data.materials
coll=ob['QF_CCIS_stucco_skin_recessed_openings_photo'].users_collection[0]
def tree(n):
    o=ob[n]; bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t=BVHTree.FromBMesh(bm); bm.free(); return t
TL=tree('WS356_CCIS_E_bay_deep_eave_PH09_UNVERIFIED'); TU=tree('WS360_CCIS_E_bay_tall_group_hip_cross_roof_PH09_UNVERIFIED')
def zat(t,u,v):
    h=t.ray_cast(P(u,v,170),Vector((0,0,-1))); assert h[0] is not None,(u,v); return h[0].z
# material
mt=M.get('WS362_CCIS_barrel_tile_terracotta') or M.new('WS362_CCIS_barrel_tile_terracotta'); mt.use_nodes=True
nt=mt.node_tree; nt.nodes.clear()
out=nt.nodes.new('ShaderNodeOutputMaterial'); bs=nt.nodes.new('ShaderNodeBsdfPrincipled'); tc=nt.nodes.new('ShaderNodeTexCoord')
nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=6.0; nz.inputs['Detail'].default_value=3.0
cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=0.35; cr.color_ramp.elements[0].color=(0.24,0.060,0.034,1); cr.color_ramp.elements[1].position=0.70; cr.color_ramp.elements[1].color=(0.36,0.095,0.050,1)
nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value=0.62; nt.links.new(bs.outputs['BSDF'],out.inputs['Surface'])
gal=M['Galvanized_Steel']
bm=bmesh.new(); TILE,STEEL=0,1
def tube_path(pts,r,up,seg=7,a0=-0.25,a1=math.pi+0.25,mat=TILE):
    rr=r if isinstance(r,(list,tuple)) else [r]*len(pts)
    # closed half-round (arc a0..a1 + chord) swept along a polyline pts with a fixed 'up' hint
    rings=[]
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); w=up-d*up.dot(d); w.normalize(); s=d.cross(w)
        r=rr[i]; rings.append([bm.verts.new(p+s*(r*math.cos(a0+(a1-a0)*k/seg))+w*(r*math.sin(a0+(a1-a0)*k/seg))) for k in range(seg+1)])
    n=seg+1; fs=[]
    for a,b in zip(rings,rings[1:]):
        for k in range(n): fs.append(bm.faces.new((a[k],a[(k+1)%n],b[(k+1)%n],b[k])))
    fs.append(bm.faces.new(rings[0][::-1])); fs.append(bm.faces.new(rings[-1]))
    for f in fs: f.material_index=mat
# (1) barrel rows on the left eave: surface z by ray cast, crest 5 cm over the slab (snow-guard lower tube bottom is 5.8 cm up)
import random
rnd=random.Random(362); nrow=0; ntile=0; v=8.50
UFR,UBK=18.58,17.26
while v<=16.051:
    # each row = overlapping barrel tiles 0.36 m long (0.03 m lap), each wider at its downslope end (0.057) than its top (0.050), so the course steps read
    u1=UFR; dj=rnd.uniform(-0.004,0.004)
    while u1>UBK+0.05:
        u0=max(UBK,u1-0.36); pts=[]; rs=[]
        for k in range(4):
            u=u1+(u0-u1)*k/3; z=zat(TL,min(u,18.54),v)+(-0.01 if u>18.54 else 0.0); pts.append(P(u,v,z-0.005+dj)); rs.append(0.057+(0.050-0.057)*k/3)
        tube_path(pts,rs,Z,seg=6,a0=0.0,a1=math.pi); ntile+=1; u1=u0+0.03
    nrow+=1; v+=0.22
# (2) ridge caps on the ws360 hip (geometry from f360a)
UF,UB,VA,VZ,E,PITCH=18.545,12.6,16.155,20.295,155.60,0.5
VC=(VA+VZ)/2; RZ=E+PITCH*(VZ-VA)/2; URF=UF-(VZ-VA)/2
nF=(U*PITCH+Z).normalized(); nA=(-V*PITCH+Z).normalized(); nZ=(V*PITCH+Z).normalized()
def line(a,b,n=8): return [a.lerp(b,i/n) for i in range(n+1)]
rF=P(URF,VC,RZ+0.015); rB=P(UB+0.3,VC,RZ+0.015)
for a,up in ((P(UF+0.03,VA-0.03,E+0.015),(nF+nA).normalized()),(P(UF+0.03,VZ+0.03,E+0.015),(nF+nZ).normalized())):
    tube_path(line(a,rF),0.085,up,seg=7)
tube_path(line(rF-U*0.05,rB),0.085,Z,seg=7)
# (3) air terminals at the rail ends (rail lines from f361a)
nrod=0
for t,u,vv in ((TU,18.25,(16.50,19.95)),(TL,18.05,(8.60,15.95))):
    for v in vv:
        z=zat(t,u,v); c=P(u,v,0)
        # base plate 8x8x1.5 cm, sunk 5 mm
        vs=[bm.verts.new(c+U*a+V*b+Z*zz) for zz in (z-0.005,z+0.015) for a,b in ((-0.04,-0.04),(0.04,-0.04),(0.04,0.04),(-0.04,0.04))]
        for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([vs[i] for i in q]).material_index=STEEL
        # rod: 8-sided, r 8 mm, to z+0.45 with a pointed tip
        n=8; ring=lambda zz,r: [bm.verts.new(c+U*(r*math.cos(2*math.pi*k/n))+V*(r*math.sin(2*math.pi*k/n))+Z*zz) for k in range(n)]
        a=ring(z+0.0,0.008); b=ring(z+0.42,0.008); tip=bm.verts.new(c+Z*(z+0.45))
        for k in range(n):
            bm.faces.new((a[k],a[(k+1)%n],b[(k+1)%n],b[k])).material_index=STEEL
            bm.faces.new((b[k],b[(k+1)%n],tip)).material_index=STEEL
        bm.faces.new(a[::-1]).material_index=STEEL; nrod+=1
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
nb=sum(1 for e in bm.edges if not e.is_manifold)
me=bpy.data.meshes.new('WS362_CCIS_E_bay_barrel_tiles_caps_rods_PH09_UNVERIFIED'); me.materials.append(mt); me.materials.append(gal)
bm.to_mesh(me); bm.free(); me.update()
o=bpy.data.objects.new(me.name,me); coll.objects.link(o)
print('F362A barrel rows',nrow,'tiles',ntile,'ridge caps 3 rods',nrod,'faces',len(me.polygons),'nonmanifold',nb)
assert nb==0
