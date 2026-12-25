"""The tiles' snapshot labels (tools/web-export/manifest.py); the viewer shows "Model updated"."""

import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class SavedTime(unittest.TestCase):
    def label(self, when):
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder) / "model.blend"
            model.write_bytes(b"")
            at = datetime.datetime.fromisoformat(when).timestamp()
            os.utime(model, (at, at))
            env = {
                **os.environ,
                "OUT": folder,
                "FILE": str(model),
                "LABEL_TILES": "t_0_0",
                "TZ": "UTC",
            }
            for name in [n for n in env if n.startswith("SOURCE_")]:
                del env[name]
            script = ROOT / "tools" / "web-export" / "manifest.py"
            subprocess.run([sys.executable, str(script)], env=env, check=True, capture_output=True)
            return json.loads((Path(folder) / "labels" / "t_0_0.json").read_text())["saved"]

    def test_the_time_is_the_campus_time_whatever_the_machine_keeps(self):
        # an export in the evening at the campus, on a machine that keeps universal time
        self.assertEqual(self.label("2026-07-02T02:30:00+00:00"), "July 1, 2026, 10:30 PM ET")
        self.assertEqual(self.label("2026-12-26T01:05:00+00:00"), "December 25, 2026, 8:05 PM ET")


if __name__ == "__main__":
    unittest.main()
