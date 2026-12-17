# ws409 f409a (CHAIN for run409.sh): campus-wide floating coping ring. survey409.py: every one of the 82 loose parts of the
# scene-wide 'Roof_coping' mesh (light concrete boxes, DSM-derived) floats 0.2-0.75 m above whatever is under it (usually 0.70/0.75:
# roof + parapet height with no parapet wall below). On Dickson, Memorial Auditorium, Speech and Freeman the building's own coping
# (el/UC coping strips) already sits on the wall top below; on Finley, Gilbreth House and 1286 Valley Road the plate hangs over the
# roof edge or the ground. From eye level it reads as a loose plate with a dark gap under it (Dickson NE lawn view). Object removed.
import bpy
o=bpy.data.objects['Roof_coping']; me=o.data
print('F409a Roof_coping faces',len(me.polygons),'mods',[m.name for m in o.modifiers],'users',me.users,flush=True)
assert len(me.polygons)==596, len(me.polygons)
if o.modifiers:
    me.clear_geometry(); me.update(); o['mx_note_ws409']='ws409: floating coping ring geometry cleared (all parts floated 0.2-0.75 m)'
    print('F409a cleared geometry (object has modifiers)',flush=True)
else:
    bpy.data.objects.remove(o, do_unlink=True)
    if me.users==0: bpy.data.meshes.remove(me)
    print('F409a removed object',flush=True)
print('F409a done',flush=True)
