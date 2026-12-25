# The plan of the "loud" film as code; writes shots.json. World metres: x east, y north, z up. UTC. 24 frames a second.
# pos/look: spline keys walked by length; `raw`: pictures to draw (1 = one picture 1.3 times larger, all its motion is made in
# finish); `still`: the scouting picture that proves it. `up`: compass bearing of the frame's upper edge for straight-down views.
import json
import math

OCT, OCT0 = "2026-10-24", "2026-10-26"
B = 10


def down(x, y, z, bearing=0):  # straight down, the frame's upper edge to `bearing`
    a = math.radians(bearing)
    return [round(x + 0.3 * math.sin(a), 3), round(y + 0.3 * math.cos(a), 3), z]


PITCH = (
    -274.65,
    94.65,
    133.6,
)  # centre spot of the soccer field and the turf's height, from the still
GREEN = (-103.5, -56.7, 136.0)  # the rosette in the brick circle of the Alumni Green
LAWN = (-146.0, 191.0, 140.0)  # the round lawn beside Feliciano
YEAR = dict(
    spring="2027-04-24T13:10:00Z",
    summer="2026-07-10T17:30:00Z",
    autumn="2026-10-26T18:40:00Z",
    winter="2027-01-20T18:10:00Z",
)
DAY = dict(
    sunrise="2026-10-24T11:27:00Z",
    noon="2026-10-24T16:40:00Z",
    dusk="2026-10-24T22:06:00Z",
    night="2026-10-24T22:55:00Z",
)

LAWNS = dict.fromkeys(
    ["head_lawn", "spring", "summer", "autumn", "winter", "lawn_night"],
    ([-146, 191, 140], 85, 2048),
)
SHADOW = {
    **LAWNS,
    "quiet": ([-274, 95, 134], 70, 2048),
    "drop": ([-160, 60, 130], 560, 4096),
    "head_green": ([-103.5, -56.7, 136], 45, 2048),
    "head_clock": ([-124, 285, 176], 40, 2048),
    "head_train": ([-17, 1170, 107], 90, 2048),
    "rain": ([-170, -88, 132], 60, 1024),
    "storm": ([-250, 0, 140], 320, 2048),
    "front": ([-17, 1160, 107], 100, 2048),
    "side": ([-62, 912, 108], 90, 2048),
    "field": ([-336, -160, 117], 120, 2048),
    "roofs": ([-90, -96, 145], 120, 2048),
    "sun": ([-560, -45, 130], 330, 4096),
    "window": ([-150, -90, 130], 280, 4096),
    "ar_cole": ([-111, -82, 140], 70, 2048),
    "ar_gate": ([-241, -262, 120], 35, 2048),
    "ar_kass": ([-179, -77, 132], 35, 2048),
    "ar_amph": ([-167, 8, 132], 60, 2048),
    "ar_run": ([-178, -85, 132], 40, 2048),
    "lamps": ([-130, 30, 130], 330, 4096),
    "over": ([-65, 894, 108], 60, 2048),
    "streak": ([-67, 895, 110], 50, 1024),
    "walk": ([-106, -75, 138], 75, 2048),
    "wing": ([-186, -112, 131], 40, 2048),
    "fly": ([-150, -160, 130], 320, 4096),
    "reveal": ([-110, 60, 130], 640, 4096),
    "fr_over": ([158, 1228, 125], 70, 2048),
}
HIGH = {"drop", "storm", "sun", "window", "lamps", "fly", "reveal"}
HOLD = {
    "drop": [-170, 60, 130],
    "storm": [-250, -10, 140],
    "sun": [-500, -84, 130],
    "window": [-170, -90, 130],
    "fly": [-150, -150, 130],
    "reveal": [-170, 100, 130],
}


# how much smaller the ground gets from one frame of the drop to the next (from its camera): the blur of the rise, a shutter open for 0.6 of a frame
RISE = [
    1.402,
    1.702,
    1.388,
    1.266,
    1.201,
    1.16,
    1.133,
    1.112,
    1.097,
    1.084,
    1.074,
    1.066,
    1.059,
    1.053,
    1.048,
    1.044,
    1.04,
    1.036,
    1.033,
    1.03,
]
# the same for the wide cut, whose camera rises on a way of its own and begins with a longer lens
RISE_WIDE = [
    1.499,
    1.879,
    1.464,
    1.318,
    1.242,
    1.195,
    1.163,
    1.14,
    1.121,
    1.107,
    1.095,
    1.086,
    1.078,
    1.071,
    1.064,
    1.059,
    1.054,
    1.049,
    1.045,
    1.042,
]
# The wide cut's lens for each picture that is laid on a circle: the longest one (so the sharpest picture) that still fills
# the frame while the picture is turned and grows. Its circle follows from the tall cut's (`on_wide`).
CIRCLES = {
    "quiet": 28.5,
    **dict.fromkeys([*LAWNS, "roll"], 46.5),
    "head_green": 39.5,
    "head_clock": 4.4,
    "head_train": 10.8,
    "ar_cole": 22,
    "ar_gate": 40,
    "ar_kass": 32,
    "ar_amph": 32,
    "ar_run": 36,
}


def rise(ratios):  # the zoom blur of the drop's first frames
    return [[1.0, round(q**0.6, 3)] for q in ratios]


def on_wide(match, tall_lens, lens):
    """The circle of a match cut in the wide cut. The camera stands at the same place, so the circle (c, r) keeps its angles: it
    grows with the longer lens and takes a smaller share of a wider picture. In the frame it is as high as it is wide in the
    tall cut (R)."""
    nearer = math.tan(math.radians(tall_lens / 2)) / math.tan(math.radians(lens / 2))
    x, y = match["c"]
    side = (
        9 / 16
    ) ** 2 * nearer  # both cuts count in shares: 1080 of 1920 high before, 1920 of 1080 high now
    return dict(
        match,
        c=[round(0.5 + (x - 0.5) * side, 4), round(0.5 + (y - 0.5) * nearer, 4)],
        r=round(match["r"] * side, 4),
        R=round(match["R"] * 9 / 16, 4),
    )


def tall():
    s = []

    def shot(name, bar, beat, beats, still=None, **k):
        s.append(
            {
                "name": name,
                "from": round(((bar - 1) * 4 + beat - 1) * B),
                "frames": round(beats * B),
                "still": still,
                "weather": "clear",
                **k,
            }
        )
        return s[-1]

    x, y, z = PITCH
    shot(
        "quiet",
        1,
        1,
        8,
        "c_pitch2",
        pos=[[x, y, z + 46.4]],
        look=[down(x, y, z)],
        up=0,
        fov=60,
        time="2026-10-24T17:00:00Z",
        grade="poster",
        raw=1,
        finish=dict(
            match=dict(c=[0.5, 0.5], r=0.306, C=[0.5, 0.5], R=0.40, grow=0.05, rot=-11.5, spin=0),
            punch=[],
        ),
    )
    shot(
        "drop",
        3,
        1,
        4,
        "drop",
        pos=[[x, y, z + 46.4], [x + 8, y - 4, 300], [-160, 40, 980]],
        look=[down(x, y, z, 11.5), [-265, 91, 120], down(-160, 40, 100, 0)],
        up=[11.5, 0],
        fov=[60, 56],
        ends=[2.2, 0.15],
        time="2026-10-24T17:00:00Z",
        grade="poster",
        raw=40,
        near=10,
        finish=dict(
            punch=[0, 20],
            blur=rise(RISE),
            soft=dict(over=0.34, cap=0.56, until=[20, 34]),
        ),
    )
    # four drum heads: every circle is brought to the centre of the frame, radius 0.40 of its width
    m = dict(C=[0.5, 0.5], R=0.40, grow=0.10, spin=16)
    shot(
        "head_lawn",
        4,
        1,
        1,
        "c_lawn_su",
        pos=[[LAWN[0], LAWN[1], 235]],
        look=[down(*LAWN)],
        up=0,
        fov=60,
        time=YEAR["summer"],
        grade="summer",
        raw=1,
        finish=dict(match=dict(m, c=[0.484, 0.523], r=0.33)),
    )
    shot(
        "head_green",
        4,
        2,
        1,
        "c_green",
        pos=[[GREEN[0], GREEN[1], 158]],
        look=[down(*GREEN)],
        up=0,
        fov=60,
        time="2026-06-21T17:00:00Z",
        grade="summer",
        raw=1,
        finish=dict(match=dict(m, c=[0.492, 0.514], r=0.294, spin=20)),
    )
    shot(
        "head_clock",
        4,
        3,
        1,
        "c_clock3",
        pos=[
            [-123.845, 232, 175.079]
        ],  # the clock hangs 1.07 m lower than when the cut was approved
        look=[[-124.545, 285.25, 175.079]],
        fov=8.91,
        near=3,
        time="2026-10-24T18:30:00Z",
        grade="poster",
        raw=1,
        finish=dict(match=dict(m, c=[0.580, 0.496], r=0.298, spin=8)),
    )
    shot(
        "head_train",
        4,
        4,
        1,
        "front3",
        pos=[[-13, 1200, 106.9]],
        look=[[-17.7, 1150, 112.5]],
        fov=20,
        time="2026-10-24T21:55:00Z",
        train=dict(second=24535, rate=0),
        grade="sunset",
        raw=1,
        finish=dict(match=dict(m, c=[0.5, 0.5], r=0.375, spin=0)),
    )
    for i, (n, t) in enumerate(
        YEAR.items()
    ):  # a year on the round lawn: one camera, a quarter turn in four beats
        shot(
            n,
            5,
            1 + i,
            1,
            dict(spring="c_lawn_sp2", summer="c_lawn_su", autumn="c_lawn_au", winter="c_lawn_wi")[
                n
            ],
            pos=[[LAWN[0], LAWN[1], 235]],
            look=[down(*LAWN)],
            up=0,
            fov=60,
            time=t,
            grade=n,
            raw=1,
            finish=dict(
                match=dict(
                    c=[0.484, 0.523],
                    r=0.33,
                    C=[0.5, 0.5],
                    R=0.44 - 0.02 * i,
                    grow=-0.045,
                    rot=i * 6 - 12,
                    spin=6,
                ),
                size=0.09,
            ),
        )
    s[-1]["after"] = "snow"
    shot(
        "rain",
        6,
        1,
        2,
        "rain_up",
        pos=[[-168.5, -93, 131.6], [-168.8, -92, 131.8]],
        look=[[-172, -86, 150], [-171, -84, 150]],
        fov=95,
        time="2026-10-24T19:00:00Z",
        weather="rain",
        grade="rain",
        raw=20,
        finish=dict(punch=[0], streaks=4),
    )
    shot(
        "storm",
        6,
        3,
        2,
        "storm2",
        pos=[[-470, -60, 205], [-440, -53, 200]],
        look=[[-120, 20, 152], [-100, 25, 150]],
        fov=70,
        near=3,
        time="2026-10-24T22:00:00Z",
        weather="storm",
        grade="rain",
        raw=20,
        flash=dict(at=0, bearing=77, top=0.9, shape=0.4),
        finish=dict(punch=[0]),
    )
    shot(
        "front",
        7,
        1,
        4,
        "front3",
        pos=[[-12.3, 1199, 107.0], [-12.6, 1196.4, 107.0]],
        look=[[-20.6, 1150, 111.0], [-18.3, 1150, 117.5]],
        fov=[52, 60],
        time="2026-10-24T21:20:00Z",
        train=dict(second=24527, rate=7),
        grade="poster",
        raw=40,
        finish=dict(whip=dict(out=[1, -1]), punch=[0, 20], rush=dict(at=[0.43, 0.52], amount=0.05)),
    )
    shot(
        "side",
        8,
        1,
        4,
        "side2",
        pos=[[-71, 884, 111.4], [-66, 900, 111.6]],
        look=[[-62.5, 914, 113.0], [-57.5, 930, 113.0]],
        fov=80,
        time="2026-10-24T20:40:00Z",
        train=dict(second=58647, rate=2.4),
        grade="poster",
        raw=40,
        finish=dict(whip={"in": [1, -1]}, punch=[0, 20], rush=dict(at=[0.45, 0.53], amount=0.10)),
    )
    s.append(
        {
            "name": "lawn_night",
            "from": 760,
            "frames": 0,
            "still": "c_lawn_ni",
            "weather": "clear",
            "pos": [[LAWN[0], LAWN[1], 235]],
            "look": [down(*LAWN)],
            "up": 0,
            "fov": 60,
            "time": "2026-10-24T22:50:00Z",
            "grade": "night",
            "raw": 1,
            "finish": {},
        }
    )  # only for the roll
    for i, (n, t) in enumerate(DAY.items()):
        shot(
            "tv_" + n,
            9,
            1 + i,
            1,
            dict(sunrise="tv_sunrise2", noon="tv_noon2", dusk="tv_sunset", night="tv_night2")[n],
            pos=[[-237, 520, 141]],
            look=[[-253, 550, 172]],
            fov=95,
            time=t,
            grade=dict(sunrise="dawn", noon="poster", dusk="dusk", night="night")[n],
            raw=1,
            finish=dict(zoom=[1.02 + 0.05 * i, 1.07 + 0.05 * i], punch=[0]),
        )
    shot(
        "field",
        10,
        1,
        2,
        "field2",
        pos=[[-338, -222, 131], [-337, -196, 123.5]],
        look=[[-336, -185, 117], [-336, -160, 117]],
        fov=85,
        time="2026-10-24T20:00:00Z",
        grade="poster",
        raw=20,
        finish=dict(punch=[0], rush=dict(at=[0.5, 0.36], amount=0.06)),
    )
    shot(
        "roofs",
        10,
        3,
        2,
        "roofs2",
        pos=[[-158, -92, 155], [-126, -94, 153]],
        look=[[-70, -98, 147], [-50, -99, 146]],
        fov=72,
        time="2026-07-10T14:30:00Z",
        grade="summer",
        raw=20,
        finish=dict(punch=[0, 10, 15]),
    )
    shot(
        "sun",
        11,
        1,
        8,
        "sun2",
        pos=[[-880, 160, 200], [-878.5, 160.8, 200.6]],
        look=[[-375, -164, 192.5], [-374, -163, 193]],
        fov=11,
        near=10,
        time="2026-12-22T12:27:00Z",
        time2="2026-12-22T12:29:30Z",
        after="snow",
        grade="quiet",
        raw=80,
        between=True,
        finish=dict(punch=[]),
    )
    shot(
        "window",
        13,
        1,
        4,
        "window",
        pos=[[-340, -330, 175], [-240, -180, 160]],
        look=[[-120, -20, 125], [-80, 30, 125]],
        fov=70,
        near=3,
        time="2026-07-10T16:00:00Z",
        grade="summer",
        raw=40,
        finish=dict(punch=[0, 20]),
    )
    # five arches, their round heads brought to one place and size, each a little larger than the one before
    a = dict(C=[0.5, 0.44], spin=0, grow=0.10)
    # `proof`: where the circle lies in the scouting still, when the film's own camera is aimed better than the still's
    arches = [
        (
            "ar_cole",
            1,
            1,
            "ar_cole",
            [-97, -38, 138.4],
            [-111.4, -81.7, 143.8],
            34,
            "2027-04-28T14:30:00Z",
            "spring",
            [0.5045, 0.4236],
            0.2867,
            0.30,
            [0.5045, 0.4236],
            0.2867,
        ),
        (
            "ar_gate",
            2,
            1,
            "a_gate",
            [-242.8, -268.7, 120.5],
            [-241.8, -259.8, 121.6],
            62,
            "2026-06-22T14:30:00Z",
            "summer",
            [0.489, 0.532],
            0.26,
            0.32,
            [0.28, 0.596],
            0.25,
        ),
        (
            "ar_kass",
            3,
            1,
            "a_arc2",
            [-172.2, -76.8, 131.9],
            [-181.7, -77.3, 132.9],
            50,
            "2026-10-24T20:20:00Z",
            "autumn",
            [0.5, 0.45],
            0.34,
            0.34,
            [0.5, 0.45],
            0.34,
        ),
        (
            "ar_amph",
            4,
            0.5,
            "a_amph",
            [-167, 8, 212],
            [-167, 8.3, 130],
            50,
            "2026-07-10T17:30:00Z",
            "poster",
            [0.5, 0.5],
            0.30,
            0.36,
            [0.61, 0.71],
            0.30,
        ),
        (
            "ar_run",
            4.5,
            0.5,
            "arcade",
            [-171.5, -92.3, 131.9],
            [-180.5, -83, 132.6],
            52,
            "2026-10-24T20:40:00Z",
            "sunset",
            [0.5, 0.5],
            0.33,
            0.38,
            [0.27, 0.51],
            0.17,
        ),
    ]
    for n, bt, ln, st, p, l, f, t, g, c, r, R, pc, pr in arches:
        shot(
            n,
            14,
            bt,
            ln,
            st,
            pos=[p],
            look=[l],
            fov=f,
            time=t,
            grade=g,
            raw=1,
            finish=dict(match=dict(a, c=c, r=r, R=R), punch=[0], size=0.05),
            proof=dict(c=pc, r=pr),
        )
    fronts = [
        (
            "fr_cole",
            "cole_sum",
            [-104, -168, 136],
            [-112, -95, 146],
            78,
            "2026-07-10T21:30:00Z",
            "summer",
        ),
        (
            "fr_russ",
            "fr_russ",
            [-206.5, -253.6, 122.8],
            [-153.5, -240, 131],
            62,
            "2026-10-24T20:45:00Z",
            "autumn",
        ),
        (
            "fr_dick",
            "fr_dick",
            [-206, 58.2, 136.3],
            [-163, 124, 145],
            66,
            "2027-04-28T21:00:00Z",
            "spring",
        ),
        (
            "fr_ccom",
            "fr_ccom",
            [-34, -22, 139],
            [-12, 2, 150],
            85,
            "2026-07-10T20:30:00Z",
            "poster",
        ),
        (
            "fr_diner",
            "fr_diner",
            [-20, 346, 141.5],
            [-27, 376, 149],
            80,
            "2026-10-24T22:20:00Z",
            "night",
        ),
        (
            "fr_tower",
            "fr_tower",
            [-112, 256, 142],
            [-123.9, 286, 168],
            92,
            "2026-06-22T15:00:00Z",
            "summer",
        ),
        (
            "fr_lib",
            "fr_lib",
            [-158.5, -44.3, 132.7],
            [-90, -10, 139],
            62,
            "2027-04-28T21:00:00Z",
            "spring",
        ),
        (
            "fr_over",
            "fr_over",
            [176, 1212, 121],
            [140, 1244, 131],
            80,
            "2026-06-22T17:00:00Z",
            "poster",
        ),
    ]
    for i, (n, st, p, l, f, t, g) in enumerate(fronts):
        shot(
            n,
            15,
            1 + i * 0.5,
            0.5,
            st,
            pos=[p],
            look=[l],
            fov=f,
            time=t,
            grade=g,
            raw=1,
            finish=dict(punch=[0], lift=0.2),
        )
    shot(
        "lamps",
        16,
        1,
        4,
        "lamps",
        pos=[[-60, -130, 250], [-75, -110, 215]],
        look=[[-108, -30, 130], [-104, -36, 130]],
        fov=62,
        near=3,
        time="2026-10-24T19:00:00Z",
        time2="2026-10-24T23:05:00Z",
        grade="autumn",
        grade2=["night", 14, 29],
        raw=40,
        finish=dict(punch=[0, 30]),
    )  # an afternoon and an evening in one bar: sun, sunset at 22:02, then the lamps
    shot(
        "over",
        17,
        1,
        2,
        "over2",
        pos=[[-66, 890, 152], [-63.5, 898, 148]],
        look=[[-65.9, 890.4, 108], [-63.4, 898.4, 108]],
        up=17,
        fov=66,
        time="2026-10-24T19:30:00Z",
        train=dict(second=58649, rate=3),
        grade="poster",
        raw=20,
        finish=dict(punch=[0], whip=dict(out=[0, -1])),
    )
    shot(
        "streak",
        17,
        3,
        2,
        "side_n2",
        pos=[[-71.8, 886, 111.9], [-70.9, 889, 111.9]],
        look=[[-66.8, 896, 112.4], [-65.9, 899, 112.4]],
        fov=62,
        time="2026-10-24T22:45:00Z",
        train=dict(second=58648, rate=4),
        grade="night",
        raw=20,
        finish=dict(punch=[0], whip={"in": [0, -1]}, rush=dict(at=[0.12, 0.52], amount=0.05)),
        proof=dict(crop=[0.68, 0.49, 1.7]),
    )
    shot(
        "walk",
        18,
        1,
        2,
        "walk2",
        pos=[[-97, -36, 138.0], [-102, -50, 137.3], [-103.4, -58.2, 137.1]],
        look=[[-107, -84, 141], [-107, -84, 142.5], [-107, -84, 143.5]],
        fov=[78, 95],
        ends=[1, 1.6],
        time="2027-04-28T14:30:00Z",
        grade="spring",
        raw=20,
        finish=dict(punch=[0], rush=dict(at=[0.6, 0.55], amount=0.025)),
    )
    shot(
        "wing",
        18,
        3,
        1,
        "hawk_up",
        pos=[[-184.6, -114.8, 130.2], [-184.9, -114.9, 130.6]],
        look=[[-186.1, -112.2, 132.6], [-186.1, -112.2, 133.6]],
        fov=70,
        time="2026-10-24T20:00:00Z",
        grade="poster",
        raw=10,
        finish=dict(punch=[0]),
    )
    shot(
        "fly",
        18,
        4,
        1,
        "fly",
        pos=[[-262, -330, 152], [-250, -306, 164]],
        look=[[-140, -110, 130], [-125, -80, 126]],
        fov=78,
        near=3,
        roll=-12,
        time="2026-10-24T20:50:00Z",
        grade="sunset",
        raw=10,
        finish=dict(punch=[0]),
    )
    shot(
        "reveal",
        19,
        1,
        4,
        "reveal2",
        pos=[[-430, 330, 210], [-560, 330, 330]],
        look=[[40, -40, 165], [40, -40, 185]],
        fov=62,
        near=10,
        ends=[1.8, 0.3],
        time="2026-10-24T21:28:00Z",
        grade="gold",
        raw=40,
        finish=dict(punch=[0, 7, 15, 20, 27, 35], size=0.045),
    )
    shot(
        "roll",
        20,
        1,
        4,
        None,
        grade="poster",
        raw=0,
        finish=dict(
            match=dict(c=[0.484, 0.523], r=0.33, C=[0.5, 0.5], R=0.44, grow=0.08, rot=0, spin=0),
            punch=[],
            quarters=[
                [0, "tl", "summer"],
                [5, "tr", "autumn"],
                [10, "bl", "winter"],
                [15, "br", "lawn_night"],
                [20, "tl", "flat"],
                [25, "tr", "flat"],
                [30, "bl", "flat"],
                [35, "br", "flat"],
            ],
        ),
    )
    shot("end", 21, 1, 8, None, grade="poster", raw=0)
    for x in s:  # for the picture machine: the box of the shadow map (its middle, half its side) and, for flights, the point round which the tiles stay in full
        if x.get("pos") and x["raw"]:
            x["shadow"] = (
                dict(zip(("at", "half", "px"), SHADOW[x["name"]], strict=False))
                if x["name"] in SHADOW
                else dict(at=x["look"][len(x["look"]) // 2], half=80, px=2048)
            )
            if x["name"] in ("drop", "lamps"):
                x["shadow"]["slack"] = 1.7
            x["high"] = x["name"] in HIGH
            if x["name"] in HOLD:
                x["hold"] = HOLD[x["name"]]
    w = []

    def word(text, bar, beat, beats, mode="slam", **k):
        f = round(((bar - 1) * 4 + beat - 1) * B)
        w.append({"text": text, "from": f, "to": f + round(beats * B), "mode": mode, **k})

    # the owner, 24 Dec 2026: the film does not say "quiet", "loud", "louder" or "faster"; the held breath and the break have no word
    word("Red\nHawks", 3, 1, 4, low=0.40, high=0.78, gap=0.05, y=0.5, hits=[0, 20])
    for i, n in enumerate(YEAR):
        word(
            n.capitalize(),
            5,
            1 + i,
            1,
            low=0.26,
            high=0.80,
            y=0.5,
            colour="red" if n == "winter" else "white",
        )
    word(
        "Rain", 6, 1, 2, low=0.36, high=1.0, y=0.55, colour="ink", width=0.84, x=0.46
    )  # clear of the dark eaves at the right
    word(
        "Storm", 6, 3, 2, "behind", low=0.34, high=1.0, foot=0.40, clean=700
    )  # only the bolt stands before it; dark cloud and rain left scratches in the letters
    word(
        "Trains",
        7,
        1,
        6,
        "rails",
        rows=6,
        only=[0, 1, 5],
        colours=["red", "red", "white", "white", "white", "white"],
    )
    for i, n in enumerate(DAY):
        word(
            n.capitalize(),
            9,
            1 + i,
            1,
            "behind",
            low=0.30,
            high=0.85,
            foot=0.42,
            clean=60,
            **(dict(width=0.78, x=0.43) if n == "sunrise" else {}),
        )
    word("Fields", 10, 1, 2, low=0.34, high=0.95, foot=0.86)
    word(
        "Rooftops",
        10,
        3,
        2,
        "behind",
        colour="red",
        low=0.30,
        high=0.70,
        foot=0.385,
        clean=6000,
        clouds=True,
    )
    word(
        "Montclair\nState",
        13,
        1,
        4,
        "window",
        low=0.44,
        high=0.76,
        gap=0.05,
        y=0.5,
        through=20,
        eye=0,
        line=0,
    )  # the flight goes through the "o"
    word(
        "About\n#\nbuildings",
        15,
        1,
        4,
        "panel",
        panel=[0.52, 1.0],
        pad=0.075,
        caps=[0.15, 0.30, 0.15],
        gap=0.055,
        tick=1,
        count=[34, 60, 8],
    )
    word(
        "Day", 16, 1, 2, low=0.42, high=1.0, y=0.5
    )  # the owner: lamps are not a message; the shot is day turning into night
    word("Night", 16, 4, 1, low=0.40, high=1.0, y=0.5)
    word(
        "On time", 17, 1, 4, low=0.28, high=0.72, gap=0.05, y=0.27, top=0.035, hits=[0, 20]
    )  # the trains run by the real timetable (the owner, 24 Dec: "To New York" was not understood)
    word("Walk it", 18, 1, 2, colour="red", low=0.28, high=0.85, y=0.3)
    word("Fly it", 18, 3, 2, low=0.34, high=1.0, y=0.3, flip=[[10, "red"]])
    word(
        "Your\ncampus",
        19,
        1,
        4,
        "behind",
        colour="red",
        low=0.23,
        high=0.262,
        gap=0.05,
        foot=0.328,
        hits=[0, 7, 15, 20, 27, 35],
        clouds=True,
        clean=60,
    )
    return s, w


def wide(ts, tw):
    """The wide cut: the same clock, own lenses and cameras. What is not listed keeps the tall camera's place and takes the
    vertical lens f; circles are as tall as in the tall cut they are wide."""
    import copy

    s, w = copy.deepcopy(ts), copy.deepcopy(tw)
    own = {
        "drop": dict(
            still="w_drop",
            pos=[[PITCH[0], PITCH[1], 180], [PITCH[0] + 10, PITCH[1], 330], [-100, 120, 1150]],
            look=[down(*PITCH), [-255, 95, 120], down(-100, 120, 100)],
            fov=[36, 56],
        ),
        "rain": dict(fov=44),
        "storm": dict(
            pos=[[-470, -60, 215], [-440, -53, 210]],
            look=[[-120, 20, 168], [-100, 25, 166]],
            fov=46,
            proof=dict(cy=0.45),
            finish=dict(
                punch=[0], haze=0.17
            ),  # the edge of the storm sky stands right under the word here
        ),
        "front": dict(fov=[34, 48], look=[[-20.6, 1150, 109.5], [-18.3, 1150, 116.0]]),
        "side": dict(fov=50),
        "field": dict(fov=52, look=[[-336, -185, 122], [-336, -160, 121.5]]),
        "roofs": dict(fov=44, look=[[-70, -98, 150], [-50, -99, 149]], proof=dict(cy=0.457)),
        "sun": dict(still="w_sun", fov=7, look=[[-375, -164, 194], [-374, -163, 194.5]]),
        "window": dict(still="w_window", fov=52, look=[[-120, -20, 128], [-80, 30, 128]]),
        "lamps": dict(fov=44),
        "over": dict(fov=44, up=287, look=[down(-66, 890, 108, 287), down(-63.5, 898, 108, 287)]),
        "streak": dict(fov=44),
        "walk": dict(fov=[50, 66]),
        "wing": dict(fov=52, pos=[[-182.6, -115.6, 130.2], [-183.0, -115.8, 130.6]]),
        "fly": dict(fov=50, proof=dict(cy=0.45)),
        "reveal": dict(fov=36, look=[[40, -40, 130], [40, -40, 230]], proof=dict(cy=0.404)),
    }
    for x in s:
        x.update(own.get(x["name"], {}))
        f = x.get("finish", {})
        if x["name"].startswith("tv_"):
            x.update(pos=[[-239, 512, 141]], look=[[-253, 550, 178]], fov=84, still="w_tv")
        elif x["name"].startswith("fr_"):
            x["fov"] = round(x["fov"] * 0.62)
            f["side"] = 0.26  # the panel stands at the right, the front moves to the left
            f.pop("lift", None)
        if x["name"] in CIRCLES:
            if "match" in f:
                f["match"] = on_wide(f["match"], x.get("fov", 60), CIRCLES[x["name"]])
            if "fov" in x:
                x["fov"] = CIRCLES[x["name"]]
        if x["name"] == "quiet":  # the camera is turned, not the picture afterwards: sharper
            x["up"], f["match"]["rot"] = 0 - f["match"]["rot"], 0
        if x["name"] == "drop":
            f["blur"] = rise(RISE_WIDE)
        if "whip" in f and x["name"] in ("over", "streak"):
            f["whip"] = {k: [1, v[1]] for k, v in f["whip"].items()}
    put = {
        "Red\nHawks": dict(text="Red Hawks", low=0.20, high=0.46),
        "Rain": dict(low=0.17, high=0.36, y=0.5, width=0.68, x=0.385),
        "Storm": dict(low=0.13, high=0.165, foot=0.33),
        "Trains": dict(rows=4, only=[0, 3], colours=["red", "white", "white", "white"], pull=0.09),
        "Fields": dict(low=0.15, high=0.34, foot=0.90),
        "Rooftops": dict(low=0.15, high=0.215, foot=0.42),
        "Montclair\nState": dict(low=0.17, high=0.245, gap=0.025),
        "On time": dict(low=0.16, high=0.38, y=0.30),
        "Day": dict(low=0.20, high=0.42, y=0.5, width=0.62),
        "Walk it": dict(low=0.16, high=0.36, y=0.42),
        "Fly it": dict(low=0.16, high=0.20, y=0.23),
        "Your\ncampus": dict(text="Your campus", low=0.09, high=0.12, foot=0.255),
    }
    for x in w:
        x.update(put.get(x["text"], {}))
        if x["mode"] == "small":
            x["size"] = 0.03
        if x["text"].lower() in YEAR:
            x.update(low=0.15, high=0.34)
        if x["text"].lower() in DAY and x["mode"] == "behind":
            x.update(low=0.15, high=0.33, foot=0.60, width=0.72, x=0.42)
        elif x["text"] == "Night":
            x.update(low=0.20, high=0.42)
        if x["mode"] == "panel":
            x.update(
                panel=[0, 1], column=[0.56, 1.0], pad=0.075, caps=[0.085, 0.155, 0.085], gap=0.03
            )
    return s, w


def main():
    s, w = tall()
    ws, ww = wide(s, w)
    json.dump(
        dict(
            fps=24,
            beat=10,
            bar=40,
            frames=880,
            cuts=dict(
                tall=dict(width=1080, height=1920, shots=s, words=w),
                wide=dict(width=1920, height=1080, shots=ws, words=ww),
            ),
        ),
        open(__file__.replace("plan.py", "shots.json"), "w"),
        indent=1,
    )
    n = 0
    for x in s:
        assert not x["frames"] or x["from"] == n, x["name"]
        n += x["frames"]
    assert n == 880
    print(len(s), "shots", sum(x["raw"] for x in s), "raw pictures")


main()
