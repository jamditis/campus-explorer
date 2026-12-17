# ws401 f401e (run after f401a-d): red blotches stayed on the east band in ws401d. em_ringforce is per vertex; f401a only
# cleared vertices of 0.3<nz<0.97 faces, so vertices shared with steeper or flatter faces kept 1 and the interpolated
# value painted irregular tile patches. Clear em_ringforce on every vertex outside the two tile pavilions (keep_tile from
# f401a, grown by 0.5 m), whatever the face slope.
import bpy, numpy as np
U=np.array([0.9777832367586061,-0.20961856290382183]); V=np.array([0.20961856290382183,0.9777832367586061])
def keep_tile(u,v,g=0.5): return ((v>87.3-g)&(u<13.8+g)) | ((u<-5.6+g)&(v>61.5-g)&(v<75.3+g))
o=bpy.data.objects['Life Hall roof (LiDAR)']; me=o.data; mw=o.matrix_world
rf=me.attributes['em_ringforce']; print('F401E domain',rf.domain,flush=True)
n=0; left=0
if rf.domain=='POINT':
    for i,vt in enumerate(me.vertices):
        p=mw@vt.co; u=float(np.array(p[:2])@U); v=float(np.array(p[:2])@V)
        if rf.data[i].value>0:
            if keep_tile(u,v): left+=1
            else: rf.data[i].value=0; n+=1
else:
    for p in me.polygons:
        c=mw@p.center; u=float(np.array(c[:2])@U); v=float(np.array(c[:2])@V)
        if rf.data[p.index].value>0:
            if keep_tile(u,v): left+=1
            else: rf.data[p.index].value=0; n+=1
me.update()
print('F401E cleared',n,'kept',left,flush=True)
