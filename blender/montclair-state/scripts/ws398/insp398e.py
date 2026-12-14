# ws398 insp398e (read-only): Roof_tile_or_membrane noise/mix settings, to plan the flat-roof blotch fix (UNIFY ws398 list 2).
import bpy, os
m=bpy.data.materials['Roof_tile_or_membrane']; nt=m.node_tree
for nd in nt.nodes:
    if nd.type in ('TEX_NOISE','MIX','MAP_RANGE','MATH','AMBIENT_OCCLUSION'):
        vals=[]
        for s in nd.inputs:
            if s.is_linked or not hasattr(s,'default_value'): continue
            v=s.default_value
            try: v=tuple(round(x,3) for x in v)
            except TypeError: v=round(v,3) if isinstance(v,float) else v
            vals.append((s.name,v))
        extra=getattr(nd,'operation','') or getattr(nd,'blend_type','')
        outs=[(l.to_node.name+'.'+l.to_socket.name) for o in nd.outputs for l in o.links]
        print('INSP398E',nd.name,nd.type,extra,vals[:8],'->',outs[:4],flush=True)
import sys; sys.stdout.flush(); os._exit(0)
