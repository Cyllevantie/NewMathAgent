"""Unit tests for model capability lookup, effort mapping, and compaction route calculations."""

from __future__ import annotations

from pathlib import Path

import pytest

from test_zcode_runtime_smoke import _MockAnthropicServer, _anthropic_sse_text, _anthropic_sse_tool_use

from core.contracts.schemas import ContextWindowPreset, ModelProfile, ProviderConfig
from core.runner.profile_router import (
    EngineMode,
    pick_reasoning_level,
    resolve_effort_table,
    resolve_unit_route,
    supported_reasoning_levels,
)
from core.runner.zcode_runner import ZCodeRunner


def test_deepseek_v41_flash_effort_mapping_transparently_reports_missing_medium() -> None:
    """Verify DeepSeek-V4.1-Flash reports no medium level and maps medium -> high with note."""
    levels = supported_reasoning_levels("deepseek-v4.1-flash", api_type="anthropic-messages")
    assert levels == ["disabled", "low", "high", "max"]
    assert "medium" not in levels

    profile = ModelProfile(
        provider=ProviderConfig(
            id="relay",
            api_type="anthropic-messages",
            base_url="https://relay.example.com",
            model_id="deepseek-v4.1-flash",
        ),
    )
    table = resolve_effort_table(profile)
    assert table["U2"].configured == "max"
    assert table["U2"].effective == "max"
    assert table["U2"].mapped is False

    assert table["U4"].configured == "medium"
    assert table["U4"].effective == "high"
    assert table["U4"].mapped is True
    assert "medium" in table["U4"].note

    assert table["U5"].configured == "medium"
    assert table["U5"].effective == "high"
    assert table["U5"].mapped is True
    assert table["U5"].supported_levels == ["disabled", "low", "high", "max"]


def test_claude_5_supports_recommended_levels_and_warns_u5_max() -> None:
    """Verify 5-level models accept all recommended unit levels and warn if U5 is set to max."""
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://relay.example.com",
            model_id="claude-sonnet-5",
        ),
        effort_by_unit={"U1": "high", "U2": "max", "U3": "high", "U4": "medium", "U5": "max"},
    )
    table = resolve_effort_table(profile)
    assert table["U1"].effective == "high" and not table["U1"].mapped
    assert table["U2"].effective == "max" and not table["U2"].mapped
    assert table["U4"].effective == "medium" and not table["U4"].mapped
    assert table["U5"].effective == "max" and not table["U5"].mapped
    assert "medium" in table["U5"].note


def test_unknown_model_falls_back_to_disabled_enabled_without_silently_disabling() -> None:
    """Verify custom unknown models fall back to [disabled, enabled] and keep reasoning enabled."""
    levels = supported_reasoning_levels("my-custom-private-model-v1")
    assert levels == ["disabled", "enabled"]
    eff, mapped, note = pick_reasoning_level(levels, "medium")
    assert eff == "enabled"
    assert mapped is True
    assert note
    eff_off, mapped_off, _ = pick_reasoning_level(levels, "disabled")
    assert eff_off == "disabled"
    assert mapped_off is False


def test_unit_model_overrides_and_dual_engine_compaction_thresholds() -> None:
    """Verify per-unit provider overrides and fixed 450K/550K vs stock virtual-window routing."""
    profile = ModelProfile(
        provider=ProviderConfig(
            id="default",
            api_type="anthropic-messages",
            base_url="https://relay.example.com",
            model_id="deepseek-v4.1-flash",
            max_output_tokens=32_000,
        ),
        context_window_preset="1m",
        unit_model_overrides={
            "U2": ProviderConfig(
                id="u2-strong",
                api_type="anthropic-messages",
                base_url="https://strong.example.com",
                model_id="claude-opus-5",
                max_output_tokens=64_000,
            )
        },
    )

    u2_custom = resolve_unit_route(profile, "U2", engine_mode="custom")
    assert u2_custom.provider.model_id == "claude-opus-5"
    assert u2_custom.physical_window == 1_000_000
    assert u2_custom.effective_context_window == 1_000_000
    assert u2_custom.hard_threshold == 550_000
    assert u2_custom.compact.mode == "live_plus_hard"

    u2_stock = resolve_unit_route(profile, "U2", engine_mode="stock_fallback")
    assert u2_stock.effective_context_window == 611_957
    assert u2_stock.compact.mode == "native"

    u5_stock = resolve_unit_route(profile, "U5", engine_mode="stock_fallback")
    assert u5_stock.provider.model_id == "deepseek-v4.1-flash"
    assert u5_stock.effective_context_window == 595_000

    profile_500k = profile.model_copy(update={"context_window_preset": "500k"})
    u2_500k = resolve_unit_route(profile_500k, "U2", engine_mode="custom")
    # 500K - 64K*0.08_reserve(=40K) - 13K = 447K safe clamp
    assert u2_500k.hard_threshold == 447_000
    u5_500k = resolve_unit_route(profile_500k, "U5", engine_mode="custom")
    assert u5_500k.hard_threshold == 450_000


@pytest.mark.parametrize("preset", ["500k", "1m", "model_default"])
@pytest.mark.parametrize("mode", ["custom", "stock_fallback"])
def test_unit_window_and_compaction_respect_model_budget(preset: ContextWindowPreset, mode: EngineMode) -> None:
    """Limit one unit to its model window without changing the primary route."""
    profile = ModelProfile(
        provider=ProviderConfig(model_id="primary"),
        context_window_preset=preset,
        unit_model_overrides={"U4": ProviderConfig(model_id="glm-4.5")},
    )
    route = resolve_unit_route(profile, "U4", engine_mode=mode)
    assert route.physical_window == route.effective_context_window == 131_072
    assert route.compact.hard_threshold_tokens == route.hard_threshold == 97_072
    assert route.compact.live_cut_min_tokens == 24_000
    assert resolve_unit_route(profile, "U1").physical_window > 131_072


def test_missing_catalog_does_not_limit_explicit_preset(tmp_path: Path) -> None:
    """An unresolved model can still use the selected endpoint window."""
    profile = ModelProfile(provider=ProviderConfig(model_id="private"), context_window_preset="1m")
    route = resolve_unit_route(profile, "U2", builtin_path=tmp_path / "missing.json")
    assert route.physical_window == 1_000_000
    assert route.hard_threshold == 550_000


def test_small_model_uses_the_remaining_input_budget() -> None:
    """A threshold must fit after the output reserve and context buffer."""
    profile = ModelProfile(provider=ProviderConfig(model_id="glm-4.1v-thinking-flash"))
    route = resolve_unit_route(profile, "U2")
    assert route.physical_window == 65_536
    assert route.compact.hard_threshold_tokens == route.hard_threshold == 31_536


def test_insufficient_model_budget_disables_compaction_for_that_route() -> None:
    """A model without room for automatic compaction can still receive requests."""
    profile = ModelProfile(provider=ProviderConfig(model_id="moonshot-v1-32k"))
    route = resolve_unit_route(profile, "U2")
    assert route.physical_window == route.effective_context_window == 32_768
    assert route.hard_threshold == 0
    assert not route.compact.enabled and route.compact.mode == "off"
    assert profile.compact.enabled


def test_output_budget_matches_request_and_compaction_event(tmp_path: Path) -> None:
    """Check the same output budget is used in normal requests and hard compaction."""
    work = tmp_path / "work"
    work.mkdir()
    sample = work / "sample.txt"
    sample.write_text("value=42", encoding="utf-8")

    def respond(step: int, _body: dict) -> bytes:
        if step < 2:
            return _anthropic_sse_tool_use(
                f"toolu_{step}", "Read", {"file_path": str(sample)},
                input_tokens=460_000 if step else 700, msg_id=f"msg_{step}",
            )
        text = "<summary>Read the sample.</summary>" if step == 2 else "done"
        return _anthropic_sse_text(text, msg_id=f"msg_{step}")

    with _MockAnthropicServer(respond) as server:
        profile = ModelProfile(
            provider=ProviderConfig(model_id="glm-5.3", base_url=server.base_url, max_output_tokens=32_000),
            context_window_preset="1m",
        )
        profile.proxy.mode = "direct"
        route = resolve_unit_route(profile, "U2")
        result = ZCodeRunner(env={}).run_turn(
            prompt="Read sample twice.", work_dir=work, route=route, proxy=profile.proxy,
            api_key="local", timeout_s=30,
        )
    assert result.exit_code == 0
    assert server.requests[0]["max_tokens"] == 32_000
    assert route.physical_window == 500_000
    assert route.hard_threshold == 450_000
    assert [e.compact_payload["threshold"] for e in result.events if e.compact_kind == "hard"] == [450_000]
