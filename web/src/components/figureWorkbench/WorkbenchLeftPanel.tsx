/* Workbench left panel matching prototype 1:1: 图工作区 | 图层 | 组件 (blocks + 72 labeled icons) + palette footer. */

import React, { useMemo, useState } from "react";
import { ChartSvgStage } from "../atlas/TemplateVectorStage";
import { renderChartSvg } from "../../lib/figures/chartSvg";
import { renderIconSvg, renderSceneToSvg } from "../../lib/figures/flowchartSvg";
import { deriveWorkbenchItemTokens } from "../../lib/figures/paletteEngine";
import { useFigureStudio } from "../../state/FigureStudioContext";
import type { HtmlDomElementInfo, SciChartCatalogItem, SciIconDef, ScientificColormap, ScientificPalette, WorkbenchItemState } from "../../types/figures";
import type { WbSelection } from "./WorkbenchCanvas";
import { Icon } from "../common/Icon";

const WsItemThumb = React.memo(function WsItemThumb({
  item,
  pal,
  cm,
  charts,
  iconMap,
}: {
  item: WorkbenchItemState;
  pal: ScientificPalette;
  cm: ScientificColormap;
  charts: SciChartCatalogItem[];
  iconMap: Map<string, SciIconDef>;
}) {
  const tok = useMemo(
    () => deriveWorkbenchItemTokens(item, pal, cm),
    [item, pal, cm],
  );
  const matchedChart = useMemo(() => charts.find((c) => c.id === item.chartId) || charts[0], [charts, item.chartId]);
  const useRealChartSvg = item.mode === "data" && !item.previewUrl && Boolean(matchedChart?.svg_file);

  const thumbSvg = useMemo(() => {
    if ((item.mode === "data" || item.mode === "html_live") && item.previewUrl) return "";
    if (useRealChartSvg || item.mode === "html_live") return "";
    if (item.mode === "scene" && item.scene) {
      return renderSceneToSvg(item.scene, tok, {
        useCssVars: false,
        iconMap,
        markerPrefix: `th_${item.key.replace(/[^a-zA-Z0-9]/g, "")}`,
      });
    }
    return matchedChart ? renderChartSvg(matchedChart, tok, item.styleOpts || {}) : "";
  }, [item.mode, item.previewUrl, item.scene, item.key, item.styleOpts, tok, matchedChart, useRealChartSvg, iconMap]);

  if ((item.mode === "data" || item.mode === "html_live") && item.previewUrl) {
    return <img src={item.previewUrl} alt={item.title} loading="lazy" />;
  }
  if (useRealChartSvg && matchedChart) {
    return <ChartSvgStage chartId={matchedChart.id} tokens={tok} />;
  }
  if (item.mode === "html_live") {
    return (
      <div style={{ width: "100%", height: "100%", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 10.5, color: "#64748b", background: "#f8fafc" }}>
        精绘矢量 HTML
      </div>
    );
  }
  return <div style={{ width: "100%", height: "100%" }} dangerouslySetInnerHTML={{ __html: thumbSvg }} />;
});

interface Props {
  collapsed: boolean;
  selection: WbSelection;
  onSelect: (sel: WbSelection) => void;
  onDeleteLayer: (kind: "node" | "group" | "edge" | "annotation", id: string) => void;
  onBeforeSwitch?: () => void;
  htmlDomElements?: HtmlDomElementInfo[];
  selectedHtmlEid?: string | null;
  onSelectHtmlDom?: (eid: string | null) => void;
  onToggleHtmlDomHidden?: (eid: string) => void;
  onDeleteHtmlDom?: (eid: string) => void;
  onAddNode: (kind: "rect" | "card" | "pill" | "diamond" | "cylinder" | "formula", iconId?: string) => void;
  onAddGroup: (dashed: boolean) => void;
  onAddOverlay: (kind: "badge" | "formula" | "highlight" | "bracket") => void;
  onAddPresetOverlay: (preset: "peak" | "sig" | "zone") => void;
  onApplyIcon: (iconId: string) => void;
  palPopoverOpen: boolean;
  onTogglePalPopover: () => void;
}

const COMP_SVGS = {
  rect: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="6" width="18" height="12" rx="3"/></svg>',
  card: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3 9.5h18" stroke-width="2.6"/></svg>',
  pill: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="7" width="18" height="10" rx="5"/></svg>',
  diamond: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><polygon points="12 4 21 12 12 20 3 12 12 4"/></svg>',
  cylinder: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><ellipse cx="12" cy="6" rx="7" ry="2.8"/><path d="M5 6v12c0 1.55 3.13 2.8 7 2.8s7-1.25 7-2.8V6"/></svg>',
  formula: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M18 5H6l6 7-6 7h12"/></svg>',
  groupSolid: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="15" rx="2.5"/><path d="M6 5V3h6v2"/></svg>',
  groupDash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-dasharray="3.5 2.5"><rect x="3" y="5" width="18" height="15" rx="2.5"/></svg>',
  badge: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="6" width="18" height="12" rx="3"/><path d="M7 12h10"/></svg>',
  highlight: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-dasharray="3 2.5"><rect x="4" y="5" width="16" height="14" rx="2"/></svg>',
  bracket: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 16v-6h16v6M12 6h.01"/></svg>',
};

function slotSolid(role: string | undefined, slots: Array<{ solid: string }>): string {
  const m = /^slot-([1-6])$/.exec(String(role || "slot-1"));
  const idx = m ? Math.max(0, Math.min(5, Number(m[1]) - 1)) : 0;
  return (slots[idx] || slots[0])?.solid || "#1D4E89";
}

export const WorkbenchLeftPanel = React.memo(function WorkbenchLeftPanel({
  collapsed,
  selection,
  onSelect,
  onDeleteLayer,
  onBeforeSwitch,
  htmlDomElements = [],
  selectedHtmlEid = null,
  onSelectHtmlDom,
  onToggleHtmlDomHidden,
  onDeleteHtmlDom,
  onAddNode,
  onAddGroup,
  onAddOverlay,
  onAddPresetOverlay,
  onApplyIcon,
  palPopoverOpen,
  onTogglePalPopover,
}: Props) {
  const fs = useFigureStudio();
  const [tab, setTab] = useState<"workspace" | "layers" | "components">("workspace");
  const [wsSearch, setWsSearch] = useState("");
  const [layerSearch, setLayerSearch] = useState("");
  const [iconCat, setIconCat] = useState("全部");
  const [iconSearch, setIconSearch] = useState("");

  const active = fs.activeWbItem;
  const activePal = fs.findPalette(active?.paletteId || fs.activePaletteId);
  const activeCm = fs.findColormap(active?.cmapId || fs.activeCmapId);
  const activeTokens = useMemo(
    () => deriveWorkbenchItemTokens(active, activePal, activeCm),
    [active, activePal, activeCm],
  );

  const groupedWs = useMemo(() => {
    const q = wsSearch.trim().toLowerCase();
    const list = fs.wbItems.filter((it) => {
      const grp = it.sourceFigId ? "论文配图" : "工作台草稿";
      return !q || `${it.title} ${grp}`.toLowerCase().includes(q);
    });
    const paper = list.filter((it) => Boolean(it.sourceFigId));
    const drafts = list.filter((it) => !it.sourceFigId);
    const out: Array<{ label: string; items: typeof list }> = [];
    if (paper.length) out.push({ label: "当前作品论文配图", items: paper });
    if (drafts.length) out.push({ label: "工作台本地草稿", items: drafts });
    return out;
  }, [fs.wbItems, wsSearch]);

  const filteredIcons = useMemo(() => {
    const q = iconSearch.trim().toLowerCase();
    return fs.icons.filter((ic) => {
      if (iconCat !== "全部" && ic.cat !== iconCat) return false;
      if (q && !`${ic.name} ${ic.id} ${ic.cat}`.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [fs.icons, iconCat, iconSearch]);

  const lq = layerSearch.trim().toLowerCase();
  const matchLayer = (txt: string) => !lq || txt.toLowerCase().includes(lq);

  return (
    <aside className={`wb-left${collapsed ? " collapsed" : ""}`}>
      <div className="wb-panel-tabs">
        <button type="button" className={`wb-panel-tab${tab === "workspace" ? " active" : ""}`} onClick={() => setTab("workspace")}>
          图工作区 ({fs.wbItems.length})
        </button>
        <button type="button" className={`wb-panel-tab${tab === "layers" ? " active" : ""}`} onClick={() => setTab("layers")}>
          图层
        </button>
        <button type="button" className={`wb-panel-tab${tab === "components" ? " active" : ""}`} onClick={() => setTab("components")}>
          组件
        </button>
      </div>

      <div className="wb-left-body" id="wb-left-body">
        {tab === "workspace" && (
          <>
            <div className="wb-ws-actions">
              <button
                type="button"
                className="btn btn-xs btn-soft"
                onClick={() => {
                  onBeforeSwitch?.();
                  fs.createBlankFlowchartDraft();
                }}
              >
                <Icon name="plus" size={12} /> 空白流程图
              </button>
              <button
                type="button"
                className="btn btn-xs btn-soft"
                onClick={() => {
                  onBeforeSwitch?.();
                  fs.createDataChartDraft();
                }}
              >
                <Icon name="plus" size={12} /> 数据图
              </button>
            </div>

            <input
              type="text"
              className="wb-search-pill"
              placeholder={`筛选图工作区 (${fs.wbItems.length} 张)...`}
              value={wsSearch}
              onChange={(e) => setWsSearch(e.target.value)}
            />

            {groupedWs.length === 0 ? (
              <div className="muted" style={{ fontSize: 11.5, padding: 12, textAlign: "center" }}>
                未找到匹配图纸
              </div>
            ) : (
              groupedWs.map((grp) => (
                <div key={grp.label} style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  <div className="layer-group-title">
                    <span>{grp.label}</span>
                    <span>{grp.items.length}</span>
                  </div>
                  {grp.items.map((it) => {
                    const isCur = it.key === (active?.key || fs.activeWbKey);
                    const pal = fs.findPalette(it.paletteId || fs.activePaletteId);
                    const cm = fs.findColormap(it.cmapId || fs.activeCmapId);
                    return (
                      <div
                        key={it.key}
                        className={`wb-ws-card${isCur ? " active" : ""}`}
                        onClick={() => {
                          onBeforeSwitch?.();
                          fs.switchWorkbenchItem(it.key);
                        }}
                      >
                        <div className="wb-ws-thumb">
                          <WsItemThumb item={it} pal={pal} cm={cm} charts={fs.charts} iconMap={fs.iconMap} />
                        </div>
                        <div className="wb-ws-meta">
                          <span
                            className={`badge ${it.mode === "data" ? "badge-green" : "badge-brand"}`}
                            style={{ fontSize: 9.5, padding: "1px 5px" }}
                          >
                            {it.mode === "html_live" ? "精绘" : it.mode === "scene" ? "流程" : "数据"}
                          </span>
                          <span className="wb-ws-title truncate" title={it.title}>
                            {it.title}
                          </span>
                        </div>
                        <div className="wb-ws-sub">
                          <span>
                            {isCur
                              ? "编辑中"
                              : it.dirty
                                ? "有未回写修改"
                                : it.key.startsWith("draft:")
                                  ? "本地草稿"
                                  : "已归档"}
                          </span>
                          <span className="wb-ws-ops">
                            <button
                              type="button"
                              className="layer-mini-btn"
                              title="复制一份"
                              onClick={(e) => {
                                e.stopPropagation();
                                onBeforeSwitch?.();
                                fs.duplicateWorkbenchItem(it.key);
                              }}
                            >
                              <Icon name="copy" size={12} />
                            </button>
                            {it.key.startsWith("draft:") && (
                              <button
                                type="button"
                                className="layer-mini-btn"
                                title="移除草稿"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  fs.removeWorkbenchDraft(it.key);
                                }}
                              >
                                <Icon name="x" size={12} />
                              </button>
                            )}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ))
            )}
          </>
        )}

        {tab === "layers" && active && (
          <>
            {active.mode === "html_live" ? (
              (() => {
                const editable = htmlDomElements.filter((el) => !el.protected && matchLayer(`${el.label} ${el.text} ${el.kind}`));
                const protectedSvgs = htmlDomElements.filter((el) => el.protected && matchLayer(`${el.label} ${el.kind}`));
                return (
                  <>
                    <input
                      type="text"
                      className="wb-search-pill"
                      placeholder="搜索可编辑方框、文字或插画..."
                      value={layerSearch}
                      onChange={(e) => setLayerSearch(e.target.value)}
                    />
                    <div
                      className={`layer-item${!selectedHtmlEid && !selection ? " selected" : ""}`}
                      onClick={() => {
                        onSelect(null);
                        onSelectHtmlDom?.(null);
                      }}
                    >
                      <span><Icon name="palette" size={12} /> </span>
                      <span className="truncate">精绘全图概览（活 DOM 直编）</span>
                    </div>

                    <div className="layer-group-title">
                      <span>可编辑方框与文字</span>
                      <span>{editable.length}</span>
                    </div>
                    {editable.map((el) => (
                      <div
                        key={el.eid}
                        className={`layer-item${selectedHtmlEid === el.eid ? " selected" : ""}`}
                        onClick={() => {
                          onSelect(null);
                          onSelectHtmlDom?.(el.eid);
                        }}
                      >
                        <span>{el.kind === "card" ? <Icon name="square" size={12} /> : el.kind === "badge" ? <Icon name="tag" size={12} /> : el.kind === "formula" ? <Icon name="formula" size={12} /> : "T"}</span>
                        <span className="truncate" style={{ opacity: el.hidden ? 0.45 : 1 }}>
                          {el.label}
                        </span>
                        <span className="layer-item-actions">
                          <button
                            type="button"
                            className="layer-mini-btn"
                            title={el.hidden ? "显示" : "隐藏"}
                            onClick={(e) => {
                              e.stopPropagation();
                              onToggleHtmlDomHidden?.(el.eid);
                            }}
                          >
                            <Icon name={el.hidden ? "eye-off" : "eye"} size={12} />
                          </button>
                          <button
                            type="button"
                            className="layer-mini-btn"
                            title="删除"
                            onClick={(e) => {
                              e.stopPropagation();
                              onDeleteHtmlDom?.(el.eid);
                            }}
                          >
                            <Icon name="x" size={12} />
                          </button>
                        </span>
                      </div>
                    ))}

                    <div className="layer-group-title">
                      <span>受保护精绘插画（整块）</span>
                      <span>{protectedSvgs.length}</span>
                    </div>
                    {protectedSvgs.map((el) => (
                      <div
                        key={el.eid}
                        className={`layer-item${selectedHtmlEid === el.eid ? " selected" : ""}`}
                        onClick={() => {
                          onSelect(null);
                          onSelectHtmlDom?.(el.eid);
                        }}
                      >
                        <span><Icon name="lock" size={12} /> </span>
                        <span className="truncate" style={{ opacity: el.hidden ? 0.45 : 1 }}>
                          {el.label}
                        </span>
                        <span className="layer-item-actions">
                          <button
                            type="button"
                            className="layer-mini-btn"
                            title={el.hidden ? "显示" : "隐藏"}
                            onClick={(e) => {
                              e.stopPropagation();
                              onToggleHtmlDomHidden?.(el.eid);
                            }}
                          >
                            <Icon name={el.hidden ? "eye-off" : "eye"} size={12} />
                          </button>
                        </span>
                      </div>
                    ))}

                    {active.annotations.length > 0 && (
                      <>
                        <div className="layer-group-title">
                          <span>叠加标注层</span>
                          <span>{active.annotations.length}</span>
                        </div>
                        {active.annotations.map((ov) => (
                          <div
                            key={ov.id}
                            className={`layer-item${selection?.type === "annotation" && selection.id === ov.id ? " selected" : ""}`}
                            onClick={() => {
                              onSelectHtmlDom?.(null);
                              onSelect({ type: "annotation", id: ov.id });
                            }}
                          >
                            <span>{ov.kind === "highlight" ? <Icon name="square" size={12} /> : ov.kind === "bracket" ? <Icon name="bracket" size={12} /> : <Icon name="tag" size={12} />}</span>
                            <span className="truncate">{ov.text || "标注项"}</span>
                            <span className="layer-item-actions">
                              <button
                                type="button"
                                className="layer-mini-btn"
                                title="删除"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  onDeleteLayer("annotation", ov.id);
                                }}
                              >
                                <Icon name="x" size={12} />
                              </button>
                            </span>
                          </div>
                        ))}
                      </>
                    )}
                  </>
                );
              })()
            ) : active.mode === "data" ? (
              (() => {
                const editableSvg = active.svgContent
                  ? htmlDomElements.filter((el) => !el.protected && matchLayer(`${el.label} ${el.text} ${el.kind}`))
                  : [];
                const seriesSvg = active.svgContent
                  ? htmlDomElements.filter((el) => el.protected && matchLayer(`${el.label} ${el.kind}`))
                  : [];
                return (
                  <>
                    {active.svgContent && (
                      <input
                        type="text"
                        className="wb-search-pill"
                        placeholder="搜索文字标签、图例或数据系列..."
                        value={layerSearch}
                        onChange={(e) => setLayerSearch(e.target.value)}
                      />
                    )}
                    <div className="layer-group-title">
                      <span>画板图层</span>
                      <span className="badge badge-green">{active.svgContent ? "矢量直编 · 数值锁定" : "数据锁定"}</span>
                    </div>
                    <div
                      className={`layer-item${!selection && !selectedHtmlEid ? " selected" : ""}`}
                      title="点击回到数据图全局样式调参"
                      onClick={() => {
                        onSelect(null);
                        onSelectHtmlDom?.(null);
                      }}
                    >
                      <span><Icon name="chart" size={12} /> </span>
                      <span className="truncate">底层科研数据图（{active.title}）</span>
                    </div>

                    {active.svgContent && editableSvg.length > 0 && (
                      <>
                        <div className="layer-group-title">
                          <span>可编文字与图例</span>
                          <span>{editableSvg.length}</span>
                        </div>
                        {editableSvg.map((el) => (
                          <div
                            key={el.eid}
                            className={`layer-item${selectedHtmlEid === el.eid ? " selected" : ""}`}
                            onClick={() => {
                              onSelect(null);
                              onSelectHtmlDom?.(el.eid);
                            }}
                          >
                            <span>{el.kind === "card" ? <Icon name="card" size={12} /> : "T"}</span>
                            <span className="truncate" style={{ opacity: el.hidden ? 0.45 : 1 }}>
                              {el.label}
                            </span>
                            <span className="layer-item-actions">
                              <button
                                type="button"
                                className="layer-mini-btn"
                                title={el.hidden ? "显示" : "隐藏"}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  onToggleHtmlDomHidden?.(el.eid);
                                }}
                              >
                                <Icon name={el.hidden ? "eye-off" : "eye"} size={12} />
                              </button>
                            </span>
                          </div>
                        ))}
                      </>
                    )}

                    {active.svgContent && seriesSvg.length > 0 && (
                      <>
                        <div className="layer-group-title">
                          <span>数据系列（可独立调色）</span>
                          <span>{seriesSvg.length}</span>
                        </div>
                        {seriesSvg.map((el) => (
                          <div
                            key={el.eid}
                            className={`layer-item${selectedHtmlEid === el.eid ? " selected" : ""}`}
                            onClick={() => {
                              onSelect(null);
                              onSelectHtmlDom?.(el.eid);
                            }}
                          >
                            <span
                              style={{
                                width: 10,
                                height: 10,
                                borderRadius: 3,
                                background: el.color || "#1D4E89",
                                display: "inline-block",
                                flexShrink: 0,
                              }}
                            />
                            <span className="truncate" style={{ opacity: el.hidden ? 0.45 : 1 }}>
                              {el.label}
                            </span>
                            <span className="layer-item-actions">
                              <button
                                type="button"
                                className="layer-mini-btn"
                                title={el.hidden ? "显示" : "隐藏"}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  onToggleHtmlDomHidden?.(el.eid);
                                }}
                              >
                                <Icon name={el.hidden ? "eye-off" : "eye"} size={12} />
                              </button>
                            </span>
                          </div>
                        ))}
                      </>
                    )}

                    <div className="layer-group-title">
                      <span>顶层矢量标注</span>
                      <span>{active.annotations.length}</span>
                    </div>
                    {active.annotations.length === 0 ? (
                      <div className="muted" style={{ fontSize: 11.5, padding: 6 }}>
                        暂无批注，点击上方「组件」或工具栏添加。
                      </div>
                    ) : (
                      active.annotations.map((ov) => (
                        <div
                          key={ov.id}
                          className={`layer-item${selection?.type === "annotation" && selection.id === ov.id ? " selected" : ""}`}
                          onClick={() => {
                            onSelectHtmlDom?.(null);
                            onSelect({ type: "annotation", id: ov.id });
                          }}
                        >
                          <span>{ov.kind === "highlight" ? <Icon name="square" size={12} /> : ov.kind === "bracket" ? <Icon name="bracket" size={12} /> : <Icon name="tag" size={12} />}</span>
                          <span className="truncate">{ov.text || "标注项"}</span>
                          <span className="layer-item-actions">
                            <button
                              type="button"
                              className="layer-mini-btn"
                              title="删除"
                              onClick={(e) => {
                                e.stopPropagation();
                                onDeleteLayer("annotation", ov.id);
                              }}
                            >
                              <Icon name="x" size={12} />
                            </button>
                          </span>
                        </div>
                      ))
                    )}
                  </>
                );
              })()
            ) : (
              (() => {
                const sc = active.scene || { groups: [], nodes: [], edges: [] };
                const groups = sc.groups.filter((g) => matchLayer(`${g.label} ${g.id}`));
                const nodes = sc.nodes.filter((n) => matchLayer(`${n.label} ${n.secondary || ""} ${n.formula || ""}`));
                const edges = sc.edges.filter((e) => {
                  const a = sc.nodes.find((n) => n.id === e.from);
                  const b = sc.nodes.find((n) => n.id === e.to);
                  return matchLayer(`${e.label || ""} ${a?.label || ""} ${b?.label || ""}`);
                });
                return (
                  <>
                    <input
                      type="text"
                      className="wb-search-pill"
                      placeholder="搜索图层、节点或连线..."
                      value={layerSearch}
                      onChange={(e) => setLayerSearch(e.target.value)}
                    />
                    <div className={`layer-item${!selection ? " selected" : ""}`} onClick={() => onSelect(null)}>
                      <span><Icon name="square" size={12} /> </span>
                      <span className="truncate">画板全局设置</span>
                    </div>

                    <div className="layer-group-title">
                      <span>阶段分区框</span>
                      <span>{groups.length}</span>
                    </div>
                    {groups.map((g) => (
                      <div
                        key={g.id}
                        className={`layer-item${selection?.type === "group" && selection.id === g.id ? " selected" : ""}`}
                        onClick={() => onSelect({ type: "group", id: g.id })}
                      >
                        <span style={{ color: slotSolid(g.role, activeTokens.slots) }}><Icon name="square" size={12} /> </span>
                        <span className="truncate">{g.label || g.id}</span>
                        <span className="layer-item-actions">
                          <button
                            type="button"
                            className="layer-mini-btn"
                            title="删除"
                            onClick={(e) => {
                              e.stopPropagation();
                              onDeleteLayer("group", g.id);
                            }}
                          >
                            <Icon name="x" size={12} />
                          </button>
                        </span>
                      </div>
                    ))}

                    <div className="layer-group-title">
                      <span>模块节点</span>
                      <span>{nodes.length}</span>
                    </div>
                    {nodes.map((n) => (
                      <div
                        key={n.id}
                        className={`layer-item${selection?.type === "node" && selection.id === n.id ? " selected" : ""}`}
                        onClick={() => onSelect({ type: "node", id: n.id })}
                      >
                        <span
                          style={{
                            width: 8,
                            height: 8,
                            borderRadius: "50%",
                            background: slotSolid(n.role, activeTokens.slots),
                            flexShrink: 0,
                          }}
                        />
                        <span className="truncate">{n.label || n.id}</span>
                        <span className="layer-item-actions">
                          <button
                            type="button"
                            className="layer-mini-btn"
                            title="删除"
                            onClick={(e) => {
                              e.stopPropagation();
                              onDeleteLayer("node", n.id);
                            }}
                          >
                            <Icon name="x" size={12} />
                          </button>
                        </span>
                      </div>
                    ))}

                    <div className="layer-group-title">
                      <span>连接线</span>
                      <span>{edges.length}</span>
                    </div>
                    {edges.map((e) => {
                      const a = sc.nodes.find((n) => n.id === e.from);
                      const b = sc.nodes.find((n) => n.id === e.to);
                      const lbl = e.label ? `「${e.label}」` : `${(a?.label||"?").slice(0,4)}${(b?.label||"?").slice(0,4)}`;
                      return (
                        <div
                          key={e.id}
                          className={`layer-item${selection?.type === "edge" && selection.id === e.id ? " selected" : ""}`}
                          onClick={() => onSelect({ type: "edge", id: e.id })}
                        >
                          <span><Icon name="line" size={12} /> </span>
                          <span className="truncate">{lbl}</span>
                          <span className="layer-item-actions">
                            <button
                              type="button"
                              className="layer-mini-btn"
                              title="删除"
                              onClick={(ev) => {
                                ev.stopPropagation();
                                onDeleteLayer("edge", e.id);
                              }}
                            >
                              <Icon name="x" size={12} />
                            </button>
                          </span>
                        </div>
                      );
                    })}
                  </>
                );
              })()
            )}
          </>
        )}

        {tab === "components" && active && (
          <>
            {active.mode === "data" ? (
              <>
                <div className="layer-group-title">
                  <span>矢量批注组件</span>
                  <span className="badge badge-green">数据锁定</span>
                </div>
                <div className="comp-grid">
                  <button type="button" className="comp-btn" onClick={() => onAddOverlay("badge")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.badge }} />
                    <span>结论徽章</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddOverlay("formula")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.formula }} />
                    <span>公式注释</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddOverlay("highlight")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.highlight }} />
                    <span>高亮框选</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddOverlay("bracket")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.bracket }} />
                    <span>显著性括号</span>
                  </button>
                </div>

                <div className="layer-group-title" style={{ marginTop: 4 }}>
                  <span>快捷科研标注模板</span>
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                  <button type="button" className="btn btn-xs" style={{ justifyContent: "flex-start" }} onClick={() => onAddPresetOverlay("peak")}>
                    <Icon name="plus" size={12} /> 峰值削减 / 最优拐点徽章
                  </button>
                  <button type="button" className="btn btn-xs" style={{ justifyContent: "flex-start" }} onClick={() => onAddPresetOverlay("sig")}>
                    <Icon name="plus" size={12} /> 显著性差异标注 (p &lt; 0.001 ***)
                  </button>
                  <button type="button" className="btn btn-xs" style={{ justifyContent: "flex-start" }} onClick={() => onAddPresetOverlay("zone")}>
                    <Icon name="plus" size={12} /> 关键敏感性区间高亮框
                  </button>
                </div>
              </>
            ) : (
              <>
                <div className="layer-group-title">
                  <span>流程模块与容器</span>
                </div>
                <div className="comp-grid">
                  <button type="button" className="comp-btn" onClick={() => onAddNode("rect")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.rect }} />
                    <span>处理节点</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddNode("card")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.card }} />
                    <span>顶条卡片</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddNode("pill")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.pill }} />
                    <span>起止结论</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddNode("diamond")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.diamond }} />
                    <span>条件判断</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddNode("cylinder")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.cylinder }} />
                    <span>数据仓库</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddNode("formula")}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.formula }} />
                    <span>公式模块</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddGroup(false)}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.groupSolid }} />
                    <span>阶段分区</span>
                  </button>
                  <button type="button" className="comp-btn" onClick={() => onAddGroup(true)}>
                    <span dangerouslySetInnerHTML={{ __html: COMP_SVGS.groupDash }} />
                    <span>迭代虚框</span>
                  </button>
                </div>

                <div className="layer-group-title" style={{ marginTop: 6 }}>
                  <span>科研矢量图标 ({filteredIcons.length})</span>
                  <button
                    type="button"
                    className="layer-mini-btn"
                    title="清除当前选中节点的图标"
                    style={{ fontSize: 10.5 }}
                    onClick={() => onApplyIcon("")}
                  >
                    清除图标
                  </button>
                </div>
                <input
                  type="text"
                  className="wb-search-pill"
                  placeholder="搜图标名（数据库/神经/光伏）..."
                  value={iconSearch}
                  onChange={(e) => setIconSearch(e.target.value)}
                />
                <select
                  className="select"
                  value={iconCat}
                  onChange={(e) => setIconCat(e.target.value)}
                  style={{ width: "100%", fontSize: 11.5, height: 28 }}
                >
                  {["全部", ...fs.iconCategories].map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
                <div className="icon-card-grid">
                  {filteredIcons.map((ic) => (
                    <button
                      key={ic.id}
                      type="button"
                      className="icon-card-tile"
                      title={`${ic.name}（选中节点则嵌入，未选中则新建节点）`}
                      onClick={() => onApplyIcon(ic.id)}
                    >
                      <span dangerouslySetInnerHTML={{ __html: renderIconSvg(ic, 18, "currentColor") }} />
                      <span>{ic.name}</span>
                    </button>
                  ))}
                </div>
              </>
            )}
          </>
        )}
      </div>

      {/* Bottom Theme Palette Quick Switcher Trigger */}
      <div className="wb-left-foot">
        <button
          type="button"
          className="btn btn-sm"
          aria-expanded={palPopoverOpen}
          style={{ width: "100%", justifyContent: "space-between" }}
          onClick={(e) => {
            e.stopPropagation();
            onTogglePalPopover();
          }}
        >
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6, minWidth: 0 }}>
            <span className="pal-dots">
              {activeTokens.slots.slice(0, 4).map((s, i) => (
                <i key={i} style={{ background: s.solid }} />
              ))}
            </span>
            <span className="truncate">{fs.getPaletteName(activePal)}</span>
          </span>
          <span className="muted"><Icon name="chevron-down" className="disclosure-chevron" size={11} /></span>
        </button>
      </div>
    </aside>
  );
});
