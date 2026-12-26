"""ZCode stream-json NDJSON event parser with explicit cache-reporting detection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.contracts.tool_names import normalize_tool_names


_LIVE_CUT_SKIP_REASONS = (
    "below_min_tokens", "above_stop_line", "no_eligible_span", "not_shorter",
    "not_worthwhile", "shadow_capacity", "shadow_backup_failed", "checkpoint_failed",
    "pin_anchors_unavailable", "invalid_estimate", "not_tool_boundary", "unbalanced_tools",
    "cooldown", "insufficient_growth", "low_gain", "rewrite_cost", "rewrite_budget",
    "cache_prefix", "repeat_gain", "protected_failure", "cache_backoff",
)


@dataclass
class ParsedStreamEvent:
    """Normalized stream-json record emitted by the ZCode CLI process."""

    kind: str
    raw_type: str
    session_id: str = ""
    text: str = ""
    usage: dict[str, Any] = field(default_factory=dict)
    cache_reported: bool = False
    context_used: int | None = None
    context_window: int | None = None
    compact_kind: str | None = None
    compact_payload: dict[str, Any] = field(default_factory=dict)
    live_cut_skip_reason: str = ""
    live_cut_estimate_tokens: int = 0
    live_cut_provider_tokens: int = 0
    tool_name: str = ""
    tool_call_id: str = ""
    error_message: str = ""
    rapid_refill: bool = False
    elapsed_s: float = 0.0
    raw: dict[str, Any] = field(default_factory=dict)


def extract_usage_and_cache_flag(usage: Any, cache_hit: Any = None) -> tuple[dict[str, int], bool]:
    """Extract normalized token counts and whether the upstream provider explicitly reported cache fields."""
    out: dict[str, int] = {}
    reported = False

    if isinstance(usage, dict):
        inp = usage.get("inputTokens", usage.get("input_tokens", usage.get("prompt_tokens")))
        if isinstance(inp, (int, float)):
            out["input_tokens"] = max(0, int(inp))
        out_tok = usage.get("outputTokens", usage.get("output_tokens", usage.get("completion_tokens")))
        if isinstance(out_tok, (int, float)):
            out["output_tokens"] = max(0, int(out_tok))

        read_keys = ("cacheReadTokens", "cache_read_input_tokens", "cache_read_tokens", "cached_tokens", "prompt_cache_hit_tokens")
        write_keys = ("cacheWriteTokens", "cache_creation_input_tokens", "cache_write_tokens", "cacheCreationTokens")
        for key in read_keys:
            if key in usage and isinstance(usage[key], (int, float)):
                out["cache_read_tokens"] = max(0, int(usage[key]))
                reported = True
                break
        for key in write_keys:
            if key in usage and isinstance(usage[key], (int, float)):
                out["cache_write_tokens"] = max(0, int(usage[key]))
                reported = True
                break
        cache_obj = usage.get("cache")
        if isinstance(cache_obj, dict):
            if isinstance(cache_obj.get("read"), (int, float)):
                out["cache_read_tokens"] = max(0, int(cache_obj["read"]))
                reported = True
            if isinstance(cache_obj.get("write"), (int, float)):
                out["cache_write_tokens"] = max(0, int(cache_obj["write"]))
                reported = True
        details = usage.get("prompt_tokens_details")
        if isinstance(details, dict) and isinstance(details.get("cached_tokens"), (int, float)):
            out["cache_read_tokens"] = max(0, int(details["cached_tokens"]))
            reported = True

    if isinstance(cache_hit, dict):
        if "input_tokens" not in out and isinstance(cache_hit.get("inputTokens"), (int, float)):
            out["input_tokens"] = max(0, int(cache_hit["inputTokens"]))
        cr = cache_hit.get("cacheReadTokens")
        cw = cache_hit.get("cacheWriteTokens")
        if isinstance(cr, (int, float)) and int(cr) > 0:
            out["cache_read_tokens"] = max(0, int(cr))
            reported = True
        if isinstance(cw, (int, float)) and int(cw) > 0:
            out["cache_write_tokens"] = max(0, int(cw))
            reported = True

    return out, reported


def _turn_failure_message(err: dict[str, Any], fallback: str) -> str:
    """Prefer the actionable provider failure (HTTP status/model/provider) over wrapper text."""
    chain: list[dict[str, Any]] = []
    current: Any = err
    while isinstance(current, dict) and len(chain) < 6:
        chain.append(current)
        current = current.get("cause") if isinstance(current.get("cause"), dict) else None
    base = ""
    provider_context: dict[str, Any] = {}
    for item in chain:
        code = str(item.get("code") or "")
        message = str(item.get("message") or "")
        if code == "model_request_failed" or message.strip().lower().startswith("model request failed"):
            base = message.strip() or base
            ctx = item.get("context")
            if isinstance(ctx, dict):
                provider_context = ctx
            break
    if not base:
        base = str(err.get("message") or fallback)
    extras: list[str] = []
    if provider_context.get("statusCode") is not None:
        extras.append(f"HTTP {provider_context['statusCode']}")
    if provider_context.get("modelId"):
        extras.append(f"model={provider_context['modelId']}")
    if provider_context.get("providerId"):
        extras.append(f"provider={provider_context['providerId']}")
    if "retryable" in provider_context:
        extras.append(f"retryable={str(bool(provider_context['retryable'])).lower()}")
    cause_messages = [
        str(item.get("message") or "").strip()
        for item in chain
        if item is not (chain[0] if chain else {}) and str(item.get("message") or "").strip()
    ]
    if cause_messages:
        extras.append("cause=" + ": ".join(dict.fromkeys(cause_messages)))
    message = base if not extras else f"{base}（{'，'.join(extras)}）"
    return message[:600]


def parse_stream_event(
    obj: dict[str, Any],
    *,
    tool_call_names: dict[str, str] | None = None,
) -> ParsedStreamEvent | None:
    """Normalize one ZCode stream-json line into a typed ParsedStreamEvent."""
    if not isinstance(obj, dict):
        return None
    raw_type = str(obj.get("type") or "")
    payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
    session_id = str(obj.get("sessionId") or payload.get("sessionId") or "")

    if raw_type == "session.updated":
        network = payload.get("type")
        if network in ("model_request_started", "model_retry_scheduled", "model_stream_stalled"):
            # Keep progress independent of billing and never copy headers into the run log.
            fields = {k: payload[k] for k in ("attempt", "nextAttempt", "delayMs", "statusCode")
                      if type(payload.get(k)) is int and payload[k] >= 0}
            return ParsedStreamEvent(kind=network, raw_type=raw_type, session_id=session_id, raw=fields)
        if network in ("model_request_failed", "model_request_completed"):
            return None
        if (
            payload.get("status") == "failed" and payload.get("display") == "separator"
            and "compactReason" in payload and isinstance(payload.get("preCompactTokenCount"), int)
        ):
            return ParsedStreamEvent(
                kind="compact_failed",
                raw_type=raw_type,
                session_id=session_id,
                context_used=max(0, payload["preCompactTokenCount"]),
                raw=obj,
            )
        compact_kind = payload.get("compactKind")
        if compact_kind in ("live_cut", "hard"):
            return ParsedStreamEvent(
                kind="compact",
                raw_type=raw_type,
                session_id=session_id,
                compact_kind=str(compact_kind),
                compact_payload=dict(payload),
                raw=obj,
            )
        # Match authoritative model_complete payloads only; skip low-level HTTP attempt telemetry records.
        if (
            "cacheHit" in payload
            or "contextWindow" in payload
            or ("stopReason" in payload and "usage" in payload)
        ):
            usage_norm, cache_reported = extract_usage_and_cache_flag(
                payload.get("usage"), payload.get("cacheHit")
            )
            cw = payload.get("contextWindow")
            ctx_window = int(cw) if isinstance(cw, (int, float)) and int(cw) > 0 else None
            ctx_used = usage_norm.get("input_tokens")
            skip_reason = payload.get("liveCutSkipReason")
            decision = payload.get("liveCutDecision")
            decision = decision if isinstance(decision, dict) else {}
            estimate = decision.get("estimateTokens")
            provider = decision.get("providerTokens")
            # A hard compaction replaces the context mid-turn; the decision for that turn can
            # still describe the pre-compaction 447k context while this request only carried 21k.
            # Do not attach a stale skip reason to a step whose actual input is far smaller.
            actual_input = usage_norm.get("input_tokens") or 0
            if (
                actual_input > 0
                and isinstance(provider, int)
                and provider > actual_input + 20_000
                and provider > actual_input * 1.5
            ):
                skip_reason = ""
                estimate = None
                provider = None
            return ParsedStreamEvent(
                kind="model_step",
                raw_type=raw_type,
                session_id=session_id,
                usage=usage_norm,
                cache_reported=cache_reported,
                context_used=ctx_used,
                context_window=ctx_window,
                live_cut_skip_reason=skip_reason if skip_reason in _LIVE_CUT_SKIP_REASONS else "",
                live_cut_estimate_tokens=estimate if type(estimate) is int and estimate > 0 else 0,
                live_cut_provider_tokens=provider if type(provider) is int and provider > 0 else 0,
                raw=obj,
            )
        return None

    if raw_type == "turn.completed":
        usage_norm, cache_reported = extract_usage_and_cache_flag(payload.get("usage"))
        return ParsedStreamEvent(
            kind="turn_completed",
            raw_type=raw_type,
            session_id=session_id,
            text=str(payload.get("response") or ""),
            usage=usage_norm,
            cache_reported=cache_reported,
            raw=obj,
        )

    if raw_type == "turn.failed":
        err = payload.get("error") if isinstance(payload.get("error"), dict) else {}
        msg = _turn_failure_message(err, str(payload.get("turnPhase") or "turn.failed"))
        context = err.get("context") if isinstance(err.get("context"), dict) else {}
        rapid_refill = (
            "compact_rapid_refill_breaker" in (context.get("reason"), err.get("reason"), payload.get("reason"))
            or msg.startswith("Autocompact stopped because the context refilled")
        )
        return ParsedStreamEvent(
            kind="turn_failed",
            raw_type=raw_type,
            session_id=session_id,
            error_message=msg,
            rapid_refill=rapid_refill,
            raw=obj,
        )

    if raw_type == "result":
        proj = obj.get("projection") if isinstance(obj.get("projection"), dict) else (payload.get("projection") or {})
        usage_norm, cache_reported = extract_usage_and_cache_flag(obj.get("usage"))
        ctx_used = proj.get("contextUsed") if isinstance(proj, dict) else None
        ctx_window = proj.get("contextWindow") if isinstance(proj, dict) else None
        return ParsedStreamEvent(
            kind="result",
            raw_type=raw_type,
            session_id=session_id,
            text=str(obj.get("response") or ""),
            usage=usage_norm,
            cache_reported=cache_reported,
            context_used=int(ctx_used) if isinstance(ctx_used, (int, float)) else None,
            context_window=int(ctx_window) if isinstance(ctx_window, (int, float)) else None,
            raw=obj,
        )

    if raw_type == "message.upserted":
        content = payload.get("content")
        if isinstance(content, str) and content:
            return ParsedStreamEvent(kind="text", raw_type=raw_type, session_id=session_id, text=content, raw=obj)
        return None

    if raw_type == "model.streaming":
        payload_kind = payload.get("kind")
        if payload_kind in (None, "text", "text_delta") and isinstance(payload.get("delta"), str):
            return ParsedStreamEvent(
                kind="text_delta", raw_type=raw_type, session_id=session_id, text=payload["delta"], raw=obj
            )
        if payload_kind in ("reasoning_start", "reasoning_delta", "reasoning_end"):
            delta = payload.get("delta")
            if payload_kind == "reasoning_delta" and not (isinstance(delta, str) and delta):
                return None
            return ParsedStreamEvent(
                kind={
                    "reasoning_start": "thinking_start",
                    "reasoning_delta": "thinking_delta",
                    "reasoning_end": "thinking_end",
                }[payload_kind],
                raw_type=raw_type,
                session_id=session_id,
                text=delta if isinstance(delta, str) else "",
                raw=obj,
            )
        return None

    if raw_type == "tool.updated":
        err = payload.get("error") if isinstance(payload.get("error"), dict) else {}
        tool_call_id = str(
            payload.get("toolCallId")
            or payload.get("callId")
            or payload.get("id")
            or obj.get("toolCallId")
            or err.get("toolCallId")
            or ""
        ).strip()
        raw_tool_name = str(
            payload.get("toolName")
            or payload.get("name")
            or payload.get("tool")
            or err.get("toolName")
            or err.get("tool")
            or ""
        ).strip()
        tool_name = normalize_tool_names(raw_tool_name) if raw_tool_name else ""
        if tool_call_names is not None and tool_call_id:
            if tool_name:
                tool_call_names[tool_call_id] = tool_name
            else:
                tool_name = tool_call_names.get(tool_call_id, "")
        return ParsedStreamEvent(
            kind="tool",
            raw_type=raw_type,
            session_id=session_id,
            tool_name=tool_name,
            tool_call_id=tool_call_id,
            error_message=str(err.get("message") or "")[:400],
            raw=obj,
        )

    return None
