"""Out-of-process mechanical gate runner and 3 independent fresh read-only AI judges (U2/U3/U5)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from core.context.telemetry import TelemetryStore
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, RepairIssue, RepairTicket, UnitId
from core.orchestrator.ledger import JudgeIssue, JudgeVerdict, UnitLedger, compute_subject_digest
from core.orchestrator.upstream_guard import UpstreamGuard
from core.runner.profile_router import resolve_unit_route
from core.runner.provider_credentials import resolve_route_credential
from core.runner.zcode_runner import TurnResult, ZCodeRunner
from core.workspace.paths import WorkspacePaths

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
    python_exe: str | None = None,
    timeout_s: int = 300,
) -> MechanicalGateResult:
    """Invoke `python -m lib.gate` out-of-process and return its five-state normalized verdict."""
    paths = app_paths or AppPaths.default()
    py = python_exe or sys.executable
    cmd = [py, "-m", "lib.gate", "--root", str(ws.work_dir), "run", "--unit", unit.upper(), "--json"]
    if phase:
        cmd.extend(["--phase", phase])
    if specs:
        cmd.extend(["--specs", *specs])

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(paths.root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return MechanicalGateResult(
            unit=unit.upper(),
            passed=False,
            verdict_state="unavailable",
            halt_repair=True,
            requires_action=[f"gate_exec_error:{exc}"],
            raw_stderr=str(exc),
        )

    try:
        payload = json.loads(proc.stdout)
    except ValueError:
        return MechanicalGateResult(
            unit=unit.upper(),
            passed=False,
            verdict_state="unavailable",
            halt_repair=True,
            requires_action=["gate_invalid_json"],
            raw_stderr=(proc.stderr or proc.stdout)[:1200],
        )

    summary = payload.get("summary") if isinstance(payload.get("summary"), dict) else {}
    rows = payload.get("results") if isinstance(payload.get("results"), list) else []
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
        raw_stderr=(proc.stderr or "")[:800],
    )


def _extract_json_block(text: str) -> dict[str, Any] | None:
    """Extract the last JSON object embedded in a judge response (fenced or raw)."""
    if not text:
        return None
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S)
    for candidate in reversed(fenced):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except ValueError:
            continue
    decoder = json.JSONDecoder()
    last_obj: dict[str, Any] | None = None
    idx = text.find("{")
    while idx >= 0:
        try:
            obj, end = decoder.raw_decode(text, idx)
            if isinstance(obj, dict):
                last_obj = obj
            idx = text.find("{", end)
        except ValueError:
            idx = text.find("{", idx + 1)
    return last_obj


def _parse_track_verdict(track_name: str, turn: TurnResult) -> tuple[str, list[JudgeIssue], str]:
    if turn.failed or turn.timed_out or turn.exit_code != 0:
        return (
            "unavailable",
            [
                JudgeIssue(
                    code=f"{track_name}_runtime_error",
                    severity="blocker",
                    description=turn.error_message or f"Judge track {track_name} failed to complete.",
                    track=track_name,
                )
            ],
            turn.error_message or "judge runtime failure",
        )
    data = _extract_json_block(turn.response_text)
    if data is None:
        return (
            "unavailable",
            [
                JudgeIssue(
                    code=f"{track_name}_unparseable_verdict",
                    severity="blocker",
                    description="Judge did not return a structured JSON verdict object.",
                    track=track_name,
                )
            ],
            "unparseable judge output",
        )

    raw_status = str(data.get("status") or "UNVERIFIED").upper()
    issues: list[JudgeIssue] = []
    for item in data.get("issues") or []:
        if not isinstance(item, dict):
            continue
        sev = str(item.get("severity") or "major").lower()
        if sev not in ("blocker", "major", "minor", "advisory"):
            sev = "major"
        issues.append(
            JudgeIssue(
                code=str(item.get("code") or f"{track_name}_issue"),
                location=str(item.get("location") or ""),
                severity=sev,  # type: ignore[arg-type]
                description=str(item.get("description") or item.get("message") or "").strip() or "unspecified defect",
                suggestion=str(item.get("suggestion") or ""),
                track=track_name,
            )
        )
    summary = str(data.get("summary") or "")
    if raw_status == "PASS":
        return "pass", issues, summary
    if raw_status == "ADVISORY":
        return "advisory", issues, summary
    if raw_status in ("FAIL", "VERIFIED_FAILURE"):
        return "verified_failure", issues, summary
    return "unavailable", issues, summary or f"unexpected judge status {raw_status}"


def _all_work_files(ws: WorkspacePaths) -> list[str]:
    if not ws.work_dir.is_dir():
        return []
    return sorted(
        p.relative_to(ws.work_dir).as_posix()
        for p in ws.work_dir.rglob("*")
        if p.is_file()
    )


def _merge_track_statuses(statuses: list[str]) -> str:
    if any(s == "unavailable" for s in statuses):
        return "unavailable"
    if any(s == "verified_failure" for s in statuses):
        return "verified_failure"
    if any(s == "advisory" for s in statuses):
        return "advisory"
    return "pass"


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
    ) -> None:
        self.ws = ws
        self.profile = profile
        self.api_key = api_key
        self.app_paths = app_paths or AppPaths.default()
        self.runner = runner
        self._turn_executor = turn_executor
        self.telemetry = telemetry or TelemetryStore(ws.telemetry_steps_jsonl, project_id=ws.root.name)
        self.ledger = UnitLedger(ws)
        self.guard = UpstreamGuard(ws)

    def _run_readonly_track(
        self,
        *,
        unit: UnitId,
        role_key: str,
        track_name: str,
        prompt: str,
        timeout_s: int = 240,
    ) -> tuple[str, list[JudgeIssue], str]:
        prompt = "Current directory is work/. Resolve work/ paths from here without repeating the prefix.\n" + prompt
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
        )
        route_key = resolve_route_credential(
            self.app_paths, self.profile, route.provider.api_type, route.provider.base_url,
            explicit_key=self.api_key,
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
            turn = runner.run_turn(
                prompt=prompt,
                work_dir=self.ws.work_dir,
                route=route,
                api_key=route_key,
                disallowed_tools=READ_ONLY_DISALLOWED_TOOLS,
                proxy=self.profile.proxy,
                timeout_s=timeout_s,
                on_event=self.telemetry.make_stream_callback(
                    unit=unit,
                    role=role_key,
                    model_id=route.provider.model_id,
                    hard_threshold=route.hard_threshold,
                    physical_window=route.physical_window,
                ),
            )
        return _parse_track_verdict(track_name, turn)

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
    ) -> JudgeVerdict:
        # Guard every file in work/ and 产物/原始数据/ so read-only judges cannot mutate production files.
        protected = _all_work_files(self.ws)
        snap = self.guard.prepare_unit(f"{unit}:{gate_name}", protected_work_paths=protected)
        subject_digest = compute_subject_digest(self.ws, subject_files or protected)
        prior = self.ledger.read_verdict(gate_name) if allow_rebuttals else None
        prior_rebuttals = []
        if prior is not None and prior.subject_digest == subject_digest:
            prior_rebuttals = [
                row for row in prior.rebuttals
                if row.get("status") == "not_reproduced"
                and str(row.get("evidence") or "").strip()
                and row.get("issue_code") != "readonly_judge_write_violation"
            ]
        if prior_rebuttals:
            note = "\nPrior findings rebutted for these exact files:\n" + json.dumps(prior_rebuttals, ensure_ascii=False)
            tracks = [(name, prompt + note) for name, prompt in tracks]

        results: list[tuple[str, list[JudgeIssue], str]] = []
        try:
            if len(tracks) == 1:
                tname, tprompt = tracks[0]
                results.append(self._run_readonly_track(unit=unit, role_key=role_key, track_name=tname, prompt=tprompt))
            else:
                with ThreadPoolExecutor(max_workers=len(tracks)) as pool:
                    futs = [
                        pool.submit(
                            self._run_readonly_track,
                            unit=unit,
                            role_key=role_key,
                            track_name=tname,
                            prompt=tprompt,
                        )
                        for tname, tprompt in tracks
                    ]
                    for fut in futs:
                        results.append(fut.result())
        finally:
            guard_report = self.guard.verify_and_restore(snap, read_only=True)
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

        # Filter out issues that were formally rebutted as not_reproduced on the same subject_digest.
        rebutted_codes = {str(r.get("issue_code")) for r in prior_rebuttals if r.get("issue_code")}
        if rebutted_codes and issues and guard_report.ok:
            filtered = [i for i in issues if i.code not in rebutted_codes]
            if not filtered and _merge_track_statuses(statuses) == "verified_failure":
                statuses = ["pass"]
            issues = filtered

        verdict = JudgeVerdict(
            gate_name=gate_name,
            unit=unit,
            status=_merge_track_statuses(statuses),  # type: ignore[arg-type]
            subject_digest=subject_digest,
            summary=" | ".join(summaries)[:600],
            issues=issues,
            rebuttals=prior_rebuttals,
            round_index=round_index,
        )
        self.ledger.write_verdict(verdict)
        return verdict

    def run_u2_judge(self, *, round_index: int = 1) -> JudgeVerdict:
        """Gate 1 (U2, 3 parallel read-only tracks): proof/counterexample, mechanism, cross-question symbols."""
        subject_files = [
            p for p in (
                "reports/MODEL_DESIGN.md",
                "reports/DERIVATION_LEDGER.md",
                "reports/DERIVATION_INDEX.json",
                "reports/TASK_CONTRACT.json",
            )
            if (self.ws.work_dir / p).is_file()
        ]
        schema_hint = (
            "Return strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", "
            "\"summary\": \"...\", \"issues\": [{\"code\": \"...\", \"location\": \"...\", "
            "\"severity\": \"blocker|major|minor|advisory\", \"description\": \"...\", \"suggestion\": \"...\"}]}"
        )
        tracks = [
            (
                "proof_counterexample",
                "Read-only audit of U2 mathematical derivations and proofs in work/reports/DERIVATION_LEDGER.md "
                "and DERIVATION_INDEX.json. Attempt counterexample construction and step validity checks.\n"
                + schema_hint,
            ),
            (
                "task_mechanism",
                "Read-only audit of U2 model formulation in work/reports/MODEL_DESIGN.md against "
                "work/reports/TASK_CONTRACT.json for problem fidelity, constraints, and physical soundness.\n"
                + schema_hint,
            ),
            (
                "cross_question_symbols",
                "Read-only audit of cross-question symbol consistency, time windows, units, and innovation "
                "feasibility across all U2 modeling files.\n"
                + schema_hint,
            ),
        ]
        return self._execute_guarded_tracks(
            gate_name="u2_gate1",
            unit="U2",
            role_key="U2:judge",
            tracks=tracks,
            subject_files=subject_files,
            round_index=round_index,
        )

    def run_u3_judge(self, *, round_index: int = 1) -> JudgeVerdict:
        """Gate 2 (U3, fresh read-only): eq_id code fidelity and cross-question numeric handoff before freeze."""
        subject_files = [
            p for p in _all_work_files(self.ws)
            if p.startswith(("code/", "results/", "reports/DERIVATION_INDEX.json", "reports/KNIFE_EDGE_SCREEN.json"))
        ]
        prompt = (
            "Read-only code fidelity and cross-question numeric handoff audit for U3 BEFORE robustness freeze.\n"
            "Verify every eq_id in work/reports/DERIVATION_INDEX.json matches its actual implementation in "
            "work/code/*.py and verify cross-question outputs/magnitudes in work/results/registry.json.\n"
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
            round_index=round_index,
        )

    def run_u5_judge_wave1(self, *, round_index: int = 1) -> JudgeVerdict:
        """Gate 3 Wave 1 (U5, 2 parallel read-only tracks): equation transcription and paper cross-consistency."""
        subject_files = [
            p for p in _all_work_files(self.ws)
            if p.startswith(("paper/", "reports/DERIVATION_INDEX.json", "reports/DERIVATION_LEDGER.md",
                             "reports/DATA_FREEZE.json", "figures/registry.json", "results/registry.json"))
        ]
        schema_hint = (
            "Return strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", "
            "\"summary\": \"...\", \"issues\": [{\"code\": \"...\", \"location\": \"...\", "
            "\"severity\": \"blocker|major|minor|advisory\", \"description\": \"...\", \"suggestion\": \"...\"}]}"
        )
        tracks = [
            (
                "transcription_check",
                "Read-only Wave 1 audit: verify formulas and numeric values in work/paper/**/*.tex accurately "
                "transcribe work/reports/DERIVATION_LEDGER.md and work/reports/DATA_FREEZE.json without inventing "
                "unverified claims.\n"
                + schema_hint,
            ),
            (
                "paper_cross_consistency",
                "Read-only Wave 1 audit: verify cross-section symbol consistency, abstract-to-body numeric agreement, "
                "and figure/table narrative consistency across work/paper/**/*.tex.\n"
                + schema_hint,
            ),
        ]
        return self._execute_guarded_tracks(
            gate_name="u5_gate3_wave1",
            unit="U5",
            role_key="U5:judge_wave1",
            tracks=tracks,
            subject_files=subject_files,
            round_index=round_index,
        )

    def run_u5_judge_wave2(self, *, round_index: int = 1) -> JudgeVerdict:
        """Gate 3 Wave 2 (U5, fresh read-only): style, compliance, and presentation bound to subject_digest."""
        subject_files = [p for p in _all_work_files(self.ws) if p.startswith("paper/")]
        prompt = (
            "Read-only Wave 2 audit: evaluate academic tone, compliance, structural clarity, and presentation "
            "of work/paper/**/*.tex. Do not request changes to verified frozen numbers."
            "\nReturn strict JSON: {\"status\": \"PASS|FAIL|ADVISORY|UNVERIFIED\", \"summary\": \"...\", "
            "\"issues\": [{\"code\": \"...\", \"location\": \"...\", \"severity\": \"blocker|major|minor|advisory\", "
            "\"description\": \"...\", \"suggestion\": \"...\"}]}"
        )
        return self._execute_guarded_tracks(
            gate_name="u5_gate3_wave2",
            unit="U5",
            role_key="U5:judge_wave2",
            tracks=[("style_compliance", prompt)],
            subject_files=subject_files,
            round_index=round_index,
            allow_rebuttals=True,
        )


def verdict_to_repair_ticket(
    verdict: JudgeVerdict,
    *,
    target_unit: str,
    target_files: list[str] | None = None,
    target_session_id: str = "",
) -> RepairTicket:
    """Convert a failed AI judge verdict into a structured RepairTicket for warm repair."""
    return RepairTicket(
        ticket_id=f"tkt_{verdict.gate_name}_r{verdict.round_index}",
        source_unit=verdict.gate_name,
        target_unit=target_unit,
        target_session_id=target_session_id,
        target_files=list(target_files or []),
        summary=verdict.summary or f"{verdict.gate_name} reported {len(verdict.issues)} issue(s).",
        issues=[
            RepairIssue(
                code=i.code,
                location=i.location,
                severity=i.severity,
                description=i.description,
                suggestion=i.suggestion,
            )
            for i in verdict.issues
        ],
        round_index=verdict.round_index,
        max_rounds=3,
    )
