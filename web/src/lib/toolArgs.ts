/* Human-readable presentation for tool-call arguments captured in run logs. */

export interface ToolArgField {
  key: string;
  label: string;
  value: string;
}

export interface ParsedToolCall {
  tool: string;
  summary: string;
  fields: ToolArgField[];
}

const FIELD_LABELS: Record<string, string> = {
  file_path: "文件",
  path: "目录",
  command: "命令",
  pattern: "模式",
  query: "查询",
  url: "地址",
  artifact: "产物",
  description: "说明",
  inputs: "输入",
  key: "指标",
  pointer: "字段",
  unit: "单位",
  value: "值",
  problem_id: "题目",
  run_id: "运行",
  scenario: "场景",
  source: "来源",
  script: "脚本",
  precision: "精度",
  fig_id: "配图",
  eq_id: "公式",
  target_unit: "目标阶段",
  citation: "文献",
  todos: "待办",
  content: "内容",
  old_string: "原文本",
  new_string: "新文本",
};

const PRIORITY = [
  "file_path", "path", "command", "pattern", "artifact", "fig_id", "eq_id",
  "key", "description", "query", "url", "citation", "value",
];

export function shortToolName(name: string): string {
  const m = /^mcp_nma_(U\d)_(.+)$/i.exec(name || "");
  if (m) return `${m[1].toUpperCase()} ${m[2].replace(/_/g, " ")}`;
  return name || "工具";
}

export function shortenPath(value: string): string {
  const normalized = value.replace(/\\/g, "/");
  const markers = ["/workspaces/", "/work/", "/产物/"];
  for (const marker of markers) {
    const idx = normalized.indexOf(marker);
    if (idx >= 0) {
      const tail = normalized.slice(idx + (marker === "/workspaces/" ? marker.length : 0));
      return marker === "/workspaces/" ? tail.replace(/^[^/]+\//, "") : tail.replace(/^\//, "");
    }
  }
  if (normalized.length > 90) return "…" + normalized.slice(-87);
  return normalized;
}

function formatValue(key: string, value: unknown): string {
  if (Array.isArray(value)) {
    if (key === "todos") return `${value.length} 项待办`;
    const items = value.map((v) => {
      if (typeof v === "string") return shortenPath(v);
      if (v && typeof v === "object") {
        const firstString = Object.values(v as Record<string, unknown>).find((x) => typeof x === "string");
        return typeof firstString === "string" ? firstString : "…";
      }
      return String(v);
    });
    return items.length <= 3 ? items.join("、") : `${items.slice(0, 3).join("、")} 等 ${items.length} 项`;
  }
  if (value && typeof value === "object") {
    if (key === "todos") {
      const list = (value as { todos?: unknown[] }).todos;
      return Array.isArray(list) ? `${list.length} 项待办` : "待办清单";
    }
    return Object.entries(value as Record<string, unknown>)
      .slice(0, 4)
      .map(([k, v]) => `${k}: ${typeof v === "string" ? shortenPath(v) : String(v)}`)
      .join(" · ");
  }
  if (typeof value === "string") {
    if (key === "command" || key === "content" || key === "old_string" || key === "new_string") {
      const oneLine = value.replace(/\s+/g, " ").trim();
      return oneLine.length > 120 ? oneLine.slice(0, 117) + "…" : oneLine;
    }
    return shortenPath(value);
  }
  return String(value ?? "");
}

function parseJsonObject(raw: string): Record<string, unknown> | null {
  const start = raw.indexOf("{");
  if (start < 0) return null;
  const candidate = raw.slice(start);
  try {
    const parsed = JSON.parse(candidate);
    return parsed && typeof parsed === "object" && !Array.isArray(parsed)
      ? (parsed as Record<string, unknown>)
      : null;
  } catch {
    // Tolerate trailing prose or truncated payloads by trying the last closing brace.
    const end = candidate.lastIndexOf("}");
    if (end > 0) {
      try {
        const parsed = JSON.parse(candidate.slice(0, end + 1));
        return parsed && typeof parsed === "object" && !Array.isArray(parsed)
          ? (parsed as Record<string, unknown>)
          : null;
      } catch {
        return null;
      }
    }
    return null;
  }
}

/** Parse a `[role] 工具参数 · Tool {...}` log line or a raw JSON argument payload. */
export function parseToolCall(text: string, toolHint = "", detail = ""): ParsedToolCall | null {
  const source = detail && detail.trim().startsWith("{") ? detail : text;
  let tool = toolHint.trim();
  let payload = source;
  const marker = source.indexOf("工具参数 · ");
  if (marker >= 0) {
    payload = source.slice(marker + "工具参数 · ".length).trim();
    const brace = payload.indexOf("{");
    if (brace > 0) {
      tool = tool || payload.slice(0, brace).trim();
      payload = payload.slice(brace);
    }
  }
  if (!tool) {
    const callMatch = /调用工具\s+([^\s{]+)/.exec(source);
    if (callMatch) tool = callMatch[1];
  }
  const data = parseJsonObject(payload);
  if (!data) {
    if (!tool) return null;
    return { tool: shortToolName(tool), summary: "", fields: [] };
  }
  const fields: ToolArgField[] = Object.entries(data)
    .filter(([, v]) => v !== null && v !== undefined && v !== "")
    .map(([key, value]) => ({
      key,
      label: FIELD_LABELS[key] || key,
      value: formatValue(key, value),
    }));
  const primary =
    PRIORITY.map((key) => fields.find((f) => f.key === key)).find((f) => f && f.value) || fields[0];
  let summary = primary ? primary.value : "";
  if (primary && (primary.key === "artifact" || primary.key === "description") && primary.value) {
    const description = fields.find((f) => f.key === "description");
    if (primary.key === "artifact" && description && description.value !== primary.value) {
      summary = `${primary.value} · ${description.value}`;
    }
  }
  return { tool: shortToolName(tool), summary, fields };
}
