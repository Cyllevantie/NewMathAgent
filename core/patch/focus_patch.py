"""Controlled localized hotfix engine using dependency-graph BFS, revision locking, and 0-token figure reruns."""

from __future__ import annotations

import inspect
import json
import logging
import os
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass, field
from itertools import groupby
from pathlib import Path
from typing import Any, Callable, Iterable

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import DecisionsLedger, UnitId, utc_now_iso
from core.contracts.state_io import load_validated_json
from core.figures.checker import inspect_figure
from core.figures.policy import read_figure_registry
from core.orchestrator import checkpoints
from core.orchestrator.checkpoints import files_under, hash_files
from core.orchestrator.dep_graph import DepGraphManager
from core.orchestrator.errors import UnitCancelledError
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.upstream_guard import UpstreamGuard
from core.patch.versions import VersionStore
from core.runner.runtime_config import runtime_python
from core.runner.subprocess_utils import run_cancellable_subprocess
from core.workspace.locks import workspace_lock_for
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json

logger = logging.getLogger(__name__)


class RevisionMismatchError(RuntimeError):
    """Raised when workspace state changed between focus_patch proposal and execution."""


@dataclass(frozen=True)
class PatchProposal:
    """Preview card returned to the user before executing a dependency-scoped hotfix."""

    proposal_id: str
    proposal_revision: str
    target_nodes: list[str]
    dirty_nodes: list[str]
    locked_nodes: list[str]
    affected_paths: list[str]
    units_to_run: list[str]
    zero_token_fig_candidates: list[str]
    instruction: str
    created_at: str


@dataclass(frozen=True)
class PatchExecutionResult:
    """Audit trail of one executed localized hotfix."""

    ok: bool
    patch_id: str
    proposal_revision: str
    dirty_nodes: list[str] = field(default_factory=list)
    locked_nodes: list[str] = field(default_factory=list)
    zero_token_figures_passed: list[str] = field(default_factory=list)
    llm_units_executed: list[str] = field(default_factory=list)
    rolled_back: bool = False
    message: str = ""


UnitPatchCallback = Callable[[UnitId, list[str], list[str], str], bool]


def _node_to_unit(node_id: str) -> UnitId:
    if node_id in ("shared:symbols", "shared:assumptions"):
        return "U2"
    if node_id == "shared:preprocess":
        return "U3"
    prefix = node_id.split(":", 1)[0]
    if prefix == "shared":
        return "U1"
    if prefix == "model":
        return "U2"
    if prefix == "code":
        return "U3"
    if prefix == "fig":
        return "U4"
    return "U5"


class FocusPatchEngine:
    """Computes minimal dirty subgraphs, locks clean nodes, and applies atomic localized patches."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws
        self.dep_graph = DepGraphManager(ws)
        self.versions = VersionStore(ws)
        self.guard = UpstreamGuard(ws)
        self._pending_file = ws.tmp_dir / "pending_focus_patch.json"

    def _compute_revision(self, target_nodes: list[str], instruction: str) -> str:
        graph = self.dep_graph.refresh_hashes()
        payload = {
            "graph": graph.model_dump(mode="json"),
            "targets": sorted(target_nodes),
            "instruction": instruction.strip(),
        }
        inputs = files_under([self.ws.deliverable_raw_data_dir, self.ws.project_json, self.ws.decisions_json,
                              self.ws.results_registry_json, self.ws.data_freeze_json, self.ws.figures_registry_json])
        return hash_files(self.ws, inputs, payload)[:16]

    def propose(self, target_nodes: Iterable[str], instruction: str = "") -> PatchProposal:
        """Derive the topological dirty subgraph and save a revision-guarded proposal card."""
        targets = [str(n).strip() for n in target_nodes if str(n).strip()]
        if not targets:
            raise ValueError("target_nodes must contain at least one dependency graph node.")

        revision = self._compute_revision(targets, instruction)
        graph = self.dep_graph.load()
        unknown = sorted(set(targets) - graph.nodes.keys())
        if unknown:
            raise ValueError("未找到依赖节点 " + ", ".join(unknown))
        dirty, locked = self.dep_graph.dirty_subgraph(targets)

        affected_paths: list[str] = []
        units_ordered: list[str] = []
        fig_candidates: list[str] = []
        for nid in dirty:
            node = graph.nodes[nid]
            affected_paths.extend(p.split("#", 1)[0] for p in node.paths)
            u = _node_to_unit(nid)
            if u not in units_ordered:
                units_ordered.append(u)
            if nid.startswith("fig:") and node.src:
                affected_paths.append(node.src)
                fig_candidates.append(nid)

        proposal = PatchProposal(
            proposal_id=f"prop_{uuid.uuid4().hex[:8]}",
            proposal_revision=revision,
            target_nodes=targets,
            dirty_nodes=dirty,
            locked_nodes=locked,
            affected_paths=sorted(set(affected_paths)),
            units_to_run=units_ordered,
            zero_token_fig_candidates=fig_candidates,
            instruction=instruction.strip(),
            created_at=utc_now_iso(),
        )
        atomic_write_json(self._pending_file, proposal.__dict__)
        return proposal

    def _try_zero_token_figure_rerun(
        self,
        node_id: str,
        src_rel: str,
        pdf_rel: str,
        *,
        cancel_event: threading.Event | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
    ) -> bool:
        """Re-run a matplotlib figure script and mechanical check_figure at 0 LLM token cost."""
        if cancel_event is not None and cancel_event.is_set():
            raise UnitCancelledError("局部热修已取消")
        cleaned_src = src_rel[len("work/") :] if src_rel.startswith("work/") else src_rel
        src_path = self.ws.ensure_within_work(cleaned_src)
        if not src_path.is_file():
            return False

        if not pdf_rel:
            return False
        pdf_path = self.ws.ensure_within_work(pdf_rel.removeprefix("work/"))
        before = pdf_path.stat().st_mtime_ns if pdf_path.is_file() else None
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        repo_root = str(Path(__file__).resolve().parents[2])
        existing_py = env.get("PYTHONPATH", "").strip()
        env["PYTHONPATH"] = f"{repo_root}{os.pathsep}{existing_py}" if existing_py else repo_root
        env["NMA_WORK_DIR"] = str(self.ws.work_dir)
        try:
            returncode, _, _ = run_cancellable_subprocess(
                [runtime_python(), str(src_path)],
                cwd=self.ws.work_dir,
                env=env,
                timeout_s=120.0,
                cancel_event=cancel_event,
                on_process_start=on_process_start,
                on_process_exit=on_process_exit,
                cancel_message="局部热修已取消",
            )
        except subprocess.TimeoutExpired:
            return False
        if returncode != 0:
            return False

        if not pdf_path.is_file() or pdf_path.stat().st_mtime_ns == before:
            return False

        raw_fig_id = node_id.split(":", 1)[1] if ":" in node_id else node_id
        fig_id = raw_fig_id
        existing_track = ""
        try:
            _, reg_figs = read_figure_registry(self.ws.figures_registry_json)
            if raw_fig_id in reg_figs:
                existing_track = str(reg_figs[raw_fig_id].get("track") or "").strip()
            elif pdf_path.stem in reg_figs:
                fig_id = pdf_path.stem
                existing_track = str(reg_figs[pdf_path.stem].get("track") or "").strip()
        except Exception:
            existing_track = ""

        inspect_kwargs: dict[str, Any] = {
            "fig_id": fig_id,
            "pdf_path": pdf_path,
            "src_path": src_path,
            "require_vision": False,
        }
        if existing_track:
            inspect_kwargs["track"] = existing_track
        params = inspect.signature(inspect_figure).parameters
        if "preserve_vision_status" in params or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
        ):
            inspect_kwargs["preserve_vision_status"] = True
        check = inspect_figure(self.ws, **inspect_kwargs)
        return check.exit_code == 0

    def _refresh_u4_ledger_after_zero_token(self) -> None:
        """Keep U4's passed checkpoint hashes synchronized after 0-token figure reruns."""
        ledger = UnitLedger(self.ws)
        cp = ledger.get("U4")
        if cp.status != "passed":
            return
        decisions = load_validated_json(
            self.ws.decisions_json, DecisionsLedger, default_factory=DecisionsLedger
        )
        skill_text, _ = checkpoints.expand_skill_text(AppPaths.default(), "u4_figure", "U4")
        in_hash, ev_hash = checkpoints.input_fingerprints(
            self.ws,
            "U4",
            decisions,
            skill=skill_text,
            guide="",
            instruction="",
            scope=[],
        )
        out_hash = checkpoints.output_hash(self.ws, "U4")
        ledger.update(
            "U4",
            input_hash=in_hash,
            evidence_hash=ev_hash,
            output_hash=out_hash,
        )

    def _set_node_locks(self, locked_nodes: set[str]) -> None:
        with workspace_lock_for(self.ws.root):
            graph = self.dep_graph.load()
            for nid, node in graph.nodes.items():
                node.locked = nid in locked_nodes
            self.dep_graph.save(graph)

    def _restore_node_locks(self, original_locks: dict[str, bool]) -> None:
        with workspace_lock_for(self.ws.root):
            graph = self.dep_graph.load()
            for nid, node in graph.nodes.items():
                if nid in original_locks:
                    node.locked = original_locks[nid]
            self.dep_graph.save(graph)

    def execute(
        self,
        *,
        target_nodes: Iterable[str],
        instruction: str = "",
        expected_revision: str = "",
        unit_executor: UnitPatchCallback | None = None,
        cancel_event: threading.Event | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
        on_progress: Callable[[dict[str, Any]], None] | None = None,
        source_region: dict[str, Any] | None = None,
        source_regions: list[dict[str, Any]] | None = None,
    ) -> PatchExecutionResult:
        """Execute a revision-checked localized patch with snapshot rollback and 0-token figure fast path."""
        targets = [str(n).strip() for n in target_nodes if str(n).strip()]
        current_rev = self._compute_revision(targets, instruction)
        pending = json.loads(self._pending_file.read_text(encoding="utf8")) if self._pending_file.is_file() else {}
        if expected_revision != current_rev or pending.get("proposal_revision") != expected_revision:
            raise RevisionMismatchError(
                f"Stale proposal_revision={expected_revision}; current workspace revision is {current_rev}."
            )

        proposal = PatchProposal(**pending)
        patch_id = f"patch_{uuid.uuid4().hex[:8]}"
        with workspace_lock_for(self.ws.root):
            graph = self.dep_graph.load()
            original_locks = {nid: node.locked for nid, node in graph.nodes.items()}

        # Collect locked clean paths for out-of-process byte guard.
        locked_paths = [
            p
            for nid in proposal.locked_nodes
            for p in [*graph.nodes[nid].paths, graph.nodes[nid].src] if p
        ]
        patch_metadata: dict[str, Any] = {
            "target_nodes": targets,
            "dirty_nodes": proposal.dirty_nodes,
            "instruction": instruction,
        }
        norm_regions = [r for r in (source_regions or []) if isinstance(r, dict)]
        effective_region = source_region if isinstance(source_region, dict) else (norm_regions[0] if norm_regions else None)
        if effective_region is not None:
            patch_metadata["source_region"] = effective_region
            if effective_region.get("region_label"):
                patch_metadata["region_label"] = str(effective_region.get("region_label"))
            if effective_region.get("file_path"):
                patch_metadata["source_file"] = str(effective_region.get("file_path"))
            if effective_region.get("fig_id"):
                patch_metadata["fig_id"] = str(effective_region.get("fig_id"))
        if norm_regions:
            patch_metadata["source_regions"] = norm_regions
        if "fig_id" not in patch_metadata and len(targets) == 1 and targets[0].startswith("fig:"):
            patch_metadata["fig_id"] = targets[0][4:]
        if "unit" not in patch_metadata and proposal.units_to_run:
            patch_metadata["unit"] = proposal.units_to_run[0]

        try:
            self.versions.begin_patch(
                patch_id,
                label=f"focus_patch:{','.join(targets)}",
                metadata=patch_metadata,
            )
            self._set_node_locks(set(proposal.locked_nodes))
            snap = self.guard.prepare_unit(f"focus_patch:{patch_id}", protected_work_paths=locked_paths)
        except Exception:
            self._restore_node_locks(original_locks)
            raise
        self._pending_file.unlink(missing_ok=True)

        zero_token_passed: list[str] = []
        llm_units_run: list[str] = []

        try:
            for unit_id, nodes in groupby(proposal.dirty_nodes, key=_node_to_unit):
                if cancel_event is not None and cancel_event.is_set():
                    raise UnitCancelledError("局部热修已取消")
                unit_paths: list[str] = []
                for nid in nodes:
                    node = graph.nodes[nid]
                    direct_figure_edit = bool(instruction.strip()) and nid in set(targets)
                    if unit_id == "U4" and node.src and not direct_figure_edit:
                        pdf_rel = next((p for p in node.paths if p.lower().endswith(".pdf")), "")
                        if self._try_zero_token_figure_rerun(
                            nid,
                            node.src,
                            pdf_rel,
                            cancel_event=cancel_event,
                            on_process_start=on_process_start,
                            on_process_exit=on_process_exit,
                        ):
                            zero_token_passed.append(nid)
                            if on_progress is not None:
                                on_progress({"phase": "zero_token_figure", "node": nid})
                            continue
                        unit_paths.append(node.src)
                    elif unit_id == "U4" and node.src:
                        unit_paths.append(node.src)
                    unit_paths.extend(node.paths)
                if not unit_paths:
                    continue
                if unit_executor is None:
                    raise RuntimeError(f"No unit_executor provided to run dirty unit {unit_id}.")
                scope = sorted(set(unit_paths))
                if on_progress is not None:
                    on_progress({"phase": "scoped_unit", "unit": unit_id, "scope_count": len(scope)})
                ok = unit_executor(unit_id, scope, locked_paths, instruction)
                llm_units_run.append(unit_id)
                if not ok:
                    raise RuntimeError(f"Scoped execution failed for unit {unit_id}.")

            guard_report = self.guard.verify_and_restore(snap)
            if not guard_report.ok:
                raise RuntimeError("Locked clean node tampered during focus_patch: " + "; ".join(guard_report.violations))

            with workspace_lock_for(self.ws.root):
                self._restore_node_locks(original_locks)
                self.dep_graph.refresh_hashes()
            if zero_token_passed and "U4" not in llm_units_run:
                self._refresh_u4_ledger_after_zero_token()
            self.versions.finish_patch(patch_id)
            return PatchExecutionResult(
                ok=True,
                patch_id=patch_id,
                proposal_revision=current_rev,
                dirty_nodes=proposal.dirty_nodes,
                locked_nodes=proposal.locked_nodes,
                zero_token_figures_passed=zero_token_passed,
                llm_units_executed=llm_units_run,
                message="Localized focus_patch committed cleanly.",
            )
        except UnitCancelledError:
            self._restore_node_locks(original_locks)
            self.guard.verify_and_restore(snap)
            self.versions.finish_patch(patch_id)
            self.versions.undo_patch(patch_id)
            raise
        except Exception as exc:
            logger.exception("Focus patch execution failed (patch_id=%s)", patch_id)
            self._restore_node_locks(original_locks)
            self.guard.verify_and_restore(snap)
            self.versions.finish_patch(patch_id)
            rollback = self.versions.undo_patch(patch_id)
            return PatchExecutionResult(
                ok=False,
                patch_id=patch_id,
                proposal_revision=current_rev,
                dirty_nodes=proposal.dirty_nodes,
                locked_nodes=proposal.locked_nodes,
                zero_token_figures_passed=zero_token_passed,
                llm_units_executed=llm_units_run,
                rolled_back=rollback.ok,
                message=str(exc) if rollback.ok else rollback.message,
            )
