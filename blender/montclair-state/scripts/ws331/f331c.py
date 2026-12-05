# ws331 f331c (on ws331b): Codex review on PR #385 — the three trees moved off walls in f331a have inferred positions, so their
# object names now carry _UNVERIFIED (AGENTS.md). _OFF keys follow the rename so terrain modifiers restore.
import bpy
TAG='F331C'; OB=bpy.data.objects
for n in ['T_PinOak_L1_0028','T_RedMaple_L1_0534','T_SugarMaple_L1_0440']:
    o=OB[n]; new=n+'_moved_ws331_UNVERIFIED'; o.name=new; assert o.name==new, o.name
    _OFF[:]=[((new if on==n else on),mn) for on,mn in _OFF]; print(TAG,'renamed',n,'->',new,flush=True)
