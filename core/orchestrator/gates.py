"""Out-of-process mechanical gate runner and 3 independent fresh read-only AI judges (U2/U3/U5)."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from core.context.telemetry import TelemetryStore
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, RepairIssue, RepairTicket, UnitId
from core.orchestrator.checkpoints import review_source, unit_files
from core.orchestrator.errors import UnitCancelledError
from core.orchestrator.judge_parsing import (
    _extract_json_block,
    _merge_track_statuses,
    _parse_track_verdict,
    verdict_to_repair_ticket,
)
from core.orchestrator.ledger import JudgeIssue, JudgeVerdict, JudgeVerdictStatus, UnitLedger, compute_subject_digest
from core.orchestrator.turn_progress import TurnProgress
from core.orchestrator.upstream_guard import UpstreamGuard
from core.context.pin_anchors import bind_turn_anchors
from core.runner.profile_router import resolve_unit_route
from core.runner.provider_credentials import resolve_route_credential
from core.runner.stream_parser import ParsedStreamEvent
from core.runner.task_registry import register_owned_process_group, terminate_pid_tree
from core.runner.zcode_runner import TurnResult, ZCodeRunner
from core.workspace.paths import WorkspacePaths
from lib.gate.specs import specs_for_step

READ_ONLY_DISALLOWED_TOOLS: tuple[str, ...] = (
    "AskUserQuestion",
    "EnterPlanMode",
    "ExitPlanMode",
    "Write",
    "Edit",
    "MultiEdit",
    "NotebookEdit",
    "Bash",
    "CreateSession",
    "ForkSession",
    "SendToSession",
)

TurnExecutor = Callable[..., TurnResult]
TrackResult = tuple[JudgeVerdictStatus, list[JudgeIssue], str]
logger = logging.getLogger(__name__)
_CONFLICT = "结论与重大或阻断问题矛盾，需复核。"
DEFAULT_JUDGE_TRACK_TIMEOUT_S = 1_200


def _judge_track_timeout_s(explicit: int | None = None) -> int:
    if explicit is not None and explicit > 0:
        return int(explicit)
    raw = os.environ.get("NMA_JUDGE_TRACK_TIMEOUT_S", "").strip()
    if raw:
        try:
            parsed = int(raw)
            if parsed >= 60:
                return parsed
        except ValueError:
            pass
    return DEFAULT_JUDGE_TRACK_TIMEOUT_S


def is_transient_model_request_failure(text: str) -> bool:
    """Match transient stream/request failures across judge retry and lifecycle checks."""
    low = (text or "").strip().lower()
    if not low:
        return False
    return (
        low.startswith("model request failed")
        or "connection lost mid-reply" in low
        or "empty reply" in low
        or "emitted 'error' event on socket" in low
    )


def review_format_problem(name: str, issues: list[JudgeIssue], summary: str) -> str:
    """Identify correctable responses without turning a process failure into a model defect."""
    findings = [i for i in issues if i.track == name]
    if any(i.code.endswith("_runtime_error") for i in findings):
        return ""
    if any(i.code == f"{name}_unparseable_verdict" for i in findings):
        return "评审 JSON 无法解析"
    if summary == f"{name} {_CONFLICT}" and any(i.location for i in findings):
        return "评审结论与重大问题矛盾"
    return ""

READ_ONLY_PROMPT = (
    "Current directory is work/. Resolve all relative paths directly from here "
    "(e.g. reports/..., paper/..., code/..., figures/..., results/...) — NEVER prepend 'work/' "
    "and NEVER read files outside this workspace's work/ directory "
    "(except the exact read-only rubric/template guide paths explicitly listed in your track instructions below).\n"
    "Use Read, Grep and Glob only. Shell commands and writes are unavailable. "
    "Use reports/TASK_CONTRACT.json for the problem statement and constraints. "
    "Do not open PDFs or binary source files. Review the text artifacts for your assigned track. "
    "Read each required range once. Reopen it only to resolve a concrete discrepancy. "
    "Cite the location and evidence for each failure. If evidence is insufficient return UNVERIFIED. "
    "A FAIL requires a nonempty issues array with a concrete location and correction. "
    "Keep the JSON verdict concise: report at most the top 8 highest-impact blocker/major findings per track "
    "(merge repeated occurrences of the same root defect into one issue with representative locations) "
    "and keep each description and suggestion brief (<=200 chars) so output never truncates. "
    "Return the verdict once the checks are complete.\n"
)

_U2_OWNERSHIP_BOUNDARY = (
    "Ownership boundary: U1 upstream artifacts (reports/TASK_CONTRACT.json, reports/INTAKE_REPORT.md, "
    "reports/DATA_PROFILE.json, reports/LITERATURE_LEDGER.json) are READ-ONLY and locked by upstream_guard; "
    "U2 CANNOT edit them. Emit blocker/major issues ONLY for defects fixable inside U2-owned artifacts "
    "(reports/MODEL_DESIGN.md, reports/DERIVATION_LEDGER.md, reports/DERIVATION_INDEX.json, "
    "reports/MODEL_PROBES.json, reports/models/*.md, reports/U2_DIGEST.json). If an upstream U1 artifact "
    "contains a transcription typo or stale quote that U2 has explicitly reconciled with verified "
    "physical/source evidence inside U2-owned reports (and noted in reports/U2_DIGEST.json), report it as "
    "severity 'advisory' (never blocker/major) rather than failing U2 for a read-only upstream file.\n"
)

_U2_SCHEMA = (
    _U2_OWNERSHIP_BOUNDARY
    + "Status rule: if any issue has severity blocker or major, status MUST be FAIL (never PASS or ADVISORY).\n"
    "Return strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", "
    "\"summary\": \"...\", \"issues\": [{\"code\": \"...\", \"location\": \"...\", "
    "\"severity\": \"blocker|major|minor|advisory\", \"description\": \"...\", \"suggestion\": \"...\"}]}"
)
_U2_TRACKS = [
    (
        "proof_counterexample",
        "Read-only audit of U2 mathematical derivations and proofs in reports/DERIVATION_LEDGER.md "
        "and reports/DERIVATION_INDEX.json. Check step validity and seek counterexamples. Cite exact eq_ids.\n"
        + _U2_SCHEMA,
    ),
    (
        "task_mechanism",
        "Read-only audit of U2 model formulation in reports/MODEL_DESIGN.md and reports/MODEL_PROBES.json "
        "against reports/TASK_CONTRACT.json for problem fidelity, constraints, and physical soundness. "
        "Check assumption rigor: (1) where problem statements leave discretization/input-hold (e.g., ZOH vs linear "
        "interpolation), filtering order, or boundary/contact/restitution mechanisms unspecified yet influential, verify "
        "MODEL_PROBES.json compares >=2 candidate formulations with physical/data justification rather than locking an "
        "untested initial choice; (2) if a probe shows domain overshoot or conservation anomalies, verify U2 checked "
        "input discretization, conservation/impulse balance, signs, and initial conditions before adding ad-hoc "
        "clamping or unprovided physical parameters; (3) flag major when a main answer depends heavily on an unprovided "
        "parameter without conditional framing; (4) for open-ended/data-free modeling problems (no measured data "
        "table supplied), flag major if U2 abdicates quantitative modeling by marking all sub-questions "
        "`not_identifiable` without specifying a physically grounded synthetic benchmark / parametric-sweep "
        "protocol (explicitly labeled synthetic/benchmark) for U3 numerical verification.\n"
        + _U2_SCHEMA,
    ),
    (
        "cross_question_symbols",
        "Read-only audit of cross-question symbol consistency, time windows, units, and innovation "
        "feasibility across U2 modeling files. Cross-check reports/U2_DIGEST.json against "
        "reports/models/q*.md, reports/models/shared_assumptions.md, "
        "reports/models/shared_symbols.md, reports/MODEL_DESIGN.md and "
        "reports/MODEL_PROBES.json. Report contradictory conclusions with both locations.\n"
        + _U2_SCHEMA,
    ),
]


@dataclass(frozen=True)
class MechanicalGateResult:
    """Normalized result from out-of-process `python -m lib.gate run --unit U{k}`."""

    unit: str
    passed: bool
    verdict_state: str
    halt_repair: bool
    requires_action: list[str] = field(default_factory=list)
    rows: list[dict[str, Any]] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)
    raw_stderr: str = ""


def run_mechanical_gate(
    ws: WorkspacePaths,
    unit: str,
    *,
    app_paths: AppPaths | None = None,
    phase: str | None = None,
    specs: list[str] | None = None,
    delivery_dir: Path | None = None,
    python_exe: str | None = None,
    timeout_s: int = 300,
    cancel_event: threading.Event | None = None,
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> MechanicalGateResult:
    """Invoke `python -m lib.gate` out-of-process and return its five-state normalized verdict."""
    if cancel_event is not None and cancel_event.is_set():
        return MechanicalGateResult(
            unit=unit.upper(),
            passed=False,
            verdict_state="cancelled",
            halt_repair=True,
            requires_action=["cancelled"],
        )
    paths = app_paths or AppPaths.default()
    py = python_exe or sys.executable
    cmd = [py, "-m", "lib.gate", "--root", str(ws.work_dir), "run", "--unit", unit.upper(), "--json"]
    if phase:
        cmd.extend(["--phase", phase])
    if delivery_dir is not None:
        cmd.extend(["--delivery-dir", str(delivery_dir.resolve())])
    if specs:
        cmd.extend(["--specs", *specs])

    popen_kwargs: dict[str, Any] = {
        "cwd": str(paths.root),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "stdin": subprocess.DEVNULL,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True

    try:
        proc = subprocess.Popen(cmd, **popen_kwargs)
    except OSError as exc:
        return MechanicalGateResult(
            unit=unit.upper(),
            passed=False,
            verdict_state="unavailable",
            halt_repair=True,
            requires_action=[f"gate_exec_error:{exc}"],
            raw_stderr=str(exc),
        )
    if os.name != "nt":
        register_owned_process_group(proc.pid)

    if on_process_start is not None:
        on_process_start(int(proc.pid))
    done_event = threading.Event()
    cancelled = False
    timed_out = False
    deadline = time.monotonic() + float(timeout_s)

    def _watch_gate() -> None:
        nonlocal cancelled, timed_out
        while not done_event.wait(0.1):
            if cancel_event is not None and cancel_event.is_set():
                cancelled = True
                terminate_pid_tree(proc.pid)
                return
            if time.monotonic() >= deadline:
                timed_out = True
                terminate_pid_tree(proc.pid)
                return

    watcher = threading.Thread(target=_watch_gate, daemon=True)
    watcher.start()
    try:
        stdout_text, stderr_text = proc.communicate()
    finally:
        done_event.set()
        watcher.join(timeout=2)
        if on_process_exit is not None:
            on_process_exit(int(proc.pid))

    if cancelled or (cancel_event is not None and cancel_event.is_set()):
        return MechanicalGateResult(
            unit=unit.upper(),
            passed=False,
            verdict_state="cancelled",
            halt_repair=True,
            requires_action=["cancelled"],
        )
    if timed_out:
        return MechanicalGateResult(
            unit=unit.upper(),
            passed=False,
            verdict_state="unavailable",
            halt_repair=True,
            requires_action=[f"gate_exec_error:timed out after {timeout_s}s"],
            raw_stderr=stderr_text[:1200],
        )

    try:
        payload = json.loads(stdout_text)
        if not isinstance(payload, dict):
            raise ValueError("Expected a gate report")
    except ValueError:
        return MechanicalGateResult(
            unit=unit.upper(),
            passed=False,
            verdict_state="unavailable",
            halt_repair=True,
            requires_action=["gate_invalid_json"],
            raw_stderr=(stderr_text or stdout_text)[:1200],
        )

    summary = payload.get("summary") if isinstance(payload.get("summary"), dict) else {}
    rows = payload.get("results") if isinstance(payload.get("results"), list) else []
    if not all(isinstance(row, dict) for row in rows) or type(summary.get("pass")) is not bool:
        return MechanicalGateResult(unit.upper(), False, "unavailable", True, ["检查报告格式无效，需重试。"])
    if unit.upper() == "U5" and phase == "verify" and summary["pass"]:
        expected = specs or [spec.name for spec in specs_for_step("U5", "verify")]
        actual = [str(row.get("name") or "") for row in rows]
        if (proc.returncode != 0 or sorted(actual) != sorted(expected)
                or summary.get("verdict_state") not in ("pass", "advisory")
                or any(row.get("blocking", True) and row.get("five_state") not in ("pass", "advisory")
                       for row in rows)):
            return MechanicalGateResult("U5", False, "unavailable", True, ["终验报告缺项或结论不一致，需重试。"])
    verdict_state = str(summary.get("verdict_state") or ("pass" if summary.get("pass") else "fail"))
    halt_repair = bool(summary.get("halt_repair") or verdict_state == "unavailable")
    return MechanicalGateResult(
        unit=unit.upper(),
        passed=bool(summary.get("pass")),
        verdict_state=verdict_state,
        halt_repair=halt_repair,
        requires_action=list(summary.get("requires_action") or []),
        rows=rows,
        summary=summary,
        raw_stderr=(stderr_text or "")[:800],
    )


def _all_work_files(ws: WorkspacePaths) -> list[str]:
    if not ws.work_dir.is_dir():
        return []
    return sorted(
        p.relative_to(ws.work_dir).as_posix()
        for p in ws.work_dir.rglob("*")
        if p.is_file()
    )


class IndependentJudgeRunner:
    """Executes the 3 fresh read-only AI judges (U2 Gate 1, U3 Gate 2, U5 Gate 3)."""

    def __init__(
        self,
        ws: WorkspacePaths,
        profile: ModelProfile,
        api_key: str,
        *,
        app_paths: AppPaths | None = None,
        runner: ZCodeRunner | None = None,
        turn_executor: TurnExecutor | None = None,
        telemetry: TelemetryStore | None = None,
        on_progress: Callable[[str, str, str, ParsedStreamEvent], None] | None = None,
        cancel_event: threading.Event | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
    ) -> None:
        self.ws = ws
        self.profile = profile
        self.api_key = api_key
        self.app_paths = app_paths or AppPaths.default()
        self.runner = runner
        self._turn_executor = turn_executor
        self.telemetry = telemetry or TelemetryStore(ws.telemetry_steps_jsonl, project_id=ws.root.name)
        self._on_progress = on_progress
        self.ledger = UnitLedger(ws)
        self.guard = UpstreamGuard(ws)
        self.cancel_event = cancel_event
        self._on_process_start = on_process_start
        self._on_process_exit = on_process_exit

    def _lower_retry_effort(self, unit: UnitId, role_key: str) -> str:
        """Pick an actually lower effort level for empty-reply retries, including binary disabled/enabled models."""
        short_role = role_key.split(":", 1)[1] if ":" in role_key else role_key
        base = resolve_unit_route(
            self.profile,
            unit,
            role=short_role,
            engine_mode=self.runner.engine_mode if self.runner is not None else "custom",
            shadow_dir=str(self.ws.compact_shadow_dir),
            pin_anchors_file=str(self.ws.pin_anchors_json),
            builtin_path=self.app_paths.builtin_provider_config,
        )
        levels = [str(v).strip().lower() for v in base.capabilities.supported_levels]
        current = str(base.effort.effective or "").strip().lower()
        if "low" in levels and current != "low":
            return "low"
        if "disabled" in levels and current != "disabled":
            return "disabled"
        if "none" in levels and current != "none":
            return "none"
        return "low"

    def _run_readonly_track(
        self,
        *,
        unit: UnitId,
        role_key: str,
        track_name: str,
        prompt: str,
        timeout_s: int | None = None,
        effort_override: str = "",
    ) -> TrackResult:
        effective_timeout = _judge_track_timeout_s(timeout_s)
        work_root_posix = str(self.ws.work_dir.resolve()).replace("\\", "/")
        prompt = (
            READ_ONLY_PROMPT
            + f"Strict workspace work/ root (NEVER read parent/sibling workspaces or repo-root work/): {work_root_posix}\n"
            + prompt
        )
        short_role = role_key.split(":", 1)[1] if ":" in role_key else role_key
        runner = self.runner
        if runner is None and self._turn_executor is None:
            runner = ZCodeRunner(app_paths=self.app_paths)
        route = resolve_unit_route(
            self.profile,
            unit,
            role=short_role,
            engine_mode=runner.engine_mode if runner is not None else "custom",
            shadow_dir=str(self.ws.compact_shadow_dir),
            pin_anchors_file=str(self.ws.pin_anchors_json),
            builtin_path=self.app_paths.builtin_provider_config,
            effort_override=effort_override,
        )
        route = bind_turn_anchors(route, self.ws)
        route_key = resolve_route_credential(
            self.app_paths, self.profile, route.provider.api_type, route.provider.base_url,
            explicit_key=self.api_key, route_slot=unit, ws_env_file=self.ws.env_file,
        )
        if self._turn_executor is not None:
            turn = self._turn_executor(
                prompt=prompt,
                route=route,
                unit=unit,
                role_key=role_key,
                track_name=track_name,
                read_only=True,
                disallowed_tools=READ_ONLY_DISALLOWED_TOOLS,
                api_key=route_key,
            )
        else:
            assert runner is not None
            progress = TurnProgress(self.ws, unit, judge=True)
            last_step = time.monotonic()
            record = self.telemetry.make_stream_callback(
                unit=unit, role=role_key, model_id=route.provider.model_id,
                hard_threshold=route.hard_threshold, physical_window=route.physical_window,
            )

            def on_event(event: ParsedStreamEvent) -> None:
                nonlocal last_step
                if event.kind == "model_step" and event.usage:
                    now = time.monotonic()
                    event.elapsed_s = max(0.001, now - last_step)
                    last_step = now
                record(event)
                if self._on_progress:
                    self._on_progress(unit, role_key, track_name, event)
                progress.observe(event)

            turn = runner.run_turn(
                prompt=prompt,
                work_dir=self.ws.work_dir,
                route=route,
                api_key=route_key,
                disallowed_tools=READ_ONLY_DISALLOWED_TOOLS,
                proxy=self.profile.proxy,
                timeout_s=effective_timeout,
                cancel_event=self.cancel_event,
                on_process_start=self._on_process_start,
                on_process_exit=self._on_process_exit,
                on_event=on_event,
            )
        if turn.cancelled:
            raise UnitCancelledError("任务已取消")
        status, issues, summary = _parse_track_verdict(track_name, turn)
        if unit in ("U2", "U3", "U5"):
            if status == "verified_failure" and not issues:
                return "unavailable", [], f"{track_name} 未列出可返修的问题，无法据此修改。"
            # A FAIL whose own severity list contains only minor/advisory findings is a
            # recommendation, not a blocking defect: blocking it burns a whole repair round
            # (U2 round 7: 1 minor + 1 advisory FAIL forced round 8 and a wrong churn stop).
            if status == "verified_failure" and not any(i.severity in ("blocker", "major") for i in issues):
                return "advisory", issues, summary
            if status in ("pass", "advisory") and any(i.severity in ("blocker", "major") for i in issues):
                return "unavailable", issues, f"{track_name} {_CONFLICT}"
        return status, issues, summary

    def _execute_guarded_tracks(
        self,
        *,
        gate_name: str,
        unit: UnitId,
        role_key: str,
        tracks: list[tuple[str, str]],
        subject_files: list[str],
        round_index: int = 1,
        allow_rebuttals: bool = False,
        resume: bool = False,
    ) -> JudgeVerdict:
        # Guard every file in work/ and 产物/原始数据/ so read-only judges cannot mutate production files.
        protected = _all_work_files(self.ws)
        snap = self.guard.prepare_unit(f"{unit}:{gate_name}", protected_work_paths=protected)
        subject_digest = compute_subject_digest(
            self.ws, (name for name in (subject_files or protected) if review_source(unit, name))
        )
        prior = self.ledger.read_verdict(gate_name) if allow_rebuttals or resume else None
        if (unit == "U2" and resume and prior and prior.status in ("pass", "advisory")
                and prior.subject_digest != subject_digest):
            # A forced downstream run may have added files after a successful U2 review.
            # Reuse only if removing those additions reconstructs the exact previous tree.
            # Files already present at review time (including code) must still match.
            downstream = {p.relative_to(self.ws.work_dir).as_posix()
                          for later in ("U3", "U4", "U5") for p in unit_files(self.ws, later)}
            if downstream and compute_subject_digest(self.ws, set(protected) - downstream) == prior.subject_digest:
                subject_digest = prior.subject_digest
        prior_rebuttals = []
        if allow_rebuttals and prior is not None and prior.subject_digest == subject_digest:
            prior_rebuttals = [
                row for row in prior.rebuttals
                if row.get("status") == "not_reproduced"
                and str(row.get("evidence") or "").strip()
                and isinstance(row.get("issue"), dict)
                and row.get("issue_code") != "readonly_judge_write_violation"
            ]
        if prior_rebuttals:
            note = "\nPrior findings rebutted for these exact files:\n" + json.dumps(prior_rebuttals, ensure_ascii=False)
            tracks = [(name, prompt + note) for name, prompt in tracks]

        cp = self.ledger.get(unit)
        context = [unit, gate_name, role_key, cp.review_id, cp.input_hash,
                   self.profile.model_dump(mode="json"), READ_ONLY_PROMPT, tracks]
        review_key = hashlib.sha256(json.dumps(context, sort_keys=True).encode()).hexdigest()
        by_track: dict[str, TrackResult] = {}
        if (resume and cp.review_id and prior and prior.gate_name == gate_name and prior.unit == unit
                and not prior_rebuttals and prior.review_key == review_key and prior.subject_digest == subject_digest
                and set(prior.track_statuses) == {name for name, _ in tracks}
                and prior.status == _merge_track_statuses(list(prior.track_statuses.values()))
                and not any(i.severity in ("blocker", "major") and prior.track_statuses.get(i.track) in ("pass", "advisory")
                            for i in prior.issues)):
            if ("verified_failure" in prior.track_statuses.values()
                    and any(prior.track_statuses.get(i.track) == "verified_failure" for i in prior.issues)):
                # Only an explicit continuation can consume a prior partial failure.
                # The persisted verdict stays unavailable until fresh checks succeed.
                return prior.model_copy(update={
                    "round_index": round_index,
                    "reused_tracks": [name for name, status in prior.track_statuses.items() if status == "verified_failure"],
                })
            for name, status in prior.track_statuses.items():
                if status in ("pass", "advisory"):
                    by_track[name] = (status, [i for i in prior.issues if i.track == name],
                                      prior.track_summaries.get(name, ""))

        interrupted = threading.Event()

        def run_track(name: str, prompt: str, effort_override: str = "") -> TrackResult:
            try:
                return self._run_readonly_track(
                    unit=unit, role_key=role_key, track_name=name, prompt=prompt,
                    effort_override=effort_override,
                )
            except UnitCancelledError:
                interrupted.set()
                return "unavailable", [], "评审中断，恢复时重新核验该轨道。"
            except (OSError, subprocess.SubprocessError, RuntimeError):
                logger.exception("%s judge track %s could not complete", unit, name)
                message = f"{unit} 评委 {name} 执行中断，未给出结论。"
                issue = JudgeIssue(code=f"{name}_runtime_error", severity="blocker", description=message, track=name)
                return "unavailable", [issue], message

        reused = list(by_track)
        pending = [(name, prompt) for name, prompt in tracks if name not in by_track]
        try:
            # Run read-only tracks one at a time: each ZCode CLI process holds ~300 MB
            # resident memory, so three concurrent judges can push a 16 GB host into swap.
            for name, prompt in pending:
                if interrupted.is_set() or (self.cancel_event and self.cancel_event.is_set()):
                    break
                by_track[name] = run_track(name, prompt)
                if interrupted.is_set() or (self.cancel_event and self.cancel_event.is_set()):
                    break
            for name, _ in pending:
                if name not in by_track:
                    by_track[name] = ("unavailable", [], "评审中断，恢复时重新核验该轨道。")
            # Retry malformed/self-contradictory verdicts across U2/U3/U5 (even if multiple tracks
            # hit _CONFLICT in the same round). For P1-38, allow a non-outage request failure or
            # unparseable verdict to retry once even when another track already returned
            # verified_failure. Every request-failed track is retried (run_p U2: two independent
            # "connection lost mid-reply" drops left 2/3 tracks unavailable and halted the round);
            # provider-wide 429/5xx outages are still excluded by the marker check below so we do
            # not amplify an outage.
            failed = [(name, prompt) for name, prompt in pending if by_track[name][0] == "unavailable"]
            if failed and not interrupted.is_set() and not (self.cancel_event and self.cancel_event.is_set()):
                has_verified_failure = any(row[0] == "verified_failure" for row in by_track.values())
                outage_markers = (
                    "429", "500", "502", "503", "504",
                    "rate limit", "ratelimit", "too many requests",
                    "quota", "entitlement", "overloaded", "service unavailable",
                    "bad gateway", "gateway timeout", "providerbusinesserror",
                )

                def _is_provider_outage_text(text: str) -> bool:
                    low = (text or "").lower()
                    return any(m in low for m in outage_markers)

                request_failures: list[tuple[str, str]] = []
                format_failures: list[tuple[str, str, str]] = []
                runtime_error_tracks = 0
                for name, prompt in failed:
                    _, issues, message = by_track[name]
                    is_runtime = len(issues) == 1 and issues[0].code == f"{name}_runtime_error"
                    if is_runtime:
                        runtime_error_tracks += 1
                    is_req_fail = (
                        is_runtime
                        and (
                            is_transient_model_request_failure(message)
                            or is_transient_model_request_failure(issues[0].description)
                        )
                        and not _is_provider_outage_text(message)
                        and not _is_provider_outage_text(issues[0].description)
                    )
                    is_unparseable = (
                        len(issues) == 1 and issues[0].code == f"{name}_unparseable_verdict"
                    )
                    retry_fmt = review_format_problem(name, issues, message) if unit in ("U2", "U3", "U5") else ""
                    if is_req_fail:
                        request_failures.append((name, prompt))
                    elif retry_fmt and (not has_verified_failure or is_unparseable):
                        format_failures.append((name, prompt, retry_fmt))

                for name, prompt, retry_fmt in format_failures:
                    if interrupted.is_set() or (self.cancel_event and self.cancel_event.is_set()):
                        break
                    _, issues, _ = by_track[name]
                    retry_prompt = prompt + (
                        "\nRecheck this track only. Return one valid JSON object with no surrounding "
                        "text or fences. Escape quotes inside strings or use Chinese quotation marks. "
                        "Confirmed major or blocker findings require FAIL with locations and suggestions. "
                        "Use UNVERIFIED if evidence is insufficient. Do not omit a finding to obtain PASS."
                    )
                    locations = [f"{i.code} at {i.location}" for i in issues
                                 if i.location and i.severity in ("major", "blocker")]
                    if locations:
                        retry_prompt += "\nIndependently resolve the previous conflicting findings: " + ", ".join(locations)[:600]
                    if self._on_progress:
                        self._on_progress(unit, role_key, name, ParsedStreamEvent("judge_retry", "judge", text=retry_fmt))
                    by_track[name] = run_track(name, retry_prompt)

                if (
                    request_failures
                    and runtime_error_tracks == len(request_failures)
                    and not (self.cancel_event and self.cancel_event.is_set())
                ):
                    for name, prompt in request_failures:
                        if interrupted.is_set() or (self.cancel_event and self.cancel_event.is_set()):
                            break
                        retry_effort = self._lower_retry_effort(unit, role_key)
                        if self._on_progress:
                            note = (
                                "关闭思考模式后重试该评审轨"
                                if retry_effort in ("disabled", "none")
                                else "降低推理强度后重试该评审轨"
                            )
                            self._on_progress(unit, role_key, name, ParsedStreamEvent("judge_retry", "judge", text=note))
                        if not (self.cancel_event or threading.Event()).wait(2):
                            # A stream that spent its whole output budget on reasoning returns an
                            # empty reply. Retrying at a lower effort (or disabled on binary-thinking
                            # models) leaves room for the verdict.
                            by_track[name] = run_track(name, prompt, effort_override=retry_effort)
            results = [by_track[name] for name, _ in tracks]
        finally:
            guard_report = self.guard.verify_and_restore(snap, read_only=True)
        cancelled = interrupted.is_set() or (self.cancel_event is not None and self.cancel_event.is_set())
        # Preserve only completed, guarded tracks. A cancelled run never approves a unit.
        if cancelled and (not guard_report.ok or not cp.review_id
                          or not any(r[0] in ("pass", "advisory", "verified_failure") for r in results)):
            raise UnitCancelledError("任务已取消")
        statuses = [r[0] for r in results]
        issues: list[JudgeIssue] = [iss for _, iss_list, _ in results for iss in iss_list]
        summaries = [s for _, _, s in results if s]

        if not guard_report.ok:
            statuses.append("verified_failure")
            for viol in guard_report.violations:
                issues.append(
                    JudgeIssue(
                        code="readonly_judge_write_violation",
                        severity="blocker",
                        description=viol,
                        track="upstream_guard",
                    )
                )

        # A repeated issue code at a different location is a new finding.
        if prior_rebuttals and issues and guard_report.ok:
            rebutted = [row["issue"] for row in prior_rebuttals]
            for name, (status, findings, summary) in by_track.items():
                if status != "verified_failure" or not findings:
                    continue
                remaining = [i for i in findings if i.model_dump(mode="json") not in rebutted]
                by_track[name] = (status if remaining else "pass", remaining, summary)
            statuses = [row[0] for row in by_track.values()]
            issues = [i for _, findings, _ in by_track.values() for i in findings]

        verdict = JudgeVerdict(
            gate_name=gate_name,
            unit=unit,
            status=_merge_track_statuses(statuses),  # type: ignore[arg-type]
            subject_digest=subject_digest,
            summary=" | ".join(summaries)[:600],
            issues=issues,
            rebuttals=prior_rebuttals,
            review_key=review_key if guard_report.ok else "",
            reused_tracks=reused,
            track_statuses={name: row[0] for name, row in by_track.items()},
            track_summaries={name: row[2][:600] for name, row in by_track.items()},
            round_index=round_index,
        )
        self.ledger.write_verdict(verdict)
        if cancelled:
            raise UnitCancelledError("任务已取消")
        return verdict

    def legacy_u2_findings(self) -> str:
        """Use pre-checkpoint feedback only as leads, never to skip production or a review."""
        prior = self.ledger.read_verdict("u2_gate1")
        if (prior is None or prior.unit != "U2" or prior.gate_name != "u2_gate1" or prior.track_statuses
                or prior.status not in ("unavailable", "verified_failure")):
            return ""
        old_subject = ["reports/MODEL_DESIGN.md", "reports/DERIVATION_LEDGER.md",
                       "reports/DERIVATION_INDEX.json", "reports/TASK_CONTRACT.json"]
        if (not all((self.ws.work_dir / f).is_file() for f in old_subject)
                or prior.subject_digest != compute_subject_digest(self.ws, old_subject)):
            return ""
        # Legacy digests excluded the summary, probes and per-question files.
        # These may have changed. The author must check the current evidence.
        findings = [
            f"- {issue.code[:80]} {issue.location[:160]} {issue.description[:240]}"
            for issue in prior.issues
            if issue.severity in ("blocker", "major") and issue.track in {name for name, _ in _U2_TRACKS}
            and not issue.code.endswith(("_runtime_error", "_unparseable_verdict"))
        ]
        if not findings:
            return ""
        return ("上次评审的记录仅供定位。按当前题面和产物核实这些问题，逐项修订并补齐缺项。"
                "无需全盘重审，完成后交回独立评审。\n" + "\n".join(findings[:8]))

    def run_u2_judge(self, *, round_index: int = 1, resume: bool = False) -> JudgeVerdict:
        """Retry missing tracks only for the identical, previously guarded review subject."""
        return self._execute_guarded_tracks(
            gate_name="u2_gate1",
            unit="U2",
            role_key="U2:judge",
            tracks=_U2_TRACKS,
            subject_files=[],  # Include every current work file in a fresh U2 review.
            round_index=round_index,
            resume=resume,
        )

    def run_u3_judge(self, *, round_index: int = 1, resume: bool = False) -> JudgeVerdict:
        """Gate 2 (U3, fresh read-only): eq_id code fidelity and cross-question numeric handoff before freeze."""
        subject_files = [
            p for p in _all_work_files(self.ws)
            if p.startswith(("code/", "results/", "reports/"))
        ]
        prompt = (
            "Read-only code fidelity, validator rigor, and cross-question numeric handoff audit for U3 BEFORE robustness freeze.\n"
            "Verify every eq_id in reports/DERIVATION_INDEX.json matches its actual implementation in "
            "code/*.py and verify cross-question outputs/magnitudes in results/registry.json.\n"
            "Also audit U3-owned verification and solver rigor:\n"
            "1. Validator rigor (results/validation-spec.json and custom validator scripts in code/): flag "
            "as major if the validator hardcodes a current-model numerical phenomenon (not a problem requirement) as a "
            "pass condition, skips independent recomputation of primary trajectories/objectives from raw inputs (e.g. "
            "only checks algebraic identities or trusts saved solver arrays), or lacks a negative/mutation self-check.\n"
            "2. Anti-hardcoding (code/problem_*.py): for detection, segmentation, or time/space localization tasks, "
            "flag as major if official solver outputs hardcode fixed intervals/indices discovered during exploration "
            "instead of detecting boundaries from data and passing shift/permutation invariance checks.\n"
            "3. Perturbation & threshold fidelity (knife-edge scripts and reports/KNIFE_EDGE_SCREEN.json): verify "
            "declared percentage perturbations match actual scale factors (e.g. -5% uses 0.95, never 1/1.05), "
            "bidirectional claims test both signs, and any qualitative threshold/classification flip is disclosed "
            "with a narrowed scope_note.\n"
            "4. Quantitative substance on open/data-free problems: flag as major if results/q*.json or "
            "results/registry.json abdicates quantitative computation (e.g., all sub-questions return "
            "status='not_identifiable' / objective=null or only degenerate meta-counts like unsupported_numeric_outputs=0) "
            "instead of running reproducible synthetic/parametric benchmark simulations (explicitly labeled "
            "synthetic/benchmark, never disguised as observed field measurements) that populate results/ for downstream "
            "analysis and plotting.\n"
            "Ownership boundary: U1/U2 upstream documents (reports/TASK_CONTRACT.json, reports/MODEL_DESIGN.md, "
            "reports/DERIVATION_LEDGER.md, reports/DERIVATION_INDEX.json, reports/MODEL_PROBES.json, "
            "reports/models/*.md, reports/U2_DIGEST.json) are READ-ONLY and locked by upstream_guard; U3 CANNOT edit them. "
            "Emit blocker/major issues ONLY for defects fixable inside U3-owned artifacts (code/*.py, results/*, "
            "reports/CONSTRAINT_AUDIT.json, reports/KNIFE_EDGE_SCREEN.json, reports/ROBUSTNESS_REPORT.md, "
            "reports/U3_DIGEST.json). If an upstream U2 doc merely has stale probe numbers while U3 code and results "
            "faithfully implement the model, report it as severity 'advisory' (never blocker/major) and suggest "
            "recording a reconciliation note in reports/U3_DIGEST.json.\n"
            "Status rule: if any issue has severity blocker or major, status MUST be FAIL (never PASS or ADVISORY).\n"
            "Return strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", \"summary\": \"...\", "
            "\"issues\": [{\"code\": \"...\", \"location\": \"...\", \"severity\": \"blocker|major|minor|advisory\", "
            "\"description\": \"...\", \"suggestion\": \"...\"}]}"
        )
        return self._execute_guarded_tracks(
            gate_name="u3_gate2",
            unit="U3",
            role_key="U3:judge",
            tracks=[("code_fidelity_and_handoff", prompt)],
            subject_files=subject_files,
            round_index=round_index, resume=resume,
        )

    def run_u5_judge_wave1(self, *, round_index: int = 1, resume: bool = False) -> JudgeVerdict:
        """Gate 3 Wave 1 (U5, 2 parallel read-only tracks): equation transcription and paper cross-consistency."""
        subject_files = [
            p for p in _all_work_files(self.ws)
            if p.startswith(("paper/", "reports/", "figures/registry.json", "results/registry.json"))
        ]
        schema_hint = (
            "Status rule: if any issue has severity blocker or major, status MUST be FAIL (never PASS or ADVISORY).\n"
            "Return strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", "
            "\"summary\": \"...\", \"issues\": [{\"code\": \"...\", \"location\": \"...\", "
            "\"severity\": \"blocker|major|minor|advisory\", \"description\": \"...\", \"suggestion\": \"...\"}]}"
        )
        tracks = [
            (
                "transcription_check",
                "Read-only Wave 1 audit: verify formulas and numeric values in paper/**/*.tex accurately "
                "transcribe reports/DERIVATION_LEDGER.md and reports/DATA_FREEZE.json without inventing "
                "unverified claims. Also verify evidence-to-claim scope against reports/KNIFE_EDGE_SCREEN.json, "
                "reports/ROBUSTNESS_REPORT.md, and code/problem_*.py: flag major if unidirectional "
                "perturbations are claimed as bidirectional ±, if a threshold/decision flip is omitted from stated "
                "robustness claims, or if hardcoded intervals are described as automatic data-driven detection.\n"
                "Additional mathematical & citation rigor audits:\n"
                "1. Universal-quantifier counterexamples & upper-bound rounding direction: check strong quantifier/bound "
                "claims (全部/所有/均优于/不超过/all/every/always/at most) against result tables and unrounded results/*.json; "
                "flag major on any counterexample or downward rounding that hides a bound violation (e.g., rounding 1.004 to 1.00 "
                "to claim <=1.00 is FAIL).\n"
                "2. Unlabeled strong analytic/optimality claims & proof-wording contract: audit phrases like 证明了/恒成立/无偏/全局最优 "
                "or we prove/exact/globally optimal; simulation plots/tables are NOT proofs, and heuristics/metaheuristics (GA/PSO/SA/greedy) "
                "cannot claim provable global optimality without an exact proof/bound — flag major unless backed by a verified derivation "
                "or narrowed to empirical/numerical wording.\n"
                "3. Citation semantic supportiveness: spot-check \\cite{key} sentence contexts against reports/LITERATURE_LEDGER.json's "
                "title and summary; flag major (UNSUPPORTED) ONLY on a clear topic or directional mismatch, and ignore/treat as UNVERIFIED "
                "(never penalize) when summary is missing or too brief.\n"
                "4. Falsify-before-flagging & suggestion self-verification: before reporting any omission or contradiction, grep across ALL "
                "paper/**/*.tex (including tables, captions, and footnotes) to confirm it is truly absent; NEVER invent unverified numbers or "
                "facts in suggestion.\n"
                "Ownership boundary: code/**, results/**, figures/**, and all upstream U1-U4 reports "
                "(reports/TASK_CONTRACT.json, reports/MODEL_DESIGN.md, reports/DERIVATION_LEDGER.md, "
                "reports/DERIVATION_INDEX.json, reports/DATA_FREEZE.json, reports/KNIFE_EDGE_SCREEN.json, "
                "reports/ROBUSTNESS_REPORT.md, reports/U1_DIGEST.json..U4_DIGEST.json, etc.) are READ-ONLY "
                "and locked by upstream_guard for U5; U5 CANNOT edit them. U5 can only edit paper/** and "
                "U5-owned reports (reports/AI_TOOL_USAGE.json, reports/SUBMISSION_MANIFEST.json, "
                "reports/U5_DIGEST.json). Report blocker/major ONLY for paper-side transcription/overclaiming "
                "defects fixable inside paper/** (or U5-owned reports); report findings that can ONLY be fixed "
                "inside locked upstream code/results/reports as severity advisory (suggesting truthful paper-side "
                "scope narrowing or an upstream focus_patch note where applicable).\n"
                + schema_hint,
            ),
            (
                "paper_cross_consistency",
                "Read-only Wave 1 audit: verify cross-section symbol consistency, abstract-to-body numeric agreement, "
                "and figure/table narrative consistency across paper/**/*.tex. When mechanism or force/schematic "
                "figure sources exist in figures/ (e.g. *.tex, *.py, *.html), check that their coordinate "
                "directions and equation/force/flux sign conventions match the body equations. Also check figure "
                "coverage against reports/FIGURE_PLAN.json and figures/registry.json: flag as major if "
                "approved main/P1 figures were silently omitted from paper/**/*.tex leaving a multi-question "
                "paper with almost no figures or zero quantitative result exhibits.\n"
                "Additional mathematical exposition & replicability audits:\n"
                "1. Mathematical exposition completeness (even on zero-theorem problems): verify every named sub-model or "
                "evaluation metric referenced in prose has a defining equation; optimization/ranking formulations declare "
                "decision variables, \\min/\\max objective, constraints, and tie-breaking; check dimensional/magnitude sanity "
                "across equations and reported units; verify concrete preprocessing sentinel/threshold constants and hit counts "
                "when data filtering/cleaning is claimed.\n"
                "2. Main-method cold-read replicability: mentally trace a tiny synthetic input through the main method using "
                "paper prose and equations alone; flag major on unresolved sign, direction, index, or boundary-condition "
                "ambiguity that blocks independent replication.\n"
                "3. Falsify-before-flagging & suggestion self-verification: before reporting any omission or cross-section "
                "mismatch, grep across ALL paper/**/*.tex (including tables, captions, and footnotes) to falsify it; NEVER "
                "invent unverified numbers or facts in suggestion.\n"
                "Ownership boundary: figures/** and all upstream U1-U4 reports (reports/TASK_CONTRACT.json, "
                "reports/MODEL_DESIGN.md, reports/DERIVATION_LEDGER.md, reports/DATA_FREEZE.json, "
                "reports/FIGURE_PLAN.json, reports/U1_DIGEST.json..U4_DIGEST.json, etc.) are READ-ONLY and "
                "locked by upstream_guard for U5. U5 can only edit paper/** (including paper/figures/* copies, "
                "captions and body text) and U5-owned reports (reports/AI_TOOL_USAGE.json, "
                "reports/SUBMISSION_MANIFEST.json, reports/U5_DIGEST.json). Report findings that can ONLY be "
                "fixed inside locked figures/** or locked upstream reports as severity advisory (noting the "
                "upstream discrepancy cleanly and suggesting a paper-side mitigation where applicable); report "
                "blocker/major ONLY for defects fixable inside paper/** (or U5-owned reports).\n"
                + schema_hint,
            ),
        ]
        return self._execute_guarded_tracks(
            gate_name="u5_gate3_wave1",
            unit="U5",
            role_key="U5:judge_wave1",
            tracks=tracks,
            subject_files=subject_files,
            round_index=round_index, resume=resume,
        )

    def _u5_contest_identity(self) -> tuple[str, str]:
        """Return (template, language) from the unified contest identity resolver."""
        from lib.paper_profile import resolve_contest_identity

        return resolve_contest_identity(self.ws.work_dir, project_json=self.ws.project_json, default_lang="")

    def _included_reference_paths(self, root_md: Path) -> list[str]:
        """Resolve explicit ``<!-- @include: skills/... -->`` sub-spec paths under skills_dir."""
        if not root_md.is_file():
            return []
        skills_root = self.app_paths.skills_dir.resolve()
        out: list[str] = []
        seen: set[Path] = set()
        try:
            text = root_md.read_text(encoding="utf-8")
        except OSError:
            return []
        for rel in re.findall(r"<!--\s*@include:\s*(skills/[^>\s]+\.md)\s*-->", text):
            target = (skills_root / rel.removeprefix("skills/")).resolve()
            if target in seen or not target.is_file():
                continue
            if skills_root != target and skills_root not in target.parents:
                continue
            seen.add(target)
            out.append(str(target).replace("\\", "/"))
        return out

    def _u5_mechanical_layout_context(self, *, is_en: bool) -> str:
        """Supply text-only pagination context from paper/page-map.json so Wave 2 never stalls on PDF rules."""
        page_map_path = self.ws.paper_dir / "page-map.json"
        page_info = ""
        if page_map_path.is_file():
            try:
                pm = json.loads(page_map_path.read_text(encoding="utf-8-sig"))
                spans = pm.get("spans") if isinstance(pm, dict) else None
                if isinstance(spans, list) and spans:
                    compact_spans = [
                        f"{s.get('kind')}:p{s.get('first')}-{s.get('last')}"
                        for s in spans if isinstance(s, dict)
                    ]
                    page_info = ", ".join(compact_spans[:12])
            except (OSError, ValueError):
                page_info = ""
        if is_en:
            status_note = (
                f"Current paper/page-map.json spans: [{page_info}]."
                if page_info
                else "paper/page-map.json is not finalized yet (Wave 2 runs before post-compile PDF layout verification)."
            )
            return (
                "\nScope boundary (text-only audit — NO PDF reading): "
                "PDF physical pagination (counted pages <=25, Summary fitting on physical page 1, References <=1 page, "
                "PDF metadata/fonts, margins) is verified deterministically by post-compile mechanical gates "
                "(measure_layout, mcm_pdf_preflight, publication), NOT by this Wave 2 audit. "
                + status_note
                + " NEVER return UNVERIFIED merely because you cannot open PDFs; audit the LaTeX and JSON/Markdown "
                "text artifacts under paper/ and reports/ directly.\n"
            )
        status_note = (
            f"当前 paper/page-map.json 分页快照：[{page_info}]。"
            if page_info
            else "当前尚未生成最终 paper/page-map.json（Wave 2 在终验排版之前执行）。"
        )
        return (
            "\n范围边界（仅审文本源码，禁读 PDF）："
            "PDF 物理分页与版式指标（摘要 ≤1 页、正文 ≤30 页、页边距/字体/元数据）由后续编译与机械终验门禁"
            "（measure_layout / publication / pdf_fonts）确定性核验，不由本轮文本审稿承担。"
            + status_note
            + " 严禁因无法打开 PDF 而返回 UNVERIFIED，请直接基于 paper/ 与 reports/ 下的文本文件给出结论。\n"
        )

    def run_u5_judge_wave2(self, *, round_index: int = 1, resume: bool = False) -> JudgeVerdict:
        """Gate 3 Wave 2 (U5, fresh read-only): style, compliance, and presentation bound to subject_digest."""
        subject_files = [p for p in _all_work_files(self.ws) if p.startswith(("paper/", "reports/", "figures/registry.json"))]
        template, language = self._u5_contest_identity()
        if language == "en" or template in ("mcm", "apmcm"):
            from lib.paper_profile import normalize_template_id

            norm_tpl = normalize_template_id(template or "mcm").strip().lower()
            if norm_tpl in ("icm", "mcm/icm", "mcm_icm", "mcm-icm", "mcm_en", "en/mcm") or "/" in norm_tpl or "\\" in norm_tpl or ".." in norm_tpl:
                norm_tpl = "apmcm" if "apmcm" in norm_tpl else "mcm"
            craft_file = self.app_paths.skills_dir / "_references" / "english_writing_craft.md"
            craft_ref = str(craft_file.resolve()).replace("\\", "/") if craft_file.is_file() else "skills/_references/english_writing_craft.md"
            craft_sub_refs = self._included_reference_paths(craft_file)
            guide_file = self.app_paths.contest_template_dir(norm_tpl or "mcm") / "writing_guide.md"
            guide_ref = str(guide_file.resolve()).replace("\\", "/") if guide_file.is_file() else "templates/<contest>/writing_guide.md"
            permitted_refs = ", ".join([craft_ref, guide_ref, *craft_sub_refs])
            outline_block = ""
            if str(norm_tpl or "mcm").lower() == "mcm":
                try:
                    from lib.paper_structure.outline import load_outline
                    oo = load_outline(self.ws.root) or load_outline(self.ws.work_dir)
                except Exception:
                    oo = None
                if oo:
                    outline_block = (
                        "\nAuthoritative outline.json contract (read paper/outline.json for full details): "
                        + json.dumps(oo, ensure_ascii=False) + "\n"
                    )
            is_apmcm = norm_tpl == "apmcm"
            ref_style_rule = (
                "for references advise one consistent style (prefer IEEE/APA, while official APMCM [M]/[J] tags are NOT a hard error when consistent)"
                if is_apmcm
                else "no GB/T [J]/[M] reference style — strictly ban [J]/[M] tags and provide an IEEE/APA replacement example"
            )
            write_e10_ref_rule = (
                "consistent reference style (prefer IEEE/APA; official APMCM [M]/[J] tags are acceptable when consistent — do NOT flag as major/blocker), closed citations, AI disclosure consistent with AI_TOOL_USAGE.json (not NumPy/MATLAB). "
                if is_apmcm
                else "consistent English style (strictly ban GB/T [J]/[M] tags with an IEEE/APA replacement example), closed citations, AI disclosure consistent with AI_TOOL_USAGE.json (not NumPy/MATLAB). If References exceed 1 page label as project policy References <=1 page, not official COMAP rule. "
            )
            mcm_structure_and_story_block = (
                ""
                if is_apmcm
                else (
                    "For MCM, paper/outline.json is the structure contract: accept v2 thematic model_chapters (2-4 thematic chapters covering 100% of covers_tasks) "
                    "as well as legacy tasks, respect assumptions_notations_layout='merged_section' (Assumptions and Notations combined in Section 2 is valid — never demand a separate Section 3 when merged), "
                    "and respect requested_documents and task recipes rather than a rigid 7-step chain or boilerplate subsections. "
                    "MCM per-phase page budgets (checked mechanically on PDF; keep text scope proportionate): TOC <=1p, front matter <=5.0p (target 2.8-4.2p), "
                    "core modeling >=45% floor (O-award benchmark 55%-66% of body), standalone sensitivity <=2.2p (<=3.0p if explicit prompt task), evaluation/conclusions <=2.2p (target 1.2-1.8p). "
                    "Evaluate MCM storytelling craft: Deductive BLUF (bottom-line-up-front lead claims), Named Framework (cohesive named architecture tying thematic chapters), "
                    "Intuition-Before-Math (plain-English mechanism intuition before equations), Ground-Truth Cross-Check (anchoring outputs to empirical/historical benchmarks), "
                    "and Policy Leverage (quantified decision levers and action priorities). "
                )
            )
            prompt = (
                f"Read-only Wave 2 semantic and craft audit of paper/**/*.tex for an English {template or 'MCM/ICM'} paper "
                f"against {craft_ref} (and its linked english/*.md chapter specs) and {guide_ref}. "
                f"Permitted read-only reference files outside work/ (only these exact rubric/guide paths): {permitted_refs}. "
                "Do not request changes to verified frozen numbers; do NOT apply Chinese-contest rules "
                f"(no n+2 paragraph count or n+2 labels, no 针对问题N wording, {ref_style_rule}). "
                "Official compliance (text-verifiable items here; physical PDF pagination/metadata are checked by mechanical gates): "
                "English-only and anonymous (Team # signature only, no school/author names), zero formulas in deliverable documents, "
                "Report on Use of AI placed after References/Appendices. "
                + ("" if is_apmcm else "Project policies (label as project policy, never COMAP official rules): References <=1 page for MCM (checked mechanically), Contents kept by default. ")
                + mcm_structure_and_story_block
                + "Mechanical heading checks are ALREADY enforced by gates; "
                "do NOT repeat mechanical lint/structure findings — focus on semantics, argument quality and evidence."
                + self._u5_mechanical_layout_context(is_en=True)
                + outline_block +
                "Audit dimensions (cite exact file, section name and quote the original sentence or outline field for EVERY issue; never give a verdict without quoted evidence):\n"
                "1. WRITE-E-01 Direct-English integrity: idiomatic direct English (no translationese like based on this basis, can be able to, more better, reflects the rationality of), "
                "no placeholders/TODO/Chinese text, no internal workflow words (workbook, ledger, repair ticket). Major ONLY for substantive untranslated or placeholder content.\n"
                "2. Title & heading semantic fit: Paper Title specific (object + method/insight, matches outline.chosen_title and Summary), no generic A Comprehensive Study of or acronym soup; "
                "each thematic model_chapter/task \\section title names its model/object (not generic Model Development); subsections carry content meaning matching the task recipe. "
                "Respect mixed recipes and v2 thematic model_chapters in outline.json; do NOT demand recipe steps a chapter legitimately omits or merges.\n"
                "3. WRITE-E-02 Summary quality (semantic): Deductive BLUF with concrete opening tension (not generic rapid-development cliche); each task/chapter covered with Named Framework/model BEFORE quantified results "
                "(unit, scope/baseline) and a judgment; validation/sensitivity numbers and closing boundary/practical value; model names consistent with body. "
                "Missing task claim or no quantified result = major; word count outside ~380-480, extra bolding or phrasing = minor/advisory (never major).\n"
                "4. WRITE-E-03 assumption-evidence adjacency: each assumption gives reason in same/next sentence (data/mechanism/magnitude) and is used in model equations; no empty data-are-accurate assumptions; "
                "accept merged Assumptions and Notations when outline.assumptions_notations_layout='merged_section'.\n"
                "5. WRITE-E-04 recipe-faithful argument chain (NOT fixed 7 steps): judge each chapter/task by ITS recipe in outline.json — Intuition-Before-Math before formal equations, problem/variables clarity, model choice reason (vs simpler/heavier alternatives), "
                "equations with intuition and immediate where-symbol definitions, solver/scale/tolerance/residual/feasibility verification adapted to task (analytic/closed-form models need no iterative tolerances), "
                "Ground-Truth Cross-Check against empirical/benchmark data, results with value+unit+baseline+scope+mechanism, and explicit Policy Leverage / task takeaway answering 100% of covers_tasks. Missing task answer or core model explanation = major; phrasing or Firstly = minor/advisory.\n"
                "6. WRITE-E-06 results and figures/tables: readout with number/unit/implication (not bare pointer); distinguish percent vs percentage points and estimated vs observed; "
                "empty claims (good accuracy, strong robustness, excellent performance) without same-sentence numbers = minor (major only if central conclusion has zero evidence).\n"
                "7. WRITE-E-07 sensitivity & error analysis: perturbation range with reason, quantified change, mechanism/threshold, decision boundary/consequence; distinguishes numerical error, estimation error and decision robustness (small residual alone != policy robustness); failure regimes reported honestly.\n"
                "8. WRITE-E-08 evaluation: strengths evidence-linked (NEVER require strengths count > limitations count — explicitly forbidden); limitations mechanism->consequence/scope->mitigation, no due to time constraints; further discussion concrete.\n"
                "9. WRITE-E-09 deliverable documents (when in outline/TASK_CONTRACT): right document type and audience, actionable actor/threshold/timeline/cost/KPI/rollback, numbers consistent with body, anonymous Team #. Formula presence = blocker; wrong audience = major.\n"
                f"10. WRITE-E-10 references, appendix code hygiene & AI report: {write_e10_ref_rule}"
                "Appendix code listings (including paper/code-listings.tex) MUST include ONLY core modeling/solver scripts; flag major if internal gate/audit/verification scripts (validate_results.py, audit_constraints.py, knife_edge*.py, compute_receipts.py, register_metrics.py, freeze_results.py, check_robustness.py, verify_freeze.py) are listed in the appendix.\n"
                "11. De-AI evidence rubric (minor/advisory only): repetitive paragraph-end summaries, contrast overuse or dense bolding — NEVER flag words like delve/robust/only on their own.\n"
                "Falsify-before-flagging & suggestion self-verification: before reporting any omission or missing discussion, grep ALL paper/**/*.tex files (including tables, captions, and adjacent sections) to verify it is genuinely absent; NEVER fabricate unverified numbers, citations, or facts in suggestion.\n"
                "Severity calibration (STRICT): blocker/major ONLY for high-confidence official-rule violations, missing task answers, falsified/unverified citations or numbers, Summary lacking task/quantified results, "
                "deliverable document order/anchor/audience errors or unrequested Memo residue, internal gate/audit scripts embedded in appendix listings, or core equations unexplained. Use minor/advisory for word counts, paragraph length, formula trailing punctuation, Firstly, passive voice, bolding counts, phrasing — style items must NEVER be marked major. "
                "Every issue MUST include evidence_quote (verbatim sentence or outline field) proving the defect; otherwise omit it.\n"
                "Return strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", \"summary\": \"...\", "
                "\"issues\": [{\"code\": \"WRITE-E-xx\", \"location\": \"file:section/line\", \"severity\": \"blocker|major|minor|advisory\", "
                "\"evidence_quote\": \"verbatim quote from paper/outline\", \"description\": \"...\", \"suggestion\": \"...\"}]}"
            )
        else:
            craft_file = self.app_paths.skills_dir / "_references" / "writing_craft.md"
            craft_ref = str(craft_file.resolve()).replace("\\", "/") if craft_file.is_file() else "skills/_references/writing_craft.md"
            craft_sub_refs = self._included_reference_paths(craft_file)
            permitted_refs = ", ".join([craft_ref, *craft_sub_refs])
            plan_file = self.ws.paper_dir / "paper-plan.json"
            plan_ref = "paper/paper-plan.json"
            plan_summary = ""
            if plan_file.is_file():
                try:
                    _pp = json.loads(plan_file.read_text(encoding="utf-8-sig"))
                    _compact = [
                        {
                            "no": p.get("no"), "title": p.get("title"), "type": p.get("type"),
                            "deliverables": p.get("deliverables"),
                            "nodes": [(s.get("node"), s.get("title")) for s in (p.get("sections") or []) if isinstance(s, dict)],
                            "validation_owner": p.get("validation_owner"),
                        }
                        for p in (_pp.get("problems") or []) if isinstance(p, dict)
                    ]
                    plan_summary = (
                        "\nPaper-plan summary (verify against file): \n"
                        + json.dumps(
                            {
                                "modeling_layout": _pp.get("modeling_layout"),
                                "validation_layout": _pp.get("validation_layout"),
                                "appendix_mode": _pp.get("appendix_mode"),
                                "shared_base": _pp.get("shared_base"),
                                "problems": _compact,
                                "global_validation": _pp.get("global_validation"),
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
                except Exception:
                    plan_summary = "\n(Warning: paper-plan.json exists but could not be parsed for inline summary; read it directly.)\n"
            prompt = (
                f"Read-only Wave 2 audit of paper/**/*.tex against {craft_ref} (and its linked writing/*.md chapter specs) "
                f"and the per-paper contract {plan_ref} (read it too). "
                f"Permitted read-only reference files outside work/ (only these exact rubric/guide paths): {permitted_refs}. "
                "Do not request changes to verified frozen numbers. "
                "Official CUMCM 2026 rules win over everything: abstract <=1 page, main body PDF (incl. AI statement before references) <=30 pages, "
                "default 2026 appendix_mode='external_supporting' keeps 0 embedded appendix pages (code/detail tables/AI details in supporting materials) "
                "while 'embedded' mode remains supported for legacy/derived contests; AI statement is ALWAYS mandatory before references using official wording. "
                "paper-plan.json governs flexible modeling_layout ('unified_section' or 'per_problem_sections') and validation_layout ('inline', 'standalone_compact', or 'hybrid'), "
                "and each problem's internal content nodes (NOT fixed 4 or 5 subsections). "
                "Target phase budgets: front matter <=5.0p, core modeling >=58% of body, standalone check <=2.5p (<=2 tables & <=2 figures), evaluation <=1.3p. "
                "NEVER pad with fluff, deterministic CV=0 reruns, or internal audit jargon (刀刃快筛/保守探针/治理性陈述/生产口径/报送结果)."
                + self._u5_mechanical_layout_context(is_en=False)
                + plan_summary +
                "Report every defect with code, location, description and suggestion:\n"
                "- WRITE-04/05/06/07/18 abstract: inductive Method-First -> Exact Results structure ('总-分(-总)'); "
                "must fit on ONE page (hard rule); each problem has a named method + 1-2 quantified results with unit/scope + conclusion "
                "(missing quantified result = major/blocker); flexible label (针对/对于问题N, 问题N) accepted; no formulas/figures/tables/ "
                "citations/cross-references/见正文; ending states validation and validity conditions/scope (允许“在…条件下成立”) without "
                "self-negating 时间有限/主要局限/笼统不足/失败; restrained bolding, no whole-sentence bold; "
                "keywords 4-6 (soft), no generic 数学建模/优化; watch for unescaped '%' truncating sentences (WRITE-22 blocker).\n"
                "- WRITE-01/02/03 formulas: lead-in sentence ending with colon/definition verb, numbered display equation with NO trailing "
                "punctuation, immediate 其中/式中 paragraph defining new symbols; state solver/algorithm parameters actually used "
                "(do NOT demand a random seed or step size for closed-form, analytic or pure evaluation problems).\n"
                "- WRITE-09/10/11 language: pure academic engineering Chinese (no colored callout bloat); every judgment backed by number/citation/reason; "
                "no empty adjectives (效果良好/表现优异); no 众所周知/不难发现/显而易见/首先…其次…最后; no workflow or audit jargon "
                "(工作簿/模板列/台账/返修/门禁/管线/刀刃快筛/保守探针/治理性陈述/生产口径/报送结果); no defensive self-talk (时间有限/受条件限制).\n"
                "- WRITE-12/13 figures/tables: each cited BEFORE its figure/table block and supported by one claim with number/mechanism/magnitude "
                "(not a bare pointer); captions short noun phrases (figure below, table above) — flag mechanical '(表1 格式)' suffixes in table captions; "
                "three-line tables without vertical rules; keep high-value core figures in main body; units/readable axes/grayscale >=8pt.\n"
                "- WRITE-14 analysis: each problem covers deliverable, difficulty/feature, route choice with reason and input/output interface; "
                "concise length (~150-320 chars per problem, >340 warn, >480 FAIL, total <=1.8p); trailing 2.(N+1) subsection is optional; "
                "no duplicated '具体分析' inside 5_problemN.tex; roadmap figure is recommended (not mandatory) and if used appears once.\n"
                "- WRITE-15 assumptions/symbols: assumptions 3-8 load-bearing items, <=260 chars each (>180 warn), total <=1 page, "
                "with concrete restriction + natural 依据/理由 + effect if relaxed, cited in body; symbol table 3 columns (symbol/meaning/unit), dimensionless —, "
                "grouped logically, unique symbols.\n"
                "- WRITE-17 modeling/solving (plan-driven, inductive method->derivation->results): for each problem in paper-plan.json check that 5_problemN.tex "
                "heading matches plan.title ('问题N：<method/model>') at \\section (per_problem_sections) or \\subsection (unified_section), NOT generic 问题N的模型的建立和求解; "
                "node headings match plan.sections exactly in order, with no extra undeclared subsections and no legacy fixed 具体分析/模型准备/模型建立/模型求解/结果分析. "
                "Content nodes follow preprocessing→formulation→solution→results→validation: formulation has equations and symbol explanations (MUST exist); "
                "solution gives algorithm/params/stopping or step-by-step derivation; results gives exact precision numbers with units + table/figure + physical interpretation "
                "and an explicit closing answer to EVERY item in plan.deliverables (missing deliverable answer = major/blocker). Never demand word quotas per subsection.\n"
                "- WRITE-16 references/AI statement: citation closure with LITERATURE_LEDGER.json, GB/T 7714, 5-15 refs soft range; AI tool "
                "bibitem matches AI_USAGE_FACTS.json developer; AI statement role ALWAYS enabled (cannot be disabled), placed BEFORE references, "
                "title 'AI工具使用声明', official sentence pattern ('本参赛队在竞赛过程中使用了AI工具，主要用于【简要用途】，详细使用情况见支撑材料' or the "
                "no-AI sentence); standalone AI工具使用详情.pdf generated via python -m lib.validators.make_ai_tools_pdf.\n"
                "- WRITE-19 validation (type-aware, compact anti-bloat cap <=2.5p AND <=2 tables & <=2 figs): respect validation_layout ('inline' omits 6_check.tex; "
                "'standalone_compact'/'hybrid' keeps 6_check.tex <=2.5p and <=2 tables/figs). Whole paper needs >=2 distinct quantitative validation methods matched to problem type "
                "(optimization: feasibility/cost reconciliation/baseline/perturbation — NEVER force R²/MAPE/Ljung-Box; prediction: out-of-sample error/residuals REQUIRED; "
                "evaluation: weight perturbation/rank stability; mechanism/simulation: grid/step convergence/conservation/dimensional checks). "
                "Perturbation magnitude follows data basis (no forced ±20%); flag major on vacuous deterministic CV=0/10-rerun filler, duplicating Ch5 tables, or exceeding 2.5p.\n"
                "- WRITE-20 evaluation/appendix/compliance: crisp evaluation <=1.3p (target 0.5-0.9p): strengths 2-4 with numeric evidence, weaknesses 1-3 "
                "(ignored mechanism→bias direction/scope→fix, never 时间有限), concise extensions 1-2; in 2026 appendix_mode='external_supporting' main PDF has 0 embedded appendix pages "
                "and code/details live in supporting materials; in 'embedded' mode appendix includes ONLY concise core modeling/solver source code in Chinese (NEVER internal audit/gate scripts "
                "such as validate_results.py, audit_constraints.py, knife_edge*.py, compute_receipts.py, register_metrics.py, freeze_results.py, check_robustness.py, verify_freeze.py); "
                "materials list matches support package; no placeholders/TODO/workflow traces.\n"
                "- OPTIONAL PACKAGES: user selection means enabled for organic use; encourage using high-value enabled macros where content fits "
                "(e.g. \\corebox, algorithm2e, siunitx, \\notedtable, tcolorbox), flag forced/unnecessary niche package use that adds no clarity.\n"
                "Do not repeat mechanical prose_lint findings unless still present; do not invent numeric inconsistencies.\n"
                "先证伪再报错与建议自检：报出任何“漏写/缺失”前必须先用 Grep 通查全部 paper/**/*.tex（含表格、表注、图注与相邻章节）确认确实缺失；严禁在 suggestion 中编造未经核实的数值、文献或事实。\n"
                "Status rule: if any issue has severity blocker or major, status MUST be FAIL (never PASS or ADVISORY)."
                "\nReturn strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", \"summary\": \"...\", "
                "\"issues\": [{\"code\": \"WRITE-xx\", \"location\": \"...\", \"severity\": \"blocker|major|minor|advisory\", "
                "\"description\": \"...\", \"suggestion\": \"...\"}]}"
            )
        return self._execute_guarded_tracks(
            gate_name="u5_gate3_wave2",
            unit="U5",
            role_key="U5:judge_wave2",
            tracks=[("style_compliance", prompt)],
            subject_files=subject_files,
            round_index=round_index, resume=resume,
            allow_rebuttals=True,
        )
