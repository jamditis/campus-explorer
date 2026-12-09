# ws342 f342a (merge208 CHAIN, on ws341b): the Cole court plants still read as smooth identical domes from mid distance.
# Per island: height scaled 0.7-1.3 about its base, outline vertices pushed by 3D noise (~5 cm) so silhouettes go lumpy, and a
# per-island 'plant_rand' face attribute that the two plant materials use to vary value/hue between plants. No new vertices.
import bpy, bmesh, random
from mathutils import noise, Vector
TAG='F342A'; random.seed(342)
o=bpy.data.objects['WS339_Cole_court_low_plants_rows_UNVERIFIED']; me=o.data
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
seen=set(); isl=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        a=st.pop(); comp.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    isl.append(comp)
print(TAG,'islands',len(isl),flush=True); assert 700<len(isl)<900
lay=bm.faces.layers.float.new('plant_rand')
for comp in isl:
    z0=min(v.co.z for v in comp); z1=max(v.co.z for v in comp); h=z1-z0
    cx=sum(v.co.x for v in comp)/len(comp); cy=sum(v.co.y for v in comp)/len(comp)
    s=random.uniform(0.7,1.3); r=random.random()
    for v in comp:
        t=(v.co.z-z0)/h if h>1e-4 else 0
        if t<0.05: continue
        d=Vector((v.co.x-cx,v.co.y-cy,0)); n=noise.noise(v.co*7.0)
        if d.length>1e-4: v.co+=d.normalized()*0.06*n*t
        v.co.z=z0+(v.co.z-z0)*s+0.04*noise.noise(v.co*5.0+Vector((3,1,7)))*t
    fs={f for v in comp for f in v.link_faces}
    for f in fs: f[lay]=r
bm.to_mesh(me); bm.free(); me.update()
for nm in ('WS339_Court_low_plants_dark_green_UNVERIFIED','WS340_Court_low_plants_olive_UNVERIFIED'):
    m=bpy.data.materials[nm]; N=m.node_tree.nodes; L=m.node_tree.links
    bs=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]
    if 'F342A_attr' in N: continue
    src=bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
    at=N.new('ShaderNodeAttribute'); at.name='F342A_attr'; at.attribute_name='plant_rand'
    hs=N.new('ShaderNodeHueSaturation'); hs.name='F342A_hsv'
    mh=N.new('ShaderNodeMapRange'); mh.name='F342A_hue'; mh.inputs[3].default_value=0.47; mh.inputs[4].default_value=0.54
    mv=N.new('ShaderNodeMapRange'); mv.name='F342A_val'; mv.inputs[3].default_value=0.7; mv.inputs[4].default_value=1.45
    L.new(at.outputs['Fac'],mh.inputs[0]); L.new(at.outputs['Fac'],mv.inputs[0])
    L.new(mh.outputs[0],hs.inputs['Hue']); L.new(mv.outputs[0],hs.inputs['Value'])
    if src: L.new(src,hs.inputs['Color'])
    else: hs.inputs['Color'].default_value=bs.inputs['Base Color'].default_value
    L.new(hs.outputs['Color'],bs.inputs['Base Color'])
    print(TAG,'material',nm,'linked from',src.node.name if src else None,flush=True)
print(TAG,'done',flush=True)
