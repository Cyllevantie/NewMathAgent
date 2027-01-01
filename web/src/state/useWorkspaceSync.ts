/* Backend workspace bootstrap, monotonic snapshot hydration, and live SSE event synchronization. */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  applyCountdownToMessages,
  backendFiguresToItems,
  formatDirectPatchExecution,
  formatExecutionOutcome,
  mergeHydratedChatMessages,
  stageLabel,
  telemetryToWorkMetrics,
  workspaceMetaToWorkItem,
} from "../api/adapters";
import {
  fetchCacheTelemetry,
  fetchDiscussionHistory,
  fetchWorkspaceArtifacts,
  fetchWorkspaceDetail,
  fetchWorkspaceDocuments,
  fetchWorkspaceFigures,
  fetchWorkspaceLogs,
  fetchWorkspaceReviewTree,
  fetchWorkspaceRevisions,
  fetchWorkspaces,
  fetchWorkspaceStatus,
  fetchWorkspaceVersions,
  type LiveThinkingResponse,
  type WorkspaceVersions,
  subscribeWorkspaceEvents,
} from "../api/client";
import { STAGES } from "../data/constants";
import { fmtLocalClock, nowHms } from "../lib/format";
import { publishLiveThinking, setLiveThinkingTransport } from "../lib/liveThinkingBus";
import { isStageTodoLog } from "../lib/toolArgs";
import type { ConfirmCountdownState, StageId, StageLogEntry, WorkItem } from "../types/studio";
import { repopConfirmOnWork } from "./workActions";

// Keep a bounded recent window in the browser: older lines stay on the server (full=1 fetch on demand).
const STAGE_LOG_CLIENT_LIMIT = 4000;
// Inactive workspaces keep at most this many recent lines per stage until they are opened again.
const STAGE_LOG_BG_LIMIT = 600;
// Completed/idle workspaces only need a slow fallback poll; SSE and user actions drive live updates.
// Observed 23,670 /versions scans and ~9% sustained CPU over 6.7 idle hours with 2s polling.
const IDLE_POLL_INTERVAL_MS = 15000;
function stageLogWindow(rows: StageLogEntry[]): StageLogEntry[] {
  if (rows.length <= STAGE_LOG_CLIENT_LIMIT) return rows;
  return rows.slice(-STAGE_LOG_CLIENT_LIMIT);
}

/* Shrink log arrays of workspaces that are not on screen so idle tabs don't hold tens of thousands
   of row objects plus their memoized render trees in memory. Opened workspaces are re-hydrated
   from the server, so trimming only drops the in-memory tail. */
export function trimInactiveStageLogs(works: WorkItem[], activeId: string): WorkItem[] {
  let changed = false;
  const next = works.map((w) => {
    if (w.id === activeId) return w;
    const units = Object.keys(w.stageLogs) as StageId[];
    let unitChanged = false;
    const trimmed: WorkItem["stageLogs"] = { ...w.stageLogs };
    for (const unit of units) {
      const rows = w.stageLogs[unit];
      if (rows && rows.length > STAGE_LOG_BG_LIMIT) {
        trimmed[unit] = rows.slice(-STAGE_LOG_BG_LIMIT);
        unitChanged = true;
      }
    }
    if (!unitChanged) return w;
    changed = true;
    return { ...w, stageLogs: trimmed };
  });
  return changed ? next : works;
}

const seqIndexByArray = new WeakMap<StageLogEntry[], Set<number>>();
function stageArrayHasSeq(rows: StageLogEntry[] | undefined, seq: number): boolean {
  if (!rows || rows.length === 0) return false;
  let index = seqIndexByArray.get(rows);
  if (!index) {
    index = new Set<number>();
    for (const row of rows) {
      if (typeof row.seq === "number") index.add(row.seq);
    }
    seqIndexByArray.set(rows, index);
  }
  return index.has(seq);
}

function normalizeIncomingRow(l: StageLogEntry): StageLogEntry {
  const ts = fmtLocalClock(l.ts);
  return ts === l.ts ? l : { ...l, ts };
}

export function mergeStageTodoLogs(
  current: WorkItem["stageTodoLogs"],
  incoming: WorkItem["stageTodoLogs"],
): WorkItem["stageTodoLogs"] {
  if (!incoming) return current;
  let merged: NonNullable<WorkItem["stageTodoLogs"]> | undefined;
  for (const { id } of STAGES) {
    const row = incoming[id];
    if (row?.seq === undefined || row.seq <= (current?.[id]?.seq ?? 0)) continue;
    (merged ??= { ...current })[id] = normalizeIncomingRow(row);
  }
  return merged ?? current;
}

export function mergeStageLogs(
  current: WorkItem["stageLogs"],
  byUnit: Record<string, StageLogEntry[]> | undefined,
  afterSeq = 0,
): WorkItem["stageLogs"] {
  if (!byUnit) return current;
  let merged: WorkItem["stageLogs"] | null = null;
  const ensureMerged = () => {
    if (!merged) merged = { ...current };
    return merged;
  };
  for (const unit of STAGES) {
    const rawIncoming = byUnit[unit.id] || [];
    if (rawIncoming.length === 0) continue;
    const existing = current[unit.id] || [];
    const existingBySeq = new Map<number, StageLogEntry>();
    for (const row of existing) {
      if (typeof row.seq === "number") existingBySeq.set(row.seq, row);
    }
    if (rawIncoming.every((l) => typeof l.seq === "number")) {
      // Merge by sequence into a map while preserving existing object references for unchanged rows.
      const firstInSeq = rawIncoming[0].seq as number;
      const lastInSeq = rawIncoming[rawIncoming.length - 1].seq as number;
      const bySeq = new Map<number, StageLogEntry>();
      for (const row of existing) {
        if (typeof row.seq !== "number") continue;
        // Preserve already-fetched older history:
        // - incremental delta (afterSeq > 0): keep rows <= afterSeq
        // - tail refresh (afterSeq === 0, non-reset): keep rows < firstInSeq so full history isn't truncated back to 120
        if ((afterSeq > 0 && row.seq <= afterSeq) || (afterSeq === 0 && row.seq < firstInSeq)) {
          bySeq.set(row.seq, row);
        }
      }
      for (const raw of rawIncoming) {
        const seq = raw.seq as number;
        const prev = bySeq.get(seq) || existingBySeq.get(seq);
        // Keep existing row object reference whenever content matches -> React.memo stays effective.
        if (prev && prev.text === raw.text && prev.tag === raw.tag && prev.level === raw.level) {
          bySeq.set(seq, prev);
        } else {
          bySeq.set(seq, normalizeIncomingRow(raw));
        }
      }
      for (const row of existing) {
        if (typeof row.seq === "number" && row.seq > lastInSeq) bySeq.set(row.seq, row);
      }
      const ordered = Array.from(bySeq.values()).sort((a, b) => (a.seq || 0) - (b.seq || 0));
      const windowed = stageLogWindow(ordered);
      if (!arraysShallowEqual(windowed, existing)) ensureMerged()[unit.id] = windowed;
      continue;
    }

    const seenSeq = new Set<number>();
    const seenText = new Set<string>();
    const combined: StageLogEntry[] = [];
    for (const item of existing) {
      if (typeof item.seq === "number") {
        if (seenSeq.has(item.seq)) continue;
        seenSeq.add(item.seq);
        seenText.add(`${item.ts}|${item.text}`);
      }
      combined.push(item);
    }
    for (const raw of rawIncoming) {
      const item = normalizeIncomingRow(raw);
      if (typeof item.seq === "number") {
        if (seenSeq.has(item.seq)) continue;
        seenSeq.add(item.seq);
      } else {
        const key = `${item.ts}|${item.text}`;
        if (seenText.has(key)) continue;
        seenText.add(key);
      }
      combined.push(item);
    }
    const tsMs = (v: unknown) => { const t = Date.parse(String(v || "")); return Number.isFinite(t) ? t : 0; };
    const seqRows = combined.filter((l) => typeof l.seq === "number").sort((a, b) => (a.seq || 0) - (b.seq || 0));
    const noSeqRows = combined.filter((l) => typeof l.seq !== "number").sort((a, b) => tsMs(a.ts) - tsMs(b.ts));
    const lastSeqTime = seqRows.length ? tsMs(seqRows[seqRows.length - 1].ts) : 0;
    const ordered = [
      ...noSeqRows.filter((l) => !lastSeqTime || tsMs(l.ts) <= lastSeqTime),
      ...seqRows,
      ...noSeqRows.filter((l) => Boolean(lastSeqTime) && tsMs(l.ts) > lastSeqTime),
    ];
    const windowed = stageLogWindow(ordered);
    if (!arraysShallowEqual(windowed, existing)) ensureMerged()[unit.id] = windowed;
  }
  return merged || current;
}

function arraysShallowEqual(a: StageLogEntry[], b: StageLogEntry[]): boolean {
  if (a === b) return true;
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i += 1) if (a[i] !== b[i]) return false;
  return true;
}

interface UseWorkspaceSyncArgs {
  activeWorkId: string;
  activeBackendWorkId: string;
  activeWorkRef: React.MutableRefObject<WorkItem>;
  worksRef: React.MutableRefObject<WorkItem[]>;
  setWorks: React.Dispatch<React.SetStateAction<WorkItem[]>>;
  setActiveWorkId: React.Dispatch<React.SetStateAction<string>>;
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
    return applyWorkspaceSseEvent(item, "unit_status", { ...data, status: "running", repair_rounds: 0 });
  }

  if ((evName === "stage_review" || evName === "u2_review") && typeof data.unit === "string") {
    const unit = data.unit.toUpperCase() as StageId;
    if (!STAGES.some((s) => s.id === unit)) return item;
    const roundIndex = typeof data.repair_rounds === "number" ? data.repair_rounds : 0;
    if (roundIndex <= 0) return item;
    const issueCount = typeof data.issue_count === "number" ? data.issue_count : 0;
    const issueCodes = Array.isArray(data.issue_codes) ? data.issue_codes.map((c) => String(c)) : [];
    const prevUnit = item.unitStates?.[unit];
    const nextUnitStates = {
      ...item.unitStates,
      [unit]: {
        status: prevUnit?.status || "running",
        notes: prevUnit?.notes,
        repairRounds: roundIndex,
        repairIssueCount: issueCount || issueCodes.length,
      },
    };
    const alreadyHasCard = item.messages.some(
      (m) => m.type === "repair" && m.stage === unit && m.roundIndex === roundIndex,
    );
    // A newer repair round supersedes earlier active cards for the same stage.
    const supersededMessages = item.messages.map((m) =>
      m.type === "repair" && m.stage === unit && m.roundIndex < roundIndex && (!m.status || m.status === "active")
        ? { ...m, status: "superseded" as const }
        : m,
    );
    const nextMessages = alreadyHasCard
      ? supersededMessages
      : [
          ...supersededMessages,
          {
            type: "repair" as const,
            stage: unit,
            roundIndex,
            sourceUnit: typeof data.source_unit === "string" ? data.source_unit : undefined,
            issueCount: issueCount || issueCodes.length,
            issueCodes,
            summary: typeof data.summary === "string" ? data.summary : undefined,
            timestamp: typeof data.timestamp === "string" ? fmtLocalClock(data.timestamp) : nowHms(),
            status: "active" as const,
          },
        ];
    return {
      ...item,
      unitStates: nextUnitStates,
      messages: nextMessages.map((m) =>
        m.type === "steps" && m.live && m.stage === unit
          ? { ...m, title: `正在返修${stageLabel(unit)} · 第 ${roundIndex} 轮` }
          : m,
      ),
    };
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
    const prevRepair = item.unitStates?.[unit]?.repairRounds || 0;
    const nextRepair =
      typeof data.repair_rounds === "number"
        ? data.repair_rounds
        : uStatus === "passed"
          ? 0
          : prevRepair;
    item = { ...item, unitStates: { ...item.unitStates, [unit]: { status: uStatus, notes: noteText, repairRounds: nextRepair } },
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
        messages: item.messages.map((m) => {
          if (m.type === "steps" && m.stage === unit && (m.live || /^(当前阶段|正在运行)/.test(m.title))) {
            return { ...m, live: false, open: false, title: "已完成" + stageLabel(unit) };
          }
          if (m.type === "repair" && m.stage === unit && (!m.status || m.status === "active")) {
            return { ...m, status: "passed" as const };
          }
          return m;
        }),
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
      const logEntry = noteText ? { ts: nowHms(), text: noteText, tag: "unit_status" } : null;
      const repairState = uStatus === "failed" ? "failed" as const : uStatus === "cancelled" ? "cancelled" as const : "active" as const;
      const isModelFailure = Boolean(noteText) && /(配额|allowance|频率限制|HTTP 4\d\d|HTTP 5\d\d|empty completion|timed? ?out|超时|HarmonyOS|I cannot answer|inference request is invalid)/i.test(noteText);
      // Backend already writes a sequenced run.log entry for failures; do not push unsequenced rows into stageLogs.
      // Instead surface a persistent visible error card in the chat panel so model failures never look silent.
      const lastMsg = item.messages[item.messages.length - 1];
      const alreadySurfaced = lastMsg && lastMsg.type === "agent" && lastMsg.isError && noteText && lastMsg.text.includes(noteText.slice(0, 80));
      const errorMsg = (uStatus === "failed" || uStatus === "unavailable") && noteText && !alreadySurfaced
        ? [{
            type: "agent" as const,
            isError: true,
            text: `**${stageLabel(unit)}${uStatus === "unavailable" ? "未完成" : "执行失败"}**\n\n${noteText}\n\n${
              isModelFailure
                ? "这属于模型/提供方异常（配额、限流、拒答、超时或窗口超限）。反复点击“继续推进”使用同一模型大概率仍会失败，建议先切换模型再继续。"
                : "请先查看失败原因：若为代码或配置问题可直接点“继续推进”重试，或前往阶段详情调整模型后重跑。"
            }`,
            actionButtons: [
              { label: isModelFailure ? "切换模型配置" : "调整模型与复杂度", kind: "open-settings" as const },
              { label: "用当前配置继续推进", kind: "resume" as const },
            ],
          }]
        : [];
      return {
        ...item,
        currentStage: unit,
        status: uStatus === "failed" ? "failed" : "paused",
        activeRunId: null,
        stagesDone: item.stagesDone.filter(id => id !== unit),
        messages: [
          ...item.messages.map((m) => {
            if (m.type === "steps" && m.live) {
              return {
                ...m, live: false,
                title: stageLabel(unit) + (uStatus === "unavailable" ? "检查未完成，可继续推进" :
                  uStatus === "cancelled" ? "已停止" : "执行失败"),
                logs: logEntry ? [...m.logs, logEntry].slice(-40) : m.logs,
              };
            }
            if (m.type === "repair" && m.stage === unit && (!m.status || m.status === "active") && repairState !== "active") {
              return { ...m, status: repairState };
            }
            return m;
          }),
          ...errorMsg,
        ],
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

  if (evName === "direct_patch_status" || evName === "figure_patched") {
    const badge = formatDirectPatchExecution(data);
    if (!badge) return item;
    const jobId = badge.jobId;
    let matched = false;
    const nextMessages = item.messages.map((m) => {
      if (m.type !== "agent") return m;
      if (jobId && m.directPatchJobId === jobId) {
        matched = true;
        return {
          ...m,
          directPatchStatus: badge.text,
          directPatchTone: badge.tone,
          directPatchOpId: badge.opId,
        };
      }
      return m;
    });
    if (!matched) {
      for (let i = nextMessages.length - 1; i >= 0; i -= 1) {
        const m = nextMessages[i];
        if (m.type === "agent" && m.action === "direct_local_patch") {
          nextMessages[i] = {
            ...m,
            directPatchStatus: badge.text,
            directPatchTone: badge.tone,
            directPatchJobId: jobId || m.directPatchJobId,
            directPatchOpId: badge.opId,
          };
          break;
        }
      }
    }
    return { ...item, messages: nextMessages };
  }

  if (evName === "log" && typeof data.message === "string") {
    const rawUnit = typeof data.unit === "string" ? data.unit.toUpperCase() : "";
    const targetUnit: StageId = STAGES.some((s) => s.id === rawUnit)
      ? (rawUnit as StageId)
      : item.currentStage;
    const tsRaw = typeof data.timestamp === "string" ? data.timestamp : "";
    const ts = tsRaw ? fmtLocalClock(tsRaw) : nowHms();
    const seq = typeof data.seq === "number" ? data.seq : undefined;
    if (seq && stageArrayHasSeq(item.stageLogs[targetUnit], seq)) return item;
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
      stageTodoLogs: rawUnit === targetUnit && isStageTodoLog(entry)
        ? mergeStageTodoLogs(item.stageTodoLogs, { [targetUnit]: entry })
        : item.stageTodoLogs,
      messages: item.messages.map((m) =>
        m.type === "steps" && m.live && m.stage === targetUnit
          ? { ...m, logs: [...m.logs, entry].slice(-40) }
          : m,
      ),
    };
  }

  if (evName === "patch_undo_failed") {
    const errText =
      (typeof data.error === "string" && data.error) ||
      (typeof data.message === "string" && data.message) ||
      "撤销修订失败";
    const patchId = typeof data.patch_id === "string" ? data.patch_id : "";
    const msgText = patchId ? `**撤销修订失败（${patchId}）**\n\n${errText}` : `**撤销修订失败**\n\n${errText}`;
    const lastMsg = item.messages[item.messages.length - 1];
    if (lastMsg && lastMsg.type === "agent" && lastMsg.isError && lastMsg.text === msgText) {
      return item;
    }
    return {
      ...item,
      messages: [
        ...item.messages,
        {
          type: "agent" as const,
          isError: true,
          text: msgText,
        },
      ],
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
  activeBackendWorkId,
  activeWorkRef,
  worksRef,
  setWorks,
  setActiveWorkId,
  onOperationEventRef,
}: UseWorkspaceSyncArgs) {
  const refreshSeqRef = useRef<Map<string, number>>(new Map());
  const reviewRequests = useRef(new Map<string, Promise<void>>());
  const incompleteRef = useRef(new Set<string>());
  const logSeqRef = useRef(new Map<string, number>());
  const telemetryRefreshTimerRef = useRef<number | null>(null);
  const backendOnlineRef = useRef<boolean>(false);
  const [workspaceListStatus, setWorkspaceListStatus] = useState<"loading" | "ready" | "error">("loading");
  const [lastWorkspaceSync, setLastWorkspaceSync] = useState(0);
  const [detailStatusByWork, setDetailStatusByWork] = useState<Partial<Record<string, "ready" | "error">>>({});
  const retryListRef = useRef<() => void>(() => {});
  const retryWorkspaceList = useCallback(() => retryListRef.current(), []);


  /* Load workspaces on mount. Heavy figure template bundles are deferred to when the figure gallery
     is opened (built-in atlas templates already cover the workbench until then). */
  useEffect(() => {
    let cancelled = false;

    let loading = false;
    const updateList = async () => {
      if (cancelled || loading || (document.hidden && backendOnlineRef.current)) return;
      loading = true;
      const initialIds = new Set(worksRef.current.map(item => item.id));
      try {
        const metas = await fetchWorkspaces();
        if (cancelled) return;
        backendOnlineRef.current = true;
        setWorkspaceListStatus("ready");
        setLastWorkspaceSync(Date.now());
        const current = worksRef.current;
        // Discard an old list if the user added/deleted a project while it was in flight.
        if (initialIds.size !== current.length || current.some(item => !initialIds.has(item.id))) return;
        const liveIds = new Set(metas.map((m) => m.project_id));
        for (const key of Array.from(refreshSeqRef.current.keys())) {
          if (!liveIds.has(key)) {
            refreshSeqRef.current.delete(key);
            logSeqRef.current.delete(key);
            incompleteRef.current.delete(key);
          }
        }
        if (!metas.length) {
          if (current.some((work) => !work.isDemo)) {
            setWorks([]);
            setActiveWorkId("");
          }
          return;
        }
        const mapped = metas.map((meta) => workspaceMetaToWorkItem(meta));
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
        setActiveWorkId(prevId => byId.has(prevId) ? prevId : mapped[0].id);
      } catch {
        if (!cancelled) setWorkspaceListStatus("error");
      } finally {
        loading = false;
      }
    };
    retryListRef.current = () => {
      if (loading) return;
      setWorkspaceListStatus("loading");
      void updateList();
    };
    void updateList();
    const timer = window.setInterval(updateList, 8000);
    document.addEventListener("visibilitychange", updateList);
    window.addEventListener("focus", updateList);
    return () => {
      cancelled = true;
      retryListRef.current = () => {};
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", updateList);
      window.removeEventListener("focus", updateList);
    };
  }, [setActiveWorkId, setWorks, worksRef, activeWorkRef]);

  const refreshWorkspaceReview = useCallback((projectId: string) => {
    const pending = reviewRequests.current.get(projectId);
    if (pending) return pending;

    if (worksRef.current.some((work) => work.id === projectId && work.reviewTreeFailed)) {
      setWorks((prev) => prev.map((work) =>
        work.id === projectId ? { ...work, reviewTreeFailed: false } : work,
      ));
    }

    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 20_000);
    const request = fetchWorkspaceReviewTree(projectId, controller.signal)
      .then((tree) => {
        setWorks((prev) => prev.map((work) =>
          work.id === projectId ? { ...work, reviewTree: tree, reviewTreeFailed: false } : work,
        ));
      }, () => {
        setWorks((prev) => prev.map((work) =>
          work.id === projectId ? { ...work, reviewTreeFailed: true } : work,
        ));
      })
      .finally(() => {
        window.clearTimeout(timeout);
        reviewRequests.current.delete(projectId);
      });
    reviewRequests.current.set(projectId, request);
    return request;
  }, [setWorks, worksRef]);

  const refreshBackendWorkspace = useCallback(
    async (projectId: string) => {
      const nextSeq = (refreshSeqRef.current.get(projectId) || 0) + 1;
      refreshSeqRef.current.set(projectId, nextSeq);

      // The log panel can request earlier entries. Keep the initial response small.
      const logPromise = fetchWorkspaceLogs(projectId, 120, 0, false).then(
        (value) => ({ value }),
        () => null,
      );
      const figPromise = fetchWorkspaceFigures(projectId);
      void refreshWorkspaceReview(projectId);

      // Ultra-fast early figure hydration (~25ms) so Figure Workbench / aside shows real figures immediately.
      void figPromise
        .then((figs) => {
          if (refreshSeqRef.current.get(projectId) !== nextSeq) return;
          const mappedFigs = backendFiguresToItems(figs);
          setWorks((prev) =>
            prev.map((item) => (item.id === projectId ? { ...item, figures: mappedFigs } : item)),
          );
        })
        .catch(() => {});

      const [detRes, figRes, telRes, statusRes, histRes, docRes, revRes] = await Promise.allSettled([
        fetchWorkspaceDetail(projectId),
        figPromise,
        fetchCacheTelemetry(projectId),
        fetchWorkspaceStatus(projectId),
        fetchDiscussionHistory(projectId, 200),
        fetchWorkspaceDocuments(projectId),
        fetchWorkspaceRevisions(projectId),
      ]);
      const fallbackArtifacts =
        docRes.status === "rejected"
          ? await fetchWorkspaceArtifacts(projectId).catch(() => [])
          : [];
      if (refreshSeqRef.current.get(projectId) !== nextSeq) return;
      if ([detRes, figRes, telRes, statusRes, histRes, docRes, revRes].some(r => r.status === "rejected")) {
        incompleteRef.current.add(projectId);
      } else {
        incompleteRef.current.delete(projectId);
      }
      const detail = detRes.status === "fulfilled" ? detRes.value : null;
      if (!detail) {
        setDetailStatusByWork((prev) => ({ ...prev, [projectId]: "error" }));
        return;
      }
      setDetailStatusByWork((prev) => ({
        ...prev,
        [projectId]: [figRes, histRes, docRes, revRes].some((result) => result.status === "rejected") ? "error" : "ready",
      }));
      const hydrated = workspaceMetaToWorkItem(
        detail.workspace,
        detail,
        fallbackArtifacts,
        figRes.status === "fulfilled" ? figRes.value : [],
        telRes.status === "fulfilled" ? telRes.value : null,
        statusRes.status === "fulfilled" ? statusRes.value : null,
        histRes.status === "fulfilled" ? histRes.value : null,
        null,
        docRes.status === "fulfilled" ? docRes.value : null,
        revRes.status === "fulfilled" ? revRes.value : null,
      );
      setWorks((prev) =>
        prev.map((item) => {
          if (item.id !== projectId) return item;
          const mergedMessages = mergeHydratedChatMessages(item.messages, hydrated.messages);
          return {
            ...hydrated,
            stageLogs: item.stageLogs,
            truncatedStageLogs: item.truncatedStageLogs,
            stageTodoLogs: item.stageTodoLogs,
            reviewTree: item.reviewTree,
            reviewTreeFailed: item.reviewTreeFailed,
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

      // Stage 2: merge full stage logs asynchronously when ready without blocking interactive UI.
      void logPromise
        .then((result) => {
          if (refreshSeqRef.current.get(projectId) !== nextSeq) return;
          if (!result) {
            incompleteRef.current.add(projectId);
            return;
          }
          const logData = result.value;
          logSeqRef.current.set(projectId, logData.next_seq);
          setWorks((prev) =>
            prev.map((item) => {
              if (item.id !== projectId) return item;
              const mergedLogs = mergeStageLogs(item.stageLogs, logData.by_unit);
              return {
                ...item,
                stageLogs: mergedLogs,
                truncatedStageLogs: logData.truncated_by_unit,
                stageTodoLogs: mergeStageTodoLogs(item.stageTodoLogs, logData.latest_todo_by_unit),
                messages: item.messages.map((m) =>
                  m.type === "steps" && (m.live || m.stage === item.currentStage)
                    ? { ...m, logs: mergedLogs[m.stage as StageId]?.slice(-40) || m.logs }
                    : m,
                ),
              };
            }),
          );
        })
        .catch(() => {
          incompleteRef.current.add(projectId);
        });
    },
    [refreshWorkspaceReview, setWorks],
  );

  /* Trim log tails of workspaces that are not on screen so switching threads does not keep every
     previously-viewed log dump pinned in memory. */
  useEffect(() => {
    if (!activeWorkId) return;
    setWorks((prev) => trimInactiveStageLogs(prev, activeWorkId));
  }, [activeWorkId, setWorks]);

  /* Always hydrate active backend workspace on switch/reconnect and subscribe to SSE stream. */
  useEffect(() => {
    if (!activeBackendWorkId) return;
    const w = activeWorkRef.current;
    if (!w || w.isDemo || w.id !== activeBackendWorkId) return;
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

    // Coalesce bursty SSE events (especially rapid `log` bursts) into a short batch
    // so React never re-renders the entire workspace per individual log line.
    let lastReviewTreeFetchAt = 0;
    let sseQueue: Array<{ evName: string; data: Record<string, unknown> }> = [];
    let sseFlushTimer: number | null = null;
    const flushSseQueue = () => {
      if (sseFlushTimer !== null) {
        window.clearTimeout(sseFlushTimer);
        sseFlushTimer = null;
      }
      if (cancelled || sseQueue.length === 0) {
        sseQueue = [];
        return;
      }
      const batch = sseQueue;
      sseQueue = [];
      setWorks((prev) =>
        prev.map((item) => {
          if (item.id !== w.id) return item;
          let acc = item;
          for (const ev of batch) {
            acc = applyWorkspaceSseEvent(acc, ev.evName, ev.data);
          }
          return acc;
        }),
      );
    };

    const unsub = subscribeWorkspaceEvents(
      w.id,
      (evName, data) => {
        if (cancelled) return;

        if (
          evName === "operation_started" ||
          evName === "operation_progress" ||
          evName === "operation_cancel_requested" ||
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

        if (evName === "live_thinking") {
          const channel = typeof data.channel === "string" ? data.channel : "";
          const snapshot = data.snapshot;
          if (channel && snapshot && typeof snapshot === "object") {
            publishLiveThinking(w.id, channel, snapshot as unknown as LiveThinkingResponse);
          }
          return;
        }

        if (
          // Supersede snapshots that started before a stage transition.
          evName === "unit_status" ||
          evName === "confirm_required" ||
          evName === "workflow_done" ||
          evName === "focus_patch_result" ||
          evName === "figure_patched" ||
          evName === "figure_regenerated" ||
          (evName === "direct_patch_status" &&
            typeof data.status === "string" &&
            ["completed", "failed", "cancelled"].includes(data.status)) ||
          evName === "patch_undone" ||
          evName === "patch_undo_failed" ||
          evName === "figure_adopted" ||
          evName === "deliverables_packaged"
        ) {
          // Fetch versions BEFORE refreshing so a write landing mid-refresh never gets masked by advancing the watermark.
          void fetchWorkspaceVersions(w.id)
            .then((v) => {
              if (!cancelled) versions = v;
            })
            .catch(() => {})
            .finally(() => {
              if (!cancelled) void refreshBackendWorkspace(w.id).catch(() => {});
            });
        }

        if (
          evName === "judge_started" ||
          evName === "judge_verdict" ||
          evName === "u2_review" ||
          evName === "stage_review"
        ) {
          const nowMs = Date.now();
          if (nowMs - lastReviewTreeFetchAt > 2000) {
            lastReviewTreeFetchAt = nowMs;
            void refreshWorkspaceReview(w.id);
          }
        }

        sseQueue.push({ evName, data });
        if (evName === "log") {
          if (sseFlushTimer === null) {
            sseFlushTimer = window.setTimeout(flushSseQueue, 50);
          }
        } else {
          flushSseQueue();
        }
      },
      {
        onOpen: () => {
          if (!cancelled) setLiveThinkingTransport(w.id, true);
        },
        onDisconnected: () => {
          if (!cancelled) setLiveThinkingTransport(w.id, false);
        },
        onReconnect: () => {
          if (!cancelled) refreshBackendWorkspace(w.id).catch(() => {});
        },
      },
    );

    // Files are often written by child processes without an SSE event. Only request
    // changed panels, even while paused, without replacing a user's current draft or tab.
    let lastIdleSyncAt = 0;
    let lastSeenOpId: string | null | undefined = undefined;
    let lastOpChangedAt = Date.now();
    const sync = async (force = false) => {
      if (cancelled || (document.hidden && versions.workflow)) return;
      const active = activeWorkRef.current;
      if ((active?.activeOpId || null) !== (lastSeenOpId || null)) {
        lastSeenOpId = active?.activeOpId || null;
        lastOpChangedAt = Date.now();
      }
      const staleOpOnly = Boolean(active?.activeOpId) && active?.status !== "running" && Date.now() - lastOpChangedAt > 10 * 60_000;
      const busy = active?.status === "running" || (Boolean(active?.activeOpId) && !staleOpOnly);
      if (!force && !busy && versions.workflow && Date.now() - lastIdleSyncAt < IDLE_POLL_INTERVAL_MS) return;
      if (polling) { reschedule = true; return; }
      polling = true;
      if (!busy) lastIdleSyncAt = Date.now();
      try {
        if (!versions.workflow) {
          // Capture versions watermark BEFORE refreshing so concurrent mutations during refresh are still detected on the next poll.
          const preVer = await fetchWorkspaceVersions(w.id).catch(() => null);
          if (cancelled) return;
          await refreshBackendWorkspace(w.id);
          if (cancelled) return;
          if (preVer) versions = preVer;
          return;
        }
        const next = await fetchWorkspaceVersions(w.id);
        if (cancelled) return;
        if (versions.workflow !== next.workflow || incompleteRef.current.has(w.id)) {
          await refreshBackendWorkspace(w.id);
          if (!cancelled) versions = next;
          return;
        }
        const seq = refreshSeqRef.current.get(w.id);
        const afterSeq = logSeqRef.current.get(w.id) || 0;
        const changedLogs = async () => {
          const delta = await fetchWorkspaceLogs(w.id, 400, afterSeq, false);
          // A truncated/replaced log or a telemetry-only workspace may need a fresh tail snapshot.
          if (afterSeq && delta.next_seq <= afterSeq) {
            return { data: await fetchWorkspaceLogs(w.id, 400, 0, false), cursor: 0 };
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
        if (l && next.logs !== versions.logs && Date.now() - lastReviewTreeFetchAt > 4000) {
          lastReviewTreeFetchAt = Date.now();
          void refreshWorkspaceReview(w.id);
        }
        if (d || f || l) setWorks(prev => prev.map(item => {
          if (item.id !== w.id) return item;
          const assets = (d || f) && workspaceMetaToWorkItem({
            project_id: item.id, name: item.name, contest: item.contestId, status: item.status,
            current_unit: item.currentStage, u1_confirm_mode: item.confirmMode,
          }, null, [], f || [], null, { project_id: item.id, running: item.status === "running",
            units: item.unitStates }, null, null, d);
          const reset = update && !update.cursor && afterSeq && update.data.next_seq < afterSeq;
          const stageLogs = mergeStageLogs(reset ? {} as WorkItem["stageLogs"] : item.stageLogs, l?.by_unit, update?.cursor);
          const stageTodoLogs = mergeStageTodoLogs(reset ? undefined : item.stageTodoLogs, l?.latest_todo_by_unit);
          const truncatedStageLogs = l?.truncated_by_unit && (update?.cursor
            ? { ...item.truncatedStageLogs, ...Object.fromEntries(Object.entries(l.truncated_by_unit).filter(([, truncated]) => truncated)) }
            : l.truncated_by_unit);
          return { ...item, stageLogs, stageTodoLogs, truncatedStageLogs: truncatedStageLogs ?? item.truncatedStageLogs,
            ...(assets && d ? { files: assets.files, stageDocs: assets.stageDocs } : {}),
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
        if (reschedule && !cancelled) { reschedule = false; void sync(true); }
      }
    };
    const syncNow = () => { void sync(true); };
    void sync(true);
    const pollId = window.setInterval(() => void sync(), 2000);
    document.addEventListener("visibilitychange", syncNow);
    window.addEventListener("focus", syncNow);

    return () => {
      cancelled = true;
      window.clearInterval(pollId);
      document.removeEventListener("visibilitychange", syncNow);
      window.removeEventListener("focus", syncNow);
      if (sseFlushTimer !== null) {
        window.clearTimeout(sseFlushTimer);
        sseFlushTimer = null;
      }
      sseQueue = [];
      if (telemetryRefreshTimerRef.current !== null) {
        window.clearTimeout(telemetryRefreshTimerRef.current);
        telemetryRefreshTimerRef.current = null;
      }
      setLiveThinkingTransport(w.id, false);
      unsub();
    };
  }, [activeBackendWorkId, activeWorkRef, onOperationEventRef, refreshBackendWorkspace, refreshWorkspaceReview, setWorks]);

  return useMemo(
    () => ({
      refreshBackendWorkspace,
      refreshWorkspaceReview,
      backendOnlineRef,
      workspaceListStatus,
      lastWorkspaceSync,
      retryWorkspaceList,
      detailStatusByWork,
    }),
    [refreshBackendWorkspace, refreshWorkspaceReview, workspaceListStatus, lastWorkspaceSync, retryWorkspaceList, detailStatusByWork],
  );
}
