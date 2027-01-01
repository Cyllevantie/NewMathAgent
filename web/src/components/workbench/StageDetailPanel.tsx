import { StageObjective } from "../../design/StageObjective";
/* Stage detail tab showing focused stage model/effort config, gate efforts, live logs, and selectable report preview. */

import { lazy, Suspense, useState } from "react";
import { StageRunLog } from "./RunLog";
import { ReviewTree } from "./ReviewTree";
import { LatexPackageSettingsModal } from "../settings/LatexPackageSettingsModal";
import { EFFORT_LEVELS, GATE_ROLES, STAGES } from "../../data/constants";
import { fullPathOf } from "../../lib/format";
import { useStudio } from "../../state/StudioContext";
import { Icon } from "../common/Icon";
import { LiveStageDurationBadge } from "./LiveTimers";
const MarkdownPreview = lazy(() => import("../windows/MarkdownPreview").then(m => ({ default: m.MarkdownPreview })));

export function StageDetailPanel({ closeDrawer }: { closeDrawer?: () => void } = {}) {
  const {
    activeWork,
    expandAsideTab,
    setDetailsOpen,
    activeModelSettings,
    activeWorkspaceHasOverride,
    activeWorkspaceProfileLoaded,
    openSettings,
    openFileViewer,
    openFileLocation,
    rerunStage,
    askConfirm,
    focusStage,
    refreshWorkspaceReview,
    workspaceDetailStatus,
    showToast,
  } = useStudio();
  const [showLatexPkgs, setShowLatexPkgs] = useState(false);

  const stg = activeWork.focusedStage || activeWork.currentStage;
  const stgObj = STAGES.find((s) => s.id === stg) || STAGES[0];
  const currentStg = activeWork.currentStage;
  const currentObj = STAGES.find((s) => s.id === currentStg) || STAGES[0];
  const currentCheckpoint = activeWork.unitStates?.[currentStg];
  const currentRepairRounds = currentCheckpoint?.repairRounds || 0;
  const currentState = currentCheckpoint?.status ||
    (activeWork.stagesDone.includes(currentStg) ? "passed" : activeWork.status === "running" ? "running" : "pending");
  const stgIdx = STAGES.findIndex((s) => s.id === stg);
  const done = activeWork.stagesDone.includes(stg);
  const active = activeWork.currentStage === stg && !done;

  const modelPending = Boolean(!activeWork.isDemo && !activeWorkspaceProfileLoaded);
  const customModel = activeModelSettings.stageModels[stg];
  const stageRoute = activeModelSettings.routeOverrides?.[stg];
  const effModel = customModel || activeModelSettings.primaryModel;
  const effApiType = stageRoute?.apiType || activeModelSettings.apiType;
  const hasCustomEndpoint = Boolean(stageRoute?.baseUrl || stageRoute?.usesCustomEndpoint);
  const effortId = activeModelSettings.stageEfforts[stg] || stgObj.recEffort;
  const effortObj = EFFORT_LEVELS.find((e) => e.id === effortId);
  const stageGates = GATE_ROLES.filter((g) => g.key.startsWith(`${stg}:`));
  const cachePct = activeWork.cache.stages?.[stgIdx] || 0;
  const logs = activeWork.stageLogs[stg] || [];
  const doc = activeWork.stageDocs[stg] || null;
  const sourceFile = doc?.sourceFile || `${stg}_report.md`;
  const matchedFile = activeWork.files.find((f) => f.name === sourceFile);

  const checkpoint = activeWork.unitStates?.[stg];
  const repairRounds = checkpoint?.repairRounds || 0;
  const state = checkpoint?.status || (done ? "passed" : active && activeWork.status === "running" ? "running" :
    active && activeWork.status === "failed" ? "failed" : active && activeWork.status === "paused" ? "paused_confirm" : "pending");
  const isRepairing = state === "running" && repairRounds > 0;
  const labels: Record<string, string> = { pending: "待执行", passed: "已完成", failed: "执行失败",
    unavailable: "检查未完成", cancelled: "已停止", paused_confirm: "等待确认", running: "运行中" };

  return (
    <div className="stage-detail-wrap">
      <StageObjective stage={stg} work={activeWork}
        onFiles={() => expandAsideTab(stg === "U4" ? "figures" : "files")}
        beforeFocusConfirm={() => {
          if (closeDrawer || window.matchMedia("(max-width: 959px)").matches) setDetailsOpen(false);
        }} />
      <div className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <strong style={{ fontSize: 15 }}>
              阶段 {stgObj.num} · {stgObj.title} ({stg})
            </strong>
            <span
              className={`badge ${
                done ? "badge-green" : isRepairing ? "badge-yellow" : state === "running" ? "badge-brand" : state === "pending" ? "badge-gray" : "badge-yellow"
              }`}
            >
              {isRepairing
                ? `返修第 ${repairRounds} 轮${checkpoint?.repairIssueCount ? ` · ${checkpoint.repairIssueCount} 项` : ""}`
                : labels[state] || state}
            </span>
            <LiveStageDurationBadge work={activeWork} stageId={stg} />
            {!activeWork.isDemo && activeWorkspaceProfileLoaded && (
              <span
                className={`badge ${activeWorkspaceHasOverride ? "badge-brand" : "badge-gray"}`}
                title={activeModelSettings.baseUrl}
              >
                {activeWorkspaceHasOverride ? "工作区独立模型" : "沿用全局默认模型"}
              </span>
            )}
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-sm"
              disabled={activeWork.status === "running"}
              title={activeWork.status === "running" ? "运行中无法重跑，请先停止" : `从阶段 ${stgObj.num}（${stg}）开始执行`}
              onClick={() =>
                askConfirm({
                  title: `确认从阶段 ${stgObj.num}（${stgObj.title}）重跑？`,
                  body: `将重置阶段 ${stgObj.num}（${stg}）及其之后阶段的状态并重新执行，已完成的更早阶段结果会保留。`,
                  highlight: `重跑起点：阶段 ${stgObj.num} · ${stgObj.title} (${stg})`,
                  okText: "确认重跑",
                  onConfirm: () => rerunStage(stg),
                })
              }
            >
              <Icon name="refresh" size={12} /> 从本阶段重跑
            </button>
            {stg === "U5" && !activeWork.isDemo && (
              <button
                type="button"
                className="btn btn-sm"
                title="调整本工作区的可选 LaTeX 宏包及其写作场景指南"
                onClick={() => setShowLatexPkgs(true)}
              >
                <Icon name="settings" size={12} /> LaTeX 宏包
              </button>
            )}
            <button type="button" className="btn btn-sm" onClick={openSettings}>
              <Icon name="settings" size={12} /> 调整模型与复杂度
            </button>
          </div>
        </div>

        {showLatexPkgs && (
          <LatexPackageSettingsModal
            projectId={activeWork.id}
            onClose={() => setShowLatexPkgs(false)}
            onSaved={(msg) => showToast(msg)}
          />
        )}

        {stg !== currentStg && (
          <div className="stage-focus-banner" role="status">
            <span>
              <Icon name="info" size={13} /> 正在查看阶段 {stgObj.num} · {stgObj.title}（{done ? "已完成" : labels[state] || state}）；
              当前阶段：阶段 {currentObj.num} · {currentObj.title}（
              {currentState === "running" && currentRepairRounds > 0
                ? `返修第 ${currentRepairRounds} 轮`
                : currentState === "passed" ? "已完成" : labels[currentState] || currentState}）
            </span>
            <button type="button" className="btn btn-sm" onClick={() => focusStage(currentStg)}>
              回到当前阶段
            </button>
          </div>
        )}

        {checkpoint?.notes && ["unavailable", "failed", "cancelled"].includes(state) &&
          <div className="stage-interruption" role="status">
            {state === "cancelled" ? "该阶段已停止。可继续推进或从本阶段重跑。"
              : checkpoint.notes.includes("gate_invalid_json") ? "本阶段检查结果无法读取。请查看警告日志，确认模型和配置后重跑该阶段。"
                : "该阶段尚未通过。查看警告日志了解原因，再决定是否重试。"}
            <details><summary>原始日志说明</summary>{checkpoint.notes}</details>
          </div>}
        <div className="stage-cfg-grid">
          <div className="stage-cfg-cell">
            <div className="stage-cfg-k">执行模型</div>
            <div className="stage-cfg-v mono truncate" title={modelPending ? "" : activeModelSettings.baseUrl}>
              {modelPending ? "加载中…" : effModel}
              {!modelPending && !customModel && (
                <span className="muted" style={{ fontWeight: 400, fontSize: 11 }}>
                  {" "}
                  (主)
                </span>
              )}
            </div>
          </div>
          <div className="stage-cfg-cell">
            <div className="stage-cfg-k">推理复杂度</div>
            <div className="stage-cfg-v">
              {effortObj ? effortObj.label : effortId}
            </div>
          </div>
          <div className="stage-cfg-cell">
            <div className="stage-cfg-k">上下文 / 协议</div>
            <div className="stage-cfg-v mono" style={{ fontSize: 12 }} title={stageRoute?.baseUrl || activeModelSettings.baseUrl}>
              {activeModelSettings.contextWindow === "model_default" ? "模型默认" : (activeModelSettings.contextWindow || "500k").toUpperCase()}
              {" · "}{effApiType === "openai-chat-completions" ? "OpenAI Chat" : effApiType}
              {hasCustomEndpoint && (
                <span className="badge badge-brand" style={{ marginLeft: 6, fontSize: 10, padding: "1px 5px" }}>
                  独立接口
                </span>
              )}
            </div>
          </div>
          <div className="stage-cfg-cell">
            <div className="stage-cfg-k">模板 / 推进 / 缓存</div>
            <div className="stage-cfg-v" style={{ fontSize: 12 }}>
              {activeWork.contestLabel} · {activeWork.confirmMode === "auto" ? "全自动" : "人工确认"} ·{" "}
              {cachePct ? `${cachePct}%` : "—"}
            </div>
          </div>
        </div>

        {stageGates.length > 0 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <div style={{ fontSize: 12, fontWeight: 600, color: "var(--text-secondary)" }}>门禁与子角色复杂度</div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {stageGates.map((g) => {
                const gv = activeModelSettings.gateEfforts[g.key] || (g.inherit ? effortId : g.rec);
                return (
                  <span key={g.key} className="badge badge-gray">
                    {g.label}：
                    <strong className="mono" style={{ color: "var(--text-primary)" }}>
                      {gv}
                    </strong>
                  </span>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {(!activeWork.isDemo || activeWork.status === "completed") && (
        <section id="stage-review" className="card review-tree-card" tabIndex={-1} aria-label={`${stg} 评审记录`}>
          {activeWork.isDemo ? (
            <div className="rt-empty-note">此示例没有评审记录。</div>
          ) : activeWork.reviewTree ? (
            <ReviewTree key={stg} workId={activeWork.id} unit={stg} tree={activeWork.reviewTree} />
          ) : (
            <div className="stage-review-status">
              {activeWork.reviewTreeFailed ? (
                <>
                  <span role="alert">评审记录暂时无法读取。</span>
                  <button type="button" className="btn btn-sm" onClick={() => void refreshWorkspaceReview(activeWork.id)}>
                    重新读取评审
                  </button>
                </>
              ) : (
                <span role="status">正在读取评审记录…</span>
              )}
            </div>
          )}
        </section>
      )}

      <StageRunLog
        key={activeWork.id + ":" + stg}
        logs={logs}
        latestTodo={activeWork.stageTodoLogs?.[stg]}
        truncated={activeWork.truncatedStageLogs?.[stg]}
        ready={workspaceDetailStatus !== "loading"}
        running={active && activeWork.status === "running"}
        projectId={activeWork.isDemo ? "" : activeWork.id}
        workId={activeWork.id}
        unit={stg}
        repairRounds={isRepairing ? repairRounds : 0}
      />

      {doc && (
        <article
          className="card"
          data-selectable-doc="stage"
          data-doc-stage={stg}
          data-doc-file={sourceFile}
          style={{ display: "flex", flexDirection: "column", gap: 8 }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
            <strong style={{ fontSize: 13.5 }}>{doc.title}</strong>
            <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <span className="muted mono" style={{ fontSize: 11 }}>
                {sourceFile}
              </span>
              {matchedFile && (
                <button type="button" className="btn btn-sm" onClick={() => openFileViewer(matchedFile)}>
                  打开报告
                </button>
              )}
              <button
                type="button"
                className="btn icon-btn-xs"
                title="打开文件位置"
                onClick={() => openFileLocation(activeWork.isDemo ? fullPathOf(activeWork, sourceFile) : sourceFile)}
              >
                <Icon name="folder-open" size={12} />
              </button>
            </div>
          </div>

          {doc.sections.map((s) => (
            <div key={s.id}>
              <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 2 }} data-sec-heading={s.heading}>
                {s.heading}
              </div>
              <div
                style={{ margin: 0, fontSize: 12.5, color: "var(--text-secondary)" }}
                data-sec-id={s.id}
                data-sec-heading={s.heading}
                className={s.revised ? "md-revised-mark" : undefined}
              >
                <Suspense fallback={s.body}><MarkdownPreview content={s.body} /></Suspense>
              </div>
            </div>
          ))}
        </article>
      )}
    </div>
  );
}
