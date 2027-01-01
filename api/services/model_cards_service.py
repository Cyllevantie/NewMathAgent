"""Reusable model card store (API endpoint + model + effort mapping, with scoped keys kept solely in .env)."""

from __future__ import annotations

from dataclasses import dataclass
import json
import logging
from pathlib import Path
import stat
import threading
import uuid
from typing import Any, Literal
from urllib.parse import urlparse

from api.local_access import validate_provider_url
from api.services.env_store import delete_secrets, mask_secret, read_secret_with_origin, write_secrets
from api.services.profile_transaction import (
    save_profile_transaction,
    sync_workspace_card_profile_transaction,
)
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
from core.contracts.state_io import (
    CorruptStateFileError,
    atomic_write_bytes,
    backup_corrupt_file,
    load_validated_json,
    save_validated_json,
)
from core.runner.profile_router import (
    load_model_profile,
    resolve_model_capabilities,
)
from core.runner.provider_credentials import card_env_var_names, vision_env_var_names
from core.workspace.paths import WorkspacePaths
from lib.utils.env_file import read_env_pair, upsert_env_file

logger = logging.getLogger(__name__)
_CARDS_LOCK = threading.RLock()

_VALID_EFFORTS: set[str] = {"disabled", "enabled", "low", "medium", "high", "xhigh", "max"}


@dataclass(frozen=True)
class _SlotSpec:
    """Declarative descriptor for one ModelProfile slot bound to a reusable model card."""

    slot: str
    kind: Literal["primary", "chat", "unit", "artist", "vision", "vision_secondary"]
    provider_id: str = ""
    extra_secret_key: str = ""


_SLOT_SPEC_LIST: tuple[_SlotSpec, ...] = (
    _SlotSpec("primary", "primary", provider_id="primary"),
    _SlotSpec("chat", "chat", provider_id="chat"),
    _SlotSpec("U1", "unit", provider_id="u1"),
    _SlotSpec("U2", "unit", provider_id="u2"),
    _SlotSpec("U3", "unit", provider_id="u3"),
    _SlotSpec("U4", "unit", provider_id="u4"),
    _SlotSpec("U5", "unit", provider_id="u5"),
    _SlotSpec("artist_1", "artist", provider_id="artist_1"),
    _SlotSpec("artist_2", "artist", provider_id="artist_2"),
    _SlotSpec("artist_3", "artist", provider_id="artist_3"),
    _SlotSpec("artist_4", "artist", provider_id="artist_4"),
    _SlotSpec("vision", "vision", extra_secret_key="VISION_API_KEY"),
    _SlotSpec("visionSecondary", "vision_secondary", extra_secret_key="VISION_SECONDARY_API_KEY"),
)
_SLOT_SPECS: dict[str, _SlotSpec] = {spec.slot: spec for spec in _SLOT_SPEC_LIST}
_ALL_PROFILE_SLOTS: tuple[str, ...] = tuple(spec.slot for spec in _SLOT_SPEC_LIST)


def _get_slot_provider_cfg(profile: ModelProfile, spec: _SlotSpec) -> ProviderConfig | None:
    if spec.kind == "primary":
        return profile.provider
    if spec.kind == "chat":
        return profile.chat_subagent_provider
    if spec.kind == "unit":
        return profile.unit_model_overrides.get(spec.slot)  # type: ignore[arg-type]
    if spec.kind == "artist":
        return profile.figure_artist_overrides.get(spec.slot)
    return None


def _set_slot_provider_cfg(profile: ModelProfile, spec: _SlotSpec, prov: ProviderConfig) -> None:
    if spec.kind == "primary":
        profile.provider = prov
    elif spec.kind == "chat":
        profile.chat_subagent_provider = prov
        profile.chat_subagent_model = prov.model_id
    elif spec.kind == "unit":
        profile.unit_model_overrides[spec.slot] = prov  # type: ignore[index]
    elif spec.kind == "artist":
        profile.figure_artist_overrides[spec.slot] = prov


def _card_to_provider_cfg(spec: _SlotSpec, card: ModelCard, *, include_caps: bool = True) -> ProviderConfig:
    return ProviderConfig(
        id=spec.provider_id or spec.slot.lower(),
        api_type=card.api_type,  # type: ignore[arg-type]
        base_url=card.base_url,
        model_id=card.model_id,
        max_output_tokens=card.max_output_tokens,
        supported_levels_override=list(card.supported_levels_override) if include_caps else [],
        effort_mapping=dict(card.effort_mapping) if include_caps else {},
    )


def _slot_endpoint_triple(profile: ModelProfile, slot: str, *, effective: bool = True) -> tuple[str, str, str] | None:
    """Return (api_type, normalized_url_lower, model_id) for any of the 13 slots, or None if inactive/unset."""
    spec = _SLOT_SPECS.get(slot)
    if spec is None:
        return None
    if spec.kind == "vision":
        if effective and not profile.vision.enabled:
            return None
        if effective and profile.vision.use_primary_provider:
            p = profile.provider
            return (p.api_type, _norm_url(p.base_url).lower(), p.model_id.strip())
        return (
            (profile.vision.api_type or "openai-chat-completions").strip(),
            _norm_url(profile.vision.base_url).lower(),
            profile.vision.model_id.strip(),
        )
    if spec.kind == "vision_secondary":
        if effective and (not profile.vision.secondary_model_id.strip() or not profile.vision.secondary_base_url.strip()):
            return None
        return (
            (profile.vision.secondary_api_type or "openai-chat-completions").strip(),
            _norm_url(profile.vision.secondary_base_url).lower(),
            profile.vision.secondary_model_id.strip(),
        )
    if not effective:
        cur = _get_slot_provider_cfg(profile, spec)
        if cur is None:
            return None
        return (cur.api_type, _norm_url(cur.base_url).lower(), cur.model_id.strip())
    if spec.kind == "primary":
        p = profile.provider
        return (p.api_type, _norm_url(p.base_url).lower(), p.model_id.strip())
    if spec.kind == "chat" and not profile.chat_subagent_provider and not profile.chat_subagent_model.strip():
        return None
    if spec.kind == "unit" and spec.slot not in (profile.unit_model_overrides or {}):
        return None
    if spec.kind == "artist" and spec.slot not in (profile.figure_artist_overrides or {}):
        return None
    p = effective_slot_provider(profile, spec.slot)
    return (p.api_type, _norm_url(p.base_url).lower(), p.model_id.strip())


def _fill_missing_card_capabilities(prov: ProviderConfig | None, card: ModelCard) -> None:
    if prov is None:
        return
    if card.supported_levels_override and not prov.supported_levels_override:
        prov.supported_levels_override = list(card.supported_levels_override)
    if card.effort_mapping and not prov.effort_mapping:
        prov.effort_mapping = dict(card.effort_mapping)


def _normalize_card_kind(_card_kind: str | None = None, _api_type: str = "") -> CardKind:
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


def _is_legacy_image_gen_card(card: Any) -> bool:
    if not isinstance(card, dict):
        return False
    api_type = str(card.get("apiType") or card.get("api_type") or "").strip()
    card_kind = str(card.get("cardKind") or card.get("card_kind") or "general").strip()
    return api_type in ("openai-images", "google-gemini-image") or card_kind == "image_gen"


def _snapshot_file(path: Path) -> tuple[bytes, int] | None:
    try:
        return path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
    except FileNotFoundError:
        return None


def _restore_file_best_effort(path: Path, snapshot: tuple[bytes, int] | None) -> None:
    try:
        if snapshot is None:
            path.unlink(missing_ok=True)
            return
        content, mode = snapshot
        atomic_write_bytes(path, content, mode=mode)
    except OSError:
        logger.warning("Failed to restore rollback snapshot for %s", path, exc_info=True)


def load_model_cards_store(paths: AppPaths) -> ModelCardStore:
    """Load config/model_cards.json, migrating legacy removed image_gen cards before validation."""
    if not paths.model_cards_file.is_file():
        return ModelCardStore()
    try:
        raw_text = paths.model_cards_file.read_text(encoding="utf-8-sig")
        raw = json.loads(raw_text)
    except (OSError, ValueError):
        return load_validated_json(paths.model_cards_file, ModelCardStore, default_factory=ModelCardStore)

    if isinstance(raw, dict) and isinstance(raw.get("cards"), list):
        raw_cards = raw["cards"]
        if any(_is_legacy_image_gen_card(c) for c in raw_cards):
            kept = [c for c in raw_cards if not _is_legacy_image_gen_card(c)]
            migrated_payload = dict(raw)
            migrated_payload["cards"] = kept
            try:
                migrated = ModelCardStore.model_validate(migrated_payload)
            except ValueError as exc:
                backup = backup_corrupt_file(paths.model_cards_file)
                logger.exception("Corrupt state file %s (backup=%s)", paths.model_cards_file, backup)
                raise CorruptStateFileError(paths.model_cards_file, backup_path=backup, cause=exc) from exc
            try:
                with _CARDS_LOCK:
                    save_model_cards_store(migrated, paths)
            except OSError:
                logger.warning("Failed to persist migrated model_cards.json without legacy image_gen cards", exc_info=True)
            return migrated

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


def _compute_slot_usage(
    cards: list[ModelCard],
    profile: ModelProfile,
    paths: AppPaths | None = None,
) -> dict[str, list[str]]:
    """Determine which global and per-workspace profile slots are currently served by each card."""
    usage: dict[str, list[str]] = {c.id: [] for c in cards}
    by_id = {c.id: c for c in cards}

    def _match_profile(prof: ModelProfile, *, prefix: str = "") -> None:
        slot_refs = getattr(prof, "slot_card_ids", None) or {}
        for slot in _ALL_PROFILE_SLOTS:
            label = f"{prefix}{slot}"
            explicit_cid = str(slot_refs.get(slot) or "").strip()
            if explicit_cid and explicit_cid in by_id:
                usage[explicit_cid].append(label)
                continue
            triple = _slot_endpoint_triple(prof, slot, effective=True)
            if not triple or not triple[1] or not triple[2]:
                continue
            for c in cards:
                if (c.api_type, _norm_url(c.base_url).lower(), c.model_id.strip()) == triple:
                    usage[c.id].append(label)
                    break

    _match_profile(profile)
    if paths is not None:
        try:
            for ws, ws_profile in _iter_workspace_profiles(paths):
                _match_profile(ws_profile, prefix=f"ws:{ws.root.name}:")
        except Exception:
            logger.debug("Skipping workspace card usage scan", exc_info=True)
    return usage


def _slot_env_binding_for_migration(profile: ModelProfile, slot: str) -> tuple[str, str, str] | None:
    """Return (env_key_name, env_scope_name, scope_value) for migrating a card key into a profile slot."""
    spec = _SLOT_SPECS.get(slot)
    if spec is None:
        return None
    try:
        if spec.kind in ("primary", "chat", "unit", "artist"):
            prov = effective_slot_provider(profile, slot)
            if not prov.base_url.strip():
                return None
            kn, sn = route_env_var_names(slot)
            return kn, sn, credential_scope(prov.api_type, prov.base_url)
        if spec.kind == "vision":
            if getattr(profile.vision, "use_primary_provider", True):
                api_type, base_url = profile.provider.api_type, profile.provider.base_url
            else:
                api_type = profile.vision.api_type or "openai-chat-completions"
                base_url = profile.vision.base_url
            if not str(base_url or "").strip():
                return None
            kn, sn = vision_env_var_names("vision")
            return kn, sn, credential_scope(api_type, base_url)
        if spec.kind == "vision_secondary":
            api_type = profile.vision.secondary_api_type or "openai-chat-completions"
            base_url = profile.vision.secondary_base_url
            if not str(base_url or "").strip():
                return None
            kn, sn = vision_env_var_names("visionSecondary")
            return kn, sn, credential_scope(api_type, base_url)
    except ValueError:
        return None
    return None


def enrich_card(paths: AppPaths, card: ModelCard, used_slots: list[str]) -> dict[str, Any]:
    """Serialize one card with masked key status and resolved model capabilities."""
    key, bound = read_card_credential(paths, card, required=False)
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
    payload["cardKind"] = "general"
    payload.update(
        {
            "apiKeyBound": bound,
            "apiKeyMasked": mask_secret(key) if bound else "",
            "hostLabel": _short_host(card.base_url),
            "usedBySlots": list(used_slots),
            "usedByWorkspaces": [s[3:] for s in used_slots if s.startswith("ws:")],
            "capabilities": caps_dict,
        }
    )
    return payload


def list_cards_payload(paths: AppPaths, profile: ModelProfile) -> dict[str, Any]:
    """List all saved model cards (bootstrapping from currently bound routes once if store absent)."""
    store = _bootstrap_cards_from_profile_if_absent(paths, profile)
    usage = _compute_slot_usage(store.cards, profile, paths=paths)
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
        cards_snapshot = _snapshot_file(paths.model_cards_file)
        env_snapshot = _snapshot_file(paths.env_file)
        try:
            write_secrets({kn: resolved_key, sn: scope}, paths)
            store.cards.append(card)
            save_model_cards_store(store, paths)
        except Exception:
            logger.exception("Model card create failed; restoring model_cards.json and .env snapshots")
            _restore_file_best_effort(paths.env_file, env_snapshot)
            _restore_file_best_effort(paths.model_cards_file, cards_snapshot)
            raise

    profile = load_model_profile(paths)
    usage = _compute_slot_usage(store.cards, profile, paths=paths)
    return {
        "card": enrich_card(paths, card, usage.get(card.id, [])),
        "cards": [enrich_card(paths, c, usage.get(c.id, [])) for c in store.cards],
    }


def _inject_slot_card_key(
    profile: ModelProfile,
    spec: _SlotSpec,
    card: ModelCard,
    card_key: str,
    *,
    route_api_keys: dict[str, str],
    extra_secrets: dict[str, str],
    primary_key_holder: list[str],
    check_scope: bool = False,
) -> None:
    """Inject a card's bound key into the appropriate credential bucket when not already supplied."""
    if not card_key:
        return
    card_scope = credential_scope(card.api_type, card.base_url) if check_scope else ""
    if spec.kind == "primary":
        if primary_key_holder[0]:
            return
        if check_scope and credential_scope(profile.provider.api_type, profile.provider.base_url) != card_scope:
            return
        primary_key_holder[0] = card_key
    elif spec.kind in ("chat", "unit", "artist"):
        if route_api_keys.get(spec.slot):
            return
        if check_scope:
            prov = effective_slot_provider(profile, spec.slot)
            if credential_scope(prov.api_type, prov.base_url) != card_scope:
                return
        route_api_keys[spec.slot] = card_key
    elif spec.kind == "vision":
        if extra_secrets.get(spec.extra_secret_key):
            return
        if check_scope and (
            profile.vision.use_primary_provider
            or not profile.vision.base_url.strip()
            or credential_scope(profile.vision.api_type or "openai-chat-completions", profile.vision.base_url) != card_scope
        ):
            return
        extra_secrets[spec.extra_secret_key] = card_key
    elif spec.kind == "vision_secondary":
        if extra_secrets.get(spec.extra_secret_key):
            return
        if check_scope and (
            not profile.vision.secondary_base_url.strip()
            or credential_scope(
                profile.vision.secondary_api_type or "openai-chat-completions",
                profile.vision.secondary_base_url,
            )
            != card_scope
        ):
            return
        extra_secrets[spec.extra_secret_key] = card_key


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
    spec = _SLOT_SPECS.get(slot)
    if spec is None:
        return
    if spec.kind in ("primary", "chat", "unit", "artist"):
        _set_slot_provider_cfg(profile, spec, _card_to_provider_cfg(spec, card, include_caps=True))
    elif spec.kind == "vision":
        profile.vision.enabled = True
        profile.vision.use_primary_provider = False
        profile.vision.api_type = card.api_type
        profile.vision.base_url = card.base_url
        profile.vision.model_id = card.model_id
    elif spec.kind == "vision_secondary":
        profile.vision.secondary_api_type = card.api_type
        profile.vision.secondary_base_url = card.base_url
        profile.vision.secondary_model_id = card.model_id
    _inject_slot_card_key(
        profile,
        spec,
        card,
        card_key,
        route_api_keys=route_api_keys,
        extra_secrets=extra_secrets,
        primary_key_holder=primary_key_holder,
        check_scope=False,
    )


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
        cards_snapshot = _snapshot_file(paths.model_cards_file)
        env_snapshot = _snapshot_file(paths.env_file)
        profile_snapshot = _snapshot_file(paths.model_profile_file)
        profile_touched = False
        workspace_snapshots: list[tuple[Path, tuple[bytes, int] | None, Path, tuple[bytes, int] | None]] = []
        try:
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
                profile_touched = True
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
                workspace_snapshots.append(
                    (
                        ws.model_profile_json,
                        _snapshot_file(ws.model_profile_json),
                        ws.env_file,
                        _snapshot_file(ws.env_file),
                    )
                )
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
                sync_workspace_card_profile_transaction(
                    ws,
                    ws_profile,
                    ws_primary_holder[0],
                    route_api_keys=ws_route_keys,
                    extra_secrets=ws_extra_secrets,
                )
                synced_workspaces.append(ws.root.name)
        except Exception:
            logger.exception("Model card update failed; restoring model_cards.json, .env, and profile snapshots")
            for ws_prof_path, ws_prof_snap, ws_env_path, ws_env_snap in reversed(workspace_snapshots):
                _restore_file_best_effort(ws_env_path, ws_env_snap)
                _restore_file_best_effort(ws_prof_path, ws_prof_snap)
            if profile_touched:
                _restore_file_best_effort(paths.model_profile_file, profile_snapshot)
            _restore_file_best_effort(paths.env_file, env_snapshot)
            _restore_file_best_effort(paths.model_cards_file, cards_snapshot)
            raise

    refreshed_profile = load_model_profile(paths)
    usage = _compute_slot_usage(store.cards, refreshed_profile, paths=paths)
    return {
        "card": enrich_card(paths, updated, usage.get(updated.id, [])),
        "cards": [enrich_card(paths, c, usage.get(c.id, [])) for c in store.cards],
        "syncedSlots": synced_slots,
        "syncedWorkspaces": synced_workspaces,
    }


def delete_model_card(paths: AppPaths, card_id: str) -> dict[str, Any]:
    """Delete a model card, migrate its bound secret to referencing workspaces, and clear slotCardIds pointers."""
    with _CARDS_LOCK:
        store = load_model_cards_store(paths)
        target = next((c for c in store.cards if c.id == card_id), None)
        if target is None:
            raise KeyError(f"未找到模型卡片: {card_id}")
        kn, sn = card_env_var_names(card_id)
        card_key, card_scope = read_secret_with_origin(kn, sn, paths)
        cards_snapshot = _snapshot_file(paths.model_cards_file)
        env_snapshot = _snapshot_file(paths.env_file)
        profile_snapshot = _snapshot_file(paths.model_profile_file)
        env_touched = False
        profile_touched = False
        workspace_snapshots: list[tuple[Path, tuple[bytes, int] | None, Path, tuple[bytes, int] | None]] = []
        try:
            store.cards = [c for c in store.cards if c.id != card_id]
            save_model_cards_store(store, paths)

            # Migrate card secret into referencing workspace .env files BEFORE clearing pointers and
            # deleting the card's secret from global .env so bound workspaces never lose credentials.
            cleared_workspaces: list[str] = []
            for ws, ws_profile in _iter_workspace_profiles(paths):
                ws_refs = dict(getattr(ws_profile, "slot_card_ids", None) or {})
                ws_affected = [slot for slot, cid in ws_refs.items() if cid == card_id]
                if not ws_affected:
                    continue
                workspace_snapshots.append(
                    (
                        ws.model_profile_json,
                        _snapshot_file(ws.model_profile_json),
                        ws.env_file,
                        _snapshot_file(ws.env_file),
                    )
                )
                ws_env_updates: dict[str, str] = {}
                if card_key and card_scope:
                    for slot in ws_affected:
                        binding = _slot_env_binding_for_migration(ws_profile, slot)
                        if binding is None:
                            continue
                        slot_kn, slot_sn, slot_scope = binding
                        if slot_scope != card_scope:
                            continue
                        existing_ws_k, existing_ws_sc = (
                            read_env_pair(slot_kn, slot_sn, ws.env_file, fallback_environ=False)
                            if ws.env_file.is_file()
                            else ("", "")
                        )
                        if not (existing_ws_k and existing_ws_sc == slot_scope):
                            ws_env_updates[slot_kn] = card_key
                            ws_env_updates[slot_sn] = slot_scope
                if ws_env_updates:
                    upsert_env_file(ws.env_file, ws_env_updates, restrict_permissions=True)
                for slot in ws_affected:
                    ws_refs.pop(slot, None)
                ws_profile.slot_card_ids = ws_refs
                sync_workspace_card_profile_transaction(ws, ws_profile)
                cleared_workspaces.extend(f"{ws.root.name}:{slot}" for slot in ws_affected)

            profile = load_model_profile(paths)
            slot_refs = dict(getattr(profile, "slot_card_ids", None) or {})
            affected = [slot for slot, cid in slot_refs.items() if cid == card_id]
            if affected:
                global_prim = ""
                global_routes: dict[str, str] = {}
                global_extra: dict[str, str] = {}
                if card_key and card_scope:
                    for slot in affected:
                        binding = _slot_env_binding_for_migration(profile, slot)
                        if binding is None:
                            continue
                        slot_kn, slot_sn, slot_scope = binding
                        if slot_scope != card_scope:
                            continue
                        existing_k, existing_sc = read_secret_with_origin(slot_kn, slot_sn, paths)
                        if existing_k and existing_sc == slot_scope:
                            continue
                        spec = _SLOT_SPECS.get(slot)
                        if spec is None:
                            continue
                        if spec.kind == "primary":
                            global_prim = card_key
                        elif spec.kind in ("chat", "unit", "artist"):
                            global_routes[slot] = card_key
                        elif spec.extra_secret_key:
                            global_extra[spec.extra_secret_key] = card_key
                for slot in affected:
                    slot_refs.pop(slot, None)
                profile.slot_card_ids = slot_refs
                profile_touched = True
                env_touched = True
                save_profile_transaction(
                    paths,
                    profile,
                    global_prim,
                    route_api_keys=global_routes,
                    extra_secrets=global_extra,
                )

            env_touched = True
            delete_secrets({kn, sn}, paths)
        except Exception:
            logger.exception("Model card delete failed; restoring model_cards.json, .env, and profile snapshots")
            for ws_prof_path, ws_prof_snap, ws_env_path, ws_env_snap in reversed(workspace_snapshots):
                _restore_file_best_effort(ws_env_path, ws_env_snap)
                _restore_file_best_effort(ws_prof_path, ws_prof_snap)
            if profile_touched:
                _restore_file_best_effort(paths.model_profile_file, profile_snapshot)
            if env_touched:
                _restore_file_best_effort(paths.env_file, env_snapshot)
            _restore_file_best_effort(paths.model_cards_file, cards_snapshot)
            raise

    refreshed_profile = load_model_profile(paths)
    usage = _compute_slot_usage(store.cards, refreshed_profile, paths=paths)
    return {
        "deletedId": card_id,
        "clearedSlots": affected,
        "clearedWorkspaces": cleared_workspaces,
        "cards": [enrich_card(paths, c, usage.get(c.id, [])) for c in store.cards],
    }


def _apply_card_endpoint_to_profile_slot(
    profile: ModelProfile,
    slot: str,
    card: ModelCard,
    *,
    preserve_explicit: bool = False,
) -> None:
    """Align a referenced profile slot endpoint/model with its saved card (unless profile explicitly specifies a different model)."""
    spec = _SLOT_SPECS.get(slot)
    if spec is None:
        return
    if preserve_explicit:
        cur_triple = _slot_endpoint_triple(profile, slot, effective=False)
        if cur_triple is not None and cur_triple[2] and cur_triple[2] != card.model_id.strip():
            return
    if spec.kind in ("primary", "chat", "unit", "artist"):
        existing = _get_slot_provider_cfg(profile, spec)
        if existing is None:
            _set_slot_provider_cfg(profile, spec, _card_to_provider_cfg(spec, card, include_caps=False))
        else:
            existing.api_type = card.api_type  # type: ignore[assignment]
            existing.base_url = card.base_url
            existing.model_id = card.model_id
            if spec.kind == "chat":
                profile.chat_subagent_model = card.model_id
    elif spec.kind == "vision":
        profile.vision.enabled = True
        profile.vision.use_primary_provider = False
        profile.vision.api_type = card.api_type
        profile.vision.base_url = card.base_url
        profile.vision.model_id = card.model_id
    elif spec.kind == "vision_secondary":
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
        spec = _SLOT_SPECS.get(slot)
        if card is None or spec is None:
            continue
        _apply_card_endpoint_to_profile_slot(enriched, slot, card, preserve_explicit=False)
        if spec.kind in ("primary", "chat", "unit", "artist"):
            prov = _get_slot_provider_cfg(enriched, spec)
            if prov is None:
                prov = _card_to_provider_cfg(spec, card, include_caps=False)
                _set_slot_provider_cfg(enriched, spec, prov)
            _fill_missing_card_capabilities(prov, card)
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
    primary_holder = [supplied_primary_key]
    next_routes = dict(route_api_keys)
    next_extra = dict(extra_secrets)

    valid_refs: dict[str, str] = {}
    for slot, raw_cid in slot_refs.items():
        cid = str(raw_cid or "").strip()
        spec = _SLOT_SPECS.get(slot)
        if not cid or cid not in by_id or spec is None:
            continue
        card = by_id[cid]
        card_key, card_bound = read_card_credential(paths, card, required=False)
        valid_refs[slot] = cid
        _apply_card_endpoint_to_profile_slot(profile, slot, card, preserve_explicit=True)
        if card_bound:
            _inject_slot_card_key(
                profile,
                spec,
                card,
                card_key,
                route_api_keys=next_routes,
                extra_secrets=next_extra,
                primary_key_holder=primary_holder,
                check_scope=True,
            )
        if spec.kind in ("primary", "chat", "unit", "artist"):
            _fill_missing_card_capabilities(_get_slot_provider_cfg(profile, spec), card)

    profile.slot_card_ids = valid_refs
    return primary_holder[0], next_routes, next_extra
