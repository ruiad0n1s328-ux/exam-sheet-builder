"""End-to-end cases for the private topic index and constrained layout."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_build import SCRIPT

ROW = {"id": "Q1", "topic": "比值判别", "source": "Mock Paper Q1",
       "needs": ["ratio", "limit-one"]}
BODY = r"\sheetmark{ratio}Ratio\newpage\sheetmark{limit-one}Boundary"


class ReviewTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.work = Path(td.name)
        self.out = self.work / "result"

    def invoke(self, body, *flags, rows=None, code=0):
        src = self.work / "body.tex"
        src.write_text(body, encoding="utf-8")
        cmd = [sys.executable, str(SCRIPT), str(src), "--out", str(self.out), *flags]
        if rows is not None:
            index = self.work / "exam.json"
            index.write_text(json.dumps(rows), encoding="utf-8")
            cmd.extend(["--audit", str(index)])
        proc = subprocess.run(cmd, text=True, capture_output=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.assertEqual((self.out / "CheatSheet.pdf").exists(), code == 0)
        if code != 2:
            return json.loads((self.out / "checks.json").read_text(encoding="utf-8"))

    def test_missing_compulsory_condition(self):
        r = self.invoke(r"\sheetmark{ratio}Ratio", "--require", "Ratio", rows=[ROW], code=1)
        self.assertEqual(r["audit"]["items"][0]["missing"], ["limit-one"])
        self.assertIn("limit-one", (self.out / "audit.md").read_text(encoding="utf-8"))
        self.assertEqual(len(r["attempts"]), 1)

    def test_link_to_actual_page_and_review(self):
        note = "</script><b>demo</b>"
        r = self.invoke(BODY, "--review", rows=[dict(ROW, note=note)])
        a = r["audit"]
        self.assertEqual(a["counts"]["linked"], 1)
        self.assertEqual([pt["page"] for pt in a["items"][0]["points"]], [1, 2])
        self.assertTrue(all(0 < pt["x"] < 1 and 0 < pt["y"] < 1
                            for pt in a["items"][0]["points"]))
        html = (self.out / "review.html").read_text(encoding="utf-8")
        self.assertNotIn(note, html)
        self.assertIn("data:image/png;base64,", html)
        self.assertNotIn("Mock Paper", (self.out / "CheatSheet.tex").read_text(encoding="utf-8"))
        text = subprocess.check_output(["pdftotext", str(self.out / "CheatSheet.pdf"), "-"])
        self.assertNotIn(b"limit-one", text)
        self.assertNotIn(b"Mock Paper", text)

    def test_optional_gaps(self):
        r = self.invoke(r"\sheetmark{ratio}Ratio", rows=[
            dict(ROW, required=False), dict(ROW, id="Q2", needs=["z"], required=False)])
        self.assertEqual(r["audit"]["counts"], {"linked": 0, "partial": 1, "missing": 1})
        self.assertFalse((self.out / "review.html").exists())

    def test_duplicate_marker(self):
        r = self.invoke(r"\sheetmark{a}Alpha \sheetmark{a}Another", code=1)
        self.assertIn("duplicate", r["error"].lower())

    def test_duplicate_row(self):
        r = self.invoke(BODY, rows=[ROW, ROW], code=1)
        self.assertEqual(r["attempts"], [])
        self.assertIn("duplicate", r["error"].lower())

    def test_bad_manifest(self):
        r = self.invoke(BODY, rows=[dict(ROW, required="false")], code=1)
        self.assertIn("required", r["error"])
        self.assertEqual(r["attempts"], [])

    def test_landscape_layout_and_override(self):
        config = self.work / "layout.json"
        config.write_text(json.dumps({"landscape": True, "paper": "a5", "columns": 2,
                                      "theme": "ink", "pages": 1, "min_pt": 8}), encoding="utf-8")
        r = self.invoke(r"\begin{sheetcols}{\SheetColumns}\topic{标题} Test"
                        r"\columnbreak \pitfall{注意} Test \end{sheetcols}",
                        "--layout", str(config), "--portrait", "--columns", "3")
        self.assertEqual(r["columns"], 3)
        self.assertFalse(r["landscape"])
        self.assertEqual(r["theme"], "ink")
        self.assertEqual(r["paper"], "a5")
        self.assertEqual(r["body_pt"], 8)
        self.assertEqual(len(r["column_depth"][0]), 3)
        clean = json.loads((self.out / "layout.json").read_text(encoding="utf-8"))
        self.assertNotIn("audit", clean)
        self.assertEqual(clean["columns"], 3)

    def test_auto_tries_wider_columns_before_smaller_type(self):
        r = self.invoke(r"\begin{sheetcols}{\SheetColumns}\noindent\hbox{\rule{80mm}{1pt}}"
                        r"\par\end{sheetcols}", "--columns", "auto")
        self.assertEqual([t["columns"] for t in r["attempts"]], [3, 2])
        self.assertEqual(r["body_pt"], 6.5)
        self.assertEqual(r["columns"], 2)
        self.assertLess(max(r["column_depth"][0]), 0.2)

    def test_unsafe_layout_key(self):
        bad = self.work / "profile.json"
        bad.write_text('{"out":"other-dir"}', encoding="utf-8")
        self.invoke("OK", "--layout", str(bad), code=2)

    def test_manual_breaks_keep_default(self):
        r = self.invoke(r"\begin{sheetcols}{\SheetColumns}A\columnbreak B\columnbreak C"
                        r"\end{sheetcols}", "--columns", "auto")
        self.assertEqual(r["columns"], 3)
        self.assertEqual(len(r["attempts"]), 1)
        self.assertTrue(max(r["column_depth"][0]) < 0.1)

    def test_nonprinting_positions(self):
        r = self.invoke(r"\sheetmark{alpha}First\par\sheetmark{beta}Second",
                        rows=[dict(ROW, needs=["alpha", "beta"])])
        pts = r["audit"]["items"][0]["points"]
        self.assertLess(pts[0]["y"], pts[1]["y"])
        png = (self.out / "page-1.png").read_bytes()
        self.out = self.work / "plain"
        self.invoke(r"First\par Second")
        self.assertEqual(png, (self.out / "page-1.png").read_bytes())

    def test_empty_needs(self):
        r = self.invoke("Sheet", rows=[dict(ROW, needs=[])], code=1)
        self.assertEqual(r["attempts"], [])
        self.assertIn("needs", r["error"])

    def test_formula_only(self):
        r = self.invoke(r"\(\sheetmark{ratio}L<1\Rightarrow\sum|a_n|<\infty\)"
                        r"\(\sheetmark{limit-one}L=1\nRightarrow\sum|a_n|<\infty\)",
                        "--pages", "1", rows=[ROW])
        self.assertEqual(r["audit"]["counts"]["linked"], 1)


if __name__ == "__main__":
    unittest.main()
