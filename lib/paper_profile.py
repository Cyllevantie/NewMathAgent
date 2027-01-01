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
from pathlib import Path

_TEMPLATE_ID_ALIASES: dict[str, str] = {
    "zh/cumcm-latex": "cumcm",
    "cumcm-latex": "cumcm",
    "en/mcm-latex": "mcm",
    "mcm-latex": "mcm",
    "en/apmcm-latex": "apmcm",
    "apmcm-latex": "apmcm",
}


def normalize_template_id(template: str | None) -> str:
    """Normalize legacy slash/suffix template IDs (e.g. 'en/apmcm-latex') to canonical IDs ('apmcm')."""
    raw = str(template or "").strip()
    if not raw:
        return ""
    return _TEMPLATE_ID_ALIASES.get(raw.lower(), raw)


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
