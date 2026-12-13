import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
NAMES=['Center for Computing and Information Science walls','Center for Computing and Information Science roof (LiDAR)','QF_CCIS_stucco_skin_recessed_openings_photo','QF_CCIS_windows_red_frames_spandrels_brackets_photo','WS364_CCIS_N_wing_E_eave_PH09_UNVERIFIED','QE_CCIS_drape_cover_wall_east_UNVERIFIED']
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if n in NAMES]
for o in b.objects:
    bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    mw=o.matrix_world; me=o.data; rows=[]
    for p in me.polygons:
        vs=[uvz(mw@me.vertices[i].co) for i in p.vertices]
        us=[x[0] for x in vs]; vv=[x[1] for x in vs]; zs=[x[2] for x in vs]
        if min(us)>9 and max(vv)>21 :
            n=(mw.to_3x3()@p.normal).normalized()
            if o.name.startswith('QF_CCIS_w') and max(zs)<146: continue
            mat=me.materials[p.material_index].name[:20] if me.materials else '-'
            rows.append('f%d %s u %.1f..%.1f v %.1f..%.1f z %.1f..%.1f n(u%.2f v%.2f z%.2f)'%(p.index,mat,min(us),max(us),min(vv),max(vv),min(zs),max(zs),n.dot(U),n.dot(V),n.z))
    print('OBJ',o.name,len(rows)); print('\n'.join(rows[:70]))
