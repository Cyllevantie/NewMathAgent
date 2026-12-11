"""Model discovery, connectivity check, and model_profile endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from api.services.env_store import mask_secret, read_secret, write_secret
from api.services.model_discovery import discover_models
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import (
    RECOMMENDED_EFFORT_BY_ROLE,
    RECOMMENDED_EFFORT_BY_UNIT,
    ApiType,
    ModelProfile,
    ProxyConfig,
    compute_hard_threshold,
)
from core.runner.profile_router import (
    EngineMode,
    load_model_profile,
    resolve_effort_table,
    resolve_model_capabilities,
    save_model_profile,
)
from core.runner.zcode_runner import detect_zcode_runtime

router = APIRouter(tags=["model_config"])


class DiscoverModelsRequest(BaseModel):
    """Request body for POST /api/model_config/models without persisting secrets."""

    model_config = ConfigDict(populate_by_name=True)

    provider_base_url: str = Field(alias="baseUrl")
    api_type: ApiType = Field(default="anthropic-messages", alias="apiType")
    api_key: str = Field(default="", alias="apiKey")
    proxy: ProxyConfig | None = None


class SaveModelProfileRequest(BaseModel):
    """Request body for POST /api/model_profile allowing optional .env apiKey upsert."""

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    api_key: str | None = Field(default=None, alias="apiKey")


def _app_paths(request: Request) -> AppPaths:
    return request.app.state.app_paths


def _engine_info(paths: AppPaths) -> tuple[EngineMode, str]:
    try:
        det = detect_zcode_runtime(paths)
        return det.engine_mode, det.source
    except FileNotFoundError:
        return "stock_fallback", "unavailable"


def _build_profile_response(profile: ModelProfile, paths: AppPaths) -> dict[str, Any]:
    engine_mode, engine_source = _engine_info(paths)
    primary = profile.provider
    caps = resolve_model_capabilities(
        primary.model_id,
        api_type=primary.api_type,
        base_url=primary.base_url,
        builtin_path=paths.builtin_provider_config,
    )
    effort_table = resolve_effort_table(profile, builtin_path=paths.builtin_provider_config)
    physical_window = (
        500_000
        if profile.context_window_preset == "500k"
        else 1_000_000
        if profile.context_window_preset == "1m"
        else caps.context_window
    )
    max_output = min(primary.max_output_tokens, caps.max_output_tokens)
    hard_threshold = compute_hard_threshold(
        profile.context_window_preset,
        physical_window,
        max_output_tokens=max_output,
    )
    stored_key = read_secret("ZCODE_API_KEY", paths)

    return {
        "profile": profile.model_dump(by_alias=True, mode="json"),
        "engine_mode": engine_mode,
        "engine_source": engine_source,
        "has_api_key": bool(stored_key),
        "api_key_masked": mask_secret(stored_key),
        "physical_window_tokens": physical_window,
        "hard_threshold_tokens": hard_threshold,
        "supported_levels": caps.supported_levels,
        "effort_resolutions": {k: v.model_dump(mode="json") for k, v in effort_table.items()},
        "recommended_effort_by_unit": dict(RECOMMENDED_EFFORT_BY_UNIT),
        "recommended_effort_by_role": dict(RECOMMENDED_EFFORT_BY_ROLE),
    }


@router.post("/api/model_config/models")
def post_discover_models(body: DiscoverModelsRequest, request: Request) -> dict[str, Any]:
    """Probe available models from an upstream endpoint across 5 API protocols without writing disk."""
    paths = _app_paths(request)
    effective_key = body.api_key.strip() or read_secret("ZCODE_API_KEY", paths)
    if not effective_key:
        raise HTTPException(status_code=400, detail="未提供 API Key 且本地未保存 ZCODE_API_KEY。")

    proxy = body.proxy
    if proxy is None:
        proxy = load_model_profile(paths).proxy

    try:
        result = discover_models(
            base_url=body.provider_base_url,
            api_type=body.api_type,
            api_key=effective_key,
            proxy=proxy,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result.to_dict()


@router.post("/api/model_config/test")
def post_test_model_connection(body: DiscoverModelsRequest, request: Request) -> dict[str, Any]:
    """Verify upstream endpoint connectivity and auth without mutating persisted settings."""
    res = post_discover_models(body, request)
    return {
        "ok": bool(res.get("ok")),
        "endpoint": res.get("endpoint", ""),
        "auth_mode": res.get("auth_mode", ""),
        "model_count": res.get("count", 0),
        "error": res.get("error", ""),
    }


@router.get("/api/model_profile")
def get_model_profile(request: Request) -> dict[str, Any]:
    """Return active ModelProfile, runtime mode, fixed compaction thresholds, and effort resolutions."""
    paths = _app_paths(request)
    profile = load_model_profile(paths)
    return _build_profile_response(profile, paths)


@router.post("/api/model_profile")
def post_model_profile(payload: dict[str, Any], request: Request) -> dict[str, Any]:
    """Validate and save ModelProfile, rejecting custom hard compaction thresholds."""
    paths = _app_paths(request)
    raw = dict(payload)
    api_key = raw.pop("apiKey", None)
    if api_key is None:
        api_key = raw.pop("api_key", None)

    profile_data = raw.get("profile") if isinstance(raw.get("profile"), dict) else raw
    try:
        profile = ModelProfile.model_validate(profile_data)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc

    save_model_profile(profile, paths)
    if isinstance(api_key, str) and api_key.strip():
        write_secret("ZCODE_API_KEY", api_key.strip(), paths)

    return _build_profile_response(profile, paths)
