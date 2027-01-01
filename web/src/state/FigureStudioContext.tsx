/* Dedicated Figure Studio state: 232 palettes, 25 colormaps, 50 flowcharts, 157 charts, floating previews, and Figure Workbench. */

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import {
  exportWorkbenchHtmlPng,
  fetchActiveRegenerations,
  fetchFiguresCatalog,
  loadWorkspaceFigureWorkbench,
  pollFigureRegenerationJob,
  regenerateFigureVersion,
  saveFigureColorPrefs,
  saveWorkspaceFigureWorkbench,
  type FigureCandidatesResponse,
} from "../api/figuresApi";
import {
  canonicalPaletteId,
  derivePaletteTokens,
  FALLBACK_COLORMAPS,
  FALLBACK_PALETTES,
  normalizeHex,
} from "../lib/figures/paletteEngine";
import type {
  AtlasFloatingPreview,
  DerivedPaletteTokens,
  FigureColorPrefs,
  FlowchartTemplateItem,
  SciChartCatalogItem,
  SciIconDef,
  ScientificColormap,
  ScientificPalette,
  WorkbenchItemState,
} from "../types/figures";
import type { ComposerRegion, ComposerSlot, FigureItem } from "../types/studio";
import * as H from "./figureStudioHelpers";
import type { CandidatesModalTarget, RegenJobState, UndoCoalesceState } from "./figureStudioHelpers";
import { useStudio } from "./StudioContext";

export { shouldCoalesceUndo } from "./figureStudioHelpers";
export type { CandidatesModalTarget, RegenJobState };

export type AtlasPanelMode = null | "palettes" | "custom-palette" | "colormaps" | "custom-colormap";

export interface WorkbenchSaveResult {
  workId: string;
  figureId: string;
  paperSynced: boolean;
  message: string;
  error?: boolean;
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
  bumpFigureHistory: (workId: string, figId: string) => void;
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
  exportActiveWbPng?: (overrideHtml?: string | null) => Promise<void>;
  undoWorkbench: () => void;
  redoWorkbench: () => void;
  saveActiveWorkbenchToPaper: (rerunScript?: boolean, overrideHtml?: string | null, overrideSvg?: string | null, renderedSvg?: string | null) => Promise<WorkbenchSaveResult | undefined>;

  // Multi-window Figure History Modals
  candidatesModal: CandidatesModalTarget | null;
  candidatesModals: CandidatesModalTarget[];
  openCandidatesModal: (target: CandidatesModalTarget) => void;
  closeCandidatesModal: (targetKey?: string) => void;
}

const FigureStudioContext = createContext<FigureStudioContextValue | null>(null);

export function FigureStudioProvider({ children }: { children: React.ReactNode }) {
  const studio = useStudio();
  const studioRef = useRef(studio);
  studioRef.current = studio;

  // Catalog state
  const [loaded, setLoaded] = useState(false);
  const [catalogError, setCatalogError] = useState("");
  const catalogRequest = useRef(false);
  const [palettes, setPalettes] = useState<ScientificPalette[]>(FALLBACK_PALETTES);
  const [colormaps, setColormaps] = useState<ScientificColormap[]>(FALLBACK_COLORMAPS);
  const [icons, setIcons] = useState<SciIconDef[]>([]);
  const [iconCategories, setIconCategories] = useState<string[]>([]);
  const [flowcharts, setFlowcharts] = useState<FlowchartTemplateItem[]>([]);
  const [charts, setCharts] = useState<SciChartCatalogItem[]>([]);

  // Color & palette state
  const initPrefs = useMemo(() => H.readLocalPrefs(), []);
  const initPalId = canonicalPaletteId(initPrefs.active_palette_id || "cur_slate_teal");
  const initCmapId = initPrefs.active_cmap_id || "parula";
  const [activePaletteId, setActivePaletteId] = useState<string>(initPalId);
  const [lastRealPaletteId, setLastRealPaletteId] = useState<string>(initPalId);
  const [customColors, setCustomColors] = useState<string[]>(FALLBACK_PALETTES[5].colors);
  const [customAlpha, setCustomAlpha] = useState<number>(0);

  const [activeCmapId, setActiveCmapId] = useState<string>(initCmapId);
  const [lastRealCmapId, setLastRealCmapId] = useState<string>(initCmapId);
  const [customCmapStops, setCustomCmapStops] = useState<string[]>(H.normalizeEditableCmapStops(FALLBACK_COLORMAPS[0].stops));
  const [customCmapKind, setCustomCmapKind] = useState<"sequential" | "diverging">("sequential");

  const [favoritePalettes, setFavoritePalettes] = useState<string[]>(
    Array.isArray(initPrefs.favorite_palettes)
      ? Array.from(new Set(initPrefs.favorite_palettes.map(canonicalPaletteId)))
      : H.DEFAULT_FAV_PALS,
  );
  const [favoriteColormaps, setFavoriteColormaps] = useState<string[]>(
    Array.isArray(initPrefs.favorite_colormaps)
      ? initPrefs.favorite_colormaps
      : H.DEFAULT_FAV_CMAPS,
  );
  const [customPalettes, setCustomPalettes] = useState<ScientificPalette[]>(initPrefs.custom_palettes || []);
  const [customColormaps, setCustomColormaps] = useState<ScientificColormap[]>(initPrefs.custom_colormaps || []);
  const [paletteRenames, setPaletteRenames] = useState<Record<string, string>>(initPrefs.palette_renames || {});
  const [colormapRenames, setColormapRenames] = useState<Record<string, string>>(initPrefs.colormap_renames || {});

  const palHistRef = useRef<string[]>([]);
  const cmapHistRef = useRef<string[]>([]);
  const [palHistTick, setPalHistTick] = useState(0);
  const [cmapHistTick, setCmapHistTick] = useState(0);

  // Single latest-color ref snapshot so color & workbench callbacks stay reference-stable
  const colorRef = useRef({
    activePaletteId,
    lastRealPaletteId,
    activeCmapId,
    lastRealCmapId,
    customColors,
    customAlpha,
    customPalettes,
    customColormaps,
    favoritePalettes,
    favoriteColormaps,
  });
  colorRef.current = {
    activePaletteId,
    lastRealPaletteId,
    activeCmapId,
    lastRealCmapId,
    customColors,
    customAlpha,
    customPalettes,
    customColormaps,
    favoritePalettes,
    favoriteColormaps,
  };

  // Atlas UI & floating preview state
  const [atlasTab, setAtlasTab] = useState<"flowcharts" | "charts">("flowcharts");
  const [flowCat, setFlowCat] = useState<string>("全部");
  const [chartFam, setChartFam] = useState<string>("全部");
  const [atlasPanelMode, setAtlasPanelMode] = useState<AtlasPanelMode>(null);
  const [drawerGridHeight, setDrawerGridHeight] = useState<number>(118);
  const [floatingPreviews, setFloatingPreviews] = useState<AtlasFloatingPreview[]>([]);
  const fpZRef = useRef(80);

  // Workbench multi-figure state & IndexedDB draft hydration/persistence
  const [wbDrafts, setWbDrafts] = useState<WorkbenchItemState[]>([]);
  const [wbWorkCache, setWbWorkCache] = useState<Record<string, WorkbenchItemState>>({});
  const wbWorkCacheRef = useRef(wbWorkCache);
  wbWorkCacheRef.current = wbWorkCache;
  const [wbDraftsReady, setWbDraftsReady] = useState(false);
  const persistedDrafts = useRef<WorkbenchItemState[]>([]);
  const draftStorageWarning = useRef(false);
  const draftToast = studio.showToast;

  useEffect(() => {
    let current = true;
    void H.hydrateWorkbenchDrafts()
      .then((items) => {
        if (!current) return;
        persistedDrafts.current = items;
        setWbDrafts((prev) => H.mergeHydratedDraftItems(prev, items));
        setWbWorkCache((prev) => H.mergeHydratedWorkCache(prev, items));
      })
      .catch(() => {})
      .finally(() => {
        if (current) setWbDraftsReady(true);
      });
    return () => {
      current = false;
    };
  }, []);

  useEffect(() => {
    if (!wbDraftsReady) return;
    const previous = persistedDrafts.current;
    const next = H.collectPersistableWorkbenchItems(wbDrafts, wbWorkCache);
    persistedDrafts.current = next;
    void H.persistWorkbenchDraftChanges(previous, next).catch(() => {
      if (!draftStorageWarning.current) {
        draftStorageWarning.current = true;
        draftToast("浏览器无法暂存图纸，建议先导出工程文件");
      }
    });
  }, [wbDraftsReady, wbDrafts, wbWorkCache, draftToast]);

  const [workFiguresCache, setWorkFiguresCache] = useState<Record<string, FigureItem[]>>(H.readCachedWorkFigures);
  const [activeWbKey, setActiveWbKeyState] = useState<string>(H.readPersistedActiveWbKey);
  const activeWbKeyRef = useRef(activeWbKey);
  activeWbKeyRef.current = activeWbKey;
  const setActiveWbKey = useCallback((key: string) => {
    activeWbKeyRef.current = key;
    setActiveWbKeyState(key);
    H.writePersistedActiveWbKey(key);
  }, []);

  const loadingWbKeysRef = useRef<Set<string>>(new Set());
  const loadSeqRef = useRef<Record<string, number>>({});
  const [wbLoading, setWbLoading] = useState(false);
  const [wbSaving, setWbSaving] = useState(false);

  const undoMapRef = useRef<Record<string, WorkbenchItemState[]>>({});
  const redoMapRef = useRef<Record<string, WorkbenchItemState[]>>({});
  const [histTick, setHistTick] = useState(0);

  // Multi-window figure history modals & shared parallel regeneration state
  const [candidatesModals, setCandidatesModals] = useState<CandidatesModalTarget[]>([]);
  const candidatesModal = candidatesModals.length > 0 ? candidatesModals[candidatesModals.length - 1] : null;
  const openCandidatesModal = useCallback((target: CandidatesModalTarget) => {
    const nonce = Date.now() + Math.random();
    setCandidatesModals((prev) => H.upsertCandidatesModal(prev, target, nonce));
  }, []);

  const [regeneratingFigs, setRegeneratingFigs] = useState<Record<string, RegenJobState>>({});
  const regeneratingRef = useRef<Record<string, RegenJobState>>({});
  const [historyRefreshTick, setHistoryRefreshTick] = useState(0);
  const [historyRefreshMap, setHistoryRefreshMap] = useState<Record<string, number>>({});
  const bumpFigureHistory = useCallback((workId: string, figId: string) => {
    const rk = `${workId}:${figId}`;
    setHistoryRefreshTick((t) => t + 1);
    setHistoryRefreshMap((prev) => ({ ...prev, [rk]: (prev[rk] || 0) + 1 }));
  }, []);

  // Lazy catalog bootstrap when Atlas or Figure Workbench opens
  const needsFigureCatalog =
    studio.view === "atlas" ||
    studio.view === "figure-workbench" ||
    Boolean(studio.detachedPanels.atlas || studio.detachedPanels["figure-workbench"]);
  const loadCatalog = useCallback(() => {
    if (loaded || catalogRequest.current) return;
    catalogRequest.current = true;
    setCatalogError("");
    void fetchFiguresCatalog(true)
      .then((res) => {
        if (res.palettes?.length) setPalettes(res.palettes);
        if (res.colormaps?.length) setColormaps(res.colormaps);
        if (res.icons?.length) setIcons(res.icons);
        if (res.icon_categories?.length) setIconCategories(res.icon_categories);
        if (res.flowcharts?.length) setFlowcharts(res.flowcharts);
        if (res.charts?.length) setCharts(res.charts);
        const hydrated = H.resolveCatalogPrefsHydration(res);
        if (hydrated) {
          if (hydrated.customPalettes) setCustomPalettes(hydrated.customPalettes);
          if (hydrated.customColormaps) setCustomColormaps(hydrated.customColormaps);
          if (hydrated.favoritePalettes) setFavoritePalettes(hydrated.favoritePalettes);
          if (hydrated.favoriteColormaps) setFavoriteColormaps(hydrated.favoriteColormaps);
          if (hydrated.paletteRenames) setPaletteRenames(hydrated.paletteRenames);
          if (hydrated.colormapRenames) setColormapRenames(hydrated.colormapRenames);
          setActivePaletteId(hydrated.activePaletteId);
          setLastRealPaletteId(hydrated.activePaletteId);
          if (hydrated.activeAlphaPct !== undefined) setCustomAlpha(hydrated.activeAlphaPct);
          if (hydrated.customColors) setCustomColors(hydrated.customColors);
          setActiveCmapId(hydrated.activeCmapId);
          setLastRealCmapId(hydrated.activeCmapId);
          if (hydrated.customCmapStops) setCustomCmapStops(hydrated.customCmapStops);
          if (hydrated.customCmapKind) setCustomCmapKind(hydrated.customCmapKind);
        }
        setLoaded(true);
      })
      .catch((error: unknown) => {
        setCatalogError(error instanceof Error ? error.message : "暂时无法读取目录");
      })
      .finally(() => {
        catalogRequest.current = false;
      });
  }, [loaded]);

  useEffect(() => {
    if (needsFigureCatalog) loadCatalog();
  }, [needsFigureCatalog, loadCatalog]);

  // Keep the local selection current. Flush the coalesced PUT even on a fast reload.
  const saveTimerRef = useRef<number | null>(null);
  const pendingPrefsRef = useRef<Partial<FigureColorPrefs>>({});
  const studioPalTimerRef = useRef<number | null>(null);

  const flushPrefs = useCallback((leaving = false) => {
    if (saveTimerRef.current) window.clearTimeout(saveTimerRef.current);
    saveTimerRef.current = null;
    const batch = pendingPrefsRef.current;
    if (!Object.keys(batch).length) return;
    pendingPrefsRef.current = {};
    void saveFigureColorPrefs(batch, leaving).catch(() => {
      if (!leaving) studioRef.current.showToast("配色偏好未能同步到服务，请检查连接后重试");
    });
  }, []);

  useEffect(() => {
    const onHide = () => flushPrefs(true);
    window.addEventListener("pagehide", onHide);
    return () => {
      window.removeEventListener("pagehide", onHide);
      onHide();
      if (studioPalTimerRef.current) window.clearTimeout(studioPalTimerRef.current);
    };
  }, [flushPrefs]);

  const syncStudioAtlasPalette = useCallback((palId: string) => {
    if (studioPalTimerRef.current) window.clearTimeout(studioPalTimerRef.current);
    studioPalTimerRef.current = window.setTimeout(() => {
      studioPalTimerRef.current = null;
      studioRef.current.setAtlasPalette(palId);
    }, 240);
  }, []);

  const persistPrefs = useCallback((next: Partial<FigureColorPrefs>) => {
    H.mergeAndWriteLocalPrefs(next);
    pendingPrefsRef.current = { ...pendingPrefsRef.current, ...next };
    if (saveTimerRef.current) window.clearTimeout(saveTimerRef.current);
    saveTimerRef.current = window.setTimeout(flushPrefs, 320);
  }, [flushPrefs]);

  const allPalettes = useMemo(() => [...customPalettes, ...palettes], [customPalettes, palettes]);
  const allColormaps = useMemo(() => [...customColormaps, ...colormaps], [customColormaps, colormaps]);
  const iconMap = useMemo(() => new Map(icons.map((ic) => [ic.id, ic] as const)), [icons]);

  const findPalette = useCallback((id: string) => H.resolvePaletteById(allPalettes, id), [allPalettes]);
  const findColormap = useCallback(
    (id: string) => H.resolveColormapById(allColormaps, id, customCmapKind, customCmapStops),
    [allColormaps, customCmapKind, customCmapStops],
  );
  const getPaletteName = useCallback(
    (p: ScientificPalette | string) => paletteRenames[typeof p === "string" ? p : p.id] || (typeof p === "string" ? findPalette(p).name : p.name),
    [paletteRenames, findPalette],
  );
  const getColormapName = useCallback(
    (c: ScientificColormap | string) => colormapRenames[typeof c === "string" ? c : c.id] || (typeof c === "string" ? findColormap(c).name : c.name),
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

  // Color actions (reading latest ids from colorRef so callbacks remain reference-stable across rapid clicks)
  const selectPalette = useCallback(
    (id: string) => {
      const pal = findPalette(id);
      const curId = colorRef.current.activePaletteId;
      if (curId && curId !== pal.id && curId !== "__custom_draft__") {
        H.pushBoundedStringHistory(palHistRef.current, curId);
        setPalHistTick((t) => t + 1);
      }
      setActivePaletteId(pal.id);
      setLastRealPaletteId(pal.id);
      setCustomColors([...pal.colors]);
      setCustomAlpha(0);
      syncStudioAtlasPalette(pal.id);
      persistPrefs({ active_palette_id: pal.id, active_alpha_pct: 0, active_custom_colors: [] });
    },
    [findPalette, persistPrefs, syncStudioAtlasPalette],
  );

  const selectColormap = useCallback(
    (id: string) => {
      const cm = findColormap(id);
      const curId = colorRef.current.activeCmapId;
      if (curId && curId !== cm.id && curId !== "__custom_draft__") {
        H.pushBoundedStringHistory(cmapHistRef.current, curId);
        setCmapHistTick((t) => t + 1);
      }
      setActiveCmapId(cm.id);
      setLastRealCmapId(cm.id);
      setCustomCmapStops(H.normalizeEditableCmapStops(cm.stops));
      setCustomCmapKind(cm.kind || "sequential");
      persistPrefs({ active_cmap_id: cm.id, active_custom_cmap_stops: [] });
    },
    [findColormap, persistPrefs],
  );

  const setSlotColor = useCallback(
    (idx: number, hex: string) => {
      setCustomColors((prev) => {
        const next = [...prev];
        while (next.length <= idx) next.push("#1D4E89");
        next[idx] = normalizeHex(hex);
        persistPrefs({ active_custom_colors: next });
        return next;
      });
    },
    [persistPrefs],
  );

  const setCmapStopColor = useCallback(
    (idx: number, hex: string) => {
      setCustomCmapStops((prev) => {
        const next =
          prev.length >= 2 ? [...prev] : H.normalizeEditableCmapStops(findColormap(colorRef.current.activeCmapId).stops);
        while (next.length <= idx) next.push("#1D4E89");
        next[idx] = normalizeHex(hex);
        persistPrefs({ active_custom_cmap_stops: next });
        return next;
      });
    },
    [findColormap, persistPrefs],
  );

  const setCustomColorsLive = useCallback(
    (colors: string[], alphaPct?: number) => {
      const patch: Partial<FigureColorPrefs> = {};
      if (colors.length >= 2) {
        const norm = colors.map((c) => normalizeHex(c));
        setCustomColors(norm);
        patch.active_custom_colors = norm;
      }
      if (alphaPct !== undefined) {
        const a = H.clampAlphaPct(alphaPct);
        setCustomAlpha(a);
        patch.active_alpha_pct = a;
      }
      if (Object.keys(patch).length > 0) persistPrefs(patch);
    },
    [persistPrefs],
  );

  const setCustomAlphaLive = useCallback(
    (alphaPct: number) => {
      const a = H.clampAlphaPct(alphaPct);
      setCustomAlpha(a);
      persistPrefs({ active_alpha_pct: a });
    },
    [persistPrefs],
  );

  const resetCustomPalette = useCallback(() => {
    const orig = findPalette(colorRef.current.lastRealPaletteId || "qinglan");
    setActivePaletteId(orig.id);
    setCustomColors([...orig.colors]);
    setCustomAlpha(0);
    persistPrefs({ active_palette_id: orig.id, active_alpha_pct: 0, active_custom_colors: [] });
    studioRef.current.showToast(`已重置为原色板：${getPaletteName(orig)}`);
  }, [findPalette, getPaletteName, persistPrefs]);

  const saveCustomPalette = useCallback(
    (rawName: string, colors: string[], alphaPct: number) => {
      const { customPalettes: curCustom, favoritePalettes: curFavs, activeCmapId: curCmapId } = colorRef.current;
      const entry = H.buildCustomPaletteEntry({
        rawName,
        colors,
        alphaPct,
        existingCount: curCustom.length,
        baseCmap: findColormap(curCmapId),
      });
      if (!entry) {
        studioRef.current.showToast("至少需要 2 个有效颜色");
        return;
      }
      const nextCustom = [entry, ...curCustom];
      const nextFavs = curFavs.includes(entry.id) ? curFavs : [entry.id, ...curFavs];
      setCustomPalettes(nextCustom);
      setFavoritePalettes(nextFavs);
      setActivePaletteId(entry.id);
      setLastRealPaletteId(entry.id);
      setCustomColors(entry.colors);
      setCustomAlpha(0);
      syncStudioAtlasPalette(entry.id);
      persistPrefs({ active_palette_id: entry.id, active_alpha_pct: 0, active_custom_colors: [], custom_palettes: nextCustom, favorite_palettes: nextFavs });
      studioRef.current.showToast(`已保存并收藏自定义色板：${entry.name}`);
    },
    [findColormap, persistPrefs, syncStudioAtlasPalette],
  );

  const setCustomCmapLive = useCallback(
    (stops: string[], kind: "sequential" | "diverging") => {
      if (stops.length >= 2) {
        const norm = stops.map((s) => normalizeHex(s));
        setCustomCmapStops(norm);
        setCustomCmapKind(kind);
        setActiveCmapId("__custom_draft__");
        persistPrefs({ active_custom_cmap_stops: norm });
      }
    },
    [persistPrefs],
  );

  const resetCustomColormap = useCallback(() => {
    const orig = findColormap(colorRef.current.lastRealCmapId || "parula");
    setActiveCmapId(orig.id);
    setCustomCmapStops(H.normalizeEditableCmapStops(orig.stops));
    setCustomCmapKind(orig.kind || "sequential");
    persistPrefs({ active_cmap_id: orig.id, active_custom_cmap_stops: [] });
    studioRef.current.showToast(`已重置为原渐变：${getColormapName(orig)}`);
  }, [findColormap, getColormapName, persistPrefs]);

  const saveCustomColormap = useCallback(
    (rawName: string, kind: "sequential" | "diverging", stops: string[]) => {
      const { customColormaps: curCustom, favoriteColormaps: curFavs } = colorRef.current;
      const entry = H.buildCustomColormapEntry({ rawName, kind, stops, existingCount: curCustom.length });
      if (!entry) {
        studioRef.current.showToast("至少需要 2 个渐变色标");
        return;
      }
      const nextCustom = [entry, ...curCustom];
      const nextFavs = curFavs.includes(entry.id) ? curFavs : [entry.id, ...curFavs];
      setCustomColormaps(nextCustom);
      setFavoriteColormaps(nextFavs);
      setActiveCmapId(entry.id);
      setLastRealCmapId(entry.id);
      setCustomCmapStops(entry.stops);
      setCustomCmapKind(entry.kind);
      persistPrefs({ active_cmap_id: entry.id, active_custom_cmap_stops: [], custom_colormaps: nextCustom, favorite_colormaps: nextFavs });
      studioRef.current.showToast(`已保存并收藏自定义渐变：${entry.name}`);
    },
    [persistPrefs],
  );

  const randomPalette = useCallback(() => {
    const pool = allPalettes.filter((p) => p.id !== colorRef.current.activePaletteId);
    if (pool.length) selectPalette(pool[Math.floor(Math.random() * pool.length)].id);
  }, [allPalettes, selectPalette]);

  const previousPalette = useCallback(() => {
    const prevId = palHistRef.current.pop();
    setPalHistTick((t) => t + 1);
    if (!prevId) {
      studioRef.current.showToast("已经是最初选择的色板");
      return;
    }
    const pal = findPalette(prevId);
    setActivePaletteId(pal.id);
    setLastRealPaletteId(pal.id);
    setCustomColors([...pal.colors]);
    setCustomAlpha(0);
    syncStudioAtlasPalette(pal.id);
    persistPrefs({ active_palette_id: pal.id, active_alpha_pct: 0, active_custom_colors: [] });
  }, [findPalette, persistPrefs, syncStudioAtlasPalette]);

  const randomColormap = useCallback(() => {
    const pool = allColormaps.filter((c) => c.id !== colorRef.current.activeCmapId);
    if (pool.length) selectColormap(pool[Math.floor(Math.random() * pool.length)].id);
  }, [allColormaps, selectColormap]);

  const previousColormap = useCallback(() => {
    const prevId = cmapHistRef.current.pop();
    setCmapHistTick((t) => t + 1);
    if (!prevId) {
      studioRef.current.showToast("已经是最初选择的渐变");
      return;
    }
    const cm = findColormap(prevId);
    setActiveCmapId(cm.id);
    setLastRealCmapId(cm.id);
    setCustomCmapStops(H.normalizeEditableCmapStops(cm.stops));
    setCustomCmapKind(cm.kind || "sequential");
    persistPrefs({ active_cmap_id: cm.id, active_custom_cmap_stops: [] });
  }, [findColormap, persistPrefs]);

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
    setFloatingPreviews((prev) => {
      fpZRef.current += 1;
      const vw = typeof window !== "undefined" ? window.innerWidth : 1440;
      const vh = typeof window !== "undefined" ? window.innerHeight : 900;
      return H.upsertFloatingPreview(prev, kind, targetId, title, fpZRef.current, vw, vh);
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
    setFloatingPreviews((prev) => H.reorderFloatingPreviews(prev, fromId, toId));
  }, []);

  // Persist real workspace figure metadata so page refresh & workspace switch never flash "1"
  const activeWorkIdKey = studio.activeWork?.id || "";
  const activeWorkIsDemo = Boolean(studio.activeWork?.isDemo);
  const activeWorkFigures = studio.activeWork?.figures;
  useEffect(() => {
    if (!activeWorkIdKey || activeWorkIsDemo || !activeWorkFigures?.length) return;
    setWorkFiguresCache((prev) => {
      if (H.areWorkFiguresSnapshotsEqual(prev[activeWorkIdKey], activeWorkFigures)) return prev;
      const next = { ...prev, [activeWorkIdKey]: activeWorkFigures };
      H.writeCachedWorkFigures(next);
      return next;
    });
  }, [activeWorkIdKey, activeWorkIsDemo, activeWorkFigures]);

  // Figure Workbench multi-figure workspace items: active workspace paper figures + local drafts
  const effectiveWorkId = useMemo(
    () => (studio.activeWorkId && !studio.activeWorkId.startsWith("work-") ? studio.activeWorkId : activeWorkIdKey),
    [studio.activeWorkId, activeWorkIdKey],
  );

  const effectiveWorkFigures = useMemo<FigureItem[]>(() => {
    if (activeWorkIdKey === effectiveWorkId && activeWorkFigures && activeWorkFigures.length > 0) return activeWorkFigures;
    if (effectiveWorkId && workFiguresCache[effectiveWorkId]?.length) return workFiguresCache[effectiveWorkId];
    return activeWorkIdKey === effectiveWorkId && activeWorkFigures ? activeWorkFigures : [];
  }, [activeWorkIdKey, activeWorkFigures, effectiveWorkId, workFiguresCache]);

  const wbItems = useMemo<WorkbenchItemState[]>(() => {
    const fromWork = effectiveWorkFigures.map((fig) => {
      const key = H.makeWorkItemKey(effectiveWorkId, fig.id);
      return (
        wbWorkCache[key] ||
        H.buildWorkbenchItemFromWorkFigure({
          workId: effectiveWorkId,
          fig,
          flowcharts,
          fallbackPaletteId: activePaletteId,
          fallbackCmapId: activeCmapId,
        })
      );
    });
    const drafts = wbDrafts.filter((item) => !item.sourceWorkId || item.sourceWorkId === effectiveWorkId);
    const draftFigureIds = new Set(drafts.map((item) => item.sourceFigId).filter(Boolean));
    return [...fromWork.filter((item) => !draftFigureIds.has(item.sourceFigId)), ...drafts];
  }, [effectiveWorkId, effectiveWorkFigures, wbWorkCache, wbDrafts, flowcharts, activePaletteId, activeCmapId]);

  const activeWbItem = useMemo(
    () => wbItems.find((it) => it.key === activeWbKey) || wbItems[0] || null,
    [wbItems, activeWbKey],
  );
  const activeWbItemRef = useRef(activeWbItem);
  activeWbItemRef.current = activeWbItem;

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
    (k: string): WorkbenchItemState | null =>
      wbItemsRef.current.find((it) => it.key === k) || allDraftsRef.current.find((it) => it.key === k) || null,
    [],
  );
  const lastUndoCoalesceRef = useRef<UndoCoalesceState>({ ...H.EMPTY_UNDO_COALESCE });

  const pushUndoSnapshot = useCallback((k: string, snap: WorkbenchItemState, forceSeparate = true, kind?: string) => {
    const now = Date.now();
    if (H.shouldCoalesceUndo(lastUndoCoalesceRef.current, { key: k, ts: now, kind, forceSeparate })) {
      lastUndoCoalesceRef.current.ts = now;
      return;
    }
    const storedKind = forceSeparate || !kind || kind.startsWith("discrete:") ? "explicit" : kind;
    lastUndoCoalesceRef.current = { key: k, ts: now, kind: storedKind };
    H.pushBoundedUndoStack(undoMapRef.current, redoMapRef.current, k, snap);
    setHistTick((t) => t + 1);
  }, []);

  const pushWorkbenchUndo = useCallback(() => {
    const k = activeWbKeyRef.current || activeWbItemRef.current?.key;
    if (!k) return;
    const snap = findWbByKey(k);
    if (snap) pushUndoSnapshot(k, snap, true);
  }, [findWbByKey, pushUndoSnapshot]);

  const updateActiveWbItem = useCallback(
    (updater: (prev: WorkbenchItemState) => WorkbenchItemState, recordUndo = false, targetKey?: string, undoGroup?: string) => {
      const k = targetKey || activeWbItemRef.current?.key;
      if (!k) return;
      const current = findWbByKey(k);
      if (!current) return;
      if (recordUndo) {
        pushUndoSnapshot(k, current, false, undoGroup);
      } else {
        lastUndoCoalesceRef.current = { ...H.EMPTY_UNDO_COALESCE };
      }
      const applyFn = (base: WorkbenchItemState): WorkbenchItemState => ({
        ...updater(H.cloneWorkbenchItem(base)),
        dirty: true,
      });
      if (H.isWorkItemKey(k)) {
        setWbWorkCache((prev) => ({ ...prev, [k]: applyFn(prev[k] || current) }));
      } else {
        setWbDrafts((prev) => prev.map((d) => (d.key === k ? applyFn(d) : d)));
      }
    },
    [findWbByKey, pushUndoSnapshot],
  );

  const undoWorkbench = useCallback(() => {
    const k = activeWbKeyRef.current || activeWbItemRef.current?.key;
    if (!k) return;
    const cur = findWbByKey(k);
    if (!cur) return;
    const restored = H.popUndoSnapshot(undoMapRef.current, redoMapRef.current, k, cur);
    if (!restored) return;
    lastUndoCoalesceRef.current = { ...H.EMPTY_UNDO_COALESCE };
    if (H.isWorkItemKey(k)) setWbWorkCache((p) => ({ ...p, [k]: restored }));
    else setWbDrafts((p) => p.map((d) => (d.key === k ? restored : d)));
    setHistTick((t) => t + 1);
  }, [findWbByKey]);

  const redoWorkbench = useCallback(() => {
    const k = activeWbKeyRef.current || activeWbItemRef.current?.key;
    if (!k) return;
    const cur = findWbByKey(k);
    if (!cur) return;
    const restored = H.popRedoSnapshot(undoMapRef.current, redoMapRef.current, k, cur);
    if (!restored) return;
    lastUndoCoalesceRef.current = { ...H.EMPTY_UNDO_COALESCE };
    if (H.isWorkItemKey(k)) setWbWorkCache((p) => ({ ...p, [k]: restored }));
    else setWbDrafts((p) => p.map((d) => (d.key === k ? restored : d)));
    setHistTick((t) => t + 1);
  }, [findWbByKey]);

  const openWorkFigureInWorkbench = useCallback(
    async (workId: string, fig: FigureItem, forceReload = false, artistId?: string) => {
      const st = studioRef.current;
      if (st.activeWork.id !== workId) st.selectWork(workId);
      const workKey = H.makeWorkItemKey(workId, fig.id);
      const local =
        !forceReload && !artistId
          ? allDraftsRef.current.find((item) => item.sourceWorkId === workId && item.sourceFigId === fig.id)
          : undefined;
      const key = local?.key || workKey;
      setActiveWbKey(key);
      st.setView("figure-workbench", workId);
      const cached = wbWorkCacheRef.current[key];
      const cacheStale = H.isWorkbenchCacheStale(cached, fig.previewUrl);
      if (local || (!artistId && (cached?.dirty || (!forceReload && cached && !cacheStale)))) return;
      const targetWork = st.works.find((w) => w.id === workId) || st.activeWork;
      if (targetWork?.isDemo) {
        const tpl = flowcharts.find((t) => t.id === fig.tplId) || flowcharts[0];
        if (forceReload || artistId) {
          delete undoMapRef.current[key];
          delete redoMapRef.current[key];
          setHistTick((t) => t + 1);
        }
        setWbWorkCache((prev) => ({
          ...prev,
          [key]: {
            key,
            sourceWorkId: workId,
            sourceFigId: fig.id,
            title: fig.title,
            caption: fig.caption,
            mode: "scene",
            paletteId: fig.palette || colorRef.current.activePaletteId,
            cmapId: fig.cmapId || colorRef.current.activeCmapId,
            scene: tpl?.scene ? H.deepClone(tpl.scene) : H.defaultBlankScene(),
            previewUrl: fig.previewUrl,
            sourcePreviewUrl: fig.previewUrl,
            annotations: [],
          },
        }));
        return;
      }
      if (!forceReload && !artistId && loadingWbKeysRef.current.has(key)) return;
      const seq = (loadSeqRef.current[key] || 0) + 1;
      loadSeqRef.current[key] = seq;
      loadingWbKeysRef.current.add(key);
      setWbLoading(true);
      try {
        const payload = await loadWorkspaceFigureWorkbench(workId, fig.id, artistId);
        if (loadSeqRef.current[key] !== seq) return;
        if (forceReload || artistId) {
          delete undoMapRef.current[key];
          delete redoMapRef.current[key];
          setHistTick((t) => t + 1);
        }
        setWbWorkCache((prev) => ({
          ...prev,
          [key]: H.buildWorkbenchItemFromPayload({
            key,
            workId,
            figId: fig.id,
            payload,
            fig,
            isHistoricalVersion: Boolean(artistId),
            fallbackPaletteId: colorRef.current.activePaletteId,
            fallbackCmapId: colorRef.current.activeCmapId,
          }),
        }));
      } catch (err) {
        if (loadSeqRef.current[key] === seq) {
          studioRef.current.showToast(`载入工作台失败：${err instanceof Error ? err.message : String(err)}`);
        }
      } finally {
        if (loadSeqRef.current[key] === seq) {
          loadingWbKeysRef.current.delete(key);
        }
        setWbLoading(loadingWbKeysRef.current.size > 0);
      }
    },
    [flowcharts, setActiveWbKey],
  );

  const invalidateWorkbenchFigure = useCallback((workId: string, figId: string) => {
    const key = H.makeWorkItemKey(workId, figId);
    setWbWorkCache((prev) => {
      if (!(key in prev) || prev[key]?.dirty) return prev;
      const next = { ...prev };
      delete next[key];
      return next;
    });
  }, []);

  const finalizeRegenSuccess = useCallback(
    async (
      workId: string,
      figId: string,
      label: string,
      res: FigureCandidatesResponse & { ok: boolean },
    ) => {
      setWbWorkCache((prev) => {
        const k = H.makeWorkItemKey(workId, figId);
        if (prev[k]?.dirty || !(k in prev)) return prev;
        const next = { ...prev };
        delete next[k];
        return next;
      });
      await studioRef.current.refreshBackendWorkspace(workId);
      const sel = (res.candidates || []).find((c) => c.artist_id === res.selected_candidate);
      if (sel?.preview_url) {
        studioRef.current.applyViewerPatches([{ projectId: workId, figId, previewUrl: sel.preview_url }]);
      }
      bumpFigureHistory(workId, figId);
      const total = (res.candidates || []).length;
      const syncNote = (res as unknown as { paper_sync_note?: string; paper_synced?: boolean }).paper_sync_note || "";
      studioRef.current.showToast(
        `已生成「${label}」新版本（共 ${total} 个历史版本，已自动切换并保留先前版本）${syncNote ? "；" + syncNote : ""}`,
      );
    },
    [bumpFigureHistory],
  );

  // Keep recovery effect keyed only to active workspace id (never full Studio context).
  const finalizeRegenSuccessRef = useRef(finalizeRegenSuccess);
  finalizeRegenSuccessRef.current = finalizeRegenSuccess;

  useEffect(() => {
    const active = studioRef.current.activeWork;
    if (!active || active.isDemo || !active.id) return;
    const workId = active.id;
    const figures = active.figures;
    let alive = true;
    const abortController = new AbortController();
    fetchActiveRegenerations(workId)
      .then((jobs) => {
        if (!alive || !jobs.length) return;
        for (const job of jobs) {
          const rk = `${workId}:${job.fig_id}`;
          if (regeneratingRef.current[rk]) continue;
          const current = studioRef.current.activeWork;
          const entry = H.buildRegenJobEntry(workId, job, current?.id === workId ? current.figures : figures);
          regeneratingRef.current = { ...regeneratingRef.current, [rk]: entry };
          setRegeneratingFigs({ ...regeneratingRef.current });
          void pollFigureRegenerationJob(
            workId,
            job.fig_id,
            job.job_id,
            (elapsedSec) => {
              const updated = H.patchRegenJobElapsed(regeneratingRef.current, rk, elapsedSec);
              if (!updated) return;
              regeneratingRef.current = updated;
              setRegeneratingFigs(updated);
            },
            { signal: abortController.signal },
          )
            .then((res) => finalizeRegenSuccessRef.current(workId, job.fig_id, entry.title, res))
            .catch((err) => {
              if (abortController.signal.aborted || (err instanceof Error && err.name === "AbortError")) return;
              studioRef.current.showToast(`「${entry.title}」重新生成失败：${err instanceof Error ? err.message : String(err)}`);
              void studioRef.current.refreshBackendWorkspace(workId).catch(() => {});
            })
            .finally(() => {
              const next = H.removeRegenJob(regeneratingRef.current, rk);
              regeneratingRef.current = next;
              setRegeneratingFigs(next);
            });
        }
      })
      .catch(() => {});
    return () => {
      alive = false;
      abortController.abort();
    };
  }, [activeWorkIdKey, activeWorkIsDemo]);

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
      const st = studioRef.current;
      const rk = `${workId}:${figId}`;
      if (regeneratingRef.current[rk]) {
        st.showToast("该图正在重新生成中，可先操作其他图件或切换其他图的历史版本");
        return null;
      }
      const workObj = st.works.find((w) => w.id === workId) || st.activeWork;
      const figObj = workObj?.figures.find((f) => f.id === figId);
      const label = opts?.title || figObj?.title || figId;
      const baseTag = opts?.baseArtistId || "__active__";
      const baseLbl = (opts?.baseLabel || "").trim();
      const userInstr = (opts?.instruction || "").trim();
      const emitUser = opts?.emitUserBubble !== false;
      const recordUser = opts?.recordUserChat !== false;

      if (emitUser) {
        st.appendWorkChatMessages(workId, [
          H.buildRegenUserBubbleMessage({
            figId,
            label,
            baseLabel: baseLbl,
            userInstr,
            tplId: opts?.tplId,
            paletteId: opts?.paletteId,
            baseArtistId: opts?.baseArtistId,
            figObj,
            atlasPalette: st.atlasPalette,
            regions: opts?.regions,
          }),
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
      st.showToast(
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
            regions: opts?.regions?.length ? H.serializeRegionsForApi(opts.regions) : undefined,
            base_artist_id: opts?.baseArtistId || undefined,
            base_label: baseLbl || undefined,
            record_user_chat: recordUser,
            record_assistant_chat: true,
            chat_stacks: opts?.chatStacks,
            palette_id: opts?.paletteId || figObj?.palette || st.atlasPalette || colorRef.current.activePaletteId,
            custom_colors: undefined,
            alpha_pct: undefined,
            cmap_id: undefined,
            custom_cmap_stops: undefined,
            reference_template_id: opts?.tplId ? opts.tplId : "",
          },
          (elapsedSec) => {
            const updated = H.patchRegenJobElapsed(regeneratingRef.current, rk, elapsedSec);
            if (!updated) return;
            regeneratingRef.current = updated;
            setRegeneratingFigs(updated);
          },
          (jobId) => {
            const updated = H.patchRegenJobId(regeneratingRef.current, rk, jobId);
            if (!updated) return;
            regeneratingRef.current = updated;
            setRegeneratingFigs(updated);
          },
        );
        await finalizeRegenSuccess(workId, figId, label, res);
        return res;
      } catch (err) {
        studioRef.current.showToast(`「${label}」重新生成失败：${err instanceof Error ? err.message : String(err)}`);
        void studioRef.current.refreshBackendWorkspace(workId).catch(() => {});
        throw err;
      } finally {
        const next = H.removeRegenJob(regeneratingRef.current, rk);
        regeneratingRef.current = next;
        setRegeneratingFigs(next);
      }
    },
    [finalizeRegenSuccess],
  );

  const [composerRegenFailures, setComposerRegenFailures] = useState<Record<string, ComposerRegenFailure>>({});
  const composerRegenFailuresRef = useRef(composerRegenFailures);
  composerRegenFailuresRef.current = composerRegenFailures;

  const dismissComposerRegen = useCallback((key: string) => {
    setComposerRegenFailures((prev) => {
      if (!(key in prev)) return prev;
      const next = { ...prev };
      delete next[key];
      return next;
    });
  }, []);

  const submitComposerRegen = useCallback(
    async (key: string, request: ComposerRegenFailure) => {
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
    },
    [regenerateWorkFigure, dismissComposerRegen],
  );

  const retryComposerRegen = useCallback(
    (key: string) => {
      const request = composerRegenFailuresRef.current[key];
      if (!request || request.pending || request.workId !== studioRef.current.activeWork.id) return;
      setComposerRegenFailures((prev) => ({ ...prev, [key]: { ...request, pending: true } }));
      void submitComposerRegen(key, request);
    },
    [submitComposerRegen],
  );

  const regenerateFromComposer = useCallback(
    async (params: { workId: string; text: string; slots: ComposerSlot[]; regions: ComposerRegion[] }): Promise<boolean> => {
      const { workId, text, slots, regions } = params;
      const st = studioRef.current;
      const workObj = st.works.find((w) => w.id === workId) || st.activeWork;
      if (!workObj || workObj.isDemo) return false;

      const targets = H.collectComposerRegenTargets(slots, regions, workObj.figures);
      if (targets.length === 0) return false;

      const { cleanText, displayText, displaySlots, apiStacks } = H.buildComposerRegenPresentation(text, slots, regions, targets);
      studioRef.current.appendWorkChatMessages(workId, [
        {
          type: "user",
          text: displayText,
          regions: regions.length ? regions : undefined,
          slots: displaySlots.length ? displaySlots : undefined,
        },
      ]);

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
          workId,
          figId: target.figId,
          title: target.title,
          error: "",
          pending: true,
          options,
        });
      });
      return true;
    },
    [submitComposerRegen],
  );

  // Auto-hydrate persisted work figure IMMEDIATELY on page refresh (at t=0 without waiting for workspace list)
  useEffect(() => {
    if (!wbDraftsReady || (studio.view !== "figure-workbench" && !studio.detachedPanels["figure-workbench"])) return;
    if (!H.isWorkItemKey(activeWbKey) || wbWorkCache[activeWbKey] || loadingWbKeysRef.current.has(activeWbKey)) return;
    const parsed = H.parseWorkItemKey(activeWbKey);
    if (!parsed || parsed.workId.startsWith("work-")) return;
    const { workId: wid, figId: fid } = parsed;
    const work = studioRef.current.works.find((w) => w.id === wid);
    if (work?.isDemo) return;
    const fig = work?.figures.find((f) => f.id === fid) || workFiguresCache[wid]?.find((f) => f.id === fid);
    loadingWbKeysRef.current.add(activeWbKey);
    setWbLoading(true);
    loadWorkspaceFigureWorkbench(wid, fid)
      .then((payload) => {
        setWbWorkCache((prev) => ({
          ...prev,
          [activeWbKey]: H.buildWorkbenchItemFromPayload({
            key: activeWbKey,
            workId: wid,
            figId: fid,
            payload,
            fig,
            fallbackPaletteId: colorRef.current.activePaletteId,
            fallbackCmapId: colorRef.current.activeCmapId,
          }),
        }));
      })
      .catch(() => {})
      .finally(() => {
        loadingWbKeysRef.current.delete(activeWbKey);
        setWbLoading(loadingWbKeysRef.current.size > 0);
      });
  }, [activeWbKey, wbWorkCache, effectiveWorkId, studio.view, studio.detachedPanels, wbDraftsReady, workFiguresCache]);

  const switchWorkbenchItem = useCallback(
    (key: string) => {
      setActiveWbKey(key);
      if (H.isWorkItemKey(key) && !wbWorkCacheRef.current[key]) {
        const parsed = H.parseWorkItemKey(key);
        if (!parsed) return;
        const fig = effectiveWorkFigures.find((f) => f.id === parsed.figId);
        if (fig) void openWorkFigureInWorkbench(parsed.workId, fig);
      }
    },
    [effectiveWorkFigures, openWorkFigureInWorkbench, setActiveWbKey],
  );

  const openFlowchartInWorkbench = useCallback(
    (tpl: FlowchartTemplateItem) => {
      const key = `draft:fc:${tpl.id}:${crypto.randomUUID()}`;
      const c = colorRef.current;
      const { item, isHtmlTpl } = H.buildFlowchartDraftItem(tpl, {
        key,
        workId: effectiveWorkId,
        paletteId: c.activePaletteId,
        customColors: c.customColors,
        alphaPct: c.customAlpha,
        cmapId: c.activeCmapId,
      });
      setWbDrafts((prev) => [item, ...prev]);
      setActiveWbKey(key);
      studioRef.current.setView("figure-workbench");
      if (isHtmlTpl) {
        void import("../components/atlas/TemplateVectorStage")
          .then((module) => module.fetchFlowchartTemplateHtml(tpl.id))
          .then((rawHtml) => {
            if (!rawHtml) return;
            setWbDrafts((prev) => prev.map((d) => (d.key === key ? { ...d, htmlContent: rawHtml } : d)));
          });
      }
    },
    [effectiveWorkId, setActiveWbKey],
  );

  const openDataChartInWorkbench = useCallback(
    (chart: SciChartCatalogItem) => {
      const key = `draft:ch:${chart.id}:${crypto.randomUUID()}`;
      const c = colorRef.current;
      const item = H.buildDataChartDraftItem(chart, {
        key,
        workId: effectiveWorkId,
        paletteId: c.activePaletteId,
        customColors: c.customColors,
        alphaPct: c.customAlpha,
        cmapId: c.activeCmapId,
      });
      setWbDrafts((prev) => [item, ...prev]);
      setActiveWbKey(key);
      studioRef.current.setView("figure-workbench");
    },
    [effectiveWorkId, setActiveWbKey],
  );

  const addWorkbenchProject = useCallback(
    (figure: Omit<WorkbenchItemState, "key">) => {
      const key = "draft:import:" + crypto.randomUUID();
      setWbDrafts((prev) => [
        { ...figure, key, sourceWorkId: effectiveWorkId || undefined, sourceFigId: undefined, previewUrl: undefined, hasPythonSource: false, dirty: true },
        ...prev,
      ]);
      setActiveWbKey(key);
    },
    [effectiveWorkId, setActiveWbKey],
  );

  const createBlankFlowchartDraft = useCallback(() => {
    const key = `draft:blank:${crypto.randomUUID()}`;
    const c = colorRef.current;
    const item = H.buildBlankFlowchartDraftItem({
      key,
      index: allDraftsRef.current.length + 1,
      workId: effectiveWorkId,
      paletteId: c.activePaletteId,
      customColors: c.customColors,
      alphaPct: c.customAlpha,
      cmapId: c.activeCmapId,
    });
    setWbDrafts((prev) => [item, ...prev]);
    setActiveWbKey(key);
  }, [effectiveWorkId, setActiveWbKey]);

  const createDataChartDraft = useCallback(
    (chartId?: string) => {
      const chosen = charts.find((c) => c.id === chartId) || charts[0];
      if (chosen) openDataChartInWorkbench(chosen);
    },
    [charts, openDataChartInWorkbench],
  );

  const duplicateWorkbenchItem = useCallback(
    (key: string) => {
      const target = wbItemsRef.current.find((it) => it.key === key);
      if (!target) return;
      const copyKey = `draft:dup:${crypto.randomUUID()}`;
      setWbDrafts((prev) => [H.buildDuplicatedDraftItem(target, copyKey, effectiveWorkId), ...prev]);
      setActiveWbKey(copyKey);
      studioRef.current.showToast("已复制为新草稿");
    },
    [effectiveWorkId, setActiveWbKey],
  );

  const removeWorkbenchDraft = useCallback(
    (key: string) => {
      if (!H.isDraftItemKey(key)) return;
      const remainingDrafts = allDraftsRef.current.filter((d) => d.key !== key);
      delete undoMapRef.current[key];
      delete redoMapRef.current[key];
      if (lastUndoCoalesceRef.current.key === key) {
        lastUndoCoalesceRef.current = { ...H.EMPTY_UNDO_COALESCE };
      }
      setWbDrafts((prev) => prev.filter((d) => d.key !== key));
      if (activeWbKeyRef.current === key) {
        const fallbackKey = wbItemsRef.current.find((it) => it.key !== key)?.key || remainingDrafts[0]?.key || "";
        setActiveWbKey(fallbackKey);
      }
      setHistTick((t) => t + 1);
    },
    [setActiveWbKey],
  );

  const workbenchSaveInFlight = useRef(false);
  const saveActiveWorkbenchToPaper = useCallback(
    async (rerunScript = false, overrideHtml?: string | null, overrideSvg?: string | null, renderedSvg?: string | null) => {
      if (!activeWbItem || workbenchSaveInFlight.current) return;
      const st = studioRef.current;
      const workId = activeWbItem.sourceWorkId || (!st.activeWork.isDemo ? st.activeWork.id : "");
      if (!workId || !st.works.some((work) => work.id === workId && !work.isDemo)) {
        st.showToast("草稿已暂存在浏览器。打开作品后可另存为论文配图");
        return;
      }
      const figId = H.deriveDraftSaveFigureId(activeWbItem);
      const htmlToSave = overrideHtml ?? activeWbItem.htmlContent ?? null;
      const svgToSave = overrideSvg ?? activeWbItem.svgContent ?? null;
      workbenchSaveInFlight.current = true;
      setWbSaving(true);
      try {
        const res = await saveWorkspaceFigureWorkbench(
          workId,
          figId,
          H.buildWorkbenchSavePayload({
            item: activeWbItem,
            fallbackPaletteId: colorRef.current.activePaletteId,
            fallbackCmapId: colorRef.current.activeCmapId,
            htmlToSave,
            svgToSave,
            renderedSvg,
            rerunScript,
          }),
        );
        if (!res.ok) throw new Error("服务未确认保存结果");
        if (activeWbItem.key.startsWith("work:")) {
          setWbWorkCache((prev) =>
            H.applySavedWorkCacheUpdate(prev, activeWbItem, {
              htmlToSave,
              svgToSave,
              resSvgContent: res.svg_content,
              resPreviewUrl: res.preview_url,
            }),
          );
        }
        const targetFigId = res.fig_id || figId;
        if (activeWbItem.key.startsWith("draft:")) {
          const oldDraftKey = activeWbItem.key;
          const workKey = `work:${workId}:${targetFigId}`;
          const latestDraft = allDraftsRef.current.find((draft) => draft.key === oldDraftKey);
          const migrated = H.buildMigratedDraftItem({
            baseDraft: latestDraft || activeWbItem,
            activeItem: activeWbItem,
            stillSame: !latestDraft || latestDraft === activeWbItem,
            workKey,
            workId,
            targetFigId,
            htmlToSave,
            svgToSave,
            resSvgContent: res.svg_content,
            resPreviewUrl: res.preview_url,
          });
          const migratedUndo = H.rekeyHistoryStack(undoMapRef.current[oldDraftKey], workKey, workId, targetFigId);
          if (migratedUndo) {
            undoMapRef.current[workKey] = migratedUndo;
            delete undoMapRef.current[oldDraftKey];
          }
          const migratedRedo = H.rekeyHistoryStack(redoMapRef.current[oldDraftKey], workKey, workId, targetFigId);
          if (migratedRedo) {
            redoMapRef.current[workKey] = migratedRedo;
            delete redoMapRef.current[oldDraftKey];
          }
          setWbWorkCache((prev) => ({
            ...prev,
            [workKey]: migrated,
          }));
          setWbDrafts((prev) => prev.filter((draft) => draft.key !== oldDraftKey));
          if (activeWbKeyRef.current === oldDraftKey) setActiveWbKey(workKey);
        }
        if (res.preview_url) {
          studioRef.current.applyViewerPatches([{ projectId: workId, figId: targetFigId, previewUrl: res.preview_url }]);
        }
        bumpFigureHistory(workId, targetFigId);
        await studioRef.current.refreshBackendWorkspace(workId).catch(() => {});
        const toast = H.formatSavePaperToast(res);
        const message = res.paper_synced && res.paper_sync_note ? toast + "。 " + res.paper_sync_note : toast;
        studioRef.current.showToast(toast);
        return { workId, figureId: targetFigId, paperSynced: res.paper_synced === true, message };
      } catch (error) {
        const message = "保存失败：" + (error instanceof Error ? error.message : String(error));
        studioRef.current.showToast(message);
        return { workId, figureId: figId, paperSynced: false, error: true, message };
      } finally {
        workbenchSaveInFlight.current = false;
        setWbSaving(false);
      }
    },
    [activeWbItem, bumpFigureHistory, setActiveWbKey],
  );

  const canPrevPalette = useMemo(() => { void palHistTick; return palHistRef.current.length > 0; }, [palHistTick]);
  const canPrevColormap = useMemo(() => { void cmapHistTick; return cmapHistRef.current.length > 0; }, [cmapHistTick]);
  const wbCanUndo = useMemo(() => { void histTick; return Boolean(activeWbItem && (undoMapRef.current[activeWbItem.key]?.length || 0) > 0); }, [activeWbItem, histTick]);
  const wbCanRedo = useMemo(() => { void histTick; return Boolean(activeWbItem && (redoMapRef.current[activeWbItem.key]?.length || 0) > 0); }, [activeWbItem, histTick]);

  const closeCandidatesModal = useCallback((targetKey?: string) => {
    if (!targetKey) {
      setCandidatesModals([]);
      return;
    }
    setCandidatesModals((prev) => prev.filter((item) => `${item.workId}:${item.figId}` !== targetKey));
  }, []);

  const exportActiveWbPng = useCallback(async (overrideHtml?: string | null) => {
    const curItem = activeWbItemRef.current;
    if (!curItem) return;
    const st = studioRef.current;
    const workId = curItem.sourceWorkId || (!st.activeWork.isDemo ? st.activeWork.id : "");
    if (!workId) {
      st.showToast("请先打开一个真实工作区的图件后再导出 HTML 高清 PNG");
      return;
    }
    const htmlToRender = overrideHtml ?? curItem.htmlContent ?? "";
    if (!htmlToRender.trim()) {
      st.showToast("画布内容尚未载入完成，请稍后再试");
      return;
    }
    st.showToast("正在将当前画布实时渲染为高清 PNG…");
    try {
      const blob = await exportWorkbenchHtmlPng(
        workId,
        H.buildHtmlPngExportPayload({
          item: curItem,
          htmlContent: htmlToRender,
          fallbackPaletteId: colorRef.current.activePaletteId,
          fallbackCmapId: colorRef.current.activeCmapId,
        }),
      );
      H.triggerBrowserBlobDownload(blob, H.sanitizePngExportFilename(curItem.title));
      studioRef.current.showToast("已导出包含当前最新修改的高清 PNG");
    } catch (err) {
      studioRef.current.showToast(`导出 PNG 失败：${err instanceof Error ? err.message : String(err)}`);
    }
  }, []);

  // Split context value into domain-scoped memo buckets so high-frequency regen ticks or workbench edits
  // never churn unrelated dependency lists, while preserving the exact FigureStudioContextValue contract.
  const catalogBucket = useMemo(
    () => ({ loaded, catalogError, loadCatalog, palettes, colormaps, allPalettes, allColormaps, icons, iconCategories, iconMap, flowcharts, charts }),
    [loaded, catalogError, loadCatalog, palettes, colormaps, allPalettes, allColormaps, icons, iconCategories, iconMap, flowcharts, charts],
  );

  const colorBucket = useMemo(
    () => ({
      activePaletteId, lastRealPaletteId, customColors, customAlpha, activeCmapId, lastRealCmapId,
      customCmapStops, customCmapKind, activeTokens, favoritePalettes, favoriteColormaps,
      customPalettes, customColormaps, paletteRenames, colormapRenames,
      getPaletteName, getColormapName, findPalette, findColormap, selectPalette, selectColormap,
      setSlotColor, setCmapStopColor, setCustomColorsLive, setCustomAlphaLive, resetCustomPalette,
      saveCustomPalette, setCustomCmapLive, resetCustomColormap, saveCustomColormap,
      randomPalette, previousPalette, canPrevPalette, randomColormap, previousColormap, canPrevColormap,
      toggleFavoritePalette, toggleFavoriteColormap, renamePalette, renameColormap,
    }),
    [
      activePaletteId, lastRealPaletteId, customColors, customAlpha, activeCmapId, lastRealCmapId,
      customCmapStops, customCmapKind, activeTokens, favoritePalettes, favoriteColormaps,
      customPalettes, customColormaps, paletteRenames, colormapRenames,
      getPaletteName, getColormapName, findPalette, findColormap, selectPalette, selectColormap,
      setSlotColor, setCmapStopColor, setCustomColorsLive, setCustomAlphaLive, resetCustomPalette,
      saveCustomPalette, setCustomCmapLive, resetCustomColormap, saveCustomColormap,
      randomPalette, previousPalette, canPrevPalette, randomColormap, previousColormap, canPrevColormap,
      toggleFavoritePalette, toggleFavoriteColormap, renamePalette, renameColormap,
    ],
  );

  const atlasUiBucket = useMemo(
    () => ({
      atlasTab, setAtlasTab, flowCat, setFlowCat, chartFam, setChartFam,
      atlasPanelMode, setAtlasPanelMode, drawerGridHeight, setDrawerGridHeight,
      floatingPreviews, openFloatingPreview, minimizeFloatingPreview, restoreFloatingPreview,
      closeFloatingPreview, bringFloatingPreviewFront, updateFloatingPreviewRect, reorderMinimizedPreviews,
    }),
    [
      atlasTab, flowCat, chartFam, atlasPanelMode, drawerGridHeight, floatingPreviews,
      openFloatingPreview, minimizeFloatingPreview, restoreFloatingPreview,
      closeFloatingPreview, bringFloatingPreviewFront, updateFloatingPreviewRect, reorderMinimizedPreviews,
    ],
  );

  const workbenchBucket = useMemo(
    () => ({
      wbDraftsReady, wbItems, activeWbKey, activeWbItem, wbLoading, wbSaving, wbCanUndo, wbCanRedo,
      switchWorkbenchItem, openFlowchartInWorkbench, openDataChartInWorkbench, openWorkFigureInWorkbench,
      invalidateWorkbenchFigure, createBlankFlowchartDraft, addWorkbenchProject, createDataChartDraft,
      duplicateWorkbenchItem, removeWorkbenchDraft, pushWorkbenchUndo, updateActiveWbItem,
      exportActiveWbPng, undoWorkbench, redoWorkbench, saveActiveWorkbenchToPaper,
    }),
    [
      wbDraftsReady, wbItems, activeWbKey, activeWbItem, wbLoading, wbSaving, wbCanUndo, wbCanRedo,
      switchWorkbenchItem, openFlowchartInWorkbench, openDataChartInWorkbench, openWorkFigureInWorkbench,
      invalidateWorkbenchFigure, createBlankFlowchartDraft, addWorkbenchProject, createDataChartDraft,
      duplicateWorkbenchItem, removeWorkbenchDraft, pushWorkbenchUndo, updateActiveWbItem,
      exportActiveWbPng, undoWorkbench, redoWorkbench, saveActiveWorkbenchToPaper,
    ],
  );

  const regenAndHistoryBucket = useMemo(
    () => ({
      composerRegenFailures, retryComposerRegen, dismissComposerRegen, regeneratingFigs,
      historyRefreshTick, historyRefreshMap, bumpFigureHistory, regenerateWorkFigure,
      regenerateFromComposer, candidatesModal, candidatesModals, openCandidatesModal, closeCandidatesModal,
    }),
    [
      composerRegenFailures, retryComposerRegen, dismissComposerRegen, regeneratingFigs,
      historyRefreshTick, historyRefreshMap, bumpFigureHistory, regenerateWorkFigure,
      regenerateFromComposer, candidatesModal, candidatesModals, openCandidatesModal, closeCandidatesModal,
    ],
  );

  const value = useMemo<FigureStudioContextValue>(
    () => ({ ...catalogBucket, ...colorBucket, ...atlasUiBucket, ...workbenchBucket, ...regenAndHistoryBucket }),
    [catalogBucket, colorBucket, atlasUiBucket, workbenchBucket, regenAndHistoryBucket],
  );

  return <FigureStudioContext.Provider value={value}>{children}</FigureStudioContext.Provider>;
}

export function useFigureStudio(): FigureStudioContextValue {
  const ctx = useContext(FigureStudioContext);
  if (!ctx) throw new Error("useFigureStudio must be used inside FigureStudioProvider");
  return ctx;
}
