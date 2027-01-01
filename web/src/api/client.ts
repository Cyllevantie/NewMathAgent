/* Typed HTTP and SSE client for existing workspace, workflow, figure, telemetry, and model APIs. */

import type {
  ApiType,
  CardApiType,
  CardKind,
  ChangeProposal,
  ConfirmCountdownState,
  ConfirmMode,
  ContextWindowPreset,
  DiscussionEpochInfo,
  EffortLevel,
  EffortMappingStrategy,
  ModelCardItem,
  StageId,
  StageLogEntry,
  SystemUpdateApplyResult,
  SystemUpdateStatus,
} from "../types/studio";
import type { BackendFigureTemplate } from "../data/atlasCatalog";

export interface BackendProviderConfig {
  id: string;
  apiType: ApiType;
  baseUrl: string;
  modelId: string;
  maxOutputTokens?: number;
  supportedLevelsOverride?: string[];
  effortMapping?: Partial<Record<EffortLevel, EffortLevel>>;
}

export interface BackendModelProfile {
  schemaVersion?: number;
  provider: BackendProviderConfig;
  contextWindowPreset: ContextWindowPreset;
  effortPreset: "recommended" | "custom";
  effortMappingStrategy?: EffortMappingStrategy;
  effortMapping?: Partial<Record<EffortLevel, EffortLevel>>;
  slotCardIds?: Record<string, string>;
  effortByUnit: Record<string, EffortLevel>;
  effortOverridesByRole: Record<string, EffortLevel>;
  unitModelOverrides: Record<string, BackendProviderConfig>;
  figureArtistOverrides?: Record<string, BackendProviderConfig>;
  chatSubagentModel?: string;
  chatSubagentEffort?: EffortLevel;
  chatSubagentProvider?: BackendProviderConfig | null;
  compact?: Record<string, unknown>;
  vision?: Record<string, unknown>;
  proxy?: Record<string, unknown>;
}

export interface BackendRouteCredentialStatus {
  has_api_key?: boolean;
  api_key_bound?: boolean;
  api_key_masked?: string;
  uses_custom_endpoint?: boolean;
  effective_bound?: boolean;
}

export interface BackendModelProfileResponse {
  profile: BackendModelProfile;
  engine_mode?: string;
  engine_source?: string;
  has_api_key?: boolean;
  api_key_masked?: string;
  api_key_bound?: boolean;
  route_credentials?: Record<string, BackendRouteCredentialStatus>;
  supported_levels?: EffortLevel[];
  effort_resolutions?: Record<
    string,
    {
      target: string;
      recommended: string;
      configured: string;
      effective: string;
      supported_levels: string[];
      mapped: boolean;
      note: string;
    }
  >;
  recommended_effort_by_unit?: Record<string, EffortLevel>;
  recommended_effort_by_role?: Record<string, EffortLevel>;
}

export interface BackendWorkspaceMeta {
  stage_durations?: Record<string, number>;
  unit_states?: Record<string, BackendUnitCheckpoint>;
  project_id: string;
  name: string;
  contest: string;
  category?: string;
  u1_confirm_mode: ConfirmMode;
  output_dir?: string;
  latex_packages?: string[];
  team_number?: string;
  status: "created" | "running" | "paused" | "completed" | "failed";
  current_unit: StageId | null;
  created_at?: string;
  updated_at?: string;
  telemetry_summary?: {
    weighted_hit_rate?: number | null;
    cache_saved_usd?: number | null;
  };
}

export interface BackendWorkspaceDetail {
  workspace: BackendWorkspaceMeta;
  workspace_root?: string;
  deliverables_dir?: string;
  digests?: Record<string, Record<string, unknown> | null>;
  decisions?: { entries?: Array<Record<string, unknown>> };
  telemetry_summary?: {
    weighted_hit_rate?: number | null;
    cache_saved_usd?: number | null;
  };
}

export interface BackendArtifactItem {
  relative_path?: string;
  path?: string;
  name: string;
  folder: string;
  size_bytes: number;
  mtime?: string;
  modified_at?: string;
}

export interface BackendAppSettings {
  schema_version?: number;
  default_output_dir: string;
  default_contest: string;
  default_confirm_mode: ConfirmMode;
}

export interface BackendStudioSettingsResponse {
  settings: BackendAppSettings;
  app_root: string;
  workspaces_dir: string;
  resolved_default_output_dir: string;
}

export interface BackendDirBrowseResponse {
  current: string;
  parent: string;
  app_root: string;
  workspaces_dir: string;
  drives: string[];
  dirs: Array<{ name: string; path: string }>;
}

export interface BackendWorkspaceLogsResponse {
  project_id: string;
  entries: Array<{ seq: number; timestamp: string; unit: string; level: string; tag: string; message: string }>;
  by_unit: Record<string, StageLogEntry[]>;
  latest_todo_by_unit?: Partial<Record<StageId, StageLogEntry>>;
  total_by_unit?: Record<string, number>;
  truncated_by_unit?: Record<string, boolean>;
  next_seq: number;
}

export interface BackendDocumentItem {
  version?: string;
  is_final?: boolean;
  delivery_status?: string;
  rel_path: string;
  name: string;
  title: string;
  unit: StageId;
  stage: string;
  kind: string;
  source: string;
  ext: string;
  preview_kind?: string;
  readable_text: boolean;
  size_bytes: number;
  mtime?: string;
}

export interface BackendWorkspaceDocumentsResponse {
  project_id: string;
  documents: BackendDocumentItem[];
  stage_docs: Record<string, { sourceFile: string; title: string; sections: Array<{ id: string; heading: string; body: string }> }>;
  count: number;
}

export interface BackendRevisionItem {
  id: string;
  patch_id: string;
  created_at: string;
  stage: string;
  source_file: string;
  summary: string;
  undone: boolean;
  files: string[];
  before_content?: string | null;
  after_content?: string | null;
  fig_id?: string | null;
  region_label?: string | null;
  source_region?: Record<string, unknown> | null;
  before_tpl_id?: string | null;
  before_palette?: string | null;
  after_tpl_id?: string | null;
  after_palette?: string | null;
  before_caption?: string | null;
  after_caption?: string | null;
}

export interface BackendWorkspaceRevisionsResponse {
  project_id: string;
  count: number;
  revisions: BackendRevisionItem[];
}

export interface BackendFigureRecord {
  fig_id: string;
  title?: string;
  caption?: string;
  section?: string;
  template_id?: string;
  palette?: string;
  cmap_id?: string;
  png_path?: string;
  pdf_path?: string;
  preview_url?: string;
  stage?: string;
  has_scene?: boolean;
  has_overlay?: boolean;
  workbench_mode?: string;
  candidates_count?: number;
  selected_candidate?: string;
}

export interface BackendCacheTelemetry {
  generation_speed?: { latest_tps?: number; avg_tps?: number; samples?: number; source?: string };
  tier1_global?: {
    cache_reporting_suspect?: boolean;
    cache_status?: string;
    weighted_hit_rate?: number | null;
    health_lamp?: string;
    red_alert_count?: number;
    yellow_alert_count?: number;
    pricing_known?: boolean;
    pricing_estimated?: boolean;
    priced_step_count?: number;
    unpriced_step_count?: number;
    input_tokens?: number;
    uncached_input_tokens?: number;
    cache_read_tokens?: number;
    cache_write_tokens?: number;
    output_tokens?: number;
    cost_usd?: number;
    cache_saved_usd?: number;
    context_used?: number;
    context_reported?: boolean;
    hard_threshold?: number;
    physical_window?: number;
    live_cut_count?: number;
    hard_compact_count?: number;
    latest_output_tps?: number;
    avg_output_tps?: number;
    total_elapsed_s?: number;
    /* Legacy aliases kept optional for backwards compatibility */
    total_input_tokens?: number;
    total_cache_read_tokens?: number;
    total_output_tokens?: number;
    latest_context_used?: number;
  };
  tier2_by_unit?: Record<
    string,
    {
      weighted_hit_rate?: number | null;
      input_tokens?: number;
      uncached_input_tokens?: number;
      cache_read_tokens?: number;
      cache_write_tokens?: number;
      output_tokens?: number;
    }
  >;
  alerts?: Array<Record<string, unknown>>;
}

export class ApiHttpError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiHttpError";
    this.status = status;
  }
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = (await res.json()) as { detail?: string | { message?: string } };
      if (typeof err.detail === "string") detail = err.detail;
      else if (err.detail && typeof err.detail.message === "string") detail = err.detail.message;
    } catch {
      /* keep status fallback */
    }
    throw new ApiHttpError(res.status, detail);
  }
  return (await res.json()) as T;
}

export async function fetchWorkspaces(): Promise<BackendWorkspaceMeta[]> {
  const data = await requestJson<{ items: BackendWorkspaceMeta[] }>("/api/workspaces");
  return Array.isArray(data.items) ? data.items : [];
}

// Some embedded browsers return file handles that fail when fetch later reads
// multipart data. Snapshot small uploads before POST, keeping large datasets streamed.
async function uploadPart(file: File, snapshot: boolean): Promise<Blob> {
  try {
    if (snapshot) return new Blob([await file.arrayBuffer()], { type: file.type });
    await file.slice(0, 1).arrayBuffer();
    return file;
  } catch {
    throw new Error("无法读取“" + file.name + "”，请重新选择文件。目录请使用“选择文件夹”。");
  }
}

export async function createWorkspace(params: {
  name: string;
  contest: string;
  confirmMode: ConfirmMode;
  outputDir?: string;
  files: File[];
  filePaths?: string[];
  latexPackages?: string[];
  teamNumber?: string;
}): Promise<BackendWorkspaceMeta> {
  const latexPackages = params.latexPackages?.length ? JSON.stringify(params.latexPackages) : "";
  const teamNumber = params.teamNumber?.trim() || "";
  const form = new FormData();
  form.set("name", params.name);
  form.set("contest", params.contest);
  form.set("u1_confirm_mode", params.confirmMode);
  if (params.outputDir) form.set("output_dir", params.outputDir);
  if (latexPackages) form.set("latex_packages", latexPackages);
  if (teamNumber) form.set("team_number", teamNumber);
  const snapshot = params.files.reduce((total, file) => total + file.size, 0) <= 16 * 1024 * 1024;
  for (const [index, f] of params.files.entries()) {
    form.append("files", await uploadPart(f, snapshot), params.filePaths?.[index] || f.webkitRelativePath || f.name);
  }
  const res = await requestJson<{ workspace: BackendWorkspaceMeta }>("/api/workspaces", {
    method: "POST",
    body: form,
  });
  return res.workspace;
}

export async function fetchWorkspaceDetail(projectId: string): Promise<BackendWorkspaceDetail> {
  return requestJson<BackendWorkspaceDetail>(`/api/workspaces/${encodeURIComponent(projectId)}?summary_only=true`);
}

export interface BackendLatexPackageOption {
  id: string;
  installed?: boolean | null;
  has_fallback?: boolean;
}

export async function fetchLatexPackageOptions(): Promise<{
  packages: BackendLatexPackageOption[];
  default_selected: string[];
}> {
  return requestJson<{ packages: BackendLatexPackageOption[]; default_selected: string[] }>(
    "/api/latex-packages",
  );
}

export async function fetchWorkspaceLatexPackages(
  projectId: string,
): Promise<{
  selected: string[];
  guide_markdown: string;
  options?: BackendLatexPackageOption[];
  paper_usage?: Record<string, string[]>;
}> {
  return requestJson<{
    selected: string[];
    guide_markdown: string;
    options?: BackendLatexPackageOption[];
    paper_usage?: Record<string, string[]>;
  }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/latex-packages`,
  );
}

export async function updateWorkspaceLatexPackages(
  projectId: string,
  selected: string[],
): Promise<{ selected: string[]; guide_markdown: string; paper_config_file: string }> {
  return requestJson<{ selected: string[]; guide_markdown: string; paper_config_file: string }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/latex-packages`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ selected }),
    },
  );
}

export async function deleteWorkspace(
  projectId: string,
): Promise<{ deleted: boolean; project_id: string }> {
  return requestJson<{ deleted: boolean; project_id: string }>(
    `/api/workspaces/${encodeURIComponent(projectId)}`,
    { method: "DELETE" },
  );
}

export async function importWorkspaceZip(params: {
  archive: File;
  name: string;
  contest: string;
  confirmMode: ConfirmMode;
  outputDir?: string;
  teamNumber?: string;
  latexPackages?: string[];
}): Promise<BackendWorkspaceMeta> {
  const form = new FormData();
  form.set("archive", await uploadPart(params.archive, false), params.archive.name);
  form.set("name", params.name);
  form.set("contest", params.contest);
  form.set("u1_confirm_mode", params.confirmMode);
  if (params.outputDir) form.set("output_dir", params.outputDir);
  if (params.teamNumber) form.set("team_number", params.teamNumber);
  if (params.latexPackages?.length) form.set("latex_packages", JSON.stringify(params.latexPackages));
  const res = await requestJson<{ workspace: BackendWorkspaceMeta }>("/api/workspaces/import", {
    method: "POST",
    body: form,
  });
  return res.workspace;
}

export function workspaceExportUrl(projectId: string): string {
  return `/api/workspaces/${encodeURIComponent(projectId)}/export`;
}

export function artifactDownloadUrl(projectId: string, relPath: string, inline = false): string {
  const stripped = relPath.replace(/^产物\//, "");
  const qs = inline ? "&inline=true" : "";
  return `/api/workspaces/${encodeURIComponent(projectId)}/artifacts/download?path=${encodeURIComponent(stripped)}${qs}`;
}

export async function fetchWorkspaceArtifacts(projectId: string): Promise<BackendArtifactItem[]> {
  const res = await requestJson<{ items?: BackendArtifactItem[] }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/artifacts`,
  );
  return Array.isArray(res.items) ? res.items : [];
}

export async function fetchArtifactText(projectId: string, relPath: string): Promise<string> {
  const url = `/api/workspaces/${encodeURIComponent(projectId)}/artifacts/download?path=${encodeURIComponent(relPath)}&inline=true`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.text();
}

export async function fetchWorkspaceFigures(projectId: string): Promise<BackendFigureRecord[]> {
  const res = await requestJson<{ figures?: BackendFigureRecord[] }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures`,
  );
  return Array.isArray(res.figures) ? res.figures : [];
}

export async function fetchFigureTemplates(): Promise<BackendFigureTemplate[]> {
  const res = await requestJson<{ templates?: BackendFigureTemplate[] }>("/api/figures/templates");
  return Array.isArray(res.templates) ? res.templates : [];
}

export async function fetchCacheTelemetry(projectId: string): Promise<BackendCacheTelemetry> {
  return requestJson<BackendCacheTelemetry>(
    `/api/telemetry/cache?project_id=${encodeURIComponent(projectId)}&summary_only=true`,
  );
}

export interface BackendUnitCheckpoint {
  status: string;
  notes?: string;
  rounds?: number;
  repair_rounds?: number;
  gate_verdict?: string;
  judge_verdict?: string;
  confirm_approved?: boolean;
  updated_at?: string;
}

export interface BackendActiveOperation {
  op_id: string;
  project_id: string;
  kind: string;
  exclusive: boolean;
  cancelled: boolean;
  started_at?: string;
}

export interface BackendWorkflowStatus {
  running: boolean;
  unreconciled_run?: boolean;
  degraded?: boolean;
  active_run_id?: string;
  active_operations?: BackendActiveOperation[];
  confirm_countdown?: ConfirmCountdownState | null;
  discussion_epoch?: {
    epoch_id: string;
    base_unit: StageId;
    base_source: DiscussionEpochInfo["base_source"];
    has_pending_proposal: boolean;
  } | null;
  confirmation_summary?: string;
  project_id: string;
  units?: Record<string, BackendUnitCheckpoint>;
  stage_durations?: Record<string, number>;
  snapshots?: Array<Record<string, unknown>>;
}

export interface BackendProvenanceQuote {
  file_path: string;
  start_line?: number | null;
  end_line?: number | null;
  excerpt?: string;
  loc?: string;
  note?: string;
  source_kind?: string;
}

export interface BackendProvenanceRegion {
  fig_id?: string;
  file_path?: string;
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  note?: string;
  region_label?: string;
}

export interface BackendProvenanceStack {
  stack_id?: string;
  label?: string;
  items: Array<Record<string, unknown>>;
}

export interface BackendDiscussionChatRequest {
  message: string;
  client_msg_id?: string;
  quotes?: BackendProvenanceQuote[];
  regions?: BackendProvenanceRegion[];
  stacks?: BackendProvenanceStack[];
  model_override?: string;
  effort_override?: string;
}

export interface BackendDirectPatchExecution {
  dispatched: boolean;
  async?: boolean;
  queued?: boolean;
  status?: "queued" | "running" | "completed" | "failed" | "cancelled" | "blocked";
  queue_id?: string;
  patch_job_id?: string;
  op_id?: string;
  patch_id?: string;
  position?: number;
  mode?: string;
  reason?: string;
  error?: string;
  fig_id?: string;
  target_nodes?: string[];
  dirty_nodes?: string[];
  rolled_back?: boolean;
  source_region?: Record<string, unknown> | null;
}

export interface BackendDiscussionTurnReply {
  accepted: boolean;
  ok: boolean;
  op_id?: string;
  epoch_id: string;
  session_id?: string;
  action: "discuss" | "direct_local_patch" | "confirm_proposal";
  reply: string;
  base_source: DiscussionEpochInfo["base_source"];
  base_unit: StageId;
  reused_epoch: boolean;
  model_id: string;
  effort: string;
  proposal?: ChangeProposal | null;
  direct_patch?: Record<string, unknown> | null;
  thinking?: Array<{ ts?: string; kind?: string; text: string; tool?: string; arguments?: string }>;
  direct_patch_execution?: BackendDirectPatchExecution | null;
  countdown?: ConfirmCountdownState | null;
  error?: string;
}

export interface BackendChatHistoryEntry {
  timestamp?: string;
  role: "user" | "assistant" | "system";
  epoch_id?: string;
  client_msg_id?: string;
  message?: string;
  quotes?: BackendProvenanceQuote[];
  regions?: BackendProvenanceRegion[];
  stacks?: BackendProvenanceStack[];
  action?: "discuss" | "direct_local_patch" | "confirm_proposal";
  reply?: string;
  ok?: boolean;
  error?: string;
  base_source?: string;
  base_unit?: string;
  model_id?: string;
  effort?: string;
  proposal?: ChangeProposal | null;
  direct_patch?: Record<string, unknown> | null;
  direct_patch_execution?: BackendDirectPatchExecution | null;
  thinking?: Array<{ ts?: string; kind?: string; text: string; tool?: string; arguments?: string }>;
  event?: string;
  proposal_id?: string;
  execution_mode?: string;
  decision_id?: string;
  unit?: string;
  round_index?: number;
  source_unit?: string;
  issue_count?: number;
  issue_codes?: string[];
  summary?: string;
}

export interface BackendDiscussionHistoryResponse {
  project_id: string;
  history: BackendChatHistoryEntry[];
  memory: string;
  epoch: (DiscussionEpochInfo & { pending_proposal?: ChangeProposal | null }) | null;
  pending_proposal: ChangeProposal | null;
  countdown: ConfirmCountdownState | null;
}

export interface BackendDiscussionCommitResponse {
  accepted: boolean;
  committed: boolean;
  dismissed?: boolean;
  proposal_id: string;
  decision_id?: string;
  execution?: {
    mode: string;
    mailbox_path?: string;
    dispatched?: boolean;
    restarted_unit?: string;
    result?: Record<string, unknown>;
  };
  epoch_recycled?: boolean;
  countdown?: ConfirmCountdownState | null;
}

export async function fetchStudioSettings(): Promise<BackendStudioSettingsResponse> {
  return requestJson<BackendStudioSettingsResponse>("/api/studio/settings");
}

export async function saveStudioSettings(
  settings: BackendAppSettings,
): Promise<BackendStudioSettingsResponse> {
  return requestJson<BackendStudioSettingsResponse>("/api/studio/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
}

export async function browseLocalDirs(path = ""): Promise<BackendDirBrowseResponse> {
  const qs = path ? `?path=${encodeURIComponent(path)}` : "";
  return requestJson<BackendDirBrowseResponse>(`/api/studio/dirs${qs}`);
}

export async function revealFileLocation(params: {
  projectId?: string;
  path?: string;
}): Promise<{ opened: boolean; resolved_path: string; is_file: boolean; fallback_dir: boolean }> {
  return requestJson<{ opened: boolean; resolved_path: string; is_file: boolean; fallback_dir: boolean }>(
    "/api/studio/open-location",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: params.projectId || "",
        path: params.path || "",
      }),
    },
  );
}

export async function fetchWorkspaceLogs(
  projectId: string,
  limit = 400,
  afterSeq = 0,
  full = false,
  unitLimit?: number,
): Promise<BackendWorkspaceLogsResponse> {
  const fullQuery = full ? "&full=1" : "";
  const effectiveUnitLimit = unitLimit !== undefined ? unitLimit : full ? 0 : Math.min(Math.max(limit, 250), 500);
  const unitQuery = full ? "" : `&unit_limit=${effectiveUnitLimit}`;
  return requestJson<BackendWorkspaceLogsResponse>(
    `/api/workspaces/${encodeURIComponent(projectId)}/logs?limit=${limit}&after_seq=${afterSeq}${fullQuery}${unitQuery}`,
  );
}

export interface LiveThinkingResponse {
  active: boolean;
  phase: string;
  text: string;
  elapsed_s: number;
  tool?: string;
}

/** In-memory reasoning stream for the running turn; returns inactive once the turn settles. */
export async function fetchLiveThinking(projectId: string, channel: string): Promise<LiveThinkingResponse> {
  return requestJson<LiveThinkingResponse>(
    `/api/workspaces/${encodeURIComponent(projectId)}/live-thinking?channel=${encodeURIComponent(channel)}`,
  );
}

export async function fetchWorkspaceDocuments(projectId: string, signal?: AbortSignal): Promise<BackendWorkspaceDocumentsResponse> {
  return requestJson<BackendWorkspaceDocumentsResponse>(
    `/api/workspaces/${encodeURIComponent(projectId)}/documents`,
    { signal },
  );
}

export interface WorkspaceVersions {
  documents: string;
  figures: string;
  workflow: string;
  logs: string;
  telemetry: string;
}

export function fetchWorkspaceReviewTree(projectId: string, signal?: AbortSignal): Promise<import("../types/studio").ReviewTreeResponse> {
  return requestJson<import("../types/studio").ReviewTreeResponse>(
    "/api/workspaces/" + encodeURIComponent(projectId) + "/review-tree",
    { cache: "no-store", signal },
  );
}

export function fetchWorkspaceVersions(projectId: string): Promise<WorkspaceVersions> {
  return requestJson("/api/workspaces/" + encodeURIComponent(projectId) + "/versions", { cache: "no-store" });
}

export async function fetchWorkspaceDocumentContent(
  projectId: string,
  relPath: string,
): Promise<{ rel_path: string; name: string; content: string }> {
  return requestJson<{ rel_path: string; name: string; content: string }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/documents/content?path=${encodeURIComponent(relPath)}`,
  );
}

export function workspaceDocumentRawUrl(
  projectId: string,
  relPath: string,
  options: { entry?: string; inline?: boolean; version?: string } = {},
): string {
  const params = new URLSearchParams();
  params.set("path", relPath);
  if (options.entry) params.set("entry", options.entry);
  if (options.version) params.set("v", options.version);
  params.set("inline", options.inline === false ? "false" : "true");
  return `/api/workspaces/${encodeURIComponent(projectId)}/documents/raw?${params.toString()}`;
}

export interface BackendArchiveEntry {
  name: string;
  path: string;
  is_dir: boolean;
  size_bytes: number;
}

export interface BackendArchiveListing {
  path: string;
  prefix: string;
  parent: string;
  entries: BackendArchiveEntry[];
  truncated: boolean;
}

export async function fetchWorkspaceArchiveListing(
  projectId: string,
  relPath: string,
  prefix = "",
): Promise<BackendArchiveListing> {
  return requestJson<BackendArchiveListing>(
    `/api/workspaces/${encodeURIComponent(projectId)}/documents/archive?path=${encodeURIComponent(relPath)}&prefix=${encodeURIComponent(prefix)}`,
  );
}

export async function fetchWorkspaceArchiveText(
  projectId: string,
  relPath: string,
  entry: string,
): Promise<{ path: string; entry: string; name: string; ext: string; size_bytes: number; content: string; truncated: boolean }> {
  return requestJson(
    `/api/workspaces/${encodeURIComponent(projectId)}/documents/archive/text?path=${encodeURIComponent(relPath)}&entry=${encodeURIComponent(entry)}`,
  );
}

export interface BackendExcelPreview {
  sheets: string[];
  sheet: string;
  rows: Array<Array<string | number | boolean | null>>;
  truncated: boolean;
  max_rows: number;
  max_cols: number;
}

export async function fetchWorkspaceExcelPreview(
  projectId: string,
  relPath: string,
  options: { entry?: string; sheet?: string } = {},
): Promise<BackendExcelPreview> {
  const params = new URLSearchParams();
  params.set("path", relPath);
  if (options.entry) params.set("entry", options.entry);
  if (options.sheet) params.set("sheet", options.sheet);
  return requestJson<BackendExcelPreview>(
    `/api/workspaces/${encodeURIComponent(projectId)}/documents/excel?${params.toString()}`,
  );
}

export async function fetchWorkspaceRevisions(projectId: string): Promise<BackendWorkspaceRevisionsResponse> {
  return requestJson<BackendWorkspaceRevisionsResponse>(
    `/api/workspaces/${encodeURIComponent(projectId)}/revisions`,
  );
}

export async function undoWorkspacePatch(
  projectId: string,
  patchId: string,
): Promise<{ accepted: boolean; result?: { ok?: boolean; message?: string } }> {
  return requestJson<{ accepted: boolean; result?: { ok?: boolean; message?: string } }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/undo`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ patch_id: patchId }),
    },
  );
}

export async function redoWorkspaceFigure(
  projectId: string,
  figId: string,
  payload: {
    template_id?: string;
    palette?: string;
    instruction?: string;
    sandbox_dir?: string;
    adopt?: boolean;
    manual_reviewed?: boolean;
    caption?: string;
  },
): Promise<{
  accepted: boolean;
  sandbox_dir?: string;
  caption?: string;
  error?: string;
  adopted?: Record<string, unknown>;
  patch_id?: string;
}> {
  return requestJson(`/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/redo`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function updateWorkspaceOutputDir(
  projectId: string,
  outputDir: string,
  syncNow = false,
): Promise<{ workspace: BackendWorkspaceMeta; synced_to: string; deliverables_dir: string }> {
  return requestJson(`/api/workspaces/${encodeURIComponent(projectId)}/output-dir`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ output_dir: outputDir, sync_now: syncNow }),
  });
}

export async function updateWorkspaceTeamNumber(
  projectId: string,
  teamNumber: string,
): Promise<{ workspace: BackendWorkspaceMeta; team_number: string; paper_synced: boolean; pdf_name?: string; note: string }> {
  return requestJson(`/api/workspaces/${encodeURIComponent(projectId)}/team-number`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ team_number: teamNumber }),
  });
}

export async function fetchWorkspaceStatus(projectId: string): Promise<BackendWorkflowStatus> {
  return requestJson<BackendWorkflowStatus>(`/api/workspaces/${encodeURIComponent(projectId)}/status`);
}

export async function fetchDiscussionHistory(
  projectId: string,
  limit = 200,
): Promise<BackendDiscussionHistoryResponse> {
  return requestJson<BackendDiscussionHistoryResponse>(
    `/api/workspaces/${encodeURIComponent(projectId)}/chat/history?limit=${limit}`,
  );
}

export async function sendDiscussionChat(
  projectId: string,
  payload: BackendDiscussionChatRequest,
): Promise<BackendDiscussionTurnReply> {
  return requestJson<BackendDiscussionTurnReply>(`/api/workspaces/${encodeURIComponent(projectId)}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function commitDiscussionProposal(
  projectId: string,
  payload: { proposal_id: string; approved: boolean; execution_mode?: string },
): Promise<BackendDiscussionCommitResponse> {
  return requestJson<BackendDiscussionCommitResponse>(`/api/workspaces/${encodeURIComponent(projectId)}/chat/commit`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function resetDiscussionEpoch(
  projectId: string,
): Promise<{ accepted: boolean; project_id: string; recycled: boolean }> {
  return requestJson<{ accepted: boolean; project_id: string; recycled: boolean }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/chat/reset`,
    { method: "POST" },
  );
}

export async function cancelOperation(
  projectId: string,
  opId: string,
): Promise<{ accepted: boolean; cancelled: boolean; operation_ids: string[]; killed_pids: number[] }> {
  return requestJson<{ accepted: boolean; cancelled: boolean; operation_ids: string[]; killed_pids: number[] }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/operations/${encodeURIComponent(opId)}/cancel`,
    { method: "POST" },
  );
}

export async function pauseConfirmCountdown(
  projectId: string,
): Promise<{ accepted: boolean; countdown: ConfirmCountdownState | null }> {
  return requestJson<{ accepted: boolean; countdown: ConfirmCountdownState | null }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/confirm-countdown/pause`,
    { method: "POST" },
  );
}

export async function resumeConfirmCountdown(
  projectId: string,
): Promise<{ accepted: boolean; countdown: ConfirmCountdownState | null }> {
  return requestJson<{ accepted: boolean; countdown: ConfirmCountdownState | null }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/confirm-countdown/resume`,
    { method: "POST" },
  );
}

export async function runWorkflow(
  projectId: string, startUnit: StageId, confirmMode: ConfirmMode, forceStart = false,
): Promise<void> {
  await requestJson(`/api/workspaces/${encodeURIComponent(projectId)}/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ start_unit: startUnit, u1_confirm_mode: confirmMode, force_start: forceStart }),
  });
}

export async function cancelWorkflow(projectId: string, runId?: string | null): Promise<void> {
  const query = runId ? "?run_id=" + encodeURIComponent(runId) : "";
  await requestJson(`/api/workspaces/${encodeURIComponent(projectId)}/cancel${query}`, {
    method: "POST",
  });
}

export async function confirmWorkflowStage(projectId: string, unit: StageId): Promise<void> {
  await requestJson(`/api/workspaces/${encodeURIComponent(projectId)}/confirm`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ unit, approved: true }),
  });
}

export async function fetchModelProfile(): Promise<BackendModelProfileResponse> {
  return requestJson<BackendModelProfileResponse>("/api/model_profile");
}

export async function previewModelProfile(profile: BackendModelProfile): Promise<BackendModelProfileResponse> {
  return requestJson<BackendModelProfileResponse>("/api/model_profile/preview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  });
}

function buildProfileSaveBody(
  profile: BackendModelProfile,
  apiKey?: string,
  routeApiKeys?: Record<string, string>,
  extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string },
): Record<string, unknown> {
  const payload: Record<string, unknown> = { profile };
  if (apiKey && apiKey.trim()) payload.apiKey = apiKey.trim();
  if (routeApiKeys) {
    const cleaned: Record<string, string> = {};
    for (const [slot, val] of Object.entries(routeApiKeys)) {
      if (val && val.trim()) cleaned[slot] = val.trim();
    }
    if (Object.keys(cleaned).length > 0) payload.routeApiKeys = cleaned;
  }
  if (extraSecrets?.visionApiKey?.trim()) payload.visionApiKey = extraSecrets.visionApiKey.trim();
  if (extraSecrets?.visionSecondaryApiKey?.trim()) payload.visionSecondaryApiKey = extraSecrets.visionSecondaryApiKey.trim();
  return payload;
}

export async function saveModelProfile(
  profile: BackendModelProfile,
  apiKey?: string,
  routeApiKeys?: Record<string, string>,
  extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string },
): Promise<BackendModelProfileResponse> {
  return requestJson<BackendModelProfileResponse>("/api/model_profile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(buildProfileSaveBody(profile, apiKey, routeApiKeys, extraSecrets)),
  });
}

export async function validateModelProfile(
  profile: BackendModelProfile,
  apiKey?: string,
  routeApiKeys?: Record<string, string>,
  extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string },
): Promise<{ ok: boolean }> {
  return requestJson<{ ok: boolean }>("/api/model_profile/validate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(buildProfileSaveBody(profile, apiKey, routeApiKeys, extraSecrets)),
  });
}

export async function fetchWorkspaceModelProfile(
  projectId: string,
): Promise<BackendModelProfileResponse & { has_override: boolean; project_id: string }> {
  return requestJson<BackendModelProfileResponse & { has_override: boolean; project_id: string }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/model_profile`,
  );
}

export async function saveWorkspaceModelProfile(
  projectId: string,
  profile: BackendModelProfile,
  apiKey?: string,
  routeApiKeys?: Record<string, string>,
  extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string },
): Promise<BackendModelProfileResponse & { has_override: boolean; project_id: string }> {
  return requestJson<BackendModelProfileResponse & { has_override: boolean; project_id: string }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/model_profile`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildProfileSaveBody(profile, apiKey, routeApiKeys, extraSecrets)),
    },
  );
}

export async function discoverProviderModels(params: {
  baseUrl: string;
  apiType: CardApiType;
  apiKey?: string;
  routeSlot?: string;
  cardId?: string;
  projectId?: string;
}): Promise<{ ok: boolean; models: string[]; endpoint?: string; error?: string }> {
  const raw = await requestJson<{
    ok?: boolean;
    models?: Array<string | { id?: string }>;
    endpoint?: string;
    error?: string;
  }>("/api/model_config/models", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      baseUrl: params.baseUrl,
      apiType: params.apiType,
      apiKey: params.apiKey || "",
      routeSlot: params.routeSlot || "",
      cardId: params.cardId || "",
      projectId: params.projectId,
    }),
  });
  const ids = (raw.models || [])
    .map((m) => (typeof m === "string" ? m : String(m.id || "")))
    .filter(Boolean);
  return {
    ok: Boolean(raw.ok ?? ids.length > 0),
    models: ids,
    endpoint: raw.endpoint,
    error: raw.error,
  };
}

export async function testModelConnection(params: {
  baseUrl: string;
  apiType: CardApiType;
  modelId: string;
  apiKey?: string;
  routeSlot?: string;
  cardId?: string;
  projectId?: string;
}): Promise<{ ok: boolean; error?: string; width?: number; height?: number; latency_ms?: number }> {
  return requestJson<{ ok: boolean; error?: string; width?: number; height?: number; latency_ms?: number }>("/api/model_config/test", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      baseUrl: params.baseUrl,
      apiType: params.apiType,
      modelId: params.modelId,
      apiKey: params.apiKey || "",
      routeSlot: params.routeSlot || "",
      cardId: params.cardId || "",
      projectId: params.projectId,
    }),
  });
}

export interface ModelCardSavePayload {
  name: string;
  cardKind?: CardKind;
  apiType: CardApiType;
  baseUrl: string;
  modelId: string;
  apiKey?: string;
  maxOutputTokens?: number;
  contextWindowPreset?: ContextWindowPreset;
  supportedLevelsOverride?: string[];
  effortMapping?: Partial<Record<EffortLevel, EffortLevel>>;
  fetchedModels?: string[];
  copyKeyFromCardId?: string;
}

export async function fetchModelCards(): Promise<{ cards: ModelCardItem[] }> {
  return requestJson<{ cards: ModelCardItem[] }>("/api/model_cards");
}

export async function createModelCardApi(
  payload: ModelCardSavePayload,
): Promise<{ card: ModelCardItem; cards: ModelCardItem[] }> {
  return requestJson<{ card: ModelCardItem; cards: ModelCardItem[] }>("/api/model_cards", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function updateModelCardApi(
  cardId: string,
  payload: ModelCardSavePayload,
): Promise<{ card: ModelCardItem; cards: ModelCardItem[]; syncedSlots?: string[]; syncedWorkspaces?: string[] }> {
  return requestJson<{ card: ModelCardItem; cards: ModelCardItem[]; syncedSlots?: string[]; syncedWorkspaces?: string[] }>(
    `/api/model_cards/${encodeURIComponent(cardId)}`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
}

export async function deleteModelCardApi(
  cardId: string,
): Promise<{ deletedId: string; clearedSlots?: string[]; clearedWorkspaces?: string[]; cards: ModelCardItem[] }> {
  return requestJson<{ deletedId: string; clearedSlots?: string[]; clearedWorkspaces?: string[]; cards: ModelCardItem[] }>(
    `/api/model_cards/${encodeURIComponent(cardId)}`,
    { method: "DELETE" },
  );
}

export async function discoverCardModels(params: {
  cardId?: string;
  baseUrl: string;
  apiType: CardApiType;
  apiKey?: string;
}): Promise<{ ok: boolean; models: string[]; error?: string }> {
  const raw = await requestJson<{
    ok?: boolean;
    models?: Array<string | { id?: string }>;
    error?: string;
  }>("/api/model_cards/discover", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      cardId: params.cardId || "",
      baseUrl: params.baseUrl,
      apiType: params.apiType,
      apiKey: params.apiKey || "",
    }),
  });
  const ids = (raw.models || [])
    .map((m) => (typeof m === "string" ? m : String(m.id || "")))
    .filter(Boolean);
  return {
    ok: Boolean(raw.ok ?? ids.length > 0),
    models: ids,
    error: raw.error,
  };
}

export async function testCardConnection(params: {
  cardId?: string;
  baseUrl: string;
  apiType: CardApiType;
  modelId: string;
  apiKey?: string;
}): Promise<{ ok: boolean; model_id?: string; error?: string; width?: number; height?: number; latency_ms?: number }> {
  return requestJson<{ ok: boolean; model_id?: string; error?: string; width?: number; height?: number; latency_ms?: number }>("/api/model_cards/test", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      cardId: params.cardId || "",
      baseUrl: params.baseUrl,
      apiType: params.apiType,
      modelId: params.modelId,
      apiKey: params.apiKey || "",
    }),
  });
}

export async function checkSystemUpdate(force = false): Promise<SystemUpdateStatus> {
  const qs = force ? "?force=1" : "";
  return requestJson<SystemUpdateStatus>(`/api/system/update/check${qs}`, { cache: "no-store" });
}

export async function applySystemUpdate(rebuildWeb = true): Promise<SystemUpdateApplyResult> {
  return requestJson<SystemUpdateApplyResult>("/api/system/update/apply", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rebuild_web: rebuildWeb }),
  });
}

const SSE_EVENT_NAMES = [
  "snapshot",
  "status",
  "unit_status",
  "unit_restarted",
  "workflow_done",
  "confirm_required",
  "confirm_countdown",
  "operation_started",
  "operation_progress",
  "operation_cancel_requested",
  "operation_completed",
  "operation_cancelled",
  "operation_failed",
  "discussion_reply",
  "discussion_epoch_reset",
  "discussion_proposal_resolved",
  "discussion_proposal_failed",
  "direct_patch_status",
  "figure_patched",
  "figure_regenerated",
  "focus_patch_proposal",
  "focus_patch_result",
  "patch_undone",
  "patch_undo_failed",
  "figure_sandbox_created",
  "figure_adopted",
  "deliverables_packaged",
  "judge_started",
  "judge_verdict",
  "stage_review",
  "u2_review",
  "intervention",
  "telemetry",
  "live_thinking",
  "log",
];

const SSE_RECONNECT_BASE_MS = 1000;
const SSE_RECONNECT_MAX_MS = 15000;

export function subscribeWorkspaceEvents(
  projectId: string,
  onEvent: (eventName: string, data: Record<string, unknown>) => void,
  options?: {
    onReconnect?: () => void;
    onOpen?: () => void;
    onDisconnected?: () => void;
    reconnectBaseMs?: number;
    reconnectMaxMs?: number;
  },
): () => void {
  const url = `/api/workspaces/${encodeURIComponent(projectId)}/events`;
  const baseMs = options?.reconnectBaseMs ?? SSE_RECONNECT_BASE_MS;
  const maxMs = options?.reconnectMaxMs ?? SSE_RECONNECT_MAX_MS;
  let closed = false;
  let hadError = false;
  let attempt = 0;
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  let es: EventSource | null = null;
  let listeners: Array<[string, EventListener]> = [];

  const cleanupCurrent = () => {
    if (!es) return;
    const current = es;
    es = null;
    listeners.forEach(([name, fn]) => current.removeEventListener(name, fn));
    listeners = [];
    current.onopen = null;
    current.onerror = null;
    current.close();
  };

  const connect = () => {
    if (closed) return;
    const nextEs = new EventSource(url);
    es = nextEs;

    nextEs.onopen = () => {
      if (closed || es !== nextEs) return;
      const wasError = hadError;
      hadError = false;
      attempt = 0;
      options?.onOpen?.();
      if (wasError) {
        options?.onReconnect?.();
      }
    };

    nextEs.onerror = () => {
      if (closed || es !== nextEs) return;
      hadError = true;
      options?.onDisconnected?.();
      const closedState = typeof EventSource !== "undefined" && typeof EventSource.CLOSED === "number"
        ? EventSource.CLOSED
        : 2;
      if (nextEs.readyState === closedState && reconnectTimer === null) {
        cleanupCurrent();
        const delay = Math.min(maxMs, baseMs * Math.pow(2, attempt));
        attempt += 1;
        reconnectTimer = setTimeout(() => {
          reconnectTimer = null;
          connect();
        }, delay);
      }
    };

    listeners = SSE_EVENT_NAMES.map((name) => {
      const fn: EventListener = (ev) => {
        if (closed || es !== nextEs) return;
        try {
          const parsed = JSON.parse((ev as MessageEvent<string>).data || "{}") as Record<string, unknown>;
          const inner =
            parsed && typeof parsed.payload === "object" && parsed.payload !== null && !Array.isArray(parsed.payload)
              ? (parsed.payload as Record<string, unknown>)
              : parsed;
          const data =
            typeof parsed.timestamp === "string" && typeof inner.timestamp !== "string"
              ? { ...inner, timestamp: parsed.timestamp }
              : inner;
          onEvent(name, data);
        } catch {
          /* ignore malformed event frames */
        }
      };
      nextEs.addEventListener(name, fn);
      return [name, fn];
    });
  };

  connect();

  return () => {
    closed = true;
    if (reconnectTimer !== null) {
      clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }
    cleanupCurrent();
  };
}

export type RuntimeKey = "python" | "node" | "xelatex" | "browser" | "matlab" | "matlab_mcp";
export type RuntimeSettings = Record<RuntimeKey, string> & { matlab_enabled: boolean };
export interface RuntimeStatus {
  settings: RuntimeSettings;
  resolved: Record<RuntimeKey, string>;
  versions: Partial<Record<RuntimeKey, string>>;
  checks: Array<{ id: string; label: string; status: "ok" | "warn" | "fail"; detail: string; hint: string }>;
  units: Record<string, number>;
  deep: boolean;
  installer: { release: boolean; version: string; git: string; go: string };
}

const runtimeUrl = "/api/studio/runtime";
export const fetchRuntime = () => requestJson<RuntimeStatus>(runtimeUrl, { cache: "no-store" });
export const saveRuntime = (expected: RuntimeSettings, key: keyof RuntimeSettings, value: string | boolean) =>
  requestJson<RuntimeStatus>(runtimeUrl, {
    method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ expected, key, value }),
  });
export const matlabInstallProgress = () =>
  requestJson<{ percent: number | null }>(runtimeUrl + "/install/progress", { cache: "no-store" });
export const installMatlabMcp = (expected: RuntimeSettings, method: "release" | "source") =>
  requestJson<RuntimeStatus>(runtimeUrl + "/install", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ expected, method }),
  });
export const checkRuntime = () => requestJson<RuntimeStatus>(runtimeUrl + "/test/deep", { method: "POST" });
export const testMatlab = (probe: "matlab" | "mcp") =>
  requestJson<{ message: string; tools?: string[] }>(runtimeUrl + "/test/" + probe, { method: "POST" });


export type McpTransport = "stdio" | "http" | "sse";
export interface McpServerConfig {
  name: string;
  type: McpTransport;
  command: string;
  args: string[];
  cwd: string;
  url: string;
  env: Record<string, string | null>;
  headers: Record<string, string | null>;
  stages: StageId[];
}
export interface CustomMcpServer extends McpServerConfig {
  enabled: boolean;
}
interface McpCatalog {
  revision: number;
  servers: CustomMcpServer[];
}
export interface McpImportPreview {
  revision: number;
  servers: Array<{ name: string; type: McpTransport; target: string }>;
  issues: Array<{ name: string; message: string }>;
}
export interface McpProbe {
  version: string;
  tools: string[];
}

const mcpUrl = "/api/studio/mcp";

export const fetchCustomMcp = () => requestJson<McpCatalog>(mcpUrl, { cache: "no-store" });

export const saveCustomMcp = (revision: number, server: McpServerConfig, oldName?: string) =>
  requestJson<McpCatalog>(oldName ? mcpUrl + "/" + encodeURIComponent(oldName) : mcpUrl, {
    method: oldName ? "PUT" : "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ revision, server }),
  });

export const setCustomMcpEnabled = (name: string, revision: number, enabled: boolean) =>
  requestJson<McpCatalog>(mcpUrl + "/" + encodeURIComponent(name) + "/enabled", {
    method: "PUT", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ revision, enabled }),
  });

export const deleteCustomMcp = (name: string, revision: number) =>
  requestJson<McpCatalog>(mcpUrl + "/" + encodeURIComponent(name) + "?revision=" + revision, { method: "DELETE" });

export const testCustomMcp = (name: string, revision: number, projectId?: string) =>
  requestJson<McpProbe>(mcpUrl + "/" + encodeURIComponent(name) + "/test", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ revision, project_id: projectId }),
  });

export function previewMcpImport(file: File) {
  const body = new FormData();
  body.append("file", file);
  return requestJson<McpImportPreview>(mcpUrl + "/import/preview", { method: "POST", body });
}

export function importMcpFile(file: File, revision: number) {
  const body = new FormData();
  body.append("file", file);
  body.append("revision", String(revision));
  return requestJson<McpCatalog & { imported: number }>(mcpUrl + "/import", { method: "POST", body });
}
