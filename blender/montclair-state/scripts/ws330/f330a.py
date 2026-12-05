# ws330 f330a (merge208 CHAIN, base meshes): Cole Hall beds (#245 follow-up, ofj-ce254's two open items).
# 1. WS293_Cole_north_bed_east_UNVERIFIED -> WS330_Cole_north_bed_east_recess_UNVERIFIED: same band (0.6..6.6 m out of the
#    facade line y=-0.2335x-100.72, 6 cm over the tiles' lawn, 10 cm edge face) but one mesh that also fills the east block's
#    set-back (x ~-98..-85, back wall 9.5 m behind the facade line) to 0.6 m from its walls, where a lawn strip showed; its W
#    end now stops 0.6 m short of the 2020 addition's E face instead of running ~3 m inside it.
# 2. WS330_Cole_walk_bed_N/S_under_shrubs_UNVERIFIED: strip beds 0.25..2.05 m out of both edges of the walk east of the round
#    plaza (WS11 bridge walk), under the WS13 shrub rows that stood on bare lawn since ws293.
# Meshes from scripts/ws330/beds330.json (beds330.mjs, published t_-1_-1 + context lawn). Outlines UNVERIFIED (photos: Joe's
# 2026-11-09 aerial A shows mulch strips with shrubs along the walks; the recess bed is inferred).
# Lawn grass points (cx_grass_points, Lawn_grass_instanced) inside the new beds are removed so blades don't poke through.
import bpy, bmesh, json, os
from mathutils import Vector
TAG='F330A'; OB=bpy.data.objects
old=OB['WS293_Cole_north_bed_east_UNVERIFIED']; coll=old.users_collection[0]; mat=old.data.materials[0]
# the old bed's UV mapping (fit u,v = a x + b y + c) so the mulch texture keeps its scale
uvfit=None
if old.data.uv_layers:
    import numpy as np
    me=old.data; uvl=me.uv_layers.active.data; X=[];U=[]
    for p in me.polygons:
        for li in p.loop_indices:
            c=old.matrix_world@me.vertices[me.loops[li].vertex_index].co; X.append((c.x,c.y,1.0)); U.append(tuple(uvl[li].uv))
    X=np.array(X); U=np.array(U); uvfit,res,_,_=np.linalg.lstsq(X,U,rcond=None)
    print(TAG,'old uv layer',me.uv_layers.active.name,'fit resid',res,flush=True)
_OFF[:]=[(on,mn) for on,mn in _OFF if on!=old.name]
OB.remove(old,do_unlink=True)
beds=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws330/beds330.json'))
PEB='WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED'
NAMES={'pebbleMain':PEB,'pebbleRecessE':PEB,'pebbleRecessBack':PEB,'pebbleRecessW':PEB,'east':'WS330_Cole_north_bed_east_recess_UNVERIFIED','walkN':'WS330_Cole_walk_bed_N_under_shrubs_UNVERIFIED','walkS':'WS330_Cole_walk_bed_S_under_shrubs_UNVERIFIED'}
polys=[]
# pebble: grey river-stone strip, noise-varied colour (bakes for the web export)
pm=bpy.data.materials.get('WS330_Pebble_strip_grey_UNVERIFIED') or bpy.data.materials.new('WS330_Pebble_strip_grey_UNVERIFIED')
pm.use_nodes=True; nt=pm.node_tree; bsdf=nt.nodes.get('Principled BSDF')
if not any(n.type=='TEX_NOISE' for n in nt.nodes):
    tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=60.0; nz.inputs['Detail'].default_value=4.0
    cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(0.30,0.29,0.27,1); cr.color_ramp.elements[1].color=(0.58,0.56,0.52,1)
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value=0.85
groups={}
for b in beds: groups.setdefault(NAMES[b['name']],[]).append(b)
for name,bl in groups.items():
    b={'area':'%.1f'%sum(float(x['area']) for x in bl)}
    if name in OB: OB.remove(OB[name],do_unlink=True)
    bm=bmesh.new()
    for x in bl:
        vs=[bm.verts.new(v) for v in x['V']]
        for f in x['F']:
            try: bm.faces.new([vs[i] for i in f])
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    tops=[f for f in bm.faces if abs(f.normal.z)>0.5]
    if sum(1 for f in tops if f.normal.z<0)>len(tops)/2: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    for f in bm.faces:
        if abs(f.normal.z)>0.5: polys.append([(v.co.x,v.co.y) for v in f.verts])
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(pm if name==PEB else mat)
    if uvfit is not None:
        uvl=me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li in p.loop_indices:
                c=me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv=tuple(Vector((c.x,c.y,1.0))@Vector(uvfit[:,0]) for _ in [0])+tuple(Vector((c.x,c.y,1.0))@Vector(uvfit[:,1]) for _ in [0])
    ob=OB.new(name,me); coll.objects.link(ob); ob['source']='ws330 f330a: Cole beds from beds330.json (outline UNVERIFIED)'
    dn=sum(1 for p in me.polygons if p.normal.z<-0.5)
    print(TAG,name,len(me.vertices),'v',len(me.polygons),'f',b['area'],'m2','down-facing',dn,flush=True)
def inside(x,y,q):
    n=len(q); c=False
    for i in range(n):
        x1,y1=q[i]; x2,y2=q[(i+1)%n]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
bb=[(min(p[0] for p in q),max(p[0] for p in q),min(p[1] for p in q),max(p[1] for p in q)) for q in polys]
X0=min(b[0] for b in bb);X1=max(b[1] for b in bb);Y0=min(b[2] for b in bb);Y1=max(b[3] for b in bb)
for gn in ['cx_grass_points','Lawn_grass_instanced (3g)']:
    g=OB.get(gn)
    if not g: continue
    me=g.data; mw=g.matrix_world
    bm=bmesh.new(); bm.from_mesh(me)
    def hit(co):
        c=mw@co
        if not (X0<=c.x<=X1 and Y0<=c.y<=Y1): return False
        return any(b[0]<=c.x<=b[1] and b[2]<=c.y<=b[3] and inside(c.x,c.y,q) for b,q in zip(bb,polys))
    if len(bm.faces)==0:
        dv=[v for v in bm.verts if hit(v.co)]; bmesh.ops.delete(bm,geom=dv,context='VERTS'); n=len(dv); kind='verts'
    else:
        df=[f for f in bm.faces if hit(f.calc_center_median())]; bmesh.ops.delete(bm,geom=df,context='FACES_ONLY'); n=len(df); kind='faces'
    bm.to_mesh(me); bm.free(); me.update()
    print(TAG,'grass',gn,'removed',n,kind,'left',len(me.vertices),flush=True)
