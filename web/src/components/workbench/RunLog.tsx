import { memo, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { StageLogEntry } from "../../types/studio";
import { useLogScroll } from "../../hooks/useLogScroll";
import { useLiveThinking } from "../../hooks/useLiveThinking";
import { uiKey, useSessionUi } from "../../hooks/useSessionUi";
import { fetchWorkspaceLogs, type LiveThinkingResponse } from "../../api/client";
import { Icon } from "../common/Icon";
import { LiveText } from "../common/LiveText";
import { TodoChecklistView } from "../common/TodoChecklistView";
import { parseToolCall, shortToolName } from "../../lib/toolArgs";
import { fmtLocalClock } from "../../lib/format";
import { StageTodoPopover } from "./StageTodoPopover";

const DEFAULT_LOG_WINDOW = 200;
const LOG_WINDOW_STEP = 200;

const filters = {
  all: "全部日志", think: "思维链", wait: "等待心跳", setup: "技能与交接", review: "检查与评审", tool: "工具调用",
  compact: "动态压缩", problem: "警告与错误",
};
type Filter = keyof typeof filters;
const validFilter = (value: unknown) => typeof value === "string" && Object.hasOwn(filters, value);
const validWindow = (value: unknown) => typeof value === "number" && Number.isSafeInteger(value) && value >= DEFAULT_LOG_WINDOW;

export function logCategory({ tag = "" }: StageLogEntry): [Filter, string] {
  if (tag === "heartbeat") return ["wait", "等待"];
  if (tag === "think") return ["think", "思考"];
  if (tag === "tool_detail") return ["tool", "工具"];
  if (tag === "tool_error") return ["problem", "工具失败"];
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
  return entry.tag === "think";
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

function extractRolePrefix(text: string): string {
  const m = /^\[([^\]]+)\]/.exec(text || "");
  return m ? m[1] : "";
}

function extractDetailToolKey(entry: StageLogEntry): string {
  const text = entry.text || "";
  const idx = text.indexOf("工具参数 · ");
  if (idx < 0) return "";
  const rest = text.slice(idx + "工具参数 · ".length).trim();
  const space = rest.search(/[\s{]/);
  const rawName = space > 0 ? rest.slice(0, space) : rest;
  return rawName.trim();
}

/** Collapse duplicate bare `tool:<Name>` + `tool_detail` pairs into a single rich row while preserving tool errors. */
export function coalesceToolLogRows(rows: StageLogEntry[]): StageLogEntry[] {
  if (rows.length < 2) return rows;
  const suppressed = new Set<number>();
  const WINDOW = 14;
  for (let i = 0; i < rows.length; i += 1) {
    const row = rows[i];
    if (row.tag !== "tool_detail") continue;
    const detailTool = extractDetailToolKey(row);
    if (!detailTool) continue;
    const detailRole = extractRolePrefix(row.text);
    const detailShort = shortToolName(detailTool).toLowerCase();
    let bestIdx = -1;
    let bestDist = WINDOW + 1;
    const lo = Math.max(0, i - WINDOW);
    const hi = Math.min(rows.length - 1, i + WINDOW);
    for (let j = lo; j <= hi; j += 1) {
      if (j === i || suppressed.has(j)) continue;
      const cand = rows[j];
      if (!cand.tag || !cand.tag.startsWith("tool:")) continue;
      if (cand.level === "warn" || cand.level === "error") continue;
      const candTool = cand.tag.slice(5).trim();
      if (!candTool) continue;
      if (candTool !== detailTool && shortToolName(candTool).toLowerCase() !== detailShort) continue;
      const candRole = extractRolePrefix(cand.text);
      if (detailRole && candRole && detailRole !== candRole) continue;
      const dist = Math.abs(i - j);
      if (dist < bestDist) {
        bestDist = dist;
        bestIdx = j;
      }
    }
    if (bestIdx >= 0) {
      suppressed.add(bestIdx);
    }
  }
  if (suppressed.size === 0) return rows;
  return rows.filter((_, idx) => !suppressed.has(idx));
}

/** Collapse consecutive heartbeat rows from the same role into the latest wait status line. */
export function coalesceHeartbeatRows(rows: StageLogEntry[]): StageLogEntry[] {
  if (rows.length < 2) return rows;
  const out: StageLogEntry[] = [];
  for (const row of rows) {
    if (row.tag === "heartbeat" && out.length) {
      const prev = out[out.length - 1];
      if (prev.tag === "heartbeat" && extractRolePrefix(prev.text) === extractRolePrefix(row.text)) {
        out[out.length - 1] = row;
        continue;
      }
    }
    out.push(row);
  }
  return out;
}

function fmtAge(sec: number): string {
  if (!Number.isFinite(sec) || sec <= 0) return "刚刚";
  const total = Math.round(sec);
  if (total < 60) return `${total}s`;
  return `${Math.floor(total / 60)}m${String(total % 60).padStart(2, "0")}s`;
}

function useLivePhase(
  logs: StageLogEntry[],
  running: boolean,
  live: LiveThinkingResponse | null,
  repairRounds = 0,
): string {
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
  const repairPrefix = repairRounds > 0 ? `返修第 ${repairRounds} 轮 · ` : "";
  if (live?.active) {
    const age = fmtAge(live.elapsed_s);
    if (live.phase === "tool") return `${repairPrefix}工具执行中：${shortToolName(live.tool || "")} · ${age}`;
    if (live.text.trim()) return `${repairPrefix}模型推理输出中 · ${age}`;
    return `${repairPrefix}等待模型响应 · 已等待 ${age}`;
  }
  const last = logs[logs.length - 1];
  if (!last) return `${repairPrefix}等待阶段开始…`;
  const age = (now - lastChangeRef.current) / 1000;
  if (last.tag?.startsWith("compact")) return `${repairPrefix}上下文压缩中 · 已 ${fmtAge(age)}`;
  if (last.tag?.startsWith("tool:")) {
    return `${repairPrefix}工具执行中：${shortToolName(last.tag.slice(5))} · 已 ${fmtAge(age)}`;
  }
  if (last.tag === "tool_detail") return `${repairPrefix}工具参数已提交，等待执行 · 已 ${fmtAge(age)}`;
  if (last.tag === "think") return `${repairPrefix}模型思考完成，正在推进 · 已 ${fmtAge(age)}`;
  if (last.tag === "model_step") return `${repairPrefix}模型响应完成，正在推进 · 已 ${fmtAge(age)}`;
  if (
    last.tag?.startsWith("judge_") || last.tag?.startsWith("gate_") ||
    last.tag === "u2_review" || last.tag === "stage_review"
  ) {
    return `${repairPrefix}检查/评审进行中 · 已 ${fmtAge(age)}`;
  }
  if (age < 8) return `${repairPrefix}已接收最新事件，正在处理 · 已 ${fmtAge(age)}`;
  return `${repairPrefix}等待模型响应 · 已 ${fmtAge(age)}`;
}

/** Reveal freshly produced reasoning with a smooth typing cadence instead of a hard jump. */
export const RunLogLine = memo(function RunLogLine({
  entry,
  stream = false,
  onGrow,
}: {
  entry: StageLogEntry;
  stream?: boolean;
  onGrow?: () => void;
}) {
  const [expanded, setExpanded] = useState(() => Boolean(stream && entry.tag === "think"));
  useEffect(() => {
    if (stream) setExpanded(true);
    else if (entry.tag === "think") setExpanded(false);
  }, [stream, entry.tag]);
  const [category, label] = logCategory(entry);
  const badge = label || (entry.level === "error" ? "错误" : entry.level === "warn" ? "警告" : "");
  const toolCall = useMemo(
    () => (entry.tag === "tool_detail" ? parseToolCall(entry.text) : null),
    [entry.tag, entry.text],
  );
  const hasTodos = Boolean(toolCall?.todos && toolCall.todos.length > 0);
  const longText = entry.text.length >= 160;
  const expandable =
    Boolean(toolCall && (toolCall.fields.length || (toolCall.todos && toolCall.todos.length > 3))) ||
    entry.tag === "think" ||
    longText;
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
    <>{!badge && <Icon name="dot" size={5} />}{stream ? <LiveText text={entry.text} onGrow={onGrow} /> : entry.text}</>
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
        <span className="step-log-ts">{entry.ts}{entry.seq != null && <span className="log-seq"> #{entry.seq}</span>}</span>
        {badge && <span className="step-log-tag" data-category={category}>{badge}</span>}
        <span className="step-log-message">{message}</span>
        {expandable && (
          <span className="step-log-chev">
            <Icon name={expanded ? "chevron-up" : "chevron-down"} size={11} />
          </span>
        )}
      </div>
      {hasTodos && toolCall?.todos && (
        <TodoChecklistView items={toolCall.todos} expanded={expanded} previewCount={3} />
      )}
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
});

export function StageRunLog({
  logs,
  latestTodo,
  running,
  projectId = "",
  workId = projectId,
  unit = "",
  repairRounds = 0,
  ready = true,
  truncated = false,
}: {
  logs: StageLogEntry[];
  latestTodo?: StageLogEntry;
  running: boolean;
  projectId?: string;
  workId?: string;
  unit?: string;
  repairRounds?: number;
  ready?: boolean;
  truncated?: boolean;
}) {
  const [keyword, setKeyword] = useSessionUi(uiKey("work", workId, unit, "log-search"), "");
  const query = keyword.trim().toLowerCase();
  const [filter, setFilter] = useSessionUi<Filter>(uiKey("work", workId, unit, "log-filter"), "all", validFilter);
  const [thinkVisible, setThinkVisible] = useSessionUi(uiKey("work", workId, unit, "log-thinking"), true);
  const [windowLimit, setWindowLimit] = useSessionUi(uiKey("work", workId, unit, filter, "log-window"), DEFAULT_LOG_WINDOW, validWindow);
  const [fullUnitLogs, setFullUnitLogs] = useState<StageLogEntry[] | null>(null);
  const [wantFull, setWantFull] = useSessionUi(uiKey("work", workId, unit, "log-full-history"), false);
  const [loadError, setLoadError] = useState(false);
  const [retry, setRetry] = useState(0);
  const live = useLiveThinking(projectId, unit, running);

  useEffect(() => {
    if (!wantFull || !ready || !projectId || !unit) return;
    let current = true;
    setLoadError(false);
    fetchWorkspaceLogs(projectId, 200000, 0, true)
      .then((res) => {
        if (current) setFullUnitLogs((res.by_unit?.[unit] || []).map((row) => ({ ...row, ts: fmtLocalClock(row.ts) })));
      })
      .catch(() => { if (current) setLoadError(true); });
    return () => { current = false; };
  }, [wantFull, ready, projectId, unit, retry]);

  const effectiveLogs = useMemo(() => {
    if (!fullUnitLogs?.length) return logs;
    const lastSeq = fullUnitLogs.at(-1)?.seq ?? 0;
    const tail = logs.filter((row) => row.seq === undefined || row.seq > lastSeq);
    return tail.length ? [...fullUnitLogs, ...tail] : fullUnitLogs;
  }, [fullUnitLogs, logs]);
  // Bound synchronous coalescing to the visible tail when not explicitly showing all,
  // so switching to heavy stages (8000+ rows) stays instantaneous.
  const sourceLogs = useMemo(() => {
    if (filter !== "all" || query || windowLimit >= effectiveLogs.length) return effectiveLogs;
    const preCap = Math.max(windowLimit * 3, 600);
    return effectiveLogs.length > preCap ? effectiveLogs.slice(-preCap) : effectiveLogs;
  }, [effectiveLogs, filter, query, windowLimit]);

  const dedupedLogs = useMemo(
    () => coalesceHeartbeatRows(coalesceToolLogRows(sourceLogs)),
    [sourceLogs],
  );
  const thinkRows = useMemo(() => dedupedLogs.filter(isReasoningRow), [dedupedLogs]);
  const thinkCount = thinkRows.length;
  const canFetchFullServerLogs = Boolean(projectId && unit && !fullUnitLogs && (truncated || wantFull || logs.length >= 4000));
  const loadingFull = wantFull && !fullUnitLogs && !loadError;
  const loadFullServerLogs = () => {
    if (wantFull) setRetry((value) => value + 1);
    else {
      setWindowLimit((value) => Math.max(value, 600));
      setWantFull(true);
    }
  };

  const visible = useMemo(() => {
    const number = /^#\d+$/.test(query) ? Number(query.slice(1)) : null;
    const baseVisible = filterLogs(dedupedLogs, filter).filter((row) => (
      !query || (number != null ? row.seq === number : (row.text + " " + (row.tag || "")).toLowerCase().includes(query))
    ));
    return !thinkVisible && filter !== "think"
      ? baseVisible.filter((row) => !isReasoningRow(row))
      : baseVisible;
  }, [dedupedLogs, filter, thinkVisible, query]);

  const hiddenLocalCount = Math.max(0, visible.length - windowLimit);
  const preTrimmedCount = Math.max(0, effectiveLogs.length - sourceLogs.length);
  const hiddenCount = hiddenLocalCount + preTrimmedCount;
  const renderedRows = useMemo(
    () => (hiddenLocalCount > 0 ? visible.slice(-windowLimit) : visible),
    [visible, hiddenLocalCount, windowLimit],
  );

  const { ref: logBoxRef, atBottom, scrollToBottom, nudgeToBottom } = useLogScroll(
    uiKey("work", workId, unit, filter, "log-scroll"),
    renderedRows,
    ready && !loadingFull && renderedRows.length > 0,
  );
  const pendingScrollAdjustRef = useRef<{ prevHeight: number; prevTop: number } | null>(null);

  const expandEarlier = useCallback((showAll = false) => {
    const box = logBoxRef.current;
    if (box) {
      pendingScrollAdjustRef.current = { prevHeight: box.scrollHeight, prevTop: box.scrollTop };
    }
    setWindowLimit((cur) => (showAll ? Math.max(effectiveLogs.length, visible.length, cur) : cur + LOG_WINDOW_STEP));
  }, [logBoxRef, effectiveLogs.length, visible.length, setWindowLimit]);

  useLayoutEffect(() => {
    const snap = pendingScrollAdjustRef.current;
    const box = logBoxRef.current;
    if (snap && box) {
      pendingScrollAdjustRef.current = null;
      const delta = box.scrollHeight - snap.prevHeight;
      if (delta > 0) box.scrollTop = snap.prevTop + delta;
    }
  }, [renderedRows.length, windowLimit, logBoxRef]);

  useEffect(() => {
    const box = logBoxRef.current;
    if (!box || hiddenCount <= 0) return;
    let userScrollUntil = 0;
    const markUserScroll = () => { userScrollUntil = performance.now() + 500; };
    const onScrollTop = () => {
      if (performance.now() <= userScrollUntil && box.scrollTop < 36 && !pendingScrollAdjustRef.current) {
        userScrollUntil = 0;
        expandEarlier(false);
      }
    };
    const onWheel = (event: WheelEvent) => {
      if (event.deltaY >= 0) return;
      markUserScroll();
      onScrollTop();
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.target === box && ["ArrowUp", "PageUp", "Home"].includes(event.key)) markUserScroll();
    };
    const onPointerDown = (event: PointerEvent) => {
      if (event.clientX >= box.getBoundingClientRect().left + box.clientWidth) markUserScroll();
    };
    box.addEventListener("scroll", onScrollTop, { passive: true });
    box.addEventListener("wheel", onWheel, { passive: true });
    box.addEventListener("touchmove", markUserScroll, { passive: true });
    box.addEventListener("keydown", onKeyDown);
    box.addEventListener("pointerdown", onPointerDown);
    return () => {
      box.removeEventListener("scroll", onScrollTop);
      box.removeEventListener("wheel", onWheel);
      box.removeEventListener("touchmove", markUserScroll);
      box.removeEventListener("keydown", onKeyDown);
      box.removeEventListener("pointerdown", onPointerDown);
    };
  }, [logBoxRef, hiddenCount, expandEarlier]);

  const phase = useLivePhase(dedupedLogs, running, live, repairRounds);
  const liveText = running && !query && filter !== "problem" ? String(live?.text || "").trim() : "";
  const lastPersistedThink = [...thinkRows].reverse().find((row) => row.text)?.text || "";
  const showLive = Boolean(liveText) && !lastPersistedThink.includes(liveText.slice(-48));

  return (
    <div className="card stage-run-log">
      <div className="stage-run-log-head">
        <strong>{running && <span className="lamp lamp-blue" />}阶段运行日志</strong>
        <span className="stage-log-count mono" title="当前筛选显示条数 / 已加载日志条数（不是总量）">
          显示 {visible.length} 条 · 已加载 {dedupedLogs.length} 条
        </span>
        <div className="stage-log-toggles">
          <button
            type="button"
            className={`btn btn-sm stage-thought-toggle${thinkVisible ? " is-open" : ""}`}
            aria-expanded={thinkVisible}
            onClick={() => setThinkVisible((v) => !v)}
            title="思维链只显示模型推理行；工具与模型步骤始终保留"
          >
            {thinkVisible ? "收起思维链" : `展开思维链${thinkCount ? ` · ${thinkCount}` : ""}`}
          </button>
          <StageTodoPopover workId={workId} unit={unit} latestTodo={latestTodo} loading={!ready} />
        </div>
        <div className="log-filter-seg" role="tablist" aria-label="筛选阶段运行日志">
          {Object.entries(filters).map(([id, title]) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={filter === id}
              className={filter === id ? "active" : ""}
              onClick={() => setFilter(id as Filter)}
            >
              {title}
            </button>
          ))}
        </div>
      </div>
      <div className="log-lookup">
        <input type="search" className="input" aria-label="日志关键词或序号" placeholder="搜索日志或输入 #序号"
          value={keyword} onChange={(event) => setKeyword(event.target.value)} />
        {(truncated || preTrimmedCount > 0) && <small>还有较早日志可加载</small>}
      </div>
      <div className="stage-log-shell">
        <div className="stage-detail-log-box" ref={logBoxRef} role="region" aria-label="阶段日志内容" tabIndex={0}>
          {(hiddenCount > 0 || canFetchFullServerLogs) && (
            <div className="log-window-bar">
              <span className="muted">
                {hiddenCount > 0
                  ? `已折叠较早的 ${hiddenCount} 条日志（仅渲染最近 ${renderedRows.length} 条以保持流畅）`
                  : `当前已快速加载最近 ${effectiveLogs.length} 条日志（完整历史保留在服务端）`}
              </span>
              <div className="log-window-actions">
                {hiddenCount > 0 && (
                  <>
                    <button type="button" className="btn btn-sm" onClick={() => expandEarlier(false)}>
                      加载更早 {Math.min(LOG_WINDOW_STEP, hiddenCount)} 条
                    </button>
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => expandEarlier(true)}>
                      显示全部
                    </button>
                  </>
                )}
                {canFetchFullServerLogs && (
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    disabled={loadingFull}
                    onClick={loadFullServerLogs}
                  >
                    {loadingFull ? "正在加载历史日志…" : loadError ? "重新加载完整历史日志" : "加载完整历史日志"}
                  </button>
                )}
              </div>
            </div>
          )}
          {renderedRows.map((row, i) => (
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
            <Icon name="arrow-down" size={12} /> 回到最新
          </button>
        )}
      </div>
    </div>
  );
}
