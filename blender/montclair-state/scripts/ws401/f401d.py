# ws401 f401d (run after f401a-c): red blotches stayed on Life Hall's pale east and west roof bands in ws401c. In
# Roof_tile_or_membrane__life_ws401, Mix.007 picks between the ortho colour (Mix.002 = noise x roofc attribute) and the
# procedural membrane (Mix.006) with factor Math.036 = tpo x brightness(roofc). Where roofc sampled red (ortho
# misregistration next to the tile pavilions) the band took the ortho red. Faces that are not forced tile now always use
# the procedural membrane: factor = max(Math.036, EM_inv). Only this Life Hall copy changes; the shared material is untouched.
import bpy
m=bpy.data.materials['Roof_tile_or_membrane__life_ws401']; nt=m.node_tree
mix=nt.nodes['Mix.007']; src=nt.nodes['Math.036']; inv=nt.nodes['EM_inv']
mx=nt.nodes.get('LH401_memb_gate') or nt.nodes.new('ShaderNodeMath'); mx.name='LH401_memb_gate'; mx.operation='MAXIMUM'
for l in list(mix.inputs['Factor'].links): nt.links.remove(l)
for s in mx.inputs[:2]:
    for l in list(s.links): nt.links.remove(l)
nt.links.new(src.outputs['Value'],mx.inputs[0]); nt.links.new(inv.outputs['Value'],mx.inputs[1])
nt.links.new(mx.outputs['Value'],mix.inputs['Factor'])
print('F401D membrane gate wired', mix.inputs['Factor'].links[0].from_node.name, flush=True)
