"""Shared backend credential resolution and connectivity probe service for model configs and cards."""

from __future__ import annotations

import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from api.local_access import validate_provider_url
from api.services.model_cards_service import read_card_credential_for_request
from api.services.provider_credentials import (
    CredentialScopeError,
    credential_scope,
    resolve_request_credential,
)
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import CardApiType, ModelProfile, ProxyConfig
from core.runner.profile_router import resolve_unit_route
from core.runner.provider_credentials import (
    read_scoped_vision_credential,
    resolve_route_credential,
    resolve_slot_card_credential,
)

logger = logging.getLogger(__name__)

CONNECTIVITY_PROBE_SCOPE = (
    "1-token connectivity probe (does not verify long-context or remaining quota)"
)


class InvalidProviderUrlError(ValueError):
    """Raised when a probe target URL fails local-access / scheme validation (HTTP 400)."""


class ProbeConflictError(RuntimeError):
    """Raised when the run coordinator refuses to start a probe operation (HTTP 409)."""


def _safe_scope(api_type: str, base_url: str) -> str:
    if not api_type or not base_url.strip():
        return ""
    try:
        return credential_scope(api_type, base_url)
    except ValueError:
        return ""


def _read_vision_three_tier(
    paths: AppPaths,
    profile: ModelProfile,
    *,
    card_slot: str,
    api_type: str,
    base_url: str,
    ws_env: Path | None,
) -> str:
    """Resolve a vision slot key matching core/figures/vision_client.py order with endpoint scope binding:
    1) workspace .env  2) bound slot card  3) global .env.
    """
    has_ws_override = ws_env is not None
    if ws_env is not None and ws_env.is_file():
        ws_stored = read_scoped_vision_credential(
            paths,
            api_type,
            base_url,
            slot=card_slot,
            env_file=ws_env,
            fallback_environ=False,
            allow_legacy_unscoped=True,
        )
        if ws_stored:
            return ws_stored
    card_key = resolve_slot_card_credential(paths, profile, card_slot, api_type, base_url)
    if card_key:
        return card_key
    global_stored = read_scoped_vision_credential(
        paths,
        api_type,
        base_url,
        slot=card_slot,
        env_file=paths.env_file,
        fallback_environ=False,
        allow_legacy_unscoped=not has_ws_override,
    )
    if global_stored:
        return global_stored
    return ""


def resolve_card_probe_credential(
    paths: AppPaths,
    *,
    card_id: str,
    api_type: CardApiType,
    base_url: str,
    api_key: str,
) -> str:
    """Validate URL and resolve an explicit or saved card API key for card discovery/test probes."""
    try:
        validate_provider_url(base_url)
    except ValueError as exc:
        raise InvalidProviderUrlError(str(exc)) from exc
    if api_key.strip():
        return api_key.strip()
    if card_id.strip():
        return read_card_credential_for_request(paths, card_id.strip(), api_type, base_url, "")
    raise CredentialScopeError("请先填写该接口的 API Key。")


def resolve_profile_probe_credential(
    paths: AppPaths,
    profile: ModelProfile,
    *,
    api_type: CardApiType,
    base_url: str,
    api_key: str = "",
    route_slot: str = "",
    card_id: str = "",
    ws_env: Path | None = None,
) -> str:
    """Validate URL and resolve probe credentials for global/workspace profile routes and vision slots."""
    try:
        validate_provider_url(base_url)
    except ValueError as exc:
        raise InvalidProviderUrlError(str(exc)) from exc

    if not api_key.strip() and card_id.strip():
        return read_card_credential_for_request(paths, card_id.strip(), api_type, base_url, "")

    slot_raw = str(route_slot or "").strip()
    if slot_raw in ("vision", "visionSecondary"):
        if api_key.strip():
            return api_key.strip()
        req_scope = credential_scope(api_type, base_url)
        use_primary = bool(getattr(profile.vision, "use_primary_provider", True))
        primary_scope = _safe_scope(profile.provider.api_type, profile.provider.base_url)
        vis_type = (
            profile.provider.api_type
            if use_primary
            else (profile.vision.api_type or profile.provider.api_type)
        )
        vis_url = (
            profile.provider.base_url
            if use_primary
            else (profile.vision.base_url or profile.provider.base_url)
        )

        if slot_raw == "vision":
            if use_primary:
                # Primary-provider mode MUST resolve via primary route FIRST (workspace primary ->
                # primary card -> global primary) so a stale VISION_API_KEY never hijacks the probe.
                if primary_scope and primary_scope == req_scope:
                    try:
                        prim_key = resolve_route_credential(
                            paths,
                            profile,
                            api_type,
                            base_url,
                            route_slot="primary",
                            ws_env_file=ws_env,
                        )
                        if prim_key:
                            return prim_key
                    except (CredentialScopeError, ValueError):
                        pass
                    fallback_vis = _read_vision_three_tier(
                        paths,
                        profile,
                        card_slot="vision",
                        api_type=api_type,
                        base_url=base_url,
                        ws_env=ws_env,
                    )
                    if fallback_vis:
                        return fallback_vis
                slot_raw = "primary"
            else:
                saved_scope = _safe_scope(vis_type, vis_url)
                if saved_scope and saved_scope == req_scope:
                    key = _read_vision_three_tier(
                        paths,
                        profile,
                        card_slot="vision",
                        api_type=api_type,
                        base_url=base_url,
                        ws_env=ws_env,
                    )
                    if key:
                        return key
                slot_raw = "primary"
        else:
            saved_type = profile.vision.secondary_api_type or "openai-chat-completions"
            saved_url = profile.vision.secondary_base_url or ""
            saved_scope = _safe_scope(saved_type, saved_url)
            if saved_scope and saved_scope == req_scope:
                key = _read_vision_three_tier(
                    paths,
                    profile,
                    card_slot="visionSecondary",
                    api_type=api_type,
                    base_url=base_url,
                    ws_env=ws_env,
                )
                if key:
                    return key

            # Secondary vision may also share endpoint with primary provider or primary vision.
            if use_primary and primary_scope and primary_scope == req_scope:
                try:
                    prim_key = resolve_route_credential(
                        paths,
                        profile,
                        api_type,
                        base_url,
                        route_slot="primary",
                        ws_env_file=ws_env,
                    )
                    if prim_key:
                        return prim_key
                except (CredentialScopeError, ValueError):
                    pass
            vis_scope = _safe_scope(vis_type, vis_url)
            if vis_scope and vis_scope == req_scope:
                key = _read_vision_three_tier(
                    paths,
                    profile,
                    card_slot="vision",
                    api_type=api_type,
                    base_url=base_url,
                    ws_env=ws_env,
                )
                if key:
                    return key
            try:
                return resolve_route_credential(
                    paths,
                    profile,
                    api_type,
                    base_url,
                    route_slot="primary",
                    ws_env_file=ws_env,
                )
            except (CredentialScopeError, ValueError):
                raise CredentialScopeError("请先填写该接口的 API Key。")

    if ws_env is not None and not api_key.strip():
        return resolve_route_credential(
            paths,
            profile,
            api_type,
            base_url,
            route_slot=slot_raw or "primary",
            ws_env_file=ws_env,
        )
    key, _ = resolve_request_credential(
        paths,
        profile,
        api_type,
        base_url,
        api_key,
        route_slot=slot_raw,
    )
    return key


def run_connectivity_probe(
    *,
    paths: AppPaths,
    base_profile: ModelProfile,
    base_url: str,
    api_type: CardApiType,
    model_id: str,
    api_key: str,
    proxy: ProxyConfig | None = None,
    coordinator: Any | None = None,
    temp_prefix: str = "nma_check_",
    log_context: str = "Model connection test",
    include_detail: bool = False,
    include_error_code: bool = True,
) -> dict[str, Any]:
    """Execute a 1-token text-only ZCode connectivity probe with coordinator lifecycle cleanup."""
    from core.runner.zcode_runner import TEXT_ONLY_DISALLOWED_TOOLS, ZCodeRunner

    probe_profile = base_profile.model_copy(deep=True)
    probe_profile.provider.base_url = base_url.strip()
    probe_profile.provider.api_type = api_type  # type: ignore[assignment]
    probe_profile.provider.model_id = model_id.strip()
    probe_profile.unit_model_overrides.clear()
    probe_profile.effort_by_unit["U1"] = "low"

    op = None
    if coordinator is not None:
        try:
            op = coordinator.begin_operation("__global__", "model_test", exclusive=False, emit_sse=False)
        except RuntimeError as exc:
            raise ProbeConflictError(str(exc)) from exc

    ok = False
    cancelled = False
    try:
        try:
            runner = ZCodeRunner(app_paths=paths)
            route = resolve_unit_route(
                probe_profile,
                "U1",
                engine_mode=runner.engine_mode,
                builtin_path=paths.builtin_provider_config,
            )
            with TemporaryDirectory(prefix=temp_prefix) as temp_dir:
                turn = runner.run_turn(
                    prompt="Return only the word OK. No tools.",
                    work_dir=Path(temp_dir) / "work",
                    home_dir=Path(temp_dir) / "session",
                    api_key=api_key,
                    route=route,
                    timeout_s=45,
                    proxy=proxy or probe_profile.proxy,
                    disallowed_tools=TEXT_ONLY_DISALLOWED_TOOLS,
                    cancel_event=op.cancel_event if op is not None else None,
                    on_process_start=op.register_pid if op is not None else None,
                    on_process_exit=op.unregister_pid if op is not None else None,
                )
        except (OSError, RuntimeError, ValueError):
            logger.exception("%s failed for model=%s", log_context, model_id)
            err_payload: dict[str, Any] = {
                "ok": False,
                "error": "无法启动模型测试，请检查运行环境与连接设置。",
            }
            if include_error_code:
                err_payload["error_code"] = "model_test_start_failed"
            return err_payload

        ok = not turn.failed and turn.exit_code == 0 and bool(turn.response_text.strip())
        cancelled = bool(getattr(turn, "cancelled", False))
        if include_detail:
            raw_detail = str(getattr(turn, "error_message", "") or getattr(turn, "stderr_tail", "") or "").strip()
            detail_line = " ".join(raw_detail.splitlines())[-260:] if raw_detail else ""
            err_text = (
                "所选模型未返回有效回复。"
                + (f" 上游/运行信息：{detail_line}" if detail_line else " 请检查模型名、协议、权限、配额或网络。")
            )
            return {
                "ok": ok,
                "model_id": probe_profile.provider.model_id,
                "error": "" if ok else err_text,
                "detail": detail_line if not ok else "",
                "scope": CONNECTIVITY_PROBE_SCOPE,
            }
        return {
            "ok": ok,
            "model_id": probe_profile.provider.model_id,
            "error": "" if ok else "所选模型未返回有效回复，请检查模型名、协议、权限或网络。",
        }
    finally:
        if coordinator is not None and op is not None:
            coordinator.end_operation(op, ok=ok, cancelled=cancelled, emit_sse=False)
