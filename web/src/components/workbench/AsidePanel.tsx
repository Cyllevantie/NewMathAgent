/* Collapsible right aside panel hosting reorderable/tearable tabs, spring pill, minimized dock, and active tab view. */

import { useEffect, useLayoutEffect, useRef } from "react";
import { useRememberedScroll } from "../../hooks/useRememberedScroll";
import { uiKey } from "../../hooks/useSessionUi";
import { makeSpring, runSpringJob, stopSpringJob, type SpringJob } from "../../lib/spring";
import { useStudio } from "../../state/StudioContext";
import { minimizedViewersForWork } from "../../state/useWindowsState";
import type { AsideTabId, DetachablePanelId, StageId } from "../../types/studio";
import { FiguresPanel } from "./FiguresPanel";
import { FilesPanel } from "./FilesPanel";
import { RevisionsPanel } from "./RevisionsPanel";
import { StageDetailPanel } from "./StageDetailPanel";
import { Icon, type IconName } from "../common/Icon";

function DetachedPlaceholder({ panelId }: { panelId: DetachablePanelId }) {
  const { focusDetachedPanel } = useStudio();
  return (
    <div className="card" style={{ maxWidth: 420, margin: "40px auto", padding: 24, textAlign: "center" }}>
      <div style={{ fontWeight: 700, marginBottom: 10 }}>已拉出为独立浮窗</div>
      <button type="button" className="btn btn-soft btn-sm" onClick={() => focusDetachedPanel(panelId)}>
        定位浮窗
      </button>
    </div>
  );
}

export interface ReviewTarget {
  workId: string;
  stage: StageId;
}

export function AsidePanel({ closeDrawer, reviewTarget, onReviewShown }: {
  closeDrawer?: () => void;
  reviewTarget?: ReviewTarget | null;
  onReviewShown?: () => void;
}) {
  const {
    activeWork,
    workspaceDetailStatus,
    asideTabOrder,
    asideCollapsed: desktopCollapsed,
    toggleAsideCollapsed,
    expandAsideTab,
    setAsideTab,
    detachedPanels,
    viewerWindows,
    restoreViewer,
    closeViewer,
    chatPaneWidth,
    sidebarWidth,
    theme,
    suppressNextClickRef,
  } = useStudio();

  const asideCollapsed = !closeDrawer && desktopCollapsed;
  const tabGroupRef = useRef<HTMLDivElement>(null);
  const bodyRef = useRef<HTMLDivElement>(null);
  const pillRef = useRef<HTMLSpanElement>(null);
  const prevRectRef = useRef<{ l: number; r: number; t: number; h: number } | null>(null);
  const jobRef = useRef<SpringJob | null>(null);

  const countLabel = (count: number) => workspaceDetailStatus === "loading" && !count ? "…" : String(count);
  const tabMeta: Record<AsideTabId, { id: AsideTabId; label: string; icon: IconName; tear: boolean }> = {
    "stage-detail": { id: "stage-detail", label: "阶段详情", icon: "clipboard", tear: false },
    figures: { id: "figures", label: `论文配图 (${countLabel(activeWork.figures.length)})`, icon: "image", tear: true },
    files: { id: "files", label: `文件产出 (${countLabel(activeWork.files.length)})`, icon: "folder-open", tear: true },
    revisions: { id: "revisions", label: `修改记录 (${countLabel(activeWork.revisions.length)})`, icon: "undo", tear: true },
  };
  const tabs = asideTabOrder.map((id) => tabMeta[id]).filter(Boolean);
  const minimizedWindows = minimizedViewersForWork(viewerWindows, activeWork.id);

  useLayoutEffect(() => {
    if (asideCollapsed) return;
    const group = tabGroupRef.current;
    const pill = pillRef.current;
    if (!group || !pill) return;
    const act = group.querySelector(".tab-btn.active") as HTMLElement | null;
    if (!act) {
      pill.style.opacity = "0";
      prevRectRef.current = null;
      return;
    }
    const targetL = act.offsetLeft;
    const targetR = act.offsetLeft + act.offsetWidth;
    const targetT = act.offsetTop;
    const targetH = act.offsetHeight;
    const prev = prevRectRef.current;
    prevRectRef.current = { l: targetL, r: targetR, t: targetT, h: targetH };
    stopSpringJob(jobRef.current);
    pill.style.opacity = "1";
    if (!prev || Math.abs(prev.t - targetT) > 4 || (Math.abs(prev.l - targetL) < 1 && Math.abs(prev.r - targetR) < 1)) {
      pill.style.transform = `translate(${targetL}px, ${targetT}px)`;
      pill.style.width = `${Math.max(16, targetR - targetL)}px`;
      pill.style.height = `${targetH}px`;
      return;
    }
    const movingRight = targetL > prev.l;
    const aS = makeSpring(prev.l, movingRight ? 170 : 620, movingRight ? 19 : 40);
    const bS = makeSpring(prev.r, movingRight ? 620 : 170, movingRight ? 40 : 19);
    aS.t = targetL;
    bS.t = targetR;
    pill.style.height = `${targetH}px`;
    jobRef.current = runSpringJob({
      springs: [aS, bS],
      onUpdate() {
        const left = Math.min(aS.x, bS.x);
        const width = Math.max(18, Math.abs(bS.x - aS.x));
        pill.style.transform = `translate(${left.toFixed(2)}px, ${targetT}px)`;
        pill.style.width = `${width.toFixed(2)}px`;
      },
    });
  }, [activeWork.asideTab, asideTabOrder, asideCollapsed, activeWork.figures.length, activeWork.files.length, activeWork.revisions.length, theme, workspaceDetailStatus]);

  useEffect(() => {
    prevRectRef.current = null;
    const act = tabGroupRef.current?.querySelector(".tab-btn.active") as HTMLElement | null;
    const pill = pillRef.current;
    if (act && pill) {
      pill.style.transform = `translate(${act.offsetLeft}px, ${act.offsetTop}px)`;
      pill.style.width = `${Math.max(16, act.offsetWidth)}px`;
      pill.style.height = `${act.offsetHeight}px`;
    }
  }, [chatPaneWidth, sidebarWidth]);

  const scrollKey = uiKey("work", activeWork.id, "aside-scroll", activeWork.asideTab,
    activeWork.asideTab === "stage-detail" ? activeWork.focusedStage : "");
  useRememberedScroll(bodyRef, scrollKey, !asideCollapsed && workspaceDetailStatus !== "loading");

  // Apply the requested jump after restoring the usual scroll position for this tab.
  useLayoutEffect(() => {
    if (!reviewTarget || reviewTarget.workId !== activeWork.id || activeWork.asideTab !== "stage-detail" ||
        reviewTarget.stage !== activeWork.focusedStage || asideCollapsed) return;
    const body = bodyRef.current;
    const review = body?.querySelector<HTMLElement>("#stage-review");
    if (!body || !review) return;
    const offset = review.getBoundingClientRect().top - body.getBoundingClientRect().top;
    body.scrollTop += offset - 12;
    review.focus({ preventScroll: true });
    onReviewShown?.();
  }, [activeWork.id, activeWork.asideTab, activeWork.focusedStage, asideCollapsed, onReviewShown, reviewTarget, scrollKey]);

  useEffect(() => {
    return () => stopSpringJob(jobRef.current);
  }, []);

  if (asideCollapsed) {
    return (
      <section className="harness-aside is-collapsed" aria-label="已收起右侧面板">
        <button type="button" className="aside-rail-btn" title="展开右侧面板" onClick={toggleAsideCollapsed}>
          <Icon name="chevrons-left" size={12} />
        </button>
        <div style={{ width: 20, height: 1, background: "var(--border)", margin: "2px 0" }} />
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            className={`aside-rail-btn${activeWork.asideTab === t.id ? " active" : ""}`}
            title={t.label}
            aria-label={t.label}
            onClick={() => expandAsideTab(t.id)}
          >
            <Icon name={t.icon} size={14} />
          </button>
        ))}
      </section>
    );
  }

  let bodyNode: React.ReactNode = null;
  if (activeWork.asideTab === "stage-detail") {
    bodyNode = <StageDetailPanel closeDrawer={closeDrawer} />;
  } else if (detachedPanels[activeWork.asideTab]) {
    bodyNode = <DetachedPlaceholder panelId={activeWork.asideTab} />;
  } else if (activeWork.asideTab === "figures") {
    bodyNode = <FiguresPanel />;
  } else if (activeWork.asideTab === "files") {
    bodyNode = <FilesPanel />;
  } else {
    bodyNode = <RevisionsPanel />;
  }

  return (
    <section className="harness-aside" aria-label="旁白与产物区">
      <div className="aside-tabs" id="aside-tabs-bar">
        <div className="tab-group" id="aside-tab-group" ref={tabGroupRef}>
          <span className="motion-tab-pill" ref={pillRef} aria-hidden="true" />
          {tabs.map((t) => {
            const isDetached = t.tear && Boolean(detachedPanels[t.id as DetachablePanelId]);
            return (
              <button
                key={t.id}
                type="button"
                className={`tab-btn${activeWork.asideTab === t.id ? " active" : ""}${isDetached ? " is-detached" : ""}`}
                data-aside-tab={t.id}
                data-tear-tab={t.tear ? t.id : undefined}
                onClick={() => {
                  if (suppressNextClickRef.current) return;
                  setAsideTab(t.id);
                }}
              >
                {t.label}
              </button>
            );
          })}
        </div>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          style={{ flexShrink: 0, padding: "4px 8px" }}
          title={closeDrawer ? "关闭详情面板" : "收起右侧面板"}
          onClick={closeDrawer || toggleAsideCollapsed}
        >
          <Icon name="chevrons-right" size={12} /> 收起
        </button>
      </div>

      {minimizedWindows.length > 0 && (
        <div className="minimized-dock" id="minimized-dock" aria-label="已缩小窗口栏">
          {minimizedWindows.map((vw) => (
            <div
              key={vw.id}
              className="min-tab"
              data-restore-viewer={vw.id}
              title={vw.title}
            >
              <button
                type="button"
                className="min-tab-restore"
                aria-label={"恢复预览 " + vw.title}
                onClick={() => { if (!suppressNextClickRef.current) restoreViewer(vw.id); }}
              >
                <Icon name={vw.kind === "figure" ? "image" : "file"} size={12} />
                <span className="min-tab-name">{vw.kind === "figure" ? "图件" : (/\.([A-Za-z0-9]{1,5})$/.exec(vw.title)?.[1].toUpperCase() || "文件")} · {vw.title}</span>
              </button>
              <button
                type="button"
                className="min-tab-close"
                aria-label={"关闭预览 " + vw.title}
                onClick={(e) => {
                  e.stopPropagation();
                  closeViewer(vw.id);
                }}
              >
                <Icon name="x" size={12} />
              </button>
            </div>
          ))}
        </div>
      )}

      <div
        className="aside-body"
        id="aside-body"
        ref={bodyRef}
        style={minimizedWindows.length > 0 ? { paddingBottom: 64 + Math.min(48, minimizedWindows.length * 4) } : undefined}
      >
        {bodyNode}
      </div>
    </section>
  );
}
