"""Integration checks. Requires XeLaTeX and poppler-utils."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get("SHEET_SKILL", ROOT / "skills" / "cheating-paper-builder"))
SCRIPT = SKILL / "scripts" / "build.py"


class SheetTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="exam sheet ")
        self.addCleanup(td.cleanup)
        self.work = Path(td.name)
        self.out = self.work / "result"

    def run_job(self, body, *flags, success=True):
        src = self.work / "main part.tex"
        src.write_text(body, encoding="utf-8")
        p = subprocess.run([sys.executable, str(SCRIPT), str(src), "--out",
                            str(self.out), *flags], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0 if success else 1, p.stdout + p.stderr)
        self.assertEqual((self.out / "CheatSheet.pdf").exists(), success)
        return json.loads((self.out / "checks.json").read_text(encoding="utf-8"))

    def test_bilingual_rebuild(self):
        result = self.run_job(r"\begin{sheetcols}{\SheetColumns}\topic{级数 Series}"
                              r"\(\sum_{n=1}^{\infty}n^{-p}\)\par\end{sheetcols}",
                              "--require", "级数", "--paper", "a5", "--landscape",
                              "--columns", "2", "--pages", "1", "--min-pt", "8")
        self.assertEqual(result["pages"], 1)
        self.assertGreaterEqual(result["body_pt"], 8)
        self.assertTrue((self.out / "page-1.png").is_file())
        fresh = self.work / "fresh"
        fresh.mkdir()
        data = (self.out / "CheatSheet.tex").read_bytes()
        self.assertNotIn(b"Geometric", data)
        (fresh / "CheatSheet.tex").write_bytes(data)
        subprocess.run(["xelatex", "-no-shell-escape", "-interaction=nonstopmode",
                        "-halt-on-error", "CheatSheet.tex"], cwd=fresh,
                       stdout=subprocess.DEVNULL, check=True)
        for d in [fresh, self.out]:
            subprocess.run(["pdftoppm", "-singlefile", "-r", "96", "-gray",
                            "CheatSheet.pdf", "test"], cwd=d, check=True)
        self.assertEqual((fresh / "test.pgm").read_bytes(), (self.out / "test.pgm").read_bytes())

    def test_one_sheet(self):
        r = self.run_job(r"Front\newpage Back", "--paper", "letter")
        self.assertEqual(r["pages"], 2)
        self.assertTrue((self.out / "page-2.png").exists())

    def test_over_budget(self):
        r = self.run_job(r"Front\newpage Back", "--pages", "1", "--min-pt", "7", success=False)
        self.assertIn("page limit", str(r))

    def test_wide(self):
        r = self.run_job(r"\noindent\hbox{\rule{250mm}{1pt}}", "--min-pt", "7", success=False)
        self.assertIn("Overfull", str(r))

    def test_blank_side(self):
        r = self.run_job(r"Front\newpage\null", "--min-pt", "7", success=False)
        self.assertIn("blank", str(r))

    def test_keywords(self):
        r = self.run_job("Series", "--require", "Taylor", success=False)
        self.assertIn("Taylor", str(r))

    def test_smaller_type(self):
        r = self.run_job(r"\noindent\hbox{\rule{30em}{1pt}}",
                         "--min-pt", "8", "--max-pt", "9", "--paper", "a5", "--margin-mm", "30")
        self.assertLess(r["body_pt"], 9)
        self.assertGreaterEqual(r["body_pt"], 8)

    def test_missing_glyph(self):
        r = self.run_job("Test " + chr(0x10FFFE), success=False)
        self.assertIn("Missing character", str(r))

    def test_margin(self):
        r = self.run_job(r"\noindent\hspace*{-4mm}X", "--min-pt", "7", success=False)
        self.assertIn("ink in margin", str(r))

    def test_figures(self):
        import base64
        folder = self.work / "assets"
        folder.mkdir()
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
        (folder / "dot.png").write_bytes(png)
        self.run_job(r"Figure \includegraphics[width=3mm]{figures/dot.png}",
                     "--figures", str(folder))
        self.assertEqual((self.out / "figures" / "dot.png").read_bytes(), png)

    def test_reference(self):
        r = self.run_job(r"See \ref{absent}", success=False)
        self.assertIn("Unresolved", str(r))

    def test_no_overwrite(self):
        self.out.mkdir()
        f = self.out / "CheatSheet.pdf"
        f.write_bytes(b"keep")
        p = subprocess.run([sys.executable, str(SCRIPT), __file__, "--out", str(self.out)],
                           capture_output=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(f.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
