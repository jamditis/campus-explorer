# ws399 insp399a (read-only): who uses the Roof_tile_or_membrane* materials, and their stain-branch values.
import bpy, os
def uh(o):
    s=o.name+' '+' '.join(c.name for c in o.users_collection)
    return 'University Hall' in s or 'univ' in s.lower()
for m in bpy.data.materials:
    if not m.name.startswith('Roof_tile_or_membrane'): continue
    us=[o for o in bpy.data.objects if o.type=='MESH' and any(s.material==m for s in o.material_slots)]
    print('INSP399A MAT',m.name,'users',len(us),'UH',[o.name for o in us if uh(o)],flush=True)
    for o in us: print('INSP399A  U',m.name,'|',o.name,'|',[c.name for c in o.users_collection][:2],flush=True)
    nt=m.node_tree
    for n in ('Math.034','Math.029','Map Range.001','Noise Texture.001','Mix.005','Math.033','Mix.006','Math.031','Map Range.002','Math.036'):
        nd=nt.nodes.get(n)
        if nd: print('INSP399A  N',m.name,n,[round(i.default_value,3) if isinstance(i.default_value,float) else '' for i in nd.inputs if hasattr(i,'default_value') and not i.is_linked][:6],flush=True)
import sys; sys.stdout.flush(); os._exit(0)
