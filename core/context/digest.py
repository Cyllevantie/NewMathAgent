"""Compact <=6 KB per-unit digest builder and store for Layer 0 cold/warm reads."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.contracts.schemas import utc_now_iso
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_bytes

MAX_DIGEST_BYTES = 6 * 1024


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

    encoded = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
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
        if len(json.dumps(shrunk, ensure_ascii=False, indent=2).encode("utf-8")) <= MAX_DIGEST_BYTES:
            return shrunk

    return {
        "schema_version": 1,
        "unit": unit.upper(),
        "status": status,
        "updated_at": payload["updated_at"],
        "artifact_paths": [str(p)[:80] for p in (artifact_paths or [])[:6]],
        "truncated": True,
    }


def save_unit_digest(ws: WorkspacePaths, unit: str, digest: dict[str, Any]) -> Path:
    """Atomically write work/reports/U{k}_DIGEST.json after verifying the 6 KB size ceiling."""
    raw = (json.dumps(digest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(raw) > MAX_DIGEST_BYTES and unit == "U2":
        # Prefer compact serialization over cutting audited methods and rejected alternatives.
        raw = (json.dumps(digest, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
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
