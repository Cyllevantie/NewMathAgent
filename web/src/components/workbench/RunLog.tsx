import { useEffect, useMemo, useRef, useState } from "react";
import type { StageLogEntry } from "../../types/studio";
import { useLogScroll } from "../../hooks/useLogScroll";
import { useLiveThinking } from "../../hooks/useLiveThinking";
import type { LiveThinkingResponse } from "../../api/client";
import { LiveText } from "../common/LiveText";
import { parseToolCall, shortToolName } from "../../lib/toolArgs";

const filters = {
  all: "全部日志", think: "思维链", setup: "技能与交接", review: "检查与评审", tool: "工具调用",
  compact: "动态压缩", problem: "警告与错误",
};
type Filter = keyof typeof filters;

export function logCategory({ tag = "" }: StageLogEntry): [Filter, string] {
  if (tag === "heartbeat" || tag === "think") return ["think", "思考"];
  if (tag === "tool_detail") return ["tool", "工具"];
  if (tag === "skill_reference") return ["setup", "参考"];
  if (tag.startsWith("skill_")) return ["setup", "技能"];
  if (tag === "guide_loaded") return ["setup", "指南"];
  if (tag.startsWith("handoff_")) return ["setup", "交接"];
  if (tag.startsWith("session_")) return ["setup", "会话"];
  if (tag === "checkpoint_reused") return ["setup", "续跑"];
  if (tag.startsWith("gate_")) return ["review", "检查"];
  if (tag.startsWith("judge_") || tag === "u2_review" || tag === "stage_review") return ["review", "评审"];
  if (tag.startsWith("tool:")) return ["tool", "工具"];
  if (tag.startsWith("compact")) return ["compact", "压缩"];
  if (tag === "deliverables_packaged") return ["review", "交付"];
  return ["all", ""];
}

/** Reasoning rows (the model's own thinking) that the 思维链 toggle can fold away. */
function isReasoningRow(entry: StageLogEntry): boolean {
  return entry.tag === "think" || entry.tag === "heartbeat";
}

function isThoughtRow(entry: StageLogEntry): boolean {
  const tag = entry.tag || "";
  return (
    isReasoningRow(entry) ||
    tag === "tool_detail" ||
    tag.startsWith("tool:") ||
    tag.startsWith("compact") ||
    tag.startsWith("judge_") ||
    tag.startsWith("gate_") ||
    tag === "u2_review" ||
    tag === "stage_review"
  );
}

export function filterLogs(logs: StageLogEntry[], filter: Filter) {
  if (filter === "all") return logs;
  if (filter === "think") return logs.filter(isThoughtRow);
  return logs.filter(row => filter === "problem"
    ? row.level === "error" || row.level === "warn"
    : logCategory(row)[0] === filter);
}

function fmtAge(sec: number): string {
  if (!Number.isFinite(sec) || sec <= 0) return "刚刚";
  const total = Math.round(sec);
  if (total < 60) return `${total}s`;
  return `${Math.floor(total / 60)}m${String(total % 60).padStart(2, "0")}s`;
}

function useLivePhase(logs: StageLogEntry[], running: boolean, live: LiveThinkingResponse | null): string {
  const lastLenRef = useRef(logs.length);
  const lastChangeRef = useRef(Date.now());
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    if (logs.length !== lastLenRef.current) {
      lastLenRef.current = logs.length;
      lastChangeRef.current = Date.now();
    }
  }, [logs.length]);

  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [running]);

  if (!running) return "";
  if (live?.active) {
    const age = fmtAge(live.elapsed_s);
    if (live.phase === "tool") return `工具执行中：${shortToolName(live.tool || "")} · ${age}`;
    if (live.text.trim()) return `模型推理输出中 · ${age}`;
    return `模型思考中 · ${age}`;
  }
  const last = logs[logs.length - 1];
  if (!last) return "等待阶段开始…";
  const age = (now - lastChangeRef.current) / 1000;
  if (last.tag?.startsWith("compact")) return `上下文压缩中 · 已 ${fmtAge(age)}`;
  if (last.tag?.startsWith("tool:")) {
    return `工具执行中：${shortToolName(last.tag.slice(5))} · 已 ${fmtAge(age)}`;
  }
  if (last.tag === "tool_detail") return `工具参数已提交，等待执行 · ${fmtAge(age)}`;
  if (last.tag === "think") return `模型思考完成，正在推进 · ${fmtAge(age)}`;
  if (last.tag === "model_step") return `模型响应完成，正在推进 · ${fmtAge(age)}`;
  if (
    last.tag?.startsWith("judge_") || last.tag?.startsWith("gate_") ||
    last.tag === "u2_review" || last.tag === "stage_review"
  ) {
    return `检查/评审进行中 · 已 ${fmtAge(age)}`;
  }
  if (age < 8) return `已接收最新事件，正在处理 · ${fmtAge(age)}`;
  return `等待模型响应 · 已 ${fmtAge(age)}`;
}

/** Reveal freshly produced reasoning with a smooth typing cadence instead of a hard jump. */
export function RunLogLine({
  entry,
  stream = false,
  onGrow,
}: {
  entry: StageLogEntry;
  stream?: boolean;
  onGrow?: () => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [category, label] = logCategory(entry);
  const badge = label || (entry.level === "error" ? "错误" : entry.level === "warn" ? "警告" : "");
  const toolCall = useMemo(
    () => (entry.tag === "tool_detail" ? parseToolCall(entry.text) : null),
    [entry.tag, entry.text],
  );
  const longText = entry.text.length >= 160;
  const expandable = Boolean(toolCall && toolCall.fields.length) || entry.tag === "think" || longText;
  /* Expanding changes the scroll height; keep the tail pinned when the user was already following it. */
  const toggleExpanded = () => {
    if (!expandable) return;
    setExpanded((v) => !v);
    window.requestAnimationFrame(() => onGrow?.());
  };
  const message = toolCall ? (
    <span className="tool-call-summary">
      <strong>{toolCall.tool}</strong>
      {toolCall.summary && <span className="tool-call-target"> · {toolCall.summary}</span>}
    </span>
  ) : (
    <>{!badge && "• "}{stream ? <LiveText text={entry.text} onGrow={onGrow} /> : entry.text}</>
  );
  return (
    <div
      className={`step-log-line${expandable ? " is-expandable" : ""}${expandable && !expanded ? " is-clamped" : ""}${expanded ? " is-expanded" : ""}`}
      data-level={entry.level}
      data-kind={entry.tag === "think" ? "think" : entry.tag === "tool_detail" ? "tool-detail" : undefined}
      role={expandable ? "button" : undefined}
      tabIndex={expandable ? 0 : undefined}
      aria-expanded={expandable ? expanded : undefined}
      onClick={toggleExpanded}
      onKeyDown={(e) => {
        if (expandable && (e.key === "Enter" || e.key === " ")) {
          e.preventDefault();
          toggleExpanded();
        }
      }}
    >
      <div className="step-log-head">
        <span className="step-log-ts">{entry.ts}</span>
        {badge && <span className="step-log-tag" data-category={category}>{badge}</span>}
        <span className="step-log-message">{message}</span>
        {expandable && <span className="step-log-chev">{expanded ? "▴" : "▾"}</span>}
      </div>
      {expanded && toolCall && toolCall.fields.length > 0 && (
        <div className="tool-arg-grid">
          {toolCall.fields.map((field) => (
            <div key={field.key} className="tool-arg-cell">
              <span className="tool-arg-key">{field.label}</span>
              <span className="tool-arg-value" title={field.value}>{field.value}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function StageRunLog({
  logs,
  running,
  projectId = "",
  unit = "",
}: {
  logs: StageLogEntry[];
  running: boolean;
  projectId?: string;
  unit?: string;
}) {
  const [filter, setFilter] = useState<Filter>("all");
  /* The thought chain is expanded by default; a manual toggle only affects the open stage view. */
  const [thinkVisible, setThinkVisible] = useState(true);
  const live = useLiveThinking(projectId, unit, running);

  const thinkRows = useMemo(() => logs.filter(isReasoningRow), [logs]);
  const thinkCount = thinkRows.length;

  const baseVisible = filterLogs(logs, filter);
  const visible = !thinkVisible && filter !== "think"
    ? baseVisible.filter((row) => !isReasoningRow(row))
    : baseVisible;
  const { ref: logBoxRef, atBottom, scrollToBottom, nudgeToBottom } = useLogScroll(filter, visible);
  const phase = useLivePhase(logs, running, live);
  const liveText = running && filter !== "problem" ? String(live?.text || "").trim() : "";
  const lastPersistedThink = [...thinkRows].reverse().find((row) => row.text)?.text || "";
  const showLive = Boolean(liveText) && !lastPersistedThink.includes(liveText.slice(-48));

  return (
    <div className="card stage-run-log">
      <div className="stage-run-log-head">
        <strong>{running && <span className="lamp lamp-blue" />}阶段运行日志</strong>
        <span className="stage-log-count mono">{visible.length} / {logs.length}</span>
        <button
          type="button"
          className={`btn btn-sm stage-thought-toggle${thinkVisible ? " is-open" : ""}`}
          aria-expanded={thinkVisible}
          onClick={() => setThinkVisible((v) => !v)}
          title="思维链只显示模型推理行；工具与模型步骤始终保留"
        >
          {thinkVisible ? "收起思维链" : `展开思维链${thinkCount ? ` · ${thinkCount}` : ""}`}
        </button>
        <select aria-label="筛选阶段运行日志" value={filter} onChange={e => setFilter(e.target.value as Filter)}>
          {Object.entries(filters).map(([id, title]) => <option key={id} value={id}>{title}</option>)}
        </select>
      </div>
      <div className="stage-log-shell">
        <div className="stage-detail-log-box" ref={logBoxRef}>
          {visible.map((row, i) => (
            <RunLogLine
              key={row.seq ?? (row.ts + "-" + i)}
              entry={row}
              stream={false}
              onGrow={nudgeToBottom}
            />
          ))}
          {showLive && (
            <RunLogLine
              entry={{ ts: "", text: liveText, tag: "think", level: "info" }}
              stream
              onGrow={nudgeToBottom}
            />
          )}
          {!visible.length && !showLive && (
            <div className="muted stage-log-empty">
              {logs.length ? "没有符合筛选条件的日志" : "该阶段尚未产生运行日志"}
            </div>
          )}
          {phase && filter === "all" && (
            <div className="stage-live-phase" data-live-phase>
              <span className="lamp lamp-blue" />
              {phase}
            </div>
          )}
        </div>
        {!atBottom && (
          <button type="button" className="stage-log-latest" onClick={scrollToBottom}>
            ↓ 回到最新
          </button>
        )}
      </div>
    </div>
  );
}
