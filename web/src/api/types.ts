/** Typed API contracts aligned with FastAPI endpoints. */

export type UnitId = "U1" | "U2" | "U3" | "U4" | "U5";
export type EffortLevel = "disabled" | "enabled" | "low" | "medium" | "high" | "xhigh" | "max";
export type ApiType =
  | "anthropic-messages"
  | "openai-chat-completions"
  | "openai-responses"
  | "google-generative-ai"
  | "google-interactions";
export type ContextWindowPreset = "500k" | "1m" | "model_default";
export type WorkspaceCategory = "competition" | "academic" | "research";
export type ConfirmMode = "manual" | "auto";

export interface HealthInfo {
  status: string;
  engine_mode: "custom" | "stock_fallback";
  engine_source: string;
  has_web_dist: boolean;
}

export interface TelemetryBadge {
  cache_status: "reported" | "unknown";
  weighted_hit_rate: number | null;
  health_lamp: "green" | "yellow" | "red" | "gray";
  step_count: number;
  live_cut_count: number;
  alert_count: number;
}

export interface ContestProfile {
  contest_id: string;
  name: string;
  lang: "zh" | "en";
  page_width_mm: number;
  page_limit: number;
  ai_statement_mode: "in_paper" | "standalone_pdf" | "both";
  code_comment_lang: "zh" | "en";
  category: WorkspaceCategory;
}

export interface WorkspaceItem {
  project_id: string;
  name: string;
  contest: string;
  category: WorkspaceCategory;
  u1_confirm_mode: ConfirmMode;
  status: string;
  current_unit: string;
  created_at: string;
  updated_at: string;
  contest_profile?: ContestProfile;
  telemetry_summary?: TelemetryBadge;
}

export interface WorkspaceListResponse {
  items: WorkspaceItem[];
  counts: {
    all: number;
    competition: number;
    academic: number;
    research: number;
  };
}

export interface DecisionEntry {
  id: string;
  unit: string;
  scope: string[];
  type: string;
  user_raw_text: string;
  accepted: string[];
  rejected: string[];
  timestamp: string;
}

export interface WorkspaceDetailResponse {
  workspace: WorkspaceItem;
  raw_data_integrity: {
    ok: boolean;
    missing: string[];
    tampered: string[];
    extra: string[];
  };
  digests: Record<string, Record<string, unknown> | null>;
  decisions: { entries: DecisionEntry[] };
  telemetry_summary: TelemetryBadge;
}

export interface UnitCheckpoint {
  unit: string;
  status: "pending" | "running" | "paused_confirm" | "passed" | "failed" | "unavailable" | "cancelled";
  gate_verdict: string;
  judge_verdict: string;
  confirm_approved: boolean;
  repair_rounds: number;
  notes: string;
  updated_at: string;
}

export interface WorkflowStatusResponse {
  project_id: string;
  units: Record<string, UnitCheckpoint>;
  running?: boolean;
  confirmation_summary?: string;
  snapshots: Array<{
    patch_id: string;
    label: string;
    created_at: string;
    undone_at?: string;
    files: Array<{ rel_path: string }>;
  }>;
}

export interface CacheBucket {
  cache_status: "reported" | "unknown";
  weighted_hit_rate: number | null;
  health_lamp: "green" | "yellow" | "red" | "gray";
  step_count: number;
  input_tokens: number;
  uncached_input_tokens: number;
  cache_read_tokens: number;
  cache_write_tokens: number;
  output_tokens: number;
  cost_usd: number;
  cache_saved_usd: number;
  context_used: number;
  hard_threshold: number;
  physical_window: number;
  live_cut_count: number;
  live_cut_tokens_saved: number;
  hard_compact_count: number;
}

export interface TelemetryStepRow {
  timestamp: string;
  unit: string;
  role: string;
  session_id: string;
  step_index: number;
  event_kind: "model_step" | "compact_live_cut" | "compact_hard" | "compact_hard_failed" | "keepalive" | "resume";
  live_cut_skip_reason?: string;
  input_tokens: number;
  output_tokens: number;
  cache_read_tokens: number;
  cache_write_tokens: number;
  uncached_input_tokens: number;
  cache_status: "reported" | "unknown";
  cache_hit_rate: number | null;
  context_used: number;
  hard_threshold: number;
  tokens_saved: number;
  pre_tokens: number;
  post_tokens: number;
}

export interface CacheAlertItem {
  code: string;
  severity: "red" | "yellow";
  message: string;
  step_index: number;
  unit: string;
  timestamp: string;
}

export interface CacheTelemetryPayload {
  project_id: string;
  unit_filter: string;
  tier1_global: CacheBucket;
  tier2_by_unit: Record<string, CacheBucket>;
  tier3_steps: TelemetryStepRow[];
  alerts: CacheAlertItem[];
}

export interface ProviderConfig {
  id: string;
  apiType: ApiType;
  baseUrl: string;
  modelId: string;
  contextWindow: number;
  maxOutputTokens: number;
}

export interface EffortResolution {
  target: string;
  recommended: EffortLevel;
  configured: EffortLevel;
  effective: EffortLevel;
  supported_levels: string[];
  mapped: boolean;
  note: string;
}

export interface ModelProfileData {
  schemaVersion: number;
  provider: ProviderConfig;
  contextWindowPreset: ContextWindowPreset;
  effortPreset: string;
  effortByUnit: Record<UnitId, EffortLevel>;
  effortOverridesByRole: Record<string, EffortLevel>;
  unitModelOverrides: Record<string, ProviderConfig>;
  compact: {
    mode: "live_plus_hard" | "native" | "off";
    liveKeepTailMessages: number;
  };
}

export interface ModelProfileResponse {
  profile: ModelProfileData;
  engine_mode: "custom" | "stock_fallback";
  engine_source: string;
  has_api_key: boolean;
  api_key_masked: string;
  api_key_bound: boolean;
  physical_window_tokens: number;
  hard_threshold_tokens: number;
  supported_levels: string[];
  effort_resolutions: Record<string, EffortResolution>;
  recommended_effort_by_unit: Record<UnitId, EffortLevel>;
  recommended_effort_by_role: Record<string, EffortLevel>;
}

export interface DiscoveredModel {
  id: string;
  supported_levels?: string[];
  context_window?: number;
}

export interface ArtifactItem {
  folder: string;
  relative_path: string;
  name: string;
  size_bytes: number;
  ext?: string;
  mtime?: string;
}

export interface ArtifactsResponse {
  project_id: string;
  requires_standalone_ai_statement: boolean;
  folders: string[];
  grouped: Record<string, ArtifactItem[]>;
  items: ArtifactItem[];
}

export interface FigureTemplateItem {
  id: string;
  title?: string;
  name: string;
  category: string;
  section?: string;
  keywords: string[];
  description: string;
  palettes?: string[];
}

export interface FigureRecipeItem {
  id: string;
  title?: string;
  name: string;
  category: string;
  description: string;
  keywords?: string[];
  highlights?: string[];
  code?: string;
}

export interface WorkspaceFigureItem {
  fig_id: string;
  track?: string;
  pdf_path?: string;
  png_path?: string;
  preview_url?: string;
  min_font_pt?: number;
  width_mm?: number;
  status?: string;
  vision_exit_code?: number;
  manual_reviewed?: boolean;
  caption?: string;
  palette?: string;
}

export interface WorkspaceFiguresResponse {
  project_id: string;
  count: number;
  figures: WorkspaceFigureItem[];
}

export interface DoctorCheckItem {
  id: string;
  label: string;
  status: "ok" | "warn" | "fail";
  detail: string;
  hint: string;
}

export interface DoctorReport {
  ok: boolean;
  overall: "ok" | "warn" | "fail";
  app_root: string;
  checks: DoctorCheckItem[];
}

export interface FigureTemplatesResponse {
  templates: FigureTemplateItem[];
  recipes: FigureRecipeItem[];
  palettes: string[];
  count: number;
  recipe_count: number;
}

export interface FocusPatchProposal {
  proposal_id: string;
  proposal_revision: string;
  target_nodes: string[];
  dirty_nodes: string[];
  locked_nodes: string[];
  affected_paths: string[];
  units_to_run: string[];
  zero_token_fig_candidates: string[];
  instruction: string;
}
