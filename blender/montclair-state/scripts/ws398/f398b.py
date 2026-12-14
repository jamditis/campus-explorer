# ws398 f398b: keep the Memorial Auditorium wall texture (windows) undistorted after f398a moved wall tops:
# each moved top loop's UV is rescaled along its quad's vertical so texels per metre stay as before (windows stay put, no stretch).
import bpy, json
G=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws398/ma398a_geom.json'))
Wo=bpy.data.objects['Memorial Auditorium walls']; me=Wo.data; mw=Wo.matrix_world
ed={i:(z,zo) for i,z,zo in G['walls']}
print('F398B uv layers',[u.name for u in me.uv_layers],flush=True)
n=0
for uvl in me.uv_layers:
    for p in me.polygons:
        L=list(p.loop_indices); vs=[me.loops[l].vertex_index for l in L]
        ws=[mw@me.vertices[v].co for v in vs]
        for k,l in enumerate(L):
            v=vs[k]
            if v not in ed: continue
            znew,zold=ed[v]
            # bottom loop under this top loop (same xy, lowest z)
            cand=[j for j in range(len(L)) if j!=k and (ws[j].xy-ws[k].xy).length<0.02]
            if not cand: continue
            j=min(cand,key=lambda j:ws[j].z); zb=ws[j].z
            if zold-zb<0.05: continue
            ub=uvl.data[L[j]].uv.copy(); ut=uvl.data[l].uv.copy()
            uvl.data[l].uv=ub+(ut-ub)*((znew-zb)/(zold-zb)); n+=1
me.update(); print('F398B top loops rescaled',n,flush=True)
