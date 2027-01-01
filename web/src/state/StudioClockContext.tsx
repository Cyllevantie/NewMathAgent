/* Isolated 1-second clock context for live stage elapsed durations and confirmation countdowns.
   Keeping the 1s tick out of StudioContext prevents whole-tree re-renders across all useStudio() consumers. */

import React, { createContext, useContext, useEffect, useMemo, useRef, useState } from "react";
import { totalDur } from "../lib/format";
import type { ConfirmChatMessage, StageId, WorkItem } from "../types/studio";

export function computeElapsedSeconds(nowMs: number, startedAtMs: number): number {
  if (!Number.isFinite(nowMs) || !Number.isFinite(startedAtMs) || nowMs <= startedAtMs) {
    return 0;
  }
  // +50ms tolerance keeps 998ms browser timer jitter from skipping a 1s beat.
  return Math.max(0, Math.floor((nowMs - startedAtMs + 50) / 1000));
}

export function computeLiveStageSeconds(params: {
  baseSec: number;
  isActiveRunningStage: boolean;
  nowMs: number;
  stageStartedAtMs: number;
}): number {
  const base = Math.max(0, params.baseSec || 0);
  if (!params.isActiveRunningStage) return base;
  return base + computeElapsedSeconds(params.nowMs, params.stageStartedAtMs);
}

export function computeLiveConfirmSeconds(params: {
  baseRemainingSec: number;
  paused: boolean;
  nowMs: number;
  confirmStartedAtMs: number;
}): number {
  const base = Math.max(0, params.baseRemainingSec);
  if (params.paused) return base;
  return Math.max(0, base - computeElapsedSeconds(params.nowMs, params.confirmStartedAtMs));
}

export interface StudioClockValue {
  /** Wall-clock ms updated once per second only while a running stage or active confirm countdown is ticking. */
  nowMs: number;
  /** True when the 1s interval is actively ticking. */
  isTicking: boolean;
  /** Compute live stage duration in seconds without mutating StudioContext state. */
  getLiveStageDuration: (work: WorkItem, stageId: StageId) => number;
  /** Compute live total duration in seconds across all stages of a work item. */
  getLiveTotalDuration: (work: WorkItem) => number;
  /** Compute live remaining seconds for a confirmation card without mutating StudioContext state. */
  getLiveConfirmRemaining: (workId: string, msg: ConfirmChatMessage) => number;
}

const DEFAULT_CLOCK_VALUE: StudioClockValue = {
  nowMs: 0,
  isTicking: false,
  getLiveStageDuration: (work, stageId) => Math.max(0, work.stageDurations?.[stageId] || 0),
  getLiveTotalDuration: (work) => totalDur(work),
  getLiveConfirmRemaining: (_workId, msg) =>
    Math.max(0, typeof msg.remainingSec === "number" ? msg.remainingSec : 300),
};

const StudioClockContext = createContext<StudioClockValue>(DEFAULT_CLOCK_VALUE);

export interface StudioClockProviderProps {
  workId: string;
  isDemo: boolean;
  isRunning: boolean;
  currentStage: StageId;
  stageBaseSec: number;
  confirmStage: StageId | null;
  confirmBaseRemainingSec: number | null;
  confirmPaused: boolean;
  onDemoConfirmTimeout: (workId: string) => void;
  children: React.ReactNode;
}

interface ConfirmAnchor {
  dataKey: string;
  paused: boolean;
  effectiveBaseSec: number;
  startedAtMs: number;
  timeoutFired: boolean;
}

export function StudioClockProvider({
  workId,
  isDemo,
  isRunning,
  currentStage,
  stageBaseSec,
  confirmStage,
  confirmBaseRemainingSec,
  confirmPaused,
  onDemoConfirmTimeout,
  children,
}: StudioClockProviderProps) {
  const [nowMs, setNowMs] = useState<number>(() => Date.now());
  const renderNow = Date.now();

  const stageAnchorKey = isRunning && workId ? `${workId}|${currentStage}|${stageBaseSec}` : "";
  const stageAnchorRef = useRef<{ key: string; startedAtMs: number }>({
    key: stageAnchorKey,
    startedAtMs: renderNow,
  });
  if (stageAnchorRef.current.key !== stageAnchorKey) {
    stageAnchorRef.current = { key: stageAnchorKey, startedAtMs: renderNow };
  }

  const hasConfirm = Boolean(workId && confirmStage !== null && confirmBaseRemainingSec !== null);
  const confirmDataKey = hasConfirm ? `${workId}|${confirmStage}|${confirmBaseRemainingSec}` : "";
  const confirmAnchorRef = useRef<ConfirmAnchor>({
    dataKey: confirmDataKey,
    paused: confirmPaused,
    effectiveBaseSec: confirmBaseRemainingSec ?? 0,
    startedAtMs: renderNow,
    timeoutFired: false,
  });

  if (confirmAnchorRef.current.dataKey !== confirmDataKey) {
    confirmAnchorRef.current = {
      dataKey: confirmDataKey,
      paused: confirmPaused,
      effectiveBaseSec: confirmBaseRemainingSec ?? 0,
      startedAtMs: renderNow,
      timeoutFired: false,
    };
  } else if (hasConfirm && confirmAnchorRef.current.paused !== confirmPaused) {
    const prev = confirmAnchorRef.current;
    if (confirmPaused) {
      // Freeze the countdown at its current remaining value when paused locally (e.g. demo mode).
      const frozen = computeLiveConfirmSeconds({
        baseRemainingSec: prev.effectiveBaseSec,
        paused: false,
        nowMs: renderNow,
        confirmStartedAtMs: prev.startedAtMs,
      });
      confirmAnchorRef.current = {
        ...prev,
        paused: true,
        effectiveBaseSec: frozen,
        startedAtMs: renderNow,
      };
    } else {
      confirmAnchorRef.current = {
        ...prev,
        paused: false,
        startedAtMs: renderNow,
        timeoutFired: false,
      };
    }
  }

  const isConfirmTicking = hasConfirm && !confirmPaused;
  const isTicking = Boolean(stageAnchorKey) || isConfirmTicking;
  const onDemoTimeoutRef = useRef(onDemoConfirmTimeout);
  onDemoTimeoutRef.current = onDemoConfirmTimeout;

  useEffect(() => {
    if (!isTicking) return;
    const id = window.setInterval(() => {
      const now = Date.now();
      setNowMs(now);
      if (isDemo && isConfirmTicking && !confirmAnchorRef.current.timeoutFired) {
        const rem = computeLiveConfirmSeconds({
          baseRemainingSec: confirmAnchorRef.current.effectiveBaseSec,
          paused: false,
          nowMs: now,
          confirmStartedAtMs: confirmAnchorRef.current.startedAtMs,
        });
        if (rem <= 0) {
          confirmAnchorRef.current.timeoutFired = true;
          onDemoTimeoutRef.current(workId);
        }
      }
    }, 1000);
    return () => window.clearInterval(id);
  }, [isTicking, isDemo, isConfirmTicking, workId, stageAnchorKey, confirmDataKey, confirmPaused]);

  const stageStartedAtMs = stageAnchorRef.current.startedAtMs;
  const confirmEffectiveBaseSec = confirmAnchorRef.current.effectiveBaseSec;
  const confirmStartedAtMs = confirmAnchorRef.current.startedAtMs;
  const effectiveNowMs = Math.max(nowMs, stageStartedAtMs, confirmStartedAtMs);

  const value = useMemo<StudioClockValue>(() => {
    const getLiveStageDuration = (work: WorkItem, stageId: StageId): number => {
      const baseSec = work.stageDurations?.[stageId] || 0;
      const isActiveRunningStage =
        Boolean(stageAnchorKey) &&
        work.id === workId &&
        work.status === "running" &&
        work.currentStage === stageId &&
        currentStage === stageId;
      return computeLiveStageSeconds({
        baseSec,
        isActiveRunningStage,
        nowMs: effectiveNowMs,
        stageStartedAtMs,
      });
    };

    const getLiveTotalDuration = (work: WorkItem): number => {
      const baseTotal = totalDur(work);
      const isActiveRunningWork =
        Boolean(stageAnchorKey) &&
        work.id === workId &&
        work.status === "running" &&
        work.currentStage === currentStage;
      if (!isActiveRunningWork) return baseTotal;
      return baseTotal + computeElapsedSeconds(effectiveNowMs, stageStartedAtMs);
    };

    const getLiveConfirmRemaining = (targetWorkId: string, msg: ConfirmChatMessage): number => {
      const rawRem = typeof msg.remainingSec === "number" ? msg.remainingSec : 300;
      if (hasConfirm && targetWorkId === workId && msg.stage === confirmStage) {
        return computeLiveConfirmSeconds({
          baseRemainingSec: confirmEffectiveBaseSec,
          paused: Boolean(msg.paused),
          nowMs: effectiveNowMs,
          confirmStartedAtMs,
        });
      }
      return Math.max(0, rawRem);
    };

    return {
      nowMs: effectiveNowMs,
      isTicking,
      getLiveStageDuration,
      getLiveTotalDuration,
      getLiveConfirmRemaining,
    };
  }, [
    confirmEffectiveBaseSec,
    confirmStage,
    confirmStartedAtMs,
    currentStage,
    effectiveNowMs,
    hasConfirm,
    isTicking,
    stageAnchorKey,
    stageStartedAtMs,
    workId,
  ]);

  return <StudioClockContext.Provider value={value}>{children}</StudioClockContext.Provider>;
}

export function useStudioClock(): StudioClockValue {
  return useContext(StudioClockContext);
}

export function useStudioNow(): number {
  return useContext(StudioClockContext).nowMs;
}
