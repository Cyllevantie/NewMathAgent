/* Discussion sub-agent controller handling front-desk chat, proposals, cancellation, epoch resets, and countdown sync. */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  applyCountdownToMessages,
  buildDiscussionPayload,
  formatDirectPatchExecution,
  formatExecutionOutcome,
  formatForkBaseLabel,
} from "../api/adapters";
import {
  cancelOperation,
  commitDiscussionProposal,
  fetchDiscussionHistory,
  fetchWorkspaceStatus,
  pauseConfirmCountdown,
  resetDiscussionEpoch,
  resumeConfirmCountdown,
  sendDiscussionChat,
} from "../api/client";
import { effortShort, fmtLocalClock, nowHms } from "../lib/format";
import type {
  ComposerQuote,
  ComposerRegion,
  ComposerSlot,
  EffortLevel,
  StageId,
  ThoughtEntry,
  WorkItem,
} from "../types/studio";
import { applyComposerSubmission, type ViewerPatch } from "./workActions";

type ComposerStatus = { tone: "" | "thinking" | "done"; text: string };
const EMPTY_COMPOSER_STATUS: ComposerStatus = { tone: "", text: "" };
const MAX_FINISHED_OP_IDS = 200;

/** Track recently finished async operation IDs in a bounded FIFO Set so an HTTP response arriving
 *  after an SSE operation_completed event never re-activates a stuck activeOpId. */
export function recordFinishedOpId(set: Set<string>, opId: string, maxSize = MAX_FINISHED_OP_IDS): void {
  if (!opId) return;
  if (set.has(opId)) set.delete(opId);
  set.add(opId);
  while (set.size > maxSize) {
    const oldest = set.values().next().value;
    if (oldest !== undefined) set.delete(oldest);
    else break;
  }
}

interface UseDiscussionActionsParams {
  activeWorkId: string;
  activeWorkRef: React.MutableRefObject<WorkItem>;
  setWorks: React.Dispatch<React.SetStateAction<WorkItem[]>>;
  composerQuotes: ComposerQuote[];
  setComposerQuotes: React.Dispatch<React.SetStateAction<ComposerQuote[]>>;
  composerRegions: ComposerRegion[];
  setComposerRegions: React.Dispatch<React.SetStateAction<ComposerRegion[]>>;
  composerSlots: ComposerSlot[];
  setComposerSlots: React.Dispatch<React.SetStateAction<ComposerSlot[]>>;
  getChatSubagentConfig: (w?: WorkItem | null) => {
    defaultModel: string;
    defaultEffort: EffortLevel;
    model: string;
    effort: EffortLevel;
  };
  clearSentPins: (pinIds: Set<string>) => void;
  applyViewerPatches: (patches: ViewerPatch[]) => void;
  refreshBackendWorkspace: (projectId: string) => Promise<void>;
  showToast: (msg: string) => void;
}

export function useDiscussionActions(params: UseDiscussionActionsParams) {
  const {
    activeWorkId,
    activeWorkRef,
    setWorks,
    composerQuotes,
    setComposerQuotes,
    composerRegions,
    setComposerRegions,
    composerSlots,
    setComposerSlots,
    getChatSubagentConfig,
    clearSentPins,
    applyViewerPatches,
    refreshBackendWorkspace,
    showToast,
  } = params;

  const [busyWorks, setBusyWorks] = useState<ReadonlySet<string>>(() => new Set());
  const busyWorksRef = useRef(new Set<string>());
  const pendingPostsRef = useRef(new Set<string>());
  const setComposerBusy = useCallback((next: boolean, workId: string) => {
    const busy = busyWorksRef.current;
    if (busy.has(workId) === next) return;
    if (next) busy.add(workId);
    else busy.delete(workId);
    setBusyWorks(new Set(busy));
  }, []);
  const [statusByWork, setStatusByWork] = useState<Record<string, ComposerStatus>>({});
  const setComposerStatus = useCallback((workId: string, status: ComposerStatus) => {
    setStatusByWork((prev) => ({ ...prev, [workId]: status }));
  }, []);
  const pendingSendTimers = useRef(new Map<string, number>());
  const statusCollapseTimers = useRef(new Map<string, number>());
  const discussionOps = useRef(new Map<string, string>());
  const finishedOpIdsRef = useRef(new Set<string>());
  const stoppingWorks = useRef(new Set<string>());
  const cancelledWorks = useRef(new Set<string>());
  const thoughtsByWork = useRef(new Map<string, ThoughtEntry[]>());

  useEffect(() => {
    const sendTimers = pendingSendTimers.current;
    const statusTimers = statusCollapseTimers.current;
    return () => {
      sendTimers.forEach((timer) => window.clearTimeout(timer));
      statusTimers.forEach((timer) => window.clearTimeout(timer));
    };
  }, []);

  const scheduleClearStatus = useCallback((workId: string, delayMs = 1500) => {
    window.clearTimeout(statusCollapseTimers.current.get(workId));
    statusCollapseTimers.current.set(workId, window.setTimeout(() => {
      statusCollapseTimers.current.delete(workId);
      setComposerStatus(workId, EMPTY_COMPOSER_STATUS);
    }, delayMs));
  }, [setComposerStatus]);

  const handleOperationEvent = useCallback(
    (workId: string, eventName: string, data: Record<string, unknown>) => {
      const opId = typeof data.op_id === "string" ? data.op_id : "";
      const kind = typeof data.kind === "string" ? data.kind : "";

      if (eventName === "operation_started" && opId) {
        if (finishedOpIdsRef.current.has(opId)) return;
        if (kind === "discussion_chat" || kind === "focus_patch" || kind === "figure_redo") {
          setWorks((prev) => prev.map((work) => work.id === workId ? { ...work, activeOpId: opId, activeOpKind: kind } : work));
        }
        if (kind === "discussion_chat") {
          discussionOps.current.set(workId, opId);
          setComposerBusy(true, workId);
        }
        return;
      }

      if (eventName === "operation_progress" && data.phase === "discussion_fork_ready") {
        const reused = Boolean(data.reused_epoch);
        const baseLabel = formatForkBaseLabel(
          typeof data.base_source === "string" ? data.base_source : undefined,
          typeof data.base_unit === "string" ? data.base_unit : undefined,
        );
        const model = typeof data.model_id === "string" ? data.model_id : "";
        const effort = typeof data.effort === "string" ? effortShort(data.effort) : "";
        const tag = model ? `（${model}${effort ? ` · ${effort}` : ""}）` : "";
        setComposerStatus(workId, {
          tone: "thinking",
          text: reused ? `复用讨论子代理${tag}正在推演…` : `${baseLabel}已 Fork 子代理${tag}，正在分析…`,
        });
        thoughtsByWork.current.get(workId)?.push({
          ts: nowHms(), text: reused ? "复用讨论子代理，开始推演" : `${baseLabel}已 Fork 子代理，开始分析`, kind: "status",
        });
        return;
      }

      if (eventName === "operation_completed" || eventName === "operation_cancelled" || eventName === "operation_failed") {
        if (opId) recordFinishedOpId(finishedOpIdsRef.current, opId);
        setWorks((prev) => prev.map((work) => (
          work.id === workId && opId && work.activeOpId === opId ? { ...work, activeOpId: null, activeOpKind: null } : work
        )));
        if (opId && discussionOps.current.get(workId) === opId) {
          discussionOps.current.delete(workId);
          if (!pendingPostsRef.current.has(workId)) {
            setComposerBusy(false, workId);
            const text = eventName === "operation_cancelled" ? "已停止生成"
              : eventName === "operation_failed" ? "处理失败" : "子代理回复完成";
            setComposerStatus(workId, { tone: "done", text });
            scheduleClearStatus(workId, 1300);
          }
        }
      }
    },
    [setWorks, setComposerBusy, setComposerStatus, scheduleClearStatus],
  );

  useEffect(() => {
    if (activeWorkRef.current?.isDemo || pendingPostsRef.current.has(activeWorkId)) return;
    let current = true;
    const known = discussionOps.current.get(activeWorkId);
    void fetchWorkspaceStatus(activeWorkId).then((status) => {
      if (!current || pendingPostsRef.current.has(activeWorkId) || discussionOps.current.get(activeWorkId) !== known) return;
      const operation = status.active_operations?.find((op) => op.kind === "discussion_chat" && !op.cancelled);
      if (operation?.op_id) {
        discussionOps.current.set(activeWorkId, operation.op_id);
        setComposerBusy(true, activeWorkId);
        setComposerStatus(activeWorkId, { tone: "thinking", text: "讨论子代理正在生成…" });
      } else if (known) {
        discussionOps.current.delete(activeWorkId);
        setComposerBusy(false, activeWorkId);
        setComposerStatus(activeWorkId, EMPTY_COMPOSER_STATUS);
      }
    }).catch(() => {});
    return () => { current = false; };
  }, [activeWorkId, activeWorkRef, setComposerBusy, setComposerStatus]);

  const stopComposerGeneration = useCallback(async () => {
    const work = activeWorkRef.current;
    if (!work || !busyWorksRef.current.has(work.id) || stoppingWorks.current.has(work.id)) return;
    const workId = work.id;
    const demoTimer = pendingSendTimers.current.get(workId);
    if (demoTimer !== undefined) {
      window.clearTimeout(demoTimer);
      pendingSendTimers.current.delete(workId);
      thoughtsByWork.current.delete(workId);
      setWorks((prev) => prev.map((entry) => entry.id === workId ? {
        ...entry,
        messages: entry.messages.map((msg) => msg.type === "user" && msg.sendStatus === "sending"
          ? { ...msg, sendStatus: "failed", sendError: "已停止生成" } : msg),
      } : entry));
      setComposerBusy(false, workId);
      setComposerStatus(workId, { tone: "done", text: "已停止生成" });
      scheduleClearStatus(workId);
      return;
    }
    stoppingWorks.current.add(workId);
    try {
      let opId = discussionOps.current.get(workId);
      if (!opId) {
        const status = await fetchWorkspaceStatus(workId);
        opId = status.active_operations?.find((op) => op.kind === "discussion_chat" && !op.cancelled)?.op_id;
      }
      if (!opId || !busyWorksRef.current.has(workId)) {
        if (activeWorkRef.current?.id === workId) showToast("当前讨论尚未登记或已结束");
        return;
      }
      setComposerStatus(workId, { tone: "thinking", text: "正在停止子代理生成…" });
      if (pendingPostsRef.current.has(workId)) cancelledWorks.current.add(workId);
      await cancelOperation(workId, opId);
      if (!pendingPostsRef.current.has(workId) && discussionOps.current.get(workId) === opId) {
        discussionOps.current.delete(workId);
        setComposerBusy(false, workId);
      }
      setComposerStatus(workId, { tone: "done", text: "已停止生成" });
      scheduleClearStatus(workId);
    } catch (error) {
      cancelledWorks.current.delete(workId);
      if (busyWorksRef.current.has(workId)) {
        setComposerStatus(workId, { tone: "thinking", text: "讨论子代理正在生成…" });
      }
      if (activeWorkRef.current?.id === workId) showToast(error instanceof Error ? error.message : "停止讨论失败");
    } finally {
      stoppingWorks.current.delete(workId);
    }
  }, [activeWorkRef, scheduleClearStatus, setComposerBusy, setComposerStatus, setWorks, showToast]);

  const submitDiscussionTurn = useCallback(
    async (opts: {
      text: string;
      quotes: ComposerQuote[];
      regions: ComposerRegion[];
      slots: Array<{ items: import("../types/studio").DragItem[]; stackNo?: number }>;
      retryClientMsgId?: string;
    }) => {
      const { text, quotes, regions, slots, retryClientMsgId } = opts;
      if (!text && !quotes.length && !regions.length && !slots.length) return;

      const curWork = activeWorkRef.current;
      if (!curWork || busyWorksRef.current.has(curWork.id) || stoppingWorks.current.has(curWork.id)) return false;
      const workId = curWork.id;
      if (!retryClientMsgId) {
        clearSentPins(new Set(regions.map((rg) => rg.pinId).filter(Boolean)));
      }

      const hasChatQuote = quotes.some((q) => q.sourceFile.startsWith("对话"));
      const displayText =
        text ||
        (hasChatQuote
          ? "请针对以上引用的对话内容回答。"
          : quotes.length
          ? "请按以上文件定位与修改说明执行修改。"
          : regions.length
            ? "请按以上图片定点标注执行修改。"
            : "请按拖入的图片关系执行修改。");

      const clientMsgId = retryClientMsgId || `cmsg_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
      const tsNow = nowHms();
      const userMsg = {
        type: "user" as const,
        clientMsgId,
        timestamp: tsNow,
        sendStatus: "sending" as const,
        quotes: quotes.map((q) => ({
          source: [q.sourceFile, q.loc].filter(Boolean).join(" · "),
          snippet: q.loc === "全文" ? "" : q.snippet,
          note: q.note,
        })),
        regions,
        slots,
        text: displayText,
        retryDraft: { text, quotes, regions, slots },
      };

      setWorks((prev) =>
        prev.map((w) => {
          if (w.id !== workId) return w;
          if (retryClientMsgId) {
            return {
              ...w,
              messages: w.messages
                .filter((m) => !(m.type === "agent" && m.localOnly && m.forClientMsgId === retryClientMsgId))
                .map((m) =>
                  m.type === "user" && m.clientMsgId === retryClientMsgId
                    ? { ...m, timestamp: tsNow, sendStatus: "sending" as const, sendError: undefined }
                    : m,
                ),
            };
          }
          return {
            ...w,
            messages: [...w.messages, userMsg],
          };
        }),
      );

      if (!retryClientMsgId) {
        setComposerQuotes([]);
        setComposerRegions([]);
        setComposerSlots([]);
      }
      setComposerBusy(true, workId);
      cancelledWorks.current.delete(workId);
      window.clearTimeout(statusCollapseTimers.current.get(workId));
      const chatCfg = getChatSubagentConfig(curWork);
      setComposerStatus(workId, {
        tone: "thinking",
        text: `子代理（${chatCfg.model} · ${effortShort(chatCfg.effort)}）正在解析指令…`,
      });
      thoughtsByWork.current.set(workId, [{
        ts: nowHms(),
        text: `已提交问题，子代理（${chatCfg.model} · ${effortShort(chatCfg.effort)}）正在解析指令`,
        kind: "status",
      }]);

      /* Demo workspaces run the lightweight local simulation without network calls. */
      if (curWork.isDemo) {
        const timer = window.setTimeout(() => {
          pendingSendTimers.current.delete(workId);
          thoughtsByWork.current.delete(workId);
          let collectedPatches: ViewerPatch[] = [];
          setWorks((prev) =>
            prev.map((w) => {
              if (w.id !== workId) return w;
              const marked = {
                ...w,
                messages: w.messages.map((m) =>
                  m.type === "user" && m.clientMsgId === clientMsgId ? { ...m, sendStatus: "sent" as const } : m,
                ),
              };
              const res = applyComposerSubmission(marked, { text, quotes, regions, slots });
              collectedPatches = res.viewerPatches;
              return res.work;
            }),
          );
          applyViewerPatches(collectedPatches);
          setComposerBusy(false, workId);
          setComposerStatus(workId, { tone: "done", text: "修改已同步" });
          scheduleClearStatus(workId, 1500);
        }, 460);
        pendingSendTimers.current.set(workId, timer);
        return true;
      }

      /* Real backend workspace: invoke the front-desk ephemeral fork discussion sub-agent. */
      pendingPostsRef.current.add(workId);
      try {
        const payload = buildDiscussionPayload({
          text,
          clientMsgId,
          quotes,
          regions,
          slots,
          modelOverride: curWork.chatModelOverride,
          effortOverride: curWork.chatEffortOverride,
        });
        const resp = await sendDiscussionChat(workId, payload);
        const wasCancelled = cancelledWorks.current.has(workId);

        if (!resp.ok) {
          const errText = wasCancelled ? "已停止本次讨论子代理生成。" : resp.error || "讨论子代理处理失败。";
          const errThought: ThoughtEntry[] =
            thoughtsByWork.current.has(workId)
              ? [...(thoughtsByWork.current.get(workId) || []), { ts: nowHms(), text: errText, kind: "status" }]
              : [];
          thoughtsByWork.current.delete(workId);
          setWorks((prev) =>
            prev.map((w) =>
              w.id === workId
                ? {
                    ...w,
                    activeOpId: null,
                    activeOpKind: null,
                    messages: [
                      ...applyCountdownToMessages(
                        w.messages.map((m) =>
                          m.type === "user" && m.clientMsgId === clientMsgId
                            ? {
                                ...m,
                                sendStatus: wasCancelled ? ("sent" as const) : ("failed" as const),
                                sendError: wasCancelled ? undefined : errText,
                              }
                            : m,
                        ),
                        resp.countdown,
                      ),
                      {
                        type: "agent",
                        text: errText,
                        isError: !wasCancelled,
                        localOnly: !wasCancelled,
                        forClientMsgId: clientMsgId,
                        process: errThought.length ? errThought : undefined,
                      },
                    ],
                  }
                : w,
            ),
          );
          setComposerStatus(workId, { tone: "done", text: wasCancelled ? "已停止生成" : "处理失败" });
          scheduleClearStatus(workId, 1800);
          return;
        }

        const dpExec = resp.direct_patch_execution;
        const dpBadge =
          resp.action === "direct_local_patch" ? formatDirectPatchExecution(dpExec) : undefined;
        const rawAsyncOpId = dpExec?.dispatched && dpExec?.async && dpExec?.op_id ? String(dpExec.op_id) : "";
        const asyncOpAlreadyFinished = Boolean(rawAsyncOpId && finishedOpIdsRef.current.has(rawAsyncOpId));
        const isAsyncPatch = Boolean(rawAsyncOpId && !asyncOpAlreadyFinished);

        const realThought: ThoughtEntry[] = (resp.thinking || []).map((t) => ({
          ts: t.ts ? fmtLocalClock(t.ts) : undefined,
          text: t.kind === "tool" ? `调用工具 ${t.tool || ""}` : t.text,
          kind: t.kind === "tool" ? "tool" : "thinking",
          detail: t.kind === "tool" ? t.arguments || "" : t.text,
          tool: t.tool,
        }));
        const statusThought =
          thoughtsByWork.current.has(workId) ? (thoughtsByWork.current.get(workId) || []) : [];
        const thoughtEntries: ThoughtEntry[] = [
          ...(realThought.length ? realThought : statusThought),
          ...(statusThought.length || realThought.length
            ? [{ ts: nowHms(), text: "子代理回复完成", kind: "status" as const }]
            : []),
        ];
        thoughtsByWork.current.delete(workId);

        setWorks((prev) =>
          prev.map((w) => {
            if (w.id !== workId) return w;
            let nextMsgs = applyCountdownToMessages(
              w.messages.map((m) =>
                m.type === "user" && m.clientMsgId === clientMsgId
                  ? { ...m, sendStatus: "sent" as const, sendError: undefined }
                  : m,
              ),
              resp.countdown,
            );
            if (resp.reply) {
              nextMsgs = [
                ...nextMsgs,
                {
                  type: "agent",
                  text: resp.reply,
                  modelId: resp.model_id,
                  effort: resp.effort,
                  baseUnit: resp.base_unit,
                  baseSource: resp.base_source,
                  action: resp.action,
                  directPatchStatus: dpBadge?.text,
                  directPatchTone: dpBadge?.tone,
                  directPatchJobId: dpBadge?.jobId,
                  directPatchOpId: dpBadge?.opId,
                  process: thoughtEntries.length ? thoughtEntries : undefined,
                },
              ];
            }
            if (resp.proposal) {
              // Supersede any older pending proposal cards visually before adding the new one.
              nextMsgs = nextMsgs.map((m) =>
                m.type === "proposal" && m.proposal.status === "pending"
                  ? { ...m, proposal: { ...m.proposal, status: "dismissed" } }
                  : m,
              );
              nextMsgs = [...nextMsgs, { type: "proposal", proposal: resp.proposal }];
            }
            return {
              ...w,
              activeOpId: isAsyncPatch ? dpExec?.op_id || null : null,
              activeOpKind: isAsyncPatch ? dpExec?.mode || "focus_patch" : null,
              discussionEpoch: {
                epoch_id: resp.epoch_id,
                base_unit: resp.base_unit as StageId,
                base_source: resp.base_source,
                model_id: resp.model_id,
                effort: resp.effort,
                turn_count: (w.discussionEpoch?.epoch_id === resp.epoch_id ? w.discussionEpoch.turn_count : 0) + 1,
                context_used: w.discussionEpoch?.context_used || 0,
                hard_threshold: w.discussionEpoch?.hard_threshold || 0,
              },
              messages: nextMsgs,
            };
          }),
        );

        setComposerStatus(workId, {
          tone: "done",
          text:
            resp.action === "confirm_proposal"
              ? "已生成修改确认单"
              : isAsyncPatch
                ? "已派发后台局部补丁，正在执行…"
                : dpExec?.queued
                  ? "补丁已入队，阶段结束后自动执行"
                  : resp.action === "direct_local_patch" && dpExec?.dispatched
                    ? "局部修改已同步"
                    : "子代理回复完成",
        });
        scheduleClearStatus(workId, isAsyncPatch || dpExec?.queued ? 2800 : 1600);

        if (dpExec?.dispatched && (!dpExec?.async || asyncOpAlreadyFinished)) {
          refreshBackendWorkspace(workId).catch(() => {});
        }
      } catch (err) {
        const msg = err instanceof Error ? err.message : "请求讨论子代理失败";
        const errThought: ThoughtEntry[] =
          thoughtsByWork.current.has(workId)
            ? [...(thoughtsByWork.current.get(workId) || []), { ts: nowHms(), text: `请求失败：${msg}`, kind: "status" }]
            : [];
        thoughtsByWork.current.delete(workId);
        setWorks((prev) =>
          prev.map((w) =>
            w.id === workId
              ? {
                  ...w,
                  activeOpId: null,
                  activeOpKind: null,
                  messages: [
                    ...w.messages.map((m) =>
                      m.type === "user" && m.clientMsgId === clientMsgId
                        ? { ...m, sendStatus: "failed" as const, sendError: msg }
                        : m,
                    ),
                    {
                      type: "agent",
                      text: `无法完成本次讨论：${msg}`,
                      isError: true,
                      localOnly: true,
                      forClientMsgId: clientMsgId,
                      process: errThought.length ? errThought : undefined,
                    },
                  ],
                }
              : w,
          ),
        );
        setComposerStatus(workId, { tone: "done", text: "请求失败" });
        scheduleClearStatus(workId, 1800);
        if (activeWorkRef.current?.id === workId) showToast(msg);
      } finally {
        pendingPostsRef.current.delete(workId);
        discussionOps.current.delete(workId);
        cancelledWorks.current.delete(workId);
        setComposerBusy(false, workId);
      }
    },
    [
      activeWorkRef,
      applyViewerPatches,
      clearSentPins,
      getChatSubagentConfig,
      refreshBackendWorkspace,
      scheduleClearStatus,
      setComposerBusy,
      setComposerStatus,
      setComposerQuotes,
      setComposerRegions,
      setComposerSlots,
      setWorks,
      showToast,
    ],
  );

  const sendComposerMessage = useCallback(
    async (rawText: string) => {
      const text = rawText.trim();
      const quotes = composerQuotes.map((q) => ({ ...q }));
      const regions = composerRegions.map((rg) => ({ ...rg }));
      let stackSeq = 0;
      const slots = composerSlots.map((sl) =>
        sl.items.length > 1 ? { items: [...sl.items], stackNo: ++stackSeq } : { items: [...sl.items] },
      );
      await submitDiscussionTurn({ text, quotes, regions, slots });
    },
    [composerQuotes, composerRegions, composerSlots, submitDiscussionTurn],
  );

  const composerBusyState = busyWorks.has(activeWorkId);
  const composerStatus = statusByWork[activeWorkId] || EMPTY_COMPOSER_STATUS;

  const retryUserMessage = useCallback(
    async (clientMsgId: string) => {
      if (composerBusyState) {
        showToast("当前有消息正在处理中，请稍候再重试");
        return;
      }
      const curWork = activeWorkRef.current;
      if (!curWork) return;
      const target = curWork.messages.find((m) => m.type === "user" && m.clientMsgId === clientMsgId);
      if (!target || target.type !== "user") return;
      const draft = target.retryDraft || {
        text: target.text,
        quotes: [],
        regions: target.regions || [],
        slots: target.slots || [],
      };
      await submitDiscussionTurn({
        text: draft.text,
        quotes: draft.quotes,
        regions: draft.regions,
        slots: draft.slots,
        retryClientMsgId: clientMsgId,
      });
    },
    [activeWorkRef, composerBusyState, showToast, submitDiscussionTurn],
  );

  const commitProposal = useCallback(
    async (proposalId: string, approved: boolean) => {
      const curWork = activeWorkRef.current;
      if (!curWork) return;
      const workId = curWork.id;

      setWorks((prev) =>
        prev.map((w) =>
          w.id === workId
            ? {
                ...w,
                messages: w.messages.map((m) =>
                  m.type === "proposal" && m.proposal.proposal_id === proposalId ? { ...m, committing: true } : m,
                ),
              }
            : w,
        ),
      );

      if (curWork.isDemo) {
        setWorks((prev) =>
          prev.map((w) =>
            w.id === workId
              ? {
                  ...w,
                  messages: w.messages.map((m) =>
                    m.type === "proposal" && m.proposal.proposal_id === proposalId
                      ? {
                          ...m,
                          committing: false,
                          proposal: { ...m.proposal, status: approved ? "committed" : "dismissed" },
                          executionNote: approved ? formatExecutionOutcome(m.proposal.execution_mode, m.proposal.target_unit) : undefined,
                        }
                      : m,
                  ),
                }
              : w,
          ),
        );
        showToast(approved ? "已确认修改" : "已暂缓修改");
        return;
      }

      try {
        const resp = await commitDiscussionProposal(workId, { proposal_id: proposalId, approved });
        const execMode = resp.execution?.mode;
        setWorks((prev) =>
          prev.map((w) => {
            if (w.id !== workId) return w;
            let nextMsgs = w.messages.map((m) => {
              if (m.type !== "proposal" || m.proposal.proposal_id !== proposalId) return m;
              return {
                ...m,
                committing: false,
                proposal: { ...m.proposal, status: approved ? ("committed" as const) : ("dismissed" as const) },
                executionNote: approved ? formatExecutionOutcome(execMode, m.proposal.target_unit) : undefined,
              };
            });
            nextMsgs = applyCountdownToMessages(nextMsgs, resp.countdown);
            return {
              ...w,
              discussionEpoch: resp.epoch_recycled ? null : w.discussionEpoch,
              messages: nextMsgs,
            };
          }),
        );

        if (approved) {
          showToast(formatExecutionOutcome(execMode));
          refreshBackendWorkspace(workId).catch(() => {});
        } else {
          showToast("已暂缓修改，可继续讨论");
        }
      } catch (err) {
        const msg = err instanceof Error ? err.message : "提交修改确认失败";
        setWorks((prev) =>
          prev.map((w) =>
            w.id === workId
              ? {
                  ...w,
                  messages: w.messages.map((m) =>
                    m.type === "proposal" && m.proposal.proposal_id === proposalId ? { ...m, committing: false } : m,
                  ),
                }
              : w,
          ),
        );
        showToast(msg);
      }
    },
    [activeWorkRef, refreshBackendWorkspace, setWorks, showToast],
  );

  const resetDiscussion = useCallback(async () => {
    const curWork = activeWorkRef.current;
    if (!curWork) return;
    const workId = curWork.id;
    if (curWork.isDemo) {
      setWorks((prev) => prev.map((w) => (w.id === workId ? { ...w, discussionEpoch: null } : w)));
      showToast("已重置讨论上下文（历史对话已保留）");
      return;
    }
    try {
      await resetDiscussionEpoch(workId);
      const hist = await fetchDiscussionHistory(workId, 200).catch(() => null);
      setWorks((prev) =>
        prev.map((w) =>
          w.id === workId
            ? {
                ...w,
                discussionEpoch: null,
                discussionMemory: hist?.memory ?? w.discussionMemory,
              }
            : w,
        ),
      );
      showToast("已开启新话题并归档讨论纪要（聊天记录已保留）");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "重置讨论子代理失败");
    }
  }, [activeWorkRef, setWorks, showToast]);

  const toggleConfirmCountdownPause = useCallback(
    async (pause: boolean) => {
      const curWork = activeWorkRef.current;
      if (!curWork) return;
      const workId = curWork.id;
      if (curWork.isDemo) {
        setWorks((prev) =>
          prev.map((w) =>
            w.id === workId
              ? {
                  ...w,
                  messages: w.messages.map((m) => (m.type === "confirm" ? { ...m, paused: pause } : m)),
                }
              : w,
          ),
        );
        return;
      }
      try {
        const res = pause ? await pauseConfirmCountdown(workId) : await resumeConfirmCountdown(workId);
        setWorks((prev) =>
          prev.map((w) =>
            w.id === workId ? { ...w, messages: applyCountdownToMessages(w.messages, res.countdown) } : w,
          ),
        );
        showToast(pause ? "已暂停自动确认倒计时" : "已恢复自动确认倒计时");
      } catch (err) {
        showToast(err instanceof Error ? err.message : "更新倒计时状态失败");
      }
    },
    [activeWorkRef, setWorks, showToast],
  );

  return useMemo(
    () => ({
      composerBusy: composerBusyState,
      composerStatus,
      sendComposerMessage,
      retryUserMessage,
      stopComposerGeneration,
      commitProposal,
      resetDiscussion,
      toggleConfirmCountdownPause,
      handleOperationEvent,
    }),
    [
      commitProposal,
      composerBusyState,
      composerStatus,
      handleOperationEvent,
      resetDiscussion,
      retryUserMessage,
      sendComposerMessage,
      stopComposerGeneration,
      toggleConfirmCountdownPause,
    ],
  );
}
