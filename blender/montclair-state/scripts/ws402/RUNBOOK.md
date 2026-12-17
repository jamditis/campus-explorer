# ws402 runbook (Dec 16, 4:33-~4:55 PM ET)
Goal: Life Hall's pale sloped roof band read as a rounded, lumpy strip whose line against the flat top stair-stepped (scan triangles straddling the crease). Joe's Dec 14 rule: clean believable forms.
1. geo402a.py (python + shapely): roof outline from material-0 faces (simplified 0.15 m, 3397 m2), slope fit with eave z fixed: Z0 145.37, K 0.705, flat top ZT 147.74, band width 3.36 m (resid p50 0.01 m). fit402.json, lh402a_z.json.
2. f402a.py (heights + flat shading only): render almost identical to ws401h. Heights were already close to a straight slope; the sawtooth is topology.
3. geo402b.py (SNAPF=0.85, SNAP 0.42 m): verts within SNAP of the crease line (outline offset in by W, mitred) moved onto it at ZT; band verts to the straight slope (only if within 0.4 m); verts up to 1.5 m inside the crease levelled to ZT. Pavilion tile boxes (N: v>87.3,u<13.8; W: u<-5.6, 61.5<v<75.3) and eave/soffit/barrel verts untouched. lh402b_xyz.json, 670 snapped, 3005 sloped/levelled.
4. f402b.py: applies lh402b_xyz.json (world -> local) and flat-shades material-0 faces outside the pavilion boxes. Built ws402b (SNAPF 0.55) and ws402c (0.85); ws402c promoted.
Build: CHAIN="ws402/f402b.py" INF=$PWD/montclair_state.blend OUTN=montclair_state_ws402c.blend bash scripts/ws401/run401.sh (after SNAPF=0.85 python3 scripts/ws402/geo402b.py; input dump /workspace/ws401tmp/lh401.json from ws400z, roof topology unchanged).
Renders: scripts/ws402/r402.sh ONLY=1 close-up W band from W above, 2 SW high, 3 E side eye, 4 W side eye from the W lawn (EZ=138.5; first working west eye-level camera). WIPs via scripts/ws401/r401.sh ONLY=178b.
Main = ws402c, sha256 a10e204829f5315478583d5e666ff9c8a92b5cca252ac3c265785f39568e9694, 339,434,806 B, promoted 4:42:51 PM ET; backup montclair_state_pre_20261216ws402.blend (= ws401h, cmp OK).
Tiles: t_0_0 export (export402.log EXIT 0), branch ws402-life-hall-roof-band (cf54622) pushed in ce-ws339; PR left to the parent.
