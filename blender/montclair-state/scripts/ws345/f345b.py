# ws345 f345b: Cole east block gravel strip (WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED): (1) a darker wet line,
# ~9 cm wide, from the wall face outward on every gravel quad (wall found by a horizontal ray from the quad centre), 4 mm above the gravel, darker and glossier copy of the gravel material; (2) ~130 larger cobbles (4-8 cm,
# flattened, half sunk) scattered on the gravel. Both joined into the strip object (new materials). UNVERIFIED (no photo
# at grade).
import bpy, bmesh, random, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F345B'; random.seed(3452); OB=bpy.data.objects
pb=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']; assert pb.matrix_world.is_identity
dg=bpy.context.evaluated_depsgraph_get()
trees=[]
for n in ['WS339_Cole_addition_E_service_panel_UNVERIFIED','Susan A. Cole Hall walls','TZ_Cole_north_addition_UNVERIFIED','WS339_Cole_addition_E_plinth_UNVERIFIED',[x.name for x in OB if x.name.startswith('Cole Hall 2020 north addition')][0]]:
    ob=OB[n]
    print(TAG,'tree',n[:40],'hide_render',ob.hide_render,flush=True)
    if ob.hide_render: continue
    bmw=bmesh.new(); bmw.from_mesh(ob.data); bmw.transform(ob.matrix_world); trees.append(BVHTree.FromBMesh(bmw)); bmw.free()
def wd(p):
    best=1e9
    for t in trees:
        r=t.find_nearest(p)
        if r[0] is not None: best=min(best,(r[0].xy-p.xy).length)
    return best
g=bpy.data.materials['WS330_Pebble_strip_grey_UNVERIFIED']
wet=bpy.data.materials.get('WS345_Gravel_wet_line_dark_UNVERIFIED') or g.copy(); wet.name='WS345_Gravel_wet_line_dark_UNVERIFIED'
for n in wet.node_tree.nodes:
    if n.type=='VALTORGB':
        for e in n.color_ramp.elements: e.color=tuple(c*0.45 for c in e.color[:3])+(1,)
    if n.type=='BSDF_PRINCIPLED': n.inputs['Roughness'].default_value=0.45
cob=bpy.data.materials.get('WS345_Cobble_grey_UNVERIFIED')
if cob is None:
    cob=bpy.data.materials.new('WS345_Cobble_grey_UNVERIFIED'); cob.use_nodes=True; nt=cob.node_tree
    b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=0.8
    tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=18.0
    cr=nt.nodes.new('ShaderNodeValToRGB'); E=cr.color_ramp.elements; E[0].color=(0.12,0.115,0.105,1); E[1].color=(0.30,0.285,0.26,1)
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],b.inputs['Base Color'])
me=pb.data
for m in (wet,cob):
    if m.name not in [x.name for x in me.materials if x]: me.materials.append(m)
MI={m.name:i for i,m in enumerate(me.materials)}
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
gf=[f for f in bm.faces if f.material_index==0 and len(f.verts)==4 and f.normal.z>0.7]
print(TAG,'gravel top quads',len(gf),flush=True)
W=0.12; nw=0; fa=[]
def hit(o,d):
    best=None
    for t in trees:
        r=t.ray_cast(o,d,1.0)
        if r[0] is not None and (best is None or r[3]<best): best=r[3]
    return best
for f in gf:
    L=f.loops; v=[l.vert.co.copy() for l in L]
    e01=(v[0]-v[1]).length+(v[2]-v[3]).length; e12=(v[1]-v[2]).length+(v[3]-v[0]).length
    if e01>=e12: A=(v[0],v[1]); B=(v[3],v[2])
    else: A=(v[1],v[2]); B=(v[0],v[3])
    mA=(A[0]+A[1])/2; mB=(B[0]+B[1])/2; mid=(mA+mB)/2
    width=(mA-mB).length
    dA=(mA-mB).copy(); dA.z=0; dA.normalize()
    def hz(E0,E1):
        d=(E1-E0).copy(); d.z=0; d.normalize()
        return hit(E0+Vector((0,0,0.03)),d)
    hB=hz(mB,mA); hA=hz(mA,mB)
    okB=hB is not None and hB<width+0.3; okA=hA is not None and hA<width+0.3
    if okA and (not okB or hA>hB): A,B=B,A; mA,mB=mB,mA; hB=hA; okB=okA
    fa.append((f,f.calc_area()))
    if width<0.2 or not okB: continue
    t0=max(0.0,1.0-hB/width)
    f0=t0; f1=min(0.7,f0+W/width)
    q=[A[0]+(B[0]-A[0])*f0,A[1]+(B[1]-A[1])*f0,A[1]+(B[1]-A[1])*f1,A[0]+(B[0]-A[0])*f1]
    nv=[bm.verts.new(p+Vector((0,0,0.004))) for p in q]
    try:
        nf=bm.faces.new(nv); nf.material_index=MI[wet.name]; nw+=1
        nf.normal_update()
        if nf.normal.z<0: nf.normal_flip()
    except ValueError: pass
    if nw<4 or nw%15==0: print(TAG,'wet sample width',round(width,3),'f0',round(f0,3),'f1',round(f1,3),flush=True)
print(TAG,'wet line quads',nw,flush=True)
ico=bmesh.new(); bmesh.ops.create_icosphere(ico,subdivisions=1,radius=1.0)
IV=[v.co.copy() for v in ico.verts]; IF=[[v.index for v in f.verts] for f in ico.faces]; ico.free()
tot=sum(a for f,a in fa); nc=0
for k in range(130):
    x=random.uniform(0,tot)
    for f,a in fa:
        x-=a
        if x<=0: break
    v=[l.vert.co for l in f.loops]; u1,u2=random.random(),random.random()
    if u1+u2>1: u1,u2=1-u1,1-u2
    p=v[0]+(v[1]-v[0])*u1+(v[3]-v[0])*u2 if random.random()<0.5 else v[2]+(v[1]-v[2])*u1+(v[3]-v[2])*u2
    r=random.uniform(0.04,0.08); sx=random.uniform(0.8,1.3); rot=random.uniform(0,math.pi)
    ca,sa=math.cos(rot),math.sin(rot); nv=[]
    for q in IV:
        j=1+random.uniform(-0.15,0.15); x_,y_=q.x*r*sx*j,q.y*r*j
        nv.append(bm.verts.new(Vector((p.x+x_*ca-y_*sa,p.y+x_*sa+y_*ca,p.z+q.z*r*0.5*j-r*0.25))))
    for fi in IF:
        nf=bm.faces.new([nv[i] for i in fi]); nf.material_index=MI[cob.name]; nf.smooth=False
    nc+=1
bm.to_mesh(me); bm.free(); me.update()
print(TAG,'cobbles',nc,'strip faces',len(me.polygons),'mats',[m.name for m in me.materials],flush=True)
