# ws371 f371a: web export grouping for the ws370 stair tower top wall (issue #38 readback). The ws370 infill used the shared stucco look,
# so the web optimizer merged its material with Wall_stucco_mission and joined its 12 triangles into the first mesh of that group,
# OR_skirt_win_Center for Computing..., whose name matches the ground pattern ('skirt'); the site's rooms cut then removed 10 of them.
# Fix, scene side only: (1) rename the object and mesh so the name carries 'wall' (not ground) and drops 'infill' ('fill' is a ground
# word); (2) give it its own copy of the stucco material with an 'own_mesh' custom property, which goes out as a glTF material extra,
# so the optimizer cannot merge the material or join the triangles into another mesh. Same colour and category as before.
import bpy
OLD='WS370_CCIS_N_stair_tower_top_infill_UNVERIFIED'; NEW='WS370_CCIS_N_stair_tower_top_wall_UNVERIFIED'
def own_material(ob):
    src=ob.data.materials[0]
    m=src.copy(); m.name='WS370_CCIS_stair_tower_top_wall_stucco'
    m['own_mesh']=ob.name
    ob.data.materials[0]=m
    return src,m
ob=bpy.data.objects[OLD]; ob.name=NEW; ob.data.name=NEW
src,m=own_material(ob)
print('F371A renamed',OLD,'->',ob.name,'mesh',ob.data.name,'material',src.name,'->',m.name,'own_mesh',m['own_mesh'],flush=True)
