import bpy,os
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
for n in ['Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)','WS410_Speech_step_parapets_UNVERIFIED','Roof_parapet','el coping strips Speech Building (generic, UNVERIFIED profile)','Finley Hall roof (LiDAR, ws409 level UNVERIFIED)']:
    o=bpy.data.objects.get(n)
    print('I411',n,None if not o else (o.data.name,len(o.data.polygons),[c.name for c in o.users_collection],[m.name for m in o.data.materials],o.hide_render,dict((k,o[k]) for k in o.keys() if k.startswith('mx_note_ws41'))))
print('I411 old', 'Speech Building roof (LiDAR)' in bpy.data.objects)
