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
  fetchWorkspaceVersions,
  type WorkspaceVersions,
  subscribeWorkspaceEvents,
} from "../api/client";
import { mergeAtlasTemplates } from "../data/atlasCatalog";
import { STAGES } from "../data/constants";
import { createSeedWorks } from "../data/seedWorks";
import { fmtLocalClock, nowHms } from "../lib/format";
import type { AtlasTemplate, ConfirmCountdownState, StageId, StageLogEntry, ThoughtEntry, WorkItem } from "../types/studio";
import { repopConfirmOnWork } from "./workActions";

// Keep the full stage history: the server can return every persisted line with full=1.
const STAGE_LOG_CLIENT_LIMIT = 50000;
function stageLogWindow(rows: StageLogEntry[]): StageLogEntry[] {
  if (rows.length <= STAGE_LOG_CLIENT_LIMIT) return rows;
  return rows.slice(-STAGE_LOG_CLIENT_LIMIT);
}

export function mergeStageLogs(
  current: WorkItem["stageLogs"],
  byUnit: Record<string, StageLogEntry[]> | undefined,
  afterSeq = 0,
): WorkItem["stageLogs"] {
  if (!byUnit) return current;
  const merged = { ...current };
  for (const unit of STAGES) {
    const incoming = (byUnit[unit.id] || []).map((l) => ({ ...l, ts: fmtLocalClock(l.ts) }));
    if (incoming.length === 0) continue;
    const existing = current[unit.id] || [];
    if (incoming.every(l => l.seq)) {
      // Only a confirmed HTTP cursor advances the lower bound. A newer SSE event
      // can arrive ahead of a missed entry while the HTTP delta is in flight.
      const last = incoming[incoming.length - 1].seq!;
      merged[unit.id] = stageLogWindow([
        ...existing.filter(l => l.seq && l.seq <= afterSeq), ...incoming,
        ...existing.filter(l => l.seq && l.seq > last),
      ]);
      continue;
    }
    const seen = new Set<string>();
    const combined: typeof existing = [];
    for (const item of [...existing, ...incoming]) {
      const key = `${item.ts}|${item.text}`;
      if (seen.has(key)) continue;
      seen.add(key);
      combined.push(item);
    }
    merged[unit.id] = stageLogWindow(combined);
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
    return { ...item, currentStage: unit, status: "paused", activeRunId: null,
      unitStates: { ...item.unitStates, [unit]: { status: "paused_confirm" } }, messages: nextMsgs };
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

    if (uStatus !== "running" && data.run_id && item.activeRunId && item.activeRunId !== data.run_id) return item;
    item = { ...item, unitStates: { ...item.unitStates, [unit]: { status: uStatus, notes: noteText } },
      focusedStage: item.currentStage === item.focusedStage ? unit : item.focusedStage };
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
          [unit]: stageLogWindow([...(item.stageLogs[unit] || []), initLog]),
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
        activeRunId: null,
        stagesDone: item.stagesDone.filter(id => id !== unit),
        stageLogs: logEntry
          ? { ...item.stageLogs, [unit]: stageLogWindow([...(item.stageLogs[unit] || []), logEntry]) }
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
    const seq = typeof data.seq === "number" ? data.seq : undefined;
    if (seq && item.stageLogs[targetUnit]?.some(l => l.seq === seq)) return item;
    const entry: StageLogEntry = {
      ts, text: data.message, seq,
      tag: typeof data.tag === "string" ? data.tag : undefined,
      level: typeof data.level === "string" ? data.level : undefined,
      milestone: data.milestone === true,
    };
    return {
      ...item,
      stageLogs: {
        ...item.stageLogs,
        [targetUnit]: stageLogWindow([...(item.stageLogs[targetUnit] || []), entry]),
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
  const incompleteRef = useRef(new Set<string>());
  const logSeqRef = useRef(new Map<string, number>());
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

    let loading = false;
    const updateList = async () => {
      if (cancelled || loading || (document.hidden && backendOnlineRef.current)) return;
      loading = true;
      const initialIds = new Set(worksRef.current.map(item => item.id));
      try {
        const metas = await fetchWorkspaces();
        if (cancelled) return;
        backendOnlineRef.current = true;
        const current = worksRef.current;
        // Discard an old list if the user added/deleted a project while it was in flight.
        if (initialIds.size !== current.length || current.some(item => !initialIds.has(item.id))) return;
        if (!metas.length) {
          if (current.some(w => !w.isDemo)) {
            const demos = createSeedWorks();
            setWorks(demos);
            setActiveWorkId(demos[0].id);
          }
          return;
        }
        const mapped = metas.map(m => workspaceMetaToWorkItem(m));
        const active = activeWorkRef.current;
        const byId = new Map(mapped.map(m => [m.id, m]));
        setWorks(prev => {
          const old = new Map(prev.map(item => [item.id, item]));
          const next = mapped.map(item => {
            const prior = old.get(item.id);
            if (!prior || prior.isDemo) return item;
            if (item.id === active?.id) return prior;
            return { ...prior, name: item.name, status: item.status, currentStage: item.currentStage,
              stageDurations: item.stageDurations, unitStates: item.unitStates, stagesDone: item.stagesDone,
              outputDir: item.outputDir, confirmMode: item.confirmMode };
          });
          // Preserve local work created after the response, including a pending upload.
          return [...prev.filter(w => !w.isDemo && !byId.has(w.id) && !initialIds.has(w.id)), ...next];
        });
        setActiveWorkId(prevId => byId.has(prevId) || !initialIds.has(prevId) ? prevId : mapped[0].id);
      } catch {
        // A transient failure keeps the existing list. The timer also retries a failed initial load.
      } finally {
        loading = false;
      }
    };
    void updateList();
    const timer = window.setInterval(updateList, 8000);
    document.addEventListener("visibilitychange", updateList);
    window.addEventListener("focus", updateList);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", updateList);
      window.removeEventListener("focus", updateList);
    };
  }, [setActiveWorkId, setAtlasTemplates, setWorks, worksRef, activeWorkRef]);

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
        fetchWorkspaceLogs(projectId, 200000, 0, true),
        fetchWorkspaceDocuments(projectId),
        fetchWorkspaceRevisions(projectId),
      ]);
      if (refreshSeqRef.current.get(projectId) !== nextSeq) return;
      if ([detRes, figRes, telRes, statusRes, histRes, logRes, docRes, revRes].some(r => r.status === "rejected")) {
        incompleteRef.current.add(projectId);
      } else {
        incompleteRef.current.delete(projectId);
      }
      const detail = detRes.status === "fulfilled" ? detRes.value : null;
      if (!detail) return;
      if (logRes.status === "fulfilled") logSeqRef.current.set(projectId, logRes.value.next_seq);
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
          const preservedStageLogs = mergeStageLogs(item.stageLogs, logRes.status === "fulfilled" ? logRes.value.by_unit : undefined);
          /* Keep client-captured thinking chains when history hydration rebuilds the list. */
          const preservedProcess = new Map<string, ThoughtEntry[]>();
          for (const m of item.messages) {
            if (m.type === "agent" && m.process?.length) preservedProcess.set(m.text, m.process);
          }
          const mergedMessages = hydrated.messages.map((m) =>
            m.type === "agent" && preservedProcess.has(m.text) ? { ...m, process: preservedProcess.get(m.text) } : m,
          );
          return {
            ...hydrated,
            stageLogs: preservedStageLogs,
            messages: histRes.status === "rejected"
              ? [...hydrated.messages, ...item.messages.filter((m) => m.type !== "steps" && m.type !== "confirm")]
              : mergedMessages,
            cache: telRes.status === "rejected" ? item.cache : hydrated.cache,
            tokens: telRes.status === "rejected" ? item.tokens : hydrated.tokens,
            unitStates: statusRes.status === "fulfilled" ? hydrated.unitStates : item.unitStates,
            files: docRes.status === "fulfilled" || !item.files.length ? hydrated.files : item.files,
            figures: figRes.status === "fulfilled" ? hydrated.figures : item.figures,
            stageDocs: docRes.status === "fulfilled" ? hydrated.stageDocs : item.stageDocs,
            revisions: revRes.status === "fulfilled" ? hydrated.revisions : item.revisions,
            focusedStage: item.focusedStage === item.currentStage ? hydrated.currentStage : item.focusedStage,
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

    let versions: Partial<WorkspaceVersions> = {};
    let polling = false;
    let reschedule = false;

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
          .catch(() => { if (!cancelled) versions.telemetry = undefined; });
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
          evName === "unit_status" ||
          evName === "confirm_required" ||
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

    // Files are often written by child processes without an SSE event. Only request
    // changed panels, even while paused, without replacing a user's current draft or tab.
    const sync = async () => {
      if (cancelled || (document.hidden && versions.workflow)) return;
      if (polling) { reschedule = true; return; }
      polling = true;
      try {
        const next = await fetchWorkspaceVersions(w.id);
        if (cancelled) return;
        if (versions.workflow !== next.workflow || incompleteRef.current.has(w.id)) {
          await refreshBackendWorkspace(w.id);
          versions = next;
          return;
        }
        const seq = refreshSeqRef.current.get(w.id);
        const afterSeq = logSeqRef.current.get(w.id) || 0;
        const changedLogs = async () => {
          const delta = await fetchWorkspaceLogs(w.id, 200000, afterSeq, true);
          // A truncated/replaced log or a telemetry-only workspace may need a fresh snapshot.
          if (afterSeq && delta.next_seq <= afterSeq) {
            return { data: await fetchWorkspaceLogs(w.id, 200000, 0, true), cursor: 0 };
          }
          return { data: delta, cursor: afterSeq };
        };
        const [docs, figures, logs] = await Promise.allSettled([
          next.documents !== versions.documents ? fetchWorkspaceDocuments(w.id) : null,
          next.figures !== versions.figures ? fetchWorkspaceFigures(w.id) : null,
          next.logs !== versions.logs ? changedLogs() : null,
        ]);
        if (cancelled || seq !== refreshSeqRef.current.get(w.id)) return;
        const d = docs.status === "fulfilled" ? docs.value : null;
        const f = figures.status === "fulfilled" ? figures.value : null;
        const update = logs.status === "fulfilled" ? logs.value : null;
        const l = update?.data;
        if (next.telemetry !== versions.telemetry) scheduleTelemetryRefresh();
        if (d || f || l) setWorks(prev => prev.map(item => {
          if (item.id !== w.id) return item;
          const assets = (d || f) && workspaceMetaToWorkItem({
            project_id: item.id, name: item.name, contest: item.contestId, status: item.status,
            current_unit: item.currentStage, u1_confirm_mode: item.confirmMode,
          }, null, [], f || [], null, { project_id: item.id, running: item.status === "running",
            units: item.unitStates }, null, null, d);
          const reset = update && !update.cursor && afterSeq && update.data.next_seq < afterSeq;
          const stageLogs = mergeStageLogs(reset ? {} as WorkItem["stageLogs"] : item.stageLogs, l?.by_unit, update?.cursor);
          return { ...item, stageLogs, ...(assets && d ? { files: assets.files, stageDocs: assets.stageDocs } : {}),
            ...(assets && f ? { figures: assets.figures } : {}),
            messages: l ? item.messages.map(m => m.type === "steps" && (m.live || m.stage === item.currentStage)
              ? { ...m, logs: stageLogs[m.stage as StageId]?.slice(-40) || m.logs } : m) : item.messages };
        }));
        if (d) versions.documents = next.documents;
        if (f) versions.figures = next.figures;
        if (l) {
          logSeqRef.current.set(w.id, l.next_seq);
          versions.logs = next.logs;
        }
        versions.telemetry = next.telemetry;
      } catch {
        if (!cancelled) await refreshBackendWorkspace(w.id).catch(() => {});
      } finally {
        polling = false;
        if (reschedule && !cancelled) { reschedule = false; void sync(); }
      }
    };
    void sync();
    const pollId = window.setInterval(sync, 2000);
    document.addEventListener("visibilitychange", sync);
    window.addEventListener("focus", sync);

    return () => {
      cancelled = true;
      window.clearInterval(pollId);
      document.removeEventListener("visibilitychange", sync);
      window.removeEventListener("focus", sync);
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
