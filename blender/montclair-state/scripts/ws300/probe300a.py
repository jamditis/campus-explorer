# ws300 probe (no save): node tree of the W72 painted asphalt (#326) and what feeds its Base Color; face material use
import bpy, os
m=bpy.data.materials['WS269_CollegeAve_Lot33_asphalt_painted']
for n in m.node_tree.nodes:
    extra=''
    if n.type=='TEX_IMAGE': extra=' img=%s path=%s'%(n.image.name if n.image else None, n.image.filepath if n.image else '')
    if n.type=='RGB': extra=' rgb=%s'%[round(v,3) for v in n.outputs[0].default_value]
    if n.type=='VALTORGB': extra=' ramp=%s'%[(round(e.position,2),[round(c,3) for c in e.color[:3]]) for e in n.color_ramp.elements]
    ins=['%s<-%s.%s'%(i.name,l.from_node.name,l.from_socket.name) for i in n.inputs for l in i.links]
    print('P300A',n.type,n.name,extra,ins,flush=True)
o=bpy.data.objects['WS268_W72_CollegeAve_Lot33_paving_UNVERIFIED']; me=o.data
from collections import Counter
c=Counter(p.material_index for p in me.polygons)
print('P300A slots',[ (i,s.material.name if s.material else None,c.get(i,0)) for i,s in enumerate(o.material_slots)],flush=True)
os._exit(0)
