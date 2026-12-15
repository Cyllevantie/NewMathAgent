/* Backend workspace bootstrap, monotonic snapshot hydration, and live SSE event synchronization. */

import { useCallback, useEffect, useMemo, useRef } from "react";
import {
  applyCountdownToMessages,
  formatExecutionOutcome,
  stageLabel,
  telemetryToWorkMetrics,
  workspaceMetaToWorkItem,
} from "../api/adapters";
import {
  fetchCacheTelemetry,
  fetchDiscussionHistory,
  fetchFigureTemplates,
  fetchWorkspaceArtifacts,
  fetchWorkspaceDetail,
  fetchWorkspaceDocuments,
  fetchWorkspaceFigures,
  fetchWorkspaceLogs,
  fetchWorkspaceRevisions,
  fetchWorkspaces,
  fetchWorkspaceStatus,
  subscribeWorkspaceEvents,
} from "../api/client";
import { mergeAtlasTemplates } from "../data/atlasCatalog";
import { STAGES } from "../data/constants";
import { fmtLocalClock, nowHms } from "../lib/format";
import type { AtlasTemplate, ConfirmCountdownState, StageId, WorkItem } from "../types/studio";
import { repopConfirmOnWork } from "./workActions";

function mergeStageLogs(
  current: WorkItem["stageLogs"],
  byUnit: Record<string, Array<{ ts: string; text: string }>> | undefined,
): WorkItem["stageLogs"] {
  if (!byUnit) return current;
  const merged = { ...current };
  for (const unit of STAGES) {
    const incoming = (byUnit[unit.id] || []).map((l) => ({ ts: fmtLocalClock(l.ts), text: l.text }));
    if (incoming.length === 0) continue;
    const existing = current[unit.id] || [];
    const seen = new Set<string>();
    const combined: typeof existing = [];
    for (const item of [...existing, ...incoming]) {
      const key = `${item.ts}|${item.text}`;
      if (seen.has(key)) continue;
      seen.add(key);
      combined.push(item);
    }
    merged[unit.id] = combined.slice(-1000);
  }
  return merged;
}

interface UseWorkspaceSyncArgs {
  activeWorkId: string;
  activeWorkRef: React.MutableRefObject<WorkItem>;
  worksRef: React.MutableRefObject<WorkItem[]>;
  setWorks: React.Dispatch<React.SetStateAction<WorkItem[]>>;
  setActiveWorkId: React.Dispatch<React.SetStateAction<string>>;
  setAtlasTemplates: React.Dispatch<React.SetStateAction<AtlasTemplate[]>>;
  onOperationEventRef: React.MutableRefObject<(workId: string, eventName: string, data: Record<string, unknown>) => void>;
}

export function applyWorkspaceSseEvent(
  item: WorkItem,
  evName: string,
  data: Record<string, unknown>,
): WorkItem {
  if (evName === "confirm_countdown" && typeof data.state === "string") {
    const cd: ConfirmCountdownState = {
      unit: (typeof data.unit === "string" ? data.unit : item.currentStage) as StageId,
      state: data.state as ConfirmCountdownState["state"],
      total_seconds: typeof data.total_seconds === "number" ? data.total_seconds : 300,
      remaining_seconds:
        typeof data.remaining_seconds === "number"
          ? data.remaining_seconds
          : typeof data.remaining_s === "number"
            ? data.remaining_s
            : 0,
      reason: typeof data.reason === "string" ? data.reason : undefined,
    };
    return { ...item, messages: applyCountdownToMessages(item.messages, cd) };
  }

  if (evName === "confirm_required") {
    const unit = (typeof data.unit === "string" ? data.unit : item.currentStage) as StageId;
    if (data.reset_after_commit) {
      return repopConfirmOnWork({ ...item, currentStage: unit, status: "paused" });
    }
    const nextMsgs = applyCountdownToMessages(item.messages, {
      unit,
      state: "running",
      total_seconds: 300,
      remaining_seconds: 300,
    });
    return { ...item, currentStage: unit, status: "paused", messages: nextMsgs };
  }

  if (evName === "unit_restarted" && typeof data.unit === "string") {
    return applyWorkspaceSseEvent(item, "unit_status", { ...data, status: "running" });
  }

  if (evName === "unit_status" && typeof data.unit === "string" && typeof data.status === "string") {
    const unit = data.unit as StageId;
    const uStatus = data.status;
    if (!STAGES.some((s) => s.id === unit)) return item;
    const noteText =
      (typeof data.message === "string" && data.message) ||
      (typeof data.error === "string" && data.error) ||
      (typeof data.notes === "string" && data.notes) ||
      "";

    if (uStatus === "running") {
      const activeRunId = typeof data.run_id === "string" ? data.run_id : item.activeRunId;
      if (item.currentStage === unit && item.status === "running" &&
          item.messages.some((m) => m.type === "steps" && m.stage === unit && m.live)) {
        return { ...item, activeRunId };
      }
      const initLog = { ts: nowHms(), text: noteText || `已进入${stageLabel(unit)}，正在执行…` };
      const collapsed = item.messages
        .filter((m) => m.type !== "confirm" && !(m.type === "steps" && m.stage === unit && m.title.startsWith("当前阶段")))
        .map((m) =>
          m.type === "steps"
            ? {
                ...m,
                live: false,
                open: false,
                title: m.live || m.title.endsWith("可继续推进") || /^(当前阶段|正在运行|已启动)/.test(m.title)
                  ? stageLabel(m.stage) + "记录"
                  : m.title,
              }
            : m,
        );
      return {
        ...item,
        status: "running",
        activeRunId,
        currentStage: unit,
        stagesDone: item.stagesDone.filter((u) => u !== unit),
        stageLogs: {
          ...item.stageLogs,
          [unit]: [...(item.stageLogs[unit] || []), initLog].slice(-60),
        },
        messages: [
          ...collapsed,
          {
            type: "steps",
            stage: unit,
            title: "正在运行" + stageLabel(unit),
            open: true,
            live: true,
            logs: [...(item.stageLogs[unit] || []), initLog].slice(-40),
          },
        ],
      };
    }

    if (uStatus === "passed") {
      const doneSet = item.stagesDone.includes(unit) ? item.stagesDone : [...item.stagesDone, unit];
      return {
        ...item,
        stagesDone: doneSet,
        messages: item.messages.map((m) =>
          m.type === "steps" && m.stage === unit && (m.live || /^(当前阶段|正在运行)/.test(m.title))
            ? { ...m, live: false, open: false, title: "已完成" + stageLabel(unit) }
            : m,
        ),
      };
    }

    if (uStatus === "paused_confirm") {
      return {
        ...item,
        currentStage: unit,
        status: "paused",
        messages: item.messages.map((m) => (m.type === "steps" ? { ...m, live: false } : m)),
      };
    }

    if (uStatus === "cancelled" || uStatus === "failed" || uStatus === "unavailable") {
      const logEntry = noteText ? { ts: nowHms(), text: noteText } : null;
      return {
        ...item,
        currentStage: unit,
        status: uStatus === "failed" ? "failed" : "paused",
        stageLogs: logEntry
          ? { ...item.stageLogs, [unit]: [...(item.stageLogs[unit] || []), logEntry].slice(-60) }
          : item.stageLogs,
        messages: item.messages.map((m) =>
          m.type === "steps" && m.live
            ? {
                ...m, live: false,
                title: stageLabel(unit) + (uStatus === "unavailable" ? "检查未完成，可继续推进" :
                  uStatus === "cancelled" ? "已停止" : "执行失败"),
                logs: logEntry ? [...m.logs, logEntry].slice(-40) : m.logs,
              }
            : m,
        ),
      };
    }
  }

  if (evName === "discussion_epoch_reset") {
    return { ...item, discussionEpoch: null };
  }

  if (evName === "discussion_proposal_resolved" && typeof data.proposal_id === "string") {
    const pid = data.proposal_id;
    const nextStatus = data.status === "committed" ? ("committed" as const) : ("dismissed" as const);
    const execMode = typeof data.execution_mode === "string" ? data.execution_mode : undefined;
    return {
      ...item,
      discussionEpoch: nextStatus === "committed" ? null : item.discussionEpoch,
      messages: item.messages.map((m) =>
        m.type === "proposal" && m.proposal.proposal_id === pid
          ? {
              ...m,
              committing: false,
              proposal: { ...m.proposal, status: nextStatus },
              executionNote:
                nextStatus === "committed"
                  ? formatExecutionOutcome(execMode, m.proposal.target_unit)
                  : m.executionNote,
            }
          : m,
      ),
    };
  }

  if (evName === "discussion_proposal_failed" && typeof data.proposal_id === "string") {
    const pid = data.proposal_id;
    const errorMsg = typeof data.error === "string" ? data.error : "局部修订执行失败，文件已回滚";
    return {
      ...item,
      messages: item.messages.map((m) =>
        m.type === "proposal" && m.proposal.proposal_id === pid
          ? {
              ...m,
              committing: false,
              executionNote: errorMsg,
            }
          : m,
      ),
    };
  }

  if (evName === "log" && typeof data.message === "string") {
    const rawUnit = typeof data.unit === "string" ? data.unit.toUpperCase() : "";
    const targetUnit: StageId = STAGES.some((s) => s.id === rawUnit)
      ? (rawUnit as StageId)
      : item.currentStage;
    const tsRaw = typeof data.timestamp === "string" ? data.timestamp : "";
    const ts = tsRaw ? fmtLocalClock(tsRaw) : nowHms();
    const entry = { ts, text: data.message };
    return {
      ...item,
      stageLogs: {
        ...item.stageLogs,
        [targetUnit]: [...(item.stageLogs[targetUnit] || []), entry].slice(-80),
      },
      messages: item.messages.map((m) =>
        m.type === "steps" && m.live && m.stage === targetUnit
          ? { ...m, logs: [...m.logs, entry].slice(-40) }
          : m,
      ),
    };
  }

  if (evName === "status" && typeof data.status === "string") {
    return { ...item, status: data.status as WorkItem["status"] };
  }

  if (evName === "workflow_done") {
    // A delayed completion can arrive after the next stage has already started.
    if (item.activeRunId && data.run_id && item.activeRunId !== data.run_id) return item;
    return {
      ...item,
      activeRunId: null,
      status: data.cancelled ? "paused" : item.status === "running" ? "paused" : item.status,
      messages: item.messages.map((m) => (m.type === "steps" ? { ...m, live: false } : m)),
    };
  }

  return item;
}

export function useWorkspaceSync({
  activeWorkId,
  activeWorkRef,
  worksRef,
  setWorks,
  setActiveWorkId,
  setAtlasTemplates,
  onOperationEventRef,
}: UseWorkspaceSyncArgs) {
  const refreshSeqRef = useRef<Map<string, number>>(new Map());
  const telemetryRefreshTimerRef = useRef<number | null>(null);
  const backendOnlineRef = useRef<boolean>(false);

  /* Load backend figure templates and workspaces on mount. */
  useEffect(() => {
    let cancelled = false;
    fetchFigureTemplates()
      .then((tpls) => {
        if (!cancelled && tpls.length > 0) setAtlasTemplates(mergeAtlasTemplates(tpls));
      })
      .catch(() => {});

    fetchWorkspaces()
      .then((metas) => {
        if (cancelled) return;
        backendOnlineRef.current = true;
        if (metas.length > 0) {
          const mapped = metas.map((m) => workspaceMetaToWorkItem(m));
          setWorks((prev) => {
            const realIds = new Set(mapped.map((m) => m.id));
            const createdDuringFetch = prev.filter((w) => !w.isDemo && !realIds.has(w.id));
            return [...createdDuringFetch, ...mapped];
          });
          setActiveWorkId((prevId) => {
            const existing = worksRef.current.find((w) => w.id === prevId && !w.isDemo);
            return existing ? existing.id : mapped[0].id;
          });
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [setActiveWorkId, setAtlasTemplates, setWorks, worksRef]);

  const refreshBackendWorkspace = useCallback(
    async (projectId: string) => {
      const nextSeq = (refreshSeqRef.current.get(projectId) || 0) + 1;
      refreshSeqRef.current.set(projectId, nextSeq);
      const [detRes, artRes, figRes, telRes, statusRes, histRes, logRes, docRes, revRes] = await Promise.allSettled([
        fetchWorkspaceDetail(projectId),
        fetchWorkspaceArtifacts(projectId),
        fetchWorkspaceFigures(projectId),
        fetchCacheTelemetry(projectId),
        fetchWorkspaceStatus(projectId),
        fetchDiscussionHistory(projectId, 200),
        fetchWorkspaceLogs(projectId, 2000),
        fetchWorkspaceDocuments(projectId),
        fetchWorkspaceRevisions(projectId),
      ]);
      if (refreshSeqRef.current.get(projectId) !== nextSeq) return;
      const detail = detRes.status === "fulfilled" ? detRes.value : null;
      if (!detail) return;
      const hydrated = workspaceMetaToWorkItem(
        detail.workspace,
        detail,
        artRes.status === "fulfilled" ? artRes.value : [],
        figRes.status === "fulfilled" ? figRes.value : [],
        telRes.status === "fulfilled" ? telRes.value : null,
        statusRes.status === "fulfilled" ? statusRes.value : null,
        histRes.status === "fulfilled" ? histRes.value : null,
        logRes.status === "fulfilled" ? logRes.value : null,
        docRes.status === "fulfilled" ? docRes.value : null,
        revRes.status === "fulfilled" ? revRes.value : null,
      );
      setWorks((prev) =>
        prev.map((item) => {
          if (item.id !== projectId) return item;
          const hydratedStageLogs =
            logRes.status === "fulfilled"
              ? mergeStageLogs(hydrated.stageLogs, logRes.value.by_unit)
              : hydrated.stageLogs;
          const preservedStageLogs: WorkItem["stageLogs"] = {} as WorkItem["stageLogs"];
          for (const stg of STAGES) {
            const prevLogs = item.stageLogs[stg.id] || [];
            const newLogs = hydratedStageLogs[stg.id] || [];
            const seen = new Set<string>();
            const mergedLogs: typeof prevLogs = [];
            for (const entry of [...prevLogs, ...newLogs]) {
              const key = `${entry.ts}|${entry.text}`;
              if (seen.has(key)) continue;
              seen.add(key);
              mergedLogs.push(entry);
            }
            preservedStageLogs[stg.id] = mergedLogs.slice(-1000);
          }
          return {
            ...hydrated,
            stageLogs: preservedStageLogs,
            messages: histRes.status === "rejected"
              ? [...hydrated.messages, ...item.messages.filter((m) => m.type !== "steps" && m.type !== "confirm")]
              : hydrated.messages,
            cache: telRes.status === "rejected" ? item.cache : hydrated.cache,
            tokens: telRes.status === "rejected" ? item.tokens : hydrated.tokens,
            focusedStage: item.focusedStage,
            asideTab: item.asideTab,
            chatModelOverride: item.chatModelOverride,
            chatEffortOverride: item.chatEffortOverride,
          };
        }),
      );
    },
    [setWorks],
  );

  /* Always hydrate active backend workspace on switch/reconnect and subscribe to SSE stream. */
  useEffect(() => {
    const w = activeWorkRef.current;
    if (!w || w.isDemo) return;
    let cancelled = false;

    refreshBackendWorkspace(w.id).catch(() => {});

    const scheduleTelemetryRefresh = () => {
      if (telemetryRefreshTimerRef.current !== null) return;
      telemetryRefreshTimerRef.current = window.setTimeout(() => {
        telemetryRefreshTimerRef.current = null;
        if (cancelled) return;
        fetchCacheTelemetry(w.id)
          .then((tel) => {
            if (cancelled) return;
            const metrics = telemetryToWorkMetrics(tel);
            setWorks((prev) =>
              prev.map((item) => (item.id === w.id ? { ...item, cache: metrics.cache, tokens: metrics.tokens } : item)),
            );
          })
          .catch(() => {});
      }, 600);
    };

    const unsub = subscribeWorkspaceEvents(
      w.id,
      (evName, data) => {
        if (cancelled) return;

        if (
          evName === "operation_started" ||
          evName === "operation_progress" ||
          evName === "operation_completed" ||
          evName === "operation_cancelled" ||
          evName === "operation_failed"
        ) {
          onOperationEventRef.current(w.id, evName, data);
          return;
        }

        if (evName === "telemetry") {
          scheduleTelemetryRefresh();
          return;
        }

        if (
          // Supersede snapshots that started before a stage transition.
          (evName === "unit_status" && data.status === "running") ||
          evName === "workflow_done" ||
          evName === "focus_patch_result" ||
          evName === "patch_undone" ||
          evName === "figure_adopted" ||
          evName === "deliverables_packaged"
        ) {
          refreshBackendWorkspace(w.id).catch(() => {});
        }

        setWorks((prev) =>
          prev.map((item) => (item.id === w.id ? applyWorkspaceSseEvent(item, evName, data) : item)),
        );
      },
      {
        onReconnect: () => {
          if (!cancelled) refreshBackendWorkspace(w.id).catch(() => {});
        },
      },
    );

    const pollId = window.setInterval(() => {
      if (cancelled) return;
      const cur = worksRef.current.find((x) => x.id === w.id);
      if (!cur || cur.status !== "running") return;
      fetchWorkspaceLogs(w.id, 2000)
        .then((resp) => {
          if (cancelled) return;
          setWorks((prev) =>
            prev.map((item) =>
              item.id === w.id ? { ...item, stageLogs: mergeStageLogs(item.stageLogs, resp.by_unit) } : item,
            ),
          );
        })
        .catch(() => {});
      scheduleTelemetryRefresh();
    }, 4000);

    return () => {
      cancelled = true;
      window.clearInterval(pollId);
      if (telemetryRefreshTimerRef.current !== null) {
        window.clearTimeout(telemetryRefreshTimerRef.current);
        telemetryRefreshTimerRef.current = null;
      }
      unsub();
    };
  }, [activeWorkId, activeWorkRef, onOperationEventRef, refreshBackendWorkspace, setWorks]);

  return useMemo(
    () => ({
      refreshBackendWorkspace,
      backendOnlineRef,
    }),
    [refreshBackendWorkspace],
  );
}
