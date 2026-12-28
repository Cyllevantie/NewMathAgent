"""HTTP routes for reusable Model Cards (saved endpoint + model + effort mapping presets)."""

from __future__ import annotations

import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from api.deps import app_paths as _app_paths, corrupt_http_error
from api.local_access import validate_provider_url
from api.services.model_cards_service import (
    create_model_card,
    delete_model_card,
    list_cards_payload,
    read_card_credential_for_request,
    update_model_card,
)
from api.services.model_discovery import discover_models
from api.services.provider_credentials import CredentialScopeError
from core.contracts.schemas import CardApiType, CardKind, ContextWindowPreset, EffortLevel
from core.contracts.state_io import CorruptStateFileError
from core.runner.profile_router import load_model_profile, resolve_unit_route

logger = logging.getLogger(__name__)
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
    return list_cards_payload(paths, profile)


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
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/model_cards/discover")
def post_discover_card_models(body: ModelCardProbeRequest, request: Request) -> dict[str, Any]:
    paths, profile = _load_profile(request)
    try:
        validate_provider_url(body.base_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        if body.api_key.strip():
            key = body.api_key.strip()
        elif body.card_id.strip():
            key = read_card_credential_for_request(paths, body.card_id.strip(), body.api_type, body.base_url, "")
        else:
            raise CredentialScopeError("请先填写该接口的 API Key。")
        discovery_api_type = (
            "openai-chat-completions"
            if body.api_type == "openai-images"
            else "google-generative-ai"
            if body.api_type == "google-gemini-image"
            else body.api_type
        )
        return discover_models(
            base_url=body.base_url,
            api_type=discovery_api_type,
            api_key=key,
            proxy=profile.proxy,
        ).to_dict()
    except CredentialScopeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/model_cards/test")
def post_test_card_connection(body: ModelCardProbeRequest, request: Request) -> dict[str, Any]:
    from core.runner.zcode_runner import TEXT_ONLY_DISALLOWED_TOOLS, ZCodeRunner

    paths, profile = _load_profile(request)
    if not body.model_id.strip():
        raise HTTPException(status_code=400, detail="请先填写或选择模型 ID。")
    try:
        validate_provider_url(body.base_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        if body.api_key.strip():
            key = body.api_key.strip()
        elif body.card_id.strip():
            key = read_card_credential_for_request(paths, body.card_id.strip(), body.api_type, body.base_url, "")
        else:
            raise CredentialScopeError("请先填写该接口的 API Key。")
    except CredentialScopeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if body.api_type in ("openai-images", "google-gemini-image"):
        from core.figures.illustrate import ImageGenEndpoint, probe_image_gen_connection

        ep = ImageGenEndpoint(
            api_type=body.api_type,
            base_url=body.base_url.strip().rstrip("/"),
            model_id=body.model_id.strip(),
            api_key=key,
            timeout_s=45.0,
            proxy=profile.proxy,
        )
        return probe_image_gen_connection(ep)

    probe_profile = profile.model_copy(deep=True)
    probe_profile.provider.base_url = body.base_url.strip()
    probe_profile.provider.api_type = body.api_type  # type: ignore[assignment]
    probe_profile.provider.model_id = body.model_id.strip()
    probe_profile.unit_model_overrides.clear()
    probe_profile.effort_by_unit["U1"] = "low"

    coordinator = getattr(request.app.state, "run_coordinator", None)
    op = (
        coordinator.begin_operation("__global__", "model_test", exclusive=False, emit_sse=False)
        if coordinator is not None
        else None
    )
    try:
        runner = ZCodeRunner(app_paths=paths)
        route = resolve_unit_route(
            probe_profile,
            "U1",
            engine_mode=runner.engine_mode,
            builtin_path=paths.builtin_provider_config,
        )
        with TemporaryDirectory(prefix="nma_card_check_") as temp_dir:
            turn = runner.run_turn(
                prompt="Return only the word OK. No tools.",
                work_dir=Path(temp_dir) / "work",
                home_dir=Path(temp_dir) / "session",
                api_key=key,
                route=route,
                timeout_s=45,
                proxy=profile.proxy,
                disallowed_tools=TEXT_ONLY_DISALLOWED_TOOLS,
                cancel_event=op.cancel_event if op is not None else None,
                on_process_start=op.register_pid if op is not None else None,
                on_process_exit=op.unregister_pid if op is not None else None,
            )
    except (OSError, RuntimeError, ValueError):
        if coordinator is not None and op is not None:
            coordinator.end_operation(op, ok=False, emit_sse=False)
        logger.exception("Model card test failed for model=%s", body.model_id)
        return {
            "ok": False,
            "error": "无法启动模型测试，请检查运行环境与连接设置。",
        }
    ok = not turn.failed and turn.exit_code == 0 and bool(turn.response_text.strip())
    if coordinator is not None and op is not None:
        coordinator.end_operation(op, ok=ok, cancelled=bool(getattr(turn, "cancelled", False)), emit_sse=False)
    raw_detail = str(getattr(turn, "error_message", "") or getattr(turn, "stderr_tail", "") or "").strip()
    detail_line = " ".join(raw_detail.splitlines())[-260:] if raw_detail else ""
    err_text = ("所选模型未返回有效回复。" + (f" 上游/运行信息：{detail_line}" if detail_line else " 请检查模型名、协议、权限、配额或网络。"))
    return {
        "ok": ok,
        "model_id": probe_profile.provider.model_id,
        "error": "" if ok else err_text,
        "detail": detail_line if not ok else "",
        "scope": "1-token connectivity probe (does not verify long-context or remaining quota)",
    }
