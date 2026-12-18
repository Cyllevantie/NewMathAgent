/* Left chat stream: user provenance instructions, agent replies, proposals, confirmations, and collapsible thought bubbles. */

import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { ThoughtEntry } from "../../types/studio";
import { useLiveThinking } from "../../hooks/useLiveThinking";
import { formatExecutionModeHint, formatForkBaseLabel, stageLabel } from "../../api/adapters";
import { effortShort, fmtCountdown } from "../../lib/format";
import { glideToBottom } from "../../lib/scrollGlide";
import { parseToolCall } from "../../lib/toolArgs";
import { useStudio } from "../../state/StudioContext";
import { MarkdownPreview } from "../windows/MarkdownPreview";
import { LiveText } from "../common/LiveText";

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
function ChatMarkdown({ text }: { text: string }) {
  const openMention = useOpenMention();
  const content = useMemo(() => linkifyMarkdown(text), [text]);
  return <MarkdownPreview className="chat-md" content={content} onFileLink={openMention} />;
}

function ThoughtBubble({ entries, live, onGrow }: { entries?: ThoughtEntry[]; live?: boolean; onGrow?: () => void }) {
  const [open, setOpen] = useState(true);
  const [openRows, setOpenRows] = useState<Set<number>>(new Set());
  const listRef = useRef<HTMLDivElement>(null);
  const lastText = entries && entries.length ? entries[entries.length - 1].text : "";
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
    <div className="thought-bubble">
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
              const hasDetail = tool ? tool.fields.length > 0 : detail.length > 0 && detail !== e.text.trim();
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
                    {expandable && <span className="thought-chev">{expanded ? "▴" : "▾"}</span>}
                  </button>
                  {expanded && (tool && tool.fields.length ? (
                    <div className="tool-arg-grid">
                      {tool.fields.map((field) => (
                        <div key={field.key} className="tool-arg-cell">
                          <span className="tool-arg-key">{field.label}</span>
                          <span className="tool-arg-value" title={field.value}>{field.value}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <pre className="thought-detail">{hasDetail ? detail : e.text}</pre>
                  ))}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

export function ChatStream() {
  const {
    activeWork,
    composerBusy,
    advanceToNextStage,
    focusStage,
    commitProposal,
    toggleConfirmCountdownPause,
  } = useStudio();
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
    if (!composerBusy) return;
    const el = streamRef.current;
    if (!el) return;
    cancelGlide();
    followRef.current = true;
    setAtBottom(true);
    el.scrollTop = el.scrollHeight;
  }, [composerBusy, activeWork.id, cancelGlide]);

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
          text: live.phase === "tool" ? `调用工具 ${live.tool || ""}`.trim() : "模型思考中…",
          kind: live.phase === "tool" ? "tool" : "status",
          tool: live.tool,
        }]
      : [{ ts: "", text: "正在解析指令…", kind: "status" }];

  return (
    <div className="chat-stream" id="chat-stream" ref={streamRef}>
      {activeWork.messages.map((m, idx) => {
        if (m.type === "steps") {
          /* Stage progress and tool/step logs live in the aside run-log panel; chat shows conversation only. */
          return null;
        }

        if (m.type === "user") {
          let stackSeq = 0;
          return (
            <div key={`u-${idx}`} className="msg-user">
              {m.quotes && m.quotes.length > 0 && (
                <div style={{ display: "flex", flexDirection: "column", gap: 4, marginBottom: 6 }}>
                  {m.quotes.map((q, qIdx) => (
                    <div key={qIdx} className="msg-quote-tag">
                      {q.source && (
                        <div className="mono" style={{ fontSize: 10.5, opacity: 0.9, marginBottom: 2 }}>
                          📄 {q.source}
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
                        📍 {rg.sourceFile} · {rg.regionLabel}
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
                        🖼 {sl.items[0].file || sl.items[0].title.slice(0, 18)}
                      </span>
                    );
                  })}
                </div>
              )}

              <div>{m.text}</div>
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
                  <span>✦ 修改确认单</span>
                  <span className="badge badge-gray">{stageLabel(p.target_unit)}</span>
                </div>
                <span className={`badge ${isCommitted ? "badge-green" : isPending ? "badge-brand" : "badge-gray"}`}>
                  {isCommitted ? "✓ 已确认修改" : isPending ? "待确认" : "已暂缓"}
                </span>
              </div>

              <div className="proposal-summary">{p.summary}</div>

              {p.affected_paths && p.affected_paths.length > 0 && (
                <div className="proposal-files">
                  {p.affected_paths.slice(0, 6).map((fp) => (
                    <span key={fp} className="proposal-file-chip mono" title={fp}>
                      📄 {fp}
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
                <div className="confirm-card-title">⏸ 等待你的确认</div>
                <span className={`badge ${isPaused ? "badge-brand" : "badge-yellow"} mono`}>
                  {isPaused ? `⏸ 讨论中已暂停 · 剩 ${fmtCountdown(rem)}` : `⏱ ${fmtCountdown(rem)} 后自动进入`}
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
          <div key={`a-${idx}`} className={`msg-agent${m.isError ? " msg-agent-error" : ""}`}>
            <ThoughtBubble entries={m.process} live={m.processLive} />
            <div className="msg-agent-text">
              <ChatMarkdown text={m.text} />
            </div>
            {m.directPatchStatus && <div className="msg-direct-patch-badge">{m.directPatchStatus}</div>}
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
      {composerBusy && !activeWork.isDemo && (
        <div className="msg-agent msg-agent-live" data-live-thinking>
          <ThoughtBubble entries={liveEntries} live onGrow={nudgeLive} />
          <div className="msg-live-placeholder">
            <span className="stream-caret" />
            {live?.active && live.phase === "tool"
              ? `工具执行中：${live.tool || "工具"}…`
              : "正在生成回复…"}
          </div>
        </div>
      )}
      <div className="chat-latest-dock">
        {!atBottom && (
          <button type="button" className="chat-latest" onClick={scrollChatToLatest}>
            ↓ 回到最新
          </button>
        )}
      </div>
    </div>
  );
}
