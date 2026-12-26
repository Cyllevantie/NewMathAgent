"""Prompt-cache telemetry ledger, AI SDK v6 billing invariants, 3-tier aggregation, and anomaly alerts."""

from __future__ import annotations

import json
import threading
import weakref
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable

from core.contracts.schemas import CacheAlert, CacheStatus, TelemetryStep, utc_now_iso
from core.runner.zcode_runner import ParsedStreamEvent


@dataclass(frozen=True)
class ModelPricing:
    """Per-million-token USD pricing rates for uncached input, cache read, cache write, and output."""

    input_per_m: float
    cache_read_per_m: float
    cache_write_per_m: float
    output_per_m: float


_PRICING_TABLE: tuple[tuple[tuple[str, ...], ModelPricing], ...] = (
    (("claude-opus", "claude-mythos"), ModelPricing(15.0, 1.50, 18.75, 75.0)),
    (("claude-sonnet", "claude-fable"), ModelPricing(3.0, 0.30, 3.75, 15.0)),
    (("claude-haiku",), ModelPricing(0.8, 0.08, 1.00, 4.0)),
    (("deepseek",), ModelPricing(0.55, 0.07, 0.55, 2.19)),
    (("gpt-5", "gpt-6"), ModelPricing(2.50, 0.25, 2.50, 10.0)),
    (("gemini",), ModelPricing(1.25, 0.125, 1.25, 10.0)),
    (("glm-", "kimi", "qwen"), ModelPricing(0.60, 0.10, 0.60, 2.40)),
)
_DEFAULT_PRICING = ModelPricing(3.0, 0.30, 3.75, 15.0)


def resolve_model_pricing(model_id: str) -> ModelPricing | None:
    """Resolve approximate USD-per-million pricing rates for known models; return None for unknown models."""
    low = str(model_id or "").strip().lower()
    if not low:
        return None
    for prefixes, pricing in _PRICING_TABLE:
        if any(p in low for p in prefixes):
            return pricing
    return None


def is_known_model_pricing(model_id: str) -> bool:
    """Return True when model_id matches a configured reference rate table entry."""
    return resolve_model_pricing(model_id) is not None


def compute_step_cost(
    *,
    input_tokens: int,
    output_tokens: int,
    cache_read_tokens: int,
    cache_write_tokens: int,
    model_id: str = "",
) -> tuple[float, float]:
    """Compute (cost_usd, cache_saved_usd) using non-overlapping uncached input tokens (0,0 if model unpriced)."""
    pricing = resolve_model_pricing(model_id)
    if pricing is None:
        return 0.0, 0.0
    uncached = max(0, input_tokens - cache_read_tokens - cache_write_tokens)
    cost = (
        uncached * pricing.input_per_m
        + cache_read_tokens * pricing.cache_read_per_m
        + cache_write_tokens * pricing.cache_write_per_m
        + output_tokens * pricing.output_per_m
    ) / 1_000_000.0
    saved = cache_read_tokens * max(0.0, pricing.input_per_m - pricing.cache_read_per_m) / 1_000_000.0
    return round(cost, 6), round(saved, 6)


def _parse_iso_seconds(ts: str) -> float | None:
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def evaluate_cache_alerts(steps: Iterable[TelemetryStep]) -> list[CacheAlert]:
    """Check reported usage without treating a missing counter as a cache miss."""
    ordered = list(steps)
    alerts: list[CacheAlert] = []

    zero_streak_by_session: dict[str, int] = {}
    reported_steps_by_session: dict[str, int] = {}
    one_token_streak: dict[str, tuple[int, int]] = {}
    warned_sessions: set[str] = set()
    last_reported_step_by_session: dict[str, TelemetryStep] = {}
    pending_live_cut_baseline: dict[str, tuple[float, int, int]] = {}
    # Condition-style alerts stay active only while the session's latest reported usage still
    # matches them, so a recovered cache no longer pins the health lamp red for the rest of the run.
    active: dict[tuple[str, str], CacheAlert] = {}
    order: list[tuple[str, str]] = []

    def put(key: tuple[str, str], alert: CacheAlert) -> None:
        if key not in active:
            order.append(key)
        active[key] = alert

    def clear_session(code: str, sid: str) -> None:
        active.pop((sid, code), None)

    for step in ordered:
        sid = step.session_id or "__default__"

        if step.event_kind == "compact_live_cut":
            prev_step = last_reported_step_by_session.get(sid)
            if prev_step is not None and prev_step.cache_hit_rate is not None:
                pending_live_cut_baseline[sid] = (
                    prev_step.cache_hit_rate,
                    step.step_index,
                    max(0, int(step.tokens_saved or 0)),
                )
            continue

        if step.event_kind in ("compact_hard", "compact_hard_failed", "resume"):
            one_token_streak.pop(sid, None)
            pending_live_cut_baseline.pop(sid, None)
            last_reported_step_by_session.pop(sid, None)
            zero_streak_by_session.pop(sid, None)
            reported_steps_by_session.pop(sid, None)
            clear_session("cache_not_effective", sid)
            clear_session("live_cut_prefix_regression", sid)
        if step.event_kind != "model_step":
            continue

        if step.cache_status != "reported" or step.cache_hit_rate is None:
            one_token_streak.pop(sid, None)
            zero_streak_by_session.pop(sid, None)
            last_reported_step_by_session.pop(sid, None)
            pending_live_cut_baseline.pop(sid, None)
            clear_session("cache_not_effective", sid)
            continue

        reported_step_no = reported_steps_by_session.get(sid, 0) + 1
        reported_steps_by_session[sid] = reported_step_no

        # Some relays report input - 1 for every request, including cold starts.
        # Retain the raw usage and cost estimate, but flag this unlikely pattern once per session.
        if step.input_tokens > 4096 and step.cache_read_tokens == step.input_tokens - 1 and not step.cache_write_tokens:
            count, first_input = one_token_streak.get(sid, (0, step.input_tokens))
            one_token_streak[sid] = (count + 1, first_input)
            if count >= 4 and step.input_tokens != first_input and sid not in warned_sessions:
                warned_sessions.add(sid)
                put(
                    (sid, f"cache_counter_pattern@{step.step_index}"),
                    CacheAlert(
                        code="cache_counter_pattern", severity="yellow", unit=step.unit, timestamp=step.timestamp,
                        session_id=step.session_id, step_index=step.step_index,
                        message="连续多步输入长度变化，但未命中缓存的输入始终只有 1 token。请核对服务商回报，节省金额仅供估算。",
                        details={"consecutive_steps": count + 1, "uncached_tokens": 1},
                    ),
                )
        else:
            one_token_streak.pop(sid, None)

        # Alert 1 (red): >= 2 consecutive reported zero-read steps AFTER the cold-start first two
        # reported steps. Step 1-2 are exempt; a later non-zero cache read clears the alert.
        if step.cache_status == "reported" and step.cache_read_tokens == 0 and step.input_tokens > 4096:
            if reported_step_no <= 2:
                zero_streak_by_session[sid] = 0
            else:
                streak = zero_streak_by_session.get(sid, 0) + 1
                zero_streak_by_session[sid] = streak
                if streak >= 2:
                    put(
                        (sid, "cache_not_effective"),
                        CacheAlert(
                            code="cache_not_effective",
                            severity="red",
                            message="同会话连续两步以上缓存命中为 0（已排除冷启动前两步），请检查中转站是否透传 cache_control 或提示词前缀是否漂移。",
                            step_index=step.step_index,
                            session_id=step.session_id,
                            unit=step.unit,
                            timestamp=step.timestamp,
                            details={"consecutive_zero_steps": streak, "input_tokens": step.input_tokens},
                        ),
                    )
        elif step.cache_status == "reported":
            zero_streak_by_session[sid] = 0
            if step.cache_read_tokens > 0:
                clear_session("cache_not_effective", sid)

        # Alert 2 (yellow): >300s gap between adjacent steps followed by >40% hit-rate drop.
        prev_step = last_reported_step_by_session.get(sid)
        if (
            prev_step is not None
            and prev_step.cache_hit_rate is not None
            and step.cache_status == "reported"
            and step.cache_hit_rate is not None
        ):
            t_prev = _parse_iso_seconds(prev_step.timestamp)
            t_curr = _parse_iso_seconds(step.timestamp)
            gap_s = (t_curr - t_prev) if (t_prev is not None and t_curr is not None) else step.elapsed_s
            drop = prev_step.cache_hit_rate - step.cache_hit_rate
            if gap_s > 300.0 and drop > 0.40:
                put(
                    (sid, f"ttl_expired_drop@{step.step_index}"),
                    CacheAlert(
                        code="ttl_expired_drop",
                        severity="yellow",
                        message="相邻两步间隔超过 300 秒且缓存命中率骤降超过 40%，疑似 5 分钟 TTL 过期。",
                        step_index=step.step_index,
                        session_id=step.session_id,
                        unit=step.unit,
                        timestamp=step.timestamp,
                        details={
                            "gap_seconds": round(gap_s, 1),
                            "previous_hit_rate": round(prev_step.cache_hit_rate, 4),
                            "current_hit_rate": round(step.cache_hit_rate, 4),
                        },
                    ),
                )

        # Alert 3 (red): live_cut followed immediately by >25% hit-rate drop in same session.
        if sid in pending_live_cut_baseline and step.cache_status == "reported" and step.cache_hit_rate is not None:
            pre_cut_rate, cut_step_idx, cut_tokens_saved = pending_live_cut_baseline.pop(sid)
            drop = pre_cut_rate - step.cache_hit_rate
            if drop > 0.25:
                cold_recompute_tokens = max(0, int(step.input_tokens or 0) - int(step.cache_read_tokens or 0))
                net_tokens = cut_tokens_saved - cold_recompute_tokens
                negative_roi = net_tokens < 0
                roi_note = (
                    f"（本次省 {cut_tokens_saved:,} vs 冷重算 {cold_recompute_tokens:,}，净亏 {-net_tokens:,} tokens）"
                    if negative_roi
                    else f"（本次省 {cut_tokens_saved:,} vs 冷重算 {cold_recompute_tokens:,}）"
                )
                put(
                    (sid, "live_cut_prefix_regression"),
                    CacheAlert(
                        code="live_cut_prefix_regression",
                        severity="red",
                        message=f"动态小切后紧邻下一步缓存命中率骤降超过 25%{roi_note}，疑似切点越过前缀地板。",
                        step_index=step.step_index,
                        session_id=step.session_id,
                        unit=step.unit,
                        timestamp=step.timestamp,
                        details={
                            "live_cut_step_index": cut_step_idx,
                            "pre_cut_hit_rate": round(pre_cut_rate, 4),
                            "post_cut_hit_rate": round(step.cache_hit_rate, 4),
                            "tokens_saved": cut_tokens_saved,
                            "cold_recompute_tokens": cold_recompute_tokens,
                            "net_tokens": net_tokens,
                            "negative_roi": negative_roi,
                        },
                    ),
                )
            else:
                # The next normal step after a healthy cut clears any earlier regression alert.
                clear_session("live_cut_prefix_regression", sid)

        if step.cache_status == "reported" and step.cache_hit_rate is not None:
            last_reported_step_by_session[sid] = step

    return [active[key] for key in order if key in active]


def _health_lamp(cache_status: CacheStatus, hit_rate: float | None) -> str:
    if cache_status != "reported" or hit_rate is None:
        return "gray"
    if hit_rate >= 0.85:
        return "green"
    if hit_rate >= 0.60:
        return "yellow"
    return "red"


def _aggregate_bucket(steps: list[TelemetryStep]) -> dict[str, Any]:
    reported_input = 0
    reported_cache_read = 0
    reported_count = 0
    total_input = 0
    total_uncached = 0
    total_cache_read = 0
    total_cache_write = 0
    total_output = 0
    total_cost = 0.0
    total_saved = 0.0
    known_pricing_steps = 0
    unknown_pricing_steps = 0
    live_cut_count = 0
    live_cut_saved = 0
    hard_compact_count = 0
    latest_context_used = 0
    latest_hard_threshold = 450_000
    latest_physical_window = 500_000
    model_steps = 0
    total_gen_seconds = 0.0
    latest_output_tps = 0.0

    for step in steps:
        if step.event_kind in ("keepalive", "resume"):
            continue
        latest_hard_threshold = step.hard_threshold
        # A panel sample is a single event. Never carry a numerator from another
        # session into a new window when the provider only reports output tokens.
        latest_physical_window = step.physical_window
        latest_context_used = 0
        if step.event_kind == "compact_hard_failed":
            latest_context_used = step.context_used
            continue
        if step.event_kind == "compact_live_cut":
            live_cut_count += 1
            live_cut_saved += step.tokens_saved
            # The live-cut estimate excludes parts of the provider request.
            latest_context_used = step.context_used or step.post_tokens
            continue
        if step.event_kind == "compact_hard":
            hard_compact_count += 1
            if step.post_tokens > 0:
                latest_context_used = step.post_tokens
            continue
        if step.event_kind != "model_step":
            continue

        model_steps += 1
        total_input += step.input_tokens
        total_uncached += step.uncached_input_tokens
        total_cache_read += step.cache_read_tokens
        total_cache_write += step.cache_write_tokens
        total_output += step.output_tokens
        step_priced: bool | None = step.pricing_known
        if step_priced is None:
            if step.model_id:
                step_priced = is_known_model_pricing(step.model_id)
            elif step.cost_usd > 0.0 or step.cache_saved_usd > 0.0:
                step_priced = True
        if step_priced is False:
            unknown_pricing_steps += 1
        elif step_priced is True:
            known_pricing_steps += 1
            total_cost += step.cost_usd
            total_saved += step.cache_saved_usd
        if step.elapsed_s > 0:
            total_gen_seconds += step.elapsed_s
            latest_output_tps = round(step.output_tokens / step.elapsed_s, 2)
        if step.context_used > 0:
            latest_context_used = step.context_used
        elif step.input_tokens > 0:
            latest_context_used = step.input_tokens
        if step.cache_status == "reported":
            reported_count += 1
            reported_input += step.input_tokens
            reported_cache_read += step.cache_read_tokens

    cache_status: CacheStatus = "reported" if reported_count > 0 else "unknown"
    weighted_rate: float | None = (
        round(reported_cache_read / reported_input, 4)
        if cache_status == "reported" and reported_input > 0
        else None
    )
    # A single unpriced model must not erase the cost of priced steps. Keep the priced subtotal
    # and disclose the unpriced count separately instead of reporting a global 0.
    pricing_known = known_pricing_steps > 0
    return {
        "cache_status": cache_status,
        "weighted_hit_rate": weighted_rate,
        "health_lamp": _health_lamp(cache_status, weighted_rate),
        "cache_reporting_suspect": False,
        "red_alert_count": 0,
        "yellow_alert_count": 0,
        "pricing_known": pricing_known,
        "pricing_estimated": pricing_known,
        "priced_step_count": known_pricing_steps,
        "unpriced_step_count": unknown_pricing_steps,
        "step_count": model_steps,
        "input_tokens": total_input,
        "uncached_input_tokens": total_uncached,
        "cache_read_tokens": total_cache_read,
        "cache_write_tokens": total_cache_write,
        "output_tokens": total_output,
        "cost_usd": round(total_cost, 4) if pricing_known else 0.0,
        "cache_saved_usd": round(total_saved, 4) if pricing_known else 0.0,
        "context_used": latest_context_used,
        "context_reported": latest_context_used > 0,
        "hard_threshold": latest_hard_threshold,
        "physical_window": latest_physical_window,
        "live_cut_count": live_cut_count,
        "live_cut_tokens_saved": live_cut_saved,
        "hard_compact_count": hard_compact_count,
        "latest_output_tps": latest_output_tps,
        "avg_output_tps": round(total_output / total_gen_seconds, 2) if total_gen_seconds > 0 else 0.0,
        "total_elapsed_s": round(total_gen_seconds, 3),
    }


def build_cache_panel_payload(
    steps: Iterable[TelemetryStep],
    *,
    project_id: str,
    unit_filter: str | None = None,
) -> dict[str, Any]:
    """Assemble the 3-tier cache telemetry payload consumed by GET /api/telemetry/cache."""
    all_steps = list(steps)
    filtered = [s for s in all_steps if not unit_filter or s.unit == unit_filter]

    tier1 = _aggregate_bucket(filtered)
    units_order = ["U1", "U2", "U3", "U4", "U5"]
    extra_units = sorted({s.unit for s in all_steps if s.unit not in units_order})
    tier2: dict[str, dict[str, Any]] = {}
    for u in units_order + extra_units:
        tier2[u] = _aggregate_bucket([s for s in all_steps if s.unit == u])

    alerts = evaluate_cache_alerts(filtered)
    all_alerts = alerts if not unit_filter else evaluate_cache_alerts(all_steps)

    def _apply_alert(bucket: dict[str, Any], alert: CacheAlert) -> None:
        if alert.severity == "red":
            bucket["red_alert_count"] = int(bucket.get("red_alert_count", 0)) + 1
            bucket["health_lamp"] = "red"
        else:
            bucket["yellow_alert_count"] = int(bucket.get("yellow_alert_count", 0)) + 1
            if bucket.get("health_lamp") == "green":
                bucket["health_lamp"] = "yellow"
        if alert.code == "cache_counter_pattern":
            bucket["cache_reporting_suspect"] = True

    for alert in alerts:
        _apply_alert(tier1, alert)
    for alert in all_alerts:
        if alert.unit in tier2:
            _apply_alert(tier2[alert.unit], alert)
    return {
        "project_id": project_id,
        "unit_filter": unit_filter or "",
        "tier1_global": tier1,
        "tier2_by_unit": tier2,
        "tier3_steps": [s.model_dump(mode="json") for s in filtered],
        "alerts": [a.model_dump(mode="json") for a in alerts],
    }


class _WorkspaceWriter:
    """Share ordering and append synchronization between roles using the same ledger."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.next_index: int | None = None


_writers: weakref.WeakValueDictionary[Path, _WorkspaceWriter] = weakref.WeakValueDictionary()
_writers_lock = threading.Lock()


class TelemetryStore:
    """Thread-safe JSONL store for workspace telemetry steps and live stream-json capture."""

    def __init__(self, steps_file: Path, project_id: str) -> None:
        self.steps_file = steps_file.resolve()
        self.summary_file = self.steps_file.with_name("summary.json")
        self.timings_file = self.steps_file.with_name("provider_timings.jsonl")
        self.project_id = project_id
        with _writers_lock:
            self._writer = _writers.setdefault(self.steps_file, _WorkspaceWriter())

    def record_timing(
        self,
        *,
        unit: str,
        role: str,
        session_id: str,
        output_tokens: int,
        duration_ms: int,
        tps: float,
    ) -> None:
        """Persist one provider-reported generation timing sample (output tokens per wall second)."""
        if output_tokens <= 0 or duration_ms <= 0:
            return
        row = {
            "timestamp": utc_now_iso(),
            "unit": unit,
            "role": role,
            "session_id": session_id,
            "output_tokens": int(output_tokens),
            "duration_ms": int(duration_ms),
            "tps": round(float(tps), 2),
        }
        with self._writer.lock:
            self.timings_file.parent.mkdir(parents=True, exist_ok=True)
            with self.timings_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def read_timings(self, limit: int = 2000) -> list[dict[str, Any]]:
        """Read recent provider timing samples in chronological order."""
        if not self.timings_file.is_file():
            return []
        rows: list[dict[str, Any]] = []
        for line in self.timings_file.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            try:
                row = json.loads(stripped)
            except ValueError:
                continue
            if isinstance(row, dict):
                rows.append(row)
        return rows[-limit:] if limit > 0 else rows

    def generation_speed(self, unit: str = "") -> dict[str, Any]:
        """Return latest and average provider generation speed, optionally for one unit."""
        rows = [r for r in self.read_timings() if not unit or str(r.get("unit") or "").upper() == unit.upper()]
        if not rows:
            return {"latest_tps": 0.0, "avg_tps": 0.0, "samples": 0, "source": "provider"}
        latest = float(rows[-1].get("tps") or 0.0)
        total_tokens = sum(int(r.get("output_tokens") or 0) for r in rows)
        total_ms = sum(int(r.get("duration_ms") or 0) for r in rows)
        avg = round(total_tokens / (total_ms / 1000.0), 2) if total_ms > 0 else 0.0
        return {"latest_tps": round(latest, 2), "avg_tps": avg, "samples": len(rows), "source": "provider"}

    def append(self, step: TelemetryStep) -> TelemetryStep:
        """Append one validated TelemetryStep line to .workspace/telemetry/steps.jsonl."""
        with self._writer.lock:
            self.steps_file.parent.mkdir(parents=True, exist_ok=True)
            if self._writer.next_index is None:
                self._writer.next_index = max((s.step_index for s in self.read_all()), default=-1) + 1
            if step.step_index < self._writer.next_index:
                step = step.model_copy(update={"step_index": self._writer.next_index})
            with self.steps_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(step.model_dump(mode="json"), ensure_ascii=False) + "\n")
            self._writer.next_index = step.step_index + 1
            return step

    def _write_badge_summary_unlocked(self) -> dict[str, Any]:
        from lib.utils.atomic_write import atomic_write_json

        panel = build_cache_panel_payload(self.read_all(), project_id=self.project_id)
        t1 = panel["tier1_global"]
        badge = {
            "cache_status": t1["cache_status"],
            "weighted_hit_rate": t1["weighted_hit_rate"],
            "health_lamp": t1["health_lamp"],
            "cache_saved_usd": t1["cache_saved_usd"],
            "pricing_known": t1.get("pricing_known", False),
            "priced_step_count": t1.get("priced_step_count", 0),
            "unpriced_step_count": t1.get("unpriced_step_count", 0),
            "live_cut_count": t1["live_cut_count"],
            "alert_count": len(panel["alerts"]),
            "red_alert_count": t1.get("red_alert_count", 0),
            "yellow_alert_count": t1.get("yellow_alert_count", 0),
            "cache_reporting_suspect": t1.get("cache_reporting_suspect", False),
        }
        try:
            st = self.steps_file.stat()
            payload = {"steps_size": st.st_size, "steps_mtime_ns": st.st_mtime_ns, "badge": badge}
            atomic_write_json(self.summary_file, payload)
        except OSError:
            pass
        return badge

    def read_badge_summary(self) -> dict[str, Any]:
        """Return cached lobby cache-badge metrics in O(1), recomputing only when steps.jsonl changed."""
        if not self.steps_file.is_file():
            return {
                "cache_status": "unknown",
                "weighted_hit_rate": None,
                "health_lamp": "gray",
                "cache_reporting_suspect": False,
                "pricing_known": False,
                "cache_saved_usd": 0.0,
                "live_cut_count": 0,
                "alert_count": 0,
                "red_alert_count": 0,
                "yellow_alert_count": 0,
            }
        try:
            st = self.steps_file.stat()
            if self.summary_file.is_file():
                cached = json.loads(self.summary_file.read_text(encoding="utf-8"))
                if (
                    isinstance(cached, dict)
                    and cached.get("steps_size") == st.st_size
                    and cached.get("steps_mtime_ns") == st.st_mtime_ns
                    and isinstance(cached.get("badge"), dict)
                    and "cache_reporting_suspect" in cached["badge"]
                    and "red_alert_count" in cached["badge"]
                    and "pricing_known" in cached["badge"]
                ):
                    return cached["badge"]
        except (OSError, ValueError):
            pass
        with self._writer.lock:
            return self._write_badge_summary_unlocked()

    def read_all(self) -> list[TelemetryStep]:
        """Load all persisted telemetry steps in chronological order."""
        if not self.steps_file.is_file():
            return []
        steps: list[TelemetryStep] = []
        for line in self.steps_file.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            try:
                steps.append(TelemetryStep.model_validate_json(stripped))
            except ValueError:
                continue
        return steps

    def make_stream_callback(
        self,
        *,
        unit: str,
        role: str = "primary",
        model_id: str = "",
        hard_threshold: int = 450_000,
        physical_window: int = 500_000,
        on_recorded: Callable[[TelemetryStep], None] | None = None,
    ) -> Callable[[ParsedStreamEvent], None]:
        """Build an on_event callback compatible with ZCodeRunner that records steps without double counting."""
        state = {"saw_model_step": False}
        context_by_session: dict[str, int] = {}

        def _handle(event: ParsedStreamEvent) -> None:
            recorded: TelemetryStep | None = None
            if event.kind == "compact" and event.compact_kind in ("live_cut", "hard"):
                p = event.compact_payload
                recorded = self.append(
                    TelemetryStep(
                        timestamp=utc_now_iso(),
                        project_id=self.project_id,
                        unit=unit,
                        role=role,
                        session_id=event.session_id,
                        event_kind="compact_live_cut" if event.compact_kind == "live_cut" else "compact_hard",
                        compact_kind=event.compact_kind,  # type: ignore[arg-type]
                        pre_tokens=int(p.get("preTokens") or 0),
                        post_tokens=int(p.get("postTokens") or 0),
                        tokens_saved=int(p.get("tokensSaved") or 0),
                        floor_index=p.get("floorIndex") if isinstance(p.get("floorIndex"), int) else None,
                        shadow_file=str(p.get("shadowFile") or ""),
                        context_used=(
                            context_by_session.get(event.session_id, 0)
                            if event.compact_kind == "live_cut" else int(p.get("postTokens") or 0)
                        ),
                        hard_threshold=int(p.get("threshold") or hard_threshold),
                        physical_window=physical_window,
                    )
                )
            elif event.kind == "compact_failed":
                recorded = self.append(
                    TelemetryStep(
                        project_id=self.project_id,
                        unit=unit,
                        role=role,
                        session_id=event.session_id,
                        event_kind="compact_hard_failed",
                        pre_tokens=event.context_used or 0,
                        # The pre-compaction estimate can differ from the last reported usage.
                        context_used=context_by_session.get(event.session_id, event.context_used or 0),
                        hard_threshold=hard_threshold,
                        physical_window=physical_window,
                    )
                )
            elif event.kind == "model_step" and event.usage:
                state["saw_model_step"] = True
                recorded = self._record_usage_step(
                    event=event,
                    unit=unit,
                    role=role,
                    model_id=model_id,
                    hard_threshold=hard_threshold,
                    physical_window=physical_window,
                )
            elif event.kind == "result" and event.usage and not state["saw_model_step"]:
                recorded = self._record_usage_step(
                    event=event,
                    unit=unit,
                    role=role,
                    model_id=model_id,
                    hard_threshold=hard_threshold,
                    physical_window=physical_window,
                )

            if recorded is not None:
                if recorded.context_used:
                    context_by_session[recorded.session_id] = recorded.context_used
                if on_recorded is not None:
                    on_recorded(recorded)

        return _handle

    def _record_usage_step(
        self,
        *,
        event: ParsedStreamEvent,
        unit: str,
        role: str,
        model_id: str,
        hard_threshold: int,
        physical_window: int,
    ) -> TelemetryStep:
        u = event.usage
        inp = int(u.get("input_tokens") or 0)
        out = int(u.get("output_tokens") or 0)
        cr = int(u.get("cache_read_tokens") or 0)
        cw = int(u.get("cache_write_tokens") or 0)
        status: CacheStatus = "reported" if event.cache_reported else "unknown"
        pricing_known = is_known_model_pricing(model_id)
        cost, saved = compute_step_cost(
            input_tokens=inp,
            output_tokens=out,
            cache_read_tokens=cr,
            cache_write_tokens=cw,
            model_id=model_id,
        )
        return self.append(
            TelemetryStep(
                timestamp=utc_now_iso(),
                project_id=self.project_id,
                unit=unit,
                role=role,
                session_id=event.session_id,
                event_kind="model_step",
                live_cut_skip_reason=event.live_cut_skip_reason,
                live_cut_estimate_tokens=event.live_cut_estimate_tokens,
                live_cut_provider_tokens=event.live_cut_provider_tokens,
                input_tokens=inp,
                output_tokens=out,
                cache_read_tokens=cr,
                cache_write_tokens=cw,
                cache_status=status,
                context_used=int(event.context_used or inp),
                hard_threshold=hard_threshold,
                physical_window=physical_window,
                cost_usd=cost,
                cache_saved_usd=saved,
                model_id=model_id,
                pricing_known=pricing_known,
                elapsed_s=max(0.0, float(getattr(event, "elapsed_s", 0.0) or 0.0)),
            )
        )
