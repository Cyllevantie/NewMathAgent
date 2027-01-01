"""Ground-truth AI model usage facts (re-exports pure helpers from lib.utils.ai_usage)."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
from typing import Any

from core.workspace.citation_versions import publish_verified_append
from core.workspace.paths import WorkspacePaths
from lib.paper_profile import resolve_contest_identity
from lib.utils.ai_usage import (  # noqa: F401
    ai_usage_declaration_advisories,
    collect_actual_models,
    describe_model,
    is_ai_tool_bibitem,
    to_english_vendor_label,
)
from lib.utils.atomic_write import atomic_write_bytes


def _workspace_lang(ws_root: Path, work_dir: Path) -> str:
    """Resolve workspace language ('zh' or 'en') via canonical contest identity rules."""
    try:
        _, lang = resolve_contest_identity(
            work_dir,
            project_json=ws_root / ".workspace" / "project.json",
            default_lang="zh",
        )
        return str(lang or "zh").strip().lower()
    except Exception:
        return "zh"


def write_usage_facts(ws_root: Path | str, work_dir: Path | str | None = None) -> Path:
    """Write read-only ground-truth model usage facts to work/config/AI_USAGE_FACTS.json for U5."""
    root = Path(ws_root)
    work = Path(work_dir) if work_dir else root / "work"
    lang = _workspace_lang(root, work)
    is_en = lang.startswith("en")
    models = collect_actual_models(root, lang="en" if is_en else "zh")
    if is_en:
        payload: dict[str, Any] = {
            "schema_version": 1,
            "source": ".workspace/telemetry/steps.jsonl",
            "lang": "en",
            "models": models,
            "bibitem_template": "\\bibitem{ai_tool_<key>} Tool Name, version <version>, <Developer>, used on YYYY-MM-DD.",
            "statement_rule_en": (
                "For English contests (MCM/ICM, APMCM), provide an accurate AI Use disclosure "
                "(Report on Use of AI after References/Appendices for MCM, or standalone AI statement if configured "
                "for APMCM) listing the underlying models, versions, developers, and purposes matching this record "
                "in 100% English/ASCII."
            ),
        }
    else:
        payload = {
            "schema_version": 1,
            "source": ".workspace/telemetry/steps.jsonl",
            "models": models,
            "bibitem_template": "\\bibitem{ai_tool_<key>} 工具名称，版本/型号，开发机构/公司，使用日期（如 2026-09-01）。",
            "statement_rule_zh": (
                "CUMCM 2026 规定：参考文献之前设『AI工具使用声明』，第三人称本参赛队，按官方固定句式；"
                "声明中写明实际使用的主要模型与用途并 \\cite 对应 ai_tool_* 条目（官方同时要求在参考文献中列出所用 AI 工具）。"
            ),
        }
    target = work / "config" / "AI_USAGE_FACTS.json"
    serialized = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    try:
        if target.is_file() and target.read_bytes() == serialized:
            return target
    except OSError:
        pass
    atomic_write_bytes(target, serialized)
    return target


def sync_ai_tool_ledger_entries(
    ws: WorkspacePaths,
    *,
    models: list[dict[str, Any]] | None = None,
) -> list[str]:
    """Append missing telemetry-verified AI tool entries to LITERATURE_LEDGER.json via U5 verified append.

    When a user switches models mid-run (e.g. U1 ran MiniMax and U2-U5 ran DeepSeek),
    LITERATURE_LEDGER.json only holds the earlier model while AI_USAGE_FACTS.json records
    both. Appending the missing ai_tool_* entries through ``publish_verified_append`` keeps
    upstream digests intact and avoids WRITE-16 vs citation_ledger_check deadlocks.
    """
    ledger_path = ws.literature_ledger_json
    if not ledger_path.is_file():
        return []
    try:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    if not isinstance(ledger, dict) or not isinstance(ledger.get("entries"), list):
        return []

    lang = _workspace_lang(ws.root, ws.work_dir)
    is_en = lang.startswith("en")
    actual_models = models if models is not None else collect_actual_models(ws.root, lang="en" if is_en else "zh")
    if not actual_models:
        return []

    existing_keys = {
        str(item.get("cite_key") or "").strip()
        for item in ledger["entries"]
        if isinstance(item, dict) and str(item.get("cite_key") or "").strip()
    }
    today = date.today()
    today_iso = today.isoformat()
    added_keys: list[str] = []
    current_ledger = ledger
    for model in actual_models:
        if not isinstance(model, dict):
            continue
        cite_key = str(model.get("cite_key") or "").strip()
        if not cite_key or cite_key in existing_keys:
            continue
        version = str(model.get("version") or model.get("model_id") or cite_key).strip()
        tool_name = str(model.get("tool_name") or version).strip()
        developer = str(model.get("developer") or "").strip() or tool_name
        if is_en:
            version_en = to_english_vendor_label(version, fallback=cite_key)
            tool_name_en = to_english_vendor_label(tool_name, fallback=version_en)
            developer_en = to_english_vendor_label(developer, fallback=tool_name_en)
            row = {
                "cite_key": cite_key,
                "title": f"AI Tool Entry: {tool_name_en}, version {version_en}, developer {developer_en}, used on {today_iso}",
                "authors": [developer_en] if developer_en else [],
                "year": today.year,
                "venue": "AI Tool Entry (Non-Literature)",
                "doi": "",
                "url": "",
                "lang": "en",
                "source": "ai_statement",
                "verified": True,
                "retracted": False,
                "category": "ai_tool",
                "tool_name": tool_name_en,
                "version": version_en,
                "developer": developer_en,
                "bibitem": f"\\bibitem{{{cite_key}}} {tool_name_en}, version {version_en}, {developer_en}, used on {today_iso}.",
            }
        else:
            row = {
                "cite_key": cite_key,
                "title": f"AI工具条目：{tool_name}，版本型号 {version}，开发机构 {developer}，使用日期 {today_iso}",
                "authors": [developer] if developer else [],
                "year": today.year,
                "venue": "AI 工具条目（非文献）",
                "doi": "",
                "url": "",
                "lang": "zh",
                "source": "ai_statement",
                "verified": True,
                "retracted": False,
                "category": "ai_tool",
                "tool_name": tool_name,
                "version": version,
                "developer": developer,
                "bibitem": f"\\bibitem{{{cite_key}}} {tool_name}，{version}，{developer}，{today_iso}。",
            }
        next_ledger = {**current_ledger, "entries": [*current_ledger["entries"], row]}
        publish_verified_append(ws, next_ledger)
        current_ledger = next_ledger
        existing_keys.add(cite_key)
        added_keys.append(cite_key)
    return added_keys
