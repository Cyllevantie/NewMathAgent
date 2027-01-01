import { recordActivity } from "../design/activityStore";
/* Central Studio context combining workspace sync, timers, layout, composer, settings, and floating windows. */

import React, { createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { workspaceMetaToWorkItem } from "../api/adapters";
import {
  ApiHttpError,
  cancelWorkflow,
  confirmWorkflowStage,
  createWorkspace,
  deleteWorkspace,
  importWorkspaceZip,
  revealFileLocation,
  runWorkflow,
  saveWorkspaceModelProfile,
  undoWorkspacePatch,
  validateModelProfile,
  type ModelCardSavePayload,
} from "../api/client";
import { regenerateFigureVersion } from "../api/figuresApi";
import { BUILTIN_ATLAS_TEMPLATES } from "../data/atlasCatalog";
import { LIVE_LOG_POOL, THEMES } from "../data/constants";
import { createSeedWorks } from "../data/seedWorks";
import { readSessionUi, uiKey, useSessionUi, writeSessionUi } from "../hooks/useSessionUi";
import { draftValidators } from "../lib/newSessionDraft";
import { readStudioLocation, studioLocationHash, type StudioLocation } from "../lib/studioNavigation";
import { nowHms } from "../lib/format";
import { runThemeMaskTransition, type ThemeOrigin } from "../lib/themeMask";
import type {
  AsideTabId,
  AtlasTemplate,
  ChatMessage,
  ComposerQuote,
  ComposerRegion,
  ComposerSlot,
  ConfirmChatMessage,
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
  ModelCardItem,
  ModelSettings,
  NavItemId,
  OpenViewerSpec,
  PaletteId,
  RouteSlot,
  StageId,
  SystemUpdateApplyResult,
  SystemUpdateStatus,
  TextReviseDraft,
  ThemeId,
  ViewerWindow,
  ViewId,
  WorkItem,
} from "../types/studio";
import { computeElapsedSeconds, StudioClockProvider } from "./StudioClockContext";
import { useDiscussionActions } from "./useDiscussionActions";
import { useSettingsState } from "./useSettingsState";
import { useUpdateState } from "./useUpdateState";
import { useWindowsState } from "./useWindowsState";
import { useWorkspaceSync } from "./useWorkspaceSync";
import {
  addTokensToWork,
  advanceWorkStage,
  applyAtlasRedraw,
  applyRevisionUndo,
  createLocalFallbackWork,
  type ViewerPatch,
} from "./workActions";

export type { OpenViewerSpec } from "../types/studio";

export interface StudioContextValue {
  view: ViewId;
  setView: (v: ViewId, workId?: string) => void;
  settingsOpen: boolean;
  openSettings: () => void;
  closeSettings: () => void;
  theme: ThemeId;
  setTheme: (id: ThemeId, origin?: ThemeOrigin) => void;
  works: WorkItem[];
  workspaceListStatus: "loading" | "ready" | "error";
  lastWorkspaceSync: number;
  retryWorkspaceList: () => void;
  openDemoWorks: () => void;
  workspaceDetailStatus: "loading" | "ready" | "error";
  activeWork: WorkItem;
  activeWorkId: string;
  selectWork: (id: string) => void;
  askDeleteWork: (id: string, onDeleted?: () => void) => void;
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
  activeModelSettings: ModelSettings;
  activeWorkspaceHasOverride: boolean;
  activeWorkspaceProfileLoaded: boolean;
  refreshWorkspaceModelProfile: (projectId: string) => Promise<unknown>;
  saveWorkspaceSettings: (
    projectId: string,
    payload: {
      defaultOutputDir: string;
      defaultContest: string;
      defaultConfirmMode: ConfirmMode;
      modelSettings: ModelSettings;
      apiKey?: string;
      routeApiKeys?: Partial<Record<RouteSlot, string>> & Record<string, string | undefined>;
      extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string };
    },
    options?: { closeModal?: boolean; successToast?: string },
  ) => Promise<boolean>;
  modelCards: ModelCardItem[];
  refreshModelCards: () => Promise<void>;
  createModelCard: (payload: ModelCardSavePayload) => Promise<ModelCardItem | null>;
  updateModelCard: (cardId: string, payload: ModelCardSavePayload) => Promise<ModelCardItem | null>;
  removeModelCard: (cardId: string) => Promise<boolean>;
  recommendedUnitEfforts: Record<StageId, EffortLevel>;
  recommendedRoleEfforts: Record<string, EffortLevel>;
  saveAllSettings: (
    payload: {
      defaultOutputDir: string;
      defaultContest: string;
      defaultConfirmMode: ConfirmMode;
      modelSettings: ModelSettings;
      apiKey?: string;
      routeApiKeys?: Partial<Record<RouteSlot, string>> & Record<string, string | undefined>;
      extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string };
    },
    options?: { closeModal?: boolean; successToast?: string; saveModel?: boolean; saveDefaults?: boolean },
  ) => Promise<boolean>;
  updateStatus: SystemUpdateStatus | null;
  updateChecking: boolean;
  updateCheckError: string;
  lastSuccessfulUpdateCheck: string;
  updateApplying: boolean;
  updateApplyResult: SystemUpdateApplyResult | null;
  updateApplyError: string;
  checkForUpdates: (opts?: { force?: boolean; silent?: boolean }) => Promise<SystemUpdateStatus | null>;
  applySystemUpdateNow: () => Promise<SystemUpdateApplyResult | null>;
  clearUpdateResult: () => void;
  navOrder: NavItemId[];
  reorderNav: (fromId: NavItemId, toId: NavItemId) => void;
  sidebarWidth: number;
  setSidebarWidth: (w: number, persist?: boolean) => void;
  asideTabOrder: AsideTabId[];
  reorderAsideTab: (fromId: AsideTabId, toId: AsideTabId) => void;
  asideCollapsed: boolean;
  detailsOpen: boolean;
  setDetailsOpen: (open: boolean) => void;
  toggleAsideCollapsed: () => void;
  expandAsideTab: (tabId: AsideTabId) => void;
  setAsideTab: (tabId: AsideTabId) => void;
  chatPaneWidth: number;
  setChatPaneWidth: (w: number, persist?: boolean) => void;
  focusStage: (stageId: StageId) => void;
  popStageId: StageId | null;
  clearPopStage: () => void;
  toggleWorkRun: () => void;
  rerunStage: (stageId: StageId) => void;
  advanceToNextStage: (reason: "manual" | "timeout") => void;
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
  draftText: string;
  setDraftText: (next: string | ((prev: string) => string)) => void;
  workRunBusy: boolean;
  composerStatus: { tone: "" | "thinking" | "done"; text: string };
  sendComposerMessage: (text: string) => void;
  retryUserMessage: (clientMsgId: string) => void;
  stopComposerGeneration: () => void;
  clearComposerDraft: (sentPinIds?: Set<string>) => void;
  appendWorkChatMessages: (workId: string, msgs: ChatMessage[]) => void;
  commitProposal: (proposalId: string, approved: boolean) => Promise<void>;
  resetDiscussion: () => Promise<void>;
  toggleConfirmCountdownPause: (pause: boolean) => Promise<void>;
  expandedRevIds: Record<string, boolean>;
  toggleRevExpanded: (revId: string) => void;
  askUndoRevision: (revId: string, sourceWork?: WorkItem) => void;
  askRedrawFigureWithAtlas: (figId: string, atlasItem: DragItem) => void;
  viewerWindows: ViewerWindow[];
  detachedPanels: Partial<Record<DetachablePanelId, DetachedPanel>>;
  allocateWinZ: () => number;
  openViewer: (spec: OpenViewerSpec) => void;
  openFileViewer: (file: FileItem, sourceWork?: WorkItem) => void;
  openFigureViewer: (fig: FigureItem, sourceWork?: WorkItem) => void;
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
  applyViewerPatches: (patches: ViewerPatch[]) => void;
  draftUploads: DraftUploadItem[];
  setDraftUploads: React.Dispatch<React.SetStateAction<DraftUploadItem[]>>;
  newWorkName: string;
  setNewWorkName: (v: string) => void;
  newTeamNumber: string;
  setNewTeamNumber: (v: string) => void;
  newContest: string;
  setNewContest: (v: string) => void;
  newOutputDir: string;
  setNewOutputDir: (v: string) => void;
  newConfirmMode: ConfirmMode;
  setNewConfirmMode: (v: ConfirmMode) => void;
  startNewModeling: (
    customModelConfig?: {
      modelSettings: ModelSettings;
      apiKey?: string;
      routeApiKeys?: Partial<Record<RouteSlot, string>> & Record<string, string | undefined>;
      extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string };
    } | null,
    latexPackages?: string[],
  ) => Promise<boolean>;
  confirmDialog: ConfirmDialogSpec | null;
  askConfirm: (spec: ConfirmDialogSpec) => void;
  closeConfirm: () => void;
  dirPickerSeed: string;
  dirPickerTarget: "new" | "settings" | "runtime" | null;
  openDirPicker: (target: "new" | "settings" | "runtime", onPick?: (dir: string) => void, seed?: string) => void;
  closeDirPicker: () => void;
  pickDirectory: (dir: string) => void;
  textReviseDraft: TextReviseDraft | null;
  openTextRevise: (draft: TextReviseDraft) => void;
  closeTextRevise: () => void;
  toastMessage: string | null;
  showToast: (msg: string) => void;
  refreshBackendWorkspace: (projectId: string) => Promise<void>;
  refreshWorkspaceReview: (projectId: string) => Promise<void>;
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
  view: "nma_studio_view_v1",
  activeWorkId: "nma_studio_active_work_v1",
};

const VALID_VIEWS: ViewId[] = ["workbench", "new-chat", "portfolio", "atlas", "figure-workbench", "about"];
const NAV_ORDER: NavItemId[] = ["new-chat", "portfolio", "atlas", "figure-workbench", "about"];
const ASIDE_ORDER: AsideTabId[] = ["stage-detail", "figures", "files", "revisions"];
const validNavOrder = (value: unknown) => isOrder(value, NAV_ORDER);
const validAsideOrder = (value: unknown) => isOrder(value, ASIDE_ORDER);

function isOrder(value: unknown, items: readonly string[]): boolean {
  return Array.isArray(value) && value.length === items.length && items.every((item) => value.includes(item));
}

function rememberWorkspaceLocation(location: StudioLocation): void {
  if (location.view === "workbench" && location.workId && (location.stage || location.panel || location.aside)) {
    writeSessionUi(uiKey("work", location.workId, "location"), studioLocationHash({ ...location, fileId: undefined }));
  }
}

function lastWorkspaceLocation(workId: string): StudioLocation | null {
  return readStudioLocation(readSessionUi(uiKey("work", workId, "location"), ""));
}

function readInitialView(): ViewId {
  try {
    const saved = localStorage.getItem(KEYS.view) as ViewId | null;
    if (saved && VALID_VIEWS.includes(saved)) return saved;
  } catch {
    /* ignore */
  }
  return "workbench";
}

function readInitialActiveWorkId(): string {
  try {
    const saved = localStorage.getItem(KEYS.activeWorkId);
    if (saved && saved.trim() && !saved.trim().startsWith("work-")) return saved.trim();
    const wbKey = localStorage.getItem("nma_wb_active_key_v1") || "";
    if (wbKey.startsWith("work:")) {
      const wid = wbKey.split(":")[1];
      if (wid && !wid.startsWith("work-")) return wid;
    }
  } catch {
    /* ignore */
  }
  return "";
}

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

const NO_WORK: WorkItem = { ...createSeedWorks()[0], id: "", name: "", status: "created", isDemo: true, files: [], figures: [], messages: [] };

function composerTextKey(workId: string): string {
  return "nma-composer-text:" + workId;
}

function readComposerText(workId: string): string {
  try { return localStorage.getItem(composerTextKey(workId)) || ""; }
  catch { return ""; }
}

export function StudioProvider({ children }: { children: React.ReactNode }) {
  const [requestedLocation, setRequestedLocation] = useState(() => readStudioLocation(window.location.hash));
  const [view, setViewState] = useState<ViewId>(() => requestedLocation?.view || readInitialView());
  useEffect(() => {
    try {
      localStorage.setItem(KEYS.view, view);
    } catch {
      /* ignore */
    }
  }, [view]);
  const [theme, setThemeState] = useState<ThemeId>(readInitialTheme);
  const [works, setWorks] = useState<WorkItem[]>([]);
  const [activeWorkId, setActiveWorkId] = useState<string>(() => requestedLocation?.workId || readInitialActiveWorkId());
  const currentWorkId = useRef(activeWorkId);
  currentWorkId.current = activeWorkId;
  const routeViewerRef = useRef("");
  const writeLocation = useCallback((location: StudioLocation, replace = false) => {
    rememberWorkspaceLocation(location);
    const hash = studioLocationHash(location);
    if (window.location.hash === hash) return;
    if (replace) window.history.replaceState(null, "", hash);
    else window.history.pushState(null, "", hash);
  }, []);
  const setView = useCallback((nextView: ViewId, workId = currentWorkId.current) => {
    setViewState(nextView);
    const current = readStudioLocation(window.location.hash);
    if (current?.view === nextView && current.workId === workId) return;
    const location = nextView === "workbench" ? lastWorkspaceLocation(workId) : null;
    setRequestedLocation(location);
    writeLocation(location || { view: nextView, workId });
  }, [writeLocation]);
  useEffect(() => {
    if (!readStudioLocation(window.location.hash)) writeLocation({ view, workId: activeWorkId }, true);
    else if (activeWorkId && !requestedLocation) {
      const location = readStudioLocation(window.location.hash);
      if (location && !location.workId) writeLocation({ ...location, workId: activeWorkId }, true);
    }
  }, [view, activeWorkId, requestedLocation, writeLocation]);
  useEffect(() => {
    if (activeWorkId && !activeWorkId.startsWith("work-")) {
      try {
        localStorage.setItem(KEYS.activeWorkId, activeWorkId);
      } catch {
        /* ignore */
      }
    }
  }, [activeWorkId]);
  const [portfolioFilter, setPortfolioFilter] = useState("all");
  const [portfolioSearch, setPortfolioSearch] = useState("");
  const [atlasPalette, setAtlasPalette] = useState<PaletteId>("blue");
  const [atlasSearch, setAtlasSearch] = useState("");

  const [navOrder, setNavOrder] = useSessionUi(uiKey("nav-order"), NAV_ORDER, validNavOrder);
  const [sidebarWidth, setSidebarWidthState] = useState<number>(() => readStoredNum(KEYS.sidebarWidth, 262));
  const [asideTabOrder, setAsideTabOrder] = useSessionUi(uiKey("aside-order"), ASIDE_ORDER, validAsideOrder);
  const [asideCollapsed, setAsideCollapsed] = useState<boolean>(() => {
    try {
      return localStorage.getItem(KEYS.asideCollapsed) === "1";
    } catch {
      return false;
    }
  });
  const [chatPaneWidth, setChatPaneWidthState] = useState<number>(() => readStoredNum(KEYS.chatWidth, 420));
  const [detailsOpen, setDetailsOpenState] = useState(() => requestedLocation?.aside === "open" ||
    (requestedLocation?.aside !== "closed" && Boolean(requestedLocation?.stage || requestedLocation?.panel)));
  const applyAsideOpen = useCallback((open: boolean) => {
    setAsideCollapsed(!open);
    setDetailsOpenState(open);
    try { localStorage.setItem(KEYS.asideCollapsed, open ? "0" : "1"); }
    catch { /* legacy desktop preference is optional */ }
  }, []);
  const setDetailsOpen = useCallback((open: boolean) => {
    applyAsideOpen(open);
    const route = readStudioLocation(window.location.hash);
    if (route?.view === "workbench") writeLocation({ ...route, aside: open ? "open" : "closed" }, true);
  }, [applyAsideOpen, writeLocation]);
  const [popStageId, setPopStageId] = useState<StageId | null>(null);

  const [composerQuotes, setComposerQuotes] = useState<ComposerQuote[]>([]);
  const [composerRegions, setComposerRegions] = useState<ComposerRegion[]>([]);
  const [composerSlots, setComposerSlots] = useState<ComposerSlot[]>([]);
  const [draftTextState, setDraftTextState] = useState(() => readComposerText(activeWorkId));
  const draftTextRef = useRef(draftTextState);
  const draftText = draftTextState;
  const setDraftText = useCallback((next: string | ((prev: string) => string)) => {
    const value = typeof next === "function" ? next(draftTextRef.current) : next;
    draftTextRef.current = value;
    setDraftTextState(value);
  }, []);
  const [pendingWorkRuns, setPendingWorkRuns] = useState<ReadonlySet<string>>(() => new Set());
  const runToggleInFlightRef = useRef<Set<string>>(new Set());
  const startingInFlightRef = useRef(false);
  const undoInFlight = useRef(new Set<string>());

  const [expandedRevIds, setExpandedRevIds] = useState<Record<string, boolean>>({});
  const [draftUploads, setDraftUploads] = useState<DraftUploadItem[]>([]);
  const [newWorkName, setNewWorkName] = useSessionUi(uiKey("new-session", "name"), "");
  const [newTeamNumber, setNewTeamNumber] = useSessionUi(uiKey("new-session", "team"), "");
  const [draftContest, setDraftContest] = useSessionUi<string | null>(uiKey("new-session", "contest"), null, draftValidators.contest);
  const [draftOutputDir, setDraftOutputDir] = useSessionUi<string | null>(uiKey("new-session", "output"), null, draftValidators.output);
  const [draftConfirmMode, setDraftConfirmMode] = useSessionUi<ConfirmMode | null>(uiKey("new-session", "confirm-mode"), null, draftValidators.confirmMode);

  const [confirmDialog, setConfirmDialog] = useState<ConfirmDialogSpec | null>(null);
  const [dirPickerSeed, setDirPickerSeed] = useState("");
  const [dirPickerTarget, setDirPickerTarget] = useState<"new" | "settings" | "runtime" | null>(null);
  const [textReviseDraft, setTextReviseDraft] = useState<TextReviseDraft | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const toastTimerRef = useRef<number | null>(null);
  const suppressNextClickRef = useRef(false);
  const suppressTimerRef = useRef<number | null>(null);

  const activeWork = useMemo<WorkItem>(() => works.find((w) => w.id === activeWorkId) || works[0] || NO_WORK, [works, activeWorkId]);
  const workRunBusy = pendingWorkRuns.has(activeWork.id);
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
  type WorkspaceDraftBundle = {
    quotes: ComposerQuote[];
    regions: ComposerRegion[];
    slots: ComposerSlot[];
    text: string;
  };
  const composerDraftsByWorkRef = useRef<Map<string, WorkspaceDraftBundle>>(new Map());
  const getComposerRegionsForWork = useCallback((workId: string): ComposerRegion[] => {
    if (!workId || workId === activeWorkRef.current?.id) {
      return composerRegionsRef.current;
    }
    return composerDraftsByWorkRef.current.get(workId)?.regions || [];
  }, []);
  const updateComposerRegionsForWork = useCallback(
    (workId: string | undefined, updater: (prev: ComposerRegion[]) => ComposerRegion[]) => {
      if (!workId || workId === activeWorkRef.current?.id) {
        setComposerRegions(updater);
        return;
      }
      const existing = composerDraftsByWorkRef.current.get(workId);
      const nextRegions = updater(existing ? existing.regions : []);
      composerDraftsByWorkRef.current.set(workId, {
        quotes: existing ? existing.quotes : [],
        regions: nextRegions,
        slots: existing ? existing.slots : [],
        text: existing ? existing.text : readComposerText(workId),
      });
    },
    [],
  );
  const prevWorkIdRef = useRef<string>(activeWorkId);
  useEffect(() => {
    composerQuotesRef.current = composerQuotes;
    composerRegionsRef.current = composerRegions;
    composerSlotsRef.current = composerSlots;
  }, [composerQuotes, composerRegions, composerSlots]);

  // Switch drafts synchronously before paint in useLayoutEffect so consumers never paint
  // one frame of workspace B with workspace A's quotes/pins/draft text without render-phase setState.
  useLayoutEffect(() => {
    if (prevWorkIdRef.current === activeWorkId) return;
    const prevId = prevWorkIdRef.current;
    prevWorkIdRef.current = activeWorkId;
    composerDraftsByWorkRef.current.set(prevId, {
      quotes: composerQuotesRef.current,
      regions: composerRegionsRef.current,
      slots: composerSlotsRef.current,
      text: draftTextRef.current,
    });
    const nextDraft = composerDraftsByWorkRef.current.get(activeWorkId);
    const nextText = nextDraft?.text ?? readComposerText(activeWorkId);
    draftTextRef.current = nextText;
    setComposerQuotes(nextDraft ? nextDraft.quotes : []);
    setComposerRegions(nextDraft ? nextDraft.regions : []);
    setComposerSlots(nextDraft ? nextDraft.slots : []);
    setDraftTextState(nextText);
  }, [activeWorkId]);

  useEffect(() => {
    if (!activeWorkId) return;
    try {
      if (draftText) localStorage.setItem(composerTextKey(activeWorkId), draftText);
      else localStorage.removeItem(composerTextKey(activeWorkId));
    } catch { /* Browser storage can be unavailable in a private session. */ }
  }, [activeWorkId, draftText]);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current !== null) window.clearTimeout(toastTimerRef.current);
      if (suppressTimerRef.current !== null) window.clearTimeout(suppressTimerRef.current);
    };
  }, []);

  const showToast = useCallback((msg: string) => {
    recordActivity(msg);
    setToastMessage(msg);
    if (toastTimerRef.current) window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToastMessage(null), 4200);
  }, []);

  const armSuppressClick = useCallback(() => {
    suppressNextClickRef.current = true;
    if (suppressTimerRef.current) window.clearTimeout(suppressTimerRef.current);
    suppressTimerRef.current = window.setTimeout(() => {
      suppressNextClickRef.current = false;
    }, 60);
  }, []);

  const settings = useSettingsState(showToast);
  const updater = useUpdateState(showToast);
  const newContest = draftContest ?? settings.defaultContest;
  const newOutputDir = draftOutputDir ?? settings.defaultOutputDir;
  const newConfirmMode = draftConfirmMode ?? settings.defaultConfirmMode;
  const setNewOutputDirTracked = setDraftOutputDir;

  const winState = useWindowsState({
    view,
    activeWorkRef,
    atlasPalette,
    setWorks,
    setView,
    composerRegionsRef,
    setComposerRegions,
    getComposerRegionsForWork,
    updateComposerRegionsForWork,
    showToast,
  });

  /* Apply the DOM theme snapshot without any element transitions so all surfaces change together.
     Avoid forced synchronous reflow (`offsetHeight`) here: View Transitions captures the new frame after DOM updates. */
  const { openFileViewer: openFileWindow, closeViewer: closeWindow } = winState;
  const openFileViewer = useCallback((file: FileItem, work = activeWorkRef.current) => {
    openFileWindow(file, work);
    if (view !== "workbench" || work.id !== activeWorkRef.current.id) return;
    routeViewerRef.current = "file-" + work.id + "-" + file.id;
    const openAside = window.matchMedia("(max-width: 959px)").matches ? detailsOpen : !asideCollapsed;
    writeLocation({
      view, workId: work.id, stage: work.focusedStage, panel: work.asideTab,
      fileId: file.id, aside: openAside ? "open" : "closed",
    });
  }, [view, openFileWindow, writeLocation, asideCollapsed, detailsOpen]);
  const closeViewer = useCallback((id: string) => {
    closeWindow(id);
    if (routeViewerRef.current !== id) return;
    routeViewerRef.current = "";
    const location = readStudioLocation(window.location.hash);
    if (location?.fileId) writeLocation({ ...location, fileId: undefined }, true);
  }, [closeWindow, writeLocation]);

  useEffect(() => {
    const handleBack = () => {
      const next = readStudioLocation(window.location.hash) || { view: "workbench" as const, workId: currentWorkId.current };
      const viewerId = next.fileId ? "file-" + next.workId + "-" + next.fileId : "";
      if (routeViewerRef.current && routeViewerRef.current !== viewerId) closeWindow(routeViewerRef.current);
      routeViewerRef.current = "";
      if (next.workId) setActiveWorkId(next.workId);
      setViewState(next.view);
      setRequestedLocation(next);
    };
    window.addEventListener("popstate", handleBack);
    return () => window.removeEventListener("popstate", handleBack);
  }, [closeWindow]);

  const applyThemeNow = useCallback((valid: ThemeId) => {
    const root = document.documentElement;
    root.classList.add("theme-switching");
    root.setAttribute("data-theme", valid);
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

  /* Switch theme: reveal the new theme through a circular mask expanding from the click point (View Transitions),
     or snap directly when the browser lacks support / the user prefers reduced motion. */
  const setTheme = useCallback(
    (id: ThemeId, origin?: ThemeOrigin) => {
      const valid = THEMES.some((t) => t.id === id) ? id : "ivory";
      const started = runThemeMaskTransition(origin, () => applyThemeNow(valid));
      if (!started) applyThemeNow(valid);
    },
    [applyThemeNow],
  );

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  const getChatSubagentConfig = useCallback(
    (w?: WorkItem | null) => {
      const entry = w && !w.isDemo ? settings.workspaceProfiles[w.id] : undefined;
      const ms = entry?.hasOverride ? entry.settings : settings.modelSettingsRef.current;
      const defaultModel = ms.chatSubagentModel || ms.primaryModel;
      const defaultEffort = ms.chatSubagentEffort || "medium";
      return {
        defaultModel,
        defaultEffort,
        model: (w && w.chatModelOverride) || defaultModel,
        effort: (w && w.chatEffortOverride) || defaultEffort,
      };
    },
    [settings.modelSettingsRef, settings.workspaceProfiles],
  );

  const handleOpEventRef = useRef<(workId: string, eventName: string, data: Record<string, unknown>) => void>(() => {});

  const activeBackendWorkId = activeWork && !activeWork.isDemo ? activeWork.id : "";

  useEffect(() => {
    if (!activeBackendWorkId) return;
    void settings.refreshWorkspaceModelProfile(activeBackendWorkId);
  }, [activeBackendWorkId, settings.refreshWorkspaceModelProfile]);

  const activeWorkspaceProfileEntry = activeBackendWorkId
    ? settings.workspaceProfiles[activeBackendWorkId]
    : undefined;
  const activeModelSettings =
    activeWorkspaceProfileEntry?.hasOverride ? activeWorkspaceProfileEntry.settings : settings.modelSettings;
  const activeWorkspaceHasOverride = Boolean(activeWorkspaceProfileEntry?.hasOverride);
  const activeWorkspaceProfileLoaded = !activeBackendWorkId || Boolean(activeWorkspaceProfileEntry);

  useEffect(() => {
    if (!activeBackendWorkId) return;
    try {
      localStorage.setItem(KEYS.activeWorkId, activeBackendWorkId);
    } catch {
      /* ignore */
    }
  }, [activeBackendWorkId]);

  const {
    refreshBackendWorkspace, refreshWorkspaceReview, backendOnlineRef, workspaceListStatus, lastWorkspaceSync, retryWorkspaceList, detailStatusByWork,
  } = useWorkspaceSync({
    activeWorkId,
    activeBackendWorkId,
    activeWorkRef,
    worksRef,
    setWorks,
    setActiveWorkId,
    onOperationEventRef: handleOpEventRef,
  });

  const workspaceDetailStatus = activeWork.isDemo ? "ready" : detailStatusByWork[activeWork.id] || "loading";
  const openDemoWorks = useCallback(() => {
    const samples = createSeedWorks();
    setWorks((prev) => prev.length ? prev : samples);
    setActiveWorkId(samples[0].id);
    setView("workbench", samples[0].id);
  }, [setView]);

  useLayoutEffect(() => {
    const requested = requestedLocation;
    if (!requested || requested.view !== "workbench" || !activeWork.id) return;
    if (requested.workId && requested.workId !== activeWork.id) {
      if (workspaceListStatus === "ready" && !works.some((work) => work.id === requested.workId)) {
        setRequestedLocation(null);
        writeLocation({ view: "workbench", workId: activeWork.id }, true);
        showToast("链接对应的作品已不可用");
      }
      return;
    }
    if (requested.aside || requested.stage || requested.panel) applyAsideOpen(requested.aside !== "closed");
    const stage = requested.stage || activeWork.focusedStage;
    const panel = requested.panel || (requested.stage ? "stage-detail" : activeWork.asideTab);
    if (stage !== activeWork.focusedStage || panel !== activeWork.asideTab) {
      setWorks((prev) => prev.map((work) => work.id === activeWork.id ? {
        ...work, focusedStage: stage, asideTab: panel,
      } : work));
    }
    rememberWorkspaceLocation({ ...requested, workId: activeWork.id, stage, panel });
    if (requested.fileId && workspaceDetailStatus === "loading") return;
    if (requested.fileId) {
      const file = activeWork.files.find((entry) => entry.id === requested.fileId);
      if (file) {
        const id = "file-" + activeWork.id + "-" + file.id;
        if (!winState.viewerWindowsRef.current.some((window) => window.id === id)) openFileWindow(file, activeWork);
        routeViewerRef.current = id;
      } else showToast("链接对应的文件暂不可用");
    }
    setRequestedLocation(null);
  }, [requestedLocation, activeWork, works, workspaceListStatus, workspaceDetailStatus, writeLocation, showToast, openFileWindow, applyAsideOpen, winState.viewerWindowsRef]);

  useEffect(() => {
    if (view !== "workbench" || requestedLocation || !activeWork.id || activeWork.id !== activeWorkId) return;
    const route = readStudioLocation(window.location.hash);
    if (route?.view !== view || route.workId !== activeWork.id) return;
    const open = window.matchMedia("(max-width: 959px)").matches ? detailsOpen : !asideCollapsed;
    writeLocation({
      ...route,
      stage: activeWork.focusedStage,
      panel: activeWork.asideTab,
      aside: open ? "open" : "closed",
    }, true);
  }, [view, requestedLocation, activeWorkId, activeWork.id, activeWork.focusedStage, activeWork.asideTab, detailsOpen, asideCollapsed, writeLocation]);

  const discussion = useDiscussionActions({
    activeWorkId: activeWork.id,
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
  useEffect(() => {
    handleOpEventRef.current = discussion.handleOperationEvent;
  }, [discussion.handleOperationEvent]);

  const mutateActiveWork = useCallback((fn: (w: WorkItem) => WorkItem) => {
    setWorks((prev) => prev.map((w) => (w.id === activeWorkRef.current?.id ? fn(w) : w)));
  }, []);

  const clearComposerDraft = useCallback(
    (sentPinIds?: Set<string>) => {
      if (sentPinIds && sentPinIds.size > 0) {
        winState.clearSentPins(sentPinIds);
      }
      setComposerQuotes([]);
      setComposerRegions([]);
      setComposerSlots([]);
    },
    [winState],
  );

  const appendWorkChatMessages = useCallback((workId: string, msgs: ChatMessage[]) => {
    if (!msgs.length) return;
    setWorks((prev) =>
      prev.map((w) => (w.id === workId ? { ...w, messages: [...w.messages, ...msgs] } : w)),
    );
  }, []);

  const activeConfirmMsg = useMemo(
    () => activeWork.messages.find((m): m is ConfirmChatMessage => m.type === "confirm") || null,
    [activeWork.messages],
  );
  const activeStageBaseSec = activeWork.stageDurations[activeWork.currentStage] || 0;

  // Track running start timestamp for built-in demo workspaces in a ref (zero re-renders)
  // so pausing/advancing a demo work preserves its elapsed duration without 1s setWorks ticks.
  const demoStageRunStartRef = useRef<{ key: string; startedAtMs: number }>({ key: "", startedAtMs: 0 });
  const demoStageRunKey =
    activeWork.isDemo && activeWork.status === "running"
      ? `${activeWork.id}|${activeWork.currentStage}|${activeStageBaseSec}`
      : "";
  if (demoStageRunStartRef.current.key !== demoStageRunKey) {
    demoStageRunStartRef.current = { key: demoStageRunKey, startedAtMs: Date.now() };
  }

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
      setWorks((prev) =>
        prev.map((w) => {
          if (w.id !== workId) return w;
          const withElapsed =
            w.status === "running" && demoStageRunStartRef.current.startedAtMs > 0
              ? {
                  ...w,
                  stageDurations: {
                    ...w.stageDurations,
                    [w.currentStage]:
                      (w.stageDurations[w.currentStage] || 0) +
                      computeElapsedSeconds(Date.now(), demoStageRunStartRef.current.startedAtMs),
                  },
                }
              : w;
          return advanceWorkStage(withElapsed, reason);
        }),
      );
    },
    [showToast],
  );

  const handleDemoConfirmTimeout = useCallback(
    (workId: string) => {
      void advanceWorkById(workId, "timeout");
    },
    [advanceWorkById],
  );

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
    setView("workbench", id);
  }, [setView]);

  const deleting = useRef(new Set<string>());
  const askDeleteWork = useCallback(
    (workId: string, onDeleted?: () => void) => {
      if (deleting.current.has(workId)) return;
      const target = worksRef.current.find((w) => w.id === workId);
      if (!target) return;
      setConfirmDialog({
        title: "确认删除该作品工作区？",
        danger: true,
        body: target.isDemo
          ? "将从当前演示列表中移除此作品。"
          : "将删除此工作区目录、产物与记录。此操作不可撤销。",
        highlight: target.name + " · " + target.currentStage,
        okText: "确认删除",
        onConfirm: () => {
          if (deleting.current.has(workId)) return;
          const finalizeRemoval = () => {
            composerDraftsByWorkRef.current.delete(workId);
            winState.closeProjectViewers(workId);
            const remaining = worksRef.current.filter((w) => w.id !== workId);
            setWorks((previous) => previous.filter((work) => work.id !== workId));
            if (activeWorkRef.current?.id === workId) {
              const nextId = remaining[0]?.id || "";
              setActiveWorkId(nextId);
              const location = readStudioLocation(window.location.hash);
              if (location?.workId === workId) {
                setRequestedLocation(null);
                writeLocation({ view: location.view, workId: nextId }, true);
              }
              if (!nextId) {
                try {
                  localStorage.removeItem(KEYS.activeWorkId);
                } catch {
                  /* ignore */
                }
              }
            }
            showToast(`已删除工作区：${target.name}`);
            onDeleted?.();
          };

          if (target.isDemo) {
            finalizeRemoval();
            return;
          }
          deleting.current.add(workId);
          deleteWorkspace(workId)
            .then(finalizeRemoval)
            .catch((err) => showToast(err instanceof Error ? `删除失败：${err.message}` : "删除工作区失败"))
            .finally(() => deleting.current.delete(workId));
        },
      });
    },
    [showToast, winState, writeLocation],
  );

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
    setDetailsOpen(asideCollapsed);
  }, [asideCollapsed, setDetailsOpen]);

  const setAsideTab = useCallback(
    (tabId: AsideTabId) => {
      const work = activeWorkRef.current;
      if (view === "workbench" && work.id) writeLocation({ view, workId: work.id, stage: work.focusedStage, panel: tabId, aside: "open" });
      mutateActiveWork((w) => ({ ...w, asideTab: tabId }));
      if (tabId !== "stage-detail" && winState.detachedPanels[tabId]) {
        winState.focusDetachedPanel(tabId);
      }
    },
    [mutateActiveWork, view, winState, writeLocation],
  );

  const expandAsideTab = useCallback(
    (tabId: AsideTabId) => {
      applyAsideOpen(true);
      setAsideTab(tabId);
    },
    [applyAsideOpen, setAsideTab],
  );

  const focusStage = useCallback(
    (stageId: StageId) => {
      setPopStageId(stageId);
      applyAsideOpen(true);
      const work = activeWorkRef.current;
      if (view === "workbench" && work.id) writeLocation({ view, workId: work.id, stage: stageId, panel: "stage-detail", aside: "open" });
      mutateActiveWork((w) => ({ ...w, focusedStage: stageId, asideTab: "stage-detail" }));
    },
    [applyAsideOpen, mutateActiveWork, view, writeLocation],
  );

  const clearPopStage = useCallback(() => setPopStageId(null), []);
  const detachPanel = useCallback((panelId: DetachablePanelId, x?: number, y?: number) => {
    const route = readStudioLocation(window.location.hash);
    const work = activeWorkRef.current;
    winState.detachPanel(panelId, x, y);
    if (route?.view === "workbench" && route.workId === work.id && work.asideTab === panelId) {
      writeLocation({ ...route, stage: work.focusedStage, panel: "stage-detail" }, true);
    }
  }, [winState.detachPanel, writeLocation]);

  const toggleWorkRun = useCallback(() => {
    const cur = activeWorkRef.current;
    if (!cur) return;
    if (cur.status === "completed") {
      showToast("该作品已完成。可在阶段详情中选择需要重跑的阶段。");
      return;
    }
    const nextStatus = cur.status === "running" ? "paused" : "running";
    if (runToggleInFlightRef.current.has(cur.id)) return;
    if (!cur.isDemo && nextStatus === "running" &&
      cur.messages.some((message) => message.type === "confirm" && message.stage === cur.currentStage)) {
      showToast("当前阶段已完成，请在确认卡中核对并推进。");
      return;
    }

    const targetId = cur.id;
    const targetStage = cur.currentStage;
    const targetRun = cur.activeRunId;
    const demoStarted = demoStageRunStartRef.current.startedAtMs;
    const changeRun = async () => {
      const latest = worksRef.current.find((work) => work.id === targetId);
      if (
        !latest ||
        latest.currentStage !== targetStage ||
        latest.status !== cur.status ||
        (Boolean(targetRun) && latest.activeRunId !== targetRun)
      ) {
        showToast("该作品的运行状态已变化，请刷新阶段状态后再操作。");
        return;
      }
      if (runToggleInFlightRef.current.has(targetId)) return;
      if (cur.isDemo) {
        setWorks((previous) => previous.map((work) => {
          if (work.id !== targetId || work.currentStage !== targetStage || work.status !== cur.status) return work;
          const elapsed = nextStatus === "paused" && demoStarted > 0
            ? computeElapsedSeconds(Date.now(), demoStarted) : 0;
          return { ...work, status: nextStatus, stageDurations: {
            ...work.stageDurations, [targetStage]: (work.stageDurations[targetStage] || 0) + elapsed,
          } };
        }));
        return;
      }

      runToggleInFlightRef.current.add(targetId);
      setPendingWorkRuns(new Set(runToggleInFlightRef.current));
      try {
        if (nextStatus === "paused") {
          await cancelWorkflow(targetId, targetRun || latest.activeRunId);
          showToast("已向「" + cur.name + "」发出停止请求");
        } else {
          await runWorkflow(targetId, targetStage, cur.confirmMode);
          setWorks((previous) => previous.map((work) => (
            work.id === targetId && work.status === cur.status && work.currentStage === targetStage
              ? { ...work, status: "running" } : work
          )));
        }
      } catch (error) {
        showToast(error instanceof Error ? error.message : "切换运行状态失败");
      } finally {
        await refreshBackendWorkspace(targetId).catch(() => {});
        runToggleInFlightRef.current.delete(targetId);
        setPendingWorkRuns(new Set(runToggleInFlightRef.current));
      }
    };

    if (nextStatus === "paused") {
      setConfirmDialog({
        title: "停止正在运行的阶段？",
        danger: true,
        body: "当前步骤会中止。之后可在对应阶段继续推进。",
        highlight: cur.name + " · " + targetStage,
        okText: "确认停止",
        onConfirm: () => void changeRun(),
      });
    } else {
      void changeRun();
    }
  }, [refreshBackendWorkspace, showToast]);


  const rerunStage = useCallback(
    (stageId: StageId) => {
      const cur = activeWorkRef.current;
      if (!cur) return;
      if (cur.status === "running") {
        showToast("当前工作区正在运行，请先停止后再从指定阶段重跑");
        return;
      }
      if (!cur.isDemo) {
        runWorkflow(cur.id, stageId, cur.confirmMode, true)
          .then(() => {
            setWorks((prev) => prev.map((w) => w.id === cur.id ? { ...w, focusedStage: stageId } : w));
            void refreshBackendWorkspace(cur.id).catch(() => {});
            showToast(`已启动从 ${stageId} 开始执行`);
          })
          .catch((err) => showToast(err instanceof Error ? err.message : `从 ${stageId} 重跑失败`));
        return;
      }
      mutateActiveWork((w) => ({ ...w, status: "running", currentStage: stageId, focusedStage: stageId }));
      showToast(`已启动从 ${stageId} 开始执行`);
    },
    [mutateActiveWork, refreshBackendWorkspace, showToast],
  );

  const advanceToNextStage = useCallback(
    (reason: "manual" | "timeout") => {
      if (activeWorkRef.current) void advanceWorkById(activeWorkRef.current.id, reason);
    },
    [advanceWorkById],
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

  const addComposerQuote = useCallback((q: ComposerQuote) => {
    setComposerQuotes((prev) => [...prev, q]);
    setView("workbench");
  }, [setView]);

  const removeComposerQuote = useCallback((idx: number) => {
    setComposerQuotes((prev) => prev.filter((_, i) => i !== idx));
  }, []);

  const removeComposerRegion = useCallback(
    (idx: number) => {
      const target = composerRegionsRef.current[idx];
      if (target && target.pinId) winState.deleteFigPin(target.winId, target.pinId);
      else setComposerRegions((prev) => prev.filter((_, i) => i !== idx));
    },
    [winState],
  );

  const addComposerSlotItem = useCallback((item: DragItem) => {
    setComposerSlots((prev) => [
      ...prev,
      { id: `slot-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`, items: [item], expanded: false },
    ]);
  }, []);

  const stackItemIntoSlot = useCallback((slotIdx: number, item: DragItem) => {
    setComposerSlots((prev) => prev.map((sl, idx) => (idx === slotIdx ? { ...sl, items: [...sl.items, item] } : sl)));
  }, []);

  const toggleSlotExpanded = useCallback((slotIdx: number) => {
    setComposerSlots((prev) =>
      prev.map((sl, idx) => (idx === slotIdx && sl.items.length > 1 ? { ...sl, expanded: !sl.expanded } : sl)),
    );
  }, []);

  const removeSlot = useCallback((slotIdx: number) => {
    setComposerSlots((prev) => prev.filter((_, idx) => idx !== slotIdx));
  }, []);

  const removeSlotItem = useCallback((slotIdx: number, itemIdx: number) => {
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
    });
  }, []);

  const toggleRevExpanded = useCallback((revId: string) => {
    setExpandedRevIds((prev) => ({ ...prev, [revId]: !prev[revId] }));
  }, []);

  const askUndoRevision = useCallback(
    (revId: string, sourceWork?: WorkItem) => {
      const w = sourceWork || activeWorkRef.current;
      const rev = w?.revisions.find((r) => r.id === revId);
      if (!w || !rev || rev.undone) return;
      const undoKey = w.id + ":" + rev.id;
      if (undoInFlight.current.has(undoKey)) return;
      setConfirmDialog({
        title: "确认撤销这次修改？",
        body: rev.beforeCaption ? "图注将恢复为「" + rev.beforeCaption.slice(0, 120) + "」。" : "将恢复此版本改动前的内容。",
        highlight: [w.name, rev.stage, rev.sourceFile || rev.summary].join(" · "),
        okText: "确认撤销",
        onConfirm: () => {
          if (!w.isDemo) {
            if (undoInFlight.current.has(undoKey)) return;
            undoInFlight.current.add(undoKey);
            undoWorkspacePatch(w.id, rev.id)
              .then((res) => {
                if (!res.accepted) {
                  showToast(res.result?.message || "撤销失败：文件在修改后发生变化");
                  return;
                }
                showToast("已撤销修改并恢复文件");
                return refreshBackendWorkspace(w.id).catch(() => {});
              })
              .catch((err) => showToast(err instanceof Error ? "撤销失败：" + err.message : "撤销失败"))
              .finally(() => undoInFlight.current.delete(undoKey));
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
        body: `使用模板「${atlasItem.title}」重绘「${fig.file || fig.title}」（保留历史版本并同步入论文）。`,
        okText: "确认重绘",
        onConfirm: () => {
          if (!w.isDemo) {
            showToast(`正在参考模板「${atlasItem.title}」重绘「${fig.title}」…`);
            regenerateFigureVersion(w.id, fig.id, {
              topic: fig.title,
              section: fig.section || "",
              caption: fig.caption || atlasItem.title,
              palette_id: atlasItem.palette || fig.palette || atlasPalette,
              reference_template_id: atlasItem.tplId,
              instruction: `请参考模板「${atlasItem.title}」的画风与排版逻辑重新生成此图，并严格贴合当前论文模型与数据。`,
              record_user_chat: true,
              record_assistant_chat: true,
            })
              .then(async (res) => {
                if (!res.ok) {
                  throw new Error("模板重绘未通过");
                }
                await refreshBackendWorkspace(w.id);
                const sel = (res.candidates || []).find((c) => c.artist_id === res.selected_candidate);
                const latestFig =
                  worksRef.current.find((wk) => wk.id === w.id)?.figures.find((f) => f.id === fig.id) || fig;
                const rawUrl = sel?.preview_url || latestFig.previewUrl;
                const cleanUrl = rawUrl ? rawUrl.replace(/[?&]t=\d+/g, "") : undefined;
                const bustedUrl = cleanUrl
                  ? `${cleanUrl}${cleanUrl.includes("?") ? "&" : "?"}t=${Date.now()}`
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
                  { projectId: w.id, figId: fig.id, tplId: atlasItem.tplId, palette: atlasItem.palette, previewUrl: bustedUrl },
                ]);
                showToast(`已重绘并记入历史版本：${fig.title}`);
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
    [atlasPalette, refreshBackendWorkspace, showToast, winState],
  );

  const startNewModeling = useCallback(
    async (
      customModelConfig?: {
        modelSettings: ModelSettings;
        apiKey?: string;
        routeApiKeys?: Partial<Record<RouteSlot, string>> & Record<string, string | undefined>;
        extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string };
      } | null,
      latexPackages?: string[],
    ): Promise<boolean> => {
      if (startingInFlightRef.current) return false;
      startingInFlightRef.current = true;
      try {
      const workName = newWorkName.trim() || "2026 新建建模任务";
      const realFiles = draftUploads.map((d) => d.file).filter((f): f is File => Boolean(f));
      const chosenOutDir = newOutputDir.trim();
      const teamNumber = newContest === "mcm" || newContest === "apmcm" ? newTeamNumber.trim() : "";
      const isSingleZip = realFiles.length === 1 && realFiles[0].name.toLowerCase().endsWith(".zip");
      const selectedLatexPackages = latexPackages || [];
      const customRouteKeys: Record<string, string> = {};
      if (customModelConfig?.routeApiKeys) {
        for (const [k, v] of Object.entries(customModelConfig.routeApiKeys)) {
          if (v && v.trim()) customRouteKeys[k] = v.trim();
        }
      }
      const customBackendProfile = customModelConfig
        ? settings.buildBackendProfile(customModelConfig.modelSettings)
        : null;

      try {
        if (customModelConfig && customBackendProfile) {
          await validateModelProfile(
            customBackendProfile,
            customModelConfig.apiKey,
            customRouteKeys,
            customModelConfig.extraSecrets,
          );
        }
        const meta = isSingleZip
          ? await importWorkspaceZip({
              archive: realFiles[0],
              outputDir: chosenOutDir,
              teamNumber,
              name: workName,
              contest: newContest,
              confirmMode: newConfirmMode,
              latexPackages: selectedLatexPackages,
            })
          : await createWorkspace({
              name: workName,
              contest: newContest,
              confirmMode: newConfirmMode,
              outputDir: chosenOutDir,
              files: realFiles,
              filePaths: draftUploads.filter((file) => file.file).map((file) => file.name),
              latexPackages: selectedLatexPackages,
              teamNumber,
            });
        let profileFailed = false;
        if (customModelConfig && customBackendProfile) {
          try {
            const wsProfileResp = await saveWorkspaceModelProfile(
              meta.project_id,
              customBackendProfile,
              customModelConfig.apiKey,
              customRouteKeys,
              customModelConfig.extraSecrets,
            );
            settings.applyWorkspaceProfileResponse(meta.project_id, wsProfileResp);
          } catch {
            // Creation already succeeded. Retrying the entire form would duplicate the workspace.
            profileFailed = true;
            void settings.refreshWorkspaceModelProfile(meta.project_id);
          }
        } else {
          void settings.refreshWorkspaceModelProfile(meta.project_id);
        }
        backendOnlineRef.current = true;
        const created = workspaceMetaToWorkItem(meta);
        setWorks((prev) => [created, ...prev.filter((w) => !w.isDemo && w.id !== created.id)]);
        setActiveWorkId(created.id);
        setDraftUploads([]);
        setNewWorkName("");
        setNewTeamNumber("");
        setDraftOutputDir(null);
        setDraftContest(null);
        setDraftConfirmMode(null);
        setView("workbench", created.id);
        const cfgTag = profileFailed ? "。独立模型配置保存失败，请在推进前打开设置核对当前工作区模型。" :
          customModelConfig ? "（已应用本次独立模型配置）" : "";
        showToast(
          (isSingleZip ? `已导入 ZIP 赛题包：${created.name}` : `已创建工作区：${created.name}`) + cfgTag,
        );
        return true;
      } catch (err) {
        if (realFiles.length || customModelConfig || err instanceof ApiHttpError || backendOnlineRef.current) {
          const msg =
            err instanceof TypeError && realFiles.length
              ? "未收到上传结果。请先检查工作区列表和服务连接，确认未创建后再重新选择文件。"
              : err instanceof Error
                ? err.message
                : "创建工作区失败";
          showToast(`创建失败：${msg}`);
          return false;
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
      setView("workbench", localWork.id);
      return true;
      } finally {
        startingInFlightRef.current = false;
      }
    },
    [
      atlasPalette,
      backendOnlineRef,
      draftUploads,
      newConfirmMode,
      newContest,
      newOutputDir,
      newWorkName,
      newTeamNumber,
      settings,
      showToast,
      setNewWorkName,
      setNewTeamNumber,
      setDraftOutputDir,
      setDraftContest,
      setDraftConfirmMode,
    ],
  );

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
      revealFileLocation({ path: "" })
        .then(() => {
          showToast("示例作品暂无本地文件，已打开默认工作区目录");
        })
        .catch(() => {
          if (navigator.clipboard?.writeText) navigator.clipboard.writeText(path).catch(() => {});
          showToast("示例作品暂无本地文件，已复制演示路径");
        });
    },
    [showToast],
  );

  const settingsDirCallback = useRef<((dir: string) => void) | undefined>(undefined);
  const openDirPicker = useCallback((target: "new" | "settings" | "runtime", onPick?: (dir: string) => void, seed?: string) => {
    settingsDirCallback.current = onPick;
    setDirPickerSeed(seed || "");
    setDirPickerTarget(target);
  }, []);

  const pickDirectory = useCallback(
    (dir: string) => {
      if (dirPickerTarget === "new") setNewOutputDirTracked(dir);
      else if (dirPickerTarget) settingsDirCallback.current?.(dir);
      settingsDirCallback.current = undefined;
      setDirPickerTarget(null);
    },
    [dirPickerTarget, setNewOutputDirTracked],
  );

  const closeConfirm = useCallback(() => setConfirmDialog(null), []);
  const closeDirPicker = useCallback(() => { settingsDirCallback.current = undefined; setDirPickerTarget(null); }, []);
  const closeTextRevise = useCallback(() => setTextReviseDraft(null), []);

  /* Global Escape & Delete/Backspace shortcuts for modals and active figure annotations. */
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const inEditable = Boolean(
        target && (["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName) || target.isContentEditable),
      );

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
        if (settings.settingsOpen) return; // The modal owns draft confirmation and nested Escape handling.
        const selWin = winState.viewerWindowsRef.current.find((v) => !v.minimized && v.selectedPinId);
        if (selWin) winState.selectViewerPin(selWin.id, null);
        return;
      }

      if ((e.key === "Delete" || e.key === "Backspace") && !inEditable && !e.repeat) {
        if (confirmDialog || dirPickerTarget || textReviseDraft || settings.settingsOpen) return;
        if (document.body.classList.contains("is-dragging-item")) return;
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

  const value = useMemo<StudioContextValue>(
    () => ({
      view,
      setView,
      settingsOpen: settings.settingsOpen,
      openSettings: settings.openSettings,
      closeSettings: settings.closeSettings,
      theme,
      setTheme,
      works,
      workspaceListStatus,
      lastWorkspaceSync,
      retryWorkspaceList,
      openDemoWorks,
      workspaceDetailStatus,
      activeWork,
      activeWorkId: activeWork?.id || "",
      selectWork,
      askDeleteWork,
      atlasTemplates: BUILTIN_ATLAS_TEMPLATES,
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
      activeModelSettings,
      activeWorkspaceHasOverride,
      activeWorkspaceProfileLoaded,
      refreshWorkspaceModelProfile: settings.refreshWorkspaceModelProfile,
      saveWorkspaceSettings: settings.saveWorkspaceSettings,
      modelCards: settings.modelCards,
      refreshModelCards: settings.refreshModelCards,
      createModelCard: settings.createModelCard,
      updateModelCard: settings.updateModelCard,
      removeModelCard: settings.removeModelCard,
      recommendedUnitEfforts: settings.recommendedUnitEfforts,
      recommendedRoleEfforts: settings.recommendedRoleEfforts,
      saveAllSettings: settings.saveAllSettings,
      updateStatus: updater.updateStatus,
      updateChecking: updater.updateChecking,
      updateCheckError: updater.updateCheckError,
      lastSuccessfulUpdateCheck: updater.lastSuccessfulUpdateCheck,
      updateApplying: updater.updateApplying,
      updateApplyResult: updater.updateApplyResult,
      updateApplyError: updater.updateApplyError,
      checkForUpdates: updater.checkForUpdates,
      applySystemUpdateNow: updater.applySystemUpdateNow,
      clearUpdateResult: updater.clearUpdateResult,
      navOrder,
      reorderNav,
      sidebarWidth,
      setSidebarWidth,
      asideTabOrder,
      reorderAsideTab,
      asideCollapsed,
      detailsOpen,
      setDetailsOpen,
      toggleAsideCollapsed,
      expandAsideTab,
      setAsideTab,
      chatPaneWidth,
      setChatPaneWidth,
      focusStage,
      popStageId,
      clearPopStage,
      toggleWorkRun,
      rerunStage,
      advanceToNextStage,
      setWorkChatOverride,
      getChatSubagentConfig,
      composerQuotes,
      addComposerQuote,
      removeComposerQuote,
      composerRegions,
      removeComposerRegion,
      focusComposerRegion: winState.focusComposerRegion,
      composerSlots,
      addComposerSlotItem,
      stackItemIntoSlot,
      toggleSlotExpanded,
      removeSlot,
      removeSlotItem,
      composerBusy: discussion.composerBusy,
      draftText,
      setDraftText,
      workRunBusy,
      composerStatus: discussion.composerStatus,
      sendComposerMessage: discussion.sendComposerMessage,
      retryUserMessage: discussion.retryUserMessage,
      stopComposerGeneration: discussion.stopComposerGeneration,
      clearComposerDraft,
      appendWorkChatMessages,
      commitProposal: discussion.commitProposal,
      resetDiscussion: discussion.resetDiscussion,
      toggleConfirmCountdownPause: discussion.toggleConfirmCountdownPause,
      expandedRevIds,
      toggleRevExpanded,
      askUndoRevision,
      askRedrawFigureWithAtlas,
      viewerWindows: winState.viewerWindows,
      detachedPanels: winState.detachedPanels,
      allocateWinZ: winState.allocateWinZ,
      openViewer: winState.openViewer,
      openFileViewer,
      openFigureViewer: winState.openFigureViewer,
      minimizeViewer: winState.minimizeViewer,
      restoreViewer: winState.restoreViewer,
      closeViewer,
      reorderMinimizedViewer: winState.reorderMinimizedViewer,
      detachPanel,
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
      applyViewerPatches: winState.applyViewerPatches,
      draftUploads,
      setDraftUploads,
      newWorkName,
      setNewWorkName,
      newTeamNumber,
      setNewTeamNumber,
      newContest: newContest,
      setNewContest: setDraftContest,
      newOutputDir: newOutputDir,
      setNewOutputDir: setNewOutputDirTracked,
      newConfirmMode: newConfirmMode,
      setNewConfirmMode: setDraftConfirmMode,
      startNewModeling,
      confirmDialog,
      askConfirm: setConfirmDialog,
      closeConfirm,
      dirPickerTarget,
      dirPickerSeed,
      openDirPicker,
      closeDirPicker,
      pickDirectory,
      textReviseDraft,
      openTextRevise: setTextReviseDraft,
      closeTextRevise,
      toastMessage,
      showToast,
      refreshBackendWorkspace,
      refreshWorkspaceReview,
      openFileLocation,
      suppressNextClickRef,
      armSuppressClick,
    }),
    [
      activeModelSettings,
      activeWork,
      activeWorkspaceHasOverride,
      activeWorkspaceProfileLoaded,
      addComposerQuote,
      addComposerSlotItem,
      advanceToNextStage,
      appendWorkChatMessages,
      armSuppressClick,
      asideCollapsed,
      asideTabOrder,
      detailsOpen,
      setDetailsOpen,
      detachPanel,
      askDeleteWork,
      askRedrawFigureWithAtlas,
      askUndoRevision,
      atlasPalette,
      atlasSearch,
      chatPaneWidth,
      clearComposerDraft,
      clearPopStage,
      closeConfirm,
      closeDirPicker,
      closeTextRevise,
      composerQuotes,
      composerRegions,
      composerSlots,
      draftText,
      setDraftText,
      workRunBusy,
      confirmDialog,
      dirPickerTarget,
      dirPickerSeed,
      discussion,
      draftUploads,
      expandAsideTab,
      expandedRevIds,
      focusStage,
      getChatSubagentConfig,
      navOrder,
      newConfirmMode,
      newContest,
      newOutputDir,
      newWorkName,
      newTeamNumber,
      openFileLocation,
      pickDirectory,
      popStageId,
      portfolioFilter,
      portfolioSearch,
      refreshBackendWorkspace,
      refreshWorkspaceReview,
      removeComposerQuote,
      removeComposerRegion,
      removeSlot,
      removeSlotItem,
      reorderAsideTab,
      reorderNav,
      rerunStage,
      selectWork,
      setAsideTab,
      setChatPaneWidth,
      setSidebarWidth,
      setTheme,
      setWorkChatOverride,
      settings,
      showToast,
      sidebarWidth,
      stackItemIntoSlot,
      startNewModeling,
      textReviseDraft,
      theme,
      toastMessage,
      toggleAsideCollapsed,
      toggleRevExpanded,
      toggleSlotExpanded,
      toggleWorkRun,
      updater,
      view,
      winState,
      openFileViewer,
      openDirPicker,
      closeViewer,
      works,
      workspaceListStatus,
      lastWorkspaceSync,
      retryWorkspaceList,
      openDemoWorks,
      workspaceDetailStatus,
      setNewWorkName,
      setNewTeamNumber,
      setNewOutputDirTracked,
      setDraftContest,
      setDraftConfirmMode,
    ],
  );

  return (
    <StudioContext.Provider value={value}>
      <StudioClockProvider
        workId={activeWork.id}
        isDemo={Boolean(activeWork.isDemo)}
        isRunning={activeWork.status === "running"}
        currentStage={activeWork.currentStage}
        stageBaseSec={activeStageBaseSec}
        confirmStage={activeConfirmMsg ? activeConfirmMsg.stage : null}
        confirmBaseRemainingSec={
          activeConfirmMsg
            ? typeof activeConfirmMsg.remainingSec === "number"
              ? activeConfirmMsg.remainingSec
              : 300
            : null
        }
        confirmPaused={Boolean(activeConfirmMsg?.paused)}
        onDemoConfirmTimeout={handleDemoConfirmTimeout}
      >
        {children}
      </StudioClockProvider>
    </StudioContext.Provider>
  );
}

export function useStudio(): StudioContextValue {
  const ctx = useContext(StudioContext);
  if (!ctx) throw new Error("useStudio must be used inside StudioProvider");
  return ctx;
}
