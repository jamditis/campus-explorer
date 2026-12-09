# ws339 f339a (merge208 CHAIN): (1) Cole east block set-back planted in tight parallel rows of low dark-green plants + mulch edge strip
# with 11 small round shrubs and one black lamp post along the paver walk (ws335 RESEARCH, MSU drone 2020-10-30; species/heights UNVERIFIED);
# (2) 2020 addition east face: plinth ~1 m grey cast stone, south bay filled with stucco (3 windows, not 4), extra slim mullions,
# framed dark service door/louvre panel at grade (size/type UNVERIFIED).
import bpy, bmesh, math, random, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F339B'; OB=bpy.data.objects; random.seed(339)
bed=OB['WS330_Cole_north_bed_east_recess_UNVERIFIED']; coll=bed.users_collection[0]; MULCH=bed.data.materials[0]
def bvh_of(o):
    M=o.matrix_world; return BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
BT=bvh_of(OB['Terrain_LiDAR_DTM_1m']); BB=bvh_of(bed)
def ray(t,x,y):
    h=t.ray_cast(Vector((x,y,250)),Vector((0,0,-1))); return h[0].z if h[0] else None
def gz(x,y):
    a=ray(BT,x,y); b=ray(BB,x,y); v=[z for z in (a,b) if z is not None]; return max(v) if v else None
def mat(name,col,rough=0.8,metal=0.0,noise=None):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if noise and not any(n.type=='TEX_NOISE' for n in nt.nodes):
        tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=noise[0]; nz.inputs['Detail'].default_value=3.0
        cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(*noise[1],1); cr.color_ramp.elements[1].color=(*noise[2],1)
        nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],b.inputs['Base Color'])
    return m
M_PLANT=mat('WS339_Court_low_plants_dark_green_UNVERIFIED',(0.04,0.10,0.04),0.85,0,(7.0,(0.025,0.07,0.03),(0.07,0.15,0.055)))
M_SHRUB=mat('WS339_Round_shrub_dark_green_UNVERIFIED',(0.05,0.11,0.045),0.85,0,(5.0,(0.03,0.08,0.035),(0.08,0.17,0.06)))
M_PLINTH=mat('WS339_Plinth_grey_cast_stone_UNVERIFIED',(0.50,0.49,0.46),0.85,0,(12.0,(0.42,0.41,0.38),(0.58,0.57,0.53)))
M_BRONZE=mat('WS339_Frame_dark_bronze_UNVERIFIED',(0.035,0.03,0.028),0.45,0.6)
M_LOUVRE=mat('WS339_Louvre_charcoal_UNVERIFIED',(0.06,0.06,0.065),0.55,0.3)
M_CONC=mat('WS339_Threshold_concrete_UNVERIFIED',(0.52,0.51,0.49),0.9)
M_BLACK=mat('WS339_Lamp_black_UNVERIFIED',(0.02,0.02,0.02),0.4,0.5)
M_OPAL=mat('WS339_Lamp_globe_opal_UNVERIFIED',(0.9,0.9,0.85),0.25,0)
M_STUCCO=bpy.data.materials['TW_Cole_stucco_cream_UNVERIFIED']
M_MULL=[m for m in bpy.data.materials if m.name.startswith('TZ_Cole_add_mullion')][0]
# UV fit of the recess bed (mulch texture scale)
import numpy as np
uvfit=None
if bed.data.uv_layers:
    me=bed.data; uvl=me.uv_layers.active.data; X=[];U=[]
    for p in me.polygons:
        for li in p.loop_indices:
            c=bed.matrix_world@me.vertices[me.loops[li].vertex_index].co; X.append((c.x,c.y,1.0)); U.append(tuple(uvl[li].uv))
    uvfit=np.linalg.lstsq(np.array(X),np.array(U),rcond=None)[0]
def mkobj(name,bm,mats,src,smooth=False):
    if name in OB: OB.remove(OB[name],do_unlink=True)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    ob=OB.new(name,me); coll.objects.link(ob); ob['source']=src; return ob
def ico(bm,c,rx,ry,rz,mi=0,rot=0.0):
    r=bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1.0)
    vs=r['verts']; ca,sa=math.cos(rot),math.sin(rot)
    for v in vs:
        x,y,z=v.co.x*rx,v.co.y*ry,v.co.z*rz
        v.co=Vector((c[0]+x*ca-y*sa,c[1]+x*sa+y*ca,c[2]+z))
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index=mi
# ---------- (1a) court rows ----------
Q=Vector((-98.95,-87.4)); d=Vector((0.9733,-0.2303)); nr=Vector((0.2303,0.9733))
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
def inbed(p): return ray(BB,p.x,p.y) is not None
bm=bmesh.new(); n=0; rows=0
v=0.9
while v<17:
    row=0; u=0.15
    while u<12.5:
        p=Q+d*u+nr*v
        ok=p.x<-87.3 and inbed(p) and all(inbed(p+d*a+nr*b) for a,b in ((.7,0),(-.7,0),(0,.7),(0,-.7)))
        if ok:
            sd=(p-W0).dot(Wn)
            if p.y>-83.3 and sd<0.85: ok=False
            if p.y<=-83.3 and p.x<-97.6: ok=False
        if ok:
            q=p+d*random.uniform(-.04,.04)+nr*random.uniform(-.03,.03); z=gz(q.x,q.y)
            if z is not None:
                s=random.uniform(0.8,1.15); ico(bm,(q.x,q.y,z+0.05),0.20*s,0.20*s,0.22*s,0,random.uniform(0,6.28)); n+=1; row+=1
        u+=0.36
    if row: rows+=1
    v+=0.42
ob=mkobj('WS339_Cole_court_low_plants_rows_UNVERIFIED',bm,[M_PLANT],'ws339 f339a: tight parallel rows of low dark-green plants in the Cole east-block set-back (ws335 RESEARCH A; species/height UNVERIFIED)',True)
print(TAG,'court plants',n,'rows',rows,flush=True); assert n>400
