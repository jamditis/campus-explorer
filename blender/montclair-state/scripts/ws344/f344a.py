# ws344 f344a: (1) Cole east block wall pebble drip strip (WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED) read pale and
#     smooth (ramp 0.30-0.58, plain noise). Material rebuilt as mixed river gravel: Voronoi cells (~2.5 cm stones) drive a
#     darker grey-brown ramp (mean ~0.24) and a bump, so it reads as loose stones. The strip still follows the grade (gravel on
#     a slope; UNVERIFIED, no photo at grade). (2) A thin dark steel edging along the bed side of the strip under the 2020
#     addition (s -3.9..3.1) so the strip has a crisp edge against the mulch. (3) Panel head sliver: inside the service panel
#     frame, top right, the TZ_Cole_north_addition wall face (f588, mat 5) sits 2 cm in front of the louvre backing just under
#     the head and showed as a brown sliver; a near-black backing strip is added in front of it, behind the slats.
import bpy, bmesh
from mathutils import Vector
TAG='F344A'; OB=bpy.data.objects
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
def SO(c): d=c.to_2d()-W0; return d.dot(tt), d.dot(Wn)
def P(s,o,z): q=W0+tt*s+Wn*o; return Vector((q.x,q.y,z))
# (1) gravel material
m=bpy.data.materials['WS330_Pebble_strip_grey_UNVERIFIED']; nt=m.node_tree; N=nt.nodes; L=nt.links
bs=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]
for n in list(N):
    if n.type in ('TEX_COORD','TEX_NOISE','VALTORGB'): N.remove(n)
tc=N.new('ShaderNodeTexCoord'); vo=N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=40.0; vo.inputs['Randomness'].default_value=0.9
L.new(tc.outputs['Object'],vo.inputs['Vector'])
cr=N.new('ShaderNodeValToRGB'); E=cr.color_ramp.elements
E[0].position=0.0; E[0].color=(0.12,0.115,0.105,1); E[1].position=1.0; E[1].color=(0.36,0.34,0.31,1)
e=E.new(0.5); e.color=(0.23,0.22,0.20,1)
L.new(vo.outputs['Color'],cr.inputs['Fac']); L.new(cr.outputs['Color'],bs.inputs['Base Color'])
mt=N.new('ShaderNodeMath'); mt.operation='SUBTRACT'; mt.inputs[0].default_value=1.0
L.new(vo.outputs['Distance'],mt.inputs[1])
bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=0.8; bp.inputs['Distance'].default_value=0.015
L.new(mt.outputs['Value'],bp.inputs['Height']); L.new(bp.outputs['Normal'],bs.inputs['Normal'])
bs.inputs['Roughness'].default_value=0.9
print(TAG,'gravel material rebuilt',flush=True)
# (2) steel edging on the bed side of the strip (top verts at o ~0.62, s -3.92..3.14)
pb=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']
tops={}
for v in pb.data.vertices:
    c=pb.matrix_world@v.co; s,o=SO(c)
    if -4.0<s<3.2 and 0.55<o<0.7:
        k=round(s,1); tops[k]=max(tops.get(k,-1e9),c.z)
ks=sorted(tops); print(TAG,'edge pts',[(k,round(tops[k],3)) for k in ks],flush=True)
ME=bpy.data.materials.get('WS344_Steel_edging_dark_UNVERIFIED')
if ME is None:
    ME=bpy.data.materials.new('WS344_Steel_edging_dark_UNVERIFIED'); ME.use_nodes=True
    b=ME.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(0.05,0.045,0.04,1); b.inputs['Roughness'].default_value=0.6; b.inputs['Metallic'].default_value=0.6
bm=bmesh.new(); prev=None
O0,O1=0.625,0.631
for k in ks:
    zt=tops[k]+0.025; zb=tops[k]-0.10
    q=[bm.verts.new(P(k,o,z)) for o in (O0,O1) for z in (zb,zt)]
    if prev:
        a,b=prev,q
        for f in ((a[0],b[0],b[1],a[1]),(a[2],a[3],b[3],b[2]),(a[1],b[1],b[3],a[3])): bm.faces.new(f)
    prev=q
mesh=bpy.data.meshes.new('WS344_Cole_east_block_pebble_strip_steel_edging_UNVERIFIED'); bm.to_mesh(mesh); bm.free()
mesh.materials.append(ME)
ob=bpy.data.objects.new('WS344_Cole_east_block_pebble_strip_steel_edging_UNVERIFIED',mesh)
for c in pb.users_collection: c.objects.link(ob)
print(TAG,'edging faces',len(mesh.polygons),flush=True)
# (3) panel head sliver
tz=OB['TZ_Cole_north_addition_UNVERIFIED']; f=tz.data.polygons[588]
vs=[tz.matrix_world@tz.data.vertices[i].co for i in f.vertices]
print(TAG,'TZ f588',[(round(SO(c)[0],2),round(SO(c)[1],3),round(c.z,3)) for c in vs],'mat',f.material_index,tz.data.materials[f.material_index].name,flush=True)
sp=OB['WS339_Cole_addition_E_service_panel_UNVERIFIED']; sme=sp.data
oz={}
for p in sme.polygons:
    c=sp.matrix_world@p.center; s,o=SO(c)
    oz.setdefault(p.material_index,[]).append((round(s,2),round(o,3),round(c.z,3)))
for k,v in oz.items(): print(TAG,'panel mat',k,'n',len(v),'o range',min(x[1] for x in v),max(x[1] for x in v),'s',min(x[0] for x in v),max(x[0] for x in v),'z',min(x[2] for x in v),max(x[2] for x in v),flush=True)
otz=max(SO(c)[1] for c in vs)
slat_o=min(x[1] for x in oz.get(1,[(0,9,0)]))
fr=oz.get(0,[]); 
o_back=otz+0.004
print(TAG,'otz',round(otz,3),'slat min o',slat_o,'backing strip o',round(o_back,3),flush=True)
if o_back < slat_o:
    inner=[x for x in oz[1]]; s0=min(x[0] for x in inner)-0.03; s1=max(x[0] for x in inner)+0.03
    ztop=max(x[2] for x in oz[1])
    bm=bmesh.new(); Mi=sp.matrix_world.inverted()
    q=[bm.verts.new(Mi@P(s,o_back,z)) for (s,z) in ((s0,ztop-0.30),(s1,ztop-0.30),(s1,135.09),(s0,135.09))]
    fc=bm.faces.new(q); fc.material_index=3
    if fc.normal.dot(Vector((Wn.x,Wn.y,0)))<0: fc.normal_flip()
    bm2=bmesh.new(); bm2.from_mesh(sme); 
    vm=[bm2.verts.new(v.co) for v in bm.verts]; f2=bm2.faces.new(vm); f2.material_index=3
    if (sp.matrix_world.to_3x3()@f2.normal).to_2d().dot(Wn)<0: f2.normal_flip()
    bm2.to_mesh(sme); bm2.free(); bm.free(); sme.update(); print(TAG,'backing strip added s',round(s0,2),round(s1,2),'z',round(ztop-0.30,3),135.09,flush=True)
else: print(TAG,'SKIP backing strip: would sit in front of the slats',flush=True)
