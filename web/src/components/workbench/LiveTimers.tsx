/* Isolated leaf clock-consumer components subscribing to StudioClockContext so only live timer text re-renders every 1s. */

import { fmtCountdown, fmtDur, totalDur } from "../../lib/format";
import { useStudioClock } from "../../state/StudioClockContext";
import type { ConfirmChatMessage, StageId, WorkItem } from "../../types/studio";
import { Icon } from "../common/Icon";

function TickingStageDurationText({ work, stageId, className }: { work: WorkItem; stageId: StageId; className?: string }) {
  const { getLiveStageDuration } = useStudioClock();
  return <span className={className}>{fmtDur(getLiveStageDuration(work, stageId))}</span>;
}

export function LiveStageDuration({
  work,
  stageId,
  className = "stage-dur",
}: {
  work: WorkItem;
  stageId: StageId;
  className?: string;
}) {
  if (work.status === "running" && work.currentStage === stageId) {
    return <TickingStageDurationText work={work} stageId={stageId} className={className} />;
  }
  return <span className={className}>{fmtDur(work.stageDurations[stageId])}</span>;
}

function TickingStageDurationBadge({ work, stageId }: { work: WorkItem; stageId: StageId }) {
  const { getLiveStageDuration } = useStudioClock();
  return (
    <span className="badge badge-gray mono">
      <Icon name="timer" size={12} /> {fmtDur(getLiveStageDuration(work, stageId))}
    </span>
  );
}

export function LiveStageDurationBadge({ work, stageId }: { work: WorkItem; stageId: StageId }) {
  if (work.status === "running" && work.currentStage === stageId) {
    return <TickingStageDurationBadge work={work} stageId={stageId} />;
  }
  return (
    <span className="badge badge-gray mono">
      <Icon name="timer" size={12} /> {fmtDur(work.stageDurations[stageId])}
    </span>
  );
}

function TickingTotalDuration({ work }: { work: WorkItem }) {
  const { getLiveTotalDuration } = useStudioClock();
  return <strong className="mono">{fmtDur(getLiveTotalDuration(work))}</strong>;
}

export function LiveTotalDuration({ work }: { work: WorkItem }) {
  if (work.status === "running") {
    return <TickingTotalDuration work={work} />;
  }
  return <strong className="mono">{fmtDur(totalDur(work))}</strong>;
}

export function LiveConfirmCard({
  workId,
  message,
  onAdvance,
  onFocusStage,
  onResumeCountdown,
}: {
  workId: string;
  message: ConfirmChatMessage;
  onAdvance: () => void;
  onFocusStage: (stage: StageId) => void;
  onResumeCountdown: () => void;
}) {
  const { getLiveConfirmRemaining } = useStudioClock();
  const rem = getLiveConfirmRemaining(workId, message);
  const tot = message.totalSec || 300;
  const pct = Math.max(0, Math.min(100, Math.round((rem / tot) * 100)));
  const isPaused = Boolean(message.paused);

  return (
    <div tabIndex={-1} role="region" aria-label="等待确认" className={`confirm-card${isPaused ? " is-paused" : ""}`}>
      <div className="confirm-card-head">
        <div className="confirm-card-title">
          <Icon name="pause" size={13} /> 等待你的确认
        </div>
        <span className={`confirm-duration badge ${isPaused ? "badge-brand" : "badge-yellow"} mono`}>
          {isPaused ? (
            <>
              <Icon name="pause" size={11} /> 讨论中已暂停 · 剩 {fmtCountdown(rem)}
            </>
          ) : (
            <>
              <svg width="16" height="16" viewBox="0 0 22 22" aria-hidden="true">
                <circle cx="11" cy="11" r="9" fill="none" stroke="currentColor" strokeWidth="2.5" opacity=".22" />
                <circle cx="11" cy="11" r="9" fill="none" stroke="currentColor" strokeWidth="2.5"
                  pathLength="100" strokeDasharray={pct + " 100"} transform="rotate(-90 11 11)" />
              </svg>
              <span>{rem > 0 ? fmtCountdown(rem) + " 后自动进入" : "正在等待阶段状态"}</span>
            </>
          )}
        </span>
      </div>
      <div style={{ fontSize: 12.5, color: "var(--text-secondary)" }}>{message.summary}</div>
      <div className="confirm-timer-track">
        <div className="confirm-timer-fill" style={{ width: `${pct}%` }} />
      </div>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <button type="button" className="btn btn-primary btn-sm" onClick={onAdvance}>
          确认进入下一阶段
        </button>
        <button type="button" className="btn btn-sm" onClick={() => onFocusStage(message.stage)}>
          查看详情
        </button>
        {isPaused && (
          <button type="button" className="btn btn-ghost btn-sm" onClick={onResumeCountdown}>
            恢复倒计时
          </button>
        )}
      </div>
    </div>
  );
}
