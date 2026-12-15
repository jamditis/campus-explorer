# ws399 insp399e (read-only): Memorial Auditorium walls materials and what draws the windows in its wall material
import bpy, os
o=bpy.data.objects['Memorial Auditorium walls']; me=o.data
print('INSP399E mats',[m.name if m else None for m in me.materials],'uv',[u.name for u in me.uv_layers],flush=True)
from collections import Counter
print('INSP399E face mats',Counter(p.material_index for p in me.polygons),flush=True)
for m in me.materials:
    if not m or not m.node_tree: continue
    for nd in m.node_tree.nodes:
        if nd.type in ('TEX_IMAGE','UVMAP','ATTRIBUTE','TEX_COORD','GROUP'):
            print('INSP399E',m.name,nd.type,nd.name,getattr(nd,'image',None) and nd.image.name,getattr(nd,'attribute_name',''),getattr(nd,'uv_map',''),getattr(nd,'node_tree',None) and nd.node_tree.name,flush=True)
import sys; sys.stdout.flush(); os._exit(0)
