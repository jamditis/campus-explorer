"""Writes shots.json, the plan of the travel film: places in world metres (x east, y north, z up), UTC, film frames at 24 a second."""

import json
from pathlib import Path

HERE = str(Path(__file__).resolve().parent) + "/"
BAR, BEAT = 48, 12
at = lambda bar, beat=1: (bar - 1) * BAR + round((beat - 1) * BEAT)
NEUTRAL = dict(
    exposure=1.0,
    contrast=1.0,
    sat=1.0,
    warm=0.0,
    fade=1.0,
    weave=1.0,
    grain=1.0,
    dust=1.0,
    soft=1.0,
    green=1.0,
    punch=1.0,
    pivot=0.7,
    sky=0.0,
    sky_to=0.5,
    sky_colour="#4f9aa6",
)
PICTURE = dict(size=112, x=720, y=960, align="center")  # words that stand on a picture
shots = []


def add(name, bar, bars, beat=1, **k):
    first = at(bar, beat)
    n = round(bars * BAR)
    lk = k.pop("look_", {})
    end = lk.pop("end", None)
    words = k.pop("words", [])
    shots.append(
        dict(
            name=name,
            bar=bar,
            beat=beat,
            first=first,
            frames=n,
            last=first + n - 1,
            **k,
            words=words,
            look=dict(
                words=lk.pop("w", "the print as it is"),
                numbers={**NEUTRAL, **lk},
                **(dict(numbers_end={**NEUTRAL, **lk, **end}) if end else {}),
            ),
        )
    )


def card(name, bar, bars, c, words, beat=1, **k):
    add(
        name,
        bar,
        bars,
        beat,
        kind="card",
        card=c,
        words=words,
        look_=dict(
            w="a painted card on the same print: no more blur at the corners than the letters bear",
            soft=0.4,
            dust=0.8,
            **k,
        ),
    )


def word(text, bar, beat, to_bar, to_beat, on="card", lag=3, **k):
    d = dict(
        text=text,
        first=at(bar, beat) + (lag if on == "card" else 0),
        last=at(to_bar, to_beat) - 1,
        bar=bar,
        beat=beat,
        on=on,
    )
    if on == "picture":
        d.update(PICTURE, **k)
    return d


def model(
    name,
    bar,
    bars,
    still,
    pos,
    look,
    fov,
    time,
    weather,
    beat=1,
    words=(),
    light="",
    season="",
    camera="fixed tripod",
    look_=None,
    **k,
):
    add(
        name,
        bar,
        bars,
        beat,
        kind="model",
        still=still,
        camera=camera,
        pos=pos,
        look_at=look,
        fov=fov,
        time=time,
        weather=weather,
        light=light,
        season=season,
        words=list(words),
        look_=dict(look_ or {}),
        **k,
    )


LEAKS = [at(17)]
D26, J27 = "2026-10-24T", "2027-07-09T"
# ---- A: arrival ----
for i, (c, t) in enumerate(
    [
        ("count4", "four pines"),
        ("count3", "three arches"),
        ("count2", "two cupolas"),
        ("count1", "one hawk"),
    ]
):
    card(c, 1, 0.25, c, [], beat=1 + i, note=t) if 0 else add(
        c,
        1,
        0.25,
        1 + i,
        kind="card",
        card=c,
        what=t,
        look_=dict(w="leader of the reel: more dust", soft=0.4, dust=2.2, weave=1.3),
    )
card("title", 2, 2, "title", [word("A visit to Montclair State University", 2, 1, 4, 1)])
card("card_hill", 4, 1, "hill", [word("A campus on a hill.", 4, 1, 5, 1, lag=0)])
model(
    "hill",
    5,
    2,
    "hill1",
    [[-703, 636, 173]],
    [[-184, 332, 168], [-223.2, 275.7, 168]],
    [15, 15],
    D26 + "20:45:00Z",
    dict(set="clear"),
    season="late October",
    light="low sun from the right",
    camera="tripod, slow pan to the right, 6.5 degrees in 4 s, ease [0.2, 0.2]",
    what="University Hall over the autumn woods, New York small on the horizon",
    ease=[0.2, 0.2],
    plates=dict(fov=[16], aspect=1.95, height=1152),
    shadow=dict(at=[-200, 300, 150], half=330),
    look_=dict(
        w="a postcard: warm, full reds", exposure=1.05, warm=0.2, sat=1.1, sky=0.75, sky_to=0.52
    ),
)
# Further down the bank than in the approved cut: the newer model has leaf litter above, lawn from x 15 on. In the sun there,
# so less exposure (1.75 before).
model(
    "slope",
    7,
    2,
    "hill5",
    [[16.5, -106, 119.96]],
    [[27, -75, 118.41]],
    [50, 50],
    D26 + "14:00:00Z",
    dict(set="clear"),
    words=[word("The hill is included.", 7, 3, 9, 1, "picture", y=968)],
    season="late October",
    light="ten in the morning, sun from the front right through the trees",
    what="the grass slope below Morehead Hall from the side, level camera: the ground runs across the picture like the painted hill",
    shadow=dict(at=[27, -75, 121], half=60),
    look_=dict(w="bright and a little thin", exposure=1.3, contrast=0.9),
)
# ---- A: the sights ----
card(
    "card_train", 9, 1, "timetable", [word("The train runs to the timetable.", 9, 1, 10, 1, lag=0)]
)
model(
    "train",
    10,
    2,
    "trainA",
    [[-4, 1235, 110.6]],
    [[-28, 1070, 116]],
    [16, 16],
    J27 + "21:40:34Z",
    dict(set="clear"),
    time_end=J27 + "21:41:00Z",
    train=dict(
        second=63634,
        second_end=63660,
        rate=6.5,
        number="6263",
        comes_to_rest="17:41:00, frame 527, on the last picture",
    ),
    still_first="trainA0",
    season="July",
    light="afternoon sun from the right",
    what="empty platform, the 5:41 far off under the footbridge; it comes in and stops as the clock on the station tower shows 5:41",
    shadow=dict(at=[-15, 1150, 109], half=90),
    look_=dict(w="summer blue going to turquoise, yellow line strong", exposure=1.12, sat=1.05),
)
card("card_locals", 12, 1, "locals", [word("The locals are quiet.", 12, 1.5, 13, 1, lag=0)])
FIG = [[-171.2, -76.6, 131.7]]
FT = J27 + "20:30:00Z"
FS = dict(at=[-175, -84, 131], half=40)
FL = dict(
    w="pale, even; the white must stay under the cream of the highlights",
    exposure=1.22,
    contrast=1.1,
    warm=-0.2,
)
model(
    "locals_wide",
    13,
    1,
    "fig3",
    FIG,
    [[-175.8, -85.2, 131.4]],
    [40, 40],
    FT,
    dict(set="clear", wind=0),
    season="July",
    light="sun from the right and behind",
    what="Street Crossing, all seven",
    shadow=FS,
    look_=FL,
    still_picture=True,
)
model(
    "locals_near",
    14,
    0.5,
    "fign1",
    FIG,
    [[-176.27, -84.03, 131.3]],
    [15, 15],
    FT,
    dict(set="clear", wind=0),
    season="July",
    light="the same",
    what="the same tripod, longer lens: four of them",
    shadow=FS,
    look_=FL,
    still_picture=True,
)
model(
    "locals_nearer",
    14,
    0.5,
    "fign2",
    FIG,
    [[-175.6, -84.45, 131.5]],
    [5, 5],
    FT,
    dict(set="clear", wind=0),
    beat=3,
    season="July",
    light="the same",
    what="longer again: one face",
    shadow=FS,
    look_=FL,
    still_picture=True,
)
model(
    "diner",
    15,
    2,
    "diner4",
    [[-40, 349, 142.2]],
    [[-23.55, 370.3, 145.6], [-25, 370.5, 143.6]],
    [6, 33],
    J27 + "19:10:00Z",
    dict(set="clear"),
    words=[word("There is also a diner.", 15, 3, 17, 1, "picture", y=968, shade=1.5)],
    still_first="diner5",
    season="July",
    light="high afternoon sun",
    camera="tripod, zoom out from the sign: held for beat 1, then 6 beats of zoom, held",
    zoom=[at(15, 2), at(16, 3)],
    plates=dict(fov=[6, 8.4, 11.8, 16.6, 23.4, 33], height=1080),
    what="the sign of the Red Hawk Diner, then the whole diner",
    shadow=dict(at=[-26, 372, 141], half=60),
    look_=dict(w="the reddest shot of the film", exposure=1.1, sat=1.12, warm=0.2),
)
# ---- B: the bridge, another reel ----
card("card_seats", 17, 1, "seats", [word("Good seats are available.", 17, 1, 18, 1)])
AM = ([[-190, -2, 142]], [[-170, 20, 136]], [46, 46])
AS = dict(at=[-173, 15, 137], half=50)
model(
    "seats_sun",
    18,
    1,
    "amph1",
    *AM,
    "2026-07-10T20:30:00Z",
    dict(set="clear"),
    season="July",
    light="afternoon sun",
    what="the amphitheater",
    shadow=AS,
    look_=dict(w="second reel: a touch greener and cooler", exposure=1.5, warm=-0.3),
)
model(
    "seats_rain",
    19,
    1,
    "amph3",
    *AM,
    "2026-10-28T19:00:00Z",
    dict(set="rain", **{"from": 12}),
    words=[word("In any weather.", 19, 1, 21, 1, "picture", y=968)],
    season="late October",
    light="grey",
    what="the same camera in rain",
    shadow=AS,
    look_=dict(w="second reel; opened up so that the rows read", exposure=1.95, warm=-0.3),
)
model(
    "seats_snow",
    20,
    1,
    "amph2",
    *AM,
    "2027-01-20T20:00:00Z",
    dict(set="snow", **{"from": 12}),
    season="January",
    light="white sky",
    what="the same camera in snow",
    shadow=AS,
    look_=dict(w="second reel; snow just under cream", exposure=1.12, warm=-0.3, contrast=1.05),
)
card(
    "card_lamps",
    21,
    1,
    "lamps",
    [word("Stay for", 21, 1, 22, 1), word("the evening.", 21, 3, 22, 1)],
)
model(
    "lamps",
    22,
    3,
    "dusk4",
    [[-62, -62, 153]],
    [[-150, -42, 136]],
    [46, 46],
    D26 + "21:50:00Z",
    dict(set="clear"),
    time_end=D26 + "22:26:00Z",
    still_first="dusk5",
    season="late October",
    light="time lapse: the sun goes, the lamps come on one after another by the model's own light sensor (about 21:54 to 22:10 UTC, bars 22.1 to 23.3)",
    camera="fixed tripod, time lapse with linear time",
    what="Cole Hall's forecourt, the Alumni Green, the Kasser theater and the amphitheater",
    shadow=dict(at=[-105, -50, 136], half=110),
    look_=dict(
        w="second reel; dusk may be blue but the lamps are orange",
        exposure=1.95,
        warm=0.1,
        sky=0.65,
        sky_to=0.3,
        sky_colour="#d2834f",
        end=dict(exposure=1.25, sky=0),
    ),
    between=True,
)
# ---- A: home ----
card("card_new_york", 25, 1, "new_york", [word("New York is over there.", 25, 1, 26, 1, lag=0)])
model(
    "new_york",
    26,
    2,
    "ny4",
    [[-215, -20, 170]],
    [[-133, -77, 164.6], [-132.1, -75.95, 171.1]],
    [18, 3.6],
    D26 + "21:15:00Z",
    dict(set="clear"),
    still_last="ny6",
    season="late October",
    light="last sun from behind the camera",
    camera="tripod, one long zoom in: held for beat 1, then 6 beats of zoom, held",
    zoom=[at(26, 2), at(27, 4)],
    plates=dict(fov=[18, 13.1, 9.5, 6.9, 5, 3.6], height=1080),
    what="Cole Hall's cupolas, then over them to Midtown",
    shadow=dict(at=[-120, -90, 140], half=120),
    high=True,
    look_=dict(
        w="amber sky, red roofs; at the end harder, so that the city stands clear of the haze",
        exposure=1.02,
        warm=0.2,
        sat=1.08,
        sky=0.7,
        sky_to=0.55,
        sky_colour="#d08a58",
        end=dict(punch=1.5, pivot=0.85, exposure=1.03, sat=1.0, sky=0.55, sky_to=0.75),
    ),
)
card(
    "card_no_people",
    28,
    1,
    "no_people",
    [word("This film contains no people.", 28, 1, 29, 1, lag=0)],
)
model(
    "locals_snow",
    29,
    1,
    "fig5",
    FIG,
    [[-175.8, -85.2, 131.4]],
    [40, 40],
    "2027-01-20T22:14:00Z",
    dict(set="snow", **{"from": 12}, wind=0),
    words=[word("The locals have not moved.", 29, 1, 30, 1, "picture", y=180, size=108)],
    season="January",
    light="dusk, lamps on",
    what="the camera of bar 13 again, half a year later",
    shadow=FS,
    look_=dict(w="blue dusk, warm lamps", exposure=1.15, warm=-0.5, contrast=1.15),
)
card(
    "end",
    30,
    3,
    "end",
    [
        word("Montclair State University", 30, 1, 33, 1),
        word("Open at all hours. Bring a browser.", 30, 3, 33, 1),
        word("jamditis.github.io/campus-explorer", 31, 1, 33, 1),
    ],
    weave=0.3,
)
shots.sort(key=lambda s: s["first"])
f = 0
for s in shots:
    assert s["first"] == f, (s["name"], s["first"], f)
    f += s["frames"]
assert f == 1536
plan = dict(
    film="travel",
    fps=24,
    frames=1536,
    seconds=64,
    width=1440,
    height=1080,
    beat_frames=BEAT,
    bar_frames=BAR,
    form="AABA, 8 bars each: A 1-8, A 9-16, B 17-24, A 25-32",
    projector=dict(
        pictures_a_second=18,
        rule="film frame f shows picture p = floor(f * 3 / 4), made for film time 4 p / 3; render pictures only, 1152 instead of 1536",
        stage_frames="FOLDER/<shot name>/<p, five digits>.png, 1440 x 1080",
    ),
    leaks=LEAKS,
    end_card=dict(
        crest="after the look, untouched, on its own white tile with round corners",
        at=[92, 82],
        height=232,
    ),
    notes=dict(
        look="look_at is the splines of the point looked at; `look` is the grade",
        splines="Catmull-Rom through the keys, walked by length; ease = [speed at start, speed at end] as shares of the mean speed",
        fov="vertical degrees; two values: start and end, eased in the logarithm",
    ),
    shots=shots,
)

# ---- the vertical film, 1080 x 1920 ----
# A film of its own with the same music, cuts, stops and words: every place, direction and lens below is chosen for a tall
# screen. A phone lays its buttons over the picture: nothing that matters above y 269 or below y 1536; below y 960 words end
# before x 950; no letter is smaller than 44 px.
PICTURE = dict(size=132, x=505, y=1300, align="center")
wide, shots = shots, []
for i, (c, t) in enumerate(
    [
        ("count4", "four pines, one above the other up the sheet"),
        ("count3", "three arches, a tower of them"),
        ("count2", "two cupolas, a near one and a far one"),
        ("count1", "one hawk on the top of a long pole"),
    ]
):
    add(
        c,
        1,
        0.25,
        1 + i,
        kind="card",
        card=c,
        what=t,
        look_=dict(w="leader of the reel: more dust", soft=0.4, dust=2.2, weave=1.3),
    )
card("title", 2, 2, "title", [word("A visit to Montclair State University", 2, 1, 4, 1)])
card("card_hill", 4, 1, "hill", [word("A campus on a hill.", 4, 1, 5, 1, lag=0)])
model(
    "hill",
    5,
    2,
    "hill",
    [[-703, 636, 173]],
    [[-203, 300, 80], [-203, 300, 146]],
    [17, 17],
    D26 + "20:45:00Z",
    dict(set="clear"),
    season="late October",
    light="low sun from the right",
    camera="tripod, slow tilt up in 4 s, ease [0.2, 0.2]",
    what="from the woods at the foot of the hill up to University Hall, with New York on the horizon behind it",
    ease=[0.2, 0.2],
    plates=dict(fov=[24.4], aspect=0.42, height=2780),
    shadow=dict(at=[-200, 300, 150], half=330),
    look_=dict(
        w="a postcard: warm, full reds", exposure=1.2, warm=0.2, sat=1.1, sky=0.6, sky_to=0.4
    ),
)
model(
    "slope",
    7,
    2,
    "slope",
    [[42, -82.3, 116.75]],
    [[14.0, -62.5, 125.3]],
    [44, 44],
    D26 + "16:00:00Z",
    dict(set="clear"),
    words=[
        word(
            "The hill\nis included.", 7, 3, 9, 1, "picture", x=620, y=1345, size=124, ink="#22242e"
        )
    ],
    season="late October",
    light="noon, sun from behind on the left: the shadow of the rail draws the steps",
    what="the long stair up the bank below Morehead Hall, from its foot: it climbs through the whole picture to the tower",
    shadow=dict(at=[20, -68, 124], half=50),
    look_=dict(w="bright and a little thin", exposure=1.15, contrast=1.1),
)
card(
    "card_train", 9, 1, "timetable", [word("The train runs to the timetable.", 9, 1, 10, 1, lag=0)]
)
model(
    "train",
    10,
    2,
    "train",
    [[-4.5, 1222, 110.6]],
    [[-48, 1062, 116]],
    [28, 28],
    J27 + "21:40:34Z",
    dict(set="clear"),
    time_end=J27 + "21:41:00Z",
    train=dict(
        second=63634,
        second_end=63660,
        rate=6.5,
        number="6263",
        comes_to_rest="17:41:00, frame 527, on the last picture",
    ),
    season="July",
    light="afternoon sun from the right",
    what="the clock tower stands over the empty track; the 5:41 comes in under it and stops when the clock says so",
    shadow=dict(at=[-15, 1150, 109], half=90),
    look_=dict(w="summer blue going to turquoise, yellow line strong", exposure=1.12, sat=1.05),
)
card("card_locals", 12, 1, "locals", [word("The locals are quiet.", 12, 1.5, 13, 1, lag=0)])
FIG = [[-169.0, -97.2, 131.95]]
SEE = [[-174.6, -84.9, 133.47]]
FT = J27 + "20:30:00Z"
FS = dict(at=[-175, -84, 131], half=40)
FL = dict(
    w="pale, even; the white must stay under the cream of the highlights",
    exposure=1.22,
    contrast=1.1,
    warm=-0.2,
)
model(
    "locals_wide",
    13,
    1,
    "fig",
    FIG,
    SEE,
    [52, 52],
    FT,
    dict(set="clear", wind=0),
    season="July",
    light="sun from the left and behind",
    what="Street Crossing through an arch of the arcade: all seven under the round of it",
    shadow=FS,
    look_=FL,
    still_picture=True,
)
model(
    "locals_near",
    14,
    0.5,
    "fig_near",
    FIG,
    [[-174.43, -86.94, 130.85]],
    [13, 13],
    FT,
    dict(set="clear", wind=0),
    season="July",
    light="the same",
    what="the same tripod, longer lens: one of them from head to foot",
    shadow=FS,
    look_=FL,
    still_picture=True,
)
model(
    "locals_nearer",
    14,
    0.5,
    "fig_nearer",
    FIG,
    [[-174.43, -86.94, 131.72]],
    [2.2, 2.2],
    FT,
    dict(set="clear", wind=0),
    beat=3,
    season="July",
    light="the same",
    what="longer again: the face over the whole height",
    shadow=FS,
    look_=FL,
    still_picture=True,
)
model(
    "diner",
    15,
    2,
    "diner",
    [[-9.56, 355.72, 141.7]],
    [[-25.1, 368.3, 144.9], [-26.28, 366.7, 147.32]],
    [8.6, 44],
    J27 + "19:10:00Z",
    dict(set="clear"),
    words=[word("There is also\na diner.", 15, 3, 17, 1, "picture", x=72, y=376, align="left")],
    season="July",
    light="high afternoon sun",
    camera="tripod, zoom out from the sign: held for beat 1, then 6 beats of zoom, held",
    zoom=[at(15, 2), at(16, 3)],
    plates=dict(fov=[8.6, 12, 16.5, 23, 32, 44], aspect=0.5625, height=1920),
    what="the sign of the Red Hawk Diner; then the whole TV tower stands up behind it",
    shadow=dict(at=[-26, 372, 141], half=60),
    look_=dict(w="the reddest shot of the film", exposure=1.1, sat=1.12, warm=0.2),
)
card("card_seats", 17, 1, "seats", [word("Good seats are available.", 17, 1, 18, 1)])
AM = ([[-150, 2, 135.7]], [[-185, 22, 140]], [44, 44])
AS = dict(at=[-173, 15, 137], half=50)
model(
    "seats_sun",
    18,
    1,
    "seats_sun",
    *AM,
    "2026-07-10T16:30:00Z",
    dict(set="clear"),
    season="July",
    light="midday sun",
    what="the amphitheater from the edge of the stage: the rows climb from the foot of the picture to the trees",
    shadow=AS,
    look_=dict(w="second reel: a touch greener and cooler", exposure=1.12, warm=-0.3),
)
model(
    "seats_rain",
    19,
    1,
    "seats_rain",
    *AM,
    "2026-10-28T19:00:00Z",
    dict(set="rain", **{"from": 12}),
    words=[word("In any weather.", 19, 1, 21, 1, "picture")],
    season="late October",
    light="grey",
    what="the same camera in rain",
    shadow=AS,
    look_=dict(w="second reel; opened up so that the rows read", exposure=1.95, warm=-0.3),
)
model(
    "seats_snow",
    20,
    1,
    "seats_snow",
    *AM,
    "2027-01-20T20:00:00Z",
    dict(set="snow", **{"from": 12}),
    season="January",
    light="white sky",
    what="the same camera in snow",
    shadow=AS,
    look_=dict(w="second reel; snow just under cream", exposure=1.35, warm=-0.3, contrast=1.05),
)
card(
    "card_lamps",
    21,
    1,
    "lamps",
    [word("Stay for", 21, 1, 22, 1), word("the evening.", 21, 3, 22, 1)],
)
model(
    "lamps",
    22,
    3,
    "lamps",
    [[-93.6, -47.9, 136.1]],
    [[-104.95, -49.1, 137.1]],
    [44, 44],
    D26 + "21:44:00Z",
    dict(set="clear"),
    time_end=D26 + "22:24:00Z",
    season="late October",
    light="time lapse: the sun goes, the lamps come on one after another by the model's own light sensor",
    camera="fixed tripod, time lapse with linear time",
    what="one lamp of the forecourt from its foot to its globe before the evening sky; behind it the strings of lights and the Kasser Theater",
    shadow=dict(at=[-105, -50, 136], half=80),
    look_=dict(
        w="second reel; dusk may be blue but the lamps are orange",
        exposure=1.05,
        warm=0.1,
        sky=1.0,
        sky_to=0.8,
        sky_colour="#d2834f",
        end=dict(exposure=1.25, sky=0),
    ),
    between=True,
)
card("card_new_york", 25, 1, "new_york", [word("New York is over there.", 25, 1, 26, 1, lag=0)])
model(
    "new_york",
    26,
    2,
    "new_york",
    [[-205, -31, 163.5]],
    [[-113.1, -95.27, 158.6], [-113.1, -95.27, 160.76]],
    [16, 7.5],
    D26 + "21:15:00Z",
    dict(set="clear"),
    season="late October",
    light="last sun from behind the camera",
    camera="tripod, one long zoom in: held for beat 1, then 6 beats of zoom, held",
    zoom=[at(26, 2), at(27, 4)],
    plates=dict(fov=[16, 13.2, 10.9, 9, 7.5], aspect=0.5625, height=1920),
    what="the middle cupola of Cole Hall from the roof up, Midtown standing on it",
    shadow=dict(at=[-120, -90, 140], half=120),
    high=True,
    look_=dict(
        w="amber sky, red roofs; at the end harder, so that the city stands clear of the haze",
        exposure=1.02,
        warm=0.2,
        sat=1.08,
        sky=0.7,
        sky_to=0.55,
        sky_colour="#d08a58",
        end=dict(punch=1.18, pivot=0.85, exposure=1.08, sat=1.0, sky=0.55, sky_to=0.75),
    ),
)
card(
    "card_no_people",
    28,
    1,
    "no_people",
    [word("This film contains no people.", 28, 1, 29, 1, lag=0)],
)
model(
    "locals_snow",
    29,
    1,
    "fig_snow",
    FIG,
    SEE,
    [52, 52],
    "2027-01-20T22:14:00Z",
    dict(set="snow", **{"from": 12}, wind=0),
    words=[word("The locals\nhave not moved.", 29, 1, 30, 1, "picture", x=540, y=392, size=128)],
    season="January",
    light="dusk, lamps on",
    what="the same arch, half a year later",
    shadow=FS,
    look_=dict(w="blue dusk, warm lamps", exposure=1.15, warm=-0.5, contrast=1.15),
)
card(
    "end",
    30,
    3,
    "end",
    [
        word("Montclair State University", 30, 1, 33, 1),
        word("Open at all hours. Bring a browser.", 30, 3, 33, 1),
        word("jamditis.github.io/campus-explorer", 31, 1, 33, 1),
    ],
    weave=0.3,
)
shots.sort(key=lambda s: s["first"])
beats = lambda film: [(s["first"], s["frames"], s["kind"]) for s in film]
said = lambda film: sorted(
    (w["text"].replace("\n", " "), w["first"], w["last"]) for s in film for w in s["words"]
)
assert beats(shots) == beats(wide), "the vertical film keeps every cut"
assert said(shots) == said(wide), "and every word at its time"
plan["cuts"] = dict(
    tall=dict(
        width=1080,
        height=1920,
        leaks=LEAKS,
        end_card=dict(crest="after the look, untouched, on its own white tile with round corners"),
        projector=dict(
            plan["projector"], stage_frames="FOLDER/<shot name>/<p, five digits>.jpg, 1080 x 1920"
        ),
        shots=shots,
    )
)
json.dump(plan, open(HERE + "shots.json", "w"), indent=1)
print(len(shots), "shots")
