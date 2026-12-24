#!/usr/bin/env python3
"""Grade the trailer's frames, set the words over them and encode the film.

  python3 tools/teaser/finish.py OUT --cut wide [--audio MIX.wav] [--sheet]
      [--workers N] [--crf 16] [--fonts DIR] [--crest FILE]

Reads what capture.mjs wrote (OUT/<cut>/NNNNN.png or .jpg, OUT/<cut>.json, OUT/crest.png) and
writes OUT/<cut>.mp4; --sheet also OUT/<cut>-sheet.jpg with three frames of each shot. Frames go
from here to ffmpeg through a pipe, so nothing else lands on disk. A cut filmed with --step N plays
each picture N frames long, the last of a shot up to its cut. Needs numpy, Pillow, scipy and ffmpeg.
"""

import argparse
import json
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = '/usr/share/fonts/opentype/inter'
# One entry a look, gentle. gain: stops of light; fill: how far the shadows open; lift: how far
# black stands off zero; warm: red against blue (minus is cold); shade: the same in the shadows
# alone; bloom: how far lights spill.
LOOK = ('gain', 'fill', 'lift', 'warm', 'shade', 'sat', 'contrast', 'bloom', 'vignette')
# fmt: off
GRADES = {name: np.array(row, np.float32) for name, row in {
    'dawn':   (0.35, 0.18, 0.018, -0.045, -0.070, 1.08, 1.06, 0.24, 0.16),
    'spring': (0.16, 0.06, 0.012,  0.012,  0.000, 1.08, 1.04, 0.10, 0.10),
    'summer': (0.20, 0.08, 0.012,  0.035, -0.010, 1.08, 1.05, 0.12, 0.12),
    'autumn': (0.20, 0.10, 0.014,  0.045, -0.015, 1.08, 1.04, 0.12, 0.12),
    'winter': (0.02, 0.04, 0.012, -0.020, -0.040, 1.02, 1.06, 0.14, 0.10),
    'storm':  (0.24, 0.27, 0.016, -0.030, -0.045, 0.90, 1.06, 0.14, 0.18),
    'dusk':   (0.06, 0.16, 0.018,  0.015, -0.050, 1.06, 1.04, 0.24, 0.16),
    'lapse':  (0.02, 0.04, 0.014,  0.020, -0.020, 1.06, 1.04, 0.14, 0.12),
    'late':   (0.35, 0.26, 0.018,  0.010, -0.050, 1.10, 1.03, 0.30, 0.14),
    'gold':   (0.30, 0.14, 0.014,  0.050, -0.020, 1.10, 1.05, 0.18, 0.14),
    'land':   (0.04, 0.30, 0.012,  0.028, -0.025, 1.14, 1.10, 0.12, 0.14),
    'night':  (0.36, 0.20, 0.014,  0.012, -0.050, 1.10, 1.03, 0.32, 0.12),
}.items()}
# fmt: on
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def grade(rgb, look, frame):
    """A frame (height, width, 3; 0 to 1) graded. `look`: a name, or (name, name, share)."""
    one, two, k = (look, look, 0) if isinstance(look, str) else look
    g = dict(zip(LOOK, GRADES[one] * (1 - k) + GRADES[two] * k, strict=True))
    h, w, _ = rgb.shape
    lin = np.power(rgb, 2.2)
    if g['bloom']:
        from scipy.ndimage import gaussian_filter  # here: the tests run on a machine without scipy

        # the lights spill a little: only what is bright, in two sizes, at a quarter of the size
        small = lin[::4, ::4]
        bright = small * np.clip((small @ LUMA - 0.55) / 0.35, 0, 1)[..., None]
        near, wide = (gaussian_filter(bright, (h / k, h / k, 0)) for k in (320, 90))
        glow = 0.6 * near + 0.4 * wide
        planes = [Image.fromarray(glow[..., c]).resize((w, h), Image.BILINEAR) for c in range(3)]
        lin = lin + g['bloom'] * np.stack([np.asarray(p) for p in planes], -1)
    lin = lin * 2 ** g['gain']
    y = (lin @ LUMA)[..., None]
    knee = 0.55  # above it the lights roll off toward 1, so a lifted sky keeps its tones
    rolled = np.where(y > knee, knee + (1 - knee) * (1 - np.exp(-(y - knee) / (1 - knee))), y)
    lin = np.clip(lin * rolled / np.maximum(y, 1e-6), 0, 1)
    v = np.power(lin, (1 - g['fill']) / 2.2)
    y = (v @ LUMA)[..., None]
    v = y + (v - y) * g['sat']
    dark = np.square(1 - np.clip(y, 0, 1))
    cast = (g['warm'] + dark * g['shade']) * np.array([1, 0.12, -1], np.float32)
    v = v * (1 + cast)
    v = 0.45 + (v - 0.45) * g['contrast']
    v = g['lift'] + v * (1 - g['lift'])
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = np.square((xx / w - 0.5) * 2) * 0.55 + np.square((yy / h - 0.5) * 2) * 0.45
    v = v * (1 - g['vignette'] * np.square(r2))[..., None]
    # grain, the same for a frame in every run; it also keeps smooth skies from banding
    grain = np.random.default_rng(frame).normal(0, 1, (h, w)).astype(np.float32)
    return np.clip(v + (grain * 0.006 * min(1, h / 800))[..., None], 0, 1)


def look_of(shot, frame):
    """The grade of a frame: a time lapse goes from one to another as its light does."""
    if not shot.get('grade2'):
        return shot['grade']
    t = (frame - shot['start']) / (shot['end'] - shot['start'])
    a, b = shot['turn']
    return shot['grade'], shot['grade2'], smooth((t - a) / (b - a))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def share(title, sec):
    """How much of a title shows (path.mjs titleShare)."""
    return smooth((sec - title['from']) / title['fade']) * smooth(
        (title['to'] - sec) / title.get('fadeOut', title['fade'])
    )


def words(title, size, fonts):
    """The title as a mask (0 to 255) over the whole frame. Sizes are shares of the height."""
    w, h = size
    k = 3  # drawn larger, then taken down: thin letters keep their shape
    mask = Image.new('L', (w, h), 0)
    top = title['y'] * h
    for line in title['lines']:
        px = line['size'] * h
        font = ImageFont.truetype(
            str(Path(fonts) / f'InterDisplay-{line["weight"]}.otf'), round(px * k)
        )
        track = px * k * line.get('track', 0.012)
        widths = [
            font.getlength(line['text'][: i + 1]) - font.getlength(line['text'][:i])
            for i in range(len(line['text']))
        ]
        long = sum(widths) + track * (len(widths) - 1)
        tall = round(px * k * 1.5)
        im = Image.new('L', (round(long) + 8 * k, tall), 0)
        d, x = ImageDraw.Draw(im), 4.0 * k
        for ch, cw in zip(line['text'], widths, strict=False):
            d.text((x, px * k * 1.1), ch, font=font, fill=255, anchor='ls')
            x += cw + track
        im = im.resize((round(im.width / k), round(tall / k)), Image.LANCZOS)
        top += line.get('gap', 0) * h
        left = title['x'] * w if title['align'] == 'left' else title['x'] * w - im.width / 2
        # through itself: a line's empty box must not wipe the letters above it
        mask.paste(255, (round(left), round(top - px * 1.1)), im)
        top += px * 1.0
    return mask


@lru_cache(maxsize=2)
def tile(path, px):
    """The crest as it is, on its own white square with the viewer's round corners."""
    im = Image.open(path).convert('RGB').resize((px, px), Image.LANCZOS)
    k = 4
    cover = Image.new('L', (px * k, px * k), 0)
    ImageDraw.Draw(cover).rounded_rectangle((0, 0, px * k - 1, px * k - 1), px * k * 14 / 72, 255)
    cover = cover.resize((px, px), Image.LANCZOS)
    return [np.asarray(i, np.float32) / 255 for i in (im, cover)]


def with_titles(v, titles, sec, fonts, crest=None):
    h, w, _ = v.shape
    for t in sorted(titles, key=lambda t: 'crest' in t):  # the crest last: no shade falls on it
        a = share(t, sec)
        if a <= 0:
            continue
        if t.get('crest'):
            c, px = t['crest'], round(t['crest']['size'] * h)
            colours, cover = tile(crest, px)
            y, x = round(c['y'] * h), round(c['x'] * w - px / 2)
            k, v = a * cover[..., None], v.copy()
            v[y : y + px, x : x + px] = v[y : y + px, x : x + px] * (1 - k) + colours * k
            continue
        mask = words(t, (w, h), fonts)
        unit = h if w > h else w * 1.5
        wide, near = (
            np.asarray(mask.filter(ImageFilter.GaussianBlur(unit * k)), np.float32) / 255
            for k in (0.075, 0.012)
        )
        letters = np.asarray(mask, np.float32) / 255
        # a shade behind the letters keeps them readable on snow and sky: so wide that it looks like
        # the sky's own, and a close one for their edges
        dark = np.clip(wide * 2.4, 0, 0.32) + np.clip(near * 0.55, 0, 0.3)
        v = v * (1 - a * dark)[..., None]
        v = v + (np.array([1.0, 0.985, 0.955], np.float32) - v) * (a * letters * 0.97)[..., None]
    return v


def picture(job):
    """One finished frame as bytes. `job`: what main() put together for it."""
    path, look, frame, titles, fps, frames, fonts, crest = job
    rgb = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255
    v = grade(rgb, look, frame)
    sec, end = frame / fps, frames / fps
    v = v * smooth((sec + 0.02) / 1.6)  # up from black, and down to it at the last beat
    v = with_titles(v, titles, sec, fonts, crest)
    v = v * smooth((end - sec - 0.05) / 1.1)
    return (np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8)


def sheet(plan, jobs, target):
    """Three frames of each shot (near its start, middle and end), graded, with their numbers."""
    by, rows, wide = {j[2]: j for j in jobs}, [], plan['width'] > plan['height']
    for s in plan['shots']:
        have = [f for f in by if s['start'] <= f < s['end']]
        rows.append(
            (
                s['name'],
                [have[round(k * (len(have) - 1))] for k in (0.06, 0.5, 0.96)] if have else [],
            )
        )
    tw = 600 if wide else 200
    th, cols = round(tw * plan['height'] / plan['width']), 1 if wide else 3
    im = Image.new('RGB', (tw * 3 * cols, (th + 18) * -(-len(rows) // cols)), (18, 18, 18))
    d = ImageDraw.Draw(im)
    for i, (name, fs) in enumerate(rows):
        for k, f in enumerate(fs):
            x, y = (i % cols * 3 + k) * tw, i // cols * (th + 18)
            im.paste(Image.fromarray(picture(by[f])).resize((tw, th), Image.LANCZOS), (x, y + 18))
            d.text((x + 4, y + 3), f'{name}  {f}  {f / plan["fps"]:.1f} s', fill=(220, 220, 220))
    im.save(target, quality=88)


def holds(plan):
    """(frame, number of frames it stays) of each picture. A shot's last one may be shorter than
    the step, so a preview is as long as the film and its words and cuts stay with the sound."""
    return [
        (f, min(plan['step'], s['end'] - f))
        for s in plan['shots']
        for f in range(s['start'], s['end'], plan['step'])
    ]


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument('out', type=Path)
    ap.add_argument('--cut', default='wide')
    ap.add_argument('--audio', type=Path)
    ap.add_argument('--sheet', action='store_true')
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument('--crf', default='16')
    ap.add_argument(
        '--fonts',
        default=FONTS,
        help='folder with the Inter Display fonts (InterDisplay-Light.otf, -Regular.otf)',
    )
    ap.add_argument('--crest', type=Path, help='the crest as a picture (OUT/crest.png)')
    a = ap.parse_args()
    plan = json.loads((a.out / f'{a.cut}.json').read_text())
    fps = plan['fps']
    look = {f: look_of(s, f) for s in plan['shots'] for f in range(s['start'], s['end'])}
    files = {int(p.stem): p for p in sorted((a.out / a.cut).glob('[0-9]*.[pj][np]g'))}
    stay = holds(plan)
    want = [f for f, _ in stay]
    missing = [f for f in want if f not in files]
    if missing:
        print(f'{len(missing)} of {len(want)} frames are missing, from {missing[0]} on:')
        print('the last picture before each stands in')
    crest = a.crest or a.out / 'crest.png'
    if any(t.get('crest') for t in plan['titles']) and not crest.exists():
        raise SystemExit(
            f'the end title needs the crest: {crest} is missing (capture.mjs writes it, or --crest)'
        )
    jobs, last = [], next(iter(files.values()), None)
    if last is None:
        raise SystemExit(f'no frames in {a.out / a.cut}')
    for f in want:
        last = files.get(f, last)
        jobs.append((last, look[f], f, plan['titles'], fps, plan['frames'], a.fonts, crest))
    video = a.out / f'{a.cut}.mp4'
    cmd = [
        'ffmpeg',
        '-y',
        '-loglevel',
        'error',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'rgb24',
        '-s',
        f'{plan["width"]}x{plan["height"]}',
        '-r',
        str(fps),
        '-i',
        '-',
    ]
    if a.audio:
        cmd += [
            '-i',
            str(a.audio),
            '-map',
            '0:v',
            '-map',
            '1:a',
            '-c:a',
            'aac',
            '-b:a',
            '256k',
            '-shortest',
        ]
    cmd += [
        '-r',
        str(fps),
        '-c:v',
        'libx264',
        '-preset',
        'slow',
        '-crf',
        a.crf,
        '-pix_fmt',
        'yuv420p',
        '-vf',
        'scale=out_color_matrix=bt709:out_range=tv',
        '-colorspace',
        'bt709',
        '-color_primaries',
        'bt709',
        '-color_trc',
        'bt709',
        '-movflags',
        '+faststart',
        str(video),
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with ProcessPoolExecutor(a.workers) as pool:
        for i in range(0, len(jobs), 64):  # in small lots: a full-size frame is several megabytes
            pictures = pool.map(picture, jobs[i : i + 64])
            for im, (_, n) in zip(pictures, stay[i : i + 64], strict=True):
                for _ in range(n):
                    ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait():
        raise SystemExit('ffmpeg failed')
    print(video)
    if a.sheet:
        sheet(plan, jobs, a.out / f'{a.cut}-sheet.jpg')
        print(a.out / f'{a.cut}-sheet.jpg')


if __name__ == '__main__':
    main()
