#!/usr/bin/env python3
"""Runs the Python tests (tests/py) one process per file, as many at a time as there are cores. A
file of SPLIT gets a process for each of its tests.

`python3 -m unittest discover -s tests/py` runs the same tests one after the other: with a plan and
a builder for each building that came to 8 minutes. CI also shares the files between jobs (--part).

    python3 tools/ci/py_tests.py [--jobs N] [--part K/N] [NAME ...]    NAME: a part of a file's name
"""

import argparse
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parents[2] / "tests" / "py"
SPLIT = {"test_town_green"}  # each test builds another church: 3 minutes one after the other


def units(file):
    """What gets a process of its own: the file's module, or each of its tests."""
    if file.stem not in SPLIT:
        return [file.stem]
    found = re.findall(r"^class (\w+)\(|^    def (test_\w+)", file.read_text(), re.M)
    out, home = [], None
    for cls, test in found:
        home = cls or home
        if test:
            out.append(f"{file.stem}.{home}.{test}")
    return out


def run(module):
    """(module, tests run, passed, seconds, output) of one file."""
    start = time.monotonic()
    # one thread for numpy's own maths: the files share the cores already
    env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
    done = subprocess.run(
        [sys.executable, "-m", "unittest", module],
        check=False,
        cwd=HERE,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    ran = re.search(r"^Ran (\d+) tests?", done.stdout, re.M)
    count = int(ran[1]) if ran else 0
    # a file without a single test is a mistake too: a misnamed class would go unseen
    return module, count, done.returncode == 0 and count > 0, time.monotonic() - start, done.stdout


def main():
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("names", nargs="*")
    ask.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ask.add_argument("--part", default="1/1", help="K/N: every Nth file from the Kth, by size")
    args = ask.parse_args()
    part, parts = map(int, args.part.split("/"))
    if not 1 <= part <= parts:
        ask.error("--part K/N needs K from 1 to N")
    # the name too: two files of one size must stand in the same order on every machine (--part)
    files = sorted(HERE.glob("test_*.py"), key=lambda f: (-f.stat().st_size, f.name))
    files = [f for f in files if not args.names or any(n in f.stem for n in args.names)]
    modules = [u for f in files for u in units(f)]
    if not modules:
        sys.exit("no test file has such a name")
    modules = modules[part - 1 :: parts]
    if not modules:
        sys.exit("no test file is left for this part")
    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(run, modules))
    failed = [r for r in results if not r[2]]
    for module, _, _, _, output in failed:
        print(f"\n===== {module}\n{output}")
    slow = sorted(results, key=lambda r: -r[3])[:5]
    print("slowest: " + ", ".join(f"{r[0]} {r[3]:.0f} s" for r in slow))
    print(f"{sum(r[1] for r in results)} tests in {len(results)} processes, {len(failed)} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
