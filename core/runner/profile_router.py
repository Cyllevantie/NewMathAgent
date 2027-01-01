"""Model profile persistence, capability lookup, effort mapping, and compaction routing."""

from __future__ import annotations

import json
import ipaddress
import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from core.contracts.app_paths import AppPaths
from core.contracts.state_io import load_validated_json, save_validated_json
from core.contracts.schemas import (
    PRESET_WINDOWS,
    RECOMMENDED_EFFORT_BY_ROLE,
    RECOMMENDED_EFFORT_BY_UNIT,
    CompactRuntimeConfig,
    ContextWindowPreset,
    EffortLevel,
    EffortResolution,
    ModelProfile,
    ProviderConfig,
    ProxyConfig,
    UnitId,
    compute_hard_threshold,
    compute_stock_virtual_window,
)

from core.runner.provider_credentials import effective_slot_provider

EngineMode = Literal["custom", "stock_fallback"]

_BUILTIN_CACHE: dict[Path, tuple[float, dict[str, Any]]] = {}
_BUILTIN_CACHE_LOCK = threading.Lock()

_FALLBACK_REASONING_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (r".*deepseek-v4[.-]1-flash.*", ("disabled", "low", "high", "max")),
    (r".*deepseek-v4-(?:flash|pro).*", ("disabled", "low", "high", "max")),
    (r".*claude-(?:fable|opus|sonnet|mythos)-5.*", ("low", "medium", "high", "xhigh", "max")),
    (r".*gpt-6(?:\.\d+)?-(?:astra|sol|luna|terra).*", ("none", "low", "medium", "high", "xhigh", "max")),
    (r".*gpt-5\.6.*", ("none", "low", "medium", "high", "xhigh", "max")),
    (r".*gpt-5\.4.*", ("none", "low", "medium", "high", "xhigh")),
    (r".*glm-5\.3.*", ("low", "high", "max")),
    (r".*kimi-k3.*", ("low", "high", "max")),
    (r".*", ("disabled", "enabled")),
)

_EFFORT_PREFERENCE_MAP: dict[str, tuple[str, ...]] = {
    "": ("medium", "high", "enabled", "max", "low"),
    "disabled": ("disabled", "none", "low"),
    "none": ("disabled", "none", "low"),
    "enabled": ("enabled", "medium", "high", "max", "low"),
    "low": ("low", "medium", "enabled", "high", "max"),
    "medium": ("high", "enabled", "low", "max"),
    "high": ("high", "xhigh", "max", "enabled", "medium", "low"),
    "xhigh": ("xhigh", "max", "high", "enabled", "medium", "low"),
    "max": ("max", "xhigh", "high", "enabled", "medium", "low"),
}

_EFFORT_PREFERENCE_MAP_COST_FIRST: dict[str, tuple[str, ...]] = {
    "": ("medium", "low", "enabled", "high", "max"),
    "disabled": ("disabled", "none", "low"),
    "none": ("disabled", "none", "low"),
    "enabled": ("enabled", "low", "medium", "high", "max"),
    "low": ("low", "enabled", "medium", "high", "max"),
    "medium": ("low", "enabled", "high", "max"),
    "high": ("medium", "enabled", "low", "max"),
    "xhigh": ("high", "medium", "enabled", "max", "low"),
    "max": ("xhigh", "high", "medium", "enabled", "low"),
}

_UNIT_IDS: tuple[UnitId, ...] = ("U1", "U2", "U3", "U4", "U5")


@dataclass(frozen=True)
class ModelCapabilities:
    """Resolved runtime capabilities for one model under a given API protocol."""

    model_id: str
    supported_levels: list[str]
    context_window: int
    max_output_tokens: int
    supports_image: bool
    supports_pdf: bool
    context_window_known: bool

    def output_limit(self, provider: ProviderConfig) -> int:
        """Use one output cap for request generation and compaction reserves."""
        return min(provider.max_output_tokens, self.max_output_tokens)


@dataclass(frozen=True)
class ResolvedUnitRoute:
    """Concrete provider, effort, context window, and compaction settings for one execution."""

    unit: UnitId
    role: str
    engine_mode: EngineMode
    provider: ProviderConfig
    effort: EffortResolution
    capabilities: ModelCapabilities
    physical_window: int
    effective_context_window: int
    hard_threshold: int
    compact: CompactRuntimeConfig
    pin_snapshot: str | None = None


def _normalize_url_for_rule_match(value: str) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    try:
        parsed = urlparse(raw)
        if not parsed.scheme or not parsed.netloc:
            return raw.rstrip("/")
        path = (parsed.path or "").rstrip("/")
        return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{path}"
    except ValueError:
        return raw.rstrip("/")


def _matches_pattern(pattern: str, value: str, *, ignore_case: bool = False) -> bool:
    if not pattern:
        return False
    try:
        flags = re.IGNORECASE if ignore_case else 0
        return bool(re.match(f"^(?:{pattern})$", value, flags))
    except re.error:
        return False


def _load_builtin_config(builtin_path: Path | None) -> dict[str, Any]:
    path = builtin_path or AppPaths.default().builtin_provider_config
    if not path.is_file():
        return {}
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return {}
    with _BUILTIN_CACHE_LOCK:
        cached = _BUILTIN_CACHE.get(path)
        if cached and cached[0] == mtime:
            return cached[1]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    with _BUILTIN_CACHE_LOCK:
        _BUILTIN_CACHE[path] = (mtime, data)
    return data


def _iter_matching_rules(
    model_rules_cfg: dict[str, Any],
    *,
    model_id: str,
    api_type: str,
    base_url: str,
) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    norm_url = _normalize_url_for_rule_match(base_url)

    for rule in model_rules_cfg.get("modelRules") or []:
        if isinstance(rule, dict) and _matches_pattern(
            str(rule.get("modelMatch") or ""), model_id, ignore_case=True
        ):
            matched.append(rule)

    for rule in model_rules_cfg.get("modelApiRules") or []:
        if not isinstance(rule, dict):
            continue
        if not _matches_pattern(str(rule.get("modelMatch") or ""), model_id, ignore_case=True):
            continue
        api_pat = str(rule.get("apiTypeMatch") or "")
        if api_pat and (not api_type or not _matches_pattern(api_pat, api_type)):
            continue
        matched.append(rule)

    for rule in model_rules_cfg.get("providerSiteRules") or []:
        if not isinstance(rule, dict):
            continue
        if not _matches_pattern(str(rule.get("modelMatch") or ""), model_id, ignore_case=True):
            continue
        if not norm_url or not _matches_pattern(str(rule.get("baseUrlMatch") or ""), norm_url):
            continue
        api_pat = str(rule.get("apiTypeMatch") or "")
        if api_pat and (not api_type or not _matches_pattern(api_pat, api_type)):
            continue
        matched.append(rule)

    return matched


def resolve_model_capabilities(
    model_id: str,
    *,
    api_type: str = "",
    base_url: str = "",
    builtin_path: Path | None = None,
    supported_levels_override: list[str] | None = None,
) -> ModelCapabilities:
    """Resolve supported reasoning levels and token limits from the builtin provider catalog."""
    cleaned_id = str(model_id or "").strip()
    data = _load_builtin_config(builtin_path)
    mcr = ((data.get("config") or {}).get("modelConfigRules") or {}) if isinstance(data, dict) else {}

    levels: list[str] = []
    matched_specific_levels = False
    context_window: int | None = None
    max_output = 32_768
    supports_image = True
    supports_pdf = api_type != "openai-responses"

    if isinstance(mcr, dict) and cleaned_id:
        for rule in _iter_matching_rules(mcr, model_id=cleaned_id, api_type=api_type, base_url=base_url):
            cfg = rule.get("config")
            if not isinstance(cfg, dict):
                continue
            props = cfg.get("properties")
            if isinstance(props, dict):
                cw = props.get("contextWindow")
                if isinstance(cw, (int, float)) and int(cw) > 0:
                    context_window = int(cw)
                inp = props.get("inputFormat")
                if isinstance(inp, dict):
                    if isinstance(inp.get("supportsImage"), bool):
                        supports_image = inp["supportsImage"]
                    if isinstance(inp.get("supportsPdf"), bool):
                        supports_pdf = inp["supportsPdf"]
            opt_specs = cfg.get("optionSpecs")
            if isinstance(opt_specs, dict):
                rl = opt_specs.get("reasoningLevel")
                if isinstance(rl, dict):
                    vals = [str(v).strip() for v in (rl.get("values") or []) if str(v).strip()]
                    if vals:
                        levels = vals
                        if str(rule.get("modelMatch") or "").strip() not in ("", ".*"):
                            matched_specific_levels = True
                mo = opt_specs.get("maxOutputTokens")
                if isinstance(mo, dict):
                    max_val = mo.get("max")
                    if isinstance(max_val, (int, float)) and int(max_val) > 0:
                        max_output = int(max_val)

    if not matched_specific_levels:
        for pat, fallback in _FALLBACK_REASONING_RULES:
            if pat == ".*" and levels:
                break
            if _matches_pattern(pat, cleaned_id or "default", ignore_case=True):
                levels = list(fallback)
                break

    if supported_levels_override:
        cleaned_ov = [str(v).strip() for v in supported_levels_override if str(v).strip()]
        if cleaned_ov:
            levels = cleaned_ov

    # Qianwen compatible-mode Responses rejects input_file even for PDF-capable models.
    if api_type == "openai-responses":
        host = (urlparse(base_url).hostname or "").rstrip(".")
        if host == "qianwenaiapi.com" or host.endswith(".qianwenaiapi.com") or (
            host.startswith("dashscope") and host.endswith(".aliyuncs.com")
        ):
            supports_pdf = False

    # The builtin generic rule ("modelMatch": ".*") assigns a 1M window and 128K max
    # output to every model, which overstates smaller gateways/models such as SenseNova
    # 6.8-flash-lite (~256K input, 32K output observed; 251.8K/254.6K triggers HTTP 400).
    # Only trust catalog overrides when the rule is model-specific (modelMatch != ".*").
    matched_specific_window = False
    if isinstance(mcr, dict) and cleaned_id:
        for rule in _iter_matching_rules(mcr, model_id=cleaned_id, api_type=api_type, base_url=base_url):
            if str(rule.get("modelMatch") or "").strip() == ".*":
                continue
            cfg = rule.get("config") if isinstance(rule, dict) else None
            props = cfg.get("properties") if isinstance(cfg, dict) else None
            if isinstance(props, dict) and isinstance(props.get("contextWindow"), (int, float)):
                matched_specific_window = True
    if not matched_specific_window:
        low_id = (cleaned_id or "").lower()
        if "sensenova-6.8-flash-lite" in low_id or "sn-sensenova-6-8-flash-lite" in low_id:
            context_window = 262_144
            max_output = min(max_output, 32_768)
            context_window_known = True

    return ModelCapabilities(
        model_id=cleaned_id,
        supported_levels=levels,
        context_window=context_window or PRESET_WINDOWS["500k"],
        context_window_known=context_window is not None,
        max_output_tokens=max_output,
        supports_image=supports_image,
        supports_pdf=supports_pdf,
    )


def supported_reasoning_levels(
    model_id: str,
    *,
    api_type: str = "",
    base_url: str = "",
    builtin_path: Path | None = None,
) -> list[str]:
    """Return the exact list of valid reasoningLevel values for a model."""
    return resolve_model_capabilities(
        model_id,
        api_type=api_type,
        base_url=base_url,
        builtin_path=builtin_path,
    ).supported_levels


def pick_reasoning_level(
    supported: list[str],
    wanted: str,
    *,
    custom_mapping: dict[str, str] | None = None,
    strategy: str = "quality_first",
) -> tuple[str, bool, str]:
    """Map a requested effort level onto the closest valid level supported by the model."""
    wanted_norm = str(wanted or "").strip()
    key = wanted_norm.lower()
    pref_table = (
        _EFFORT_PREFERENCE_MAP_COST_FIRST
        if str(strategy or "").strip().lower() == "cost_first"
        else _EFFORT_PREFERENCE_MAP
    )

    # 1. Explicit custom mapping rule takes priority when configured (profile-level or card-level).
    mapped_target = str((custom_mapping or {}).get(key) or "").strip().lower()
    if mapped_target:
        if not supported or mapped_target in supported:
            if mapped_target != key:
                return mapped_target, True, f"按自定义映射：{wanted_norm or 'default'} → {mapped_target}"
            return mapped_target, False, ""
        # Custom target itself is unsupported on this model: cascade from custom target onto supported tiers.
        cascade_prefs = pref_table.get(mapped_target, ("high", "enabled", "medium", "max", "low"))
        for candidate in cascade_prefs:
            if candidate in supported:
                return candidate, True, f"自定义目标 {mapped_target} 不受支持，自动映射为 {candidate}"

    if not supported:
        effective = wanted_norm or "high"
        return effective, False, ""
    if wanted_norm and wanted_norm in supported:
        return wanted_norm, False, ""

    prefs = pref_table.get(key, ("high", "enabled", "medium", "max", "low"))
    chosen = ""
    for candidate in prefs:
        if candidate in supported:
            chosen = candidate
            break
    if not chosen:
        non_off = [v for v in supported if v.lower() not in ("disabled", "none", "off")]
        chosen = non_off[0] if non_off else supported[0]

    strategy_hint = "省速优先" if strategy == "cost_first" else "质量优先"
    note = f"模型不支持 {wanted_norm or 'default'}，自动映射为 {chosen}（{strategy_hint}）"
    return chosen, True, note


def _merged_effort_mapping(profile: ModelProfile, provider: ProviderConfig) -> dict[str, str]:
    merged: dict[str, str] = {}
    for k, v in (getattr(profile, "effort_mapping", None) or {}).items():
        if str(k).strip() and str(v).strip():
            merged[str(k).strip().lower()] = str(v).strip().lower()
    for k, v in (getattr(provider, "effort_mapping", None) or {}).items():
        if str(k).strip() and str(v).strip():
            merged[str(k).strip().lower()] = str(v).strip().lower()
    return merged


def _normalize_effort_literal(level: str) -> EffortLevel:
    valid = {"disabled", "enabled", "low", "medium", "high", "xhigh", "max"}
    if level in valid:
        return level  # type: ignore[return-value]
    if level in ("none", "off"):
        return "disabled"
    return "high"


def resolve_effort_table(
    profile: ModelProfile,
    *,
    builtin_path: Path | None = None,
) -> dict[str, EffortResolution]:
    """Resolve effective reasoning levels for U1..U5 and all configured sub-roles."""
    result: dict[str, EffortResolution] = {}
    strategy = getattr(profile, "effort_mapping_strategy", "quality_first")
    for unit in _UNIT_IDS:
        provider = effective_slot_provider(profile, unit)
        caps = resolve_model_capabilities(
            provider.model_id,
            api_type=provider.api_type,
            base_url=provider.base_url,
            builtin_path=builtin_path,
            supported_levels_override=provider.supported_levels_override,
        )
        recommended = RECOMMENDED_EFFORT_BY_UNIT[unit]
        configured = profile.effort_by_unit.get(unit, recommended)
        eff_raw, mapped, note = pick_reasoning_level(
            caps.supported_levels,
            configured,
            custom_mapping=_merged_effort_mapping(profile, provider),
            strategy=strategy,
        )
        if unit == "U5" and configured == "max" and not note:
            note = "写作不建议开启 max，推荐保持 medium 以防重推公式"
        elif unit == "U2" and configured in ("disabled", "low") and not note:
            note = "建模与推导建议保持 high 或 max"
        result[unit] = EffortResolution(
            target=unit,
            recommended=recommended,
            configured=configured,
            effective=_normalize_effort_literal(eff_raw),
            supported_levels=list(caps.supported_levels),
            mapped=mapped,
            note=note,
        )

    role_keys = set(RECOMMENDED_EFFORT_BY_ROLE.keys()) | set(profile.effort_overrides_by_role.keys())
    for role_key in sorted(role_keys):
        unit_prefix = role_key.split(":", 1)[0]
        provider = (
            effective_slot_provider(profile, unit_prefix)
            if unit_prefix in _UNIT_IDS
            else profile.provider
        )
        caps = resolve_model_capabilities(
            provider.model_id,
            api_type=provider.api_type,
            base_url=provider.base_url,
            builtin_path=builtin_path,
            supported_levels_override=provider.supported_levels_override,
        )
        recommended = RECOMMENDED_EFFORT_BY_ROLE.get(role_key, "medium")
        configured = profile.effort_overrides_by_role.get(role_key, recommended)
        eff_raw, mapped, note = pick_reasoning_level(
            caps.supported_levels,
            configured,
            custom_mapping=_merged_effort_mapping(profile, provider),
            strategy=strategy,
        )
        result[role_key] = EffortResolution(
            target=role_key,
            recommended=recommended,
            configured=configured,
            effective=_normalize_effort_literal(eff_raw),
            supported_levels=list(caps.supported_levels),
            mapped=mapped,
            note=note,
        )
    return result


def resolve_context_limits(
    preset: ContextWindowPreset, provider: ProviderConfig, caps: ModelCapabilities,
) -> tuple[int, int]:
    """Resolve the physical window and hard threshold in tokens for an endpoint."""
    window = PRESET_WINDOWS.get(preset, caps.context_window)
    if caps.context_window_known:
        window = min(window, caps.context_window)
    if preset == "1m" and window == PRESET_WINDOWS["500k"]:
        preset = "500k"
    return window, compute_hard_threshold(preset, window, caps.output_limit(provider))


def _live_cut_start(profile: ModelProfile, provider: ProviderConfig, window: int, hard: int) -> int:
    """Choose a preset minimum for local endpoints or hosted providers."""
    if profile.compact.live_cut_min_tokens is not None:
        return profile.compact.live_cut_min_tokens
    host = (urlparse(provider.base_url).hostname or "").rstrip(".")
    try:
        local = ipaddress.ip_address(host).is_private
    except ValueError:
        local = host in ("", "localhost") or host.endswith((".localhost", ".local"))
    if profile.context_window_preset == "model_default" or window < PRESET_WINDOWS["500k"]:
        default = 24_000 if local else 32_000
        return min(default, max(1_000, hard // 2)) if hard else default
    # Rewriting the prefix every few steps loses audit history and invalidates prompt caches.
    # Both large presets have a separate hard guard at 450k/550k (or lower with reserves).
    return min(300_000, max(1_000, hard // 2)) if 0 < hard < 350_000 else 300_000


def resolve_unit_route(
    profile: ModelProfile,
    unit: UnitId,
    *,
    role: str = "primary",
    engine_mode: EngineMode = "custom",
    shadow_dir: str = "",
    pin_anchors_file: str = "",
    builtin_path: Path | None = None,
    effort_override: str = "",
) -> ResolvedUnitRoute:
    """Build the complete runtime provider, effort, window, and compaction route for a unit."""
    provider = effective_slot_provider(profile, unit)
    caps = resolve_model_capabilities(
        provider.model_id,
        api_type=provider.api_type,
        base_url=provider.base_url,
        builtin_path=builtin_path,
        supported_levels_override=provider.supported_levels_override,
    )
    effort_table = resolve_effort_table(profile, builtin_path=builtin_path)
    role_key = f"{unit}:{role}"
    if effort_override:
        # A read-only reviewer that exhausted its output budget on reasoning may be retried
        # at a lower effort without touching the configured role profile.
        eff_raw, mapped, note = pick_reasoning_level(
            caps.supported_levels,
            effort_override,
            custom_mapping=_merged_effort_mapping(profile, provider),
            strategy=getattr(profile, "effort_mapping_strategy", "quality_first"),
        )
        effort = EffortResolution(
            target=role_key,
            recommended=RECOMMENDED_EFFORT_BY_ROLE.get(role_key, "medium"),
            configured=_normalize_effort_literal(effort_override),
            effective=_normalize_effort_literal(eff_raw),
            supported_levels=list(caps.supported_levels),
            mapped=mapped,
            note=note,
        )
    else:
        effort = effort_table.get(role_key, effort_table[unit])

    physical_window, hard_threshold = resolve_context_limits(profile.context_window_preset, provider, caps)

    if engine_mode == "stock_fallback":
        effective_window = compute_stock_virtual_window(
            profile.context_window_preset,
            physical_window,
            max_output_tokens=caps.output_limit(provider),
        )
    else:
        effective_window = physical_window

    mode = profile.compact.mode if engine_mode == "custom" else "native"
    compact_runtime = CompactRuntimeConfig(
        enabled=profile.compact.enabled and hard_threshold > 0,
        mode=mode if hard_threshold else "off",
        hard_threshold_tokens=hard_threshold or None,
        live_cut_min_tokens=_live_cut_start(profile, provider, physical_window, hard_threshold),
        keep_rounds=profile.compact.keep_rounds,
        pointer_tokens=profile.compact.pointer_tokens,
        shadow_dir=shadow_dir,
        pin_anchors_file=pin_anchors_file,
    )

    return ResolvedUnitRoute(
        unit=unit,
        role=role,
        engine_mode=engine_mode,
        provider=provider,
        effort=effort,
        capabilities=caps,
        physical_window=physical_window,
        effective_context_window=effective_window,
        hard_threshold=hard_threshold,
        compact=compact_runtime,
    )


def resolve_figure_artist_route(
    profile: ModelProfile,
    artist_id: str,
    *,
    engine_mode: EngineMode = "custom",
    builtin_path: Path | None = None,
) -> ResolvedUnitRoute:
    """Resolve provider and effort for one figure artist ('artist_1'..'artist_4'), falling back to U4."""
    base = resolve_unit_route(
        profile,
        "U4",
        role=artist_id,
        engine_mode=engine_mode,
        builtin_path=builtin_path,
    )
    overrides = getattr(profile, "figure_artist_overrides", None) or {}
    if artist_id not in overrides:
        return base
    provider = effective_slot_provider(profile, artist_id)
    caps = resolve_model_capabilities(
        provider.model_id,
        api_type=provider.api_type,
        base_url=provider.base_url,
        builtin_path=builtin_path,
        supported_levels_override=provider.supported_levels_override,
    )
    eff_raw, mapped, note = pick_reasoning_level(
        caps.supported_levels,
        base.effort.configured,
        custom_mapping=_merged_effort_mapping(profile, provider),
        strategy=getattr(profile, "effort_mapping_strategy", "quality_first"),
    )
    effort = EffortResolution(
        target=f"U4:{artist_id}",
        recommended=base.effort.recommended,
        configured=base.effort.configured,
        effective=_normalize_effort_literal(eff_raw),
        supported_levels=list(caps.supported_levels),
        mapped=mapped,
        note=note,
    )
    physical_window, hard_threshold = resolve_context_limits(profile.context_window_preset, provider, caps)
    effective_window = (
        compute_stock_virtual_window(
            profile.context_window_preset,
            physical_window,
            max_output_tokens=caps.output_limit(provider),
        )
        if engine_mode == "stock_fallback"
        else physical_window
    )
    mode = profile.compact.mode if engine_mode == "custom" else "native"
    compact_runtime = CompactRuntimeConfig(
        enabled=profile.compact.enabled and hard_threshold > 0,
        mode=mode if hard_threshold else "off",
        hard_threshold_tokens=hard_threshold or None,
        live_cut_min_tokens=_live_cut_start(profile, provider, physical_window, hard_threshold),
        keep_rounds=profile.compact.keep_rounds,
        pointer_tokens=profile.compact.pointer_tokens,
        shadow_dir=base.compact.shadow_dir,
        pin_anchors_file=base.compact.pin_anchors_file,
    )
    return ResolvedUnitRoute(
        unit="U4",
        role=artist_id,
        engine_mode=engine_mode,
        provider=provider,
        effort=effort,
        capabilities=caps,
        physical_window=physical_window,
        effective_context_window=effective_window,
        hard_threshold=hard_threshold,
        compact=compact_runtime,
    )


def resolve_discussion_route(
    profile: ModelProfile,
    *,
    unit: UnitId = "U1",
    model_override: str = "",
    effort_override: str = "",
    engine_mode: EngineMode = "custom",
    shadow_dir: str = "",
    pin_anchors_file: str = "",
    builtin_path: Path | None = None,
) -> ResolvedUnitRoute:
    """Resolve provider, effort, and compaction settings for the front-desk discussion sub-agent."""
    provider = effective_slot_provider(profile, "chat")
    chosen_model = str(model_override or "").strip()
    if chosen_model:
        provider.model_id = chosen_model

    caps = resolve_model_capabilities(
        provider.model_id,
        api_type=provider.api_type,
        base_url=provider.base_url,
        builtin_path=builtin_path,
        supported_levels_override=provider.supported_levels_override,
    )
    wanted_effort = str(effort_override or profile.chat_subagent_effort or "medium").strip()
    eff_raw, mapped, note = pick_reasoning_level(
        caps.supported_levels,
        wanted_effort,
        custom_mapping=_merged_effort_mapping(profile, provider),
        strategy=getattr(profile, "effort_mapping_strategy", "quality_first"),
    )
    effort = EffortResolution(
        target="chat_subagent",
        recommended="medium",
        configured=_normalize_effort_literal(wanted_effort),
        effective=_normalize_effort_literal(eff_raw),
        supported_levels=list(caps.supported_levels),
        mapped=mapped,
        note=note,
    )

    physical_window, hard_threshold = resolve_context_limits(profile.context_window_preset, provider, caps)
    effective_window = (
        compute_stock_virtual_window(
            profile.context_window_preset,
            physical_window,
            max_output_tokens=caps.output_limit(provider),
        )
        if engine_mode == "stock_fallback"
        else physical_window
    )
    mode = profile.compact.mode if engine_mode == "custom" else "native"
    compact_runtime = CompactRuntimeConfig(
        enabled=profile.compact.enabled and hard_threshold > 0,
        mode=mode if hard_threshold else "off",
        hard_threshold_tokens=hard_threshold or None,
        live_cut_min_tokens=_live_cut_start(profile, provider, physical_window, hard_threshold),
        keep_rounds=profile.compact.keep_rounds,
        pointer_tokens=profile.compact.pointer_tokens,
        shadow_dir=shadow_dir,
        pin_anchors_file=pin_anchors_file,
    )
    return ResolvedUnitRoute(
        unit=unit,
        role="discussion",
        engine_mode=engine_mode,
        provider=provider,
        effort=effort,
        capabilities=caps,
        physical_window=physical_window,
        effective_context_window=effective_window,
        hard_threshold=hard_threshold,
        compact=compact_runtime,
    )


def apply_proxy_env(env: dict[str, str], proxy: ProxyConfig) -> dict[str, str]:
    """Apply outbound proxy settings onto a subprocess environment dictionary."""
    updated = dict(env)
    if proxy.mode == "direct":
        for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
            updated[key] = ""
        updated["NO_PROXY"] = "*"
        return updated
    if proxy.mode == "custom":
        if proxy.http_proxy:
            updated["HTTP_PROXY"] = proxy.http_proxy
            updated["http_proxy"] = proxy.http_proxy
        if proxy.https_proxy:
            updated["HTTPS_PROXY"] = proxy.https_proxy
            updated["https_proxy"] = proxy.https_proxy
        if proxy.no_proxy:
            updated["NO_PROXY"] = proxy.no_proxy
            updated["no_proxy"] = proxy.no_proxy
        return updated
    if proxy.no_proxy and not updated.get("NO_PROXY"):
        updated["NO_PROXY"] = proxy.no_proxy
    return updated


def load_model_profile(app_paths: AppPaths | None = None) -> ModelProfile:
    """Load config/model_profile.json (fail-closed if corrupt), falling back only when absent."""
    paths = app_paths or AppPaths.default()
    if paths.model_profile_file.is_file():
        return load_validated_json(paths.model_profile_file, ModelProfile, default_factory=ModelProfile)
    if paths.model_profile_example_file.is_file():
        return load_validated_json(paths.model_profile_example_file, ModelProfile, default_factory=ModelProfile)
    return ModelProfile()


def save_model_profile(profile: ModelProfile, app_paths: AppPaths | None = None) -> Path:
    """Persist ModelProfile atomically to config/model_profile.json."""
    paths = app_paths or AppPaths.default()
    return save_validated_json(paths.model_profile_file, profile, by_alias=True)


def has_workspace_model_profile(ws: Any) -> bool:
    """Return True when the given workspace has its own .workspace/model_profile.json override."""
    if ws is None:
        return False
    profile_path = getattr(ws, "model_profile_json", None)
    return isinstance(profile_path, Path) and profile_path.is_file()


def load_workspace_model_profile(ws: Any, app_paths: AppPaths | None = None) -> ModelProfile:
    """Load per-workspace .workspace/model_profile.json if present, else fall back to global default profile."""
    if ws is not None:
        profile_path = getattr(ws, "model_profile_json", None)
        if isinstance(profile_path, Path) and profile_path.is_file():
            return load_validated_json(profile_path, ModelProfile, default_factory=ModelProfile)
    return load_model_profile(app_paths)


def save_workspace_model_profile(ws: Any, profile: ModelProfile) -> Path:
    """Persist a per-workspace ModelProfile atomically to .workspace/model_profile.json."""
    profile_path: Path = ws.model_profile_json
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    return save_validated_json(profile_path, profile, by_alias=True)
