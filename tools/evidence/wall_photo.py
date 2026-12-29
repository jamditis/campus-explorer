"""Measure a wall on a photograph with OpenCV.

    python tools/evidence/wall_photo.py PHOTO OUT.png WIDTH HEIGHT X,Y X,Y X,Y X,Y

The four points are the corners in the photograph of a rectangle on the wall: above left, above
right, below right, below left. WIDTH and HEIGHT are that rectangle's size in metres (from the scan
or the plan). The wall comes out straight, 40 pixels to the metre, with a grid of metres and the
openings found in it: what is darker and less red than the wall. Prints each opening as
[from the left, over the foot, width, height] in metres, and the usual window and spacing of each
row. The photograph is evidence only: neither it nor the output goes into the repository.

Needs opencv-python-headless and numpy.
"""

import statistics
import sys

import cv2
import numpy as np

PX = 40  # pixels to the metre


def straight(photo, corners, wide, high):
    """The part of a photograph between four corners, seen square on."""
    w, h = round(wide * PX), round(high * PX)
    there = np.float32([(0, 0), (w, 0), (w, h), (0, h)])
    turn = cv2.getPerspectiveTransform(np.float32(corners), there)
    return cv2.warpPerspective(photo, turn, (w, h), flags=cv2.INTER_AREA)


def openings(wall, least=0.35):
    """Dark openings of a straightened wall: [s, z, width, height], metres over its foot."""
    lab = cv2.cvtColor(cv2.GaussianBlur(wall, (0, 0), 2), cv2.COLOR_BGR2LAB)
    # glass and wall differ in lightness and in how warm they are; Otsu finds the cut between them
    warm = (
        lab[..., 0].astype(int) + (lab[..., 1].astype(int) - 128) + (lab[..., 2].astype(int) - 128)
    )
    warm = np.clip(warm, 0, 255).astype(np.uint8)
    _, dark = cv2.threshold(warm, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    bars = cv2.getStructuringElement(cv2.MORPH_RECT, (round(0.2 * PX), round(0.2 * PX)))
    dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, bars)  # the bars between panes
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, bars)
    _, _, stats, _ = cv2.connectedComponentsWithStats(dark)
    out = []
    for x, y, w, h, area in stats[1:]:
        if min(w, h) >= least * PX and area > 0.7 * w * h:  # leaves and shadows are no rectangles
            out.append([round(float(v) / PX, 2) for v in (x, wall.shape[0] - y - h, w, h)])
    return sorted(out, key=lambda o: (round(o[1]), o[0]))


def rows(found, near=0.5):
    """The openings by storey: [foot, window width, window height, spacing, how many]."""
    out = []
    for o in sorted(found, key=lambda o: o[1]):
        if out and abs(o[1] - out[-1][0][1]) < near:
            out[-1].append(o)
        else:
            out.append([o])
    table = []
    for row in out:
        mid = sorted(o[0] + o[2] / 2 for o in row)
        gaps = [b - a for a, b in zip(mid, mid[1:], strict=False)]
        usual = [statistics.median(o[i] for o in row) for i in (1, 2, 3)]
        table.append(
            [round(v, 2) for v in (*usual, statistics.median(gaps) if gaps else 0)] + [len(row)]
        )
    return table


def drawn(wall, found):
    out, h = wall.copy(), wall.shape[0]
    for i in range(0, wall.shape[1], PX):
        cv2.line(out, (i, 0), (i, h), (0, 255, 255) if i // PX % 5 == 0 else (200, 200, 200), 1)
    for i in range(0, h, PX):
        cv2.line(
            out,
            (0, h - i),
            (out.shape[1], h - i),
            (0, 255, 255) if i // PX % 5 == 0 else (200, 200, 200),
            1,
        )
    for s, z, w, t in found:
        a, b = (round(s * PX), round(h - (z + t) * PX)), (round((s + w) * PX), round(h - z * PX))
        cv2.rectangle(out, a, b, (0, 0, 255), 3)
    return out


def main(args):
    photo, out, wide, high, *corners = args
    picture = cv2.imread(photo)
    if picture is None:
        raise SystemExit(f"{photo}: no picture there")
    wall = straight(
        picture, [[float(v) for v in c.split(",")] for c in corners], float(wide), float(high)
    )
    found = openings(wall)
    cv2.imwrite(out, drawn(wall, found))
    for o in found:
        print(o)
    print("rows, from below: foot, width, height, spacing, how many")
    for r in rows(found):
        print(r)


if __name__ == "__main__":
    if len(sys.argv) != 9:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
