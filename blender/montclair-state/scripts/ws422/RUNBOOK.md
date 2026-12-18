# ws422 — Feliciano School of Business rooftop architecture fix

## Problem
Visual inspection against 2020 NJOGIS ortho (`data/ortho2020.png`) showed two major architectural errors on Feliciano School of Business's active rooftop meshes (`PN_Feliciano_hip_roof_1..6_UNVERIFIED`):
1. `PN_Feliciano_hip_roof_2_UNVERIFIED` and `PN_Feliciano_hip_roof_4_UNVERIFIED` modeled the two central white rooftop mechanical penthouses (AHUs) as red terracotta hip pyramids sitting in the middle of the flat membrane deck.
2. `PN_Feliciano_hip_roof_3_UNVERIFIED` (NW) was an oversized wide hip blob colliding with the north AHU, while `hip_1` (SW) and `hip_6` (N) were disconnected small red hip pillows with gaps between them and no continuous south/west/north perimeter hip band.

## Steps
1. `f422b.py` via `run422.sh` (`merge208.py`):
   - Replaced `PN_Feliciano_hip_roof_2_UNVERIFIED` and `PN_Feliciano_hip_roof_4_UNVERIFIED` with two crisp white stucco/membrane rectangular mechanical penthouses (AHUs, z=161.30..165.25 m) plus a low stucco equipment screen well matching the 2020 ortho.
   - Rebuilt `PN_Feliciano_hip_roof_3_UNVERIFIED` as a crisp NW corner terracotta hip tower (z=161.30..165.25 m), `PN_Feliciano_hip_roof_6_UNVERIFIED` as a clean North perimeter terracotta hip band, and `PN_Feliciano_hip_roof_1_UNVERIFIED` as a continuous L-shaped West+South perimeter terracotta hip band joining the NW tower cleanly.
   - Preserved all object names, material slots, SE/NE corner towers (`hip_0`, `hip_5`), and all rooftop RTUs/drains/vents.
2. `rend422.py`: rendered 4 WIP views (aerial SE, aerial NW, eye-level SW, close-up roof) with terrain modifiers ON; verified clean against `SELF_REVIEW.md`.
