/* Workbench right inspector matching prototype 1:1: 设计 (Word/PPT icons, pill inputs, swatches) | 智能. */

import { useMemo, useState } from "react";
import { deriveWorkbenchItemTokens } from "../../lib/figures/paletteEngine";
import { useFigureStudio } from "../../state/FigureStudioContext";
import type { HtmlDomElementInfo, SceneEdge, SceneGroup, SceneNode, WorkbenchItemState } from "../../types/figures";
import type { WbSelection } from "./WorkbenchCanvas";
import type { HtmlDomStylePatch } from "./WorkbenchHtmlLiveCanvas";
import { Icon } from "../common/Icon";

interface Props {
  collapsed: boolean;
  item: WorkbenchItemState;
  selection: WbSelection;
  onDeleteSelection: () => void;
  onEditingStylePulse: () => void;
  onApplySmartOp: (op: string) => void;
  canApplySmartOp: boolean;
  canRestyleChart: boolean;
  htmlDomSelection?: HtmlDomElementInfo | null;
  htmlDomCounts?: { editable: number; protected: number };
  onPatchHtmlDom?: (eid: string, patch: HtmlDomStylePatch, recordUndo?: boolean) => void;
  onResetHtmlDomTransform?: (eid: string) => void;
  onDeleteHtmlDom?: (eid: string) => void;
}

const FONTS = [
  { label: "Inter 无衬线", val: "sans" },
  { label: "Times 学术衬线", val: "serif" },
  { label: "JetBrains 等宽", val: "mono" },
];

/* Word / PowerPoint standard crisp SVG alignment & typography icons matching prototype 1:1 */
const FMT_SVGS = {
  alignLeft:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="3" x2="4" y2="21"/><rect x="7" y="6" width="12" height="4.2" rx="1" fill="currentColor" fill-opacity="0.18"/><rect x="7" y="13.8" width="7.5" height="4.2" rx="1" fill="currentColor" fill-opacity="0.18"/></svg>',
  alignHCenter:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="3" x2="12" y2="21"/><rect x="5" y="6" width="14" height="4.2" rx="1" fill="currentColor" fill-opacity="0.18"/><rect x="7.5" y="13.8" width="9" height="4.2" rx="1" fill="currentColor" fill-opacity="0.18"/></svg>',
  alignRight:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><line x1="20" y1="3" x2="20" y2="21"/><rect x="5" y="6" width="12" height="4.2" rx="1" fill="currentColor" fill-opacity="0.18"/><rect x="9.5" y="13.8" width="7.5" height="4.2" rx="1" fill="currentColor" fill-opacity="0.18"/></svg>',
  alignTop:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="4" x2="21" y2="4"/><rect x="6" y="7" width="4.2" height="12" rx="1" fill="currentColor" fill-opacity="0.18"/><rect x="13.8" y="7" width="4.2" height="7.5" rx="1" fill="currentColor" fill-opacity="0.18"/></svg>',
  alignVCenter:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="12" x2="21" y2="12"/><rect x="6" y="5" width="4.2" height="14" rx="1" fill="currentColor" fill-opacity="0.18"/><rect x="13.8" y="7.5" width="4.2" height="9" rx="1" fill="currentColor" fill-opacity="0.18"/></svg>',
  alignBottom:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="20" x2="21" y2="20"/><rect x="6" y="5" width="4.2" height="12" rx="1" fill="currentColor" fill-opacity="0.18"/><rect x="13.8" y="9.5" width="4.2" height="7.5" rx="1" fill="currentColor" fill-opacity="0.18"/></svg>',
  bold: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M7 5h6.5a3.5 3.5 0 0 1 0 7H7V5Z"/><path d="M7 12h7.5a3.5 3.5 0 0 1 0 7H7v-7Z"/></svg>',
  italic:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="15" y1="5" x2="9" y2="19"/><line x1="11" y1="5" x2="18" y2="5"/><line x1="6" y1="19" x2="13" y2="19"/></svg>',
  underline:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 5v7a5 5 0 0 0 10 0V5"/><line x1="5" y1="20" x2="19" y2="20"/></svg>',
  textLeft:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="10" x2="14" y2="10"/><line x1="4" y1="14" x2="18" y2="14"/><line x1="4" y1="18" x2="12" y2="18"/></svg>',
  textCenter:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="4" y1="6" x2="20" y2="6"/><line x1="7" y1="10" x2="17" y2="10"/><line x1="5" y1="14" x2="19" y2="14"/><line x1="8" y1="18" x2="16" y2="18"/></svg>',
  textRight:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="4" y1="6" x2="20" y2="6"/><line x1="10" y1="10" x2="20" y2="10"/><line x1="6" y1="14" x2="20" y2="14"/><line x1="12" y1="18" x2="20" y2="18"/></svg>',
};

function roleIndex(role?: string): number {
  const m = /^slot-([1-6])$/.exec(String(role || "slot-1"));
  return m ? Math.max(0, Math.min(5, Number(m[1]) - 1)) : 0;
}

export function WorkbenchInspector({
  collapsed,
  item,
  selection,
  onDeleteSelection,
  onEditingStylePulse,
  onApplySmartOp,
  canApplySmartOp,
  canRestyleChart,
  htmlDomSelection = null,
  htmlDomCounts,
  onPatchHtmlDom,
  onResetHtmlDomTransform,
  onDeleteHtmlDom,
}: Props) {
  const fs = useFigureStudio();
  const [rightTab, setRightTab] = useState<"design" | "smart">("design");

  const tokens = useMemo(() => {
    const pal = fs.findPalette(item.paletteId || fs.activePaletteId);
    const cm = fs.findColormap(item.cmapId || fs.activeCmapId);
    return deriveWorkbenchItemTokens(item, pal, cm);
  }, [fs, item]);

  const selNode: SceneNode | undefined =
    selection?.type === "node" ? item.scene?.nodes.find((n) => n.id === selection.id) : undefined;
  const selGroup: SceneGroup | undefined =
    selection?.type === "group" ? item.scene?.groups.find((g) => g.id === selection.id) : undefined;
  const selEdge: SceneEdge | undefined =
    selection?.type === "edge" ? item.scene?.edges.find((e) => e.id === selection.id) : undefined;
  const selAnn =
    selection?.type === "annotation" ? item.annotations.find((a) => a.id === selection.id) : undefined;

  const patchNode = (fn: (n: SceneNode) => void, recordUndo = true, styleEdit = false, undoGroup?: string) => {
    if (!selNode) return;
    if (styleEdit) onEditingStylePulse();
    fs.updateActiveWbItem((prev) => {
      const target = prev.scene?.nodes.find((x) => x.id === selNode.id);
      if (target) {
        target.style = target.style || {};
        fn(target);
      }
      return prev;
    }, recordUndo, undefined, undoGroup);
  };

  const alignNode = (mode: "left" | "hcenter" | "right" | "top" | "vcenter" | "bottom") => {
    if (!selNode || !item.scene) return;
    const cw = item.scene.canvas.w;
    const ch = item.scene.canvas.h;
    patchNode((n) => {
      if (mode === "left") n.x = 32;
      if (mode === "hcenter") n.x = Math.round((cw - n.w) / 2);
      if (mode === "right") n.x = Math.max(0, cw - n.w - 32);
      if (mode === "top") n.y = 32;
      if (mode === "vcenter") n.y = Math.round((ch - n.h) / 2);
      if (mode === "bottom") n.y = Math.max(0, ch - n.h - 32);
    }, true);
  };

  const activeChart = useMemo(
    () => fs.charts.find((c) => c.id === item.chartId) || fs.charts[0],
    [fs.charts, item.chartId],
  );
  const showSmart = canApplySmartOp && rightTab === "smart";
  const historyButton = item.sourceWorkId && item.sourceFigId ? (
    <button
      type="button"
      className="btn btn-sm btn-primary"
      onClick={() =>
        fs.openCandidatesModal({
          workId: item.sourceWorkId!,
          figId: item.sourceFigId!,
          title: item.title,
          paletteId: item.paletteId || fs.activePaletteId,
          kind: item.mode === "data" ? "experiment" : "first_figure",
        })
      }
    >
      <Icon name="archive" size={12} /> 查看历史绘图
    </button>
  ) : null;

  return (
    <aside className={`wb-right${collapsed ? " collapsed" : ""}`}>
      <div className="wb-panel-tabs">
        <button type="button" className={`wb-panel-tab${!showSmart ? " active" : ""}`} onClick={() => setRightTab("design")}>
          设计
        </button>
        {canApplySmartOp && (
          <button type="button" className={`wb-panel-tab${showSmart ? " active" : ""}`} onClick={() => setRightTab("smart")}>
            智能
          </button>
        )}
      </div>

      <div className="wb-right-body">
        <div className="insp-context" role="status">
          {selection ? "正在编辑" + ({ node: "节点", edge: "连线", group: "分区", annotation: "批注" } as Record<string, string>)[selection.type]
            : htmlDomSelection ? (
              htmlDomSelection.protected
                ? (item.mode === "data" ? "数据系列（几何锁定）· 可调整配色与显隐" : "受保护矢量插画组 · 可整体位移缩放")
                : "正在编辑" + ({ card: "卡片方框", badge: "标签徽章", formula: "数学公式", arrow: "连线箭头", text: "文字块", illustration: "插画元素" } as Record<string, string>)[htmlDomSelection.kind]
            )
            : item.mode === "data" ? "数据几何锁定 · 可调整样式与批注"
            : item.mode === "html_live" ? "插画组受保护 · 可选择文字与引线"
            : "未选对象 · 以下设置作用于画板"}
        </div>
        {!canApplySmartOp && historyButton && <div className="insp-section">{historyButton}</div>}
        {showSmart ? (
          <div className="insp-section">
            <div className="insp-title">
              <span>全局一键精修</span>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
              <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("serif")}>
                统一学术衬线体（Times / 宋体）
              </button>
              <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("sans")}>
                统一现代无衬线体（Inter / 黑体）
              </button>
              <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("bigger-font")}>
                全图字号放大 +1.5px
              </button>
              <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("smaller-font")}>
                全图字号微缩 -1px
              </button>
              {item.mode === "scene" ? (
                <>
                  <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("ortho-all")}>
                    全部连线改为正交折线
                  </button>
                  <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("curve-all")}>
                    全部连线改为平滑曲线
                  </button>
                  <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("straight-all")}>
                    全部连线改为直线
                  </button>
                </>
              ) : item.mode === "html_live" ? (
                <>
                  <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("mono")}>
                    统一等宽代码体（JetBrains Mono）
                  </button>
                  <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("reset-transforms")}>
                    <Icon name="undo" size={12} /> 复位全图元素位移与缩放
                  </button>
                </>
              ) : (
                <>
                  <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("thicker-line")}>
                    加粗数据曲线 (+0.6px)
                  </button>
                  <button type="button" className="btn btn-sm" onClick={() => onApplySmartOp("clean-grid")}>
                    切换极简无网格期刊风
                  </button>
                </>
              )}
              {historyButton}
            </div>
          </div>
        ) : (item.mode === "html_live" || (item.mode === "data" && Boolean(item.svgContent) && Boolean(htmlDomSelection))) && !selAnn ? (
          htmlDomSelection ? (
            htmlDomSelection.protected ? (
              item.mode === "data" ? (
                <>
                  <div className="insp-head-card">
                    <strong style={{ fontSize: 13 }} className="truncate">
                      <Icon name="trend" size={12} /> {htmlDomSelection.label || "数据系列"}
                    </strong>
                    <span className="badge badge-green">数值锁定</span>
                  </div>
                  <div className="insp-section">
                    <div className="muted" style={{ fontSize: 11.5, lineHeight: 1.55 }}>
                      数值几何坐标严格受保护，可直接切换单系列语义槽位或自定义颜色，点击右上角「<Icon name="check" size={12} /> 保存回写」即同步矢量 PDF 与 PNG。
                    </div>
                    <div className="insp-title">
                      <span>绑定色板语义槽位</span>
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 5 }}>
                      {tokens.slots.slice(0, 6).map((sl, idx) => (
                        <button
                          key={idx}
                          type="button"
                          title={`槽位 ${idx + 1}: ${sl.solid}`}
                          style={{
                            height: 24,
                            borderRadius: 6,
                            background: sl.solid,
                            border: "1.5px solid rgba(15,23,42,0.18)",
                            cursor: "pointer",
                          }}
                          onClick={() => {
                            onEditingStylePulse();
                            onPatchHtmlDom?.(htmlDomSelection.eid, { paletteSlot: idx + 1 }, true);
                          }}
                        />
                      ))}
                    </div>
                    <label className="color-pill-box" title="单系列自定义颜色">
                      <input
                        type="color"
                        value={htmlDomSelection.color || "#1D4E89"}
                        onPointerDown={() => onEditingStylePulse()}
                        onChange={(e) => {
                          onEditingStylePulse();
                          onPatchHtmlDom?.(htmlDomSelection.eid, { color: e.target.value.toUpperCase() });
                        }}
                      />
                      <span>系列色 {htmlDomSelection.color || "#1D4E89"}</span>
                    </label>
                    <button
                      type="button"
                      className="btn btn-xs"
                      onClick={() => onPatchHtmlDom?.(htmlDomSelection.eid, { hidden: !htmlDomSelection.hidden }, true)}
                    >
                      <><Icon name={htmlDomSelection.hidden ? "eye-off" : "eye"} size={12} /> {htmlDomSelection.hidden ? "显示该系列" : "临时隐藏该系列"}</>
                    </button>
                  </div>
                </>
              ) : (
              <>
                <div className="insp-head-card">
                  <strong style={{ fontSize: 13 }} className="truncate">
                    <Icon name="palette" size={12} /> 精绘矢量插画
                  </strong>
                  <span className="badge badge-brand">整块保护</span>
                </div>
                <div className="insp-section">
                  <div className="muted" style={{ fontSize: 11.5, lineHeight: 1.55 }}>
                    内部矢量路径已整块保护不拆散，保留完整画风；可整体微调位置、缩放比例，或通过左下角色板一键联动换色。
                  </div>
                  <div className="insp-grid-2">
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">ΔX</span>
                      <input
                        type="number"
                        value={Math.round(htmlDomSelection.dx)}
                        onChange={(e) => onPatchHtmlDom?.(htmlDomSelection.eid, { dx: Number(e.target.value) })}
                      />
                    </div>
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">ΔY</span>
                      <input
                        type="number"
                        value={Math.round(htmlDomSelection.dy)}
                        onChange={(e) => onPatchHtmlDom?.(htmlDomSelection.eid, { dy: Number(e.target.value) })}
                      />
                    </div>
                  </div>
                  <div className="insp-pill-input">
                    <span className="insp-pill-tag">缩放%</span>
                    <input
                      type="number"
                      min={50}
                      max={180}
                      step={5}
                      value={Math.round(htmlDomSelection.scale * 100)}
                      onChange={(e) =>
                        onPatchHtmlDom?.(htmlDomSelection.eid, {
                          scale: Math.max(0.5, Math.min(1.8, Number(e.target.value) / 100)),
                        })
                      }
                    />
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    <button
                      type="button"
                      className="btn btn-xs"
                      style={{ flex: 1 }}
                      onClick={() => onResetHtmlDomTransform?.(htmlDomSelection.eid)}
                    >
                      <Icon name="undo" size={12} /> 复位位移缩放
                    </button>
                    <button
                      type="button"
                      className="btn btn-xs btn-danger"
                      onClick={() => onDeleteHtmlDom?.(htmlDomSelection.eid)}
                    >
                      删除
                    </button>
                  </div>
                </div>
              </>
              )
            ) : (
              <>
                <div className="insp-head-card">
                  <strong style={{ fontSize: 13 }} className="truncate">
                    {htmlDomSelection.kind === "card"
                      ? <><Icon name="square" size={12} /> 卡片方框</>
                      : htmlDomSelection.kind === "badge"
                        ? <><Icon name="tag" size={12} /> 标签徽章</>
                        : htmlDomSelection.kind === "formula"
                          ? <><Icon name="formula" size={12} /> 数学公式</>
                          : <>T 文字块</>}
                  </strong>
                  <button
                    type="button"
                    className="btn btn-xs btn-danger"
                    onClick={() => onDeleteHtmlDom?.(htmlDomSelection.eid)}
                  >
                    <Icon name="trash" size={12} /> 删除
                  </button>
                </div>

                <div className="insp-section">
                  <div className="insp-title">
                    <span>位置偏移与缩放</span>
                    <button
                      type="button"
                      className="btn btn-xs btn-ghost"
                      onClick={() => onResetHtmlDomTransform?.(htmlDomSelection.eid)}
                    >
                      <Icon name="undo" size={12} /> 复位
                    </button>
                  </div>
                  <div className="insp-grid-2">
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">ΔX</span>
                      <input
                        type="number"
                        value={Math.round(htmlDomSelection.dx)}
                        onChange={(e) => onPatchHtmlDom?.(htmlDomSelection.eid, { dx: Number(e.target.value) })}
                      />
                    </div>
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">ΔY</span>
                      <input
                        type="number"
                        value={Math.round(htmlDomSelection.dy)}
                        onChange={(e) => onPatchHtmlDom?.(htmlDomSelection.eid, { dy: Number(e.target.value) })}
                      />
                    </div>
                  </div>
                </div>

                <div className="insp-section">
                  <div className="insp-title">
                    <span>文字与排版（也可画布双击直改）</span>
                  </div>
                  {htmlDomSelection.kind !== "card" && (
                    <input
                      className="input"
                      value={htmlDomSelection.text}
                      placeholder="文字内容"
                      onChange={(e) => onPatchHtmlDom?.(htmlDomSelection.eid, { text: e.target.value })}
                    />
                  )}
                  <div className="insp-grid-2">
                    <select
                      className="select"
                      value={htmlDomSelection.fontFamily}
                      onChange={(e) =>
                        onPatchHtmlDom?.(
                          htmlDomSelection.eid,
                          { fontFamily: e.target.value as "sans" | "serif" | "mono" },
                          true,
                        )
                      }
                    >
                      {FONTS.map((f) => (
                        <option key={f.val} value={f.val}>
                          {f.label}
                        </option>
                      ))}
                    </select>
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">字号</span>
                      <input
                        type="number"
                        min={9}
                        max={28}
                        step={0.5}
                        value={htmlDomSelection.fontSize}
                        onChange={(e) => onPatchHtmlDom?.(htmlDomSelection.eid, { fontSize: Number(e.target.value) })}
                      />
                    </div>
                  </div>
                  <div className="fmt-seg-bar">
                    <button
                      type="button"
                      className={`fmt-btn${htmlDomSelection.bold ? " active" : ""}`}
                      title="加粗"
                      onClick={() => onPatchHtmlDom?.(htmlDomSelection.eid, { bold: !htmlDomSelection.bold }, true)}
                      dangerouslySetInnerHTML={{ __html: FMT_SVGS.bold }}
                    />
                    <button
                      type="button"
                      className={`fmt-btn${htmlDomSelection.italic ? " active" : ""}`}
                      title="斜体"
                      onClick={() => onPatchHtmlDom?.(htmlDomSelection.eid, { italic: !htmlDomSelection.italic }, true)}
                      dangerouslySetInnerHTML={{ __html: FMT_SVGS.italic }}
                    />
                    {item.mode === "html_live" && (
                      <>
                        <button
                          type="button"
                          className={`fmt-btn${htmlDomSelection.underline ? " active" : ""}`}
                          title="下划线"
                          onClick={() =>
                            onPatchHtmlDom?.(htmlDomSelection.eid, { underline: !htmlDomSelection.underline }, true)
                          }
                          dangerouslySetInnerHTML={{ __html: FMT_SVGS.underline }}
                        />
                        <button
                          type="button"
                          className={`fmt-btn${htmlDomSelection.align === "left" ? " active" : ""}`}
                          title="左对齐"
                          onClick={() => onPatchHtmlDom?.(htmlDomSelection.eid, { align: "left" }, true)}
                          dangerouslySetInnerHTML={{ __html: FMT_SVGS.textLeft }}
                        />
                        <button
                          type="button"
                          className={`fmt-btn${htmlDomSelection.align === "center" ? " active" : ""}`}
                          title="居中对齐"
                          onClick={() => onPatchHtmlDom?.(htmlDomSelection.eid, { align: "center" }, true)}
                          dangerouslySetInnerHTML={{ __html: FMT_SVGS.textCenter }}
                        />
                        <button
                          type="button"
                          className={`fmt-btn${htmlDomSelection.align === "right" ? " active" : ""}`}
                          title="右对齐"
                          onClick={() => onPatchHtmlDom?.(htmlDomSelection.eid, { align: "right" }, true)}
                          dangerouslySetInnerHTML={{ __html: FMT_SVGS.textRight }}
                        />
                      </>
                    )}
                  </div>
                  <label className="color-pill-box" title="文字颜色">
                    <input
                      type="color"
                      value={htmlDomSelection.color || "#0F172A"}
                      onPointerDown={() => onEditingStylePulse()}
                      onChange={(e) => {
                        onEditingStylePulse();
                        onPatchHtmlDom?.(htmlDomSelection.eid, { color: e.target.value.toUpperCase() });
                      }}
                    />
                    <span>字色 {htmlDomSelection.color || "#0F172A"}</span>
                  </label>
                </div>

                {item.mode === "html_live" ? (
                  <div className="insp-section">
                    <div className="insp-title">
                      <span>方框填充与边框</span>
                    </div>
                    <div className="insp-grid-2">
                      <label className="color-pill-box" title="填充背景色">
                        <input
                          type="color"
                          value={htmlDomSelection.background || "#FFFFFF"}
                          onPointerDown={() => onEditingStylePulse()}
                          onChange={(e) => {
                            onEditingStylePulse();
                            onPatchHtmlDom?.(htmlDomSelection.eid, { background: e.target.value.toUpperCase() });
                          }}
                        />
                        <span>{htmlDomSelection.background || "透明"}</span>
                      </label>
                      <label className="color-pill-box" title="边框颜色">
                        <input
                          type="color"
                          value={htmlDomSelection.borderColor || "#CBD5E1"}
                          onPointerDown={() => onEditingStylePulse()}
                          onChange={(e) => {
                            onEditingStylePulse();
                            onPatchHtmlDom?.(htmlDomSelection.eid, { borderColor: e.target.value.toUpperCase() });
                          }}
                        />
                        <span>{htmlDomSelection.borderColor || "无边框"}</span>
                      </label>
                    </div>
                    <div className="quick-swatches">
                      {[1, 2, 3, 4, 5, 6].map((k) => (
                        <button
                          key={k}
                          type="button"
                          className="q-swatch"
                          title={`映射色槽 C${k}`}
                          style={{ background: tokens.slots[k - 1].solid }}
                          onClick={() => {
                            onEditingStylePulse();
                            onPatchHtmlDom?.(htmlDomSelection.eid, { paletteSlot: k }, true);
                          }}
                        />
                      ))}
                    </div>
                    <div className="insp-grid-2">
                      <div className="insp-pill-input">
                        <span className="insp-pill-tag">框宽</span>
                        <input
                          type="number"
                          min={0}
                          max={6}
                          step={0.5}
                          value={htmlDomSelection.borderWidth}
                          onChange={(e) => {
                            onEditingStylePulse();
                            onPatchHtmlDom?.(htmlDomSelection.eid, { borderWidth: Number(e.target.value) });
                          }}
                        />
                      </div>
                      <div className="insp-pill-input">
                        <span className="insp-pill-tag">圆角</span>
                        <input
                          type="number"
                          min={0}
                          max={28}
                          value={htmlDomSelection.borderRadius}
                          onChange={(e) => {
                            onEditingStylePulse();
                            onPatchHtmlDom?.(htmlDomSelection.eid, { borderRadius: Number(e.target.value) });
                          }}
                        />
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="insp-section">
                    <div className="insp-title">
                      <span>色板语义槽位</span>
                    </div>
                    <div className="quick-swatches">
                      {[1, 2, 3, 4, 5, 6].map((k) => (
                        <button
                          key={k}
                          type="button"
                          className="q-swatch"
                          title={`映射色槽 C${k}`}
                          style={{ background: tokens.slots[k - 1].solid }}
                          onClick={() => {
                            onEditingStylePulse();
                            onPatchHtmlDom?.(htmlDomSelection.eid, { paletteSlot: k }, true);
                          }}
                        />
                      ))}
                    </div>
                  </div>
                )}
              </>
            )
          ) : (
            <>
              <div className="insp-head-card">
                <strong style={{ fontSize: 13 }} className="truncate">
                  <Icon name="palette" size={12} /> 精绘矢量图（活 DOM 直编）
                </strong>
                <span className="badge badge-brand">零失真</span>
              </div>
              <div className="insp-section">
                <div className="muted" style={{ fontSize: 11.5, lineHeight: 1.6 }}>
                  当前已识别 <strong>{htmlDomCounts?.editable ?? 0}</strong> 个可编辑方框/文字块，以及{" "}
                  <strong>{htmlDomCounts?.protected ?? 0}</strong> 个整块保护的精绘矢量插画。单击即可拖拽或调整样式，双击文字块直接改字；左下角色板可一键切换 232 套科研配色。
                </div>
                <div className="insp-field">
                  <span className="insp-label">图注文字</span>
                  <input
                    className="input"
                    value={item.caption || ""}
                    onChange={(e) => fs.updateActiveWbItem((prev) => ({ ...prev, caption: e.target.value }), true, undefined, "wb:caption")}
                  />
                </div>
              </div>
            </>
          )
        ) : item.mode === "data" || (item.mode === "html_live" && Boolean(selAnn)) ? (
          selAnn ? (
            <>
              <div className="insp-head-card">
                <strong style={{ fontSize: 13 }}><Icon name="tag" size={12} /> 矢量批注项</strong>
                <button type="button" className="btn btn-xs btn-danger" onClick={onDeleteSelection}>
                  删除
                </button>
              </div>
              <div className="insp-section">
                <div className="insp-title">
                  <span>位置与尺寸</span>
                </div>
                <div className="insp-grid-2">
                  <div className="insp-pill-input">
                    <span className="insp-pill-tag">X</span>
                    <input
                      type="number"
                      value={Math.round(selAnn.x)}
                      onChange={(e) =>
                        fs.updateActiveWbItem((prev) => {
                          const a = prev.annotations.find((x) => x.id === selAnn.id);
                          if (a) a.x = Number(e.target.value);
                          return prev;
                        }, true, undefined, `ann:${selAnn.id}:x`)
                      }
                    />
                  </div>
                  <div className="insp-pill-input">
                    <span className="insp-pill-tag">Y</span>
                    <input
                      type="number"
                      value={Math.round(selAnn.y)}
                      onChange={(e) =>
                        fs.updateActiveWbItem((prev) => {
                          const a = prev.annotations.find((x) => x.id === selAnn.id);
                          if (a) a.y = Number(e.target.value);
                          return prev;
                        }, true, undefined, `ann:${selAnn.id}:y`)
                      }
                    />
                  </div>
                  <div className="insp-pill-input">
                    <span className="insp-pill-tag">W</span>
                    <input
                      type="number"
                      value={Math.round(selAnn.w || 180)}
                      onChange={(e) =>
                        fs.updateActiveWbItem((prev) => {
                          const a = prev.annotations.find((x) => x.id === selAnn.id);
                          if (a) a.w = Math.max(60, Number(e.target.value));
                          return prev;
                        }, true, undefined, `ann:${selAnn.id}:w`)
                      }
                    />
                  </div>
                  <div className="insp-pill-input">
                    <span className="insp-pill-tag">H</span>
                    <input
                      type="number"
                      value={Math.round(selAnn.h || 46)}
                      onChange={(e) =>
                        fs.updateActiveWbItem((prev) => {
                          const a = prev.annotations.find((x) => x.id === selAnn.id);
                          if (a) a.h = Math.max(28, Number(e.target.value));
                          return prev;
                        }, true, undefined, `ann:${selAnn.id}:h`)
                      }
                    />
                  </div>
                </div>
              </div>
              <div className="insp-section">
                <div className="insp-title">
                  <span>批注文字与颜色</span>
                </div>
                <div className="insp-field">
                  <span className="insp-label">文本内容</span>
                  <input
                    className="input"
                    value={selAnn.text || ""}
                    onChange={(e) =>
                      fs.updateActiveWbItem((prev) => {
                        const a = prev.annotations.find((x) => x.id === selAnn.id);
                        if (a) a.text = e.target.value;
                        return prev;
                      }, true, undefined, `ann:${selAnn.id}:text`)
                    }
                  />
                </div>
                {selAnn.kind !== "highlight" && selAnn.kind !== "bracket" && (
                  <div className="insp-field">
                    <span className="insp-label">KaTeX 公式</span>
                    <input
                      className="input mono"
                      value={selAnn.formula || ""}
                      aria-label="KaTeX 公式"
                      placeholder="如 R^2 = 0.98"
                      onChange={(e) =>
                        fs.updateActiveWbItem((prev) => {
                          const a = prev.annotations.find((x) => x.id === selAnn.id);
                          if (a) a.formula = e.target.value;
                          return prev;
                        }, true, undefined, `ann:${selAnn.id}:formula`)
                      }
                    />
                  </div>
                )}
                <div className="insp-grid-2">
                  <div className="insp-pill-input">
                    <span className="insp-pill-tag">字号</span>
                    <input
                      type="number"
                      min={9}
                      max={24}
                      value={selAnn.fontSize || 12.5}
                      onChange={(e) =>
                        fs.updateActiveWbItem((prev) => {
                          const a = prev.annotations.find((x) => x.id === selAnn.id);
                          if (a) a.fontSize = Number(e.target.value);
                          return prev;
                        }, true, undefined, `ann:${selAnn.id}:fontSize`)
                      }
                    />
                  </div>
                  <label className="color-pill-box">
                    <input
                      type="color"
                      value={selAnn.color || "#E64B35"}
                      onChange={(e) => {
                        onEditingStylePulse();
                        fs.updateActiveWbItem((prev) => {
                          const a = prev.annotations.find((x) => x.id === selAnn.id);
                          if (a) a.color = e.target.value.toUpperCase();
                          return prev;
                        }, true, undefined, `ann:${selAnn.id}:color`);
                      }}
                    />
                    <span>{(selAnn.color || "#E64B35").toUpperCase()}</span>
                  </label>
                </div>
              </div>
            </>
          ) : (
            <>
              <div className="insp-head-card">
                <strong style={{ fontSize: 13 }} className="truncate">
                  <Icon name="chart" size={12} /> 科研数据图样式参数
                </strong>
                <span className="badge badge-green">数据锁定</span>
              </div>
              <div className="insp-section">
                {!item.previewUrl && activeChart && (
                  <div className="insp-field">
                    <span className="insp-label">图表模板</span>
                    <select
                      className="select"
                      value={activeChart.id}
                      onChange={(e) => {
                        const found = fs.charts.find((c) => c.id === e.target.value);
                        if (!found) return;
                        fs.updateActiveWbItem(
                          (prev) => ({ ...prev, chartId: found.id, title: found.name }),
                          true,
                        );
                      }}
                    >
                      {fs.charts.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.family} · {c.name}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
                {canRestyleChart ? (
                  <>
                    <div className="insp-field">
                      <span className="insp-label">字体族</span>
                      <select
                        className="select"
                        value={item.styleOpts?.fontFamily || "sans"}
                        onChange={(e) =>
                          fs.updateActiveWbItem(
                            (prev) => ({ ...prev, styleOpts: { ...(prev.styleOpts || {}), fontFamily: e.target.value } }),
                            true,
                          )
                        }
                      >
                        {FONTS.map((f) => (
                          <option key={f.val} value={f.val}>
                            {f.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="insp-grid-2">
                      <div className="insp-pill-input">
                        <span className="insp-pill-tag">字号</span>
                        <input
                          type="number"
                          min={8}
                          max={16}
                          value={item.styleOpts?.fontSize || 11}
                          onChange={(e) =>
                            fs.updateActiveWbItem((prev) => ({
                              ...prev,
                              styleOpts: { ...(prev.styleOpts || {}), fontSize: Number(e.target.value) },
                            }), true, undefined, "styleOpts:fontSize")
                          }
                        />
                      </div>
                      <div className="insp-pill-input">
                        <span className="insp-pill-tag">线宽</span>
                        <input
                          type="number"
                          step={0.2}
                          min={1}
                          max={4.5}
                          value={item.styleOpts?.lineWidth || 2.2}
                          onChange={(e) =>
                            fs.updateActiveWbItem((prev) => ({
                              ...prev,
                              styleOpts: { ...(prev.styleOpts || {}), lineWidth: Number(e.target.value) },
                            }), true, undefined, "styleOpts:lineWidth")
                          }
                        />
                      </div>
                    </div>
                    <div className="insp-grid-2">
                      <div className="insp-field">
                        <span className="insp-label">图例位置</span>
                        <select
                          className="select"
                          value={item.styleOpts?.legendLoc || "upper-right"}
                          onChange={(e) =>
                            fs.updateActiveWbItem(
                              (prev) => ({
                                ...prev,
                                styleOpts: {
                                  ...(prev.styleOpts || {}),
                                  legendLoc: e.target.value as NonNullable<WorkbenchItemState["styleOpts"]>["legendLoc"],
                                },
                              }),
                              true,
                            )
                          }
                        >
                          <option value="upper-right">右上角</option>
                          <option value="upper-left">左上角</option>
                          <option value="bottom">底部水平</option>
                          <option value="none">隐藏图例</option>
                        </select>
                      </div>
                      <div className="insp-field">
                        <span className="insp-label">网格线</span>
                        <select
                          className="select"
                          value={item.styleOpts?.gridMode || "y"}
                          onChange={(e) =>
                            fs.updateActiveWbItem(
                              (prev) => ({
                                ...prev,
                                styleOpts: {
                                  ...(prev.styleOpts || {}),
                                  gridMode: e.target.value as NonNullable<WorkbenchItemState["styleOpts"]>["gridMode"],
                                },
                              }),
                              true,
                            )
                          }
                        >
                          <option value="y">柔和虚线</option>
                          <option value="both">细实线</option>
                          <option value="none">关闭网格</option>
                        </select>
                      </div>
                    </div>
                    <div className="insp-field">
                      <span className="insp-label">X 轴</span>
                      <input
                        className="input"
                        value={item.styleOpts?.xlabel || ""}
                        onChange={(e) =>
                          fs.updateActiveWbItem((prev) => ({
                            ...prev,
                            styleOpts: { ...(prev.styleOpts || {}), xlabel: e.target.value },
                          }), true, undefined, "styleOpts:xlabel")
                        }
                      />
                    </div>
                    <div className="insp-field">
                      <span className="insp-label">Y 轴</span>
                      <input
                        className="input"
                        value={item.styleOpts?.ylabel || ""}
                        onChange={(e) =>
                          fs.updateActiveWbItem((prev) => ({
                            ...prev,
                            styleOpts: { ...(prev.styleOpts || {}), ylabel: e.target.value },
                          }), true, undefined, "styleOpts:ylabel")
                        }
                      />
                    </div>
                  </>
                ) : (
                  <div className="muted" style={{ fontSize: 12 }}>
                    {item.svgContent ? "在画布上选中文字或图例即可编辑。" : "模板保留原版坐标轴和图例，可调整配色、图注与批注。"}
                  </div>
                )}
              </div>
              <div className="insp-section">
                <div className="insp-field">
                  <span className="insp-label">图注文字</span>
                  <input
                    className="input"
                    value={item.caption || ""}
                    onChange={(e) => fs.updateActiveWbItem((prev) => ({ ...prev, caption: e.target.value }), true, undefined, "wb:caption")}
                  />
                </div>
              </div>

              <div className="insp-section">
                <div className="insp-title">
                  <span>{activeChart?.scope === "cmap" || item.svgColorScope === "cmap" ? "连续/发散色带(渐变图)" : "实时配色与单系列微调"}</span>
                </div>
                {(activeChart?.scope === "cmap" || item.svgColorScope === "cmap" || item.svgColorScope === "both") && (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 5, marginBottom: 6 }}>
                    {fs.allColormaps.slice(0, 14).map((cm) => (
                      <button
                        key={cm.id}
                        type="button"
                        className={`cmap-pill${(item.cmapId || fs.activeCmapId) === cm.id ? " active" : ""}`}
                        onClick={() => {
                          fs.updateActiveWbItem((prev) => ({ ...prev, cmapId: cm.id, customCmapStops: cm.stops }), true);
                        }}
                      >
                        <span className="cmap-grad" style={{ background: `linear-gradient(90deg,${cm.stops.join(",")})` }} />
                        <span>{fs.getColormapName(cm).split(" ")[0]}</span>
                      </button>
                    ))}
                  </div>
                )}
                {activeChart?.scope !== "cmap" && (
                  <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    {[0, 1, 2, 3, 4, 5].map((i) => {
                      const col = (item.customColors && item.customColors[i]) || tokens.slots[i]?.solid || "#1D4E89";
                      return (
                        <div key={i} className="insp-row" style={{ justifyContent: "space-between" }}>
                          <span style={{ fontSize: 12 }}>系列 {i + 1}</span>
                          <label className="color-pill-box" style={{ height: 26 }}>
                            <input
                              type="color"
                              value={col}
                              onChange={(e) => {
                                const hex = e.target.value.toUpperCase();
                                fs.updateActiveWbItem((prev) => {
                                  const cols = [...(prev.customColors?.length ? prev.customColors : tokens.colors)];
                                  while (cols.length <= i) cols.push("#1D4E89");
                                  cols[i] = hex;
                                  return { ...prev, customColors: cols };
                                }, true, undefined, `data:color:${i}`);
                              }}
                            />
                            <span>{col}</span>
                          </label>
                        </div>
                      );
                    })}
                    <button
                      type="button"
                      className="btn btn-xs btn-ghost"
                      style={{ alignSelf: "flex-start" }}
                      onClick={() =>
                        fs.updateActiveWbItem((prev) => ({ ...prev, customColors: null }), true)
                      }
                    >
                      恢复跟随全局色板
                    </button>
                  </div>
                )}
                {item.hasPythonSource && (
                  <button
                    type="button"
                    className="btn btn-sm btn-soft"
                    disabled={fs.wbSaving}
                    onClick={() => void fs.saveActiveWorkbenchToPaper(true)}
                  >
                    重跑冻结脚本刷新底图
                  </button>
                )}
              </div>
            </>
          )
        ) : selNode ? (
          (() => {
            const st = selNode.style || {};
            const slotIdx = roleIndex(selNode.role);
            const slotObj = tokens.slots[slotIdx] || tokens.slots[0];
            const emph = Boolean(st.emphasized || selNode.kind === "pill");
            const effFill = st.fill || (emph ? slotObj.solid : slotObj.soft);
            const effStroke = st.stroke || slotObj.solid;
            const effText = st.textColor || (emph ? "#FFFFFF" : slotObj.ink);

            return (
              <>
                <div className="insp-head-card">
                  <strong style={{ fontSize: 13 }} className="truncate">
                    <Icon name="square" size={12} /> {selNode.label || "节点"}
                  </strong>
                  <button type="button" className="btn btn-xs btn-danger" title="删除此节点" onClick={onDeleteSelection}>
                    <Icon name="trash" size={12} /> 删除
                  </button>
                </div>

                <div className="insp-section">
                  <div className="insp-title">
                    <span>位置与尺寸</span>
                  </div>
                  <div className="insp-grid-2">
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">X</span>
                      <input type="number" value={Math.round(selNode.x)} onChange={(e) => patchNode((n) => { n.x = Number(e.target.value); }, true, false, `node:${selNode.id}:x`)} />
                    </div>
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">Y</span>
                      <input type="number" value={Math.round(selNode.y)} onChange={(e) => patchNode((n) => { n.y = Number(e.target.value); }, true, false, `node:${selNode.id}:y`)} />
                    </div>
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">W</span>
                      <input type="number" value={Math.round(selNode.w)} onChange={(e) => patchNode((n) => { n.w = Math.max(40, Number(e.target.value)); }, true, false, `node:${selNode.id}:w`)} />
                    </div>
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">H</span>
                      <input type="number" value={Math.round(selNode.h)} onChange={(e) => patchNode((n) => { n.h = Math.max(24, Number(e.target.value)); }, true, false, `node:${selNode.id}:h`)} />
                    </div>
                  </div>
                  <div className="insp-grid-2">
                    <select
                      className="select"
                      title="图形形状"
                      value={selNode.kind || "rect"}
                      onChange={(e) => patchNode((n) => { n.kind = e.target.value; }, true, true)}
                    >
                      <option value="rect">圆角矩形</option>
                      <option value="card">顶条卡片</option>
                      <option value="pill">胶囊起止</option>
                      <option value="diamond">菱形判断</option>
                      <option value="cylinder">数据仓库</option>
                      <option value="math">公式卡片</option>
                    </select>
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">透明%</span>
                      <input
                        type="number"
                        min={20}
                        max={100}
                        value={Math.round(st.alpha ?? 100)}
                        onChange={(e) => patchNode((n) => { n.style!.alpha = Math.max(20, Math.min(100, Number(e.target.value))); }, true, true, `node:${selNode.id}:alpha`)}
                      />
                    </div>
                  </div>
                  <div className="fmt-seg-bar" title="画板对齐">
                    <button type="button" className="fmt-btn" title="左对齐" onClick={() => alignNode("left")} dangerouslySetInnerHTML={{ __html: FMT_SVGS.alignLeft }} />
                    <button type="button" className="fmt-btn" title="水平居中" onClick={() => alignNode("hcenter")} dangerouslySetInnerHTML={{ __html: FMT_SVGS.alignHCenter }} />
                    <button type="button" className="fmt-btn" title="右对齐" onClick={() => alignNode("right")} dangerouslySetInnerHTML={{ __html: FMT_SVGS.alignRight }} />
                    <button type="button" className="fmt-btn" title="顶对齐" onClick={() => alignNode("top")} dangerouslySetInnerHTML={{ __html: FMT_SVGS.alignTop }} />
                    <button type="button" className="fmt-btn" title="垂直居中" onClick={() => alignNode("vcenter")} dangerouslySetInnerHTML={{ __html: FMT_SVGS.alignVCenter }} />
                    <button type="button" className="fmt-btn" title="底对齐" onClick={() => alignNode("bottom")} dangerouslySetInnerHTML={{ __html: FMT_SVGS.alignBottom }} />
                  </div>
                </div>

                <div className="insp-section">
                  <div className="insp-title">
                    <span>文字与公式</span>
                  </div>
                  <input
                    className="input"
                    value={selNode.label || ""}
                    placeholder="主标题"
                    onChange={(e) => patchNode((n) => { n.label = e.target.value; }, true, false, `node:${selNode.id}:label`)}
                  />
                  <div className="insp-grid-2">
                    <select
                      className="select"
                      value={st.fontFamily || "sans"}
                      onChange={(e) => patchNode((n) => { n.style!.fontFamily = e.target.value; }, true)}
                    >
                      {FONTS.map((f) => (
                        <option key={f.val} value={f.val}>
                          {f.label}
                        </option>
                      ))}
                    </select>
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">字号</span>
                      <input
                        type="number"
                        min={9}
                        max={28}
                        value={st.fontSize || 13}
                        onChange={(e) => patchNode((n) => { n.style!.fontSize = Number(e.target.value); }, true, false, `node:${selNode.id}:fontSize`)}
                      />
                    </div>
                  </div>
                  <div className="fmt-seg-bar">
                    <button
                      type="button"
                      className={`fmt-btn${st.bold !== false ? " active" : ""}`}
                      title="加粗"
                      onClick={() => patchNode((n) => { n.style!.bold = n.style!.bold === false; }, true)}
                      dangerouslySetInnerHTML={{ __html: FMT_SVGS.bold }}
                    />
                    <button
                      type="button"
                      className={`fmt-btn${st.italic ? " active" : ""}`}
                      title="斜体"
                      onClick={() => patchNode((n) => { n.style!.italic = !n.style!.italic; }, true)}
                      dangerouslySetInnerHTML={{ __html: FMT_SVGS.italic }}
                    />
                    <button
                      type="button"
                      className={`fmt-btn${st.underline ? " active" : ""}`}
                      title="下划线"
                      onClick={() => patchNode((n) => { n.style!.underline = !n.style!.underline; }, true)}
                      dangerouslySetInnerHTML={{ __html: FMT_SVGS.underline }}
                    />
                    <button
                      type="button"
                      className={`fmt-btn${st.align === "left" ? " active" : ""}`}
                      title="文本左对齐"
                      onClick={() => patchNode((n) => { n.style!.align = "left"; }, true)}
                      dangerouslySetInnerHTML={{ __html: FMT_SVGS.textLeft }}
                    />
                    <button
                      type="button"
                      className={`fmt-btn${!st.align || st.align === "center" ? " active" : ""}`}
                      title="文本居中对齐"
                      onClick={() => patchNode((n) => { n.style!.align = "center"; }, true)}
                      dangerouslySetInnerHTML={{ __html: FMT_SVGS.textCenter }}
                    />
                    <button
                      type="button"
                      className={`fmt-btn${st.align === "right" ? " active" : ""}`}
                      title="文本右对齐"
                      onClick={() => patchNode((n) => { n.style!.align = "right"; }, true)}
                      dangerouslySetInnerHTML={{ __html: FMT_SVGS.textRight }}
                    />
                  </div>
                  <div className="insp-grid-2">
                    <label className="color-pill-box" title="文字颜色">
                      <input
                        type="color"
                        value={effText}
                        onPointerDown={() => onEditingStylePulse()}
                        onChange={(e) => patchNode((n) => { n.style!.textColor = e.target.value.toUpperCase(); }, true, true, `node:${selNode.id}:textColor`)}
                      />
                      <span>{effText}</span>
                    </label>
                    <input
                      className="input"
                      value={selNode.secondary || ""}
                      placeholder="副标题 / 注释"
                      onChange={(e) => patchNode((n) => { n.secondary = e.target.value; }, true, false, `node:${selNode.id}:secondary`)}
                    />
                  </div>
                  <input
                    className="input mono"
                    value={selNode.formula || ""}
                    placeholder="KaTeX 公式，如 \min_x f(x)"
                    onChange={(e) => patchNode((n) => { n.formula = e.target.value; }, true, false, `node:${selNode.id}:formula`)}
                  />
                </div>

                <div className="insp-section">
                  <div className="insp-title">
                    <span>填充与描边</span>
                  </div>
                  <div className="insp-grid-2">
                    <label className="color-pill-box" title="填充色">
                      <input
                        type="color"
                        value={effFill}
                        onPointerDown={() => onEditingStylePulse()}
                        onChange={(e) => patchNode((n) => { n.style!.fill = e.target.value.toUpperCase(); }, true, true, `node:${selNode.id}:fill`)}
                      />
                      <span>{effFill}</span>
                    </label>
                    <label className="color-pill-box" title="描边色">
                      <input
                        type="color"
                        value={effStroke}
                        onPointerDown={() => onEditingStylePulse()}
                        onChange={(e) => patchNode((n) => { n.style!.stroke = e.target.value.toUpperCase(); }, true, true, `node:${selNode.id}:stroke`)}
                      />
                      <span>{effStroke}</span>
                    </label>
                  </div>
                  <div className="quick-swatches">
                    {[1, 2, 3, 4, 5, 6].map((k) => (
                      <button
                        key={k}
                        type="button"
                        className="q-swatch"
                        title={`语义色槽 C${k}`}
                        style={{
                          background: tokens.slots[k - 1].solid,
                          outline: slotIdx === k - 1 && !st.fill ? "2px solid #2563EB" : undefined,
                          outlineOffset: 2,
                        }}
                        onClick={() =>
                          patchNode(
                            (n) => {
                              n.role = `slot-${k}`;
                              n.style!.fill = "";
                              n.style!.stroke = "";
                              n.style!.textColor = "";
                            },
                            true,
                            true,
                          )
                        }
                      />
                    ))}
                  </div>
                  <div className="insp-grid-2">
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">线宽</span>
                      <input
                        type="number"
                        step={0.3}
                        min={0.5}
                        max={4.5}
                        value={st.sw ?? 1.5}
                        onChange={(e) => patchNode((n) => { n.style!.sw = Number(e.target.value); }, true, true, `node:${selNode.id}:sw`)}
                      />
                    </div>
                    <div className="insp-pill-input">
                      <span className="insp-pill-tag">圆角</span>
                      <input
                        type="number"
                        min={0}
                        max={32}
                        value={st.r ?? 9}
                        onChange={(e) => patchNode((n) => { n.style!.r = Number(e.target.value); }, true, true, `node:${selNode.id}:r`)}
                      />
                    </div>
                  </div>
                  <div className="insp-row" style={{ justifyContent: "space-between", fontSize: 12 }}>
                    <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer" }}>
                      <input
                        type="checkbox"
                        checked={Boolean(st.dash)}
                        onChange={(e) => patchNode((n) => { n.style!.dash = e.target.checked; }, true, true)}
                      />
                      虚线描边
                    </label>
                    <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer" }}>
                      <input
                        type="checkbox"
                        checked={Boolean(st.emphasized)}
                        onChange={(e) => patchNode((n) => { n.style!.emphasized = e.target.checked; }, true, true)}
                      />
                      深底强调
                    </label>
                  </div>
                </div>
              </>
            );
          })()
        ) : selEdge ? (
          <>
            <div className="insp-head-card">
              <strong style={{ fontSize: 13 }}><Icon name="line" size={12} /> 连接线属性</strong>
              <button type="button" className="btn btn-xs btn-danger" onClick={onDeleteSelection}>
                删除
              </button>
            </div>
            <div className="insp-section">
              <div className="insp-field">
                <span className="insp-label">线上文字标签</span>
                <input
                  className="input"
                  value={selEdge.label || ""}
                  placeholder="如：是 / 传递特征"
                  onChange={(e) =>
                    fs.updateActiveWbItem((prev) => {
                      const edge = prev.scene?.edges.find((x) => x.id === selEdge.id);
                      if (edge) edge.label = e.target.value;
                      return prev;
                    }, true, undefined, `edge:${selEdge.id}:label`)
                  }
                />
              </div>
              <div className="insp-grid-2">
                <div className="insp-field">
                  <span className="insp-label">走线路由</span>
                  <select
                    className="select"
                    value={selEdge.kind || "ortho"}
                    onChange={(e) =>
                      fs.updateActiveWbItem((prev) => {
                        const edge = prev.scene?.edges.find((x) => x.id === selEdge.id);
                        if (edge) edge.kind = e.target.value;
                        return prev;
                      }, true)
                    }
                  >
                    <option value="ortho">正交折线</option>
                    <option value="straight">直线</option>
                    <option value="curve">平滑曲线</option>
                  </select>
                </div>
                <div className="insp-field">
                  <span className="insp-label">线型</span>
                  <select
                    className="select"
                    value={selEdge.dashed ? "dashed" : "solid"}
                    onChange={(e) =>
                      fs.updateActiveWbItem((prev) => {
                        const edge = prev.scene?.edges.find((x) => x.id === selEdge.id);
                        if (edge) edge.dashed = e.target.value === "dashed";
                        return prev;
                      }, true)
                    }
                  >
                    <option value="solid">实线</option>
                    <option value="dashed">虚线</option>
                  </select>
                </div>
              </div>
              <div className="insp-grid-2">
                <div className="insp-pill-input">
                  <span className="insp-pill-tag">线宽</span>
                  <input
                    type="number"
                    step={0.2}
                    min={0.8}
                    max={5}
                    value={selEdge.sw || 1.7}
                    onChange={(e) => {
                      onEditingStylePulse();
                      fs.updateActiveWbItem((prev) => {
                        const edge = prev.scene?.edges.find((x) => x.id === selEdge.id);
                        if (edge) edge.sw = Number(e.target.value);
                        return prev;
                      }, true, undefined, `edge:${selEdge.id}:sw`);
                    }}
                  />
                </div>
                <label className="color-pill-box">
                  <input
                    type="color"
                    value={selEdge.color || tokens.neutral.wireStroke}
                    onPointerDown={() => onEditingStylePulse()}
                    onChange={(e) => {
                      onEditingStylePulse();
                      fs.updateActiveWbItem((prev) => {
                        const edge = prev.scene?.edges.find((x) => x.id === selEdge.id);
                        if (edge) edge.color = e.target.value.toUpperCase();
                        return prev;
                      }, true, undefined, `edge:${selEdge.id}:color`);
                    }}
                  />
                  <span>{(selEdge.color || tokens.neutral.wireStroke).toUpperCase()}</span>
                </label>
              </div>
              <div className="insp-grid-2">
                <div className="insp-field">
                  <span className="insp-label">起点端口</span>
                  <select
                    className="select"
                    value={selEdge.fromPort || ""}
                    onChange={(e) =>
                      fs.updateActiveWbItem((prev) => {
                        const edge = prev.scene?.edges.find((x) => x.id === selEdge.id);
                        if (edge) edge.fromPort = e.target.value || undefined;
                        return prev;
                      }, true)
                    }
                  >
                    <option value="">自动</option>
                    <option value="top">上</option>
                    <option value="right">右</option>
                    <option value="bottom">下</option>
                    <option value="left">左</option>
                  </select>
                </div>
                <div className="insp-field">
                  <span className="insp-label">终点端口</span>
                  <select
                    className="select"
                    value={selEdge.toPort || ""}
                    onChange={(e) =>
                      fs.updateActiveWbItem((prev) => {
                        const edge = prev.scene?.edges.find((x) => x.id === selEdge.id);
                        if (edge) edge.toPort = e.target.value || undefined;
                        return prev;
                      }, true)
                    }
                  >
                    <option value="">自动</option>
                    <option value="top">上</option>
                    <option value="right">右</option>
                    <option value="bottom">下</option>
                    <option value="left">左</option>
                  </select>
                </div>
              </div>
            </div>
          </>
        ) : selGroup ? (
          (() => {
            const gSlot = roleIndex(selGroup.role);
            return (
              <>
                <div className="insp-head-card">
                  <strong style={{ fontSize: 13 }} className="truncate">
                    <Icon name="square" size={12} /> {selGroup.label || "分区框"}
                  </strong>
                  <button type="button" className="btn btn-xs btn-danger" onClick={onDeleteSelection}>
                    删除
                  </button>
                </div>
                <div className="insp-section">
                  <div className="insp-title">
                    <span>位置与尺寸</span>
                  </div>
                  <div className="insp-grid-2">
                    {(["x", "y", "w", "h"] as const).map((k) => (
                      <div key={k} className="insp-pill-input">
                        <span className="insp-pill-tag">{k.toUpperCase()}</span>
                        <input
                          type="number"
                          value={Math.round(selGroup[k])}
                          onChange={(e) =>
                            fs.updateActiveWbItem((prev) => {
                              const g = prev.scene?.groups.find((x) => x.id === selGroup.id);
                              if (g) g[k] = Number(e.target.value);
                              return prev;
                            }, true, undefined, `group:${selGroup.id}:${k}`)
                          }
                        />
                      </div>
                    ))}
                  </div>
                  <div className="insp-field">
                    <span className="insp-label">分区标题</span>
                    <input
                      className="input"
                      value={selGroup.label || ""}
                      onChange={(e) =>
                        fs.updateActiveWbItem((prev) => {
                          const g = prev.scene?.groups.find((x) => x.id === selGroup.id);
                          if (g) g.label = e.target.value;
                          return prev;
                        }, true, undefined, `group:${selGroup.id}:label`)
                      }
                    />
                  </div>
                  <div className="insp-field">
                    <span className="insp-label">跟随语义色槽</span>
                    <div className="quick-swatches">
                      {[1, 2, 3, 4, 5, 6].map((k) => (
                        <button
                          key={k}
                          type="button"
                          className="q-swatch"
                          title={`色槽 C${k}`}
                          style={{
                            background: tokens.slots[k - 1].solid,
                            outline: gSlot === k - 1 ? "2px solid #2563EB" : undefined,
                            outlineOffset: 2,
                          }}
                          onClick={() => {
                            onEditingStylePulse();
                            fs.updateActiveWbItem((prev) => {
                              const g = prev.scene?.groups.find((x) => x.id === selGroup.id);
                              if (g) {
                                g.role = `slot-${k}`;
                                g.fill = "";
                                g.stroke = "";
                              }
                              return prev;
                            }, true);
                          }}
                        />
                      ))}
                    </div>
                  </div>
                  <label className="insp-row" style={{ fontSize: 12, cursor: "pointer" }}>
                    <input
                      type="checkbox"
                      checked={Boolean(selGroup.dashed)}
                      onChange={(e) => {
                        onEditingStylePulse();
                        fs.updateActiveWbItem((prev) => {
                          const g = prev.scene?.groups.find((x) => x.id === selGroup.id);
                          if (g) g.dashed = e.target.checked;
                          return prev;
                        }, true);
                      }}
                    />
                    虚线描边（迭代环 / 子模块）
                  </label>
                </div>
              </>
            );
          })()
        ) : (
          /* Scene Global Design Inspector (never empty) */
          <>
            <div className="insp-head-card">
              <strong style={{ fontSize: 13 }}><Icon name="square" size={12} /> 画板与全局设计</strong>
              <span className="badge badge-gray">全图生效</span>
            </div>
            <div className="insp-section">
              <div className="insp-title">
                <span>画板尺寸与比例</span>
              </div>
              <div className="insp-grid-2">
                <div className="insp-pill-input">
                  <span className="insp-pill-tag">W</span>
                  <input
                    type="number"
                    aria-label="画布宽度"
                    min={600}
                    max={1600}
                    value={item.scene?.canvas.w || 960}
                    onChange={(e) =>
                      fs.updateActiveWbItem((prev) => {
                        if (prev.scene) prev.scene.canvas.w = Math.max(360, Number(e.target.value) || 960);
                        return prev;
                      }, true, undefined, "canvas:w")
                    }
                  />
                </div>
                <div className="insp-pill-input">
                  <span className="insp-pill-tag">H</span>
                  <input
                    type="number"
                    aria-label="画布高度"
                    min={360}
                    max={1200}
                    value={item.scene?.canvas.h || 560}
                    onChange={(e) =>
                      fs.updateActiveWbItem((prev) => {
                        if (prev.scene) prev.scene.canvas.h = Math.max(240, Number(e.target.value) || 560);
                        return prev;
                      }, true, undefined, "canvas:h")
                    }
                  />
                </div>
              </div>
              <div className="insp-grid-2">
                {(
                  [
                    ["通栏 960×560", 960, 560],
                    ["紧凑 760×520", 760, 520],
                    ["宽幅 1120×480", 1120, 480],
                    ["方图 800×800", 800, 800],
                  ] as const
                ).map(([lbl, w, h]) => (
                  <button
                    key={lbl}
                    type="button"
                    className="btn btn-xs"
                    onClick={() =>
                      fs.updateActiveWbItem((prev) => {
                        if (prev.scene) {
                          prev.scene.canvas.w = w;
                          prev.scene.canvas.h = h;
                        }
                        return prev;
                      }, true)
                    }
                  >
                    {lbl}
                  </button>
                ))}
              </div>
              <div className="insp-field">
                <span className="insp-label">画板背景色</span>
                <label className="color-pill-box">
                  <input
                    type="color"
                    value={item.scene?.canvas.bg || "#FFFFFF"}
                    onChange={(e) =>
                      fs.updateActiveWbItem((prev) => {
                        if (prev.scene) prev.scene.canvas.bg = e.target.value.toUpperCase();
                        return prev;
                      }, true, undefined, "canvas:bg")
                    }
                  />
                  <span>{(item.scene?.canvas.bg || "#FFFFFF").toUpperCase()}</span>
                </label>
              </div>
            </div>

            <div className="insp-section">
              <div className="insp-title">
                <span>全局排版与连线</span>
              </div>
              <div className="insp-field">
                <span className="insp-label">全局字体</span>
                <select
                  key={item.key + "::font"}
                  className="select"
                  aria-label="全局字体"
                  defaultValue={item.styleOpts?.fontFamily || "sans"}
                  onChange={(e) => onApplySmartOp(e.target.value === "serif" ? "serif" : e.target.value === "mono" ? "mono" : "sans")}
                >
                  {FONTS.map((f) => (
                    <option key={f.val} value={f.val}>
                      {f.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="insp-grid-2">
                <button type="button" className="btn btn-xs" onClick={() => onApplySmartOp("bigger-font")}>
                  全图字号 +1.5
                </button>
                <button type="button" className="btn btn-xs" onClick={() => onApplySmartOp("smaller-font")}>
                  全图字号 -1
                </button>
              </div>
              <div className="insp-row" style={{ gap: 5 }}>
                <button type="button" className="btn btn-xs" style={{ flex: 1 }} onClick={() => onApplySmartOp("ortho-all")}>
                  全正交线
                </button>
                <button type="button" className="btn btn-xs" style={{ flex: 1 }} onClick={() => onApplySmartOp("curve-all")}>
                  全曲线
                </button>
                <button type="button" className="btn btn-xs" style={{ flex: 1 }} onClick={() => onApplySmartOp("straight-all")}>
                  全直线
                </button>
              </div>
            </div>

            <div className="insp-section">
              <div className="insp-title">
                <span>当前语义色槽（点击实时改全图）</span>
              </div>
              <div className="insp-grid-2">
                {[0, 1, 2, 3, 4, 5].map((idx) => {
                  const hex = (item.customColors && item.customColors[idx]) || tokens.slots[idx].solid;
                  return (
                    <label key={idx} className="color-pill-box">
                      <input
                        type="color"
                        value={hex.length === 7 ? hex : "#1E4E79"}
                        onChange={(e) => {
                          const val = e.target.value.toUpperCase();
                          fs.updateActiveWbItem((prev) => {
                            const nextCols = [...(prev.customColors?.length ? prev.customColors : tokens.colors)];
                            while (nextCols.length <= idx) nextCols.push("#1E4E79");
                            nextCols[idx] = val;
                            return { ...prev, customColors: nextCols };
                          }, true, undefined, `scene:slot:${idx}`);
                        }}
                      />
                      <span>
                        C{idx + 1} {hex}
                      </span>
                    </label>
                  );
                })}
              </div>
            </div>
          </>
        )}
      </div>
    </aside>
  );
}
