# ws346 f346b: Cole east block gravel strip (WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED): (1) the ws345 hard-edged
# 12 cm wet line rebuilt as three bands that fade outward: dark core to ~8.5 cm, mid band to ~12.5 cm, light band to ~16.5 cm
# from the wall face, each outer edge wavy (smooth function of position, so neighbouring quads meet), draped on the gravel
# (+4 mm); (2) the 130 cobbles (20-face icosahedra that read as smooth bumps) subdivided once and every vertex jittered,
# each squashed/stretched on its own axes; cobble material gets a fine bump and a wider tone range. UNVERIFIED (no photo at grade).
import bpy, bmesh, random, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F346B'; random.seed(3462); OB=bpy.data.objects
pb=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']; assert pb.matrix_world.is_identity; me=pb.data
g=bpy.data.materials['WS330_Pebble_strip_grey_UNVERIFIED']
def tone(name,k,rough):
    m=bpy.data.materials.get(name)
    if m is None:
        m=g.copy(); m.name=name
        for n in m.node_tree.nodes:
            if n.type=='VALTORGB':
                for e in n.color_ramp.elements: e.color=tuple(c*k for c in e.color[:3])+(1,)
            if n.type=='BSDF_PRINCIPLED': n.inputs['Roughness'].default_value=rough
    if m.name not in [x.name for x in me.materials if x]: me.materials.append(m)
    return m
mid=tone('WS346_Gravel_wet_line_fade_mid_UNVERIFIED',0.62,0.6); lt=tone('WS346_Gravel_wet_line_fade_light_UNVERIFIED',0.8,0.72)
MI={m.name:i for i,m in enumerate(me.materials)}; WI=MI['WS345_Gravel_wet_line_dark_UNVERIFIED']; CI=MI['WS345_Cobble_grey_UNVERIFIED']
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
gb=bmesh.new(); gb.from_mesh(me); dl=[f for f in gb.faces if f.material_index!=0]; bmesh.ops.delete(gb,geom=dl,context='FACES_ONLY')
GT=BVHTree.FromBMesh(gb); gb.free()
def drape(p):
    r=GT.ray_cast(Vector((p.x,p.y,p.z+0.3)),Vector((0,0,-1)),0.6)
    return Vector((p.x,p.y,(r[0].z if r[0] is not None else p.z-0.004)+0.004))
wet=[f for f in bm.faces if f.material_index==WI]
Q=[[l.vert.co.copy() for l in f.loops] for f in wet]
dv={v for f in wet for v in f.verts}
assert all(len(v.link_faces)==1 for v in dv)
bmesh.ops.delete(bm,geom=list(dv),context='VERTS')
def jit(p,amp,ph):
    return amp*(0.6*math.sin(p.x*7.3+p.y*3.1+ph)+0.4*math.sin(p.x*13.7-p.y*9.2+2*ph))
BANDS=[(0.085,0.010,WI),(0.125,0.016,MI[mid.name]),(0.165,0.024,MI[lt.name])]
nf=0
for q in Q:
    q0,q1,q2,q3=q
    d=(q3-q0); d.z=0; d.normalize()
    L=(q1-q0).length; n=max(2,int(round(L/0.1)))
    for k in range(n):
        s0,s1=k/n,(k+1)/n
        I0=q0+(q1-q0)*s0; I1=q0+(q1-q0)*s1
        prev=(0.0,0.0)
        for bi,(b,amp,mi) in enumerate(BANDS):
            o0=b+jit(I0,amp,bi); o1=b+jit(I1,amp,bi)
            pts=[I0+d*prev[0],I1+d*prev[1],I1+d*o1,I0+d*o0]
            vv=[bm.verts.new(drape(p)) for p in pts]
            f=bm.faces.new(vv); f.material_index=mi; f.normal_update()
            if f.normal.z<0: f.normal_flip()
            nf+=1; prev=(o0,o1)
print(TAG,'old wet quads',len(Q),'new wet faces',nf,flush=True)
bm.faces.ensure_lookup_table()
cf=[f for f in bm.faces if f.material_index==CI]; seen=set(); isl=[]
for f in cf:
    if f.index in seen: continue
    st=[f]; grp=[]; seen.add(f.index)
    while st:
        x=st.pop(); grp.append(x)
        for e in x.edges:
            for h in e.link_faces:
                if h.index not in seen and h.material_index==CI: seen.add(h.index); st.append(h)
    isl.append(grp)
print(TAG,'cobbles',len(isl),'faces each',sorted(set(len(g) for g in isl)),flush=True)
for grp in isl:
    es=list({e for f in grp for e in f.edges})
    res=bmesh.ops.subdivide_edges(bm,edges=es,cuts=1,use_grid_fill=True)
    fs=set(grp)|{f for f in res['geom'] if isinstance(f,bmesh.types.BMFace)}
    vs={v for f in fs for v in f.verts}
    c=sum((v.co for v in vs),Vector())/len(vs); r=max((v.co-c).length for v in vs)
    ax=(random.uniform(0.75,1.25),random.uniform(0.7,1.2),random.uniform(0.75,1.1)); top=max(v.co.z for v in vs)
    for v in vs:
        dvec=v.co-c; j=random.uniform(0.82,1.12)
        dvec=Vector((dvec.x*ax[0],dvec.y*ax[1],dvec.z*ax[2]))*j
        v.co=c+dvec
    for f in fs: f.smooth=False
bm.to_mesh(me); bm.free(); me.update()
cob=bpy.data.materials['WS345_Cobble_grey_UNVERIFIED']; nt=cob.node_tree
if 'F346B_bump' not in nt.nodes:
    b=nt.nodes['Principled BSDF']; tc=[n for n in nt.nodes if n.type=='TEX_COORD'][0]
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.name='F346B_noise'; nz.inputs['Scale'].default_value=140.0; nz.inputs['Detail'].default_value=6.0
    bp=nt.nodes.new('ShaderNodeBump'); bp.name='F346B_bump'; bp.inputs['Strength'].default_value=0.5; bp.inputs['Distance'].default_value=0.004
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    cr=[n for n in nt.nodes if n.type=='VALTORGB'][0]; E=cr.color_ramp.elements; E[0].color=(0.085,0.08,0.072,1); E[1].color=(0.36,0.34,0.30,1)
    b.inputs['Roughness'].default_value=0.88
print(TAG,'strip faces',len(me.polygons),'mats',[m.name for m in me.materials],flush=True)
