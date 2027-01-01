"""Flat deliverable layout (`产物/`) builder and atomic swap packager.

Layout inside `<workspace_root>/产物/`:
  - 论文/         : final paper PDF (body and appendix live in the same PDF)
  - AI使用说明/   : created ONLY when `ai_statement_mode` is `standalone_pdf` or `both`
  - 原始数据/     : immutable raw problem data preserved across packaging
  - 支持材料/     : submittable code, results, figure data, run instructions
  - 其他/         : LaTeX source trees, auxiliary scripts, internal reports
"""

from __future__ import annotations

import json
import os
import re
import shutil
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Callable

from lib.utils.ai_statement import AIStatementMode, requires_standalone_ai_statement_dir
from lib.utils.atomic_write import atomic_copy_file, replace_with_retry

from .safe_walk import walk_files

DELIVERABLES_DIR = "产物"
PAPER_DIR = "论文"
AI_STATEMENT_DIR = "AI使用说明"
RAW_DATA_DIR = "原始数据"
SUPPORT_DIR = "支持材料"
OTHER_DIR = "其他"

# Aliases retained for internal helper modules.
RAW_DIR = RAW_DATA_DIR
GROUPED_DIRS = (PAPER_DIR, SUPPORT_DIR, RAW_DATA_DIR)
OTHER_SUBDIRS = ("正文", "辅助脚本", "内部报告")

BODY_PDF = "正文.pdf"
DEMO_HTML = "demo.html"
MANUAL = "运行说明.md"
AI_TOOLS_PDF = "AI工具使用详情.pdf"
AI_TOOLS_PDF_EN = "AI_Usage_Statement.pdf"

FIXED_SOURCES = {
    DEMO_HTML: "demo/demo.html",
    AI_TOOLS_PDF: "paper/ai_tools/AI工具使用详情.pdf",
    MANUAL: MANUAL,
}

MANIFEST_REL = "reports/SUBMISSION_MANIFEST.json"
_ILLEGAL = '\\/:*?"<>|'


def resolve_workspace_root(work_root: Path | str, workspace_root: Path | str | None = None) -> Path:
    """Resolve the enclosing workspace root from a `work/` directory or explicit path."""
    if workspace_root is not None:
        return Path(workspace_root).resolve()
    resolved = Path(work_root).resolve()
    if resolved.name == "work" and (resolved.parent / ".workspace").is_dir():
        return resolved.parent
    if resolved.name == "work" and (resolved.parent / DELIVERABLES_DIR).exists():
        return resolved.parent
    return resolved


def resolve_deliverables_dir(
    work_root: Path | str,
    output_dir: Path | str | None = None,
    workspace_root: Path | str | None = None,
) -> Path:
    """Resolve the flat `产物/` root directory."""
    if output_dir is not None and str(output_dir).strip():
        return Path(output_dir).expanduser().resolve()
    return resolve_workspace_root(work_root, workspace_root) / DELIVERABLES_DIR


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _clean_title(raw: object) -> str:
    title = re.sub(r"[\s\u3000]+", " ", "".join(ch for ch in str(raw) if ch not in _ILLEGAL)).strip()
    if not title or title.startswith("<") or "论文标题" in title or title.casefold() in {"paper title", "title"}:
        return ""
    return title


def submission_profile(root: Path | str) -> dict:
    """Read template-declared submission metadata from `paper/structure.json`."""
    structure = _read_json(Path(root) / "paper/structure.json")
    profile = structure.get("submission")
    return dict(profile) if isinstance(profile, dict) else {}


def _format_submission_name(root: Path | str, pattern: str, fallback_suffix: str) -> str:
    structure = _read_json(Path(root) / "paper/structure.json")
    team = str(structure.get("team_number") or "").strip()
    problem = str(structure.get("problem_chosen") or "").strip()
    if not team or not isinstance(pattern, str) or not pattern.strip():
        return ""
    try:
        name = _clean_title(pattern.format(team=team, problem=problem))
    except (KeyError, ValueError):
        return ""
    if not name:
        return ""
    return name if Path(name).suffix else name + fallback_suffix


def _submission_name(root: Path | str, key: str, fallback_suffix: str) -> str:
    profile = submission_profile(root)
    pattern = profile.get(key)
    if not isinstance(pattern, str) or not pattern.strip():
        return ""
    return _format_submission_name(root, pattern, fallback_suffix)


def _template_id(structure: dict) -> str:
    raw = str(structure.get("template") or "").strip().lower()
    for token in ("apmcm", "cumcm", "mcm"):
        if re.search(rf"(^|[^a-z0-9]){token}([^a-z0-9]|$)", raw):
            return token
    return raw


def resolve_ai_statement_mode(
    work_root: Path | str,
    workspace_root: Path | str | None = None,
    explicit_mode: AIStatementMode | None = None,
) -> AIStatementMode:
    """Resolve `ai_statement_mode` from explicit arg, project meta, task contract, or structure."""
    if explicit_mode in ("in_paper", "standalone_pdf", "both"):
        return explicit_mode

    work = Path(work_root).resolve()
    ws = resolve_workspace_root(work, workspace_root)
    for candidate in (ws / ".workspace/project.json", work / "reports/TASK_CONTRACT.json"):
        data = _read_json(candidate)
        profile = data.get("contest_profile") if isinstance(data.get("contest_profile"), dict) else {}
        mode = profile.get("ai_statement_mode") or data.get("ai_statement_mode")
        if mode in ("in_paper", "standalone_pdf", "both"):
            return mode

    structure = _read_json(work / "paper/structure.json")
    sub = structure.get("submission") if isinstance(structure.get("submission"), dict) else {}
    template = _template_id(structure)
    if sub.get("single_pdf"):
        return "in_paper"
    if template == "mcm":
        return "in_paper"
    if template in ("cumcm", "apmcm"):
        return "standalone_pdf"
    roles = structure.get("roles") if isinstance(structure.get("roles"), dict) else {}
    ai_role = roles.get("ai_statement") if isinstance(roles.get("ai_statement"), dict) else {}
    if ai_role and not ai_role.get("deliverables"):
        return "in_paper"
    return "standalone_pdf"


def ai_pdf_required(
    work_root: Path | str,
    workspace_root: Path | str | None = None,
    explicit_mode: AIStatementMode | None = None,
) -> bool:
    """Return True only when a standalone AI statement PDF directory/file is required."""
    mode = resolve_ai_statement_mode(work_root, workspace_root=workspace_root, explicit_mode=explicit_mode)
    return requires_standalone_ai_statement_dir(mode)


def ai_pdf_name(root: Path | str) -> str:
    """Return the filename for the standalone AI usage statement PDF."""
    name = _submission_name(root, "ai_name", ".pdf")
    if name:
        return name
    structure = _read_json(Path(root) / "paper/structure.json")
    if _template_id(structure) == "apmcm":
        inferred = _format_submission_name(root, "{problem}{team}ai.pdf", ".pdf")
        if inferred:
            return inferred
        return AI_TOOLS_PDF_EN
    return AI_TOOLS_PDF


def support_archive_name(root: Path | str) -> str:
    """Return optional support archive filename declared by the template."""
    return _submission_name(root, "support", ".zip")


def body_pdf_name(root: Path | str) -> str:
    """Resolve the final body PDF filename from structure metadata or LaTeX title."""
    work = Path(root)
    structure = _read_json(work / "paper/structure.json")
    sub = structure.get("submission") if isinstance(structure.get("submission"), dict) else {}
    if isinstance(sub.get("paper_name"), str):
        # Default MCM structure declares paper_name="{team}.pdf"; do not ship a
        # literal placeholder filename "0000000.pdf" when no team number is set.
        team = str(structure.get("team_number") or "").strip()
        if "{team}" in sub["paper_name"] and (not team or set(team) == {"0"}):
            sub = {k: v for k, v in sub.items() if k != "paper_name"}
        else:
            formatted = _format_submission_name(work, sub["paper_name"], ".pdf")
            if formatted and not (set(team) == {"0"} and "{team}" in sub["paper_name"]):
                return formatted
    title = _clean_title(structure.get("title") or "")
    if title:
        return f"{title}.pdf"
    for rel in ("paper/blocks/title.tex", "paper/main.tex"):
        try:
            tex = (work / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        match = re.search(r"\\papertitle\s*\{([^}]*)\}", tex)
        if match:
            title = _clean_title(match.group(1))
            if title:
                return f"{title}.pdf"
    return BODY_PDF


def load_manifest(root: Path | str) -> list[dict[str, str]]:
    """Load `reports/SUBMISSION_MANIFEST.json`; raise ValueError if missing or invalid."""
    path = Path(root).resolve() / MANIFEST_REL
    try:
        spec = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise ValueError(f"提交清单缺失或不可读：{MANIFEST_REL}（{exc}）") from exc
    if not isinstance(spec, dict) or spec.get("schema_version") != 1:
        raise ValueError(f"{MANIFEST_REL} 结构错误：schema_version 必须为 1")
    items = spec.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError(f"{MANIFEST_REL} 结构错误：items 必须是非空列表")
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not item["path"].strip():
            raise ValueError(f"{MANIFEST_REL} 结构错误：每个 item 必须有非空 path")
        name = item["path"].strip().replace("\\", "/")
        if "/" in name or name in (".", "..") or ":" in name:
            raise ValueError(f"{MANIFEST_REL}: path 必须为文件名，收到 {name!r}")
        if name.casefold() in seen:
            raise ValueError(f"{MANIFEST_REL}: 重复的 path {name!r}")
        seen.add(name.casefold())
        out.append({
            "path": name,
            "desc": str(item.get("desc") or "").strip(),
            "source": str(item.get("source") or "").strip().replace("\\", "/"),
        })
    return out


def load_excludes(root: Path | str) -> list[dict[str, str]]:
    """Read optional `exclude` declarations from `reports/SUBMISSION_MANIFEST.json`."""
    spec = _read_json(Path(root).resolve() / MANIFEST_REL)
    raw = spec.get("exclude")
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError(f"{MANIFEST_REL}: exclude 必须是列表")
    out: list[dict[str, str]] = []
    for entry in raw:
        if not isinstance(entry, dict) or not str(entry.get("path") or "").strip():
            raise ValueError(f"{MANIFEST_REL}: exclude 每项必须有 path")
        out.append({
            "path": str(entry["path"]).strip().replace("\\", "/"),
            "why": str(entry.get("why") or "").strip(),
        })
    return out


def resolve_source(root: Path | str, rel: str) -> str:
    """Resolve a manifest item filename to its source path relative to `work/`."""
    work = Path(root).resolve()
    name = rel.split("/")[-1]
    if rel == body_pdf_name(work) or rel == BODY_PDF:
        return "paper/main.pdf"
    if rel == ai_pdf_name(work):
        return f"paper/ai_tools/{rel}"
    if rel == support_archive_name(work):
        for cand in (f"submission/{rel}", f"paper/{rel}", rel):
            if (work / cand).is_file():
                return cand
        return f"submission/{rel}"
    if rel in FIXED_SOURCES:
        return FIXED_SOURCES[rel]
    if re.fullmatch(r"result\d+\.xlsx", name, re.I):
        for cand in (f"results/{name}", f"code/outputs/{name}"):
            if (work / cand).is_file():
                return cand
        return f"results/{name}"
    if name.lower().endswith(".py"):
        return f"code/{name}"
    for base in ("request/attachments", "data", "request"):
        if (work / base / name).exists():
            return f"{base}/{name}"
    return rel


def flat_destination(
    work_root: Path | str,
    src: str,
    name: str,
    *,
    include_ai_dir: bool,
) -> str | None:
    """Map one deliverable item to its flat target path under `产物/`.

    Returns None when the item is a standalone AI statement excluded by `ai_statement_mode`.
    """
    src_norm = str(src or "").replace("\\", "/")
    if src_norm == "paper/main.pdf" or name in {body_pdf_name(work_root), BODY_PDF}:
        return f"{PAPER_DIR}/{body_pdf_name(work_root)}"
    if name == ai_pdf_name(work_root) or src_norm.startswith("paper/ai_tools/"):
        if not include_ai_dir:
            return None
        return f"{AI_STATEMENT_DIR}/{name}"
    if src_norm.startswith("request/attachments/") or src_norm.startswith("data/"):
        return f"{RAW_DATA_DIR}/{name}"
    return f"{SUPPORT_DIR}/{name}"


def provisional_items(
    work_root: Path | str,
    *,
    workspace_root: Path | str | None = None,
    ai_statement_mode: AIStatementMode | None = None,
) -> list[dict[str, str]]:
    """Discover deliverable items present on disk when no formal manifest exists yet."""
    work = Path(work_root).resolve()
    include_ai = ai_pdf_required(work, workspace_root=workspace_root, explicit_mode=ai_statement_mode)
    out: list[dict[str, str]] = []
    seen: set[str] = set()

    def add(name: str, desc: str, src: str) -> None:
        key = name.casefold()
        if key in seen or not (work / src).is_file():
            return
        seen.add(key)
        out.append({"path": name, "desc": desc, "source": src})

    add(body_pdf_name(work), "论文正文（含附录）", "paper/main.pdf")
    if include_ai:
        ai_name = ai_pdf_name(work)
        add(ai_name, "AI 使用说明", f"paper/ai_tools/{ai_name}")
    add(MANUAL, "运行说明", MANUAL)
    results_dir = work / "results"
    if results_dir.is_dir():
        for p in sorted(results_dir.glob("result*.xlsx")):
            add(p.name, "计算结果", f"results/{p.name}")
    code_dir = work / "code"
    if code_dir.is_dir():
        for p in sorted(code_dir.glob("*.py")):
            add(p.name, "程序源码", f"code/{p.name}")
    return out


def build_plan(
    work_root: Path | str,
    items: list[dict[str, str]],
    *,
    workspace_root: Path | str | None = None,
    ai_statement_mode: AIStatementMode | None = None,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]], bool]:
    """Expand manifest items into `(submission_copies, other_copies, include_ai_dir)`."""
    work = Path(work_root).resolve()
    include_ai = ai_pdf_required(work, workspace_root=workspace_root, explicit_mode=ai_statement_mode)
    submission: list[tuple[str, str]] = []
    other: list[tuple[str, str]] = []

    for item in items:
        src = item.get("source") or resolve_source(work, item["path"])
        if not (work / src).resolve().is_relative_to(work) or Path(src).is_absolute():
            raise ValueError(f"提交源必须在 work/ 内。{src}")
        dest = flat_destination(work, src, item["path"], include_ai_dir=include_ai)
        if dest is not None:
            submission.append((src, dest))

    for sub, src in (("正文", "paper"),):
        if (work / src).is_dir():
            other.append((src, f"{OTHER_DIR}/{sub}"))
    if (work / "reports").is_dir():
        other.append(("reports", f"{OTHER_DIR}/内部报告"))
    if (work / "code").is_dir():
        other.append(("code", f"{OTHER_DIR}/辅助脚本"))
    return submission, other, include_ai


def _snapshot_mutable_subtrees(
    src_root: Path,
    backup_root: Path,
    *,
    preserve_top_dirs: set[str],
) -> None:
    """Copy mutable subtrees of `产物/` into `backup_root` so in-place sync can roll back."""
    backup_root.mkdir(parents=True, exist_ok=True)
    for child in sorted(src_root.iterdir()):
        if child.name in preserve_top_dirs:
            continue
        _copy_entry(child, backup_root / child.name)


def _sync_directory_in_place(
    src_root: Path,
    dst_root: Path,
    *,
    preserve_top_dirs: set[str],
) -> None:
    """Synchronize `src_root` into an existing `dst_root` without renaming `dst_root` itself.

    Used on Windows when File Explorer holds a directory handle on `产物/` (WinError 5),
    preserving immutable subtrees (such as `原始数据/`) and pruning stale deliverables.
    """
    dst_root.mkdir(parents=True, exist_ok=True)
    src_files: set[str] = set()
    src_dirs: set[str] = set()

    for dirpath, dirnames, filenames in os.walk(src_root):
        rel_dir = Path(dirpath).relative_to(src_root)
        if rel_dir != Path("."):
            top = rel_dir.parts[0]
            if top in preserve_top_dirs:
                dirnames[:] = []
                continue
            rel_dir_posix = rel_dir.as_posix()
            src_dirs.add(rel_dir_posix)
            (dst_root / rel_dir).mkdir(parents=True, exist_ok=True)
        for fname in filenames:
            rel_file = (rel_dir / fname) if rel_dir != Path(".") else Path(fname)
            top = rel_file.parts[0]
            if top in preserve_top_dirs:
                continue
            rel_posix = rel_file.as_posix()
            src_files.add(rel_posix)
            try:
                atomic_copy_file(src_root / rel_file, dst_root / rel_file)
            except PermissionError as exc:
                raise PermissionError(
                    f"产物文件被其他程序占用，请关闭 PDF 阅读器或资源管理器窗口后重试：{dst_root / rel_file}（{exc}）"
                ) from exc

    # Remove stale files and directories outside preserved immutable subtrees.
    for dirpath, dirnames, filenames in os.walk(dst_root, topdown=False):
        rel_dir = Path(dirpath).relative_to(dst_root)
        if rel_dir != Path(".") and rel_dir.parts[0] in preserve_top_dirs:
            continue
        for fname in filenames:
            rel_file = (rel_dir / fname) if rel_dir != Path(".") else Path(fname)
            if rel_file.parts[0] in preserve_top_dirs:
                continue
            if rel_file.as_posix() not in src_files:
                target = dst_root / rel_file
                try:
                    target.unlink()
                except PermissionError as exc:
                    raise PermissionError(
                        f"旧产物文件被占用无法清理，请关闭相关程序后重试：{target}（{exc}）"
                    ) from exc
        if rel_dir != Path(".") and rel_dir.as_posix() not in src_dirs:
            try:
                Path(dirpath).rmdir()
            except OSError:
                pass


_LATEX_BUILD_GLOBS = (
    "__pycache__", "*.pyc", "*.aux", "*.log", "*.out", "*.toc",
    "*.lof", "*.lot", "*.fls", "*.fdb_latexmk", "*.synctex.gz", ".main.pdf.sync-backup",
)


def _delivery_copy_ignore(directory: str, names: list[str]) -> set[str]:
    """Ignore LaTeX build artifacts and the ai_tools/ duplicate (published separately under AI使用说明/)."""
    ignored = set(shutil.ignore_patterns(*_LATEX_BUILD_GLOBS)(directory, names))
    base = Path(directory).name.lower()
    if base == "paper" and "ai_tools" in names:
        ignored.add("ai_tools")
    return ignored


def _copy_entry(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(
            src,
            dst,
            dirs_exist_ok=True,
            ignore=_delivery_copy_ignore,
        )
    else:
        shutil.copy2(src, dst)


@contextmanager
def package_lock(deliverables_root: Path):
    """Serialize packaging operations targeting the same `产物/` directory."""
    deliverables_root.parent.mkdir(parents=True, exist_ok=True)
    lock_file = deliverables_root.parent / f".{deliverables_root.name}.lock"
    with lock_file.open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError(f"产物目录正在被另一项打包操作使用：{deliverables_root}（{exc}）") from exc
        yield


def package(
    work_root: Path | str,
    output_dir: Path | str | None = None,
    items: list[dict[str, str]] | None = None,
    *,
    workspace_root: Path | str | None = None,
    ai_statement_mode: AIStatementMode | None = None,
    clean_other_submitted: bool = True,
    allow_missing: bool = False,
    validate_candidate: Callable[[Path], None] | None = None,
    on_publish: Callable[[], None] | None = None,
) -> Path:
    """Materialize deliverables into flat `产物/` while preserving immutable `产物/原始数据/`."""
    work = Path(work_root).resolve()
    from lib.paper_checks.zh_compliance import zh_compliance_issues
    zh_issues = zh_compliance_issues(work)
    if zh_issues and not allow_missing:
        raise ValueError("国赛官方合规检查未通过，拒绝打包：" + "；".join(zh_issues))
    out = resolve_deliverables_dir(work, output_dir=output_dir, workspace_root=workspace_root)
    if items is None:
        items = load_manifest(work) if (work / MANIFEST_REL).is_file() else provisional_items(
            work, workspace_root=workspace_root, ai_statement_mode=ai_statement_mode
        )
    submission, other, include_ai = build_plan(
        work,
        items,
        workspace_root=workspace_root,
        ai_statement_mode=ai_statement_mode,
    )

    missing = [src for src, _ in submission if not (work / src).exists()]
    if missing and not allow_missing:
        raise ValueError("清单里这些提交项在工作区找不到：" + "、".join(sorted(missing)))
    if missing:
        skip = set(missing)
        submission = [(s, d) for s, d in submission if s not in skip]

    with package_lock(out):
        staging = out.parent / f".{out.name}.building-{uuid.uuid4().hex[:8]}"
        staging.mkdir(parents=True, exist_ok=True)
        try:
            (staging / PAPER_DIR).mkdir(parents=True, exist_ok=True)
            (staging / RAW_DATA_DIR).mkdir(parents=True, exist_ok=True)
            (staging / SUPPORT_DIR).mkdir(parents=True, exist_ok=True)
            (staging / OTHER_DIR).mkdir(parents=True, exist_ok=True)
            if include_ai:
                (staging / AI_STATEMENT_DIR).mkdir(parents=True, exist_ok=True)

            # Preserve existing read-only raw data inside `产物/原始数据/`.
            existing_raw = out / RAW_DATA_DIR
            if existing_raw.is_dir():
                _copy_entry(existing_raw, staging / RAW_DATA_DIR)

            for src, dst in submission:
                # Never overwrite existing immutable files in `产物/原始数据/`.
                target = staging / dst
                if dst.startswith(f"{RAW_DATA_DIR}/") and target.exists():
                    continue
                _copy_entry(work / src, target)

            for src, dst in other:
                _copy_entry(work / src, staging / dst)

            if clean_other_submitted:
                submitted_py = {
                    Path(dst).name for _, dst in submission if Path(dst).name.lower().endswith(".py")
                }
                aux_dir = staging / OTHER_DIR / "辅助脚本"
                for py_name in submitted_py:
                    (aux_dir / py_name).unlink(missing_ok=True)

            if validate_candidate is not None:
                validate_candidate(staging)

            out.parent.mkdir(parents=True, exist_ok=True)
            backup = out.parent / f".{out.name}.backup-{uuid.uuid4().hex[:8]}"
            had_existing = out.exists()
            in_place = False
            if had_existing:
                try:
                    replace_with_retry(out, backup)
                except PermissionError as exc:
                    if getattr(exc, "winerror", None) in (5, 32, 33) or exc.errno in (5, 13, 32, 33):
                        in_place = True
                    else:
                        raise
            if in_place:
                _snapshot_mutable_subtrees(out, backup, preserve_top_dirs={RAW_DATA_DIR})
                try:
                    _sync_directory_in_place(staging, out, preserve_top_dirs={RAW_DATA_DIR})
                    if on_publish is not None:
                        on_publish()
                except BaseException:
                    if backup.exists():
                        try:
                            _sync_directory_in_place(backup, out, preserve_top_dirs={RAW_DATA_DIR})
                        except Exception:
                            pass
                    raise
            else:
                try:
                    replace_with_retry(staging, out)
                    # Keep the previous version until the U5 ledger is durable.
                    if on_publish is not None:
                        on_publish()
                except BaseException:
                    if not staging.exists() and out.exists():
                        replace_with_retry(out, staging)
                    if had_existing and backup.exists() and not out.exists():
                        replace_with_retry(backup, out)
                    raise
            if backup.exists():
                shutil.rmtree(backup, ignore_errors=True)
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
    return out
