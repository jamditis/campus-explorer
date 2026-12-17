# ws401 f401b (run after f401a): the pale perimeter band faces showed tile-course ridges, because in the shared
# Roof_tile_or_membrane shader the normal mix (EI_normal_mix) only drops the tile normal map on flat faces
# (EI_flatmask) and ignores em_ringforce on slopes. Give 'Life Hall roof (LiDAR)' its own copy of the material with
# EM_inv = 1 - em_ringforce wired into EI_normal_mix's factor, so faces that are not forced tile get the flat-roof bump.
# Same colours; the shared material (42 users) is untouched. Affects only Life Hall.
import bpy
o=bpy.data.objects['Life Hall roof (LiDAR)']; me=o.data
src=me.materials[0]; assert src.name=='Roof_tile_or_membrane'
nm='Roof_tile_or_membrane__life_ws401'
m=bpy.data.materials.get(nm) or src.copy(); m.name=nm
nt=m.node_tree
mix=nt.nodes['EI_normal_mix']; inv=nt.nodes['EM_inv']
for l in list(mix.inputs['Factor'].links): nt.links.remove(l)
nt.links.new(inv.outputs['Value'],mix.inputs['Factor'])
m['own_mesh']=1
me.materials[0]=m
print('F401B material',m.name,'slot0',me.materials[0].name,flush=True)
