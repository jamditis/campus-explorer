# ws388 f388b: the lighter salmon band on the CCIS high block WEST slope in the high oblique (renders/wip 20261213-1051, x 310..440,
# y 152..205; proj388.py puts it on the west slope near the eave, u ~-5..-2, v ~35..50; the "west-slope shelf" / "lighter tile
# stripe on the NW slope" of PLAN). insp388d.out: the slope is the LiDAR roof object "Center for Computing and Information Science
# roof (LiDAR)", and 86 of its WS363 tile faces (43 m2, u -5.91..0.50, v 22.45..54.60, z 154.99..156.92) plus 17 Roof_tile_or_membrane
# faces are near-flat (normal z 0.93-1.00: LiDAR shelves in the slope). The shared tile shader paints faces with normal z above
# ~0.93 as flat roof (light plain surface), so the shelves read as a light band. Same fix as f388a: those faces on the slope
# (u < 0.30, west of the deck parapet at u 0.42; v 21.5..56.5) get a copy of their tile material with normal Z clamped to 0.90.
# Geometry unchanged (the shelves stay; UNVERIFIED whether the real slope has any break; 2018 photos show plain straight slopes).
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
newm={}
def eave_mat(src):
    if src.name in newm: return newm[src.name]
    m=src.copy(); m.name='WS388_'+src.name.replace('WS3','')[:40]+'_eave_no_flatmask'
    nt=m.node_tree; sep=None
    for l in list(nt.links):
        if l.from_node.type=='SEPXYZ' and l.from_socket.name=='Z' and l.from_node.inputs[0].links and l.from_node.inputs[0].links[0].from_node.type=='NEW_GEOMETRY':
            sep=l.from_node; break
    if sep is None: print('F388B no normal sep in',src.name,flush=True); return None
    cl=nt.nodes.new('ShaderNodeMath'); cl.operation='MINIMUM'; cl.inputs[1].default_value=0.90; cl.name=cl.label='WS388_normalZ_clamp_090'
    nt.links.new(sep.outputs['Z'],cl.inputs[0]); k=0
    for l in list(nt.links):
        if l.from_node==sep and l.from_socket.name=='Z' and l.to_node!=cl:
            to=l.to_socket; nt.links.remove(l); nt.links.new(cl.outputs[0],to); k+=1
    print('F388B material',m.name,'relinked',k,flush=True); newm[src.name]=m; return m
ob=next(o for o in bpy.data.objects if o.name.startswith('Center for Computing and Information Science roof (LiDAR)'))
me=ob.data; mw=ob.matrix_world; r3=mw.to_3x3(); hits=[]
for f in me.polygons:
    mt=me.materials[f.material_index]
    if not mt or 'tile' not in mt.name.lower(): continue
    n=(r3@f.normal).normalized()
    if n.z<=0.93: continue
    c=uvz(mw@f.center)
    if not (c[0]<0.30 and 21.5<c[1]<56.5 and 153.5<c[2]<157.5): continue
    hits.append((f,mt,c,n.z))
from collections import Counter
cnt=Counter()
for f,mt,c,nz in hits:
    em=eave_mat(mt)
    if em is None: continue
    if em.name not in [x.name for x in me.materials if x]: me.materials.append(em)
    f.material_index=[x.name if x else None for x in me.materials].index(em.name); cnt[em.name]+=1
    print('F388B f%d %s u %.2f v %.2f z %.2f nz %.3f area %.2f'%(f.index,mt.name[:24],c[0],c[1],c[2],nz,f.area),flush=True)
me.update(); print('F388B',ob.name[:40],'faces changed',dict(cnt),flush=True)
