# ws300 probe (no save): where are the WS268 paving faces in slot 1 (North_ground_ortho2020.001)? (#326)
import bpy, os
o=bpy.data.objects['WS268_W72_CollegeAve_Lot33_paving_UNVERIFIED']; me=o.data; mw=o.matrix_world
import collections
f1=[p for p in me.polygons if p.material_index==1]; f0=[p for p in me.polygons if p.material_index==0]
def stats(fs,tag):
    nz=[abs((mw.to_3x3()@p.normal).normalized().z) for p in fs]; ar=sum(p.area for p in fs)
    cs=[mw@p.center for p in fs]
    print('P300B',tag,len(fs),'area',round(ar,1),'vertical(nz<0.3)',sum(1 for z in nz if z<0.3),
      'x',round(min(c.x for c in cs),1),round(max(c.x for c in cs),1),'y',round(min(c.y for c in cs),1),round(max(c.y for c in cs),1),flush=True)
stats(f0,'slot0'); stats(f1,'slot1')
# cluster slot1 by 5 m cells
cell=collections.Counter((int((mw@p.center).x//5)*5,int((mw@p.center).y//5)*5, abs((mw.to_3x3()@p.normal).normalized().z)<0.3) for p in f1)
print('P300B cells',sorted(cell.items())[:40],flush=True)
print('P300B mods',[(m.type,m.name) for m in o.modifiers],flush=True)
os._exit(0)
