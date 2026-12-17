# ws401 f401a: Life Hall perimeter roof band. Evidence (2020 NJOGIS ortho, data/ortho2020.png): the north pavilion hip
# (v > ~88) and the west hip pavilion (u < ~-5.6, v 62..75) are red tile; the sloped perimeter band around the main flat
# roof is the same pale colour as the flat membrane roof (session ej, Oct 21: "Life Hall left alone (ortho 16% red)").
# ws19-era roofforce set em_ringforce=1 on all sloped faces, so the pale band rendered as red tile with a stepped inner
# edge. This clears em_ringforce on the pale band's slope faces (original kept in ws401_orig_ringforce) and removes the
# 'Life Hall hip + ridge cap tiles' faces that run along the inner edge of that band (caps on the two tile hips kept).
import bpy, bmesh, numpy as np
U=np.array([0.9777832367586061,-0.20961856290382183]); V=np.array([0.20961856290382183,0.9777832367586061])
def keep_tile(u,v): return ((v>87.3)&(u<13.8)) | ((u<-5.6)&(v>61.5)&(v<75.3))
o=bpy.data.objects['Life Hall roof (LiDAR)']; me=o.data; mw=o.matrix_world
assert me.users==1
rf=me.attributes['em_ringforce']; print('F401A ringforce domain',rf.domain,flush=True)
orig=[d.value for d in rf.data]
# original values kept in the pre-ws401 backup (= ws400z); no attribute copy (attributes.new returned empty data)
n3=mw.to_3x3(); clear_faces=0
if rf.domain=='POINT':
    touch_keep=set(); touch_clear=set()
    for p in me.polygons:
        nz=abs((n3@p.normal).normalized().z)
        if not (0.3<nz<0.97): continue
        c=mw@p.center; u=float(np.array(c[:2])@U); v=float(np.array(c[:2])@V)
        (touch_keep if keep_tile(u,v) else touch_clear).add(p.index)
    vk=set(); vc=set()
    for p in me.polygons:
        if p.index in touch_keep: vk.update(p.vertices)
        elif p.index in touch_clear: vc.update(p.vertices)
    n=0
    for i in vc-vk:
        if rf.data[i].value>0: rf.data[i].value=0; n+=1
    print('F401A ringforce cleared verts',n,'of',len(rf.data),flush=True)
else:
    n=0
    for p in me.polygons:
        nz=abs((n3@p.normal).normalized().z)
        if not (0.3<nz<0.97): continue
        c=mw@p.center; u=float(np.array(c[:2])@U); v=float(np.array(c[:2])@V)
        if not keep_tile(u,v) and rf.data[p.index].value>0: rf.data[p.index].value=0; n+=1
    print('F401A ringforce cleared faces',n,flush=True)
# caps
c=bpy.data.objects['Life Hall hip + ridge cap tiles']; cm=c.data; cw=c.matrix_world
assert cm.users==1
bm=bmesh.new(); bm.from_mesh(cm)
drop=[]
for f in bm.faces:
    cc=cw@f.calc_center_median(); u=float(np.array(cc[:2])@U); v=float(np.array(cc[:2])@V)
    if not keep_tile(u,v): drop.append(f)
nd=len(drop)
bmesh.ops.delete(bm,geom=drop,context='FACES')
loose=[vt for vt in bm.verts if not vt.link_faces]
bmesh.ops.delete(bm,geom=loose,context='VERTS')
bm.to_mesh(cm); bm.free(); cm.update()
print('F401A cap faces removed',nd,'left',len(cm.polygons),flush=True)
o['mx_note_ws401']='ws401: pale perimeter band (2020 ortho) no longer forced red tile; inner-edge cap tiles removed; tile kept on N hip pavilion and W hip pavilion'
print('F401A done',flush=True)
