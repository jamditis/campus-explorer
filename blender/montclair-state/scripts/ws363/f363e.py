# ws363 f363e (MAIN ws363e): CCIS E face first bay roof polish from Joe's photo 09 (/tmp/ws362/p09_roofzoom.png)
# (1) air terminals read dark grey (shared Galvanized_Steel, rough 0.5) -> own bright polished material on the WS362 object only (photo: silver spikes)
# (2) the CCIS LiDAR roof's slope ring behind the bay rendered a grey saw-tooth below the ridge; the bay's ring faces get a tile-only copy of the roof
#     material (see block below). Trials f363a-d (tile drape over the break; roofc colour override) were dropped, see RUNBOOK.
# (3) half-round cap along the level ridge break line (u 11.11, v 8.6-21.4; height = local LiDAR max + 2 cm, smoothed; the 'Zd' grid is only used for that)
# (4) one more air terminal at v 13.6, the south end of the level ridge, where photo 09 shows a spike at the left hip's apex
# UNVERIFIED: ring face selection, cap radius and line, apex rod position/height.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
ob=bpy.data.objects; M=bpy.data.materials
w=ob['WS362_CCIS_E_bay_barrel_tiles_caps_rods_PH09_UNVERIFIED']
sv=M.get('WS363_air_terminal_silver') or M.new('WS363_air_terminal_silver'); sv.use_nodes=True
b=sv.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(0.86,0.87,0.88,1); b.inputs['Metallic'].default_value=1.0; b.inputs['Roughness'].default_value=0.2
assert w.data.materials[1].name=='Galvanized_Steel'; w.data.materials[1]=sv
coll=w.users_collection[0]
ro=ob['Center for Computing and Information Science roof (LiDAR)']
bm0=bmesh.new(); bm0.from_mesh(ro.data); bm0.transform(ro.matrix_world); T=BVHTree.FromBMesh(bm0); bm0.free()
def zl(u,v):
    h=T.ray_cast(P(u,v,170),Vector((0,0,-1))); return h[0].z if h[0] is not None else None
# drape rows: v 8.0-21.4 every 0.1 m; top edge ut(v) = 11.05 (straight ridge-break line) for v >= 13.6, then a 45-degree hip in plan down to the south (left) end
V0,V1,DV,DU,NU=8.6,21.4,0.1,0.1,22
VA=13.6
def ut(v): return 11.05  # ws363d: constant (the ws363c 45-degree hip guess was wrong: the LiDAR ridge runs along u ~11 and descends south of v 13.6)
def dp(v): return min(2.2,17.55-ut(v))/NU
nv=round((V1-V0)/DV)
raw=[[zl(ut(V0+j*DV)+i*dp(V0+j*DV),V0+j*DV) for i in range(NU+1)] for j in range(nv+1)]
miss=sum(1 for r in raw for z in r if z is None)
for r in raw:
    for i in range(len(r)):
        if r[i] is None: r[i]=r[i-1]
print('F363A misses filled from the uphill sample',miss); assert raw[0][0] is not None and miss<40
def zmax(i,j,R=3):
    return max(raw[jj][ii] for jj in range(max(0,j-R),min(nv,j+R)+1) for ii in range(max(0,i-R),min(NU,i+R)+1))
Zd=[[zmax(i,j)+0.02 for i in range(NU+1)] for j in range(nv+1)]
for j in range(nv+1):
    for i in range(1,NU+1): Zd[j][i]=min(Zd[j][i],Zd[j][i-1])
bm=bmesh.new(); TILE,STEEL=0,1
# ring material: the ws363c/d roofc override changed nothing, so the grey saw-tooth is not ortho colour. Faces of the CCIS LiDAR roof on the bay's
# slope ring (centroid u >= 11.3, v 8.5-21.6, z > 153.9, nz 0.6-0.985) get WS363_CCIS_roof_tile_ring = copy of Roof_tile_or_membrane whose base
# colour is taken from the tile image path only (node 'Mix'), so the membrane/stripe branches cannot show there. Old indices kept in face attr ws363_mi_prev.
me0=ro.data; mw=ro.matrix_world
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
src=M['Roof_tile_or_membrane']; ring=M.get('WS363_CCIS_roof_tile_ring')
if ring is None:
    ring=src.copy(); ring.name='WS363_CCIS_roof_tile_ring'
    nt=ring.node_tree; nt.links.new(nt.nodes['Mix'].outputs['Result'],nt.nodes['AZ_roof_tone_mul'].inputs['A'])
    nt.links.new(nt.nodes['Mix'].outputs['Result'],nt.nodes['AZ_roof_bw'].inputs['Color'])
if ring.name not in [m.name for m in me0.materials if m]: me0.materials.append(ring)
ri=[m.name if m else None for m in me0.materials].index(ring.name); si=[m.name if m else None for m in me0.materials].index('Roof_tile_or_membrane')
if 'ws363_mi_prev' not in me0.attributes: me0.attributes.new('ws363_mi_prev','INT','FACE')
pa=me0.attributes['ws363_mi_prev']; nset=0
for f in me0.polygons:
    pa.data[f.index].value=f.material_index
    u,v,z=uvz(mw@f.center); nz=(mw.to_3x3()@f.normal).normalized().z
    if f.material_index==si and 8.5<=v<=21.6 and u>=11.3 and z>153.9 and 0.6<nz<0.985: f.material_index=ri; nset+=1
me0.update()
print('F363C ring faces set',nset,'slot',ri)
def tube(pts,r,seg=8,mat=TILE):
    rings=[]
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); wv=Z-d*Z.dot(d); wv.normalize(); s=d.cross(wv)
        rings.append([bm.verts.new(p+s*(r*math.cos(math.pi*k/seg))+wv*(r*math.sin(math.pi*k/seg))) for k in range(seg+1)])
    n=seg+1
    for a,c in zip(rings,rings[1:]):
        for k in range(n): bm.faces.new((a[k],a[(k+1)%n],c[(k+1)%n],c[k])).material_index=mat
    bm.faces.new(rings[0][::-1]).material_index=mat; bm.faces.new(rings[-1]).material_index=mat
# cap along the top edge, smoothed along v (never below the drape edge), sunk 3 cm; split at the hip apex so each run is straight in plan
capz=[Zd[j][0] for j in range(nv+1)]
sm=[sum(capz[max(0,j-4):j+5])/len(capz[max(0,j-4):j+5]) for j in range(nv+1)]
sm=[max(a,b_) for a,b_ in zip(sm,capz)]
ja=round((VA-V0)/DV)
tube([P(ut(V0+j*DV)+0.06,V0+j*DV,sm[j]-0.03) for j in range(0,ja+1)],0.11)
tube([P(ut(V0+j*DV)+0.06,V0+j*DV,sm[j]-0.03) for j in range(ja,nv+1)],0.11)
# apex air terminal at the hip apex (south end of the ridge line), photo 09
zc=sm[ja]+0.08-0.03; c=P(ut(VA)+0.06,VA,0)
n=8; ring=lambda zz,r: [bm.verts.new(c+U*(r*math.cos(2*math.pi*k/n))+V*(r*math.sin(2*math.pi*k/n))+Z*zz) for k in range(n)]
a=ring(zc-0.05,0.03); a2=ring(zc+0.04,0.03); r0=ring(zc+0.04,0.009); r1=ring(zc+0.62,0.009); tip=bm.verts.new(c+Z*(zc+0.66))
for k in range(n):
    k1=(k+1)%n
    bm.faces.new((a[k],a[k1],a2[k1],a2[k])).material_index=STEEL
    bm.faces.new((a2[k],a2[k1],r0[k1],r0[k])).material_index=STEEL
    bm.faces.new((r0[k],r0[k1],r1[k1],r1[k])).material_index=STEEL
    bm.faces.new((r1[k],r1[k1],tip)).material_index=STEEL
bm.faces.new(a[::-1]).material_index=STEEL
nu=NU
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
nb=sum(1 for e in bm.edges if not e.is_manifold)
me=bpy.data.meshes.new('WS363_CCIS_ridge_break_cap_apex_rod_PH09_UNVERIFIED'); me.materials.append(M['WS362_CCIS_barrel_tile_terracotta']); me.materials.append(sv)
bm.to_mesh(me); bm.free(); me.update()
o=bpy.data.objects.new(me.name,me); coll.objects.link(o)
print('F363A grid',nu,nv,'drape z %.2f..%.2f'%(min(min(r) for r in Zd),max(max(r) for r in Zd)),'cap z %.2f..%.2f'%(min(sm),max(sm)),'faces',len(me.polygons),'open edges',nb,'name',o.name, len(o.name))
for j in range(0,nv+1,16): print('F363A row v %.1f'%(V0+j*DV),' '.join('%.2f'%Zd[j][i] for i in range(0,nu+1,3)),'| lidar',' '.join('%.2f'%raw[j][i] for i in range(0,nu+1,3)))
