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
    "Current directory is work/. Resolve work/ paths from here without repeating the prefix.\n"
    "Use Read, Grep and Glob only. Shell commands and writes are unavailable. "
    "Use reports/TASK_CONTRACT.json for the problem statement and constraints. "
    "Do not open PDFs or binary source files. Review the text artifacts for your assigned track. "
    "Read each required range once. Reopen it only to resolve a concrete discrepancy. "
    "Cite the location and evidence for each failure. If evidence is insufficient return UNVERIFIED. "
    "A FAIL requires a nonempty issues array with a concrete location and correction. "
    "Return the verdict once the checks are complete.\n"
)

_U2_SCHEMA = (
    "Status rule: if any issue has severity blocker or major, status MUST be FAIL (never PASS or ADVISORY).\n"
    "Return strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", "
    "\"summary\": \"...\", \"issues\": [{\"code\": \"...\", \"location\": \"...\", "
    "\"severity\": \"blocker|major|minor|advisory\", \"description\": \"...\", \"suggestion\": \"...\"}]}"
)
_U2_TRACKS = [
    (
        "proof_counterexample",
        "Read-only audit of U2 mathematical derivations and proofs in work/reports/DERIVATION_LEDGER.md "
        "and DERIVATION_INDEX.json. Check step validity and seek counterexamples. Cite exact eq_ids.\n"
        + _U2_SCHEMA,
    ),
    (
        "task_mechanism",
        "Read-only audit of U2 model formulation in work/reports/MODEL_DESIGN.md and work/reports/MODEL_PROBES.json "
        "against work/reports/TASK_CONTRACT.json for problem fidelity, constraints, and physical soundness. "
        "Check assumption rigor: (1) where problem statements leave discretization/input-hold (e.g., ZOH vs linear "
        "interpolation), filtering order, or boundary/contact/restitution mechanisms unspecified yet influential, verify "
        "MODEL_PROBES.json compares >=2 candidate formulations with physical/data justification rather than locking an "
        "untested initial choice; (2) if a probe shows domain overshoot or conservation anomalies, verify U2 checked "
        "input discretization, conservation/impulse balance, signs, and initial conditions before adding ad-hoc "
        "clamping or unprovided physical parameters; (3) flag major when a main answer depends heavily on an unprovided "
        "parameter without conditional framing.\n"
        + _U2_SCHEMA,
    ),
    (
        "cross_question_symbols",
        "Read-only audit of cross-question symbol consistency, time windows, units, and innovation "
        "feasibility across U2 modeling files. Cross-check work/reports/U2_DIGEST.json against "
        "work/reports/models/q*.md, work/reports/models/shared_assumptions.md, "
        "work/reports/models/shared_symbols.md, work/reports/MODEL_DESIGN.md and "
        "work/reports/MODEL_PROBES.json. Report contradictory conclusions with both locations.\n"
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
        timeout_s: int = 3_600,
        effort_override: str = "",
    ) -> TrackResult:
        prompt = READ_ONLY_PROMPT + prompt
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
                timeout_s=timeout_s,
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
                by_track[name] = run_track(name, prompt)
            # Retry malformed/self-contradictory verdicts across U2/U3/U5 (even if multiple tracks
            # hit _CONFLICT in the same round). For P1-38, allow a single-track non-outage
            # request failure or unparseable verdict to retry once even when another track already
            # returned verified_failure, while keeping provider-wide 429/5xx/multi-track outages
            # capped so we do not amplify an outage.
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
                        and (message == "Model request failed." or "empty reply" in (message or "").lower())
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
                    if self.cancel_event and self.cancel_event.is_set():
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
                    len(request_failures) == 1
                    and runtime_error_tracks == 1
                    and not (self.cancel_event and self.cancel_event.is_set())
                ):
                    name, prompt = request_failures[0]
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
            "Verify every eq_id in work/reports/DERIVATION_INDEX.json matches its actual implementation in "
            "work/code/*.py and verify cross-question outputs/magnitudes in work/results/registry.json.\n"
            "Also audit U3-owned verification and solver rigor:\n"
            "1. Validator rigor (work/results/validation-spec.json and custom validator scripts in work/code/): flag "
            "as major if the validator hardcodes a current-model numerical phenomenon (not a problem requirement) as a "
            "pass condition, skips independent recomputation of primary trajectories/objectives from raw inputs (e.g. "
            "only checks algebraic identities or trusts saved solver arrays), or lacks a negative/mutation self-check.\n"
            "2. Anti-hardcoding (work/code/problem_*.py): for detection, segmentation, or time/space localization tasks, "
            "flag as major if official solver outputs hardcode fixed intervals/indices discovered during exploration "
            "instead of detecting boundaries from data and passing shift/permutation invariance checks.\n"
            "3. Perturbation & threshold fidelity (knife-edge scripts and reports/KNIFE_EDGE_SCREEN.json): verify "
            "declared percentage perturbations match actual scale factors (e.g. -5% uses 0.95, never 1/1.05), "
            "bidirectional claims test both signs, and any qualitative threshold/classification flip is disclosed "
            "with a narrowed scope_note.\n"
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
                "Read-only Wave 1 audit: verify formulas and numeric values in work/paper/**/*.tex accurately "
                "transcribe work/reports/DERIVATION_LEDGER.md and work/reports/DATA_FREEZE.json without inventing "
                "unverified claims. Also verify evidence-to-claim scope against work/reports/KNIFE_EDGE_SCREEN.json, "
                "work/reports/ROBUSTNESS_REPORT.md, and work/code/problem_*.py: flag major if unidirectional "
                "perturbations are claimed as bidirectional ±, if a threshold/decision flip is omitted from stated "
                "robustness claims, or if hardcoded intervals are described as automatic data-driven detection.\n"
                + schema_hint,
            ),
            (
                "paper_cross_consistency",
                "Read-only Wave 1 audit: verify cross-section symbol consistency, abstract-to-body numeric agreement, "
                "and figure/table narrative consistency across work/paper/**/*.tex. When mechanism or force/schematic "
                "figure sources exist in work/figures/ (e.g. *.tex, *.py, *.html), check that their coordinate "
                "directions and equation/force/flux sign conventions match the body equations.\n"
                "Ownership boundary: work/figures/** is U4-owned and locked by upstream_guard for U5. U5 can only edit "
                "work/paper/** (including paper/figures/* copies, captions and body text). Report findings that can "
                "ONLY be fixed inside work/figures/** as severity advisory with a concrete paper-side mitigation "
                "(local paper/figures patch, caption/text note); report blocker/major only for defects fixable "
                "inside work/paper/** or work/reports/**.\n"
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
        """Return (template, language) from paper structure or workspace profile."""
        template = language = ""
        paths = [
            self.ws.paper_dir / "structure.json",
            self.ws.task_contract_json,
            self.ws.project_json,
            self.ws.root / "runtime" / "effective_profile.json",
        ]
        for path in paths:
            try:
                data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            profile = data.get("contest_profile") if isinstance(data.get("contest_profile"), dict) else data
            if not template:
                template = str(profile.get("template") or profile.get("contest_id") or "").strip()
            if not language:
                language = str(profile.get("language") or profile.get("lang") or "").strip()
            if template and language:
                break
        if not language and template in ("mcm", "apmcm"):
            language = "en"
        return template, language

    def run_u5_judge_wave2(self, *, round_index: int = 1, resume: bool = False) -> JudgeVerdict:
        """Gate 3 Wave 2 (U5, fresh read-only): style, compliance, and presentation bound to subject_digest."""
        subject_files = [p for p in _all_work_files(self.ws) if p.startswith(("paper/", "reports/", "figures/registry.json"))]
        template, language = self._u5_contest_identity()
        if language == "en" or template in ("mcm", "apmcm"):
            craft_file = self.app_paths.skills_dir / "_references" / "english_writing_craft.md"
            craft_ref = str(craft_file.resolve()).replace("\\", "/") if craft_file.is_file() else "skills/_references/english_writing_craft.md"
            guide_file = self.app_paths.contest_template_dir(template or "mcm") / "writing_guide.md"
            guide_ref = str(guide_file.resolve()).replace("\\", "/") if guide_file.is_file() else "templates/<contest>/writing_guide.md"
            prompt = (
                f"Read-only Wave 2 audit of work/paper/**/*.tex for an English {template or 'MCM/ICM'} paper "
                f"against {craft_ref} and {guide_ref} (read both first). Do not request changes to verified frozen numbers. "
                "Apply English-contest rules only; do NOT apply Chinese-contest rules (no n+2 paragraph count, no "
                "针对问题N labels, no Chinese GB/T formatting).\n"
                "Report every defect with code (WRITE-E-xx), location, description and suggestion:\n"
                "- WRITE-E-01 direct-English integrity: paper-facing text must be idiomatic academic English written "
                "directly from equations/numbers, not a Chinese draft translated; flag Chinese residue, placeholder "
                "text/TODO, translationese or Chinglish (e.g. based on this basis, can be able to, more better, partial "
                "people, reflects the rationality of our model, did sensitivity analysis, are =), and process vocabulary "
                "(workbook/ledger/template column/pipeline/gate/repair ticket).\n"
                "- WRITE-E-02 Summary Sheet: fits on page 1 as a standalone page; target ~380-480 words (flag clearly "
                "short/long or overflow); concrete problem tension and framework opening (not 'With the rapid "
                "development...' or 'This paper will solve...'); each top-level task has method before quantified "
                "results with units/scope/baseline and a judgment; reason/mechanism for model choice; validation or "
                "sensitivity with actual numbers; closing boundary/limitation and practical value (not outlook); no "
                "equations/figures/tables/citations; at most 3 bold items per paragraph; 3-6 keywords.\n"
                "- WRITE-E-03 assumption-evidence adjacency: every assumption gives its reason in the same or next "
                "sentence (data evidence, mechanism, or magnitude), scope/where used, and is referenced in the body; "
                "no empty assumptions such as 'data are accurate'.\n"
                "- WRITE-E-04 model reasoning and task closure: each top-level task is a closed chain (problem "
                "decomposition, data/parameter provenance, model selection reason, equations+intuition, solution and "
                "verification, results with baseline, task takeaway); adapted literature models state why chosen, what "
                "changed, added value, and notation adaptation; baselines compared on identical splits/constraints.\n"
                "- WRITE-E-05 equations/notations: lead-in sentence ending with a colon, no trailing punctuation on "
                "display equations, immediate 'where ...' paragraph defining new symbols, equations cited by number; "
                "symbol table has units; no unsupported proof/optimality claims (feasible vs best found vs proven optimal).\n"
                "- WRITE-E-06 results, figures and tables: every figure/table cited by number and followed by a readout "
                "(trend/number + unit + implication), not a bare pointer; captions short noun phrases; appendix cited "
                "from body; distinguish percent vs percentage points, estimated vs observed; delete empty claims "
                "('good accuracy', 'very robust', 'excellent performance', 'obviously') unless quantified.\n"
                "- WRITE-E-07 sensitivity and error analysis: realistic perturbation range with reason -> quantified "
                "output/decision change -> mechanism/threshold -> decision consequence and validity boundary; separate "
                "numerical/estimation error analysis; not merely 'we did sensitivity analysis and the model is robust'.\n"
                "- WRITE-E-08 evaluation: strengths are 3-5 evidence-linked items with count greater than limitations; "
                "each limitation states neglected mechanism, consequence/scope, and mitigation/extension; no apology "
                "or 'due to time constraints'; further discussion is a concrete extension.\n"
                "- WRITE-E-09 memo/letter (when required): zero formulas, decision-ready actions with actor/threshold/"
                "timeline/costs/KPIs, numbers consistent with Summary/body, anonymous signature Team #...; if required "
                "and missing, flag blocker.\n"
                "- WRITE-E-10 structure, references and compliance: 2-3 heading levels; MCM Summary page 1 + required "
                "Contents page 2 + continuous page numbering + Report on Use of AI after counted pages, or APMCM "
                "Summary page 1 + Contents page 2 + body <=25 pages + standalone AI statement if required; references "
                "verified (8-12, consistent style, in-text citations closed); anonymous; calibrated verb strength; "
                "passive voice and 'we' are allowed; 'Firstly' and scope words ('only/limited') are not banned.\n"
                "- WRITE-E-11 LaTeX typesetting: three-line tables with no vertical rules; siunitx units and "
                "decimal-aligned numeric columns; table captions above tables and figure captions below figures; "
                "no bare/placeholder captions; vector plots/diagrams preferred over screenshots; algorithms state "
                "Input/Output with numbered steps and code listings have captions; at most 2-3 callout boxes; no "
                "font/margin shrinking to fit pages. Flag clear rule/readability defects (minor/advisory for taste).\n"
                "Only flag findings supported by the paper text; cite file and line. Do not invent numeric "
                "inconsistencies (Wave 1 handles numbers). Use major/blocker for official-rule violations, missing "
                "required content, unsupported claims, or missing task answers; soft density targets are minor/advisory.\n"
                "Do not repeat mechanical prose_lint findings unless still present.\n"
                "Status rule: if any issue has severity blocker or major, status MUST be FAIL (never PASS or ADVISORY)."
                "\nReturn strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", \"summary\": \"...\", "
                "\"issues\": [{\"code\": \"WRITE-E-xx\", \"location\": \"...\", \"severity\": \"blocker|major|minor|advisory\", "
                "\"description\": \"...\", \"suggestion\": \"...\"}]}"
            )
        else:
            craft_file = self.app_paths.skills_dir / "_references" / "writing_craft.md"
            craft_ref = str(craft_file.resolve()).replace("\\", "/") if craft_file.is_file() else "skills/_references/writing_craft.md"
            prompt = (
                f"Read-only Wave 2 audit of work/paper/**/*.tex against {craft_ref} "
                "(read it first). Do not request changes to verified frozen numbers. "
                "Apply the CUMCM writing map rules: 11-block skeleton, model building/solving 65%, abstract 30-second test, "
                "per-question four-part chain, evidence-first expression.\n"
                "Report every defect with code, location, description and suggestion:\n"
                "- WRITE-04/05/06/07/18 abstract: paragraph count = n+2 (opening, one per problem starting 针对问题N, final "
                "evaluation/boundary/value); 600-900 chars and MUST fit on one page; each problem paragraph has a named method, "
                "1-2 quantified results with unit/scope/baseline, a conclusion, and at least one bold key number; no formulas, "
                "figures, tables, citations or cross-references; no limitation/failure wording; at most 3 bold items per "
                "paragraph; keywords 4-6 (object→model→algorithm), no generic 数学建模/优化; no 见正文.\n"
                "- WRITE-01/02/03 formulas: lead-in sentence ending with colon/definition verb, equation immediately follows "
                "without blank line, numbered, no trailing punctuation, immediate 其中/式中 paragraph defining every new symbol; "
                "solver, step size, max iterations/generations and random seed stated.\n"
                "- WRITE-09/10/11 language: every judgment backed by number/citation/reason; no empty adjectives "
                "(效果良好/表现优异/较为理想); no 众所周知/不难发现/显而易见/首先…其次…最后/综上所述; no workflow or implementation "
                "vocabulary (工作簿/模板列/台账/返修/管线); AI-phrase thresholds (由此可见≤2, 值得注意的是≤1, 因此≤5/千字, 此外≤3/千字, "
                "不仅…而且≤1); no 我们认为/本文认为; no defensive self-talk.\n"
                "- WRITE-12/13 figures/tables: each referenced before readout and supported by one claim with number/mechanism/"
                "magnitude (not a bare pointer); captions short noun phrases with figure caption below and table caption above; "
                "caption formula 图 N: 动作/结果+对象+(条件); no vertical rules; units/readable axes/grayscale ≥8pt.\n"
                "- WRITE-14 analysis: each problem covers feature→2-3 candidate comparison→selection reason→progression/IO with "
                "next problem; 200-300 chars (compact to 180-220 when template caps 5 lines); no equations/results; roadmap figure "
                "placed per template and introduced by one sentence; innovation items 3-6 lines with one key number.\n"
                "- WRITE-15 assumptions/symbols: assumptions 4-8, each has short name, concrete restriction, reason (which "
                "equation/algorithm) and effect if relaxed, cited in body; no conditions already given by the problem and no empty "
                "assumptions; symbol table 3 columns (symbol/meaning/unit), dimensionless uses —, ordered decision→parameter→set, "
                "≤15 rows, every symbol unique and defined at first use, i/t/j/k conventions and no Chinese subscripts.\n"
                "- WRITE-17 modeling/solving: per problem four subsections (objective/variables→constraints/equations→solving "
                "algorithm→results); task-type content (mechanism source, optimization variables/constraints/plan table, "
                "evaluation metrics/split/error, data processing chain); results use observation→explanation→implication with bold "
                "core number + figure/table + 1-2 interpretation sentences; each problem ends by answering the required deliverable.\n"
                "- WRITE-16 references: citation closure, GB/T 7714 entries with authors/venue/year, 5-15 refs with ≥60% journals "
                "for Chinese contests, model classics separated, AI tool entry present; AI statement (100-180 chars, third person "
                "本参赛队, before references, ordered resources/ideas→data/program→validation/writing, traceable to "
                "AI工具使用详情.pdf, human review stated).\n"
                "- WRITE-19 validation: at least 2 of 3 (sensitivity ±20% on 2-3 uncertain parameters with table/tornado and a "
                "quantified conclusion; error R²/RMSE/MAPE + residual Ljung-Box/normality; stability convergence + 10-run CV or "
                "Monte Carlo ≥1000); same-fit data cannot be independent validation; no one-sided claimed as ±; threshold flips "
                "must narrow the robustness claim.\n"
                "- WRITE-20 evaluation/appendix: strengths 3-4 with keyword+numeric evidence; weaknesses 2-3 (ignored→bias→fix); "
                "extensions 2-3 concrete scenario/method/constraint; no 求解稳定/时间有限/广泛应用前景; appendix has 对应正文第 X 节, "
                "runnable source and materials list matching the package; no placeholders/TODO/workflow traces.\n"
                "- OPTIONAL PACKAGES: user selection means available, not mandatory; flag forced/unnecessary package use that "
                "adds no clarity (e.g. gradbars/diagbox/tabularray/rotating/cancel/mhchem/tcolorbox used just to fill space or "
                "restate data), and flag missing use only when it clearly improves readability (e.g. a truly over-wide table "
                "needs rotating). Never require using every selected package.\n"
                "Do not repeat mechanical prose_lint findings unless still present; do not invent numeric inconsistencies.\n"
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
