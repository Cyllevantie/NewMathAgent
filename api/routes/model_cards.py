"""HTTP routes for reusable Model Cards (saved endpoint + model + effort mapping presets)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from api.deps import app_paths as _app_paths, corrupt_http_error
from api.services.model_cards_service import (
    create_model_card,
    delete_model_card,
    list_cards_payload,
    update_model_card,
)
from api.services.model_discovery import discover_models
from api.services.model_probe_service import (
    InvalidProviderUrlError,
    ProbeConflictError,
    resolve_card_probe_credential,
    run_connectivity_probe,
)
from api.services.provider_credentials import CredentialScopeError
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import CardApiType, CardKind, ContextWindowPreset, EffortLevel
from core.contracts.state_io import CorruptStateFileError
from core.runner.profile_router import load_model_profile

router = APIRouter(tags=["model_cards"])


class ModelCardMutationRequest(BaseModel):
    """Create or update request for a reusable model card."""

    model_config = ConfigDict(populate_by_name=True)

    name: str
    card_kind: CardKind = Field(default="general", alias="cardKind")
    api_type: CardApiType = Field(default="anthropic-messages", alias="apiType")
    base_url: str = Field(default="", alias="baseUrl")
    model_id: str = Field(default="", alias="modelId")
    api_key: str = Field(default="", alias="apiKey")
    max_output_tokens: int = Field(default=32_768, ge=1024, alias="maxOutputTokens")
    context_window_preset: ContextWindowPreset = Field(default="500k", alias="contextWindowPreset")
    supported_levels_override: list[str] = Field(default_factory=list, alias="supportedLevelsOverride")
    effort_mapping: dict[str, EffortLevel] = Field(default_factory=dict, alias="effortMapping")
    fetched_models: list[str] | None = Field(default=None, alias="fetchedModels")
    copy_key_from_card_id: str = Field(default="", alias="copyKeyFromCardId")


class ModelCardProbeRequest(BaseModel):
    """Probe model discovery or connection test for an existing or draft model card."""

    model_config = ConfigDict(populate_by_name=True)

    card_id: str = Field(default="", alias="cardId")
    api_type: CardApiType = Field(default="anthropic-messages", alias="apiType")
    base_url: str = Field(default="", alias="baseUrl")
    model_id: str = Field(default="", alias="modelId")
    api_key: str = Field(default="", alias="apiKey")


def _load_profile(request: Request):
    paths = _app_paths(request)
    try:
        return paths, load_model_profile(paths)
    except CorruptStateFileError as exc:
        raise corrupt_http_error(exc) from exc


@router.get("/api/model_cards")
def get_model_cards(request: Request) -> dict[str, Any]:
    paths, profile = _load_profile(request)
    try:
        return list_cards_payload(paths, profile)
    except CorruptStateFileError as exc:
        raise corrupt_http_error(exc) from exc


@router.post("/api/model_cards")
def post_model_card(body: ModelCardMutationRequest, request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    try:
        return create_model_card(
            paths,
            name=body.name,
            card_kind=body.card_kind,
            api_type=body.api_type,
            base_url=body.base_url,
            model_id=body.model_id,
            api_key=body.api_key,
            max_output_tokens=body.max_output_tokens,
            context_window_preset=body.context_window_preset,
            supported_levels_override=body.supported_levels_override,
            effort_mapping=body.effort_mapping,
            fetched_models=body.fetched_models,
            copy_key_from_card_id=body.copy_key_from_card_id,
        )
    except CorruptStateFileError as exc:
        raise corrupt_http_error(exc) from exc
    except CredentialScopeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/api/model_cards/{card_id}")
def put_model_card(card_id: str, body: ModelCardMutationRequest, request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    try:
        return update_model_card(
            paths,
            card_id,
            name=body.name,
            card_kind=body.card_kind,
            api_type=body.api_type,
            base_url=body.base_url,
            model_id=body.model_id,
            api_key=body.api_key,
            max_output_tokens=body.max_output_tokens,
            context_window_preset=body.context_window_preset,
            supported_levels_override=body.supported_levels_override,
            effort_mapping=body.effort_mapping,
            fetched_models=body.fetched_models,
        )
    except CorruptStateFileError as exc:
        raise corrupt_http_error(exc) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except CredentialScopeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/api/model_cards/{card_id}")
def remove_model_card(card_id: str, request: Request) -> dict[str, Any]:
    paths = _app_paths(request)
    try:
        return delete_model_card(paths, card_id)
    except CorruptStateFileError as exc:
        raise corrupt_http_error(exc) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _card_probe_key(paths: AppPaths, body: ModelCardProbeRequest) -> str:
    try:
        return resolve_card_probe_credential(
            paths,
            card_id=body.card_id,
            api_type=body.api_type,
            base_url=body.base_url,
            api_key=body.api_key,
        )
    except InvalidProviderUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except CorruptStateFileError as exc:
        raise corrupt_http_error(exc) from exc
    except CredentialScopeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/api/model_cards/discover")
def post_discover_card_models(body: ModelCardProbeRequest, request: Request) -> dict[str, Any]:
    paths, profile = _load_profile(request)
    key = _card_probe_key(paths, body)
    try:
        return discover_models(
            base_url=body.base_url,
            api_type=body.api_type,
            api_key=key,
            proxy=profile.proxy,
        ).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/model_cards/test")
def post_test_card_connection(body: ModelCardProbeRequest, request: Request) -> dict[str, Any]:
    paths, profile = _load_profile(request)
    if not body.model_id.strip():
        raise HTTPException(status_code=400, detail="请先填写或选择模型 ID。")
    key = _card_probe_key(paths, body)
    coordinator = getattr(request.app.state, "run_coordinator", None)
    try:
        return run_connectivity_probe(
            paths=paths,
            base_profile=profile,
            base_url=body.base_url,
            api_type=body.api_type,
            model_id=body.model_id,
            api_key=key,
            proxy=profile.proxy,
            coordinator=coordinator,
            temp_prefix="nma_card_check_",
            log_context="Model card test",
            include_detail=True,
            include_error_code=False,
        )
    except ProbeConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
