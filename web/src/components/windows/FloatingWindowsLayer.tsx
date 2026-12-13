/* Fixed sibling overlay rendering all open viewer windows and detached panels without remounting on navigation. */

import { PANEL_LABELS } from "../../data/constants";
import { useStudio } from "../../state/StudioContext";
import type { DetachablePanelId } from "../../types/studio";
import { AtlasContent } from "../../views/AtlasView";
import { PortfolioContent } from "../../views/PortfolioView";
import { FiguresPanel } from "../workbench/FiguresPanel";
import { FilesPanel } from "../workbench/FilesPanel";
import { RevisionsPanel } from "../workbench/RevisionsPanel";
import { FigureViewerBody } from "./FigureViewerBody";
import { FileViewerBody } from "./FileViewerBody";
import { FloatingWindowFrame } from "./FloatingWindowFrame";

function DetachedPanelBody({ panelId }: { panelId: DetachablePanelId }) {
  if (panelId === "figures") return <FiguresPanel />;
  if (panelId === "files") return <FilesPanel />;
  if (panelId === "revisions") return <RevisionsPanel />;
  if (panelId === "portfolio") return <PortfolioContent />;
  return <AtlasContent />;
}

export function FloatingWindowsLayer() {
  const {
    viewerWindows,
    detachedPanels,
    minimizeViewer,
    closeViewer,
    closeDetachedPanel,
    bringWindowToFront,
    updateWindowRect,
  } = useStudio();

  const panelEntries = Object.entries(detachedPanels) as Array<[DetachablePanelId, NonNullable<(typeof detachedPanels)[DetachablePanelId]>]>;

  return (
    <div className="ps-window-layer" id="ps-window-layer">
      {viewerWindows
        .filter((vw) => !vw.minimized)
        .map((vw) => (
          <FloatingWindowFrame
            key={`viewer:${vw.id}`}
            winType="viewer"
            winId={vw.id}
            icon={vw.kind === "figure" ? "🖼" : "📄"}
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
            {vw.kind === "figure" ? <FigureViewerBody vw={vw} /> : <FileViewerBody vw={vw} />}
          </FloatingWindowFrame>
        ))}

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
    </div>
  );
}
