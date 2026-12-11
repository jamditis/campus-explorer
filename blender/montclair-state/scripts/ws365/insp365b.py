# ws365 insp365b (read-only): dump CCIS LiDAR roof faces (world xy polygon, z, nz, material, min roofc alpha) for an ortho overlay.
import bpy, json
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world; R=mw.to_3x3()
names=[m.name if m else None for m in me.materials]; a=me.attributes['roofc']
W=[mw@v.co for v in me.vertices]; out=[]
for f in me.polygons:
    nz=(R@f.normal).normalized().z
    out.append(dict(i=f.index,p=[(round(W[i].x,2),round(W[i].y,2),round(W[i].z,2)) for i in f.vertices],nz=round(nz,3),m=names[f.material_index],al=round(min(a.data[i].color[3] for i in f.vertices),3)))
json.dump(out,open('/workspace/nj-scenes/montclair-state/scripts/ws365/ccis_roof_faces.json','w'))
print('DUMP',len(out))
