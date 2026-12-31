/* Primary workbench view combining topbar, 5-stage ribbon, chat/composer pane, splitter, and aside panel. */

import { useCallback, useEffect, useRef, useState } from "react";
import { useMediaQuery } from "../hooks/useMediaQuery";
import { useSplitterResize } from "../hooks/useSplitterResize";
import { statusInfo } from "../lib/format";
import { useStudio } from "../state/StudioContext";
import { AsidePanel, type ReviewTarget } from "../components/workbench/AsidePanel";
import { findFinalPaper } from "../components/workbench/FilesPanel";
import { workspaceExportUrl } from "../api/client";
import { ChatStream } from "../components/workbench/ChatStream";
import { Composer } from "../components/workbench/Composer";
import { StageRibbon } from "../components/workbench/StageRibbon";
import { Icon } from "../components/common/Icon";

export function WorkbenchView() {
  const {
    activeWork,
    activeModelSettings,
    activeWorkspaceHasOverride,
    activeWorkspaceProfileLoaded,
    modelCards,
    asideCollapsed,
    detailsOpen,
    setDetailsOpen,
    chatPaneWidth,
    setChatPaneWidth,
    toggleWorkRun,
    workRunBusy,
    openFileLocation,
    openFileViewer,
    expandAsideTab,
    focusStage,
    refreshWorkspaceReview,
    workspaceDetailStatus,
    refreshBackendWorkspace,
  } = useStudio();
  const splitRef = useRef<HTMLDivElement>(null);
  const compact = useMediaQuery("(max-width: 959px)");
  const [reviewTarget, setReviewTarget] = useState<ReviewTarget | null>(null);
  const clearReviewTarget = useCallback(() => setReviewTarget(null), []);
  useEffect(clearReviewTarget, [activeWork.id, clearReviewTarget]);
  const detailsButton = useRef<HTMLButtonElement>(null);
  const closeDetails = () => {
    setDetailsOpen(false);
    detailsButton.current?.focus({ preventScroll: true });
  };

  const showPaperReview = () => {
    const stage = "U5";
    focusStage(stage);
    setReviewTarget({ workId: activeWork.id, stage });
    if (!activeWork.isDemo && (!activeWork.reviewTree || activeWork.reviewTreeFailed)) {
      void refreshWorkspaceReview(activeWork.id);
    }
  };

  const splitter = useSplitterResize({
    currentWidth: chatPaneWidth,
    minWidth: 280,
    maxWidth: () => Math.max(340, (splitRef.current?.clientWidth || 1000) - 320),
    defaultWidth: 420,
    onChange: setChatPaneWidth,
  });

  const finalPaper = findFinalPaper(activeWork.files);
  const finished = activeWork.status === "completed";
  const curUnitState = activeWork.unitStates?.[activeWork.currentStage];
  const st = statusInfo(activeWork.status, curUnitState?.status, curUnitState?.repairRounds);
  const primaryCardId = activeModelSettings.slotCardIds?.primary || "";
  const primaryCard = primaryCardId ? modelCards.find((c) => c.id === primaryCardId) : undefined;
  let providerHost = activeModelSettings.baseUrl || "";
  try {
    providerHost = new URL(providerHost).host || providerHost;
  } catch {
    /* keep raw URL when it is not parseable yet */
  }
  const providerName = primaryCard?.name || providerHost;
  const showModelBadge = activeWork.isDemo || activeWorkspaceProfileLoaded;
  const modelBadgeTitle = [
    activeModelSettings.primaryModel,
    activeWorkspaceHasOverride ? "工作区独立模型配置" : "沿用全局默认模型配置",
    activeModelSettings.baseUrl,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <div className={compact ? "ws-shell ws-compact" : "ws-shell"}>
      <header className="ws-topbar">
        <div className="ws-title-block">
          <span className={`lamp ${st.lamp}`} />
          <h1 className="ws-title truncate" title={activeWork.name}>{activeWork.name}</h1>
          {activeWork.isDemo && <span className="badge badge-gray">示例</span>}
          <span className={`badge ${st.cls}`}>{st.text}</span>
          {showModelBadge && (
            <span
              className={`badge ${activeWorkspaceHasOverride ? "badge-brand" : "badge-gray"} ws-model-badge`}
              title={modelBadgeTitle}
            >
              <Icon name="sparkle" size={11} />
              <span className="truncate">
                {providerName ? `${providerName} · ` : ""}
                {activeModelSettings.primaryModel}
              </span>
            </span>
          )}
        </div>
        <div className="ws-top-actions">
          {compact && (
            <button ref={detailsButton} type="button" className="btn btn-sm" aria-controls="compact-workbench-details" aria-expanded={detailsOpen} onClick={() => setDetailsOpen(!detailsOpen)}>
              <Icon name="panel-right" size={12} /> 详情与产物
            </button>
          )}
          <button type="button" className="btn btn-sm" onClick={() => openFileLocation(activeWork.outputDir)}>
            <Icon name="folder-open" size={12} /> 打开文件位置
          </button>
          {finished ? (
            <button type="button" className="btn btn-primary btn-sm" onClick={() => {
              if (finalPaper) openFileViewer(finalPaper, activeWork);
              else {
                expandAsideTab("files");
              }
            }}>
              <Icon name="file" size={12} /> {finalPaper ? "查看终稿 PDF" : "查看产出"}
            </button>
          ) : (
          <button
            type="button"
            className="btn btn-sm"
            disabled={workRunBusy}
            onClick={toggleWorkRun}
            title={activeWork.status === "running"
              ? "停止当前正在运行的阶段"
              : activeWork.status === "failed"
                ? `当前为失败状态：将从 ${activeWork.currentStage} 继续（若上游哈希变化可能回退）。本阶段生效模型：${activeModelSettings.stageModels?.[activeWork.currentStage] || activeModelSettings.primaryModel}。如遇配额/模型错误请先切换模型。`
                : `将从 ${activeWork.currentStage} 继续推进`}
          >
            {activeWork.status === "running" ? "停止运行" : activeWork.status === "failed" ? `重试推进 (${activeWork.currentStage})` : "继续推进"}
          </button>
          )}

        </div>
      </header>

      <StageRibbon />

      <div className="harness-split" id="harness-split" ref={splitRef}>
        <section
          className={`harness-chat${(asideCollapsed || compact) ? " is-expanded" : ""}`}
          id="harness-chat-pane"
          style={asideCollapsed || compact ? undefined : { width: chatPaneWidth }}
          aria-label="Agent 对话栏"
        >
          {workspaceDetailStatus !== "ready" && (
            <div className="workspace-sync-status" role="status">
              {workspaceDetailStatus === "loading" ? "正在读取对话和产出…" : (
                <>部分工作区数据暂未载入。 <button type="button" className="btn btn-sm" onClick={() => void refreshBackendWorkspace(activeWork.id)}>重新读取</button></>
              )}
            </div>
          )}
          {finished && (
            <div className="workspace-summary">
              <strong>论文已完成</strong>
              <span className="muted">{activeWork.figures.length ? activeWork.figures.length + " 张论文配图" : "可在产出中查看交付文件"}</span>
              {!activeWork.isDemo && <a className="btn btn-sm" href={workspaceExportUrl(activeWork.id)} download>下载完整材料</a>}
              <button type="button" className="btn btn-sm" aria-controls="stage-review" onClick={showPaperReview}>
                查看评审
              </button>
            </div>
          )}
          <ChatStream />
          <Composer />
        </section>

        {!asideCollapsed && !compact && (
          <div
            className={`harness-splitter${splitter.dragging ? " dragging" : ""}`}
            title="拖动调整左右宽度，双击重置"
            onPointerDown={splitter.onPointerDown}
            onDoubleClick={splitter.onDoubleClick}
          />
        )}

        {compact ? detailsOpen && (
          <div className="compact-details-overlay" id="compact-workbench-details" onKeyDown={(event) => {
            if (event.key === "Escape" && !event.defaultPrevented) {
              event.stopPropagation();
              closeDetails();
            }
          }}>
            <button type="button" className="drawer-shade" aria-label="关闭详情" onClick={closeDetails} />
            <AsidePanel closeDrawer={closeDetails} reviewTarget={reviewTarget} onReviewShown={clearReviewTarget} />
          </div>
        ) : <AsidePanel reviewTarget={reviewTarget} onReviewShown={clearReviewTarget} />}
      </div>
    </div>
  );
}
