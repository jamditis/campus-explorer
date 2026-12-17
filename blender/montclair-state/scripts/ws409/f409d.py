# ws409 f409d (CHAIN): Finley roof fans 00/01/04/05/06: f409c lowered their curbs with the roof plateau; hood and cap follow so the
# hood sits on the curb top again.
import bpy
for i in ['00','01','04','05','06']:
    cu=bpy.data.objects['OF_roof_fan_%s_curb'%i]
    top=max((cu.matrix_world@v.co).z for v in cu.data.vertices)
    ho=bpy.data.objects['OF_roof_fan_%s_hood'%i]
    hb=min((ho.matrix_world@v.co).z for v in ho.data.vertices)
    d=hb-top
    for nm in ['hood','cap']:
        o=bpy.data.objects['OF_roof_fan_%s_%s'%(i,nm)]
        assert o.data.users==1 and o.parent is None, (o.name,o.data.users,o.parent)
        o.location.z-=d
    print('F409d fan',i,'curb top %.3f lowered hood+cap %.3f'%(top,d),flush=True)
print('F409d done',flush=True)
