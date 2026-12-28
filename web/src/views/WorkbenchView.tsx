/* Primary workbench view combining topbar, 5-stage ribbon, chat/composer pane, splitter, and aside panel. */

import { useRef } from "react";
import { useSplitterResize } from "../hooks/useSplitterResize";
import { statusInfo } from "../lib/format";
import { useStudio } from "../state/StudioContext";
import { AsidePanel } from "../components/workbench/AsidePanel";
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
    chatPaneWidth,
    setChatPaneWidth,
    toggleWorkRun,
    workRunBusy,
    openFileLocation,
  } = useStudio();
  const splitRef = useRef<HTMLDivElement>(null);

  const splitter = useSplitterResize({
    currentWidth: chatPaneWidth,
    minWidth: 280,
    maxWidth: () => Math.max(340, (splitRef.current?.clientWidth || 1000) - 320),
    defaultWidth: 420,
    onChange: setChatPaneWidth,
  });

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
    <div className="ws-shell">
      <header className="ws-topbar">
        <div className="ws-title-block">
          <span className={`lamp ${st.lamp}`} />
          <span className="ws-title truncate">{activeWork.name}</span>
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
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <button type="button" className="btn btn-sm" onClick={() => openFileLocation(activeWork.outputDir)}>
            <Icon name="folder-open" size={12} /> 打开文件位置
          </button>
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
        </div>
      </header>

      <StageRibbon />

      <div className="harness-split" id="harness-split" ref={splitRef}>
        <section
          className={`harness-chat${asideCollapsed ? " is-expanded" : ""}`}
          id="harness-chat-pane"
          style={asideCollapsed ? undefined : { width: chatPaneWidth }}
          aria-label="Agent 对话栏"
        >
          <ChatStream />
          <Composer />
        </section>

        {!asideCollapsed && (
          <div
            className={`harness-splitter${splitter.dragging ? " dragging" : ""}`}
            title="拖动调整左右宽度，双击重置"
            onPointerDown={splitter.onPointerDown}
            onDoubleClick={splitter.onDoubleClick}
          />
        )}

        <AsidePanel />
      </div>
    </div>
  );
}
