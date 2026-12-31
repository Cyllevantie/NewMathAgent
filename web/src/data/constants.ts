/* Static configuration tables for stages, efforts, gate roles, model presets, themes, and contests. */

import type {
  ApiType,
  ContestMeta,
  DetachablePanelId,
  EffortOption,
  GateRoleMeta,
  ImageGenApiType,
  ModelSettings,
  PaletteMeta,
  RouteProviderOverride,
  RouteSlot,
  StageMeta,
  ThemeMeta,
} from "../types/studio";

export const API_TYPE_OPTIONS: Array<{ id: ApiType; label: string }> = [
  { id: "anthropic-messages", label: "Anthropic Messages" },
  { id: "openai-chat-completions", label: "OpenAI Chat Completions" },
  { id: "openai-responses", label: "OpenAI Responses" },
  { id: "google-generative-ai", label: "Google Generative AI" },
  { id: "google-interactions", label: "Google Interactions" },
];

export const IMAGE_GEN_API_TYPE_OPTIONS: Array<{ id: ImageGenApiType; label: string }> = [
  { id: "openai-images", label: "OpenAI Images 兼容协议" },
  { id: "google-gemini-image", label: "Google Gemini Image 协议" },
];

export const ROUTE_SLOTS: RouteSlot[] = ["chat", "U1", "U2", "U3", "U4", "U5"];

export function createEmptyRouteOverride(): RouteProviderOverride {
  return {
    apiType: "",
    baseUrl: "",
    apiKeyMasked: "",
    apiKeyBound: false,
    usesCustomEndpoint: false,
    fetchedModels: [],
    connStatus: null,
  };
}

export function createDefaultRouteOverrides(): Record<RouteSlot, RouteProviderOverride> {
  return {
    chat: createEmptyRouteOverride(),
    U1: createEmptyRouteOverride(),
    U2: createEmptyRouteOverride(),
    U3: createEmptyRouteOverride(),
    U4: createEmptyRouteOverride(),
    U5: createEmptyRouteOverride(),
  };
}

export const STAGES: StageMeta[] = [
  { id: "U1", num: "1", title: "审题定纲", recEffort: "medium" },
  { id: "U2", num: "2", title: "建模推导", recEffort: "high" },
  { id: "U3", num: "3", title: "求解验证", recEffort: "high" },
  { id: "U4", num: "4", title: "论文绘图", recEffort: "medium" },
  { id: "U5", num: "5", title: "排版成稿", recEffort: "high" },
];

export const EFFORT_LEVELS: EffortOption[] = [
  { id: "low", label: "低 (low)", short: "低" },
  { id: "medium", label: "中 (medium)", short: "中" },
  { id: "high", label: "高 (high)", short: "高" },
  { id: "xhigh", label: "超高 (Ex high)", short: "超高" },
  { id: "max", label: "最高 (max)", short: "最高" },
  { id: "disabled", label: "关闭思考 (disabled)", short: "关闭" },
];

export const GATE_ROLES: GateRoleMeta[] = [
  { key: "U1:literature_scout", label: "U1 文献并行检索", rec: "low" },
  { key: "U2:judge", label: "U2 数学推导与反例门禁（AI 关 1）", rec: "high" },
  { key: "U3:judge", label: "U3 代码保真与数值门禁（AI 关 2）", rec: "high" },
  { key: "U5:judge_wave1", label: "U5 成稿初审门禁（Wave 1）", rec: "medium" },
  { key: "U5:judge_wave2", label: "U5 成稿终审门禁（Wave 2）", rec: "high" },
  { key: "U5:layout", label: "U5 尾段排版微调", rec: "low" },
];

export const BASE_MODEL_LIST: string[] = [
  "claude-sonnet-5",
  "claude-opus-5.5",
  "gemini-4-neon",
  "deepseek-flash",
];

export const THEMES: ThemeMeta[] = [
  { id: "ivory", label: "象牙白", short: "象牙白", tag: "极简白", bg: "#f8f8f5", surface: "#ffffff", dot: "#1d4ed8" },
  { id: "dark", label: "深色终端", short: "深色", tag: "终端蓝", bg: "#0f1419", surface: "#1a2027", dot: "#4da3ff" },
  { id: "sketch", label: "手绘草图", short: "手绘", tag: "纸笔框", bg: "#f3ecd9", surface: "#fffdf4", dot: "#3d5cc9" },
  { id: "blueprint", label: "蓝图工程", short: "蓝图", tag: "工程网", bg: "#0a1c34", surface: "#0d2340", dot: "#6fd3ff" },
  { id: "pixel", label: "像素复古", short: "像素", tag: "8-bit", bg: "#0a0e26", surface: "#121b40", dot: "#ffd23f" },
  { id: "editorial", label: "杂志编辑", short: "杂志", tag: "印刷刊", bg: "#e7dfcc", surface: "#fffdf6", dot: "#bf3222" },
  { id: "warm-charcoal", label: "暖炭书案", short: "暖炭", tag: "护眼棕", bg: "#2b2622", surface: "#383330", dot: "#f7f5f0" },
  { id: "studio-stone", label: "暖石纸感", short: "暖石", tag: "极简石", bg: "#f5f5f4", surface: "#ffffff", dot: "#292524" },
  { id: "graphite-carbon", label: "石墨仪器", short: "石墨", tag: "纯灰台", bg: "#101214", surface: "#181c21", dot: "#00ca8e" },
  { id: "retro-spec", label: "复古规格书", short: "规格", tag: "90年代", bg: "#fdfcf8", surface: "#ffffff", dot: "#1c3f6e" },
];

export const PALETTES: Record<string, PaletteMeta> = {
  ink: { id: "ink", label: "墨韵 Ink", main: "#1e293b", soft: "#f1f5f9", accent: "#334155", sub: "#64748b" },
  blue: { id: "blue", label: "学术蓝 Blue", main: "#1d4ed8", soft: "#eff6ff", accent: "#0284c7", sub: "#475569" },
  mist: { id: "mist", label: "青雾 Mist", main: "#0f766e", soft: "#f0fdfa", accent: "#0d9488", sub: "#4b5563" },
  print: { id: "print", label: "印刷灰 Print", main: "#374151", soft: "#f3f4f6", accent: "#6b7280", sub: "#4b5563" },
};

export const DEFAULT_CONTESTS: ContestMeta[] = [
  { id: "cumcm", short: "CUMCM 国赛", name: "CUMCM 全国大学生数学建模竞赛", lang: "中文论文", desc: "标准国赛排版、中文代码注释与摘要规范。" },
  { id: "mcm", short: "MCM / ICM", name: "MCM / ICM 美国大学生数学建模竞赛", lang: "英文论文", desc: "美赛英文排版、Summary Sheet 与备忘录模板。" },
  { id: "apmcm", short: "APMCM 亚太赛", name: "APMCM 亚太地区大学生数学建模竞赛", lang: "英文论文", desc: "亚太赛双语题干解析与英文排版规范。" },
];

export const PANEL_LABELS: Record<DetachablePanelId, string> = {
  figures: "论文配图",
  files: "文件产出",
  revisions: "修改记录",
  portfolio: "作品集",
  atlas: "图集",
  "figure-workbench": "图工作台",
};

export const LIVE_LOG_POOL: string[] = [
  "校验节点功率平衡约束，最大残差 1.2e-7，满足精度要求",
  "采样极端台风风速场景 #42 / 100，计算储能备用裕度",
  "完成关键负荷分级切负荷统计，医院与应急基站保障率 99.2%",
  "刷新阶段文档缓存并同步写入本地作品文件夹",
  "对比传统孤岛调度基准线，日均综合成本下降 3.8%",
  "执行不确定性预算 Γ = 8 处局部摄动检验，结果稳定收敛",
];

export const DEFAULT_MODEL_SETTINGS: ModelSettings = {
  apiType: "anthropic-messages",
  baseUrl: "https://api.example.com/v1",
  primaryModel: "claude-sonnet-5",
  contextWindow: "500k",
  apiKeyMasked: "",
  apiKeyBound: false,
  fetchedModels: [],
  fetchedListOpen: false,
  connStatus: null,
  chatSubagentModel: "",
  chatSubagentEffort: "medium",
  stageModels: {
    U1: "",
    U2: "claude-opus-5.5",
    U3: "claude-opus-5.5",
    U4: "",
    U5: "claude-sonnet-5",
  },
  stageEfforts: {
    U1: "medium",
    U2: "high",
    U3: "high",
    U4: "medium",
    U5: "high",
  },
  gateEfforts: {
    "U1:literature_scout": "low",
    "U2:judge": "high",
    "U3:judge": "high",
    "U5:judge_wave1": "medium",
    "U5:judge_wave2": "high",
    "U5:layout": "low",
  },
  routeOverrides: createDefaultRouteOverrides(),
};
