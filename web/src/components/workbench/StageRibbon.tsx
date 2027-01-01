/* Compact 5-stage ribbon with spring progress track, stage focus pop bounce, live duration timers, and sub-agent review tree branches. */

import { useEffect, useLayoutEffect, useRef } from "react";
import { STAGES } from "../../data/constants";
import { uiKey, useSessionUi } from "../../hooks/useSessionUi";
import { makeSpring, runSpringJob, stopSpringJob, type SpringJob } from "../../lib/spring";
import { useStudio } from "../../state/StudioContext";
import { Icon } from "../common/Icon";
import { LiveStageDuration, LiveTotalDuration } from "./LiveTimers";
import { ReviewTree } from "./ReviewTree";
import { WorkbenchPopover } from "./WorkbenchPopover";

export function StageRibbon() {
  const { activeWork, focusStage, popStageId, clearPopStage } = useStudio();
  const wrapRef = useRef<HTMLDivElement>(null);
  const fillRef = useRef<HTMLDivElement>(null);
  const prevPctRef = useRef<number | null>(null);
  const barJobRef = useRef<SpringJob | null>(null);
  const popJobRef = useRef<SpringJob | null>(null);
  const poppedElRef = useRef<HTMLElement | null>(null);

  const doneIdx = Math.max(
    0,
    STAGES.reduce(
      (acc, s, idx) => (activeWork.stagesDone.includes(s.id) || activeWork.currentStage === s.id ? idx : acc),
      0,
    ),
  );
  const targetPct = STAGES.length > 1 ? Math.round((doneIdx / (STAGES.length - 1)) * 100) : 0;

  useLayoutEffect(() => {
    const fill = fillRef.current;
    if (!fill) return;
    const prev = prevPctRef.current;
    prevPctRef.current = targetPct;
    stopSpringJob(barJobRef.current);
    if (prev === null || Math.abs(prev - targetPct) < 0.5) {
      fill.style.width = `${targetPct}%`;
    } else {
      const pS = makeSpring(prev, 180, 22);
      pS.t = targetPct;
      barJobRef.current = runSpringJob({
        springs: [pS],
        onUpdate() {
          fill.style.width = `${Math.max(0, Math.min(100, pS.x)).toFixed(2)}%`;
        },
      });
    }
  }, [targetPct, activeWork.id]);

  useEffect(() => {
    if (!popStageId || !wrapRef.current) return;
    const popped = wrapRef.current.querySelector(`[data-focus-stage="${popStageId}"]`) as HTMLElement | null;
    clearPopStage();
    stopSpringJob(popJobRef.current);
    if (poppedElRef.current) {
      poppedElRef.current.style.transform = "";
      poppedElRef.current = null;
    }
    if (!popped) return;
    poppedElRef.current = popped;
    popped.style.transform = "";
    const sc = makeSpring(0.9, 520, 18);
    sc.v = 3.2;
    sc.t = 1;
    popJobRef.current = runSpringJob({
      springs: [sc],
      onUpdate() {
        popped.style.transform = `scale(${sc.x.toFixed(3)})`;
      },
      onDone() {
        popped.style.transform = "";
        if (poppedElRef.current === popped) poppedElRef.current = null;
      },
    });
  }, [popStageId, clearPopStage]);

  useEffect(() => {
    return () => {
      stopSpringJob(barJobRef.current);
      stopSpringJob(popJobRef.current);
      if (poppedElRef.current) {
        poppedElRef.current.style.transform = "";
        poppedElRef.current = null;
      }
    };
  }, []);

  const stateTag = (state?: string) =>
    state === "failed" ? "失败" : state === "cancelled" ? "已取消" : state === "unavailable" ? "未完成" : "";
  const interruptedStages = STAGES.filter((s) => {
    const st = activeWork.unitStates?.[s.id]?.status;
    return st === "failed" || st === "unavailable" || st === "cancelled";
  });

  const focused = activeWork.focusedStage || activeWork.currentStage;
  useLayoutEffect(() => {
    const strip = wrapRef.current;
    const button = strip?.querySelector<HTMLElement>('[data-focus-stage="' + focused + '"]');
    if (!strip || !button) return;
    const ensureVisible = () => {
      const current = button.getBoundingClientRect();
      const visible = strip.getBoundingClientRect();
      if (current.left < visible.left) strip.scrollLeft += current.left - visible.left;
      else if (current.right > visible.right) strip.scrollLeft += current.right - visible.right;
    };
    const observer = new ResizeObserver(ensureVisible);
    observer.observe(strip);
    ensureVisible();
    return () => observer.disconnect();
  }, [focused, activeWork.id]);
  const activeTreeUnit = STAGES.find((s) => (activeWork.reviewTree?.stages?.[s.id]?.active_reviews || 0) > 0)?.id || null;
  const reviewChipStage = activeTreeUnit || focused;
  const [treeOpen, setTreeOpen] = useSessionUi(uiKey("work", activeWork.id, reviewChipStage, "review-strip"), false);
  const reviewChipTree = activeWork.reviewTree?.stages?.[reviewChipStage];
  const reviewChipActive = (reviewChipTree?.active_reviews || 0) > 0;
  const reviewChipRounds = reviewChipTree?.review_count || 0;

  return (
    <div className="stage-ribbon-wrap">
      <div className="stage-ribbon" role="group" aria-label="五个建模阶段">
        <div className="stage-stepper-wrap" ref={wrapRef}>
          <div className="stage-stepper-track">
            <div className="stage-stepper-fill" ref={fillRef} style={{ width: `${targetPct}%` }} />
          </div>
          {STAGES.map((s) => {
            const done = activeWork.stagesDone.includes(s.id);
            const active = activeWork.currentStage === s.id && !done;
            const isFocused = activeWork.focusedStage === s.id;
            const state = activeWork.unitStates?.[s.id]?.status;
            const repairRounds = activeWork.unitStates?.[s.id]?.repairRounds || 0;
            const isRepairing = active && activeWork.status === "running" && repairRounds > 0;
            const interrupted = state === "failed" || state === "unavailable" || state === "cancelled";
            const stTree = activeWork.reviewTree?.stages?.[s.id];
            const stSessions = (stTree?.batches || []).reduce((acc, r) => acc + (r.tracks?.length || 0), 0) + (stTree?.specialists?.length || 0);
            const stRunning = (stTree?.active_reviews || 0) > 0;
            return (
              <button
                key={s.id}
                type="button"
                className={`stage-pill${done ? " done" : active ? " active" : ""}${isFocused ? " focused" : ""}`}
                data-focus-stage={s.id}
                data-running={active && activeWork.status === "running" && (!state || state === "running") ? true : undefined}
                data-unit-state={state}
                title={
                  isRepairing
                    ? `${s.title} · 返修第 ${repairRounds} 轮`
                    : activeWork.unitStates?.[s.id]?.notes || s.title
                }
                onClick={() => focusStage(s.id)}
              >
                {done ? (
                  <svg className="stage-check-svg" viewBox="0 0 16 16" aria-hidden="true">
                    <path pathLength="1" d="M3.2 8.4L6.6 11.8L13 4.8" />
                  </svg>
                ) : interrupted ? (
                  <span className="lamp lamp-yellow" />
                ) : active ? (
                  <span className="lamp lamp-blue" style={{ width: 6, height: 6 }} />
                ) : (
                  <Icon name="square" size={10} className="stage-idle-square" />
                )}
                <span>
                  {s.num} {s.title}
                </span>
                {isRepairing && <span className="stage-repair-tag">修{repairRounds}</span>}
                {interrupted && <span className="stage-state-tag">{stateTag(state)}</span>}
                {stSessions > 0 && (
                  <span className={`stage-subagent-tag${stRunning ? " is-live" : ""}`} title={`子代理评审记录 ${stSessions} 次`}>
                    <Icon name="git-branch" size={10} />
                    {stSessions}
                  </span>
                )}
                <LiveStageDuration work={activeWork} stageId={s.id} />
              </button>
            );
          })}
        </div>
        <span className="total-dur-pill">
          <Icon name="timer" size={12} /> 总时长 <LiveTotalDuration work={activeWork} />
        </span>
        {interruptedStages.length > 0 && (
          <span
            className="stage-interrupt-hint"
            title={interruptedStages
              .map((s) => `${s.num} ${s.title}：${stateTag(activeWork.unitStates?.[s.id]?.status)}${activeWork.unitStates?.[s.id]?.notes ? `（${activeWork.unitStates?.[s.id]?.notes}）` : ""}`)
              .join("；")}
          >
            {interruptedStages.map((s) => `${s.num} ${s.title}${stateTag(activeWork.unitStates?.[s.id]?.status)}`).join("、")}
          </span>
        )}
      </div>

      {reviewChipRounds > 0 && (
        <div className="stage-review-strip">
          <WorkbenchPopover
            key={activeWork.id + ":" + reviewChipStage}
            title={reviewChipStage + " 子代理审查"}
            open={treeOpen}
            onOpenChange={setTreeOpen}
            triggerClassName={"stage-review-strip-btn" + (reviewChipActive ? " is-live" : "")}
            panelClassName="stage-review-popover"
            maxWidth={560}
            maxHeight={440}
            trigger={(
              <>
                <span className="srs-rail" aria-hidden="true" />
                <Icon name="git-branch" size={12} />
                <span className="srs-title">
                  {reviewChipStage} 子代理审查
                  {reviewChipActive ? <span className="srs-live">审查中</span> : null}
                </span>
                <span className="srs-meta mono">
                  {reviewChipRounds} 轮 · {reviewChipTree?.batches?.at(-1)?.tracks?.length || 0} 路并行
                </span>
                <span className="srs-chev"><Icon name="chevron-down" className="disclosure-chevron" size={11} /></span>
              </>
            )}
          >
            <ReviewTree workId={activeWork.id} unit={reviewChipStage} tree={activeWork.reviewTree} compact />
          </WorkbenchPopover>
        </div>
      )}
    </div>
  );
}
