/* Core domain types for Studio layout, workspaces, annotations, floating windows, and settings. */

export type ThemeId = "ivory" | "dark" | "sketch" | "blueprint" | "pixel" | "editorial";

export type StageId = "U1" | "U2" | "U3" | "U4" | "U5";

export type RouteSlot = "chat" | StageId;

export type EffortLevel = "disabled" | "enabled" | "low" | "medium" | "high" | "xhigh" | "max";

export type ApiType =
  | "anthropic-messages"
  | "openai-chat-completions"
  | "openai-responses"
  | "google-generative-ai"
  | "google-interactions";

export type ContextWindowPreset = "500k" | "1m" | "model_default";

export type ConfirmMode = "manual" | "auto";

export type PaletteId = "ink" | "blue" | "mist" | "print";

export type WorkStatus = "created" | "running" | "paused" | "completed" | "failed";

export type NavItemId = "new-chat" | "portfolio" | "atlas" | "about";

export type ViewId = "workbench" | NavItemId;

export type AsideTabId = "stage-detail" | "figures" | "files" | "revisions";

export type DetachablePanelId = "figures" | "files" | "revisions" | "portfolio" | "atlas";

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

export interface WorkCacheMetrics {
  suspect?: boolean;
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
  caption: string;
  previewUrl?: string;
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
  text: string;
  quotes?: MessageQuoteDisplay[];
  regions?: ComposerRegion[];
  slots?: Array<{ items: DragItem[]; stackNo?: number }>;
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
  directPatchStatus?: string;
  process?: ThoughtEntry[];
  processLive?: boolean;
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
  | ProposalChatMessage;

export interface WorkItem {
  unitStates?: Partial<Record<StageId, { status: string; notes?: string }>>;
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
  effortResolutions?: Record<string, EffortResolutionInfo>;
  supportedEffortLevels?: string[];
}

export interface DraftUploadItem {
  name: string;
  size: string;
  file?: File;
}

export interface ConfirmDialogSpec {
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
