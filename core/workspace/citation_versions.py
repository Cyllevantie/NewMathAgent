"""Track verified U5 citation appends without changing the earlier stages' reviewed inputs."""
from __future__ import annotations

import hashlib
import json

from core.workspace.locks import workspace_lock_for
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_bytes, atomic_write_json

_MAX_CHAIN_LEN = 256


def _receipt(ws: WorkspacePaths):
    return ws.meta_dir / "u5_citation_append.json"


def _load_receipt(ws: WorkspacePaths) -> dict | None:
    try:
        record = json.loads(_receipt(ws).read_text(encoding="utf-8"))
        return record if isinstance(record, dict) else None
    except (OSError, ValueError, TypeError):
        return None


def _receipt_chain(record: dict) -> list[str]:
    raw_chain = record.get("chain")
    if isinstance(raw_chain, list):
        chain = [str(item) for item in raw_chain if isinstance(item, str)]
        if chain:
            return chain
    # Backward compatibility with legacy receipts lacking `chain`.
    out: list[str] = []
    for key in ("original", "current"):
        val = record.get(key)
        if isinstance(val, str) and (val or key == "original") and val not in out:
            out.append(val)
    return out


def intake_digest(ws: WorkspacePaths, current: bytes) -> bytes | None:
    """Use the exact original hash only when the current file matches a recorded verified extension."""
    record = _load_receipt(ws)
    if record is None:
        return current
    try:
        if record.get("current") == current.hex():
            original = bytes.fromhex(str(record["original"]))
            if len(original) in (0, 32):
                return original or None
    except (ValueError, KeyError, TypeError):
        pass
    return current


def is_verified_append(ws: WorkspacePaths, snapshot_sha: str, current: bytes | str) -> bool:
    """True when current ledger matches the latest receipt and extends a verified chain ancestor."""
    record = _load_receipt(ws)
    if record is None:
        return False
    current_sha = hashlib.sha256(current).hexdigest() if isinstance(current, (bytes, bytearray)) else str(current)
    if record.get("current") != current_sha:
        return False
    if record.get("original") == snapshot_sha:
        return True
    chain = _receipt_chain(record)
    return snapshot_sha in chain


def publish_verified_append(ws: WorkspacePaths, ledger: dict) -> None:
    """Record only an append from the verification tool. Never bless replacements or manual edits."""
    with workspace_lock_for(ws.root):
        path = ws.literature_ledger_json
        added = ledger["entries"][-1]
        if added.get("verified") is not True or added.get("retracted") is not False:
            raise ValueError("Only verified additions can extend the intake bibliography.")
        original: bytes | None = None
        prev_sha = ""
        prev_record = _load_receipt(ws)
        if path.is_file():
            previous = path.read_bytes()
            before = json.loads(previous.decode("utf-8-sig"))
            if before != {**ledger, "entries": ledger["entries"][:-1]}:
                raise ValueError("Literature ledger changed during registration. Reload before adding a reference.")
            prev_digest = hashlib.sha256(previous).digest()
            prev_sha = prev_digest.hex()
            original = intake_digest(ws, prev_digest)
        elif len(ledger["entries"]) > 1:
            raise ValueError("Literature ledger disappeared during registration.")

        original_hex = original.hex() if original else ""
        if prev_record is not None and prev_record.get("current") == prev_sha and prev_record.get("original") == original_hex:
            chain = list(_receipt_chain(prev_record))
        else:
            chain = [original_hex]
        if prev_sha and (not chain or chain[-1] != prev_sha) and prev_sha not in chain:
            chain.append(prev_sha)

        raw = (json.dumps(ledger, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        new_sha = hashlib.sha256(raw).hexdigest()
        if new_sha not in chain:
            chain.append(new_sha)
        if len(chain) > _MAX_CHAIN_LEN:
            # Always keep original_hex at index 0 plus the most recent chain tail.
            chain = [chain[0], *chain[-(_MAX_CHAIN_LEN - 1):]]

        atomic_write_bytes(path, raw)
        # A lost receipt is conservative. On recovery the changed ledger invalidates upstream hashes.
        atomic_write_json(
            _receipt(ws),
            {
                "current": new_sha,
                "original": original_hex,
                "chain": chain,
            },
        )


def rollback_verified_append(ws: WorkspacePaths, restored_sha: str) -> None:
    """Keep the U5 citation append receipt consistent when UpstreamGuard restores LITERATURE_LEDGER.json."""
    with workspace_lock_for(ws.root):
        record = _load_receipt(ws)
        if record is None:
            return
        original_hex = str(record.get("original") or "")
        if not restored_sha or restored_sha == original_hex:
            _receipt(ws).unlink(missing_ok=True)
            return
        chain = _receipt_chain(record)
        if restored_sha in chain:
            idx = chain.index(restored_sha)
            trimmed = chain[: idx + 1]
            atomic_write_json(
                _receipt(ws),
                {
                    "current": restored_sha,
                    "original": original_hex,
                    "chain": trimmed,
                },
            )
            return
        _receipt(ws).unlink(missing_ok=True)


def accept_intake_version(ws: WorkspacePaths) -> None:
    """A freshly reviewed U1 now owns all entries in its current ledger."""
    with workspace_lock_for(ws.root):
        _receipt(ws).unlink(missing_ok=True)
