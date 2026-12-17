"""Compact <=6 KB per-unit digest builder and store for Layer 0 cold/warm reads."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from core.contracts.schemas import utc_now_iso
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_bytes

MAX_DIGEST_BYTES = 6 * 1024


def _encode(payload: dict[str, Any], *, compact: bool = False) -> bytes:
    options = {"separators": (",", ":")} if compact else {"indent": 2}
    return (json.dumps(payload, ensure_ascii=False, **options) + "\n").encode("utf-8")


def _u2_handoff(ws: WorkspacePaths, digest: dict[str, Any], reviewed: bytes | None) -> bytes:
    """Retain a lossless copy and fit complete, prioritized fields into the prompt budget."""
    original = reviewed if reviewed is not None else _encode(digest)
    checksum = hashlib.sha256(original).hexdigest()
    relative = f"reports/digest_sources/U2-{checksum}.json"
    full = ws.work_dir / relative
    # The current digest is replaced only after the original is safely archived.
    if not full.is_file() or full.read_bytes() != original:
        atomic_write_bytes(full, original)

    # Prefer removing the long narrative before any structured, reviewed content.
    base = {"schema_version": 1, "unit": "U2", "status": digest.get("status", "passed"),
            "updated_at": digest.get("updated_at"), "truncated": True,
            "full_digest": relative, "full_digest_sha256": checksum}
    priority = ("decisions_summary", "methods_by_question", "open_risks", "key_metrics", "artifact_paths")
    result = dict(base)
    for key in dict.fromkeys((*priority, *digest)):
        if key in base or key == "notes":
            continue
        if key in digest and len(_encode({**result, key: digest[key]}, compact=True)) <= MAX_DIGEST_BYTES:
            result[key] = digest[key]
    # Return the most recent complete sentences. Earlier iterations can explicitly
    # contradict later corrections, so retaining the start of the log is misleading.
    notes = digest.get("notes")
    if isinstance(notes, str):
        space = MAX_DIGEST_BYTES - len(_encode({**result, "notes": ""}, compact=True))
        sentences = re.split(r"(?<=[。！？\n])|(?<=\. )", notes)
        tail = []
        for sentence in reversed(sentences):
            space -= len(json.dumps(sentence, ensure_ascii=False).encode("utf-8")) - 2
            if space < 0:
                break
            tail.append(sentence)
        if tail:
            excerpt = "".join(reversed(tail)).lstrip()
            if len(tail) < len(sentences):
                rounds = list(re.finditer(r"第[一二三四五六七八九十\d]+轮(?:门审|复核|返修|修订)", excerpt))
                if rounds:
                    excerpt = excerpt[rounds[-1].start():]
            result["notes"] = excerpt
    return _encode(result, compact=True)


def _trim_value(value: Any, max_str: int, max_list: int) -> Any:
    if isinstance(value, str):
        return value if len(value) <= max_str else value[: max_str - 3] + "..."
    if isinstance(value, list):
        return [_trim_value(item, max_str, max_list) for item in value[:max_list]]
    if isinstance(value, dict):
        return {str(k): _trim_value(v, max_str, max_list) for k, v in list(value.items())[:max_list]}
    return value


def build_unit_digest(
    *,
    unit: str,
    status: str,
    methods_by_question: dict[str, str] | None = None,
    key_metrics: list[dict[str, Any]] | None = None,
    artifact_paths: list[str] | None = None,
    open_risks: list[str] | None = None,
    decisions_summary: dict[str, list[str]] | None = None,
    notes: str = "",
) -> dict[str, Any]:
    """Construct a structured U{k}_DIGEST.json dictionary guaranteed to fit within 6 KB UTF-8."""
    payload: dict[str, Any] = {
        "schema_version": 1,
        "unit": unit.upper(),
        "status": status,
        "updated_at": utc_now_iso(),
        "methods_by_question": dict(methods_by_question or {}),
        "key_metrics": list(key_metrics or []),
        "artifact_paths": list(artifact_paths or []),
        "open_risks": list(open_risks or []),
        "decisions_summary": dict(decisions_summary or {"accepted": [], "rejected": []}),
        "notes": str(notes or ""),
    }

    encoded = _encode(payload)
    if len(encoded) <= MAX_DIGEST_BYTES:
        return payload

    # Progressively tighten string and list caps until strictly <= 6 KB.
    for max_str, max_list in ((200, 16), (120, 10), (80, 6), (48, 4)):
        shrunk = {
            "schema_version": 1,
            "unit": unit.upper(),
            "status": status,
            "updated_at": payload["updated_at"],
            "methods_by_question": _trim_value(payload["methods_by_question"], max_str, max_list),
            "key_metrics": _trim_value(payload["key_metrics"], max_str, max_list),
            "artifact_paths": _trim_value(payload["artifact_paths"], max_str, max_list),
            "open_risks": _trim_value(payload["open_risks"], max_str, max_list),
            "decisions_summary": _trim_value(payload["decisions_summary"], max_str, max_list),
            "notes": _trim_value(payload["notes"], max_str, max_list),
            "truncated": True,
        }
        if len(_encode(shrunk)) <= MAX_DIGEST_BYTES:
            return shrunk

    return {
        "schema_version": 1,
        "unit": unit.upper(),
        "status": status,
        "updated_at": payload["updated_at"],
        "artifact_paths": [str(p)[:80] for p in (artifact_paths or [])[:6]],
        "truncated": True,
    }


def save_unit_digest(ws: WorkspacePaths, unit: str, digest: dict[str, Any], *, reviewed: bytes | None = None) -> Path:
    """Atomically write work/reports/U{k}_DIGEST.json after verifying the 6 KB size ceiling."""
    raw = _encode(digest)
    if len(raw) > MAX_DIGEST_BYTES:
        raw = _encode(digest, compact=True)
    if len(raw) > MAX_DIGEST_BYTES and unit == "U2":
        raw = _u2_handoff(ws, digest, reviewed)
    if len(raw) > MAX_DIGEST_BYTES:
        raise ValueError(f"Digest for {unit} exceeds {MAX_DIGEST_BYTES} bytes.")
    target = ws.unit_digest_json(unit)
    return atomic_write_bytes(target, raw)


def load_unit_digest(ws: WorkspacePaths, unit: str) -> dict[str, Any] | None:
    """Load work/reports/U{k}_DIGEST.json if present."""
    target = ws.unit_digest_json(unit)
    if not target.is_file():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None
