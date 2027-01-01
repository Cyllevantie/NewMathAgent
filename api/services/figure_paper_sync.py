"""Sync a user-selected figure version into the compiled paper, receipts and flat deliverables.

The manuscript can include renamed local copies (e.g. ``fig_roadmap_workflow.pdf``
for ``fig_roadmap``), so copying ``work/figures/<fig_id>.pdf`` by registry name never
updates the image XeLaTeX actually embeds. This module resolves the real include names
from ``work/paper/**/*.tex``, copies the selected figure, recompiles, rebinds the page
map and formula-review hashes when page positions are unchanged, and republishes ``产物/``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any

from core.runner.runtime_config import runtime_python
from core.runner.latex_runtime import find_xelatex, xelatex_command, xelatex_environment, xelatex_failure
from core.workspace.latex_packages import ensure_paper_latex_packages_config
from core.workspace.paths import WorkspacePaths, WorkspacePathViolationError
from lib.validators.package_integration import package_usage_problems

_PAPERFIGURE_RE = re.compile(r"\\(?:paperfigure|paperfigurehere|appfigure)\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}")
_INCLUDEGRAPHICS_RE = re.compile(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{figures/([^}]+)\}")
_SYNC_LOCKS_GUARD = threading.Lock()
_WORKSPACE_SYNC_LOCKS: dict[str, threading.RLock] = {}

_SECRET_ENV_EXACT: frozenset[str] = frozenset(
    {
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_API_KEY",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "DEEPSEEK_API_KEY",
        "ZCODE_API_KEY",
        "VISION_API_KEY",
        "VISION_SECONDARY_API_KEY",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "GITHUB_TOKEN",
        "GH_TOKEN",
    }
)
_SECRET_ENV_SUFFIXES: tuple[str, ...] = (
    "_API_KEY",
    "_AUTH_TOKEN",
    "_ACCESS_TOKEN",
    "_SECRET_KEY",
    "_SECRET",
    "_TOKEN",
)


def _sanitized_generator_env() -> dict[str, str]:
    """Return a subprocess environment stripped of API keys/tokens with UTF-8 and headless Agg enabled."""
    env: dict[str, str] = {}
    for key, value in os.environ.items():
        upper = key.upper()
        if upper in _SECRET_ENV_EXACT or upper.endswith(_SECRET_ENV_SUFFIXES):
            continue
        env[key] = value
    env["PYTHONUTF8"] = "1"
    env["MPLBACKEND"] = "Agg"
    return env


def _safe_within_dir(ws: Any, candidate: Path | str, parent: Path) -> Path:
    """Validate candidate stays strictly within parent using WorkspacePaths.ensure_within_dir."""
    if hasattr(ws, "ensure_within_dir"):
        return ws.ensure_within_dir(candidate, parent)
    return WorkspacePaths(parent).ensure_within_dir(candidate, parent)


def workspace_sync_lock(ws: Any) -> threading.RLock:
    """Return a per-workspace reentrant lock so paper compiles in workspace A never block workspace B."""
    key = str(Path(getattr(ws, "root", ws)).resolve())
    with _SYNC_LOCKS_GUARD:
        lock = _WORKSPACE_SYNC_LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _WORKSPACE_SYNC_LOCKS[key] = lock
        return lock


def _strip_comments(text: str) -> str:
    from lib.utils.tex import strip_tex_comments

    return strip_tex_comments(text)


def _paper_includes(ws: Any) -> set[str]:
    names: set[str] = set()
    paper_dir = Path(ws.paper_dir)
    if not paper_dir.is_dir():
        return names
    for tex in sorted(paper_dir.rglob("*.tex")):
        try:
            text = _strip_comments(tex.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
        for match in _PAPERFIGURE_RE.finditer(text):
            names.add(match.group(1).strip())
        for match in _INCLUDEGRAPHICS_RE.finditer(text):
            names.add(match.group(1).strip())
    # Macro definitions contain placeholders such as ``#2.pdf``; they are not figures.
    return {name for name in names if name and "#" not in name and "\\" not in name}


def _tokens(name: str) -> set[str]:
    return {t for t in Path(name).stem.split("_") if t and t != "fig"}


def match_paper_includes(ws: Any, fig_id: str) -> list[str]:
    """Return paper include names (as written in TeX) for one registry fig_id."""
    names = sorted(_paper_includes(ws))
    exact = [n for n in names if Path(n).stem == fig_id]
    if exact:
        return exact
    target = _tokens(fig_id)
    if not target:
        return []
    scored: list[tuple[float, str]] = []
    for name in names:
        tokens = _tokens(name)
        if not tokens:
            continue
        score = len(target & tokens) / len(target | tokens)
        if score >= 0.5:
            scored.append((score, name))
    if not scored:
        return []
    best = max(score for score, _ in scored)
    winners = sorted(name for score, name in scored if score == best)
    return winners if len(winners) == 1 else []


def _run_xelatex(paper_dir: Path) -> tuple[bool, str]:
    xelatex = find_xelatex()
    main_tex = paper_dir / "main.tex"
    if not xelatex or not main_tex.is_file():
        return False, "缺少 xelatex 或 paper/main.tex，成品 PDF 未重编译。"
    try:
        env = xelatex_environment(xelatex)
        for _ in range(2):
            proc = subprocess.run(
                xelatex_command(xelatex, main_tex.name),
                cwd=paper_dir, env=env, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=240,
            )
            if proc.returncode:
                return False, "XeLaTeX 重编译失败：" + xelatex_failure(proc.stdout, proc.stderr, proc.returncode)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"XeLaTeX 重编译异常：{exc}"
    pdf = paper_dir / "main.pdf"
    return (True, "") if pdf.is_file() and pdf.stat().st_size else (False, "XeLaTeX 未生成有效的 main.pdf。")


def _rebind_receipts(ws: Any, old_hash: str, new_hash: str) -> list[str]:
    """Refresh page-map/formula-review hashes only when the verified pages stay valid."""
    notes: list[str] = []
    work = Path(ws.work_dir)
    if (work / "paper/page-map.json").is_file():
        try:
            from lib.publication.prepare import prepare
            prepare(work)
        except Exception as exc:  # noqa: BLE001
            notes.append(f"页面映射未自动更新：{exc}")

    review_path = work / "paper/formula-review.json"
    if not review_path.is_file():
        return notes
    try:
        data = json.loads(review_path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or not isinstance(data.get("items"), list) or not data["items"]:
            return notes
        import pymupdf

        from lib.publication.checks import formula_hints, formula_review_issues
        from lib.visualization.evidence import sha, write_json

        with pymupdf.open(work / "paper/main.pdf") as doc:
            pages = len(doc)
        candidate = dict(data, pdf_sha256=new_hash)
        issues = formula_review_issues(
            work, formula_hints(work), new_hash, total_pages=pages, review=candidate
        )
        if issues:
            notes.append("公式复核未自动重绑（" + "；".join(issues)[:180] + "），请重跑 U5 终验公式复核。")
            return notes
        write_json(review_path, candidate)
        receipt = Path(ws.verdicts_dir) / "u5_formula_receipt.json"
        if receipt.is_file():
            try:
                signed = json.loads(receipt.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                signed = None
            if isinstance(signed, dict) and signed.get("pdf_sha256") == old_hash:
                signed["pdf_sha256"] = new_hash
                signed["review_sha256"] = sha(review_path)
                write_json(receipt, signed)
    except Exception as exc:  # noqa: BLE001
        notes.append(f"公式复核记录未自动重绑：{exc}")
    return notes


def _republish_deliverables(ws: Any) -> list[str]:
    notes: list[str] = []
    work = Path(ws.work_dir)
    deliver = Path(ws.deliverable_paper_dir)
    if not deliver.is_dir() or not any(deliver.glob("*.pdf")):
        return notes
    try:
        from lib.delivery import checks as delivery_checks
        from lib.delivery import core as delivery_core
        from lib.visualization.evidence import write_json
        mode = delivery_core.resolve_ai_statement_mode(work, workspace_root=ws.root)
        manifest = work / delivery_core.MANIFEST_REL
        items = (
            delivery_core.load_manifest(work)
            if manifest.is_file()
            else delivery_core.provisional_items(work, workspace_root=ws.root, ai_statement_mode=mode)
        )
        delivery_core.package(work, ws.deliverables_dir, items, workspace_root=ws.root, ai_statement_mode=mode)
        report = delivery_checks.report(work, ws.deliverables_dir, workspace_root=ws.root, ai_statement_mode=mode)
        report_path = work / "reports/DELIVERY_CHECK.json"
        write_json(report_path, report)
        mirror = Path(ws.deliverable_other_dir) / "内部报告" / "DELIVERY_CHECK.json"
        if mirror.parent.is_dir():
            shutil.copy2(report_path, mirror)
        if report.get("status") != "PASS":
            notes.append("交付目录已重打包，但交付自检有告警。")
    except Exception as exc:  # noqa: BLE001
        notes.append(f"产物目录重打包失败：{exc}")
    try:
        meta_path = Path(ws.project_json)
        if meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
            output_dir = str(meta.get("output_dir") or "").strip()
            if output_dir:
                from core.workspace.manager import is_workspace_self_mirror, mirror_deliverables_to_output_dir
                if not is_workspace_self_mirror(ws, output_dir):
                    mirror_deliverables_to_output_dir(ws, output_dir)
    except Exception as exc:  # noqa: BLE001
        notes.append(f"外部同步目录更新失败：{exc}")
    return notes


def _restore_backups(backups: list[tuple[Path, bytes | None]]) -> None:
    """Restore backed-up paper figure files after a generator or XeLaTeX failure."""
    for dst_b, content_b in backups:
        try:
            if content_b is None:
                dst_b.unlink(missing_ok=True)
            elif not dst_b.is_file() or dst_b.read_bytes() != content_b:
                dst_b.write_bytes(content_b)
        except OSError:
            pass


def run_xelatex(paper_dir: Path) -> tuple[bool, str]:
    """Run two XeLaTeX passes on paper_dir/main.tex and return `(ok, error_message)`."""
    return _run_xelatex(paper_dir)


def republish_deliverables(ws: Any) -> list[str]:
    """Repackage deliverables and mirror to external output_dir if configured."""
    return _republish_deliverables(ws)


def sync_figure_to_paper(ws: Any, fig_id: str) -> dict[str, Any]:
    """Copy the active figure version into every paper include, recompile and republish."""
    source_pdf = Path(ws.figures_dir) / f"{fig_id}.pdf"
    source_png = Path(ws.figures_dir) / f"{fig_id}.png"
    paper_dir = Path(ws.paper_dir)
    paper_fig_dir = paper_dir / "figures"
    if not source_pdf.is_file():
        return {"paper_synced": False, "note": "未找到当前图版本 PDF，论文源图未同步。"}
    if not paper_fig_dir.is_dir():
        return {"paper_synced": False, "note": "论文缺少 figures/ 目录，未同步新图。"}
    includes = match_paper_includes(ws, fig_id)
    if not includes:
        return {"paper_synced": False, "note": f"论文正文未引用图件 {fig_id}，无需同步。"}

    with workspace_sync_lock(ws):
        try:
            from core.orchestrator.run_lock import inspect_run_lock
            lock = inspect_run_lock(ws)
            if lock.locked and not lock.stale:
                return {"paper_synced": False, "note": "工作区运行中，暂未同步论文源图；阶段结束后请重试。"}
        except Exception:  # noqa: BLE001
            if Path(ws.run_lock_file).exists():
                return {"paper_synced": False, "note": "工作区运行中，暂未同步论文源图；阶段结束后请重试。"}
        ensure_paper_latex_packages_config(ws)
        changed: list[str] = []
        backups: list[tuple[Path, bytes | None]] = []
        for include in includes:
            raw_dst = paper_fig_dir / include
            if not raw_dst.suffix:
                raw_dst = raw_dst.with_suffix(".pdf")
            try:
                dst = _safe_within_dir(ws, raw_dst, paper_fig_dir)
                generator = _safe_within_dir(ws, paper_fig_dir / f"gen_{dst.stem}.py", paper_fig_dir)
            except WorkspacePathViolationError as exc:
                _restore_backups(backups)
                return {
                    "paper_synced": False,
                    "note": f"论文图件路径越界，已拒绝同步并回滚：{exc}",
                    "includes": includes,
                    "changed": changed,
                }
            src = source_png if dst.suffix.lower() == ".png" else source_pdf
            if not src.is_file():
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            backups.append((dst, dst.read_bytes() if dst.is_file() else None))
            if generator.is_file():
                # Local notation-corrected variants (e.g. fig_mechanism_signal_mu.pdf)
                # are rebuilt from the selected upstream figure by their own generator.
                before = dst.read_bytes() if dst.is_file() else b""
                try:
                    proc = subprocess.run(
                        [runtime_python(), str(generator)],
                        cwd=str(paper_fig_dir),
                        env=_sanitized_generator_env(),
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=120,
                    )
                except (OSError, subprocess.TimeoutExpired) as exc:
                    _restore_backups(backups)
                    return {
                        "paper_synced": False,
                        "note": f"本地修正图生成脚本 {generator.name} 执行异常（已回滚）：{exc}",
                        "includes": includes,
                        "changed": changed,
                    }
                if proc.returncode != 0:
                    _restore_backups(backups)
                    return {
                        "paper_synced": False,
                        "note": f"本地修正图生成脚本 {generator.name} 执行失败（已回滚）：{(proc.stderr or proc.stdout or '').strip()[-200:]}",
                        "includes": includes,
                        "changed": changed,
                    }
                if not dst.is_file():
                    _restore_backups(backups)
                    return {
                        "paper_synced": False,
                        "note": f"本地修正图生成脚本 {generator.name} 未产出 {dst.name}（已回滚）。",
                        "includes": includes,
                        "changed": changed,
                    }
                if dst.read_bytes() != before:
                    changed.append(dst.name)
                continue
            if dst.is_file() and dst.read_bytes() == src.read_bytes():
                continue
            shutil.copy2(src, dst)
            changed.append(dst.name)
        main_pdf = paper_dir / "main.pdf"
        if not changed and main_pdf.is_file():
            compiled = main_pdf.stat()
            inputs_changed = any(
                path.stat().st_mtime_ns > compiled.st_mtime_ns
                for path in paper_dir.rglob("*")
                if path.suffix.lower() in {".tex", ".bib", ".sty", ".cls"} and path.is_file()
            )
            if compiled.st_size and not inputs_changed:
                return {"paper_synced": True, "note": "论文源图及排版配置已是最新。", "includes": includes, "changed": []}

        old_hash = hashlib.sha256(main_pdf.read_bytes()).hexdigest() if main_pdf.is_file() else ""
        backup = paper_dir / ".main.pdf.sync-backup"
        if main_pdf.is_file():
            shutil.copy2(main_pdf, backup)
        ok, err = _run_xelatex(paper_dir)
        if not ok:
            _restore_backups(backups)
            if backup.is_file():
                try:
                    shutil.copy2(backup, main_pdf)
                except OSError:
                    pass
            backup.unlink(missing_ok=True)
            try:
                package_issues = package_usage_problems(ws.work_dir)
            except OSError:
                package_issues = []
            if package_issues:
                err += " " + " ".join(package_issues[:2])
            return {"paper_synced": False, "note": f"已回滚论文源图与成品 PDF（未生效：{', '.join(changed)}）：{err}", "includes": includes, "changed": changed}
        backup.unlink(missing_ok=True)
        new_hash = hashlib.sha256(main_pdf.read_bytes()).hexdigest()
        notes: list[str] = []
        if new_hash != old_hash:
            notes = _rebind_receipts(ws, old_hash, new_hash)
            notes.extend(_republish_deliverables(ws))
        note = f"已把当前图版本同步到论文（{', '.join(changed) or '无变化'}）并重编译 paper/main.pdf，成品 PDF 已刷新。"
        if new_hash == old_hash:
            note = "论文源图已是最新，成品 PDF 未发生变化。"
        if notes:
            note += " " + " ".join(notes)
        return {"paper_synced": True, "note": note, "includes": includes, "changed": changed}
