"""How the picture moves from frame to frame in finished segments: shift of the middle in pixels (phase correlation) and the mean change of light. motion.py SHOT... (the 4:3 cut at 720 x 540)"""

import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import machine

for n in sys.argv[1:]:
    b = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            f"{machine.WORK}/travel/seg/{n}.mkv",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ],
        capture_output=True,
    ).stdout
    a = np.frombuffer(b, np.uint8).reshape(-1, 540, 720).astype(np.float32)
    c = cv2.createHanningWindow((640, 300), cv2.CV_32F)
    s = [
        cv2.phaseCorrelate(
            cv2.GaussianBlur(a[i][130:430, 40:680], (0, 0), 2),
            cv2.GaussianBlur(a[i + 1][130:430, 40:680], (0, 0), 2),
            c,
        )[0]
        for i in range(len(a) - 1)
    ]
    m = a[:, 40:500, 40:680].mean((1, 2))
    d = np.abs(np.diff(a, axis=0)).mean((1, 2))
    print(
        n,
        len(a),
        "\n dx",
        " ".join(f"{x:.1f}" for x, y in s),
        "\n dy",
        " ".join(f"{y:.1f}" for x, y in s),
        "\n light",
        " ".join(f"{x:.0f}" for x in m[::4]),
        "| biggest step",
        round(float(np.abs(np.diff(m)).max()), 2),
        "\n change",
        " ".join(f"{x:.1f}" for x in d),
    )
