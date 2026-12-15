# ws399 insp399f (read-only): where the Memorial wall window attributes come from
import bpy, os
o=bpy.data.objects['Memorial Auditorium walls']; me=o.data
m=bpy.data.materials['Wall_stucco_mission']
for nd in m.node_tree.nodes:
    if nd.type=='ATTRIBUTE': print('INSP399F',nd.attribute_name,nd.attribute_type,[l.to_node.name for s in nd.outputs for l in s.links][:3],flush=True)
print('INSP399F obj props',{k:o[k] for k in o.keys() if not k.startswith('_')},flush=True)
print('INSP399F mesh attrs',[(a.name,a.domain) for a in me.attributes],flush=True)
uv=me.uv_layers['facade']; vs=[d.uv.y for d in uv.data]; us=[d.uv.x for d in uv.data]
print('INSP399F uv v range',min(vs),max(vs),'u range',min(us),max(us),flush=True)
import sys; sys.stdout.flush(); os._exit(0)
