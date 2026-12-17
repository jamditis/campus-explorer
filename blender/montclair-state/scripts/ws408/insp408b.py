# ws408 inspect (no save): roof drape faces near the wing's east line s=-169.37 that are neither flat top/low nor vertical
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
K=0.07; S0=-169.37
o=bpy.data.objects['Dickson Hall roof (LiDAR)']; me=o.data
import collections
cnt=collections.Counter()
for p in me.polygons:
    vs=[me.vertices[i].co for i in p.vertices]; c=sum(vs,Vector())/len(vs)
    if abs(c.x-K*c.y-S0)<2.5 and 77<c.y<161:
        zs=[v.z for v in vs]
        kind='top' if min(zs)>152 else 'low' if max(zs)<146 else 'vert' if abs(p.normal.z)<0.3 else 'slope'
        cnt[kind]+=1
        if kind!='top' and kind!='low' or (kind=='low' and c.x-K*c.y-S0<0) or (kind=='top' and c.x-K*c.y-S0>0):
            print('I408B %s c %.2f %.2f ds %.2f z %s nz %.2f A %.2f mi %d'%(kind,c.x,c.y,c.x-K*c.y-S0,' '.join('%.2f'%z for z in zs),p.normal.z,p.area,p.material_index))
print('I408B counts',dict(cnt))
