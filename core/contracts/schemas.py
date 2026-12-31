"""Frozen Pydantic v2 data contracts shared across runner, context, orchestrator, MCP, and API."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

UnitId = Literal["U1", "U2", "U3", "U4", "U5"]
EffortLevel = Literal["disabled", "enabled", "low", "medium", "high", "xhigh", "max"]
EffortMappingStrategy = Literal["quality_first", "cost_first"]
ApiType = Literal[
    "anthropic-messages",
    "openai-chat-completions",
    "openai-responses",
    "google-generative-ai",
    "google-interactions",
]
ImageGenApiType = Literal["openai-images", "google-gemini-image"]
CardApiType = Literal[
    "anthropic-messages",
    "openai-chat-completions",
    "openai-responses",
    "google-generative-ai",
    "google-interactions",
    "openai-images",
    "google-gemini-image",
]
CardKind = Literal["general", "image_gen"]
ContextWindowPreset = Literal["500k", "1m", "model_default"]
CompactMode = Literal["live_plus_hard", "native", "off"]
AIStatementMode = Literal["in_paper", "standalone_pdf", "both"]
ConfirmMode = Literal["manual", "auto"]
WorkspaceCategory = Literal["competition", "academic", "research"]
CacheStatus = Literal["reported", "unknown"]

RECOMMENDED_EFFORT_BY_UNIT: dict[str, EffortLevel] = {
    "U1": "high",
    "U2": "max",
    "U3": "high",
    "U4": "medium",
    "U5": "medium",
}

RECOMMENDED_EFFORT_BY_ROLE: dict[str, EffortLevel] = {
    "U1:literature_scout": "low",
    "U2:judge": "high",
    "U3:judge": "high",
    "U5:judge_wave1": "high",
    "U5:judge_wave2": "medium",
    "U5:layout": "low",
}

HARD_THRESHOLD_500K = 450_000
HARD_THRESHOLD_1M = 550_000
PRESET_WINDOWS: dict[ContextWindowPreset, int] = {"500k": 500_000, "1m": 1_000_000}
COMPACT_BUFFER_TOKENS = 13_000
MIN_OUTPUT_RESERVE_TOKENS = 21_000
OUTPUT_RESERVE_RATIO = 0.08


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).isoformat()


def compute_output_reserve(window_tokens: int, max_output_tokens: int) -> int:
    """Compute output token reserve matching the runtime compaction policy."""
    ratio_reserve = math.floor(window_tokens * OUTPUT_RESERVE_RATIO)
    return min(max_output_tokens, max(MIN_OUTPUT_RESERVE_TOKENS, ratio_reserve))


def compute_hard_threshold(
    preset: ContextWindowPreset,
    physical_window_tokens: int,
    max_output_tokens: int = 32_768,
) -> int:
    """Return the preset ceiling within the input budget, or zero if no budget remains."""
    window = min(physical_window_tokens, PRESET_WINDOWS.get(preset, physical_window_tokens))
    reserve = compute_output_reserve(window, max_output_tokens)
    ceiling = HARD_THRESHOLD_500K if preset == "500k" else HARD_THRESHOLD_1M
    return max(0, min(ceiling, window - reserve - COMPACT_BUFFER_TOKENS))


def compute_stock_virtual_window(
    preset: ContextWindowPreset,
    physical_window_tokens: int,
    max_output_tokens: int = 32_768,
) -> int:
    """Compute the virtual contextWindow passed to stock ZCode so compaction hits 450K/550K."""
    if preset == "500k":
        return min(physical_window_tokens, PRESET_WINDOWS[preset])
    target_550k = preset == "1m" or physical_window_tokens > 600_000
    if not target_550k:
        return physical_window_tokens
    target_plus_buffer = HARD_THRESHOLD_1M + COMPACT_BUFFER_TOKENS
    # Threshold where maxOutput equals 8% of virtual window: floor(W * 0.08) == maxOutput
    ratio_crossover = math.floor(target_plus_buffer / (1.0 - OUTPUT_RESERVE_RATIO) * OUTPUT_RESERVE_RATIO)
    if max_output_tokens <= ratio_crossover:
        return min(physical_window_tokens, target_plus_buffer + max_output_tokens)
    return min(physical_window_tokens, math.ceil(target_plus_buffer / (1.0 - OUTPUT_RESERVE_RATIO)))


class ContestProfile(BaseModel):
    """Self-contained specification for one mathematical modeling contest package."""

    contest_id: str
    name: str
    lang: Literal["zh", "en"]
    page_width_mm: float = Field(gt=50.0, le=300.0)
    page_limit: int = Field(gt=0, le=100)
    ai_statement_mode: AIStatementMode
    code_comment_lang: Literal["zh", "en"]
    category: WorkspaceCategory = "competition"
    delivery_allowlist: list[str] = Field(default_factory=list)


class RawDataFileEntry(BaseModel):
    """Immutable raw problem attachment recorded at workspace creation."""

    relative_path: str
    size_bytes: int = Field(ge=0)
    sha256: str


class AppSettings(BaseModel):
    """Application-level workspace defaults stored in config/app_settings.json."""

    schema_version: int = 1
    default_output_dir: str = ""
    default_contest: str = "mcm"
    default_confirm_mode: ConfirmMode = "manual"


class ProjectMeta(BaseModel):
    """Top-level workspace metadata stored in .workspace/project.json."""

    schema_version: int = 1
    project_id: str
    name: str
    contest: str
    category: WorkspaceCategory = "competition"
    u1_confirm_mode: ConfirmMode = "manual"
    output_dir: str = ""
    status: Literal["created", "running", "paused", "completed", "failed"] = "created"
    current_unit: UnitId | None = None
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)
    raw_data_manifest: list[RawDataFileEntry] = Field(default_factory=list)
    contest_profile: ContestProfile | None = None
    latex_packages: list[str] = Field(default_factory=list)
    team_number: str = ""


class ProviderConfig(BaseModel):
    """Primary or per-unit LLM provider endpoint specification without plaintext keys."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = "primary"
    api_type: ApiType = Field(default="anthropic-messages", alias="apiType")
    base_url: str = Field(default="", alias="baseUrl")
    model_id: str = Field(default="", alias="modelId")
    max_output_tokens: int = Field(default=32_768, ge=1024, alias="maxOutputTokens")
    supported_levels_override: list[str] = Field(default_factory=list, alias="supportedLevelsOverride")
    effort_mapping: dict[str, EffortLevel] = Field(default_factory=dict, alias="effortMapping")


class ModelCard(BaseModel):
    """Reusable saved model card binding endpoint, model ID, and card kind (API key stored only in .env)."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    name: str
    card_kind: CardKind = Field(default="general", alias="cardKind")
    api_type: CardApiType = Field(default="anthropic-messages", alias="apiType")
    base_url: str = Field(default="", alias="baseUrl")
    model_id: str = Field(default="", alias="modelId")
    max_output_tokens: int = Field(default=32_768, ge=1024, alias="maxOutputTokens")
    context_window_preset: ContextWindowPreset = Field(default="500k", alias="contextWindowPreset")
    supported_levels_override: list[str] = Field(default_factory=list, alias="supportedLevelsOverride")
    effort_mapping: dict[str, EffortLevel] = Field(default_factory=dict, alias="effortMapping")
    fetched_models: list[str] = Field(default_factory=list, alias="fetchedModels")
    created_at: str = Field(default_factory=utc_now_iso, alias="createdAt")
    updated_at: str = Field(default_factory=utc_now_iso, alias="updatedAt")


class ModelCardStore(BaseModel):
    """Container persisted to config/model_cards.json without secrets."""

    model_config = ConfigDict(populate_by_name=True)

    schema_version: int = Field(default=1, alias="schemaVersion")
    cards: list[ModelCard] = Field(default_factory=list)


class EffortConfig(BaseModel):
    """Configurable per-unit and per-role reasoning effort settings."""

    model_config = ConfigDict(populate_by_name=True)

    effort_preset: Literal["recommended", "custom"] = Field(default="recommended", alias="effortPreset")
    effort_mapping_strategy: EffortMappingStrategy = Field(
        default="quality_first",
        alias="effortMappingStrategy",
    )
    effort_mapping: dict[str, EffortLevel] = Field(default_factory=dict, alias="effortMapping")
    slot_card_ids: dict[str, str] = Field(default_factory=dict, alias="slotCardIds")
    effort_by_unit: dict[UnitId, EffortLevel] = Field(
        default_factory=lambda: dict(RECOMMENDED_EFFORT_BY_UNIT),  # type: ignore[arg-type]
        alias="effortByUnit",
    )
    effort_overrides_by_role: dict[str, EffortLevel] = Field(
        default_factory=lambda: dict(RECOMMENDED_EFFORT_BY_ROLE),
        alias="effortOverridesByRole",
    )


class EffortResolution(BaseModel):
    """Resolved reasoning effort for a unit or role against the active model capabilities."""

    target: str
    recommended: EffortLevel
    configured: EffortLevel
    effective: EffortLevel
    supported_levels: list[str]
    mapped: bool = False
    note: str = ""


class CompactUserSettings(BaseModel):
    """User-facing compaction switches without custom hard-threshold overrides."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    enabled: bool = True
    mode: CompactMode = "live_plus_hard"
    live_cut_min_tokens: int | None = Field(default=None, ge=1_000, alias="liveCutMinTokens")
    keep_rounds: int = Field(default=3, ge=1, le=20, alias="keepRounds")
    pointer_tokens: int = Field(default=32_000, ge=2_000, alias="pointerTokens")


class CompactRuntimeConfig(BaseModel):
    """Materialized compaction configuration passed into zcode-nma.cjs."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = True
    mode: CompactMode = "live_plus_hard"
    hard_threshold_tokens: int | None = Field(default=HARD_THRESHOLD_500K, gt=0, alias="hardThresholdTokens")
    live_cut_min_tokens: int = Field(default=32_000, ge=1_000, alias="liveCutMinTokens")
    keep_rounds: int = Field(default=3, ge=1, le=20, alias="keepRounds")
    pointer_tokens: int = Field(default=32_000, ge=2_000, alias="pointerTokens")
    shadow_dir: str = Field(default="", alias="shadowDir")
    pin_anchors_file: str = Field(default="", alias="pinAnchorsFile")


class VisionConfig(BaseModel):
    """Vision inspection model settings."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = True
    use_primary_provider: bool = Field(default=True, alias="usePrimaryProvider")
    api_type: str = Field(default="", alias="apiType")
    base_url: str = Field(default="", alias="baseUrl")
    model_id: str = Field(default="", alias="modelId")
    secondary_api_type: str = Field(default="", alias="secondaryApiType")
    secondary_base_url: str = Field(default="", alias="secondaryBaseUrl")
    secondary_model_id: str = Field(default="", alias="secondaryModelId")


class ImageGenConfig(BaseModel):
    """Optional micro-illustration image generation endpoint settings."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = False
    api_type: Literal["openai-images", "google-gemini-image"] = Field(default="openai-images", alias="apiType")
    base_url: str = Field(default="", alias="baseUrl")
    model_id: str = Field(default="", alias="modelId")


class ProxyConfig(BaseModel):
    """Outbound HTTP proxy policy settings."""

    model_config = ConfigDict(populate_by_name=True)

    mode: Literal["system", "direct", "custom"] = "system"
    http_proxy: str = Field(default="", alias="httpProxy")
    https_proxy: str = Field(default="", alias="httpsProxy")
    no_proxy: str = Field(default="127.0.0.1,localhost", alias="noProxy")


class ModelProfile(BaseModel):
    """Application model routing, effort, compaction, vision, and proxy profile."""

    model_config = ConfigDict(populate_by_name=True)

    schema_version: int = Field(default=1, alias="schemaVersion")
    provider: ProviderConfig = Field(default_factory=ProviderConfig)
    context_window_preset: ContextWindowPreset = Field(default="500k", alias="contextWindowPreset")
    effort_preset: Literal["recommended", "custom"] = Field(default="recommended", alias="effortPreset")
    effort_mapping_strategy: EffortMappingStrategy = Field(
        default="quality_first",
        alias="effortMappingStrategy",
    )
    effort_mapping: dict[str, EffortLevel] = Field(default_factory=dict, alias="effortMapping")
    slot_card_ids: dict[str, str] = Field(default_factory=dict, alias="slotCardIds")
    effort_by_unit: dict[UnitId, EffortLevel] = Field(
        default_factory=lambda: dict(RECOMMENDED_EFFORT_BY_UNIT),  # type: ignore[arg-type]
        alias="effortByUnit",
    )
    effort_overrides_by_role: dict[str, EffortLevel] = Field(
        default_factory=lambda: dict(RECOMMENDED_EFFORT_BY_ROLE),
        alias="effortOverridesByRole",
    )
    unit_model_overrides: dict[UnitId, ProviderConfig] = Field(
        default_factory=dict,
        alias="unitModelOverrides",
    )
    figure_artist_overrides: dict[str, ProviderConfig] = Field(
        default_factory=dict,
        alias="figureArtistOverrides",
    )
    chat_subagent_model: str = Field(default="", alias="chatSubagentModel")
    chat_subagent_effort: EffortLevel = Field(default="medium", alias="chatSubagentEffort")
    chat_subagent_provider: ProviderConfig | None = Field(default=None, alias="chatSubagentProvider")
    compact: CompactUserSettings = Field(default_factory=CompactUserSettings)
    vision: VisionConfig = Field(default_factory=VisionConfig)
    image_gen: ImageGenConfig = Field(default_factory=ImageGenConfig, alias="imageGen")
    proxy: ProxyConfig = Field(default_factory=ProxyConfig)


class CacheAlert(BaseModel):
    """Automated red or yellow cache health diagnostic alert."""

    code: Literal["cache_not_effective", "ttl_expired_drop", "live_cut_prefix_regression", "cache_counter_pattern"]
    severity: Literal["red", "yellow"]
    message: str
    step_index: int = Field(ge=0)
    session_id: str = ""
    unit: str = ""
    timestamp: str = Field(default_factory=utc_now_iso)
    details: dict[str, Any] = Field(default_factory=dict)


class TelemetryStep(BaseModel):
    """Single execution or compaction telemetry record stored in telemetry/steps.jsonl."""

    timestamp: str = Field(default_factory=utc_now_iso)
    project_id: str
    unit: str
    role: str = "primary"
    session_id: str = ""
    step_index: int = Field(default=0, ge=0)
    event_kind: Literal[
        "model_step", "compact_live_cut", "compact_hard", "compact_hard_failed", "keepalive", "resume",
    ] = "model_step"
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    cache_read_tokens: int = Field(default=0, ge=0)
    cache_write_tokens: int = Field(default=0, ge=0)
    uncached_input_tokens: int = Field(default=0, ge=0)
    cache_status: CacheStatus = "unknown"
    cache_hit_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    context_used: int = Field(default=0, ge=0)
    hard_threshold: int = Field(default=HARD_THRESHOLD_500K, ge=0)
    physical_window: int = Field(default=500_000, ge=0)
    cost_usd: float = Field(default=0.0, ge=0.0)
    cache_saved_usd: float = Field(default=0.0, ge=0.0)
    model_id: str = ""
    pricing_known: bool | None = None
    compact_kind: Literal["live_cut", "hard"] | None = None
    live_cut_skip_reason: str = ""
    live_cut_estimate_tokens: int = Field(default=0, ge=0)
    live_cut_provider_tokens: int = Field(default=0, ge=0)
    tokens_saved: int = Field(default=0, ge=0)
    pre_tokens: int = Field(default=0, ge=0)
    post_tokens: int = Field(default=0, ge=0)
    floor_index: int | None = None
    shadow_file: str = ""
    elapsed_s: float = Field(default=0.0, ge=0.0)

    @model_validator(mode="after")
    def _enforce_billing_invariants(self) -> TelemetryStep:
        # AI SDK v6 input_tokens already includes cache_read and cache_write; avoid double counting.
        self.uncached_input_tokens = max(
            0,
            self.input_tokens - self.cache_read_tokens - self.cache_write_tokens,
        )
        if self.cache_status == "reported" and self.input_tokens > 0:
            self.cache_hit_rate = min(1.0, max(0.0, self.cache_read_tokens / self.input_tokens))
        elif self.cache_status == "unknown":
            self.cache_hit_rate = None
        return self


class DepNode(BaseModel):
    """Single node inside .workspace/dep_graph.json with work-relative artifact paths."""

    paths: list[str] = Field(default_factory=list)
    src: str = ""
    hash: str = ""
    deps: list[str] = Field(default_factory=list)
    locked: bool = False


class DepGraph(BaseModel):
    """Dependency graph tracking shared roots and per-question artifacts."""

    schema_version: int = 2
    nodes: dict[str, DepNode] = Field(default_factory=dict)


class DecisionEntry(BaseModel):
    """Single user confirmation or intervention record."""

    id: str
    unit: str
    scope: list[str] = Field(default_factory=list)
    type: Literal["confirmation", "intervention", "figure_override", "patch"] = "intervention"
    user_raw_text: str
    accepted: list[str] = Field(default_factory=list)
    rejected: list[str] = Field(default_factory=list)
    timestamp: str = Field(default_factory=utc_now_iso)
    reference_id: str = ""


class DecisionsLedger(BaseModel):
    """Persistent accepted/rejected user decisions stored in .workspace/decisions.json."""

    schema_version: int = 1
    entries: list[DecisionEntry] = Field(default_factory=list)


class PinAnchors(BaseModel):
    """Five non-compactable anchor groups shared with the runtime compaction engine."""

    schema_version: int = 1
    updated_at: str = Field(default_factory=utc_now_iso)
    task_contract_numbers: list[str] = Field(default_factory=list)
    user_decisions_rejected: list[str] = Field(default_factory=list)
    active_repair_ticket: list[str] = Field(default_factory=list)
    current_scope_allowlist: list[str] = Field(default_factory=list)
    artifact_manifest_head: list[str] = Field(default_factory=list)


class SessionRecord(BaseModel):
    """Tracked runtime session state stored in .workspace/session_registry.json."""

    agent_id: str
    session_id: str
    unit: str
    role: str = "primary"
    target_artifact: str = ""
    status: Literal["running", "idle", "completed", "failed", "handed_off"] = "idle"
    context_used: int = Field(default=0, ge=0)
    hard_threshold: int = Field(default=HARD_THRESHOLD_500K, ge=0)
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class SessionRegistryData(BaseModel):
    """Container for all agent sessions inside one workspace."""

    schema_version: int = 1
    sessions: dict[str, SessionRecord] = Field(default_factory=dict)


class RepairIssue(BaseModel):
    """Structured issue item attached to a repair ticket or multimodal message."""

    code: str = ""
    location: str = ""
    severity: Literal["blocker", "major", "minor", "advisory"] = "major"
    description: str
    suggestion: str = ""


class RepairTicket(BaseModel):
    """Targeted repair order dispatched from a gate or reviewer to an active or resumable agent."""

    ticket_id: str
    source_unit: str
    target_unit: str
    target_session_id: str = ""
    target_files: list[str] = Field(default_factory=list)
    summary: str
    issues: list[RepairIssue] = Field(default_factory=list)
    image_paths: list[str] = Field(default_factory=list)
    round_index: int = Field(default=1, ge=1)
    max_rounds: int = Field(default=0, ge=0)
    status: Literal["open", "in_progress", "resolved", "escalated"] = "open"
    created_at: str = Field(default_factory=utc_now_iso)


class BusMessage(BaseModel):
    """Structured multimodal message routed between agents through message_bus."""

    message_id: str
    sender_agent: str
    recipient_agent: str
    unit: str
    kind: Literal["repair_ticket", "figure_feedback", "user_intervention", "heartbeat", "status"]
    payload: dict[str, Any] = Field(default_factory=dict)
    attachments: list[str] = Field(default_factory=list)
    round_index: int = Field(default=1, ge=1)
    max_rounds: int = Field(default=0, ge=0)
    created_at: str = Field(default_factory=utc_now_iso)
    consumed: bool = False


class FigureRecord(BaseModel):
    """Metadata and inspection verdict for one figure in work/figures/registry.json."""

    fig_id: str
    track: Literal["html_katex", "matplotlib", "physical3d", "spec_ai", "tikz", "mechanism"]
    title: str
    section: str = ""
    placement: Literal["main", "appendix", ""] = ""
    src_path: str = ""
    pdf_path: str = ""
    png_path: str = ""
    template_id: str = ""
    palette: str = ""
    width_mm: float = Field(default=0.0, ge=0.0)
    min_font_pt: float = Field(default=0.0, ge=0.0)
    vision_exit_code: int | None = None
    vision_sha256: str = ""
    caption: str = ""
    status: Literal["draft", "checked", "approved", "failed"] = "draft"
    updated_at: str = Field(default_factory=utc_now_iso)


class LiteratureEntry(BaseModel):
    """Verified bibliographic record stored in work/reports/LITERATURE_LEDGER.json."""

    cite_key: str
    title: str
    authors: list[str] = Field(default_factory=list)
    year: int | None = None
    venue: str = ""
    doi: str = ""
    url: str = ""
    lang: Literal["zh", "en", "other"] = "en"
    source: str = ""
    verified: bool = False
    retracted: bool = False
    bibtex: str = ""
    bibitem: str = ""
    summary: str = ""
