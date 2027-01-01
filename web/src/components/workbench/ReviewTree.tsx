/* Sub-agent review tree: real tracks from run logs + persisted verdicts, rendered as branching tree limbs. */

import { useId } from "react";
import { uiKey, useSessionUi } from "../../hooks/useSessionUi";
import type { ReviewRound, ReviewStageTree, ReviewTrack, StageId } from "../../types/studio";
import { Disclosure } from "../common/Disclosure";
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

function issueChanges(previous?: ReviewRound, current?: ReviewRound) {
  if (!previous || !current || !["pass", "advisory", "verified_failure"].includes(previous.status) ||
    !["pass", "advisory", "verified_failure"].includes(current.status)) return null;

  const examined = new Set(current.tracks
    .filter((track) => !track.reused && ["pass", "advisory", "verified_failure"].includes(track.verdict_status || ""))
    .map((track) => track.label));
  const keyedIssues = (round: ReviewRound) => new Map(round.tracks.flatMap((track) =>
    (track.issues || []).flatMap((issue) => {
      const label = issue.code || issue.description;
      return label ? [[track.label + "\u0000" + label, { track: track.label, label }] as const] : [];
    })));
  const before = keyedIssues(previous);
  const after = keyedIssues(current);
  const result = [
    { name: "新增", labels: [...after].filter(([id, value]) => !before.has(id) && examined.has(value.track)).map(([, value]) => value.label) },
    { name: "延续", labels: [...after].filter(([id]) => before.has(id)).map(([, value]) => value.label) },
    { name: "已解决", labels: [...before].filter(([id, value]) => !after.has(id) && examined.has(value.track)).map(([, value]) => value.label) },
  ];
  return result.some((item) => item.labels.length > 0) ? result : null;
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
  scope,
  roundStatus,
  showRoundContext = false,
}: {
  track: ReviewTrack;
  scope: string;
  roundStatus?: string;
  showRoundContext?: boolean;
}) {
  const [open, setOpen] = useSessionUi(uiKey(scope, "track", track.key), false);
  const id = useId();
  const vs = resolveTrackVisual(track);
  const statusCls = `rt-leaf-status is-${vs}`;
  const hasDetail = Boolean(track.summary || (track.issues && track.issues.length > 0) || track.last_message);
  const heading = (
    <span className="rt-leaf-head">
      <span className={statusCls} title={STATUS_LABEL[vs]}><i className="rt-dot" /></span>
      <span className="rt-leaf-name">{track.label}</span>
      <span className={`badge rt-mini-badge is-${vs}`}>
        {vs === "completed" && showRoundContext ? "已完成" : STATUS_LABEL[vs]}
      </span>
      <span className="rt-leaf-meta mono">
        {track.duration_s ? fmtShortDur(track.duration_s) : ""}
        {track.steps ? ` · ${track.steps}步` : ""}
      </span>
      {hasDetail && <Icon name="chevron-down" className="disclosure-chevron" size={12} />}
    </span>
  );
  return (
    <div className={`rt-leaf is-${vs}${open ? " is-open" : ""}`} data-track-key={track.key}>
      <div className="rt-branch-arm" aria-hidden="true" />
      <div className="rt-leaf-card">
        {hasDetail ? (
          <button type="button" className="rt-leaf-toggle" aria-controls={id} aria-expanded={open} onClick={() => setOpen((v) => !v)}>
            {heading}
          </button>
        ) : heading}
        {vs === "running" && track.last_message && (
          <Disclosure open={!open}><div className="rt-leaf-preview">{track.last_message}</div></Disclosure>
        )}
        <Disclosure open={open && hasDetail} id={id}>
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
        </Disclosure>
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

function RoundBranch({ round, scope, defaultOpen }: { round: ReviewRound; scope: string; defaultOpen: boolean }) {
  const [open, setOpen] = useSessionUi(uiKey(scope, "expanded"), defaultOpen);
  const id = useId();
  return (
    <div className={`rt-round is-${round.status}`} data-review-round={round.seq}>
      <div className="rt-round-node-wrap">
        <button type="button" className="rt-round-node" aria-expanded={open} aria-controls={id} onClick={() => setOpen((v) => !v)}>
          <span className={`rt-round-badge ${verdictPillClass(round.status)}`}>
            <Icon name={round.status === "running" ? "loader" : "shield-check"} size={11} />
            第 {round.seq} 轮评审
          </span>
          <span className={`rt-pill ${verdictPillClass(round.status)}`}>{verdictPillText(round)}</span>
          <span className="rt-round-meta mono">
            {fmtShortDur(round.duration_s)} · {round.tracks.length} 路并行
          </span>
          <span className="rt-chev">
            <Icon name="chevron-down" className="disclosure-chevron" size={12} />
          </span>
        </button>
      </div>
      <Disclosure open={open} id={id}>
        <div className="rt-branches">
          <div className="rt-spine" aria-hidden="true" />
          {round.tracks.map((tr, idx) => (
            <TrackLeaf
              key={`${tr.key}-${idx}`}
              track={tr}
              scope={uiKey(scope, idx)}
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
      </Disclosure>
    </div>
  );
}

export function ReviewTree({
  workId,
  unit,
  tree,
  compact = false,
  className = "",
}: {
  workId: string;
  unit: StageId;
  tree?: ReviewTreeResponseLike | null;
  compact?: boolean;
  className?: string;
}) {
  const stageTree: ReviewStageTree | undefined = tree?.stages?.[unit];
  const rounds = stageTree?.batches || [];
  const specialists = stageTree?.specialists || [];
  const scope = uiKey("work", workId, unit, compact ? "ribbon-review" : "aside-review");
  const [showHistory, setShowHistory] = useSessionUi(uiKey(scope, "history"), false);
  const [onlyLatest, setOnlyLatest] = useSessionUi(uiKey(scope, "latest"), compact);
  const historyId = useId();
  const recentId = useId();
  const runningIndex = rounds.findIndex((round) => round.status === "running");
  const latestStart = runningIndex >= 0 ? runningIndex : Math.max(0, rounds.length - 1);
  const historyEnd = Math.min(latestStart, Math.max(0, rounds.length - 4));
  const renderRound = (round: ReviewRound) => (
    <div className="rt-round-wrap" key={round.id}>
      <div className="rt-junction" aria-hidden="true" />
      <RoundBranch
        round={round}
        scope={uiKey(scope, "round", round.id)}
        defaultOpen={rounds.length <= 3 || round === rounds.at(-1) || round.status === "running"}
      />
    </div>
  );

  const empty = rounds.length === 0 && specialists.length === 0;

  if (empty) {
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
  const changes = !compact && !activeRunning ? issueChanges(rounds.at(-2), rounds.at(-1)) : null;
  return (
    <div className={`review-tree ${className}`} data-review-tree-unit={unit}>
      <div className="rt-root-row">
        <div className={`rt-root-pill${activeRunning ? " is-live" : ""}`}>
          {!compact && (
            <>
              <span className="rt-root-mark"><Icon name="git-branch" size={13} /></span>
              <span>子代理审查树</span>
            </>
          )}
          {rounds.length > 0 && <span className="badge badge-gray">{stageTree?.review_count || rounds.length} 轮评审</span>}
          {activeRunning && <span className="badge badge-brand">子代理审查中</span>}
        </div>
        <div className="rt-root-actions">
          {rounds.length > 1 && (
            <button
              type="button"
              className={`btn btn-ghost btn-sm rt-toggle-btn${onlyLatest ? " is-active" : ""}`}
              aria-controls={recentId + " " + historyId}
              aria-expanded={!onlyLatest}
              onClick={() => {
                if (onlyLatest) setShowHistory(true);
                setOnlyLatest((v) => !v);
              }}
            >
              {onlyLatest ? "展开全部轮次" : "只看最新一轮"}
            </button>
          )}
          {!onlyLatest && historyEnd > 0 && (
            <button type="button" className="btn btn-ghost btn-sm rt-toggle-btn" aria-controls={historyId} aria-expanded={showHistory} onClick={() => setShowHistory((v) => !v)}>
              {showHistory ? "收起早期轮次" : `早期轮次 (${historyEnd})`}
            </button>
          )}
        </div>
      </div>

      {(!compact && activeRunning) && <p className="review-diff" role="status">等待本轮评审返回</p>}
      {changes && <div className="review-diff" aria-label="最近两轮问题对照">
        {changes.map(({ name, labels }) => (
          <span key={name} title={labels.join("、")}>{name} {labels.length}{labels.length === 1 ? " · " + labels[0] : ""}</span>
        ))}
      </div>}
      <div className="rt-trunk">
        {rounds.slice(latestStart).reverse().map(renderRound)}
        <Disclosure open={!onlyLatest && latestStart > historyEnd} id={recentId}>
          <div className="rt-round-group">{rounds.slice(historyEnd, latestStart).reverse().map(renderRound)}</div>
        </Disclosure>
        <Disclosure open={!onlyLatest && showHistory && historyEnd > 0} id={historyId}>
          <div className="rt-round-group">{rounds.slice(0, historyEnd).reverse().map(renderRound)}</div>
        </Disclosure>
      </div>

      {specialists.length > 0 && (
        <div className="rt-specialists">
          <div className="rt-sp-header">
            <Icon name="git-branch" size={12} /> 专项子代理（{specialists.length} 次执行）
          </div>
          <div className="rt-branches rt-sp-branches">
            <div className="rt-spine" aria-hidden="true" />
            {specialists.map((s, i) => (
              <TrackLeaf key={`${s.key}-${i}`} track={s} scope={uiKey(scope, "specialists", i)} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

type ReviewTreeResponseLike = NonNullable<import("../../types/studio").WorkItem["reviewTree"]>;
