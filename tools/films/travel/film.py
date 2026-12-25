"""One finished frame of the travel film from shots.json: painted cards, frames of the model, words, look, crest.
With CUT=tall the vertical film. film.py FRAME... writes out/f####.png; film.py --stills makes the sheet from the scouting stills."""

import json
import sys

import look as K
from gouache import *

if TALL:
    import cards_tall as cards
else:
    import cards

PLAN = json.load(open(D + "shots.json"))
if TALL:
    PLAN = {**PLAN, **PLAN["cuts"]["tall"]}
SHOTS = PLAN["shots"]
LEAKS = PLAN["leaks"]


def shot_at(f):
    return next(s for s in SHOTS if s["first"] <= f < s["first"] + s["frames"])


def model_frame(shot, f, folder=None):
    """The film stage puts its frames in folder/<shot>/<picture>.png; without them the scouting still stands in."""
    p = (
        f"{folder}/{shot['name']}/{K.picture(f):05d}.png"
        if folder
        else D + "s/" + shot["still"] + ".png"
    )
    im = Image.open(p).convert("RGB")
    w, h = im.size
    if w * H != h * W:
        c = min(w, h * W / H)
        im = im.crop(((w - c) / 2, (h - c * H / W) / 2, (w + c) / 2, (h + c * H / W) / 2))
    return (
        np.asarray(im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im, np.float32) / 255
    )


def captions(shot, f):
    """The words on the picture at frame f; they may stand over the cut to the next shot."""
    spoken = [w for s in SHOTS for w in s["words"] if s is shot or w["last"] > s["last"]]
    return [w for w in spoken if w["first"] <= f <= w["last"] and w.get("on") == "picture"]


def lettered(shot, f):
    """The vertical film has large words: the boxes where no dust falls on them."""
    if not TALL:
        return ()
    if shot["kind"] == "card":
        return [cards.WORDS[c] for c in [shot["card"]] if c in cards.WORDS]
    return [
        K.extent(*(w[k] for k in ("text", "size", "x", "y", "align"))) for w in captions(shot, f)
    ]


def raw(shot, f, folder=None):
    q = K.source_frame(f) - shot["first"]
    if shot["kind"] == "card":
        return cards.card(shot["card"])(max(0, q))
    im = model_frame(shot, f, folder)
    for w in captions(shot, f):
        im = K.caption(
            im,
            f,
            w["text"],
            w["size"],
            w["x"],
            w["y"],
            w["align"],
            w.get("shade", 1.0) if w in shot["words"] else 1.75,
            w.get("ink"),
        )
    return im


def numbers(s, f):
    a, b = s["look"]["numbers"], s["look"].get("numbers_end")
    return (
        K.between(
            {**K.BASE, **a}, {**K.BASE, **b}, float(smooth(np.float32(f), s["first"], s["last"]))
        )
        if b
        else a
    )


def frame(f, folder=None):
    s = shot_at(f)
    im = raw(s, f, folder)
    lk = next((l for l in LEAKS if l - 9 <= f <= l + 34), None)
    im = K.look(im, f, numbers(s, f), lk, 0, PLAN["frames"], lettered(s, f))
    if (
        s["name"] == "end"
    ):  # the crest goes on after the look, untouched; it only comes and goes with the projector's lamp
        t = cards.crest(cards.CREST_H)
        a = np.asarray(t, np.float32) / 255
        x, y = cards.CREST_AT
        h, w = a.shape[:2]
        k = (
            a[..., 3:]
            * (1 - float(smooth(np.float32(f - PLAN["frames"]), -18, -2)))
            * float(smooth(np.float32(f - s["first"]), -1, 3))
        )
        im[y : y + h, x : x + w] = im[y : y + h, x : x + w] * (1 - k) + a[..., :3] * k
    return im


if __name__ == "__main__":
    import os

    os.makedirs(D + "out", exist_ok=True)
    for a in sys.argv[1:]:
        save(frame(int(a)), D + f"out/f{int(a):04d}.png")
