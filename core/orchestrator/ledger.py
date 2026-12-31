"""Persistent unit checkpoint ledger and subject-bound AI judge verdict store."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Literal

from pydantic import BaseModel, Field

from core.contracts.schemas import utc_now_iso
from core.contracts.state_io import load_validated_json
from core.workspace.locks import workspace_lock_for
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_bytes

UnitRunState = Literal["pending", "running", "paused_confirm", "passed", "failed", "unavailable", "cancelled"]
JudgeVerdictStatus = Literal["pass", "verified_failure", "advisory", "unavailable"]


class UnitCheckpoint(BaseModel):
    """Persisted execution state and input/output digests for one workflow unit."""

    unit: str
    status: UnitRunState = "pending"
    input_hash: str = ""
    evidence_hash: str = ""
    output_hash: str = ""
    review_hash: str = ""  # Production finished, but review is not a pass checkpoint.
    review_id: str = ""
    final_check_hash: str = ""
    package_hash: str = ""
    layout_prepared: bool = False
    gate_verdict: str = ""
    judge_verdict: str = ""
    confirm_approved: bool = False
    confirmation_input_hash: str = ""
    repair_rounds: int = 0
    notes: str = ""
    started_at: str = ""
    elapsed_seconds: float = 0.0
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
    review_key: str = ""
    track_statuses: dict[str, JudgeVerdictStatus] = Field(default_factory=dict)
    track_summaries: dict[str, str] = Field(default_factory=dict)
    reused_tracks: list[str] = Field(default_factory=list, exclude=True)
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
        self._ledger_path = ws.unit_ledger_json
        self._verdicts_dir = ws.verdicts_dir

    def load(self) -> UnitLedgerData:
        """Load the current unit ledger, returning default if absent and failing closed if corrupt."""
        return load_validated_json(self._ledger_path, UnitLedgerData, default_factory=UnitLedgerData)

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
        evidence_hash: str | None = None,
        output_hash: str | None = None,
        review_hash: str | None = None,
        review_id: str | None = None,
        final_check_hash: str | None = None,
        package_hash: str | None = None,
        layout_prepared: bool | None = None,
        gate_verdict: str | None = None,
        judge_verdict: str | None = None,
        confirm_approved: bool | None = None,
        confirmation_input_hash: str | None = None,
        repair_rounds: int | None = None,
        notes: str | None = None,
        reset_elapsed: bool = False,
    ) -> UnitCheckpoint:
        """Update fields of one unit checkpoint and save atomically under workspace lock."""
        with workspace_lock_for(self.ws.root):
            data = self.load()
            key = unit.upper()
            cp = data.units.get(key, UnitCheckpoint(unit=key))
            now_iso = utc_now_iso()
            if status is not None:
                prev_status = cp.status
                if status == "running" and prev_status != "running":
                    if reset_elapsed:
                        cp.elapsed_seconds = 0.0
                    cp.started_at = now_iso
                elif prev_status == "running" and status != "running" and cp.started_at:
                    try:
                        start_dt = datetime.fromisoformat(cp.started_at)
                        if start_dt.tzinfo is None:
                            start_dt = start_dt.replace(tzinfo=timezone.utc)
                        delta = max(0.0, (datetime.now(timezone.utc) - start_dt).total_seconds())
                        cp.elapsed_seconds = round(float(cp.elapsed_seconds or 0.0) + delta, 2)
                    except ValueError:
                        pass
                    cp.started_at = ""
                cp.status = status
            if input_hash is not None:
                if input_hash != cp.input_hash:
                    cp.evidence_hash = ""
                cp.input_hash = input_hash
            if evidence_hash is not None:
                cp.evidence_hash = evidence_hash
            if output_hash is not None:
                cp.output_hash = output_hash
            if review_hash is not None:
                cp.review_hash = review_hash
            if review_id is not None:
                cp.review_id = review_id
            if final_check_hash is not None:
                cp.final_check_hash = final_check_hash
            if layout_prepared is not None:
                cp.layout_prepared = layout_prepared
            if package_hash is not None:
                cp.package_hash = package_hash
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
            cp.updated_at = now_iso
            data.units[key] = cp
            self.save(data)
            return cp

    @staticmethod
    def _live_seconds(cp: UnitCheckpoint, now_dt: datetime) -> float:
        total = float(cp.elapsed_seconds or 0.0)
        if cp.status == "running" and cp.started_at:
            try:
                start_dt = datetime.fromisoformat(cp.started_at)
                if start_dt.tzinfo is None:
                    start_dt = start_dt.replace(tzinfo=timezone.utc)
                total += max(0.0, (now_dt - start_dt).total_seconds())
            except ValueError:
                pass
        return total

    def stage_durations(self) -> dict[str, int]:
        """Compute total elapsed seconds per unit (U1..U5), including live running time."""
        data = self.load()
        now_dt = datetime.now(timezone.utc)
        out: dict[str, int] = {}
        for unit in ("U1", "U2", "U3", "U4", "U5"):
            cp = data.units.get(unit)
            if cp is None:
                out[unit] = 0
                continue
            out[unit] = max(0, int(round(self._live_seconds(cp, now_dt))))
        return out

    def unit_payloads(self) -> dict[str, dict[str, Any]]:
        """Serialize unit checkpoints with live elapsed_seconds while a unit is running."""
        data = self.load()
        now_dt = datetime.now(timezone.utc)
        out: dict[str, dict[str, Any]] = {}
        for unit, cp in data.units.items():
            payload = cp.model_dump(mode="json")
            if cp.status == "running" and cp.started_at:
                payload["elapsed_seconds"] = round(self._live_seconds(cp, now_dt), 2)
            out[unit] = payload
        return out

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
        """Persist a subject-bound AI judge verdict atomically and append per-track history."""
        path = self.verdict_path(verdict.gate_name)
        atomic_write_bytes(path, (verdict.model_dump_json(indent=2) + "\n").encode("utf-8"))
        if verdict.track_statuses:
            self._append_verdict_history(verdict)
        return path

    def _append_verdict_history(self, verdict: JudgeVerdict) -> None:
        """Append immutable per-round track outcomes so the review tree can show history, not just latest."""
        history_path = self._verdicts_dir / "history.jsonl"
        key = (verdict.gate_name, verdict.round_index, verdict.created_at)
        try:
            if history_path.is_file():
                with history_path.open("rb") as fh:
                    fh.seek(max(0, history_path.stat().st_size - 65_536))
                    tail = fh.read().decode("utf-8", errors="replace").splitlines()
                for raw in reversed(tail[-60:]):
                    try:
                        row = json.loads(raw)
                    except ValueError:
                        continue
                    if (row.get("gate_name"), row.get("round_index"), row.get("created_at")) == key:
                        return
            issues_by_track: dict[str, list[dict[str, Any]]] = {}
            for issue in verdict.issues:
                bucket = issues_by_track.setdefault(issue.track, [])
                if len(bucket) < 8:
                    bucket.append({
                        "code": issue.code,
                        "severity": issue.severity,
                        "description": (issue.description or "")[:220],
                    })
            record = {
                "gate_name": verdict.gate_name,
                "unit": verdict.unit,
                "status": verdict.status,
                "round_index": verdict.round_index,
                "created_at": verdict.created_at,
                "track_statuses": verdict.track_statuses,
                "track_summaries": {k: (v or "")[:600] for k, v in verdict.track_summaries.items()},
                "issues_by_track": issues_by_track,
                "reused_tracks": list(getattr(verdict, "reused_tracks", []) or []),
            }
            with history_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError as exc:
            import logging

            logging.getLogger(__name__).warning("Failed to append verdict history: %s", exc)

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
        matches = [issue for issue in verdict.issues if issue.code == issue_code]
        if len(matches) != 1 or not evidence.strip():
            raise ValueError("反证必须提供依据并唯一对应一条评审问题。")
        verdict.rebuttals.append(
            {
                "issue_code": issue_code,
                "issue": matches[0].model_dump(mode="json"),
                "status": "not_reproduced",
                "evidence": evidence.strip(),
                "timestamp": utc_now_iso(),
            }
        )
        self.write_verdict(verdict)
        return verdict
