# ws401 f401g (run after f401a-f): with f401f only em_ringforce faces show tile, so the west hip pavilion's tile ended in a
# ragged face-by-face edge where its sloped faces had never been forced. Force tile on every sloped face (0.3<nz<0.97)
# inside the two tile pavilions of the 2020 ortho (keep_tile from f401a, grown by 1.0 m).
import bpy, numpy as np
U=np.array([0.9777832367586061,-0.20961856290382183]); V=np.array([0.20961856290382183,0.9777832367586061])
def keep_tile(u,v,g=1.0): return ((v>87.3-g)&(u<13.8+g)) | ((u<-5.6+g)&(v>61.5-g)&(v<75.3+g))
o=bpy.data.objects['Life Hall roof (LiDAR)']; me=o.data; mw=o.matrix_world; n3=mw.to_3x3()
rf=me.attributes['em_ringforce']; assert rf.domain=='FACE'
n=0
for p in me.polygons:
    nz=abs((n3@p.normal).normalized().z)
    if not (0.3<nz<0.97) or rf.data[p.index].value>0: continue
    c=mw@p.center; u=float(np.array(c[:2])@U); v=float(np.array(c[:2])@V)
    if keep_tile(u,v): rf.data[p.index].value=1; n+=1
me.update()
print('F401G forced tile faces',n,flush=True)
