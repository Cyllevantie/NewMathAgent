"""Persistent unit checkpoint ledger and subject-bound AI judge verdict store."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Literal

from pydantic import BaseModel, Field

from core.contracts.schemas import utc_now_iso
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_bytes

UnitRunState = Literal["pending", "running", "paused_confirm", "passed", "failed", "unavailable"]
JudgeVerdictStatus = Literal["pass", "verified_failure", "advisory", "unavailable"]


class UnitCheckpoint(BaseModel):
    """Persisted execution state and input/output digests for one workflow unit."""

    unit: str
    status: UnitRunState = "pending"
    input_hash: str = ""
    output_hash: str = ""
    gate_verdict: str = ""
    judge_verdict: str = ""
    confirm_approved: bool = False
    confirmation_input_hash: str = ""
    repair_rounds: int = 0
    notes: str = ""
    updated_at: str = Field(default_factory=utc_now_iso)


class UnitLedgerData(BaseModel):
    """Workspace-level unit progress ledger saved in .workspace/unit_ledger.json."""

    schema_version: int = 1
    units: dict[str, UnitCheckpoint] = Field(default_factory=dict)


class JudgeIssue(BaseModel):
    """Single structured issue emitted by an independent read-only AI judge."""

    code: str = ""
    location: str = ""
    severity: Literal["blocker", "major", "minor", "advisory"] = "major"
    description: str
    suggestion: str = ""
    track: str = ""


class JudgeVerdict(BaseModel):
    """Subject-digest-bound verdict written to .workspace/verdicts/<gate>.verdict.json."""

    schema_version: int = 1
    gate_name: str
    unit: str
    status: JudgeVerdictStatus
    subject_digest: str
    summary: str = ""
    issues: list[JudgeIssue] = Field(default_factory=list)
    rebuttals: list[dict[str, Any]] = Field(default_factory=list)
    round_index: int = 1
    created_at: str = Field(default_factory=utc_now_iso)


def compute_subject_digest(ws: WorkspacePaths, work_rel_paths: Iterable[str]) -> str:
    """Compute a deterministic SHA256 digest binding a judge verdict to exact file bytes."""
    hasher = hashlib.sha256()
    for rel in sorted(set(str(p).strip() for p in work_rel_paths if str(p).strip())):
        cleaned = rel[len("work/") :] if rel.startswith("work/") else rel
        target = ws.ensure_within_work(cleaned)
        hasher.update(cleaned.encode("utf-8"))
        hasher.update(b"\x00")
        if target.is_file():
            hasher.update(target.read_bytes())
        else:
            hasher.update(b"<MISSING>")
        hasher.update(b"\x01")
    return hasher.hexdigest()


class UnitLedger:
    """Reads and writes .workspace/unit_ledger.json and .workspace/verdicts/*.verdict.json."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws
        self._ledger_path = ws.meta_dir / "unit_ledger.json"
        self._verdicts_dir = ws.meta_dir / "verdicts"

    def load(self) -> UnitLedgerData:
        """Load the current unit ledger or return an empty default."""
        if not self._ledger_path.is_file():
            return UnitLedgerData()
        try:
            return UnitLedgerData.model_validate_json(self._ledger_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return UnitLedgerData()

    def save(self, data: UnitLedgerData) -> Path:
        """Atomically persist the unit ledger."""
        atomic_write_bytes(self._ledger_path, (data.model_dump_json(indent=2) + "\n").encode("utf-8"))
        return self._ledger_path

    def get(self, unit: str) -> UnitCheckpoint:
        """Return the checkpoint for one unit, initializing pending state if absent."""
        data = self.load()
        key = unit.upper()
        return data.units.get(key, UnitCheckpoint(unit=key))

    def update(
        self,
        unit: str,
        *,
        status: UnitRunState | None = None,
        input_hash: str | None = None,
        output_hash: str | None = None,
        gate_verdict: str | None = None,
        judge_verdict: str | None = None,
        confirm_approved: bool | None = None,
        confirmation_input_hash: str | None = None,
        repair_rounds: int | None = None,
        notes: str | None = None,
    ) -> UnitCheckpoint:
        """Update fields of one unit checkpoint and save atomically."""
        data = self.load()
        key = unit.upper()
        cp = data.units.get(key, UnitCheckpoint(unit=key))
        if status is not None:
            cp.status = status
        if input_hash is not None:
            cp.input_hash = input_hash
        if output_hash is not None:
            cp.output_hash = output_hash
        if gate_verdict is not None:
            cp.gate_verdict = gate_verdict
        if judge_verdict is not None:
            cp.judge_verdict = judge_verdict
        if confirmation_input_hash is not None:
            cp.confirmation_input_hash = confirmation_input_hash
        if confirm_approved is not None:
            cp.confirm_approved = confirm_approved
        if repair_rounds is not None:
            cp.repair_rounds = repair_rounds
        if notes is not None:
            cp.notes = notes
        cp.updated_at = utc_now_iso()
        data.units[key] = cp
        self.save(data)
        return cp

    def should_skip_unit(
        self,
        unit: str,
        current_input_hash: str,
        required_work_outputs: Iterable[str] = (),
    ) -> bool:
        """Return True when the unit already passed with identical inputs and intact outputs."""
        cp = self.get(unit)
        if cp.status != "passed" or not cp.input_hash or cp.input_hash != current_input_hash:
            return False
        for rel in required_work_outputs:
            cleaned = rel[len("work/") :] if rel.startswith("work/") else rel
            if not (self.ws.work_dir / cleaned).exists():
                return False
        return True

    def verdict_path(self, gate_name: str) -> Path:
        """Return path for one gate verdict JSON file."""
        safe = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in gate_name)
        return self._verdicts_dir / f"{safe}.verdict.json"

    def write_verdict(self, verdict: JudgeVerdict) -> Path:
        """Persist a subject-bound AI judge verdict atomically."""
        path = self.verdict_path(verdict.gate_name)
        atomic_write_bytes(path, (verdict.model_dump_json(indent=2) + "\n").encode("utf-8"))
        return path

    def read_verdict(self, gate_name: str) -> JudgeVerdict | None:
        """Read a previously written gate verdict if available."""
        path = self.verdict_path(gate_name)
        if not path.is_file():
            return None
        try:
            return JudgeVerdict.model_validate_json(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def record_rebuttal(self, gate_name: str, issue_code: str, evidence: str) -> JudgeVerdict | None:
        """Attach a `not_reproduced` rebuttal to an existing gate verdict (used by U5 Wave 2)."""
        verdict = self.read_verdict(gate_name)
        if verdict is None:
            return None
        verdict.rebuttals.append(
            {
                "issue_code": issue_code,
                "status": "not_reproduced",
                "evidence": evidence.strip(),
                "timestamp": utc_now_iso(),
            }
        )
        self.write_verdict(verdict)
        return verdict
