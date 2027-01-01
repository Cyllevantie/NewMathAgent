/* Pure helpers, persistence wrappers, key migration, bounded undo/redo stack operations,
 * template/draft constructors, and regeneration state mapping for FigureStudioContext. */

import type { ActiveRegenJobInfo, FiguresCatalogResponse, WorkbenchFigureLoadResponse } from "../api/figuresApi";
import {
  canonicalPaletteId,
  derivePaletteTokens,
  FALLBACK_COLORMAPS,
  FALLBACK_PALETTES,
  normalizeHex,
  sampleColormap,
} from "../lib/figures/paletteEngine";
import { readWorkbenchDrafts, storeWorkbenchDraftChanges } from "../lib/figures/workbenchDrafts";
import type {
  AtlasFloatingPreview,
  DataChartStyleOpts,
  DiagramScene,
  FigureColorPrefs,
  FlowchartTemplateItem,
  SciChartCatalogItem,
  ScientificColormap,
  ScientificPalette,
  WorkbenchItemState,
} from "../types/figures";
import type { ComposerRegion, ComposerSlot, DragItem, FigureItem } from "../types/studio";

export const PREFS_STORAGE_KEY = "nma_figure_color_prefs_v3";
export const WORK_FIGS_CACHE_KEY = "nma_wb_work_figs_v1";
export const ACTIVE_WB_KEY_STORAGE = "nma_wb_active_key_v1";
export const DEFAULT_ACTIVE_WB_KEY = "draft:starter";

export const DEFAULT_FAV_PALS = [
  "cur_npg",
  "cur_science",
  "cur_lancet",
  "cur_nejm",
  "cur_okabe",
  "cur_slate_teal",
  "cur_morandi",
  "cur_tol_muted",
];
export const DEFAULT_FAV_CMAPS = ["parula", "coolwarm", "viridis", "cividis", "rdbu", "mako"];

export const DEFAULT_DATA_CHART_STYLE_OPTS: DataChartStyleOpts = {
  lineWidth: 2.1,
  fontSize: 10,
  fontFamily: "sans",
  gridMode: "y",
  legendLoc: "upper-right",
};

export const MAX_UNDO_DEPTH = 50;
export const MAX_COLOR_HISTORY = 30;

export interface UndoCoalesceState {
  key: string;
  ts: number;
  kind: string;
}

export const EMPTY_UNDO_COALESCE: UndoCoalesceState = { key: "", ts: 0, kind: "" };

export interface CandidatesModalTarget {
  workId: string;
  figId: string;
  title: string;
  paletteId: string;
  tplId?: string;
  kind?: "first_figure" | "experiment" | "appendix";
  focusNonce?: number;
}

export interface RegenJobState {
  workId: string;
  figId: string;
  title: string;
  baseArtistId: string;
  baseLabel?: string;
  instruction?: string;
  jobId?: string;
  elapsedSec: number;
}

export interface ComposerRegenTarget {
  figId: string;
  title: string;
  tplId?: string;
  paletteId?: string;
  baseArtistId?: string;
  baseLabel?: string;
  regions: ComposerRegion[];
}

/* -------------------------------------------------------------------------- */
/*  Storage & IndexedDB Persistence Wrappers                                  */
/* -------------------------------------------------------------------------- */

export function readCachedWorkFigures(): Record<string, FigureItem[]> {
  try {
    const raw = localStorage.getItem(WORK_FIGS_CACHE_KEY);
    if (!raw) return {};
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? (parsed as Record<string, FigureItem[]>) : {};
  } catch {
    return {};
  }
}

export function writeCachedWorkFigures(map: Record<string, FigureItem[]>): void {
  try {
    const entries = Object.entries(map).slice(-6);
    localStorage.setItem(WORK_FIGS_CACHE_KEY, JSON.stringify(Object.fromEntries(entries)));
  } catch {
    /* ignore storage quota errors */
  }
}

export function areWorkFiguresSnapshotsEqual(
  existing: FigureItem[] | undefined,
  next: FigureItem[],
): boolean {
  return Boolean(
    existing &&
      existing.length === next.length &&
      existing.every(
        (f, i) =>
          f.id === next[i].id &&
          f.previewUrl === next[i].previewUrl &&
          f.workbenchMode === next[i].workbenchMode &&
          f.title === next[i].title,
      ),
  );
}

export function readLocalPrefs(): Partial<FigureColorPrefs> {
  try {
    const raw = localStorage.getItem(PREFS_STORAGE_KEY);
    if (!raw) return {};
    return JSON.parse(raw) as Partial<FigureColorPrefs>;
  } catch {
    return {};
  }
}

export function mergeAndWriteLocalPrefs(batch: Partial<FigureColorPrefs>): void {
  try {
    const merged = { ...readLocalPrefs(), ...batch };
    localStorage.setItem(PREFS_STORAGE_KEY, JSON.stringify(merged));
  } catch {
    /* ignore quota errors */
  }
}

export function readPersistedActiveWbKey(): string {
  try {
    return localStorage.getItem(ACTIVE_WB_KEY_STORAGE) || DEFAULT_ACTIVE_WB_KEY;
  } catch {
    return DEFAULT_ACTIVE_WB_KEY;
  }
}

export function writePersistedActiveWbKey(key: string): void {
  try {
    localStorage.setItem(ACTIVE_WB_KEY_STORAGE, key);
  } catch {
    /* ignore */
  }
}

export function hydrateWorkbenchDrafts(): Promise<WorkbenchItemState[]> {
  return readWorkbenchDrafts();
}

export function persistWorkbenchDraftChanges(
  previous: WorkbenchItemState[],
  next: WorkbenchItemState[],
): Promise<void> {
  return storeWorkbenchDraftChanges(previous, next);
}

export function mergeHydratedDraftItems(
  prevDrafts: WorkbenchItemState[],
  hydratedItems: WorkbenchItemState[],
): WorkbenchItemState[] {
  return [
    ...prevDrafts,
    ...hydratedItems.filter(
      (item) => item.key.startsWith("draft:") && !prevDrafts.some((d) => d.key === item.key),
    ),
  ];
}

export function mergeHydratedWorkCache(
  prevCache: Record<string, WorkbenchItemState>,
  hydratedItems: WorkbenchItemState[],
): Record<string, WorkbenchItemState> {
  return {
    ...Object.fromEntries(
      hydratedItems.filter((item) => item.key.startsWith("work:")).map((item) => [item.key, item]),
    ),
    ...prevCache,
  };
}

export function collectPersistableWorkbenchItems(
  drafts: WorkbenchItemState[],
  workCache: Record<string, WorkbenchItemState>,
): WorkbenchItemState[] {
  return [...drafts, ...Object.values(workCache).filter((item) => item.dirty)];
}

/* -------------------------------------------------------------------------- */
/*  Draft / Work Key Parsing, Cloning & Migration Helpers                     */
/* -------------------------------------------------------------------------- */

export function deepClone<T>(v: T): T {
  return JSON.parse(JSON.stringify(v)) as T;
}

// Fast structural clone for WorkbenchItemState: keeps large immutable svgContent/htmlContent strings zero-copy!
export function cloneWorkbenchItem(item: WorkbenchItemState): WorkbenchItemState {
  return {
    ...item,
    customColors: item.customColors ? [...item.customColors] : undefined,
    styleOpts: item.styleOpts ? { ...item.styleOpts } : undefined,
    annotations: item.annotations.map((a) => ({ ...a })),
    scene: item.scene ? deepClone(item.scene) : undefined,
  };
}

export function makeWorkItemKey(workId: string, figId: string): string {
  return `work:${workId}:${figId}`;
}

export function isWorkItemKey(key: string): boolean {
  return key.startsWith("work:");
}

export function isDraftItemKey(key: string): boolean {
  return key.startsWith("draft:");
}

export function parseWorkItemKey(key: string): { workId: string; figId: string } | null {
  if (!key.startsWith("work:")) return null;
  const parts = key.split(":");
  if (parts.length < 3) return null;
  const workId = parts[1] || "";
  const figId = parts.slice(2).join(":");
  if (!workId || !figId) return null;
  return { workId, figId };
}

export function deriveDraftSaveFigureId(item: WorkbenchItemState): string {
  return item.sourceFigId || `fig_wb_${item.key.replace(/[^\w-]/g, "_").slice(-24)}`;
}

export function rekeyHistoryStack(
  stack: WorkbenchItemState[] | undefined,
  workKey: string,
  workId: string,
  targetFigId: string,
): WorkbenchItemState[] | undefined {
  if (!stack) return undefined;
  return stack.map((snap) => ({
    ...snap,
    key: workKey,
    sourceWorkId: workId,
    sourceFigId: targetFigId,
  }));
}

export function buildMigratedDraftItem(params: {
  baseDraft: WorkbenchItemState;
  activeItem: WorkbenchItemState;
  stillSame: boolean;
  workKey: string;
  workId: string;
  targetFigId: string;
  htmlToSave: string | null;
  svgToSave: string | null;
  resSvgContent?: string;
  resPreviewUrl?: string;
}): WorkbenchItemState {
  const {
    baseDraft,
    activeItem,
    stillSame,
    workKey,
    workId,
    targetFigId,
    htmlToSave,
    svgToSave,
    resSvgContent,
    resPreviewUrl,
  } = params;
  return {
    ...baseDraft,
    key: workKey,
    sourceWorkId: workId,
    sourceFigId: targetFigId,
    ...(stillSame
      ? {
          htmlContent: activeItem.mode === "html_live" && htmlToSave ? htmlToSave : baseDraft.htmlContent,
          svgContent:
            activeItem.mode === "data" ? resSvgContent || svgToSave || baseDraft.svgContent : baseDraft.svgContent,
          dirty: false,
        }
      : {}),
    previewUrl: resPreviewUrl || baseDraft.previewUrl,
    sourcePreviewUrl: resPreviewUrl || baseDraft.sourcePreviewUrl,
  };
}

export function parsePreviewUrlStamp(url?: string): { pathname: string; path: string; stamps: string[] } | null {
  if (!url) return null;
  try {
    const parsed = new URL(url, "http://localhost");
    const path = parsed.searchParams.get("path") || "";
    const v = parsed.searchParams.get("v") || "";
    const stamps = v ? v.split(".").filter(Boolean) : [];
    return { pathname: parsed.pathname, path, stamps };
  } catch {
    return null;
  }
}

function previewStampsMatch(a: string, b: string): boolean {
  return a === b || a.startsWith(`${b}-`) || b.startsWith(`${a}-`);
}

export function previewUrlsMatch(a?: string, b?: string): boolean {
  if (!a || !b) return false;
  if (a === b) return true;
  const pa = parsePreviewUrlStamp(a);
  const pb = parsePreviewUrlStamp(b);
  if (!pa || !pb || pa.pathname !== pb.pathname || pa.path !== pb.path) return false;
  if (!pa.stamps.length || !pb.stamps.length) return false;
  if (pa.stamps.length === pb.stamps.length) {
    return pa.stamps.every((s, i) => previewStampsMatch(s, pb.stamps[i]));
  }
  if (pa.stamps.length === 1 && previewStampsMatch(pa.stamps[0], pb.stamps[0])) return true;
  if (pb.stamps.length === 1 && previewStampsMatch(pa.stamps[0], pb.stamps[0])) return true;
  return false;
}

export function isWorkbenchCacheStale(
  cached: Pick<WorkbenchItemState, "dirty" | "previewUrl" | "sourcePreviewUrl"> | undefined,
  currentPreviewUrl: string | undefined,
): boolean {
  if (!cached || cached.dirty || !currentPreviewUrl) return false;
  const baseline = cached.sourcePreviewUrl || cached.previewUrl;
  if (!baseline) return false;
  return !previewUrlsMatch(baseline, currentPreviewUrl);
}

/* -------------------------------------------------------------------------- */
/*  Undo / Redo Coalescing & Bounded Stack Operations                         */
/* -------------------------------------------------------------------------- */

/** Decide whether a recorded workbench edit can coalesce into the previous undo snapshot.
 *  Only continuous edits with an explicit non-discrete undoGroup coalesce within the window;
 *  destructive / discrete actions (delete, insert, drag, global ops, or omitted group) always
 *  start a distinct undo entry so they are never merged into prior typing or formatting. */
export function shouldCoalesceUndo(
  last: { key: string; ts: number; kind: string },
  next: { key: string; ts: number; kind?: string; forceSeparate?: boolean },
  windowMs = 600,
): boolean {
  if (next.forceSeparate) return false;
  const nextKind = next.kind || "";
  if (!nextKind || nextKind === "explicit" || nextKind.startsWith("discrete:")) return false;
  return last.key === next.key && last.kind === nextKind && next.ts - last.ts < windowMs;
}

export function pushBoundedUndoStack(
  undoMap: Record<string, WorkbenchItemState[]>,
  redoMap: Record<string, WorkbenchItemState[]>,
  key: string,
  snap: WorkbenchItemState,
  maxDepth = MAX_UNDO_DEPTH,
): void {
  const stack = undoMap[key] || [];
  stack.push(cloneWorkbenchItem(snap));
  while (stack.length > maxDepth) stack.shift();
  undoMap[key] = stack;
  redoMap[key] = [];
}

export function popUndoSnapshot(
  undoMap: Record<string, WorkbenchItemState[]>,
  redoMap: Record<string, WorkbenchItemState[]>,
  key: string,
  current: WorkbenchItemState,
): WorkbenchItemState | null {
  const stack = undoMap[key];
  if (!stack || !stack.length) return null;
  const prevSnap = stack.pop()!;
  const rStack = redoMap[key] || [];
  rStack.push(cloneWorkbenchItem(current));
  redoMap[key] = rStack;
  return { ...prevSnap, dirty: true };
}

export function popRedoSnapshot(
  undoMap: Record<string, WorkbenchItemState[]>,
  redoMap: Record<string, WorkbenchItemState[]>,
  key: string,
  current: WorkbenchItemState,
): WorkbenchItemState | null {
  const rStack = redoMap[key];
  if (!rStack || !rStack.length) return null;
  const nextSnap = rStack.pop()!;
  const stack = undoMap[key] || [];
  stack.push(cloneWorkbenchItem(current));
  undoMap[key] = stack;
  return { ...nextSnap, dirty: true };
}

export function pushBoundedStringHistory(
  history: string[],
  value: string,
  maxLen = MAX_COLOR_HISTORY,
): void {
  history.push(value);
  while (history.length > maxLen) history.shift();
}

/* -------------------------------------------------------------------------- */
/*  Default Template / Draft / Payload Constructors                           */
/* -------------------------------------------------------------------------- */

export function defaultBlankScene(): DiagramScene {
  return {
    schema_version: 1,
    canvas: { w: 760, h: 420, paper_width_mm: 160, bg: "#FFFFFF" },
    groups: [{ id: "g1", label: "阶段一：模型构建", x: 30, y: 30, w: 700, h: 350, role: "slot-1", dashed: true }],
    nodes: [
      {
        id: "n1",
        kind: "pill",
        x: 70,
        y: 170,
        w: 148,
        h: 52,
        label: "数据与边界输入",
        icon: "database",
        role: "slot-1",
        style: { fontSize: 12, bold: true, r: 26 },
      },
      {
        id: "n2",
        kind: "card",
        x: 294,
        y: 162,
        w: 172,
        h: 68,
        label: "核心数学模型",
        secondary: "目标与约束联合求解",
        icon: "cpu",
        role: "slot-2",
        style: { fontSize: 12, bold: true, r: 10 },
      },
      {
        id: "n3",
        kind: "card",
        x: 540,
        y: 162,
        w: 156,
        h: 68,
        label: "验证与方案输出",
        secondary: "灵敏度与稳健性校验",
        icon: "award",
        role: "slot-3",
        style: { fontSize: 12, bold: true, r: 10 },
      },
    ],
    edges: [
      { id: "e1", from: "n1", to: "n2", fromPort: "right", toPort: "left", kind: "ortho", arrow: "end", sw: 1.6 },
      { id: "e2", from: "n2", to: "n3", fromPort: "right", toPort: "left", kind: "ortho", arrow: "end", sw: 1.6 },
    ],
  };
}

export function normalizeEditableCmapStops(stops: string[]): string[] {
  if (!stops || stops.length <= 6) {
    return stops?.length ? [...stops] : FALLBACK_COLORMAPS[0].stops.slice(0, 5);
  }
  // Preserve exact endpoints and exact midpoint for diverging/9-stop colormaps (5 stops: 0, 0.25, 0.5, 0.75, 1)
  return [0, 0.25, 0.5, 0.75, 1].map((t) => sampleColormap(stops, t));
}

export function buildWorkbenchItemFromPayload(params: {
  key: string;
  workId: string;
  figId: string;
  payload: WorkbenchFigureLoadResponse;
  fig?: FigureItem;
  isHistoricalVersion?: boolean;
  fallbackPaletteId: string;
  fallbackCmapId: string;
}): WorkbenchItemState {
  const { key, workId, figId, payload, fig, isHistoricalVersion = false, fallbackPaletteId, fallbackCmapId } = params;
  return {
    key,
    sourceWorkId: workId,
    sourceFigId: figId,
    title: payload.title || fig?.title || figId,
    caption: payload.caption || fig?.caption || "",
    mode: payload.mode,
    paletteId: payload.palette_id || fig?.palette || fallbackPaletteId,
    cmapId: payload.cmap_id || fig?.cmapId || fallbackCmapId,
    scene: payload.scene ? deepClone(payload.scene) : undefined,
    htmlContent: payload.html_content || undefined,
    htmlWidthPx: payload.html_width_px || undefined,
    htmlHeightPx: payload.html_height_px || undefined,
    svgContent: payload.svg_content || undefined,
    svgWidthPx: payload.svg_width_px || undefined,
    svgHeightPx: payload.svg_height_px || undefined,
    svgColorScope: payload.svg_color_scope || undefined,
    customColors: payload.custom_colors,
    customCmapStops: payload.custom_cmap_stops,
    alphaPct: payload.alpha_pct,
    previewUrl: payload.preview_url || fig?.previewUrl,
    sourcePreviewUrl: isHistoricalVersion
      ? payload.preview_url || undefined
      : fig?.previewUrl || payload.preview_url,
    hasPythonSource: Boolean(payload.has_python_source),
    styleOpts: payload.style_opts || { lineWidth: 2.1, fontSize: 10, fontFamily: "sans", gridMode: "y" },
    annotations: payload.annotations || [],
  };
}

export function buildWorkbenchItemFromWorkFigure(params: {
  workId: string;
  fig: FigureItem;
  flowcharts: FlowchartTemplateItem[];
  fallbackPaletteId: string;
  fallbackCmapId: string;
}): WorkbenchItemState {
  const { workId, fig, flowcharts, fallbackPaletteId, fallbackCmapId } = params;
  const key = makeWorkItemKey(workId, fig.id);
  const tpl = flowcharts.find((t) => t.id === fig.tplId);
  const inferredMode: WorkbenchItemState["mode"] =
    fig.workbenchMode === "html_live" ? "html_live" : fig.hasScene ? "scene" : "data";
  return {
    key,
    sourceWorkId: workId,
    sourceFigId: fig.id,
    title: fig.title,
    caption: fig.caption,
    mode: inferredMode,
    paletteId: fig.palette || fallbackPaletteId,
    cmapId: fig.cmapId || fallbackCmapId,
    scene: inferredMode === "scene" && tpl?.scene ? deepClone(tpl.scene) : undefined,
    previewUrl: fig.previewUrl,
    sourcePreviewUrl: fig.previewUrl,
    annotations: [],
    styleOpts: { ...DEFAULT_DATA_CHART_STYLE_OPTS },
  };
}

export function buildFlowchartDraftItem(
  tpl: FlowchartTemplateItem,
  opts: {
    key: string;
    workId?: string;
    paletteId: string;
    customColors: string[];
    alphaPct: number;
    cmapId: string;
  },
): { item: WorkbenchItemState; isHtmlTpl: boolean } {
  const isHtmlTpl = tpl.render_mode === "html" || !tpl.scene;
  const base = {
    key: opts.key,
    sourceWorkId: opts.workId || undefined,
    title: tpl.title || tpl.name,
    caption: tpl.title || tpl.name,
    paletteId: opts.paletteId,
    customColors: [...opts.customColors],
    alphaPct: opts.alphaPct,
    cmapId: opts.cmapId,
    annotations: [],
  };
  if (isHtmlTpl) {
    return {
      isHtmlTpl: true,
      item: {
        ...base,
        mode: "html_live",
        htmlContent: "",
        htmlWidthPx: Math.max(480, tpl.width_px || 720),
        htmlHeightPx: Math.max(280, tpl.height_px || 420),
      },
    };
  }
  return {
    isHtmlTpl: false,
    item: {
      ...base,
      mode: "scene",
      scene: tpl.scene ? deepClone(tpl.scene) : defaultBlankScene(),
    },
  };
}

export function buildDataChartDraftItem(
  chart: SciChartCatalogItem,
  opts: {
    key: string;
    workId?: string;
    paletteId: string;
    customColors: string[];
    alphaPct: number;
    cmapId: string;
  },
): WorkbenchItemState {
  return {
    key: opts.key,
    sourceWorkId: opts.workId || undefined,
    title: chart.name,
    caption: chart.name,
    mode: "data",
    paletteId: opts.paletteId,
    customColors: [...opts.customColors],
    alphaPct: opts.alphaPct,
    cmapId: opts.cmapId,
    chartId: chart.id,
    styleOpts: { ...DEFAULT_DATA_CHART_STYLE_OPTS },
    annotations: [],
  };
}

export function buildBlankFlowchartDraftItem(opts: {
  key: string;
  index: number;
  workId?: string;
  paletteId: string;
  customColors: string[];
  alphaPct: number;
  cmapId: string;
}): WorkbenchItemState {
  return {
    key: opts.key,
    sourceWorkId: opts.workId || undefined,
    title: `空白流程图 ${opts.index}`,
    caption: "新建建模技术路线图",
    mode: "scene",
    paletteId: opts.paletteId,
    customColors: [...opts.customColors],
    alphaPct: opts.alphaPct,
    cmapId: opts.cmapId,
    scene: defaultBlankScene(),
    annotations: [],
  };
}

export function buildDuplicatedDraftItem(
  target: WorkbenchItemState,
  copyKey: string,
  workId?: string,
): WorkbenchItemState {
  return {
    ...cloneWorkbenchItem(target),
    key: copyKey,
    sourceWorkId: workId || undefined,
    sourceFigId: undefined,
    title: `${target.title}（副本）`,
  };
}

export function computeFloatingPreviewRect(
  kind: "flowchart" | "chart",
  existingCount: number,
  vw: number,
  vh: number,
): { x: number; y: number; w: number; h: number } {
  const offset = (existingCount % 6) * 28;
  const w =
    kind === "flowchart"
      ? Math.min(980, Math.max(700, Math.round(vw * 0.68)))
      : Math.min(860, Math.max(660, Math.round(vw * 0.6)));
  const h =
    kind === "flowchart"
      ? Math.min(680, Math.max(480, Math.round(vh * 0.72)))
      : Math.min(650, Math.max(480, Math.round(vh * 0.72)));
  const baseX = Math.round((vw - w) * 0.52);
  const baseY = Math.max(136, Math.round((vh - h) * 0.56));
  return {
    x: Math.max(28, Math.min(vw - w - 24, baseX + offset)),
    y: Math.max(48, Math.min(vh - h - 20, baseY + offset)),
    w,
    h,
  };
}

export function formatSavePaperToast(res: {
  fig_id: string;
  files?: { pdf?: boolean; png?: boolean; svg?: boolean };
  paper_synced?: boolean;
  paper_sync_note?: string;
}): string {
  const formats = [res.files?.pdf && "PDF", res.files?.png && "PNG", res.files?.svg && "SVG"].filter(Boolean);
  const saved = formats.length ? `已保存 ${formats.join(" / ")}` : "已保存图件配置";
  const sync = res.paper_synced ? "，已更新论文" : res.paper_sync_note ? `。${res.paper_sync_note}` : "";
  return `${saved}（${res.fig_id}）${sync}`;
}

export function sanitizePngExportFilename(title?: string): string {
  return `${(title || "figure").replace(/[^\w\u4e00-\u9fff-]+/g, "_")}_高清.png`;
}

/* -------------------------------------------------------------------------- */
/*  Figure Regeneration Polling & State Mapping Helpers                       */
/* -------------------------------------------------------------------------- */

export function serializeRegionsForApi(regions?: ComposerRegion[]) {
  return (regions || []).map((rg) => {
    const pin = rg.pin;
    const isBox =
      pin.mode === "box" &&
      pin.x1 !== undefined &&
      pin.x2 !== undefined &&
      pin.y1 !== undefined &&
      pin.y2 !== undefined;
    const x = isBox ? Math.min(pin.x1!, pin.x2!) : pin.cx;
    const y = isBox ? Math.min(pin.y1!, pin.y2!) : pin.cy;
    const width = isBox ? Math.abs(pin.x2! - pin.x1!) : 0;
    const height = isBox ? Math.abs(pin.y2! - pin.y1!) : 0;
    return {
      fig_id: rg.figId || "",
      file_path: rg.sourceFile,
      x: Number(x.toFixed(2)),
      y: Number(y.toFixed(2)),
      width: Number(width.toFixed(2)),
      height: Number(height.toFixed(2)),
      note: rg.note,
      region_label: rg.regionLabel,
    };
  });
}

export function buildRegenJobEntry(
  workId: string,
  job: ActiveRegenJobInfo,
  figures: FigureItem[],
): RegenJobState {
  const figObj = figures.find((f) => f.id === job.fig_id);
  const label = job.topic || figObj?.title || job.fig_id;
  return {
    workId,
    figId: job.fig_id,
    title: label,
    baseArtistId: job.base_artist_id || "__active__",
    baseLabel: job.base_label || undefined,
    instruction: job.instruction || undefined,
    jobId: job.job_id,
    elapsedSec: Math.round(job.elapsed_s || 0),
  };
}

/** Update elapsed seconds for an active regen job; returns null if job is absent or unchanged. */
export function patchRegenJobElapsed(
  map: Record<string, RegenJobState>,
  key: string,
  elapsedSec: number,
): Record<string, RegenJobState> | null {
  const cur = map[key];
  if (!cur || cur.elapsedSec === elapsedSec) return null;
  return { ...map, [key]: { ...cur, elapsedSec } };
}

export function patchRegenJobId(
  map: Record<string, RegenJobState>,
  key: string,
  jobId: string,
): Record<string, RegenJobState> | null {
  const cur = map[key];
  if (!cur || cur.jobId === jobId) return null;
  return { ...map, [key]: { ...cur, jobId } };
}

export function removeRegenJob(
  map: Record<string, RegenJobState>,
  key: string,
): Record<string, RegenJobState> {
  if (!(key in map)) return map;
  const next = { ...map };
  delete next[key];
  return next;
}

export function buildRegenUserBubbleMessage(params: {
  figId: string;
  label: string;
  baseLabel: string;
  userInstr: string;
  tplId?: string;
  paletteId?: string;
  baseArtistId?: string;
  figObj?: FigureItem;
  atlasPalette: string;
  regions?: ComposerRegion[];
}) {
  const { figId, label, baseLabel, userInstr, tplId, paletteId, baseArtistId, figObj, atlasPalette, regions } = params;
  const chipItem: DragItem = {
    kind: "figure",
    id: figId,
    tplId: tplId || figObj?.tplId || "flow-t001",
    palette: paletteId || figObj?.palette || atlasPalette,
    title: baseLabel ? `${label} · ${baseLabel}` : label,
    file: figObj?.file || `figures/${figId}.png`,
    previewUrl: figObj?.previewUrl,
    artistId: baseArtistId,
    artistLabel: baseLabel || undefined,
  };
  const bubbleText = userInstr
    ? userInstr
    : baseLabel
      ? `基于历史版本「${baseLabel}」重新生成「${label}」（保持原论文版面尺寸不变）。`
      : `基于当前图重新生成「${label}」（保持原论文版面尺寸不变）。`;
  return {
    type: "user" as const,
    text: bubbleText,
    regions: regions && regions.length ? regions : undefined,
    slots: [{ items: [chipItem] }],
  };
}

export function collectComposerRegenTargets(
  slots: ComposerSlot[],
  regions: ComposerRegion[],
  figures: FigureItem[],
): ComposerRegenTarget[] {
  const targetMap = new Map<string, ComposerRegenTarget>();

  for (const sl of slots) {
    const atlasInSlot = sl.items.find((it) => it.kind === "atlas");
    for (const it of sl.items) {
      if (it.kind !== "figure" || !it.id) continue;
      const figObj = figures.find((f) => f.id === it.id);
      if (!figObj) continue;
      const prev = targetMap.get(it.id);
      targetMap.set(it.id, {
        figId: it.id,
        title: figObj.title || it.title,
        tplId: atlasInSlot?.tplId || prev?.tplId || "",
        paletteId: atlasInSlot?.palette || it.palette || prev?.paletteId || figObj.palette,
        baseArtistId: it.artistId || prev?.baseArtistId,
        baseLabel: it.artistLabel || prev?.baseLabel,
        regions: prev?.regions || [],
      });
    }
  }

  for (const rg of regions) {
    const fid = rg.figId || "";
    if (!fid) continue;
    const figObj = figures.find((f) => f.id === fid);
    if (!figObj) continue;
    const existing = targetMap.get(fid);
    if (existing) {
      existing.regions.push(rg);
    } else {
      targetMap.set(fid, {
        figId: fid,
        title: figObj.title,
        tplId: "",
        paletteId: figObj.palette,
        regions: [rg],
      });
    }
  }

  return Array.from(targetMap.values());
}

export function buildComposerRegenPresentation(
  text: string,
  slots: ComposerSlot[],
  regions: ComposerRegion[],
  targets: ComposerRegenTarget[],
) {
  const cleanText = text.trim();
  const displayText =
    cleanText ||
    (regions.length
      ? "请按以上图片定点标注重新生成对应配图（保持原论文版面尺寸不变）。"
      : targets.length > 1
        ? `请并行重新生成以上 ${targets.length} 张论文配图（保持原论文版面尺寸不变）。`
        : `基于当前图重新生成「${targets[0].title}」（保持原论文版面尺寸不变）。`);

  let stackSeq = 0;
  const displaySlots = slots.map((sl) =>
    sl.items.length > 1 ? { items: [...sl.items], stackNo: ++stackSeq } : { items: [...sl.items] },
  );

  let apiStackSeq = 0;
  const apiStacks = slots.map((sl, idx) => {
    const isStack = sl.items.length > 1;
    const sno = isStack ? ++apiStackSeq : undefined;
    return {
      stack_id: `slot_${idx + 1}`,
      label: isStack ? `叠放 ${sno}` : sl.items[0]?.title || "附图",
      items: sl.items.map((it) => ({
        kind: it.kind,
        id: it.id,
        fig_id: it.kind === "figure" ? it.id : "",
        tpl_id: it.tplId,
        palette: it.palette,
        title: it.title,
        file_path: it.file,
      })),
    };
  });

  return { cleanText, displayText, displaySlots, apiStacks };
}

/* -------------------------------------------------------------------------- */
/*  Catalog Hydration, Color Lookups, Modals, Previews & Save/Export Payloads */
/* -------------------------------------------------------------------------- */

export function clampAlphaPct(alphaPct: number): number {
  return Math.max(0, Math.min(85, Math.round(alphaPct)));
}

export function resolvePaletteById(allPalettes: ScientificPalette[], id: string): ScientificPalette {
  const cid = canonicalPaletteId(id);
  return (
    allPalettes.find((p) => p.id === id) ||
    allPalettes.find((p) => p.id === cid) ||
    allPalettes.find((p) => p.id === "cur_slate_teal") ||
    FALLBACK_PALETTES[5]
  );
}

export function resolveColormapById(
  allColormaps: ScientificColormap[],
  id: string,
  customKind: "sequential" | "diverging",
  customStops: string[],
): ScientificColormap {
  if (id === "__custom_draft__") {
    return { id: "__custom_draft__", name: "自定义渐变预览", kind: customKind, stops: customStops };
  }
  return allColormaps.find((c) => c.id === id) || allColormaps[0] || FALLBACK_COLORMAPS[0];
}

export function resolveCatalogPrefsHydration(res: FiguresCatalogResponse) {
  const pr = res.prefs;
  if (!pr) return null;
  const activePaletteId = canonicalPaletteId(pr.active_palette_id || "cur_slate_teal");
  const foundPal = [...(pr.custom_palettes || []), ...(res.palettes || [])].find((p) => p.id === activePaletteId);
  const customColors = pr.active_custom_colors?.length
    ? [...pr.active_custom_colors]
    : foundPal?.colors?.length
      ? [...foundPal.colors]
      : undefined;
  const activeCmapId = pr.active_cmap_id || "parula";
  const foundCm = [...(pr.custom_colormaps || []), ...(res.colormaps || [])].find((c) => c.id === activeCmapId);
  const customCmapStops = pr.active_custom_cmap_stops?.length
    ? normalizeEditableCmapStops(pr.active_custom_cmap_stops)
    : foundCm?.stops?.length
      ? normalizeEditableCmapStops(foundCm.stops)
      : undefined;
  const customCmapKind =
    !pr.active_custom_cmap_stops?.length && foundCm?.stops?.length ? foundCm.kind || "sequential" : undefined;

  return {
    customPalettes: pr.custom_palettes,
    customColormaps: pr.custom_colormaps,
    favoritePalettes: Array.isArray(pr.favorite_palettes)
      ? Array.from(new Set(pr.favorite_palettes.map(canonicalPaletteId)))
      : undefined,
    favoriteColormaps: Array.isArray(pr.favorite_colormaps) ? pr.favorite_colormaps : undefined,
    paletteRenames: pr.palette_renames,
    colormapRenames: pr.colormap_renames,
    activePaletteId,
    activeAlphaPct: typeof pr.active_alpha_pct === "number" ? pr.active_alpha_pct : undefined,
    customColors,
    activeCmapId,
    customCmapStops,
    customCmapKind,
  };
}

export function buildCustomPaletteEntry(params: {
  rawName: string;
  colors: string[];
  alphaPct: number;
  existingCount: number;
  baseCmap: ScientificColormap;
}): ScientificPalette | null {
  const clean = params.colors.map((c) => normalizeHex(c)).filter(Boolean);
  if (clean.length < 2) return null;
  const id = `custom_${Date.now().toString(36)}`;
  const name = params.rawName.trim() || `自定义色板 ${params.existingCount + 1}`;
  const derived = derivePaletteTokens(clean, params.baseCmap, params.alphaPct).colors;
  return { id, name, source: "custom", curated: false, colors: derived };
}

export function buildCustomColormapEntry(params: {
  rawName: string;
  kind: "sequential" | "diverging";
  stops: string[];
  existingCount: number;
}): ScientificColormap | null {
  const clean = params.stops.map((s) => normalizeHex(s)).filter(Boolean);
  if (clean.length < 2) return null;
  const id = `cmap_custom_${Date.now().toString(36)}`;
  const name = params.rawName.trim() || `自定义渐变 ${params.existingCount + 1}`;
  return { id, name, kind: params.kind, stops: clean };
}

export function upsertCandidatesModal(
  prev: CandidatesModalTarget[],
  target: CandidatesModalTarget,
  focusNonce: number,
): CandidatesModalTarget[] {
  const key = `${target.workId}:${target.figId}`;
  const idx = prev.findIndex((item) => `${item.workId}:${item.figId}` === key);
  if (idx >= 0) {
    return prev.map((item, i) => (i === idx ? { ...item, ...target, focusNonce } : item));
  }
  return [...prev, { ...target, focusNonce }];
}

export function upsertFloatingPreview(
  prev: AtlasFloatingPreview[],
  kind: "flowchart" | "chart",
  targetId: string,
  title: string,
  z: number,
  vw: number,
  vh: number,
): AtlasFloatingPreview[] {
  const id = `fp:${kind}:${targetId}`;
  if (prev.some((w) => w.id === id)) {
    return prev.map((w) => (w.id === id ? { ...w, minimized: false, z } : w));
  }
  const rect = computeFloatingPreviewRect(kind, prev.length, vw, vh);
  return [...prev, { id, kind, targetId, title, ...rect, z, minimized: false }];
}

export function reorderFloatingPreviews(
  prev: AtlasFloatingPreview[],
  fromId: string,
  toId: string,
): AtlasFloatingPreview[] {
  if (fromId === toId) return prev;
  const a = prev.findIndex((w) => w.id === fromId);
  const b = prev.findIndex((w) => w.id === toId);
  if (a < 0 || b < 0) return prev;
  const next = [...prev];
  const [moved] = next.splice(a, 1);
  next.splice(b, 0, moved);
  return next;
}

export function buildWorkbenchSavePayload(params: {
  item: WorkbenchItemState;
  fallbackPaletteId: string;
  fallbackCmapId: string;
  htmlToSave: string | null;
  svgToSave: string | null;
  renderedSvg?: string | null;
  rerunScript: boolean;
}) {
  const { item, fallbackPaletteId, fallbackCmapId, htmlToSave, svgToSave, renderedSvg, rerunScript } = params;
  return {
    mode: item.mode,
    title: item.title,
    caption: item.caption || item.title,
    palette_id: item.paletteId || fallbackPaletteId,
    custom_colors: item.customColors && item.customColors.length ? item.customColors : null,
    alpha_pct: item.alphaPct ?? 0,
    cmap_id: item.cmapId || fallbackCmapId,
    custom_cmap_stops: item.customCmapStops && item.customCmapStops.length >= 2 ? item.customCmapStops : null,
    scene: item.mode === "scene" ? item.scene || null : null,
    html_content: item.mode === "html_live" ? htmlToSave : null,
    svg_content: item.mode === "data" ? svgToSave : null,
    rendered_svg: renderedSvg,
    annotations: item.annotations || [],
    style_opts: (item.styleOpts || {}) as DataChartStyleOpts,
    rerun_script: rerunScript,
    summary: `图工作台回写「${item.title}」`,
  };
}

export function applySavedWorkCacheUpdate(
  prev: Record<string, WorkbenchItemState>,
  activeItem: WorkbenchItemState,
  opts: {
    htmlToSave: string | null;
    svgToSave: string | null;
    resSvgContent?: string;
    resPreviewUrl?: string;
  },
): Record<string, WorkbenchItemState> {
  const cur = prev[activeItem.key];
  if (!cur) return prev;
  const stillSame = cur === activeItem;
  const savedContents = stillSame
    ? {
        htmlContent: activeItem.mode === "html_live" && opts.htmlToSave ? opts.htmlToSave : cur.htmlContent,
        svgContent:
          activeItem.mode === "data" ? opts.resSvgContent || opts.svgToSave || cur.svgContent : cur.svgContent,
        dirty: false,
      }
    : {};
  return {
    ...prev,
    [activeItem.key]: {
      ...cur,
      ...savedContents,
      previewUrl: opts.resPreviewUrl || cur.previewUrl,
      sourcePreviewUrl: opts.resPreviewUrl || cur.sourcePreviewUrl,
    },
  };
}

export function buildHtmlPngExportPayload(params: {
  item: WorkbenchItemState;
  htmlContent: string;
  fallbackPaletteId: string;
  fallbackCmapId: string;
}) {
  const { item, htmlContent, fallbackPaletteId, fallbackCmapId } = params;
  return {
    html_content: htmlContent,
    width_px: item.htmlWidthPx || 720,
    height_px: item.htmlHeightPx || 480,
    palette_id: item.paletteId || fallbackPaletteId,
    custom_colors: item.customColors && item.customColors.length ? item.customColors : null,
    alpha_pct: item.alphaPct ?? 0,
    cmap_id: item.cmapId || fallbackCmapId,
    custom_cmap_stops: item.customCmapStops && item.customCmapStops.length >= 2 ? item.customCmapStops : null,
  };
}

export function triggerBrowserBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 2000);
}
