"""Execute a single guarded unit through production, repair, review, and final verification."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Protocol

from core.context.handoff import build_handoff_packet, save_handoff_packet
from core.context.pin_anchors import refresh_pin_anchors
from core.contracts.schemas import ConfirmMode, RepairTicket, UnitId
from core.orchestrator import checkpoints
from core.orchestrator.errors import UnitCancelledError
from core.orchestrator.formula_review import FormulaLayoutError, review_final_formulas, uninspected_key_pages
from core.orchestrator.gates import (
    MechanicalGateResult,
    is_transient_model_request_failure,
    verdict_to_repair_ticket,
)
from core.orchestrator.ledger import JudgeVerdict
from core.orchestrator.recovery import choose_recovery_level
from core.orchestrator.turn_progress import missing_reports, progress_hash as downstream_progress
from core.orchestrator.u1_progress import intake_progress, verified_references
from core.orchestrator.u2_progress import derivation_progress, missing_core_reports, progress_hash
from core.figures.vision_client import resolve_secondary_vision_config, resolve_vision_config
from core.runner.provider_credentials import (
    ROUTE_SLOTS,
    effective_slot_provider,
    read_env_value,
    read_workspace_env_secret,
    resolve_route_credential,
    resolve_slot_card_credential,
)
from core.runner.task_registry import TaskRegistry
from core.runner.zcode_runner import TurnResult
from lib import publication
from lib.gate.checks.u4_checks import pending_figure_reviews
from lib.publication import layout_review
from lib.utils.atomic_write import atomic_copy_file, atomic_write_bytes
from lib.validators.latex_references import reference_error

logger = logging.getLogger(__name__)

# A judge that keeps discarding every confirmed defect and replacing it with a fresh batch is
# churning, not converging. Two consecutive rounds of "all previous codes gone, count not lower"
# stop automatic repair. A persistent code with revised artifacts is legitimate repair and keeps
# running: review rounds stay uncapped by design.
REPAIR_CHURN_ROUNDS = 2
# A judge can replace every code with a fresh batch each round while issue counts bounce up and
# down (24a U2: 27→24→17→15→25→19→17; 25a U2: 29→13→20→5→19). Two consecutive non-shrinking
# rounds miss that oscillation; a window of all-new batches that still leaves substantial
# findings stops the loop earlier while preserving persistent-code repair.
REPAIR_REPLACEMENT_WINDOW = 4
# Repair cards show the reviewer's summary verbatim; 300 chars cut Chinese/English prose mid-word
# (run_p U2 round 3 ended at "...the claim of strict c"). Keep a generous cap and let the UI clamp.
REPAIR_SUMMARY_MAX = 1200

_SEVERITY_WEIGHT = {"blocker": 3, "major": 2, "minor": 1, "advisory": 0}

_U4_FULL_RERUN_INSTRUCTION = (
    "【用户已触发从第 4 阶段（U4）全量重跑】先前图件、规划与登记记录已清空。严禁 grep 或照搬残留的 paper/sections/*.tex 图号与张数，也严禁沿用历史低密度柱状图或仪表盘卡片脚本。\n"
    "请严格按最新出版级三层正交工艺，从 MODEL_DESIGN.md 与 results/ 明细数据从零规划并重绘全篇配图：\n"
    "1) 全篇配图密度、机理图与正文优先闭环：结合 TASK_CONTRACT.json 页数上限（如 25/30 页）规划 10–14 张高密度图（1 张总技术路线图 + 物理/PDE/几何题必配 1–2 张 kind='mechanism' 物理机理示意图 + 8–12 张多联数据/空间/诊断图），全员默认进正文（placement='main'），总路线图、机理图和每问核心结果图（P1）硬锁正文，禁止提前把常规图发配附录（appendix 默认 0 张、硬上限 2 张且仅限 P3 纯辅助扩展图）；单图全宽 160mm 仅限高密度二维连续场/三维曲面/机理图/空间网络，稀疏单图收窄至 115–135mm 或配对拼图，禁止连续 3 张机械重复同一 panel_spec；\n"
    "2) 先调用 mcp_pick_figure_template(mode='plan_displays', figure_plan=[...]) 完成全篇图型去重与跨家族均衡（分类对比 ≤25%、折线趋势 ≤40%）、自主选定高对比学术色板与感知均匀色带（parula/viridis/mako/rdbu），并将匹配模板源码预取到 figures/_template_refs/；\n"
    "3) 总技术路线图（fig_roadmap，track='html_katex'）采用「画风优先、结构自由」模板直改逻辑：读取 figures/_template_refs/<template_id>.html 与 ICONS_GUIDE.md，严格继承 O 奖模板的 CSS 视觉画风（配色变量、边框圆角、渐变阴影与排版层次），按本篇论文真实 Q1–Qn 模块自由增删框体、果断拆掉无关装饰外壳与原题图案，并用内置矢量图标或简洁内联 <svg> 替换，保存为 figures/fig_roadmap.html 后调用 mcp_render_html_figure 导出（不调 mcp_paperdraw_parallel）；仅物理/几何机理图调用 mcp_paperdraw_parallel(kind='mechanism') 在 Python 物理机理精绘与 XeLaTeX/TikZ 双矢量之间自动打分择优（禁用 AI 生图 API）；\n"
    "4) 所有数据图必须先阅读 figures/_template_refs/<chart_id>.py 源码并完整保留其视觉编码，调用 core.figures.plot_utils（自动启用正文同款宋体/Times New Roman 衬线体 + STIX 数学字体；连续场用 contour_field 至少 44 级 + clabel 标注防冲白），严守零图内主标题（禁用 plt.title / fig.suptitle）、去 KPI 胶囊与压断曲线的白框、纯白底细轴、鲜明主色（lighten_hex <= 0.18）、无边框图例与 100% 绑定冻结数据；\n"
    "5) 每一张图渲染后必须立即调用 mcp_check_figure(title=..., caption=..., placement=..., template_id=...) 完成机械与视觉核验并入账 registry.json（零漏登），全部通过后默认统一以 \\paperfigure 正文宏生成 figures/latex_includes.tex（仅显式 P3 辅助图才写 \\appfigure）与 reports/U4_DIGEST.json。"
)


_MIN_REDACT_SECRET_LEN = 12
_SECRET_KEY_MARKERS: tuple[str, ...] = ("KEY", "TOKEN", "SECRET", "AUTH", "PASSWORD")


def _add_secret(secrets: set[str], value: Any) -> None:
    if not isinstance(value, str):
        return
    cleaned = value.strip()
    if len(cleaned) >= _MIN_REDACT_SECRET_LEN:
        secrets.add(cleaned)
    low = cleaned.lower()
    for prefix in ("bearer ", "token ", "basic "):
        if low.startswith(prefix):
            tail = cleaned[len(prefix) :].strip()
            if len(tail) >= _MIN_REDACT_SECRET_LEN:
                secrets.add(tail)


def _collect_json_secrets(obj: Any, secrets: set[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            key_up = str(k or "").upper()
            is_secret_key = any(marker in key_up for marker in _SECRET_KEY_MARKERS) or key_up == "AUTHORIZATION"
            if isinstance(v, str):
                if key_up.endswith("_ENV_VAR"):
                    env_name = v.strip()
                    if env_name:
                        _add_secret(secrets, os.environ.get(env_name, ""))
                elif is_secret_key:
                    _add_secret(secrets, v)
            elif isinstance(v, (dict, list)):
                _collect_json_secrets(v, secrets)
    elif isinstance(obj, list):
        for item in obj:
            _collect_json_secrets(item, secrets)


def _collect_engine_secrets(engine: Any) -> list[str]:
    """Collect all resolved provider/route/vision/MCP API keys (length >= 12) for safe log/error redaction."""
    secrets: set[str] = set()
    primary_key = str(getattr(engine, "api_key", "") or "").strip()
    _add_secret(secrets, primary_key)

    profile = getattr(engine, "profile", None)
    app_paths = getattr(engine, "app_paths", None)
    ws = getattr(engine, "ws", None)
    ws_env = getattr(ws, "env_file", None) if ws is not None else None

    if profile is not None and app_paths is not None:
        for slot in ROUTE_SLOTS:
            try:
                prov = effective_slot_provider(profile, slot)
            except (ValueError, AttributeError):
                continue
            if not getattr(prov, "base_url", "").strip():
                continue
            try:
                key = resolve_route_credential(
                    app_paths,
                    profile,
                    prov.api_type,
                    prov.base_url,
                    explicit_key=primary_key,
                    route_slot=slot,
                    ws_env_file=ws_env,
                )
            except (ValueError, OSError):
                continue
            _add_secret(secrets, key)

        for resolver in (resolve_vision_config, resolve_secondary_vision_config):
            try:
                cfg = resolver(app_paths, ws=ws, profile=profile)
            except (ValueError, OSError):
                continue
            if cfg is not None:
                _add_secret(secrets, cfg.api_key)

        vis = getattr(profile, "vision", None)
        if vis is not None:
            for slot_name, api_type, base_url in (
                ("vision", getattr(vis, "api_type", ""), getattr(vis, "base_url", "")),
                (
                    "visionSecondary",
                    getattr(vis, "secondary_api_type", ""),
                    getattr(vis, "secondary_base_url", ""),
                ),
            ):
                if not str(base_url or "").strip():
                    continue
                try:
                    card_key = resolve_slot_card_credential(
                        app_paths,
                        profile,
                        slot_name,
                        str(api_type or "openai-chat-completions"),
                        str(base_url).strip(),
                    )
                except (ValueError, OSError):
                    continue
                _add_secret(secrets, card_key)

    # Always collect configured Vision and AMiner secrets even when VISION_DISABLE=1 or vision.enabled=False.
    for env_key in ("VISION_API_KEY", "VISION_SECONDARY_API_KEY", "AMINER_API_KEY"):
        candidates: list[str] = [os.environ.get(env_key, "")]
        if ws_env is not None:
            candidates.append(read_workspace_env_secret(ws_env, env_key))
        if app_paths is not None:
            candidates.append(read_env_value(env_key, app_paths.env_file, fallback_environ=False))
        for candidate in candidates:
            _add_secret(secrets, candidate)

    # Collect secret-looking values from custom MCP server configuration if present.
    config_dir = getattr(app_paths, "config_dir", None) if app_paths is not None else None
    if isinstance(config_dir, Path):
        mcp_path = config_dir / "mcp_servers.json"
        if mcp_path.is_file():
            try:
                mcp_data = json.loads(mcp_path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                mcp_data = None
            if mcp_data is not None:
                _collect_json_secrets(mcp_data, secrets)

    return sorted(secrets, key=len, reverse=True)


def _redact_text_with_secrets(text: str, secrets: Iterable[str]) -> str:
    """Replace any configured secret occurrences in text with <REDACTED>."""
    out = text
    if not out:
        return out
    for secret in secrets:
        if secret:
            out = out.replace(secret, "<REDACTED>")
    return out


def _redact_value_with_secrets(value: Any, secrets: Iterable[str]) -> Any:
    """Recursively redact configured secrets from strings inside JSON-like payloads."""
    secret_list = list(secrets)
    if not secret_list:
        return value
    if isinstance(value, str):
        return _redact_text_with_secrets(value, secret_list)
    if isinstance(value, dict):
        return {k: _redact_value_with_secrets(v, secret_list) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact_value_with_secrets(item, secret_list) for item in value]
    if isinstance(value, tuple):
        return tuple(_redact_value_with_secrets(item, secret_list) for item in value)
    return value


def _redact_engine_secrets(engine: Any, text: str) -> str:
    """Redact all resolved route/provider/vision/MCP secrets from error summaries and run logs."""
    return _redact_text_with_secrets(text, _collect_engine_secrets(engine))


def _rmtree_safe(target: Path) -> None:
    """Remove a directory tree cleanly, using Windows extended-length paths when needed."""
    resolved = target.resolve()
    raw = str(resolved)
    if os.name == "nt" and not raw.startswith("\\\\?\\"):
        raw = f"\\\\?\\{raw}"
    shutil.rmtree(raw, ignore_errors=True)


def _reset_u4_for_full_rerun(ws: Any) -> int:
    """Clear stale U4 figures, plans, and registries on an explicit full U4 rerun (`force=True`, no focus scope)."""
    removed = 0
    fig_dir = getattr(ws, "figures_dir", None)
    if fig_dir is not None and Path(fig_dir).is_dir():
        for entry in list(Path(fig_dir).iterdir()):
            if entry.name == "_bg_candidates":
                continue
            try:
                if entry.is_dir():
                    _rmtree_safe(entry)
                else:
                    entry.unlink(missing_ok=True)
                removed += 1
            except OSError:
                logger.warning("Failed to remove stale U4 figure entry: %s", entry, exc_info=True)
    reports_dir = getattr(ws, "reports_dir", None)
    if reports_dir is not None:
        for name in ("FIGURE_PLAN.json", "DISPLAY_PLAN.md", "U4_DIGEST.json"):
            target = Path(reports_dir) / name
            if target.is_file():
                try:
                    target.unlink(missing_ok=True)
                    removed += 1
                except OSError:
                    logger.warning("Failed to remove stale U4 report: %s", target, exc_info=True)
    return removed


def _normalized_issue_locations(issues: Iterable[Any]) -> frozenset[str]:
    """Normalize blocking/major issue locations to file-level anchors for renamed-code churn detection."""
    locs: set[str] = set()
    for item in issues:
        if getattr(item, "severity", "") not in ("blocker", "major"):
            continue
        raw = str(getattr(item, "location", "") or "").strip().replace("\\", "/")
        if not raw:
            continue
        # Preserve Windows drive prefix (e.g. 'C:/...') before stripping ':line' / '#anchor' suffixes.
        if len(raw) >= 3 and raw[0].isalpha() and raw[1] == ":" and raw[2] == "/":
            drive, rest = raw[:2], raw[2:]
            head = (drive + rest.split(":", 1)[0].split("#", 1)[0]).strip()
        else:
            head = raw.split(":", 1)[0].split("#", 1)[0].strip().lstrip("./")
            if head.startswith("work/"):
                head = head[5:]
        if head:
            locs.add(head.lower())
    return frozenset(locs)


def _issue_weight(issues: Iterable[Any]) -> int:
    return sum(_SEVERITY_WEIGHT.get(getattr(i, "severity", ""), 0) for i in issues)


def repair_churn_streak(
    streak: int,
    previous: tuple[Any, ...] | None,
    codes: frozenset[str],
    count: int,
    weight: int | None = None,
) -> int:
    """Return consecutive judge rounds that fully replaced the previous findings without shrinking them.

    A batch that replaces every code but only with lower-severity findings is convergence, not
    churn: 1 major + 1 minor replaced by 1 minor + 1 advisory still made progress.
    """
    if previous is None or not previous[0] or not codes:
        return 0
    replaced_all = not (previous[0] & codes)
    previous_weight = previous[2] if len(previous) > 2 else None
    severity_dropped = (
        weight is not None and previous_weight is not None and weight < previous_weight
    )
    return streak + 1 if replaced_all and count >= previous[1] and not severity_dropped else 0


class UnitExecutionHost(Protocol):
    """Minimal orchestrator host contract consumed by UnitExecution."""

    ws: Any
    project_id: str
    profile: Any
    api_key: str
    ledger: Any
    guard: Any
    judges: Any
    sessions: Any
    _run_id: str

    def is_cancelled(self) -> bool: ...
    def _check_cancelled(self) -> None: ...
    def _emit(self, event_type: str, payload: dict[str, Any]) -> None: ...
    def _compute_input_hash(self, unit: UnitId, scope: list[str] | None, instruction: str = "") -> str: ...
    def _input_fingerprints(self, unit: UnitId, scope: list[str] | None, instruction: str = "") -> tuple[str, str]: ...
    def _protected_paths(self, unit: UnitId, locked_paths: Iterable[str]) -> list[str]: ...
    def _log(self, unit: str, tag: str, message: str, level: str = "info") -> None: ...
    def _assemble_prompt(self, unit: UnitId, **kwargs: Any) -> str: ...
    def _execute_turn(self, **kwargs: Any) -> TurnResult: ...
    def _invoke_gate(self, unit: UnitId, *, phase: str | None = None, delivery_dir: Path | None = None) -> MechanicalGateResult: ...
    def _mechanical_to_ticket(
        self, unit: UnitId, gate: MechanicalGateResult, violations: list[str], attempt: int
    ) -> RepairTicket: ...
    def _run_repair_turn(self, **kwargs: Any) -> TurnResult: ...
    def _package_deliverables_zero_token(self, verify: Callable[[Path], None],
                                         commit: Callable[[], None]) -> dict[str, Any]: ...
    def _finalize_unit(self, unit: UnitId, **kwargs: Any) -> str: ...


@dataclass
class UnitExecutionResult:
    """Report the unit state and evidence from the last attempt."""

    unit: UnitId
    status: str
    repair_rounds: int = 0
    gate_result: MechanicalGateResult | None = None
    judge_verdicts: list[JudgeVerdict] = field(default_factory=list)
    digest_path: str = ""
    message: str = ""


class UnitExecution:
    """Keep transient state local to one attempt and publish its final ledger entry."""

    def __init__(self, engine: UnitExecutionHost, unit: UnitId, confirm_mode: ConfirmMode,
                 scope: list[str] | None, instruction: str, skip_ai: bool) -> None:
        self.engine = engine
        self.ws = engine.ws
        self.unit = unit
        self.agent = f"{unit.lower()}_primary"
        self.confirm_mode = confirm_mode
        self.scope = scope
        self.instruction = instruction
        self.skip_ai = skip_ai
        self.result = UnitExecutionResult(unit=unit, status="running")
        self.input_hash, self.evidence_hash = engine._input_fingerprints(unit, scope, instruction)
        self._closing_attempted = False
        self._committed = False
        self._scoped_prev_confirmed = False
        self._judge_issue_history: list[tuple[frozenset[str], int, int]] = []
        self._judge_stall_streak = 0
        self._judge_replacement_streak = 0
        self._judge_replacement_baseline: tuple[int, int] | None = None

    def run(self, force: bool, locked_paths: Iterable[str]) -> UnitExecutionResult:
        """Restore protected inputs on every exit, including interrupted turns."""
        e = self.engine
        unit = self.unit
        cp = e.ledger.get(unit)
        completed = (not force and not self.scope and cp.status in ("passed", "paused_confirm")
                     and cp.input_hash == self.input_hash and cp.output_hash
                     and all((self.ws.work_dir / name).is_file() for name in checkpoints.required_outputs(unit))
                     and cp.output_hash == checkpoints.output_hash(self.ws, unit)
                     and (self.skip_ai or unit not in ("U2", "U3", "U5")
                          or cp.judge_verdict in ("pass", "advisory")))
        if completed and unit == "U3":
            try:
                checkpoints.signed_u3_digest(self.ws)
            except ValueError:
                completed = False
        if completed:
            if unit in ("U1", "U2") and (cp.status == "paused_confirm"
                                         or self.confirm_mode == "manual" and not cp.confirm_approved):
                # Reopening a pending card must never rerun production or approve it implicitly.
                path = self.ws.unit_digest_json(unit).relative_to(self.ws.root).as_posix()
                if cp.status != "paused_confirm":
                    e.ledger.update(unit, status="paused_confirm", confirmation_input_hash=self.input_hash)
                    e._emit("confirm_required", {"unit": unit, "status": "paused_confirm", "digest_path": path})
                return UnitExecutionResult(unit, "paused_confirm", repair_rounds=cp.repair_rounds,
                                           digest_path=path, message="已有有效产物，等待确认。")
            e._log(unit, "checkpoint_reused", "输入与产物校验一致，沿用已完成阶段。", "ok")
            return UnitExecutionResult(unit, "skipped", message="Checkpoint and artifacts verified.")

        continuation = (
            not force and not self.scope and (not self.skip_ai or unit in ("U1", "U4")) and cp.input_hash == self.input_hash
            and cp.status in ("unavailable", "cancelled", "failed")
        )
        recheck = bool(
            continuation and cp.final_check_hash and cp.judge_verdict in ("pass", "advisory")
            and cp.final_check_hash == self._final_snapshot(cp.review_id)
        )
        self._retry_layout = recheck and unit == "U5" and cp.gate_verdict == "fail"
        # Changed evidence from an already completed final phase invalidates the entire continuation.
        resume = recheck or (continuation and not cp.final_check_hash
                             and checkpoints.can_resume_review(self.ws, unit, cp.review_hash))
        self._fresh_post = resume
        self._post_hint = (cp.notes[:600] if resume and unit in ("U3", "U5")
                           and cp.judge_verdict in ("pass", "advisory") else "")
        # Manual "继续推进" after a failed/cancelled/unavailable attempt continues the same
        # evidence chain. Preserve the cumulative repair count so ribbon "修N", repair cards,
        # and churn accounting stay monotonic instead of restarting at round 1.
        self.result.repair_rounds = cp.repair_rounds if (resume or continuation) else 0
        e._run_id = uuid.uuid4().hex
        self._review_id = cp.review_id if resume and cp.review_id else e._run_id
        self._scoped_prev_confirmed = bool(self.scope and cp.confirm_approved)
        if self.scope:
            # A scoped focus_patch run must not clobber canonical unscoped fingerprints or
            # prior manual confirmation metadata while in flight.
            e.ledger.update(
                unit,
                status="running",
                output_hash="",
                notes="",
                repair_rounds=self.result.repair_rounds,
                gate_verdict="fail" if self._retry_layout else "",
                judge_verdict="",
                review_id=self._review_id,
                final_check_hash="",
                package_hash="",
                layout_prepared=False,
                reset_elapsed=True,
                review_hash="",
            )
        else:
            e.ledger.update(unit, status="running", input_hash=self.input_hash, evidence_hash=self.evidence_hash,
                            output_hash="", notes="",
                            repair_rounds=self.result.repair_rounds, confirm_approved=False, confirmation_input_hash="",
                            gate_verdict="fail" if self._retry_layout else "", judge_verdict=cp.judge_verdict if resume else "",
                            review_id=self._review_id, final_check_hash=cp.final_check_hash if recheck else "",
                            package_hash=cp.package_hash if recheck else "", layout_prepared=recheck and cp.layout_prepared,
                            reset_elapsed=not (resume or continuation),
                            review_hash=cp.review_hash if resume else "")
        e._emit("unit_status", {"unit": unit, "status": "running"})
        try:
            self.snapshot = e.guard.prepare_unit(unit, protected_work_paths=e._protected_paths(unit, locked_paths))
            try:
                e._check_cancelled()
                if unit in ("U4", "U5"):
                    # A downstream writer is forbidden to fix an invalid upstream signature.
                    checkpoints.signed_u3_digest(self.ws)
                if unit == "U5" and not recheck:
                    # Supply ground-truth model usage facts and keep LITERATURE_LEDGER ai_tool_* synced across mid-run model switches.
                    from core.ai_usage import sync_ai_tool_ledger_entries, write_usage_facts
                    try:
                        write_usage_facts(self.ws.root, self.ws.work_dir)
                        added_keys = sync_ai_tool_ledger_entries(self.ws)
                        if added_keys:
                            self.input_hash, self.evidence_hash = e._input_fingerprints(
                                unit, self.scope, self.instruction
                            )
                            if not self.scope:
                                e.ledger.update(
                                    unit,
                                    input_hash=self.input_hash,
                                    evidence_hash=self.evidence_hash,
                                )
                            if (
                                "reports/LITERATURE_LEDGER.json" in self.snapshot.protected_files
                                and self.ws.literature_ledger_json.is_file()
                            ):
                                synced_raw = self.ws.literature_ledger_json.read_bytes()
                                self.snapshot.protected_files["reports/LITERATURE_LEDGER.json"] = (
                                    hashlib.sha256(synced_raw).hexdigest(),
                                    synced_raw,
                                )
                    except (OSError, ValueError):
                        logger.warning("Failed to write/sync AI_USAGE_FACTS.json", exc_info=True)
                refresh_pin_anchors(self.ws, scope_allowlist=self.scope)
                e._check_cancelled()
                if self._retry_layout:
                    self._review_log("沿用已审正文和两轮审稿结论，只处理上次未通过的排版及终验项目。")
                elif recheck:
                    self._review_log(f"{unit} 终验产物与评审记录未变，直接重试终验和必要的打包。")
                elif resume:
                    pending = pending_figure_reviews(self.ws.work_dir) if (
                        unit == "U4" and cp.status == "unavailable"
                    ) else []
                    if pending:
                        self._review_log("只补检上轮未完成视觉核验的图件：" + "、".join(pending))
                        self._produce("仅对以下未完成视觉核验的图件各调用一次 mcp_check_figure。"
                                      "不要重新绘图或改动其他图件，若仍不可用请报告阻碍并停止。"
                                      + "、".join(pending), include_progress=False)
                    else:
                        self._review_log(f"{unit} 输入和阶段产物未变化，跳过生成，重新运行机械检查。")
                else:
                    hints = ""
                    if unit == "U4" and not self.scope:
                        if force:
                            cleared = _reset_u4_for_full_rerun(self.ws)
                            self._review_log(
                                f"已清空先前图件与规划（共清理 {cleared} 项），按最新绘图工艺从零重新规划并重绘全部配图。"
                            )
                            hints = _U4_FULL_RERUN_INSTRUCTION
                        elif not (self.ws.figures_dir / "registry.json").is_file():
                            hints = _U4_FULL_RERUN_INSTRUCTION
                    elif unit == "U2" and not force and not self.scope and cp.status in ("unavailable", "cancelled", "failed"):
                        hints = e.judges.legacy_u2_findings()
                    self._produce(hints, include_progress=unit == "U2" and not force and not self.scope)
                if not recheck:
                    self._review(resume=resume)
                e._check_cancelled()
                self._finish(recheck=recheck and not self._retry_layout)
            finally:
                if not self._committed:
                    report = e.guard.verify_and_restore(self.snapshot)
                    if not report.ok and not e.is_cancelled():
                        raise ValueError(" ".join(report.violations))
            if self._committed:
                return self.result
            e._check_cancelled()
            self._complete()
        except Exception as exc:
            if not isinstance(exc, UnitCancelledError) and not e.is_cancelled():
                logger.exception("Unit %s execution failed in workspace %s", unit, e.project_id)
            self._stop(exc)
        return self.result

    def _require(self, turn: TurnResult, *, role: str | None = None, instruction: str = "",
                 ticket: RepairTicket | None = None) -> None:
        if turn.cancelled:
            raise UnitCancelledError("任务已取消")
        if self.engine.is_cancelled():
            # A successful process can finish just before cancellation. Validate its bytes locally
            # and persist only the matching handoff, never start another turn or gate.
            if (turn.failed or turn.exit_code or turn.timed_out or turn.repeated_tool_loop
                    or turn.rapid_refill or turn.tool_blocked):
                raise UnitCancelledError("任务已取消")
            if role in ("U3:robustness", "U5:layout"):
                return
            self._save_review(self.engine.guard.verify_and_restore(self.snapshot).ok)
            raise UnitCancelledError("任务已取消")
        if turn.tool_blocked:
            self.result.status = "unavailable"
            if self.unit == "U4" and not self._missing(role) and pending_figure_reviews(self.ws.work_dir):
                self._save_review(self.engine.guard.verify_and_restore(self.snapshot).ok)
            raise RuntimeError(turn.error_message or "工具重复执行失败，已停止自动重试。")
        if turn.repeated_tool_loop and not self._closing_attempted and not turn.timed_out:
            self._closing_attempted = True
            if self.unit == "U3" and self._active_solver():
                self.result.status = "unavailable"
                raise RuntimeError(turn.error_message + " 后台求解任务尚未退出，已停止自动重启。")
            self._review_log(_redact_engine_secrets(self.engine, turn.error_message) + " 已中止重复调用，启动一次独立收尾。")
            turn = self._close_loop(role, "\n".join(filter(None, (instruction, turn.loop_handoff))), ticket)
            if turn.cancelled or self.engine.is_cancelled():
                raise UnitCancelledError("任务已取消")
            if not turn.failed and not turn.timed_out and turn.exit_code == 0:
                if turn.response_text.strip().splitlines()[-1:] != [f"{self.unit}_READY"]:
                    raise RuntimeError(f"{self.unit} 收尾未确认完成，已停止自动重试。")
                missing = self._missing(role)
                if missing:
                    label = "审题产物" if self.unit == "U1" else "建模产物"
                    raise RuntimeError(f"{self.unit} 收尾仍缺少{label}：" + "、".join(missing))
        elif turn.rapid_refill:
            e = self.engine
            packet = build_handoff_packet(
                self.ws, unit=self.unit, reason="Rapid context refill",
                completed_artifacts=e._protected_paths(self.unit, ()),
                scope_allowlist=self.scope or [], diagnostics=[instruction], repair_ticket=ticket,
            )
            save_handoff_packet(self.ws, self.unit, packet)
            fresh = self._prompt(packet, instruction, ticket)
            e._log(self.unit, "session_rollover", "上下文快速回填，转入新会话并载入交接包。")
            e._emit("session_rollover", {"unit": self.unit, "reason": "rapid_refill"})
            turn = e._execute_turn(
                unit=self.unit, role_key=role, prompt=fresh, agent_id=self.agent,
                active_ticket=ticket, scope_allowlist=self.scope,
            )
            if turn.cancelled or e.is_cancelled():
                raise UnitCancelledError("任务已取消")
        if turn.tool_blocked:
            self.result.status = "unavailable"
        if turn.failed or turn.timed_out or turn.repeated_tool_loop or turn.tool_blocked or turn.exit_code != 0:
            raise RuntimeError(turn.error_message or f"{self.unit} process exited with code {turn.exit_code}")

    def _active_solver(self) -> bool:
        directory = self.ws.tmp_dir / "bg_tasks"
        return (directory / "registry.json").exists() and any(
            task.status in ("running", "stalled") for task in TaskRegistry(directory).list_tasks()
        )

    def _missing(self, role: str | None) -> list[str]:
        if self.unit == "U2":
            return missing_core_reports(self.ws)
        missing = missing_reports(self.ws, self.unit, role or "")
        if self.unit == "U1" and "reports/LITERATURE_LEDGER.json" not in missing and not verified_references(self.ws):
            missing.append("有效的文献验真记录")
        return missing

    def _close_loop(self, role: str | None, instruction: str, ticket: RepairTicket | None) -> TurnResult:
        goal = {
            "U1": "先完成题意契约、附件摘要和必要文献验真。沿用有效证据，停止通读检查器、批量扩搜和重复自检。"
                  "题目提到但未上传的数据应在报告中明确列为缺失，禁止自行补造。",
            "U2": "保留有效推导与核验记录，仅重验改动的公式。",
            "U3": "保留有效计算和断点，核对结果登记与约束，交回代码评审。不要提前冻结。",
            "U3:robustness": "只完成稳健性和冻结，禁止重写已审求解结论。",
            "U4": "只处理未通过图件及登记和引用。视觉不可用时明确报告缺口，禁止自行放行。",
            "U5": "只完成当前稿件及证据引用，交回双波评审。不要进入排版或打包。",
            "U5:layout": "只处理排版与抽页复核，禁止修改已审正文或数值。编译或视觉服务不可用时报告阻碍。",
        }[role or self.unit]
        close = (
            f"{role or self.unit} 收尾。上一回合反复调用工具但产物没有实质变化。{goal}"
            "优先解决返修单和缺失产物。禁止重新遍历全套资料或反复执行相同检查。"
            f"完成后最后一行单独输出 {self.unit}_READY。若证据不足，请说明阻碍，不要输出完成标记。"
        )
        if self.unit == "U2":
            close += "\n" + derivation_progress(self.ws)
        missing = self._missing(role)
        if missing:
            close += " 当前缺失或为空：" + "、".join(missing)
        return self.engine._execute_turn(
            unit=self.unit, role_key=role, prompt=self._prompt(instruction=close + "\n" + instruction, ticket=ticket),
            agent_id=self.agent, closing=True, active_ticket=ticket, scope_allowlist=self.scope,
        )

    def _prompt(self, packet: str = "", instruction: str = "", ticket: RepairTicket | None = None) -> str:
        e = self.engine
        if self.unit == "U1":
            instruction = "\n".join(filter(None, (intake_progress(self.ws), instruction)))
        return e._assemble_prompt(
            self.unit,
            task_instruction="\n".join(filter(None, (self.instruction, instruction)))
                             or f"Complete {self.unit} unit deliverables inside work/.",
            handoff_markdown=packet, repair_ticket=ticket,
            focus_patch_scope=self.scope,
            runtime_metadata={"driver_pid": os.getpid(), "confirm_mode": self.confirm_mode},
        )

    def _produce(self, hints: str, *, include_progress: bool) -> None:
        progress = derivation_progress(self.ws) if include_progress else ""
        task = "\n".join(filter(None, (hints, progress)))
        self._require(self.engine._execute_turn(
            unit=self.unit, role_key=None, prompt=self._prompt(instruction=task), agent_id=self.agent,
            scope_allowlist=self.scope,
        ), instruction=hints)

    def _gate(self, phase: str | None, delivery_dir: Path | None = None) -> MechanicalGateResult:
        e = self.engine
        e._check_cancelled()
        label = {"solve": "求解", "write": "正文", "freeze": "数据冻结", "verify": "交付终验"}.get(phase, self.unit)
        e._log(self.unit, "gate_started", f"开始{label}机械检查")
        gate = e._invoke_gate(self.unit, phase=phase, delivery_dir=delivery_dir)
        if e.is_cancelled() or gate.verdict_state == "cancelled":
            raise UnitCancelledError("任务已取消")
        verdict = {"pass": "通过", "advisory": "有建议", "unavailable": "未完成"}.get(
            gate.verdict_state, "通过" if gate.passed else "未通过")
        failed_n = sum(1 for r in (gate.rows or []) if str((r or {}).get("five_state") or "").lower() == "fail")
        warn_n = sum(1 for r in (gate.rows or []) if str((r or {}).get("five_state") or "").lower() in ("advisory", "unavailable"))
        count = f" · 共 {len(gate.rows)} 项，未通过 {failed_n} 项，建议 {warn_n} 项" if gate.rows else ""
        e._log(self.unit, "gate_result", f"{label}机械检查{verdict}{count}",
               "ok" if gate.passed and gate.verdict_state == "pass" else "warn")
        self.result.gate_result = gate
        e.ledger.update(self.unit, gate_verdict=gate.verdict_state)
        e._emit("gate_result", {"unit": self.unit, "phase": phase or "default",
                                "verdict_state": gate.verdict_state, "passed": gate.passed})
        if gate.halt_repair or gate.verdict_state == "unavailable":
            self.result.status = "unavailable"
            pending = pending_figure_reviews(self.ws.work_dir) if self.unit == "U4" else []
            detail = "。待视觉核验或人工复核：" + "、".join(pending) if pending else ""
            stderr_excerpt = " ".join(str(gate.raw_stderr or "").split())[:300]
            diagnosis = "。诊断：" + stderr_excerpt if stderr_excerpt else ""
            raise RuntimeError("检查未完成：" + ", ".join(gate.requires_action or [self.unit]) + diagnosis + detail)
        return gate

    def _review_log(self, message: str, **extra: Any) -> None:
        event = "u2_review" if self.unit == "U2" else "stage_review"
        self.engine._emit(event, {"unit": self.unit, "message": message, **extra})

    def _judge_ticket(self, attempt: int, *, retry_review: bool) -> RepairTicket | None:
        e = self.engine
        judges = {
            "U2": (e.judges.run_u2_judge,),
            "U3": (e.judges.run_u3_judge,),
            "U5": (e.judges.run_u5_judge_wave1, e.judges.run_u5_judge_wave2),
        }
        for wave, review in enumerate(judges.get(self.unit, ()), 1):
            e._check_cancelled()
            label = {"U2": "建模", "U3": "求解", "U5": f"论文评审第 {wave} 组"}[self.unit]
            e._log(self.unit, "judge_started", f"开始{label}独立评审")
            decision = review(round_index=attempt, resume=retry_review)
            verdict = {"pass": "通过", "advisory": "有建议", "verified_failure": "未通过",
                       "unavailable": "未完成"}.get(decision.status, decision.status)
            tracks = len(decision.track_statuses)
            detail = f" · {tracks} 路" if tracks else ""
            if decision.reused_tracks:
                detail += f" · 复用 {len(decision.reused_tracks)} 路"
            e._log(self.unit, "judge_verdict", f"{label}评审{verdict}{detail}",
                   "ok" if decision.status in ("pass", "advisory") else ("info" if decision.status == "unavailable" else "warn"))
            if decision.reused_tracks:
                self._review_log(f"{self.unit} 沿用相同材料的评审记录：" + "、".join(decision.reused_tracks))
                if any(decision.track_statuses.get(k) == "verified_failure" for k in decision.reused_tracks):
                    e._check_cancelled()
                    return verdict_to_repair_ticket(decision, target_unit=self.unit)
            e._check_cancelled()
            self.result.judge_verdicts.append(decision)
            e.ledger.update(self.unit, judge_verdict=decision.status)
            e._emit("judge_verdict", {"unit": self.unit, "gate": decision.gate_name, "status": decision.status})
            if any(i.code == "readonly_judge_write_violation" for i in decision.issues):
                self.result.status = "unavailable"
                raise RuntimeError(f"{decision.gate_name} 只读评审发生写入，已还原现场，需重新评审。")
            if decision.status == "unavailable":
                pending = [k for k, v in decision.track_statuses.items() if v == "unavailable"]
                failed = [i.code for i in decision.issues if decision.track_statuses.get(i.track) == "verified_failure"]
                if decision.track_statuses:
                    self._review_log("评审未完成，保留当前产物和分轨结论。待补评：" + "、".join(pending)
                                     + ("。已确认：" + "、".join(failed[:5]) if failed else ""))
                    # A missing verdict or a closed model request can be rechecked on revised files.
                    # Retain the explicit continuation boundary on local I/O, auth or guard failures.
                    interrupted = any(
                        i.track in pending
                        and i.code.endswith("_runtime_error")
                        and not is_transient_model_request_failure(i.description)
                        for i in decision.issues
                    )
                    if failed and not interrupted and self.confirm_mode == "auto":
                        self._review_log("先返修已确认的问题，修订后重新评审全部相关轨道。")
                        return verdict_to_repair_ticket(decision, target_unit=self.unit)
                self.result.status = "unavailable"
                if pending:
                    details = "、".join(f"{k} {decision.track_summaries.get(k, '')[:120]}" for k in pending)
                    details = details.rstrip("。. ")
                    raise RuntimeError(f"{self.unit} 评审未完成，已保留当前产物。{details}。"
                                       "点击继续推进可恢复评审。" + ("已确认问题：" + "、".join(failed[:5]) if failed else ""))
                raise RuntimeError(decision.summary or f"{decision.gate_name} 未完成评审")
            if decision.status == "verified_failure":
                return verdict_to_repair_ticket(decision, target_unit=self.unit)
        return None

    def _progress_hash(self) -> str:
        return progress_hash(self.ws) if self.unit == "U2" else downstream_progress(self.ws, self.unit, reviewing=True)

    def _review(self, *, resume: bool) -> None:
        e = self.engine
        unit = self.unit
        phases = {"U3": "solve", "U5": "write"}
        first = self.result.repair_rounds + 1
        if first < 1:
            raise RuntimeError("修复轮次无效，无法继续评审。")
        seen: set[str] = set()
        attempt = first
        self._review_log(f"进入第 {attempt} 轮检查与评审（不设固定返修轮次上限；返修无实质变化时停止）。")
        while True:
            e._check_cancelled()
            report = e.guard.verify_and_restore(self.snapshot)
            resume_here = resume and attempt == first
            self._save_review(report.ok)
            gate = self._gate(phases.get(unit))
            ticket = None
            if not gate.passed or not report.ok:
                ticket = e._mechanical_to_ticket(unit, gate, report.violations, attempt)
                if not ticket.issues:
                    self.result.status = "unavailable"
                    raise RuntimeError(f"{unit} 机械检查未提供可定位的问题，已停止自动返修。")
            elif not self.skip_ai:
                ticket = self._judge_ticket(attempt, retry_review=resume_here)
                if ticket is not None:
                    self._check_judge_convergence(ticket)
            if ticket is None:
                return
            e._check_cancelled()
            self.result.repair_rounds = attempt
            seen.add(self._progress_hash())
            e.ledger.update(unit, repair_rounds=attempt)
            issue_codes = [i.code for i in ticket.issues]
            summary_parts: list[str] = []
            seen_codes: dict[str, int] = {}
            for issue in ticket.issues:
                seen_codes[issue.code] = seen_codes.get(issue.code, 0) + 1
                if seen_codes[issue.code] == 1:
                    summary_parts.append(issue.code)
                else:
                    # Repeated gate codes (e.g. upstream_guard) must show which file or row each refers to.
                    detail = " ".join((issue.description or issue.location or "").split())[:90]
                    summary_parts.append(f"{issue.code}«{detail}»" if detail else issue.code)
            safe_summary = _redact_engine_secrets(e, str(ticket.summary or ""))[:REPAIR_SUMMARY_MAX]
            self._review_log(
                f"第 {attempt} 轮定向返修（{len(ticket.issues)} 项）："
                + "、".join(summary_parts if len(summary_parts) <= 12 else summary_parts[:12] + [f"…等 {len(summary_parts)} 项"]),
                repair_rounds=attempt,
                issue_count=len(ticket.issues),
                issue_codes=issue_codes,
                source_unit=ticket.source_unit,
                summary=safe_summary,
            )
            try:
                from core.workspace.store import WorkspaceStore

                WorkspaceStore(self.ws).append_chat_event(
                    {
                        "role": "system",
                        "event": "auto_repair_started",
                        "unit": unit,
                        "round_index": attempt,
                        "source_unit": ticket.source_unit,
                        "issue_count": len(ticket.issues),
                        "issue_codes": issue_codes,
                        "summary": safe_summary,
                    }
                )
            except OSError:
                pass
            self._require(e._run_repair_turn(
                unit=unit, agent_id=self.agent, ticket=ticket, focus_scope=self.scope, fresh=resume_here,
            ), ticket=ticket)
            self._fresh_post = False
            if report.ok and self._progress_hash() in seen:
                # An intake gate with no file-backed evidence can depend on an external check.
                # Allow one verification, never another blind repair for the same unchanged failure.
                if unit == "U1" and not checkpoints.unit_files(self.ws, unit) and self._gate(None).passed:
                    return
                self._save_review(True)
                codes = "、".join(i.code for i in ticket.issues[:6]) or ticket.source_unit
                what = "建模产物" if unit == "U2" else "有效产物或回到了已检查的版本"
                raise RuntimeError(f"{unit} 第 {attempt} 轮返修未改变{what}，已停止重复评审。待解决：{codes}")
            refresh_pin_anchors(self.ws, scope_allowlist=self.scope)
            attempt += 1

    def _check_judge_convergence(self, ticket: RepairTicket) -> None:
        """Stop only when successive judge rounds churn findings instead of shrinking them."""
        # Extract codes/counts only from blocking/major issues so a persistent minor/advisory
        # note cannot keep `prev[0] & codes` non-empty and disable churn/replacement detection.
        blocking_issues = [
            i for i in ticket.issues
            if str(getattr(i, "severity", "") or "").strip().lower() not in ("minor", "advisory", "info", "low")
        ]
        codes = frozenset(i.code for i in blocking_issues)
        count = len(blocking_issues)
        weight = _issue_weight(blocking_issues)
        locs = _normalized_issue_locations(ticket.issues)
        has_blocking = bool(blocking_issues)
        previous = self._judge_issue_history
        prev = previous[-1] if previous else None
        prev_locs: frozenset[str] = prev[3] if (prev is not None and len(prev) > 3) else frozenset()
        self._judge_stall_streak = repair_churn_streak(
            self._judge_stall_streak, prev, codes, count, weight,
        )
        if prev is not None:
            replaced_all = bool(prev[0]) and bool(codes) and not (prev[0] & codes)
            # Compare average severity per finding so a smaller batch is not mistaken for a
            # severity drop; only genuinely milder findings should reset the churn window.
            severity_dropped = (
                weight * prev[1] < prev[2] * count if prev[1] > 0 and count > 0 else weight < prev[2]
            )
            if replaced_all and not severity_dropped:
                self._judge_replacement_streak = getattr(self, "_judge_replacement_streak", 0) + 1
                if self._judge_replacement_streak == 1:
                    self._judge_replacement_baseline = (max(prev[1], count), max(prev[2], weight))
                baseline = self._judge_replacement_baseline or (max(prev[1], count), max(prev[2], weight))
                same_loc_overlap = bool(prev_locs and locs and (prev_locs & locs))
                # Do not hardcode floor=4: a judge renaming 2-3 persistent major findings across
                # rounds (e.g., 4->2->3->2) otherwise evades churn detection indefinitely.
                min_floor = 1 if same_loc_overlap else 2
                floor_count = min(baseline[0], max(min_floor, int(baseline[0] * 0.35)))
                weight_floor = min(baseline[1], max(2 if has_blocking else 1, int(baseline[1] * 0.35)))
                if (self._judge_replacement_streak >= REPAIR_REPLACEMENT_WINDOW
                        and count >= floor_count and weight >= weight_floor):
                    self.result.status = "unavailable"
                    raise RuntimeError(
                        f"{self.unit} 连续 {self._judge_replacement_streak} 轮评审把上一轮问题全部换新，"
                        f"本轮仍保留 {count} 项（起始 {baseline[0]} 项），判定为返修震荡而非收敛，"
                        "已停止自动返修并保留产物。请检查评审模型输出预算或人工确认后继续。"
                    )
            else:
                self._judge_replacement_streak = 0
                self._judge_replacement_baseline = None
        previous.append((codes, count, weight, locs))
        if self._judge_stall_streak >= REPAIR_CHURN_ROUNDS:
            self.result.status = "unavailable"
            raise RuntimeError(
                f"{self.unit} 连续 {self._judge_stall_streak} 轮评审把上一轮问题全部换新且数量未下降"
                f"（本轮 {count} 项），判定为返修震荡而非收敛，已停止自动返修并保留产物。"
                "请检查评审模型输出预算或人工确认后继续。"
            )

    def _save_review(self, valid: bool) -> None:
        if self.scope:
            self.engine.ledger.update(
                self.unit,
                review_hash=checkpoints.review_snapshot(self.ws, self.unit) if valid else "",
            )
            return
        if valid and self.unit == "U5":
            # U5 may register additional verified citations in the shared literature ledger.
            self.input_hash, self.evidence_hash = self.engine._input_fingerprints(
                self.unit, self.scope, self.instruction
            )
        self.engine.ledger.update(
            self.unit,
            input_hash=self.input_hash,
            evidence_hash=self.evidence_hash if (valid and self.unit == "U5") else None,
            review_hash=checkpoints.review_snapshot(self.ws, self.unit) if valid else "",
        )

    def _resume(self, role: str, instruction: str) -> None:
        e = self.engine
        rec = None if self._fresh_post else e.sessions.get(self.agent)
        home = e.sessions.get_home_dir(self.agent) if rec else None
        warm = rec and rec.status == "idle" and rec.session_id and home is not None
        if warm and choose_recovery_level(rec).level != 1:
            # At a role boundary near compaction the full author transcript can cost
            # hundreds of thousands of cold tokens. Use the reviewed files and digest.
            self._review_log(f"{role} 上一会话已用 {rec.context_used:,} tokens，改用新会话读取已审产物。")
            warm = False
        self._require(e._execute_turn(
            unit=self.unit, role_key=role, prompt=instruction if warm else self._prompt(instruction=instruction),
            agent_id=self.agent, resume_session_id=rec.session_id if warm else "", resume_home_dir=home if warm else None,
            scope_allowlist=self.scope,
        ), role=role, instruction=instruction)
        report = e.guard.verify_and_restore(self.snapshot)
        if not report.ok:
            raise ValueError(" ".join(report.violations))

    def _produce_artifact(self, target: Path, role: str, instruction: str) -> None:
        """Require a write during this stage even if a prior run left a valid file."""
        before = target.stat() if target.is_file() else None
        if self._post_hint:
            instruction += "\n上轮中断信息（仅用于定位，请核实当前文件）：" + self._post_hint
        self._resume(role, instruction)
        if not target.is_file():
            raise ValueError(f"未生成 {target.relative_to(self.ws.work_dir).as_posix()}")
        after = target.stat()
        if not after.st_size:
            raise ValueError(f"产物为空 {target.relative_to(self.ws.work_dir).as_posix()}")
        if before and before.st_mtime_ns == after.st_mtime_ns and before.st_ino == after.st_ino:
            raise ValueError(f"未更新 {target.relative_to(self.ws.work_dir).as_posix()}")

    def _u3_freeze_already_valid(self) -> bool:
        """A freeze signed by the solve turn is complete once the full handoff check passes.

        Re-running the robustness turn only to rewrite identical bytes wastes a round and
        failed as '未更新 reports/DATA_FREEZE.json' when the author correctly declined to
        re-touch a file that was already signed for the current artifacts.
        """
        if not self.ws.data_freeze_json.is_file():
            return False
        try:
            from lib.validators.check_robustness_handoff import check as check_handoff

            result = check_handoff(self.ws.work_dir)
            # Raises when a pinned digest drifted; False merely means U3_DIGEST was not pinned.
            checkpoints.signed_u3_digest(self.ws)
        except Exception:
            return False
        return bool(result.get("ok")) and bool((result.get("counts") or {}).get("frozen_dependencies"))

    def _final_snapshot(self, review_id: str) -> str:
        return checkpoints.final_snapshot(
            self.ws, self.unit, review_id, self.engine.profile.model_dump(mode="json")
        )

    def _finish(self, *, recheck: bool) -> None:
        """Retry an interrupted terminal check without re-solving or re-typesetting unchanged files."""
        unit = self.unit
        if unit not in ("U3", "U5"):
            return
        if not recheck:
            if unit == "U3":
                if self._u3_freeze_already_valid():
                    self._review_log("数据冻结已签署且交接校验通过，沿用现有冻结，不再重复催签。")
                else:
                    self._produce_artifact(
                        self.ws.data_freeze_json, "U3:robustness",
                        "Run robustness and sensitivity checks and sign reports/DATA_FREEZE.json. "
                        "Finish reports/U3_DIGEST.json before signing. Do not edit signed files afterwards. "
                        "Return after signing. Do not rerun the full solve audit.",
                    )
            else:
                reviews = self.result.judge_verdicts
                digest = reviews[-1].subject_digest if reviews else checkpoints.output_hash(self.ws, unit)
                if not self._retry_layout:
                    layout_review.begin(self.ws.work_dir, source_digest=digest, author_receipts=[])
                from lib.paper_profile import resolve_contest_identity

                tpl_id, lang_id = resolve_contest_identity(
                    self.ws.work_dir, project_json=self.ws.project_json, default_lang="zh"
                )
                is_en_layout = lang_id == "en" or tpl_id in ("mcm", "apmcm") or (
                    (self.ws.paper_dir / "base" / "macros.tex").is_file()
                    and not (self.ws.paper_dir / "_base" / "macros.tex").is_file()
                )
                macros_rel = "base/macros.tex" if is_en_layout else "_base/macros.tex"
                self._produce_artifact(
                    self.ws.paper_dir / "main.pdf", "U5:layout",
                    "Run mcp_compile_tex and mcp_check_pdf_page for final layout polish. "
                    "Only adjust layout. Do not edit reviewed content, formulas or values. "
                    f"Do not edit {macros_rel}; for figure cropping or float spacing use "
                    "\\includegraphics[width=...,trim=...,clip], \\needspace, \\vspace, or \\setlength{\\@fptop}{...}. "
                    "Visually inspect high-risk pages with mcp_check_pdf_page: Page 1 (Abstract/Summary), "
                    "TOC page (if present), last body page, plus any page containing \\multirow/\\cmidrule "
                    "two-line headers (verify zero baseline/rule overlap), side-by-side figures/tables, "
                    "or Overfull \\hbox warnings in main.log. "
                    "Do not sign formula-review.json. The author checks the final pages after compilation. "
                    "Stop on repeated identical errors. Do not re-audit the paper or package it.",
                )
            if not self.skip_ai:
                self.engine.ledger.update(unit, final_check_hash=self._final_snapshot(self._review_id),
                                          gate_verdict="" if self._retry_layout else None)
        self.engine._check_cancelled()
        if unit == "U5":
            unresolved = reference_error(self.ws.paper_dir)
            if unresolved:
                self.engine.ledger.update(unit, gate_verdict="fail", layout_prepared=False)
                raise ValueError(unresolved)
            checkpoint = self.engine.ledger.get(unit)
            if not recheck or not checkpoint.layout_prepared:
                try:
                    publication.prepare(self.ws.work_dir)
                except ValueError:
                    # A real classification defect needs another targeted layout turn.
                    self.engine.ledger.update(unit, gate_verdict="fail", layout_prepared=False,
                                              final_check_hash=self._final_snapshot(self._review_id))
                    raise
                if not self.skip_ai:
                    self.engine.ledger.update(unit, layout_prepared=True,
                                              final_check_hash=self._final_snapshot(self._review_id))
            self.engine._check_cancelled()
            try:
                reviewed = review_final_formulas(self.engine, skip_ai=self.skip_ai)
            except UnitCancelledError:
                raise
            except FormulaLayoutError:
                self.engine.ledger.update(unit, gate_verdict="fail", layout_prepared=False)
                raise
            except (ValueError, RuntimeError, OSError):
                self.result.status = "unavailable"
                self.engine.ledger.update(unit, gate_verdict="unavailable")
                raise
            if reviewed:
                self._review_log(f"已核对最终 PDF 的 {reviewed} 项公式，复核记录已绑定当前文件。")
                self.engine.ledger.update(unit, final_check_hash=self._final_snapshot(self._review_id))
            elif not self.skip_ai:
                missing_pages = uninspected_key_pages(self.ws)
                if missing_pages:
                    self._review_log(
                        "提示：当前最终 PDF 无待复核公式项，但关键页 "
                        + ", ".join(str(p) for p in missing_pages)
                        + " 尚未留下 mcp_check_pdf_page 抽页记录；建议在排版环节抽查首页、目录页与末正文页。"
                    )
            self._review_log("正在临时目录核验论文和交付文件，通过后更新产物。")
            package = self.engine._package_deliverables_zero_token(self._verify_final, self._commit_delivery)
            if not package.get("ok"):
                raise ValueError(package.get("error") or package.get("reason") or "交付打包失败")
            if not self._committed:
                raise RuntimeError("交付事务未完成，未登记终验通过。")
        else:
            self._verify_final()

    def _verify_final(self, candidate: Path | None = None) -> None:
        unit = self.unit
        before = self._final_snapshot(self._review_id) if candidate is not None else ""
        gate = self._gate("freeze" if unit == "U3" else "verify", candidate)
        if not gate.passed:
            if unit == "U3":
                self.engine.ledger.update(unit, final_check_hash="")
            else:
                self.engine.ledger.update(unit, gate_verdict="fail", layout_prepared=False)
            ticket = self.engine._mechanical_to_ticket(unit, gate, [], 1)
            findings = [f"{issue.code} {issue.description}" for issue in ticket.issues]
            raise ValueError("终验未通过：" + "、".join(findings or gate.requires_action or [unit]))
        if candidate is not None:
            protected = self.engine.guard.verify_and_restore(self.snapshot)
            if not protected.ok or (before and before != self._final_snapshot(self._review_id)):
                self.engine.ledger.update(unit, final_check_hash="", gate_verdict="fail")
                raise ValueError("终验期间论文、上游产物或评审记录已变化，停止发布。" + " ".join(protected.violations))
        self.engine._check_cancelled()

    def _commit_delivery(self) -> None:
        """Run inside the directory swap while the prior delivery is still recoverable."""
        from lib.delivery import checks as delivery_checks
        from lib.visualization.evidence import write_json

        self.engine._check_cancelled()
        report = self.engine.guard.verify_and_restore(self.snapshot)
        if not report.ok:
            raise ValueError(" ".join(report.violations))
        report_path = self.ws.work_dir / "reports/DELIVERY_CHECK.json"
        previous = {p: p.read_bytes() if p.is_file() else None for p in
                    (self.ws.unit_digest_json("U5"), self.ws.dep_graph_json, self.ws.unit_ledger_json,
                     report_path)}
        try:
            try:
                delivery_checks.load_manifest(self.ws.work_dir)
                manifest_ready = True
            except (OSError, ValueError):
                # Stubbed/legacy packaging paths may reach commit without a real manifest;
                # production packaging already rejects an invalid manifest before this point.
                manifest_ready = False
            if manifest_ready:
                delivery_report = delivery_checks.report(
                    self.ws.work_dir, self.ws.deliverables_dir, workspace_root=self.ws.root,
                )
                if delivery_report.get("status") != "PASS":
                    raise ValueError("交付自检未通过：" + "；".join(delivery_report.get("issues") or []))
                write_json(report_path, delivery_report)
                internal = self.ws.deliverable_other_dir / "内部报告"
                if internal.is_dir():
                    atomic_copy_file(report_path, internal / report_path.name)
            self._complete()
        except BaseException:
            for path, raw in previous.items():
                if raw is None:
                    path.unlink(missing_ok=True)
                elif not path.is_file() or path.read_bytes() != raw:
                    atomic_write_bytes(path, raw)
            raise
        self._committed = True

    def _stop(self, exc: Exception) -> None:
        e = self.engine
        result = self.result
        if isinstance(exc, UnitCancelledError) or e.is_cancelled():
            result.status = "cancelled"
            result.message = _redact_engine_secrets(e, str(exc) or "任务已取消")[:1000]
            e.ledger.update(self.unit, status="cancelled", repair_rounds=result.repair_rounds, notes=result.message)
            e._sync_stopped_digest(self.unit, result.status, result.message)
            e._emit("unit_status", {"unit": self.unit, "status": "cancelled", "message": result.message})
            return
        if result.status != "unavailable":
            result.status = "failed"
        message = str(exc) or type(exc).__name__
        result.message = _redact_engine_secrets(e, message)[:1000]
        e.ledger.update(self.unit, status=result.status, repair_rounds=result.repair_rounds, notes=result.message)
        e._sync_stopped_digest(self.unit, result.status, result.message)
        e._emit("unit_status", {"unit": self.unit, "status": result.status, "error": result.message})

    def _complete(self) -> None:
        e = self.engine
        unit = self.unit
        pause = self.confirm_mode == "manual" and unit in ("U1", "U2") and not self.scope
        res = self.result
        res.status = "paused_confirm" if pause else "passed"
        if self.scope:
            commit_input_hash, commit_evidence_hash = e._input_fingerprints(unit, None)
        else:
            commit_input_hash, commit_evidence_hash = self.input_hash, self.evidence_hash
        res.digest_path = e._finalize_unit(
            unit,
            input_hash=commit_input_hash,
            evidence_hash=commit_evidence_hash,
            status=res.status,
            rounds=res.repair_rounds,
            gate_state=res.gate_result.verdict_state,
            judge_state=(res.judge_verdicts[-1].status if res.judge_verdicts else
                         e.ledger.get(unit).judge_verdict or "skipped"),
        )
        if pause:
            e.ledger.update(unit, confirmation_input_hash=e._compute_input_hash(unit, None))
        elif self.scope:
            if self._scoped_prev_confirmed:
                e.ledger.update(
                    unit,
                    confirm_approved=True,
                    confirmation_input_hash=commit_input_hash,
                )
            else:
                e.ledger.update(unit, confirmation_input_hash="")
        try:
            e._emit("confirm_required" if pause else "unit_status",
                    {"unit": unit, "status": res.status, "digest_path": res.digest_path})
        except Exception:
            logger.warning("Could not notify after checkpoint commit", exc_info=True)
