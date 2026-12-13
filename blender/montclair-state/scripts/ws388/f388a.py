# ws388 f388a: lighter salmon stripe along the CCIS high block north eave west of the step (renders/wip 20261213-1051, high oblique
# from the NW). insp388b/c.out: the WS383 tile overhang (u -4.82..3.00, v 55.80..57.65) uses the same tile material as the WS379
# slope above it, but its top is nearly flat (normal z 0.99-1.00; it has to stay at the eave height, ~154.27-154.42, above the dark red
# fascia). The CCIS tile shader treats faces with normal z above ~0.93-0.985 as flat roof (EI_flatmask / Map Range on Geometry
# Normal Z) and paints them as a plain light surface, so the overhang read as a flat light band instead of tile. Real eave tiles are
# tile all the way to the edge (2018 architect photos: barrel tile runs to the fascia on every eave). Change: a copy of the tile
# material whose normal-Z input is clamped to 0.90 (still "sloped tile"; vertical faces keep their own branch) is put on the
# near-flat tile-material faces of the CCIS high block eave pieces (WS383 tops, plus any near-flat tile faces of WS378/WS379/WS374
# in the eave band v > 55.5). Geometry unchanged.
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
    if sep is None: print('F388A no normal sep in',src.name,flush=True); return None
    cl=nt.nodes.new('ShaderNodeMath'); cl.operation='MINIMUM'; cl.inputs[1].default_value=0.90; cl.name=cl.label='WS388_normalZ_clamp_090'
    nt.links.new(sep.outputs['Z'],cl.inputs[0]); k=0
    for l in list(nt.links):
        if l.from_node==sep and l.from_socket.name=='Z' and l.to_node!=cl:
            to=l.to_socket; nt.links.remove(l); nt.links.new(cl.outputs[0],to); k+=1
    print('F388A material',m.name,'relinked',k,flush=True); newm[src.name]=m; return m
for nm,vmin in (('WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED',55.5),('WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED',55.5),
                ('WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED',55.5),('WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED',55.5)):
    ob=bpy.data.objects[nm]; me=ob.data; mw=ob.matrix_world; r3=mw.to_3x3(); hits=[]
    for f in me.polygons:
        mt=me.materials[f.material_index]
        if not mt or 'tile' not in mt.name.lower(): continue
        n=(r3@f.normal).normalized()
        if n.z<=0.93: continue
        P=[uvz(mw@me.vertices[i].co) for i in f.vertices]
        if min(p[1] for p in P)<vmin: continue
        hits.append((f,mt,P))
    for f,mt,P in hits:
        em=eave_mat(mt)
        if em is None: continue
        if em.name not in [x.name for x in me.materials if x]: me.materials.append(em)
        f.material_index=[x.name if x else None for x in me.materials].index(em.name)
        print('F388A %s f%d nz>0.93 u %.2f..%.2f v %.2f..%.2f z %.3f..%.3f -> %s'%(nm[:5],f.index,min(p[0] for p in P),max(p[0] for p in P),min(p[1] for p in P),max(p[1] for p in P),min(p[2] for p in P),max(p[2] for p in P),em.name),flush=True)
    me.update(); print('F388A %s faces changed %d'%(nm[:40],len(hits)),flush=True)
