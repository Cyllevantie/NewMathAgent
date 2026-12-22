/* Fixed sibling overlay rendering all open viewer windows and detached panels without remounting on navigation. */

import { PANEL_LABELS } from "../../data/constants";
import { useStudio } from "../../state/StudioContext";
import type { DetachablePanelId } from "../../types/studio";
import { AtlasContent } from "../../views/AtlasView";
import { FigureWorkbenchContent } from "../../views/FigureWorkbenchView";
import { PortfolioContent } from "../../views/PortfolioView";
import { FigureCandidatesModal } from "../workbench/FigureCandidatesModal";
import { FiguresPanel } from "../workbench/FiguresPanel";
import { FilesPanel } from "../workbench/FilesPanel";
import { RevisionsPanel } from "../workbench/RevisionsPanel";
import { FigureViewerBody } from "./FigureViewerBody";
import { FileViewerBody } from "./FileViewerBody";
import { FloatingWindowFrame } from "./FloatingWindowFrame";
import { Icon } from "../common/Icon";

function DetachedPanelBody({ panelId }: { panelId: DetachablePanelId }) {
  if (panelId === "figures") return <FiguresPanel />;
  if (panelId === "files") return <FilesPanel />;
  if (panelId === "revisions") return <RevisionsPanel />;
  if (panelId === "portfolio") return <PortfolioContent />;
  if (panelId === "figure-workbench") return <FigureWorkbenchContent />;
  return <AtlasContent />;
}

export function FloatingWindowsLayer() {
  const {
    viewerWindows,
    works,
    detachedPanels,
    minimizeViewer,
    closeViewer,
    closeDetachedPanel,
    bringWindowToFront,
    updateWindowRect,
  } = useStudio();

  const panelEntries = Object.entries(detachedPanels) as Array<[DetachablePanelId, NonNullable<(typeof detachedPanels)[DetachablePanelId]>]>;
  const visibleViewers = viewerWindows.filter((vw) => !vw.minimized);

  return (
    <div className="ps-window-layer" id="ps-window-layer">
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
      {viewerWindows
        .filter((vw) => !vw.minimized)
        .map((item) => {
          const project = item.kind === "figure" && item.figId ? works.find(w => w.id === item.projectId) : null;
          const live = project?.figures.find(f => f.id === item.figId);
          const missing = project && !project.isDemo && !live;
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
            title={vw.title}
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
            {missing ? <div className="file-viewer-hint">配图已移除，等待工作区更新。</div>
              : vw.kind === "figure" ? <FigureViewerBody vw={vw} /> : <FileViewerBody vw={vw} />}
          </FloatingWindowFrame>
        );})}

      {panelEntries.map(([panelId, p]) => (
        <FloatingWindowFrame
          key={`panel:${panelId}`}
          winType="panel"
          winId={panelId}
          title={PANEL_LABELS[panelId] || panelId}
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
          <DetachedPanelBody panelId={panelId} />
        </FloatingWindowFrame>
      ))}

      <FigureCandidatesModal />
    </div>
  );
}
