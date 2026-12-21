/* Root Studio application shell integrating sidebar, main view router, floating windows, modals, and drag/selection hooks. */

import { useState } from "react";
import { ConfirmModal } from "./components/common/ConfirmModal";
import { DirPickerModal } from "./components/common/DirPickerModal";
import { DragGhost } from "./components/common/DragGhost";
import { ErrorBoundary } from "./components/common/ErrorBoundary";
import { TextRevisePopover } from "./components/common/TextRevisePopover";
import { Toast } from "./components/common/Toast";
import { SettingsModal } from "./components/settings/SettingsModal";
import { Sidebar } from "./components/sidebar/Sidebar";
import { FloatingWindowsLayer } from "./components/windows/FloatingWindowsLayer";
import { useDragController } from "./hooks/useDragController";
import { useSplitterResize } from "./hooks/useSplitterResize";
import { useTextSelection } from "./hooks/useTextSelection";
import { FigureStudioProvider } from "./state/FigureStudioContext";
import { StudioProvider, useStudio } from "./state/StudioContext";
import { AboutView } from "./views/AboutView";
import { AtlasView } from "./views/AtlasView";
import { FigureWorkbenchView } from "./views/FigureWorkbenchView";
import { NewSessionView } from "./views/NewSessionView";
import { PortfolioView } from "./views/PortfolioView";
import { WorkbenchView } from "./views/WorkbenchView";

function StudioShell() {
  const { view, sidebarWidth, setSidebarWidth, openTextRevise } = useStudio();
  const dragGhost = useDragController();
  const { selectionPill, clearSelectionPill } = useTextSelection();
  const [collapsed, setCollapsed] = useState(false);
  const [atlasEverOpened, setAtlasEverOpened] = useState(() => view === "atlas");

  if (view === "atlas" && !atlasEverOpened) {
    setAtlasEverOpened(true);
  }

  const sidebarSplitter = useSplitterResize({
    currentWidth: sidebarWidth,
    minWidth: 190,
    maxWidth: () => 420,
    defaultWidth: 262,
    onChange: setSidebarWidth,
  });

  let activeView: React.ReactNode = null;
  if (view === "new-chat") activeView = <NewSessionView />;
  else if (view === "portfolio") activeView = <PortfolioView />;
  else if (view === "atlas") activeView = null;
  else if (view === "figure-workbench") activeView = <FigureWorkbenchView />;
  else if (view === "about") activeView = <AboutView />;
  else activeView = <WorkbenchView />;

  return (
    <>
      <div className="app-shell">
        {collapsed ? <button className="sidebar-expand" onClick={() => setCollapsed(false)} aria-label="展开侧边栏" title="展开侧边栏">☰</button> :
          <Sidebar collapse={() => setCollapsed(true)} />}
        {!collapsed && <div
          className={`pane-splitter${sidebarSplitter.dragging ? " dragging" : ""}`}
          title="拖动调整侧栏宽度，双击重置"
          onPointerDown={sidebarSplitter.onPointerDown}
          onDoubleClick={sidebarSplitter.onDoubleClick}
        />}
        <main className="main-area">
          {atlasEverOpened && (
            <div style={{ display: view === "atlas" ? "flex" : "none", flex: 1, minWidth: 0, minHeight: 0, width: "100%", height: "100%" }}>
              <ErrorBoundary label="图集">
                <AtlasView />
              </ErrorBoundary>
            </div>
          )}
          {activeView && <ErrorBoundary label="主视图">{activeView}</ErrorBoundary>}
        </main>
      </div>

      <ErrorBoundary label="浮动窗口">
        <FloatingWindowsLayer />
      </ErrorBoundary>
      <DragGhost ghost={dragGhost} />

      {selectionPill && (
        <button
          type="button"
          className="select-revise-pill"
          id="select-revise-pill"
          style={{ left: selectionPill.left, top: selectionPill.top }}
          onClick={(e) => {
            e.stopPropagation();
            const r = e.currentTarget.getBoundingClientRect();
            const sel = selectionPill;
            clearSelectionPill();
            openTextRevise({
              sourceFile: sel.sourceFile,
              fileId: sel.fileId,
              stage: sel.stage,
              sectionId: sel.sectionId,
              loc: sel.loc,
              snippet: sel.text,
              anchorRect: { left: r.left, top: r.top, bottom: r.bottom, width: r.width },
            });
          }}
        >
          ✎ 让 Agent 修改这段
        </button>
      )}

      <TextRevisePopover />
      <ErrorBoundary label="设置">
        <SettingsModal />
      </ErrorBoundary>
      <ConfirmModal />
      <DirPickerModal />
      <Toast />
    </>
  );
}

export default function App() {
  return (
    <ErrorBoundary label="工作台">
      <StudioProvider>
        <FigureStudioProvider>
          <StudioShell />
        </FigureStudioProvider>
      </StudioProvider>
    </ErrorBoundary>
  );
}
