"""Per-unit handoffs. U2 modeling evidence must reach the solver in full."""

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
MAX_U2_DIGEST_BYTES = 32 * 1024


def _encode(payload: dict[str, Any], *, compact: bool = False) -> bytes:
    options = {"separators": (",", ":")} if compact else {"indent": 2}
    return (json.dumps(payload, ensure_ascii=False, **options) + "\n").encode("utf-8")


def serialize_u2_digest(digest: dict[str, Any]) -> str:
    """Apply one inclusive UTF-8 limit to both storage and the U3 prompt."""
    if digest.get("truncated"):
        raise ValueError("U2 建模摘要不完整，请恢复完整原文后再继续。")
    text = json.dumps(digest, ensure_ascii=False, separators=(",", ":"))
    size = len(text.encode("utf-8"))
    if size > MAX_U2_DIGEST_BYTES:
        raise ValueError(f"U2 建模摘要为 {size} 字节，超过 {MAX_U2_DIGEST_BYTES} 字节上限。"
                         "已停止交接，原文件未改动，未删减任何内容。")
    return text


def _restore_u2(ws: WorkspacePaths, data: dict[str, Any]) -> dict[str, Any]:
    """Hydrate old shortened handoffs in memory without changing checkpoint bytes."""
    checksum = data.get("full_digest_sha256")
    if not isinstance(checksum, str) or not re.fullmatch("[0-9a-f]{64}", checksum):
        raise ValueError("缺少 U2 原文校验值。")
    name = f"reports/digest_sources/U2-{checksum}.json"
    if data.get("full_digest") != name:
        raise ValueError("U2 原文路径与校验值不符。")
    path = ws.ensure_within_dir(name, ws.work_dir)
    original = path.read_bytes()
    if hashlib.sha256(original).hexdigest() != checksum:
        raise ValueError("U2 原文校验失败。")
    restored = json.loads(original.decode("utf-8-sig"))
    if not isinstance(restored, dict) or not restored or restored.get("truncated"):
        raise ValueError("U2 原文不完整。")
    # Only the workflow status may have changed when a manual confirmation was accepted.
    if "status" in data:
        restored["status"] = data["status"]
    return restored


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
    """Build a full U2 handoff or a compact summary for another unit."""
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

    if payload["unit"] == "U2":
        serialize_u2_digest(payload)
        return payload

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
    """Validate the entire payload before touching any existing file."""
    target = ws.unit_digest_json(unit)
    if unit == "U2":
        compact = serialize_u2_digest(digest).encode("utf-8")
        if reviewed is not None:
            if target.read_bytes() != reviewed:
                raise ValueError("评审完成后 U2 摘要发生变化，需重新核验。")
            if len(reviewed) <= MAX_U2_DIGEST_BYTES and json.loads(reviewed.decode("utf-8-sig")) == digest:
                return target
        raw = _encode(digest)
        if len(raw) > MAX_U2_DIGEST_BYTES:
            raw = compact  # Only insignificant JSON whitespace may be removed.
    else:
        raw = _encode(digest)
        if len(raw) > MAX_DIGEST_BYTES:
            raw = _encode(digest, compact=True)
        if len(raw) > MAX_DIGEST_BYTES:
            raise ValueError(f"Digest for {unit} exceeds {MAX_DIGEST_BYTES} bytes.")
    return atomic_write_bytes(target, raw)


def load_unit_digest(ws: WorkspacePaths, unit: str, *, strict: bool = False) -> dict[str, Any] | None:
    """Allow previews to omit unreadable data, but never hand an excerpt to the solver."""
    target = ws.unit_digest_json(unit)
    if not target.is_file():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("摘要应为 JSON 对象。")
        if unit == "U2" and data.get("truncated"):
            return _restore_u2(ws, data)
        return data
    except (OSError, ValueError) as exc:
        if strict:
            raise ValueError(f"{unit} 交接摘要无法完整读取，请恢复原文后再继续。{exc}") from exc
        return None
