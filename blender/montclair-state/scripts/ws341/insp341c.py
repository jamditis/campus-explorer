import bpy
o=bpy.data.objects['Susan A. Cole Hall walls']; me=o.data; M=o.matrix_world
uv=me.uv_layers['facade'].data
print('LAYERS',[l.name for l in me.uv_layers],'mods',[m.type for m in o.modifiers])
for k in ('win_u0','win_pitch','win_w','win_h','win_rows','win_z0','win_sill','base_z'):
    if k in o: print('PROP',k,o[k])
for f in range(64,79):
    p=me.polygons[f]
    print('F',f,'mi',p.material_index,[(tuple(round(c,2) for c in (M@me.vertices[me.loops[l].vertex_index].co)), tuple(round(c,2) for c in uv[l].uv)) for l in p.loop_indices])
