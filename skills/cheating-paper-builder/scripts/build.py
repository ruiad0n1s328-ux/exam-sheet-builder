"""Fit a trusted LaTeX body to a page budget, verify the export, render previews."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unicodedata

import sheet_review

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "CheatSheet.tex"
PAPER = {"a4": (210, 297), "a5": (148, 210), "letter": (215.9, 279.4)}
BASE = "CheatSheet"
PDF = BASE + ".pdf"
TEX = BASE + ".tex"
TOOLS = ("xelatex", "pdfinfo", "pdftoppm", "pdftotext")


THEMES = ("lecture", "lecture-mono", "mono", "ink")
LAYOUT_KEYS = ("pages", "paper", "landscape", "columns", "theme", "min_pt", "max_pt", "margin_mm")


def parse_config(parser, path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        parser.error(f"Cannot read layout: {e}")
    if not isinstance(data, dict) or set(data) - set(LAYOUT_KEYS):
        parser.error("Only layout settings are allowed in --layout.")
    for k, v in data.items():
        if k in ("min_pt", "max_pt", "margin_mm"):
            ok = type(v) in (float, int) and -1000 < v < 1000
        elif k == "columns":
            ok = v == "auto" or type(v) is int and v in (2, 3, 4)
        elif k == "landscape":
            ok = isinstance(v, bool)
        elif k == "pages":
            ok = type(v) is int
        else:
            ok = isinstance(v, str) and v in (PAPER if k == "paper" else THEMES)
        if not ok:
            parser.error("Invalid layout setting: " + k)
    return data


def arguments():
    pre = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    pre.add_argument("--layout", type=Path, help="Reuse a layout.json. CLI flags take precedence.")
    opts, _ = pre.parse_known_args()
    p = argparse.ArgumentParser(description=__doc__, parents=[pre], allow_abbrev=False)
    p.add_argument("body", type=Path, help="Trusted UTF-8 .tex fragment without preamble")
    p.add_argument("--out", type=Path, required=True, help="New or empty directory")
    p.add_argument("--pages", type=int, default=2, help="Maximum PDF sides, not physical sheets")
    p.add_argument("--paper", choices=PAPER, default="a4")
    orientation = p.add_mutually_exclusive_group()
    orientation.add_argument("--landscape", action="store_true")
    orientation.add_argument("--portrait", action="store_false", dest="landscape")
    p.set_defaults(landscape=False)
    p.add_argument("--columns", choices=("2", "3", "4", "auto"), default="3")
    p.add_argument("--theme", choices=THEMES, default="lecture",
                   help="Dense lecture layout (default), grayscale variant, or classic mono/ink")
    p.add_argument("--audit", type=Path, help="Private JSON map of objectives/questions to marks")
    p.add_argument("--review", action="store_true", help="Create an offline interactive review.html")
    p.add_argument("--min-pt", type=float, help="Minimum body size (default 6 for lecture, 5.5 for classic)")
    p.add_argument("--max-pt", type=float, help="Start at 6.5 for lecture, 7 for classic, or the specified minimum if larger")
    p.add_argument("--margin-mm", type=float, help="Margin in mm (default 7 for lecture, 5 for classic)")
    p.add_argument("--require", action="append", default=[], help="Expected visible keyword, repeatable")
    p.add_argument("--figures", type=Path, help="Folder of referenced .pdf/.png/.jpg, no subfolders")
    if opts.layout:
        p.set_defaults(**parse_config(p, opts.layout))
    a = p.parse_args()
    if a.columns != "auto":
        a.columns = int(a.columns)
    lecture = a.theme in ("lecture", "lecture-mono")
    if a.margin_mm is None:
        a.margin_mm = 7.0 if lecture else 5.0
    if a.min_pt is None:
        a.min_pt = 6.0 if lecture else 5.5
    if a.max_pt is None:
        a.max_pt = max(6.5 if lecture else 7.0, a.min_pt)
    if not 1 <= a.pages <= 100 or not 1 <= a.min_pt <= a.max_pt <= 36:
        p.error("Use 1..100 pages and 1 <= min-pt <= max-pt <= 36.")
    if not 0 <= a.margin_mm <= 40:
        p.error("Use a margin from 0 to 40 mm.")
    if a.out.exists() and (not a.out.is_dir() or any(a.out.iterdir())):
        p.error("Choose a new or empty output directory. Existing files are preserved.")
    if any(not k.strip() for k in a.require):
        p.error("Each required keyword must contain text.")
    return a


def command(cwd, *args):
    proc = subprocess.run(args, cwd=cwd, env=dict(os.environ, LC_ALL="C"),
                          capture_output=True, timeout=90, stdin=subprocess.DEVNULL)
    if proc.returncode:
        msg = (proc.stdout + proc.stderr).decode("utf-8", "replace")[-1200:]
        raise ValueError(f"{args[0]} exited {proc.returncode}\n{msg}")
    return proc.stdout


def make_source(a, body, size):
    before, rest = TEMPLATE.read_text(encoding="utf-8").split("% BEGIN CONTENT")
    after = rest.split("% END CONTENT")[1]
    paper = a.paper + "paper" + (",landscape" if a.landscape else "")
    before = before.replace("[a4paper]", "[" + paper + "]")
    params = {"margin=7mm": f"margin={a.margin_mm}mm",
              r"\SheetColumns}{3}": r"\SheetColumns}{" + str(a.columns) + "}",
              r"\BodySize}{6.5}": r"\BodySize}{" + str(size) + "}",
              r"\SheetTheme}{lecture}": r"\SheetTheme}{" + a.theme + "}"}
    for tag, replacement in params.items():
        if before.count(tag) != 1:
            raise ValueError("Missing or ambiguous template setting: " + tag)
        before = before.replace(tag, replacement)
    return before + "% BEGIN CONTENT\n" + body.strip() + "\n% END CONTENT" + after


def copy_figures(a, folder, body):
    if not a.figures:
        return
    for f in a.figures.iterdir():
        if (f.is_symlink() or not f.is_file() or
                f.suffix.lower() not in {".jpg", ".jpeg", ".png", ".pdf"}):
            raise ValueError("Provide a flat directory of image files only.")
        if "{figures/" + f.name + "}" not in body:
            raise ValueError(f"Remove unreferenced asset or specify its full filename: {f.name}")
        (folder / "figures").mkdir(exist_ok=True)
        shutil.copyfile(f, folder / "figures" / f.name)


def normalize(s):
    return "".join(unicodedata.normalize("NFKC", s).split()).casefold()


def column_depth(mask, w, h, margin, columns, gap_mm):
    """Estimate last ink height inside each nominal column, excluding its gutters."""
    per_mm = 144 / 25.4
    inset, gap = round(margin * per_mm), gap_mm * per_mm
    span = (w - 2 * inset + gap) / columns
    height = h - 2 * inset
    depths = []
    for j in range(columns):
        left = round(inset + j * span)
        right = round(inset + (j + 1) * span - gap)
        depth = 0.0
        for y in range(h - inset - 1, inset - 1, -1):
            if 1 in mask[y*w + left:y*w + right]:
                depth = round((y - inset + 1) / height, 3)
                break
        depths.append(depth)
    return depths


def raster_check(folder, index, margin, columns, gap_mm):
    # At 144 dpi two pixels equal one PDF point. Allow 0.8 mm for ink overhang.
    data = command(folder, "pdftoppm", "-gray", "-singlefile", "-r", "144",
                   "-f", str(index), "-l", str(index), PDF)
    header = re.match(rb"P5\s+(\d+)\s+(\d+)\s+255\r?\n", data)
    if not header:
        raise ValueError("Unexpected Poppler raster format")
    w, h = map(int, header.groups())
    pixels = data[header.end():]
    if len(pixels) != w*h:
        raise ValueError("Truncated raster")
    if not pixels.strip(b"\xff"):
        return f"page {index} blank", []
    edge = max(0, math.floor((margin - 0.8) * 144 / 25.4))
    mask = pixels.translate(bytes(0 if i >= 230 else 1 for i in range(256)))
    if edge:
        if (any(mask[:w*edge]) or any(mask[-w*edge:]) or
                any(1 in mask[j-edge:j+edge] for j in range(w*edge, w*(h-edge+1), w))):
            return f"page {index} ink in margin", []
    return None, column_depth(mask, w, h, margin, columns, gap_mm)


def inspect_pdf(a, folder):
    info = command(folder, "pdfinfo", PDF).decode("utf-8", "replace")
    m = re.search(r"^Pages:\s+(\d+)", info, re.M)
    if not m or int(m[1]) == 0:
        raise ValueError("No readable PDF pages")
    n = int(m[1])
    if n > a.pages:
        return n, [f"page limit {a.pages} exceeded ({n})"], []
    info = command(folder, "pdfinfo", "-f", "1", "-l", str(n), PDF).decode("utf-8", "replace")
    dims = re.findall(r"Page\s+\d+\s+size:\s+([\d.]+) x ([\d.]+) pts", info)
    expected = PAPER[a.paper][::-1] if a.landscape else PAPER[a.paper]
    if len(dims) != n or any(abs(float(pt)*25.4/72-mm) > 0.6
                             for d in dims for pt, mm in zip(d, expected)):
        raise ValueError("Unexpected paper dimensions or orientation")
    issues, depths = [], []
    for i in range(1, n+1):
        issue, depth = raster_check(folder, i, a.margin_mm, a.columns,
                                    1.8 if a.theme in ("lecture", "lecture-mono") else 2.5)
        depths.append(depth)
        if issue:
            issues.append(issue)
    if a.require:
        data = command(folder, "pdftotext", "-enc", "UTF-8", PDF, "-").decode("utf-8")
        pages = [normalize(t) for t in data.split("\f")]
        for k in a.require:
            if not any(normalize(k) in page for page in pages):
                issues.append(f"missing keyword: {k}")
    return n, issues, depths


def trial(a, folder, body, size):
    copy_figures(a, folder, body)
    (folder / TEX).write_text(make_source(a, body, size), encoding="utf-8")
    for _ in range(2):
        command(folder, "xelatex", "-no-shell-escape", "-interaction=nonstopmode",
                "-file-line-error", "-halt-on-error", TEX)
    log = (folder / (BASE + ".log")).read_text(encoding="utf-8", errors="replace")
    if "Missing character:" in log:
        raise ValueError(next(s for s in log.splitlines() if "Missing character:" in s))
    if "There were undefined references" in log or ("Citation " in log and "undefined" in log):
        raise ValueError("Unresolved reference or citation")
    issues = [s for s in log.splitlines() if re.search(r"Overfull \\[hv]box", s)]
    warnings = [s for s in log.splitlines() if "Warning:" in s]
    pages, other, depths = inspect_pdf(a, folder)
    return dict(body_pt=size, columns=a.columns, pages=pages, column_depth=depths,
                issues=issues + other, warnings=warnings)


def record_json(target, data):
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def finish(a, folder, report, attempt, items):
    marks = sheet_review.positions(folder / (BASE + ".positions"), attempt["pages"])
    if items:
        index = sheet_review.link_items(items, marks)
        report["audit"] = index
        sheet_review.write_audit(a.out / "audit.md", index)
        if index["blocked"]:
            raise ValueError("Required marks missing. See audit.md for: " + ", ".join(index["blocked"]))
    for field in ("pages", "columns", "body_pt", "column_depth"):
        report[field] = attempt[field]
    for i in range(1, attempt["pages"] + 1):
        command(folder, "pdftoppm", "-png", "-singlefile", "-r", "144",
                "-f", str(i), "-l", str(i), PDF, f"page-{i}")
    record_json(folder / "layout.json", {k: getattr(a, k) for k in LAYOUT_KEYS})
    if a.review:
        sheet_review.write_preview(folder, report)
    if (folder / "figures").exists():
        shutil.copytree(folder / "figures", a.out / "figures")
    files = [f"page-{i}.png" for i in range(1, attempt["pages"] + 1)]
    if a.review:
        files.append("review.html")
    for name in files + ["layout.json", TEX, PDF]:
        shutil.copyfile(folder / name, a.out / name)
    report["status"] = "passed"


def build(a, report):
    items = sheet_review.read_items(a.audit)
    missing = [name for name in TOOLS if not shutil.which(name)]
    if missing:
        raise ValueError("Missing tools: " + ", ".join(missing))
    body = a.body.read_text(encoding="utf-8-sig")
    if not body.strip() or r"\documentclass" in body or r"\begin{document}" in body:
        raise ValueError("Supply a nonempty LaTeX body without document wrapper.")
    flexible = (a.columns == "auto" and r"\SheetColumns" in body
                and r"\columnbreak" not in body)
    initial = 3 if a.columns == "auto" else a.columns
    size = a.max_pt
    while True:
        candidates = [initial]
        while candidates:
            a.columns = candidates.pop(0)
            with TemporaryDirectory(prefix="sheet-") as temp:
                folder = Path(temp)
                attempt = trial(a, folder, body, size)
                report["attempts"].append(attempt)
                issues = attempt["issues"]
                if not issues:
                    finish(a, folder, report, attempt, items)
                    return
                if any(i.startswith("missing keyword:") for i in issues):
                    raise ValueError("Check keyword extraction. " + " | ".join(issues[:4]))
                if flexible and a.columns == initial:
                    # A wider column can rescue a long equation without shrinking it.
                    tight = any("hbox" in i or "margin" in i for i in issues)
                    candidates.extend([2, 4] if tight else [4, 2])
        if size <= a.min_pt:
            raise ValueError("Review the content or layout. " + " | ".join(issues[:4]))
        size = max(a.min_pt, round(size - 0.5, 4))


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    report = dict(status="failed", attempts=[], paper=a.paper, landscape=a.landscape,
                  page_limit=a.pages, columns=a.columns, requested_columns=a.columns,
                  theme=a.theme, min_pt=a.min_pt, max_pt=a.max_pt, margin_mm=a.margin_mm,
                  required=a.require)
    try:
        build(a, report)
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        report["error"] = str(error)
    record_json(a.out / "checks.json", report)
    if report["status"] != "passed":
        print(report["error"], file=sys.stderr)
        return 1
    print(f'{report["pages"]} page(s), {report["body_pt"]} pt. Review previews and checks.json.')
    if "audit" in report:
        print("Marker locations (not a content grade):", report["audit"]["counts"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
