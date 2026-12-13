/* Pure mappers converting backend workspace, figure, telemetry, and profile DTOs into Studio UI models. */

import { DEFAULT_CONTESTS, DEFAULT_MODEL_SETTINGS, STAGES } from "../data/constants";
import { fmtBytes } from "../lib/format";
import type {
  EffortLevel,
  FigureItem,
  FileItem,
  ModelSettings,
  PaletteId,
  StageDoc,
  StageId,
  StageLogEntry,
  WorkItem,
} from "../types/studio";
import type {
  BackendArtifactItem,
  BackendCacheTelemetry,
  BackendFigureRecord,
  BackendModelProfile,
  BackendModelProfileResponse,
  BackendWorkspaceDetail,
  BackendWorkspaceMeta,
} from "./client";

const STAGE_ORDER: StageId[] = ["U1", "U2", "U3", "U4", "U5"];
const VALID_EFFORTS = new Set<EffortLevel>(["disabled", "low", "medium", "high", "xhigh", "max"]);
const VALID_PALETTES = new Set<PaletteId>(["ink", "blue", "mist", "print"]);

function sanitizeEffort(val: string | undefined, fallback: EffortLevel): EffortLevel {
  if (val && VALID_EFFORTS.has(val as EffortLevel)) return val as EffortLevel;
  return fallback;
}

function sanitizePalette(val: string | undefined): PaletteId {
  if (val && VALID_PALETTES.has(val as PaletteId)) return val as PaletteId;
  return "blue";
}

export function profileResponseToSettings(
  resp: BackendModelProfileResponse,
  prev: ModelSettings = DEFAULT_MODEL_SETTINGS,
): ModelSettings {
  const p = resp.profile;
  const stageModels = { ...prev.stageModels };
  const stageEfforts = { ...prev.stageEfforts };
  const gateEfforts = { ...prev.gateEfforts };

  for (const stg of STAGE_ORDER) {
    const ov = p.unitModelOverrides?.[stg];
    stageModels[stg] = ov?.modelId || "";
    stageEfforts[stg] = sanitizeEffort(p.effortByUnit?.[stg], stageEfforts[stg]);
  }
  if (p.effortOverridesByRole) {
    for (const [k, v] of Object.entries(p.effortOverridesByRole)) {
      gateEfforts[k] = sanitizeEffort(v, gateEfforts[k] || "medium");
    }
  }

  return {
    ...prev,
    apiType: p.provider.apiType || prev.apiType,
    baseUrl: p.provider.baseUrl || prev.baseUrl,
    primaryModel: p.provider.modelId || prev.primaryModel,
    contextWindow: p.contextWindowPreset || prev.contextWindow,
    apiKeyMasked: resp.api_key_masked || "",
    apiKeyBound: Boolean(resp.api_key_bound),
    chatSubagentModel: p.chatSubagentModel || "",
    chatSubagentEffort: sanitizeEffort(p.chatSubagentEffort, prev.chatSubagentEffort),
    stageModels,
    stageEfforts,
    gateEfforts,
  };
}

export function settingsToBackendProfile(
  settings: ModelSettings,
  baseProfile?: BackendModelProfile | null,
): BackendModelProfile {
  const unitModelOverrides: Record<string, { id: string; apiType: ModelSettings["apiType"]; baseUrl: string; modelId: string }> = {};
  for (const stg of STAGE_ORDER) {
    const modelId = (settings.stageModels[stg] || "").trim();
    if (modelId) {
      unitModelOverrides[stg] = {
        id: stg.toLowerCase(),
        apiType: settings.apiType,
        baseUrl: settings.baseUrl,
        modelId,
      };
    }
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
    effortByUnit: { ...settings.stageEfforts },
    effortOverridesByRole: { ...settings.gateEfforts },
    unitModelOverrides,
    chatSubagentModel: settings.chatSubagentModel.trim(),
    chatSubagentEffort: settings.chatSubagentEffort,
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

export function workspaceMetaToWorkItem(
  meta: BackendWorkspaceMeta,
  detail?: BackendWorkspaceDetail | null,
  artifacts: BackendArtifactItem[] = [],
  figures: BackendFigureRecord[] = [],
  telemetry?: BackendCacheTelemetry | null,
): WorkItem {
  const contest = DEFAULT_CONTESTS.find((c) => c.id === meta.contest.toLowerCase());
  const currentStage: StageId = meta.current_unit && STAGE_ORDER.includes(meta.current_unit) ? meta.current_unit : "U1";
  const curIdx = STAGE_ORDER.indexOf(currentStage);
  const stagesDone: StageId[] =
    meta.status === "completed" ? [...STAGE_ORDER] : STAGE_ORDER.slice(0, Math.max(0, curIdx));

  const stageDocs = {} as Record<StageId, StageDoc>;
  const stageLogs = {} as Record<StageId, StageLogEntry[]>;
  const stageDurations = { U1: 0, U2: 0, U3: 0, U4: 0, U5: 0 } as Record<StageId, number>;

  for (const s of STAGES) {
    const digest = detail?.digests?.[s.id];
    const summaryText =
      digest && typeof digest.summary === "string"
        ? digest.summary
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
    stageLogs[s.id] = [];
  }

  const t1 = telemetry?.tier1_global;
  const hitRatePct =
    typeof t1?.weighted_hit_rate === "number"
      ? Math.round(t1.weighted_hit_rate * 100)
      : typeof meta.telemetry_summary?.weighted_hit_rate === "number"
        ? Math.round(meta.telemetry_summary.weighted_hit_rate * 100)
        : 0;
  const contextPct =
    t1?.latest_context_used && t1?.hard_threshold
      ? Math.min(100, Math.round((t1.latest_context_used / t1.hard_threshold) * 100))
      : 0;

  const cacheStages = STAGE_ORDER.map((u) => {
    const r = telemetry?.tier2_by_unit?.[u]?.weighted_hit_rate;
    return typeof r === "number" ? Math.round(r * 100) : 0;
  });
  const tokenStages = STAGE_ORDER.map((u) => {
    const m = telemetry?.tier2_by_unit?.[u];
    return (m?.input_tokens || 0) + (m?.cache_read_tokens || 0) + (m?.output_tokens || 0);
  });

  const mappedFigures: FigureItem[] = figures.map((f, idx) => ({
    id: f.fig_id || `fig-${idx + 1}`,
    file: f.png_path || f.pdf_path || `figures/${f.fig_id}.png`,
    stage: f.stage || "阶段 4",
    section: f.section || "论文配图",
    format: f.pdf_path ? "PDF / PNG · 300 DPI" : "PNG · 300 DPI",
    size: "—",
    title: f.title || f.fig_id,
    tplId: f.template_id || "roadmap-pipeline",
    palette: sanitizePalette(f.palette),
    caption: f.caption || "",
    previewUrl: f.preview_url,
  }));

  const mappedFiles: FileItem[] = artifacts.map((a, idx) => ({
    id: `art-${idx}-${a.path}`,
    name: a.path || a.name,
    kind: classifyArtifactKind(a.name, a.folder),
    size: fmtBytes(a.size_bytes),
    stage: inferArtifactStage(a.name, a.folder),
    content: "",
    artifactPath: a.path,
  }));

  const messages: WorkItem["messages"] = [
    {
      type: "user",
      text: `工作区：${meta.name}（${contest?.short || meta.contest.toUpperCase()}）`,
    },
    {
      type: "steps",
      stage: currentStage,
      title:
        meta.status === "completed"
          ? "全部 5 个阶段已完成交付"
          : meta.status === "running"
            ? `正在运行阶段 ${curIdx + 1}（${STAGES[curIdx].title}）`
            : `当前阶段 ${curIdx + 1}（${STAGES[curIdx].title}）`,
      open: true,
      live: meta.status === "running",
      logs: [
        {
          ts: (meta.updated_at || "").slice(11, 19) || "就绪",
          text: `已载入工作区 ${meta.project_id}（产出文件 ${mappedFiles.length} 份，配图 ${mappedFigures.length} 张）`,
        },
      ],
    },
  ];

  if (meta.status === "paused") {
    messages.push({
      type: "confirm",
      stage: currentStage,
      remainingSec: 300,
      totalSec: 300,
      summary: `阶段 ${curIdx + 1}（${STAGES[curIdx].title}）等待确认，确认无误后将进入下一阶段。`,
    });
  }

  return {
    id: meta.project_id,
    name: meta.name,
    contestId: meta.contest,
    contestLabel: contest?.short || meta.contest.toUpperCase(),
    status: meta.status,
    currentStage,
    focusedStage: currentStage,
    asideTab: "stage-detail",
    confirmMode: meta.u1_confirm_mode || "manual",
    outputDir: `workspaces\\${meta.project_id}\\产物`,
    isDemo: false,
    cache: {
      hitRate: hitRatePct,
      savedPct: Math.round(hitRatePct * 0.78),
      contextPct,
      stages: cacheStages,
    },
    tokens: {
      input: t1?.total_input_tokens || 0,
      cached: t1?.total_cache_read_tokens || 0,
      output: t1?.total_output_tokens || 0,
      stages: tokenStages,
    },
    stagesDone,
    stageDurations,
    logCursor: 0,
    stageLogs,
    stageDocs,
    messages,
    figures: mappedFigures,
    files: mappedFiles,
    revisions: [],
  };
}
