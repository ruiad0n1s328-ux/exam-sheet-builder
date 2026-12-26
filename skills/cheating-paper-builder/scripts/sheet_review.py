"""Private topic index, XeTeX page coordinates and a standalone local preview."""
import base64
import html
import json
from pathlib import Path
import re

KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}")
FIELDS = {"id", "topic", "source", "note", "needs", "required"}


def read_items(path):
    if path is None:
        return []
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Audit must be a nonempty JSON array.")
    seen = set()
    for i, row in enumerate(rows, 1):
        prefix = f"Audit item {i}: "
        if not isinstance(row, dict) or set(row) - FIELDS:
            raise ValueError(prefix + "invalid object or unknown fields")
        for field in ("id", "topic", "source", "note"):
            value = row.get(field, "" if field == "note" else None)
            if not isinstance(value, str) or (field != "note" and not value.strip()):
                raise ValueError(prefix + "expected text for " + field)
            row[field] = value.strip()
        if row["id"] in seen:
            raise ValueError(prefix + "duplicate id " + row["id"])
        seen.add(row["id"])
        if not isinstance(row.setdefault("required", True), bool):
            raise ValueError(prefix + "required must be a JSON boolean")
        needs = row.get("needs")
        if (not isinstance(needs, list) or not needs or
                any(not isinstance(k, str) or not KEY.fullmatch(k) for k in needs)
                or len(set(needs)) != len(needs)):
            raise ValueError(prefix + "needs must be a nonempty list of unique mark IDs")
    return rows


def positions(path, pages):
    """Read marks at shipout, after column balancing. PDF origin is bottom left."""
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if len(fields) != 6 or not KEY.fullmatch(fields[0]):
            raise ValueError("Invalid sheetmark. Use a short ASCII identifier.")
        key = fields[0]
        if key in result:
            raise ValueError("Duplicate sheetmark: " + key)
        page, x, y, width, height = map(int, fields[1:])
        if not (1 <= page <= pages and 0 <= x <= width and 0 <= y <= height
                and width > 0 and height > 0):
            raise ValueError("Invalid coordinates for " + key)
        result[key] = dict(key=key, page=page, x=round(x/width, 6), y=round(1-y/height, 6))
    return result


def link_items(rows, marks):
    items, blocked = [], []
    counts = dict(linked=0, partial=0, missing=0)
    for row in rows:
        points = [marks[k] for k in row["needs"] if k in marks]
        missing = [k for k in row["needs"] if k not in marks]
        state = "linked" if not missing else ("partial" if points else "missing")
        counts[state] += 1
        if missing and row["required"]:
            blocked.append(row["id"])
        items.append(dict(row, state=state, missing=missing, points=points))
    return dict(counts=counts, blocked=blocked, items=items)


def md(text):
    # User-controlled strings are escaped even in the private report.
    return re.sub(r'([\\|\[\]_*~\x60])', r'\\\1', html.escape(" ".join(text.split())))


def write_audit(path, audit):
    c = audit["counts"]
    lines = ["# 考点与纸面位置 / Topic index", "",
             f"标记齐全 {c['linked']}　部分 {c['partial']}　未定位 {c['missing']}",
             "", "检查的是标记位置。仍需核对公式、条件和题目能否解出。",
             "Locations only. Check mathematical content separately.", "",
             "| ID | 来源 Source | 考点 Topic | 必需 Required | 位置 Location | 缺少 Missing | 复核 Note |",
             "|---|---|---|---|---|---|---|"]
    for row in audit["items"]:
        location = ", ".join(f"{p['key']} (p.{p['page']})" for p in row["points"])
        vals = [row["id"], row["source"], row["topic"], "✓" if row["required"] else "–",
                location or "–", ", ".join(row["missing"]) or "–", row["note"]]
        lines.append("| " + " | ".join(md(v) for v in vals) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_preview(folder, report):
    template = Path(__file__).resolve().parents[1] / "assets" / "review.html"
    data = {key: report[key] for key in ("pages", "body_pt", "columns", "paper",
                                         "column_depth", "landscape", "theme", "page_limit")}
    data["items"] = report.get("audit", {}).get("items", [])
    data["images"] = []
    for page in range(1, data["pages"] + 1):
        content = (folder / f"page-{page}.png").read_bytes()
        data["images"].append("data:image/png;base64," + base64.b64encode(content).decode("ascii"))
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    result = template.read_text(encoding="utf-8").replace("/*SHEET_DATA*/null", payload)
    (folder / "review.html").write_text(result, encoding="utf-8")
