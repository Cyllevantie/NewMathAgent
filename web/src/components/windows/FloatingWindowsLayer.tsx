/* Fixed sibling overlay rendering all open viewer windows and detached panels without remounting on navigation. */

import { lazy, Suspense } from "react";
import { PANEL_LABELS } from "../../data/constants";
import { useStudio } from "../../state/StudioContext";
import type { DetachablePanelId } from "../../types/studio";
import { PortfolioContent } from "../../views/PortfolioView";
import { FigureCandidatesModal } from "../workbench/FigureCandidatesModal";
import { FiguresPanel } from "../workbench/FiguresPanel";
import { FilesPanel } from "../workbench/FilesPanel";
import { RevisionsPanel } from "../workbench/RevisionsPanel";
import { FigureViewerBody } from "./FigureViewerBody";
import { FileViewerBody } from "./FileViewerBody";
import { FloatingWindowFrame } from "./FloatingWindowFrame";
import { Icon } from "../common/Icon";

const AtlasContent = lazy(() => import("../../views/AtlasView").then((module) => ({ default: module.AtlasContent })));
const FigureWorkbenchContent = lazy(() => import("../../views/FigureWorkbenchView").then((module) => ({ default: module.FigureWorkbenchContent })));

function DetachedPanelBody({ panelId, workId }: { panelId: DetachablePanelId; workId?: string }) {
  const { works, activeWorkId, selectWork, workspaceListStatus } = useStudio();
  const needsWork = Boolean(workId && (panelId === "figures" || panelId === "files" || panelId === "revisions"));
  const boundWork = needsWork ? works.find((w) => w.id === workId) : undefined;
  if (needsWork && !boundWork) {
    return <div className="file-viewer-hint" role="status">
      {workspaceListStatus === "loading" ? "正在读取绑定的作品…" : "绑定的作品暂不可用。"}
    </div>;
  }
  const isBackground = Boolean(boundWork && boundWork.id !== activeWorkId);
  const switchToBound = () => {
    if (!boundWork) return;
    selectWork(boundWork.id);
  };
  const banner = isBackground && boundWork ? (
    <div className="detached-work-banner" role="status">
      <span className="truncate">本浮窗绑定作品：{boundWork.name}</span>
      <button type="button" className="btn btn-xs btn-soft" onClick={switchToBound}>切换为当前作品</button>
    </div>
  ) : null;
  let body: React.ReactNode = null;
  if (panelId === "figures") body = <FiguresPanel targetWork={boundWork} />;
  else if (panelId === "files") body = <FilesPanel targetWork={boundWork} />;
  else if (panelId === "revisions") body = <RevisionsPanel targetWork={boundWork} />;
  else if (panelId === "portfolio") body = <PortfolioContent />;
  else if (panelId === "figure-workbench") body = <Suspense fallback={<div role="status">正在载入图工作台…</div>}><FigureWorkbenchContent /></Suspense>;
  else body = <Suspense fallback={<div role="status">正在载入图集…</div>}><AtlasContent /></Suspense>;
  if (!banner) return body;
  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", minHeight: 0 }}>
      {banner}
      <div style={{ flex: 1, minHeight: 0, overflow: "auto" }}>{body}</div>
    </div>
  );
}

export function FloatingWindowsLayer() {
  const {
    viewerWindows,
    works,
    activeWorkId,
    workspaceDetailStatus,
    workspaceListStatus,
    detachedPanels,
    minimizeViewer,
    closeViewer,
    closeDetachedPanel,
    bringWindowToFront,
    updateWindowRect,
  } = useStudio();

  const panelEntries = Object.entries(detachedPanels) as Array<[DetachablePanelId, NonNullable<(typeof detachedPanels)[DetachablePanelId]>]>;
  const visibleViewers = viewerWindows.filter((vw) => !vw.minimized &&
    (!vw.projectId || workspaceListStatus !== "ready" || works.some((work) => work.id === vw.projectId)));

  return (
    <div className="ps-window-layer" id="ps-window-layer">
      <div className="ps-panel-stack">
        {panelEntries.map(([panelId, p]) => (
          <FloatingWindowFrame
            key={`panel:${panelId}`}
            winType="panel"
            winId={panelId}
            title={(PANEL_LABELS[panelId] || panelId) + (p.workId && works.find((w) => w.id === p.workId) && panelId !== "portfolio" && panelId !== "atlas" && panelId !== "figure-workbench" ? ` · ${works.find((w) => w.id === p.workId)!.name}` : "")}
            x={p.x}
            y={p.y}
            w={p.w}
            h={p.h}
            z={p.z}
            flash={p.flash}
            onFocus={() => bringWindowToFront("panel", panelId)}
            onRectCommit={(rect) => updateWindowRect("panel", panelId, rect)}
            onClose={() => closeDetachedPanel(panelId)}
          >
            <DetachedPanelBody panelId={panelId} workId={p.workId} />
          </FloatingWindowFrame>
        ))}
      </div>

      <div className="ps-viewer-stack">
        {visibleViewers.length > 1 && (
          <button
            type="button"
            className="close-all-previews"
            onClick={() => visibleViewers.forEach((vw) => closeViewer(vw.id))}
            title="关闭所有打开的文件/配图预览窗口"
          >
            <Icon name="x" size={12} /> 关闭全部预览 ({visibleViewers.length})
          </button>
        )}
        {visibleViewers.map((item) => {
            const project = item.kind === "figure" && item.figId ? works.find(w => w.id === item.projectId) : null;
            const live = project?.figures.find(f => f.id === item.figId);
            const loading = project?.id === activeWorkId && workspaceDetailStatus === "loading";
            const missing = project && !project.isDemo && project.id === activeWorkId && !live && !loading;
            const isHistoryVersion = Boolean(item.artistId);
            const vw =
              live && !project?.isDemo
                ? isHistoryVersion
                  ? {
                      ...item,
                      format: item.format || live.format,
                      size: item.size || live.size,
                      stage: item.stage || live.stage,
                      section: item.section || live.section,
                      tplId: item.tplId || live.tplId,
                    }
                  : {
                      ...item,
                      title: live.title,
                      caption: live.caption,
                      previewUrl: live.previewUrl,
                      format: live.format,
                      size: live.size,
                      stage: live.stage,
                      section: live.section,
                      sourcePath: live.file,
                      sourceFile: live.file,
                      tplId: live.tplId,
                      palette: live.palette,
                    }
                : item;
            return (
            <FloatingWindowFrame
              key={`viewer:${vw.id}`}
              winType="viewer"
              winId={vw.id}
              icon={<Icon name={vw.kind === "figure" ? "image" : "file"} size={14} />}
              title={vw.title + (viewerWindows.filter((window) => window.title === vw.title).length > 1
                ? " · " + (works.find((work) => work.id === vw.projectId)?.name || "文件")
                : "")}
              x={vw.x}
              y={vw.y}
              w={vw.w}
              h={vw.h}
              z={vw.z}
              onFocus={() => bringWindowToFront("viewer", vw.id)}
              onRectCommit={(rect) => updateWindowRect("viewer", vw.id, rect)}
              onMinimize={() => minimizeViewer(vw.id)}
              onClose={() => closeViewer(vw.id)}
            >
              {loading && !live && vw.kind === "figure" ? <div className="file-viewer-hint">正在读取工作区配图…</div>
                : missing ? <div className="file-viewer-hint">配图已移除，等待工作区更新。</div>
                : vw.kind === "figure" ? <FigureViewerBody vw={vw} /> : <FileViewerBody vw={vw} />}
            </FloatingWindowFrame>
          );})}
        <FigureCandidatesModal />
      </div>
    </div>
  );
}
