# ws359 — CCIS E face first bay: tall red group gets its own higher eave and a true arched top (photo 09)
Start: main ws358a (6b06c5d4…f71d). Backup montclair_state_pre_20261211ws359.blend = ws358a (cmp checked). PR #412 (ws358) merged 12:35 AM ET first.
Evidence: photo 09 full-res crop (arch 2.70 m = ~325 px): two eave levels; over the tall group the soffit at the wall is ~0.75 m above the left part's, brackets at both ends;
the 4th-floor arch crown is ~0.5 m above the left heads (spring ~0.25 m below them, rise 0.75), thin cream moulding round it.
1. Probes (lowload328): insp359a (glass in the opening: QG_CCIS_glass_pale_reflective_photo at u 17.029), insp359b/c/d (ray casts: a proud stucco head band v 9.67-20.52, z 154.03-154.29 crossed the arch).
2. Build: CHAIN="ws359/f359a.py" OUTN=montclair_state_ws359a.blend IDS=none bash scripts/ws359/run359.sh   (ws359a = MAIN)
   f359a: left eave and ws358 band cut back to v 16.15 (v 19.95 bracket removed); ws355 F4 arch pieces removed; head band ended at v 16.15;
   new WS359_CCIS_E_bay_tall_group_raised_eave_arch_PH09_UNVERIFIED: stucco band v 16.15-20.30 up to the new soffit (155.20) with the arch cut out (crown 154.72, R 1.59),
   glass in the arch down to the spring, red intrados strip, 3 mullions, cream moulding, eave slab (fascia 0.40) with curved brackets at v 16.40 and 19.95, stucco cheek at the step;
   roof eave behind the right part ramped up (u 15.2-17.2); coping under the right slab removed (lifting it left sheared faces under the soffit).
3. WIPs: TAGM=ws359a bash scripts/ws359/wip359.sh (same 4 views; extra359.json = extra358 + WS359).
4. Tile t_0_1: chunks.json t_0_1 + WS359 name (453 -> 454), build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws359a GATE=3000.
UNVERIFIED: the 0.75 m step, fascia, crown height, moulding size, the step position v 16.15.
Revert: copy montclair_state_pre_20261211ws359.blend back to montclair_state.blend.
