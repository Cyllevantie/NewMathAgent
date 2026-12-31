/* Dual-tab Scientific Figure Atlas with pinned palette dock + true row-virtualized grid
 * + scroll-idle deferred loading for 60fps scrolling across 550+ live-palette vector templates. */

import { useEffect, useMemo, useRef, useState } from "react";
import { AtlasFloatingPreviews } from "../components/atlas/AtlasFloatingPreviews";
import { AtlasPaletteDock } from "../components/atlas/AtlasPaletteDock";
import {
  ChartSvgStage,
  FlowchartHtmlStage,
  prefetchChartTemplates,
  prefetchFlowchartTemplates,
  primeAtlasTokens,
  scheduleOutwardRecolor,
  type RecolorMode,
} from "../components/atlas/TemplateVectorStage";
import { renderChartSvg } from "../lib/figures/chartSvg";
import { renderSceneToSvg } from "../lib/figures/flowchartSvg";
import { applyPaletteCssVars } from "../lib/figures/paletteEngine";
import { useFigureStudio } from "../state/FigureStudioContext";
import { useStudio } from "../state/StudioContext";
import { Icon } from "../components/common/Icon";

const FLOW_CATEGORIES = ["全部", "研究路线", "系统架构", "算法流程", "模型机理", "耦合决策", "评价验证"];
const CHART_FAMILIES = ["全部", "折线趋势", "统计分布", "分类对比", "矩阵关系", "空间与3D场", "环形与网络", "物理机理"];
const GRID_GAP = 14;
const MIN_CARD_W = 310;
const OVERSCAN_ROWS = 3;

export function AtlasContent() {
  const studio = useStudio();
  const fs = useFigureStudio();
  const rootRef = useRef<HTMLDivElement>(null);
  const dockRef = useRef<HTMLDivElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const gridRef = useRef<HTMLDivElement>(null);
  const prevColorKeysRef = useRef<{ discrete: string; cmap: string }>({ discrete: "", cmap: "" });
  const dragMinRef = useRef<string | null>(null);
  const [dragOverMinId, setDragOverMinId] = useState<string | null>(null);
  const [showRefPool, setShowRefPool] = useState(false);
  const [uploadingRef, setUploadingRef] = useState(false);
  const [sciOnly, setSciOnly] = useState(false);

  // Virtualization viewport state
  const [viewport, setViewport] = useState<{ gridW: number; viewH: number; gridTop: number }>({
    gridW: 1120,
    viewH: 760,
    gridTop: 58,
  });
  const [scrollTop, setScrollTop] = useState(0);
  const [isScrolling, setIsScrolling] = useState(false);
  const scrollRafRef = useRef<number | null>(null);
  const scrollIdleTimerRef = useRef<number | null>(null);
  const lastScrollTopRef = useRef(0);

  primeAtlasTokens(fs.activeTokens);

  // Apply palette/colormap vars ONLY to the small top dock synchronously, then ripple outward
  // from viewport center across ONLY the affected isolated card stages (zero root-DOM style storm!).
  useEffect(() => {
    const tokens = fs.activeTokens;
    const discreteKey = tokens.colors.join(",");
    const cmapKey = (tokens.cmap?.stops || []).join(",");
    const prev = prevColorKeysRef.current;

    let mode: RecolorMode = "both";
    if (prev.discrete && prev.cmap) {
      const dChanged = prev.discrete !== discreteKey;
      const cChanged = prev.cmap !== cmapKey;
      if (dChanged && !cChanged) mode = "discrete";
      else if (cChanged && !dChanged) mode = "cmap";
      else if (!dChanged && !cChanged) return;
    }
    prevColorKeysRef.current = { discrete: discreteKey, cmap: cmapKey };

    applyPaletteCssVars(dockRef.current, tokens);
    scheduleOutwardRecolor(tokens, mode, scrollRef.current);
  }, [fs.activeTokens]);

  // Measure scroll viewport & grid width with ONE shared ResizeObserver (instead of 293 per-card observers)
  useEffect(() => {
    const sc = scrollRef.current;
    if (!sc) return;
    const measure = () => {
      const g = gridRef.current;
      const inner = sc.querySelector(".atlas-inner") as HTMLElement | null;
      const gw = (g?.clientWidth || inner?.clientWidth || sc.clientWidth - 40 || 1120);
      const vh = sc.clientHeight || 760;
      const gTop = g ? g.offsetTop : 58;
      setViewport((prev) =>
        Math.abs(prev.gridW - gw) > 4 || Math.abs(prev.viewH - vh) > 8 || Math.abs(prev.gridTop - gTop) > 4
          ? { gridW: gw, viewH: vh, gridTop: gTop }
          : prev,
      );
    };
    measure();
    if (typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(measure);
    ro.observe(sc);
    return () => ro.disconnect();
  }, [showRefPool, fs.atlasTab, fs.floatingPreviews.length]);

  // Passive rAF-throttled scroll tracker + scroll-idle deferral for uncached fetches
  useEffect(() => {
    const sc = scrollRef.current;
    if (!sc) return;
    const onScroll = () => {
      const cur = sc.scrollTop;
      const delta = Math.abs(cur - lastScrollTopRef.current);
      lastScrollTopRef.current = cur;

      if (delta >= 85) {
        setIsScrolling(true);
        if (scrollIdleTimerRef.current !== null) window.clearTimeout(scrollIdleTimerRef.current);
        scrollIdleTimerRef.current = window.setTimeout(() => {
          scrollIdleTimerRef.current = null;
          setIsScrolling(false);
        }, 45);
      }

      if (scrollRafRef.current === null) {
        scrollRafRef.current = requestAnimationFrame(() => {
          scrollRafRef.current = null;
          setScrollTop(sc.scrollTop);
        });
      }
    };
    sc.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      sc.removeEventListener("scroll", onScroll);
      if (scrollRafRef.current !== null) cancelAnimationFrame(scrollRafRef.current);
      if (scrollIdleTimerRef.current !== null) window.clearTimeout(scrollIdleTimerRef.current);
    };
  }, []);

  const q = studio.atlasSearch.trim().toLowerCase();

  const sciFlowCount = useMemo(
    () => fs.flowcharts.filter((t) => (t.tags || []).includes("科研绘图")).length,
    [fs.flowcharts],
  );
  const sciChartCount = useMemo(
    () => fs.charts.filter((c) => (c.tags || []).includes("科研绘图")).length,
    [fs.charts],
  );
  const activeSciCount = fs.atlasTab === "flowcharts" ? sciFlowCount : sciChartCount;

  const filteredFlowcharts = useMemo(() => {
    return fs.flowcharts.filter((t) => {
      if (fs.flowCat !== "全部" && t.category !== fs.flowCat) return false;
      if (sciOnly && !(t.tags || []).includes("科研绘图")) return false;
      if (q) {
        const hay = `${t.title} ${t.category} ${t.desc} ${(t.keywords || []).join(" ")} ${(t.tags || []).join(" ")} ${t.origin_journal || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [fs.flowcharts, fs.flowCat, sciOnly, q]);

  const filteredCharts = useMemo(() => {
    return fs.charts.filter((c) => {
      if (fs.chartFam !== "全部" && c.family !== fs.chartFam) return false;
      if (sciOnly && !(c.tags || []).includes("科研绘图")) return false;
      if (q) {
        const hay = `${c.name} ${c.index} ${c.family} ${c.desc} ${c.data_shape || ""} ${(c.tags || []).join(" ")} ${c.origin_journal || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [fs.charts, fs.chartFam, sciOnly, q]);

  // Reset scroll to top only when filter/tab/search changes (never on palette toggle or dock expand!)
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = 0;
      lastScrollTopRef.current = 0;
      setScrollTop(0);
      setIsScrolling(false);
    }
  }, [fs.atlasTab, fs.flowCat, fs.chartFam, sciOnly, q, showRefPool]);

  const minimized = useMemo(
    () => fs.floatingPreviews.filter((w) => w.minimized),
    [fs.floatingPreviews],
  );

  const cats = fs.atlasTab === "flowcharts" ? FLOW_CATEGORIES : CHART_FAMILIES;
  const activeCat = fs.atlasTab === "flowcharts" ? fs.flowCat : fs.chartFam;

  // Deterministic row geometry matching `.atlas-grid` (`minmax(310px, 1fr)`, `gap: 14px`, `16/10` stage)
  const cols = Math.max(1, Math.floor((viewport.gridW + GRID_GAP) / (MIN_CARD_W + GRID_GAP)));
  const cardW = Math.max(240, (viewport.gridW - (cols - 1) * GRID_GAP) / cols);
  const stageOuterW = Math.max(180, cardW - 26);
  const stageOuterH = Math.round((stageOuterW * 10) / 16);
  const stageInnerW = Math.max(160, stageOuterW - 14);
  const stageInnerH = Math.max(100, stageOuterH - 14);
  // Head (~21) + stageOuterH + foot (~19) + card vertical padding/border (26) + 2 gaps (18)
  const cardH = Math.ceil(stageOuterH + 84);
  const rowPitch = cardH + GRID_GAP;

  const activeListLen = fs.atlasTab === "flowcharts" ? filteredFlowcharts.length : filteredCharts.length;
  const totalRows = Math.ceil(activeListLen / cols);
  const relScroll = Math.max(0, scrollTop - viewport.gridTop);
  const startRow = totalRows === 0 ? 0 : Math.max(0, Math.floor(relScroll / rowPitch) - OVERSCAN_ROWS);
  const endRow =
    totalRows === 0
      ? -1
      : Math.min(totalRows - 1, Math.ceil((relScroll + viewport.viewH) / rowPitch) + OVERSCAN_ROWS);

  const padTop = startRow * rowPitch;
  const padBottom = endRow >= startRow ? Math.max(0, totalRows - 1 - endRow) * rowPitch : 0;
  const sliceStart = startRow * cols;
  const sliceEnd = (endRow + 1) * cols;

  const visibleFlowcharts = useMemo(
    () => (fs.atlasTab === "flowcharts" ? filteredFlowcharts.slice(sliceStart, sliceEnd) : []),
    [fs.atlasTab, filteredFlowcharts, sliceStart, sliceEnd],
  );
  const visibleCharts = useMemo(
    () => (fs.atlasTab === "charts" ? filteredCharts.slice(sliceStart, sliceEnd) : []),
    [fs.atlasTab, filteredCharts, sliceStart, sliceEnd],
  );

  // Background idle prefetch: warm the next ~18 cards ahead (and ~6 behind) so scrolling feels instantaneous
  useEffect(() => {
    if (showRefPool) return;
    if (fs.atlasTab === "charts") {
      const ahead = filteredCharts.slice(sliceEnd, sliceEnd + 18).map((c) => c.id);
      const behind = filteredCharts.slice(Math.max(0, sliceStart - 6), sliceStart).map((c) => c.id);
      prefetchChartTemplates([...ahead, ...behind]);
    } else {
      const ahead = filteredFlowcharts.slice(sliceEnd, sliceEnd + 15).map((t) => t.id);
      const behind = filteredFlowcharts.slice(Math.max(0, sliceStart - 6), sliceStart).map((t) => t.id);
      prefetchFlowchartTemplates([...ahead, ...behind]);
    }
  }, [showRefPool, fs.atlasTab, filteredCharts, filteredFlowcharts, sliceStart, sliceEnd]);

  return (
    <div className="atlas-page" ref={rootRef}>
      {/* Pinned Top Dock OUTSIDE .atlas-scroll -> guaranteed 0px scroll jump */}
      <div className="atlas-top-fixed" ref={dockRef}>
        <div className="atlas-top-inner">
          <div className="atlas-header-row">
            <h1 className="atlas-title">科研绘图图集</h1>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <div className="atlas-mode-tabs">
                <button
                  type="button"
                  className={`atlas-mode-tab${!showRefPool && fs.atlasTab === "flowcharts" ? " active" : ""}`}
                  onClick={() => {
                    setShowRefPool(false);
                    fs.setAtlasTab("flowcharts");
                  }}
                >
                  <span>流程图 / 架构图</span>
                  <span className="tab-count">{fs.loaded ? fs.flowcharts.length : "—"}</span>
                </button>
                <button
                  type="button"
                  className={`atlas-mode-tab${!showRefPool && fs.atlasTab === "charts" ? " active" : ""}`}
                  onClick={() => {
                    setShowRefPool(false);
                    fs.setAtlasTab("charts");
                  }}
                >
                  <span>科研数据 / 机理图</span>
                  <span className="tab-count">{fs.loaded ? fs.charts.length : "—"}</span>
                </button>
                <button
                  type="button"
                  className={`atlas-mode-tab${showRefPool ? " active" : ""}`}
                  onClick={() => setShowRefPool(true)}
                >
                  <span>风格参考图池</span>
                  <span className="tab-count">{fs.loaded ? fs.referencePool.length : "—"}</span>
                </button>
              </div>
            </div>
          </div>

          <AtlasPaletteDock
            filterBar={
              !showRefPool ? (
                <div className="atlas-filter-bar">
                  <div className="cat-pills">
                    {cats.map((c) => (
                      <button
                        key={c}
                        type="button"
                        className={`cat-pill${activeCat === c ? " active" : ""}`}
                        onClick={() => (fs.atlasTab === "flowcharts" ? fs.setFlowCat(c) : fs.setChartFam(c))}
                      >
                        {c}
                      </button>
                    ))}
                    {activeSciCount > 0 && (
                      <button
                        type="button"
                        className={`cat-pill cat-pill-tag${sciOnly ? " active" : ""}`}
                        title="仅筛选标有“科研绘图”标签的模板"
                        onClick={() => setSciOnly((v) => !v)}
                      >
                        科研绘图 ({activeSciCount})
                      </button>
                    )}
                  </div>
                  <input
                    type="text"
                    className="input"
                    aria-label="搜索科研模板"
                    placeholder="筛选模板名称、方法或用途..."
                    value={studio.atlasSearch}
                    onChange={(e) => studio.setAtlasSearch(e.target.value)}
                  />
                  {q && <button type="button" className="btn btn-sm" onClick={() => studio.setAtlasSearch("")}>清除搜索</button>}
                </div>
              ) : undefined
            }
          />

          {minimized.length > 0 && (
            <div className="minimized-tray" id="atlas-minimized-tray">
              {minimized.map((w) => (
                <div
                  key={w.id}
                  className={`min-tab-chip${dragOverMinId === w.id ? " drag-over" : ""}`}
                  draggable
                  title="点击还原窗口，或拖动换顺序"
                  onClick={() => fs.restoreFloatingPreview(w.id)}
                  onDragStart={() => {
                    dragMinRef.current = w.id;
                  }}
                  onDragOver={(e) => {
                    e.preventDefault();
                    if (dragMinRef.current && dragMinRef.current !== w.id) setDragOverMinId(w.id);
                  }}
                  onDragLeave={() => setDragOverMinId((cur) => (cur === w.id ? null : cur))}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragOverMinId(null);
                    if (dragMinRef.current && dragMinRef.current !== w.id) {
                      fs.reorderMinimizedPreviews(dragMinRef.current, w.id);
                    }
                    dragMinRef.current = null;
                  }}
                >
                  <span>{w.kind === "flowchart" ? <Icon name="diamond" size={12} /> : null}</span>
                  <span className="truncate" style={{ maxWidth: 170 }}>
                    {w.title}
                  </span>
                  <button
                    type="button"
                    className="min-tab-close"
                    title="移除"
                    onClick={(e) => {
                      e.stopPropagation();
                      fs.closeFloatingPreview(w.id);
                    }}
                  >
                    <Icon name="x" size={12} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Scrollable Body: Virtualized Cards Grid */}
      <div className="atlas-scroll" id="atlas-scroll" ref={scrollRef}>
        <div className="atlas-inner">

          {!fs.loaded ? (
            <div className="card atlas-empty" role="status">
              {fs.catalogError ? (
                <>
                  <p>无法读取图集。{fs.catalogError}</p>
                  <button type="button" className="btn" onClick={fs.loadCatalog}>重新加载图集</button>
                </>
              ) : "正在载入图集…"}
            </div>
          ) : showRefPool ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div
                className="card"
                style={{
                  padding: "12px 16px",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 12,
                  flexWrap: "wrap",
                }}
              >
                <div>
                  <strong style={{ fontSize: 13.5 }}>顶刊视觉工艺参考图池（CC-BY-4.0 + 自定义）</strong>
                  <div className="muted" style={{ fontSize: 11.5, marginTop: 2 }}>
                    4 画手自由原创时会自动轮换不同构图范式的参考图以对齐出版级工艺深度（绝不抄文字或锁死框数）。你也可以上传自己喜欢的顶刊图参与轮换。
                  </div>
                </div>
                <label className="btn btn-sm btn-primary" style={{ cursor: "pointer" }}>
                  {uploadingRef ? "上传中..." : "+ 上传参考 PNG"}
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    style={{ display: "none" }}
                    disabled={uploadingRef}
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (!file) return;
                      setUploadingRef(true);
                      void fs
                        .uploadReferenceImage(file)
                        .finally(() => {
                          setUploadingRef(false);
                          e.target.value = "";
                        });
                    }}
                  />
                </label>
              </div>
              <div className="atlas-grid">
                {fs.referencePool.map((ref) => (
                  <div key={ref.id} className="atlas-card">
                    <div className="atlas-card-head">
                      <div className="atlas-card-title truncate">{ref.name}</div>
                      <span className="badge badge-gray">{ref.grammar}</span>
                    </div>
                    <div className="atlas-stage" style={{ padding: 6 }}>
                      <img
                        src={ref.image_url}
                        alt={ref.name}
                        loading="lazy"
                        decoding="async"
                        style={{ width: "100%", height: "100%", objectFit: "contain", borderRadius: 4 }}
                      />
                    </div>
                    <div className="atlas-card-foot" style={{ justifyContent: "space-between" }}>
                      <div className="atlas-card-desc truncate" title={ref.notes}>
                        {ref.builtin ? "内置 CC-BY-4.0" : "用户自定义"} · {ref.width}×{ref.height}
                      </div>
                      {!ref.builtin && (
                        <button
                          type="button"
                          className="btn btn-xs"
                          onClick={() => void fs.removeReferenceImage(ref.id)}
                        >
                          删除
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : fs.atlasTab === "flowcharts" ? (
            <div
              ref={gridRef}
              className="atlas-grid"
              id="atlas-cards-grid"
              data-total-count={filteredFlowcharts.length}
              style={{
                gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))`,
                paddingTop: padTop,
                paddingBottom: padBottom,
              }}
            >
              {visibleFlowcharts.map((t) => {
                const useHtmlStage = t.render_mode === "html" || !t.scene;
                const svg =
                  !useHtmlStage && t.scene
                    ? renderSceneToSvg(t.scene, fs.activeTokens, {
                        useCssVars: true,
                        iconMap: fs.iconMap,
                        markerPrefix: `at_${t.id.replace(/[^a-zA-Z0-9]/g, "")}`,
                      })
                    : "";
                return (
                  <div
                    key={t.id}
                    className="atlas-card drag-fig-card"
                    style={{ height: cardH }}
                    data-drag-kind="atlas"
                    data-atlas-kind="flowchart"
                    data-drag-id={t.id}
                    data-drag-tpl={t.id}
                    data-drag-pal={fs.activePaletteId}
                    data-drag-title={t.title}
                    data-drag-file={useHtmlStage ? `atlas/${t.id}.html` : `atlas/${t.id}.svg`}
                  >
                    <div className="atlas-card-head">
                      <div className="atlas-card-title truncate">{t.title}</div>
                      <span className="badge badge-brand">{t.category}</span>
                    </div>
                    <div
                      className="atlas-stage"
                      style={{ height: stageOuterH, aspectRatio: "auto" }}
                      onClick={() => {
                        if (studio.suppressNextClickRef.current) return;
                        fs.openFloatingPreview("flowchart", t.id, t.title);
                      }}
                    >
                      {useHtmlStage ? (
                        <FlowchartHtmlStage
                          templateId={t.id}
                          widthPx={t.width_px}
                          heightPx={t.height_px}
                          deferLoad={isScrolling}
                          stageWidth={stageInnerW}
                          stageHeight={stageInnerH}
                        />
                      ) : (
                        <div style={{ width: "100%", height: "100%" }} dangerouslySetInnerHTML={{ __html: svg }} />
                      )}
                      <div className="atlas-hover-actions">
                        <button
                          type="button"
                          className="atlas-hover-btn"
                          onClick={(e) => {
                            e.stopPropagation();
                            fs.openFloatingPreview("flowchart", t.id, t.title);
                          }}
                        >
                          放大预览
                        </button>
                        <button
                          type="button"
                          className="atlas-hover-btn primary"
                          onClick={(e) => {
                            e.stopPropagation();
                            fs.openFlowchartInWorkbench(t);
                          }}
                        >
                          进图工作台
                        </button>
                      </div>
                    </div>
                    <div className="atlas-card-foot">
                      <div className="atlas-card-desc truncate" title={t.desc}>
                        {t.desc}
                      </div>
                      {(t.tags || []).map((tag) => (
                        <span key={tag} className="atlas-tag-chip">
                          {tag}
                        </span>
                      ))}
                    </div>
                  </div>
                );
              })}
              {filteredFlowcharts.length === 0 && (
                <div className="card muted" style={{ gridColumn: "1 / -1", textAlign: "center", padding: 30 }}>
                  暂无匹配的流程图模板
                </div>
              )}
            </div>
          ) : (
            <div
              ref={gridRef}
              className="atlas-grid"
              id="atlas-cards-grid"
              data-total-count={filteredCharts.length}
              style={{
                gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))`,
                paddingTop: padTop,
                paddingBottom: padBottom,
              }}
            >
              {visibleCharts.map((ch) => {
                const useRealSvg = Boolean(ch.svg_file);
                const svg = useRealSvg ? "" : renderChartSvg(ch, fs.activeTokens, {});
                return (
                  <div
                    key={ch.id}
                    className="atlas-card drag-fig-card"
                    style={{ height: cardH }}
                    data-drag-kind="atlas"
                    data-atlas-kind="chart"
                    data-drag-id={ch.id}
                    data-drag-tpl={ch.id}
                    data-drag-pal={fs.activePaletteId}
                    data-drag-title={ch.name}
                    data-drag-file={`charts/${ch.id}.svg`}
                  >
                    <div className="atlas-card-head">
                      <div className="atlas-card-title truncate">{ch.name}</div>
                      <span className="badge badge-gray">{ch.family}</span>
                    </div>
                    <div
                      className="atlas-stage"
                      style={{ height: stageOuterH, aspectRatio: "auto" }}
                      onClick={() => {
                        if (studio.suppressNextClickRef.current) return;
                        fs.openFloatingPreview("chart", ch.id, ch.name);
                      }}
                    >
                      {useRealSvg ? (
                        <ChartSvgStage chartId={ch.id} scope={ch.scope} deferLoad={isScrolling} />
                      ) : (
                        <div style={{ width: "100%", height: "100%" }} dangerouslySetInnerHTML={{ __html: svg }} />
                      )}
                      <div className="atlas-hover-actions">
                        <button
                          type="button"
                          className="atlas-hover-btn"
                          onClick={(e) => {
                            e.stopPropagation();
                            fs.openFloatingPreview("chart", ch.id, ch.name);
                          }}
                        >
                          放大预览
                        </button>
                        <button
                          type="button"
                          className="atlas-hover-btn primary"
                          onClick={(e) => {
                            e.stopPropagation();
                            fs.openDataChartInWorkbench(ch);
                          }}
                        >
                          进图工作台调参
                        </button>
                      </div>
                    </div>
                    <div className="atlas-card-foot">
                      <div className="atlas-card-desc truncate" title={ch.desc}>
                        {ch.desc}
                      </div>
                      {(ch.tags || []).map((tag) => (
                        <span key={tag} className="atlas-tag-chip">
                          {tag}
                        </span>
                      ))}
                      {ch.scope === "cmap" && <span className="scope-chip-inline scope-cmap">渐变色带</span>}
                      {ch.scope === "locked" && <span className="scope-chip-inline scope-locked">线稿固定</span>}
                    </div>
                  </div>
                );
              })}
              {filteredCharts.length === 0 && (
                <div className="card muted" style={{ gridColumn: "1 / -1", textAlign: "center", padding: 30 }}>
                  暂无匹配的科研数据图模板
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      <AtlasFloatingPreviews />
    </div>
  );
}

export function AtlasView() {
  const { detachedPanels, focusDetachedPanel } = useStudio();

  if (detachedPanels.atlas) {
    return (
      <div className="scroll-page">
        <div className="page-inner">
          <div className="card" style={{ padding: 28, textAlign: "center" }}>
            <div style={{ fontWeight: 700, marginBottom: 10 }}>图集已拉出为独立浮窗</div>
            <button type="button" className="btn btn-soft btn-sm" onClick={() => focusDetachedPanel("atlas")}>
              定位浮窗
            </button>
          </div>
        </div>
      </div>
    );
  }

  return <AtlasContent />;
}
