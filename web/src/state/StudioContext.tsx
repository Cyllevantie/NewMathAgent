/* Central Studio context combining workspace sync, timers, layout, composer, settings, and floating windows. */

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import {
  applyCountdownToMessages,
  formatExecutionOutcome,
  stageLabel,
  telemetryToWorkMetrics,
  workspaceMetaToWorkItem,
} from "../api/adapters";
import {
  ApiHttpError,
  cancelWorkflow,
  confirmWorkflowStage,
  createWorkspace,
  fetchCacheTelemetry,
  fetchDiscussionHistory,
  fetchFigureTemplates,
  fetchWorkspaceArtifacts,
  fetchWorkspaceDetail,
  fetchWorkspaceDocuments,
  fetchWorkspaceFigures,
  fetchWorkspaceLogs,
  fetchWorkspaceRevisions,
  fetchWorkspaces,
  fetchWorkspaceStatus,
  redoWorkspaceFigure,
  revealFileLocation,
  runWorkflow,
  subscribeWorkspaceEvents,
  undoWorkspacePatch,
} from "../api/client";
import { BUILTIN_ATLAS_TEMPLATES, mergeAtlasTemplates } from "../data/atlasCatalog";
import { LIVE_LOG_POOL, STAGES, THEMES } from "../data/constants";
import { createSeedWorks } from "../data/seedWorks";
import { nowHms } from "../lib/format";
import type {
  ApiType,
  AsideTabId,
  AtlasTemplate,
  ComposerQuote,
  ComposerRegion,
  ComposerSlot,
  ConfirmCountdownState,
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
import { useDiscussionActions } from "./useDiscussionActions";
import { useSettingsState } from "./useSettingsState";
import { useWindowsState } from "./useWindowsState";
import {
  addTokensToWork,
  advanceWorkStage,
  applyAtlasRedraw,
  applyRevisionUndo,
  createLocalFallbackWork,
  repopConfirmOnWork,
} from "./workActions";

export interface OpenViewerSpec {
  id: string;
  kind: "figure" | "file";
  projectId?: string;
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
  commitProposal: (proposalId: string, approved: boolean) => Promise<void>;
  resetDiscussion: () => Promise<void>;
  toggleConfirmCountdownPause: (pause: boolean) => Promise<void>;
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
  openFileLocation: (path: string, projectId?: string) => void;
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

  const [expandedRevIds, setExpandedRevIds] = useState<Record<string, boolean>>({});
  const [draftUploads, setDraftUploads] = useState<DraftUploadItem[]>([]);
  const [newWorkName, setNewWorkName] = useState("");
  const [newContest, setNewContest] = useState("mcm");
  const [newOutputDir, setNewOutputDir] = useState("");
  const [newConfirmMode, setNewConfirmMode] = useState<ConfirmMode>("manual");

  const [confirmDialog, setConfirmDialog] = useState<ConfirmDialogSpec | null>(null);
  const [dirPickerTarget, setDirPickerTarget] = useState<"new" | "settings" | null>(null);
  const [textReviseDraft, setTextReviseDraft] = useState<TextReviseDraft | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const toastTimerRef = useRef<number | null>(null);
  const suppressNextClickRef = useRef(false);
  const suppressTimerRef = useRef<number | null>(null);
  const refreshSeqRef = useRef<Map<string, number>>(new Map());
  const telemetryRefreshTimerRef = useRef<number | null>(null);
  const backendOnlineRef = useRef<boolean>(false);

  const activeWork = useMemo(() => works.find((w) => w.id === activeWorkId) || works[0], [works, activeWorkId]);
  const activeWorkRef = useRef(activeWork);
  activeWorkRef.current = activeWork;
  const worksRef = useRef(works);
  worksRef.current = works;
  const composerQuotesRef = useRef(composerQuotes);
  composerQuotesRef.current = composerQuotes;
  const composerRegionsRef = useRef(composerRegions);
  composerRegionsRef.current = composerRegions;
  const composerSlotsRef = useRef(composerSlots);
  composerSlotsRef.current = composerSlots;
  const composerDraftsByWorkRef = useRef<
    Map<string, { quotes: ComposerQuote[]; regions: ComposerRegion[]; slots: ComposerSlot[] }>
  >(new Map());
  const prevWorkIdRef = useRef<string>(activeWorkId);

  useEffect(() => {
    const prevId = prevWorkIdRef.current;
    if (prevId === activeWorkId) return;
    composerDraftsByWorkRef.current.set(prevId, {
      quotes: composerQuotesRef.current,
      regions: composerRegionsRef.current,
      slots: composerSlotsRef.current,
    });
    const nextDraft = composerDraftsByWorkRef.current.get(activeWorkId);
    setComposerQuotes(nextDraft ? nextDraft.quotes : []);
    setComposerRegions(nextDraft ? nextDraft.regions : []);
    setComposerSlots(nextDraft ? nextDraft.slots : []);
    prevWorkIdRef.current = activeWorkId;
  }, [activeWorkId]);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current !== null) window.clearTimeout(toastTimerRef.current);
      if (suppressTimerRef.current !== null) window.clearTimeout(suppressTimerRef.current);
    };
  }, []);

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
  useEffect(() => {
    setNewOutputDir(settings.defaultOutputDir);
  }, [settings.defaultOutputDir]);
  useEffect(() => {
    setNewContest(settings.defaultContest);
  }, [settings.defaultContest]);
  useEffect(() => {
    setNewConfirmMode(settings.defaultConfirmMode);
  }, [settings.defaultConfirmMode]);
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
        if (cancelled) return;
        backendOnlineRef.current = true;
        if (metas.length > 0) {
          const mapped = metas.map((m) => workspaceMetaToWorkItem(m));
          setWorks((prev) => {
            const realIds = new Set(mapped.map((m) => m.id));
            const createdDuringFetch = prev.filter((w) => !w.isDemo && !realIds.has(w.id));
            return [...createdDuringFetch, ...mapped];
          });
          setActiveWorkId((prevId) => {
            const existing = worksRef.current.find((w) => w.id === prevId && !w.isDemo);
            return existing ? existing.id : mapped[0].id;
          });
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  const refreshBackendWorkspace = useCallback(async (projectId: string) => {
    const nextSeq = (refreshSeqRef.current.get(projectId) || 0) + 1;
    refreshSeqRef.current.set(projectId, nextSeq);
    const [detRes, artRes, figRes, telRes, statusRes, histRes, logRes, docRes, revRes] = await Promise.allSettled([
      fetchWorkspaceDetail(projectId),
      fetchWorkspaceArtifacts(projectId),
      fetchWorkspaceFigures(projectId),
      fetchCacheTelemetry(projectId),
      fetchWorkspaceStatus(projectId),
      fetchDiscussionHistory(projectId, 200),
      fetchWorkspaceLogs(projectId, 400),
      fetchWorkspaceDocuments(projectId),
      fetchWorkspaceRevisions(projectId),
    ]);
    if (refreshSeqRef.current.get(projectId) !== nextSeq) return;
    const detail = detRes.status === "fulfilled" ? detRes.value : null;
    if (!detail) return;
    const hydrated = workspaceMetaToWorkItem(
      detail.workspace,
      detail,
      artRes.status === "fulfilled" ? artRes.value : [],
      figRes.status === "fulfilled" ? figRes.value : [],
      telRes.status === "fulfilled" ? telRes.value : null,
      statusRes.status === "fulfilled" ? statusRes.value : null,
      histRes.status === "fulfilled" ? histRes.value : null,
      logRes.status === "fulfilled" ? logRes.value : null,
      docRes.status === "fulfilled" ? docRes.value : null,
      revRes.status === "fulfilled" ? revRes.value : null,
    );
    setWorks((prev) =>
      prev.map((item) => {
        if (item.id !== projectId) return item;
        const cachedContentByPath = new Map(
          item.files
            .filter((f) => Boolean(f.content))
            .map((f) => [f.artifactPath || f.name, f.content] as const),
        );
        const mergedFiles = hydrated.files.map((f) => {
          const prevContent = cachedContentByPath.get(f.artifactPath || f.name);
          return !f.content && prevContent ? { ...f, content: prevContent } : f;
        });
        return {
          ...hydrated,
          files: mergedFiles,
          messages: histRes.status === "rejected" ? item.messages : hydrated.messages,
          cache: telRes.status === "rejected" ? item.cache : hydrated.cache,
          tokens: telRes.status === "rejected" ? item.tokens : hydrated.tokens,
          focusedStage: item.focusedStage,
          asideTab: item.asideTab,
          chatModelOverride: item.chatModelOverride,
          chatEffortOverride: item.chatEffortOverride,
        };
      }),
    );
  }, []);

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

  const discussion = useDiscussionActions({
    activeWorkRef,
    setWorks,
    composerQuotes,
    setComposerQuotes,
    composerRegions,
    setComposerRegions,
    composerSlots,
    setComposerSlots,
    getChatSubagentConfig,
    clearSentPins: winState.clearSentPins,
    applyViewerPatches: winState.applyViewerPatches,
    refreshBackendWorkspace,
    showToast,
  });

  const handleOpEventRef = useRef(discussion.handleOperationEvent);
  handleOpEventRef.current = discussion.handleOperationEvent;

  /* Always hydrate active backend workspace on switch/reconnect and subscribe to SSE stream. */
  useEffect(() => {
    const w = activeWorkRef.current;
    if (!w || w.isDemo) return;
    let cancelled = false;

    refreshBackendWorkspace(w.id).catch(() => {});

    const scheduleTelemetryRefresh = () => {
      if (telemetryRefreshTimerRef.current !== null) return;
      telemetryRefreshTimerRef.current = window.setTimeout(() => {
        telemetryRefreshTimerRef.current = null;
        if (cancelled) return;
        fetchCacheTelemetry(w.id)
          .then((tel) => {
            if (cancelled) return;
            const metrics = telemetryToWorkMetrics(tel);
            setWorks((prev) =>
              prev.map((item) => (item.id === w.id ? { ...item, cache: metrics.cache, tokens: metrics.tokens } : item)),
            );
          })
          .catch(() => {});
      }, 600);
    };

    const unsub = subscribeWorkspaceEvents(
      w.id,
      (evName, data) => {
        if (cancelled) return;

        if (
          evName === "operation_started" ||
          evName === "operation_progress" ||
          evName === "operation_completed" ||
          evName === "operation_cancelled" ||
          evName === "operation_failed"
        ) {
          handleOpEventRef.current(w.id, evName, data);
          return;
        }

        if (evName === "telemetry") {
          scheduleTelemetryRefresh();
          return;
        }

        if (
          evName === "workflow_done" ||
          evName === "focus_patch_result" ||
          evName === "patch_undone" ||
          evName === "figure_adopted" ||
          evName === "deliverables_packaged"
        ) {
          refreshBackendWorkspace(w.id).catch(() => {});
        }

      setWorks((prev) =>
        prev.map((item) => {
          if (item.id !== w.id) return item;

          if (evName === "confirm_countdown" && typeof data.state === "string") {
            const cd: ConfirmCountdownState = {
              unit: (typeof data.unit === "string" ? data.unit : item.currentStage) as StageId,
              state: data.state as ConfirmCountdownState["state"],
              total_seconds: typeof data.total_seconds === "number" ? data.total_seconds : 300,
              remaining_seconds:
                typeof data.remaining_seconds === "number"
                  ? data.remaining_seconds
                  : typeof data.remaining_s === "number"
                    ? data.remaining_s
                    : 0,
              reason: typeof data.reason === "string" ? data.reason : undefined,
            };
            return { ...item, messages: applyCountdownToMessages(item.messages, cd) };
          }

          if (evName === "confirm_required") {
            const unit = (typeof data.unit === "string" ? data.unit : item.currentStage) as StageId;
            if (data.reset_after_commit) {
              return repopConfirmOnWork({ ...item, currentStage: unit, status: "paused" });
            }
            const nextMsgs = applyCountdownToMessages(item.messages, {
              unit,
              state: "running",
              total_seconds: 300,
              remaining_seconds: 300,
            });
            return { ...item, currentStage: unit, status: "paused", messages: nextMsgs };
          }

          if (evName === "unit_status" && typeof data.unit === "string" && typeof data.status === "string") {
            const unit = data.unit as StageId;
            const uStatus = data.status;
            const stgObj = STAGES.find((s) => s.id === unit);
            const noteText =
              (typeof data.message === "string" && data.message) ||
              (typeof data.error === "string" && data.error) ||
              (typeof data.notes === "string" && data.notes) ||
              "";

            if (uStatus === "running") {
              const initLog = { ts: nowHms(), text: noteText || `已进入${stageLabel(unit)}，正在执行…` };
              const collapsed = item.messages
                .filter((m) => m.type !== "confirm")
                .map((m) =>
                  m.type === "steps"
                    ? {
                        ...m,
                        live: false,
                        open: false,
                        title: m.live ? m.title.replace(/^正在运行/, "已完成").replace(/^已启动/, "已完成") : m.title,
                      }
                    : m,
                );
              return {
                ...item,
                status: "running",
                currentStage: unit,
                stageLogs: {
                  ...item.stageLogs,
                  [unit]: [...(item.stageLogs[unit] || []), initLog].slice(-60),
                },
                messages: [
                  ...collapsed,
                  {
                    type: "steps",
                    stage: unit,
                    title: stgObj ? `正在运行阶段 ${stgObj.num}（${stgObj.title}）` : `正在运行 ${unit}`,
                    open: true,
                    live: true,
                    logs: [initLog],
                  },
                ],
              };
            }

            if (uStatus === "passed") {
              const doneSet = item.stagesDone.includes(unit) ? item.stagesDone : [...item.stagesDone, unit];
              return {
                ...item,
                stagesDone: doneSet,
                messages: item.messages.map((m) =>
                  m.type === "steps" && m.stage === unit
                    ? { ...m, live: false, open: false, title: m.title.replace(/^正在运行/, "已完成") }
                    : m,
                ),
              };
            }

            if (uStatus === "paused_confirm") {
              return {
                ...item,
                currentStage: unit,
                status: "paused",
                messages: item.messages.map((m) => (m.type === "steps" ? { ...m, live: false } : m)),
              };
            }

            if (uStatus === "cancelled" || uStatus === "failed") {
              const logEntry = noteText ? { ts: nowHms(), text: noteText } : null;
              return {
                ...item,
                status: uStatus === "failed" ? "failed" : "paused",
                stageLogs: logEntry
                  ? { ...item.stageLogs, [unit]: [...(item.stageLogs[unit] || []), logEntry].slice(-60) }
                  : item.stageLogs,
                messages: item.messages.map((m) =>
                  m.type === "steps" && m.live
                    ? { ...m, live: false, logs: logEntry ? [...m.logs, logEntry].slice(-40) : m.logs }
                    : m,
                ),
              };
            }
          }

          if (evName === "unit_restarted" && typeof data.unit === "string") {
            const unit = data.unit as StageId;
            return {
              ...item,
              currentStage: unit,
              status: "running",
              stagesDone: item.stagesDone.filter((u) => u !== unit),
            };
          }

          if (evName === "discussion_epoch_reset") {
            return { ...item, discussionEpoch: null };
          }

          if (evName === "discussion_proposal_resolved" && typeof data.proposal_id === "string") {
            const pid = data.proposal_id;
            const nextStatus = data.status === "committed" ? ("committed" as const) : ("dismissed" as const);
            const execMode = typeof data.execution_mode === "string" ? data.execution_mode : undefined;
            return {
              ...item,
              discussionEpoch: nextStatus === "committed" ? null : item.discussionEpoch,
              messages: item.messages.map((m) =>
                m.type === "proposal" && m.proposal.proposal_id === pid
                  ? {
                      ...m,
                      committing: false,
                      proposal: { ...m.proposal, status: nextStatus },
                      executionNote:
                        nextStatus === "committed"
                          ? formatExecutionOutcome(execMode, m.proposal.target_unit)
                          : m.executionNote,
                    }
                  : m,
              ),
            };
          }

          if (evName === "log" && typeof data.message === "string") {
            const rawUnit = typeof data.unit === "string" ? data.unit.toUpperCase() : "";
            const targetUnit: StageId = STAGES.some((s) => s.id === rawUnit)
              ? (rawUnit as StageId)
              : item.currentStage;
            const tsRaw = typeof data.timestamp === "string" ? data.timestamp : "";
            const ts = tsRaw.length >= 19 ? tsRaw.slice(11, 19) : nowHms();
            const entry = { ts, text: data.message };
            return {
              ...item,
              stageLogs: {
                ...item.stageLogs,
                [targetUnit]: [...(item.stageLogs[targetUnit] || []), entry].slice(-80),
              },
              messages: item.messages.map((m) =>
                m.type === "steps" && m.live && m.stage === targetUnit
                  ? { ...m, logs: [...m.logs, entry].slice(-40) }
                  : m,
              ),
            };
          }

          if (evName === "status" && typeof data.status === "string") {
            return { ...item, status: data.status as WorkItem["status"] };
          }

          if (evName === "workflow_done") {
            return {
              ...item,
              status: data.cancelled ? "paused" : item.status === "running" ? "paused" : item.status,
              messages: item.messages.map((m) => (m.type === "steps" ? { ...m, live: false } : m)),
            };
          }

          return item;
        }),
      );
      },
      {
        onReconnect: () => {
          if (!cancelled) refreshBackendWorkspace(w.id).catch(() => {});
        },
      },
    );

    return () => {
      cancelled = true;
      if (telemetryRefreshTimerRef.current !== null) {
        window.clearTimeout(telemetryRefreshTimerRef.current);
        telemetryRefreshTimerRef.current = null;
      }
      unsub();
    };
  }, [activeWorkId, refreshBackendWorkspace]);

  const mutateActiveWork = useCallback((fn: (w: WorkItem) => WorkItem) => {
    setWorks((prev) => prev.map((w) => (w.id === activeWorkRef.current?.id ? fn(w) : w)));
  }, []);

  const advanceWorkById = useCallback(
    async (workId: string, reason: "manual" | "timeout") => {
      const target = worksRef.current.find((w) => w.id === workId);
      if (target && !target.isDemo) {
        const confirmMsg = target.messages.find((m) => m.type === "confirm");
        const stageToConfirm = confirmMsg && confirmMsg.type === "confirm" ? confirmMsg.stage : target.currentStage;
        try {
          await confirmWorkflowStage(target.id, stageToConfirm);
          setWorks((prev) => prev.map((w) => (w.id === workId ? advanceWorkStage(w, reason) : w)));
        } catch (err) {
          showToast(err instanceof Error ? err.message : "确认推进失败");
        }
        return;
      }
      setWorks((prev) => prev.map((w) => (w.id === workId ? advanceWorkStage(w, reason) : w)));
    },
    [showToast],
  );

  /* 1s stage duration and confirmation auto-advance timer. */
  useEffect(() => {
    const id = window.setInterval(() => {
      const cur = activeWorkRef.current;
      if (!cur) return;
      const shouldTickDur = cur.status === "running";
      const activeConfirm = cur.messages.find((m) => m.type === "confirm" && !m.paused);
      if (!shouldTickDur && !activeConfirm) return;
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
            if (cm.type === "confirm" && !cm.paused) {
              const rem = Math.max(0, cm.remainingSec - 1);
              if (rem <= 0 && w.isDemo) {
                timedOut = true;
              } else {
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
      const req =
        nextStatus === "paused"
          ? cancelWorkflow(cur.id)
          : runWorkflow(cur.id, cur.currentStage, cur.confirmMode);
      req
        .then(() => mutateActiveWork((w) => ({ ...w, status: nextStatus })))
        .catch((err) => showToast(err instanceof Error ? err.message : "切换运行状态失败"));
      return;
    }
    mutateActiveWork((w) => ({ ...w, status: nextStatus }));
  }, [mutateActiveWork, showToast]);

  const toggleStepCard = useCallback(
    (msgIdx: number) => {
      mutateActiveWork((w) => ({
        ...w,
        messages: w.messages.map((m, i) => (i === msgIdx && m.type === "steps" ? { ...m, open: !m.open } : m)),
      }));
    },
    [mutateActiveWork],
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
          if (!w.isDemo) {
            undoWorkspacePatch(w.id, rev.id)
              .then((res) => {
                if (!res.accepted) {
                  showToast(res.result?.message || "撤销失败：文件在修改后发生变化");
                  return;
                }
                refreshBackendWorkspace(w.id).catch(() => {});
                showToast("已撤销修改并恢复文件");
              })
              .catch((err) => showToast(err instanceof Error ? `撤销失败：${err.message}` : "撤销失败"));
            return;
          }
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
    [refreshBackendWorkspace, showToast, winState],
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
          if (!w.isDemo) {
            showToast(`正在使用模板「${atlasItem.title}」重绘「${fig.title}」…`);
            redoWorkspaceFigure(w.id, fig.id, {
              template_id: atlasItem.tplId,
              palette: atlasItem.palette,
            })
              .then(async (sandboxRes) => {
                if (!sandboxRes.accepted || !sandboxRes.sandbox_dir) {
                  throw new Error(sandboxRes.error || "模板渲染或质检未通过");
                }
                const adoptRes = await redoWorkspaceFigure(w.id, fig.id, {
                  adopt: true,
                  sandbox_dir: sandboxRes.sandbox_dir,
                  manual_reviewed: true,
                  caption: fig.caption || sandboxRes.caption || atlasItem.title,
                });
                if (!adoptRes.accepted) {
                  throw new Error(adoptRes.error || "采纳重绘图件失败");
                }
                await refreshBackendWorkspace(w.id);
                const bust = Date.now();
                const latestFig =
                  worksRef.current.find((wk) => wk.id === w.id)?.figures.find((f) => f.id === fig.id) || fig;
                const cleanUrl = latestFig.previewUrl ? latestFig.previewUrl.replace(/[?&]t=\d+/g, "") : undefined;
                const bustedUrl = cleanUrl
                  ? `${cleanUrl}${cleanUrl.includes("?") ? "&" : "?"}t=${bust}`
                  : undefined;
                if (bustedUrl) {
                  setWorks((prev) =>
                    prev.map((wk) =>
                      wk.id === w.id
                        ? {
                            ...wk,
                            figures: wk.figures.map((f) => (f.id === fig.id ? { ...f, previewUrl: bustedUrl } : f)),
                          }
                        : wk,
                    ),
                  );
                }
                winState.applyViewerPatches([
                  { figId: fig.id, tplId: atlasItem.tplId, palette: atlasItem.palette, previewUrl: bustedUrl },
                ]);
                showToast(`已重绘并保存快照：${fig.title}`);
              })
              .catch((err) => showToast(err instanceof Error ? `重绘失败：${err.message}` : "图件重绘失败"));
            return;
          }
          setWorks((prev) => prev.map((wk) => (wk.id === w.id ? applyAtlasRedraw(wk, fig.id, atlasItem) : wk)));
          winState.applyViewerPatches([{ figId: fig.id, tplId: atlasItem.tplId, palette: atlasItem.palette }]);
          showToast(`已重绘：${fig.title}`);
        },
      });
    },
    [refreshBackendWorkspace, showToast, winState],
  );

  const startNewModeling = useCallback(async () => {
    const workName = newWorkName.trim() || "2026 新建建模任务";
    const realFiles = draftUploads.map((d) => d.file).filter((f): f is File => Boolean(f));
    const chosenOutDir = newOutputDir.trim() || settings.defaultOutputDir;
    try {
      const meta = await createWorkspace({
        name: workName,
        contest: newContest,
        confirmMode: newConfirmMode,
        outputDir: chosenOutDir,
        files: realFiles,
      });
      backendOnlineRef.current = true;
      const created = workspaceMetaToWorkItem(meta);
      setWorks((prev) => [created, ...prev.filter((w) => !w.isDemo)]);
      setActiveWorkId(created.id);
      setDraftUploads([]);
      setNewWorkName("");
      setView("workbench");
      showToast(`已创建工作区：${created.name}`);
      return;
    } catch (err) {
      if (err instanceof ApiHttpError || backendOnlineRef.current) {
        const msg = err instanceof Error ? err.message : "创建工作区失败";
        showToast(`创建失败：${msg}`);
        return;
      }
      /* Only allow local offline demo fallback when backend is completely unreachable. */
    }
    const localWork = createLocalFallbackWork({
      workName,
      contestId: newContest,
      confirmMode: newConfirmMode,
      outputDir: chosenOutDir,
      draftUploads,
      palette: atlasPalette,
    });
    setWorks((prev) => [localWork, ...prev]);
    setActiveWorkId(localWork.id);
    setView("workbench");
  }, [atlasPalette, draftUploads, newConfirmMode, newContest, newOutputDir, newWorkName, settings.defaultOutputDir, showToast]);

  const openFileLocation = useCallback(
    (path: string, projectId?: string) => {
      const targetWork = projectId ? worksRef.current.find((w) => w.id === projectId) : activeWorkRef.current;
      if (targetWork && !targetWork.isDemo) {
        revealFileLocation({ projectId: targetWork.id, path }).catch(() => {
          if (navigator.clipboard?.writeText) navigator.clipboard.writeText(path).catch(() => {});
          showToast("无法打开文件位置，已复制路径");
        });
        return;
      }
      if (navigator.clipboard?.writeText) navigator.clipboard.writeText(path).catch(() => {});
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
    composerBusy: discussion.composerBusy,
    composerStatus: discussion.composerStatus,
    sendComposerMessage: discussion.sendComposerMessage,
    stopComposerGeneration: discussion.stopComposerGeneration,
    commitProposal: discussion.commitProposal,
    resetDiscussion: discussion.resetDiscussion,
    toggleConfirmCountdownPause: discussion.toggleConfirmCountdownPause,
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
