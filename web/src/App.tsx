/* Root Studio application shell integrating sidebar, main view router, floating windows, modals, and drag/selection hooks. */

import { lazy, Suspense, useEffect, useState } from "react";
import { ConfirmModal } from "./components/common/ConfirmModal";
import { Icon } from "./components/common/Icon";
import { DirPickerModal } from "./components/common/DirPickerModal";
import { DragGhost } from "./components/common/DragGhost";
import { ErrorBoundary } from "./components/common/ErrorBoundary";
import { TextRevisePopover } from "./components/common/TextRevisePopover";
import { Toast } from "./components/common/Toast";
import { SettingsModal } from "./components/settings/SettingsModal";
import { Sidebar, SidebarRail } from "./components/sidebar/Sidebar";
import { FloatingWindowsLayer } from "./components/windows/FloatingWindowsLayer";
import { useDragController } from "./hooks/useDragController";
import { useMediaQuery } from "./hooks/useMediaQuery";
import { uiKey, useSessionUi } from "./hooks/useSessionUi";
import { useSplitterResize } from "./hooks/useSplitterResize";
import { useTextSelection } from "./hooks/useTextSelection";
import { FigureStudioProvider } from "./state/FigureStudioContext";
import { StudioProvider, useStudio } from "./state/StudioContext";
import { AboutView } from "./views/AboutView";
import { PortfolioView } from "./views/PortfolioView";
import { WorkbenchView } from "./views/WorkbenchView";

const AtlasView = lazy(() => import("./views/AtlasView").then((module) => ({ default: module.AtlasView })));
const FigureWorkbenchView = lazy(() => import("./views/FigureWorkbenchView").then((module) => ({ default: module.FigureWorkbenchView })));
const NewSessionView = lazy(() => import("./views/NewSessionView").then((module) => ({ default: module.NewSessionView })));

function WorkspaceLanding() {
  const { workspaceListStatus, retryWorkspaceList, openDemoWorks, setView } = useStudio();
  return (
    <div className="scroll-page">
      <div className="page-inner">
        <div className="card workspace-landing" aria-live="polite">
          <h1>{workspaceListStatus === "loading" ? "正在载入作品" : workspaceListStatus === "error" ? "无法读取作品" : "开始数学建模"}</h1>
          <p className="muted">{workspaceListStatus === "loading" ? "正在连接本地服务。" : workspaceListStatus === "error" ? "检查服务连接后可重试。" : "上传赛题和数据文件，就可以创建第一个作品。"}</p>
          <div className="workspace-landing-actions">
            {workspaceListStatus === "error" && <button type="button" className="btn" onClick={retryWorkspaceList}>重新加载作品</button>}
            <button type="button" className="btn btn-primary" onClick={() => setView("new-chat")}>新建建模</button>
            {workspaceListStatus === "ready" && <button type="button" className="btn" onClick={openDemoWorks}>体验示例工作区</button>}
          </div>
        </div>
      </div>
    </div>
  );
}

function StudioShell() {
  const { view, activeWork, sidebarWidth, setSidebarWidth, openTextRevise, addComposerQuote } = useStudio();
  const dragGhost = useDragController();
  const { selectionPill, clearSelectionPill } = useTextSelection();
  const compactNav = useMediaQuery("(max-width: 1099px)");
  const [navOpen, setNavOpen] = useSessionUi(uiKey("compact-nav", view, activeWork.id), false);
  const [collapsed, setCollapsed] = useState(() => {
    try {
      return localStorage.getItem("nma_sidebar_collapsed") === "1";
    } catch {
      return false;
    }
  });
  useEffect(() => {
    try {
      localStorage.setItem("nma_sidebar_collapsed", collapsed ? "1" : "0");
    } catch {
      /* storage unavailable */
    }
  }, [collapsed]);
  const [atlasEverOpened, setAtlasEverOpened] = useState(() => view === "atlas");

  const effectiveAtlasEverOpened = atlasEverOpened || view === "atlas";
  useEffect(() => {
    if (view === "atlas" && !atlasEverOpened) setAtlasEverOpened(true);
  }, [view, atlasEverOpened]);

  const sidebarSplitter = useSplitterResize({
    currentWidth: sidebarWidth,
    minWidth: 190,
    maxWidth: () => 420,
    defaultWidth: 262,
    onChange: setSidebarWidth,
  });

  const [newSessionOpened, setNewSessionOpened] = useState(view === "new-chat");
  useEffect(() => { if (view === "new-chat") setNewSessionOpened(true); }, [view]);

  let activeView: React.ReactNode = null;
  if (view === "new-chat") activeView = null;
  else if (view === "portfolio") activeView = <PortfolioView />;
  else if (view === "atlas") activeView = null;
  else if (view === "figure-workbench") activeView = <FigureWorkbenchView />;
  else if (view === "about") activeView = <AboutView />;
  else activeView = activeWork.id ? <WorkbenchView /> : <WorkspaceLanding />;

  return (
    <>
      <div className="app-shell">
        {compactNav || collapsed
          ? <SidebarRail expand={() => compactNav ? setNavOpen(true) : setCollapsed(false)} />
          : <Sidebar collapse={() => setCollapsed(true)} />}
        {compactNav && navOpen && (
          <div className="compact-nav-overlay">
            <button type="button" className="drawer-shade" aria-label="关闭导航" onClick={() => setNavOpen(false)} />
            <Sidebar collapse={() => setNavOpen(false)} />
          </div>
        )}
        {!collapsed && !compactNav && <div
          className={`pane-splitter${sidebarSplitter.dragging ? " dragging" : ""}`}
          title="拖动调整侧栏宽度，双击重置"
          onPointerDown={sidebarSplitter.onPointerDown}
          onDoubleClick={sidebarSplitter.onDoubleClick}
        />}
        <main className="main-area">
          <Suspense fallback={<div className="view-pending" role="status">正在载入页面…</div>}>
          {(newSessionOpened || view === "new-chat") && (
            <div className="kept-view" hidden={view !== "new-chat"}>
              <ErrorBoundary label="新建建模"><NewSessionView /></ErrorBoundary>
            </div>
          )}
          {effectiveAtlasEverOpened && (
            <div style={{ display: view === "atlas" ? "flex" : "none", flex: 1, minWidth: 0, minHeight: 0, width: "100%", height: "100%" }}>
              <ErrorBoundary label="图集">
                <AtlasView />
              </ErrorBoundary>
            </div>
          )}
          {activeView && <ErrorBoundary label="主视图">{activeView}</ErrorBoundary>}
          </Suspense>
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
            window.getSelection()?.removeAllRanges();
            if (sel.mode === "quote") {
              addComposerQuote({
                sourceFile: sel.sourceFile,
                loc: sel.loc,
                snippet: sel.text,
                note: "",
              });
              window.requestAnimationFrame(() => {
                const input = document.getElementById("composer-input") as HTMLTextAreaElement | null;
                input?.focus();
              });
              return;
            }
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
          {selectionPill.mode === "quote" ? (
            <>
              <Icon name="clipboard" size={13} /> 引用到输入框
            </>
          ) : (
            <>
              <Icon name="pencil" size={13} /> 让 Agent 修改这段
            </>
          )}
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
