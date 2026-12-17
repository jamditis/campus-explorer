# ws401 f401f (run after f401a-e): ray probe insp401u showed the red patches on the east band are the Life Hall roof itself
# (no other object). In Roof_tile_or_membrane__life_ws401, Mix.008 picks tile colour (A) vs membrane (B) with factor
# Math.038 = max(roofc alpha < t, normal z > t) x EM_inv; sloped faces whose ortho alpha is high fell to tile colour even
# with em_ringforce 0. Faces not forced tile now always take the membrane: factor = max(Math.038, EM_inv).
import bpy
m=bpy.data.materials['Roof_tile_or_membrane__life_ws401']; nt=m.node_tree
mix=nt.nodes['Mix.008']; src=nt.nodes['Math.038']; inv=nt.nodes['EM_inv']
mx=nt.nodes.get('LH401_tile_gate') or nt.nodes.new('ShaderNodeMath'); mx.name='LH401_tile_gate'; mx.operation='MAXIMUM'
for l in list(mix.inputs['Factor'].links): nt.links.remove(l)
nt.links.new(src.outputs['Value'],mx.inputs[0]); nt.links.new(inv.outputs['Value'],mx.inputs[1])
nt.links.new(mx.outputs['Value'],mix.inputs['Factor'])
print('F401F tile gate wired',mix.inputs['Factor'].links[0].from_node.name,flush=True)
