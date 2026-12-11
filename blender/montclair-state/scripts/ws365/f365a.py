# ws365 f365a: CCIS flat roof deck with a straight edge (2020 ortho) and tile right up to it.
# REV b (after the first test render): the deck follows the LiDAR plateau, which is a world-axis-aligned flat top at z 156.92
# (x 15.3..23.3, y 198.4..231.4, min-area fit of the flat faces); the first try (ortho rectangle in the bay frame) covered the east tile slope.
# Evidence: NJ 2020 ortho sampled in the bay frame (O/U/V below) shows the CCIS north block as a white flat deck u ~0..11, v ~14..50 with a
# straight edge, ringed by red tile on all four slopes (u -6..-1 west, u 12..17 east, v 8..13 south, v 51..55 north). The LiDAR roof's flat top is a
# grid-aligned stair-step plateau (world-x aligned, about 22 deg off the building), so the membrane/tile boundary came out ragged with grey tongues.
# Fix: (1) new WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED: a 0.5 m grid membrane sheet over the rectangle u 0.3..10.7, v 14.5..49.5, each vertex
# 4 cm above the highest LiDAR roof point within 0.5 m (so it follows the LiDAR heights but has a straight outline), with a light grey coping strip
# (0.25 m wide, 8 cm up, fascia dropping 0.35 m) round the edge; (2) Roof_tile_or_membrane faces of the LiDAR roof outside that rectangle
# (u -8..18, v 8..57, z > 153.5, nz > 0.3) -> WS363_CCIS_roof_tile_ring, so tile runs up to the coping. WS326 grey faces over the brick block
# (photos 10/11) are not touched. Old indices in face attr ws365_mi_prev. UNVERIFIED: deck outline (+-1 m, ortho lean), coping size, membrane tone.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def W(u,v,z): return O+U*u+V*v+Z*z
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z

M=bpy.data.materials; ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world
bm0=bmesh.new(); bm0.from_mesh(me); bm0.transform(mw); bvh=BVHTree.FromBMesh(bm0); bm0.free()
def hitz(x,y):
    h=bvh.ray_cast(Vector((x,y,170)),Vector((0,0,-1)),40); return None if h[0] is None else h[0].z
# deck outline: plateau rectangle (world) clipped by u <= 11.0 (keeps the ws363 bay ring) and v >= 14.5
poly=[(15.3,198.4),(23.3,198.4),(23.3,231.4),(15.3,231.4)]
def clip(P,fn):
    out=[]
    for k in range(len(P)):
        a=P[k]; b=P[(k+1)%len(P)]; fa=fn(*a); fb=fn(*b)
        if fa>=0: out.append(a)
        if (fa>=0)!=(fb>=0): t=fa/(fa-fb); out.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
    return out
def uvxy(x,y): d=Vector((x,y,0))-O; return d.dot(U),d.dot(V)
poly=clip(poly,lambda x,y: 11.0-uvxy(x,y)[0]); poly=clip(poly,lambda x,y: uvxy(x,y)[1]-14.5)
def inside(x,y):
    c=False
    for k in range(len(poly)):
        (x1,y1),(x2,y2)=poly[k],poly[(k+1)%len(poly)]
        if (y1>y)!=(y2>y) and x<x1+(x2-x1)*(y-y1)/(y2-y1): c=not c
    return c
print('F365A deck polygon',[(round(x,2),round(y,2)) for x,y in poly])
# (2) outside slope faces -> tile ring
names=[m.name if m else None for m in me.materials]
si=names.index('Roof_tile_or_membrane'); ri=names.index('WS363_CCIS_roof_tile_ring')
if 'ws365_mi_prev' not in me.attributes: me.attributes.new('ws365_mi_prev','INT','FACE')
pa=me.attributes['ws365_mi_prev']; n=0
for f in me.polygons:
    pa.data[f.index].value=f.material_index
    if f.material_index!=si: continue
    c=mw@f.center; u,v,z=uvz(c); nz=(mw.to_3x3()@f.normal).normalized().z
    if not inside(c.x,c.y) and -8<=u<=18 and 8<=v<=57 and z>153.5 and 0.3<nz<0.97: f.material_index=ri; n+=1
me.update(); print('F365A outside slope faces -> tile ring',n)
# (1) flat deck n-gon at 156.96 + coping (0.25 m strip 8 cm up, fascia down to the LiDAR surface at the edge - 0.10, depth 0.30..1.0 m)
def mat(nm,col,rough):
    m=M.get(nm)
    if m is None:
        m=M.new(nm); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=col; b.inputs['Roughness'].default_value=rough
    return m
mem=mat('WS365_CCIS_deck_membrane_light_ORTHO',(0.50,0.50,0.48,1),0.78)
# faint lap seams every ~3 m across the deck (single-ply sheet width; UNVERIFIED) + slight dirt mottling, colour only
nt=mem.node_tree
if 'WS365_seams' not in nt.nodes:
    N=nt.nodes; L=nt.links; b=N['Principled BSDF']
    tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2]=-0.4058  # seams run along the building (V axis)
    L.new(tc.outputs['Object'],mp.inputs['Vector'])
    wv=N.new('ShaderNodeTexWave'); wv.name='WS365_seams'; wv.wave_type='BANDS'; wv.bands_direction='X'; wv.wave_profile='SAW'; wv.inputs['Scale'].default_value=1/3.0*0.5*2  # one band per ~3 m
    wv.inputs['Distortion'].default_value=0.0; L.new(mp.outputs['Vector'],wv.inputs['Vector'])
    cr=N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=0.0; cr.color_ramp.elements[0].color=(0.42,0.42,0.41,1); cr.color_ramp.elements[1].position=0.03; cr.color_ramp.elements[1].color=(0.50,0.50,0.48,1)
    L.new(wv.outputs['Fac'],cr.inputs['Fac'])
    ns=N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=0.35; L.new(tc.outputs['Object'],ns.inputs['Vector'])
    mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['Factor'].default_value=0.18
    L.new(cr.outputs['Color'],mx.inputs[6]); L.new(ns.outputs['Color'],mx.inputs[7]); L.new(mx.outputs[2],b.inputs['Base Color']); cop=M['WS326_coping_light_grey_PH11']
ZD=156.96
bm=bmesh.new()
# subdivide edges at 0.5 m so the fascia can follow the surface
pts=[]
for k in range(len(poly)):
    a=Vector((*poly[k],0)); b=Vector((*poly[(k+1)%len(poly)],0)); m=max(1,int((b-a).length/0.5))
    for t in range(m): pts.append(a+(b-a)*(t/m))
top=[bm.verts.new((p.x,p.y,ZD)) for p in pts]; f=bm.faces.new(top); f.material_index=0
if f.normal.z<0: f.normal_flip()
area=f.calc_area()
cx=sum(p.x for p in pts)/len(pts); cy=sum(p.y for p in pts)/len(pts)
def low(p):
    h=hitz(p.x+(p.x-cx)*0.02,p.y+(p.y-cy)*0.02)
    return ZD-max(0.30,min(1.0,ZD-((h if h is not None else ZD)-0.10)))
for k in range(len(pts)):
    a=pts[k]; b=pts[(k+1)%len(pts)]
    e=(b-a).normalized(); nin=Vector((-e.y,e.x,0))
    if nin.dot(Vector((cx,cy,0))-(a+b)/2)<0: nin=-nin
    A=bm.verts.new((a.x,a.y,low(a))); B=bm.verts.new((b.x,b.y,low(b)))
    C=bm.verts.new((b.x,b.y,ZD+0.08)); D=bm.verts.new((a.x,a.y,ZD+0.08))
    E=bm.verts.new(tuple(b+nin*0.25+Vector((0,0,ZD+0.08)))); G=bm.verts.new(tuple(a+nin*0.25+Vector((0,0,ZD+0.08))))
    E2=bm.verts.new(tuple(b+nin*0.25+Vector((0,0,ZD-0.01)))); G2=bm.verts.new(tuple(a+nin*0.25+Vector((0,0,ZD-0.01))))
    for q in ((A,B,C,D),(D,C,E,G),(G,E,E2,G2)):
        ff=bm.faces.new(q); ff.material_index=1
bmesh.ops.triangulate(bm,faces=[f])
dm=bpy.data.meshes.new('WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED'); bm.to_mesh(dm); bm.free()
dm.materials.append(mem); dm.materials.append(cop)
ob=bpy.data.objects.new('WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED',dm)
(ro.users_collection[0] if ro.users_collection else bpy.context.scene.collection).objects.link(ob)
print('F365A deck verts',len(dm.vertices),'faces',len(dm.polygons),'area %.1f'%area,'edge pts',len(pts))
