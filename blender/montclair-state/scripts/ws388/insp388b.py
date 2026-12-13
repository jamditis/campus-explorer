# ws388 insp388b (read-only): materials on the CCIS high block north slope near the eave (the lighter salmon stripe on the NW slope
# and the flat light patch at the step in the ws387 oblique, renders/wip 20261213-1051). Up-facing faces of nearby objects by material,
# tile material node setup (texture coordinates), and down-rays from above over the stripe area.
import bpy
from mathutils import Vector
from collections import defaultdict
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
hitc=defaultdict(list)
for u in [x*0.5 for x in range(-10,38)]:
    for v in [53.0+0.25*k for k in range(19)]:
        ok,loc,nor,fi,ob,mx=sc.ray_cast(dg,W(u,v,175),Vector((0,0,-1)))
        if not ok: continue
        me=ob.data; m=None
        try:
            mi=me.polygons[fi].material_index; m=me.materials[mi].name if me.materials and me.materials[mi] else None
        except Exception: pass
        hitc[(ob.name[:55],m)].append((u,v,round(loc.z,2)))
for k,l in sorted(hitc.items(),key=lambda x:-len(x[1])):
    print('INSP388B hit %s | %s n %d u %.1f..%.1f v %.2f..%.2f z %.2f..%.2f'%(k[0],k[1],len(l),min(a[0] for a in l),max(a[0] for a in l),min(a[1] for a in l),max(a[1] for a in l),min(a[2] for a in l),max(a[2] for a in l)),flush=True)
# per-row listing for the stripe: first hit object per (u) at v steps
for u in (-4,-2,0,2,3.5,6,10,14):
    row=[]
    for v in [53.0+0.25*k for k in range(19)]:
        ok,loc,nor,fi,ob,mx=sc.ray_cast(dg,W(u,v,175),Vector((0,0,-1)))
        row.append('%.2f:%s@%.2f'%(v,ob.name[:6] if ok else '-',loc.z if ok else 0))
    print('INSP388B row u=%.1f '%u+' '.join(row),flush=True)
mats=set(k[1] for k in hitc)
for mn in mats:
    if not mn: continue
    m=bpy.data.materials[mn]
    if not m.use_nodes: print('INSP388B mat',mn,'no nodes',tuple(m.diffuse_color)); continue
    nodes=[(n.type,n.name, getattr(getattr(n,'image',None),'name',None)) for n in m.node_tree.nodes]
    print('INSP388B mat',mn,nodes,flush=True)
    for n in m.node_tree.nodes:
        if n.type=='TEX_COORD':
            print('INSP388B   texcoord links',[ (l.from_socket.name,l.to_node.name) for l in m.node_tree.links if l.from_node==n],flush=True)
        if n.type=='BSDF_PRINCIPLED':
            print('INSP388B   base',tuple(n.inputs['Base Color'].default_value),[l.from_node.name for l in m.node_tree.links if l.to_node==n and l.to_socket.name=='Base Color'],flush=True)
for nm in ('WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED','WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED','WS380_CCIS_N_eave_coping_cap_W_of_step_UNVERIFIED','WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED'):
    ob=bpy.data.objects.get(nm)
    if not ob: print('INSP388B missing',nm); continue
    me=ob.data
    print('INSP388B obj',nm[:40],'nv',len(me.vertices),'nf',len(me.polygons),'mats',[m.name if m else None for m in me.materials],'uv',[l.name for l in me.uv_layers],'mods',[m.type for m in ob.modifiers],flush=True)
