"""Model discovery, connection verification, and provider profile endpoints."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from api.deps import app_paths as _app_paths, corrupt_http_error
from api.local_access import validate_provider_url
from api.services.env_store import mask_secret, read_secret_with_origin
from api.services.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    CredentialScopeError,
    profile_provider_scope,
    read_profile_credential,
    read_route_credentials_status,
    resolve_request_credential,
    validate_profile_routes,
)
from api.services.model_discovery import discover_models
from api.services.profile_transaction import save_profile_transaction
from core.contracts.app_paths import AppPaths
from core.contracts.state_io import CorruptStateFileError
from core.contracts.schemas import (
    RECOMMENDED_EFFORT_BY_ROLE,
    RECOMMENDED_EFFORT_BY_UNIT,
    ApiType,
    EffortResolution,
    ModelProfile,
    ProxyConfig,
)
from core.runner.profile_router import (
    EngineMode,
    load_model_profile,
    pick_reasoning_level,
    resolve_context_limits,
    resolve_effort_table,
    resolve_model_capabilities,
    resolve_unit_route,
)
from core.runner.zcode_runner import detect_zcode_runtime

logger = logging.getLogger(__name__)
router = APIRouter(tags=["model_config"])


class DiscoverModelsRequest(BaseModel):
    """Request body for endpoint probes without persisting a supplied API Key."""

    model_config = ConfigDict(populate_by_name=True)

    provider_base_url: str = Field(alias="baseUrl")
    api_type: ApiType = Field(default="anthropic-messages", alias="apiType")
    api_key: str = Field(default="", alias="apiKey")
    proxy: ProxyConfig | None = None
    model_id: str = Field(default="", alias="modelId")
    route_slot: str = Field(default="", alias="routeSlot")


def _engine_info(paths: AppPaths) -> tuple[EngineMode, str]:
    try:
        resolved = detect_zcode_runtime(paths)
        return resolved.engine_mode, resolved.source
    except FileNotFoundError:
        return "stock_fallback", "unavailable"


def _scoped_profile_key(profile: ModelProfile, paths: AppPaths, *, required: bool = True) -> str:
    try:
        return read_profile_credential(paths, profile, required=required)
    except CredentialScopeError as exc:
        if required:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return ""


def _build_profile_response(profile: ModelProfile, paths: AppPaths) -> dict[str, Any]:
    provider = profile.provider
    caps = resolve_model_capabilities(
        provider.model_id, api_type=provider.api_type, base_url=provider.base_url,
        builtin_path=paths.builtin_provider_config,
    )
    efforts = resolve_effort_table(profile, builtin_path=paths.builtin_provider_config)
    chat_wanted = str(profile.chat_subagent_effort or "medium").strip()
    chat_eff_raw, chat_mapped, chat_note = pick_reasoning_level(caps.supported_levels, chat_wanted)
    valid_literal = {"disabled", "enabled", "low", "medium", "high", "xhigh", "max"}
    chat_effort = EffortResolution(
        target="chat",
        recommended="medium",
        configured=chat_wanted if chat_wanted in valid_literal else "medium",  # type: ignore[arg-type]
        effective=chat_eff_raw if chat_eff_raw in valid_literal else "medium",  # type: ignore[arg-type]
        supported_levels=list(caps.supported_levels),
        mapped=chat_mapped,
        note=chat_note,
    )
    physical_window, hard_threshold = resolve_context_limits(profile.context_window_preset, provider, caps)
    saved_key, saved_scope = read_secret_with_origin(API_KEY_NAME, API_SCOPE_NAME, paths)
    try:
        validate_provider_url(profile.provider.base_url)
        validate_profile_routes(profile)
        key_bound = bool(saved_key and saved_scope == profile_provider_scope(profile))
    except ValueError:
        key_bound = False
    engine_mode, engine_source = _engine_info(paths)
    return {
        "profile": profile.model_dump(by_alias=True, mode="json"),
        "engine_mode": engine_mode,
        "engine_source": engine_source,
        "has_api_key": bool(saved_key),
        "api_key_masked": mask_secret(saved_key) if key_bound else "",
        "api_key_bound": key_bound,
        "route_credentials": read_route_credentials_status(paths, profile),
        "physical_window_tokens": physical_window,
        "hard_threshold_tokens": hard_threshold,
        "supported_levels": caps.supported_levels,
        "effort_resolutions": {
            **{key: value.model_dump(mode="json") for key, value in efforts.items()},
            "chat": chat_effort.model_dump(mode="json"),
        },
        "chat_effort_resolution": chat_effort.model_dump(mode="json"),
        "recommended_effort_by_unit": dict(RECOMMENDED_EFFORT_BY_UNIT),
        "recommended_effort_by_role": dict(RECOMMENDED_EFFORT_BY_ROLE),
    }


def _request_key(body: DiscoverModelsRequest, profile: ModelProfile, paths: AppPaths) -> str:
    try:
        validate_provider_url(body.provider_base_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        key, _ = resolve_request_credential(
            paths, profile, body.api_type, body.provider_base_url, body.api_key, route_slot=body.route_slot,
        )
        return key
    except (CredentialScopeError, ValueError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


def _load_profile_or_500(paths: AppPaths) -> ModelProfile:
    try:
        return load_model_profile(paths)
    except CorruptStateFileError as exc:
        raise corrupt_http_error(exc) from exc


@router.post("/api/model_config/models")
def post_discover_models(body: DiscoverModelsRequest, request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    profile = _load_profile_or_500(paths)
    key = _request_key(body, profile, paths)
    proxy = body.proxy or profile.proxy
    try:
        return discover_models(
            base_url=body.provider_base_url, api_type=body.api_type, api_key=key, proxy=proxy,
        ).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/model_config/test")
def post_test_model_connection(body: DiscoverModelsRequest, request: Request) -> dict[str, Any]:
    from core.runner.zcode_runner import TEXT_ONLY_DISALLOWED_TOOLS, ZCodeRunner

    paths = _app_paths(request)
    if not body.model_id.strip():
        raise HTTPException(status_code=400, detail="请填写模型 ID 后再测试。")
    profile = _load_profile_or_500(paths).model_copy(deep=True)
    key = _request_key(body, profile, paths)
    profile.provider.base_url = body.provider_base_url
    profile.provider.api_type = body.api_type
    profile.provider.model_id = body.model_id.strip()
    profile.unit_model_overrides.clear()
    profile.effort_by_unit["U1"] = "low"
    coordinator = getattr(request.app.state, "run_coordinator", None)
    op = (
        coordinator.begin_operation("__global__", "model_test", exclusive=False, emit_sse=False)
        if coordinator is not None
        else None
    )
    try:
        runner = ZCodeRunner(app_paths=paths)
        route = resolve_unit_route(profile, "U1", engine_mode=runner.engine_mode,
                                   builtin_path=paths.builtin_provider_config)
        with TemporaryDirectory(prefix="nma_check_") as temp_dir:
            turn = runner.run_turn(
                prompt="Return only the word OK. No tools.", work_dir=Path(temp_dir) / "work",
                home_dir=Path(temp_dir) / "session", api_key=key, route=route, timeout_s=45,
                proxy=body.proxy or profile.proxy, disallowed_tools=TEXT_ONLY_DISALLOWED_TOOLS,
                cancel_event=op.cancel_event if op is not None else None,
                on_process_start=op.register_pid if op is not None else None,
                on_process_exit=op.unregister_pid if op is not None else None,
            )
    except (OSError, RuntimeError, ValueError):
        if coordinator is not None and op is not None:
            coordinator.end_operation(op, ok=False, emit_sse=False)
        logger.exception("Model connection test failed for model=%s", body.model_id)
        return {
            "ok": False,
            "error_code": "model_test_start_failed",
            "error": "无法启动模型测试，请检查运行环境与连接设置。",
        }
    ok = not turn.failed and turn.exit_code == 0 and bool(turn.response_text.strip())
    if coordinator is not None and op is not None:
        coordinator.end_operation(op, ok=ok, cancelled=bool(getattr(turn, "cancelled", False)), emit_sse=False)
    return {
        "ok": ok, "model_id": profile.provider.model_id,
        "error": "" if ok else "所选模型未返回有效回复，请检查模型名、协议、权限或网络。",
    }


@router.get("/api/model_profile")
def get_model_profile(request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    return _build_profile_response(_load_profile_or_500(paths), paths)


@router.post("/api/model_profile/preview")
def preview_model_profile(profile: ModelProfile, request: Request) -> dict[str, Any]:
    return _build_profile_response(profile, _app_paths(request))


@router.post("/api/model_profile")
def post_model_profile(payload: dict[str, Any], request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    raw = dict(payload)
    api_key = raw.pop("apiKey", raw.pop("api_key", None))
    raw_route_keys = raw.pop("routeApiKeys", raw.pop("route_api_keys", None))
    route_api_keys: dict[str, str] = {}
    if isinstance(raw_route_keys, dict):
        for k, v in raw_route_keys.items():
            if isinstance(k, str) and isinstance(v, str) and v.strip():
                route_api_keys[k.strip()] = v.strip()
    profile_data = raw.get("profile") if isinstance(raw.get("profile"), dict) else raw
    try:
        profile = ModelProfile.model_validate(profile_data)
        validate_provider_url(profile.provider.base_url)
        profile_provider_scope(profile)
        validate_profile_routes(profile)
    except (ValidationError, CredentialScopeError, ValueError) as exc:
        raise HTTPException(status_code=422 if isinstance(exc, ValidationError) else 409, detail=str(exc)) from exc

    supplied = api_key.strip() if isinstance(api_key, str) else ""
    try:
        save_profile_transaction(paths, profile, supplied, route_api_keys=route_api_keys)
    except (CredentialScopeError, ValueError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Profile and credential settings were rolled back after a write failure.") from exc
    return _build_profile_response(profile, paths)
