# ws365 insp365a (read-only): CCIS LiDAR roof — flat top extent/heights in the bay frame, slope faces by material and side, flat/slope boundary.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world; R=mw.to_3x3()
names=[m.name if m else None for m in me.materials]; print('MATS',names, 'faces',len(me.polygons),'verts',len(me.vertices))
from collections import Counter
c=Counter(); flat=[]; 
for f in me.polygons:
    u,v,z=uvz(mw@f.center); nz=(R@f.normal).normalized().z
    cls='flat' if nz>=0.97 else ('slope' if nz>0.6 else ('steep' if nz>0.1 else 'wall/down'))
    side='W' if u< -1 else 'E'
    c[(names[f.material_index],cls,side)]+=1
    if cls=='flat' and names[f.material_index]=='Roof_tile_or_membrane': flat.append((u,v,z,f.area))
for k,n in sorted(c.items(),key=str): print('C',k,n)
import statistics as st
us=[a[0] for a in flat]; vs=[a[1] for a in flat]; zs=[a[2] for a in flat]
print('FLAT n',len(flat),'area %.1f'%sum(a[3] for a in flat),'u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f med %.2f'%(min(us),max(us),min(vs),max(vs),min(zs),max(zs),st.median(zs)))
# z histogram of flat faces
h=Counter(round(z*2)/2 for z in zs); print('FLATZ',sorted(h.items()))
# flat area by v-band: u extent of flat faces at z>median-0.5
for v0 in range(-5,60,5):
    sel=[a for a in flat if v0<=a[1]<v0+5 and a[2]>st.median(zs)-1.0]
    if sel: print('VBAND %3d u %.2f..%.2f n %d zmax %.2f'%(v0,min(a[0] for a in sel),max(a[0] for a in sel),len(sel),max(a[2] for a in sel)))
for u0 in range(-25,25,5):
    sel=[a for a in flat if u0<=a[0]<u0+5 and a[2]>st.median(zs)-1.0]
    if sel: print('UBAND %3d v %.2f..%.2f n %d'%(u0,min(a[1] for a in sel),max(a[1] for a in sel),len(sel)))
vz=[uvz(mw@v.co) for v in me.vertices]; print('ALL u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(min(a[0] for a in vz),max(a[0] for a in vz),min(a[1] for a in vz),max(a[1] for a in vz),min(a[2] for a in vz),max(a[2] for a in vz)))
# other objects named WS36* near CCIS
for o in bpy.data.objects:
    if o.name.startswith(('WS363','WS364','WS358','WS356','WS359','WS360','WS361','WS362')): print('OBJ',o.name,o.type)
