"""Ground-truth AI model usage facts from workspace telemetry and declaration cross-checks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Ordered (substring patterns, tool_name, developer_zh) rules matched on model_id lowercase.
_VENDOR_RULES: tuple[tuple[tuple[str, ...], str, str], ...] = (
    (("longcat",), "LongCat", "美团（Meituan）"),
    (("deepseek",), "DeepSeek", "深度求索（DeepSeek）"),
    (("sensenova", "商汤"), "SenseNova（商汤日日新）", "商汤科技（SenseTime）"),
    (("hy4", "hy3", "hunyuan", "混元"), "腾讯混元（Hunyuan）", "腾讯（Tencent）"),
    (("qwen", "qwq", "通义"), "通义千问（Qwen）", "阿里巴巴（Alibaba）"),
    (("glm", "chatglm", "智谱"), "智谱清言（GLM）", "智谱AI（Zhipu AI）"),
    (("kimi", "moonshot"), "Kimi", "月之暗面（Moonshot AI）"),
    (("doubao", "seed-"), "豆包（Doubao）", "字节跳动（ByteDance）"),
    (("claude",), "Claude", "Anthropic"),
    (("gemini",), "Gemini", "Google"),
    (("gpt", "openai"), "ChatGPT（GPT 系列）", "OpenAI"),
)

_AI_BIB_KEY_PREFIX = "ai_tool"
_AI_TOOL_KEYWORDS_RE = (
    r"deepseek|longcat|sensenova|chatgpt|openai|claude|gemini|qwen|通义|glm|智谱|"
    r"hunyuan|混元|kimi|doubao|豆包|AI\s*工具|大模型"
)


def is_ai_tool_bibitem(line: str) -> bool:
    """True when a bibliography line is an AI tool declaration rather than academic literature."""
    import re
    text = str(line or "")
    m = re.search(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", text)
    if m:
        key = m.group(1).strip().lower()
        if key.startswith(_AI_BIB_KEY_PREFIX):
            return True
        if "tool" in key and re.search(_AI_TOOL_KEYWORDS_RE, text, re.I) and "[J]" not in text and "[M]" not in text:
            return True
    return bool(re.search(r"工具名称|AI\s*工具(?:条目|工具)|开发机构", text)) and "[J]" not in text and "[M]" not in text


def _basename(model_id: str) -> str:
    raw = str(model_id or "").strip()
    if "/" in raw:
        parts = [p for p in raw.split("/") if p]
        for p in reversed(parts):
            if p.lower() not in ("primary", "u1", "u2", "u3", "u4", "u5", "group", "default"):
                return p
        return parts[-1] if parts else raw
    return raw


def describe_model(model_id: str) -> dict[str, str]:
    """Map an executed model_id to a disclosure-ready tool name, version and real developer."""
    raw = str(model_id or "").strip()
    base = _basename(raw)
    low = raw.lower()
    for patterns, tool_name, developer in _VENDOR_RULES:
        if any(pat in low for pat in patterns):
            return {
                "model_id": raw,
                "tool_name": tool_name,
                "version": base,
                "developer": developer,
                "cite_key": f"{_AI_BIB_KEY_PREFIX}_{base.lower().replace('.', '_').replace('-', '_')[:40]}",
            }
    return {
        "model_id": raw,
        "tool_name": base or raw,
        "version": base,
        "developer": "",
        "cite_key": f"{_AI_BIB_KEY_PREFIX}_{(base or 'model').lower().replace('.', '_').replace('-', '_')[:40]}",
    }


def collect_actual_models(workspace_root: Path | str) -> list[dict[str, Any]]:
    """Aggregate distinct models actually called during main pipeline runs from steps.jsonl."""
    root = Path(workspace_root)
    counts: dict[str, int] = {}
    steps_file = root / ".workspace" / "telemetry" / "steps.jsonl"
    if steps_file.is_file():
        with steps_file.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"model' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                mid = str(rec.get("model_id") or rec.get("model") or "").strip()
                if not mid:
                    continue
                counts[mid] = counts.get(mid, 0) + 1
    total = sum(counts.values())
    out: list[dict[str, Any]] = []
    for mid, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        info = describe_model(mid)
        info["steps"] = n
        info["share"] = round(n / total, 4) if total else 0.0
        out.append(info)
    return out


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


def _tool_mentions(tool: dict[str, Any], model_info: dict[str, Any]) -> bool:
    blob = f"{tool.get('name', '')} {tool.get('version', '')}".lower()
    vbase = model_info["version"].lower()
    tname = model_info["tool_name"].lower()
    if vbase and vbase in blob:
        return True
    # Brand-level match (e.g. tool says LongCat 2.6 while telemetry says LongCat-2.6-Flash-Preview)
    brand = tname.split("（")[0].strip().lower()
    if len(brand) >= 4 and brand in blob:
        return True
    return False


def ai_usage_declaration_advisories(root: Path | str) -> list[str]:
    """Return advisory strings when AI_TOOL_USAGE.json disagrees with real telemetry usage."""
    root = Path(root)
    usage_path = root / "reports" / "AI_TOOL_USAGE.json"
    if not usage_path.is_file():
        return []
    try:
        data = json.loads(usage_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    tools = data.get("tools") if isinstance(data, dict) else None
    if not isinstance(tools, list) or not tools:
        return []
    advisories: list[str] = []
    for t in tools:
        if not isinstance(t, dict):
            continue
        dev = str(t.get("developer") or "").strip().lower()
        name = str(t.get("name") or "").strip().lower()
        if dev in ("zcode", "z code") or name == "zcode":
            advisories.append(
                "AI_TOOL_USAGE.json 把宿主客户端 ZCode 写成了开发机构或工具名；"
                "开发机构应填底层模型厂商（如 美团/深度求索/商汤科技），型号填具体模型版本（见 config/AI_USAGE_FACTS.json）。"
            )
            break
    ws_root = root.parent
    actual = collect_actual_models(ws_root)
    # Only flag models with material usage (>=10% of steps) missing from declaration.
    missing = [m for m in actual if m["share"] >= 0.10 and not any(
        isinstance(t, dict) and _tool_mentions(t, m) for t in tools
    )]
    if missing:
        desc = "、".join(f"{m['tool_name']}（{m['version']}，{m['steps']} 步，占 {m['share']:.0%}）" for m in missing[:4])
        advisories.append(
            f"AI_TOOL_USAGE.json 未体现 telemetry 记录的主要实际模型：{desc}。请对照 config/AI_USAGE_FACTS.json 如实补充声明，避免漏报。"
        )
    return advisories
