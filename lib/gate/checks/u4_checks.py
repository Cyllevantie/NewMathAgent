"""Deterministic mechanical checks for U4 (3-track figures, PDF quality, and LaTeX includes)."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

_PT_PER_MM = 72.0 / 25.4
_DATA_LOAD_HINTS = ("DATA_FREEZE", "registry.json", "results/", "read_csv", "read_excel", "json.load", "np.load")
_INCLUDEGRAPHICS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _emit(check: str, status: str, issues: list[str], advisories: list[str] | None = None, **extra: Any) -> int:
    payload = {
        "check": check,
        "status": status,
        "issues": issues,
        "advisories": advisories or [],
        **extra,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if status in ("PASS", "ADVISORY", "NOT_APPLICABLE"):
        return 0
    if status in ("NEEDS_INPUT", "UNVERIFIED"):
        return 2
    return 1


def _page_width_mm(root: Path) -> float:
    contract = _read_json(root / "reports" / "TASK_CONTRACT.json")
    if isinstance(contract, dict):
        profile = contract.get("contest_profile")
        if isinstance(profile, dict) and isinstance(profile.get("page_width_mm"), (int, float)):
            return float(profile["page_width_mm"])
    return 160.0


def _registry_entries(root: Path) -> list[dict[str, Any]]:
    reg = _read_json(root / "figures" / "registry.json")
    if not isinstance(reg, dict):
        return []
    figs = reg.get("figures")
    if isinstance(figs, list):
        entries = [x for x in figs if isinstance(x, dict)]
    elif isinstance(figs, dict):
        entries = [v for v in figs.values() if isinstance(v, dict)]
    else:
        return []
    # Registry URLs are relative to the workspace. Gates receive its work/ subdirectory.
    for entry in entries:
        for key in ("src_path", "pdf_path", "png_path"):
            if isinstance(entry.get(key), str):
                entry[key] = entry[key].replace("\\", "/").removeprefix("work/")
    return entries


def _scan_hardcoded_arrays(src_path: Path) -> list[str]:
    issues: list[str] = []
    try:
        text = src_path.read_text(encoding="utf-8-sig", errors="replace")
        tree = ast.parse(text, filename=str(src_path))
    except (OSError, SyntaxError) as exc:
        return [f"{src_path.name} 解析失败: {exc}"]

    if not any(tok in text for tok in _DATA_LOAD_HINTS):
        issues.append(f"{src_path.name} 未检测到从 results/ 或 DATA_FREEZE.json 读取计算数据")

    for node in ast.walk(tree):
        if isinstance(node, (ast.List, ast.Tuple)) and len(node.elts) >= 5:
            if all(
                isinstance(e, ast.Constant) and isinstance(e.value, (int, float)) and not isinstance(e.value, bool)
                for e in node.elts
            ):
                issues.append(f"{src_path.name}:{getattr(node, 'lineno', 0)} 存在硬编码数值数组 (len={len(node.elts)})")
    return issues


def check_qa_physical3d(root: Path) -> int:
    """Run physical 3D figure QA when 3D figures are present in figures/registry.json."""
    entries = [e for e in _registry_entries(root) if e.get("track") == "physical3d"]
    if not entries:
        return _emit("qa_physical3d", "NOT_APPLICABLE", [])

    issues: list[str] = []
    for entry in entries:
        pdf_rel = str(entry.get("pdf_path") or "")
        pdf_path = root / pdf_rel
        if not pdf_rel or not pdf_path.is_file():
            issues.append(f"3D 图 `{entry.get('fig_id')}` 缺少 PDF: {pdf_rel}")
            continue
        cmd = [
            sys.executable,
            "-m",
            "lib.validators.physical3d.qa_physical3d",
            "--pdf",
            str(pdf_path),
            "--placed-width-mm",
            str(_page_width_mm(root)),
        ]
        proc = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            msg = (proc.stdout + "\n" + proc.stderr).strip().splitlines()
            issues.append(f"3D 图 `{entry.get('fig_id')}` QA 未通过: {msg[-1] if msg else proc.returncode}")
    return _emit("qa_physical3d", "PASS" if not issues else "FAIL", issues)


def check_figure_sources(root: Path) -> int:
    """Verify matplotlib figure scripts bind to results/DATA_FREEZE without hardcoded numeric arrays."""
    entries = [e for e in _registry_entries(root) if e.get("track") == "matplotlib"]
    if not entries:
        return _emit("figure_sources_check", "NOT_APPLICABLE", [])

    issues: list[str] = []
    for entry in entries:
        src_rel = str(entry.get("src_path") or "")
        if not src_rel:
            issues.append(f"数据图 `{entry.get('fig_id')}` 缺少 src_path 绘图源码登记")
            continue
        src_path = root / src_rel
        if not src_path.is_file():
            issues.append(f"数据图 `{entry.get('fig_id')}` 源码不存在: {src_rel}")
            continue
        issues.extend(_scan_hardcoded_arrays(src_path))
    return _emit("figure_sources_check", "PASS" if not issues else "FAIL", issues)


def _inspect_pdf_geometry(pdf_path: Path, placed_width_mm: float, check_overlap: bool) -> list[str]:
    try:
        import pymupdf
    except ImportError:
        return ["[CHECK_UNAVAILABLE] 缺少 pymupdf 依赖"]

    issues: list[str] = []
    with pymupdf.open(pdf_path) as doc:
        if len(doc) == 0:
            return [f"{pdf_path.name} 为空 PDF"]
        page = doc[0]
        rect = page.rect
        if rect.width <= 1 or rect.height <= 1:
            return [f"{pdf_path.name} 页面尺寸异常: {rect.width}x{rect.height}"]

        scale = (placed_width_mm * _PT_PER_MM) / rect.width if rect.width > 0 else 1.0
        boxes: list[tuple[float, float, float, float, str]] = []
        min_pt: float | None = None
        text_dict = page.get_text("dict")
        for block in text_dict.get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    txt = str(span.get("text") or "").strip()
                    if not txt:
                        continue
                    size_pt = float(span.get("size") or 0.0) * scale
                    if size_pt > 0:
                        min_pt = size_pt if min_pt is None else min(min_pt, size_pt)
                    x0, y0, x1, y1 = span.get("bbox", (0, 0, 0, 0))
                    if x0 < -2 or y0 < -2 or x1 > rect.width + 2 or y1 > rect.height + 2:
                        issues.append(f"{pdf_path.name} 文字 `{txt[:20]}` 越出画布边界")
                    boxes.append((x0, y0, x1, y1, txt))

        if min_pt is not None and min_pt < 8.0:
            issues.append(
                f"{pdf_path.name} 最小印刷字号 {min_pt:.2f}pt < 8.0pt (按版心宽 {placed_width_mm:.1f}mm 折算)"
            )

        if check_overlap:
            overlaps = 0
            for i in range(len(boxes)):
                ax0, ay0, ax1, ay1, atxt = boxes[i]
                area_a = max(1e-6, (ax1 - ax0) * (ay1 - ay0))
                for j in range(i + 1, len(boxes)):
                    bx0, by0, bx1, by1, btxt = boxes[j]
                    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
                    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
                    inter = ix * iy
                    if inter <= 0:
                        continue
                    area_b = max(1e-6, (bx1 - bx0) * (by1 - by0))
                    if inter / min(area_a, area_b) > 0.35:
                        overlaps += 1
                        if overlaps <= 3:
                            issues.append(f"{pdf_path.name} 文字重叠: `{atxt[:16]}` vs `{btxt[:16]}`")
    return issues


def check_html_pdf(root: Path) -> int:
    """Validate HTML-track figure PDFs for clipping and text overlap."""
    entries = [e for e in _registry_entries(root) if e.get("track") == "html_katex"]
    if not entries:
        return _emit("html_pdf_check", "NOT_APPLICABLE", [])

    width_mm = _page_width_mm(root)
    issues: list[str] = []
    for entry in entries:
        pdf_rel = str(entry.get("pdf_path") or "")
        pdf_path = root / pdf_rel
        if not pdf_rel or not pdf_path.is_file():
            issues.append(f"HTML 图 `{entry.get('fig_id')}` 缺少 PDF: {pdf_rel}")
            continue
        placed = float(entry.get("width_mm") or width_mm)
        issues.extend(_inspect_pdf_geometry(pdf_path, placed, check_overlap=True))

    if any("[CHECK_UNAVAILABLE]" in x for x in issues):
        return _emit("html_pdf_check", "UNVERIFIED", issues)
    return _emit("html_pdf_check", "PASS" if not issues else "FAIL", issues)


def check_figure_pdf_quality(root: Path) -> int:
    """Verify every figure PDF meets printed >=8pt typography and boundary rules at contest page width."""
    fig_dir = root / "figures"
    if not fig_dir.is_dir():
        return _emit("figure_pdf_quality_check", "NEEDS_INPUT", ["缺少 figures/ 目录"])
    pdfs = sorted(fig_dir.glob("*.pdf"))
    if not pdfs:
        return _emit("figure_pdf_quality_check", "NEEDS_INPUT", ["figures/ 目录下无任何 PDF 图件"])

    width_mm = _page_width_mm(root)
    width_by_name: dict[str, float] = {}
    for entry in _registry_entries(root):
        rel = str(entry.get("pdf_path") or "")
        if rel and entry.get("width_mm"):
            width_by_name[Path(rel).name] = float(entry["width_mm"])

    issues: list[str] = []
    for pdf_path in pdfs:
        placed = width_by_name.get(pdf_path.name, width_mm)
        issues.extend(_inspect_pdf_geometry(pdf_path, placed, check_overlap=False))

    if any("[CHECK_UNAVAILABLE]" in x for x in issues):
        return _emit("figure_pdf_quality_check", "UNVERIFIED", issues)
    return _emit("figure_pdf_quality_check", "PASS" if not issues else "FAIL", issues, checked=len(pdfs))


def check_latex_includes(root: Path) -> int:
    """Verify figures/latex_includes.tex and figures/registry.json reference existing figure files."""
    inc_path = root / "figures" / "latex_includes.tex"
    entries = _registry_entries(root)
    if not inc_path.is_file() and not entries:
        return _emit("latex_includes", "NEEDS_INPUT", ["缺少 figures/latex_includes.tex 与 figures/registry.json"])

    issues: list[str] = []
    if inc_path.is_file():
        text = inc_path.read_text(encoding="utf-8-sig", errors="replace")
        refs = _INCLUDEGRAPHICS_RE.findall(text)
        if not refs:
            issues.append("figures/latex_includes.tex 未包含任何 \\includegraphics 引用")
        for ref in refs:
            cand = ref.strip()
            found = any(
                (base / cand).is_file() or (base / f"{cand}.pdf").is_file()
                for base in (root, root / "figures", root / "paper", root / "paper" / "figures")
            )
            if not found:
                issues.append(f"latex_includes.tex 引用的图件不存在: {cand}")

    for entry in entries:
        pdf_rel = str(entry.get("pdf_path") or "")
        if pdf_rel and not (root / pdf_rel).is_file():
            issues.append(f"registry.json 图件 `{entry.get('fig_id')}` 文件缺失: {pdf_rel}")
        if not str(entry.get("caption") or "").strip():
            issues.append(f"registry.json 图件 `{entry.get('fig_id')}` 缺少 caption")

    return _emit("latex_includes", "PASS" if not issues else "FAIL", issues)


_HANDLERS = {
    "qa_physical3d": check_qa_physical3d,
    "figure_sources_check": check_figure_sources,
    "html_pdf_check": check_html_pdf,
    "figure_pdf_quality_check": check_figure_pdf_quality,
    "latex_includes": check_latex_includes,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="U4 deterministic gate checks")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--check", required=True, choices=sorted(_HANDLERS))
    args = ap.parse_args(argv)
    return _HANDLERS[args.check](args.root.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
