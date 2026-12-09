import bpy,re
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b): names=list(a.objects)
print('N339 total',len(names))
pat=re.compile(r'cole|college|WS13|WS293|WS330|addition|SC_precast|RZ2|studentcenter|student_center|Student',re.I)
for n in names:
    if pat.search(n): print('N339',n)
