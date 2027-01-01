# -*- coding: utf-8 -*-
"""Resolve the active paper profile from the frontend selection and the paper.

`runtime/effective_profile.json` is written when the user selects a template;
`paper/structure.json` is written by ⑨ when it assembles that template.  When
their template ids disagree, the explicit frontend selection wins until ⑨
rewrites the paper structure.  Every consumer (server prompts, figure context,
publication policy) must use this same rule.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

_TEMPLATE_ID_ALIASES: dict[str, str] = {
    "cumcm": "cumcm",
    "cumcm-latex": "cumcm",
    "cumcm_latex": "cumcm",
    "cumcmthesis": "cumcm",
    "mcm": "mcm",
    "icm": "mcm",
    "mcm-icm": "mcm",
    "mcm_icm": "mcm",
    "mcm/icm": "mcm",
    "mcm-latex": "mcm",
    "mcm_latex": "mcm",
    "apmcm": "apmcm",
    "apmcm-latex": "apmcm",
    "apmcm_latex": "apmcm",
}


def normalize_template_id(template: str | None) -> str:
    """Normalize legacy slash/suffix/case template IDs (e.g. 'en/apmcm-latex', 'ICM') to canonical IDs."""
    raw = str(template or "").strip()
    if not raw:
        return ""
    low = raw.lower()
    stripped = low
    for prefix in ("en/", "zh/"):
        if stripped.startswith(prefix):
            stripped = stripped[len(prefix):]
            break
    if stripped in _TEMPLATE_ID_ALIASES:
        return _TEMPLATE_ID_ALIASES[stripped]
    if low in _TEMPLATE_ID_ALIASES:
        return _TEMPLATE_ID_ALIASES[low]
    return raw


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def active_profile(root) -> dict:
    root = Path(root)
    paper = _read(root / "paper/structure.json")
    effective = _read(root / "runtime/effective_profile.json")
    if (
        paper
        and effective
        and normalize_template_id(paper.get("template")) != normalize_template_id(effective.get("template"))
    ):
        return effective
    return paper or effective or {}


def active_language(root, default: str = "zh") -> str:
    profile = active_profile(root)
    language = str(profile.get("language") or profile.get("lang") or "")
    if language not in {"zh", "en"}:
        template = str(profile.get("template") or profile.get("contest_id") or "")
        norm = normalize_template_id(template)
        if norm in {"mcm", "apmcm"}:
            language = "en"
        elif norm == "cumcm":
            language = "zh"
        elif "/" in template:
            language = template.split("/", 1)[0]
    return language if language in {"zh", "en"} else default


def resolve_contest_identity(
    work_dir: Path | str,
    *,
    project_json: Path | str | None = None,
    default_lang: str = "zh",
) -> tuple[str, str]:
    """Single source of truth for resolving canonical `(template_id, language)` across workspace artifacts.

    Checks `paper/structure.json`, `reports/TASK_CONTRACT.json`, `.workspace/project.json`,
    and `runtime/effective_profile.json` in priority order and normalizes legacy template IDs.
    """
    work = Path(work_dir)
    candidates: list[Path] = [
        work / "paper" / "structure.json",
        work / "reports" / "TASK_CONTRACT.json",
    ]
    if project_json is not None:
        candidates.append(Path(project_json))
    else:
        candidates.append(work.parent / ".workspace" / "project.json")
    candidates.extend([
        work / "runtime" / "effective_profile.json",
        work.parent / "runtime" / "effective_profile.json",
    ])

    template = ""
    language = ""
    for path in candidates:
        data = _read(path)
        if not data:
            continue
        prof = data.get("contest_profile") if isinstance(data.get("contest_profile"), dict) else data
        if not template:
            raw_tpl = prof.get("template") or prof.get("contest_id") or data.get("contest")
            template = normalize_template_id(raw_tpl)
        if not language:
            raw_lang = str(prof.get("language") or prof.get("lang") or "").strip().lower()
            if raw_lang in {"zh", "en"}:
                language = raw_lang
        if template and language:
            break

    if not language:
        if template in {"mcm", "apmcm"}:
            language = "en"
        elif template == "cumcm":
            language = "zh"
        else:
            language = default_lang
    return template, language


_CONTEST_FILENAME_YEAR_RES = (
    re.compile(r"(?<![A-Za-z0-9])(20\d{2})[_ -]*(?:MCM|ICM|APMCM|CUMCM)(?![A-Za-z0-9])", re.I),
    re.compile(r"(?<![A-Za-z0-9])(?:MCM|ICM|APMCM|CUMCM)[_ -]*(20\d{2})(?![A-Za-z0-9])", re.I),
)
_GENERIC_YEAR_RE = re.compile(r"(?<![0-9])(20\d{2})(?![0-9])")


def _append_path_hint(hints: list[str], item: object) -> None:
    if isinstance(item, str) and item.strip():
        hints.append(item.strip())
    elif isinstance(item, dict):
        src = item.get("source")
        if isinstance(src, str) and src.strip():
            hints.append(src.strip())
        elif isinstance(src, dict):
            for k in ("file", "path", "name"):
                v = src.get(k)
                if isinstance(v, str) and v.strip():
                    hints.append(v.strip())
        for k in ("file", "path", "name"):
            v = item.get(k)
            if isinstance(v, str) and v.strip():
                hints.append(v.strip())


def extract_contract_contest_year(work_dir: Path | str) -> str:
    """Extract the 4-digit contest/problem year (e.g. '2025') from reports/TASK_CONTRACT.json.

    Checks explicit year fields first (contest.year, contest_profile.year, contest_year, year),
    then falls back to contest problem filenames listed in source_files / requirements[*].source.file /
    problems[*].source.file / attachments / raw_files (e.g. '2025_MCM_Problem_A.pdf') so historical
    MCM/ICM problems are not mis-checked against the current calendar year.
    """
    base = Path(work_dir)
    contract_path = base / "reports" / "TASK_CONTRACT.json"
    if not contract_path.is_file() and (base / "work" / "reports" / "TASK_CONTRACT.json").is_file():
        contract_path = base / "work" / "reports" / "TASK_CONTRACT.json"
    contract = _read(contract_path)
    if not contract:
        return ""

    candidates = [
        ((contract.get("contest") or {}).get("year")) if isinstance(contract.get("contest"), dict) else None,
        ((contract.get("contest_profile") or {}).get("year"))
        if isinstance(contract.get("contest_profile"), dict)
        else None,
        contract.get("contest_year"),
        contract.get("year"),
    ]
    for raw in candidates:
        text = str(raw or "").strip()
        if re.fullmatch(r"20\d{2}", text):
            return text

    file_hints: list[str] = []
    _append_path_hint(file_hints, contract.get("source"))
    for list_key in ("source_files", "attachments", "raw_files", "requirements", "problems", "sub_problems", "questions"):
        items = contract.get(list_key)
        if isinstance(items, list):
            for item in items:
                _append_path_hint(file_hints, item)

    title_hints = [
        str(contract.get(k) or "").strip()
        for k in ("title", "problem_title", "contest_name")
        if isinstance(contract.get(k), str) and str(contract.get(k)).strip()
    ]

    for text in file_hints + title_hints:
        for rx in _CONTEST_FILENAME_YEAR_RES:
            m = rx.search(text)
            if m:
                return m.group(1)

    # Fallback: standalone 20xx year in problem attachment basenames first, then full paths.
    for text in file_hints:
        basename = Path(text.replace("\\", "/")).name
        m = _GENERIC_YEAR_RE.search(basename)
        if m:
            return m.group(1)
    for text in file_hints + title_hints:
        m = _GENERIC_YEAR_RE.search(text)
        if m:
            return m.group(1)
    return ""
