"""CHAIN: trees that stood in a building or pushed their crown through its wall (#243).

The trees come from the LiDAR canopy, which puts a crown's top within a few metres. Each move is the shortest one
(0.5 m steps) that takes at least 99.8 % of the tree's points out of every roof's outline and leaves the trunk on soft
ground, 1 m off paving and clear of other trunks; z follows the ground. The new places are UNVERIFIED.
"""

import bpy

FT_GONE = (
    "T_PinOak_L1_0021",  # inside Russ Hall
    "T_RedMaple_L1_0023",  # inside Russ Hall
    "T_LondonPlane_L1_0649",  # 25 m under the ground by Stone Hall
    "T_SugarMaple_L1_0654",  # 25 m under the ground by Stone Hall
)
FT_MOVE = {
    "T_PinOak_L1_0205": (-0.65, -2.41, -0.24),
    "T_PinOak_L1_0212": (-0.39, -1.45, -0.32),
    "T_RedMaple_L1_0312": (3, 0, -0.14),
    "T_SugarMaple_L1_0204": (1.25, -2.17, -0.14),
    "T_LondonPlane_L1_0018": (3.7, 1.5, -0.45),
    "T_PinOak_L1_0056": (4.35, 1.16, -0.83),
    "T_RedMaple_L1_0080": (3.9, -2.25, -0.67),
    "T_SugarMaple_L1_0440_moved_ws331_UNVERIFIED": (0.39, 1.45, -0.01),
    "T_SugarMaple_L1_0487": (3, 0, 0.29),
    "T_LondonPlane_L1_0527": (-3.9, 2.25, -0.1),
    "T_RedMaple_L1_0520": (2.6, 1.5, 0.23),
    "T_RedMaple_L1_0513_moved_ws332_UNVERIFIED": (3.86, -1.04, -0.22),
    "T_RedMaple_L1_0517": (5, 0, -0.26),
    "WM_south_wood_tree_01_UNVERIFIED": (1.73, 1, -0.02),
    "TL_tree_095_UNVERIFIED": (0.39, 1.45, 0.55),
    "TL_tree_084_UNVERIFIED": (1.73, 1, -1.04),
    "TL_tree_096_UNVERIFIED": (3.38, 0.91, 1.23),
    "TL_tree_058_UNVERIFIED": (3.86, -1.04, -2.19),
    "TL_tree_034_UNVERIFIED": (1.3, -0.75, -0.99),
    "TL_tree_064_UNVERIFIED": (2.12, 2.12, 0.11),
    "TL_tree_115_UNVERIFIED": (0, -1.5, 0.08),
}

for ft_n in (*FT_GONE, *FT_MOVE):
    if ft_n not in bpy.data.objects:
        raise SystemExit(f"FTREES missing {ft_n}")
for ft_n in FT_GONE:
    bpy.data.objects.remove(bpy.data.objects[ft_n], do_unlink=True)
for ft_n, ft_d in FT_MOVE.items():
    ft_o = bpy.data.objects[ft_n]
    ft_o.location = [a + b for a, b in zip(ft_o.location, ft_d, strict=True)]
    if not ft_n.endswith("_UNVERIFIED"):
        ft_o.name = f"{ft_n}_moved_ws444_UNVERIFIED"
print(f"FTREES moved {len(FT_MOVE)} trees, removed {len(FT_GONE)}")
