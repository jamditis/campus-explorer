import bpy
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b): b.objects=['Susan A. Cole Hall walls']
o=b.objects[0]; me=o.data
for at in me.attributes:
    if at.name.startswith('win') or at.name in('floor_h',):
        vals=[]
        for fi in range(64,76):
            if at.domain=='FACE': vals.append(round(at.data[fi].value,2))
            elif at.domain=='CORNER': vals.append([round(at.data[l].value,2) for l in me.polygons[fi].loop_indices])
        print('A',at.name,at.domain,vals)
