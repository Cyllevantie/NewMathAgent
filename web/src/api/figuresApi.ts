/* Typed HTTP client for scientific figure catalog, reference pool, color prefs, Figure Workbench, and full Figure Studio. */

import type {
  DataChartOverlayAnnotation,
  DataChartStyleOpts,
  DiagramScene,
  FigureCandidateItem,
  FigureColorPrefs,
  FlowchartTemplateItem,
  ReferencePoolItem,
  SciChartCatalogItem,
  SciIconDef,
  ScientificColormap,
  ScientificPalette,
  StudioProofReport,
  StudioProposalItem,
  StudioStateEntry,
} from "../types/figures";

export interface FiguresCatalogResponse {
  palettes: ScientificPalette[];
  colormaps: ScientificColormap[];
  default_favorite_palettes: string[];
  default_favorite_colormaps: string[];
  icons: SciIconDef[];
  icon_categories: string[];
  flowcharts: FlowchartTemplateItem[];
  charts: SciChartCatalogItem[];
  reference_pool?: ReferencePoolItem[];
  prefs: FigureColorPrefs;
  counts: {
    palettes: number;
    colormaps: number;
    icons: number;
    flowcharts: number;
    charts: number;
    recipes: number;
    references?: number;
  };
}

export interface WorkbenchFigureLoadResponse {
  fig_id: string;
  title: string;
  caption: string;
  mode: "scene" | "data" | "html_live";
  extracted_from_html?: boolean;
  palette_id: string;
  cmap_id: string;
  template_id?: string;
  has_python_source?: boolean;
  scene?: DiagramScene | null;
  html_content?: string;
  html_width_mm?: number;
  html_height_mm?: number;
  html_width_px?: number;
  html_height_px?: number;
  svg_content?: string;
  svg_width_px?: number;
  svg_height_px?: number;
  svg_color_scope?: string;
  custom_colors?: string[] | null;
  custom_cmap_stops?: string[] | null;
  alpha_pct?: number;
  annotations: DataChartOverlayAnnotation[];
  style_opts: DataChartStyleOpts;
  preview_url: string;
  candidates: FigureCandidateItem[];
  selected_candidate: string;
}

export interface FigureCandidatesResponse {
  fig_id: string;
  kind?: string;
  topic?: string;
  selected_candidate: string;
  reference_template_id?: string;
  palette_id?: string;
  cmap_id?: string;
  candidates: FigureCandidateItem[];
  states_by_artist?: Record<string, StudioStateEntry[]>;
  last_proposals?: StudioProposalItem[];
  last_proposals_summary?: string;
  last_proof?: StudioProofReport;
  before_after_url?: string;
  sheet_url?: string;
}

async function reqJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!resp.ok) {
    let msg = `HTTP ${resp.status}`;
    try {
      const data = await resp.json();
      msg = typeof data?.detail === "string" ? data.detail : data?.detail?.message || msg;
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(msg);
  }
  return resp.json() as Promise<T>;
}

export async function fetchFiguresCatalog(includeScenes = true): Promise<FiguresCatalogResponse> {
  return reqJson<FiguresCatalogResponse>(`/api/figures/catalog?include_scenes=${includeScenes ? "true" : "false"}`);
}

export async function fetchReferencePool(): Promise<ReferencePoolItem[]> {
  const data = await reqJson<{ references: ReferencePoolItem[] }>("/api/figures/reference-pool");
  return data.references || [];
}

export async function uploadReferencePoolImage(payload: {
  filename: string;
  data_base64: string;
  name?: string;
  grammar?: string;
  notes?: string;
}): Promise<ReferencePoolItem> {
  const data = await reqJson<{ ok: boolean; reference: ReferencePoolItem }>("/api/figures/reference-pool/upload", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return data.reference;
}

export async function deleteReferencePoolImage(refId: string): Promise<void> {
  await reqJson(`/api/figures/reference-pool/${encodeURIComponent(refId)}`, { method: "DELETE" });
}

export async function fetchFlowchartScene(templateId: string): Promise<DiagramScene> {
  const data = await reqJson<{ id: string; scene: DiagramScene }>(`/api/figures/scenes/${encodeURIComponent(templateId)}`);
  return data.scene;
}

export async function saveFigureColorPrefs(prefs: Partial<FigureColorPrefs>): Promise<FigureColorPrefs> {
  const data = await reqJson<{ ok: boolean; prefs: FigureColorPrefs }>("/api/figures/color-prefs", {
    method: "PUT",
    body: JSON.stringify(prefs),
  });
  return data.prefs;
}

export async function loadWorkspaceFigureWorkbench(
  projectId: string,
  figId: string,
  artistId?: string,
): Promise<WorkbenchFigureLoadResponse> {
  const qs = artistId ? `?artist_id=${encodeURIComponent(artistId)}` : "";
  return reqJson<WorkbenchFigureLoadResponse>(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/workbench${qs}`,
  );
}

export async function saveWorkspaceFigureWorkbench(
  projectId: string,
  figId: string,
  payload: {
    mode: "scene" | "data" | "html_live";
    title: string;
    caption: string;
    palette_id: string;
    custom_colors?: string[] | null;
    alpha_pct?: number;
    cmap_id?: string;
    custom_cmap_stops?: string[] | null;
    scene?: DiagramScene | null;
    html_content?: string | null;
    svg_content?: string | null;
    rendered_svg?: string | null;
    annotations?: DataChartOverlayAnnotation[];
    style_opts?: DataChartStyleOpts;
    rerun_script?: boolean;
    summary?: string;
  },
): Promise<{
  ok: boolean; fig_id: string; patch_id: string; preview_url: string; svg_content?: string;
  files?: { pdf: boolean; png: boolean; svg: boolean };
  paper_synced?: boolean; paper_sync_note?: string;
}> {
  return reqJson(`/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/workbench/save`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Render the current live-edited HTML canvas content on the backend into a high-resolution PNG Blob. */
export async function exportWorkbenchHtmlPng(
  projectId: string,
  payload: {
    html_content: string;
    width_px: number;
    height_px: number;
    palette_id: string;
    custom_colors?: string[] | null;
    alpha_pct?: number;
    cmap_id?: string;
    custom_cmap_stops?: string[] | null;
  },
): Promise<Blob> {
  const resp = await fetch(`/api/workspaces/${encodeURIComponent(projectId)}/figures/export/png`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    let msg = `HTTP ${resp.status}`;
    try {
      const data = await resp.json();
      msg = typeof data?.detail === "string" ? data.detail : data?.detail?.message || msg;
    } catch {
      /* ignore non-json */
    }
    throw new Error(msg);
  }
  return resp.blob();
}

export async function fetchFigureCandidates(projectId: string, figId: string): Promise<FigureCandidatesResponse> {
  return reqJson<FigureCandidatesResponse>(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/candidates`,
  );
}

export async function selectFigureCandidate(
  projectId: string,
  figId: string,
  artistId: string,
): Promise<{
  ok: boolean;
  fig_id: string;
  selected_candidate: string;
  patch_id: string;
  paper_synced?: boolean;
  paper_sync_note?: string;
}> {
  return reqJson(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/candidates/select`,
    {
      method: "POST",
      body: JSON.stringify({ artist_id: artistId }),
    },
  );
}

export async function generateFigureCandidates(
  projectId: string,
  figId: string,
  payload: {
    topic?: string;
    section?: string;
    caption?: string;
    kind?: "first_figure" | "experiment" | "appendix";
    render_engine?: "auto" | "python" | "html";
    form_variant?: "first" | "second";
    artist_count?: number;
    palette_id?: string;
    custom_colors?: string[] | null;
    alpha_pct?: number;
    cmap_id?: string;
    custom_cmap_stops?: string[] | null;
    reference_template_id?: string;
    template_mode?: "auto" | "reference" | "beautify_base";
    preferred_ref_ids?: string[];
  },
): Promise<FigureCandidatesResponse & { ok: boolean }> {
  return reqJson(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/candidates/generate`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export interface ActiveRegenJobInfo {
  job_id: string;
  fig_id: string;
  base_artist_id: string;
  base_label: string;
  topic: string;
  instruction: string;
  elapsed_s: number;
}

export interface RegenerateFigurePayload {
  topic?: string;
  section?: string;
  caption?: string;
  instruction?: string;
  regions?: Array<Record<string, unknown>>;
  base_artist_id?: string;
  base_label?: string;
  record_user_chat?: boolean;
  record_assistant_chat?: boolean;
  chat_stacks?: Array<Record<string, unknown>>;
  palette_id?: string;
  custom_colors?: string[] | null;
  alpha_pct?: number;
  cmap_id?: string;
  custom_cmap_stops?: string[] | null;
  reference_template_id?: string;
}

export async function fetchActiveRegenerations(projectId: string): Promise<ActiveRegenJobInfo[]> {
  const data = await reqJson<{ project_id: string; jobs: ActiveRegenJobInfo[] }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/regenerate/active`,
  );
  return data.jobs || [];
}

export async function startFigureRegeneration(
  projectId: string,
  figId: string,
  payload: RegenerateFigurePayload,
): Promise<{ ok: boolean; job_id: string; status: string; elapsed_s: number }> {
  return reqJson<{ ok: boolean; job_id: string; status: string; elapsed_s: number }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/regenerate/start`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function pollFigureRegenerationJob(
  projectId: string,
  figId: string,
  jobId: string,
  onProgress?: (elapsedSec: number) => void,
): Promise<FigureCandidatesResponse & { ok: boolean; version?: FigureCandidateItem }> {
  const statusUrl = `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/regenerate/status/${encodeURIComponent(jobId)}`;
  const maxWaitMs = 15 * 60 * 1000;
  const startWall = Date.now();
  while (Date.now() - startWall < maxWaitMs) {
    await new Promise((resolve) => window.setTimeout(resolve, 1500));
    const st = await reqJson<{
      job_id: string;
      status: "running" | "done" | "error";
      elapsed_s: number;
      error?: string;
      result?: FigureCandidatesResponse & { ok: boolean; version?: FigureCandidateItem };
    }>(statusUrl);
    if (onProgress) onProgress(Math.round(st.elapsed_s || (Date.now() - startWall) / 1000));
    if (st.status === "done" && st.result) {
      return st.result;
    }
    if (st.status === "error") {
      throw new Error(st.error || "重新生成图件失败。");
    }
  }
  throw new Error("重新生成等待超时，请稍后刷新历史绘图查看结果。");
}

export async function regenerateFigureVersion(
  projectId: string,
  figId: string,
  payload: RegenerateFigurePayload,
  onProgress?: (elapsedSec: number) => void,
  onStarted?: (jobId: string) => void,
): Promise<FigureCandidatesResponse & { ok: boolean; version?: FigureCandidateItem }> {
  const started = await startFigureRegeneration(projectId, figId, payload);
  if (onStarted) onStarted(started.job_id);
  return pollFigureRegenerationJob(projectId, figId, started.job_id, onProgress);
}

export async function studioSay(
  projectId: string,
  figId: string,
  payload: {
    instruction: string;
    artist_id?: string;
    given_images?: Array<{ name: string; data_base64: string }>;
    palette_id?: string;
    custom_colors?: string[] | null;
    alpha_pct?: number;
    cmap_id?: string;
    custom_cmap_stops?: string[] | null;
  },
): Promise<FigureCandidatesResponse & { ok: boolean }> {
  return reqJson(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/studio/say`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function studioRefine(
  projectId: string,
  figId: string,
  payload: {
    artist_id?: string;
    palette_id?: string;
    custom_colors?: string[] | null;
    alpha_pct?: number;
    cmap_id?: string;
    custom_cmap_stops?: string[] | null;
  },
): Promise<FigureCandidatesResponse & { ok: boolean }> {
  return reqJson(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/studio/refine`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function studioRecolour(
  projectId: string,
  figId: string,
  payload: {
    artist_id?: string;
    palette_ids?: string[];
    cmap_id?: string;
    alpha_pct?: number;
  },
): Promise<FigureCandidatesResponse & { ok: boolean }> {
  return reqJson(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/studio/recolour`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function studioPropose(
  projectId: string,
  figId: string,
  payload: { artist_id?: string },
): Promise<{ ok: boolean; summary: string; proposals: StudioProposalItem[] }> {
  return reqJson(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/studio/propose`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function studioProof(
  projectId: string,
  figId: string,
  payload: { artist_id?: string; auto_correct?: boolean },
): Promise<FigureCandidatesResponse & StudioProofReport & { ok: boolean }> {
  return reqJson(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/studio/proof`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function studioRollback(
  projectId: string,
  figId: string,
  payload: { artist_id: string; state_num: number },
): Promise<FigureCandidatesResponse & { ok: boolean; restored_state: number }> {
  return reqJson(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/studio/rollback`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}
