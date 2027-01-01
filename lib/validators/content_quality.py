"""Task-to-model contract anchor validation (independent of any competition)."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from lib.publication.task_documents import TASK_CONTRACT_PATH, parse_task_document

# Fold whitespace / full-width punctuation / curly quotes / Unicode NFC when checking quotes.
_FOLD = str.maketrans({
    "，": ",", "。": ".", "：": ":", "；": ";", "（": "(", "）": ")",
    "【": "[", "】": "]", "“": '"', "”": '"', "‘": "'", "’": "'",
    "　": " ", "、": ",", "－": "-", "—": "-", "％": "%", "～": "~",
})


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(_FOLD)
    return re.sub(r"\s+", " ", text).strip()


def _read_text(path: Path | str) -> str:
    """Decode text with UTF-8 -> GBK/cp936 -> replacement fallback for Windows attachments."""
    raw = Path(path).read_bytes()
    for encoding in ("utf-8-sig", "gbk", "cp936"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _evidence(root: Path | str, anchors: list, *, texts: dict | None = None) -> None:
    if not isinstance(anchors, list) or not anchors:
        raise ValueError("Check needs source anchors")
    root = Path(root).resolve()
    for anchor in anchors:
        name, quote = anchor["file"], anchor["quote"]
        if not isinstance(name, str) or not isinstance(quote, str) or not quote.strip():
            raise ValueError("Invalid evidence anchor")
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Evidence file missing/outside project")
        normalized = texts.get(path) if texts is not None else None
        if normalized is None:
            if path.suffix.lower() == ".pdf":
                import pymupdf
                with pymupdf.open(path) as document:
                    text = "\n".join(page.get_text() for page in document)
            elif path.suffix.lower() in {".md", ".txt", ".tex", ".py", ".json", ".csv"}:
                text = _read_text(path)
            else:
                raise ValueError("Use a text source anchor, not binary evidence")
            normalized = _norm(text)
            if texts is not None:
                texts[path] = normalized
        if _norm(quote) not in normalized:
            raise ValueError(
                f"Evidence quote does not match source: {name}"
                "（已按 NFC/空白折叠/全角标点比对，仍不匹配；多为改写而非原文）"
            )


def task_contract_issues(root: Path | str) -> list[str]:
    """Check declared task-to-model semantics in reports/TASK_CONTRACT.json."""
    root = Path(root).resolve()
    path = root / TASK_CONTRACT_PATH
    try:
        spec = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError) as exc:
        return [
            f"题意契约缺失或不可读: reports/TASK_CONTRACT.json（{exc}）。"
            "请先生成该契约并随建模报告同步更新。"
        ]
    if not isinstance(spec, dict) or spec.get("schema_version") != 1:
        return ["题意契约结构错误: schema_version 必须为 1"]
    if not isinstance(spec.get("requirements"), list) or not spec["requirements"]:
        return ["题意契约结构错误: requirements 必须是非空列表"]
    ids: set[str] = set()
    issues: list[str] = []
    texts: dict = {}
    fields = {"quantifier", "scope", "unit", "time_reference"}
    try:
        for requirement in spec["requirements"]:
            if not isinstance(requirement, dict):
                issues.append("题意契约结构错误: requirement 必须是对象")
                continue
            key = requirement.get("id")
            if not isinstance(key, str) or not key.strip() or key in ids:
                issues.append(f"题意契约结构错误: 无效或重复的 requirement id={key!r}")
                continue
            ids.add(key)
            source = requirement.get("source")
            if not isinstance(source, dict) or not isinstance(source.get("file"), str):
                issues.append(f"{key}: source.file 缺失")
                continue
            raw_dir = root.parent / "产物" / "原始数据"
            try:
                name = Path(source["file"])
                base = root.parent if name.parts[:2] == ("产物", "原始数据") else root
                source_path = (base / name).resolve()
            except (OSError, ValueError):
                issues.append(f"{key}: source.file 路径非法")
                continue
            if not source_path.is_relative_to(raw_dir) or name.is_absolute():
                issues.append(f"{key}: 题面锚点必须使用产物/原始数据/下的相对路径")
                continue
            try:
                _evidence(raw_dir, [dict(source, file=source_path.relative_to(raw_dir).as_posix())], texts=texts)
                _evidence(root, [requirement.get("model_anchor") or {}], texts=texts)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                issues.append(f"{key}: {exc}")
                continue
            try:
                parse_task_document(requirement)
            except ValueError as exc:
                issues.append(f"{key}: {exc}")
            given, model = requirement.get("source_semantics"), requirement.get("model_semantics")
            if (
                not isinstance(given, dict)
                or not isinstance(model, dict)
                or set(given) != fields
                or set(model) != fields
            ):
                issues.append(
                    f"{key}: source_semantics/model_semantics 必须含 "
                    "quantifier/scope/unit/time_reference 四字段"
                )
                continue
            empty = [
                f"{kind}.{f}"
                for kind, block in (("source_semantics", given), ("model_semantics", model))
                for f in sorted(fields)
                if not isinstance(block[f], str) or not block[f].strip()
            ]
            if empty:
                issues.append(
                    f"{key}: 语义字段为空或非字符串 -> {', '.join(empty)}"
                    "（无对应概念时写 not_applicable）"
                )
                continue
            if given != model:
                issues.append(
                    f"{key}: 题面与模型的量词/范围/单位/时间基准不一致"
                    f"（source={given} model={model}）"
                )
            if requirement.get("status") != "mapped":
                issues.append(f"{key}: 题面要求尚未映射到模型（status={requirement.get('status')!r}）")
    except (KeyError, TypeError, AttributeError, ValueError, OSError) as exc:
        issues.append(f"题意契约结构错误: {exc}")
    return issues
