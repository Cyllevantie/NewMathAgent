/* Left chat stream displaying user provenance instructions, collapsible step cards, proposal confirmations, and countdowns. */

import { useEffect, useRef } from "react";
import { formatExecutionModeHint, formatForkBaseLabel, stageLabel } from "../../api/adapters";
import { effortShort, fmtCountdown } from "../../lib/format";
import { useStudio } from "../../state/StudioContext";

function AutoScrollLogBox({ logs }: { logs: Array<{ ts: string; text: string }> }) {
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = boxRef.current;
    if (!el) return;
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 64;
    if (nearBottom || el.scrollTop === 0) el.scrollTop = el.scrollHeight;
  }, [logs.length]);

  return (
    <div className="step-log-scroll" ref={boxRef}>
      {logs.map((l, idx) => (
        <div key={`${l.ts}-${idx}`} className="step-log-line">
          <span className="step-log-ts">{l.ts}</span>
          <span>• {l.text}</span>
        </div>
      ))}
    </div>
  );
}

export function ChatStream() {
  const {
    activeWork,
    toggleStepCard,
    advanceToNextStage,
    focusStage,
    commitProposal,
    toggleConfirmCountdownPause,
  } = useStudio();
  const streamRef = useRef<HTMLDivElement>(null);
  const lastMetaRef = useRef<{ workId: string; count: number }>({ workId: "", count: 0 });

  useEffect(() => {
    const el = streamRef.current;
    if (!el) return;
    const changed = lastMetaRef.current.workId !== activeWork.id || lastMetaRef.current.count !== activeWork.messages.length;
    lastMetaRef.current = { workId: activeWork.id, count: activeWork.messages.length };
    if (changed) el.scrollTop = el.scrollHeight;
  }, [activeWork.id, activeWork.messages.length]);

  return (
    <div className="chat-stream" id="chat-stream" ref={streamRef}>
      {activeWork.messages.map((m, idx) => {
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

        if (m.type === "steps") {
          return (
            <div key={`s-${idx}`} className="msg-agent">
              <div className="step-card">
                <div className="step-card-head" onClick={() => toggleStepCard(idx)}>
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                    {m.live && activeWork.status === "running" && <span className="lamp lamp-blue" />}
                    {m.title}
                  </span>
                  <span className="muted" style={{ fontSize: 11.5 }}>
                    {m.open ? "收起" : "展开"}
                  </span>
                </div>
                {m.open && <AutoScrollLogBox logs={m.logs} />}
              </div>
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
            <div style={{ lineHeight: 1.6, whiteSpace: "pre-wrap" }}>{m.text}</div>
            {m.directPatchStatus && <div className="msg-direct-patch-badge">{m.directPatchStatus}</div>}
            {m.modelId && (
              <div className="msg-agent-meta">
                <span className="mono">{m.modelId}</span>
                {m.effort && <span>· {effortShort(m.effort)}</span>}
                {m.baseSource && <span>· {formatForkBaseLabel(m.baseSource, m.baseUnit)}</span>}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
