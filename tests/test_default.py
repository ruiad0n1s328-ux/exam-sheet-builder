"""Build the public starter with defaults, a saved layout and grayscale output."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_build import ROOT, SCRIPT

SAMPLE = ROOT / "examples" / "quickstart.tex"


class DefaultTests(unittest.TestCase):
    def make(self, directory, *args):
        out = Path(directory) / "out"
        subprocess.run([sys.executable, str(SCRIPT), str(SAMPLE), "--out",
                        str(out), *args], check=True, stdout=subprocess.PIPE)
        return json.loads((out / "checks.json").read_text(encoding="utf-8")), out

    def pixels(self, out):
        data = subprocess.check_output(
            ["pdftoppm", "-r", "144", "-singlefile", str(out / "CheatSheet.pdf")])
        return data.split(b"\n255\n", 1)[1]

    def test_default(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as d2:
            report, out = self.make(d)
            keys = ("columns", "theme", "paper", "landscape", "body_pt",
                    "margin_mm", "page_limit", "pages")
            self.assertEqual([report[k] for k in keys],
                             [3, "lecture", "a4", False, 6.5, 7, 2, 1])
            self.assertTrue(all(report["column_depth"][0]))
            pixels = self.pixels(out)
            self.assertNotEqual(pixels[::3], pixels[2::3])
            _, out2 = self.make(d2, "--layout", str(out / "layout.json"))
            self.assertEqual((out / "page-1.png").read_bytes(),
                             (out2 / "page-1.png").read_bytes())

    def test_grayscale(self):
        with tempfile.TemporaryDirectory() as d:
            report, out = self.make(d, "--theme", "lecture-mono", "--pages",
                                    "1", "--min-pt", "8")
            self.assertEqual(report["body_pt"], 8)
            pixels = self.pixels(out)
            self.assertEqual(pixels[::3], pixels[1::3])
            self.assertEqual(pixels[::3], pixels[2::3])
