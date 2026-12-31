/* Sub-agent review tree: real tracks from run logs + persisted verdicts, rendered as branching tree limbs. */

import { useMemo, useState } from "react";
import type { ReviewRound, ReviewStageTree, ReviewTrack, StageId } from "../../types/studio";
import { Icon } from "../common/Icon";

type TrackVisualStatus = "running" | "pass" | "advisory" | "verified_failure" | "unavailable" | "reused" | "completed";

const STATUS_LABEL: Record<TrackVisualStatus, string> = {
  running: "审查中",
  pass: "通过",
  advisory: "有建议",
  verified_failure: "未通过",
  unavailable: "未完成",
  reused: "结论复用",
  completed: "已审完",
};

function fmtShortDur(sec?: number): string {
  const s = Math.max(0, Math.round(sec || 0));
  if (s < 60) return `${s}s`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m${s % 60 ? ` ${s % 60}s` : ""}`;
  return `${Math.floor(m / 60)}h${m % 60}m`;
}

function resolveTrackVisual(t: ReviewTrack): TrackVisualStatus {
  if (t.reused || t.status === "reused") return "reused";
  if (t.status === "running") return "running";
  const vs = t.verdict_status;
  if (vs === "pass" || vs === "advisory" || vs === "verified_failure" || vs === "unavailable") return vs;
  return "completed";
}

function verdictPillClass(vs: string): string {
  if (vs === "pass") return "rt-pill is-pass";
  if (vs === "advisory") return "rt-pill is-advisory";
  if (vs === "verified_failure" || vs === "unavailable") return "rt-pill is-fail";
  if (vs === "running") return "rt-pill is-running";
  return "rt-pill is-muted";
}

function verdictPillText(r: ReviewRound): string {
  if (r.status === "running") return "审查中";
  const lbl = r.verdict_label || "";
  if (lbl.includes("未通过")) return "评审未通过";
  if (lbl.includes("有建议")) return "评审有建议";
  if (lbl.includes("未完成")) return "评审未完成";
  if (lbl.includes("通过")) return "评审通过";
  if (r.status === "verified_failure") return "评审未通过";
  if (r.status === "advisory") return "评审有建议";
  if (r.status === "pass") return "评审通过";
  return "评审已结束";
}

function TrackLeaf({
  track,
  roundStatus,
  showRoundContext = false,
}: {
  track: ReviewTrack;
  roundStatus?: string;
  showRoundContext?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const vs = resolveTrackVisual(track);
  const statusCls = `rt-leaf-status is-${vs}`;
  const hasDetail = Boolean(track.summary || (track.issues && track.issues.length > 0) || track.last_message);
  return (
    <div className={`rt-leaf is-${vs}${open ? " is-open" : ""}`} data-track-key={track.key}>
      <div className="rt-branch-arm" aria-hidden="true" />
      <div
        className={`rt-leaf-card${hasDetail ? " is-clickable" : ""}`}
        role={hasDetail ? "button" : undefined}
        tabIndex={hasDetail ? 0 : undefined}
        aria-expanded={hasDetail ? open : undefined}
        onClick={() => hasDetail && setOpen((v) => !v)}
        onKeyDown={(e) => {
          if (hasDetail && (e.key === "Enter" || e.key === " ")) {
            e.preventDefault();
            setOpen((v) => !v);
          }
        }}
      >
        <div className="rt-leaf-head">
          <span className={statusCls} title={STATUS_LABEL[vs]}>
            <i className="rt-dot" />
          </span>
          <span className="rt-leaf-name">{track.label}</span>
          <span className={`badge rt-mini-badge is-${vs}`}>
            {vs === "completed" && showRoundContext ? "已完成" : STATUS_LABEL[vs]}
          </span>
          <span className="rt-leaf-meta mono">
            {track.duration_s ? fmtShortDur(track.duration_s) : ""}
            {track.steps ? ` · ${track.steps}步` : ""}
          </span>
          {hasDetail && <Icon name={open ? "chevron-down" : "chevron-right"} size={12} />}
        </div>
        {vs === "running" && track.last_message && !open && (
          <div className="rt-leaf-preview">{track.last_message}</div>
        )}
        {open && (
          <div className="rt-leaf-detail">
            {track.summary && <p className="rt-detail-summary">{track.summary}</p>}
            {track.issues && track.issues.length > 0 && (
              <ul className="rt-issues">
                {track.issues.map((iss, idx) => (
                  <li key={idx}>
                    <span className={`rt-sev is-${iss.severity || "major"}`}>{iss.code || "ISSUE"}</span>
                    {iss.description && <span className="rt-sev-desc">{iss.description}</span>}
                  </li>
                ))}
              </ul>
            )}
            {!track.summary && (!track.issues || track.issues.length === 0) && track.last_message && (
              <p className="rt-detail-summary">{track.last_message}</p>
            )}
            {vs === "completed" && !track.summary && (!track.issues || track.issues.length === 0) && (
              <p className="rt-detail-muted">
                {roundStatus
                  ? `该轮未单独留存单轨结论（批次总体结论：${roundStatusLabel(roundStatus)}）。`
                  : "本次专项执行已完成，最新过程记录见上方。"}
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function roundStatusLabel(s?: string): string {
  if (s === "pass") return "通过";
  if (s === "advisory") return "有建议";
  if (s === "verified_failure") return "未通过";
  if (s === "unavailable") return "未完成";
  return "已结束";
}

function RoundBranch({ round, defaultOpen }: { round: ReviewRound; defaultOpen: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className={`rt-round is-${round.status}`} data-review-round={round.seq}>
      <div className="rt-round-node-wrap">
        <button type="button" className="rt-round-node" aria-expanded={open} onClick={() => setOpen((v) => !v)}>
          <span className={`rt-round-badge ${verdictPillClass(round.status)}`}>
            <Icon name={round.status === "running" ? "loader" : "shield-check"} size={11} />
            第 {round.seq} 轮评审
          </span>
          <span className={`rt-pill ${verdictPillClass(round.status)}`}>{verdictPillText(round)}</span>
          <span className="rt-round-meta mono">
            {fmtShortDur(round.duration_s)} · {round.tracks.length} 路并行
          </span>
          <span className="rt-chev">
            <Icon name={open ? "chevron-down" : "chevron-right"} size={12} />
          </span>
        </button>
      </div>
      {open && (
        <div className="rt-branches">
          <div className="rt-spine" aria-hidden="true" />
          {round.tracks.map((tr, idx) => (
            <TrackLeaf
              key={`${tr.key}-${idx}`}
              track={tr}
              roundStatus={round.status}
              showRoundContext={!tr.verdict_status}
            />
          ))}
          {round.repair && round.repair.issue_count ? (
            <div className="rt-repair-branch">
              <div className="rt-branch-arm is-repair" aria-hidden="true" />
              <div className="rt-repair-card" title={round.repair.summary}>
                <Icon name="wrench" size={12} />
                <span>主线定向返修</span>
                <span className="badge badge-yellow">{round.repair.issue_count} 项问题</span>
                {round.repair.steps ? <span className="mono muted">{round.repair.steps} 步</span> : null}
                {round.repair.duration_s ? <span className="mono muted">{fmtShortDur(round.repair.duration_s)}</span> : null}
              </div>
            </div>
          ) : null}
        </div>
      )}
    </div>
  );
}

export function ReviewTree({
  unit,
  tree,
  compact = false,
  className = "",
}: {
  unit: StageId;
  tree?: ReviewTreeResponseLike | null;
  compact?: boolean;
  className?: string;
}) {
  const stageTree: ReviewStageTree | undefined = tree?.stages?.[unit];
  const rounds = stageTree?.batches || [];
  const specialists = stageTree?.specialists || [];
  const [showHistory, setShowHistory] = useState(false);
  const [onlyLatest, setOnlyLatest] = useState(compact);

  const visibleRounds = useMemo(() => {
    if (rounds.length === 0) return [];
    if (onlyLatest) {
      const runningIdx = rounds.map((r, i) => (r.status === "running" ? i : -1)).filter((i) => i >= 0);
      if (runningIdx.length > 0) return rounds.slice(runningIdx[0]);
      return rounds.slice(-1);
    }
    if (showHistory) return rounds;
    return rounds.length > 4 ? rounds.slice(-4) : rounds;
  }, [rounds, onlyLatest, showHistory]);

  const isDemoTree = !stageTree || rounds.length === 0;

  if (isDemoTree) {
    return (
      <div className={`review-tree is-empty ${className}`}>
        <div className="rt-empty-note">
          <Icon name="shield-check" size={13} />
          <span>
            {unit === "U1" || unit === "U4"
              ? `阶段 ${unit} 当前由主代理执行与机械检查把关，暂无并行子代理独立评审记录。`
              : "该阶段尚未产生子代理独立评审记录。"}
          </span>
        </div>
      </div>
    );
  }

  const activeRunning = rounds.some((r) => r.status === "running");
  return (
    <div className={`review-tree ${className}`} data-review-tree-unit={unit}>
      <div className="rt-root-row">
        <div className={`rt-root-pill${activeRunning ? " is-live" : ""}`}>
          <span className="rt-root-mark"><Icon name="git-branch" size={13} /></span>
          <span>子代理审查树</span>
          <span className="badge badge-gray">{stageTree?.review_count || rounds.length} 轮评审</span>
          {activeRunning && <span className="badge badge-brand">子代理审查中</span>}
        </div>
        <div className="rt-root-actions">
          {rounds.length > 1 && (
            <button
              type="button"
              className={`btn btn-ghost btn-sm rt-toggle-btn${onlyLatest ? " is-active" : ""}`}
              onClick={() => setOnlyLatest((v) => !v)}
            >
              {onlyLatest ? "展开全部轮次" : "只看最新一轮"}
            </button>
          )}
          {!onlyLatest && rounds.length > 4 && (
            <button type="button" className="btn btn-ghost btn-sm rt-toggle-btn" onClick={() => setShowHistory((v) => !v)}>
              {showHistory ? "收起早期轮次" : `早期轮次 (${rounds.length - 4})`}
            </button>
          )}
        </div>
      </div>

      <div className="rt-trunk">
        {visibleRounds.map((r, idx) => (
          <div className="rt-round-wrap" key={r.id}>
            <div className="rt-junction" aria-hidden="true" />
            <RoundBranch round={r} defaultOpen={rounds.length <= 3 || idx === visibleRounds.length - 1} />
          </div>
        ))}
      </div>

      {specialists.length > 0 && (
        <div className="rt-specialists">
          <div className="rt-sp-header">
            <Icon name="git-branch" size={12} /> 专项子代理（{specialists.length} 次执行）
          </div>
          <div className="rt-branches rt-sp-branches">
            <div className="rt-spine" aria-hidden="true" />
            {specialists.map((s, i) => (
              <TrackLeaf key={`${s.key}-${i}`} track={s} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

type ReviewTreeResponseLike = NonNullable<import("../../types/studio").WorkItem["reviewTree"]>;
