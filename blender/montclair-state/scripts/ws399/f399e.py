# TRIED AND DROPPED in ws399, not applied to main (trial renders/test/20261214-1858 f399ef smeared the lower windows). Kept for the record.
# ws399 f399e: Memorial Auditorium walls raised by ws398 (f398a) carried the window texture up past their old tops, so the
# house and stage tower showed an extra top row of windows where the 1970 slide (refs/msu_digitalcommons/
# memorial_auditorium_1970_slide1088_preview.jpg) shows blank wall (renders/test/20261214-1845). Each wall quad whose two top
# vertices were raised by more than 0.5 m is split at the old top height: the lower part keeps the facade texture with its
# original UVs at the old top; the part above keeps the same stucco but its 'facade' V runs from 16.6 m up (the shader
# draws windows only below the object's win_top = 16.07 m), so it reads as blank wall.
import bpy, bmesh, json
G=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws398/ma398a_geom.json'))
ed={i:(z,zo) for i,z,zo in G['walls'] if z-zo>0.5}
o=bpy.data.objects['Memorial Auditorium walls']; me=o.data
WT=o['win_top']; mw=o.matrix_world
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
uvs=bm.loops.layers.uv[:]
todo=[]
for f in bm.faces:
    vs=[l.vert for l in f.loops]
    tops=[v for v in vs if v.index in ed]
    if len(f.loops)==4 and len(tops)==2: todo.append(f)
n=0; skip=0
for f in todo:
    loops=list(f.loops)
    pairs=[]
    for l in loops:
        v=l.vert
        if v.index not in ed: continue
        znew,zold=ed[v.index]
        # the bottom loop below this top: an edge neighbour in the face with the same xy
        for l2 in (l.link_loop_next,l.link_loop_prev):
            b=l2.vert
            if b.index not in ed and (b.co.xy-v.co.xy).length<0.02 and b.co.z<v.co.z: pairs.append((l,l2,znew,zold)); break
    if len(pairs)!=2 or any(zold<=l2.vert.co.z+0.05 for l,l2,znew,zold in pairs): skip+=1; continue
    newv=[]
    for l,l2,znew,zold in pairs:
        t=(zold-l2.vert.co.z)/(v_z:=l.vert.co.z-l2.vert.co.z)
        e=bm.edges.get((l.vert,l2.vert))
        # edge_split(edge, vert, fac): new vert at fac along edge from vert
        nv=bmesh.utils.edge_split(e,l2.vert,t)[1]
        newv.append((nv,l,l2,t))
    res=bmesh.utils.face_split(f,newv[0][0],newv[1][0])
    if res[0] is None: skip+=1; continue
    fa,fb=f,res[0]
    up=fa if sum(v.co.z for v in fa.verts)>sum(v.co.z for v in fb.verts) else fb
    lo=fb if up is fa else fa
    zo=min(zold for l,l2,znew,zold in pairs)
    for fl in up.loops:
        for uv in uvs: fl[uv].uv.y=WT+0.5+max(0.0,(mw@fl.vert.co).z-zo)
    # loops on the new verts in the lower face: UV lerp bottom->top at t (texture keeps its scale at the old top)
    for nv,l,l2,t in newv:
        for uv in uvs:
            ub=None; ut=None
            for fl in lo.loops:
                if fl.vert==l2.vert: ub=fl[uv].uv.copy()
            for fl in up.loops:
                if fl.vert==l.vert: ut=fl[uv].uv.copy()
            if ub is None or ut is None: continue
            for fl in nv.link_loops:
                fl[uv].uv=ub+(ut-ub)*t
    n+=1
bm.to_mesh(me); bm.free(); me.update()
print('F399E split',n,'raised wall quads at their old tops; skipped',skip,'of',len(todo),'(upper parts facade V from win_top+0.5 =',round(WT+0.5,2),')',flush=True)
