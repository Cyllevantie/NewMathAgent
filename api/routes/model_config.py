"""Model discovery, connection verification, and provider profile endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from api.deps import app_paths as _app_paths, corrupt_http_error, require_workspace
from api.local_access import validate_provider_url
from api.services.env_store import mask_secret, read_secret_with_origin
from api.services.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    CredentialScopeError,
    profile_provider_scope,
    read_route_credentials_status,
    validate_profile_routes,
)
from api.services.model_cards_service import (
    hydrate_slot_card_capabilities,
    resolve_slot_cards_for_profile_save,
)
from api.services.model_discovery import discover_models
from api.services.model_probe_service import (
    InvalidProviderUrlError,
    ProbeConflictError,
    resolve_profile_probe_credential,
    run_connectivity_probe,
)
from api.services.profile_transaction import (
    delete_workspace_profile_transaction,
    save_profile_transaction,
    save_workspace_profile_transaction,
)
from core.contracts.app_paths import AppPaths
from core.contracts.state_io import CorruptStateFileError
from core.contracts.schemas import (
    RECOMMENDED_EFFORT_BY_ROLE,
    RECOMMENDED_EFFORT_BY_UNIT,
    CardApiType,
    EffortResolution,
    ModelProfile,
    ProxyConfig,
)
from core.runner.profile_router import (
    EngineMode,
    has_workspace_model_profile,
    load_model_profile,
    load_workspace_model_profile,
    pick_reasoning_level,
    resolve_context_limits,
    resolve_effort_table,
    resolve_model_capabilities,
)
from core.runner.provider_credentials import effective_slot_provider, resolve_slot_card_credential
from core.runner.zcode_runner import detect_zcode_runtime
from lib.utils.env_file import read_env_pair

router = APIRouter(tags=["model_config"])


class DiscoverModelsRequest(BaseModel):
    """Request body for endpoint probes without persisting a supplied API Key."""

    model_config = ConfigDict(populate_by_name=True)

    provider_base_url: str = Field(alias="baseUrl")
    api_type: CardApiType = Field(default="anthropic-messages", alias="apiType")
    api_key: str = Field(default="", alias="apiKey")
    proxy: ProxyConfig | None = None
    model_id: str = Field(default="", alias="modelId")
    route_slot: str = Field(default="", alias="routeSlot")
    card_id: str = Field(default="", alias="cardId")
    project_id: str = Field(default="", alias="projectId")


def _engine_info(paths: AppPaths) -> tuple[EngineMode, str]:
    try:
        resolved = detect_zcode_runtime(paths)
        return resolved.engine_mode, resolved.source
    except FileNotFoundError:
        return "stock_fallback", "unavailable"


def _build_profile_response(profile: ModelProfile, paths: AppPaths, *, ws: Any = None) -> dict[str, Any]:
    provider = profile.provider
    caps = resolve_model_capabilities(
        provider.model_id,
        api_type=provider.api_type,
        base_url=provider.base_url,
        builtin_path=paths.builtin_provider_config,
        supported_levels_override=provider.supported_levels_override,
    )
    efforts = resolve_effort_table(profile, builtin_path=paths.builtin_provider_config)
    chat_provider = effective_slot_provider(profile, "chat")
    chat_caps = resolve_model_capabilities(
        chat_provider.model_id,
        api_type=chat_provider.api_type,
        base_url=chat_provider.base_url,
        builtin_path=paths.builtin_provider_config,
        supported_levels_override=chat_provider.supported_levels_override,
    )
    chat_wanted = str(profile.chat_subagent_effort or "medium").strip()
    chat_mapping = {**(getattr(profile, "effort_mapping", None) or {}), **(chat_provider.effort_mapping or {})}
    chat_eff_raw, chat_mapped, chat_note = pick_reasoning_level(
        chat_caps.supported_levels,
        chat_wanted,
        custom_mapping=chat_mapping,
        strategy=getattr(profile, "effort_mapping_strategy", "quality_first"),
    )
    valid_literal = {"disabled", "enabled", "low", "medium", "high", "xhigh", "max"}
    chat_effort = EffortResolution(
        target="chat",
        recommended="medium",
        configured=chat_wanted if chat_wanted in valid_literal else "medium",  # type: ignore[arg-type]
        effective=chat_eff_raw if chat_eff_raw in valid_literal else "medium",  # type: ignore[arg-type]
        supported_levels=list(chat_caps.supported_levels),
        mapped=chat_mapped,
        note=chat_note,
    )
    physical_window, hard_threshold = resolve_context_limits(profile.context_window_preset, provider, caps)
    ws_env = getattr(ws, "env_file", None) if ws is not None else None
    saved_key = ""
    key_bound = False
    try:
        validate_provider_url(profile.provider.base_url)
        validate_profile_routes(profile)
        expected_scope = profile_provider_scope(profile)
        if ws_env is not None and ws_env.is_file():
            wk, ws_sc = read_env_pair(API_KEY_NAME, API_SCOPE_NAME, ws_env, fallback_environ=False)
            if wk and ws_sc == expected_scope:
                saved_key, key_bound = wk, True
        if not key_bound:
            ck = resolve_slot_card_credential(paths, profile, "primary", profile.provider.api_type, profile.provider.base_url)
            if ck:
                saved_key, key_bound = ck, True
        if not key_bound:
            gk, saved_scope = read_secret_with_origin(API_KEY_NAME, API_SCOPE_NAME, paths)
            saved_key = gk
            key_bound = bool(gk and saved_scope == expected_scope)
    except ValueError:
        saved_key, _ = read_secret_with_origin(API_KEY_NAME, API_SCOPE_NAME, paths)
        key_bound = False
    engine_mode, engine_source = _engine_info(paths)
    return {
        "profile": profile.model_dump(by_alias=True, mode="json"),
        "engine_mode": engine_mode,
        "engine_source": engine_source,
        "has_api_key": bool(saved_key),
        "api_key_masked": mask_secret(saved_key) if key_bound else "",
        "api_key_bound": key_bound,
        "route_credentials": read_route_credentials_status(paths, profile, ws=ws),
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


def _probe_profile(body: DiscoverModelsRequest, request: Request) -> tuple[ModelProfile, Path | None]:
    paths = _app_paths(request)
    if body.project_id:
        _, ws, _ = require_workspace(request, body.project_id)
        if has_workspace_model_profile(ws):
            try:
                return load_workspace_model_profile(ws, paths), ws.env_file
            except CorruptStateFileError as exc:
                raise corrupt_http_error(exc) from exc
    return _load_profile_or_500(paths), None


def _request_key(
    body: DiscoverModelsRequest, profile: ModelProfile, paths: AppPaths, ws_env: Path | None = None,
) -> str:
    try:
        return resolve_profile_probe_credential(
            paths,
            profile,
            api_type=body.api_type,
            base_url=body.provider_base_url,
            api_key=body.api_key,
            route_slot=body.route_slot,
            card_id=body.card_id,
            ws_env=ws_env,
        )
    except InvalidProviderUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except CorruptStateFileError as exc:
        raise corrupt_http_error(exc) from exc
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
    profile, ws_env = _probe_profile(body, request)
    key = _request_key(body, profile, paths, ws_env)
    proxy = body.proxy or profile.proxy
    try:
        return discover_models(
            base_url=body.provider_base_url, api_type=body.api_type, api_key=key, proxy=proxy,
        ).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/model_config/test")
def post_test_model_connection(body: DiscoverModelsRequest, request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    if not body.model_id.strip():
        raise HTTPException(status_code=400, detail="请填写模型 ID 后再测试。")
    saved_profile, ws_env = _probe_profile(body, request)
    key = _request_key(body, saved_profile, paths, ws_env)
    coordinator = getattr(request.app.state, "run_coordinator", None)
    try:
        return run_connectivity_probe(
            paths=paths,
            base_profile=saved_profile,
            base_url=body.provider_base_url,
            api_type=body.api_type,
            model_id=body.model_id,
            api_key=key,
            proxy=body.proxy or saved_profile.proxy,
            coordinator=coordinator,
            temp_prefix="nma_check_",
            log_context="Model connection test",
            include_detail=False,
            include_error_code=True,
        )
    except ProbeConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/api/model_profile")
def get_model_profile(request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    return _build_profile_response(_load_profile_or_500(paths), paths)


@router.post("/api/model_profile/preview")
def preview_model_profile(profile: ModelProfile, request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    enriched = hydrate_slot_card_capabilities(paths, profile)
    return _build_profile_response(enriched, paths)


def _parse_profile_save_payload(
    payload: dict[str, Any],
) -> tuple[ModelProfile, str, dict[str, str], dict[str, str]]:
    raw = dict(payload)
    api_key = raw.pop("apiKey", raw.pop("api_key", None))
    raw_route_keys = raw.pop("routeApiKeys", raw.pop("route_api_keys", None))
    extra_secrets: dict[str, str] = {}
    for req_k, env_k in (
        ("visionApiKey", "VISION_API_KEY"),
        ("visionSecondaryApiKey", "VISION_SECONDARY_API_KEY"),
    ):
        val = raw.pop(req_k, None)
        if isinstance(val, str) and val.strip():
            extra_secrets[env_k] = val.strip()
    raw.pop("imageGenApiKey", None)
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
    return profile, supplied, route_api_keys, extra_secrets


@router.post("/api/model_profile")
def post_model_profile(payload: dict[str, Any], request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    profile, supplied, route_api_keys, extra_secrets = _parse_profile_save_payload(payload)
    try:
        supplied, route_api_keys, extra_secrets = resolve_slot_cards_for_profile_save(
            paths,
            profile,
            supplied_primary_key=supplied,
            route_api_keys=route_api_keys,
            extra_secrets=extra_secrets,
        )
        save_profile_transaction(
            paths,
            profile,
            supplied,
            route_api_keys=route_api_keys,
            extra_secrets=extra_secrets,
        )
    except (CredentialScopeError, ValueError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Profile and credential settings were rolled back after a write failure.") from exc
    return _build_profile_response(profile, paths)


@router.post("/api/model_profile/validate")
def post_validate_model_profile(payload: dict[str, Any], request: Request) -> dict[str, Any]:
    """Dry-run validate a session-specific model profile and its credential bindings without persisting."""
    paths = _app_paths(request)
    profile, supplied, route_api_keys, extra_secrets = _parse_profile_save_payload(payload)
    enriched = hydrate_slot_card_capabilities(paths, profile)
    try:
        save_workspace_profile_transaction(
            paths,
            None,
            enriched,
            supplied,
            route_api_keys=route_api_keys,
            extra_secrets=extra_secrets,
            dry_run=True,
        )
    except (CredentialScopeError, ValueError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"ok": True}


@router.get("/api/workspaces/{project_id}/model_profile")
def get_workspace_model_profile(project_id: str, request: Request) -> dict[str, Any]:
    """Return a workspace's effective model profile (per-workspace override if present, else global default)."""
    _, ws, _ = require_workspace(request, project_id)
    paths = _app_paths(request)
    try:
        profile = load_workspace_model_profile(ws, paths)
    except CorruptStateFileError as exc:
        raise corrupt_http_error(exc) from exc
    return {
        **_build_profile_response(profile, paths, ws=ws),
        "has_override": has_workspace_model_profile(ws),
        "project_id": project_id,
    }


@router.post("/api/workspaces/{project_id}/model_profile")
def post_workspace_model_profile(project_id: str, payload: dict[str, Any], request: Request) -> dict[str, Any]:
    """Persist a per-workspace model profile override without mutating global default settings."""
    _, ws, _ = require_workspace(request, project_id)
    paths = _app_paths(request)
    profile, supplied, route_api_keys, extra_secrets = _parse_profile_save_payload(payload)
    enriched = hydrate_slot_card_capabilities(paths, profile)
    try:
        save_workspace_profile_transaction(
            paths,
            ws,
            enriched,
            supplied,
            route_api_keys=route_api_keys,
            extra_secrets=extra_secrets,
        )
    except (CredentialScopeError, ValueError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Workspace model profile could not be saved.") from exc
    return {
        **_build_profile_response(enriched, paths, ws=ws),
        "has_override": True,
        "project_id": project_id,
    }


@router.delete("/api/workspaces/{project_id}/model_profile")
def delete_workspace_model_profile(project_id: str, request: Request) -> dict[str, Any]:
    """Remove a workspace's custom model profile override so it reverts to global default settings."""
    _, ws, _ = require_workspace(request, project_id)
    paths = _app_paths(request)
    delete_workspace_profile_transaction(ws)
    profile = _load_profile_or_500(paths)
    return {
        **_build_profile_response(profile, paths),
        "has_override": False,
        "project_id": project_id,
    }
