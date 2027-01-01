"""Single-source path resolver and boundary guard for a project workspace."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from lib.utils.ai_statement import AIStatementMode, requires_standalone_ai_statement_dir


class WorkspacePathViolationError(ValueError):
    """Raised when a path escapes the allowed workspace or subdirectory boundary."""


@dataclass(frozen=True)
class WorkspacePaths:
    """Single-source resolver for .workspace/, work/, and 产物/ inside one project folder."""

    root: Path

    def __init__(self, project_root: Path | str) -> None:
        resolved = Path(project_root).expanduser().resolve()
        object.__setattr__(self, "root", resolved)

    # ---- Engine runtime metadata (.workspace/) ----

    @property
    def meta_dir(self) -> Path:
        return self.root / ".workspace"

    @property
    def run_lock_file(self) -> Path:
        return self.root / ".run.lock"

    @property
    def project_json(self) -> Path:
        return self.meta_dir / "project.json"

    @property
    def model_profile_json(self) -> Path:
        return self.meta_dir / "model_profile.json"

    @property
    def env_file(self) -> Path:
        return self.meta_dir / ".env"

    @property
    def dep_graph_json(self) -> Path:
        return self.meta_dir / "dep_graph.json"

    @property
    def session_registry_json(self) -> Path:
        return self.meta_dir / "session_registry.json"

    @property
    def decisions_json(self) -> Path:
        return self.meta_dir / "decisions.json"

    @property
    def pin_anchors_json(self) -> Path:
        return self.meta_dir / "pin_anchors.json"

    @property
    def unit_ledger_json(self) -> Path:
        return self.meta_dir / "unit_ledger.json"

    @property
    def verdicts_dir(self) -> Path:
        return self.meta_dir / "verdicts"

    @property
    def chat_history_jsonl(self) -> Path:
        return self.meta_dir / "chat_history.jsonl"

    @property
    def chat_memory_md(self) -> Path:
        return self.meta_dir / "chat_memory.md"

    @property
    def chat_epoch_json(self) -> Path:
        return self.meta_dir / "chat_epoch.json"

    @property
    def pending_direct_patches_json(self) -> Path:
        return self.meta_dir / "pending_direct_patches.json"

    @property
    def telemetry_dir(self) -> Path:
        return self.meta_dir / "telemetry"

    @property
    def telemetry_steps_jsonl(self) -> Path:
        return self.telemetry_dir / "steps.jsonl"

    @property
    def run_log_jsonl(self) -> Path:
        return self.telemetry_dir / "run.log.jsonl"

    @property
    def compact_shadow_dir(self) -> Path:
        return self.meta_dir / "compact_shadow"

    @property
    def versions_dir(self) -> Path:
        return self.meta_dir / "versions"

    @property
    def tmp_dir(self) -> Path:
        return self.meta_dir / "_tmp"

    @property
    def probes_dir(self) -> Path:
        return self.tmp_dir / "probes"

    @property
    def zcode_home_dir(self) -> Path:
        return self.tmp_dir / "zcode_home"

    @property
    def turn_checkpoints_dir(self) -> Path:
        return self.tmp_dir / "turn_checkpoints"

    @property
    def discussion_homes_dir(self) -> Path:
        return self.tmp_dir / "discussion_homes"

    @property
    def mailbox_dir(self) -> Path:
        return self.tmp_dir / "mailbox"

    @property
    def sandbox_dir(self) -> Path:
        return self.meta_dir / "_sandbox"

    # ---- Production working tree (work/) ----

    @property
    def work_dir(self) -> Path:
        return self.root / "work"

    @property
    def code_dir(self) -> Path:
        return self.work_dir / "code"

    @property
    def results_dir(self) -> Path:
        return self.work_dir / "results"

    @property
    def results_registry_json(self) -> Path:
        return self.results_dir / "registry.json"

    @property
    def figures_dir(self) -> Path:
        return self.work_dir / "figures"

    @property
    def figures_registry_json(self) -> Path:
        return self.figures_dir / "registry.json"

    @property
    def reports_dir(self) -> Path:
        return self.work_dir / "reports"

    @property
    def models_dir(self) -> Path:
        return self.reports_dir / "models"

    @property
    def task_contract_json(self) -> Path:
        return self.reports_dir / "TASK_CONTRACT.json"

    @property
    def intake_json(self) -> Path:
        return self.reports_dir / "INTAKE.json"

    @property
    def intake_report_md(self) -> Path:
        return self.reports_dir / "INTAKE_REPORT.md"

    @property
    def literature_ledger_json(self) -> Path:
        return self.reports_dir / "LITERATURE_LEDGER.json"

    @property
    def derivation_ledger_md(self) -> Path:
        return self.reports_dir / "DERIVATION_LEDGER.md"

    @property
    def data_freeze_json(self) -> Path:
        return self.reports_dir / "DATA_FREEZE.json"

    @property
    def paper_dir(self) -> Path:
        return self.work_dir / "paper"

    @property
    def paper_sections_dir(self) -> Path:
        return self.paper_dir / "sections"

    # ---- Flat user deliverables (产物/) ----

    @property
    def deliverables_dir(self) -> Path:
        return self.root / "产物"

    @property
    def deliverable_paper_dir(self) -> Path:
        return self.deliverables_dir / "论文"

    @property
    def deliverable_ai_statement_dir(self) -> Path:
        return self.deliverables_dir / "AI使用说明"

    @property
    def deliverable_raw_data_dir(self) -> Path:
        return self.deliverables_dir / "原始数据"

    @property
    def deliverable_support_dir(self) -> Path:
        return self.deliverables_dir / "支持材料"

    @property
    def deliverable_other_dir(self) -> Path:
        return self.deliverables_dir / "其他"

    # ---- Dynamic scoped helpers ----

    def unit_digest_json(self, unit: str) -> Path:
        """Return the digest file path for a unit inside work/reports/."""
        return self.reports_dir / f"{unit.upper()}_DIGEST.json"

    @staticmethod
    def compact_shadow_segment(session_id: str) -> str:
        """Use the same directory name as the embedded runtime."""
        segment = session_id
        if not re.fullmatch(r"sess_[a-z0-9_-]{1,59}", session_id):
            segment = "id_" + hashlib.sha256(session_id.encode("utf-8")).hexdigest()
        return segment

    def compact_shadow_for_session(self, session_id: str) -> Path:
        """Return the shadow backup folder for one runtime session."""
        segment = self.compact_shadow_segment(session_id)
        return self.ensure_within_dir(self.compact_shadow_dir / segment, self.compact_shadow_dir)

    def ensure_within_dir(self, path: Path | str, parent: Path) -> Path:
        """Resolve a candidate path and assert it stays inside the given parent folder."""
        raw = str(path)
        if raw.startswith("\\\\") or raw.startswith("//"):
            raise WorkspacePathViolationError(f"UNC paths are forbidden: {raw!r}")
        candidate = Path(path)
        if not candidate.is_absolute():
            candidate = parent / candidate
        resolved = candidate.resolve()
        resolved_parent = parent.resolve()
        if resolved != resolved_parent and resolved_parent not in resolved.parents:
            raise WorkspacePathViolationError(
                f"Path escapes allowed boundary {resolved_parent}: {resolved}"
            )
        return resolved

    def ensure_within_workspace(self, path: Path | str) -> Path:
        """Resolve a path and enforce that it stays strictly inside this workspace."""
        return self.ensure_within_dir(path, self.root)

    def ensure_within_work(self, path: Path | str) -> Path:
        """Resolve a path relative to work/ and reject writes outside work/."""
        return self.ensure_within_dir(path, self.work_dir)

    def ensure_dirs(self, ai_statement_mode: AIStatementMode = "in_paper") -> None:
        """Create the standard workspace directory skeleton without extra deliverable folders."""
        base_dirs = [
            self.meta_dir,
            self.telemetry_dir,
            self.compact_shadow_dir,
            self.versions_dir,
            self.tmp_dir,
            self.probes_dir,
            self.zcode_home_dir,
            self.mailbox_dir,
            self.sandbox_dir,
            self.work_dir,
            self.code_dir,
            self.results_dir,
            self.figures_dir,
            self.reports_dir,
            self.models_dir,
            self.paper_dir,
            self.paper_sections_dir,
            self.deliverables_dir,
            self.deliverable_paper_dir,
            self.deliverable_raw_data_dir,
            self.deliverable_support_dir,
            self.deliverable_other_dir,
        ]
        if requires_standalone_ai_statement_dir(ai_statement_mode):
            base_dirs.append(self.deliverable_ai_statement_dir)
        for directory in base_dirs:
            directory.mkdir(parents=True, exist_ok=True)
