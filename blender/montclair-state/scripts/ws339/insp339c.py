import bpy
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b):
    b.objects=[n for n in a.objects if n.startswith(('Cole Hall 2020','TZ_Cole_north','TZ_Cole_windows','UE_Cole_east','UF_Cole','WS15_Cole','TZ_Cole_sill','WS18_Cole','WS16_Cole'))]
for o in b.objects:
    print('H339',o.name[:50],'hide_render',o.hide_render,'hide_viewport',o.hide_viewport,'type',o.type)
