"""Controlled localized hotfix engine using dependency-graph BFS, revision locking, and 0-token figure reruns."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable

from core.contracts.schemas import UnitId, utc_now_iso
from core.figures.checker import inspect_figure
from core.orchestrator.dep_graph import DepGraphManager
from core.orchestrator.upstream_guard import UpstreamGuard
from core.patch.versions import VersionStore
from core.workspace.paths import WorkspacePaths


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
            "hashes": {nid: node.hash for nid, node in sorted(graph.nodes.items())},
            "targets": sorted(target_nodes),
            "instruction": instruction.strip(),
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]

    def propose(self, target_nodes: Iterable[str], instruction: str = "") -> PatchProposal:
        """Derive the topological dirty subgraph and save a revision-guarded proposal card."""
        targets = [str(n).strip() for n in target_nodes if str(n).strip()]
        if not targets:
            raise ValueError("target_nodes must contain at least one dependency graph node.")

        revision = self._compute_revision(targets, instruction)
        graph = self.dep_graph.load()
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
        self._pending_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._pending_file.with_suffix(".json.tmp")
        tmp.write_bytes((json.dumps(proposal.__dict__, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        os.replace(tmp, self._pending_file)
        return proposal

    def _try_zero_token_figure_rerun(self, node_id: str, src_rel: str, pdf_rel: str) -> bool:
        """Re-run a matplotlib figure script and mechanical check_figure at 0 LLM token cost."""
        cleaned_src = src_rel[len("work/") :] if src_rel.startswith("work/") else src_rel
        src_path = self.ws.ensure_within_work(cleaned_src)
        if not src_path.is_file():
            return False

        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        proc = subprocess.run(
            [sys.executable, str(src_path)],
            cwd=str(self.ws.work_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if proc.returncode != 0:
            return False

        if not pdf_rel:
            return True
        cleaned_pdf = pdf_rel[len("work/") :] if pdf_rel.startswith("work/") else pdf_rel
        pdf_path = self.ws.ensure_within_work(cleaned_pdf)
        if not pdf_path.is_file():
            return False

        fig_id = node_id.split(":", 1)[1] if ":" in node_id else node_id
        check = inspect_figure(
            self.ws,
            fig_id=fig_id,
            pdf_path=pdf_path,
            src_path=src_path,
        )
        return check.exit_code == 0

    def _set_node_locks(self, locked_nodes: set[str]) -> None:
        graph = self.dep_graph.load()
        for nid, node in graph.nodes.items():
            node.locked = nid in locked_nodes
        self.dep_graph.save(graph)

    def execute(
        self,
        *,
        target_nodes: Iterable[str],
        instruction: str = "",
        expected_revision: str = "",
        unit_executor: UnitPatchCallback | None = None,
    ) -> PatchExecutionResult:
        """Execute a revision-checked localized patch with snapshot rollback and 0-token figure fast path."""
        targets = [str(n).strip() for n in target_nodes if str(n).strip()]
        current_rev = self._compute_revision(targets, instruction)
        if expected_revision and expected_revision != current_rev:
            raise RevisionMismatchError(
                f"Stale proposal_revision={expected_revision}; current workspace revision is {current_rev}."
            )

        proposal = self.propose(targets, instruction)
        patch_id = f"patch_{uuid.uuid4().hex[:8]}"
        graph = self.dep_graph.load()

        # Collect locked clean paths for out-of-process byte guard.
        locked_paths = [
            p
            for nid in proposal.locked_nodes
            for p in graph.nodes[nid].paths
        ]
        self.versions.create_snapshot(
            patch_id,
            proposal.affected_paths,
            label=f"focus_patch:{','.join(targets)}",
            metadata={"dirty_nodes": proposal.dirty_nodes, "instruction": instruction},
        )
        self._set_node_locks(set(proposal.locked_nodes))
        snap = self.guard.prepare_unit(f"focus_patch:{patch_id}", protected_work_paths=locked_paths)

        zero_token_passed: list[str] = []
        llm_units_run: list[str] = []

        try:
            # Group dirty nodes sequentially by unit stage while preserving topological order.
            pending_by_unit: list[tuple[UnitId, list[str]]] = []
            for nid in proposal.dirty_nodes:
                node = graph.nodes[nid]
                if nid.startswith("fig:") and node.src:
                    pdf_rel = next((p for p in node.paths if p.lower().endswith(".pdf")), "")
                    if self._try_zero_token_figure_rerun(nid, node.src, pdf_rel):
                        zero_token_passed.append(nid)
                        continue
                u = _node_to_unit(nid)
                if pending_by_unit and pending_by_unit[-1][0] == u:
                    pending_by_unit[-1][1].extend(node.paths)
                else:
                    pending_by_unit.append((u, list(node.paths)))

            for unit_id, unit_paths in pending_by_unit:
                if unit_executor is None:
                    raise RuntimeError(f"No unit_executor provided to run dirty unit {unit_id}.")
                scope = sorted(set(unit_paths))
                ok = unit_executor(unit_id, scope, locked_paths, instruction)
                llm_units_run.append(unit_id)
                if not ok:
                    raise RuntimeError(f"Scoped execution failed for unit {unit_id}.")

            guard_report = self.guard.verify_and_restore(snap)
            if not guard_report.ok:
                raise RuntimeError("Locked clean node tampered during focus_patch: " + "; ".join(guard_report.violations))

            self._set_node_locks(set())
            self.dep_graph.refresh_hashes()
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
        except Exception as exc:
            self._set_node_locks(set())
            self.guard.verify_and_restore(snap)
            self.versions.undo_patch(patch_id)
            return PatchExecutionResult(
                ok=False,
                patch_id=patch_id,
                proposal_revision=current_rev,
                dirty_nodes=proposal.dirty_nodes,
                locked_nodes=proposal.locked_nodes,
                zero_token_figures_passed=zero_token_passed,
                llm_units_executed=llm_units_run,
                rolled_back=True,
                message=str(exc),
            )
