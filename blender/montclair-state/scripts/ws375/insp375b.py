import bpy
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if n.startswith('QE_ref_CCIS') or n.startswith('QE_CCIS_drape') or n.startswith('QH_CCIS') or n.startswith('WS364') or n.startswith('QF_qe_cover')]
for o in b.objects: print('HR',o.name[:70],'hide_render',o.hide_render,'hide_vp',o.hide_viewport,'colls',[c.name for c in o.users_collection])
