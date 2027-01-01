/* Core domain types for Studio layout, workspaces, annotations, floating windows, and settings. */

export type ThemeId =
  | "ivory"
  | "dark"
  | "sketch"
  | "blueprint"
  | "pixel"
  | "editorial"
  | "warm-charcoal"
  | "studio-stone"
  | "graphite-carbon"
  | "retro-spec";

export interface ReviewTrack {
  key: string;
  label: string;
  kind?: string;
  start_ts?: string;
  end_ts?: string;
  duration_s?: number;
  steps?: number;
  tools?: number;
  log_lines?: number;
  last_message?: string;
  status: string;
  summary?: string;
  issues?: Array<{ code?: string; severity?: string; description?: string }>;
  verdict_status?: string;
  reused?: boolean;
}

export interface ReviewRound {
  id: string;
  seq: number;
  started_at: string;
  ended_at?: string;
  duration_s?: number;
  status: string;
  verdict_label?: string;
  issues_count?: number;
  issue_codes?: string[];
  repair?: { issue_count?: number; summary?: string; duration_s?: number; steps?: number } | null;
  tracks: ReviewTrack[];
  waves?: unknown[];
}

export interface ReviewStageTree {
  review_count: number;
  active_reviews: number;
  latest_status: string;
  batches: ReviewRound[];
  specialists: ReviewTrack[];
}

export interface ReviewTreeResponse {
  stages: Record<string, ReviewStageTree>;
}

export type StageId = "U1" | "U2" | "U3" | "U4" | "U5";

export type RouteSlot = "chat" | StageId;

export type EffortLevel = "disabled" | "enabled" | "low" | "medium" | "high" | "xhigh" | "max";

export type EffortMappingStrategy = "quality_first" | "cost_first";

export type ApiType =
  | "anthropic-messages"
  | "openai-chat-completions"
  | "openai-responses"
  | "google-generative-ai"
  | "google-interactions";

export type CardApiType = ApiType;

export type CardKind = "general";

export type ContextWindowPreset = "500k" | "1m" | "model_default";

export type ConfirmMode = "manual" | "auto";

export type PaletteId = string;

export type WorkStatus = "created" | "running" | "paused" | "completed" | "failed";

export type NavItemId = "new-chat" | "portfolio" | "atlas" | "figure-workbench" | "about";

export type ViewId = "workbench" | NavItemId;

export type AsideTabId = "stage-detail" | "figures" | "files" | "revisions";

export type DetachablePanelId = "figures" | "files" | "revisions" | "portfolio" | "atlas" | "figure-workbench";

export interface StageMeta {
  id: StageId;
  num: string;
  title: string;
  recEffort: EffortLevel;
}

export interface EffortOption {
  id: EffortLevel;
  label: string;
  short: string;
}

export interface GateRoleMeta {
  key: string;
  label: string;
  rec: EffortLevel;
  inherit?: StageId;
}

export interface ThemeMeta {
  id: ThemeId;
  label: string;
  short: string;
  tag: string;
  bg: string;
  surface: string;
  dot: string;
}

export interface PaletteMeta {
  id: PaletteId;
  label: string;
  main: string;
  soft: string;
  accent: string;
  sub: string;
}

export interface ContestMeta {
  id: string;
  short: string;
  name: string;
  lang: string;
  desc: string;
}

export interface AtlasTemplate {
  id: string;
  title: string;
  section: string;
  desc: string;
  nodes: string[];
}

export interface StageLogEntry {
  seq?: number;
  tag?: string;
  level?: string;
  milestone?: boolean;
  ts: string;
  text: string;
}

export interface StageDocSection {
  id: string;
  heading: string;
  body: string;
  revised?: boolean;
}

export interface StageDoc {
  sourceFile?: string;
  title: string;
  sections: StageDocSection[];
}

export interface CacheAlertItem {
  code: string;
  severity: "red" | "yellow";
  message: string;
  stepIndex: number;
  unit: string;
  timestamp?: string;
  details?: Record<string, unknown>;
}

export interface WorkCacheMetrics {
  suspect?: boolean;
  healthLamp?: "green" | "yellow" | "red" | "gray";
  pricingKnown?: boolean;
  pricingEstimated?: boolean;
  unpricedStepCount?: number;
  redAlertCount?: number;
  yellowAlertCount?: number;
  alerts?: CacheAlertItem[];
  hitRate: number;
  savedPct: number;
  contextPct: number;
  contextUsed?: number;
  contextReported?: boolean;
  contextWindow?: number;
  hardThreshold?: number;
  stages: number[];
}

export interface WorkTokenMetrics {
  input: number;
  cached: number;
  output: number;
  stages: number[];
  tps?: number;
  avgTps?: number;
}

export interface EffortResolutionInfo {
  target: string;
  recommended: string;
  configured: string;
  effective: string;
  supported_levels: string[];
  mapped: boolean;
  note: string;
}

export interface FigureItem {
  id: string;
  file: string;
  stage: string;
  section: string;
  format: string;
  size: string;
  title: string;
  tplId: string;
  palette: PaletteId;
  cmapId?: string;
  caption: string;
  previewUrl?: string;
  hasScene?: boolean;
  hasOverlay?: boolean;
  workbenchMode?: "scene" | "data" | "html_live";
  candidatesCount?: number;
  selectedCandidate?: string;
}

export interface FileItem {
  version?: string;
  id: string;
  name: string;
  kind: string;
  size: string;
  stage: string;
  content: string;
  artifactPath?: string;
  ext?: string;
  readableText?: boolean;
  previewKind?: string;
  sourceKind?: string;
  sizeBytes?: number;
}

export interface RevisionItem {
  id: string;
  time: string;
  stage: string;
  sourceFile?: string;
  sectionId?: string;
  fileId?: string;
  figId?: string;
  regionLabel?: string;
  summary: string;
  beforeBody?: string;
  afterBody?: string;
  beforeContent?: string;
  afterContent?: string;
  beforeCaption?: string;
  afterCaption?: string;
  beforeTplId?: string;
  beforePalette?: PaletteId;
  afterTplId?: string;
  afterPalette?: PaletteId;
  undone: boolean;
}

export interface ComposerQuote {
  sourceFile: string;
  fileId?: string | null;
  stage?: StageId | null;
  sectionId?: string | null;
  loc: string;
  snippet: string;
  note: string;
}

export interface FigurePin {
  id: string;
  mode: "point" | "box";
  cx: number;
  cy: number;
  x1?: number;
  y1?: number;
  x2?: number;
  y2?: number;
  regionLabel: string;
  note: string;
}

export interface ComposerRegion {
  pinId: string;
  winId: string;
  figId: string | null;
  sourceFile: string;
  regionLabel: string;
  note: string;
  pin: FigurePin;
}

export interface DragItem {
  kind: "atlas" | "figure";
  id: string;
  tplId: string;
  palette: PaletteId;
  title: string;
  file: string;
  previewUrl?: string;
  atlasKind?: "flowchart" | "chart";
  artistId?: string;
  artistLabel?: string;
  workId?: string;
}

export interface ComposerSlot {
  id: string;
  items: DragItem[];
  expanded: boolean;
  stackNo?: number;
}

export interface MessageQuoteDisplay {
  source: string;
  snippet: string;
  note: string;
}

export interface UserChatMessage {
  type: "user";
  clientMsgId?: string;
  timestamp?: string;
  sendStatus?: "sending" | "sent" | "failed";
  sendError?: string;
  text: string;
  quotes?: MessageQuoteDisplay[];
  regions?: ComposerRegion[];
  slots?: Array<{ items: DragItem[]; stackNo?: number }>;
  retryDraft?: {
    text: string;
    quotes: ComposerQuote[];
    regions: ComposerRegion[];
    slots: Array<{ items: DragItem[]; stackNo?: number }>;
  };
}

export interface RepairChatMessage {
  type: "repair";
  stage: StageId;
  roundIndex: number;
  sourceUnit?: string;
  issueCount: number;
  issueCodes: string[];
  summary?: string;
  timestamp?: string;
  status?: "active" | "passed" | "failed" | "cancelled" | "superseded";
}

export interface StepsChatMessage {
  type: "steps";
  stage: string;
  title: string;
  open: boolean;
  live: boolean;
  logs: StageLogEntry[];
}

export type ProposalExecutionMode = "focus_patch" | "running_mailbox" | "abort_and_restart";

export type ProposalStatus = "pending" | "committed" | "dismissed";

export interface ChangeProposal {
  proposal_id: string;
  epoch_id: string;
  summary: string;
  target_unit: StageId;
  target_nodes: string[];
  affected_paths: string[];
  execution_mode: ProposalExecutionMode;
  instruction: string;
  accepted: string[];
  rejected: string[];
  status: ProposalStatus;
  created_at?: string;
}

export interface DiscussionEpochInfo {
  epoch_id: string;
  base_unit: StageId;
  base_source: "idle_current" | "turn_checkpoint" | "previous_unit" | "fresh";
  model_id: string;
  effort: string;
  turn_count: number;
  context_used: number;
  hard_threshold: number;
  last_active_at?: string;
}

export interface ConfirmCountdownState {
  unit: StageId;
  state: "running" | "paused" | "expired" | "cancelled";
  total_seconds: number;
  remaining_seconds: number;
  reason?: string;
}

export interface ConfirmChatMessage {
  type: "confirm";
  stage: StageId;
  remainingSec: number;
  totalSec: number;
  summary: string;
  paused?: boolean;
  pauseReason?: string;
}

export interface ThoughtEntry {
  ts?: string;
  text: string;
  kind?: "status" | "thinking" | "tool" | "step" | "compact";
  detail?: string;
  tool?: string;
}

export interface AgentChatMessage {
  type: "agent";
  text: string;
  modelId?: string;
  effort?: string;
  baseUnit?: string;
  baseSource?: string;
  action?: "discuss" | "direct_local_patch" | "confirm_proposal";
  isError?: boolean;
  localOnly?: boolean;
  forClientMsgId?: string;
  directPatchStatus?: string;
  directPatchTone?: "ok" | "running" | "queued" | "warn" | "error";
  directPatchJobId?: string;
  directPatchOpId?: string;
  actionButtons?: Array<{ label: string; kind: "open-settings" | "resume" }>;
  process?: ThoughtEntry[];
  processLive?: boolean;
  regenJobId?: string;
  regenFigId?: string;
  regenLive?: boolean;
}

export interface ProposalChatMessage {
  type: "proposal";
  proposal: ChangeProposal;
  committing?: boolean;
  executionNote?: string;
}

export type ChatMessage =
  | UserChatMessage
  | StepsChatMessage
  | ConfirmChatMessage
  | AgentChatMessage
  | ProposalChatMessage
  | RepairChatMessage;

export interface WorkItem {
  unitStates?: Partial<Record<StageId, { status: string; notes?: string; repairRounds?: number; repairIssueCount?: number }>>;
  id: string;
  name: string;
  contestId: string;
  contestLabel: string;
  status: WorkStatus;
  currentStage: StageId;
  focusedStage: StageId;
  asideTab: AsideTabId;
  confirmMode: ConfirmMode;
  outputDir: string;
  teamNumber?: string;
  createdAt?: string;
  isDemo?: boolean;
  chatModelOverride?: string | null;
  chatEffortOverride?: EffortLevel | null;
  discussionEpoch?: DiscussionEpochInfo | null;
  discussionMemory?: string;
  activeRunId?: string | null;
  activeOpId?: string | null;
  activeOpKind?: string | null;
  cache: WorkCacheMetrics;
  tokens: WorkTokenMetrics;
  stagesDone: StageId[];
  stageDurations: Record<StageId, number>;
  logCursor: number;
  stageLogs: Record<StageId, StageLogEntry[]>;
  truncatedStageLogs?: Record<string, boolean>;
  stageTodoLogs?: Partial<Record<StageId, StageLogEntry>>;
  reviewTree?: ReviewTreeResponse | null;
  reviewTreeFailed?: boolean;
  stageDocs: Record<StageId, StageDoc>;
  messages: ChatMessage[];
  figures: FigureItem[];
  files: FileItem[];
  revisions: RevisionItem[];
}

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
  ext?: string;
  readableText?: boolean;
  previewKind?: string;
  sizeBytes?: number;
  figId?: string;
  artistId?: string;
  tplId?: string;
  palette?: PaletteId;
  previewUrl?: string;
  caption?: string;
  stage?: string;
  section?: string;
  format?: string;
  size?: string;
}

export interface ViewerWindow {
  id: string;
  kind: "figure" | "file";
  projectId?: string;
  title: string;
  sourceFile: string;
  sourcePath: string;
  fileId?: string;
  content?: string;
  artifactPath?: string;
  ext?: string;
  readableText?: boolean;
  previewKind?: string;
  sizeBytes?: number;
  figId?: string;
  artistId?: string;
  tplId?: string;
  palette?: PaletteId;
  previewUrl?: string;
  caption?: string;
  stage?: string;
  section?: string;
  format?: string;
  size?: string;
  savedPins: FigurePin[];
  draftPin: Omit<FigurePin, "id"> | null;
  selectedPinId: string | null;
  minimized: boolean;
  x: number;
  y: number;
  w: number;
  h: number;
  z: number;
}

export interface DetachedPanel {
  workId?: string;
  x: number;
  y: number;
  w: number;
  h: number;
  z: number;
  flash: boolean;
}

export interface ConnStatusBadge {
  cls: "badge-green" | "badge-yellow" | "badge-gray";
  text: string;
}

export interface RouteProviderOverride {
  apiType: ApiType | "";
  baseUrl: string;
  apiKeyMasked: string;
  apiKeyBound: boolean;
  usesCustomEndpoint: boolean;
  fetchedModels: string[];
  connStatus: ConnStatusBadge | null;
}

export interface ModelCardCapabilities {
  supportedLevels: string[];
  contextWindow: number;
  maxOutputTokens: number;
  supportsImage: boolean;
  supportsPdf: boolean;
}

export interface ModelCardItem {
  id: string;
  name: string;
  cardKind: CardKind;
  apiType: CardApiType;
  baseUrl: string;
  modelId: string;
  maxOutputTokens: number;
  contextWindowPreset: ContextWindowPreset;
  supportedLevelsOverride?: string[];
  effortMapping?: Partial<Record<EffortLevel, EffortLevel>>;
  fetchedModels?: string[];
  createdAt?: string;
  updatedAt?: string;
  apiKeyBound: boolean;
  apiKeyMasked: string;
  hostLabel?: string;
  usedBySlots: string[];
  capabilities: ModelCardCapabilities;
}

export interface UpdateCommitItem {
  sha: string;
  short_sha: string;
  message: string;
  author: string;
  date: string;
}

export interface ActiveTaskItem {
  kind: string;
  project_id: string;
  project_name: string;
  unit: string;
}

export interface SystemUpdateStatus {
  ok: boolean;
  branch: string;
  repo_url: string;
  repo_slug: string;
  install_dir: string;
  is_git_repo: boolean;
  local_sha: string;
  local_short_sha: string;
  local_date: string;
  local_message: string;
  remote_sha: string;
  remote_short_sha: string;
  remote_date: string;
  remote_message: string;
  has_update: boolean;
  behind_count: number;
  ahead_count: number;
  commits: UpdateCommitItem[];
  active_tasks: ActiveTaskItem[];
  can_update: boolean;
  checked_at: string;
  error: string;
}

export interface SystemUpdateApplyResult {
  ok: boolean;
  branch: string;
  install_dir: string;
  old_sha: string;
  old_short_sha: string;
  new_sha: string;
  new_short_sha: string;
  new_message: string;
  updated_files: number;
  removed_files: number;
  web_rebuilt: boolean;
  web_note: string;
  preserved: string[];
  backup_dir: string;
  restart_recommended: boolean;
  message: string;
}

export interface ModelSettings {
  apiType: ApiType;
  baseUrl: string;
  primaryModel: string;
  contextWindow: ContextWindowPreset;
  apiKeyMasked: string;
  apiKeyBound: boolean;
  fetchedModels: string[];
  fetchedListOpen: boolean;
  connStatus: ConnStatusBadge | null;
  chatSubagentModel: string;
  chatSubagentEffort: EffortLevel;
  stageModels: Record<StageId, string>;
  stageEfforts: Record<StageId, EffortLevel>;
  gateEfforts: Record<string, EffortLevel>;
  routeOverrides: Record<RouteSlot, RouteProviderOverride>;
  slotCardIds?: Record<string, string>;
  effortMappingStrategy?: EffortMappingStrategy;
  effortMapping?: Partial<Record<EffortLevel, EffortLevel>>;
  figureArtistModels?: Record<string, { modelId: string; baseUrl?: string; apiType?: ApiType; apiKeyBound?: boolean; apiKeyMasked?: string }>;
  visionPrimary?: { enabled: boolean; usePrimaryProvider: boolean; apiType: string; baseUrl: string; modelId: string; apiKeyBound?: boolean; apiKeyMasked?: string };
  visionSecondary?: { apiType: string; baseUrl: string; modelId: string; apiKeyBound?: boolean; apiKeyMasked?: string };
  effortResolutions?: Record<string, EffortResolutionInfo>;
  supportedEffortLevels?: string[];
}

export interface DraftUploadItem {
  name: string;
  size: string;
  file?: File;
}

export interface ConfirmDialogSpec {
  danger?: boolean;
  title: string;
  body: string;
  highlight?: string;
  okText: string;
  onConfirm: () => void;
}

export interface TextReviseDraft {
  sourceFile: string;
  fileId?: string | null;
  stage?: StageId | null;
  sectionId?: string | null;
  loc: string;
  snippet: string;
  anchorRect: { left: number; top: number; bottom: number; width: number };
}
