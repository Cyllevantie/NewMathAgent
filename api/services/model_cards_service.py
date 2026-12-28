"""Reusable model card store (API endpoint + model + effort mapping, with scoped keys kept solely in .env)."""

from __future__ import annotations

import logging
import threading
import uuid
from typing import Any
from urllib.parse import urlparse

from api.local_access import validate_provider_url
from api.services.env_store import delete_secrets, mask_secret, read_secret_with_origin, write_secrets
from api.services.profile_transaction import save_profile_transaction
from api.services.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    CredentialScopeError,
    credential_scope,
    effective_slot_provider,
    route_env_var_names,
)
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import (
    CardApiType,
    CardKind,
    ContextWindowPreset,
    EffortLevel,
    ModelCard,
    ModelCardStore,
    ModelProfile,
    ProviderConfig,
    utc_now_iso,
)
from core.contracts.state_io import load_validated_json, save_validated_json
from core.runner.profile_router import (
    load_model_profile,
    resolve_model_capabilities,
    save_workspace_model_profile,
)
from core.runner.provider_credentials import card_env_var_names
from core.workspace.paths import WorkspacePaths
from lib.utils.env_file import read_env_value

logger = logging.getLogger(__name__)
_CARDS_LOCK = threading.RLock()

_VALID_EFFORTS: set[str] = {"disabled", "enabled", "low", "medium", "high", "xhigh", "max"}
_IMAGE_GEN_PROTOCOLS: set[str] = {"openai-images", "google-gemini-image"}
_ALL_PROFILE_SLOTS: tuple[str, ...] = (
    "primary",
    "chat",
    "U1",
    "U2",
    "U3",
    "U4",
    "U5",
    "artist_1",
    "artist_2",
    "artist_3",
    "artist_4",
    "vision",
    "visionSecondary",
    "imageGen",
)


def _normalize_card_kind(card_kind: str | None, api_type: str) -> CardKind:
    if str(api_type or "").strip() in _IMAGE_GEN_PROTOCOLS:
        return "image_gen"
    if str(card_kind or "").strip().lower() == "image_gen":
        return "image_gen"
    return "general"


def _norm_url(url: str) -> str:
    return str(url or "").strip().rstrip("/")


def _short_host(url: str) -> str:
    try:
        host = (urlparse(url).hostname or "").strip()
        return host or _norm_url(url)
    except ValueError:
        return _norm_url(url)


def _sanitize_effort_mapping(raw: dict[str, Any] | None) -> dict[str, EffortLevel]:
    cleaned: dict[str, EffortLevel] = {}
    for k, v in (raw or {}).items():
        ks = str(k or "").strip().lower()
        vs = str(v or "").strip().lower()
        if ks in _VALID_EFFORTS and vs in _VALID_EFFORTS:
            cleaned[ks] = vs  # type: ignore[assignment]
    return cleaned


def _sanitize_supported_levels(raw: list[str] | None) -> list[str]:
    valid_set = _VALID_EFFORTS | {"none"}
    seen: set[str] = set()
    out: list[str] = []
    for item in raw or []:
        s = str(item or "").strip().lower()
        if s in valid_set and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def load_model_cards_store(paths: AppPaths) -> ModelCardStore:
    """Load config/model_cards.json (returns empty store if file does not yet exist)."""
    if not paths.model_cards_file.is_file():
        return ModelCardStore()
    return load_validated_json(paths.model_cards_file, ModelCardStore, default_factory=ModelCardStore)


def save_model_cards_store(store: ModelCardStore, paths: AppPaths) -> None:
    """Atomically write config/model_cards.json without any secret fields."""
    save_validated_json(paths.model_cards_file, store, by_alias=True)


def read_card_credential(
    paths: AppPaths,
    card: ModelCard,
    *,
    required: bool = False,
) -> tuple[str, bool]:
    """Return (secret_key, bound) for one saved model card if its stored scope matches."""
    key_name, scope_name = card_env_var_names(card.id)
    key, saved_scope = read_secret_with_origin(key_name, scope_name, paths)
    try:
        expected = credential_scope(card.api_type, card.base_url)
    except ValueError:
        if required:
            raise CredentialScopeError(f"模型卡片「{card.name}」的接口地址无效。")
        return "", False
    bound = bool(key and saved_scope == expected)
    if not bound and required:
        raise CredentialScopeError(f"模型卡片「{card.name}」的 API Key 未绑定当前接口地址，请编辑卡片重新填写。")
    return (key if bound else ""), bound


def read_card_credential_for_request(
    paths: AppPaths,
    card_id: str,
    api_type: str,
    base_url: str,
    explicit_key: str = "",
) -> str:
    """Resolve explicit key or a saved card's bound key ONLY if the endpoint scope matches exactly."""
    supplied = str(explicit_key or "").strip()
    if supplied:
        return supplied
    store = load_model_cards_store(paths)
    card = next((c for c in store.cards if c.id == card_id), None)
    if card is None:
        raise CredentialScopeError("指定的模型卡片不存在。")
    req_scope = credential_scope(api_type, base_url)
    key_name, scope_name = card_env_var_names(card.id)
    saved_key, saved_scope = read_secret_with_origin(key_name, scope_name, paths)
    if saved_key and saved_scope == req_scope:
        return saved_key
    raise CredentialScopeError(f"模型卡片「{card.name}」的密钥仅限原保存地址复用，变更地址或协议后请重新输入 API Key。")


def _bootstrap_cards_from_profile_if_absent(paths: AppPaths, profile: ModelProfile) -> ModelCardStore:
    """One-time auto-import of currently bound profile endpoints into model_cards.json when first opened."""
    with _CARDS_LOCK:
        if paths.model_cards_file.is_file():
            return load_model_cards_store(paths)

        seen_triples: set[tuple[str, str, str]] = set()
        cards: list[ModelCard] = []
        env_batch: dict[str, str] = {}

        def _try_add(
            label: str,
            api_type: CardApiType,
            base_url: str,
            model_id: str,
            max_out: int,
            key: str,
            card_kind: CardKind = "general",
        ) -> None:
            bu = _norm_url(base_url)
            mid = str(model_id or "").strip()
            if not bu or not mid or not key:
                return
            try:
                validate_provider_url(bu)
                scope = credential_scope(api_type, bu)
            except ValueError:
                return
            triple = (api_type, bu.lower(), mid)
            if triple in seen_triples:
                return
            seen_triples.add(triple)
            cid = f"card_{uuid.uuid4().hex[:8]}"
            now = utc_now_iso()
            cards.append(
                ModelCard(
                    id=cid,
                    name=label,
                    card_kind=_normalize_card_kind(card_kind, api_type),
                    api_type=api_type,
                    base_url=bu,
                    model_id=mid,
                    max_output_tokens=max(1024, int(max_out or 32_768)),
                    context_window_preset=profile.context_window_preset,
                    created_at=now,
                    updated_at=now,
                )
            )
            kn, sn = card_env_var_names(cid)
            env_batch[kn] = key
            env_batch[sn] = scope

        # Primary provider
        prim_key, prim_scope = read_secret_with_origin(API_KEY_NAME, API_SCOPE_NAME, paths)
        try:
            if prim_key and prim_scope == credential_scope(profile.provider.api_type, profile.provider.base_url):
                _try_add(
                    f"{profile.provider.model_id}（主路由）",
                    profile.provider.api_type,
                    profile.provider.base_url,
                    profile.provider.model_id,
                    profile.provider.max_output_tokens,
                    prim_key,
                )
        except ValueError:
            pass

        # Distinct per-stage and artist routes that have valid keys bound
        slot_labels = {
            "chat": "对话",
            "U1": "U1",
            "U2": "U2",
            "U3": "U3",
            "U4": "U4绘图",
            "U5": "U5",
            "artist_1": "画手1",
            "artist_2": "画手2",
            "artist_3": "画手3",
            "artist_4": "画手4",
        }
        for slot in ("chat", "U1", "U2", "U3", "U4", "U5", "artist_1", "artist_2", "artist_3", "artist_4"):
            prov = effective_slot_provider(profile, slot)
            kn, sn = route_env_var_names(slot)
            s_key, s_scope = read_secret_with_origin(kn, sn, paths)
            eff_key = ""
            try:
                eff_scope = credential_scope(prov.api_type, prov.base_url)
                if s_key and s_scope == eff_scope:
                    eff_key = s_key
                elif prim_key and prim_scope == eff_scope:
                    eff_key = prim_key
            except ValueError:
                eff_key = ""
            if eff_key:
                host_tag = _short_host(prov.base_url)
                _try_add(
                    f"{prov.model_id} · {slot_labels.get(slot, slot)}",
                    prov.api_type,
                    prov.base_url,
                    prov.model_id,
                    prov.max_output_tokens,
                    eff_key,
                )
                _ = host_tag

        # Optional image generation endpoint (e.g. gpt-image-2.6 / gemini-image)
        ig = getattr(profile, "image_gen", None)
        if ig is not None and ig.base_url.strip() and ig.model_id.strip():
            ig_key = read_env_value("IMAGE_GEN_API_KEY", paths.env_file, fallback_environ=False)
            if ig_key:
                _try_add(
                    f"{ig.model_id.strip()}（绘图）",
                    ig.api_type,
                    ig.base_url,
                    ig.model_id,
                    32_768,
                    ig_key,
                    card_kind="image_gen",
                )

        store = ModelCardStore(cards=cards)
        if env_batch:
            write_secrets(env_batch, paths)
        save_model_cards_store(store, paths)
        return store


def _iter_workspace_profiles(paths: AppPaths) -> list[tuple[WorkspacePaths, ModelProfile]]:
    """Load every valid per-workspace model profile so card mutations stay in sync across projects."""
    root = paths.workspaces_dir
    if not root.is_dir():
        return []
    found: list[tuple[WorkspacePaths, ModelProfile]] = []
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name.startswith(".creating_"):
            continue
        ws = WorkspacePaths(child)
        profile_path = ws.model_profile_json
        if not profile_path.is_file():
            continue
        try:
            profile = ModelProfile.model_validate_json(profile_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            logger.warning("Skipping unreadable workspace model profile %s: %s", profile_path, exc)
            continue
        found.append((ws, profile))
    return found


def _compute_slot_usage(cards: list[ModelCard], profile: ModelProfile) -> dict[str, list[str]]:
    """Determine which profile slots are currently served by each card."""
    usage: dict[str, list[str]] = {c.id: [] for c in cards}
    by_id = {c.id: c for c in cards}
    slot_refs = getattr(profile, "slot_card_ids", None) or {}

    def _slot_triple(slot: str) -> tuple[str, str, str] | None:
        if slot == "vision":
            if not profile.vision.enabled:
                return None
            if profile.vision.use_primary_provider:
                p = profile.provider
                return (p.api_type, _norm_url(p.base_url).lower(), p.model_id.strip())
            return (
                (profile.vision.api_type or "openai-chat-completions").strip(),
                _norm_url(profile.vision.base_url).lower(),
                profile.vision.model_id.strip(),
            )
        if slot == "visionSecondary":
            if not profile.vision.secondary_model_id.strip() or not profile.vision.secondary_base_url.strip():
                return None
            return (
                (profile.vision.secondary_api_type or "openai-chat-completions").strip(),
                _norm_url(profile.vision.secondary_base_url).lower(),
                profile.vision.secondary_model_id.strip(),
            )
        if slot == "imageGen":
            ig = getattr(profile, "image_gen", None)
            if ig is None or not ig.enabled or not ig.base_url.strip() or not ig.model_id.strip():
                return None
            return (
                str(ig.api_type or "openai-images").strip(),
                _norm_url(ig.base_url).lower(),
                ig.model_id.strip(),
            )
        if slot == "primary":
            p = profile.provider
            return (p.api_type, _norm_url(p.base_url).lower(), p.model_id.strip())
        if slot == "chat":
            if not profile.chat_subagent_provider and not profile.chat_subagent_model.strip():
                return None
            p = effective_slot_provider(profile, "chat")
            return (p.api_type, _norm_url(p.base_url).lower(), p.model_id.strip())
        if slot.startswith("artist_"):
            if slot not in (profile.figure_artist_overrides or {}):
                return None
            p = effective_slot_provider(profile, slot)
            return (p.api_type, _norm_url(p.base_url).lower(), p.model_id.strip())
        if slot not in (profile.unit_model_overrides or {}):
            return None
        p = effective_slot_provider(profile, slot)
        return (p.api_type, _norm_url(p.base_url).lower(), p.model_id.strip())

    for slot in _ALL_PROFILE_SLOTS:
        explicit_cid = str(slot_refs.get(slot) or "").strip()
        if explicit_cid and explicit_cid in by_id:
            usage[explicit_cid].append(slot)
            continue
        triple = _slot_triple(slot)
        if not triple or not triple[1] or not triple[2]:
            continue
        for c in cards:
            if (c.api_type, _norm_url(c.base_url).lower(), c.model_id.strip()) == triple:
                usage[c.id].append(slot)
                break
    return usage


def enrich_card(paths: AppPaths, card: ModelCard, used_slots: list[str]) -> dict[str, Any]:
    """Serialize one card with masked key status and resolved model capabilities."""
    key, bound = read_card_credential(paths, card, required=False)
    is_image_gen = _normalize_card_kind(card.card_kind, card.api_type) == "image_gen"
    if is_image_gen:
        caps_dict = {
            "supportedLevels": [],
            "contextWindow": 0,
            "maxOutputTokens": 0,
            "supportsImage": True,
            "supportsPdf": False,
        }
    else:
        caps = resolve_model_capabilities(
            card.model_id,
            api_type=card.api_type,
            base_url=card.base_url,
            builtin_path=paths.builtin_provider_config,
            supported_levels_override=card.supported_levels_override,
        )
        caps_dict = {
            "supportedLevels": list(caps.supported_levels),
            "contextWindow": caps.context_window,
            "maxOutputTokens": caps.max_output_tokens,
            "supportsImage": caps.supports_image,
            "supportsPdf": caps.supports_pdf,
        }
    payload = card.model_dump(by_alias=True, mode="json")
    payload["cardKind"] = "image_gen" if is_image_gen else "general"
    payload.update(
        {
            "apiKeyBound": bound,
            "apiKeyMasked": mask_secret(key) if bound else "",
            "hostLabel": _short_host(card.base_url),
            "usedBySlots": list(used_slots),
            "capabilities": caps_dict,
        }
    )
    return payload


def list_cards_payload(paths: AppPaths, profile: ModelProfile) -> dict[str, Any]:
    """List all saved model cards (bootstrapping from currently bound routes once if store absent)."""
    store = _bootstrap_cards_from_profile_if_absent(paths, profile)
    usage = _compute_slot_usage(store.cards, profile)
    return {
        "cards": [enrich_card(paths, c, usage.get(c.id, [])) for c in store.cards],
    }


def create_model_card(
    paths: AppPaths,
    *,
    name: str,
    api_type: CardApiType,
    base_url: str,
    model_id: str,
    card_kind: CardKind = "general",
    api_key: str = "",
    max_output_tokens: int = 32_768,
    context_window_preset: ContextWindowPreset = "500k",
    supported_levels_override: list[str] | None = None,
    effort_mapping: dict[str, Any] | None = None,
    fetched_models: list[str] | None = None,
    copy_key_from_card_id: str = "",
) -> dict[str, Any]:
    """Create and persist a new reusable model card plus its scoped .env credential."""
    cleaned_name = str(name or "").strip()
    cleaned_url = _norm_url(base_url)
    cleaned_model = str(model_id or "").strip()
    if not cleaned_name:
        raise ValueError("请填写模型卡片名称。")
    if not cleaned_url:
        raise ValueError("请填写请求地址 (Base URL)。")
    if not cleaned_model:
        raise ValueError("请填写模型 ID。")
    validate_provider_url(cleaned_url)
    scope = credential_scope(api_type, cleaned_url)

    resolved_key = str(api_key or "").strip()
    if not resolved_key and copy_key_from_card_id.strip():
        resolved_key = read_card_credential_for_request(
            paths, copy_key_from_card_id.strip(), api_type, cleaned_url, ""
        )
    if not resolved_key:
        raise CredentialScopeError("新建模型卡片时请填写该接口的 API Key。")

    with _CARDS_LOCK:
        store = load_model_cards_store(paths)
        cid = f"card_{uuid.uuid4().hex[:8]}"
        now = utc_now_iso()
        card = ModelCard(
            id=cid,
            name=cleaned_name[:60],
            card_kind=_normalize_card_kind(card_kind, api_type),
            api_type=api_type,
            base_url=cleaned_url,
            model_id=cleaned_model,
            max_output_tokens=max(1024, int(max_output_tokens or 32_768)),
            context_window_preset=context_window_preset,
            supported_levels_override=_sanitize_supported_levels(supported_levels_override),
            effort_mapping=_sanitize_effort_mapping(effort_mapping),
            fetched_models=[str(m).strip() for m in (fetched_models or []) if str(m).strip()][:200],
            created_at=now,
            updated_at=now,
        )
        kn, sn = card_env_var_names(cid)
        write_secrets({kn: resolved_key, sn: scope}, paths)
        store.cards.append(card)
        save_model_cards_store(store, paths)

    profile = load_model_profile(paths)
    usage = _compute_slot_usage(store.cards, profile)
    return {
        "card": enrich_card(paths, card, usage.get(card.id, [])),
        "cards": [enrich_card(paths, c, usage.get(c.id, [])) for c in store.cards],
    }


def _apply_card_to_profile_slot(
    profile: ModelProfile,
    slot: str,
    card: ModelCard,
    card_key: str,
    *,
    route_api_keys: dict[str, str],
    extra_secrets: dict[str, str],
    primary_key_holder: list[str],
) -> None:
    """Update a slot's endpoint/capabilities from a card and inject its key when not overridden."""
    if slot == "imageGen":
        profile.image_gen.enabled = True
        profile.image_gen.api_type = (
            "google-gemini-image" if card.api_type == "google-gemini-image" else "openai-images"
        )
        profile.image_gen.base_url = card.base_url
        profile.image_gen.model_id = card.model_id
        if card_key and not extra_secrets.get("IMAGE_GEN_API_KEY"):
            extra_secrets["IMAGE_GEN_API_KEY"] = card_key
        return
    if card.api_type in _IMAGE_GEN_PROTOCOLS:
        return
    prov_cfg = ProviderConfig(
        id=slot.lower() if slot != "primary" else "primary",
        api_type=card.api_type,  # type: ignore[arg-type]
        base_url=card.base_url,
        model_id=card.model_id,
        max_output_tokens=card.max_output_tokens,
        supported_levels_override=list(card.supported_levels_override),
        effort_mapping=dict(card.effort_mapping),
    )
    if slot == "primary":
        profile.provider = prov_cfg
        if card_key and not primary_key_holder[0]:
            primary_key_holder[0] = card_key
    elif slot == "chat":
        profile.chat_subagent_model = card.model_id
        profile.chat_subagent_provider = prov_cfg
        if card_key and not route_api_keys.get("chat"):
            route_api_keys["chat"] = card_key
    elif slot in ("U1", "U2", "U3", "U4", "U5"):
        profile.unit_model_overrides[slot] = prov_cfg  # type: ignore[index]
        if card_key and not route_api_keys.get(slot):
            route_api_keys[slot] = card_key
    elif slot in ("artist_1", "artist_2", "artist_3", "artist_4"):
        profile.figure_artist_overrides[slot] = prov_cfg
        if card_key and not route_api_keys.get(slot):
            route_api_keys[slot] = card_key
    elif slot == "vision":
        profile.vision.enabled = True
        profile.vision.use_primary_provider = False
        profile.vision.api_type = card.api_type
        profile.vision.base_url = card.base_url
        profile.vision.model_id = card.model_id
        if card_key and not extra_secrets.get("VISION_API_KEY"):
            extra_secrets["VISION_API_KEY"] = card_key
    elif slot == "visionSecondary":
        profile.vision.secondary_api_type = card.api_type
        profile.vision.secondary_base_url = card.base_url
        profile.vision.secondary_model_id = card.model_id
        if card_key and not extra_secrets.get("VISION_SECONDARY_API_KEY"):
            extra_secrets["VISION_SECONDARY_API_KEY"] = card_key


def update_model_card(
    paths: AppPaths,
    card_id: str,
    *,
    name: str,
    api_type: CardApiType,
    base_url: str,
    model_id: str,
    card_kind: CardKind | None = None,
    api_key: str = "",
    max_output_tokens: int = 32_768,
    context_window_preset: ContextWindowPreset = "500k",
    supported_levels_override: list[str] | None = None,
    effort_mapping: dict[str, Any] | None = None,
    fetched_models: list[str] | None = None,
) -> dict[str, Any]:
    """Update a saved model card and sync any profile slots currently bound to it."""
    cleaned_name = str(name or "").strip()
    cleaned_url = _norm_url(base_url)
    cleaned_model = str(model_id or "").strip()
    if not cleaned_name:
        raise ValueError("请填写模型卡片名称。")
    if not cleaned_url:
        raise ValueError("请填写请求地址 (Base URL)。")
    if not cleaned_model:
        raise ValueError("请填写模型 ID。")
    validate_provider_url(cleaned_url)
    new_scope = credential_scope(api_type, cleaned_url)

    with _CARDS_LOCK:
        store = load_model_cards_store(paths)
        idx = next((i for i, c in enumerate(store.cards) if c.id == card_id), -1)
        if idx < 0:
            raise KeyError(f"未找到模型卡片: {card_id}")
        existing = store.cards[idx]
        kn, sn = card_env_var_names(existing.id)
        old_key, old_scope = read_secret_with_origin(kn, sn, paths)

        supplied_key = str(api_key or "").strip()
        if supplied_key:
            active_key = supplied_key
        elif old_key and old_scope == new_scope:
            active_key = old_key
        else:
            raise CredentialScopeError("请求地址或协议已变更，请重新填写该卡片的 API Key。")

        updated = ModelCard(
            id=existing.id,
            name=cleaned_name[:60],
            card_kind=_normalize_card_kind(card_kind if card_kind is not None else existing.card_kind, api_type),
            api_type=api_type,
            base_url=cleaned_url,
            model_id=cleaned_model,
            max_output_tokens=max(1024, int(max_output_tokens or 32_768)),
            context_window_preset=context_window_preset,
            supported_levels_override=_sanitize_supported_levels(supported_levels_override),
            effort_mapping=_sanitize_effort_mapping(effort_mapping),
            fetched_models=(
                [str(m).strip() for m in fetched_models if str(m).strip()][:200]
                if fetched_models is not None
                else list(existing.fetched_models)
            ),
            created_at=existing.created_at,
            updated_at=utc_now_iso(),
        )
        write_secrets({kn: active_key, sn: new_scope}, paths)
        store.cards[idx] = updated
        save_model_cards_store(store, paths)

        # Sync any profile slots referencing this card so stage/artist/vision keys stay current.
        profile = load_model_profile(paths)
        slot_refs = dict(getattr(profile, "slot_card_ids", None) or {})
        synced_slots = [slot for slot, ref in slot_refs.items() if ref == updated.id]
        if synced_slots:
            route_keys: dict[str, str] = {}
            extra_secrets: dict[str, str] = {}
            prim_holder = [""]
            for slot in synced_slots:
                _apply_card_to_profile_slot(
                    profile,
                    slot,
                    updated,
                    active_key,
                    route_api_keys=route_keys,
                    extra_secrets=extra_secrets,
                    primary_key_holder=prim_holder,
                )
            save_profile_transaction(
                paths,
                profile,
                prim_holder[0],
                route_api_keys=route_keys,
                extra_secrets=extra_secrets,
            )

        # Sync workspace profiles bound to the same card; otherwise they keep the stale endpoint/model
        # while the card key has moved to the new endpoint scope, breaking auth for that project.
        synced_workspaces: list[str] = []
        for ws, ws_profile in _iter_workspace_profiles(paths):
            ws_refs = dict(getattr(ws_profile, "slot_card_ids", None) or {})
            ws_slots = [slot for slot, ref in ws_refs.items() if ref == updated.id]
            if not ws_slots:
                continue
            ws_route_keys: dict[str, str] = {}
            ws_extra_secrets: dict[str, str] = {}
            ws_primary_holder = [""]
            for slot in ws_slots:
                _apply_card_to_profile_slot(
                    ws_profile,
                    slot,
                    updated,
                    active_key,
                    route_api_keys=ws_route_keys,
                    extra_secrets=ws_extra_secrets,
                    primary_key_holder=ws_primary_holder,
                )
            save_workspace_model_profile(ws, ws_profile)
            synced_workspaces.append(ws.root.name)

    refreshed_profile = load_model_profile(paths)
    usage = _compute_slot_usage(store.cards, refreshed_profile)
    return {
        "card": enrich_card(paths, updated, usage.get(updated.id, [])),
        "cards": [enrich_card(paths, c, usage.get(c.id, [])) for c in store.cards],
        "syncedSlots": synced_slots,
        "syncedWorkspaces": synced_workspaces,
    }


def delete_model_card(paths: AppPaths, card_id: str) -> dict[str, Any]:
    """Delete a model card, purge its .env secret, and clear slotCardIds pointers referencing it."""
    with _CARDS_LOCK:
        store = load_model_cards_store(paths)
        target = next((c for c in store.cards if c.id == card_id), None)
        if target is None:
            raise KeyError(f"未找到模型卡片: {card_id}")
        store.cards = [c for c in store.cards if c.id != card_id]
        save_model_cards_store(store, paths)

        kn, sn = card_env_var_names(card_id)
        delete_secrets({kn, sn}, paths)

        profile = load_model_profile(paths)
        slot_refs = dict(getattr(profile, "slot_card_ids", None) or {})
        affected = [slot for slot, cid in slot_refs.items() if cid == card_id]
        if affected:
            for slot in affected:
                slot_refs.pop(slot, None)
            profile.slot_card_ids = slot_refs
            save_profile_transaction(paths, profile)

        cleared_workspaces: list[str] = []
        for ws, ws_profile in _iter_workspace_profiles(paths):
            ws_refs = dict(getattr(ws_profile, "slot_card_ids", None) or {})
            ws_affected = [slot for slot, cid in ws_refs.items() if cid == card_id]
            if not ws_affected:
                continue
            for slot in ws_affected:
                ws_refs.pop(slot, None)
            ws_profile.slot_card_ids = ws_refs
            save_workspace_model_profile(ws, ws_profile)
            cleared_workspaces.extend(f"{ws.root.name}:{slot}" for slot in ws_affected)

    refreshed_profile = load_model_profile(paths)
    usage = _compute_slot_usage(store.cards, refreshed_profile)
    return {
        "deletedId": card_id,
        "clearedSlots": affected,
        "clearedWorkspaces": cleared_workspaces,
        "cards": [enrich_card(paths, c, usage.get(c.id, [])) for c in store.cards],
    }


def _apply_card_endpoint_to_profile_slot(profile: ModelProfile, slot: str, card: ModelCard, *, preserve_explicit: bool = False) -> None:
    """Align a referenced profile slot endpoint/model with its saved card (unless profile explicitly specifies a different model)."""
    if preserve_explicit and slot != "imageGen":
        if slot == "vision":
            cur = profile.vision
        elif slot == "primary":
            cur = profile.provider
        elif slot == "chat":
            cur = profile.chat_subagent_provider
        elif slot in ("U1", "U2", "U3", "U4", "U5"):
            cur = profile.unit_model_overrides.get(slot)  # type: ignore[arg-type]
        else:
            cur = profile.figure_artist_overrides.get(slot)
        if cur is not None and (str(cur.model_id or "").strip() and str(cur.model_id).strip() != card.model_id.strip()):
            return
    if card.api_type in _IMAGE_GEN_PROTOCOLS:
        if slot == "imageGen":
            profile.image_gen.enabled = True
            profile.image_gen.api_type = card.api_type
            profile.image_gen.base_url = card.base_url
            profile.image_gen.model_id = card.model_id
        return
    if slot == "primary":
        profile.provider.api_type = card.api_type
        profile.provider.base_url = card.base_url
        profile.provider.model_id = card.model_id
        return
    if slot == "chat":
        if profile.chat_subagent_provider is None:
            profile.chat_subagent_provider = ProviderConfig(
                id="chat",
                api_type=card.api_type,
                base_url=card.base_url,
                model_id=card.model_id,
                max_output_tokens=card.max_output_tokens,
            )
        else:
            profile.chat_subagent_provider.api_type = card.api_type
            profile.chat_subagent_provider.base_url = card.base_url
            profile.chat_subagent_provider.model_id = card.model_id
        profile.chat_subagent_model = card.model_id
        return
    if slot in ("U1", "U2", "U3", "U4", "U5"):
        ov = profile.unit_model_overrides.get(slot)  # type: ignore[arg-type]
        if ov is None:
            profile.unit_model_overrides[slot] = ProviderConfig(  # type: ignore[index]
                id=slot.lower(),
                api_type=card.api_type,
                base_url=card.base_url,
                model_id=card.model_id,
                max_output_tokens=card.max_output_tokens,
            )
        else:
            ov.api_type = card.api_type
            ov.base_url = card.base_url
            ov.model_id = card.model_id
        return
    if slot in ("artist_1", "artist_2", "artist_3", "artist_4"):
        ov = profile.figure_artist_overrides.get(slot)
        if ov is None:
            profile.figure_artist_overrides[slot] = ProviderConfig(
                id=slot,
                api_type=card.api_type,
                base_url=card.base_url,
                model_id=card.model_id,
                max_output_tokens=card.max_output_tokens,
            )
        else:
            ov.api_type = card.api_type
            ov.base_url = card.base_url
            ov.model_id = card.model_id
        return
    if slot == "vision":
        profile.vision.enabled = True
        profile.vision.use_primary_provider = False
        profile.vision.api_type = card.api_type
        profile.vision.base_url = card.base_url
        profile.vision.model_id = card.model_id
        return
    if slot == "visionSecondary":
        profile.vision.secondary_api_type = card.api_type
        profile.vision.secondary_base_url = card.base_url
        profile.vision.secondary_model_id = card.model_id


def hydrate_slot_card_capabilities(paths: AppPaths, profile: ModelProfile) -> ModelProfile:
    """Return a copy of profile enriched with capability/effort-mapping metadata from referenced cards."""
    slot_refs = getattr(profile, "slot_card_ids", None) or {}
    if not slot_refs or not paths.model_cards_file.is_file():
        return profile
    store = load_model_cards_store(paths)
    by_id = {c.id: c for c in store.cards}
    enriched = profile.model_copy(deep=True)
    for slot, raw_cid in slot_refs.items():
        card = by_id.get(str(raw_cid or "").strip())
        if card is None:
            continue
        _apply_card_endpoint_to_profile_slot(enriched, slot, card, preserve_explicit=False)
        if card.api_type in _IMAGE_GEN_PROTOCOLS:
            continue
        if slot == "primary":
            if card.supported_levels_override and not enriched.provider.supported_levels_override:
                enriched.provider.supported_levels_override = list(card.supported_levels_override)
            if card.effort_mapping and not enriched.provider.effort_mapping:
                enriched.provider.effort_mapping = dict(card.effort_mapping)
        elif slot == "chat":
            if enriched.chat_subagent_provider is None:
                enriched.chat_subagent_provider = ProviderConfig(
                    id="chat",
                    api_type=card.api_type,
                    base_url=card.base_url,
                    model_id=card.model_id,
                    max_output_tokens=card.max_output_tokens,
                )
            if card.supported_levels_override and not enriched.chat_subagent_provider.supported_levels_override:
                enriched.chat_subagent_provider.supported_levels_override = list(card.supported_levels_override)
            if card.effort_mapping and not enriched.chat_subagent_provider.effort_mapping:
                enriched.chat_subagent_provider.effort_mapping = dict(card.effort_mapping)
        elif slot in ("U1", "U2", "U3", "U4", "U5"):
            ov = enriched.unit_model_overrides.get(slot)  # type: ignore[arg-type]
            if ov is None:
                ov = ProviderConfig(
                    id=slot.lower(),
                    api_type=card.api_type,
                    base_url=card.base_url,
                    model_id=card.model_id,
                    max_output_tokens=card.max_output_tokens,
                )
                enriched.unit_model_overrides[slot] = ov  # type: ignore[index]
            if card.supported_levels_override and not ov.supported_levels_override:
                ov.supported_levels_override = list(card.supported_levels_override)
            if card.effort_mapping and not ov.effort_mapping:
                ov.effort_mapping = dict(card.effort_mapping)
        elif slot in ("artist_1", "artist_2", "artist_3", "artist_4"):
            ov = enriched.figure_artist_overrides.get(slot)
            if ov is None:
                ov = ProviderConfig(
                    id=slot,
                    api_type=card.api_type,
                    base_url=card.base_url,
                    model_id=card.model_id,
                    max_output_tokens=card.max_output_tokens,
                )
                enriched.figure_artist_overrides[slot] = ov
            if card.supported_levels_override and not ov.supported_levels_override:
                ov.supported_levels_override = list(card.supported_levels_override)
            if card.effort_mapping and not ov.effort_mapping:
                ov.effort_mapping = dict(card.effort_mapping)
    enriched.slot_card_ids = {
        slot: str(raw_cid).strip()
        for slot, raw_cid in slot_refs.items()
        if str(raw_cid or "").strip() in by_id
    }
    return enriched


def resolve_slot_cards_for_profile_save(
    paths: AppPaths,
    profile: ModelProfile,
    *,
    supplied_primary_key: str,
    route_api_keys: dict[str, str],
    extra_secrets: dict[str, str],
) -> tuple[str, dict[str, str], dict[str, str]]:
    """Hydrate missing route/vision credentials and capability overrides from referenced saved cards."""
    slot_refs = dict(getattr(profile, "slot_card_ids", None) or {})
    if not slot_refs:
        return supplied_primary_key, route_api_keys, extra_secrets

    store = load_model_cards_store(paths)
    by_id = {c.id: c for c in store.cards}
    next_primary = supplied_primary_key
    next_routes = dict(route_api_keys)
    next_extra = dict(extra_secrets)

    valid_refs: dict[str, str] = {}
    for slot, raw_cid in slot_refs.items():
        cid = str(raw_cid or "").strip()
        if not cid or cid not in by_id:
            continue
        card = by_id[cid]
        card_key, card_bound = read_card_credential(paths, card, required=False)
        valid_refs[slot] = cid
        _apply_card_endpoint_to_profile_slot(profile, slot, card, preserve_explicit=True)
        card_scope = credential_scope(card.api_type, card.base_url)

        if slot == "primary":
            if not next_primary and card_bound and credential_scope(profile.provider.api_type, profile.provider.base_url) == card_scope:
                next_primary = card_key
            if card.supported_levels_override and not profile.provider.supported_levels_override:
                profile.provider.supported_levels_override = list(card.supported_levels_override)
            if card.effort_mapping and not profile.provider.effort_mapping:
                profile.provider.effort_mapping = dict(card.effort_mapping)
        elif slot == "chat":
            prov = effective_slot_provider(profile, "chat")
            if not next_routes.get("chat") and card_bound and credential_scope(prov.api_type, prov.base_url) == card_scope:
                next_routes["chat"] = card_key
            if profile.chat_subagent_provider is not None:
                if card.supported_levels_override and not profile.chat_subagent_provider.supported_levels_override:
                    profile.chat_subagent_provider.supported_levels_override = list(card.supported_levels_override)
                if card.effort_mapping and not profile.chat_subagent_provider.effort_mapping:
                    profile.chat_subagent_provider.effort_mapping = dict(card.effort_mapping)
        elif slot in ("U1", "U2", "U3", "U4", "U5"):
            prov = effective_slot_provider(profile, slot)
            if not next_routes.get(slot) and card_bound and credential_scope(prov.api_type, prov.base_url) == card_scope:
                next_routes[slot] = card_key
            ov = profile.unit_model_overrides.get(slot)  # type: ignore[arg-type]
            if ov is not None:
                if card.supported_levels_override and not ov.supported_levels_override:
                    ov.supported_levels_override = list(card.supported_levels_override)
                if card.effort_mapping and not ov.effort_mapping:
                    ov.effort_mapping = dict(card.effort_mapping)
        elif slot in ("artist_1", "artist_2", "artist_3", "artist_4"):
            prov = effective_slot_provider(profile, slot)
            if not next_routes.get(slot) and card_bound and credential_scope(prov.api_type, prov.base_url) == card_scope:
                next_routes[slot] = card_key
            ov = profile.figure_artist_overrides.get(slot)
            if ov is not None:
                if card.supported_levels_override and not ov.supported_levels_override:
                    ov.supported_levels_override = list(card.supported_levels_override)
                if card.effort_mapping and not ov.effort_mapping:
                    ov.effort_mapping = dict(card.effort_mapping)
        elif slot == "vision":
            if (
                not profile.vision.use_primary_provider
                and not next_extra.get("VISION_API_KEY")
                and card_bound
                and profile.vision.base_url.strip()
                and credential_scope(profile.vision.api_type or "openai-chat-completions", profile.vision.base_url) == card_scope
            ):
                next_extra["VISION_API_KEY"] = card_key
        elif slot == "visionSecondary":
            if (
                not next_extra.get("VISION_SECONDARY_API_KEY")
                and card_bound
                and profile.vision.secondary_base_url.strip()
                and credential_scope(
                    profile.vision.secondary_api_type or "openai-chat-completions",
                    profile.vision.secondary_base_url,
                )
                == card_scope
            ):
                next_extra["VISION_SECONDARY_API_KEY"] = card_key

        elif slot == "imageGen":
            if (
                profile.image_gen.enabled
                and not next_extra.get("IMAGE_GEN_API_KEY")
                and card_bound
                and profile.image_gen.base_url.strip()
                and credential_scope(profile.image_gen.api_type, profile.image_gen.base_url) == card_scope
            ):
                next_extra["IMAGE_GEN_API_KEY"] = card_key

    profile.slot_card_ids = valid_refs
    # Keep vision key readable if already saved
    if not next_extra.get("VISION_API_KEY") and not profile.vision.use_primary_provider:
        existing_vis = read_env_value("VISION_API_KEY", paths.env_file, fallback_environ=False)
        if existing_vis:
            _ = existing_vis
    return next_primary, next_routes, next_extra
