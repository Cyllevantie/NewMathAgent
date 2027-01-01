"""Front-desk ephemeral fork discussion sub-agent isolating exploration from the main pipeline."""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import BaseModel, Field

from core.context.digest import load_unit_digest
from core.context.live_thinking import LiveThinkingStore
from core.context.pin_anchors import bind_turn_anchors, build_pin_anchors
from core.context.telemetry import TelemetryStore
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, UnitId, utc_now_iso
from core.orchestrator.dep_graph import DepGraphManager
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.lifecycle import (
    _MIN_REDACT_SECRET_LEN,
    _collect_engine_secrets,
    _redact_text_with_secrets,
    _redact_value_with_secrets,
)
from core.orchestrator.session_registry import SessionRegistry
from core.runner.rollout_activity import collect_rollout_activity, prime_rollout_offsets
from core.runner.profile_router import ResolvedUnitRoute, resolve_discussion_route
from core.runner.provider_credentials import resolve_route_credential
from core.runner.zcode_runner import (
    READ_ONLY_DISCUSSION_DISALLOWED_TOOLS,
    TurnResult,
    ZCodeRunner,
    clone_session_home,
)
from core.workspace.locks import workspace_lock_for
from core.workspace.paths import WorkspacePaths
from core.workspace.store import WorkspaceStore

logger = logging.getLogger(__name__)

UNIT_ORDER: tuple[UnitId, ...] = ("U1", "U2", "U3", "U4", "U5")
ACTIVE_DISCUSSION_LOCK_S = 300.0
CONTEXT_HIGH_WATER_RATIO = 0.75
DISCUSSION_TURN_TIMEOUT_S = 600.0
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", re.IGNORECASE)
_FIGURE_PATH_STEM_RE = re.compile(r"(?:^|/)figures/([^/]+)\.(?:png|pdf|svg|jpe?g|webp|html|py)$", re.IGNORECASE)


def _resolve_discussion_timeout_s(timeout_s: float | None = None) -> float:
    """Resolve bounded front-desk discussion turn timeout (defaults to 600s, never 4h pipeline timeout)."""
    if timeout_s is not None and float(timeout_s) > 0:
        return float(timeout_s)
    raw = os.environ.get("NMA_DISCUSSION_TURN_TIMEOUT_S", "").strip()
    if raw:
        try:
            val = float(raw)
            if val > 0:
                return val
        except ValueError:
            pass
    return DISCUSSION_TURN_TIMEOUT_S


def _extract_region_fig_ids(regions: list[ProvenanceRegion]) -> list[str]:
    """Extract authoritative figure IDs from user-selected regions, preserving order."""
    fig_ids: list[str] = []
    for rg in regions:
        raw = str(rg.fig_id or "").strip()
        if raw.startswith("fig:"):
            raw = raw[4:].strip()
        if not raw and rg.file_path:
            norm = rg.file_path.replace("\\", "/").strip()
            m = _FIGURE_PATH_STEM_RE.search(norm)
            if m:
                raw = m.group(1).strip()
        if raw and raw not in fig_ids:
            fig_ids.append(raw)
    return fig_ids


def _reconcile_region_targets(
    explicit_fig_ids: list[str],
    raw_nodes: list[str],
    *,
    raw_fig_id: str = "",
    prefer_figure_redo: bool = False,
) -> tuple[str, list[str]]:
    """Enforce regions[].fig_id priority so LLM-guessed fig:* nodes never override explicit selections."""
    cleaned_nodes = [str(n).strip() for n in raw_nodes if str(n).strip()]
    cleaned_fig = str(raw_fig_id or "").strip()
    if cleaned_fig.startswith("fig:"):
        cleaned_fig = cleaned_fig[4:].strip()
    if not explicit_fig_ids:
        return cleaned_fig, cleaned_nodes

    explicit_nodes = [f"fig:{fid}" for fid in explicit_fig_ids]
    # Keep non-figure additive targets (e.g., an explicitly quoted section), but drop drifted fig:* guesses.
    extra_non_fig = [n for n in cleaned_nodes if not n.startswith("fig:") and n not in explicit_nodes]
    resolved_nodes = list(dict.fromkeys([*explicit_nodes, *extra_non_fig]))
    if prefer_figure_redo:
        resolved_fig = cleaned_fig if cleaned_fig in explicit_fig_ids else explicit_fig_ids[0]
        return resolved_fig, resolved_nodes
    return "", resolved_nodes


class ProvenanceQuote(BaseModel):
    """Exact document text excerpt selected by the user for discussion or editing."""

    file_path: str
    start_line: int | None = None
    end_line: int | None = None
    excerpt: str = ""
    loc: str = ""
    note: str = ""
    source_kind: str = ""


class ProvenanceRegion(BaseModel):
    """Annotated rectangular region on a paper figure for targeted edits."""

    fig_id: str = ""
    file_path: str = ""
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    note: str = ""
    region_label: str = ""


class ProvenanceStack(BaseModel):
    """Grouped stack of figures/files representing a single composite instruction."""

    stack_id: str = ""
    label: str = ""
    items: list[dict[str, Any]] = Field(default_factory=list)


class DiscussionRequest(BaseModel):
    """Unified front-desk user message with optional provenance and sub-agent route overrides."""

    message: str
    client_msg_id: str = ""
    quotes: list[ProvenanceQuote] = Field(default_factory=list)
    regions: list[ProvenanceRegion] = Field(default_factory=list)
    stacks: list[ProvenanceStack] = Field(default_factory=list)
    model_override: str = ""
    effort_override: str = ""


class ChangeProposal(BaseModel):
    """Structured modification ticket presented to the user before touching the main pipeline."""

    proposal_id: str = Field(default_factory=lambda: f"prop_{uuid.uuid4().hex[:8]}")
    epoch_id: str = ""
    summary: str = ""
    target_unit: UnitId = "U2"
    target_nodes: list[str] = Field(default_factory=list)
    affected_paths: list[str] = Field(default_factory=list)
    execution_mode: Literal["focus_patch", "running_mailbox", "abort_and_restart"] = "focus_patch"
    instruction: str = ""
    accepted: list[str] = Field(default_factory=list)
    rejected: list[str] = Field(default_factory=list)
    status: Literal["pending", "committed", "dismissed"] = "pending"
    created_at: str = Field(default_factory=utc_now_iso)


class DiscussionEpochState(BaseModel):
    """Persisted lifecycle metadata for the currently active ephemeral discussion sub-agent."""

    schema_version: int = 1
    epoch_id: str
    session_id: str = ""
    home_dir: str = ""
    base_unit: UnitId = "U1"
    base_source: Literal["idle_current", "turn_checkpoint", "previous_unit", "fresh"] = "fresh"
    model_id: str = ""
    effort: str = "medium"
    turn_count: int = 0
    context_used: int = 0
    hard_threshold: int = 0
    created_at: str = Field(default_factory=utc_now_iso)
    last_active_at: str = Field(default_factory=utc_now_iso)
    pending_proposal: ChangeProposal | None = None
    summary_notes: list[str] = Field(default_factory=list)


class DiscussionTurnReply(BaseModel):
    """Structured outcome returned by one front-desk discussion turn."""

    ok: bool
    epoch_id: str
    session_id: str = ""
    action: Literal["discuss", "direct_local_patch", "confirm_proposal"] = "discuss"
    reply: str = ""
    base_source: str = "fresh"
    base_unit: str = "U1"
    reused_epoch: bool = False
    model_id: str = ""
    effort: str = "medium"
    proposal: ChangeProposal | None = None
    direct_patch: dict[str, Any] | None = None
    thinking: list[dict[str, Any]] = Field(default_factory=list)
    error: str = ""


def _parse_iso(value: str) -> datetime | None:
    try:
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def _extract_structured_envelope(text: str) -> dict[str, Any] | None:
    """Parse an optional JSON action envelope emitted by the discussion sub-agent."""
    stripped = (text or "").strip()
    if not stripped:
        return None
    candidates: list[str] = []
    if stripped.startswith("{") and stripped.endswith("}"):
        candidates.append(stripped)
    for match in _JSON_FENCE_RE.finditer(stripped):
        candidates.append(match.group(1))
    for raw in candidates:
        try:
            obj = json.loads(raw)
        except ValueError:
            continue
        if isinstance(obj, dict) and obj.get("action") in ("discuss", "direct_local_patch", "confirm_proposal"):
            return obj
    return None


def _recover_reasoning_reply(thinking: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, str]:
    """Recover a user-visible reply when a provider emits the answer only in reasoning.

    Some OpenAI-compatible models intermittently leave the content channel empty and place the
    final answer (often wrapped in the discussion JSON envelope) in reasoning text. Prefer the
    envelope's reply; otherwise fall back to the last reasoning paragraph, never an empty string.
    """
    reasoning_text = "\n".join(
        str(entry.get("text") or "")
        for entry in thinking
        if entry.get("kind") == "thinking"
    ).strip()
    if not reasoning_text:
        return None, ""
    envelope = _extract_structured_envelope(reasoning_text)
    if envelope is not None:
        reply = str(
            envelope.get("reply")
            or envelope.get("summary")
            or envelope.get("instruction")
            or ""
        ).strip()
        if reply:
            return envelope, reply
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", reasoning_text) if part.strip()]
    return envelope, (paragraphs[-1] if paragraphs else reasoning_text)[:2000]


class DiscussionSubAgent:
    """Read-only epoch-scoped discussion sub-agent using on-demand session home forking."""

    def __init__(
        self,
        ws: WorkspacePaths,
        profile: ModelProfile,
        api_key: str,
        *,
        project_id: str | None = None,
        app_paths: AppPaths | None = None,
        runner: ZCodeRunner | None = None,
        turn_executor: Callable[..., TurnResult] | None = None,
    ) -> None:
        self.ws = ws
        self.project_id = project_id or ws.root.name
        self.profile = profile
        self.api_key = api_key
        self.app_paths = app_paths or AppPaths.default()
        self.runner = runner
        self._turn_executor = turn_executor
        self.store = WorkspaceStore(ws)
        self.ledger = UnitLedger(ws)
        self.sessions = SessionRegistry(ws)
        self.dep_graph = DepGraphManager(ws)
        self.telemetry = TelemetryStore(ws.telemetry_steps_jsonl, project_id=self.project_id)

    def _collect_secrets(self, extra_key: str = "") -> list[str]:
        secrets = set(_collect_engine_secrets(self))
        cleaned_extra = str(extra_key or "").strip()
        if len(cleaned_extra) >= _MIN_REDACT_SECRET_LEN:
            secrets.add(cleaned_extra)
        return sorted(secrets, key=len, reverse=True)

    def load_epoch(self) -> DiscussionEpochState | None:
        """Load active discussion epoch metadata if present and valid."""
        raw = self.store.load_chat_epoch_raw()
        if raw is None:
            return None
        try:
            return DiscussionEpochState.model_validate(raw)
        except ValueError:
            return None

    def save_epoch(self, epoch: DiscussionEpochState) -> None:
        """Persist active discussion epoch metadata atomically."""
        self.store.save_chat_epoch_raw(epoch.model_dump(mode="json"))

    def has_active_discussion_lock(self, *, now: datetime | None = None) -> bool:
        """Protect an open proposal or recent conversation from background stage-advance eviction."""
        epoch = self.load_epoch()
        if epoch is None:
            return False
        if epoch.pending_proposal is not None and epoch.pending_proposal.status == "pending":
            return True
        last = _parse_iso(epoch.last_active_at)
        if last is None:
            return False
        ref = now or datetime.now(timezone.utc)
        return (ref - last).total_seconds() < ACTIVE_DISCUSSION_LOCK_S

    def _current_unit_state(self) -> tuple[UnitId, bool]:
        """Return (active_or_latest_unit, is_running_mid_turn)."""
        data = self.ledger.load()
        for unit in UNIT_ORDER:
            cp = data.units.get(unit)
            if cp and cp.status == "running":
                return unit, True
        for unit in UNIT_ORDER:
            cp = data.units.get(unit)
            if cp and cp.status == "paused_confirm":
                return unit, False
        latest: UnitId = "U1"
        for unit in UNIT_ORDER:
            cp = data.units.get(unit)
            if cp and cp.status in ("passed", "failed", "cancelled", "unavailable"):
                latest = unit
        return latest, False

    def _is_epoch_reusable(
        self,
        epoch: DiscussionEpochState,
        current_unit: UnitId,
        model_id: str = "",
        *,
        model_override: str = "",
    ) -> bool:
        override_model = str(model_override or "").strip()
        target_model = override_model or str(model_id or "").strip()
        if override_model and epoch.model_id != override_model:
            return False
        if target_model and epoch.model_id and epoch.model_id != target_model:
            return False
        if not epoch.session_id or not epoch.home_dir:
            return False
        if not Path(epoch.home_dir).is_dir():
            return False
        if epoch.hard_threshold > 0 and epoch.context_used >= int(epoch.hard_threshold * CONTEXT_HIGH_WATER_RATIO):
            return False
        if epoch.base_unit != current_unit and not self.has_active_discussion_lock():
            return False
        return True

    def _acquire_fork_base(
        self,
        *,
        epoch_id: str,
        current_unit: UnitId,
        is_running: bool,
    ) -> tuple[Path, str, UnitId, Literal["idle_current", "turn_checkpoint", "previous_unit", "fresh"]]:
        """Select and clone the safest quiescent session snapshot following the fallback chain."""
        target_home = self.ws.discussion_homes_dir / f"epoch_{epoch_id}"

        if not is_running:
            idle = self.sessions.find_latest_idle_unit_session(current_unit)
            if idle is not None:
                rec, src_home = idle
                cloned = clone_session_home(src_home, target_home)
                return cloned, rec.session_id, current_unit, "idle_current"
        else:
            ckpt = self.sessions.latest_turn_checkpoint(current_unit)
            if ckpt is not None:
                cloned = clone_session_home(Path(str(ckpt["home_dir"])), target_home)
                return cloned, str(ckpt["session_id"]), current_unit, "turn_checkpoint"

        # Walk backward to the most recent completed/idle upstream unit snapshot.
        cur_idx = UNIT_ORDER.index(current_unit)
        for idx in range(cur_idx - 1, -1, -1):
            prev_unit = UNIT_ORDER[idx]
            idle_prev = self.sessions.find_latest_idle_unit_session(prev_unit)
            if idle_prev is not None:
                rec, src_home = idle_prev
                cloned = clone_session_home(src_home, target_home)
                return cloned, rec.session_id, prev_unit, "previous_unit"

        # Fallback: fresh read-only discussion home.
        target_home.mkdir(parents=True, exist_ok=True)
        return target_home.resolve(), "", current_unit, "fresh"

    def _related_dep_slice(self, request: DiscussionRequest) -> dict[str, Any]:
        """Extract dependency nodes related to quoted files, figure regions, or stacks."""
        graph = self.dep_graph.load()
        explicit_fig_ids = _extract_region_fig_ids(request.regions)
        if explicit_fig_ids:
            matched_nodes: list[str] = []
            for fid in explicit_fig_ids:
                found = self.dep_graph.find_figure_node(fid, graph=graph)
                matched_nodes.append(found or f"fig:{fid}")
            existing_nodes = [n for n in matched_nodes if n in graph.nodes]
            dirty, locked = self.dep_graph.dirty_subgraph(existing_nodes) if existing_nodes else (matched_nodes, sorted(graph.nodes.keys()))
            return {
                "matched_nodes": matched_nodes,
                "explicit_region_figures": explicit_fig_ids,
                "downstream_dirty_nodes": dirty,
                "locked_clean_nodes_count": len(locked),
                "target_priority_rule": "MUST target the explicitly selected region figure(s); NEVER substitute unrelated fig:q*_main nodes.",
            }
        if not graph.nodes:
            return {}
        referenced_paths: set[str] = set()
        for q in request.quotes:
            if q.source_kind == "chat" or q.file_path.startswith("对话"):
                continue  # chat excerpts are conversation references, not workspace paths
            if q.file_path.strip():
                referenced_paths.add(q.file_path.replace("\\", "/").removeprefix("work/"))
        for r in request.regions:
            if r.file_path.strip():
                referenced_paths.add(r.file_path.replace("\\", "/").removeprefix("work/"))
            if r.fig_id.strip():
                referenced_paths.add(r.fig_id.strip())
        for s in request.stacks:
            for item in s.items:
                for key in ("file_path", "path", "fig_id"):
                    val = str(item.get(key) or "").strip()
                    if val:
                        referenced_paths.add(val.replace("\\", "/").removeprefix("work/"))

        matched_nodes = []
        if referenced_paths:
            for nid, node in graph.nodes.items():
                pool = [p.split("#", 1)[0] for p in node.paths] + ([node.src] if node.src else []) + [nid]
                if any(any(ref in cand or cand in ref for cand in pool) for ref in referenced_paths):
                    matched_nodes.append(nid)
        if not matched_nodes:
            return {"nodes": sorted(graph.nodes.keys())[:24]}
        dirty, locked = self.dep_graph.dirty_subgraph(matched_nodes)
        return {
            "matched_nodes": matched_nodes,
            "downstream_dirty_nodes": dirty,
            "locked_clean_nodes_count": len(locked),
        }

    def _live_mid_turn_context(self, current_unit: UnitId) -> dict[str, Any]:
        """Summarize active work-in-progress files and recent telemetry while a unit runs."""
        recent_files: list[str] = []
        if self.ws.work_dir.is_dir():
            files = [p for p in self.ws.work_dir.rglob("*") if p.is_file()]
            files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            recent_files = [p.relative_to(self.ws.work_dir).as_posix() for p in files[:12]]
        steps = self.telemetry.read_all()
        recent_steps = [
            {
                "unit": s.unit,
                "kind": s.event_kind,
                "context_used": s.context_used,
                "timestamp": s.timestamp,
            }
            for s in steps[-5:]
        ]
        return {"running_unit": current_unit, "recent_work_files": recent_files, "recent_telemetry": recent_steps}

    def _build_delta_state_package(
        self,
        request: DiscussionRequest,
        *,
        current_unit: UnitId,
        is_running: bool,
        include_full_preamble: bool,
    ) -> str:
        """Include complete modeling evidence on initial discussion turns, then send live deltas."""
        sections: list[str] = []
        if include_full_preamble:
            anchors = build_pin_anchors(self.ws, unit=current_unit)
            decisions = self.store.load_decisions()
            present_digests = {}
            remaining = 2000
            for u in UNIT_ORDER:
                data = load_unit_digest(self.ws, u)
                if not data:
                    continue
                if u == "U2":
                    present_digests[u] = data
                    continue
                text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
                # Never present part of a rejected method or cut through a JSON object.
                if len(text) <= remaining:
                    present_digests[u] = data
                    remaining -= len(text)
                else:
                    present_digests[u] = {"read_full_digest": f"reports/{u}_DIGEST.json"}
            rolling_memory = self.store.read_chat_memory()

            sections.append(
                "You are the read-only Front-Desk Discussion Sub-Agent for a mathematical modeling workspace.\n"
                "You may inspect files with Read/Grep/Glob, but you MUST NOT mutate workspace files or decisions directly.\n"
                "Classify every user turn into one of 3 intents:\n"
                "1. discuss: exploratory Q&A or feasibility check with zero impact on the main pipeline.\n"
                "2. direct_local_patch: explicit, low-risk local edit (figure palette/label tweak, local text polish).\n"
                "3. confirm_proposal: structural model/assumption/upstream change requiring user confirmation.\n"
                "When proposing a change, respond with a fenced JSON block containing:\n"
                '{"action": "discuss"|"direct_local_patch"|"confirm_proposal", "reply": "<clear explanation>", '
                '"summary": "<what changes>", "target_unit": "U1".."U5", "target_nodes": ["..."], '
                '"execution_mode": "focus_patch"|"running_mailbox"|"abort_and_restart", '
                '"instruction": "<concrete execution directive>", "accepted": ["..."], "rejected": ["..."]}\n'
                "If Exact User Provenance includes figure regions[].fig_id, you MUST target fig:<fig_id> (and fig_id if applicable) "
                "and NEVER substitute unrelated fig:q*_main nodes.\n"
                "For pure Q&A you may either reply in plain prose or use action='discuss'."
            )
            sections.append(
                "## Latest Pin Anchors\n```json\n"
                + json.dumps(anchors.model_dump(mode="json"), ensure_ascii=False, indent=2)[:1800]
                + "\n```"
            )
            if decisions.entries:
                tail_dec = [e.model_dump(mode="json") for e in decisions.entries[-8:]]
                sections.append(
                    "## Recent Decisions Ledger\n```json\n"
                    + json.dumps(tail_dec, ensure_ascii=False)[:1400]
                    + "\n```"
                )
            if present_digests:
                sections.append(
                    "## Unit Digests\n```json\n"
                    + json.dumps(present_digests, ensure_ascii=False, separators=(",", ":"))
                    + "\n```"
                )
            if rolling_memory:
                sections.append(f"## Cross-Epoch Discussion Memory\n{rolling_memory[:1600]}")

        work_root_posix = self.ws.work_dir.resolve().as_posix()
        sections.append(
            "## Workspace Boundary\n"
            f"Strict workspace work/ root (NEVER read parent/sibling workspaces or repo-root work/): {work_root_posix}\n"
            "Your current working directory (`cwd`) is this workspace's `work/` directory. "
            "Resolve all relative paths strictly inside this directory."
        )

        dep_slice = self._related_dep_slice(request)
        if dep_slice:
            sections.append("## Dependency Impact Slice\n```json\n" + json.dumps(dep_slice, ensure_ascii=False) + "\n```")
        from core.runner.provider_credentials import effective_slot_provider
        main_cfg = {
            "main_primary_model": self.profile.provider.model_id,
            "chat_subagent_model": str(effective_slot_provider(self.profile, "chat").model_id or ""),
            "current_unit_effective_model": str(effective_slot_provider(self.profile, current_unit).model_id or ""),
            "unit_model_overrides": {
                u: str(p.model_id) for u, p in (self.profile.unit_model_overrides or {}).items() if getattr(p, "model_id", None)
            },
        }
        sections.append(
            "## Active Model Configuration (authoritative for model questions)\n"
            "When asked which model the main pipeline or a specific stage is using, answer from this JSON "
            "(not from your own conversation sub-agent identity or earlier conversation turns):\n```json\n"
            + json.dumps(main_cfg, ensure_ascii=False, indent=2) + "\n```"
        )
        if is_running:
            sections.append(
                "## Live Main-Pipeline Snapshot (Mid-Turn)\n```json\n"
                + json.dumps(self._live_mid_turn_context(current_unit), ensure_ascii=False)
                + "\n```"
            )

        provenance: dict[str, Any] = {}
        if request.quotes:
            provenance["quotes"] = [q.model_dump(mode="json") for q in request.quotes]
        if request.regions:
            provenance["regions"] = [r.model_dump(mode="json") for r in request.regions]
        if request.stacks:
            provenance["stacks"] = [s.model_dump(mode="json") for s in request.stacks]
        if provenance:
            sections.append("## Exact User Provenance\n```json\n" + json.dumps(provenance, ensure_ascii=False) + "\n```")

        sections.append(f"## User Message\n{request.message.strip()}")
        return "\n\n".join(sections)

    def _build_proposal(
        self,
        envelope: dict[str, Any],
        *,
        epoch_id: str,
        current_unit: UnitId,
        is_running: bool,
        fallback_instruction: str,
        regions: list[ProvenanceRegion] | None = None,
    ) -> ChangeProposal:
        raw_unit = str(envelope.get("target_unit") or current_unit).upper()
        target_unit: UnitId = raw_unit if raw_unit in UNIT_ORDER else current_unit  # type: ignore[assignment]
        explicit_fig_ids = _extract_region_fig_ids(regions or [])
        _, raw_nodes = _reconcile_region_targets(
            explicit_fig_ids,
            [str(n).strip() for n in (envelope.get("target_nodes") or []) if str(n).strip()],
        )
        graph = self.dep_graph.load()
        valid_nodes = [n for n in raw_nodes if n in graph.nodes]
        affected_paths: list[str] = []
        if valid_nodes:
            dirty, _ = self.dep_graph.dirty_subgraph(valid_nodes)
            for nid in dirty:
                node = graph.nodes[nid]
                affected_paths.extend(p.split("#", 1)[0] for p in node.paths)
                if node.src:
                    affected_paths.append(node.src)
        for rg in regions or []:
            if rg.file_path.strip():
                affected_paths.append(rg.file_path.replace("\\", "/").removeprefix("work/"))
        raw_mode = str(envelope.get("execution_mode") or "").strip()
        if raw_mode in ("focus_patch", "running_mailbox", "abort_and_restart"):
            exec_mode = raw_mode
        elif is_running and target_unit == current_unit:
            exec_mode = "running_mailbox"
        else:
            exec_mode = "focus_patch"

        return ChangeProposal(
            epoch_id=epoch_id,
            summary=str(envelope.get("summary") or envelope.get("reply") or fallback_instruction)[:400],
            target_unit=target_unit,
            target_nodes=raw_nodes if explicit_fig_ids else (valid_nodes or raw_nodes),
            affected_paths=sorted(set(affected_paths)),
            execution_mode=exec_mode,  # type: ignore[arg-type]
            instruction=str(envelope.get("instruction") or fallback_instruction).strip(),
            accepted=[str(a).strip() for a in (envelope.get("accepted") or []) if str(a).strip()],
            rejected=[str(r).strip() for r in (envelope.get("rejected") or []) if str(r).strip()],
            status="pending",
        )

    def chat(
        self,
        request: DiscussionRequest,
        *,
        cancel_event: threading.Event | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
        on_progress: Callable[[dict[str, Any]], None] | None = None,
        timeout_s: float | None = None,
    ) -> DiscussionTurnReply:
        """Process one user message through the epoch-scoped read-only discussion sub-agent."""
        message = request.message.strip()
        if not message:
            raise ValueError("消息内容不能为空。")
        eff_timeout_s = _resolve_discussion_timeout_s(timeout_s)

        from core.runner.provider_credentials import effective_slot_provider

        runner = self.runner
        if runner is None and self._turn_executor is None:
            runner = ZCodeRunner(app_paths=self.app_paths)

        with workspace_lock_for(self.ws.root):
            current_unit, is_running = self._current_unit_state()
            existing = self.load_epoch()
            override_model = str(request.model_override or "").strip()
            chat_model_now = override_model or str(effective_slot_provider(self.profile, "chat").model_id or "")
            reused = bool(
                existing is not None
                and self._is_epoch_reusable(
                    existing,
                    current_unit,
                    chat_model_now,
                    model_override=override_model,
                )
            )
            epoch_id = existing.epoch_id if (reused and existing is not None) else uuid.uuid4().hex[:10]

            # Persist user turn immediately before potentially slow session cloning/forking
            # so 2s workspace polling never wipes the user's bubble mid-fork.
            pre_secrets = self._collect_secrets()
            user_record: dict[str, Any] = {
                "role": "user",
                "epoch_id": epoch_id,
                "message": message,
                "quotes": [q.model_dump(mode="json") for q in request.quotes],
                "regions": [r.model_dump(mode="json") for r in request.regions],
                "stacks": [s.model_dump(mode="json") for s in request.stacks],
            }
            if request.client_msg_id.strip():
                user_record["client_msg_id"] = request.client_msg_id.strip()
            self.store.append_chat_event(_redact_value_with_secrets(user_record, pre_secrets))

            if reused and existing is not None:
                epoch = existing
                home_dir = Path(epoch.home_dir)
                resume_session_id = epoch.session_id
            else:
                if existing is not None:
                    reason = (
                        "context_high_water"
                        if existing.hard_threshold > 0
                        and existing.context_used >= int(existing.hard_threshold * CONTEXT_HIGH_WATER_RATIO)
                        else "stage_transition"
                    )
                    self.recycle_epoch(reason=reason)
                home_dir, resume_session_id, base_unit, base_source = self._acquire_fork_base(
                    epoch_id=epoch_id,
                    current_unit=current_unit,
                    is_running=is_running,
                )
                epoch = DiscussionEpochState(
                    epoch_id=epoch_id,
                    session_id=resume_session_id,
                    home_dir=str(home_dir),
                    base_unit=base_unit,
                    base_source=base_source,
                )

            route: ResolvedUnitRoute = resolve_discussion_route(
                self.profile,
                unit=current_unit,
                model_override=request.model_override,
                effort_override=request.effort_override,
                engine_mode=runner.engine_mode if runner is not None else "custom",
                shadow_dir=str(self.ws.compact_shadow_dir),
                pin_anchors_file=str(self.ws.pin_anchors_json),
                builtin_path=self.app_paths.builtin_provider_config,
            )
            route = bind_turn_anchors(route, self.ws)
            route_key = resolve_route_credential(
                self.app_paths,
                self.profile,
                route.provider.api_type,
                route.provider.base_url,
                explicit_key=self.api_key,
                route_slot="chat",
                ws_env_file=self.ws.env_file,
            )

            # Persist fresh activity timestamp before launching ZCode so stage-advance recycling cannot rmtree home_dir.
            epoch.last_active_at = utc_now_iso()
            epoch.model_id = route.provider.model_id
            epoch.effort = route.effort.effective
            self.save_epoch(epoch)

        turn_secrets = self._collect_secrets(route_key)

        if on_progress is not None:
            on_progress(
                _redact_value_with_secrets(
                    {
                        "phase": "discussion_fork_ready",
                        "epoch_id": epoch.epoch_id,
                        "reused_epoch": reused,
                        "base_source": epoch.base_source,
                        "base_unit": epoch.base_unit,
                        "model_id": route.provider.model_id,
                        "effort": route.effort.effective,
                    },
                    turn_secrets,
                )
            )

        prompt = self._build_delta_state_package(
            request,
            current_unit=current_unit,
            is_running=is_running,
            include_full_preamble=not reused,
        )
        activity_offsets = prime_rollout_offsets(home_dir, session_id=resume_session_id or "")
        seen_errors: set[str] = set()
        live_key = LiveThinkingStore.key(self.project_id, "chat")

        try:
            if self._turn_executor is not None:
                turn = self._turn_executor(
                    prompt=prompt,
                    route=route,
                    unit="discussion",
                    home_dir=home_dir,
                    resume_session_id=resume_session_id,
                    disallowed_tools=READ_ONLY_DISCUSSION_DISALLOWED_TOOLS,
                    api_key=route_key,
                    cancel_event=cancel_event,
                    on_process_start=on_process_start,
                    on_process_exit=on_process_exit,
                )
            else:
                assert runner is not None
                telemetry_cb = self.telemetry.make_stream_callback(
                    unit=current_unit,
                    role="discussion",
                    model_id=route.provider.model_id,
                    hard_threshold=route.hard_threshold,
                    physical_window=route.physical_window,
                )

                def on_event(ev: Any) -> None:
                    """Record telemetry and mirror redacted reasoning into the live chat buffer in the same pass."""
                    kind = getattr(ev, "kind", "")
                    if kind == "thinking_start":
                        LiveThinkingStore.begin(live_key)
                    elif kind == "thinking_delta":
                        LiveThinkingStore.delta(
                            live_key,
                            _redact_text_with_secrets(str(getattr(ev, "text", "") or ""), turn_secrets),
                        )
                    elif kind == "thinking_end":
                        LiveThinkingStore.end_reasoning(live_key)
                    elif kind == "thinking":
                        LiveThinkingStore.block(
                            live_key,
                            _redact_text_with_secrets(str(getattr(ev, "text", "") or ""), turn_secrets),
                        )
                    elif kind == "tool_detail":
                        raw = getattr(ev, "raw", {}) or {}
                        LiveThinkingStore.tool(
                            live_key,
                            _redact_text_with_secrets(str(getattr(ev, "tool_name", "") or "tool"), turn_secrets),
                            _redact_text_with_secrets(str(raw.get("arguments") or ""), turn_secrets),
                        )
                    elif kind == "tool_error":
                        LiveThinkingStore.tool(
                            live_key,
                            _redact_text_with_secrets(str(getattr(ev, "tool_name", "") or "tool"), turn_secrets),
                            _redact_text_with_secrets(str(getattr(ev, "text", "") or ""), turn_secrets),
                        )
                    elif kind == "tool":
                        LiveThinkingStore.tool(
                            live_key,
                            _redact_text_with_secrets(str(getattr(ev, "tool_name", "") or "tool"), turn_secrets),
                        )
                    elif kind == "model_request_started":
                        LiveThinkingStore.request_started(live_key)
                    elif kind == "model_step":
                        LiveThinkingStore.step_done(live_key)
                    telemetry_cb(ev)

                if resume_session_id:
                    turn = runner.resume_turn(
                        session_id=resume_session_id,
                        home_dir=home_dir,
                        delta_prompt=prompt,
                        work_dir=self.ws.work_dir,
                        route=route,
                        api_key=route_key,
                        disallowed_tools=READ_ONLY_DISCUSSION_DISALLOWED_TOOLS,
                        proxy=self.profile.proxy,
                        timeout_s=eff_timeout_s,
                        on_event=on_event,
                        cancel_event=cancel_event,
                        on_process_start=on_process_start,
                        on_process_exit=on_process_exit,
                    )
                else:
                    turn = runner.run_turn(
                        prompt=prompt,
                        work_dir=self.ws.work_dir,
                        home_dir=home_dir,
                        route=route,
                        api_key=route_key,
                        disallowed_tools=READ_ONLY_DISCUSSION_DISALLOWED_TOOLS,
                        proxy=self.profile.proxy,
                        timeout_s=eff_timeout_s,
                        on_event=on_event,
                        cancel_event=cancel_event,
                        on_process_start=on_process_start,
                        on_process_exit=on_process_exit,
                    )
        finally:
            # The live buffer stops here; the reply carries the persisted thinking blocks from the rollout.
            LiveThinkingStore.finish(live_key)

        failed = turn.failed or turn.timed_out or turn.cancelled or turn.exit_code != 0
        thinking: list[dict[str, Any]] = []
        for activity in collect_rollout_activity(
            home_dir, session_id=turn.session_id, offsets=activity_offsets,
            seen_errors=seen_errors,
        ):
            if activity.kind == "thinking" and activity.text:
                thinking.append(
                    {
                        "ts": activity.ts,
                        "kind": "thinking",
                        "text": _redact_text_with_secrets(activity.text, turn_secrets),
                    }
                )
            elif activity.kind == "tool_detail" and activity.tool:
                safe_tool = _redact_text_with_secrets(activity.tool, turn_secrets)
                thinking.append(
                    {
                        "ts": activity.ts,
                        "kind": "tool",
                        "text": f"调用工具 {safe_tool}",
                        "tool": safe_tool,
                        "arguments": _redact_text_with_secrets(activity.arguments, turn_secrets),
                    }
                )
        thinking = thinking[-200:]
        response_text = _redact_text_with_secrets(turn.response_text.strip(), turn_secrets)
        envelope = _extract_structured_envelope(response_text) if not failed else None
        action: Literal["discuss", "direct_local_patch", "confirm_proposal"] = "discuss"
        reply_text = response_text
        error_message = _redact_text_with_secrets(turn.error_message, turn_secrets)
        # Some OpenAI-compatible providers (e.g. LongCat) intermittently place the whole final
        # answer (including the JSON action envelope) into the reasoning channel and leave the
        # content channel empty. Recover it instead of persisting a silent empty reply.
        if not failed and not reply_text and not envelope:
            envelope, reply_text = _recover_reasoning_reply(thinking)
        if not failed and not reply_text and not envelope:
            failed = True
            error_message = "模型未返回可显示的答复文本（原始输出位于思维过程）。请重试或切换模型。"
        proposal: ChangeProposal | None = None
        direct_patch: dict[str, Any] | None = None

        if envelope is not None:
            action = envelope["action"]
            reply_text = _redact_text_with_secrets(str(envelope.get("reply") or reply_text).strip(), turn_secrets)
            if action == "confirm_proposal":
                proposal = self._build_proposal(
                    envelope,
                    epoch_id=epoch.epoch_id,
                    current_unit=current_unit,
                    is_running=is_running,
                    fallback_instruction=_redact_text_with_secrets(message, turn_secrets),
                    regions=request.regions,
                )
                proposal = ChangeProposal.model_validate(
                    _redact_value_with_secrets(proposal.model_dump(mode="json"), turn_secrets)
                )
            elif action == "direct_local_patch":
                explicit_fig_ids = _extract_region_fig_ids(request.regions)
                raw_fig_id = str(envelope.get("fig_id") or "").strip()
                raw_palette = str(envelope.get("palette") or "").strip()
                raw_template = str(envelope.get("template_id") or "").strip()
                prefer_redo = bool(raw_fig_id or raw_palette or raw_template)
                resolved_fig_id, resolved_nodes = _reconcile_region_targets(
                    explicit_fig_ids,
                    list(envelope.get("target_nodes") or []),
                    raw_fig_id=raw_fig_id,
                    prefer_figure_redo=prefer_redo,
                )
                source_regions = [r.model_dump(mode="json") for r in request.regions]
                direct_patch = _redact_value_with_secrets(
                    {
                        "target_unit": "U4" if explicit_fig_ids else str(envelope.get("target_unit") or current_unit).upper(),
                        "target_nodes": resolved_nodes,
                        "instruction": str(envelope.get("instruction") or message).strip(),
                        "fig_id": resolved_fig_id,
                        "palette": raw_palette,
                        "template_id": raw_template,
                        "region_fig_ids": explicit_fig_ids,
                        "source_region": source_regions[0] if source_regions else None,
                        "source_regions": source_regions,
                    },
                    turn_secrets,
                )

        reply_text = _redact_text_with_secrets(reply_text, turn_secrets)
        error_message = _redact_text_with_secrets(error_message, turn_secrets)

        with workspace_lock_for(self.ws.root):
            epoch.session_id = turn.session_id or epoch.session_id
            epoch.home_dir = str(turn.home_dir or home_dir)
            epoch.model_id = route.provider.model_id
            epoch.effort = route.effort.effective
            epoch.turn_count += 1
            epoch.context_used = max(epoch.context_used, int(turn.context_used or 0))
            epoch.hard_threshold = route.hard_threshold
            epoch.last_active_at = utc_now_iso()
            if proposal is not None:
                epoch.pending_proposal = proposal
            safe_message = _redact_text_with_secrets(message, turn_secrets)
            note_snippet = f"Q: {safe_message[:80]} -> A: {reply_text[:100]}"
            epoch.summary_notes = (epoch.summary_notes + [note_snippet])[-5:]
            self.save_epoch(epoch)

            self.store.append_chat_event(
                _redact_value_with_secrets(
                    {
                        "role": "assistant",
                        "epoch_id": epoch.epoch_id,
                        "action": action,
                        "reply": reply_text,
                        "ok": not failed,
                        "error": error_message if failed else "",
                        "base_source": epoch.base_source,
                        "base_unit": epoch.base_unit,
                        "model_id": epoch.model_id,
                        "effort": epoch.effort,
                        "proposal": proposal.model_dump(mode="json") if proposal else None,
                        "direct_patch": direct_patch,
                        "thinking": thinking,
                    },
                    turn_secrets,
                )
            )

            # Auto-recycle immediately if this turn pushed the sub-agent past the 75% high-water threshold
            # and there is no pending user confirmation proposal awaiting approval.
            if (
                not failed
                and epoch.pending_proposal is None
                and epoch.hard_threshold > 0
                and epoch.context_used >= int(epoch.hard_threshold * CONTEXT_HIGH_WATER_RATIO)
            ):
                self.recycle_epoch(reason="context_high_water")

        return DiscussionTurnReply(
            ok=not failed,
            epoch_id=epoch.epoch_id,
            session_id=epoch.session_id,
            action=action,
            reply=reply_text,
            base_source=epoch.base_source,
            base_unit=epoch.base_unit,
            reused_epoch=reused,
            model_id=epoch.model_id,
            effort=epoch.effort,
            proposal=proposal,
            direct_patch=direct_patch,
            thinking=thinking,
            error=error_message if failed else "",
        )

    def dismiss_proposal(self, proposal_id: str = "") -> bool:
        """Mark the active proposal as dismissed while preserving the epoch for continued chat."""
        with workspace_lock_for(self.ws.root):
            epoch = self.load_epoch()
            if epoch is None or epoch.pending_proposal is None:
                return False
            if proposal_id and epoch.pending_proposal.proposal_id != proposal_id:
                return False
            epoch.pending_proposal.status = "dismissed"
            dismissed_id = epoch.pending_proposal.proposal_id
            epoch.pending_proposal = None
            epoch.last_active_at = utc_now_iso()
            self.save_epoch(epoch)
            self.store.append_chat_event(
                {
                    "role": "system",
                    "epoch_id": epoch.epoch_id,
                    "event": "proposal_dismissed",
                    "proposal_id": dismissed_id,
                }
            )
            return True

    def recycle_epoch(self, *, reason: str = "commit", extra_bullets: list[str] | None = None) -> bool:
        """Archive a 3-5 line rolling summary to chat_memory.md, remove temp clone dir, and clear epoch."""
        with workspace_lock_for(self.ws.root):
            epoch = self.load_epoch()
            if epoch is None:
                return False
            bullets: list[str] = []
            if extra_bullets:
                bullets.extend(extra_bullets)
            if epoch.pending_proposal is not None:
                bullets.append(f"提案({epoch.pending_proposal.status}): {epoch.pending_proposal.summary[:120]}")
            bullets.extend(epoch.summary_notes[-3:])
            if not bullets:
                bullets.append(f"结束基于 {epoch.base_unit} ({epoch.base_source}) 的 {epoch.turn_count} 轮讨论。")
            secrets = self._collect_secrets()
            safe_bullets = [_redact_text_with_secrets(b, secrets) for b in bullets[:5]]
            self.store.append_chat_memory_summary(
                epoch_id=epoch.epoch_id,
                reason=reason,
                bullets=safe_bullets,
            )
            if epoch.home_dir:
                home_path = Path(epoch.home_dir).resolve()
                disc_root = self.ws.discussion_homes_dir.resolve()
                if home_path.is_dir() and disc_root in home_path.parents:
                    shutil.rmtree(home_path, ignore_errors=True)
            self.store.clear_chat_epoch()
            return True

    def maybe_recycle_on_stage_advance(self, new_unit: UnitId) -> bool:
        """Recycle an idle stale-stage epoch when the pipeline advances, respecting Active-Discussion Lock."""
        with workspace_lock_for(self.ws.root):
            epoch = self.load_epoch()
            if epoch is None or epoch.base_unit == new_unit:
                return False
            if self.has_active_discussion_lock():
                return False
            return self.recycle_epoch(reason=f"stage_advance:{epoch.base_unit}->{new_unit}")
