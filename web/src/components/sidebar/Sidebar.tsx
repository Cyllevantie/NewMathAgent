/* Left navigation rail with spring-animated active pill, reorderable/detachable nav items, and recent works. */

import { Activity } from "../../design/Activity";
import { BrandMark } from "../../design/BrandMark";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { THEMES } from "../../data/constants";
import { statusInfo } from "../../lib/format";
import { makeSpring, runSpringJob, stopSpringJob, type SpringJob } from "../../lib/spring";
import { useFigureStudio } from "../../state/FigureStudioContext";
import { useStudio } from "../../state/StudioContext";
import type { NavItemId } from "../../types/studio";
import { Icon, type IconName } from "../common/Icon";
import { ThemePopover } from "./ThemePopover";
import { UpdatePopover } from "./UpdatePopover";

function fmtSidebarCreatedAt(iso?: string): string {
  if (!iso) return "";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso.slice(5, 16).replace("T", " ");
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(dt.getMonth() + 1)}-${pad(dt.getDate())} ${pad(dt.getHours())}:${pad(dt.getMinutes())}`;
}

export function Sidebar({ collapse }: { collapse: () => void }) {
  const {
    view,
    setView,
    navOrder,
    sidebarWidth,
    works,
    activeWork,
    selectWork,
    detachedPanels,
    settingsOpen,
    openSettings,
    closeSettings,
    theme,
    updateStatus,
    updateChecking,
    suppressNextClickRef,
  } = useStudio();

  const figStudio = useFigureStudio();
  const [themePopOpen, setThemePopOpen] = useState(false);
  const [updatePopOpen, setUpdatePopOpen] = useState(false);
  const themeBtnRef = useRef<HTMLButtonElement>(null);
  const updateBtnRef = useRef<HTMLButtonElement>(null);
  const navGroupRef = useRef<HTMLElement>(null);
  const pillRef = useRef<HTMLSpanElement>(null);
  const prevRectRef = useRef<{ y: number; h: number } | null>(null);
  const jobRef = useRef<SpringJob | null>(null);

  const activeTheme = THEMES.find((t) => t.id === theme) || THEMES[0];

  const navMeta: Record<NavItemId, { id: NavItemId; icon: IconName; label: string; tear: boolean; badge?: string }> = {
    "new-chat": { id: "new-chat", icon: "plus", label: "新对话", tear: false },
    portfolio: { id: "portfolio", icon: "archive", label: "作品集", tear: true, badge: String(works.length) },
    atlas: {
      id: "atlas",
      icon: "diamond",
      label: "图集",
      tear: true,
      badge: figStudio.loaded ? String(figStudio.flowcharts.length + figStudio.charts.length) : undefined,
    },
    "figure-workbench": {
      id: "figure-workbench",
      icon: "pencil",
      label: "图工作台",
      tear: true,
      badge: figStudio.wbItems.length > 0 ? String(figStudio.wbItems.length) : undefined,
    },
    about: { id: "about", icon: "info", label: "关于", tear: false },
  };

  useLayoutEffect(() => {
    const group = navGroupRef.current;
    const pill = pillRef.current;
    if (!group || !pill) return;
    const act = group.querySelector(".nav-item.active") as HTMLElement | null;
    if (!act) {
      pill.style.opacity = "0";
      prevRectRef.current = null;
      return;
    }
    const targetY = act.offsetTop;
    const targetH = act.offsetHeight;
    const prev = prevRectRef.current;
    prevRectRef.current = { y: targetY, h: targetH };
    stopSpringJob(jobRef.current);
    pill.style.opacity = "1";
    if (!prev || Math.abs(prev.y - targetY) < 1) {
      pill.style.transform = `translateY(${targetY}px)`;
      pill.style.height = `${targetH}px`;
      return;
    }
    const yS = makeSpring(prev.y, 380, 28);
    const hS = makeSpring(prev.h, 380, 28);
    yS.t = targetY;
    hS.t = targetH;
    jobRef.current = runSpringJob({
      springs: [yS, hS],
      onUpdate() {
        pill.style.transform = `translateY(${yS.x.toFixed(2)}px)`;
        pill.style.height = `${Math.max(20, hS.x).toFixed(2)}px`;
      },
    });
  }, [view, navOrder, theme]);

  useEffect(() => {
    const onResize = () => {
      prevRectRef.current = null;
      const act = navGroupRef.current?.querySelector(".nav-item.active") as HTMLElement | null;
      const pill = pillRef.current;
      if (act && pill) {
        pill.style.transform = `translateY(${act.offsetTop}px)`;
        pill.style.height = `${act.offsetHeight}px`;
      }
    };
    window.addEventListener("resize", onResize);
    return () => {
      stopSpringJob(jobRef.current);
      window.removeEventListener("resize", onResize);
    };
  }, []);

  return (
    <aside
      className="sidebar"
      id="app-sidebar"
      aria-label="主导航"
      style={{ width: sidebarWidth }}
    >
      <div className="sidebar-head">
        <div className="brand-mark"><BrandMark /></div>
        <div style={{ minWidth: 0 }}>
          <div className="brand-name">MathAgent Studio</div>
          <div className="brand-sub">数模研究协作台</div>
        </div>
        <button type="button" className="btn icon-btn-xs" style={{ marginLeft: "auto" }}
          onClick={collapse} aria-label="收起侧边栏" title="收起侧边栏"><Icon name="chevrons-left" size={14} /></button>
      </div>

      <nav className="nav-group" ref={navGroupRef}>
        <span className="motion-nav-pill" ref={pillRef} aria-hidden="true" />
        {navOrder.map((id) => {
          const item = navMeta[id];
          if (!item) return null;
          const isDetached = Boolean(
            item.tear &&
              (id === "portfolio" || id === "atlas" || id === "figure-workbench") &&
              detachedPanels[id],
          );
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-item${view === item.id ? " active" : ""}${isDetached ? " is-detached" : ""}`}
              data-nav-drag={item.id}
              data-drop-figure-workbench={item.id === "figure-workbench" ? "1" : undefined}
              data-tear-panel={item.tear ? item.id : undefined}
              onClick={() => {
                if (suppressNextClickRef.current) return;
                setView(item.id);
              }}
            >
              <Icon name={item.icon} size={14} />
              <span>{item.label}</span>
              {item.badge && <span className="nav-badge">{item.badge}</span>}
            </button>
          );
        })}
      </nav>

      <div className="sidebar-section-title">
        <span>最近作品</span>
        <span className="mono">{works.length}</span>
      </div>

      <div className="recent-list" id="recent-works-list">
        {works.map((w) => {
          const isCur = view === "workbench" && w.id === activeWork.id;
          const unitSt = w.unitStates?.[w.currentStage];
          const createdLabel = fmtSidebarCreatedAt(w.createdAt);
          return (
            <button
              key={w.id}
              type="button"
              className={`recent-item${isCur ? " active" : ""}`}
              data-open-work={w.id}
              aria-current={isCur ? "page" : undefined}
              title={`${w.name} · ${w.contestLabel} · ${w.id}`}
              onClick={() => {
                if (suppressNextClickRef.current) return;
                selectWork(w.id);
              }}
            >
              <span className={`lamp ${statusInfo(w.status, unitSt?.status, unitSt?.repairRounds).lamp}`} style={{ flexShrink: 0 }} />
              <div style={{ display: "flex", flexDirection: "column", minWidth: 0, flex: 1, gap: 1 }}>
                <span className="truncate" style={{ lineHeight: 1.35 }}><small className="stage-mini">{w.currentStage}</small>{w.name}</span>
                <span className="muted truncate" style={{ fontSize: 10.5, lineHeight: 1.3, fontWeight: 400 }}>
                  {w.contestLabel}{createdLabel ? ` · ${createdLabel}` : ""}
                </span>
              </div>
            </button>
          );
        })}
      </div>

      <div className="sidebar-foot">
        <Activity />
        <div className="foot-actions">
          <button
            type="button"
            className={`foot-btn foot-btn-compact${settingsOpen ? " active" : ""}`}
            title="打开设置"
            onClick={() => {
              setThemePopOpen(false);
              setUpdatePopOpen(false);
              if (settingsOpen) closeSettings();
              else openSettings();
            }}
          >
            <Icon name="settings" size={13} />
            <span>设置</span>
          </button>
          <button
            ref={themeBtnRef}
            type="button"
            className={`foot-btn foot-btn-compact theme-toggle-btn${themePopOpen ? " active" : ""}`}
            title="切换主题"
            onClick={() => {
              setUpdatePopOpen(false);
              setThemePopOpen((v) => !v);
            }}
          >
            <span className="theme-dot" style={{ background: activeTheme.dot }} />
            <span>{activeTheme.short}</span>
          </button>
          <button
            ref={updateBtnRef}
            type="button"
            className={`foot-btn foot-btn-compact update-toggle-btn${updatePopOpen ? " active" : ""}${updateStatus?.has_update ? " has-update" : ""}`}
            title={
              updateStatus?.has_update
                ? `发现分支 ${updateStatus.branch} 有 ${updateStatus.behind_count || 1} 个新提交，点击查看更新`
                : "检查 GitHub 分支更新"
            }
            onClick={() => {
              setThemePopOpen(false);
              setUpdatePopOpen((v) => !v);
            }}
          >
            <span className={updateChecking ? "update-spin" : ""}><Icon name="refresh" size={13} /></span>
            <span>更新</span>
            {updateStatus?.has_update && <span className="update-dot" aria-hidden="true" />}
          </button>
        </div>
      </div>

      {themePopOpen && (
        <ThemePopover anchorEl={themeBtnRef.current} onClose={() => setThemePopOpen(false)} />
      )}
      {updatePopOpen && (
        <UpdatePopover anchorEl={updateBtnRef.current} onClose={() => setUpdatePopOpen(false)} />
      )}
    </aside>
  );
}

/** Compact icon rail shown while the sidebar is collapsed; keeps nav, recent works, and footer actions reachable. */
export function SidebarRail({ expand }: { expand: () => void }) {
  const {
    view,
    setView,
    navOrder,
    works,
    activeWork,
    selectWork,
    settingsOpen,
    openSettings,
    closeSettings,
    theme,
    updateStatus,
    updateChecking,
    suppressNextClickRef,
  } = useStudio();
  const [themePopOpen, setThemePopOpen] = useState(false);
  const [updatePopOpen, setUpdatePopOpen] = useState(false);
  const themeBtnRef = useRef<HTMLButtonElement>(null);
  const updateBtnRef = useRef<HTMLButtonElement>(null);
  const activeTheme = THEMES.find((t) => t.id === theme) || THEMES[0];
  const navMeta: Record<NavItemId, { id: NavItemId; icon: IconName; label: string }> = {
    "new-chat": { id: "new-chat", icon: "plus", label: "新对话" },
    portfolio: { id: "portfolio", icon: "archive", label: `作品集 (${works.length})` },
    atlas: { id: "atlas", icon: "diamond", label: "图集" },
    "figure-workbench": { id: "figure-workbench", icon: "pencil", label: "图工作台" },
    about: { id: "about", icon: "info", label: "关于" },
  };
  return (
    <aside className="sidebar sidebar-rail" aria-label="主导航（已收起）">
      <button type="button" className="rail-btn rail-expand" onClick={expand} aria-label="展开侧边栏" title="展开侧边栏">
        <Icon name="chevrons-right" size={16} />
      </button>
      <nav className="rail-nav">
        {navOrder.map((id) => {
          const item = navMeta[id];
          if (!item) return null;
          return (
            <button
              key={id}
              type="button"
              className={`rail-btn${view === id ? " active" : ""}`}
              data-drop-figure-workbench={id === "figure-workbench" ? "1" : undefined}
              title={item.label}
              aria-label={item.label}
              onClick={() => {
                if (suppressNextClickRef.current) return;
                setView(id);
              }}
            >
              <Icon name={item.icon} size={16} />
            </button>
          );
        })}
      </nav>
      <div className="rail-sep" />
      <div className="rail-recent" aria-label="最近作品">
        {works.slice(0, 12).map((w) => {
          const isCur = view === "workbench" && w.id === activeWork.id;
          const unitSt = w.unitStates?.[w.currentStage];
          return (
            <button
              key={w.id}
              type="button"
              className={`rail-btn rail-work${isCur ? " active" : ""}`}
              data-open-work={w.id}
              aria-current={isCur ? "page" : undefined}
              title={[w.name, w.currentStage, w.contestLabel, w.createdAt?.slice(0, 10)].filter(Boolean).join(" · ")}
              aria-label={w.name + " · " + w.currentStage}
              onClick={() => {
                if (suppressNextClickRef.current) return;
                selectWork(w.id);
              }}
            >
              <span aria-hidden="true">{Array.from(w.name.replace(/^[\s\d._-]+/, ""))[0] || "作"}<small>{w.currentStage}</small></span>
              <span className={`lamp ${statusInfo(w.status, unitSt?.status, unitSt?.repairRounds).lamp}`} />
            </button>
          );
        })}
      </div>
      <div className="rail-foot">
        <Activity compact />
        <button
          type="button"
          className={`rail-btn${settingsOpen ? " active" : ""}`}
          title="设置"
          aria-label="设置"
          onClick={() => {
            setThemePopOpen(false);
            setUpdatePopOpen(false);
            if (settingsOpen) closeSettings();
            else openSettings();
          }}
        >
          <Icon name="settings" size={16} />
        </button>
        <button
          ref={themeBtnRef}
          type="button"
          className={`rail-btn${themePopOpen ? " active" : ""}`}
          title={`切换主题：${activeTheme.label}`}
          aria-label="切换主题"
          onClick={() => {
            setUpdatePopOpen(false);
            setThemePopOpen((v) => !v);
          }}
        >
          <span className="theme-dot" style={{ background: activeTheme.dot }} />
        </button>
        <button
          ref={updateBtnRef}
          type="button"
          className={`rail-btn${updatePopOpen ? " active" : ""}${updateStatus?.has_update ? " has-update" : ""}`}
          title={updateStatus?.has_update ? `有更新（${updateStatus.behind_count || 1} 个提交）` : "检查更新"}
          aria-label="检查更新"
          onClick={() => {
            setThemePopOpen(false);
            setUpdatePopOpen((v) => !v);
          }}
        >
          <span className={updateChecking ? "update-spin" : ""}><Icon name="refresh" size={16} /></span>
          {updateStatus?.has_update && <span className="update-dot" aria-hidden="true" />}
        </button>
      </div>
      {themePopOpen && <ThemePopover anchorEl={themeBtnRef.current} onClose={() => setThemePopOpen(false)} />}
      {updatePopOpen && <UpdatePopover anchorEl={updateBtnRef.current} onClose={() => setUpdatePopOpen(false)} />}
    </aside>
  );
}
