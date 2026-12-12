/** Typed REST and SSE API client for NewMathAgent backend. */

import type {
  ApiType,
  ArtifactsResponse,
  CacheTelemetryPayload,
  ConfirmMode,
  DiscoveredModel,
  DoctorReport,
  FigureTemplatesResponse,
  FocusPatchProposal,
  HealthInfo,
  ModelProfileData,
  ModelProfileResponse,
  WorkflowStatusResponse,
  WorkspaceCategory,
  WorkspaceDetailResponse,
  WorkspaceFiguresResponse,
  WorkspaceListResponse,
} from "./types";

async function reqJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  const text = await res.text();
  let data: unknown = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    const obj = data as { detail?: string | { message?: string }; error?: string };
    const msg =
      typeof obj.detail === "string"
        ? obj.detail
        : obj.detail?.message || obj.error || `HTTP ${res.status}`;
    throw new Error(msg);
  }
  return data as T;
}

export const api = {
  health: () => reqJson<HealthInfo>("/api/health"),
  doctor: () => reqJson<DoctorReport>("/api/health/doctor"),

  listWorkspaces: (params?: { q?: string; category?: string; contest?: string; sort?: string }) => {
    const qs = new URLSearchParams();
    if (params?.q) qs.set("q", params.q);
    if (params?.category && params.category !== "all") qs.set("category", params.category);
    if (params?.contest && params.contest !== "all") qs.set("contest", params.contest);
    if (params?.sort) qs.set("sort", params.sort);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return reqJson<WorkspaceListResponse>(`/api/workspaces${suffix}`);
  },

  createWorkspace: async (payload: {
    name: string;
    contest: string;
    category: WorkspaceCategory;
    u1_confirm_mode: ConfirmMode;
    files: File[];
  }) => {
    const fd = new FormData();
    fd.append("name", payload.name);
    fd.append("contest", payload.contest);
    fd.append("category", payload.category);
    fd.append("u1_confirm_mode", payload.u1_confirm_mode);
    for (const file of payload.files) {
      fd.append("files", file, file.name);
    }
    return reqJson<{ workspace: { project_id: string } }>("/api/workspaces", {
      method: "POST",
      body: fd,
    });
  },

  importWorkspaceZip: async (archive: File, contest: string, u1ConfirmMode: ConfirmMode) => {
    const fd = new FormData();
    fd.append("archive", archive, archive.name);
    fd.append("contest", contest);
    fd.append("u1_confirm_mode", u1ConfirmMode);
    return reqJson<{ workspace: { project_id: string } }>("/api/workspaces/import", {
      method: "POST",
      body: fd,
    });
  },

  deleteWorkspace: (projectId: string) =>
    reqJson<{ deleted: boolean }>(`/api/workspaces/${encodeURIComponent(projectId)}`, {
      method: "DELETE",
    }),

  getWorkspaceDetail: (projectId: string) =>
    reqJson<WorkspaceDetailResponse>(`/api/workspaces/${encodeURIComponent(projectId)}`),

  getWorkflowStatus: (projectId: string) =>
    reqJson<WorkflowStatusResponse>(`/api/workspaces/${encodeURIComponent(projectId)}/status`),

  getArtifacts: (projectId: string) =>
    reqJson<ArtifactsResponse>(`/api/workspaces/${encodeURIComponent(projectId)}/artifacts`),

  getCacheTelemetry: (projectId: string, unit?: string) => {
    const qs = new URLSearchParams({ project_id: projectId });
    if (unit) qs.set("unit", unit);
    return reqJson<CacheTelemetryPayload>(`/api/telemetry/cache?${qs.toString()}`);
  },

  runWorkflow: (projectId: string, startUnit = "U1", confirmMode?: ConfirmMode) =>
    reqJson<Record<string, unknown>>(`/api/workspaces/${encodeURIComponent(projectId)}/run`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ start_unit: startUnit, u1_confirm_mode: confirmMode }),
    }),

  confirmUnit: (projectId: string, unit: string, approved: boolean, notes = "") =>
    reqJson<Record<string, unknown>>(`/api/workspaces/${encodeURIComponent(projectId)}/confirm`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ unit, approved, notes }),
    }),

  intervene: (
    projectId: string,
    payload: { unit: string; scope: string[]; user_raw_text: string; accepted?: string[]; rejected?: string[] },
  ) =>
    reqJson<{ recorded: boolean; scheduled?: boolean }>(`/api/workspaces/${encodeURIComponent(projectId)}/intervene`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  focusPatch: (
    projectId: string,
    payload: { target_nodes: string[]; instruction: string; proposal_revision?: string; confirmed: boolean },
  ) =>
    reqJson<{
      accepted: boolean;
      mode?: "proposal" | "executed";
      proposal?: FocusPatchProposal;
      result?: Record<string, unknown>;
      error?: string;
    }>(`/api/workspaces/${encodeURIComponent(projectId)}/focus-patch`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  undoPatch: (projectId: string, patchId: string) =>
    reqJson<{ accepted: boolean; result?: { message?: string } }>(
      `/api/workspaces/${encodeURIComponent(projectId)}/undo`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ patch_id: patchId }),
      },
    ),

  chatAssistant: (projectId: string, message: string) =>
    reqJson<{ accepted: boolean; reply: string; error?: string }>(
      `/api/workspaces/${encodeURIComponent(projectId)}/assistant`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message }),
      },
    ),

  listWorkspaceFigures: (projectId: string) =>
    reqJson<WorkspaceFiguresResponse>(`/api/workspaces/${encodeURIComponent(projectId)}/figures`),

  figureRedo: (
    projectId: string,
    figId: string,
    payload: { instruction?: string; template_id?: string; palette?: string; sandbox_dir?: string; adopt?: boolean; manual_reviewed?: boolean; caption?: string },
  ) =>
    reqJson<Record<string, unknown>>(
      `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/redo`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
    ),

  getModelProfile: () => reqJson<ModelProfileResponse>("/api/model_profile"),

  previewModelProfile: (profile: ModelProfileData, signal?: AbortSignal) =>
    reqJson<ModelProfileResponse>("/api/model_profile/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(profile),
      signal,
    }),

  saveModelProfile: (profile: ModelProfileData, apiKey?: string) =>
    reqJson<ModelProfileResponse>("/api/model_profile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ profile, ...(apiKey ? { apiKey } : {}) }),
    }),

  discoverModels: (baseUrl: string, apiType: ApiType, apiKey: string) =>
    reqJson<{ ok: boolean; models: DiscoveredModel[]; count: number; error?: string; endpoint?: string }>(
      "/api/model_config/models",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ baseUrl, apiType, apiKey }),
      },
    ),

  testConnection: (baseUrl: string, apiType: ApiType, apiKey: string, modelId: string) =>
    reqJson<{ ok: boolean; model_id?: string; error?: string }>(
      "/api/model_config/test",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ baseUrl, apiType, apiKey, modelId }),
      },
    ),

  getFigureTemplates: () => reqJson<FigureTemplatesResponse>("/api/figures/templates"),

  artifactDownloadUrl: (projectId: string, relPath: string, inline = false) =>
    `/api/workspaces/${encodeURIComponent(projectId)}/artifacts/download?path=${encodeURIComponent(relPath)}&inline=${inline ? "true" : "false"}`,

  exportZipUrl: (projectId: string) => `/api/workspaces/${encodeURIComponent(projectId)}/export`,
};
