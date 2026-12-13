import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state_ws375c.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b): b.objects=['QF_CCIS_stucco_skin_recessed_openings_photo','QF_CCIS_windows_red_frames_spandrels_brackets_photo','QE_CCIS_window_units_entrances_UNVERIFIED','QG_CCIS_red_downpipes_photo_positions_UNVERIFIED']
for o in b.objects:
    mw=o.matrix_world; me=o.data; c=0
    for p in me.polygons:
        vs=[uvz(mw@me.vertices[i].co) for i in p.vertices]
        us=[x[0] for x in vs]; vv=[x[1] for x in vs]; zs=[x[2] for x in vs]
        if max(us)>17.26 and 23.5<sum(vv)/len(vv)<56.6 and min(zs)>140.9:
            c+=1
            if c<=14: print('S %s f%d u%.2f..%.2f v%.2f..%.2f z%.2f..%.2f %s'%(o.name[:20],p.index,min(us),max(us),min(vv),max(vv),min(zs),max(zs),me.materials[p.material_index].name[:22]))
    print('N',o.name,c)
