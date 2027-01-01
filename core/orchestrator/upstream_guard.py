"""Out-of-process byte snapshot guard that protects locked upstream artifacts and 产物/原始数据/."""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from core.workspace.paths import WorkspacePaths
from lib.utils.safe_walk import walk_files
from lib.validators.derivation_evidence import derivation_hashes


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass
class GuardSnapshot:
    """Captured exact bytes and SHA256 hashes of protected files before a unit turn executes."""

    unit: str
    protected_files: dict[str, tuple[str, bytes]] = field(default_factory=dict)
    fragments: dict[str, dict[str, str]] = field(default_factory=dict)
    raw_data_files: dict[str, tuple[str, bytes]] = field(default_factory=dict)
    protected_absent: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class GuardReport:
    """Result of verifying protected files after a unit turn, with automatic byte restoration."""

    ok: bool
    restored: list[str] = field(default_factory=list)
    removed_extra_raw: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)


class UpstreamGuard:
    """Snapshots locked upstream files and 产物/原始数据/ and restores tampered bytes out-of-process."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws

    def prepare_unit(
        self,
        unit: str,
        *,
        protected_work_paths: Iterable[str] = (),
    ) -> GuardSnapshot:
        """Capture exact bytes for all protected work/ files and everything under 产物/原始数据/."""
        snap = GuardSnapshot(unit=unit)

        paths = {str(p).strip().removeprefix("work/") for p in protected_work_paths if str(p).strip()}
        for rel in sorted(paths):
            no_frag = rel.split("#", 1)[0].strip()
            cleaned = no_frag[len("work/") :] if no_frag.startswith("work/") else no_frag
            if not cleaned:
                continue
            target = self.ws.ensure_within_work(cleaned)
            if target.is_file():
                if cleaned == "reports/DERIVATION_LEDGER.md" and cleaned not in paths:
                    scope = rel.partition("#")[2].lower()
                    blocks = {key: value for key, value in derivation_hashes(target).items()
                              if key.split(":")[1].lower() == scope}
                    if blocks:
                        snap.fragments.setdefault(cleaned, {}).update(blocks)
                raw = target.read_bytes()
                snap.protected_files[cleaned] = (_sha256_bytes(raw), raw)
            else:
                snap.protected_absent.add(cleaned)

        raw_root = self.ws.deliverable_raw_data_dir
        if raw_root.is_dir():
            for path, rel in walk_files(raw_root):
                raw = path.read_bytes()
                snap.raw_data_files[rel] = (_sha256_bytes(raw), raw)

        return snap

    def verify_and_restore(self, snapshot: GuardSnapshot, *, read_only: bool = False) -> GuardReport:
        """Detect any out-of-scope mutation or deletion and immediately restore original bytes."""
        restored: list[str] = []
        removed_extra: list[str] = []
        violations: list[str] = []

        for rel in sorted(snapshot.protected_absent):
            target = self.ws.ensure_within_work(rel)
            if target.exists():
                quarantine = self.ws.tmp_dir / f"guard-{uuid.uuid4().hex}"
                quarantine.parent.mkdir(parents=True, exist_ok=True)
                if target.is_dir():
                    import shutil

                    shutil.move(str(target), str(quarantine))
                else:
                    target.replace(quarantine)
                violations.append(f"Locked absent path was created and quarantined: work/{rel}")

        if read_only:
            for path, rel in walk_files(self.ws.work_dir):
                if rel not in snapshot.protected_files:
                    quarantine = self.ws.tmp_dir / f"review-{uuid.uuid4().hex}"
                    quarantine.parent.mkdir(parents=True, exist_ok=True)
                    path.replace(quarantine)
                    violations.append(f"File added during read-only review: work/{rel}")

        for rel, (expected_sha, original_bytes) in sorted(snapshot.protected_files.items()):
            target = self.ws.ensure_within_work(rel)
            if not target.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(original_bytes)
                if rel == "reports/LITERATURE_LEDGER.json":
                    from core.workspace.citation_versions import rollback_verified_append
                    rollback_verified_append(self.ws, expected_sha)
                restored.append(f"work/{rel}")
                violations.append(f"Protected upstream file deleted and restored: work/{rel}")
            else:
                curr = target.read_bytes()
                if rel in snapshot.fragments:
                    current = derivation_hashes(target)
                    if all(current.get(key) == value for key, value in snapshot.fragments[rel].items()):
                        continue
                if _sha256_bytes(curr) != expected_sha:
                    if rel == "reports/LITERATURE_LEDGER.json":
                        from core.workspace.citation_versions import (
                            is_verified_append,
                            rollback_verified_append,
                        )
                        if is_verified_append(self.ws, expected_sha, curr):
                            continue
                        target.write_bytes(original_bytes)
                        rollback_verified_append(self.ws, expected_sha)
                    else:
                        target.write_bytes(original_bytes)
                    restored.append(f"work/{rel}")
                    violations.append(f"Protected upstream file tampered and restored: work/{rel}")

        raw_root = self.ws.deliverable_raw_data_dir
        for rel, (expected_sha, original_bytes) in sorted(snapshot.raw_data_files.items()):
            target = self.ws.ensure_within_dir(rel, raw_root)
            if not target.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(original_bytes)
                restored.append(f"产物/原始数据/{rel}")
                violations.append(f"Immutable raw data deleted and restored: 产物/原始数据/{rel}")
            else:
                curr = target.read_bytes()
                if _sha256_bytes(curr) != expected_sha:
                    target.write_bytes(original_bytes)
                    restored.append(f"产物/原始数据/{rel}")
                    violations.append(f"Immutable raw data tampered and restored: 产物/原始数据/{rel}")

        # Remove unauthorized files dropped inside 产物/原始数据/.
        if raw_root.is_dir():
            for path, rel in walk_files(raw_root):
                if rel not in snapshot.raw_data_files:
                    path.unlink(missing_ok=True)
                    removed_extra.append(f"产物/原始数据/{rel}")
                    violations.append(f"Unauthorized file removed from immutable raw data: 产物/原始数据/{rel}")

        return GuardReport(
            ok=len(violations) == 0,
            restored=restored,
            removed_extra_raw=removed_extra,
            violations=violations,
        )
