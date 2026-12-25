"""The two cuts of "night": `NIGHT_CUT=tall` in the environment chooses the vertical one (1080 x 1920), else the wide one.

A cut has its own shots, end card, blade and drops. `REF` is the height of picture at which a pixel of the look (blur, drop, halo) is one pixel.
"""

import os

TALL = os.environ.get("NIGHT_CUT", "wide") == "tall"
SHOTS = "shots_tall.json" if TALL else "shots.json"
CARDS = "cards_tall" if TALL else "cards"
WORK = "night_tall" if TALL else "night"  # the folder of its pictures
REF = 1420 if TALL else 804
DROPS = 1150 if TALL else 1500  # on the glass at a time
DEFOCUS = (34, 27) if TALL else (26, 19)  # the opening: from, less by
ROUGH = (0.80, 0.7, 0.3, 1.5) if TALL else (0.75, 1.3, 0.12, 1.8)  # the lit cloud's unevenness
# the blade: shares of width/height; degrees from straight up, + to the right; UNVERIFIED as any real car's
WIPER = (
    dict(pivot=(0.44, 1.17), reach=1.10, rest=76.0, end=-66.0)
    if TALL
    else dict(pivot=(0.36, 1.62), reach=1.62, rest=74.0, end=-63.0)
)


def height(w):
    return w * 16 // 9 if TALL else 2 * round(w * 804 / 1920 / 2)


def lens(w, h):
    """How far a drop looks to the side and up for a slope of 1, in pixels."""
    return (w * 0.75, h * 0.50) if TALL else (h * 0.80, h * 0.62)


def sizes(w):
    """What has a size in pixels in the viewer, against a picture 960 wide: rain; stars and far lamps."""
    k = height(w) / 710 if TALL else w / 960
    return dict(rain=k, dots=k * 0.74 if TALL else k)
