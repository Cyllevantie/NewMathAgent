"""Measure vector figure placement from matching text geometry in the compiled PDF."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import pymupdf as fitz


def _spans(page):
    return [s for b in page.get_text("dict").get("blocks", [])
            for line in b.get("lines", []) for s in line.get("spans", [])
            if str(s.get("text") or "").strip() and float(s.get("size") or 0) > 0]


def measure(figure_pdf, paper_pdf, *, min_font_pt=8.0):
    """Find consistent scale/translation from multiple actual PDF text anchors."""
    figure_pdf, paper_pdf = Path(figure_pdf), Path(paper_pdf)
    result = {"status": "UNVERIFIED", "placements": [], "issues": [],
              "method": "compiled_pdf_text_geometry", "min_font_pt": min_font_pt}
    if (isinstance(min_font_pt, bool) or not math.isfinite(float(min_font_pt))
            or min_font_pt <= 0):
        result["issues"] = ["最小字号必须是正有限数"]
        return result
    try:
        result["figure_sha256"] = hashlib.sha256(figure_pdf.read_bytes()).hexdigest()
        result["paper_sha256"] = hashlib.sha256(paper_pdf.read_bytes()).hexdigest()
        with fitz.open(figure_pdf) as source, fitz.open(paper_pdf) as paper:
            if len(source) != 1:
                result["issues"] = ["图资产必须是单页 PDF"]
                return result
            original = _spans(source[0])
            frequencies = Counter(s["text"] for s in original)
            anchors = [s for s in original if frequencies[s["text"]] == 1
                       and len(s["text"].strip()) >= 2
                       and not s["text"].replace(".", "").replace("−", "").isdigit()]
            anchors = sorted(anchors, key=lambda s: -len(s["text"]))[:12]
            if len(anchors) < 3:
                result["issues"] = ["独特文字锚点不足，不能认证实际置入比例"]
                return result
            natural_width = source[0].rect.width * 25.4 / 72.0
            natural_min = min(float(s["size"]) for s in original)
            for page_index, page in enumerate(paper):
                target = _spans(page)
                by_text = {}
                for span in target:
                    by_text.setdefault(span["text"], []).append(span)
                candidates = []
                for anchor in anchors:
                    for dest in by_text.get(anchor["text"], []):
                        scale = float(dest["size"]) / float(anchor["size"])
                        if not 0.02 < scale < 20:
                            continue
                        offset = [dest["origin"][i] - scale * anchor["origin"][i] for i in (0, 1)]
                        matched = []
                        for other in anchors:
                            options = by_text.get(other["text"], [])
                            found = any(abs(t["size"] - scale * other["size"]) <= 0.12
                                        and all(abs(t["origin"][i] - (scale * other["origin"][i] + offset[i])) <= 0.9
                                                for i in (0, 1)) for t in options)
                            if found:
                                matched.append(other)
                        required = max(3, math.ceil(len(anchors) * 0.75))
                        if len(matched) < required:
                            continue
                        xs = [s["origin"][0] for s in matched]
                        ys = [s["origin"][1] for s in matched]
                        if max(xs) - min(xs) < 5 or max(ys) - min(ys) < 5:
                            continue
                        if any(abs(scale - c["scale"]) < 0.001
                               and max(abs(offset[i] - c["offset_pt"][i]) for i in (0, 1)) < 1
                               for c in candidates):
                            continue
                        candidates.append({"page": page_index + 1, "scale": scale,
                                           "offset_pt": offset, "matched_anchors": len(matched),
                                           "placed_width_mm": natural_width * scale,
                                           "actual_min_font_pt": natural_min * scale})
                result["placements"].extend(candidates)
    except (OSError, ValueError, RuntimeError) as exc:
        result["issues"] = [f"无法读取实际排印 PDF：{exc}"]
        return result
    if not result["placements"]:
        result["issues"] = ["没有找到足够一致的实际置入锚点；不能用计划宽度代替"]
        return result
    for row in result["placements"]:
        if row["actual_min_font_pt"] + 0.02 < min_font_pt:
            result["issues"].append(
                f"第{row['page']}页实际最小字号 {row['actual_min_font_pt']:.3f} pt < {min_font_pt:g} pt")
    result["status"] = "FAIL" if result["issues"] else "PASS"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figure", required=True, type=Path)
    parser.add_argument("--paper", required=True, type=Path)
    parser.add_argument("--min-font-pt", type=float, default=8.0)
    args = parser.parse_args(argv)
    result = measure(args.figure, args.paper, min_font_pt=args.min_font_pt)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
