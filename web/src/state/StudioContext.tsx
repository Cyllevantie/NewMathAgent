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
  redoWorkspaceFigure,
  revealFileLocation,
  runWorkflow,
  saveWorkspaceModelProfile,
  undoWorkspacePatch,
  validateModelProfile,
  type ModelCardSavePayload,
} from "../api/client";
import { BUILTIN_ATLAS_TEMPLATES } from "../data/atlasCatalog";
import { LIVE_LOG_POOL, THEMES } from "../data/constants";
import { createSeedWorks } from "../data/seedWorks";
import { readSessionUi, uiKey, useSessionUi, writeSessionUi } from "../hooks/useSessionUi";
import { readStudioLocation, studioLocationHash, type StudioLocation } from "../lib/studioNavigation";
import { nowHms } from "../lib/format";
import { runThemeMaskTransition, type ThemeOrigin } from "../lib/themeMask";
import type {
  ApiType,
  AsideTabId,
  AtlasTemplate,
  ChatMessage,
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
  EffortResolutionInfo,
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
  askDeleteWork: (id: string) => void;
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
      extraSecrets?: { imageGenApiKey?: string; visionApiKey?: string; visionSecondaryApiKey?: string };
    },
    options?: { closeModal?: boolean; successToast?: string },
  ) => Promise<boolean>;
  modelCards: ModelCardItem[];
  refreshModelCards: () => Promise<void>;
  createModelCard: (payload: ModelCardSavePayload) => Promise<ModelCardItem | null>;
  updateModelCard: (cardId: string, payload: ModelCardSavePayload) => Promise<ModelCardItem | null>;
  removeModelCard: (cardId: string) => Promise<boolean>;
  previewDraftEfforts: (
    draftSettings: ModelSettings,
  ) => Promise<{ effortResolutions: Record<string, EffortResolutionInfo>; supportedLevels: string[] } | null>;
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
      extraSecrets?: { imageGenApiKey?: string; visionApiKey?: string; visionSecondaryApiKey?: string };
    },
    options?: { closeModal?: boolean; successToast?: string; saveModel?: boolean; saveDefaults?: boolean },
  ) => Promise<boolean>;
  resetRecommendedEfforts: () => void;
  runConnectionTest: (params: {
    baseUrl: string;
    apiType: ApiType;
    modelId: string;
    apiKey?: string;
    routeSlot?: RouteSlot;
    cardId?: string;
  }) => Promise<void>;
  runFetchModels: (params: {
    baseUrl: string;
    apiType: ApiType;
    apiKey?: string;
    routeSlot?: RouteSlot;
    cardId?: string;
  }) => Promise<void>;
  toggleFetchedListOpen: () => void;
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
  draftText: string;
  setDraftText: (next: string | ((prev: string) => string)) => void;
  workRunBusy: boolean;
  composerStatus: { tone: "" | "thinking" | "done"; text: string };
  sendComposerMessage: (text: string) => void;
  retryUserMessage: (clientMsgId: string) => void;
  stopComposerGeneration: () => void;
  clearComposerDraft: (sentPinIds?: Set<string>) => void;
  appendWorkChatMessages: (workId: string, msgs: ChatMessage[]) => void;
  updateWorkRegenChatMessage: (
    workId: string,
    regenJobId: string,
    patch: Partial<Extract<ChatMessage, { type: "agent" }>>,
  ) => void;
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
      extraSecrets?: { imageGenApiKey?: string; visionApiKey?: string; visionSecondaryApiKey?: string };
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
  const [atlasTemplates, setAtlasTemplates] = useState<AtlasTemplate[]>(BUILTIN_ATLAS_TEMPLATES);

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
  const [workRunBusy, setWorkRunBusy] = useState(false);
  const runToggleInFlightRef = useRef<Set<string>>(new Set());
  const startingInFlightRef = useRef(false);

  const [expandedRevIds, setExpandedRevIds] = useState<Record<string, boolean>>({});
  const [draftUploads, setDraftUploads] = useState<DraftUploadItem[]>([]);
  const [newWorkName, setNewWorkName] = useState("");
  const [newTeamNumber, setNewTeamNumber] = useState("");
  const [newContest, setNewContest] = useState("mcm");
  const [newOutputDir, setNewOutputDir] = useState("");
  const [newConfirmMode, setNewConfirmMode] = useState<ConfirmMode>("manual");

  const [confirmDialog, setConfirmDialog] = useState<ConfirmDialogSpec | null>(null);
  const [dirPickerSeed, setDirPickerSeed] = useState("");
  const [dirPickerTarget, setDirPickerTarget] = useState<"new" | "settings" | "runtime" | null>(null);
  const [textReviseDraft, setTextReviseDraft] = useState<TextReviseDraft | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const toastTimerRef = useRef<number | null>(null);
  const suppressNextClickRef = useRef(false);
  const suppressTimerRef = useRef<number | null>(null);

  const activeWork = useMemo<WorkItem>(() => works.find((w) => w.id === activeWorkId) || works[0] || NO_WORK, [works, activeWorkId]);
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
  const prevWorkIdRef = useRef<string>(activeWorkId);
  useEffect(() => {
    composerQuotesRef.current = composerQuotes;
    composerRegionsRef.current = composerRegions;
    composerSlotsRef.current = composerSlots;
  }, [composerQuotes, composerRegions, composerSlots]);

  // Switch drafts synchronously during render of the affected provider so consumers never paint
  // one frame of workspace B with workspace A's quotes/pins/draft text.
  if (prevWorkIdRef.current !== activeWorkId) {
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
  }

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
  const newFormTouchedRef = useRef({ dir: false, contest: false, mode: false });
  useEffect(() => {
    if (!newFormTouchedRef.current.dir) setNewOutputDir(settings.defaultOutputDir);
  }, [settings.defaultOutputDir]);
  useEffect(() => {
    if (!newFormTouchedRef.current.contest) setNewContest(settings.defaultContest);
  }, [settings.defaultContest]);
  useEffect(() => {
    if (!newFormTouchedRef.current.mode) setNewConfirmMode(settings.defaultConfirmMode);
  }, [settings.defaultConfirmMode]);
  const setNewOutputDirTracked = useCallback((v: string) => {
    newFormTouchedRef.current.dir = true;
    setNewOutputDir(v);
  }, []);
  const setNewContestTracked = useCallback((v: string) => {
    newFormTouchedRef.current.contest = true;
    setNewContest(v);
  }, []);
  const setNewConfirmModeTracked = useCallback((v: ConfirmMode) => {
    newFormTouchedRef.current.mode = true;
    setNewConfirmMode(v);
  }, []);

  const winState = useWindowsState({
    view,
    activeWorkRef,
    atlasPalette,
    setWorks,
    setView,
    composerRegionsRef,
    setComposerRegions,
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
    setAtlasTemplates,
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

  const updateWorkRegenChatMessage = useCallback(
    (
      workId: string,
      regenJobId: string,
      patch: Partial<Extract<ChatMessage, { type: "agent" }>>,
    ) => {
      setWorks((prev) =>
        prev.map((w) => {
          if (w.id !== workId) return w;
          let found = false;
          const nextMsgs = w.messages.map((m) => {
            if (m.type === "agent" && m.regenJobId === regenJobId) {
              found = true;
              return { ...m, ...patch };
            }
            return m;
          });
          if (!found && patch.text) {
            nextMsgs.push({
              ...patch,
              type: "agent",
              text: patch.text,
              regenJobId,
            });
          }
          return { ...w, messages: nextMsgs };
        }),
      );
    },
    [],
  );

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
      const curConfirm = cur.messages.find((m) => m.type === "confirm" && !m.paused);
      const timedOut = Boolean(
        cur.isDemo && curConfirm && curConfirm.type === "confirm" && curConfirm.remainingSec - 1 <= 0,
      );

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
              if (!(w.isDemo && rem <= 0)) {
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
    setView("workbench", id);
  }, [setView]);

  const askDeleteWork = useCallback(
    (workId: string) => {
      const target = worksRef.current.find((w) => w.id === workId);
      if (!target) return;
      setConfirmDialog({
        title: "确认删除该作品工作区？",
        body: target.isDemo
          ? "将从当前演示列表中移除此作品。"
          : "将永久删除该工作区目录及其内部产物与记录，且不可撤销：",
        highlight: target.name,
        okText: "确认删除",
        onConfirm: () => {
          const finalizeRemoval = () => {
            composerDraftsByWorkRef.current.delete(workId);
            winState.closeProjectViewers(workId);
            const remaining = worksRef.current.filter((w) => w.id !== workId);
            const nextWorks = remaining.length > 0 ? remaining : createSeedWorks();
            setWorks(nextWorks);
            if (activeWorkRef.current?.id === workId) {
              setActiveWorkId(nextWorks[0].id);
            }
            showToast(`已删除工作区：${target.name}`);
          };

          if (target.isDemo) {
            finalizeRemoval();
            return;
          }
          deleteWorkspace(workId)
            .then(finalizeRemoval)
            .catch((err) => showToast(err instanceof Error ? `删除失败：${err.message}` : "删除工作区失败"));
        },
      });
    },
    [showToast, winState],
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
    if (!cur.isDemo) {
      if (runToggleInFlightRef.current.has(cur.id)) return;
      if (nextStatus === "running" && cur.messages.some((m) => m.type === "confirm" && m.stage === cur.currentStage)) {
        showToast("当前阶段已完成，请在确认卡中核对并推进。");
        return;
      }
      runToggleInFlightRef.current.add(cur.id);
      setWorkRunBusy(true);
      const req =
        nextStatus === "paused"
          ? cancelWorkflow(cur.id, cur.activeRunId)
          : runWorkflow(cur.id, cur.currentStage, cur.confirmMode);
      req
        .then(() => {
          setWorks((prev) =>
            prev.map((w) => (w.id === cur.id ? { ...w, status: nextStatus } : w)),
          );
        })
        .catch((err) => showToast(err instanceof Error ? err.message : "切换运行状态失败"))
        .finally(() => {
          runToggleInFlightRef.current.delete(cur.id);
          setWorkRunBusy(runToggleInFlightRef.current.size > 0);
          refreshBackendWorkspace(cur.id).catch(() => {});
        });
      return;
    }
    mutateActiveWork((w) => ({ ...w, status: nextStatus }));
  }, [mutateActiveWork, refreshBackendWorkspace, setWorks, showToast]);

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

  const startNewModeling = useCallback(
    async (
      customModelConfig?: {
        modelSettings: ModelSettings;
        apiKey?: string;
        routeApiKeys?: Partial<Record<RouteSlot, string>> & Record<string, string | undefined>;
        extraSecrets?: { imageGenApiKey?: string; visionApiKey?: string; visionSecondaryApiKey?: string };
      } | null,
      latexPackages?: string[],
    ): Promise<boolean> => {
      if (startingInFlightRef.current) return false;
      startingInFlightRef.current = true;
      try {
      const workName = newWorkName.trim() || "2026 新建建模任务";
      const realFiles = draftUploads.map((d) => d.file).filter((f): f is File => Boolean(f));
      const chosenOutDir = newOutputDir.trim() || settings.defaultOutputDir;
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
              teamNumber: newTeamNumber,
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
              teamNumber: newTeamNumber,
            });
        if (customModelConfig && customBackendProfile) {
          const wsProfileResp = await saveWorkspaceModelProfile(
            meta.project_id,
            customBackendProfile,
            customModelConfig.apiKey,
            customRouteKeys,
            customModelConfig.extraSecrets,
          );
          settings.applyWorkspaceProfileResponse(meta.project_id, wsProfileResp);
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
        newFormTouchedRef.current = { dir: false, contest: false, mode: false };
        setNewOutputDir(settings.defaultOutputDir);
        setView("workbench", created.id);
        const cfgTag = customModelConfig ? "（已应用本次独立模型配置）" : "";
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
      if (dirPickerTarget === "new") setNewOutputDir(dir);
      else if (dirPickerTarget) settingsDirCallback.current?.(dir);
      settingsDirCallback.current = undefined;
      setDirPickerTarget(null);
    },
    [dirPickerTarget],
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
      previewDraftEfforts: settings.previewDraftEfforts,
      recommendedUnitEfforts: settings.recommendedUnitEfforts,
      recommendedRoleEfforts: settings.recommendedRoleEfforts,
      saveAllSettings: settings.saveAllSettings,
      resetRecommendedEfforts: settings.resetRecommendedEfforts,
      runConnectionTest: settings.runConnectionTest,
      runFetchModels: settings.runFetchModels,
      toggleFetchedListOpen: settings.toggleFetchedListOpen,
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
      toggleStepCard,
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
      updateWorkRegenChatMessage,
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
      openAtlasViewer: winState.openAtlasViewer,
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
      setNewContest: setNewContestTracked,
      newOutputDir: newOutputDir,
      setNewOutputDir: setNewOutputDirTracked,
      newConfirmMode: newConfirmMode,
      setNewConfirmMode: setNewConfirmModeTracked,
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
      atlasTemplates,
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
      toggleStepCard,
      toggleWorkRun,
      updater,
      updateWorkRegenChatMessage,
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
    ],
  );

  return <StudioContext.Provider value={value}>{children}</StudioContext.Provider>;
}

export function useStudio(): StudioContextValue {
  const ctx = useContext(StudioContext);
  if (!ctx) throw new Error("useStudio must be used inside StudioProvider");
  return ctx;
}
