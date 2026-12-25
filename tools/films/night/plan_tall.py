"""Writes shots_tall.json: the 13 shots of the tall "Night drive". Cameras: [east, north, height of the road]; the eye is 1.35 m over it."""

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = json.load(open(HERE / "shots.json"))
old = {s["name"]: s for s in W["shots"]}
eye = lambda P: [[e, n, round(g + 1.35, 2)] for e, n, g in P]


def shot(name, first, frames, pos, aim, fov, time="06:05", wipes=(), **k):
    q = dict(
        name=name,
        bars=frames // 64,
        first=first,
        frames=frames,
        pos=pos,
        aim=aim,
        fov=fov,
        ends=k.pop("ends", [1, 1]),
        time=f"2026-11-07T{time}:00Z",
        weather=k.pop("weather", {"set": "rain", "amount": 1}),
        wipes=list(wipes),
    )
    q.update(k)
    return q


rain = lambda **k: dict(base="rain", **k)
bridge = lambda st, z: [
    [round(-245.34 + 0.9165 * a + 0.4 * b, 2), round(457.35 - 0.4 * a + 0.9165 * b, 2), z]
    for a, b in st
]  # along the road bridge and to its north side, over the rails
B = -271, 549
far = lambda dist, beta, z: [
    round(B[0] - dist * math.sin(math.radians(beta)), 1),
    round(B[1] - dist * math.cos(math.radians(beta)), 1),
    z,
]
S = [
    shot(
        "glass",
        0,
        128,
        eye([[-265.5, -303, 117.45], [-262.6, -294, 117.75]]),
        [[0, 15, 6], [1, 15.5, 5.5]],
        52,
        "06:00",
        fade_in=[0, 40],
        extra=12,
        grade=rain(glass=1.0, defocus=34, gain=0.75, shutter=0.0, seed=11, sodium=0.4, mirror=1.3),
    ),
    shot(
        "avenue",
        128,
        128,
        eye(
            [
                [-223.6, -184.6, 123.2],
                [-222.7, -181.6, 123.42],
                [-217.9, -167.9, 124.15],
                [-213.4, -154.1, 125.07],
                [-209.3, -140.2, 125.98],
                [-207.1, -132.8, 126.35],
            ]
        ),
        [[0, 19, 9], [1, 13, 11]],
        54,
        "06:02",
        (128, 192),
        cut="wiper",
        grade=rain(glass=0.7, wiper=True, beam=0.35, seed=18, gain=0.8, sodium=0.6, mirror=1.7),
    ),
    shot(
        "window",
        256,
        64,
        eye([[-210.4, -67.4, 127.75], [-214.8, -66.3, 127.65], [-219, -65.1, 127.4]]),
        [[0, -10, 19], [1, -13, 21]],
        58,
        "06:03",
        grade=rain(glass=0.35, wet=0.6, gain=0.0, seed=25, sodium=0.6),
    ),
    shot(
        "clock",
        320,
        128,
        eye([[-55, 385, 140.29], [-60, 378, 140.35], [-72, 364, 140.6], [-80, 355, 140.92]]),
        [[0, 216, 14.5], [1, 214.5, 24]],
        [[0, 50], [1, 44]],
        "06:05",
        (320, 384),
        extra=12,
        grade=rain(glass=0.7, wiper=True, beam=0.3, gain=0.9, seed=32, sodium=0.6, mirror=1.6),
    ),
    shot(
        "rails",
        448,
        64,
        old["rails"]["pos"],
        [[0, 5, 8], [1, 7, 8.5]],
        56,
        "06:23",
        (448,),
        cut="wiper",
        train={"second": 91361.6, "rate": 1},
        grade=rain(gain=2.1, glass=0.6, wiper=True, beam=1.0, seed=39, sodium=1, mirror=2.4),
    ),
    shot(
        "train",
        512,
        64,
        old["train"]["pos"],
        [[0, -42, 1], [1, -34, 1.5]],
        46,
        "06:23",
        train={"second": 91364.2, "rate": 1},
        grade=rain(gain=1.7, glass=0.35, seed=46, sodium=1, mirror=3.0),
    ),
    shot(
        "tail",
        576,
        64,
        bridge([(0.0, 6.7), (0.8, 6.7)], 126.45),
        [[0, 24, -17], [1, 24.5, -14]],
        58,
        "06:23",
        (576,),
        train={"second": 91387.3, "rate": 1},
        grade=rain(gain=2.2, glass=0.7, wiper=True, seed=53, sodium=1, mirror=2.4),
    ),
    shot(
        "carparc",
        640,
        64,
        eye([[13.5, 493.5, 126.22], [18, 506, 126.05], [22.6, 518, 125.9]]),
        [[0, -4, 19], [1, -20, 24]],
        60,
        "06:35",
        grade=rain(gain=0.5, glass=0.6, seed=60, sodium=0.6, mirror=1.5),
    ),
    shot(
        "home",
        704,
        64,
        eye([[144, 562, 135.0], [145.3, 568.5, 134.65], [146.5, 575, 134.3]]),
        [[0, -19, 14], [1, -29, 16]],
        [[0, 58], [1, 62]],
        "06:38",
        grade=rain(glass=0.35, gain=0.5, seed=67, mirror=1.3),
    ),
    shot(
        "tower",
        768,
        128,
        eye(
            [[-343.3, 406.6, 122.74], [-339, 420, 122.72], [-328, 452, 122.68], [-316, 485, 123.0]]
        ),
        [[0, 27.5, 23], [1, 34, 43]],
        [[0, 56], [1, 84]],
        "06:40",
        beacon=True,
        ends=[1, 0.7],
        flash=old["tower"]["flash"],
        grade=rain(glass=1.1, beam=0.9, cloud=[185, 30, 1.2], seed=74, gain=0.9, sodium=0.5),
    ),
    shot(
        "diner",
        896,
        64,
        [[-0.2, 348.6, 141.2], [-1, 349.6, 141.2]],
        [[0, -42, 13], [1, -42.5, 13.5]],
        56,
        "06:42",
        (896,),
        beacon=True,
        ends=[1, 0.4],
        weather={"set": "overcast", "amount": 1, "after": "rain"},
        grade=rain(glass=0.9, wiper=True, gain=0.75, seed=81),
    ),
]
clear = dict(weather={"set": "clear"}, near=10, high=True, beacon=True, hold=[-271, 549, 200])
ease = lambda t: t * t * t * (t * (6 * t - 15) + 10)
a, b, R = (157, 38), (125.6, 6.6), [i / 24 for i in range(25)]
u = [ease(min(1, max(0, (t - 0.05) / 0.83))) for t in R]
S += [
    shot(
        "stars",
        960,
        128,
        [far(1420, 125, 204), far(1400, 125, 205)],
        [
            [round(t, 5), round(a[0] + (b[0] - a[0]) * k, 4), round(a[1] + (b[1] - a[1]) * k, 4)]
            for t, k in zip(R, u, strict=True)
        ],
        [[0, 56], [0.1, 56], [0.9, 21], [1, 21]],
        "06:45",
        ends=[0.5, 0.05],
        grade=dict(base="clear", seed=88, stars=1.7),
        **clear,
    ),
    shot(
        "end",
        1088,
        128,
        [far(1400, 125, 205), far(1388, 125, 206)],
        [[0, 125.6, 6.6], [1, 125.6, 6.6]],
        21,
        "06:45",
        ends=[0.05, 1],
        grade=dict(base="clear", seed=95),
        **clear,
    ),
]
W["shots"] = S
W.update(width=1080, height=1920)
json.dump(W, open(HERE / "shots_tall.json", "w"), indent=1)
