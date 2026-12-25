"""report.json from check.json, mix.json and the list of moments the picture meets."""

import json

import trio

s = json.load(open("score.json"))
c = json.load(open("check.json"))
m = json.load(open("mix.json"))
m.pop("onsets")
H = [
    (1, "1", "rim click 4"),
    (1, "2", "rim click 3"),
    (1, "3", "rim click 2"),
    (1, "4", "rim click 1"),
    (2, "1", "tune begins"),
    (3, "1", "button: short chord on 'In color, slightly faded.'"),
    (4, "1", "climbing run starts, eight steps, two up and one back"),
    (5, "1", "top of the run, high C"),
    (7, "3", "stop, one low C on 'The hill is included.'"),
    (8, "3&", "dry note C (piano)"),
    (8, "4", "dry note F (piano)"),
    (9, "1", "tick"),
    (9, "2", "tick"),
    (9, "3", "train chord (harmonica and trio), brushes go like wheels until 12.1"),
    (11, "3", "horn, first note"),
    (11, "4", "horn, second note"),
    (12, "1", "full stop: one short chord, then only film noise"),
    (13, "1", "one bass note, low A, damped at 25.6"),
    (14, "1", "piano note C"),
    (14, "3", "piano note D"),
    (15, "1", "long A, the band is back"),
    (16, "2", "short stop"),
    (16, "3&", "dry note C (bass)"),
    (16, "4", "dry note F (bass)"),
    (17, "1", "splice click, bridge, vibraphone enters"),
    (18, "1", "sun: brightest bar of the bridge"),
    (19, "1", "rain starts, harmony darkens"),
    (20, "1", "rain and drums gone: snow"),
    (21, "1", "card with the lamps"),
    (21, "3", "short stop on 'We counted.'"),
    (21, "4", "ting (triangle)"),
    (22, "1", "dusk, single notes like lamps"),
    (23, "1", "the tune's opening leap returns early"),
    (24, "1", "last chord of the bridge rolls up, top note at 46.5, brushes swell into 25"),
    (25, "1", "tune comes home, whole band"),
    (28, "1", "stop: one short chord"),
    (28, "4", "soft tap, the leaf"),
    (29, "1", "the low A of bar 13 again, stopped at 57.3"),
    (29, "4", "brush pickup"),
    (30, "1", "end card, tag begins"),
    (30, "3", "second half of the tag, C7: the line on the end card"),
    (31, "1", "short chord, then a hole: the address"),
    (31, "3&", "dry note C, everybody"),
    (31, "4", "dry note F, everybody"),
    (32, "1", "last chord"),
    (32, "2", "projector is switched off and runs down"),
]
hits = [
    dict(
        bar=b,
        beat=p,
        second=round(trio.seconds(s, b, p), 3),
        frame=round(trio.seconds(s, b, p) * 24, 1),
        what=w,
    )
    for b, p, w in H
]
json.dump(
    dict(
        film="travel",
        clock=dict(bpm=120, fps=24, bars=32, seconds=64, frames=1536, swing=s["swing"]),
        master=m,
        measured=c,
        hits=hits,
        reference_bands=dict(
            note="two tracks of a modern jazz trio (Marc Robberttson, Trio Jazz, CC BY-SA 3.0, archive.org jamendo-113139), only measured, passed through the same film-track filter; not used in the score and deleted",
            edges_hz=[20, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000],
            track_a=[-10.8, -6.1, -5.2, -5.8, -11.9, -16.3, -17.7, -23.6, -37.1],
            track_b=[-12.4, -4.3, -5.9, -7.0, -12.3, -15.9, -17.0, -18.6, -33.8],
        ),
        rewritten=dict(
            bar_4="was a plain scale; now two steps up and one back, the steps grow",
            bar_22="was four equal notes; now uneven, with two high piano answers",
            bar_23="was eight equal notes; now the tune's own opening leap, before it comes home in 25",
        ),
        stems="24-bit FLAC, 6 dB low, before the film-track filter, flutter, leveller and master, so their sum is not the master",
    ),
    open("report.json", "w"),
    indent=1,
)
for h in hits:
    print(h["bar"], h["beat"], h["second"], h["frame"], h["what"])
