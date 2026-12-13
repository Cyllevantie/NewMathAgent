/* Typed HTTP and SSE client for existing workspace, workflow, figure, telemetry, and model APIs. */

import type { ApiType, ConfirmMode, ContextWindowPreset, EffortLevel, StageId } from "../types/studio";
import type { BackendFigureTemplate } from "../data/atlasCatalog";

export interface BackendProviderConfig {
  id: string;
  apiType: ApiType;
  baseUrl: string;
  modelId: string;
  maxOutputTokens?: number;
}

export interface BackendModelProfile {
  schemaVersion?: number;
  provider: BackendProviderConfig;
  contextWindowPreset: ContextWindowPreset;
  effortPreset: "recommended" | "custom";
  effortByUnit: Record<string, EffortLevel>;
  effortOverridesByRole: Record<string, EffortLevel>;
  unitModelOverrides: Record<string, BackendProviderConfig>;
  chatSubagentModel?: string;
  chatSubagentEffort?: EffortLevel;
  compact?: Record<string, unknown>;
  vision?: Record<string, unknown>;
  proxy?: Record<string, unknown>;
}

export interface BackendModelProfileResponse {
  profile: BackendModelProfile;
  engine_mode?: string;
  engine_source?: string;
  has_api_key?: boolean;
  api_key_masked?: string;
  api_key_bound?: boolean;
}

export interface BackendWorkspaceMeta {
  project_id: string;
  name: string;
  contest: string;
  category?: string;
  u1_confirm_mode: ConfirmMode;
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
  digests?: Record<string, Record<string, unknown> | null>;
  decisions?: { entries?: Array<Record<string, unknown>> };
  telemetry_summary?: {
    weighted_hit_rate?: number | null;
    cache_saved_usd?: number | null;
  };
}

export interface BackendArtifactItem {
  path: string;
  name: string;
  folder: string;
  size_bytes: number;
  modified_at?: string;
}

export interface BackendFigureRecord {
  fig_id: string;
  title?: string;
  caption?: string;
  section?: string;
  template_id?: string;
  palette?: string;
  png_path?: string;
  pdf_path?: string;
  preview_url?: string;
  stage?: string;
}

export interface BackendCacheTelemetry {
  tier1_global?: {
    weighted_hit_rate?: number | null;
    total_input_tokens?: number;
    total_cache_read_tokens?: number;
    total_output_tokens?: number;
    latest_context_used?: number;
    hard_threshold?: number;
    physical_window?: number;
  };
  tier2_by_unit?: Record<
    string,
    {
      weighted_hit_rate?: number | null;
      input_tokens?: number;
      cache_read_tokens?: number;
      output_tokens?: number;
    }
  >;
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
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export async function fetchWorkspaces(): Promise<BackendWorkspaceMeta[]> {
  const data = await requestJson<{ items: BackendWorkspaceMeta[] }>("/api/workspaces");
  return Array.isArray(data.items) ? data.items : [];
}

export async function createWorkspace(params: {
  name: string;
  contest: string;
  confirmMode: ConfirmMode;
  files: File[];
}): Promise<BackendWorkspaceMeta> {
  if (params.files.length > 0) {
    const form = new FormData();
    form.set("name", params.name);
    form.set("contest", params.contest);
    form.set("u1_confirm_mode", params.confirmMode);
    for (const f of params.files) {
      form.append("files", f, (f as File & { webkitRelativePath?: string }).webkitRelativePath || f.name);
    }
    const res = await requestJson<{ workspace: BackendWorkspaceMeta }>("/api/workspaces", {
      method: "POST",
      body: form,
    });
    return res.workspace;
  }
  const res = await requestJson<{ workspace: BackendWorkspaceMeta }>("/api/workspaces", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      name: params.name,
      contest: params.contest,
      u1_confirm_mode: params.confirmMode,
    }),
  });
  return res.workspace;
}

export async function fetchWorkspaceDetail(projectId: string): Promise<BackendWorkspaceDetail> {
  return requestJson<BackendWorkspaceDetail>(`/api/workspaces/${encodeURIComponent(projectId)}`);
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
    `/api/telemetry/cache?project_id=${encodeURIComponent(projectId)}`,
  );
}

export async function runWorkflow(projectId: string, startUnit: StageId, confirmMode: ConfirmMode): Promise<void> {
  await requestJson(`/api/workspaces/${encodeURIComponent(projectId)}/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ start_unit: startUnit, u1_confirm_mode: confirmMode }),
  });
}

export async function cancelWorkflow(projectId: string): Promise<void> {
  await requestJson(`/api/workspaces/${encodeURIComponent(projectId)}/cancel`, {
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

export async function saveModelProfile(
  profile: BackendModelProfile,
  apiKey?: string,
): Promise<BackendModelProfileResponse> {
  const payload: Record<string, unknown> = { profile };
  if (apiKey && apiKey.trim()) payload.apiKey = apiKey.trim();
  return requestJson<BackendModelProfileResponse>("/api/model_profile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function discoverProviderModels(params: {
  baseUrl: string;
  apiType: ApiType;
  apiKey?: string;
}): Promise<{ ok: boolean; models: string[]; error?: string }> {
  const raw = await requestJson<{
    ok?: boolean;
    models?: Array<string | { id?: string }>;
    error?: string;
  }>("/api/model_config/models", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      baseUrl: params.baseUrl,
      apiType: params.apiType,
      apiKey: params.apiKey || "",
    }),
  });
  const ids = (raw.models || [])
    .map((m) => (typeof m === "string" ? m : String(m.id || "")))
    .filter(Boolean);
  return { ok: Boolean(raw.ok ?? ids.length > 0), models: ids, error: raw.error };
}

export async function testModelConnection(params: {
  baseUrl: string;
  apiType: ApiType;
  modelId: string;
  apiKey?: string;
}): Promise<{ ok: boolean; error?: string }> {
  return requestJson<{ ok: boolean; error?: string }>("/api/model_config/test", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      baseUrl: params.baseUrl,
      apiType: params.apiType,
      modelId: params.modelId,
      apiKey: params.apiKey || "",
    }),
  });
}

export function subscribeWorkspaceEvents(
  projectId: string,
  onEvent: (eventName: string, data: Record<string, unknown>) => void,
): () => void {
  const es = new EventSource(`/api/workspaces/${encodeURIComponent(projectId)}/events`);
  const names = [
    "status",
    "unit_started",
    "unit_completed",
    "confirm_required",
    "confirm_countdown",
    "telemetry",
    "log",
  ];
  const listeners: Array<[string, EventListener]> = names.map((name) => {
    const fn: EventListener = (ev) => {
      try {
        const parsed = JSON.parse((ev as MessageEvent<string>).data || "{}") as Record<string, unknown>;
        onEvent(name, parsed);
      } catch {
        /* ignore malformed event frames */
      }
    };
    es.addEventListener(name, fn);
    return [name, fn];
  });

  return () => {
    listeners.forEach(([name, fn]) => es.removeEventListener(name, fn));
    es.close();
  };
}
