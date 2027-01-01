/* Pinned zero-jump scientific palette & colormap dock matching prototype 1:1. */

import React, { useEffect, useMemo, useRef, useState } from "react";
import { hexToRgbStr, parseHexList, withAlphaHex } from "../../lib/figures/paletteEngine";
import { useFigureStudio } from "../../state/FigureStudioContext";
import { Icon } from "../common/Icon";

const ROLE_NAMES = ["主色", "辅色", "对比", "强调", "点缀", "补充"];

function cmapStopLabel(idx: number, total: number): string {
  if (idx === 0) return "起点";
  if (idx === total - 1) return "终点";
  if (total === 3 && idx === 1) return "中段";
  if (total === 5) return ["起点", "低段", "中段", "高段", "终点"][idx] || `色标${idx + 1}`;
  if (total === 6) return ["起点", "低段", "中低", "中高", "高段", "终点"][idx] || `色标${idx + 1}`;
  return `色标${idx + 1}`;
}

function sourceLabelOf(src: string): string {
  if (src === "curated") return "精选置顶";
  if (src === "journal") return "顶刊精选";
  if (src === "ggsci") return "ggsci";
  if (src === "grdevices") return "grDevices";
  if (src === "custom" || src === "自定义") return "自定义";
  return src || "科研";
}

interface AtlasPaletteDockProps {
  filterBar?: React.ReactNode;
}

export function AtlasPaletteDock({ filterBar }: AtlasPaletteDockProps) {
  const [appearanceOpen, setAppearanceOpen] = useState(false);
  const fs = useFigureStudio();
  const [palSearch, setPalSearch] = useState("");
  const [palSource, setPalSource] = useState("all");
  const [palCount, setPalCount] = useState("all");
  const [onlyFav, setOnlyFav] = useState(false);

  const [cmapSearch, setCmapSearch] = useState("");
  const [cmapFilter, setCmapFilter] = useState<"all" | "sequential" | "diverging" | "custom">("all");

  const [custPalName, setCustPalName] = useState("");
  const [custPalPick, setCustPalPick] = useState("#4DBBD5");
  const [custHexInput, setCustHexInput] = useState("");

  const [custCmName, setCustCmName] = useState("");
  const [custCmPick, setCustCmPick] = useState("#0F8B8D");
  const [resizingDrawer, setResizingDrawer] = useState(false);

  const gridRef = useRef<HTMLDivElement>(null);
  const resizeCleanupRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    return () => {
      resizeCleanupRef.current?.();
      resizeCleanupRef.current = null;
    };
  }, []);

  const activePal = fs.findPalette(fs.activePaletteId);
  const activeCm = fs.findColormap(fs.activeCmapId);

  const [palSelectedInBar, setPalSelectedInBar] = useState(true);
  const [cmapSelectedInBar, setCmapSelectedInBar] = useState(true);
  const prevActivePalRef = useRef(fs.activePaletteId);
  const prevActiveCmRef = useRef(fs.activeCmapId);

  useEffect(() => {
    if (prevActivePalRef.current !== fs.activePaletteId) {
      prevActivePalRef.current = fs.activePaletteId;
      setPalSelectedInBar(true);
    }
  }, [fs.activePaletteId]);

  useEffect(() => {
    if (prevActiveCmRef.current !== fs.activeCmapId) {
      prevActiveCmRef.current = fs.activeCmapId;
      setCmapSelectedInBar(true);
    }
  }, [fs.activeCmapId]);

  const favPalItems = useMemo(
    () => fs.favoritePalettes.map((id) => fs.findPalette(id)).filter(Boolean),
    [fs.favoritePalettes, fs.findPalette],
  );
  const favCmapItems = useMemo(
    () => fs.favoriteColormaps.map((id) => fs.findColormap(id)).filter(Boolean),
    [fs.favoriteColormaps, fs.findColormap],
  );

  // Active item jumps to position 0 of row 1; switching or deselecting returns it to its original favorites slot
  // (and hides it completely if unfavorited). When 0 favorites and unselected, the row is hidden.
  const displayedPalItems = useMemo(() => {
    if (!palSelectedInBar) return favPalItems;
    const rest = favPalItems.filter((p) => p.id !== activePal.id);
    return [activePal, ...rest];
  }, [palSelectedInBar, activePal, favPalItems]);

  const displayedCmapItems = useMemo(() => {
    if (!cmapSelectedInBar || fs.activeCmapId === "__custom_draft__") return favCmapItems;
    const rest = favCmapItems.filter((c) => c.id !== activeCm.id);
    return [activeCm, ...rest];
  }, [cmapSelectedInBar, fs.activeCmapId, activeCm, favCmapItems]);

  const editableCmapStops = useMemo(() => {
    if (fs.customCmapStops.length >= 2) return fs.customCmapStops.slice(0, 6);
    return activeCm.stops.slice(0, 6);
  }, [fs.customCmapStops, activeCm.stops]);

  const customCmapIdSet = useMemo(() => new Set(fs.customColormaps.map((c) => c.id)), [fs.customColormaps]);

  const filteredPalettes = useMemo(() => {
    const q = palSearch.trim().toLowerCase();
    return fs.allPalettes.filter((p) => {
      const dispName = fs.getPaletteName(p).toLowerCase();
      const cnt = p.colors.length;
      const normSrc = p.source === "自定义" ? "custom" : p.source;
      if (onlyFav && !fs.favoritePalettes.includes(p.id)) return false;
      if (palSource !== "all" && normSrc !== palSource) return false;
      if (palCount === "2-4" && (cnt < 2 || cnt > 4)) return false;
      if (palCount === "5-6" && (cnt < 5 || cnt > 6)) return false;
      if (palCount === "7-8" && (cnt < 7 || cnt > 8)) return false;
      if (palCount === "9+" && cnt < 9) return false;
      if (q && !dispName.includes(q) && !p.id.toLowerCase().includes(q) && !sourceLabelOf(p.source).toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [fs.allPalettes, fs.favoritePalettes, fs.getPaletteName, onlyFav, palSource, palCount, palSearch]);

  const filteredColormaps = useMemo(() => {
    const q = cmapSearch.trim().toLowerCase();
    return fs.allColormaps.filter((cm) => {
      const name = fs.getColormapName(cm).toLowerCase();
      if (cmapFilter === "sequential" && cm.kind !== "sequential") return false;
      if (cmapFilter === "diverging" && cm.kind !== "diverging") return false;
      if (cmapFilter === "custom" && !customCmapIdSet.has(cm.id)) return false;
      if (q && !name.includes(q) && !cm.id.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [fs.allColormaps, fs.getColormapName, cmapSearch, cmapFilter, customCmapIdSet]);

  const startDrawerResize = (e: React.PointerEvent<HTMLDivElement>) => {
    const grid = gridRef.current;
    if (!grid) return;
    e.preventDefault();
    setResizingDrawer(true);
    const first = grid.querySelector(".pal-lib-item") as HTMLElement | null;
    const rowH = first ? first.offsetHeight : 52;
    const minH = rowH + 6;
    const maxH = rowH * 4 + 24 + 6;
    const startY = e.clientY;
    const startH = grid.getBoundingClientRect().height;
    const onMove = (ev: PointerEvent) => {
      const next = Math.max(minH, Math.min(maxH, Math.round(startH + (ev.clientY - startY))));
      fs.setDrawerGridHeight(next);
    };
    const cleanup = () => {
      setResizingDrawer(false);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      if (resizeCleanupRef.current === cleanup) resizeCleanupRef.current = null;
    };
    const onUp = () => {
      cleanup();
    };
    resizeCleanupRef.current?.();
    resizeCleanupRef.current = cleanup;
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
  };

  const handleRename = (currentName: string, onCommit: (val: string) => void) => {
    const next = window.prompt("修改模板名称：", currentName || "");
    if (next != null && next.trim()) onCommit(next.trim());
  };

  const togglePanel = (mode: typeof fs.atlasPanelMode) => {
    fs.setAtlasPanelMode(fs.atlasPanelMode === mode ? null : mode);
  };

  const gradCss = (stops: string[]) => `linear-gradient(90deg, ${stops.join(",")})`;
  const gh = Math.max(58, Math.min(242, Number(fs.drawerGridHeight) || 118));

  const hexOutPal = fs.customColors.map((h) => withAlphaHex(h, fs.customAlpha)).join(", ");
  const rgbOutPal = fs.customColors.map((h) => hexToRgbStr(h)).join(", ");
  const hexOutCm = fs.customCmapStops.join(", ");
  const rgbOutCm = fs.customCmapStops.map((h) => hexToRgbStr(h)).join(", ");

  return (
    <section className="palette-dock-stack" id="atlas-palette-dock">
      <div className={appearanceOpen ? "atlas-unified-dock" : "atlas-unified-dock is-compact"}>
        <button type="button" className="btn btn-sm atlas-appearance-toggle" aria-expanded={appearanceOpen} onClick={() => {
          if (appearanceOpen) fs.setAtlasPanelMode(null);
          setAppearanceOpen((open) => !open);
        }}>
          <Icon name="contrast" size={12} /> 配色与渐变
          <span className="muted truncate">{fs.getPaletteName(fs.activePaletteId)} · {fs.getColormapName(fs.activeCmapId)}</span>
          <Icon name={appearanceOpen ? "chevron-up" : "chevron-down"} size={12} />
        </button>
        {/* Section 1: Discrete Scientific Palettes (Top: Favorites with active pinned first | Bottom: 数据图微调 + Actions) */}
        <div className="atlas-dock-section" id="atlas-palette-box-discrete">
        {displayedPalItems.length > 0 && (
          <div className="palette-fav-row">
            <div className="palette-pinned-strip">
              {displayedPalItems.map((p) => {
                const dispName = fs.getPaletteName(p);
                const isActive = palSelectedInBar && fs.activePaletteId === p.id;
                const isFav = fs.favoritePalettes.includes(p.id);
                return (
                  <div
                    key={p.id}
                    className={`pal-pill${isActive ? " active" : ""}`}

                    title={isActive ? `${dispName}（再次点击取消选中）` : `${dispName} (${p.colors.join(", ")})`}
                  >
                    <button type="button" className="palette-pill-choice" aria-pressed={isActive}
                    onClick={() => {
                      if (isActive) {
                        setPalSelectedInBar(false);
                      } else {
                        fs.selectPalette(p.id);
                        setPalSelectedInBar(true);
                      }
                    }}
                    >
                    <span className="pal-dots">
                      {p.colors.slice(0, 4).map((h, i) => (
                        <i key={i} style={{ background: h }} />
                      ))}
                    </span>
                    <span className="truncate">{dispName}</span>
                    </button>
                    {!isFav && (
                      <button
                        type="button"
                        className="pal-pill-mini"
                        title="收藏此色板"
                        onClick={(e) => {
                          e.stopPropagation();
                          fs.toggleFavoritePalette(p.id);
                        }}
                      >
                        <Icon name="star" size={12} />
                      </button>
                    )}
                    <button
                      type="button"
                      className="pal-pill-mini"
                      title="重命名"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleRename(dispName, (v) => fs.renamePalette(p.id, v));
                      }}
                    >
                      <Icon name="pencil" size={12} />
                    </button>
                    <button
                      type="button"
                      className="pal-pill-mini danger"
                      title={isFav ? "取消收藏" : "取消选中"}
                      onClick={(e) => {
                        e.stopPropagation();
                        if (isFav) fs.toggleFavoritePalette(p.id);
                        if (isActive) setPalSelectedInBar(false);
                      }}
                    >
                      <Icon name="x" size={12} />
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        <div className={`palette-bottom-row${displayedPalItems.length > 0 ? " has-top-row" : ""}`}>
          <div className="swatch-editor-group">
            <span className="dock-row-label">数据图：</span>
            {[0, 1, 2, 3, 4, 5].map((idx) => {
              const hex = fs.customColors[idx] || fs.activeTokens.slots[idx].solid;
              return (
                <label key={idx} className="swatch-slot" title={`实时调节 ${ROLE_NAMES[idx]} (C${idx + 1})`}>
                  <input
                    type="color"
                    className="swatch-color-input"
                    value={hex.length === 7 ? hex : "#1E4E79"}
                    onChange={(e) => fs.setSlotColor(idx, e.target.value)}
                  />
                  <span className="swatch-role-label">{ROLE_NAMES[idx]}</span>
                  <span className="swatch-hex">{hex}</span>
                </label>
              );
            })}
          </div>

          <div className="dock-action-group">
            <button
              type="button"
              className="btn dock-util-btn"
              onClick={() => {
                fs.randomPalette();
                setPalSelectedInBar(true);
              }}
              title="随机切换一套科研色板"
            >
              <Icon name="dice" size={12} /> 随机
            </button>
            <button
              type="button"
              className="btn dock-util-btn"
              disabled={!fs.canPrevPalette}
              onClick={() => {
                fs.previousPalette();
                setPalSelectedInBar(true);
              }}
              title="回到上一次使用的色板"
            >
              <Icon name="undo" size={12} /> 上一个
            </button>
            <button
              type="button"
              className={`btn dock-action-btn${fs.atlasPanelMode === "palettes" ? " btn-soft" : ""}`}
              onClick={() => togglePanel("palettes")}
            >
              {fs.atlasPanelMode === "palettes" ? "收起色板" : "全部色板"}
            </button>
            <button
              type="button"
              className={`btn dock-action-btn ${fs.atlasPanelMode === "custom-palette" ? "btn-primary" : "btn-soft"}`}
              onClick={() => {
                setCustHexInput(fs.customColors.join(", "));
                togglePanel("custom-palette");
              }}
            >
              <Icon name="plus" size={12} /> 自定义色板
            </button>
          </div>
        </div>
        </div>

        {/* Section 2: Continuous / Diverging Colormaps (Top: Favorites with active pinned first | Bottom: 渐变图微调 + Actions) */}
        <div className="atlas-dock-section" id="atlas-palette-box-cmap">
        {displayedCmapItems.length > 0 && (
          <div className="palette-fav-row">
            <div className="palette-pinned-strip">
              {displayedCmapItems.map((cm) => {
                const dispName = fs.getColormapName(cm);
                const isActive = cmapSelectedInBar && fs.activeCmapId === cm.id;
                const isFav = fs.favoriteColormaps.includes(cm.id);
                const barStops = isActive ? editableCmapStops : cm.stops;
                return (
                  <div
                    key={cm.id}
                    className={`cmap-pill${isActive ? " active" : ""}`}
                    title={isActive ? `${dispName}（再次点击取消选中）` : dispName}

                  >
                    <button type="button" className="palette-pill-choice" aria-pressed={isActive}
                    onClick={() => {
                      if (isActive) {
                        setCmapSelectedInBar(false);
                      } else {
                        fs.selectColormap(cm.id);
                        setCmapSelectedInBar(true);
                      }
                    }}
                    >
                    <span className="cmap-grad" style={{ background: gradCss(barStops) }} />
                    <span className="truncate">{dispName.split(" ")[0]}</span>
                    </button>
                    {!isFav && (
                      <button
                        type="button"
                        className="pal-pill-mini"
                        title="收藏此渐变"
                        onClick={(e) => {
                          e.stopPropagation();
                          fs.toggleFavoriteColormap(cm.id);
                        }}
                      >
                        <Icon name="star" size={12} />
                      </button>
                    )}
                    <button
                      type="button"
                      className="pal-pill-mini"
                      title="重命名渐变"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleRename(dispName, (v) => fs.renameColormap(cm.id, v));
                      }}
                    >
                      <Icon name="pencil" size={12} />
                    </button>
                    <button
                      type="button"
                      className="pal-pill-mini danger"
                      title={isFav ? "取消收藏" : "取消选中"}
                      onClick={(e) => {
                        e.stopPropagation();
                        if (isFav) fs.toggleFavoriteColormap(cm.id);
                        if (isActive) setCmapSelectedInBar(false);
                      }}
                    >
                      <Icon name="x" size={12} />
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        <div className={`palette-bottom-row${displayedCmapItems.length > 0 ? " has-top-row" : ""}`}>
          <div className="swatch-editor-group">
            <span className="dock-row-label">渐变图：</span>
            {editableCmapStops.map((hex, idx) => {
              const stopName = cmapStopLabel(idx, editableCmapStops.length);
              return (
                <label key={idx} className="swatch-slot" title={`实时调节渐变${stopName}`}>
                  <input
                    type="color"
                    className="swatch-color-input"
                    value={hex.length === 7 ? hex : "#1E4E79"}
                    onChange={(e) => fs.setCmapStopColor(idx, e.target.value)}
                  />
                  <span className="swatch-role-label">{stopName}</span>
                  <span className="swatch-hex">{hex}</span>
                </label>
              );
            })}
          </div>

          <div className="dock-action-group">
            <button
              type="button"
              className="btn dock-util-btn"
              onClick={() => {
                fs.randomColormap();
                setCmapSelectedInBar(true);
              }}
              title="随机切换一套渐变色带"
            >
              <Icon name="dice" size={12} /> 随机
            </button>
            <button
              type="button"
              className="btn dock-util-btn"
              disabled={!fs.canPrevColormap}
              onClick={() => {
                fs.previousColormap();
                setCmapSelectedInBar(true);
              }}
              title="回到上一次使用的渐变色带"
            >
              <Icon name="undo" size={12} /> 上一个
            </button>
            <button
              type="button"
              className={`btn dock-action-btn${fs.atlasPanelMode === "colormaps" ? " btn-soft" : ""}`}
              onClick={() => togglePanel("colormaps")}
            >
              {fs.atlasPanelMode === "colormaps" ? "收起渐变" : "全部渐变"}
            </button>
            <button
              type="button"
              className={`btn dock-action-btn ${fs.atlasPanelMode === "custom-colormap" ? "btn-primary" : "btn-soft"}`}
              onClick={() => togglePanel("custom-colormap")}
            >
              <Icon name="plus" size={12} /> 自定义渐变
            </button>
          </div>
        </div>
        </div>

        {/* Section 3: Category filter pills + search input (merged inside the same unified dock card) */}
        {filterBar && (
          <div className="atlas-dock-section atlas-dock-filter-section" id="atlas-filter-box">
            {filterBar}
          </div>
        )}
      </div>

      {/* Floating Drawer 1: All 232+ Scientific Palettes (1-4 rows resizable) */}
      {fs.atlasPanelMode === "palettes" && (
        <div className="palette-library-drawer resizable" id="atlas-pal-drawer">
          <div className="pal-filter-bar">
            <input
              type="text"
              className="input"
              placeholder="搜索色板名、来源或编号..."
              value={palSearch}
              onChange={(e) => setPalSearch(e.target.value)}
              style={{ width: 220 }}
            />
            <select className="select" value={palSource} onChange={(e) => setPalSource(e.target.value)}>
              <option value="all">全部来源 ({fs.allPalettes.length})</option>
              <option value="custom">我的自定义 ({fs.customPalettes.length})</option>
              <option value="curated">精选置顶 (12)</option>
              <option value="journal">顶刊精选 (177)</option>
              <option value="ggsci">ggsci (28)</option>
              <option value="grdevices">grDevices (15)</option>
            </select>
            <select className="select" value={palCount} onChange={(e) => setPalCount(e.target.value)}>
              <option value="all">全部色数</option>
              <option value="2-4">2–4 色</option>
              <option value="5-6">5–6 色</option>
              <option value="7-8">7–8 色</option>
              <option value="9+">9 色以上</option>
            </select>
            <button
              type="button"
              className={`btn btn-sm${onlyFav ? " btn-soft" : ""}`}
              onClick={() => setOnlyFav((v) => !v)}
            >
              <Icon name="star-filled" size={12} /> 仅收藏 ({fs.favoritePalettes.length})
            </button>
            <button
              type="button"
              className="btn btn-xs btn-ghost"
              style={{ marginLeft: "auto" }}
              onClick={() => fs.setAtlasPanelMode(null)}
            >
              <Icon name="x" size={12} /> 收起
            </button>
          </div>

          <div className="pal-grid" ref={gridRef} style={{ height: gh }}>
            {filteredPalettes.length === 0 ? (
              <div className="muted" style={{ padding: 18, textAlign: "center", gridColumn: "1 / -1" }}>
                未找到匹配的色板，请尝试放宽筛选条件。
              </div>
            ) : (
              filteredPalettes.map((p) => {
                const isFav = fs.favoritePalettes.includes(p.id);
                const dispName = fs.getPaletteName(p);
                return (
                  <div
                    key={p.id}
                    className={`pal-lib-item${fs.activePaletteId === p.id ? " active" : ""}`}
                    onClick={() => {
                      fs.selectPalette(p.id);
                      setPalSelectedInBar(true);
                    }}
                  >
                    <div className="pal-lib-head">
                      <strong className="truncate" title={dispName}>
                        {dispName}
                      </strong>
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 4, flexShrink: 0 }}>
                        <span className="muted" style={{ fontSize: 10 }}>
                          {sourceLabelOf(p.source)}·{p.colors.length}色
                        </span>
                        <button
                          type="button"
                          className="pal-pill-mini"
                          title="重命名色板"
                          style={{ opacity: 0.8 }}
                          onClick={(e) => {
                            e.stopPropagation();
                            handleRename(dispName, (v) => fs.renamePalette(p.id, v));
                          }}
                        >
                          <Icon name="pencil" size={12} />
                        </button>
                        <button
                          type="button"
                          className="pal-pill-mini"
                          title={isFav ? "取消收藏" : "收藏到顶部栏"}
                          style={{ opacity: 1, fontSize: 13, color: isFav ? "#D97706" : "var(--text-muted)" }}
                          onClick={(e) => {
                            e.stopPropagation();
                            fs.toggleFavoritePalette(p.id);
                          }}
                        >
                          <Icon name={isFav ? "star-filled" : "star"} size={13} />
                        </button>
                      </span>
                    </div>
                    <div className="pal-bar">
                      {p.colors.slice(0, 12).map((hex, i) => (
                        <span key={i} style={{ background: hex }} />
                      ))}
                    </div>
                  </div>
                );
              })
            )}
          </div>
          <div
            className={`drawer-resize-handle${resizingDrawer ? " dragging" : ""}`}
            onPointerDown={startDrawerResize}
            title="上下拖动调整显示行数（1–4 行）"
          />
        </div>
      )}

      {/* Floating Drawer 2: All 25+ Colormaps (1-4 rows resizable) */}
      {fs.atlasPanelMode === "colormaps" && (
        <div className="palette-library-drawer resizable" id="atlas-all-cmap-panel">
          <div className="pal-filter-bar">
            <input
              type="text"
              className="input"
              placeholder="搜索渐变色带名（如 parula / coolwarm / viridis）..."
              value={cmapSearch}
              onChange={(e) => setCmapSearch(e.target.value)}
              style={{ width: 260 }}
            />
            <select
              className="select"
              value={cmapFilter}
              onChange={(e) => setCmapFilter(e.target.value as "all" | "sequential" | "diverging" | "custom")}
            >
              <option value="all">全部类型 ({fs.allColormaps.length})</option>
              <option value="sequential">连续渐变 (Sequential)</option>
              <option value="diverging">发散渐变 (Diverging)</option>
              <option value="custom">我的自定义 ({fs.customColormaps.length})</option>
            </select>
            <button
              type="button"
              className="btn btn-xs btn-ghost"
              style={{ marginLeft: "auto" }}
              onClick={() => fs.setAtlasPanelMode(null)}
            >
              <Icon name="x" size={12} /> 收起
            </button>
          </div>

          <div className="pal-grid" ref={gridRef} style={{ height: gh }}>
            {filteredColormaps.length === 0 ? (
              <div className="muted" style={{ padding: 18, textAlign: "center", gridColumn: "1 / -1" }}>
                未找到匹配的渐变色带
              </div>
            ) : (
              filteredColormaps.map((cm) => {
                const isFav = fs.favoriteColormaps.includes(cm.id);
                const dispName = fs.getColormapName(cm);
                return (
                  <div
                    key={cm.id}
                    className={`pal-lib-item${fs.activeCmapId === cm.id ? " active" : ""}`}
                    onClick={() => {
                      fs.selectColormap(cm.id);
                      setCmapSelectedInBar(true);
                    }}
                  >
                    <div className="pal-lib-head">
                      <strong className="truncate">{dispName}</strong>
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 4, flexShrink: 0 }}>
                        <span className="muted" style={{ fontSize: 10 }}>
                          {cm.kind === "diverging" ? "发散" : "连续"}
                        </span>
                        <button
                          type="button"
                          className="pal-pill-mini"
                          title="重命名渐变"
                          style={{ opacity: 0.8 }}
                          onClick={(e) => {
                            e.stopPropagation();
                            handleRename(dispName, (v) => fs.renameColormap(cm.id, v));
                          }}
                        >
                          <Icon name="pencil" size={12} />
                        </button>
                        <button
                          type="button"
                          className="pal-pill-mini"
                          title={isFav ? "取消收藏" : "收藏到顶部栏"}
                          style={{ opacity: 1, fontSize: 13, color: isFav ? "#D97706" : "var(--text-muted)" }}
                          onClick={(e) => {
                            e.stopPropagation();
                            fs.toggleFavoriteColormap(cm.id);
                          }}
                        >
                          <Icon name={isFav ? "star-filled" : "star"} size={13} />
                        </button>
                      </span>
                    </div>
                    <div
                      style={{
                        height: 14,
                        borderRadius: 5,
                        background: gradCss(cm.stops),
                        border: "1px solid rgba(0,0,0,0.08)",
                      }}
                    />
                  </div>
                );
              })
            )}
          </div>
          <div
            className={`drawer-resize-handle${resizingDrawer ? " dragging" : ""}`}
            onPointerDown={startDrawerResize}
            title="上下拖动调整显示行数（1–4 行）"
          />
        </div>
      )}

      {/* Floating Drawer 3: Compact Custom Palette Builder (1-row height ~120px, instant live recolor) */}
      {fs.atlasPanelMode === "custom-palette" && (
        <div className="palette-library-drawer compact-custom" id="atlas-custom-pal-panel">
          <div className="custom-builder-grid">
            <div style={{ display: "flex", flexDirection: "column", gap: 6, minWidth: 0 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                <label style={{ display: "inline-flex", alignItems: "center", gap: 4, fontSize: 11.5 }}>
                  <span className="muted">选色：</span>
                  <input
                    type="color"
                    className="swatch-color-input"
                    value={custPalPick}
                    onChange={(e) => setCustPalPick(e.target.value.toUpperCase())}
                    style={{ width: 22, height: 22 }}
                  />
                </label>
                <button
                  type="button"
                  className="btn btn-xs btn-soft"
                  onClick={() => {
                    if (fs.customColors.length >= 16) return;
                    const next = [...fs.customColors, custPalPick];
                    fs.setCustomColorsLive(next);
                    setCustHexInput(next.join(", "));
                  }}
                >
                  <Icon name="plus" size={12} /> 追加
                </button>
                <button
                  type="button"
                  className="btn btn-xs"
                  title="重置回当前原色板并清零透明度"
                  onClick={() => {
                    fs.resetCustomPalette();
                    setCustHexInput(fs.findPalette(fs.lastRealPaletteId).colors.join(", "));
                  }}
                >
                  重置
                </button>
                <label style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 11.5, marginLeft: "auto" }}>
                  <span className="muted">透明度：</span>
                  <input
                    type="range"
                    min={0}
                    max={80}
                    step={1}
                    value={fs.customAlpha}
                    onChange={(e) => fs.setCustomAlphaLive(Number(e.target.value))}
                    style={{ width: 92 }}
                  />
                  <span className="mono" style={{ width: 30, textAlign: "right" }}>
                    {fs.customAlpha}%
                  </span>
                </label>
              </div>

              <input
                type="text"
                className="input mono"
                style={{ height: 26, fontSize: 11, padding: "0 8px" }}
                placeholder="输入或粘贴 HEX 码（逗号/空格/分号分隔，最多 16 色）..."
                value={custHexInput}
                onChange={(e) => {
                  const val = e.target.value;
                  setCustHexInput(val);
                  const parsed = parseHexList(val);
                  if (parsed.length >= 2) fs.setCustomColorsLive(parsed);
                }}
              />

              <div className="custom-swatches-bar">
                {fs.customColors.map((h, i) => (
                  <span key={i} className="custom-swatch-chip">
                    <input
                      type="color"
                      className="swatch-color-input"
                      value={h.length === 7 ? h : "#1E4E79"}
                      style={{ opacity: Number(((100 - fs.customAlpha) / 100).toFixed(2)) }}
                      onChange={(e) => {
                        const next = [...fs.customColors];
                        next[i] = e.target.value.toUpperCase();
                        fs.setCustomColorsLive(next);
                        setCustHexInput(next.join(", "));
                      }}
                    />
                    <span className="mono">{h}</span>
                    {fs.customColors.length > 2 && (
                      <button
                        type="button"
                        className="pal-pill-mini danger"
                        title="移除此色"
                        style={{ opacity: 0.9 }}
                        onClick={() => {
                          const next = fs.customColors.filter((_, idx) => idx !== i);
                          fs.setCustomColorsLive(next);
                          setCustHexInput(next.join(", "));
                        }}
                      >
                        <Icon name="x" size={12} />
                      </button>
                    )}
                  </span>
                ))}
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 6, justifyContent: "space-between", minWidth: 0 }}>
              <table className="custom-meta-table">
                <tbody>
                  <tr>
                    <td style={{ width: 48 }} className="muted">
                      颜色数
                    </td>
                    <td>
                      <strong>{fs.customColors.length} 色</strong>
                    </td>
                  </tr>
                  <tr>
                    <td className="muted">HEX</td>
                    <td className="mono" title={hexOutPal}>
                      {hexOutPal || "—"}
                    </td>
                  </tr>
                  <tr>
                    <td className="muted">RGB</td>
                    <td className="mono" title={rgbOutPal}>
                      {rgbOutPal || "—"}
                    </td>
                  </tr>
                </tbody>
              </table>
              <div style={{ display: "flex", gap: 5, alignItems: "center" }}>
                <input
                  type="text"
                  className="input"
                  style={{ flex: 1, minWidth: 0, height: 27, fontSize: 11.5, padding: "0 8px" }}
                  placeholder="输入模板名称（如：论文主视觉蓝绿）"
                  value={custPalName}
                  onChange={(e) => setCustPalName(e.target.value)}
                />
                <button
                  type="button"
                  className="btn btn-xs btn-primary"
                  style={{ height: 27 }}
                  onClick={() => {
                    fs.saveCustomPalette(custPalName, fs.customColors, fs.customAlpha);
                    setCustPalName("");
                  }}
                >
                  保存并收藏
                </button>
                <button
                  type="button"
                  className="btn btn-xs btn-ghost"
                  title="收起"
                  style={{ height: 27 }}
                  onClick={() => fs.setAtlasPanelMode(null)}
                >
                  <Icon name="x" size={12} />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Floating Drawer 4: Compact Symmetric Custom Colormap Builder (instant live recolor) */}
      {fs.atlasPanelMode === "custom-colormap" && (
        <div className="palette-library-drawer compact-custom" id="atlas-custom-cmap-panel">
          <div className="custom-builder-grid">
            <div style={{ display: "flex", flexDirection: "column", gap: 6, minWidth: 0 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                <label style={{ display: "inline-flex", alignItems: "center", gap: 4, fontSize: 11.5 }}>
                  <span className="muted">选色：</span>
                  <input
                    type="color"
                    className="swatch-color-input"
                    value={custCmPick}
                    onChange={(e) => setCustCmPick(e.target.value.toUpperCase())}
                    style={{ width: 22, height: 22 }}
                  />
                </label>
                <button
                  type="button"
                  className="btn btn-xs btn-soft"
                  disabled={fs.customCmapStops.length >= 8}
                  onClick={() => {
                    if (fs.customCmapStops.length >= 8) return;
                    fs.setCustomCmapLive([...fs.customCmapStops, custCmPick], fs.customCmapKind);
                  }}
                >
                  <Icon name="plus" size={12} /> 追加
                </button>
                <button
                  type="button"
                  className="btn btn-xs"
                  title="重置回当前原渐变色带"
                  onClick={() => {
                    fs.resetCustomColormap();
                    setCustCmName("");
                  }}
                >
                  重置
                </button>
                <select
                  className="select"
                  style={{ width: 136, height: 24, lineHeight: "22px", padding: "0 7px", fontSize: 11, marginLeft: "auto" }}
                  value={fs.customCmapKind}
                  onChange={(e) => fs.setCustomCmapLive(fs.customCmapStops, e.target.value as "sequential" | "diverging")}
                >
                  <option value="sequential">连续渐变</option>
                  <option value="diverging">发散渐变（带中点）</option>
                </select>
              </div>

              <div
                style={{
                  height: 26,
                  borderRadius: 7,
                  background: gradCss(fs.customCmapStops),
                  border: "1px solid rgba(0,0,0,0.12)",
                  boxShadow: "inset 0 1px 2px rgba(0,0,0,0.08)",
                }}
              />

              <div className="custom-swatches-bar">
                {fs.customCmapStops.map((h, i) => (
                  <span key={i} className="custom-swatch-chip">
                    <input
                      type="color"
                      className="swatch-color-input"
                      value={h.length === 7 ? h : "#2166AC"}
                      onChange={(e) => {
                        const next = [...fs.customCmapStops];
                        next[i] = e.target.value.toUpperCase();
                        fs.setCustomCmapLive(next, fs.customCmapKind);
                      }}
                    />
                    <span className="mono">{h}</span>
                    {fs.customCmapStops.length > 2 && (
                      <button
                        type="button"
                        className="pal-pill-mini danger"
                        title="移除此色标"
                        style={{ opacity: 0.9 }}
                        onClick={() => {
                          const next = fs.customCmapStops.filter((_, idx) => idx !== i);
                          fs.setCustomCmapLive(next, fs.customCmapKind);
                        }}
                      >
                        <Icon name="x" size={12} />
                      </button>
                    )}
                  </span>
                ))}
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 6, justifyContent: "space-between", minWidth: 0 }}>
              <table className="custom-meta-table">
                <tbody>
                  <tr>
                    <td style={{ width: 48 }} className="muted">
                      色标数
                    </td>
                    <td>
                      <strong>{fs.customCmapStops.length} 色</strong>
                    </td>
                  </tr>
                  <tr>
                    <td className="muted">HEX</td>
                    <td className="mono" title={hexOutCm}>
                      {hexOutCm || "—"}
                    </td>
                  </tr>
                  <tr>
                    <td className="muted">RGB</td>
                    <td className="mono" title={rgbOutCm}>
                      {rgbOutCm || "—"}
                    </td>
                  </tr>
                </tbody>
              </table>
              <div style={{ display: "flex", gap: 5, alignItems: "center" }}>
                <input
                  type="text"
                  className="input"
                  style={{ flex: 1, minWidth: 0, height: 27, fontSize: 11.5, padding: "0 8px" }}
                  placeholder="输入渐变名称（如：蓝白红论文热图）"
                  value={custCmName}
                  onChange={(e) => setCustCmName(e.target.value)}
                />
                <button
                  type="button"
                  className="btn btn-xs btn-primary"
                  style={{ height: 27 }}
                  onClick={() => {
                    fs.saveCustomColormap(custCmName, fs.customCmapKind, fs.customCmapStops);
                    setCustCmName("");
                  }}
                >
                  保存并收藏
                </button>
                <button
                  type="button"
                  className="btn btn-xs btn-ghost"
                  title="收起"
                  style={{ height: 27 }}
                  onClick={() => fs.setAtlasPanelMode(null)}
                >
                  <Icon name="x" size={12} />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
