/* Left chat stream: user provenance instructions, agent replies, proposals, confirmations, and collapsible thought bubbles. */

import { lazy, memo, Suspense, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { ThoughtEntry } from "../../types/studio";
import { useLiveThinking } from "../../hooks/useLiveThinking";
import { formatExecutionModeHint, formatForkBaseLabel, stageLabel } from "../../api/adapters";
import { cancelOperation } from "../../api/client";
import { effortShort, fmtCountdown } from "../../lib/format";
import { glideToBottom } from "../../lib/scrollGlide";
import { parseToolCall } from "../../lib/toolArgs";
import { useFigureStudio } from "../../state/FigureStudioContext";
import { useStudio } from "../../state/StudioContext";
const MarkdownPreview = lazy(() => import("../windows/MarkdownPreview").then((m) => ({ default: m.MarkdownPreview })));
import { Icon } from "../common/Icon";
import { LiveText } from "../common/LiveText";
import { TodoChecklistView } from "../common/TodoChecklistView";

const DEFAULT_CHAT_WINDOW = 60;
const CHAT_WINDOW_STEP = 60;

const FILE_LINK_RE =
  /((?:[\w.\-\u4e00-\u9fa5]+\/)+[\w.\-\u4e00-\u9fa5]+\.(?:md|json|jsonl|tex|pdf|csv|xlsx?|py|m|ipynb|txt|log|ya?ml|svg|png|jpe?g|zip|html|css|js|tsx?|bib|sty|cls|dat|dta|r))|([\w.\-\u4e00-\u9fa5]+\.(?:md|json|jsonl|tex|pdf|csv|xlsx?|py|m|ipynb|txt|log|ya?ml|svg|png|jpe?g|zip|html|css|js|tsx?|bib|sty|cls|dat|dta|r))/gi;

/** Linkify workspace file paths while leaving code fences alone; a code span that is exactly a path also becomes a link. */
function linkifyMarkdown(text: string): string {
  const fullPath = new RegExp(`^(?:${FILE_LINK_RE.source})$`, "i");
  const toLink = (path: string) => `[${path}](nma-file:${encodeURIComponent(path)})`;
  return text
    .split(/(```[\s\S]*?```|`[^`\n]*`)/g)
    .map((part, index) => {
      if (index % 2 === 0) {
        const bare = new RegExp(`(?<![\\w/\\[(])(?:${FILE_LINK_RE.source})`, "gi");
        return part.replace(bare, (match) => toLink(match));
      }
      if (part.startsWith("```")) return part;
      const inner = part.slice(1, -1);
      return fullPath.test(inner) ? toLink(inner) : part;
    })
    .join("");
}

function useOpenMention() {
  const { activeWork, openFileViewer, showToast } = useStudio();
  return useCallback((raw: string) => {
    const clean = raw.replace(/\\/g, "/").replace(/^\.\//, "").replace(/^[`"'([]+|[`"'),\]]+$/g, "");
    const files = activeWork.files || [];
    const base = clean.split("/").pop() || clean;
    const matched =
      files.find((f) => (f.artifactPath || f.name) === clean || f.name === clean) ||
      files.find((f) => (f.artifactPath || f.name).endsWith("/" + clean)) ||
      files.find((f) => ((f.artifactPath || f.name).split("/").pop() || "") === base);
    if (matched) {
      openFileViewer(matched);
      return;
    }
    if (/^(work|产物)\//.test(clean)) {
      openFileViewer({
        id: "mention-" + clean,
        name: clean,
        kind: "",
        size: "",
        stage: "",
        content: "",
        artifactPath: clean,
        ext: "." + (clean.split(".").pop() || "").toLowerCase(),
        readableText: true,
      });
      return;
    }
    showToast(`未在工作区找到文件：${clean}`);
  }, [activeWork, openFileViewer, showToast]);
}

/** Render the reply as GFM/KaTeX instead of showing raw ## and ** markers. */
const ChatMarkdown = memo(function ChatMarkdown({ text }: { text: string }) {
  const openMention = useOpenMention();
  const content = useMemo(() => linkifyMarkdown(text), [text]);
  return (
    <Suspense fallback={<div className="chat-md">{text}</div>}>
      <MarkdownPreview className="chat-md" content={content} onFileLink={openMention} />
    </Suspense>
  );
});

const ThoughtBubble = memo(function ThoughtBubble({ entries, live, onGrow }: { entries?: ThoughtEntry[]; live?: boolean; onGrow?: () => void }) {
  // Keep active live reasoning expanded, but collapse completed historical chains by default
  // so long workspaces with 10KB-50KB historical thinking blocks stay silky smooth when scrolling.
  const [open, setOpen] = useState(() => Boolean(live));
  const [openRows, setOpenRows] = useState<Set<number>>(new Set());
  const listRef = useRef<HTMLDivElement>(null);
  const lastText = entries && entries.length ? entries[entries.length - 1].text : "";
  useEffect(() => {
    setOpen(Boolean(live));
  }, [live]);
  useEffect(() => {
    const el = listRef.current;
    if (el && open && live) el.scrollTop = el.scrollHeight;
  }, [open, live, lastText]);
  const pinList = useCallback(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, []);
  if (!entries || entries.length === 0) return null;
  const last = entries[entries.length - 1];
  const previewEntry =
    [...entries].reverse().find((e) => e.kind === "thinking" || e.kind === "tool") || last;
  const toggleRow = (index: number) =>
    setOpenRows((prev) => {
      const next = new Set(prev);
      if (next.has(index)) next.delete(index);
      else next.add(index);
      return next;
    });
  return (
    <div className="thought-bubble" data-selectable-chat="thought" data-chat-source="对话 · 思维过程">
      <button
        type="button"
        className="thought-bubble-head"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        <span className={`thought-lamp${live ? " is-live" : ""}`} />
        <span className="thought-title">思维过程</span>
        <span className="thought-preview">{previewEntry.ts ? `${previewEntry.ts} ` : ""}{previewEntry.text.slice(0, 300)}</span>
        <span className="thought-toggle">{open ? "收起思维链" : `展开 ${entries.length} 步`}</span>
      </button>
      {open && (
        <div className="thought-bubble-body">
          <div className="thought-list" ref={listRef}>
            {entries.map((e, i) => {
              const expanded = openRows.has(i);
              const detail = (e.detail || "").trim();
              const tool = e.kind === "tool" ? parseToolCall(e.text, e.tool || "", detail) : null;
              const displayText = tool
                ? `${tool.tool}${tool.summary ? ` · ${tool.summary}` : ""}`
                : e.text;
              const hasTodos = Boolean(tool?.todos && tool.todos.length > 0);
              const hasDetail = tool
                ? tool.fields.length > 0 || Boolean(tool.todos && tool.todos.length > 3)
                : detail.length > 0 && detail !== e.text.trim();
              const expandable = hasDetail || displayText.length >= 80;
              const isLiveRow = Boolean(live && i === entries.length - 1);
              return (
                <div key={`${i}-${e.text.slice(0, 24)}`} className={`thought-row${expanded ? " is-expanded" : ""}${isLiveRow ? " is-live" : ""}`} data-kind={e.kind || "status"}>
                  <button
                    type="button"
                    className="thought-row-head"
                    disabled={!expandable}
                    aria-expanded={expanded}
                    onClick={() => expandable && toggleRow(i)}
                  >
                    {e.ts && <span className="thought-ts mono">{e.ts}</span>}
                    <span className="thought-text">
                      {isLiveRow && e.kind === "thinking"
                        ? <LiveText text={displayText} active={live} onGrow={() => { pinList(); onGrow?.(); }} />
                        : displayText}
                    </span>
                    {expandable && <span className="thought-chev"><Icon name={expanded ? "chevron-up" : "chevron-down"} size={11} /></span>}
                  </button>
                  {hasTodos && tool?.todos && (
                    <TodoChecklistView items={tool.todos} expanded={expanded} previewCount={3} />
                  )}
                  {expanded && (tool && tool.fields.length ? (
                    <div className="tool-arg-grid">
                      {tool.fields.map((field) => (
                        <div key={field.key} className="tool-arg-cell">
                          <span className="tool-arg-key">{field.label}</span>
                          <span className="tool-arg-value" title={field.value}>{field.value}</span>
                        </div>
                      ))}
                    </div>
                  ) : !hasTodos ? (
                    <pre className="thought-detail">{hasDetail ? detail : e.text}</pre>
                  ) : null)}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
});

export function ChatStream() {
  const {
    activeWork,
    composerBusy,
    advanceToNextStage,
    focusStage,
    commitProposal,
    retryUserMessage,
    toggleConfirmCountdownPause,
    showToast,
    openSettings,
    toggleWorkRun,
  } = useStudio();
  const figStudio = useFigureStudio();
  const [chatWindowLimit, setChatWindowLimit] = useState(DEFAULT_CHAT_WINDOW);
  const [expandedRepairs, setExpandedRepairs] = useState<Record<string, boolean>>({});
  const [showHistoryFor, setShowHistoryFor] = useState("");
  const hideRepairs = activeWork.status === "completed" && showHistoryFor !== activeWork.id;
  const repairCount = activeWork.status === "completed" ? activeWork.messages.filter((message) => message.type === "repair").length : 0;
  const toggleRepairExpand = useCallback((key: string) => {
    setExpandedRepairs((cur) => ({ ...cur, [key]: !cur[key] }));
  }, []);
  useEffect(() => {
    setChatWindowLimit(DEFAULT_CHAT_WINDOW);
  }, [activeWork.id]);
  const visibleChatMessages = useMemo(
    () => activeWork.messages.filter((message) => message.type !== "steps").filter((message) => !hideRepairs || message.type !== "repair"),
    [activeWork.messages, hideRepairs],
  );
  const hiddenChatCount = Math.max(0, visibleChatMessages.length - chatWindowLimit);
  const renderedMessages = useMemo(
    () => (hiddenChatCount > 0 ? visibleChatMessages.slice(-chatWindowLimit) : visibleChatMessages),
    [visibleChatMessages, hiddenChatCount, chatWindowLimit],
  );
  const activeRegenJobs = useMemo(
    () => Object.values(figStudio.regeneratingFigs).filter((j) => j.workId === activeWork.id),
    [figStudio.regeneratingFigs, activeWork.id],
  );
  const streamRef = useRef<HTMLDivElement>(null);
  const followRef = useRef(true);
  const glideRef = useRef<(() => void) | null>(null);
  const glidingRef = useRef(false);
  const [atBottom, setAtBottom] = useState(true);
  const lastMetaRef = useRef<{ workId: string; count: number }>({ workId: "", count: 0 });
  const live = useLiveThinking(activeWork.id, "chat", composerBusy && !activeWork.isDemo);
  const cancelGlide = useCallback(() => {
    glideRef.current?.();
    glideRef.current = null;
    glidingRef.current = false;
  }, []);
  const nudgeLive = useCallback(() => {
    const el = streamRef.current;
    if (el && followRef.current && !glidingRef.current) el.scrollTop = el.scrollHeight;
  }, []);
  const scrollChatToLatest = useCallback(() => {
    const el = streamRef.current;
    if (!el) return;
    cancelGlide();
    followRef.current = true;
    glidingRef.current = true;
    setAtBottom(true);
    glideRef.current = glideToBottom(el, () => {
      glidingRef.current = false;
      glideRef.current = null;
      followRef.current = true;
      setAtBottom(true);
    });
  }, [cancelGlide]);

  /* Sticky follow: only a real user scroll away from the tail disables auto-scrolling. */
  useEffect(() => {
    const el = streamRef.current;
    if (!el) return;
    const onScroll = () => {
      if (glidingRef.current) return;
      const next = el.scrollHeight - el.scrollTop - el.clientHeight < 100;
      followRef.current = next;
      setAtBottom((current) => (current === next ? current : next));
    };
    const onUserScroll = () => {
      if (!glidingRef.current) return;
      cancelGlide();
      followRef.current = false;
      setAtBottom(false);
    };
    el.addEventListener("scroll", onScroll, { passive: true });
    el.addEventListener("wheel", onUserScroll, { passive: true });
    el.addEventListener("touchstart", onUserScroll, { passive: true });
    return () => {
      el.removeEventListener("scroll", onScroll);
      el.removeEventListener("wheel", onUserScroll);
      el.removeEventListener("touchstart", onUserScroll);
    };
  }, [activeWork.id, cancelGlide]);

  useEffect(() => {
    const el = streamRef.current;
    if (!el) return;
    const changed = lastMetaRef.current.workId !== activeWork.id || lastMetaRef.current.count !== activeWork.messages.length;
    lastMetaRef.current = { workId: activeWork.id, count: activeWork.messages.length };
    if (changed) {
      cancelGlide();
      followRef.current = true;
      setAtBottom(true);
      el.scrollTop = el.scrollHeight;
    }
  }, [activeWork.id, activeWork.messages.length, cancelGlide]);

  /* A new turn always starts at the tail, so the live bubble never opens clipped above the fold. */
  useLayoutEffect(() => {
    if (!composerBusy && activeRegenJobs.length === 0) return;
    const el = streamRef.current;
    if (!el) return;
    cancelGlide();
    followRef.current = true;
    setAtBottom(true);
    el.scrollTop = el.scrollHeight;
  }, [composerBusy, activeRegenJobs.length, activeWork.id, cancelGlide]);

  /* Keep the tail pinned while live reasoning grows, but never fight a user who scrolled up. */
  useLayoutEffect(() => {
    const el = streamRef.current;
    if (!el || !live?.text || glidingRef.current) return;
    if (followRef.current) el.scrollTop = el.scrollHeight;
  }, [live?.text]);

  const liveEntries: ThoughtEntry[] = live?.text.trim()
    ? [{ ts: "", text: live.text, kind: "thinking" }]
    : live?.active
      ? [{
          ts: "",
          text: live.phase === "tool" ? `调用工具 ${live.tool || ""}`.trim() : "等待模型响应…",
          kind: live.phase === "tool" ? "tool" : "status",
          tool: live.tool,
        }]
      : [{ ts: "", text: "正在解析指令…", kind: "status" }];

  return (
    <div className="chat-stream" id="chat-stream" ref={streamRef}>
      {repairCount > 0 && (
        <button type="button" className="btn btn-sm" aria-expanded={!hideRepairs}
          onClick={() => setShowHistoryFor(hideRepairs ? activeWork.id : "")}>
          {hideRepairs ? "展开返修记录" : "收起返修记录"} ({repairCount})
        </button>
      )}
      {hiddenChatCount > 0 && (
        <div className="log-window-bar chat-window-bar">
          <span className="muted">已折叠较早的 {hiddenChatCount} 条对话</span>
          <div className="log-window-actions">
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setChatWindowLimit((cur) => cur + CHAT_WINDOW_STEP)}
            >
              加载更早 {Math.min(CHAT_WINDOW_STEP, hiddenChatCount)} 条
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => setChatWindowLimit(visibleChatMessages.length)}
            >
              显示全部
            </button>
          </div>
        </div>
      )}
      {renderedMessages.map((m, idx) => {
        if (m.type === "repair") {
          const repairKey = `${m.stage}-${m.roundIndex}`;
          const expanded = !!expandedRepairs[repairKey];
          const visibleCodes = expanded ? m.issueCodes : m.issueCodes.slice(0, 6);
          const totalIssueCount = Math.max(m.issueCount || 0, m.issueCodes.length);
          const hasMoreCodes = totalIssueCount > 6;
          const summaryLong = (m.summary || "").length > 140;
          const rStatus = m.status || "active";
          const statusBadge = rStatus === "passed"
            ? <span className="badge badge-green">{stageLabel(m.stage)} · 第 {m.roundIndex} 轮 · 已通过</span>
            : rStatus === "failed"
              ? <span className="badge badge-yellow" style={{ color: "var(--red, #dc2626)" }}>{stageLabel(m.stage)} · 第 {m.roundIndex} 轮 · 未通过</span>
              : rStatus === "cancelled"
                ? <span className="badge badge-gray">{stageLabel(m.stage)} · 第 {m.roundIndex} 轮 · 已终止</span>
                : rStatus === "superseded"
                  ? <span className="badge badge-gray">{stageLabel(m.stage)} · 第 {m.roundIndex} 轮 · 已被下一轮接续</span>
                  : <span className="badge badge-yellow">{stageLabel(m.stage)} · 第 {m.roundIndex} 轮</span>;
          return (
            <div key={`r-${m.stage}-${m.roundIndex}-${idx}`} className={`repair-card is-${rStatus}`} data-repair-round={m.roundIndex} data-repair-status={rStatus} data-selectable-chat="repair" data-chat-source={`对话 · 自动返修卡 · 第 ${m.roundIndex} 轮`}>
              <div className="repair-card-head">
                <div className="repair-card-title">
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}><Icon name="wrench" size={13} /> 自动定向返修</span>
                  {statusBadge}
                </div>
                {m.timestamp && <span className="muted mono" style={{ fontSize: 10.5 }}>{m.timestamp}</span>}
              </div>
              {m.summary && (
                <div className="repair-card-summary-wrap">
                  <div className={`repair-card-summary${summaryLong && !expanded ? " is-clamped" : ""}`}>{m.summary}</div>
                  {summaryLong && (
                    <button type="button" className="repair-card-toggle" onClick={() => toggleRepairExpand(repairKey)}>
                      {expanded ? "收起全文" : "展开全文"}
                    </button>
                  )}
                </div>
              )}
              {m.issueCodes.length > 0 && (
                <div className="repair-card-codes">
                  {visibleCodes.map((code) => (
                    <span key={code} className="proposal-file-chip mono" title={code}>
                      {code}
                    </span>
                  ))}
                  {hasMoreCodes && (
                    <button type="button" className="repair-card-toggle" onClick={() => toggleRepairExpand(repairKey)}>
                      {expanded ? "收起代码" : `展开全部 ${totalIssueCount} 项`}
                    </button>
                  )}
                </div>
              )}
            </div>
          );
        }

        if (m.type === "user") {
          let stackSeq = 0;
          return (
            <div
              key={m.clientMsgId ? `u-${m.clientMsgId}` : `u-${idx}`}
              className={`msg-user${m.sendStatus === "failed" ? " is-failed" : m.sendStatus === "sending" ? " is-sending" : ""}`}
              data-selectable-chat="user"
              data-chat-source="对话 · 我的消息"
            >
              {m.quotes && m.quotes.length > 0 && (
                <div style={{ display: "flex", flexDirection: "column", gap: 4, marginBottom: 6 }}>
                  {m.quotes.map((q, qIdx) => (
                    <div key={qIdx} className="msg-quote-tag">
                      {q.source && (
                        <div className="mono" style={{ fontSize: 10.5, opacity: 0.9, marginBottom: 2 }}>
                          <Icon name="file" size={12} /> {q.source}
                        </div>
                      )}
                      {q.snippet && <div style={{ fontSize: 11.5, opacity: 0.86 }}>{q.snippet}</div>}
                      {q.note && <div style={{ marginTop: 2, fontWeight: 600 }}>{q.note}</div>}
                    </div>
                  ))}
                </div>
              )}

              {m.regions && m.regions.length > 0 && (
                <div style={{ display: "flex", flexDirection: "column", gap: 4, marginBottom: 6 }}>
                  {m.regions.map((rg, rIdx) => (
                    <div key={rIdx} className="msg-quote-tag">
                      <div className="mono" style={{ fontSize: 10.5, opacity: 0.9 }}>
                        <Icon name="pin" size={12} /> {rg.sourceFile} · {rg.regionLabel}
                      </div>
                      <div>{rg.note}</div>
                    </div>
                  ))}
                </div>
              )}

              {m.slots && m.slots.length > 0 && (
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 6 }}>
                  {m.slots.map((sl, sIdx) => {
                    if (sl.items.length > 1) {
                      stackSeq += 1;
                      const sno = sl.stackNo || stackSeq;
                      return (
                        <span
                          key={sIdx}
                          style={{
                            fontSize: 11,
                            padding: "2px 7px",
                            borderRadius: 6,
                            background: "rgba(255,255,255,0.2)",
                          }}
                        >
                          叠放 {sno}：{sl.items.map((x) => x.title.slice(0, 12)).join(" + ")}
                        </span>
                      );
                    }
                    return (
                      <span
                        key={sIdx}
                        style={{
                          fontSize: 11,
                          padding: "2px 7px",
                          borderRadius: 6,
                          background: "rgba(255,255,255,0.2)",
                        }}
                      >
                        <Icon name="image" size={12} /> {sl.items[0].file || sl.items[0].title.slice(0, 18)}
                      </span>
                    );
                  })}
                </div>
              )}

              <div className="msg-user-text">{m.text}</div>
              {(m.timestamp || m.sendStatus) && (
                <div className="msg-user-foot">
                  {m.timestamp && <span className="mono">{m.timestamp}</span>}
                  {m.sendStatus === "sending" && <span className="msg-user-state">发送中…</span>}
                  {m.sendStatus === "sent" && (
                    <span className="msg-user-state"><Icon name="check" size={11} /> 已落盘</span>
                  )}
                  {m.sendStatus === "failed" && (
                    <>
                      <span className="msg-user-state is-error" title={m.sendError || "发送失败"}>
                        <Icon name="x" size={11} /> 发送失败
                      </span>
                      {m.clientMsgId && (
                        <button
                          type="button"
                          className="msg-user-retry"
                          onClick={() => retryUserMessage(m.clientMsgId!)}
                        >
                          <Icon name="refresh" size={11} /> 重试
                        </button>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          );
        }

        if (m.type === "proposal") {
          const p = m.proposal;
          const isPending = p.status === "pending";
          const isCommitted = p.status === "committed";
          return (
            <div
              key={`p-${p.proposal_id || idx}`}
              className={`proposal-card${isCommitted ? " is-committed" : ""}${p.status === "dismissed" ? " is-dismissed" : ""}`}
              data-proposal-id={p.proposal_id}
            >
              <div className="proposal-card-head">
                <div className="proposal-card-title">
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}><Icon name="sparkle" size={13} /> 修改确认单</span>
                  <span className="badge badge-gray">{stageLabel(p.target_unit)}</span>
                </div>
                <span className={`badge ${isCommitted ? "badge-green" : isPending ? "badge-brand" : "badge-gray"}`}>
                  {isCommitted ? (
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}><Icon name="check" size={11} /> 已确认修改</span>
                  ) : isPending ? "待确认" : "已暂缓"}
                </span>
              </div>

              <div className="proposal-summary">{p.summary}</div>

              {p.affected_paths && p.affected_paths.length > 0 && (
                <div className="proposal-files">
                  {p.affected_paths.slice(0, 6).map((fp) => (
                    <span key={fp} className="proposal-file-chip mono" title={fp}>
                      <Icon name="file" size={11} /> {fp}
                    </span>
                  ))}
                  {p.affected_paths.length > 6 && (
                    <span className="muted" style={{ fontSize: 11 }}>
                      等 {p.affected_paths.length} 处文件
                    </span>
                  )}
                </div>
              )}

              <div className="proposal-hint">
                {isCommitted && m.executionNote
                  ? m.executionNote
                  : isPending
                    ? formatExecutionModeHint(p.execution_mode)
                    : "已保留当前讨论，未改动主流程产物。"}
              </div>

              {isPending && (
                <div className="proposal-actions">
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={Boolean(m.committing)}
                    onClick={() => commitProposal(p.proposal_id, true)}
                  >
                    {m.committing ? "执行中…" : "确认修改"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm"
                    disabled={Boolean(m.committing)}
                    onClick={() => commitProposal(p.proposal_id, false)}
                  >
                    先不修改
                  </button>
                </div>
              )}
            </div>
          );
        }

        if (m.type === "confirm") {
          const rem = typeof m.remainingSec === "number" ? m.remainingSec : 300;
          const tot = m.totalSec || 300;
          const pct = Math.max(0, Math.min(100, Math.round((rem / tot) * 100)));
          const isPaused = Boolean(m.paused);
          return (
            <div key={`c-${idx}`} className={`confirm-card${isPaused ? " is-paused" : ""}`}>
              <div className="confirm-card-head">
                <div className="confirm-card-title"><Icon name="pause" size={13} /> 等待你的确认</div>
                <span className={`badge ${isPaused ? "badge-brand" : "badge-yellow"} mono`}>
                  {isPaused
                    ? <><Icon name="pause" size={11} /> 讨论中已暂停 · 剩 {fmtCountdown(rem)}</>
                    : <><Icon name="timer" size={11} /> {fmtCountdown(rem)} 后自动进入</>}
                </span>
              </div>
              <div style={{ fontSize: 12.5, color: "var(--text-secondary)" }}>{m.summary}</div>
              <div className="confirm-timer-track">
                <div className="confirm-timer-fill" style={{ width: `${pct}%` }} />
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={() => advanceToNextStage("manual")}
                >
                  确认进入下一阶段
                </button>
                <button type="button" className="btn btn-sm" onClick={() => focusStage(m.stage)}>
                  查看详情
                </button>
                {isPaused && (
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => toggleConfirmCountdownPause(false)}
                  >
                    恢复倒计时
                  </button>
                )}
              </div>
            </div>
          );
        }

        return (
          <div key={`a-${idx}`} className={`msg-agent${m.isError ? " msg-agent-error" : ""}`} data-selectable-chat="assistant" data-chat-source="对话 · 助手回复">
            <ThoughtBubble entries={m.process} live={m.processLive} />
            <div className="msg-agent-text">
              <ChatMarkdown text={m.text} />
            </div>
            {m.actionButtons && m.actionButtons.length > 0 && (
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 8 }}>
                {m.actionButtons.map((btn, bIdx) => (
                  <button
                    key={`${btn.kind}-${bIdx}`}
                    type="button"
                    className={`btn btn-sm${btn.kind === "open-settings" ? " btn-primary" : ""}`}
                    disabled={btn.kind === "resume" && activeWork.status === "running"}
                    onClick={() => {
                      if (btn.kind === "open-settings") openSettings();
                      else toggleWorkRun();
                    }}
                  >
                    {btn.label}
                  </button>
                ))}
              </div>
            )}
            {m.directPatchStatus && (
              <div className={`msg-direct-patch-badge is-${m.directPatchTone || "ok"}`}>
                {m.directPatchTone === "running" && <span className="thought-lamp is-live" />}
                <span>{m.directPatchStatus}</span>
                {m.directPatchTone === "running" && m.directPatchOpId && !activeWork.isDemo && (
                  <button
                    type="button"
                    className="msg-direct-patch-cancel"
                    onClick={() => {
                      cancelOperation(activeWork.id, m.directPatchOpId!)
                        .then(() => showToast("已发送停止局部补丁指令"))
                        .catch((err) => showToast(err instanceof Error ? `停止失败：${err.message}` : "停止失败"));
                    }}
                  >
                    停止
                  </button>
                )}
              </div>
            )}
            {m.modelId && (
              <div className="msg-agent-meta">
                <span className="mono">{m.modelId}</span>
                {m.effort && <span>· {effortShort(m.effort)}</span>}
                {m.baseSource && (
                  <span>
                    · {formatForkBaseLabel(m.baseSource, m.baseUnit)}
                    {activeWork.status === "running" && m.baseUnit && m.baseUnit !== activeWork.currentStage
                      ? `（${stageLabel(activeWork.currentStage)}运行中，只读基于最近完成检查点）`
                      : ""}
                  </span>
                )}
              </div>
            )}
          </div>
        );
      })}
      {activeRegenJobs.map((job) => (
        <div key={`regen-live-${job.figId}`} className="msg-agent msg-agent-live" data-live-regen={job.figId}>
          <div className="msg-live-placeholder" style={{ alignItems: "flex-start", gap: 8 }}>
            <span className="thought-lamp is-live" style={{ marginTop: 4, flexShrink: 0 }} />
            <div style={{ display: "flex", flexDirection: "column", gap: 3, minWidth: 0 }}>
              <span style={{ fontWeight: 600, color: "var(--text-primary)" }}>
                <Icon name="hourglass" size={13} /> 正在并行重新生成「{job.title}」
                {job.baseLabel ? `（基于 ${job.baseLabel}）` : ""}
                {job.elapsedSec > 0 ? ` · 已耗时 ${job.elapsedSec}s` : "..."}
              </span>
              <span className="muted" style={{ fontSize: 11.5 }}>
                保持原论文版面尺寸不变 · 生成期间可继续并行重新生成其他图件，或在任意图件的「历史绘图」中自由切换版本
              </span>
            </div>
          </div>
        </div>
      ))}
      {composerBusy && !activeWork.isDemo && (
        <div className="msg-agent msg-agent-live" data-live-thinking>
          <ThoughtBubble entries={liveEntries} live onGrow={nudgeLive} />
          <div className="msg-live-placeholder">
            <span className="stream-caret" />
            {live?.active && live.phase === "tool"
              ? `工具执行中：${live.tool || "工具"}…`
              : live?.active
                ? `等待模型响应${live.elapsed_s ? ` · 已等待 ${Math.round(live.elapsed_s)}s` : ""}…`
                : "正在生成回复…"}
          </div>
        </div>
      )}
      <div className="chat-latest-dock">
        {!atBottom && (
          <button type="button" className="chat-latest" onClick={scrollChatToLatest}>
            <Icon name="arrow-down" size={12} /> 回到最新
          </button>
        )}
      </div>
    </div>
  );
}
