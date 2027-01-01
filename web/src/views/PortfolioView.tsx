import { useId, useLayoutEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { STAGES } from "../data/constants";
import { PaperCover } from "../design/PaperCover";
import { StudioWave } from "../design/StudioWave";
import { useDepartures } from "../hooks/useDepartures";
import { fmtDur, statusInfo, totalDur } from "../lib/format";
import { useStudio } from "../state/StudioContext";
import { Icon } from "../components/common/Icon";
import type { WorkItem } from "../types/studio";
import "../design/portfolio.css";

const palette = ["#2242aa", "#5c82ef", "#79badd", "#8fdcc2", "#e4da81", "#fc9259"];

interface PortfolioCardProps {
  work: WorkItem;
  index: number;
  opening: boolean;
  leaving: boolean;
  onDeleted: () => void;
  onOpen: () => void;
}

function PortfolioCard({ work, index, opening, leaving, onDeleted, onOpen }: PortfolioCardProps) {
  const { askDeleteWork, openFileLocation } = useStudio();
  const coverId = useId();
  const cardRef = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    if (cardRef.current) cardRef.current.inert = leaving;
  }, [leaving]);
  const current = STAGES.find((stage) => stage.id === work.currentStage);
  const unit = work.unitStates?.[work.currentStage];
  const status = statusInfo(work.status, unit?.status, unit?.repairRounds);
  const date = work.createdAt ? new Date(work.createdAt) : null;
  const dateLabel = date && !Number.isNaN(date.getTime()) ? date.toLocaleDateString("zh-CN") : "";
  return (
    <article ref={cardRef} className="portfolio-card" data-project={work.id} data-contest={work.contestId}
      data-leaving={leaving || undefined} aria-hidden={leaving || undefined}
      data-opening={opening} style={{ animationDelay: leaving ? "0ms" : Math.min(index, 5) * 34 + "ms" }}>
      <div className="folder-back" aria-hidden="true" />
      <button type="button" className="poster" aria-label={"打开 " + work.name} aria-describedby={coverId} onClick={onOpen}>
        <span className="folder-tab"><Icon name="folder" size={15} />{work.contestLabel}</span>
        {dateLabel && <time dateTime={work.createdAt}>{dateLabel}</time>}
        <span className="folder-pages" id={coverId}>
          <span className="folder-sheet sheet-left" aria-hidden="true" />
          <span className="folder-sheet sheet-right" aria-hidden="true" />
          <PaperCover work={work} leaving={leaving} />
        </span>
      </button>
      <div className="spec-copy">
        <div className="folder-title">
          <h2><button type="button" className="spec-name" title={work.name} onClick={onOpen}>{work.name}</button></h2>
          <span className={"badge " + status.cls}>{work.isDemo ? "示例 · " : ""}{status.text}</span>
        </div>
        <div className="spec-meta">
          <span>{work.currentStage}　{current?.title}</span>
          <span><Icon name="clock" size={13} /> {fmtDur(totalDur(work))}</span>
        </div>
        <div className="milestones" aria-label={"已完成 " + work.stagesDone.length + " 个阶段"}>
          {STAGES.map((stage) => (
            <span key={stage.id} title={stage.title} data-phase={work.stagesDone.includes(stage.id) ? "done" : stage.id === work.currentStage ? "now" : ""} />
          ))}
        </div>
        <div className="portfolio-card-actions">
          <button type="button" title={work.outputDir} className="btn btn-ghost btn-sm" onClick={() => openFileLocation(work.outputDir, work.id)}>
            <Icon name="folder-open" size={14} /> 目录
          </button>
          <button type="button" className="btn btn-ghost btn-sm" aria-label={"删除 " + work.name} onClick={() => askDeleteWork(work.id, () => {
            if (cardRef.current?.isConnected) onDeleted();
          })}>
            <Icon name="trash" size={14} />
          </button>
          <button type="button" className="btn btn-soft btn-sm" aria-label={"进入工作区 " + work.name} onClick={onOpen}>
            进入工作区 <Icon name="arrow-right" size={14} />
          </button>
        </div>
      </div>
    </article>
  );
}

export function PortfolioContent() {
  const {
    works, workspaceListStatus, lastWorkspaceSync, retryWorkspaceList, setView, selectWork,
    detachedPanels, closeDetachedPanel,
    portfolioFilter, setPortfolioFilter, portfolioSearch, setPortfolioSearch,
  } = useStudio();
  const grid = useRef<HTMLDivElement>(null);
  const previousRects = useRef(new Map<string, DOMRect>());
  const [opening, setOpening] = useState("");
  const isDetached = Boolean(detachedPanels.portfolio);
  const canOpen = works.some((work) => work.id === opening);
  const query = portfolioSearch.trim().toLowerCase();
  const filters = new Map([["all", works.length]]);
  const filtered = works.filter((work) => {
    const unit = work.unitStates?.[work.currentStage];
    const status = statusInfo(work.status, unit?.status, unit?.repairRounds).text;
    filters.set(status, (filters.get(status) ?? 0) + 1);
    return (portfolioFilter === "all" || portfolioFilter === status) &&
      (!query || (work.name + " " + work.contestLabel).toLowerCase().includes(query));
  });
  if (!filters.has(portfolioFilter)) filters.set(portfolioFilter, 0);
  const { rows, depart } = useDepartures(filtered, (work) => work.id, 480);

  useLayoutEffect(() => {
    if (!opening) return;
    if (!canOpen) {
      setOpening("");
      return;
    }
    let cancelled = false;
    const enter = () => {
      if (cancelled) return;
      if (isDetached) closeDetachedPanel("portfolio");
      selectWork(opening);
    };
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      enter();
      return;
    }
    // Let the pocket fold down before the route change unmounts the folder.
    const timer = window.setTimeout(() => {
      if (!document.startViewTransition) {
        enter();
        return;
      }
      try {
        const transition = document.startViewTransition(() => flushSync(enter));
        transition.ready.catch(() => { /* Hidden tabs can skip the animation. */ });
      } catch {
        enter();
      }
    }, 340);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [opening, canOpen, isDetached, selectWork, closeDetachedPanel]);

  useLayoutEffect(() => {
    const next = new Map<string, DOMRect>();
    const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
    grid.current?.querySelectorAll<HTMLElement>("[data-project]").forEach((card) => {
      const id = card.dataset.project!;
      const rect = card.getBoundingClientRect();
      const before = previousRects.current.get(id);
      next.set(id, rect);
      if (reducedMotion || !before) return;
      const x = before.left - rect.left;
      const y = before.top - rect.top;
      if (Math.abs(x) + Math.abs(y) < 10) return;
      const limit = Math.abs(y) < 5 && Math.abs(x) < rect.width * 1.35 ? Math.abs(x) : 36;
      const clamp = (value: number) => Math.max(-limit, Math.min(limit, value));
      card.animate([{ translate: clamp(x) + "px " + clamp(y) + "px" }, { translate: "0 0" }], {
        duration: 310, easing: "cubic-bezier(.2,.72,.18,1)",
      });
    });
    previousRects.current = next;
  }, [portfolioFilter, portfolioSearch, rows.length, works.length]);

  const clearFilters = () => { setPortfolioSearch(""); setPortfolioFilter("all"); };
  return (
    <div className="collection">
      <div className="collection-bar">
        <div className="collection-filters" aria-label="按状态筛选">
          {[...filters].map(([label, count]) => (
            <button type="button" className="btn btn-sm" key={label} aria-pressed={portfolioFilter === label} onClick={() => setPortfolioFilter(label)}>
              {label === "all" ? "全部作品" : label} <small>{count}</small>
            </button>
          ))}
        </div>
        <input type="search" className="input" aria-label="搜索作品名称或赛事" placeholder="搜索作品或赛事"
          value={portfolioSearch} onChange={(event) => setPortfolioSearch(event.target.value)} />
      </div>
      {workspaceListStatus === "error" && (
        <div className="card portfolio-notice" role="status">
          <span>{lastWorkspaceSync ? "上次同步 " + new Date(lastWorkspaceSync).toLocaleTimeString() : "无法同步作品。"}</span>
          <button type="button" className="btn btn-sm" onClick={retryWorkspaceList}>重新加载作品</button>
        </div>
      )}
      {workspaceListStatus === "loading" && !works.length && <div className="card" role="status">正在载入作品…</div>}
      {workspaceListStatus === "ready" && !rows.length && (
        <div className="card portfolio-notice" role="status">
          <span>{works.length ? "没有符合条件的作品。" : "还没有作品。"}</span>
          <button type="button" className="btn btn-sm" onClick={works.length ? clearFilters : () => setView("new-chat")}>
            {works.length ? "清空筛选" : "新建建模"}
          </button>
        </div>
      )}
      <span className={query && filtered.length ? "filtered-count" : "sr-only"} aria-live="polite">匹配 {filtered.length} 件作品</span>
      <div ref={grid} className="portfolio-grid" aria-busy={!!opening}>
        {rows.map(({ item: work, leaving }, index) => (
          <PortfolioCard key={work.id} work={work} index={index} leaving={leaving}
            onDeleted={() => {
              depart([work.id]);
              if (document.activeElement !== document.body && !grid.current?.contains(document.activeElement)) return;
              const liveCards = Array.from(
                grid.current?.querySelectorAll<HTMLElement>(".portfolio-card:not([data-leaving])") || [],
              );
              const pos = liveCards.findIndex((card) => card.dataset.project === work.id);
              const candidates = liveCards.filter((card) => card.dataset.project !== work.id);
              const next = pos >= 0 ? (candidates[pos] || candidates[pos - 1]) : candidates[0];
              const focus = next?.querySelector<HTMLButtonElement>(".poster")
                || grid.current?.closest(".collection")?.querySelector<HTMLInputElement>("input[type=search]");
              focus?.focus({ preventScroll: true });
            }}
            opening={opening === work.id} onOpen={() => setOpening(work.id)} />
        ))}
      </div>
    </div>
  );
}

export function PortfolioView() {
  const { setView, detachedPanels, focusDetachedPanel } = useStudio();

  return (
    <div className="scroll-page portfolio-page">
      <div className="page-inner collection-page">
        <header className="collection-intro">
          <h1>作品集</h1>
          <StudioWave />
          <button type="button" className="btn btn-primary" onClick={() => setView("new-chat")}><Icon name="plus" size={16} /> 新建建模</button>
        </header>
        {detachedPanels.portfolio ? (
          <div className="card portfolio-notice">
            作品集已拉出为独立浮窗
            <button type="button" className="btn btn-soft btn-sm" onClick={() => focusDetachedPanel("portfolio")}>定位浮窗</button>
          </div>
        ) : (
          <>
            <PortfolioContent />
            <section className="bench-doors">
              <h2>绘图工具</h2>
              <button type="button" onClick={() => setView("atlas")}>
                <i className="swatches" aria-hidden="true">{palette.map((color) => <b key={color} style={{ background: color }} />)}</i>
                <span><strong>科研图集</strong>预览图表与配色</span><Icon name="arrow-right" />
              </button>
              <button type="button" onClick={() => setView("figure-workbench")}>
                <i className="draft-icon"><Icon name="pencil" size={23} /></i>
                <span><strong>图工作台</strong>编辑图件与导出</span><Icon name="arrow-right" />
              </button>
            </section>
          </>
        )}
      </div>
    </div>
  );
}
