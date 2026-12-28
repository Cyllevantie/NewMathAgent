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

interface UseDiscussionActionsParams {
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

  const [composerBusyState, setComposerBusyState] = useState(false);
  const composerBusyWorkIdRef = useRef("");
  const [composerBusyWorkId, setComposerBusyWorkId] = useState("");
  const composerBusyRef = useRef(false);
  const pendingPostsRef = useRef<Set<string>>(new Set());
  const setComposerBusy = useCallback((next: boolean, forWorkId?: string) => {
    if (next) {
      const targetId = forWorkId || composerBusyWorkIdRef.current || activeWorkRef.current?.id || "";
      composerBusyWorkIdRef.current = targetId;
      setComposerBusyWorkId(targetId);
      setComposerBusyState(true);
      composerBusyRef.current = true;
    } else {
      if (forWorkId && composerBusyWorkIdRef.current && composerBusyWorkIdRef.current !== forWorkId) return;
      composerBusyWorkIdRef.current = "";
      setComposerBusyWorkId("");
      setComposerBusyState(false);
      composerBusyRef.current = false;
    }
  }, []);
  const [composerStatus, setComposerStatus] = useState<{ tone: "" | "thinking" | "done"; text: string }>({
    tone: "",
    text: "",
  });

  const pendingSendTimerRef = useRef<number | null>(null);
  const statusCollapseTimerRef = useRef<number | null>(null);
  const activeOpRef = useRef<{ workId: string; opId: string | null; kind: string | null }>({
    workId: "",
    opId: null,
    kind: null,
  });
  const cancelledCurrentRef = useRef(false);
  const liveThoughtRef = useRef<{ workId: string; entries: ThoughtEntry[] }>({ workId: "", entries: [] });

  useEffect(() => {
    return () => {
      if (pendingSendTimerRef.current) window.clearTimeout(pendingSendTimerRef.current);
      if (statusCollapseTimerRef.current) window.clearTimeout(statusCollapseTimerRef.current);
    };
  }, []);

  const scheduleClearStatus = useCallback((delayMs = 1500) => {
    if (statusCollapseTimerRef.current) window.clearTimeout(statusCollapseTimerRef.current);
    statusCollapseTimerRef.current = window.setTimeout(() => setComposerStatus({ tone: "", text: "" }), delayMs);
  }, []);

  const handleOperationEvent = useCallback(
    (workId: string, eventName: string, data: Record<string, unknown>) => {
      const opId = typeof data.op_id === "string" ? data.op_id : "";
      const kind = typeof data.kind === "string" ? data.kind : "";

      if (eventName === "operation_started" && opId) {
        if (kind === "discussion_chat" || kind === "focus_patch" || kind === "figure_redo") {
          activeOpRef.current = { workId, opId, kind };
          setWorks((prev) =>
            prev.map((w) => (w.id === workId ? { ...w, activeOpId: opId, activeOpKind: kind } : w)),
          );
          if (activeWorkRef.current?.id === workId && kind === "discussion_chat") {
            setComposerBusy(true, workId);
          }
        }
        return;
      }

      if (eventName === "operation_progress" && data.phase === "discussion_fork_ready") {
        if (activeWorkRef.current?.id !== workId) return;
        const reused = Boolean(data.reused_epoch);
        const baseLabel = formatForkBaseLabel(
          typeof data.base_source === "string" ? data.base_source : undefined,
          typeof data.base_unit === "string" ? data.base_unit : undefined,
        );
        const mdl = typeof data.model_id === "string" ? data.model_id : "";
        const eff = typeof data.effort === "string" ? effortShort(data.effort) : "";
        const tag = mdl ? `（${mdl}${eff ? ` · ${eff}` : ""}）` : "";
        setComposerStatus({
          tone: "thinking",
          text: reused ? `复用讨论子代理${tag}正在推演…` : `${baseLabel}已 Fork 子代理${tag}，正在分析…`,
        });
        if (liveThoughtRef.current.workId === workId) {
          liveThoughtRef.current.entries.push({
            ts: nowHms(),
            text: reused ? `复用讨论子代理${tag}，开始推演` : `${baseLabel}已 Fork 子代理${tag}，开始分析`,
            kind: "status",
          });
        }
        return;
      }

      if (eventName === "operation_completed" || eventName === "operation_cancelled" || eventName === "operation_failed") {
        if (activeOpRef.current.opId && activeOpRef.current.opId === opId) {
          activeOpRef.current = { workId: "", opId: null, kind: null };
        }
        setWorks((prev) =>
          prev.map((w) => {
            if (w.id !== workId) return w;
            const byId = Boolean(opId && w.activeOpId === opId);
            const byKind = Boolean(w.activeOpId && kind && w.activeOpKind === kind);
            if (byId || byKind || (kind === "discussion_chat" && w.activeOpKind === "discussion_chat")) {
              return { ...w, activeOpId: null, activeOpKind: null };
            }
            return w;
          }),
        );
        if (kind === "discussion_chat" && !pendingPostsRef.current.has(workId) && composerBusyWorkIdRef.current === workId) {
          setComposerBusy(false, workId);
          setComposerStatus({ tone: "done", text: "已停止生成" });
          scheduleClearStatus(1300);
        }
      }
    },
    [activeWorkRef, setWorks],
  );

  const stopComposerGeneration = useCallback(async (targetWorkId?: string) => {
    const curWork = activeWorkRef.current;
    if (targetWorkId && (!curWork || curWork.id !== targetWorkId)) {
      try {
        const st = await fetchWorkspaceStatus(targetWorkId);
        const found = (st.active_operations || []).find((o) => !o.cancelled);
        if (found?.op_id) await cancelOperation(targetWorkId, found.op_id);
      } catch {
        /* ignore */
      }
      return;
    }
    if (pendingSendTimerRef.current) {
      window.clearTimeout(pendingSendTimerRef.current);
      pendingSendTimerRef.current = null;
      setComposerBusy(false);
      setComposerStatus({ tone: "done", text: "已停止生成" });
      scheduleClearStatus(1300);
      return;
    }

    if (!curWork || curWork.isDemo) {
      setComposerBusy(false);
      setComposerStatus({ tone: "done", text: "已停止生成" });
      scheduleClearStatus(1300);
      return;
    }

    cancelledCurrentRef.current = true;
    setComposerStatus({ tone: "thinking", text: "正在停止子代理生成…" });

    let opId = activeOpRef.current.workId === curWork.id ? activeOpRef.current.opId : curWork.activeOpId || null;
    if (!opId) {
      try {
        const st = await fetchWorkspaceStatus(curWork.id);
        const found = (st.active_operations || []).find(
          (o) => !o.cancelled && (o.kind === "discussion_chat" || o.kind === "focus_patch" || o.kind === "figure_redo"),
        );
        opId = found?.op_id || null;
      } catch {
        /* fall through */
      }
    }

    if (opId) {
      try {
        await cancelOperation(curWork.id, opId);
      } catch (err) {
        showToast(err instanceof Error ? `停止失败：${err.message}` : "停止操作失败");
      }
    }

    if (activeOpRef.current.workId === curWork.id) {
      activeOpRef.current = { workId: "", opId: null, kind: null };
    }
    setWorks((prev) => prev.map((w) => (w.id === curWork.id ? { ...w, activeOpId: null, activeOpKind: null } : w)));
    setComposerBusy(false, curWork.id);
    setComposerStatus({ tone: "done", text: "已停止生成" });
    scheduleClearStatus(1300);
  }, [activeWorkRef, scheduleClearStatus, setWorks, showToast]);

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
      if (!curWork) return;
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
              messages: w.messages.map((m) =>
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
      cancelledCurrentRef.current = false;
      if (statusCollapseTimerRef.current) window.clearTimeout(statusCollapseTimerRef.current);
      const chatCfg = getChatSubagentConfig(curWork);
      setComposerStatus({
        tone: "thinking",
        text: `子代理（${chatCfg.model} · ${effortShort(chatCfg.effort)}）正在解析指令…`,
      });
      liveThoughtRef.current = {
        workId,
        entries: [
          {
            ts: nowHms(),
            text: `已提交问题，子代理（${chatCfg.model} · ${effortShort(chatCfg.effort)}）正在解析指令`,
            kind: "status",
          },
        ],
      };

      /* Demo workspaces run the lightweight local simulation without network calls. */
      if (curWork.isDemo) {
        pendingSendTimerRef.current = window.setTimeout(() => {
          pendingSendTimerRef.current = null;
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
          setComposerBusy(false);
          setComposerStatus({ tone: "done", text: "修改已同步" });
          scheduleClearStatus(1500);
        }, 460);
        return;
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
        const wasCancelled = cancelledCurrentRef.current;

        if (!resp.ok) {
          const errText = wasCancelled ? "已停止本次讨论子代理生成。" : resp.error || "讨论子代理处理失败。";
          const errThought: ThoughtEntry[] =
            liveThoughtRef.current.workId === workId
              ? [...liveThoughtRef.current.entries, { ts: nowHms(), text: errText, kind: "status" }]
              : [];
          liveThoughtRef.current = { workId: "", entries: [] };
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
                      { type: "agent", text: errText, isError: !wasCancelled, process: errThought.length ? errThought : undefined },
                    ],
                  }
                : w,
            ),
          );
          setComposerBusy(false);
          setComposerStatus({ tone: "done", text: wasCancelled ? "已停止生成" : "处理失败" });
          scheduleClearStatus(1800);
          return;
        }

        const dpExec = resp.direct_patch_execution;
        const dpBadge =
          resp.action === "direct_local_patch" ? formatDirectPatchExecution(dpExec) : undefined;
        const isAsyncPatch = Boolean(dpExec?.dispatched && dpExec?.async && dpExec?.op_id);

        const realThought: ThoughtEntry[] = (resp.thinking || []).map((t) => ({
          ts: t.ts ? fmtLocalClock(t.ts) : undefined,
          text: t.kind === "tool" ? `调用工具 ${t.tool || ""}` : t.text,
          kind: t.kind === "tool" ? "tool" : "thinking",
          detail: t.kind === "tool" ? t.arguments || "" : t.text,
          tool: t.tool,
        }));
        const statusThought =
          liveThoughtRef.current.workId === workId ? liveThoughtRef.current.entries : [];
        const thoughtEntries: ThoughtEntry[] = [
          ...(realThought.length ? realThought : statusThought),
          ...(statusThought.length || realThought.length
            ? [{ ts: nowHms(), text: "子代理回复完成", kind: "status" as const }]
            : []),
        ];
        liveThoughtRef.current = { workId: "", entries: [] };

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

        activeOpRef.current = isAsyncPatch
          ? { workId, opId: dpExec?.op_id || null, kind: dpExec?.mode || "focus_patch" }
          : { workId: "", opId: null, kind: null };
        setComposerBusy(false);
        setComposerStatus({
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
        scheduleClearStatus(isAsyncPatch || dpExec?.queued ? 2800 : 1600);

        if (dpExec?.dispatched && !dpExec?.async) {
          refreshBackendWorkspace(workId).catch(() => {});
        }
      } catch (err) {
        const msg = err instanceof Error ? err.message : "请求讨论子代理失败";
        const errThought: ThoughtEntry[] =
          liveThoughtRef.current.workId === workId
            ? [...liveThoughtRef.current.entries, { ts: nowHms(), text: `请求失败：${msg}`, kind: "status" }]
            : [];
        liveThoughtRef.current = { workId: "", entries: [] };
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
                      process: errThought.length ? errThought : undefined,
                    },
                  ],
                }
              : w,
          ),
        );
        activeOpRef.current = { workId: "", opId: null, kind: null };
        setComposerBusy(false, workId);
        setComposerStatus({ tone: "done", text: "请求失败" });
        scheduleClearStatus(1800);
        showToast(msg);
      } finally {
        pendingPostsRef.current.delete(workId);
      }
    },
    [
      activeWorkRef,
      applyViewerPatches,
      clearSentPins,
      getChatSubagentConfig,
      refreshBackendWorkspace,
      scheduleClearStatus,
      setComposerQuotes,
      setComposerRegions,
      setComposerSlots,
      setWorks,
      showToast,
    ],
  );

  const sendComposerMessage = useCallback(
    async (rawText: string) => {
      if (composerBusyRef.current) {
        const busyWid = composerBusyWorkIdRef.current || undefined;
        await stopComposerGeneration(busyWid);
        return;
      }
      if (composerBusyState) {
        await stopComposerGeneration();
        return;
      }
      const text = rawText.trim();
      const quotes = composerQuotes.map((q) => ({ ...q }));
      const regions = composerRegions.map((rg) => ({ ...rg }));
      let stackSeq = 0;
      const slots = composerSlots.map((sl) =>
        sl.items.length > 1 ? { items: [...sl.items], stackNo: ++stackSeq } : { items: [...sl.items] },
      );
      await submitDiscussionTurn({ text, quotes, regions, slots });
    },
    [composerBusyState, composerQuotes, composerRegions, composerSlots, stopComposerGeneration, submitDiscussionTurn],
  );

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
      composerBusyWorkId,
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
      composerBusyWorkId,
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
