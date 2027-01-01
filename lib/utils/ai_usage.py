"""Pure AI tool bibliography and usage helpers (stdlib-only, lib layer)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


# Ordered (substring patterns, tool_name_zh, developer_zh, tool_name_en, developer_en) rules matched on model_id lowercase.
_VENDOR_RULES: tuple[tuple[tuple[str, ...], str, str, str, str], ...] = (
    (("longcat",), "LongCat", "美团（Meituan）", "LongCat", "Meituan"),
    (("deepseek",), "DeepSeek", "深度求索（DeepSeek）", "DeepSeek", "DeepSeek"),
    (("minimax", "abab"), "MiniMax", "稀宇科技（MiniMax）", "MiniMax", "MiniMax"),
    (("sensenova", "商汤"), "SenseNova（商汤日日新）", "商汤科技（SenseTime）", "SenseNova", "SenseTime"),
    (("hy4", "hy3", "hunyuan", "混元"), "腾讯混元（Hunyuan）", "腾讯（Tencent）", "Hunyuan", "Tencent"),
    (("qwen", "qwq", "tongyi", "通义"), "通义千问（Qwen）", "阿里巴巴（Alibaba）", "Qwen", "Alibaba Cloud"),
    (("glm", "chatglm", "zhipu", "智谱"), "智谱清言（GLM）", "智谱AI（Zhipu AI）", "GLM", "Zhipu AI"),
    (("kimi", "moonshot"), "Kimi", "月之暗面（Moonshot AI）", "Kimi", "Moonshot AI"),
    (("doubao", "seed-"), "豆包（Doubao）", "字节跳动（ByteDance）", "Doubao", "ByteDance"),
    (("step-", "stepfun", "阶跃"), "阶跃星辰（StepFun）", "阶跃星辰（StepFun）", "StepFun", "StepFun"),
    (("baichuan", "百川"), "百川大模型（Baichuan）", "百川智能（Baichuan）", "Baichuan", "Baichuan"),
    (("ernie", "文心"), "文心一言（ERNIE）", "百度（Baidu）", "ERNIE", "Baidu"),
    (("spark", "讯飞"), "讯飞星火（Spark）", "科大讯飞（iFLYTEK）", "Spark", "iFLYTEK"),
    (("mimo", "xiaomi"), "MiMo", "小米（Xiaomi）", "MiMo", "Xiaomi"),
    (("mistral", "mixtral", "codestral"), "Mistral", "Mistral AI", "Mistral", "Mistral AI"),
    (("grok", "xai"), "Grok", "xAI", "Grok", "xAI"),
    (("claude", "anthropic"), "Claude", "Anthropic", "Claude", "Anthropic"),
    (("gemini", "gemma"), "Gemini", "Google", "Gemini", "Google"),
    (("llama", "codellama"), "Llama", "Meta", "Llama", "Meta"),
    (("copilot",), "GitHub Copilot", "GitHub", "GitHub Copilot", "GitHub"),
    (("gpt", "chatgpt", "openai"), "ChatGPT（GPT 系列）", "OpenAI", "ChatGPT", "OpenAI"),
)

_OPENAI_O_SERIES_RE = re.compile(r"(?:^|[^a-z0-9])o[134](?:-(?:mini|preview|pro|high|low)|$|[^a-z0-9])", re.I)

# Fallback Chinese-to-English mappings for arbitrary caller-supplied developer/tool strings on EN runs.
_ZH_TO_EN_VENDOR_HINTS: tuple[tuple[str, str], ...] = (
    ("深度求索", "DeepSeek"),
    ("智谱清言", "GLM"),
    ("智谱", "Zhipu AI"),
    ("月之暗面", "Moonshot AI"),
    ("阿里云", "Alibaba Cloud"),
    ("阿里巴巴", "Alibaba Cloud"),
    ("通义千问", "Qwen"),
    ("通义", "Alibaba Cloud"),
    ("字节跳动", "ByteDance"),
    ("豆包", "Doubao"),
    ("文心一言", "ERNIE"),
    ("百度", "Baidu"),
    ("腾讯混元", "Hunyuan"),
    ("腾讯", "Tencent"),
    ("稀宇", "MiniMax"),
    ("美团", "Meituan"),
    ("商汤日日新", "SenseNova"),
    ("商汤", "SenseTime"),
    ("阶跃星辰", "StepFun"),
    ("百川", "Baichuan"),
    ("讯飞星火", "Spark"),
    ("科大讯飞", "iFLYTEK"),
    ("讯飞", "iFLYTEK"),
    ("小米", "Xiaomi"),
)
_CJK_OR_FULLWIDTH_RE = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]+")
_PAREN_ASCII_RE = re.compile(r"[（(]([A-Za-z0-9][A-Za-z0-9 ._+/\-]*)[）)]")


def to_english_vendor_label(text: str, fallback: str = "") -> str:
    """Convert any Chinese/mixed developer or tool name to a clean ASCII English label."""
    raw = str(text or "").strip()
    if not raw:
        return fallback
    if not _CJK_OR_FULLWIDTH_RE.search(raw):
        return raw
    # Prefer exact Chinese vendor/tool mapping first so '通义千问（Qwen）' -> 'Qwen', '阿里巴巴（Alibaba）' -> 'Alibaba Cloud'.
    for zh_key, en_val in _ZH_TO_EN_VENDOR_HINTS:
        if zh_key in raw:
            return en_val
    # Otherwise extract an ASCII parenthetical name such as '某厂商（Acme AI）' -> 'Acme AI'.
    paren = _PAREN_ASCII_RE.search(raw)
    if paren:
        return paren.group(1).strip()
    # Strip any remaining CJK / full-width punctuation so zero CJK leaks onto EN papers.
    cleaned = _CJK_OR_FULLWIDTH_RE.sub(" ", raw)
    cleaned = re.sub(r"[()\[\]（）]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,.;:-")
    return cleaned or fallback

_AI_BIB_KEY_PREFIX = "ai_tool"
_AI_TOOL_KEYWORDS_RE = re.compile(
    r"deepseek|深度求索|longcat|minimax|abab|稀宇|sensenova|商汤|"
    r"chatgpt|openai|\bgpt(?:[- ]?\d|\b)|\bo[134](?:-(?:mini|preview|pro))?\b|"
    r"anthropic|claude|google\s+deepmind|gemini|gemma|"
    r"qwen|qwq|tongyi|通义|glm|chatglm|zhipu|智谱|"
    r"hunyuan|混元|kimi|moonshot|月之暗面|doubao|豆包|"
    r"mistral|mixtral|codestral|grok|\bxai\b|llama|codellama|copilot|"
    r"baichuan|百川|stepfun|阶跃|ernie|文心|spark|讯飞|mimo|AI\s*工具|大模型",
    re.I,
)
_AI_BIB_KEY_BRAND_RE = re.compile(
    r"(?:^|[_-])(?:ai|llm|aitool|openai|chatgpt|gpt|o[134]|anthropic|claude|gemini|"
    r"deepseek|qwen|tongyi|kimi|moonshot|glm|chatglm|zhipu|doubao|minimax|grok|xai|"
    r"mistral|llama|copilot|longcat|hunyuan|sensenova|stepfun|baichuan|ernie|spark)(?:$|[\d_-])",
    re.I,
)
_AI_DECLARATION_LABEL_RE = re.compile(
    r"工具名称|AI\s*工具(?:条目|工具|声明)|开发机构|生成式\s*AI\s*工具|大语言模型工具|"
    r"\bAI\s+Tool(?:\s+Entry)?\b|\bNon-literature\b|\bLarge\s+Language\s+Model\b|"
    r"\bGenerative\s+AI(?:\s+(?:Tool|Model|Assistant))?\b|\bAI\s+(?:Coding\s+)?Assistant\b",
    re.I,
)
_AI_STRICT_DECLARATION_RE = re.compile(
    r"工具名称|AI\s*工具条目|AI\s+Tool\s+Entry|非文献|non-literature",
    re.I,
)
_AI_VENDOR_LEAD_RE = re.compile(
    r"^\s*(?:OpenAI|Anthropic|Google(?:\s+DeepMind)?|DeepSeek|深度求索|Alibaba(?:\s+Cloud)?|阿里巴巴|"
    r"Moonshot(?:\s+AI)?|月之暗面|Zhipu(?:\s+AI)?|智谱|ByteDance|字节跳动|MiniMax|稀宇科技|"
    r"xAI|Mistral(?:\s+AI)?|Meta(?:\s+AI)?|GitHub|Meituan|美团|Tencent|腾讯|SenseTime|商汤科技|"
    r"Baidu|百度|iFLYTEK|科大讯飞|StepFun|阶跃星辰|Baichuan|百川智能|Xiaomi|小米|"
    r"ChatGPT|Claude|Gemini|Qwen|Kimi|GLM|Doubao|Grok|Llama|GitHub\s+Copilot|LongCat)\b",
    re.I,
)
_ACADEMIC_PAPER_RE = re.compile(
    r"\[(?:J|M|C|D|S|R)(?:/[A-Z]+)?\]|"
    r"\b(?:doi\s*:|10\.\d{4,9}/|arXiv\s*:|Journal|Transactions|Proceedings|Conference|"
    r"IEEE|ACM|Springer|Elsevier|Nature|Science|NeurIPS|ICML|ICLR|AAAI|CVPR|vol\.|pp\.)",
    re.I,
)


def is_ai_tool_bibitem(line: str) -> bool:
    """True when a bibliography line is an AI tool declaration rather than academic literature."""
    text = str(line or "")
    m = re.search(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", text)
    key = m.group(1).strip().lower() if m else ""
    body = text[m.end():] if m else text
    if key and (key.startswith(_AI_BIB_KEY_PREFIX) or key.startswith("aitool")):
        return True
    if _AI_STRICT_DECLARATION_RE.search(body):
        return True
    if _ACADEMIC_PAPER_RE.search(body):
        return False
    if key and ("tool" in key or _AI_BIB_KEY_BRAND_RE.search(key)) and _AI_TOOL_KEYWORDS_RE.search(text):
        return True
    if _AI_DECLARATION_LABEL_RE.search(body):
        return True
    if _AI_VENDOR_LEAD_RE.search(body) and _AI_TOOL_KEYWORDS_RE.search(body):
        return True
    return False



def _basename(model_id: str) -> str:
    raw = str(model_id or "").strip()
    if "/" in raw:
        parts = [p for p in raw.split("/") if p]
        for p in reversed(parts):
            if p.lower() not in ("primary", "u1", "u2", "u3", "u4", "u5", "group", "default"):
                return p
        return parts[-1] if parts else raw
    return raw


def describe_model(model_id: str, *, lang: str = "zh") -> dict[str, str]:
    """Map an executed model_id to a disclosure-ready tool name, version and real developer."""
    raw = str(model_id or "").strip()
    base = _basename(raw)
    low = raw.lower()
    is_en = str(lang or "zh").strip().lower().startswith("en")
    for patterns, tool_zh, dev_zh, tool_en, dev_en in _VENDOR_RULES:
        if any(pat in low for pat in patterns):
            return {
                "model_id": raw,
                "tool_name": tool_en if is_en else tool_zh,
                "version": base,
                "developer": dev_en if is_en else dev_zh,
                "cite_key": f"{_AI_BIB_KEY_PREFIX}_{base.lower().replace('.', '_').replace('-', '_')[:40]}",
            }
    if _OPENAI_O_SERIES_RE.search(base) or _OPENAI_O_SERIES_RE.search(raw):
        return {
            "model_id": raw,
            "tool_name": "ChatGPT" if is_en else "ChatGPT（OpenAI 推理系列）",
            "version": base,
            "developer": "OpenAI",
            "cite_key": f"{_AI_BIB_KEY_PREFIX}_{base.lower().replace('.', '_').replace('-', '_')[:40]}",
        }
    fallback_tool = to_english_vendor_label(base or raw, fallback="AI Model") if is_en else (base or raw)
    return {
        "model_id": raw,
        "tool_name": fallback_tool,
        "version": base,
        "developer": "",
        "cite_key": f"{_AI_BIB_KEY_PREFIX}_{(base or 'model').lower().replace('.', '_').replace('-', '_')[:40]}",
    }



def collect_actual_models(workspace_root: Path | str, *, lang: str = "zh") -> list[dict[str, Any]]:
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
        info = describe_model(mid, lang=lang)
        info["steps"] = n
        info["share"] = round(n / total, 4) if total else 0.0
        out.append(info)
    return out




_FAMILY_ALIAS_GROUPS: tuple[tuple[str, ...], ...] = (
    ("openai", "chatgpt", "gpt", "o1", "o3", "o4"),
    ("anthropic", "claude"),
    ("gemini", "gemma"),
    ("deepseek", "深度求索"),
    ("qwen", "qwq", "tongyi", "通义", "通义千问"),
    ("kimi", "moonshot", "月之暗面"),
    ("glm", "chatglm", "zhipu", "智谱", "智谱清言"),
    ("doubao", "豆包", "seed-"),
    ("minimax", "abab", "稀宇"),
    ("grok", "xai"),
    ("mistral", "mixtral", "codestral"),
    ("llama", "codellama"),
    ("copilot",),
    ("longcat",),
    ("hunyuan", "混元", "hy3", "hy4"),
    ("sensenova", "商汤", "日日新"),
    ("stepfun", "step-", "阶跃"),
    ("baichuan", "百川"),
    ("ernie", "文心"),
    ("spark", "讯飞", "星火"),
    ("mimo",),
)


def _alias_in_blob(alias: str, blob: str) -> bool:
    tok = alias.strip().lower()
    if not tok:
        return False
    if tok.isascii() and len(tok) <= 3:
        return bool(re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", blob))
    return tok in blob


def _tool_mentions(tool: dict[str, Any], model_info: dict[str, Any]) -> bool:
    blob = f"{tool.get('name', '')} {tool.get('version', '')} {tool.get('model_id', '')}".lower()
    blob_with_dev = f"{blob} {tool.get('developer', '')}".lower()
    compact_blob = re.sub(r"[\s_\-./]+", "", blob)
    vbase = str(model_info.get("version") or "").lower()
    compact_vbase = re.sub(r"[\s_\-./]+", "", vbase)
    if vbase and (vbase in blob or (len(compact_vbase) >= 3 and compact_vbase in compact_blob)):
        return True
    tname = str(model_info.get("tool_name") or "").lower()
    mid = str(model_info.get("model_id") or "").lower()
    model_sig = f"{tname} {vbase} {mid}"
    # Check both main tool name and parenthetical aliases (e.g. '通义千问（Qwen）' -> '通义千问' and 'qwen').
    for raw_part in re.split(r"[（()）]", tname):
        part = raw_part.strip()
        if (part.isascii() and len(part) >= 3) or (not part.isascii() and len(part) >= 2):
            if _alias_in_blob(part, blob):
                return True
    # Check canonical multi-vendor alias families (OpenAI/GPT/o1/o3/o4, Claude, Gemini, Qwen, GLM, Kimi, etc.).
    for group in _FAMILY_ALIAS_GROUPS:
        if any(_alias_in_blob(alias, model_sig) for alias in group):
            if any(_alias_in_blob(alias, blob_with_dev) for alias in group):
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
