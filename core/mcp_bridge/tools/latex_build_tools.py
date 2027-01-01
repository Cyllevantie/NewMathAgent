"""XeLaTeX compilation with precompile snapshots, compact log diagnostics, and PDF page visual checks."""

from __future__ import annotations

import difflib
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import mcp.types as types
import pymupdf

from core.mcp_bridge.protocol import ToolSpec, image_and_json_result, json_result
from core.mcp_bridge.server import MCPBridgeContext
from core.runner.latex_runtime import find_xelatex, xelatex_command, xelatex_environment, xelatex_failure
from core.workspace.latex_packages import ensure_paper_latex_packages_config, load_selected_latex_packages
from core.workspace.locks import workspace_lock_for
from lib.gate.checks import cjk_quotes
from lib.utils.atomic_write import atomic_write_bytes, atomic_write_json
from lib.validators import measure_layout
from lib.validators.latex_references import reference_warnings
from lib.validators.package_integration import latex_packages_used_in_paper, package_usage_problems
from lib.visualization.evidence import sha

_ERROR_LINE_RE = re.compile(r"^!\s+.*|^l\.\d+\s+.*", re.MULTILINE)
_OVERFULL_RE = re.compile(r"Overfull \\hbox \(([0-9.]+)pt too wide\)")
_MISSING_CHAR_RE = re.compile(r"Missing character: There is no .*")
_INCLUDEGRAPHICS_BACKSLASH_RE = re.compile(r"(\\includegraphics(?:\[[^\]]*\])?\{)([^}]+)(\})")


def _snapshot_paper_dir(ctx: MCPBridgeContext) -> Path | None:
    if not ctx.ws.paper_dir.is_dir():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    snap_paper_dir = ctx.ws.versions_dir / "precompile" / stamp / "paper"
    snap_paper_dir.mkdir(parents=True, exist_ok=True)
    for tex in sorted(ctx.ws.paper_dir.rglob("*.tex")):
        rel = tex.relative_to(ctx.ws.paper_dir)
        dst = snap_paper_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tex, dst)
    return snap_paper_dir


def _detect_contest_identity(ctx: MCPBridgeContext) -> tuple[str, str]:
    from lib.paper_profile import normalize_template_id, resolve_contest_identity

    tpl, lang = resolve_contest_identity(ctx.ws.work_dir, project_json=ctx.ws.project_json, default_lang="zh")
    return normalize_template_id(tpl), lang


def _detect_contest_lang(ctx: MCPBridgeContext) -> str:
    return _detect_contest_identity(ctx)[1]


def _resolve_tex_path(ctx: MCPBridgeContext, raw_tex: str) -> Path:
    """Resolve a TeX file strictly inside work/paper/, tolerating backslashes and work/paper/ prefixes."""
    paper_dir = ctx.ws.paper_dir
    raw = raw_tex.strip()
    if raw.startswith(("\\\\", "//")):
        return ctx.ws.ensure_within_dir(raw, paper_dir)
    cleaned = raw.replace("\\", "/")
    if Path(cleaned).is_absolute():
        return ctx.ws.ensure_within_dir(cleaned, paper_dir)
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    if cleaned.startswith("work/paper/"):
        rel = cleaned[len("work/paper/"):]
    elif cleaned.startswith("paper/"):
        rel = cleaned[len("paper/"):]
    else:
        rel = cleaned
    return ctx.ws.ensure_within_dir(rel, paper_dir)


def _resolve_workspace_pdf_path(ctx: MCPBridgeContext, raw_path: str) -> Path:
    """Resolve a PDF path strictly inside the workspace, accepting backslashes and work/-relative paths."""
    raw = raw_path.strip()
    if raw.startswith(("\\\\", "//")):
        return ctx.ws.ensure_within_workspace(raw)
    cleaned = raw.replace("\\", "/")
    if Path(cleaned).is_absolute():
        return ctx.ws.ensure_within_workspace(cleaned)
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    if cleaned == ".." or cleaned.startswith("../"):
        return ctx.ws.ensure_within_workspace(ctx.ws.work_dir / cleaned)
    if cleaned in ("work", ".workspace", "产物") or cleaned.startswith(("work/", ".workspace/", "产物/")):
        ws_candidate = ctx.ws.ensure_within_workspace(cleaned)
        if ws_candidate.exists() or cleaned == "work" or cleaned.startswith("work/"):
            return ws_candidate
        work_candidate = ctx.ws.ensure_within_workspace(ctx.ws.work_dir / cleaned)
        return work_candidate if work_candidate.exists() else ws_candidate
    work_candidate = ctx.ws.ensure_within_workspace(ctx.ws.work_dir / cleaned)
    if work_candidate.exists():
        return work_candidate
    ws_candidate = ctx.ws.ensure_within_workspace(cleaned)
    if ws_candidate.exists():
        return ws_candidate
    if cleaned.startswith(("paper/", "figures/", "reports/", "results/")):
        return work_candidate
    return ws_candidate


def _fix_missing_table_row_breaks(text: str) -> str:
    """Append missing `\\\\` before \\hline/\\midrule/\\bottomrule on tabular data rows to prevent Misplaced \\noalign."""
    lines = text.splitlines()
    in_tabular = False
    for idx in range(len(lines)):
        stripped = lines[idx].strip()
        if re.search(r"\\begin\{tabular\*?\}|\\begin\{longtable\}", stripped):
            in_tabular = True
            continue
        if re.search(r"\\end\{tabular\*?\}|\\end\{longtable\}", stripped):
            in_tabular = False
            continue
        if not in_tabular:
            continue
        if re.match(r"^\\(?:hline|midrule|bottomrule|cline\b|cmidrule\b)", stripped):
            prev = idx - 1
            while prev >= 0 and (not lines[prev].strip() or lines[prev].lstrip().startswith("%")):
                prev -= 1
            if prev >= 0:
                prev_code = re.sub(r"(?<!\\)%.*$", "", lines[prev]).rstrip()
                if (
                    "&" in prev_code
                    and not prev_code.endswith("\\\\")
                    and not re.search(r"\\\\\s*\[[^\]]*\]$", prev_code)
                    and not re.search(r"\\(?:toprule|midrule|bottomrule|hline|begin\{tabular)", prev_code)
                ):
                    lines[prev] = prev_code + " \\\\"
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def _run_precompile_fixes(paper_dir: Path, *, lang: str = "zh") -> list[str]:
    """Apply deterministic, safe precompile hygiene fixes (paths, table breaks, and CJK quotes)."""
    fixed_files: list[str] = []
    for tex in sorted(paper_dir.rglob("*.tex")):
        # Do not rewrite shared style shells under _base/ or base/.
        if "_base" in tex.parts or "base" in tex.parts:
            continue
        original = tex.read_text(encoding="utf-8", errors="replace")
        updated = _INCLUDEGRAPHICS_BACKSLASH_RE.sub(
            lambda m: m.group(1) + m.group(2).replace("\\", "/") + m.group(3),
            original,
        )
        # Replace accidental trailing `\-` at line ends inside table rows with clean `\\`.
        updated = re.sub(r"(?m)^([^%\n]*&[^%\n]*)\\-\s*$", r"\1\\\\", updated)
        updated = _fix_missing_table_row_breaks(updated)
        if lang == "zh" and tex.name not in cjk_quotes.SKIP_NAMES:
            updated, _ = cjk_quotes.normalize_document(updated)
        if updated != original:
            tex.write_bytes(updated.replace("\r\n", "\n").encode("utf-8"))
            fixed_files.append(tex.relative_to(paper_dir).as_posix())
    return fixed_files


def _compute_layout_drift_diff(paper_dir: Path, snapshot_dir: Path | None) -> dict[str, Any]:
    if snapshot_dir is None or not snapshot_dir.is_dir():
        return {"changed_files": [], "diff_lines": 0, "preview": ""}
    changed: list[str] = []
    diff_chunks: list[str] = []
    for snap_file in sorted(snapshot_dir.rglob("*.tex")):
        rel = snap_file.relative_to(snapshot_dir)
        curr_file = paper_dir / rel
        if not curr_file.is_file():
            continue
        old_lines = snap_file.read_text(encoding="utf-8", errors="replace").splitlines()
        new_lines = curr_file.read_text(encoding="utf-8", errors="replace").splitlines()
        if old_lines != new_lines:
            changed.append(rel.as_posix())
            diff = list(
                difflib.unified_diff(
                    old_lines,
                    new_lines,
                    fromfile=f"before/{rel.as_posix()}",
                    tofile=f"after/{rel.as_posix()}",
                    n=1,
                    lineterm="",
                )
            )
            diff_chunks.extend(diff[:30])
    return {
        "changed_files": changed,
        "diff_lines": len(diff_chunks),
        "preview": "\n".join(diff_chunks[:40]),
    }


def _parse_latex_log(log_text: str) -> dict[str, Any]:
    errors = [m.group(0).strip() for m in _ERROR_LINE_RE.finditer(log_text)][:15]
    overfull_pts = [float(m.group(1)) for m in _OVERFULL_RE.finditer(log_text)]
    missing_chars = [m.group(0).strip() for m in _MISSING_CHAR_RE.finditer(log_text)][:15]
    return {
        "errors": errors,
        "overfull_count": len(overfull_pts),
        "max_overfull_pt": round(max(overfull_pts), 2) if overfull_pts else 0.0,
        "missing_char_count": len(missing_chars),
        "missing_chars": missing_chars,
    }


def handle_compile_tex(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Snapshot paper/, apply optional deterministic fixes, compile with XeLaTeX, and return compact JSON."""
    tex_file = str(args.get("tex_file") or "main.tex").strip()
    precompile_fix = bool(args.get("precompile_fix", True))
    runs = max(1, min(int(args.get("runs") or 2), 3))

    paper_dir = ctx.ws.paper_dir
    ensure_paper_latex_packages_config(ctx.ws, paper_dir)
    tex_path = _resolve_tex_path(ctx, tex_file)
    if not tex_path.is_file():
        return {"ok": False, "error": f"TeX file not found: {tex_file}"}

    xelatex = find_xelatex(ctx.app_paths)
    if not xelatex:
        return {"ok": False, "status": "unavailable", "error": "xelatex executable not found on PATH."}

    snap_dir = _snapshot_paper_dir(ctx)
    template_id, contest_lang = _detect_contest_identity(ctx)
    fixed_files = _run_precompile_fixes(paper_dir, lang=contest_lang) if precompile_fix else []

    try:
        tex_env = xelatex_environment(xelatex, cache_root=ctx.app_paths.logs_dir / "xelatex")
    except OSError as exc:
        return {"ok": False, "error": f"无法准备 XeLaTeX 字体缓存：{exc}"}

    def stamp(path: Path) -> tuple[int, int, int] | None:
        if not path.is_file():
            return None
        stat = path.stat()
        return stat.st_ino, stat.st_mtime_ns, stat.st_size

    pdf_path = tex_path.with_suffix(".pdf")
    log_path = tex_path.with_suffix(".log")
    before_pdf = stamp(pdf_path)
    log_text = ""
    last_rc = 0
    unresolved: list[str] = []
    for attempt in range(1, 4):
        previous_pdf, previous_log = stamp(pdf_path), stamp(log_path)
        try:
            proc = subprocess.run(
                xelatex_command(xelatex, tex_path.name),
                cwd=str(tex_path.parent),
                env=tex_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
            last_rc = proc.returncode
            log_text = proc.stdout + "\n" + proc.stderr
            if log_path.is_file() and stamp(log_path) != previous_log:
                log_text = log_path.read_text(encoding="utf-8", errors="replace") + "\n" + proc.stderr
            unresolved = reference_warnings(log_text)
            built = stamp(pdf_path)
            if last_rc or not built or built == previous_pdf or not built[2]:
                break
            if attempt >= runs and not unresolved:
                break
        except PermissionError as exc:
            return {
                "ok": False,
                "error": f"PDF file appears locked by another application (WinError 32): {exc}",
                "hint": "Close open PDF viewers locking main.pdf and retry.",
            }
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "xelatex timed out after 120s."}

    diagnostics = _parse_latex_log(log_text)

    current = stamp(pdf_path)
    produced = last_rc == 0 and current is not None and current not in (before_pdf, previous_pdf) and current[2] > 0
    if last_rc:
        diagnostics["error"] = xelatex_failure(proc.stdout, proc.stderr, last_rc)
    elif not produced:
        diagnostics["error"] = "XeLaTeX did not produce an updated, non-empty PDF."
    elif unresolved:
        diagnostics["error"] = "引用仍未解析，请检查标签、引用键和参考文献。" + "、".join(unresolved[:12])
    page_count = 0
    layout_metrics: dict[str, Any] = {}
    figure_placement: dict[str, Any] = {}
    if produced:
        try:
            with pymupdf.open(str(pdf_path)) as doc:
                page_count = len(doc)
        except Exception:
            page_count = 0
        try:
            from core.figures.checker import contest_page_limit
            from lib.publication.preflight import inspect_appendix_figure_placement
            from lib.publication.prepare import _policy, _spans, contest_profile
            from lib.paper_structure.outline import load_structure_for_root

            p_limit = int(contest_page_limit(ctx.ws) or (25 if contest_lang == "en" else 30))
            counted_p: int | None = None
            try:
                st = load_structure_for_root(ctx.ws.work_dir)
                prof = contest_profile(ctx.ws.work_dir, st)
                p_limit = int(prof.get("page_limit") or p_limit)
                pol = _policy(prof, st)
                if st.get("page_markers"):
                    pol["kind_start_markers"] = st["page_markers"]
                with pymupdf.open(str(pdf_path)) as doc:
                    spans = _spans(doc, st, pol)
                counted_set = set(pol.get("counted_kinds") or [])
                if spans and counted_set:
                    counted_p = sum(
                        sp["last"] - sp["first"] + 1
                        for sp in spans
                        if sp["kind"] in counted_set
                    )
            except Exception:
                counted_p = page_count or None
            figure_placement = inspect_appendix_figure_placement(
                ctx.ws.work_dir,
                counted_pages=counted_p,
                page_limit=p_limit,
            )
        except Exception:
            figure_placement = {}
        try:
            prof = measure_layout.profile_for(template_id, contest_lang)
            mrep = measure_layout.measure(
                str(pdf_path),
                baseline=prof["baseline"],
                margin_targets=prof["margins"],
                margin_mode=prof["margin_mode"],
                min_share=prof["min_share"],
            )
            layout_metrics = {
                "ok": mrep.get("status") == "PASS",
                "status": mrep.get("status"),
                "nominal_share": mrep.get("nominal_share"),
                "margins_mm": mrep.get("margins_mm") or {},
                "issues": list(mrep.get("issues") or [])[:6],
            }
        except Exception:
            layout_metrics = {}

    drift = _compute_layout_drift_diff(paper_dir, snap_dir)
    return {
        "ok": produced and not unresolved,
        "runs_completed": attempt,
        "unresolved_references": unresolved[:30],
        "returncode": last_rc,
        "pdf_path": pdf_path.relative_to(ctx.ws.root).as_posix() if produced else "",
        "page_count": page_count,
        "snapshot_dir": snap_dir.relative_to(ctx.ws.root).as_posix() if snap_dir else "",
        "precompile_fixed_files": fixed_files,
        "layout_drift_diff": drift,
        "layout_metrics": layout_metrics,
        "figure_placement": figure_placement,
        "latex_packages": {
            "enabled": load_selected_latex_packages(ctx.ws),
            "used_in_paper": latex_packages_used_in_paper(ctx.ws.work_dir),
            "issues": package_usage_problems(ctx.ws.work_dir),
        },
        **diagnostics,
    }


def _parse_page_selection(spec: str, total_pages: int) -> list[int]:
    if total_pages <= 0:
        return []
    raw = str(spec or "1,-1").strip().lower()
    if raw == "all":
        return list(range(1, min(total_pages, 6) + 1))
    selected: list[int] = []
    for token in raw.split(","):
        tok = token.strip()
        if not tok:
            continue
        if "-" in tok and not tok.startswith("-"):
            a, b = tok.split("-", 1)
            if a.isdigit() and b.isdigit():
                for p in range(max(1, int(a)), min(total_pages, int(b)) + 1):
                    if p not in selected:
                        selected.append(p)
                    if len(selected) == 6:
                        return selected
        else:
            try:
                num = int(tok)
            except ValueError:
                continue
            if num < 0:
                num = total_pages + 1 + num
            if 1 <= num <= total_pages and num not in selected:
                selected.append(num)
                if len(selected) == 6:
                    return selected
    return selected[:6]


def _is_vision_disabled_in_profile(ctx: MCPBridgeContext) -> bool:
    """Return True when the effective workspace/global ModelProfile explicitly sets vision.enabled=False."""
    from core.contracts.schemas import ModelProfile

    ws_prof = getattr(ctx.ws, "model_profile_json", None)
    app_paths = getattr(ctx, "app_paths", None)
    global_prof = getattr(app_paths, "model_profile_file", None) if app_paths is not None else None
    for candidate in (ws_prof, global_prof):
        if isinstance(candidate, Path) and candidate.is_file():
            try:
                profile = ModelProfile.model_validate_json(candidate.read_text(encoding="utf-8-sig"))
                return not bool(profile.vision.enabled)
            except (OSError, ValueError):
                continue
    return False


def handle_check_pdf_page(ctx: MCPBridgeContext, args: dict[str, Any]) -> types.CallToolResult:
    """Render selected PDF pages to PNG, run geometric margin/blank checks, and return native ImageContent blocks."""
    pdf_rel = str(args.get("pdf_path") or "work/paper/main.pdf").strip()
    pdf_path = _resolve_workspace_pdf_path(ctx, pdf_rel)
    if not pdf_path.is_file():
        return json_result({"ok": False, "exit_code": 2, "error": f"PDF not found: {pdf_rel}"}, is_error=True)

    pages_spec = str(args.get("pages") or "1,-1")
    dpi = max(96, min(int(args.get("dpi") or 144), 220))
    out_dir = ctx.ws.tmp_dir / "pdf_pages"
    out_dir.mkdir(parents=True, exist_ok=True)
    review_id = os.environ.get("NMA_FORMULA_REVIEW_ID", "")
    reviewing = bool(re.fullmatch("[0-9a-f]{32}", review_id)) and pdf_path == ctx.ws.paper_dir / "main.pdf"
    pdf_hash = sha(pdf_path) if reviewing else ""

    rendered_paths: list[Path] = []
    issues: list[dict[str, Any]] = []
    checked_pages: list[int] = []
    # During a dedicated review the author inspects the returned page images directly.
    use_vision = not reviewing and bool(args.get("use_vision", True))
    vision_disabled = _is_vision_disabled_in_profile(ctx) if use_vision else False
    from core.figures.vision_client import make_vision_callback
    from core.figures.vision_ledger import VisionLedger, vision_digest

    vision_fn = (
        make_vision_callback(mode="pdf_page", app_paths=ctx.app_paths, ws=ctx.ws)
        if (use_vision and not vision_disabled)
        else None
    )
    vision_ledger = VisionLedger(out_dir / "pdf_vision_ledger.json")
    vision_codes: list[int] = []
    visual_findings: list[dict[str, Any]] = []

    with pymupdf.open(str(pdf_path)) as doc:
        total = len(doc)
        targets = _parse_page_selection(pages_spec, total)
        for pno in targets:
            page = doc[pno - 1]
            checked_pages.append(pno)
            pix = page.get_pixmap(dpi=dpi)
            img_path = out_dir / f"{pdf_path.stem}_p{pno:02d}.png"
            png_bytes = pix.tobytes("png")

            text = page.get_text("text").strip()
            if len(text) < 20 and len(page.get_images()) == 0:
                issues.append(
                    {"page": pno, "code": "near_blank_page", "severity": "major", "description": "Page appears nearly blank."}
                )
            rect = page.rect
            for block in page.get_text("blocks"):
                x0, y0, x1, y1 = block[:4]
                if x1 > rect.width - 10.0 or x0 < 10.0:
                    issues.append(
                        {
                            "page": pno,
                            "code": "margin_overflow",
                            "severity": "major",
                            "description": f"Text block extends near horizontal page edge (x0={x0:.1f}, x1={x1:.1f}, w={rect.width:.1f}).",
                        }
                    )
                    break

            # Serialize per-page PNG extraction and vision review so concurrent read-tool calls
            # cannot overwrite each other's PNG while hashing or inspecting.
            with workspace_lock_for(img_path):
                atomic_write_bytes(img_path, png_bytes, fsync=False)
                rendered_paths.append(img_path)

                if vision_fn is not None:
                    metadata = {"page": pno, "total_pages": total}
                    digest = vision_digest(img_path, vision_fn, "pdf_page", metadata)
                    cached = vision_ledger.lookup(digest)
                    if (cached and cached.get("reviewer") == "pdf_vision" and cached.get("vision_checked")
                            and cached.get("exit_code") in (0, 1)):
                        code, findings = cached["exit_code"], cached["issues"]
                    else:
                        code, findings = vision_fn(img_path, metadata)
                        if code in (0, 1):
                            vision_ledger.record(digest=digest, fig_id=f"{pdf_path.stem}_p{pno:02d}",
                                                 exit_code=code, issues=findings, reviewer="pdf_vision", vision_checked=True)
                    vision_codes.append(code)
                    visual_findings.extend({**it, "page": pno} for it in findings)
    mechanical_passed = bool(checked_pages) and not any(i.get("severity", "major") != "info" for i in issues)
    issues.extend(visual_findings)
    if not checked_pages:
        issues.append({"code": "no_pages_selected", "severity": "major", "description": "Select an existing page."})
    if not use_vision:
        vision_status = "not_requested"
    elif vision_disabled:
        vision_status = "disabled"
    elif 1 in vision_codes:
        vision_status = "failed"
    elif not vision_codes or 2 in vision_codes:
        vision_status = "unavailable"
    else:
        vision_status = "passed"
    exit_code = 1 if not mechanical_passed or vision_status == "failed" else (2 if vision_status == "unavailable" else 0)
    if reviewing and mechanical_passed and sha(pdf_path) == pdf_hash:
        for page in checked_pages:
            atomic_write_json(out_dir / "formula" / f"{page}.json", {"review_id": review_id, "pdf_sha256": pdf_hash})
    payload = {
        "ok": exit_code in (0, 1),
        "passed": exit_code == 0,
        "mechanical_passed": mechanical_passed,
        "exit_code": exit_code,
        "vision_status": vision_status,
        "pdf_path": pdf_path.relative_to(ctx.ws.root).as_posix(),
        "total_pages": total,
        "checked_pages": checked_pages,
        "rendered_images": [os.path.relpath(p, ctx.ws.work_dir).replace("\\", "/") for p in rendered_paths],
        "rendered_images_abs": [str(p.resolve()) for p in rendered_paths],
        "image_read_hint": "Read rendered_images (relative to work/) or rendered_images_abs exactly as returned; do not construct artifact filenames.",
        "issues": issues,
    }
    return image_and_json_result(payload, rendered_paths, is_error=(exit_code == 2))


def get_tool_specs() -> list[ToolSpec]:
    """Return MCP ToolSpecs for mcp_compile_tex and mcp_check_pdf_page."""
    return [
        ToolSpec(
            name="mcp_compile_tex",
            description="Snapshot work/paper/, apply deterministic precompile fixes, compile via XeLaTeX, and return compact diagnostics.",
            input_schema={
                "type": "object",
                "properties": {
                    "tex_file": {"type": "string", "default": "main.tex"},
                    "precompile_fix": {"type": "boolean", "default": True},
                    "runs": {"type": "integer", "default": 2, "minimum": 1, "maximum": 3},
                },
            },
            handler=handle_compile_tex,
            is_write=True,
            lock_key_fn=lambda _a: "paper_compile",
        ),
        ToolSpec(
            name="mcp_check_pdf_page",
            description="Render selected PDF pages to PNG, check blank/margin defects, and return native PNG ImageContent blocks.",
            input_schema={
                "type": "object",
                "properties": {
                    "pages": {"type": "string", "default": "1,-1"},
                    "pdf_path": {"type": "string", "default": "work/paper/main.pdf"},
                    "dpi": {"type": "integer", "default": 144},
                    "use_vision": {"type": "boolean", "default": True},
                },
            },
            handler=handle_check_pdf_page,
            is_write=False,
        ),
    ]
