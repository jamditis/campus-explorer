import bpy
from mathutils import Vector
o=bpy.data.objects['WS339_Cole_addition_E_service_panel_UNVERIFIED']; me=o.data
vs=[o.matrix_world@v.co for v in me.vertices]
print('BB',[round(min(v[i] for v in vs),2) for i in range(3)],[round(max(v[i] for v in vs),2) for i in range(3)])
f=[p for p in me.polygons if p.material_index==1][:6]
for p in f: print('F',p.index,tuple(round(c,2) for c in p.normal),[tuple(round(c,3) for c in me.vertices[i].co) for i in p.vertices])
big=max([p for p in me.polygons if p.material_index==3],key=lambda p:p.area); print('BACK',tuple(round(c,2) for c in big.normal),round(big.area,2))
