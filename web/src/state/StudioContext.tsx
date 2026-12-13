/* Central Studio context combining workspace sync, timers, layout, composer, settings, and floating windows. */

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { workspaceMetaToWorkItem } from "../api/adapters";
import {
  cancelWorkflow,
  confirmWorkflowStage,
  createWorkspace,
  fetchCacheTelemetry,
  fetchFigureTemplates,
  fetchWorkspaceArtifacts,
  fetchWorkspaceDetail,
  fetchWorkspaceFigures,
  fetchWorkspaces,
  runWorkflow,
  subscribeWorkspaceEvents,
} from "../api/client";
import { BUILTIN_ATLAS_TEMPLATES, mergeAtlasTemplates } from "../data/atlasCatalog";
import { LIVE_LOG_POOL, THEMES } from "../data/constants";
import { createSeedWorks } from "../data/seedWorks";
import { effortShort, nowHms } from "../lib/format";
import type {
  ApiType,
  AsideTabId,
  AtlasTemplate,
  ComposerQuote,
  ComposerRegion,
  ComposerSlot,
  ConfirmDialogSpec,
  ConfirmMode,
  DetachablePanelId,
  DetachedPanel,
  DraftUploadItem,
  DragItem,
  EffortLevel,
  FigureItem,
  FigurePin,
  FileItem,
  ModelSettings,
  NavItemId,
  PaletteId,
  StageId,
  TextReviseDraft,
  ThemeId,
  ViewerWindow,
  ViewId,
  WorkItem,
} from "../types/studio";
import { useSettingsState } from "./useSettingsState";
import { useWindowsState } from "./useWindowsState";
import {
  addTokensToWork,
  advanceWorkStage,
  applyAtlasRedraw,
  applyComposerSubmission,
  applyRevisionUndo,
  createLocalFallbackWork,
} from "./workActions";

export interface OpenViewerSpec {
  id: string;
  kind: "figure" | "file";
  title: string;
  sourceFile: string;
  sourcePath: string;
  fileId?: string;
  artifactPath?: string;
  content?: string;
  figId?: string;
  tplId?: string;
  palette?: PaletteId;
  previewUrl?: string;
  caption?: string;
  stage?: string;
  section?: string;
  format?: string;
  size?: string;
}

export interface StudioContextValue {
  view: ViewId;
  setView: (v: ViewId) => void;
  settingsOpen: boolean;
  openSettings: () => void;
  closeSettings: () => void;
  theme: ThemeId;
  setTheme: (id: ThemeId) => void;
  works: WorkItem[];
  activeWork: WorkItem;
  activeWorkId: string;
  selectWork: (id: string) => void;
  atlasTemplates: AtlasTemplate[];
  portfolioFilter: string;
  setPortfolioFilter: (f: string) => void;
  portfolioSearch: string;
  setPortfolioSearch: (q: string) => void;
  atlasPalette: PaletteId;
  setAtlasPalette: (p: PaletteId) => void;
  atlasSearch: string;
  setAtlasSearch: (q: string) => void;
  defaultOutputDir: string;
  defaultContest: string;
  defaultConfirmMode: ConfirmMode;
  modelSettings: ModelSettings;
  updateModelSettings: (updater: (prev: ModelSettings) => ModelSettings) => void;
  saveAllSettings: (payload: {
    defaultOutputDir: string;
    defaultContest: string;
    defaultConfirmMode: ConfirmMode;
    modelSettings: ModelSettings;
    apiKey?: string;
  }) => Promise<void>;
  resetRecommendedEfforts: () => void;
  runConnectionTest: (params: { baseUrl: string; apiType: ApiType; modelId: string; apiKey?: string }) => Promise<void>;
  runFetchModels: (params: { baseUrl: string; apiType: ApiType; apiKey?: string }) => Promise<void>;
  toggleFetchedListOpen: () => void;
  navOrder: NavItemId[];
  reorderNav: (fromId: NavItemId, toId: NavItemId) => void;
  sidebarWidth: number;
  setSidebarWidth: (w: number, persist?: boolean) => void;
  asideTabOrder: AsideTabId[];
  reorderAsideTab: (fromId: AsideTabId, toId: AsideTabId) => void;
  asideCollapsed: boolean;
  toggleAsideCollapsed: () => void;
  expandAsideTab: (tabId: AsideTabId) => void;
  setAsideTab: (tabId: AsideTabId) => void;
  chatPaneWidth: number;
  setChatPaneWidth: (w: number, persist?: boolean) => void;
  focusStage: (stageId: StageId) => void;
  popStageId: StageId | null;
  clearPopStage: () => void;
  toggleWorkRun: () => void;
  advanceToNextStage: (reason: "manual" | "timeout") => void;
  toggleStepCard: (msgIdx: number) => void;
  setWorkChatOverride: (model: string | null | undefined, effort: EffortLevel | null | undefined) => void;
  getChatSubagentConfig: (w?: WorkItem | null) => {
    defaultModel: string;
    defaultEffort: EffortLevel;
    model: string;
    effort: EffortLevel;
  };
  composerQuotes: ComposerQuote[];
  addComposerQuote: (q: ComposerQuote) => void;
  removeComposerQuote: (idx: number) => void;
  composerRegions: ComposerRegion[];
  removeComposerRegion: (idx: number) => void;
  focusComposerRegion: (idx: number) => void;
  composerSlots: ComposerSlot[];
  addComposerSlotItem: (item: DragItem) => void;
  stackItemIntoSlot: (slotIdx: number, item: DragItem) => void;
  toggleSlotExpanded: (slotIdx: number) => void;
  removeSlot: (slotIdx: number) => void;
  removeSlotItem: (slotIdx: number, itemIdx: number) => void;
  composerBusy: boolean;
  composerStatus: { tone: "" | "thinking" | "done"; text: string };
  sendComposerMessage: (text: string) => void;
  stopComposerGeneration: () => void;
  expandedRevIds: Record<string, boolean>;
  toggleRevExpanded: (revId: string) => void;
  askUndoRevision: (revId: string) => void;
  askRedrawFigureWithAtlas: (figId: string, atlasItem: DragItem) => void;
  viewerWindows: ViewerWindow[];
  detachedPanels: Partial<Record<DetachablePanelId, DetachedPanel>>;
  openViewer: (spec: OpenViewerSpec) => void;
  openFileViewer: (file: FileItem) => void;
  openFigureViewer: (fig: FigureItem) => void;
  openAtlasViewer: (tpl: AtlasTemplate) => void;
  minimizeViewer: (winId: string) => void;
  restoreViewer: (winId: string) => void;
  closeViewer: (winId: string) => void;
  reorderMinimizedViewer: (fromId: string, toId: string) => void;
  detachPanel: (panelId: DetachablePanelId, startX?: number, startY?: number) => void;
  focusDetachedPanel: (panelId: DetachablePanelId) => void;
  closeDetachedPanel: (panelId: DetachablePanelId) => void;
  bringWindowToFront: (type: "viewer" | "panel", id: string) => void;
  updateWindowRect: (type: "viewer" | "panel", id: string, rect: { x?: number; y?: number; w?: number; h?: number }) => void;
  setViewerDraftPin: (winId: string, draftPin: Omit<FigurePin, "id"> | null) => void;
  selectViewerPin: (winId: string, pinId: string | null) => void;
  confirmFigPin: (winId: string, note: string) => boolean;
  updateFigPinNote: (winId: string, pinId: string, nextNote: string) => void;
  updateFigPinGeometry: (winId: string, pinId: string, patch: Partial<FigurePin>) => void;
  deleteFigPin: (winId: string, pinId: string) => void;
  draftUploads: DraftUploadItem[];
  setDraftUploads: (items: DraftUploadItem[]) => void;
  newWorkName: string;
  setNewWorkName: (v: string) => void;
  newContest: string;
  setNewContest: (v: string) => void;
  newOutputDir: string;
  setNewOutputDir: (v: string) => void;
  newConfirmMode: ConfirmMode;
  setNewConfirmMode: (v: ConfirmMode) => void;
  startNewModeling: () => Promise<void>;
  confirmDialog: ConfirmDialogSpec | null;
  askConfirm: (spec: ConfirmDialogSpec) => void;
  closeConfirm: () => void;
  dirPickerTarget: "new" | "settings" | null;
  openDirPicker: (target: "new" | "settings") => void;
  closeDirPicker: () => void;
  pickDirectory: (dir: string) => void;
  textReviseDraft: TextReviseDraft | null;
  openTextRevise: (draft: TextReviseDraft) => void;
  closeTextRevise: () => void;
  toastMessage: string | null;
  showToast: (msg: string) => void;
  openFileLocation: (path: string) => void;
  suppressNextClickRef: React.MutableRefObject<boolean>;
  armSuppressClick: () => void;
}

const StudioContext = createContext<StudioContextValue | null>(null);

const KEYS = {
  theme: "nma_studio_theme",
  sidebarWidth: "nma_sidebar_width",
  chatWidth: "nma_chat_width",
  asideCollapsed: "nma_aside_collapsed",
};

function readInitialTheme(): ThemeId {
  try {
    const saved = localStorage.getItem(KEYS.theme) as ThemeId | null;
    if (saved && THEMES.some((t) => t.id === saved)) return saved;
  } catch {
    /* ignore storage errors */
  }
  return "ivory";
}

function readStoredNum(key: string, fallback: number): number {
  try {
    const n = Number(localStorage.getItem(key));
    return Number.isFinite(n) && n > 0 ? n : fallback;
  } catch {
    return fallback;
  }
}

export function StudioProvider({ children }: { children: React.ReactNode }) {
  const [view, setView] = useState<ViewId>("workbench");
  const [theme, setThemeState] = useState<ThemeId>(readInitialTheme);
  const [works, setWorks] = useState<WorkItem[]>(() => createSeedWorks());
  const [activeWorkId, setActiveWorkId] = useState<string>("work-mcm-c");
  const [atlasTemplates, setAtlasTemplates] = useState<AtlasTemplate[]>(BUILTIN_ATLAS_TEMPLATES);

  const [portfolioFilter, setPortfolioFilter] = useState("all");
  const [portfolioSearch, setPortfolioSearch] = useState("");
  const [atlasPalette, setAtlasPalette] = useState<PaletteId>("blue");
  const [atlasSearch, setAtlasSearch] = useState("");

  const [navOrder, setNavOrder] = useState<NavItemId[]>(["new-chat", "portfolio", "atlas", "about"]);
  const [sidebarWidth, setSidebarWidthState] = useState<number>(() => readStoredNum(KEYS.sidebarWidth, 262));
  const [asideTabOrder, setAsideTabOrder] = useState<AsideTabId[]>(["stage-detail", "figures", "files", "revisions"]);
  const [asideCollapsed, setAsideCollapsed] = useState<boolean>(() => {
    try {
      return localStorage.getItem(KEYS.asideCollapsed) === "1";
    } catch {
      return false;
    }
  });
  const [chatPaneWidth, setChatPaneWidthState] = useState<number>(() => readStoredNum(KEYS.chatWidth, 420));
  const [popStageId, setPopStageId] = useState<StageId | null>(null);

  const [composerQuotes, setComposerQuotes] = useState<ComposerQuote[]>([]);
  const [composerRegions, setComposerRegions] = useState<ComposerRegion[]>([]);
  const [composerSlots, setComposerSlots] = useState<ComposerSlot[]>([]);
  const [composerBusy, setComposerBusy] = useState(false);
  const [composerStatus, setComposerStatus] = useState<{ tone: "" | "thinking" | "done"; text: string }>({
    tone: "",
    text: "",
  });

  const [expandedRevIds, setExpandedRevIds] = useState<Record<string, boolean>>({});
  const [draftUploads, setDraftUploads] = useState<DraftUploadItem[]>([
    { name: "2026_MCM_Problem_C.pdf", size: "1.4 MB" },
    { name: "microgrid_load_hourly.csv", size: "620 KB" },
    { name: "weather_solar_2025.xlsx", size: "380 KB" },
  ]);
  const [newWorkName, setNewWorkName] = useState("");
  const [newContest, setNewContest] = useState("mcm");
  const [newOutputDir, setNewOutputDir] = useState("D:\\MathModeling\\Outputs");
  const [newConfirmMode, setNewConfirmMode] = useState<ConfirmMode>("manual");

  const [confirmDialog, setConfirmDialog] = useState<ConfirmDialogSpec | null>(null);
  const [dirPickerTarget, setDirPickerTarget] = useState<"new" | "settings" | null>(null);
  const [textReviseDraft, setTextReviseDraft] = useState<TextReviseDraft | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const toastTimerRef = useRef<number | null>(null);
  const pendingSendTimerRef = useRef<number | null>(null);
  const statusCollapseTimerRef = useRef<number | null>(null);
  const suppressNextClickRef = useRef(false);
  const suppressTimerRef = useRef<number | null>(null);
  const hydratedIdsRef = useRef<Set<string>>(new Set());

  const activeWork = useMemo(() => works.find((w) => w.id === activeWorkId) || works[0], [works, activeWorkId]);
  const activeWorkRef = useRef(activeWork);
  activeWorkRef.current = activeWork;
  const worksRef = useRef(works);
  worksRef.current = works;
  const composerRegionsRef = useRef(composerRegions);
  composerRegionsRef.current = composerRegions;

  const showToast = useCallback((msg: string) => {
    setToastMessage(msg);
    if (toastTimerRef.current) window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToastMessage(null), 2800);
  }, []);

  const armSuppressClick = useCallback(() => {
    suppressNextClickRef.current = true;
    if (suppressTimerRef.current) window.clearTimeout(suppressTimerRef.current);
    suppressTimerRef.current = window.setTimeout(() => {
      suppressNextClickRef.current = false;
    }, 60);
  }, []);

  const settings = useSettingsState(showToast);
  const winState = useWindowsState({
    activeWorkRef,
    atlasPalette,
    setWorks,
    setView,
    composerRegionsRef,
    setComposerRegions,
    showToast,
  });

  /* Suppress element background transitions during theme change so all surfaces snap cleanly together. */
  const setTheme = useCallback((id: ThemeId) => {
    const valid = THEMES.some((t) => t.id === id) ? id : "ivory";
    const root = document.documentElement;
    root.classList.add("theme-switching");
    root.setAttribute("data-theme", valid);
    void root.offsetHeight;
    setThemeState(valid);
    requestAnimationFrame(() => {
      requestAnimationFrame(() => root.classList.remove("theme-switching"));
    });
    try {
      localStorage.setItem(KEYS.theme, valid);
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  /* Load backend figure templates and workspaces on mount. */
  useEffect(() => {
    let cancelled = false;
    fetchFigureTemplates()
      .then((tpls) => {
        if (!cancelled && tpls.length > 0) setAtlasTemplates(mergeAtlasTemplates(tpls));
      })
      .catch(() => {});

    fetchWorkspaces()
      .then((metas) => {
        if (!cancelled && metas.length > 0) {
          const mapped = metas.map((m) => workspaceMetaToWorkItem(m));
          setWorks(mapped);
          setActiveWorkId(mapped[0].id);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  /* Lazy-hydrate active backend workspace and subscribe to SSE stream. */
  useEffect(() => {
    const w = activeWorkRef.current;
    if (!w || w.isDemo) return;
    let cancelled = false;

    if (!hydratedIdsRef.current.has(w.id)) {
      hydratedIdsRef.current.add(w.id);
      Promise.allSettled([
        fetchWorkspaceDetail(w.id),
        fetchWorkspaceArtifacts(w.id),
        fetchWorkspaceFigures(w.id),
        fetchCacheTelemetry(w.id),
      ]).then(([detRes, artRes, figRes, telRes]) => {
        if (cancelled) return;
        const detail = detRes.status === "fulfilled" ? detRes.value : null;
        if (!detail) return;
        const hydrated = workspaceMetaToWorkItem(
          detail.workspace,
          detail,
          artRes.status === "fulfilled" ? artRes.value : [],
          figRes.status === "fulfilled" ? figRes.value : [],
          telRes.status === "fulfilled" ? telRes.value : null,
        );
        setWorks((prev) =>
          prev.map((item) =>
            item.id === w.id
              ? { ...hydrated, focusedStage: item.focusedStage, asideTab: item.asideTab, revisions: item.revisions }
              : item,
          ),
        );
      });
    }

    const unsub = subscribeWorkspaceEvents(w.id, (evName, data) => {
      if (cancelled) return;
      setWorks((prev) =>
        prev.map((item) => {
          if (item.id !== w.id) return item;
          if (evName === "confirm_countdown" && typeof data.remaining_s === "number") {
            return {
              ...item,
              messages: item.messages.map((m) =>
                m.type === "confirm" ? { ...m, remainingSec: Math.max(0, Math.round(Number(data.remaining_s))) } : m,
              ),
            };
          }
          if (evName === "log" && typeof data.message === "string") {
            const cur = item.currentStage;
            return {
              ...item,
              stageLogs: {
                ...item.stageLogs,
                [cur]: [...(item.stageLogs[cur] || []), { ts: nowHms(), text: data.message }].slice(-60),
              },
            };
          }
          if (evName === "status" && typeof data.status === "string") {
            return { ...item, status: data.status as WorkItem["status"] };
          }
          return item;
        }),
      );
    });

    return () => {
      cancelled = true;
      unsub();
    };
  }, [activeWorkId]);

  const mutateActiveWork = useCallback((fn: (w: WorkItem) => WorkItem) => {
    setWorks((prev) => prev.map((w) => (w.id === activeWorkRef.current?.id ? fn(w) : w)));
  }, []);

  const advanceWorkById = useCallback((workId: string, reason: "manual" | "timeout") => {
    const target = worksRef.current.find((w) => w.id === workId);
    if (target && !target.isDemo) {
      confirmWorkflowStage(target.id, target.currentStage).catch(() => {});
    }
    setWorks((prev) => prev.map((w) => (w.id === workId ? advanceWorkStage(w, reason) : w)));
  }, []);

  /* 1s stage duration and confirmation auto-advance timer. */
  useEffect(() => {
    const id = window.setInterval(() => {
      const cur = activeWorkRef.current;
      if (!cur) return;
      const shouldTickDur = cur.status === "running";
      const hasConfirm = cur.messages.some((m) => m.type === "confirm");
      if (!shouldTickDur && !hasConfirm) return;
      let timedOut = false;

      setWorks((prev) =>
        prev.map((w) => {
          if (w.id !== cur.id) return w;
          let next = w;
          if (w.status === "running") {
            next = {
              ...next,
              stageDurations: { ...next.stageDurations, [next.currentStage]: (next.stageDurations[next.currentStage] || 0) + 1 },
            };
          }
          const cIdx = next.messages.findIndex((m) => m.type === "confirm");
          if (cIdx >= 0) {
            const cm = next.messages[cIdx];
            if (cm.type === "confirm") {
              const rem = Math.max(0, cm.remainingSec - 1);
              if (rem <= 0) timedOut = true;
              else {
                const msgs = [...next.messages];
                msgs[cIdx] = { ...cm, remainingSec: rem };
                next = { ...next, messages: msgs };
              }
            }
          }
          return next;
        }),
      );
      if (timedOut) advanceWorkById(cur.id, "timeout");
    }, 1000);
    return () => window.clearInterval(id);
  }, [advanceWorkById]);

  /* Demo live log ticker active only for built-in demo workspaces. */
  useEffect(() => {
    const id = window.setInterval(() => {
      const cur = activeWorkRef.current;
      if (!cur || !cur.isDemo || cur.status !== "running") return;
      const entry = { ts: nowHms(), text: LIVE_LOG_POOL[cur.logCursor % LIVE_LOG_POOL.length] };
      setWorks((prev) =>
        prev.map((w) => {
          if (w.id !== cur.id) return w;
          const stg = w.currentStage;
          return addTokensToWork(
            {
              ...w,
              logCursor: w.logCursor + 1,
              stageLogs: { ...w.stageLogs, [stg]: [...(w.stageLogs[stg] || []), entry].slice(-40) },
              messages: w.messages.map((m) =>
                m.type === "steps" && m.live ? { ...m, logs: [...m.logs, entry].slice(-30) } : m,
              ),
            },
            stg,
            180,
            640,
            210,
          );
        }),
      );
    }, 2800);
    return () => window.clearInterval(id);
  }, []);

  const selectWork = useCallback((id: string) => {
    setActiveWorkId(id);
    setView("workbench");
  }, []);

  const setSidebarWidth = useCallback((w: number, persist = false) => {
    const clamped = Math.max(190, Math.min(420, Math.round(w)));
    setSidebarWidthState(clamped);
    if (persist) {
      try {
        localStorage.setItem(KEYS.sidebarWidth, String(clamped));
      } catch {
        /* ignore */
      }
    }
  }, []);

  const setChatPaneWidth = useCallback((w: number, persist = false) => {
    const clamped = Math.max(280, Math.round(w));
    setChatPaneWidthState(clamped);
    if (persist) {
      try {
        localStorage.setItem(KEYS.chatWidth, String(clamped));
      } catch {
        /* ignore */
      }
    }
  }, []);

  const toggleAsideCollapsed = useCallback(() => {
    setAsideCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem(KEYS.asideCollapsed, next ? "1" : "0");
      } catch {
        /* ignore */
      }
      return next;
    });
  }, []);

  const setAsideTab = useCallback(
    (tabId: AsideTabId) => {
      mutateActiveWork((w) => ({ ...w, asideTab: tabId }));
      if (tabId !== "stage-detail" && winState.detachedPanels[tabId]) {
        winState.focusDetachedPanel(tabId);
      }
    },
    [mutateActiveWork, winState],
  );

  const expandAsideTab = useCallback(
    (tabId: AsideTabId) => {
      setAsideCollapsed(false);
      try {
        localStorage.setItem(KEYS.asideCollapsed, "0");
      } catch {
        /* ignore */
      }
      setAsideTab(tabId);
    },
    [setAsideTab],
  );

  const focusStage = useCallback(
    (stageId: StageId) => {
      setPopStageId(stageId);
      setAsideCollapsed(false);
      try {
        localStorage.setItem(KEYS.asideCollapsed, "0");
      } catch {
        /* ignore */
      }
      mutateActiveWork((w) => ({ ...w, focusedStage: stageId, asideTab: "stage-detail" }));
    },
    [mutateActiveWork],
  );

  const toggleWorkRun = useCallback(() => {
    const cur = activeWorkRef.current;
    if (!cur) return;
    const nextStatus = cur.status === "running" ? "paused" : "running";
    if (!cur.isDemo) {
      if (nextStatus === "paused") cancelWorkflow(cur.id).catch(() => {});
      else runWorkflow(cur.id, cur.currentStage, cur.confirmMode).catch(() => {});
    }
    mutateActiveWork((w) => ({ ...w, status: nextStatus }));
  }, [mutateActiveWork]);

  const toggleStepCard = useCallback(
    (msgIdx: number) => {
      mutateActiveWork((w) => ({
        ...w,
        messages: w.messages.map((m, i) => (i === msgIdx && m.type === "steps" ? { ...m, open: !m.open } : m)),
      }));
    },
    [mutateActiveWork],
  );

  const getChatSubagentConfig = useCallback(
    (w?: WorkItem | null) => {
      const ms = settings.modelSettingsRef.current;
      const defaultModel = ms.chatSubagentModel || ms.primaryModel;
      const defaultEffort = ms.chatSubagentEffort || "medium";
      return {
        defaultModel,
        defaultEffort,
        model: (w && w.chatModelOverride) || defaultModel,
        effort: (w && w.chatEffortOverride) || defaultEffort,
      };
    },
    [settings.modelSettingsRef],
  );

  const setWorkChatOverride = useCallback(
    (model: string | null | undefined, effort: EffortLevel | null | undefined) => {
      mutateActiveWork((w) => ({
        ...w,
        chatModelOverride: model === undefined ? w.chatModelOverride : model,
        chatEffortOverride: effort === undefined ? w.chatEffortOverride : effort,
      }));
    },
    [mutateActiveWork],
  );

  const reorderNav = useCallback((fromId: NavItemId, toId: NavItemId) => {
    if (fromId === toId) return;
    setNavOrder((prev) => {
      const f = prev.indexOf(fromId);
      const t = prev.indexOf(toId);
      if (f < 0 || t < 0) return prev;
      const next = [...prev];
      next.splice(f, 1);
      next.splice(t, 0, fromId);
      return next;
    });
  }, []);

  const reorderAsideTab = useCallback((fromId: AsideTabId, toId: AsideTabId) => {
    if (fromId === toId) return;
    setAsideTabOrder((prev) => {
      const f = prev.indexOf(fromId);
      const t = prev.indexOf(toId);
      if (f < 0 || t < 0) return prev;
      const next = [...prev];
      next.splice(f, 1);
      next.splice(t, 0, fromId);
      return next;
    });
  }, []);

  const removeComposerRegion = useCallback(
    (idx: number) => {
      const target = composerRegionsRef.current[idx];
      if (target && target.pinId) winState.deleteFigPin(target.winId, target.pinId);
      else setComposerRegions((prev) => prev.filter((_, i) => i !== idx));
    },
    [winState],
  );

  const stopComposerGeneration = useCallback(() => {
    if (pendingSendTimerRef.current) {
      window.clearTimeout(pendingSendTimerRef.current);
      pendingSendTimerRef.current = null;
    }
    setComposerBusy(false);
    setComposerStatus({ tone: "done", text: "已停止生成" });
    if (statusCollapseTimerRef.current) window.clearTimeout(statusCollapseTimerRef.current);
    statusCollapseTimerRef.current = window.setTimeout(() => setComposerStatus({ tone: "", text: "" }), 1300);
  }, []);

  const sendComposerMessage = useCallback(
    (rawText: string) => {
      if (composerBusy) {
        stopComposerGeneration();
        return;
      }
      const text = rawText.trim();
      const quotes = composerQuotes.map((q) => ({ ...q }));
      const regions = composerRegions.map((rg) => ({ ...rg }));
      let stackSeq = 0;
      const slots = composerSlots.map((sl) =>
        sl.items.length > 1 ? { items: [...sl.items], stackNo: ++stackSeq } : { items: [...sl.items] },
      );
      if (!text && !quotes.length && !regions.length && !slots.length) return;

      const curWork = activeWorkRef.current;
      if (!curWork) return;
      const workId = curWork.id;
      winState.clearSentPins(new Set(regions.map((rg) => rg.pinId).filter(Boolean)));

      setWorks((prev) =>
        prev.map((w) =>
          w.id === workId
            ? {
                ...w,
                messages: [
                  ...w.messages,
                  {
                    type: "user",
                    quotes: quotes.map((q) => ({
                      source: [q.sourceFile, q.loc].filter(Boolean).join(" · "),
                      snippet: q.loc === "全文" ? "" : q.snippet,
                      note: q.note,
                    })),
                    regions,
                    slots,
                    text:
                      text ||
                      (quotes.length
                        ? "请按以上文件定位与修改说明执行修改。"
                        : regions.length
                          ? "请按以上图片定点标注执行修改。"
                          : "请按拖入的图片关系执行修改。"),
                  },
                ],
              }
            : w,
        ),
      );

      setComposerQuotes([]);
      setComposerRegions([]);
      setComposerSlots([]);
      setComposerBusy(true);
      if (statusCollapseTimerRef.current) window.clearTimeout(statusCollapseTimerRef.current);
      const chatCfg = getChatSubagentConfig(curWork);
      setComposerStatus({
        tone: "thinking",
        text: `子代理（${chatCfg.model} · ${effortShort(chatCfg.effort)}）正在解析指令…`,
      });

      pendingSendTimerRef.current = window.setTimeout(() => {
        pendingSendTimerRef.current = null;
        let collectedPatches: ReturnType<typeof applyComposerSubmission>["viewerPatches"] = [];
        setWorks((prev) =>
          prev.map((w) => {
            if (w.id !== workId) return w;
            const res = applyComposerSubmission(w, { text, quotes, regions, slots });
            collectedPatches = res.viewerPatches;
            return res.work;
          }),
        );
        winState.applyViewerPatches(collectedPatches);
        setComposerBusy(false);
        setComposerStatus({ tone: "done", text: "✓ 修改已同步" });
        statusCollapseTimerRef.current = window.setTimeout(() => setComposerStatus({ tone: "", text: "" }), 1500);
      }, 460);
    },
    [composerBusy, composerQuotes, composerRegions, composerSlots, getChatSubagentConfig, stopComposerGeneration, winState],
  );

  const askUndoRevision = useCallback(
    (revId: string) => {
      const w = activeWorkRef.current;
      const rev = w?.revisions.find((r) => r.id === revId);
      if (!w || !rev || rev.undone) return;
      setConfirmDialog({
        title: "确认撤销这次修改？",
        body: "即将恢复修改前内容：",
        highlight: `[${rev.stage}${rev.sourceFile ? ` · ${rev.sourceFile}` : ""}] ${rev.summary}`,
        okText: "确认撤销",
        onConfirm: () => {
          setWorks((prev) => prev.map((wk) => (wk.id === w.id ? applyRevisionUndo(wk, rev) : wk)));
          winState.applyViewerPatches([
            ...(rev.fileId && rev.beforeContent !== undefined ? [{ fileId: rev.fileId, content: rev.beforeContent }] : []),
            ...(rev.figId
              ? [{ figId: rev.figId, tplId: rev.beforeTplId, palette: rev.beforePalette, caption: rev.beforeCaption }]
              : []),
          ]);
          showToast("已撤销修改");
        },
      });
    },
    [showToast, winState],
  );

  const askRedrawFigureWithAtlas = useCallback(
    (figId: string, atlasItem: DragItem) => {
      const w = activeWorkRef.current;
      const fig = w?.figures.find((f) => f.id === figId);
      if (!w || !fig) return;
      setConfirmDialog({
        title: "确认使用该模板重绘此图？",
        body: `使用模板「${atlasItem.title}」重绘「${fig.file || fig.title}」。`,
        okText: "确认重绘",
        onConfirm: () => {
          setWorks((prev) => prev.map((wk) => (wk.id === w.id ? applyAtlasRedraw(wk, fig.id, atlasItem) : wk)));
          winState.applyViewerPatches([{ figId: fig.id, tplId: atlasItem.tplId, palette: atlasItem.palette }]);
          showToast(`已重绘：${fig.title}`);
        },
      });
    },
    [showToast, winState],
  );

  const startNewModeling = useCallback(async () => {
    const workName = newWorkName.trim() || "2026 新建建模任务";
    const realFiles = draftUploads.map((d) => d.file).filter((f): f is File => Boolean(f));
    try {
      const meta = await createWorkspace({
        name: workName,
        contest: newContest,
        confirmMode: newConfirmMode,
        files: realFiles,
      });
      const created = workspaceMetaToWorkItem(meta);
      setWorks((prev) => [created, ...prev.filter((w) => !w.isDemo)]);
      setActiveWorkId(created.id);
      setView("workbench");
      showToast(`已创建工作区：${created.name}`);
      return;
    } catch {
      /* fallback to local workspace session when backend is offline */
    }
    const localWork = createLocalFallbackWork({
      workName,
      contestId: newContest,
      confirmMode: newConfirmMode,
      outputDir: newOutputDir.trim() || settings.defaultOutputDir,
      draftUploads,
      palette: atlasPalette,
    });
    setWorks((prev) => [localWork, ...prev]);
    setActiveWorkId(localWork.id);
    setView("workbench");
  }, [atlasPalette, draftUploads, newConfirmMode, newContest, newOutputDir, newWorkName, settings.defaultOutputDir, showToast]);

  const openFileLocation = useCallback(
    (path: string) => {
      if (navigator.clipboard?.writeText) navigator.clipboard.writeText(path).catch(() => {});
      showToast(`已定位文件位置（路径已复制）：${path}`);
    },
    [showToast],
  );

  const pickDirectory = useCallback(
    (dir: string) => {
      if (dirPickerTarget === "new") setNewOutputDir(dir);
      else if (dirPickerTarget === "settings") settings.setDefaultOutputDir(dir);
      setDirPickerTarget(null);
    },
    [dirPickerTarget, settings],
  );

  /* Global Escape & Delete/Backspace shortcuts for modals and active figure annotations. */
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const inEditable = Boolean(target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName));

      if (e.key === "Escape") {
        if (confirmDialog) {
          setConfirmDialog(null);
          return;
        }
        if (dirPickerTarget) {
          setDirPickerTarget(null);
          return;
        }
        if (textReviseDraft) {
          setTextReviseDraft(null);
          return;
        }
        if (settings.settingsOpen) {
          settings.closeSettings();
          return;
        }
        const selWin = winState.viewerWindowsRef.current.find((v) => !v.minimized && v.selectedPinId);
        if (selWin) winState.selectViewerPin(selWin.id, null);
        return;
      }

      if ((e.key === "Delete" || e.key === "Backspace") && !inEditable) {
        const selWins = winState.viewerWindowsRef.current
          .filter((v) => !v.minimized && v.selectedPinId)
          .sort((a, b) => b.z - a.z);
        if (selWins.length > 0 && selWins[0].selectedPinId) {
          e.preventDefault();
          winState.deleteFigPin(selWins[0].id, selWins[0].selectedPinId);
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [confirmDialog, dirPickerTarget, settings, textReviseDraft, winState]);

  const value: StudioContextValue = {
    view,
    setView,
    settingsOpen: settings.settingsOpen,
    openSettings: settings.openSettings,
    closeSettings: settings.closeSettings,
    theme,
    setTheme,
    works,
    activeWork,
    activeWorkId: activeWork?.id || "",
    selectWork,
    atlasTemplates,
    portfolioFilter,
    setPortfolioFilter,
    portfolioSearch,
    setPortfolioSearch,
    atlasPalette,
    setAtlasPalette,
    atlasSearch,
    setAtlasSearch,
    defaultOutputDir: settings.defaultOutputDir,
    defaultContest: settings.defaultContest,
    defaultConfirmMode: settings.defaultConfirmMode,
    modelSettings: settings.modelSettings,
    updateModelSettings: settings.updateModelSettings,
    saveAllSettings: settings.saveAllSettings,
    resetRecommendedEfforts: settings.resetRecommendedEfforts,
    runConnectionTest: settings.runConnectionTest,
    runFetchModels: settings.runFetchModels,
    toggleFetchedListOpen: settings.toggleFetchedListOpen,
    navOrder,
    reorderNav,
    sidebarWidth,
    setSidebarWidth,
    asideTabOrder,
    reorderAsideTab,
    asideCollapsed,
    toggleAsideCollapsed,
    expandAsideTab,
    setAsideTab,
    chatPaneWidth,
    setChatPaneWidth,
    focusStage,
    popStageId,
    clearPopStage: () => setPopStageId(null),
    toggleWorkRun,
    advanceToNextStage: (reason) => {
      if (activeWorkRef.current) advanceWorkById(activeWorkRef.current.id, reason);
    },
    toggleStepCard,
    setWorkChatOverride,
    getChatSubagentConfig,
    composerQuotes,
    addComposerQuote: (q) => {
      setComposerQuotes((prev) => [...prev, q]);
      setView("workbench");
    },
    removeComposerQuote: (idx) => setComposerQuotes((prev) => prev.filter((_, i) => i !== idx)),
    composerRegions,
    removeComposerRegion,
    focusComposerRegion: winState.focusComposerRegion,
    composerSlots,
    addComposerSlotItem: (item) =>
      setComposerSlots((prev) => [
        ...prev,
        { id: `slot-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`, items: [item], expanded: false },
      ]),
    stackItemIntoSlot: (slotIdx, item) =>
      setComposerSlots((prev) => prev.map((sl, idx) => (idx === slotIdx ? { ...sl, items: [...sl.items, item] } : sl))),
    toggleSlotExpanded: (slotIdx) =>
      setComposerSlots((prev) =>
        prev.map((sl, idx) => (idx === slotIdx && sl.items.length > 1 ? { ...sl, expanded: !sl.expanded } : sl)),
      ),
    removeSlot: (slotIdx) => setComposerSlots((prev) => prev.filter((_, idx) => idx !== slotIdx)),
    removeSlotItem: (slotIdx, itemIdx) =>
      setComposerSlots((prev) => {
        const next: ComposerSlot[] = [];
        prev.forEach((sl, idx) => {
          if (idx !== slotIdx) {
            next.push(sl);
            return;
          }
          const remaining = sl.items.filter((_, i) => i !== itemIdx);
          if (remaining.length > 0) {
            next.push({ ...sl, items: remaining, expanded: remaining.length > 1 ? sl.expanded : false });
          }
        });
        return next;
      }),
    composerBusy,
    composerStatus,
    sendComposerMessage,
    stopComposerGeneration,
    expandedRevIds,
    toggleRevExpanded: (revId) => setExpandedRevIds((prev) => ({ ...prev, [revId]: !prev[revId] })),
    askUndoRevision,
    askRedrawFigureWithAtlas,
    viewerWindows: winState.viewerWindows,
    detachedPanels: winState.detachedPanels,
    openViewer: winState.openViewer,
    openFileViewer: winState.openFileViewer,
    openFigureViewer: winState.openFigureViewer,
    openAtlasViewer: winState.openAtlasViewer,
    minimizeViewer: winState.minimizeViewer,
    restoreViewer: winState.restoreViewer,
    closeViewer: winState.closeViewer,
    reorderMinimizedViewer: winState.reorderMinimizedViewer,
    detachPanel: winState.detachPanel,
    focusDetachedPanel: winState.focusDetachedPanel,
    closeDetachedPanel: winState.closeDetachedPanel,
    bringWindowToFront: winState.bringWindowToFront,
    updateWindowRect: winState.updateWindowRect,
    setViewerDraftPin: winState.setViewerDraftPin,
    selectViewerPin: winState.selectViewerPin,
    confirmFigPin: winState.confirmFigPin,
    updateFigPinNote: winState.updateFigPinNote,
    updateFigPinGeometry: winState.updateFigPinGeometry,
    deleteFigPin: winState.deleteFigPin,
    draftUploads,
    setDraftUploads,
    newWorkName,
    setNewWorkName,
    newContest,
    setNewContest,
    newOutputDir,
    setNewOutputDir,
    newConfirmMode,
    setNewConfirmMode,
    startNewModeling,
    confirmDialog,
    askConfirm: setConfirmDialog,
    closeConfirm: () => setConfirmDialog(null),
    dirPickerTarget,
    openDirPicker: setDirPickerTarget,
    closeDirPicker: () => setDirPickerTarget(null),
    pickDirectory,
    textReviseDraft,
    openTextRevise: setTextReviseDraft,
    closeTextRevise: () => setTextReviseDraft(null),
    toastMessage,
    showToast,
    openFileLocation,
    suppressNextClickRef,
    armSuppressClick,
  };

  return <StudioContext.Provider value={value}>{children}</StudioContext.Provider>;
}

export function useStudio(): StudioContextValue {
  const ctx = useContext(StudioContext);
  if (!ctx) throw new Error("useStudio must be used inside StudioProvider");
  return ctx;
}
