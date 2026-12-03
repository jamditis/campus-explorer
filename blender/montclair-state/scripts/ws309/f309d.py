# ws309 f309d (merge208 CHAIN, on ws309c): Codex P1 on #366 — the handrails, their posts and the mouth grate sit where the
# UNVERIFIED lane widths and mouth position put them, so their object (and mesh) names get the UNVERIFIED marker too. Rename only.
import bpy
TAG='F309D'; n=0
for o in list(bpy.data.objects):
    if o.name.startswith(('WS309_Kasser_ADA_ramp_EW_handrail_','WS309_Kasser_ADA_ramp_EW_mouth_drain_grate')) and 'UNVERIFIED' not in o.name:
        new=o.name+'_UNVERIFIED'; assert len(new)<=63, new
        o.name=new; o.data.name=new; n+=1
print(TAG,'renamed',n,sorted(o.name for o in bpy.data.objects if o.name.startswith('WS309')))
