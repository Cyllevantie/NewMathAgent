/* Typed HTTP client for scientific figure catalog, reference pool, color prefs, Figure Workbench, and full Figure Studio. */

import type {
  DataChartOverlayAnnotation,
  DataChartStyleOpts,
  DiagramScene,
  FigureCandidateItem,
  FigureColorPrefs,
  FlowchartTemplateItem,
  SciChartCatalogItem,
  SciIconDef,
  ScientificColormap,
  ScientificPalette,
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
  prefs: FigureColorPrefs;
  counts: {
    palettes: number;
    colormaps: number;
    icons: number;
    flowcharts: number;
    charts: number;
    recipes: number;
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
  sheet_url?: string;
}

export class FiguresApiHttpError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = "FiguresApiHttpError";
    this.status = status;
  }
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
    throw new FiguresApiHttpError(resp.status, msg);
  }
  return resp.json() as Promise<T>;
}

export async function fetchFiguresCatalog(includeScenes = true): Promise<FiguresCatalogResponse> {
  return reqJson<FiguresCatalogResponse>(`/api/figures/catalog?include_scenes=${includeScenes ? "true" : "false"}`);
}

export async function saveFigureColorPrefs(prefs: Partial<FigureColorPrefs>, keepalive = false): Promise<FigureColorPrefs> {
  const data = await reqJson<{ ok: boolean; prefs: FigureColorPrefs }>("/api/figures/color-prefs", {
    method: "PUT",
    keepalive,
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
  signal?: AbortSignal,
): Promise<{ ok: boolean; job_id: string; status: string; elapsed_s: number }> {
  return reqJson<{ ok: boolean; job_id: string; status: string; elapsed_s: number }>(
    `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/regenerate/start`,
    {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    },
  );
}

export interface PollRegenOptions {
  signal?: AbortSignal;
  pollIntervalMs?: number;
  maxWaitMs?: number;
  maxTransientErrors?: number;
}

function makeAbortError(): Error {
  const err = new Error("图件重新生成轮询已取消。");
  err.name = "AbortError";
  return err;
}

function sleepAbortable(ms: number, signal?: AbortSignal): Promise<void> {
  if (signal?.aborted) return Promise.reject(makeAbortError());
  return new Promise((resolve, reject) => {
    const onAbort = () => {
      globalThis.clearTimeout(timer);
      reject(makeAbortError());
    };
    const timer = globalThis.setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

function isTransientPollError(err: unknown): boolean {
  if (err instanceof FiguresApiHttpError) {
    return err.status === 429 || err.status === 502 || err.status === 503 || err.status === 504;
  }
  if (err instanceof Error && err.name === "AbortError") return false;
  // Network/connection drop (fetch TypeError, etc.)
  return err instanceof TypeError;
}

export async function pollFigureRegenerationJob(
  projectId: string,
  figId: string,
  jobId: string,
  onProgress?: (elapsedSec: number) => void,
  signalOrOpts?: AbortSignal | PollRegenOptions,
): Promise<FigureCandidatesResponse & { ok: boolean; version?: FigureCandidateItem }> {
  const opts: PollRegenOptions =
    signalOrOpts && "aborted" in signalOrOpts ? { signal: signalOrOpts } : signalOrOpts || {};
  const signal = opts.signal;
  const pollIntervalMs = opts.pollIntervalMs ?? 1500;
  const maxWaitMs = opts.maxWaitMs ?? 15 * 60 * 1000;
  const maxTransientErrors = opts.maxTransientErrors ?? 5;
  const statusUrl = `/api/workspaces/${encodeURIComponent(projectId)}/figures/${encodeURIComponent(figId)}/regenerate/status/${encodeURIComponent(jobId)}`;
  const startWall = Date.now();
  let consecutiveErrors = 0;

  while (Date.now() - startWall < maxWaitMs) {
    await sleepAbortable(pollIntervalMs, signal);
    let st: {
      job_id: string;
      status: "running" | "done" | "error";
      elapsed_s: number;
      error?: string;
      result?: FigureCandidatesResponse & { ok: boolean; version?: FigureCandidateItem };
    };
    try {
      st = await reqJson(statusUrl, signal ? { signal } : undefined);
      consecutiveErrors = 0;
    } catch (err) {
      if (signal?.aborted || (err instanceof Error && err.name === "AbortError")) {
        throw makeAbortError();
      }
      if (isTransientPollError(err) && consecutiveErrors < maxTransientErrors) {
        consecutiveErrors += 1;
        continue;
      }
      throw err;
    }
    if (onProgress) onProgress(Math.round(st.elapsed_s || (Date.now() - startWall) / 1000));
    if (st.status === "done") {
      if (st.result) return st.result;
      throw new Error(st.error || "重新生成已完成但未返回图件结果，请刷新历史绘图查看。");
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
  signal?: AbortSignal,
): Promise<FigureCandidatesResponse & { ok: boolean; version?: FigureCandidateItem }> {
  const started = await startFigureRegeneration(projectId, figId, payload, signal);
  if (onStarted) onStarted(started.job_id);
  return pollFigureRegenerationJob(projectId, figId, started.job_id, onProgress, signal);
}
