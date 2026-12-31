import { readWorkbenchDrafts, storeWorkbenchDraftChanges } from "../lib/figures/workbenchDrafts";
/* Dedicated Figure Studio state: 232 palettes, 25 colormaps, 50 flowcharts, 157 charts, floating previews, and Figure Workbench. */

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import {
  deleteReferencePoolImage,
  exportWorkbenchHtmlPng,
  fetchActiveRegenerations,
  fetchFiguresCatalog,
  fetchReferencePool,
  loadWorkspaceFigureWorkbench,
  pollFigureRegenerationJob,
  regenerateFigureVersion,
  saveFigureColorPrefs,
  saveWorkspaceFigureWorkbench,
  uploadReferencePoolImage,
  type FigureCandidatesResponse,
} from "../api/figuresApi";
import {
  canonicalPaletteId,
  derivePaletteTokens,
  FALLBACK_COLORMAPS,
  FALLBACK_PALETTES,
  normalizeHex,
  sampleColormap,
} from "../lib/figures/paletteEngine";
import type {
  AtlasFloatingPreview,
  DataChartStyleOpts,
  DerivedPaletteTokens,
  DiagramScene,
  FigureColorPrefs,
  FlowchartTemplateItem,
  ReferencePoolItem,
  SciChartCatalogItem,
  SciIconDef,
  ScientificColormap,
  ScientificPalette,
  WorkbenchItemState,
} from "../types/figures";
import type { ComposerRegion, ComposerSlot, DragItem, FigureItem } from "../types/studio";
import { useStudio } from "./StudioContext";

const PREFS_STORAGE_KEY = "nma_figure_color_prefs_v3";
const WORK_FIGS_CACHE_KEY = "nma_wb_work_figs_v1";
const DEFAULT_FAV_PALS = ["cur_npg", "cur_science", "cur_lancet", "cur_nejm", "cur_okabe", "cur_slate_teal", "cur_morandi", "cur_tol_muted"];
const DEFAULT_FAV_CMAPS = ["parula", "coolwarm", "viridis", "cividis", "rdbu", "mako"];

function readCachedWorkFigures(): Record<string, FigureItem[]> {
  try {
    const raw = localStorage.getItem(WORK_FIGS_CACHE_KEY);
    if (!raw) return {};
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? (parsed as Record<string, FigureItem[]>) : {};
  } catch {
    return {};
  }
}

function writeCachedWorkFigures(map: Record<string, FigureItem[]>) {
  try {
    const entries = Object.entries(map).slice(-6);
    localStorage.setItem(WORK_FIGS_CACHE_KEY, JSON.stringify(Object.fromEntries(entries)));
  } catch {
    /* ignore storage quota errors */
  }
}

export type AtlasPanelMode = null | "palettes" | "custom-palette" | "colormaps" | "custom-colormap";

export interface CandidatesModalTarget {
  workId: string;
  figId: string;
  title: string;
  paletteId: string;
  tplId?: string;
  kind?: "first_figure" | "experiment" | "appendix";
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

export interface ComposerRegenFailure {
  workId: string;
  figId: string;
  title: string;
  error: string;
  pending: boolean;
  options: NonNullable<Parameters<FigureStudioContextValue["regenerateWorkFigure"]>[2]>;
}

interface FigureStudioContextValue {
  loaded: boolean;
  catalogError: string;
  loadCatalog: () => void;
  wbDraftsReady: boolean;
  composerRegenFailures: Record<string, ComposerRegenFailure>;
  retryComposerRegen: (key: string) => void;
  dismissComposerRegen: (key: string) => void;
  palettes: ScientificPalette[];
  colormaps: ScientificColormap[];
  allPalettes: ScientificPalette[];
  allColormaps: ScientificColormap[];
  icons: SciIconDef[];
  iconCategories: string[];
  iconMap: Map<string, SciIconDef>;
  flowcharts: FlowchartTemplateItem[];
  charts: SciChartCatalogItem[];
  referencePool: ReferencePoolItem[];
  refreshReferencePool: () => Promise<void>;
  uploadReferenceImage: (file: File, name?: string) => Promise<void>;
  removeReferenceImage: (refId: string) => Promise<void>;

  // Color state
  activePaletteId: string;
  lastRealPaletteId: string;
  customColors: string[];
  customAlpha: number;
  activeCmapId: string;
  lastRealCmapId: string;
  customCmapStops: string[];
  customCmapKind: "sequential" | "diverging";
  activeTokens: DerivedPaletteTokens;
  favoritePalettes: string[];
  favoriteColormaps: string[];
  customPalettes: ScientificPalette[];
  customColormaps: ScientificColormap[];
  paletteRenames: Record<string, string>;
  colormapRenames: Record<string, string>;
  getPaletteName: (p: ScientificPalette | string) => string;
  getColormapName: (c: ScientificColormap | string) => string;
  findPalette: (id: string) => ScientificPalette;
  findColormap: (id: string) => ScientificColormap;
  selectPalette: (id: string) => void;
  selectColormap: (id: string) => void;
  setSlotColor: (idx: number, hex: string) => void;
  setCmapStopColor: (idx: number, hex: string) => void;
  setCustomColorsLive: (colors: string[], alphaPct?: number) => void;
  setCustomAlphaLive: (alphaPct: number) => void;
  resetCustomPalette: () => void;
  saveCustomPalette: (name: string, colors: string[], alphaPct: number) => void;
  setCustomCmapLive: (stops: string[], kind: "sequential" | "diverging") => void;
  resetCustomColormap: () => void;
  saveCustomColormap: (name: string, kind: "sequential" | "diverging", stops: string[]) => void;
  randomPalette: () => void;
  previousPalette: () => void;
  canPrevPalette: boolean;
  randomColormap: () => void;
  previousColormap: () => void;
  canPrevColormap: boolean;
  toggleFavoritePalette: (id: string) => void;
  toggleFavoriteColormap: (id: string) => void;
  renamePalette: (id: string, name: string) => void;
  renameColormap: (id: string, name: string) => void;

  // Atlas UI state
  atlasTab: "flowcharts" | "charts";
  setAtlasTab: (t: "flowcharts" | "charts") => void;
  flowCat: string;
  setFlowCat: (c: string) => void;
  chartFam: string;
  setChartFam: (f: string) => void;
  atlasPanelMode: AtlasPanelMode;
  setAtlasPanelMode: (m: AtlasPanelMode) => void;
  drawerGridHeight: number;
  setDrawerGridHeight: (h: number) => void;

  // Atlas floating previews
  floatingPreviews: AtlasFloatingPreview[];
  openFloatingPreview: (kind: "flowchart" | "chart", targetId: string, title: string) => void;
  minimizeFloatingPreview: (id: string) => void;
  restoreFloatingPreview: (id: string) => void;
  closeFloatingPreview: (id: string) => void;
  bringFloatingPreviewFront: (id: string) => void;
  updateFloatingPreviewRect: (id: string, rect: Partial<Pick<AtlasFloatingPreview, "x" | "y" | "w" | "h">>) => void;
  reorderMinimizedPreviews: (fromId: string, toId: string) => void;

  // Figure Workbench state
  wbItems: WorkbenchItemState[];
  activeWbKey: string;
  activeWbItem: WorkbenchItemState | null;
  wbLoading: boolean;
  wbSaving: boolean;
  wbCanUndo: boolean;
  wbCanRedo: boolean;
  switchWorkbenchItem: (key: string) => void;
  openFlowchartInWorkbench: (tpl: FlowchartTemplateItem) => void;
  openDataChartInWorkbench: (chart: SciChartCatalogItem) => void;
  openWorkFigureInWorkbench: (workId: string, fig: FigureItem, forceReload?: boolean, artistId?: string) => Promise<void>;
  invalidateWorkbenchFigure: (workId: string, figId: string) => void;
  regeneratingFigs: Record<string, RegenJobState>;
  historyRefreshTick: number;
  historyRefreshMap: Record<string, number>;
  regenerateWorkFigure: (
    workId: string,
    figId: string,
    opts?: {
      title?: string;
      section?: string;
      caption?: string;
      paletteId?: string;
      tplId?: string;
      baseArtistId?: string;
      baseLabel?: string;
      instruction?: string;
      regions?: ComposerRegion[];
      emitUserBubble?: boolean;
      recordUserChat?: boolean;
      chatStacks?: Array<Record<string, unknown>>;
    },
  ) => Promise<(FigureCandidatesResponse & { ok: boolean }) | null>;
  regenerateFromComposer: (params: {
    workId: string;
    text: string;
    slots: ComposerSlot[];
    regions: ComposerRegion[];
  }) => Promise<boolean>;
  createBlankFlowchartDraft: () => void;
  addWorkbenchProject: (figure: Omit<WorkbenchItemState, "key">) => void;
  createDataChartDraft: (chartId?: string) => void;
  duplicateWorkbenchItem: (key: string) => void;
  removeWorkbenchDraft: (key: string) => void;
  pushWorkbenchUndo: () => void;
  updateActiveWbItem: (updater: (prev: WorkbenchItemState) => WorkbenchItemState, recordUndo?: boolean, targetKey?: string, undoGroup?: string) => void;
  pushTargetUndo?: (targetKey: string) => void;
  exportActiveWbPng?: (overrideHtml?: string | null) => Promise<void>;
  undoWorkbench: () => void;
  redoWorkbench: () => void;
  saveActiveWorkbenchToPaper: (rerunScript?: boolean, overrideHtml?: string | null, overrideSvg?: string | null, renderedSvg?: string | null) => Promise<void>;

  // 4-Artist Candidates Modal
  candidatesModal: CandidatesModalTarget | null;
  openCandidatesModal: (target: CandidatesModalTarget) => void;
  closeCandidatesModal: () => void;
}

const FigureStudioContext = createContext<FigureStudioContextValue | null>(null);

function deepClone<T>(v: T): T {
  return JSON.parse(JSON.stringify(v)) as T;
}

// Fast structural clone for WorkbenchItemState: keeps large immutable svgContent/htmlContent strings zero-copy!
function cloneWorkbenchItem(item: WorkbenchItemState): WorkbenchItemState {
  return {
    ...item,
    customColors: item.customColors ? [...item.customColors] : undefined,
    styleOpts: item.styleOpts ? { ...item.styleOpts } : undefined,
    annotations: item.annotations.map((a) => ({ ...a })),
    scene: item.scene ? deepClone(item.scene) : undefined,
  };
}

function defaultBlankScene(): DiagramScene {
  return {
    schema_version: 1,
    canvas: { w: 760, h: 420, paper_width_mm: 160, bg: "#FFFFFF" },
    groups: [{ id: "g1", label: "阶段一：模型构建", x: 30, y: 30, w: 700, h: 350, role: "slot-1", dashed: true }],
    nodes: [
      { id: "n1", kind: "pill", x: 70, y: 170, w: 148, h: 52, label: "数据与边界输入", icon: "database", role: "slot-1", style: { fontSize: 12, bold: true, r: 26 } },
      { id: "n2", kind: "card", x: 294, y: 162, w: 172, h: 68, label: "核心数学模型", secondary: "目标与约束联合求解", icon: "cpu", role: "slot-2", style: { fontSize: 12, bold: true, r: 10 } },
      { id: "n3", kind: "card", x: 540, y: 162, w: 156, h: 68, label: "验证与方案输出", secondary: "灵敏度与稳健性校验", icon: "award", role: "slot-3", style: { fontSize: 12, bold: true, r: 10 } },
    ],
    edges: [
      { id: "e1", from: "n1", to: "n2", fromPort: "right", toPort: "left", kind: "ortho", arrow: "end", sw: 1.6 },
      { id: "e2", from: "n2", to: "n3", fromPort: "right", toPort: "left", kind: "ortho", arrow: "end", sw: 1.6 },
    ],
  };
}

function normalizeEditableCmapStops(stops: string[]): string[] {
  if (!stops || stops.length <= 6) return stops?.length ? [...stops] : FALLBACK_COLORMAPS[0].stops.slice(0, 5);
  // Preserve exact endpoints and exact midpoint for diverging/9-stop colormaps (5 stops: 0, 0.25, 0.5, 0.75, 1)
  return [0, 0.25, 0.5, 0.75, 1].map((t) => sampleColormap(stops, t));
}

function readLocalPrefs(): Partial<FigureColorPrefs> {
  try {
    const raw = localStorage.getItem(PREFS_STORAGE_KEY);
    if (!raw) return {};
    return JSON.parse(raw) as Partial<FigureColorPrefs>;
  } catch {
    return {};
  }
}

export function FigureStudioProvider({ children }: { children: React.ReactNode }) {
  const studio = useStudio();
  const [loaded, setLoaded] = useState(false);
  const [catalogError, setCatalogError] = useState("");
  const catalogRequest = useRef(false);
  const [palettes, setPalettes] = useState<ScientificPalette[]>(FALLBACK_PALETTES);
  const [colormaps, setColormaps] = useState<ScientificColormap[]>(FALLBACK_COLORMAPS);
  const [icons, setIcons] = useState<SciIconDef[]>([]);
  const [iconCategories, setIconCategories] = useState<string[]>([]);
  const [flowcharts, setFlowcharts] = useState<FlowchartTemplateItem[]>([]);
  const [charts, setCharts] = useState<SciChartCatalogItem[]>([]);
  const [referencePool, setReferencePool] = useState<ReferencePoolItem[]>([]);

  const initPrefs = useMemo(() => readLocalPrefs(), []);
  const [activePaletteId, setActivePaletteId] = useState<string>(canonicalPaletteId(initPrefs.active_palette_id || "cur_slate_teal"));
  const [lastRealPaletteId, setLastRealPaletteId] = useState<string>(canonicalPaletteId(initPrefs.active_palette_id || "cur_slate_teal"));
  const [customColors, setCustomColors] = useState<string[]>(FALLBACK_PALETTES[5].colors);
  const [customAlpha, setCustomAlpha] = useState<number>(0);

  const [activeCmapId, setActiveCmapId] = useState<string>(initPrefs.active_cmap_id || "parula");
  const [lastRealCmapId, setLastRealCmapId] = useState<string>(initPrefs.active_cmap_id || "parula");
  const [customCmapStops, setCustomCmapStops] = useState<string[]>(normalizeEditableCmapStops(FALLBACK_COLORMAPS[0].stops));
  const [customCmapKind, setCustomCmapKind] = useState<"sequential" | "diverging">("sequential");

  const [favoritePalettes, setFavoritePalettes] = useState<string[]>(
    initPrefs.favorite_palettes?.length
      ? Array.from(new Set(initPrefs.favorite_palettes.map(canonicalPaletteId)))
      : DEFAULT_FAV_PALS,
  );
  const [favoriteColormaps, setFavoriteColormaps] = useState<string[]>(
    initPrefs.favorite_colormaps?.length ? initPrefs.favorite_colormaps : DEFAULT_FAV_CMAPS,
  );
  const [customPalettes, setCustomPalettes] = useState<ScientificPalette[]>(initPrefs.custom_palettes || []);
  const [customColormaps, setCustomColormaps] = useState<ScientificColormap[]>(initPrefs.custom_colormaps || []);
  const [paletteRenames, setPaletteRenames] = useState<Record<string, string>>(initPrefs.palette_renames || {});
  const [colormapRenames, setColormapRenames] = useState<Record<string, string>>(initPrefs.colormap_renames || {});

  const palHistRef = useRef<string[]>([]);
  const cmapHistRef = useRef<string[]>([]);
  const [palHistTick, setPalHistTick] = useState(0);
  const [cmapHistTick, setCmapHistTick] = useState(0);

  // Atlas UI state
  const [atlasTab, setAtlasTab] = useState<"flowcharts" | "charts">("flowcharts");
  const [flowCat, setFlowCat] = useState<string>("全部");
  const [chartFam, setChartFam] = useState<string>("全部");
  const [atlasPanelMode, setAtlasPanelMode] = useState<AtlasPanelMode>(null);
  const [drawerGridHeight, setDrawerGridHeight] = useState<number>(118);

  // Floating previews
  const [floatingPreviews, setFloatingPreviews] = useState<AtlasFloatingPreview[]>([]);
  const fpZRef = useRef(80);

  // Workbench multi-figure state
  const [wbDrafts, setWbDrafts] = useState<WorkbenchItemState[]>([]);
  const [wbWorkCache, setWbWorkCache] = useState<Record<string, WorkbenchItemState>>({});
  const [wbDraftsReady, setWbDraftsReady] = useState(false);
  const persistedDrafts = useRef<WorkbenchItemState[]>([]);
  const draftStorageWarning = useRef(false);
  const draftToast = studio.showToast;
  useEffect(() => {
    let current = true;
    void readWorkbenchDrafts().then((items) => {
      if (!current) return;
      persistedDrafts.current = items;
      setWbDrafts((prev) => [...prev, ...items.filter((item) => item.key.startsWith("draft:") && !prev.some((d) => d.key === item.key))]);
      setWbWorkCache((prev) => ({
        ...Object.fromEntries(items.filter((item) => item.key.startsWith("work:")).map((item) => [item.key, item])),
        ...prev,
      }));
    }).catch(() => {}).finally(() => { if (current) setWbDraftsReady(true); });
    return () => { current = false; };
  }, []);
  useEffect(() => {
    if (!wbDraftsReady) return;
    const previous = persistedDrafts.current;
    const next = [...wbDrafts, ...Object.values(wbWorkCache).filter((item) => item.dirty)];
    persistedDrafts.current = next;
    void storeWorkbenchDraftChanges(previous, next).catch(() => {
      if (!draftStorageWarning.current) {
        draftStorageWarning.current = true;
        draftToast("浏览器无法暂存图纸，建议先导出工程文件");
      }
    });
  }, [wbDraftsReady, wbDrafts, wbWorkCache, draftToast]);

  const [workFiguresCache, setWorkFiguresCache] = useState<Record<string, FigureItem[]>>(readCachedWorkFigures);
  const [activeWbKey, setActiveWbKeyState] = useState<string>(() => {
    try {
      return localStorage.getItem("nma_wb_active_key_v1") || "draft:starter";
    } catch {
      return "draft:starter";
    }
  });
  const setActiveWbKey = useCallback((key: string) => {
    setActiveWbKeyState(key);
    try {
      localStorage.setItem("nma_wb_active_key_v1", key);
    } catch {
      /* ignore */
    }
  }, []);
  const loadingWbKeysRef = useRef<Set<string>>(new Set());
  const [wbLoading, setWbLoading] = useState(false);
  const [wbSaving, setWbSaving] = useState(false);

  const undoMapRef = useRef<Record<string, WorkbenchItemState[]>>({});
  const redoMapRef = useRef<Record<string, WorkbenchItemState[]>>({});
  const [histTick, setHistTick] = useState(0);

  // 4-Artist candidates modal & shared parallel regeneration state
  const [candidatesModal, setCandidatesModal] = useState<CandidatesModalTarget | null>(null);
  const [regeneratingFigs, setRegeneratingFigs] = useState<Record<string, RegenJobState>>({});
  const regeneratingRef = useRef<Record<string, RegenJobState>>({});
  const [historyRefreshTick, setHistoryRefreshTick] = useState(0);
  const [historyRefreshMap, setHistoryRefreshMap] = useState<Record<string, number>>({});
  const bumpFigureHistory = useCallback((workId: string, figId: string) => {
    const rk = `${workId}:${figId}`;
    setHistoryRefreshTick((t) => t + 1);
    setHistoryRefreshMap((prev) => ({ ...prev, [rk]: (prev[rk] || 0) + 1 }));
  }, []);

  const needsFigureCatalog = studio.view === "atlas" || studio.view === "figure-workbench"
    || Boolean(studio.detachedPanels.atlas || studio.detachedPanels["figure-workbench"]);
  const loadCatalog = useCallback(() => {
    if (loaded || catalogRequest.current) return;
    catalogRequest.current = true;
    setCatalogError("");
    void fetchFiguresCatalog(true).then((res) => {
        if (res.palettes?.length) setPalettes(res.palettes);
        if (res.colormaps?.length) setColormaps(res.colormaps);
        if (res.icons?.length) setIcons(res.icons);
        if (res.icon_categories?.length) setIconCategories(res.icon_categories);
        if (res.flowcharts?.length) setFlowcharts(res.flowcharts);
        if (res.charts?.length) setCharts(res.charts);
        if (res.reference_pool?.length) setReferencePool(res.reference_pool);
        if (res.prefs) {
          const pr = res.prefs;
          if (pr.custom_palettes) setCustomPalettes(pr.custom_palettes);
          if (pr.custom_colormaps) setCustomColormaps(pr.custom_colormaps);
          if (pr.favorite_palettes?.length) {
            setFavoritePalettes(Array.from(new Set(pr.favorite_palettes.map(canonicalPaletteId))));
          }
          if (pr.favorite_colormaps?.length) setFavoriteColormaps(pr.favorite_colormaps);
          if (pr.palette_renames) setPaletteRenames(pr.palette_renames);
          if (pr.colormap_renames) setColormapRenames(pr.colormap_renames);
          const pid = canonicalPaletteId(pr.active_palette_id || "cur_slate_teal");
          setActivePaletteId(pid);
          setLastRealPaletteId(pid);
          if (typeof pr.active_alpha_pct === "number") setCustomAlpha(pr.active_alpha_pct);
          const foundPal = [...(pr.custom_palettes || []), ...(res.palettes || [])].find((p) => p.id === pid);
          if (pr.active_custom_colors?.length) setCustomColors([...pr.active_custom_colors]);
          else if (foundPal?.colors?.length) setCustomColors([...foundPal.colors]);
          const cid = pr.active_cmap_id || "parula";
          setActiveCmapId(cid);
          setLastRealCmapId(cid);
          const foundCm = [...(pr.custom_colormaps || []), ...(res.colormaps || [])].find((c) => c.id === cid);
          if (pr.active_custom_cmap_stops?.length) {
            setCustomCmapStops(normalizeEditableCmapStops(pr.active_custom_cmap_stops));
          } else if (foundCm?.stops?.length) {
            setCustomCmapStops(normalizeEditableCmapStops(foundCm.stops));
            setCustomCmapKind(foundCm.kind || "sequential");
          }
        }
        setLoaded(true);
      })
      .catch((error: unknown) => {
        setCatalogError(error instanceof Error ? error.message : "暂时无法读取目录");
      })
      .finally(() => { catalogRequest.current = false; });
  }, [loaded]);
  useEffect(() => {
    if (needsFigureCatalog) loadCatalog();
  }, [needsFigureCatalog, loadCatalog]);

  // Persist prefs to localStorage + backend PUT (both debounced so rapid palette/cmap clicking never blocks click frames)
  const saveTimerRef = useRef<number | null>(null);
  const pendingPrefsRef = useRef<Partial<FigureColorPrefs>>({});
  const studioPalTimerRef = useRef<number | null>(null);

  const syncStudioAtlasPalette = useCallback(
    (palId: string) => {
      if (studioPalTimerRef.current) window.clearTimeout(studioPalTimerRef.current);
      studioPalTimerRef.current = window.setTimeout(() => {
        studioPalTimerRef.current = null;
        studio.setAtlasPalette(palId);
      }, 240);
    },
    [studio],
  );

  const persistPrefs = useCallback((next: Partial<FigureColorPrefs>) => {
    pendingPrefsRef.current = { ...pendingPrefsRef.current, ...next };
    if (saveTimerRef.current) window.clearTimeout(saveTimerRef.current);
    saveTimerRef.current = window.setTimeout(() => {
      const batch = pendingPrefsRef.current;
      pendingPrefsRef.current = {};
      saveTimerRef.current = null;
      try {
        const merged = { ...readLocalPrefs(), ...batch };
        localStorage.setItem(PREFS_STORAGE_KEY, JSON.stringify(merged));
      } catch {
        // ignore quota errors
      }
      saveFigureColorPrefs(batch).catch(() => {});
    }, 320);
  }, []);

  const allPalettes = useMemo(() => [...customPalettes, ...palettes], [customPalettes, palettes]);
  const allColormaps = useMemo(() => [...customColormaps, ...colormaps], [customColormaps, colormaps]);
  const iconMap = useMemo(() => {
    const m = new Map<string, SciIconDef>();
    icons.forEach((ic) => m.set(ic.id, ic));
    return m;
  }, [icons]);

  const findPalette = useCallback(
    (id: string): ScientificPalette => {
      const cid = canonicalPaletteId(id);
      return (
        allPalettes.find((p) => p.id === id) ||
        allPalettes.find((p) => p.id === cid) ||
        allPalettes.find((p) => p.id === "cur_slate_teal") ||
        FALLBACK_PALETTES[5]
      );
    },
    [allPalettes],
  );

  const findColormap = useCallback(
    (id: string): ScientificColormap => {
      if (id === "__custom_draft__") {
        return { id: "__custom_draft__", name: "自定义渐变预览", kind: customCmapKind, stops: customCmapStops };
      }
      return allColormaps.find((c) => c.id === id) || allColormaps[0] || FALLBACK_COLORMAPS[0];
    },
    [allColormaps, customCmapKind, customCmapStops],
  );

  const getPaletteName = useCallback(
    (p: ScientificPalette | string) => {
      const id = typeof p === "string" ? p : p.id;
      const base = typeof p === "string" ? findPalette(p).name : p.name;
      return paletteRenames[id] || base;
    },
    [paletteRenames, findPalette],
  );

  const getColormapName = useCallback(
    (c: ScientificColormap | string) => {
      const id = typeof c === "string" ? c : c.id;
      const base = typeof c === "string" ? findColormap(c).name : c.name;
      return colormapRenames[id] || base;
    },
    [colormapRenames, findColormap],
  );

  const activeTokens = useMemo(() => {
    const baseCm = findColormap(activeCmapId);
    const effCm =
      customCmapStops.length >= 2
        ? { ...baseCm, stops: customCmapStops, kind: customCmapKind || baseCm.kind }
        : baseCm;
    return derivePaletteTokens(customColors, effCm, customAlpha);
  }, [customColors, activeCmapId, findColormap, customAlpha, customCmapStops, customCmapKind]);

  // Color actions
  const selectPalette = useCallback(
    (id: string) => {
      const pal = findPalette(id);
      if (activePaletteId && activePaletteId !== pal.id && activePaletteId !== "__custom_draft__") {
        palHistRef.current.push(activePaletteId);
        if (palHistRef.current.length > 30) palHistRef.current.shift();
        setPalHistTick((t) => t + 1);
      }
      setActivePaletteId(pal.id);
      setLastRealPaletteId(pal.id);
      setCustomColors([...pal.colors]);
      setCustomAlpha(0);
      syncStudioAtlasPalette(pal.id);
      persistPrefs({ active_palette_id: pal.id, active_alpha_pct: 0, active_custom_colors: [] });
    },
    [activePaletteId, findPalette, persistPrefs, syncStudioAtlasPalette],
  );

  const selectColormap = useCallback(
    (id: string) => {
      const cm = findColormap(id);
      if (activeCmapId && activeCmapId !== cm.id && activeCmapId !== "__custom_draft__") {
        cmapHistRef.current.push(activeCmapId);
        if (cmapHistRef.current.length > 30) cmapHistRef.current.shift();
        setCmapHistTick((t) => t + 1);
      }
      setActiveCmapId(cm.id);
      setLastRealCmapId(cm.id);
      setCustomCmapStops(normalizeEditableCmapStops(cm.stops));
      setCustomCmapKind(cm.kind || "sequential");
      persistPrefs({ active_cmap_id: cm.id, active_custom_cmap_stops: [] });
    },
    [activeCmapId, findColormap, persistPrefs],
  );

  const setSlotColor = useCallback((idx: number, hex: string) => {
    setCustomColors((prev) => {
      const next = [...prev];
      while (next.length <= idx) next.push("#1D4E89");
      next[idx] = normalizeHex(hex);
      persistPrefs({ active_custom_colors: next });
      return next;
    });
  }, [persistPrefs]);

  const setCmapStopColor = useCallback(
    (idx: number, hex: string) => {
      setCustomCmapStops((prev) => {
        const next = prev.length >= 2 ? [...prev] : normalizeEditableCmapStops(findColormap(activeCmapId).stops);
        while (next.length <= idx) next.push("#1D4E89");
        next[idx] = normalizeHex(hex);
        persistPrefs({ active_custom_cmap_stops: next });
        return next;
      });
    },
    [activeCmapId, findColormap, persistPrefs],
  );

  const setCustomColorsLive = useCallback((colors: string[], alphaPct?: number) => {
    const patch: Partial<FigureColorPrefs> = {};
    if (colors.length >= 2) {
      const norm = colors.map((c) => normalizeHex(c));
      setCustomColors(norm);
      patch.active_custom_colors = norm;
    }
    if (alphaPct !== undefined) {
      const a = Math.max(0, Math.min(85, Math.round(alphaPct)));
      setCustomAlpha(a);
      patch.active_alpha_pct = a;
    }
    if (Object.keys(patch).length > 0) persistPrefs(patch);
  }, [persistPrefs]);

  const setCustomAlphaLive = useCallback((alphaPct: number) => {
    const a = Math.max(0, Math.min(85, Math.round(alphaPct)));
    setCustomAlpha(a);
    persistPrefs({ active_alpha_pct: a });
  }, [persistPrefs]);

  const resetCustomPalette = useCallback(() => {
    const orig = findPalette(lastRealPaletteId || "qinglan");
    setActivePaletteId(orig.id);
    setCustomColors([...orig.colors]);
    setCustomAlpha(0);
    persistPrefs({ active_palette_id: orig.id, active_alpha_pct: 0, active_custom_colors: [] });
    studio.showToast(`已重置为原色板：${getPaletteName(orig)}`);
  }, [findPalette, lastRealPaletteId, getPaletteName, persistPrefs, studio]);

  const saveCustomPalette = useCallback(
    (rawName: string, colors: string[], alphaPct: number) => {
      const clean = colors.map((c) => normalizeHex(c)).filter(Boolean);
      if (clean.length < 2) {
        studio.showToast("至少需要 2 个有效颜色");
        return;
      }
      const id = `custom_${Date.now().toString(36)}`;
      const name = rawName.trim() || `自定义色板 ${customPalettes.length + 1}`;
      const derived = derivePaletteTokens(clean, findColormap(activeCmapId), alphaPct).colors;
      const entry: ScientificPalette = { id, name, source: "custom", curated: false, colors: derived };
      const nextCustom = [entry, ...customPalettes];
      const nextFavs = favoritePalettes.includes(id) ? favoritePalettes : [id, ...favoritePalettes];
      setCustomPalettes(nextCustom);
      setFavoritePalettes(nextFavs);
      setActivePaletteId(id);
      setLastRealPaletteId(id);
      setCustomColors(derived);
      setCustomAlpha(0);
      persistPrefs({ active_palette_id: id, custom_palettes: nextCustom, favorite_palettes: nextFavs });
      studio.showToast(`已保存并收藏自定义色板：${name}`);
    },
    [customPalettes, favoritePalettes, activeCmapId, findColormap, persistPrefs, studio],
  );

  const setCustomCmapLive = useCallback((stops: string[], kind: "sequential" | "diverging") => {
    if (stops.length >= 2) {
      const norm = stops.map((s) => normalizeHex(s));
      setCustomCmapStops(norm);
      setCustomCmapKind(kind);
      setActiveCmapId("__custom_draft__");
      persistPrefs({ active_custom_cmap_stops: norm });
    }
  }, [persistPrefs]);

  const resetCustomColormap = useCallback(() => {
    const orig = findColormap(lastRealCmapId || "parula");
    setActiveCmapId(orig.id);
    setCustomCmapStops(normalizeEditableCmapStops(orig.stops));
    setCustomCmapKind(orig.kind || "sequential");
    persistPrefs({ active_cmap_id: orig.id, active_custom_cmap_stops: [] });
    studio.showToast(`已重置为原渐变：${getColormapName(orig)}`);
  }, [findColormap, lastRealCmapId, getColormapName, studio]);

  const saveCustomColormap = useCallback(
    (rawName: string, kind: "sequential" | "diverging", stops: string[]) => {
      const clean = stops.map((s) => normalizeHex(s)).filter(Boolean);
      if (clean.length < 2) {
        studio.showToast("至少需要 2 个渐变色标");
        return;
      }
      const id = `cmap_custom_${Date.now().toString(36)}`;
      const name = rawName.trim() || `自定义渐变 ${customColormaps.length + 1}`;
      const entry: ScientificColormap = { id, name, kind, stops: clean };
      const nextCustom = [entry, ...customColormaps];
      const nextFavs = favoriteColormaps.includes(id) ? favoriteColormaps : [id, ...favoriteColormaps];
      setCustomColormaps(nextCustom);
      setFavoriteColormaps(nextFavs);
      setActiveCmapId(id);
      setLastRealCmapId(id);
      setCustomCmapStops(clean);
      setCustomCmapKind(kind);
      persistPrefs({ active_cmap_id: id, custom_colormaps: nextCustom, favorite_colormaps: nextFavs });
      studio.showToast(`已保存并收藏自定义渐变：${name}`);
    },
    [customColormaps, favoriteColormaps, persistPrefs, studio],
  );

  const randomPalette = useCallback(() => {
    const pool = allPalettes.filter((p) => p.id !== activePaletteId);
    if (!pool.length) return;
    const pick = pool[Math.floor(Math.random() * pool.length)];
    selectPalette(pick.id);
  }, [allPalettes, activePaletteId, selectPalette]);

  const previousPalette = useCallback(() => {
    const prevId = palHistRef.current.pop();
    setPalHistTick((t) => t + 1);
    if (!prevId) {
      studio.showToast("已经是最初选择的色板");
      return;
    }
    const pal = findPalette(prevId);
    setActivePaletteId(pal.id);
    setLastRealPaletteId(pal.id);
    setCustomColors([...pal.colors]);
    setCustomAlpha(0);
    syncStudioAtlasPalette(pal.id);
    persistPrefs({ active_palette_id: pal.id });
  }, [findPalette, persistPrefs, studio, syncStudioAtlasPalette]);

  const randomColormap = useCallback(() => {
    const pool = allColormaps.filter((c) => c.id !== activeCmapId);
    if (!pool.length) return;
    const pick = pool[Math.floor(Math.random() * pool.length)];
    selectColormap(pick.id);
  }, [allColormaps, activeCmapId, selectColormap]);

  const previousColormap = useCallback(() => {
    const prevId = cmapHistRef.current.pop();
    setCmapHistTick((t) => t + 1);
    if (!prevId) {
      studio.showToast("已经是最初选择的渐变");
      return;
    }
    const cm = findColormap(prevId);
    setActiveCmapId(cm.id);
    setLastRealCmapId(cm.id);
    setCustomCmapStops(normalizeEditableCmapStops(cm.stops));
    setCustomCmapKind(cm.kind || "sequential");
    persistPrefs({ active_cmap_id: cm.id, active_custom_cmap_stops: [] });
  }, [findColormap, persistPrefs, studio]);

  const toggleFavoritePalette = useCallback(
    (id: string) => {
      setFavoritePalettes((prev) => {
        const next = prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id];
        persistPrefs({ favorite_palettes: next });
        return next;
      });
    },
    [persistPrefs],
  );

  const toggleFavoriteColormap = useCallback(
    (id: string) => {
      setFavoriteColormaps((prev) => {
        const next = prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id];
        persistPrefs({ favorite_colormaps: next });
        return next;
      });
    },
    [persistPrefs],
  );

  const refreshReferencePool = useCallback(async () => {
    try {
      const list = await fetchReferencePool();
      setReferencePool(list);
    } catch {
      /* ignore */
    }
  }, []);

  const uploadReferenceImage = useCallback(
    async (file: File, name?: string) => {
      const dataUrl = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result || ""));
        reader.onerror = () => reject(new Error("读取图片失败"));
        reader.readAsDataURL(file);
      });
      const added = await uploadReferencePoolImage({
        filename: file.name,
        data_base64: dataUrl,
        name: name || file.name.replace(/\.[^.]+$/, ""),
      });
      setReferencePool((prev) => [added, ...prev.filter((r) => r.id !== added.id)]);
      studio.showToast(`已添加到参考图池：${added.name}`);
    },
    [studio],
  );

  const removeReferenceImage = useCallback(
    async (refId: string) => {
      await deleteReferencePoolImage(refId);
      setReferencePool((prev) => prev.filter((r) => r.id !== refId));
      studio.showToast("已删除自定义参考图");
    },
    [studio],
  );

  const renamePalette = useCallback(
    (id: string, name: string) => {
      const clean = name.trim();
      if (!clean) return;
      setPaletteRenames((prev) => {
        const next = { ...prev, [id]: clean };
        persistPrefs({ palette_renames: next });
        return next;
      });
    },
    [persistPrefs],
  );

  const renameColormap = useCallback(
    (id: string, name: string) => {
      const clean = name.trim();
      if (!clean) return;
      setColormapRenames((prev) => {
        const next = { ...prev, [id]: clean };
        persistPrefs({ colormap_renames: next });
        return next;
      });
    },
    [persistPrefs],
  );

  // Floating Previews (non-blocking, live recoloring, minimizable to tray)
  const openFloatingPreview = useCallback((kind: "flowchart" | "chart", targetId: string, title: string) => {
    const id = `fp:${kind}:${targetId}`;
    setFloatingPreviews((prev) => {
      const existing = prev.find((w) => w.id === id);
      fpZRef.current += 1;
      if (existing) {
        return prev.map((w) => (w.id === id ? { ...w, minimized: false, z: fpZRef.current } : w));
      }
      const offset = (prev.length % 6) * 28;
      const vw = typeof window !== "undefined" ? window.innerWidth : 1440;
      const vh = typeof window !== "undefined" ? window.innerHeight : 900;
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
      return [
        ...prev,
        {
          id,
          kind,
          targetId,
          title,
          x: Math.max(28, Math.min(vw - w - 24, baseX + offset)),
          y: Math.max(48, Math.min(vh - h - 20, baseY + offset)),
          w,
          h,
          z: fpZRef.current,
          minimized: false,
        },
      ];
    });
  }, []);

  const minimizeFloatingPreview = useCallback((id: string) => {
    setFloatingPreviews((prev) => prev.map((w) => (w.id === id ? { ...w, minimized: true } : w)));
  }, []);

  const restoreFloatingPreview = useCallback((id: string) => {
    fpZRef.current += 1;
    setFloatingPreviews((prev) => prev.map((w) => (w.id === id ? { ...w, minimized: false, z: fpZRef.current } : w)));
  }, []);

  const closeFloatingPreview = useCallback((id: string) => {
    setFloatingPreviews((prev) => prev.filter((w) => w.id !== id));
  }, []);

  const bringFloatingPreviewFront = useCallback((id: string) => {
    fpZRef.current += 1;
    setFloatingPreviews((prev) => prev.map((w) => (w.id === id ? { ...w, z: fpZRef.current } : w)));
  }, []);

  const updateFloatingPreviewRect = useCallback(
    (id: string, rect: Partial<Pick<AtlasFloatingPreview, "x" | "y" | "w" | "h">>) => {
      setFloatingPreviews((prev) => prev.map((w) => (w.id === id ? { ...w, ...rect } : w)));
    },
    [],
  );

  const reorderMinimizedPreviews = useCallback((fromId: string, toId: string) => {
    if (fromId === toId) return;
    setFloatingPreviews((prev) => {
      const a = prev.findIndex((w) => w.id === fromId);
      const b = prev.findIndex((w) => w.id === toId);
      if (a < 0 || b < 0) return prev;
      const next = [...prev];
      const [moved] = next.splice(a, 1);
      next.splice(b, 0, moved);
      return next;
    });
  }, []);

  // Persist real workspace figure metadata so page refresh & workspace switch never flash "1"
  useEffect(() => {
    const w = studio.activeWork;
    if (!w || w.isDemo || !w.figures.length) return;
    setWorkFiguresCache((prev) => {
      const existing = prev[w.id];
      if (
        existing &&
        existing.length === w.figures.length &&
        existing.every(
          (f, i) =>
            f.id === w.figures[i].id &&
            f.previewUrl === w.figures[i].previewUrl &&
            f.workbenchMode === w.figures[i].workbenchMode &&
            f.title === w.figures[i].title,
        )
      ) {
        return prev;
      }
      const next = { ...prev, [w.id]: w.figures };
      writeCachedWorkFigures(next);
      return next;
    });
  }, [studio.activeWork]);

  // Figure Workbench multi-figure workspace items: active workspace paper figures + local drafts
  const effectiveWorkId = useMemo(() => {
    if (studio.activeWorkId && !studio.activeWorkId.startsWith("work-")) return studio.activeWorkId;
    return studio.activeWork?.id || "";
  }, [studio.activeWorkId, studio.activeWork?.id]);

  const effectiveWorkFigures = useMemo<FigureItem[]>(() => {
    if (studio.activeWork && studio.activeWork.id === effectiveWorkId && studio.activeWork.figures.length > 0) {
      return studio.activeWork.figures;
    }
    if (effectiveWorkId && workFiguresCache[effectiveWorkId]?.length) {
      return workFiguresCache[effectiveWorkId];
    }
    return studio.activeWork?.id === effectiveWorkId ? studio.activeWork.figures : [];
  }, [studio.activeWork, effectiveWorkId, workFiguresCache]);

  const wbItems = useMemo<WorkbenchItemState[]>(() => {
    const fromWork: WorkbenchItemState[] = effectiveWorkFigures.map((fig) => {
      const key = `work:${effectiveWorkId}:${fig.id}`;
      const cached = wbWorkCache[key];
      if (cached) return cached;
      const tpl = flowcharts.find((t) => t.id === fig.tplId);
      const inferredMode: WorkbenchItemState["mode"] =
        fig.workbenchMode === "html_live" ? "html_live" : fig.hasScene ? "scene" : "data";
      return {
        key,
        sourceWorkId: effectiveWorkId,
        sourceFigId: fig.id,
        title: fig.title,
        caption: fig.caption,
        mode: inferredMode,
        paletteId: fig.palette || activePaletteId,
        cmapId: fig.cmapId || activeCmapId,
        scene: inferredMode === "scene" && tpl?.scene ? deepClone(tpl.scene) : undefined,
        previewUrl: fig.previewUrl,
        annotations: [],
        styleOpts: { lineWidth: 2.1, fontSize: 10, fontFamily: "sans", gridMode: "y", legendLoc: "upper-right" },
      };
    });
    const drafts = wbDrafts.filter((item) => !item.sourceWorkId || item.sourceWorkId === effectiveWorkId);
    const draftFigureIds = new Set(drafts.map((item) => item.sourceFigId).filter(Boolean));
    return [...fromWork.filter((item) => !draftFigureIds.has(item.sourceFigId)), ...drafts];
  }, [effectiveWorkId, effectiveWorkFigures, wbWorkCache, wbDrafts, flowcharts, activePaletteId, activeCmapId]);

  const activeWbItem = useMemo(
    () => wbItems.find((it) => it.key === activeWbKey) || wbItems[0] || null,
    [wbItems, activeWbKey],
  );

  useEffect(() => {
    if (!wbDraftsReady || studio.view !== "figure-workbench" || !activeWbItem || activeWbItem.key === activeWbKey) return;
    setActiveWbKey(activeWbItem.key);
  }, [wbDraftsReady, studio.view, activeWbItem, activeWbKey, setActiveWbKey]);

  // Key-scoped current item resolver so in-flight debounce/drag callbacks never mutate another draft.
  const wbItemsRef = useRef<WorkbenchItemState[]>([]);
  wbItemsRef.current = wbItems;
  const allDraftsRef = useRef(wbDrafts);
  allDraftsRef.current = wbDrafts;
  const findWbByKey = useCallback(
    (k: string): WorkbenchItemState | null => wbItemsRef.current.find((it) => it.key === k)
      || allDraftsRef.current.find((it) => it.key === k) || null,
    [],
  );
  const lastUndoCoalesceRef = useRef<{ key: string; ts: number; kind: string }>({ key: "", ts: 0, kind: "" });

  const pushUndoSnapshot = useCallback((k: string, snap: WorkbenchItemState, forceSeparate = true, kind = "edit") => {
    const now = Date.now();
    if (!forceSeparate && lastUndoCoalesceRef.current.key === k && lastUndoCoalesceRef.current.kind === kind && now - lastUndoCoalesceRef.current.ts < 600) {
      lastUndoCoalesceRef.current.ts = now;
      return;
    }
    lastUndoCoalesceRef.current = { key: k, ts: now, kind: forceSeparate ? "explicit" : kind };
    const stack = undoMapRef.current[k] || [];
    stack.push(cloneWorkbenchItem(snap));
    if (stack.length > 50) stack.shift();
    undoMapRef.current[k] = stack;
    redoMapRef.current[k] = [];
    setHistTick((t) => t + 1);
  }, []);

  const pushWorkbenchUndo = useCallback(() => {
    const k = activeWbKey || activeWbItem?.key;
    if (!k) return;
    const snap = findWbByKey(k);
    if (snap) pushUndoSnapshot(k, snap, true);
  }, [activeWbKey, activeWbItem, findWbByKey, pushUndoSnapshot]);

  const updateActiveWbItem = useCallback(
    (updater: (prev: WorkbenchItemState) => WorkbenchItemState, recordUndo = false, targetKey?: string, undoGroup?: string) => {
      const k = targetKey || activeWbItem?.key;
      if (!k) return;
      const current = findWbByKey(k);
      if (!current) return;
      if (recordUndo) {
        // Coalesce rapid successive edits to the same field (typing / color slider) into one undo step.
        pushUndoSnapshot(k, current, false, undoGroup);
      } else {
        // Mark that non-recorded edits happened, so a following recorded edit records from current baseline cleanly.
        lastUndoCoalesceRef.current = { key: "", ts: 0, kind: "" };
      }
      const applyFn = (base: WorkbenchItemState): WorkbenchItemState => ({
        ...updater(cloneWorkbenchItem(base)),
        dirty: true,
      });
      if (k.startsWith("work:")) {
        setWbWorkCache((prev) => {
          const base = prev[k] || current;
          return { ...prev, [k]: applyFn(base) };
        });
      } else {
        setWbDrafts((prev) => prev.map((d) => (d.key === k ? applyFn(d) : d)));
      }
    },
    [activeWbItem, findWbByKey, pushUndoSnapshot],
  );

  const undoWorkbench = useCallback(() => {
    const k = activeWbKey || activeWbItem?.key;
    if (!k) return;
    const stack = undoMapRef.current[k] || [];
    if (!stack.length) return;
    const cur = findWbByKey(k);
    if (!cur) return;
    lastUndoCoalesceRef.current = { key: "", ts: 0, kind: "" };
    const prevSnap = stack.pop()!;
    const rStack = redoMapRef.current[k] || [];
    rStack.push(cloneWorkbenchItem(cur));
    redoMapRef.current[k] = rStack;
    const restored = { ...prevSnap, dirty: true };
    if (k.startsWith("work:")) setWbWorkCache((p) => ({ ...p, [k]: restored }));
    else setWbDrafts((p) => p.map((d) => (d.key === k ? restored : d)));
    setHistTick((t) => t + 1);
  }, [activeWbKey, activeWbItem, findWbByKey]);

  const redoWorkbench = useCallback(() => {
    const k = activeWbKey || activeWbItem?.key;
    if (!k) return;
    const rStack = redoMapRef.current[k] || [];
    if (!rStack.length) return;
    const cur = findWbByKey(k);
    if (!cur) return;
    lastUndoCoalesceRef.current = { key: "", ts: 0, kind: "" };
    const nextSnap = rStack.pop()!;
    const stack = undoMapRef.current[k] || [];
    stack.push(cloneWorkbenchItem(cur));
    undoMapRef.current[k] = stack;
    const restored = { ...nextSnap, dirty: true };
    if (k.startsWith("work:")) setWbWorkCache((p) => ({ ...p, [k]: restored }));
    else setWbDrafts((p) => p.map((d) => (d.key === k ? restored : d)));
    setHistTick((t) => t + 1);
  }, [activeWbKey, activeWbItem, findWbByKey]);

  const openWorkFigureInWorkbench = useCallback(
    async (workId: string, fig: FigureItem, forceReload = false, artistId?: string) => {
      if (studio.activeWork.id !== workId) studio.selectWork(workId);
      const local = allDraftsRef.current.find((item) => item.sourceWorkId === workId && item.sourceFigId === fig.id);
      const key = local?.key || `work:${workId}:${fig.id}`;
      setActiveWbKey(key);
      studio.setView("figure-workbench", workId);
      const cached = wbWorkCache[key];
      if (local || (!artistId && (cached?.dirty || (!forceReload && cached)))) return;
      const targetWork = studio.works.find((w) => w.id === workId) || studio.activeWork;
      if (targetWork?.isDemo) {
        const tpl = flowcharts.find((t) => t.id === fig.tplId) || flowcharts[0];
        setWbWorkCache((prev) => ({
          ...prev,
          [key]: {
            key,
            sourceWorkId: workId,
            sourceFigId: fig.id,
            title: fig.title,
            caption: fig.caption,
            mode: "scene",
            paletteId: fig.palette || activePaletteId,
            cmapId: fig.cmapId || activeCmapId,
            scene: tpl?.scene ? deepClone(tpl.scene) : defaultBlankScene(),
            previewUrl: fig.previewUrl,
            annotations: [],
          },
        }));
        return;
      }
      if (!forceReload && !artistId && loadingWbKeysRef.current.has(key)) return;
      loadingWbKeysRef.current.add(key);
      setWbLoading(true);
      try {
        const payload = await loadWorkspaceFigureWorkbench(workId, fig.id, artistId);
        setWbWorkCache((prev) => ({
          ...prev,
          [key]: {
            key,
            sourceWorkId: workId,
            sourceFigId: fig.id,
            title: payload.title || fig.title,
            caption: payload.caption || fig.caption,
            mode: payload.mode,
            paletteId: payload.palette_id || fig.palette || activePaletteId,
            cmapId: payload.cmap_id || fig.cmapId || activeCmapId,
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
            previewUrl: payload.preview_url || fig.previewUrl,
            hasPythonSource: Boolean(payload.has_python_source),
            styleOpts: payload.style_opts || { lineWidth: 2.1, fontSize: 10, fontFamily: "sans", gridMode: "y" },
            annotations: payload.annotations || [],
          },
        }));
      } catch (err) {
        studio.showToast(`载入工作台失败：${err instanceof Error ? err.message : String(err)}`);
      } finally {
        loadingWbKeysRef.current.delete(key);
        setWbLoading(false);
      }
    },
    [studio, wbWorkCache, flowcharts, activePaletteId, activeCmapId, setActiveWbKey],
  );

  const invalidateWorkbenchFigure = useCallback(
    (workId: string, figId: string) => {
      const key = `work:${workId}:${figId}`;
      setWbWorkCache((prev) => {
        if (!(key in prev) || prev[key]?.dirty) return prev;
        const next = { ...prev };
        delete next[key];
        return next;
      });
    },
    [],
  );

  const serializeRegionsForApi = useCallback((regions?: ComposerRegion[]) => {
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
  }, []);

  const finalizeRegenSuccess = useCallback(
    async (
      workId: string,
      figId: string,
      label: string,
      res: FigureCandidatesResponse & { ok: boolean },
    ) => {
      // Preserve unsaved local workbench edits (dirty) when refreshing metadata after regen.
      setWbWorkCache((prev) => {
        const k = `work:${workId}:${figId}`;
        const cur = prev[k];
        if (cur?.dirty) return prev;
        if (!(k in prev)) return prev;
        const next = { ...prev };
        delete next[k];
        return next;
      });
      await studio.refreshBackendWorkspace(workId);
      const sel = (res.candidates || []).find((c) => c.artist_id === res.selected_candidate);
      if (sel?.preview_url) {
        studio.applyViewerPatches([{ projectId: workId, figId, previewUrl: sel.preview_url }]);
      }
      bumpFigureHistory(workId, figId);
      const total = (res.candidates || []).length;
      const syncNote = (res as unknown as { paper_sync_note?: string; paper_synced?: boolean }).paper_sync_note || "";
      studio.showToast(`已生成「${label}」新版本（共 ${total} 个历史版本，已自动切换并保留先前版本）${syncNote ? "；" + syncNote : ""}`);
    },
    [invalidateWorkbenchFigure, studio, bumpFigureHistory],
  );

  // Keep the recovery effect keyed only to the active workspace id; the full Studio context
  // changes every second while running (and on every log), which previously re-fired this fetch
  // constantly (observed 56,904 /figures/regenerate/active requests in one 13h run).
  const finalizeRegenSuccessRef = useRef(finalizeRegenSuccess);
  finalizeRegenSuccessRef.current = finalizeRegenSuccess;
  const studioLatestRef = useRef(studio);
  studioLatestRef.current = studio;

  // Auto-recover running background regenerations on page reload or workspace switch
  useEffect(() => {
    const active = studioLatestRef.current.activeWork;
    if (!active || active.isDemo || !active.id) return;
    const workId = active.id;
    const figures = active.figures;
    let alive = true;
    fetchActiveRegenerations(workId)
      .then((jobs) => {
        if (!alive || !jobs.length) return;
        for (const job of jobs) {
          const rk = `${workId}:${job.fig_id}`;
          if (regeneratingRef.current[rk]) continue;
          const current = studioLatestRef.current.activeWork;
          const figObj = (current?.id === workId ? current.figures : figures).find((f) => f.id === job.fig_id);
          const label = job.topic || figObj?.title || job.fig_id;
          const entry: RegenJobState = {
            workId,
            figId: job.fig_id,
            title: label,
            baseArtistId: job.base_artist_id || "__active__",
            baseLabel: job.base_label || undefined,
            instruction: job.instruction || undefined,
            jobId: job.job_id,
            elapsedSec: Math.round(job.elapsed_s || 0),
          };
          regeneratingRef.current = { ...regeneratingRef.current, [rk]: entry };
          setRegeneratingFigs({ ...regeneratingRef.current });
          void pollFigureRegenerationJob(workId, job.fig_id, job.job_id, (elapsedSec) => {
            const cur = regeneratingRef.current[rk];
            if (!cur) return;
            regeneratingRef.current = { ...regeneratingRef.current, [rk]: { ...cur, elapsedSec } };
            setRegeneratingFigs({ ...regeneratingRef.current });
          })
            .then((res) => finalizeRegenSuccessRef.current(workId, job.fig_id, label, res))
            .catch((err) => {
              const msg = err instanceof Error ? err.message : String(err);
              studioLatestRef.current.showToast(`「${label}」重新生成失败：${msg}`);
              void studioLatestRef.current.refreshBackendWorkspace(workId).catch(() => {});
            })
            .finally(() => {
              const next = { ...regeneratingRef.current };
              delete next[rk];
              regeneratingRef.current = next;
              setRegeneratingFigs(next);
            });
        }
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [studio.activeWork?.id, studio.activeWork?.isDemo]);

  const regenerateWorkFigure = useCallback(
    async (
      workId: string,
      figId: string,
      opts?: {
        title?: string;
        section?: string;
        caption?: string;
        paletteId?: string;
        tplId?: string;
        baseArtistId?: string;
        baseLabel?: string;
        instruction?: string;
        regions?: ComposerRegion[];
        emitUserBubble?: boolean;
        recordUserChat?: boolean;
        chatStacks?: Array<Record<string, unknown>>;
      },
    ): Promise<(FigureCandidatesResponse & { ok: boolean }) | null> => {
      const rk = `${workId}:${figId}`;
      if (regeneratingRef.current[rk]) {
        studio.showToast("该图正在重新生成中，可先操作其他图件或切换其他图的历史版本");
        return null;
      }
      const workObj = studio.works.find((w) => w.id === workId) || studio.activeWork;
      const figObj = workObj?.figures.find((f) => f.id === figId);
      const label = opts?.title || figObj?.title || figId;
      const baseTag = opts?.baseArtistId || "__active__";
      const baseLbl = (opts?.baseLabel || "").trim();
      const userInstr = (opts?.instruction || "").trim();
      const emitUser = opts?.emitUserBubble !== false;
      const recordUser = opts?.recordUserChat !== false;

      if (emitUser) {
        const chipItem: DragItem = {
          kind: "figure",
          id: figId,
          tplId: opts?.tplId || figObj?.tplId || "flow-t001",
          palette: opts?.paletteId || figObj?.palette || studio.atlasPalette,
          title: baseLbl ? `${label} · ${baseLbl}` : label,
          file: figObj?.file || `figures/${figId}.png`,
          previewUrl: figObj?.previewUrl,
          artistId: opts?.baseArtistId,
          artistLabel: baseLbl || undefined,
        };
        const bubbleText = userInstr
          ? userInstr
          : baseLbl
            ? `基于历史版本「${baseLbl}」重新生成「${label}」（保持原论文版面尺寸不变）。`
            : `基于当前图重新生成「${label}」（保持原论文版面尺寸不变）。`;
        studio.appendWorkChatMessages(workId, [
          {
            type: "user",
            text: bubbleText,
            regions: opts?.regions && opts.regions.length ? opts.regions : undefined,
            slots: [{ items: [chipItem] }],
          },
        ]);
      }

      regeneratingRef.current = {
        ...regeneratingRef.current,
        [rk]: {
          workId,
          figId,
          title: label,
          baseArtistId: baseTag,
          baseLabel: baseLbl || undefined,
          instruction: userInstr || undefined,
          elapsedSec: 0,
        },
      };
      setRegeneratingFigs({ ...regeneratingRef.current });
      studio.showToast(
        baseLbl
          ? `已提交基于「${baseLbl}」重新生成「${label}」（支持多图并行）`
          : `已提交重新生成「${label}」（支持多图并行）`,
      );
      try {
        const res = await regenerateFigureVersion(
          workId,
          figId,
          {
            topic: label,
            section: opts?.section ?? figObj?.section ?? "",
            caption: opts?.caption ?? figObj?.caption ?? label,
            instruction: userInstr || undefined,
            regions: opts?.regions?.length ? serializeRegionsForApi(opts.regions) : undefined,
            base_artist_id: opts?.baseArtistId || undefined,
            base_label: baseLbl || undefined,
            record_user_chat: recordUser,
            record_assistant_chat: true,
            chat_stacks: opts?.chatStacks,
            palette_id: opts?.paletteId || figObj?.palette || studio.atlasPalette || activePaletteId,
            custom_colors: undefined,
            alpha_pct: undefined,
            cmap_id: undefined,
            custom_cmap_stops: undefined,
            reference_template_id: opts?.tplId ?? figObj?.tplId ?? "",
          },
          (elapsedSec) => {
            const cur = regeneratingRef.current[rk];
            if (!cur) return;
            regeneratingRef.current = { ...regeneratingRef.current, [rk]: { ...cur, elapsedSec } };
            setRegeneratingFigs({ ...regeneratingRef.current });
          },
          (jobId) => {
            const cur = regeneratingRef.current[rk];
            if (!cur) return;
            regeneratingRef.current = { ...regeneratingRef.current, [rk]: { ...cur, jobId } };
            setRegeneratingFigs({ ...regeneratingRef.current });
          },
        );
        await finalizeRegenSuccess(workId, figId, label, res);
        return res;
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        studio.showToast(`「${label}」重新生成失败：${msg}`);
        void studio.refreshBackendWorkspace(workId).catch(() => {});
        throw err;
      } finally {
        const next = { ...regeneratingRef.current };
        delete next[rk];
        regeneratingRef.current = next;
        setRegeneratingFigs(next);
      }
    },
    [
      studio,
      activePaletteId,
      customColors,
      customAlpha,
      activeCmapId,
      customCmapStops,
      serializeRegionsForApi,
      finalizeRegenSuccess,
    ],
  );

  const [composerRegenFailures, setComposerRegenFailures] = useState<Record<string, ComposerRegenFailure>>({});
  const dismissComposerRegen = useCallback((key: string) => {
    setComposerRegenFailures((prev) => {
      const next = { ...prev };
      delete next[key];
      return next;
    });
  }, []);
  const submitComposerRegen = useCallback(async (key: string, request: ComposerRegenFailure) => {
    try {
      const result = await regenerateWorkFigure(request.workId, request.figId, request.options);
      if (!result?.ok) throw new Error("该配图未完成重新生成");
      dismissComposerRegen(key);
    } catch (error) {
      setComposerRegenFailures((prev) => ({
        ...prev,
        [key]: { ...request, pending: false, error: error instanceof Error ? error.message : "重新生成失败" },
      }));
    }
  }, [regenerateWorkFigure, dismissComposerRegen]);
  const retryComposerRegen = useCallback((key: string) => {
    const request = composerRegenFailures[key];
    if (!request || request.pending || request.workId !== studio.activeWork.id) return;
    setComposerRegenFailures((prev) => ({ ...prev, [key]: { ...request, pending: true } }));
    void submitComposerRegen(key, request);
  }, [composerRegenFailures, studio.activeWork.id, submitComposerRegen]);

  const regenerateFromComposer = useCallback(
    async (params: {
      workId: string;
      text: string;
      slots: ComposerSlot[];
      regions: ComposerRegion[];
    }): Promise<boolean> => {
      const { workId, text, slots, regions } = params;
      const workObj = studio.works.find((w) => w.id === workId) || studio.activeWork;
      if (!workObj || workObj.isDemo) return false;

      // Collect unique target paper figures from dragged slots & pinned regions
      const targetMap = new Map<
        string,
        {
          figId: string;
          title: string;
          tplId?: string;
          paletteId?: string;
          baseArtistId?: string;
          baseLabel?: string;
          regions: ComposerRegion[];
        }
      >();

      for (const sl of slots) {
        const atlasInSlot = sl.items.find((it) => it.kind === "atlas");
        for (const it of sl.items) {
          if (it.kind !== "figure" || !it.id) continue;
          const figObj = workObj.figures.find((f) => f.id === it.id);
          if (!figObj) continue;
          const prev = targetMap.get(it.id);
          targetMap.set(it.id, {
            figId: it.id,
            title: figObj.title || it.title,
            tplId: atlasInSlot?.tplId || prev?.tplId || figObj.tplId,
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
        const figObj = workObj.figures.find((f) => f.id === fid);
        if (!figObj) continue;
        const existing = targetMap.get(fid);
        if (existing) {
          existing.regions.push(rg);
        } else {
          targetMap.set(fid, {
            figId: fid,
            title: figObj.title,
            tplId: figObj.tplId,
            paletteId: figObj.palette,
            regions: [rg],
          });
        }
      }

      const targets = Array.from(targetMap.values());
      if (targets.length === 0) return false;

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

      // Emit ONE combined user context bubble into Chat Stream right away
      studio.appendWorkChatMessages(workId, [
        {
          type: "user",
          text: displayText,
          regions: regions.length ? regions : undefined,
          slots: displaySlots.length ? displaySlots : undefined,
        },
      ]);

      // Build serialized stacks for the first request so backend persists ONE user turn cleanly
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

      targets.forEach((target, index) => {
        const options = {
          title: target.title,
          tplId: target.tplId,
          paletteId: target.paletteId,
          baseArtistId: target.baseArtistId,
          baseLabel: target.baseLabel,
          instruction: cleanText || (target.regions.length ? "请按图片定点或框选标注重新生成。" : ""),
          regions: target.regions,
          emitUserBubble: false,
          recordUserChat: index === 0,
          chatStacks: index === 0 && apiStacks.length ? apiStacks : undefined,
        };
        void submitComposerRegen(crypto.randomUUID(), {
          workId, figId: target.figId, title: target.title, error: "", pending: true, options,
        });
      });
      return true;
    },
    [studio, submitComposerRegen],
  );

  // Auto-hydrate persisted work figure IMMEDIATELY on page refresh (at t=0 without waiting for workspace list)
  useEffect(() => {
    if (!wbDraftsReady || (studio.view !== "figure-workbench" && !studio.detachedPanels["figure-workbench"])) return;
    if (!activeWbKey.startsWith("work:")) return;
    if (wbWorkCache[activeWbKey] || loadingWbKeysRef.current.has(activeWbKey)) return;
    const [, wid, fid] = activeWbKey.split(":");
    if (!wid || !fid || wid.startsWith("work-")) return;
    const work = studio.works.find((w) => w.id === wid);
    if (work?.isDemo) return;
    const fig = work?.figures.find((f) => f.id === fid) || workFiguresCache[wid]?.find((f) => f.id === fid);
    loadingWbKeysRef.current.add(activeWbKey);
    setWbLoading(true);
    loadWorkspaceFigureWorkbench(wid, fid)
      .then((payload) => {
        setWbWorkCache((prev) => ({
          ...prev,
          [activeWbKey]: {
            key: activeWbKey,
            sourceWorkId: wid,
            sourceFigId: fid,
            title: payload.title || fig?.title || fid,
            caption: payload.caption || fig?.caption || "",
            mode: payload.mode,
            paletteId: payload.palette_id || fig?.palette || activePaletteId,
            cmapId: payload.cmap_id || fig?.cmapId || activeCmapId,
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
            hasPythonSource: Boolean(payload.has_python_source),
            styleOpts: payload.style_opts || { lineWidth: 2.1, fontSize: 10, fontFamily: "sans", gridMode: "y" },
            annotations: payload.annotations || [],
          },
        }));
      })
      .catch(() => {})
      .finally(() => {
        loadingWbKeysRef.current.delete(activeWbKey);
        setWbLoading(false);
      });
  }, [activeWbKey, wbWorkCache, studio.works, studio.view, studio.detachedPanels, wbDraftsReady, workFiguresCache, activePaletteId, activeCmapId]);

  const switchWorkbenchItem = useCallback(
    (key: string) => {
      setActiveWbKey(key);
      if (key.startsWith("work:") && !wbWorkCache[key]) {
        const [, wid, fid] = key.split(":");
        const fig = effectiveWorkFigures.find((f) => f.id === fid);
        if (fig) void openWorkFigureInWorkbench(wid, fig);
      }
    },
    [wbWorkCache, effectiveWorkFigures, openWorkFigureInWorkbench, setActiveWbKey],
  );

  const openFlowchartInWorkbench = useCallback(
    (tpl: FlowchartTemplateItem) => {
      const key = `draft:fc:${tpl.id}:${crypto.randomUUID()}`;
      const isHtmlTpl = tpl.render_mode === "html" || !tpl.scene;
      if (isHtmlTpl) {
        const wPx = Math.max(480, tpl.width_px || 720);
        const hPx = Math.max(280, tpl.height_px || 420);
        const placeholder: WorkbenchItemState = {
          key,
        sourceWorkId: effectiveWorkId || undefined,
          title: tpl.title || tpl.name,
          caption: tpl.title || tpl.name,
          mode: "html_live",
          paletteId: activePaletteId,
          customColors: [...customColors],
          alphaPct: customAlpha,
          cmapId: activeCmapId,
          htmlContent: "",
          htmlWidthPx: wPx,
          htmlHeightPx: hPx,
          annotations: [],
        };
        setWbDrafts((prev) => [placeholder, ...prev]);
        setActiveWbKey(key);
        studio.setView("figure-workbench");
        void import("../components/atlas/TemplateVectorStage").then((module) => module.fetchFlowchartTemplateHtml(tpl.id)).then((rawHtml) => {
          if (!rawHtml) return;
          setWbDrafts((prev) =>
            prev.map((d) => (d.key === key ? { ...d, htmlContent: rawHtml } : d)),
          );
        });
        return;
      }
      const item: WorkbenchItemState = {
        key,
        sourceWorkId: effectiveWorkId || undefined,
        title: tpl.title || tpl.name,
        caption: tpl.title || tpl.name,
        mode: "scene",
        paletteId: activePaletteId,
        customColors: [...customColors],
        alphaPct: customAlpha,
        cmapId: activeCmapId,
        scene: tpl.scene ? deepClone(tpl.scene) : defaultBlankScene(),
        annotations: [],
      };
      setWbDrafts((prev) => [item, ...prev]);
      setActiveWbKey(key);
      studio.setView("figure-workbench");
    },
    [activePaletteId, customColors, customAlpha, activeCmapId, effectiveWorkId, studio, setActiveWbKey],
  );

  const openDataChartInWorkbench = useCallback(
    (chart: SciChartCatalogItem) => {
      const key = `draft:ch:${chart.id}:${crypto.randomUUID()}`;
      const item: WorkbenchItemState = {
        key,
        sourceWorkId: effectiveWorkId || undefined,
        title: chart.name,
        caption: chart.name,
        mode: "data",
        paletteId: activePaletteId,
        customColors: [...customColors],
        alphaPct: customAlpha,
        cmapId: activeCmapId,
        chartId: chart.id,
        styleOpts: { lineWidth: 2.1, fontSize: 10, fontFamily: "sans", gridMode: "y", legendLoc: "upper-right" },
        annotations: [],
      };
      setWbDrafts((prev) => [item, ...prev]);
      setActiveWbKey(key);
      studio.setView("figure-workbench");
    },
    [activePaletteId, customColors, customAlpha, activeCmapId, effectiveWorkId, studio],
  );

  const addWorkbenchProject = useCallback((figure: Omit<WorkbenchItemState, "key">) => {
    const key = "draft:import:" + crypto.randomUUID();
    setWbDrafts((prev) => [{
      ...figure, key, sourceWorkId: effectiveWorkId || undefined, sourceFigId: undefined,
      previewUrl: undefined, hasPythonSource: false, dirty: true,
    }, ...prev]);
    setActiveWbKey(key);
  }, [effectiveWorkId, setActiveWbKey]);

  const createBlankFlowchartDraft = useCallback(() => {
    const key = `draft:blank:${crypto.randomUUID()}`;
    const item: WorkbenchItemState = {
      key,
        sourceWorkId: effectiveWorkId || undefined,
      title: `空白流程图 ${wbDrafts.length + 1}`,
      caption: "新建建模技术路线图",
      mode: "scene",
      paletteId: activePaletteId,
      customColors: [...customColors],
      alphaPct: customAlpha,
      cmapId: activeCmapId,
      scene: defaultBlankScene(),
      annotations: [],
    };
    setWbDrafts((prev) => [item, ...prev]);
    setActiveWbKey(key);
  }, [wbDrafts.length, activePaletteId, customColors, customAlpha, activeCmapId, effectiveWorkId]);

  const createDataChartDraft = useCallback(
    (chartId?: string) => {
      const chosen = charts.find((c) => c.id === chartId) || charts[0];
      if (!chosen) return;
      openDataChartInWorkbench(chosen);
    },
    [charts, openDataChartInWorkbench],
  );

  const duplicateWorkbenchItem = useCallback(
    (key: string) => {
      const target = wbItems.find((it) => it.key === key);
      if (!target) return;
      const copyKey = `draft:dup:${crypto.randomUUID()}`;
      const copy: WorkbenchItemState = {
        ...cloneWorkbenchItem(target),
        key: copyKey,
        sourceWorkId: effectiveWorkId || undefined,
        sourceFigId: undefined,
        title: `${target.title}（副本）`,
      };
      setWbDrafts((prev) => [copy, ...prev]);
      setActiveWbKey(copyKey);
      studio.showToast("已复制为新草稿");
    },
    [wbItems, effectiveWorkId, studio, setActiveWbKey],
  );

  const removeWorkbenchDraft = useCallback(
    (key: string) => {
      if (!key.startsWith("draft:")) return;
      setWbDrafts((prev) => {
        const next = prev.filter((d) => d.key !== key);
        if (activeWbKey === key) setActiveWbKey(next[0]?.key || "");
        return next;
      });
    },
    [activeWbKey],
  );

  const workbenchSaveInFlight = useRef(false);
  const saveActiveWorkbenchToPaper = useCallback(
    async (rerunScript = false, overrideHtml?: string | null, overrideSvg?: string | null, renderedSvg?: string | null) => {
      if (!activeWbItem || workbenchSaveInFlight.current) return;
      const workId = activeWbItem.sourceWorkId || (!studio.activeWork.isDemo ? studio.activeWork.id : "");
      if (!workId || !studio.works.some((work) => work.id === workId && !work.isDemo)) {
        studio.showToast("草稿已暂存在浏览器。打开作品后可另存为论文配图");
        return;
      }
      const figId =
        activeWbItem.sourceFigId ||
        `fig_wb_${activeWbItem.key.replace(/[^\w-]/g, "_").slice(-24)}`;
      const htmlToSave = overrideHtml ?? activeWbItem.htmlContent ?? null;
      const svgToSave = overrideSvg ?? activeWbItem.svgContent ?? null;
      workbenchSaveInFlight.current = true;
      setWbSaving(true);
      try {
        const res = await saveWorkspaceFigureWorkbench(workId, figId, {
          mode: activeWbItem.mode,
          title: activeWbItem.title,
          caption: activeWbItem.caption || activeWbItem.title,
          palette_id: activeWbItem.paletteId || activePaletteId,
          custom_colors: activeWbItem.customColors && activeWbItem.customColors.length ? activeWbItem.customColors : null,
          alpha_pct: activeWbItem.alphaPct ?? 0,
          cmap_id: activeWbItem.cmapId || activeCmapId,
          custom_cmap_stops: activeWbItem.customCmapStops && activeWbItem.customCmapStops.length >= 2
            ? activeWbItem.customCmapStops
            : null,
          scene: activeWbItem.mode === "scene" ? activeWbItem.scene || null : null,
          html_content: activeWbItem.mode === "html_live" ? htmlToSave : null,
          svg_content: activeWbItem.mode === "data" ? svgToSave : null,
          rendered_svg: renderedSvg,
          annotations: activeWbItem.annotations || [],
          style_opts: (activeWbItem.styleOpts || {}) as DataChartStyleOpts,
          rerun_script: rerunScript,
          summary: `图工作台回写「${activeWbItem.title}」`,
        });
        if (!res.ok) throw new Error("服务未确认保存结果");
        if (activeWbItem.key.startsWith("work:")) {
          setWbWorkCache((prev) => {
            const cur = prev[activeWbItem.key];
            if (!cur) return prev;
            const stillSame = cur === activeWbItem;
            const savedContents = stillSame ? {
              htmlContent: activeWbItem.mode === "html_live" && htmlToSave ? htmlToSave : cur.htmlContent,
              svgContent: activeWbItem.mode === "data" ? res.svg_content || svgToSave || cur.svgContent : cur.svgContent,
              dirty: false,
            } : {};
            return {
              ...prev,
              [activeWbItem.key]: {
                ...cur,
                ...savedContents,
                previewUrl: res.preview_url || cur.previewUrl,
              },
            };
          });
        }
        if (activeWbItem.key.startsWith("draft:")) {
          setWbDrafts((prev) => prev.map((draft) => draft.key === activeWbItem.key ? {
            ...draft, sourceWorkId: workId, sourceFigId: res.fig_id,
            dirty: draft === activeWbItem ? false : draft.dirty,
          } : draft));
        }
        if (res.preview_url) {
          studio.applyViewerPatches([{ projectId: workId, figId, previewUrl: res.preview_url }]);
        }
        bumpFigureHistory(workId, figId);
        void studio.refreshBackendWorkspace(workId).catch(() => {});
        const formats = [res.files?.pdf && "PDF", res.files?.png && "PNG", res.files?.svg && "SVG"].filter(Boolean);
        const saved = formats.length ? `已保存 ${formats.join(" / ")}` : "已保存图件配置";
        const sync = res.paper_synced ? "，已更新论文" : res.paper_sync_note ? `。${res.paper_sync_note}` : "";
        studio.showToast(`${saved}（${res.fig_id}）${sync}`);
      } catch (err) {
        studio.showToast(`保存失败：${err instanceof Error ? err.message : String(err)}`);
      } finally {
        workbenchSaveInFlight.current = false;
        setWbSaving(false);
      }
    },
    [activeWbItem, studio, activePaletteId, customColors, customAlpha, activeCmapId, customCmapStops, bumpFigureHistory],
  );

  const canPrevPalette = useMemo(() => {
    void palHistTick;
    return palHistRef.current.length > 0;
  }, [palHistTick]);

  const canPrevColormap = useMemo(() => {
    void cmapHistTick;
    return cmapHistRef.current.length > 0;
  }, [cmapHistTick]);

  const wbCanUndo = useMemo(() => {
    void histTick;
    return Boolean(activeWbItem && (undoMapRef.current[activeWbItem.key]?.length || 0) > 0);
  }, [activeWbItem, histTick]);

  const wbCanRedo = useMemo(() => {
    void histTick;
    return Boolean(activeWbItem && (redoMapRef.current[activeWbItem.key]?.length || 0) > 0);
  }, [activeWbItem, histTick]);

  const closeCandidatesModal = useCallback(() => setCandidatesModal(null), []);

  const exportActiveWbPng = useCallback(
    async (overrideHtml?: string | null) => {
      if (!activeWbItem) return;
      const workId = activeWbItem.sourceWorkId || (!studio.activeWork.isDemo ? studio.activeWork.id : "");
      if (!workId) {
        studio.showToast("请先打开一个真实工作区的图件后再导出 HTML 高清 PNG");
        return;
      }
      const htmlToRender = overrideHtml ?? activeWbItem.htmlContent ?? "";
      if (!htmlToRender.trim()) {
        studio.showToast("画布内容尚未载入完成，请稍后再试");
        return;
      }
      studio.showToast("正在将当前画布实时渲染为高清 PNG…");
      try {
        const blob = await exportWorkbenchHtmlPng(workId, {
          html_content: htmlToRender,
          width_px: activeWbItem.htmlWidthPx || 720,
          height_px: activeWbItem.htmlHeightPx || 480,
          palette_id: activeWbItem.paletteId || activePaletteId,
          custom_colors: activeWbItem.customColors && activeWbItem.customColors.length ? activeWbItem.customColors : null,
          alpha_pct: activeWbItem.alphaPct ?? 0,
          cmap_id: activeWbItem.cmapId || activeCmapId,
          custom_cmap_stops: activeWbItem.customCmapStops && activeWbItem.customCmapStops.length >= 2 ? activeWbItem.customCmapStops : null,
        });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `${(activeWbItem.title || "figure").replace(/[^\w\u4e00-\u9fff-]+/g, "_")}_高清.png`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 2000);
        studio.showToast("已导出包含当前最新修改的高清 PNG");
      } catch (err) {
        studio.showToast(`导出 PNG 失败：${err instanceof Error ? err.message : String(err)}`);
      }
    },
    [activeWbItem, studio, activePaletteId, activeCmapId],
  );

  const value = useMemo<FigureStudioContextValue>(
    () => ({
      exportActiveWbPng,
      loaded,
      catalogError,
      loadCatalog,
      wbDraftsReady,
      composerRegenFailures,
      retryComposerRegen,
      dismissComposerRegen,
      palettes,
      colormaps,
      allPalettes,
      allColormaps,
      icons,
      iconCategories,
      iconMap,
      flowcharts,
      charts,
      referencePool,
      refreshReferencePool,
      uploadReferenceImage,
      removeReferenceImage,
      activePaletteId,
      lastRealPaletteId,
      customColors,
      customAlpha,
      activeCmapId,
      lastRealCmapId,
      customCmapStops,
      customCmapKind,
      activeTokens,
      favoritePalettes,
      favoriteColormaps,
      customPalettes,
      customColormaps,
      paletteRenames,
      colormapRenames,
      getPaletteName,
      getColormapName,
      findPalette,
      findColormap,
      selectPalette,
      selectColormap,
      setSlotColor,
      setCmapStopColor,
      setCustomColorsLive,
      setCustomAlphaLive,
      resetCustomPalette,
      saveCustomPalette,
      setCustomCmapLive,
      resetCustomColormap,
      saveCustomColormap,
      randomPalette,
      previousPalette,
      canPrevPalette,
      randomColormap,
      previousColormap,
      canPrevColormap,
      toggleFavoritePalette,
      toggleFavoriteColormap,
      renamePalette,
      renameColormap,
      atlasTab,
      setAtlasTab,
      flowCat,
      setFlowCat,
      chartFam,
      setChartFam,
      atlasPanelMode,
      setAtlasPanelMode,
      drawerGridHeight,
      setDrawerGridHeight,
      floatingPreviews,
      openFloatingPreview,
      minimizeFloatingPreview,
      restoreFloatingPreview,
      closeFloatingPreview,
      bringFloatingPreviewFront,
      updateFloatingPreviewRect,
      reorderMinimizedPreviews,
      wbItems,
      activeWbKey,
      activeWbItem,
      wbLoading,
      wbSaving,
      wbCanUndo,
      wbCanRedo,
      switchWorkbenchItem,
      openFlowchartInWorkbench,
      openDataChartInWorkbench,
      openWorkFigureInWorkbench,
      invalidateWorkbenchFigure,
      regeneratingFigs,
      historyRefreshTick,
      historyRefreshMap,
      regenerateWorkFigure,
      regenerateFromComposer,
      createBlankFlowchartDraft,
      addWorkbenchProject,
      createDataChartDraft,
      duplicateWorkbenchItem,
      removeWorkbenchDraft,
      pushWorkbenchUndo,
      updateActiveWbItem,
      undoWorkbench,
      redoWorkbench,
      saveActiveWorkbenchToPaper,
      candidatesModal,
      openCandidatesModal: setCandidatesModal,
      closeCandidatesModal,
    }),
    [
      loaded,
      catalogError,
      loadCatalog,
      wbDraftsReady,
      composerRegenFailures,
      retryComposerRegen,
      dismissComposerRegen,
      palettes,
      colormaps,
      allPalettes,
      allColormaps,
      icons,
      iconCategories,
      iconMap,
      flowcharts,
      charts,
      referencePool,
      refreshReferencePool,
      uploadReferenceImage,
      removeReferenceImage,
      activePaletteId,
      lastRealPaletteId,
      customColors,
      customAlpha,
      activeCmapId,
      lastRealCmapId,
      customCmapStops,
      customCmapKind,
      activeTokens,
      favoritePalettes,
      favoriteColormaps,
      customPalettes,
      customColormaps,
      paletteRenames,
      colormapRenames,
      getPaletteName,
      getColormapName,
      findPalette,
      findColormap,
      selectPalette,
      selectColormap,
      setSlotColor,
      setCmapStopColor,
      setCustomColorsLive,
      setCustomAlphaLive,
      resetCustomPalette,
      saveCustomPalette,
      setCustomCmapLive,
      resetCustomColormap,
      saveCustomColormap,
      randomPalette,
      previousPalette,
      canPrevPalette,
      randomColormap,
      previousColormap,
      canPrevColormap,
      toggleFavoritePalette,
      toggleFavoriteColormap,
      renamePalette,
      renameColormap,
      atlasTab,
      flowCat,
      chartFam,
      atlasPanelMode,
      drawerGridHeight,
      floatingPreviews,
      openFloatingPreview,
      minimizeFloatingPreview,
      restoreFloatingPreview,
      closeFloatingPreview,
      bringFloatingPreviewFront,
      updateFloatingPreviewRect,
      reorderMinimizedPreviews,
      wbItems,
      activeWbKey,
      activeWbItem,
      wbLoading,
      wbSaving,
      wbCanUndo,
      wbCanRedo,
      switchWorkbenchItem,
      openFlowchartInWorkbench,
      openDataChartInWorkbench,
      openWorkFigureInWorkbench,
      invalidateWorkbenchFigure,
      regeneratingFigs,
      historyRefreshTick,
      historyRefreshMap,
      regenerateWorkFigure,
      regenerateFromComposer,
      createBlankFlowchartDraft,
      addWorkbenchProject,
      createDataChartDraft,
      duplicateWorkbenchItem,
      removeWorkbenchDraft,
      pushWorkbenchUndo,
      updateActiveWbItem,
      undoWorkbench,
      redoWorkbench,
      saveActiveWorkbenchToPaper,
      exportActiveWbPng,
      candidatesModal,
      closeCandidatesModal,
    ],
  );

  return <FigureStudioContext.Provider value={value}>{children}</FigureStudioContext.Provider>;
}

export function useFigureStudio(): FigureStudioContextValue {
  const ctx = useContext(FigureStudioContext);
  if (!ctx) throw new Error("useFigureStudio must be used inside FigureStudioProvider");
  return ctx;
}
