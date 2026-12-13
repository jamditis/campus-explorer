# ws382 f382a: NEXT (1) eave style change at the CCIS high block north step. East of the step the north eave has the WS375 dark red
# eave trim (u 10.55..18.27, v 56.56..57.20, z 154.18..154.60); west of the step the WS380 cap (u -4.25..3.0, v 56.10..56.76,
# top 154.365) was WS378 white stucco, so the eave line changed from red to white at the step and the west eave (red fascia) met a
# white cap at the NW corner. insp382a.out. Change: WS380 cap gets the WS375 dark red eave material (same colour as the east trim and
# the west fascia), and the one stray 'Roof_tile_or_membrane' face (pale) in the QF windows mesh at the NW corner tip
# (u -4.27, v 56.58, z 154.21: the few-pixel white sliver in test 20261212-2044) gets QF_CCIS_bracket_darkred_photo, already in that mesh.
# Geometry unchanged. UNVERIFIED: no photo of the north eave; follows the trim on the rest of the same eave.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
red=bpy.data.materials['WS375_CCIS_high_block_eave_darkred']
cap=bpy.data.objects['WS380_CCIS_N_eave_coping_cap_W_of_step_UNVERIFIED']
if cap.data.users>1: cap.data=cap.data.copy()
me=cap.data
for i in range(len(me.materials)): me.materials[i]=red
print('F382A cap materials',[m.name for m in me.materials],'faces',len(me.polygons),flush=True)
q=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; qm=q.data; mw=q.matrix_world
names=[m.name if m else None for m in qm.materials]
bi=names.index('QF_CCIS_bracket_darkred_photo'); ri=names.index('Roof_tile_or_membrane')
n=0
for f in qm.polygons:
    if f.material_index!=ri: continue
    u,v,z=uvz(mw@f.center)
    if -4.6<u<-3.9 and 56.2<v<57.0 and 153.9<z<154.5:
        f.material_index=bi; n+=1; print('F382A sliver face u %.2f v %.2f z %.2f -> bracket_darkred'%(u,v,z),flush=True)
print('F382A sliver faces recoloured',n,'users of QF mesh',qm.users,flush=True)
