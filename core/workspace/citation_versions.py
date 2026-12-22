"""Track verified U5 citation appends without changing the earlier stages' reviewed inputs."""
from __future__ import annotations

import hashlib
import json

from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_bytes, atomic_write_json


def _receipt(ws: WorkspacePaths):
    return ws.meta_dir / "u5_citation_append.json"


def intake_digest(ws: WorkspacePaths, current: bytes) -> bytes | None:
    """Use the exact original hash only when the current file matches a recorded verified extension."""
    try:
        record = json.loads(_receipt(ws).read_text(encoding="utf-8"))
        if isinstance(record, dict) and record.get("current") == current.hex():
            original = bytes.fromhex(record["original"])
            if len(original) in (0, 32):
                return original or None
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return current


def is_verified_append(ws: WorkspacePaths, snapshot_sha: str, current: bytes) -> bool:
    """True when current ledger bytes are an append recorded from this exact snapshot."""
    try:
        record = json.loads(_receipt(ws).read_text(encoding="utf-8"))
        current_sha = hashlib.sha256(current).hexdigest()
        return (
            isinstance(record, dict)
            and record.get("current") == current_sha
            and record.get("original") == snapshot_sha
        )
    except (OSError, ValueError, TypeError):
        return False


def publish_verified_append(ws: WorkspacePaths, ledger: dict) -> None:
    """Record only an append from the verification tool. Never bless replacements or manual edits."""
    path = ws.literature_ledger_json
    added = ledger["entries"][-1]
    if added.get("verified") is not True or added.get("retracted") is not False:
        raise ValueError("Only verified additions can extend the intake bibliography.")
    original = None
    if path.is_file():
        previous = path.read_bytes()
        before = json.loads(previous.decode("utf-8-sig"))
        if before != {**ledger, "entries": ledger["entries"][:-1]}:
            raise ValueError("Literature ledger changed during registration. Reload before adding a reference.")
        original = intake_digest(ws, hashlib.sha256(previous).digest())
    elif len(ledger["entries"]) > 1:
        raise ValueError("Literature ledger disappeared during registration.")
    raw = (json.dumps(ledger, ensure_ascii=False, indent=2) + "\n").encode("utf8")
    atomic_write_bytes(path, raw)
    # A lost receipt is conservative. On recovery the changed ledger invalidates upstream hashes.
    atomic_write_json(_receipt(ws), {"current": hashlib.sha256(raw).hexdigest(),
                                     "original": original.hex() if original else ""})


def accept_intake_version(ws: WorkspacePaths) -> None:
    """A freshly reviewed U1 now owns all entries in its current ledger."""
    _receipt(ws).unlink(missing_ok=True)
