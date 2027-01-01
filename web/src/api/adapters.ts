/* Pure mappers converting backend workspace, figure, telemetry, and profile DTOs into Studio UI models. */

import {
  createDefaultRouteOverrides,
  createEmptyRouteOverride,
  DEFAULT_CONTESTS,
  DEFAULT_MODEL_SETTINGS,
  STAGES,
} from "../data/constants";
import { fmtBytes, fmtLocalClock } from "../lib/format";
import type {
  ChangeProposal,
  ChatMessage,
  ComposerQuote,
  ComposerRegion,
  ConfirmCountdownState,
  DragItem,
  EffortLevel,
  FigureItem,
  FileItem,
  ModelSettings,
  PaletteId,
  ProposalChatMessage,
  RevisionItem,
  RouteProviderOverride,
  StageDoc,
  StageId,
  StageLogEntry,
  WorkItem,
  WorkStatus,
} from "../types/studio";
import type {
  BackendArtifactItem,
  BackendCacheTelemetry,
  BackendChatHistoryEntry,
  BackendDirectPatchExecution,
  BackendDiscussionChatRequest,
  BackendDiscussionHistoryResponse,
  BackendFigureRecord,
  BackendModelProfile,
  BackendModelProfileResponse,
  BackendProviderConfig,
  BackendWorkflowStatus,
  BackendWorkspaceDetail,
  BackendWorkspaceDocumentsResponse,
  BackendWorkspaceLogsResponse,
  BackendWorkspaceMeta,
  BackendWorkspaceRevisionsResponse,
} from "./client";

const STAGE_ORDER: StageId[] = ["U1", "U2", "U3", "U4", "U5"];
const VALID_EFFORTS = new Set<EffortLevel>(["disabled", "enabled", "low", "medium", "high", "xhigh", "max"]);

function sanitizeEffort(val: string | undefined, fallback: EffortLevel): EffortLevel {
  if (val && VALID_EFFORTS.has(val as EffortLevel)) return val as EffortLevel;
  return fallback;
}

function sanitizePalette(val: string | undefined): PaletteId {
  const cleaned = String(val || "").trim();
  if (cleaned) return cleaned;
  return "qinglan";
}

function normalizeBaseUrl(url?: string): string {
  return (url || "").trim().replace(/\/+$/, "");
}

function hydrateSlotOverride(
  providerCfg: { apiType?: ModelSettings["apiType"]; baseUrl?: string } | null | undefined,
  primary: { apiType: ModelSettings["apiType"]; baseUrl: string },
  cred: { api_key_bound?: boolean; api_key_masked?: string; uses_custom_endpoint?: boolean } | undefined,
  prevOverride?: RouteProviderOverride,
): RouteProviderOverride {
  const base = prevOverride ? { ...prevOverride } : createEmptyRouteOverride();
  const primaryUrlNorm = normalizeBaseUrl(primary.baseUrl);
  const slotUrlRaw = (providerCfg?.baseUrl || "").trim();
  const slotUrlNorm = normalizeBaseUrl(slotUrlRaw);
  const slotApiType = providerCfg?.apiType || "";
  const urlDiffers = Boolean(slotUrlNorm && slotUrlNorm !== primaryUrlNorm);
  const apiDiffers = Boolean(slotApiType && slotApiType !== primary.apiType);
  const usesCustom = Boolean(cred?.uses_custom_endpoint || urlDiffers || apiDiffers);

  return {
    ...base,
    apiType: usesCustom ? (slotApiType || primary.apiType) : "",
    baseUrl: urlDiffers ? slotUrlRaw : usesCustom && slotUrlRaw ? slotUrlRaw : "",
    apiKeyMasked: cred?.api_key_masked || "",
    apiKeyBound: Boolean(cred?.api_key_bound),
    usesCustomEndpoint: usesCustom,
    fetchedModels: base.fetchedModels || [],
    connStatus: base.connStatus || null,
  };
}

export function profileResponseToSettings(
  resp: BackendModelProfileResponse,
  prev: ModelSettings = DEFAULT_MODEL_SETTINGS,
): ModelSettings {
  const p = resp.profile;
  const primaryApiType = p.provider.apiType || prev.apiType;
  const primaryBaseUrl = p.provider.baseUrl ?? prev.baseUrl;
  const primaryModel = p.provider.modelId ?? prev.primaryModel;
  const stageModels = { ...prev.stageModels };
  const stageEfforts = { ...DEFAULT_MODEL_SETTINGS.stageEfforts };
  // A missing role override means inheritance, even after switching profiles.
  const gateEfforts = { ...DEFAULT_MODEL_SETTINGS.gateEfforts };
  const prevRoutes = prev.routeOverrides || createDefaultRouteOverrides();
  const routeOverrides = createDefaultRouteOverrides();

  routeOverrides.chat = hydrateSlotOverride(
    p.chatSubagentProvider,
    { apiType: primaryApiType, baseUrl: primaryBaseUrl },
    resp.route_credentials?.chat,
    prevRoutes.chat,
  );

  for (const stg of STAGE_ORDER) {
    const ov = p.unitModelOverrides?.[stg];
    stageEfforts[stg] = sanitizeEffort(p.effortByUnit?.[stg], stageEfforts[stg]);
    routeOverrides[stg] = hydrateSlotOverride(
      ov,
      { apiType: primaryApiType, baseUrl: primaryBaseUrl },
      resp.route_credentials?.[stg],
      prevRoutes[stg],
    );
    const rawModel = ov?.modelId || "";
    stageModels[stg] = rawModel === primaryModel && !routeOverrides[stg].usesCustomEndpoint ? "" : rawModel;
  }
  if (p.effortOverridesByRole) {
    for (const [k, v] of Object.entries(p.effortOverridesByRole)) {
      gateEfforts[k] = sanitizeEffort(v, gateEfforts[k] || "medium");
    }
  }

  const chatModelFromProvider = p.chatSubagentProvider?.modelId || "";
  const chatSubagentModel =
    p.chatSubagentModel ||
    (chatModelFromProvider && chatModelFromProvider !== primaryModel ? chatModelFromProvider : "");

  const figureArtistModels: NonNullable<ModelSettings["figureArtistModels"]> = {};
  for (const aid of ["artist_1", "artist_2", "artist_3", "artist_4"]) {
    const aov = p.figureArtistOverrides?.[aid];
    const acred = resp.route_credentials?.[aid];
    if (aov || acred?.api_key_bound) {
      figureArtistModels[aid] = {
        modelId: aov?.modelId || "",
        baseUrl: aov?.baseUrl || "",
        apiType: aov?.apiType,
        apiKeyBound: Boolean(acred?.api_key_bound),
        apiKeyMasked: acred?.api_key_masked || "",
      };
    }
  }
  const rawVis = (p.vision || {}) as Record<string, unknown>;
  const visCred = resp.route_credentials?.vision;
  const visSecCred = resp.route_credentials?.visionSecondary || resp.route_credentials?.vision_secondary;

  return {
    ...prev,
    apiType: primaryApiType,
    baseUrl: primaryBaseUrl,
    primaryModel,
    contextWindow: p.contextWindowPreset || prev.contextWindow,
    apiKeyMasked: resp.api_key_masked || "",
    apiKeyBound: Boolean(resp.api_key_bound),
    chatSubagentModel,
    chatSubagentEffort: sanitizeEffort(p.chatSubagentEffort, prev.chatSubagentEffort),
    stageModels,
    stageEfforts,
    gateEfforts,
    routeOverrides,
    slotCardIds: { ...(p.slotCardIds || {}) },
    effortMappingStrategy: p.effortMappingStrategy === "cost_first" ? "cost_first" : "quality_first",
    effortMapping: { ...(p.effortMapping || {}) },
    figureArtistModels,
    visionPrimary: {
      enabled: rawVis.enabled !== false,
      usePrimaryProvider: rawVis.usePrimaryProvider !== false,
      apiType: String(rawVis.apiType || ""),
      baseUrl: String(rawVis.baseUrl || ""),
      modelId: String(rawVis.modelId || ""),
      apiKeyBound: Boolean(visCred?.api_key_bound),
      apiKeyMasked: visCred?.api_key_masked || "",
    },
    visionSecondary: {
      apiType: String(rawVis.secondaryApiType || ""),
      baseUrl: String(rawVis.secondaryBaseUrl || ""),
      modelId: String(rawVis.secondaryModelId || ""),
      apiKeyBound: Boolean(visSecCred?.api_key_bound),
      apiKeyMasked: visSecCred?.api_key_masked || "",
    },
    effortResolutions: resp.effort_resolutions || prev.effortResolutions,
    supportedEffortLevels: resp.supported_levels || prev.supportedEffortLevels,
  };
}

function buildProviderOverrideConfig(
  next: { id: string; apiType: ModelSettings["apiType"]; baseUrl: string; modelId: string },
  prevOv?: BackendProviderConfig | null,
  defaultMaxOutputTokens?: number,
): BackendProviderConfig {
  const out: BackendProviderConfig = {
    id: next.id,
    apiType: next.apiType,
    baseUrl: next.baseUrl,
    modelId: next.modelId,
  };
  if (prevOv?.maxOutputTokens !== undefined) {
    out.maxOutputTokens = prevOv.maxOutputTokens;
  } else if (defaultMaxOutputTokens !== undefined) {
    out.maxOutputTokens = defaultMaxOutputTokens;
  }
  const sameEndpointAndModel = Boolean(
    prevOv &&
      prevOv.apiType === next.apiType &&
      normalizeBaseUrl(prevOv.baseUrl) === normalizeBaseUrl(next.baseUrl) &&
      (prevOv.modelId || "").trim() === next.modelId.trim(),
  );
  if (sameEndpointAndModel) {
    if (prevOv?.supportedLevelsOverride?.length) {
      out.supportedLevelsOverride = [...prevOv.supportedLevelsOverride];
    }
    if (prevOv?.effortMapping && Object.keys(prevOv.effortMapping).length > 0) {
      out.effortMapping = { ...prevOv.effortMapping };
    }
  }
  return out;
}

export function settingsToBackendProfile(
  settings: ModelSettings,
  baseProfile?: BackendModelProfile | null,
): BackendModelProfile {
  const routes = settings.routeOverrides || createDefaultRouteOverrides();
  const unitModelOverrides: Record<string, BackendProviderConfig> = {};
  for (const stg of STAGE_ORDER) {
    const ov = routes[stg];
    const modelId = (settings.stageModels[stg] || "").trim();
    const customUrl = (ov?.baseUrl || "").trim();
    const customApi = ov?.apiType || "";
    if (modelId || customUrl || customApi) {
      unitModelOverrides[stg] = buildProviderOverrideConfig(
        {
          id: stg.toLowerCase(),
          apiType: customApi || settings.apiType,
          baseUrl: customUrl || settings.baseUrl,
          modelId: modelId || settings.primaryModel,
        },
        baseProfile?.unitModelOverrides?.[stg],
      );
    }
  }

  const chatOv = routes.chat;
  const chatCustomUrl = (chatOv?.baseUrl || "").trim();
  const chatCustomApi = chatOv?.apiType || "";
  const chatModel = settings.chatSubagentModel.trim();
  const chatSubagentProvider =
    chatCustomUrl || chatCustomApi
      ? buildProviderOverrideConfig(
          {
            id: "chat",
            apiType: chatCustomApi || settings.apiType,
            baseUrl: chatCustomUrl || settings.baseUrl,
            modelId: chatModel || settings.primaryModel,
          },
          baseProfile?.chatSubagentProvider,
          32768,
        )
      : null;

  const figureArtistOverrides: Record<string, BackendProviderConfig> = {};
  for (const aid of ["artist_1", "artist_2", "artist_3", "artist_4"]) {
    const aov = settings.figureArtistModels?.[aid];
    const mId = (aov?.modelId || "").trim();
    const bUrl = (aov?.baseUrl || "").trim();
    const customApi = aov?.apiType || "";
    if (mId || bUrl || customApi) {
      const u4Ov = unitModelOverrides.U4;
      figureArtistOverrides[aid] = buildProviderOverrideConfig(
        {
          id: aid,
          apiType: customApi || u4Ov?.apiType || settings.apiType,
          baseUrl: bUrl || u4Ov?.baseUrl || settings.baseUrl,
          modelId: mId || u4Ov?.modelId || settings.primaryModel,
        },
        baseProfile?.figureArtistOverrides?.[aid],
      );
    }
  }
  const mergedVision = {
    ...(baseProfile?.vision || {}),
    ...(settings.visionPrimary
      ? {
          enabled: settings.visionPrimary.enabled,
          usePrimaryProvider: settings.visionPrimary.usePrimaryProvider,
          apiType: settings.visionPrimary.apiType || "",
          baseUrl: settings.visionPrimary.baseUrl || "",
          modelId: settings.visionPrimary.modelId || "",
        }
      : {}),
    ...(settings.visionSecondary
      ? {
          secondaryApiType: settings.visionSecondary.apiType || "",
          secondaryBaseUrl: settings.visionSecondary.baseUrl || "",
          secondaryModelId: settings.visionSecondary.modelId || "",
        }
      : {}),
  };

  const cleanedEffortMapping: Partial<Record<EffortLevel, EffortLevel>> = {};
  for (const [k, v] of Object.entries(settings.effortMapping || {})) {
    if (v && VALID_EFFORTS.has(v as EffortLevel)) {
      cleanedEffortMapping[k as EffortLevel] = v as EffortLevel;
    }
  }
  const cleanedSlotCards: Record<string, string> = {};
  for (const [slot, cid] of Object.entries(settings.slotCardIds || {})) {
    const trimmed = String(cid || "").trim();
    if (trimmed) cleanedSlotCards[slot] = trimmed;
  }

  return {
    ...(baseProfile || {}),
    schemaVersion: baseProfile?.schemaVersion ?? 1,
    provider: {
      ...(baseProfile?.provider || {}),
      id: "primary",
      apiType: settings.apiType,
      baseUrl: settings.baseUrl,
      modelId: settings.primaryModel,
      maxOutputTokens: baseProfile?.provider?.maxOutputTokens ?? 32768,
    },
    contextWindowPreset: settings.contextWindow,
    effortPreset: "custom",
    effortMappingStrategy: settings.effortMappingStrategy || "quality_first",
    effortMapping: cleanedEffortMapping,
    slotCardIds: cleanedSlotCards,
    effortByUnit: { ...settings.stageEfforts },
    effortOverridesByRole: { ...settings.gateEfforts },
    unitModelOverrides,
    figureArtistOverrides,
    chatSubagentModel: chatModel,
    chatSubagentEffort: settings.chatSubagentEffort,
    chatSubagentProvider,
    vision: mergedVision,
  };
}

function classifyArtifactKind(name: string, folder: string): string {
  const low = name.toLowerCase();
  if (folder === "论文" || low.endsWith(".pdf")) return "论文";
  if (low.endsWith(".md") || low.endsWith(".txt")) return "报告";
  if (low.endsWith(".py") || low.endsWith(".m") || low.endsWith(".tex")) return "源码";
  if (low.endsWith(".csv") || low.endsWith(".xlsx") || low.endsWith(".json")) return "数据";
  return folder || "产物";
}

function inferArtifactStage(name: string, folder: string): string {
  const low = `${folder}/${name}`.toLowerCase();
  if (low.includes("u1") || low.includes("原始数据") || low.includes("intake")) return "阶段 1";
  if (low.includes("u2") || low.includes("model")) return "阶段 2";
  if (low.includes("u3") || low.includes("solve") || low.includes("result")) return "阶段 3";
  if (low.includes("u4") || low.includes("fig")) return "阶段 4";
  return "阶段 5";
}

export function stageLabel(stageId: string): string {
  const s = STAGES.find((x) => x.id === stageId);
  return s ? `阶段 ${s.num}（${s.title}）` : stageId;
}

export function formatForkBaseLabel(baseSource?: string, baseUnit?: string): string {
  const unitTxt = baseUnit ? stageLabel(baseUnit) : "当前工作区";
  if (baseSource === "idle_current") return `基于${unitTxt}快照`;
  if (baseSource === "turn_checkpoint") return `基于${unitTxt}检查点`;
  if (baseSource === "previous_unit") return `基于上游${unitTxt}快照`;
  return "独立只读会话";
}

export function formatExecutionModeHint(mode?: string): string {
  if (mode === "running_mailbox") return "将在当前阶段运行中平滑注入调整，不中断正在执行的任务";
  if (mode === "abort_and_restart") return "将保存新决策并重新执行该阶段，确保上下文与上游产物一致";
  return "将按依赖范围局部热修受影响内容，并生成可撤销快照";
}

export function formatExecutionOutcome(mode?: string, unit?: string): string {
  const unitTxt = unit ? stageLabel(unit) : "目标阶段";
  if (mode === "running_mailbox") return `已向运行中的${unitTxt}平滑注入调整`;
  if (mode === "abort_and_restart") return `已保存决策并重新启动${unitTxt}`;
  if (mode === "focus_patch") return "已通过局部热修生效并保留可撤销快照";
  if (mode === "decision_recorded") return "已记录决策并同步至锚点约束";
  return "修改已提交并生效";
}

export interface DirectPatchBadgeView {
  text: string;
  tone: "ok" | "running" | "queued" | "warn" | "error";
  jobId?: string;
  opId?: string;
}

export function formatDirectPatchExecution(
  dpExec?: BackendDirectPatchExecution | Record<string, unknown> | null,
): DirectPatchBadgeView | undefined {
  if (!dpExec || typeof dpExec !== "object") return undefined;
  const raw = dpExec as BackendDirectPatchExecution;
  const status = raw.status;
  const mode = raw.mode;
  const figTag = raw.fig_id ? `（${raw.fig_id}）` : "";
  const jobId = typeof raw.patch_job_id === "string" && raw.patch_job_id ? raw.patch_job_id : undefined;
  const opId = typeof raw.op_id === "string" && raw.op_id ? raw.op_id : undefined;

  if (status === "running" || (raw.dispatched && raw.async && !status)) {
    return {
      text:
        mode === "figure_redo"
          ? `正在后台执行配图局部重绘${figTag}…`
          : `正在后台执行局部热修${figTag}…`,
      tone: "running",
      jobId,
      opId,
    };
  }
  if (status === "completed" || (raw.dispatched && !raw.async && status !== "failed" && status !== "cancelled")) {
    return {
      text:
        mode === "figure_redo"
          ? `配图局部重绘预览已生成${figTag}`
          : `局部热修已生效并生成可撤销快照${figTag}`,
      tone: "ok",
      jobId,
    };
  }
  if (status === "queued" || raw.queued) {
    const posTxt = typeof raw.position === "number" && raw.position > 1 ? `（队列第 ${raw.position} 位）` : "";
    return {
      text: `工作区运行中，补丁已入队${posTxt}，当前阶段结束后将自动执行`,
      tone: "queued",
      jobId,
    };
  }
  if (status === "cancelled") {
    return { text: `已停止该局部修改${figTag}`, tone: "warn", jobId };
  }
  if (raw.reason === "workspace_running") {
    return {
      text: "未执行：工作区运行中，请等待当前阶段结束后重试",
      tone: "warn",
      jobId,
    };
  }
  if (raw.reason === "figure_not_found") {
    return {
      text: `未执行：未在工作区找到目标图件${figTag}`,
      tone: "warn",
      jobId,
    };
  }
  if (raw.reason === "nodes_not_found") {
    return {
      text: "未执行：未在依赖图中匹配到目标节点",
      tone: "warn",
      jobId,
    };
  }
  if (raw.reason === "no_target") {
    return {
      text: "未执行：缺少明确的修改目标",
      tone: "warn",
      jobId,
    };
  }
  if (status === "failed" || raw.error) {
    const rb = raw.rolled_back ? "（已自动回滚）" : "";
    return {
      text: `局部修改未生效${rb}：${raw.error || "执行失败"}`,
      tone: "error",
      jobId,
    };
  }
  return undefined;
}

function parseLineRange(loc?: string): { start_line?: number; end_line?: number } {
  if (!loc) return {};
  const rangeMatch = loc.match(/(\d+)\s*[–—\-~]\s*(\d+)/);
  if (rangeMatch) {
    return { start_line: Number(rangeMatch[1]), end_line: Number(rangeMatch[2]) };
  }
  const singleMatch = loc.match(/(\d+)/);
  if (singleMatch) {
    const n = Number(singleMatch[1]);
    return { start_line: n, end_line: n };
  }
  return {};
}

export function buildDiscussionPayload(params: {
  text: string;
  clientMsgId?: string;
  quotes: ComposerQuote[];
  regions: ComposerRegion[];
  slots: Array<{ items: DragItem[]; stackNo?: number }>;
  modelOverride?: string | null;
  effortOverride?: EffortLevel | null;
}): BackendDiscussionChatRequest {
  const hasChatQuote = params.quotes.some((q) => q.sourceFile.startsWith("对话"));
  const fallbackMessage = hasChatQuote
    ? "请针对以上引用的对话内容回答。"
    : params.quotes.length
    ? "请按以上文件定位与修改说明分析并处理。"
    : params.regions.length
      ? "请按以上图片定点标注分析并处理。"
      : "请按拖入的图片关系分析并处理。";
  const message = params.text.trim() || fallbackMessage;

  const quotes = params.quotes.map((q) => {
    const lines = parseLineRange(q.loc);
    return {
      file_path: q.sourceFile,
      ...lines,
      excerpt: q.loc === "全文" ? "" : q.snippet || "",
      loc: q.loc || "",
      note: q.note || "",
      source_kind: q.sourceFile.startsWith("对话") ? "chat" : "file",
    };
  });

  const regions = params.regions.map((rg) => {
    const pin = rg.pin;
    const isBox = pin.mode === "box" && pin.x1 !== undefined && pin.x2 !== undefined && pin.y1 !== undefined && pin.y2 !== undefined;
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

  let stackSeq = 0;
  const stacks = params.slots.map((sl, idx) => {
    const isStack = sl.items.length > 1;
    const sno = isStack ? sl.stackNo || ++stackSeq : undefined;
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

  return {
    message,
    ...(params.clientMsgId ? { client_msg_id: params.clientMsgId } : {}),
    quotes,
    regions,
    stacks,
    model_override: (params.modelOverride || "").trim(),
    effort_override: params.effortOverride || "",
  };
}

export function chatHistoryToMessages(
  history: BackendChatHistoryEntry[],
  pendingProposal?: ChangeProposal | null,
): ChatMessage[] {
  const messages: ChatMessage[] = [];
  const proposalIdxById = new Map<string, number>();

  for (const entry of history) {
    if (entry.role === "user") {
      const quotes = (entry.quotes || []).map((q) => {
        const lineLoc =
          q.loc ||
          (q.start_line
            ? q.end_line && q.end_line !== q.start_line
              ? `第 ${q.start_line}–${q.end_line} 行`
              : `第 ${q.start_line} 行`
            : "");
        return {
          source: [q.file_path, lineLoc].filter(Boolean).join(" · "),
          snippet: q.excerpt || "",
          note: q.note || "",
        };
      });
      const regions: ComposerRegion[] = (entry.regions || []).map((rg, idx) => ({
        pinId: `hist-pin-${idx}`,
        winId: "",
        figId: rg.fig_id || null,
        sourceFile: rg.file_path || rg.fig_id || "配图",
        regionLabel: rg.region_label || (rg.width ? `框选 (${Math.round(rg.x || 0)}%, ${Math.round(rg.y || 0)}%)` : "定点标注"),
        note: rg.note || "",
        pin: {
          id: `hist-pin-${idx}`,
          mode: rg.width ? "box" : "point",
          cx: rg.x || 0,
          cy: rg.y || 0,
          regionLabel: rg.region_label || "标注区域",
          note: rg.note || "",
        },
      }));
      let stackSeq = 0;
      const slots = (entry.stacks || []).map((st) => {
        const items: DragItem[] = (st.items || []).map((it, idx) => ({
          kind: it.kind === "atlas" ? "atlas" : "figure",
          id: String(it.id || it.fig_id || `item-${idx}`),
          tplId: String(it.tpl_id || "flow-t001"),
          palette: sanitizePalette(typeof it.palette === "string" ? it.palette : undefined),
          title: String(it.title || it.file_path || "配图"),
          file: String(it.file_path || ""),
        }));
        const matchNo = st.label?.match(/叠放\s*(\d+)/);
        const stackNo = items.length > 1 ? (matchNo ? Number(matchNo[1]) : ++stackSeq) : undefined;
        return { items, stackNo };
      });
      messages.push({
        type: "user",
        clientMsgId: entry.client_msg_id || undefined,
        timestamp: entry.timestamp ? fmtLocalClock(entry.timestamp) : undefined,
        sendStatus: "sent",
        text: entry.message || "",
        quotes: quotes.length ? quotes : undefined,
        regions: regions.length ? regions : undefined,
        slots: slots.length ? slots : undefined,
      });
      continue;
    }

    if (entry.role === "assistant") {
      const ok = entry.ok !== false;
      const text = ok ? entry.reply || "" : entry.error || entry.reply || "讨论子代理处理失败。";
      if (text) {
        const process = (entry.thinking || []).map((t) => ({
          ts: t.ts ? fmtLocalClock(t.ts) : undefined,
          text: t.kind === "tool" ? `调用工具 ${t.tool || ""}` : t.text,
          kind: (t.kind === "tool" ? "tool" : "thinking") as "tool" | "thinking",
          detail: t.kind === "tool" ? t.arguments || "" : t.text,
          tool: t.tool,
        }));
        const dpBadge =
          entry.action === "direct_local_patch"
            ? formatDirectPatchExecution(entry.direct_patch_execution)
            : undefined;
        messages.push({
          type: "agent",
          text,
          modelId: entry.model_id,
          effort: entry.effort,
          baseUnit: entry.base_unit,
          baseSource: entry.base_source,
          action: entry.action,
          isError: !ok,
          directPatchStatus: dpBadge?.text,
          directPatchTone: dpBadge?.tone,
          directPatchJobId: dpBadge?.jobId,
          directPatchOpId: dpBadge?.opId,
          process: process.length ? process : undefined,
        });
      }
      if (entry.proposal && entry.proposal.proposal_id) {
        const isCurrentPending =
          pendingProposal && pendingProposal.proposal_id === entry.proposal.proposal_id && pendingProposal.status === "pending";
        const prop: ChangeProposal = {
          ...entry.proposal,
          status: isCurrentPending ? "pending" : entry.proposal.status || "pending",
        };
        proposalIdxById.set(prop.proposal_id, messages.length);
        messages.push({ type: "proposal", proposal: prop });
      }
      continue;
    }

    if (entry.role === "system" && entry.event === "auto_repair_started") {
      const rawUnit = String(entry.unit || "U2").toUpperCase();
      const stage: StageId = STAGE_ORDER.includes(rawUnit as StageId) ? (rawUnit as StageId) : "U2";
      const roundIndex = Number(entry.round_index || 1);
      const codes = Array.isArray(entry.issue_codes) ? entry.issue_codes.map((c) => String(c)) : [];
      messages.push({
        type: "repair",
        stage,
        roundIndex,
        sourceUnit: entry.source_unit || undefined,
        issueCount: Number(entry.issue_count || codes.length || 0),
        issueCodes: codes,
        summary: entry.summary || undefined,
        timestamp: entry.timestamp ? fmtLocalClock(entry.timestamp) : undefined,
      });
      continue;
    }

    if (entry.role === "system" && entry.proposal_id) {
      const targetIdx = proposalIdxById.get(entry.proposal_id);
      if (targetIdx !== undefined) {
        const cur = messages[targetIdx];
        if (cur && cur.type === "proposal") {
          if (entry.event === "proposal_committed") {
            messages[targetIdx] = {
              ...cur,
              proposal: { ...cur.proposal, status: "committed" },
              executionNote: formatExecutionOutcome(entry.execution_mode, cur.proposal.target_unit),
            };
          } else if (entry.event === "proposal_dismissed") {
            messages[targetIdx] = {
              ...cur,
              proposal: { ...cur.proposal, status: "dismissed" },
            };
          }
        }
      }
    }
  }

  if (pendingProposal && pendingProposal.status === "pending" && !proposalIdxById.has(pendingProposal.proposal_id)) {
    messages.push({ type: "proposal", proposal: pendingProposal });
  }

  // Mark any stale older pending proposal that is no longer the active epoch's pendingProposal as dismissed.
  const activePendingId = pendingProposal?.status === "pending" ? pendingProposal.proposal_id : null;
  return messages.map((m) => {
    if (m.type !== "proposal") return m;
    if (m.proposal.status === "pending" && activePendingId && m.proposal.proposal_id !== activePendingId) {
      return { ...m, proposal: { ...m.proposal, status: "dismissed" } } satisfies ProposalChatMessage;
    }
    if (m.proposal.status === "pending" && !activePendingId) {
      return { ...m, proposal: { ...m.proposal, status: "dismissed" } } satisfies ProposalChatMessage;
    }
    return m;
  });
}

export function applyCountdownToMessages(
  messages: ChatMessage[],
  countdown: ConfirmCountdownState | null | undefined,
  fallbackSummary?: string,
): ChatMessage[] {
  if (!countdown) return messages;
  if (countdown.state === "cancelled" || countdown.state === "expired") {
    return messages.filter((m) => m.type !== "confirm");
  }
  const rem = Math.max(0, Math.round(countdown.remaining_seconds));
  const tot = Math.max(1, Math.round(countdown.total_seconds || 300));
  const paused = countdown.state === "paused";
  const existingIdx = messages.findIndex((m) => m.type === "confirm");
  if (existingIdx >= 0) {
    return messages.map((m, idx) =>
      idx === existingIdx && m.type === "confirm"
        ? {
            ...m,
            stage: countdown.unit || m.stage,
            remainingSec: rem,
            totalSec: tot,
            paused,
            pauseReason: countdown.reason,
          }
        : m,
    );
  }
  const stg = countdown.unit || "U1";
  const curIdx = STAGE_ORDER.indexOf(stg);
  const nextStg = curIdx >= 0 && curIdx < STAGES.length - 1 ? STAGES[curIdx + 1] : null;
  return [
    ...messages,
    {
      type: "confirm",
      stage: stg,
      remainingSec: rem,
      totalSec: tot,
      paused,
      pauseReason: countdown.reason,
      summary:
        fallbackSummary ||
        (nextStg
          ? `${stageLabel(stg)}结果已就绪。确认无误后将进入「${nextStg.num} ${nextStg.title}」。`
          : `${stageLabel(stg)}等待确认。`),
    },
  ];
}

export function backendFiguresToItems(figures: BackendFigureRecord[]): FigureItem[] {
  return figures.map((f, idx) => ({
    id: f.fig_id || `fig-${idx + 1}`,
    file: f.png_path || f.pdf_path || `work/figures/${f.fig_id}.png`,
    stage: f.stage || "阶段 4",
    section: f.section || "论文配图",
    format: [f.pdf_path && "PDF", f.png_path?.split(".").pop()?.toUpperCase()].filter(Boolean).join(" / ") || "—",
    size: "—",
    title: f.title || f.fig_id,
    tplId: f.template_id || "flow-t001",
    palette: sanitizePalette(f.palette),
    cmapId: f.cmap_id || undefined,
    caption: f.caption || "",
    previewUrl: f.preview_url,
    hasScene: Boolean(f.has_scene),
    hasOverlay: Boolean(f.has_overlay),
    workbenchMode:
      f.workbench_mode === "html_live" || f.workbench_mode === "scene" || f.workbench_mode === "data"
        ? f.workbench_mode
        : undefined,
    candidatesCount: Number(f.candidates_count || 0),
    selectedCandidate: f.selected_candidate || undefined,
  }));
}

export function workspaceMetaToWorkItem(
  meta: BackendWorkspaceMeta,
  detail?: BackendWorkspaceDetail | null,
  artifacts: BackendArtifactItem[] = [],
  figures: BackendFigureRecord[] = [],
  telemetry?: BackendCacheTelemetry | null,
  statusResp?: BackendWorkflowStatus | null,
  chatHist?: BackendDiscussionHistoryResponse | null,
  logsResp?: BackendWorkspaceLogsResponse | null,
  docsResp?: BackendWorkspaceDocumentsResponse | null,
  revsResp?: BackendWorkspaceRevisionsResponse | null,
): WorkItem {
  const contest = DEFAULT_CONTESTS.find((c) => c.id === meta.contest.toLowerCase());
  const units = statusResp?.units || meta.unit_states || {};
  const normalizedUnitStates: NonNullable<WorkItem["unitStates"]> = {};
  for (const u of STAGE_ORDER) {
    const raw = units[u];
    if (raw) {
      normalizedUnitStates[u] = {
        status: raw.status,
        notes: raw.notes,
        repairRounds: Number(raw.repair_rounds ?? raw.rounds ?? 0) || 0,
      };
    }
  }
  const pausedUnit = STAGE_ORDER.find((u) => units[u]?.status === "paused_confirm") || null;
  const runningUnit = STAGE_ORDER.find((u) => units[u]?.status === "running") || null;
  const passedUnits = STAGE_ORDER.filter((u) => units[u]?.status === "passed");
  // Earlier incomplete work takes precedence over stale failures from later attempts.
  const interruptedUnit = STAGE_ORDER.find((u) =>
    ["pending", "failed", "unavailable", "cancelled", "paused_confirm"].includes(units[u]?.status || "")
  );
  const nextUnit = STAGE_ORDER.find((u) => units[u]?.status !== "passed");
  const currentStage: StageId =
    runningUnit ||
    interruptedUnit ||
    (passedUnits.length > 0 ? nextUnit || "U5" : null) ||
    (meta.current_unit && STAGE_ORDER.includes(meta.current_unit) ? meta.current_unit : "U1");

  let workStatus: WorkStatus = meta.status;
  if (statusResp || meta.unit_states) {
    if (statusResp?.running || runningUnit) workStatus = "running";
    else if (passedUnits.length === STAGE_ORDER.length) workStatus = "completed";
    else if (units[currentStage]?.status === "failed") workStatus = "failed";
    else if (interruptedUnit || passedUnits.length > 0) workStatus = "paused";
  }

  const curIdx = STAGE_ORDER.indexOf(currentStage);
  const stagesDone: StageId[] =
    passedUnits.length > 0
      ? passedUnits
      : workStatus === "completed"
        ? [...STAGE_ORDER]
        : STAGE_ORDER.slice(0, Math.max(0, curIdx));

  const stageDocs = {} as Record<StageId, StageDoc>;
  const stageLogs = {} as Record<StageId, StageLogEntry[]>;
  const rawDurations = statusResp?.stage_durations || meta.stage_durations || {};
  const stageDurations: Record<StageId, number> = {
    U1: Number(rawDurations.U1 || 0),
    U2: Number(rawDurations.U2 || 0),
    U3: Number(rawDurations.U3 || 0),
    U4: Number(rawDurations.U4 || 0),
    U5: Number(rawDurations.U5 || 0),
  };

  for (const s of STAGES) {
    const backendStageDoc = docsResp?.stage_docs?.[s.id];
    if (backendStageDoc && backendStageDoc.sections?.length > 0) {
      stageDocs[s.id] = {
        sourceFile: backendStageDoc.sourceFile,
        title: backendStageDoc.title,
        sections: backendStageDoc.sections,
      };
    } else {
      const digest = detail?.digests?.[s.id];
      const summaryText =
        digest && typeof digest.summary === "string"
          ? digest.summary
          : digest && typeof digest.notes === "string" && digest.notes.trim()
            ? digest.notes.trim()
            : stagesDone.includes(s.id)
              ? `阶段 ${s.num}（${s.title}）已完成。`
              : s.id === currentStage
                ? `当前处于阶段 ${s.num}（${s.title}）。`
                : `等待上游阶段完成后执行。`;
      stageDocs[s.id] = {
        sourceFile: `${s.id}_${s.title}.md`,
        title: `${s.id} ${s.title}`,
        sections: [{ id: `${meta.project_id}-${s.id}-1`, heading: "阶段摘要", body: summaryText }],
      };
    }
    stageLogs[s.id] = logsResp?.by_unit?.[s.id]
      ? logsResp.by_unit[s.id].map((l) => ({ ...l, ts: fmtLocalClock(l.ts) }))
      : [];
  }

  const metrics = telemetryToWorkMetrics(telemetry, meta.telemetry_summary?.weighted_hit_rate);

  const mappedFigures: FigureItem[] = backendFiguresToItems(figures);

  const mappedFiles: FileItem[] =
    docsResp
      ? docsResp.documents.map((d) => ({
          id: "doc-" + d.rel_path,
          version: d.version || d.mtime,
          name: d.rel_path,
          kind: d.kind || classifyArtifactKind(d.name, d.source),
          size: fmtBytes(d.size_bytes),
          stage: d.stage || inferArtifactStage(d.name, d.source),
          content: "",
          artifactPath: d.rel_path,
          ext: d.ext,
          readableText: d.readable_text,
          previewKind: d.preview_kind,
          sourceKind: d.source,
          sizeBytes: d.size_bytes,
        }))
      : artifacts.map((a) => {
          const rel = a.relative_path || a.path || a.name;
          const extMatch = /\.([a-z0-9]+)$/i.exec(a.name);
          const ext = extMatch ? `.${extMatch[1].toLowerCase()}` : "";
          return {
            id: "doc-" + (rel.startsWith("产物/") ? rel : "产物/" + rel),
            version: a.mtime,
            name: rel,
            kind: classifyArtifactKind(a.name, a.folder),
            size: fmtBytes(a.size_bytes),
            stage: inferArtifactStage(a.name, a.folder),
            content: "",
            artifactPath: rel.startsWith("产物/") ? rel : `产物/${rel}`,
            ext,
            readableText: undefined,
            sizeBytes: a.size_bytes,
          };
        });

  const mappedRevisions: RevisionItem[] = (revsResp?.revisions || []).map((r) => ({
    id: r.id || r.patch_id,
    time: r.created_at ? r.created_at.slice(11, 19) || r.created_at.slice(0, 16) : "—",
    stage: r.stage || "局部修订",
    sourceFile: r.source_file || undefined,
    figId: r.fig_id || undefined,
    regionLabel: r.region_label || undefined,
    summary: r.summary,
    beforeContent: r.before_content ?? undefined,
    afterContent: r.after_content ?? undefined,
    beforeCaption: r.before_caption ?? undefined,
    afterCaption: r.after_caption ?? undefined,
    beforeTplId: r.before_tpl_id || undefined,
    beforePalette: r.before_palette ? sanitizePalette(r.before_palette) : undefined,
    afterTplId: r.after_tpl_id || undefined,
    afterPalette: r.after_palette ? sanitizePalette(r.after_palette) : undefined,
    undone: Boolean(r.undone),
  }));

  const currentLogs = stageLogs[currentStage] || [];
  const stepLogs: StageLogEntry[] =
    currentLogs.length > 0
      ? currentLogs.slice(-30)
      : [
          {
            ts: (meta.updated_at || "").slice(11, 19) || "就绪",
            text: units[currentStage]?.notes?.trim() || `已载入工作区 ${meta.project_id}`,
          },
        ];

  const curRepairRounds = normalizedUnitStates[currentStage]?.repairRounds || 0;
  const headerMessages: ChatMessage[] = [
    {
      type: "steps",
      stage: currentStage,
      title:
        workStatus === "completed"
          ? "全部 5 个阶段已完成交付"
          : workStatus === "running"
            ? curRepairRounds > 0
              ? `正在返修阶段 ${curIdx + 1}（${STAGES[curIdx].title}）· 第 ${curRepairRounds} 轮`
              : `正在运行阶段 ${curIdx + 1}（${STAGES[curIdx].title}）`
            : workStatus === "failed" ? stageLabel(currentStage) + "执行失败"
            : units[currentStage]?.status === "unavailable" ? stageLabel(currentStage) + "检查未完成，可继续推进"
            : units[currentStage]?.status === "cancelled" ? stageLabel(currentStage) + "已停止"
            : units[currentStage]?.status === "paused_confirm" ? stageLabel(currentStage) + "等待确认"
            : `当前阶段 ${curIdx + 1}（${STAGES[curIdx].title}）`,
      open: workStatus === "running" || !(chatHist?.history?.length),
      live: workStatus === "running",
      logs: stepLogs,
    },
  ];

  const rawHistMessages = chatHist ? chatHistoryToMessages(chatHist.history || [], chatHist.pending_proposal) : [];
  const lastRepairIdxByStage: Partial<Record<StageId, number>> = {};
  rawHistMessages.forEach((m, idx) => {
    if (m.type === "repair") {
      lastRepairIdxByStage[m.stage] = idx;
    }
  });
  const histMessages = rawHistMessages.map((m, idx) => {
    if (m.type !== "repair" || (m.status && m.status !== "active")) return m;
    const st = normalizedUnitStates[m.stage]?.status;
    const latestRound = normalizedUnitStates[m.stage]?.repairRounds || 0;
    const hasLaterRepairForStage =
      lastRepairIdxByStage[m.stage] !== undefined && lastRepairIdxByStage[m.stage]! > idx;
    if (st === "passed") return { ...m, status: "passed" as const };
    if (st === "running" && ((latestRound > 0 && m.roundIndex < latestRound) || hasLaterRepairForStage)) {
      return { ...m, status: "superseded" as const };
    }
    if (st === "failed") return { ...m, status: "failed" as const };
    if (st === "cancelled") return { ...m, status: "cancelled" as const };
    return m;
  });
  let messages: ChatMessage[] = [...headerMessages, ...histMessages];

  const countdown = statusResp?.confirm_countdown || chatHist?.countdown || null;
  const confirmSummary = statusResp?.confirmation_summary?.trim()
    ? statusResp.confirmation_summary
        .replace(/^#+\s*/gm, "")
        .replace(/\s+/g, " ")
        .trim()
        .slice(0, 260)
    : undefined;
  if (countdown && countdown.unit === currentStage && (!statusResp || pausedUnit === currentStage) &&
      (countdown.state === "running" || countdown.state === "paused")) {
    messages = applyCountdownToMessages(messages, countdown, confirmSummary);
  } else if (workStatus === "paused" && pausedUnit && pausedUnit === currentStage) {
    const pIdx = STAGE_ORDER.indexOf(pausedUnit);
    messages.push({
      type: "confirm",
      stage: pausedUnit,
      remainingSec: 300,
      totalSec: 300,
      summary:
        confirmSummary ||
        `阶段 ${pIdx + 1}（${STAGES[pIdx].title}）等待确认，确认无误后将进入下一阶段。`,
    });
  }

  const activeOps = statusResp?.active_operations || [];
  const chatOp = activeOps.find((o) => !o.cancelled && o.kind === "discussion_chat") || activeOps.find((o) => !o.cancelled);

  return {
    id: meta.project_id,
    name: meta.name,
    contestId: meta.contest,
    contestLabel: contest?.short || meta.contest.toUpperCase(),
    status: workStatus,
    unitStates: normalizedUnitStates,
    currentStage,
    focusedStage: currentStage,
    asideTab: "stage-detail",
    confirmMode: meta.u1_confirm_mode || "manual",
    outputDir: meta.output_dir || detail?.deliverables_dir || `workspaces\\${meta.project_id}\\产物`,
    teamNumber: meta.team_number || "",
    createdAt: meta.created_at || "",
    isDemo: false,
    discussionEpoch: chatHist?.epoch || null,
    discussionMemory: chatHist?.memory || "",
    activeRunId: statusResp?.running ? statusResp.active_run_id || null : null,
    activeOpId: chatOp?.op_id || null,
    activeOpKind: chatOp?.kind || null,
    cache: metrics.cache,
    tokens: metrics.tokens,
    stagesDone,
    stageDurations,
    logCursor: 0,
    stageLogs,
    reviewTree: null,
    stageDocs,
    messages,
    figures: mappedFigures,
    files: mappedFiles,
    revisions: mappedRevisions,
  };
}

/** Merge hydrated chat history with client-only state (thinking chains + pending/failed optimistic user messages). */
export function mergeHydratedChatMessages(
  existing: ChatMessage[],
  hydrated: ChatMessage[],
): ChatMessage[] {
  const preservedProcess = new Map<string, ChatMessage extends never ? never : NonNullable<import("../types/studio").ThoughtEntry[]>>();
  for (const m of existing) {
    if (m.type === "agent" && m.process?.length) preservedProcess.set(m.text, m.process);
  }
  const merged = hydrated.map((m) =>
    m.type === "agent" && preservedProcess.has(m.text) ? { ...m, process: preservedProcess.get(m.text) } : m,
  );

  // Preserve optimistic user messages that are still in flight (sending) or failed so 2s hydration never wipes them.
  const hydratedClientIds = new Set<string>();
  const hydratedUserTexts: string[] = [];
  for (const m of merged) {
    if (m.type === "user") {
      if (m.clientMsgId) hydratedClientIds.add(m.clientMsgId);
      hydratedUserTexts.push(m.text.trim());
    }
  }
  const recentHydratedTexts = new Set(hydratedUserTexts.slice(-6));
  const pendingOutbox = existing.filter((m) => {
    if (m.type !== "user") return false;
    if (m.sendStatus !== "sending" && m.sendStatus !== "failed") return false;
    if (m.clientMsgId && hydratedClientIds.has(m.clientMsgId)) return false;
    // Fallback text match when an older backend echoed the user prompt without client_msg_id.
    if (!m.clientMsgId && recentHydratedTexts.has(m.text.trim())) return false;
    if (m.sendStatus === "sending" && hydratedClientIds.size === 0 && recentHydratedTexts.has(m.text.trim())) {
      return false;
    }
    return true;
  });
  // Preserve locally surfaced error bubbles (failure action cards + local network-error bubbles not in
  // chat_history.jsonl) so periodic workspace refreshes do not wipe them.
  const localErrors = existing.filter(
    (m): m is Extract<ChatMessage, { type: "agent" }> =>
      m.type === "agent" &&
      Boolean(m.isError) &&
      (Boolean(m.actionButtons?.length) || Boolean(m.localOnly)),
  );
  const dedupedLocalErrors = localErrors.filter(
    (m) => !merged.some((h) => h.type === "agent" && h.isError && h.text.slice(0, 60) === m.text.slice(0, 60)),
  );
  const localActionErrors = dedupedLocalErrors.filter((m) => Boolean(m.actionButtons?.length) && !m.localOnly);
  const localChatErrors = dedupedLocalErrors.filter((m) => Boolean(m.localOnly));
  return [...merged, ...localActionErrors, ...pendingOutbox, ...localChatErrors];
}

export function telemetryToWorkMetrics(
  telemetry?: BackendCacheTelemetry | null,
  fallbackHitRate?: number | null,
): { cache: WorkItem["cache"]; tokens: WorkItem["tokens"] } {
  const t1 = telemetry?.tier1_global;
  const hitRatePct =
    typeof t1?.weighted_hit_rate === "number"
      ? Math.round(t1.weighted_hit_rate * 100)
      : typeof fallbackHitRate === "number"
        ? Math.round(fallbackHitRate * 100)
        : 0;
  const ctxUsed =
    typeof t1?.context_used === "number"
      ? t1.context_used
      : typeof t1?.latest_context_used === "number"
        ? t1.latest_context_used
        : 0;
  const physicalWindow = t1?.physical_window ?? 0;
  const threshold = t1?.hard_threshold ?? 0;
  // Older telemetry only reported the compaction budget. Label that separately in the UI.
  const capacity = physicalWindow > 0 ? physicalWindow : threshold;
  const contextReported = t1?.context_reported ?? (ctxUsed > 0);
  const contextPct = contextReported && ctxUsed > 0 && capacity > 0
    ? ctxUsed >= capacity ? 100 : Math.min(99, Math.round(ctxUsed / capacity * 100))
    : 0;

  const costUsd = typeof t1?.cost_usd === "number" ? t1.cost_usd : 0;
  const savedUsd = typeof t1?.cache_saved_usd === "number" ? t1.cache_saved_usd : 0;
  const pricingKnown =
    typeof t1?.pricing_known === "boolean"
      ? t1.pricing_known
      : costUsd + savedUsd > 0 || !t1;
  const pricingEstimated = typeof t1?.pricing_estimated === "boolean" ? t1.pricing_estimated : pricingKnown;
  const unpricedStepCount = typeof t1?.unpriced_step_count === "number" ? t1.unpriced_step_count : 0;
  const savedPct = !pricingKnown
    ? 0
    : costUsd + savedUsd > 0
      ? Math.min(99, Math.round((savedUsd / (costUsd + savedUsd)) * 100))
      : Math.round(hitRatePct * 0.78);

  const rawAlerts = Array.isArray(telemetry?.alerts) ? telemetry.alerts : [];
  const alerts: import("../types/studio").CacheAlertItem[] = rawAlerts
    .filter((a): a is Record<string, unknown> => Boolean(a && typeof a === "object"))
    .map((a) => ({
      code: String(a.code || "cache_alert"),
      severity: a.severity === "red" ? "red" : "yellow",
      message: String(a.message || ""),
      stepIndex: Number(a.step_index ?? 0) || 0,
      unit: String(a.unit || ""),
      timestamp: typeof a.timestamp === "string" ? fmtLocalClock(a.timestamp) : undefined,
      details: a.details && typeof a.details === "object" ? (a.details as Record<string, unknown>) : undefined,
    }));
  const redAlertCount =
    typeof t1?.red_alert_count === "number"
      ? t1.red_alert_count
      : alerts.filter((a) => a.severity === "red").length;
  const yellowAlertCount =
    typeof t1?.yellow_alert_count === "number"
      ? t1.yellow_alert_count
      : alerts.filter((a) => a.severity === "yellow").length;
  const rawLamp = t1?.health_lamp;
  let healthLamp: "green" | "yellow" | "red" | "gray" =
    rawLamp === "green" || rawLamp === "yellow" || rawLamp === "red" || rawLamp === "gray"
      ? rawLamp
      : hitRatePct >= 85
        ? "green"
        : hitRatePct >= 60
          ? "yellow"
          : hitRatePct > 0
            ? "red"
            : "gray";
  if (redAlertCount > 0) healthLamp = "red";
  else if ((yellowAlertCount > 0 || t1?.cache_reporting_suspect) && healthLamp === "green") healthLamp = "yellow";

  const cacheStages = STAGE_ORDER.map((u) => {
    const r = telemetry?.tier2_by_unit?.[u]?.weighted_hit_rate;
    return typeof r === "number" ? Math.round(r * 100) : 0;
  });

  const cachedTokens = t1?.cache_read_tokens ?? t1?.total_cache_read_tokens ?? 0;
  const totalInput = t1?.input_tokens ?? t1?.total_input_tokens ?? 0;
  const newInputTokens =
    typeof t1?.uncached_input_tokens === "number"
      ? t1.uncached_input_tokens + (t1.cache_write_tokens || 0)
      : Math.max(0, totalInput - cachedTokens);
  const outputTokens = t1?.output_tokens ?? t1?.total_output_tokens ?? 0;

  const tokenStages = STAGE_ORDER.map((u) => {
    const m = telemetry?.tier2_by_unit?.[u];
    return (m?.input_tokens || 0) + (m?.output_tokens || 0);
  });

  return {
    cache: {
      suspect: t1?.cache_reporting_suspect,
      healthLamp,
      pricingKnown,
      pricingEstimated,
      unpricedStepCount,
      redAlertCount,
      yellowAlertCount,
      alerts,
      hitRate: hitRatePct,
      savedPct,
      contextPct,
      contextReported,
      contextUsed: contextReported ? ctxUsed : 0,
      contextWindow: physicalWindow,
      hardThreshold: threshold,
      stages: cacheStages,
    },
    tokens: {
      input: newInputTokens,
      cached: cachedTokens,
      output: outputTokens,
      stages: tokenStages,
      /* Prefer provider-reported request duration; the legacy estimate used inter-step wall time. */
      tps:
        typeof telemetry?.generation_speed?.latest_tps === "number" && telemetry.generation_speed.latest_tps > 0
          ? telemetry.generation_speed.latest_tps
          : typeof t1?.latest_output_tps === "number"
            ? t1.latest_output_tps
            : 0,
      avgTps:
        typeof telemetry?.generation_speed?.avg_tps === "number" && telemetry.generation_speed.avg_tps > 0
          ? telemetry.generation_speed.avg_tps
          : typeof t1?.avg_output_tps === "number"
            ? t1.avg_output_tps
            : 0,
    },
  };
}
