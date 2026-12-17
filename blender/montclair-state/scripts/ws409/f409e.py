# ws409 f409e (CHAIN): Finley roof items moved off the old plateau sat 0.13 m above the new roof (their base was already 0.13 m above
# the plateau). Each fan (curb+hood+cap) and drain (ring+dome) group dropped so its base is at 145.45, like the fans and drains
# that were always on the lower roof (02/03/07/08, drains 3/4/5).
import bpy
G=[['OF_roof_fan_%s_%s'%(i,p) for p in ('curb','hood','cap')] for i in ('00','01','04','05','06')]+[['OFD_roof_drain_%d_%s'%(i,p) for p in ('ring','dome')] for i in (0,1,2)]
for g in G:
    obs=[bpy.data.objects[n] for n in g]
    zb=min((o.matrix_world@v.co).z for o in obs for v in o.data.vertices)
    d=zb-145.45
    assert 0<d<0.3,(g,zb)
    for o in obs:
        assert o.parent is None and o.data.users==1
        o.location.z-=d
    print('F409e',g[0],'base %.3f -> 145.45'%zb,flush=True)
print('F409e done',flush=True)
