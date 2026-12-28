/* Compact 5-stage ribbon with spring progress track, stage focus pop bounce, and live duration timers. */

import { useEffect, useLayoutEffect, useRef } from "react";
import { STAGES } from "../../data/constants";
import { fmtDur, totalDur } from "../../lib/format";
import { makeSpring, runSpringJob, stopSpringJob, type SpringJob } from "../../lib/spring";
import { useStudio } from "../../state/StudioContext";
import { Icon } from "../common/Icon";

export function StageRibbon() {
  const { activeWork, focusStage, popStageId, clearPopStage } = useStudio();
  const wrapRef = useRef<HTMLDivElement>(null);
  const fillRef = useRef<HTMLDivElement>(null);
  const prevPctRef = useRef<number | null>(null);
  const barJobRef = useRef<SpringJob | null>(null);
  const popJobRef = useRef<SpringJob | null>(null);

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
    if (!popped) return;
    stopSpringJob(popJobRef.current);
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
      },
    });
  }, [popStageId, clearPopStage]);

  useEffect(() => {
    return () => {
      stopSpringJob(barJobRef.current);
      stopSpringJob(popJobRef.current);
    };
  }, []);

  const stateTag = (state?: string) =>
    state === "failed" ? "失败" : state === "cancelled" ? "已取消" : state === "unavailable" ? "未完成" : "";
  const interruptedStages = STAGES.filter((s) => {
    const st = activeWork.unitStates?.[s.id]?.status;
    return st === "failed" || st === "unavailable" || st === "cancelled";
  });

  return (
    <div className="stage-ribbon" role="group" aria-label="五个建模阶段">
      <div className="stage-stepper-wrap" ref={wrapRef}>
        <div className="stage-stepper-track">
          <div className="stage-stepper-fill" ref={fillRef} style={{ width: `${targetPct}%` }} />
        </div>
        {STAGES.map((s) => {
          const done = activeWork.stagesDone.includes(s.id);
          const active = activeWork.currentStage === s.id && !done;
          const focused = activeWork.focusedStage === s.id;
          const state = activeWork.unitStates?.[s.id]?.status;
          const repairRounds = activeWork.unitStates?.[s.id]?.repairRounds || 0;
          const isRepairing = active && activeWork.status === "running" && repairRounds > 0;
          const interrupted = state === "failed" || state === "unavailable" || state === "cancelled";
          return (
            <button
              key={s.id}
              type="button"
              className={`stage-pill${done ? " done" : active ? " active" : ""}${focused ? " focused" : ""}`}
              data-focus-stage={s.id}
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
                  <path d="M3.2 8.4L6.6 11.8L13 4.8" />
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
              <span className="stage-dur">{fmtDur(activeWork.stageDurations[s.id])}</span>
            </button>
          );
        })}
      </div>
      <span className="total-dur-pill">
        <Icon name="timer" size={12} /> 总时长 <strong className="mono">{fmtDur(totalDur(activeWork))}</strong>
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
  );
}
