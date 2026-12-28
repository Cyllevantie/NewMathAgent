"""Ground-truth AI model usage facts (re-exports pure helpers from lib.utils.ai_usage)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lib.utils.ai_usage import (  # noqa: F401
    ai_usage_declaration_advisories,
    collect_actual_models,
    describe_model,
    is_ai_tool_bibitem,
)

def write_usage_facts(ws_root: Path | str, work_dir: Path | str | None = None) -> Path:
    """Write read-only ground-truth model usage facts to work/config/AI_USAGE_FACTS.json for U5."""
    root = Path(ws_root)
    work = Path(work_dir) if work_dir else root / "work"
    models = collect_actual_models(root)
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
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target
