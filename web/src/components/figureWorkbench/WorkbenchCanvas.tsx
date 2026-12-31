/* Interactive Mode A vector DiagramScene & Mode B Data Chart canvas matching prototype 1:1. */

import katex from "katex";
import React, { useEffect, useMemo, useRef, useState } from "react";
import { computeEdgePath, renderIconSvg } from "../../lib/figures/flowchartSvg";
import { derivePaletteTokens } from "../../lib/figures/paletteEngine";
import { useFigureStudio } from "../../state/FigureStudioContext";
import type {
  DataChartOverlayAnnotation,
  SceneEdge,
  SceneGroup,
  SceneNode,
  WorkbenchItemState,
} from "../../types/figures";

export type WbSelection =
  | null
  | { type: "node"; id: string }
  | { type: "group"; id: string }
  | { type: "edge"; id: string }
  | { type: "annotation"; id: string };

interface Props {
  item: WorkbenchItemState;
  chartImage: string;
  chartError: string;
  retryChart: () => void;
  selection: WbSelection;
  onSelect: (sel: WbSelection) => void;
  tool: "select" | "connect";
  zoom: number;
  onZoomChange: (nextZoom: number) => void;
  showGrid: boolean;
  snap: boolean;
  grayscale: boolean;
  editingStyle: boolean;
  connectFromId: string | null;
  onPortClick: (nodeId: string, port: "top" | "right" | "bottom" | "left") => void;
  onNodeConnectClick: (nodeId: string) => void;
  viewportRef: React.RefObject<HTMLDivElement>;
}

function slotColors(role: string | undefined, slots: Array<{ solid: string; tint: string; soft: string; ink: string }>) {
  const m = /^slot-([1-6])$/.exec(String(role || "slot-1"));
  const idx = m ? Math.max(0, Math.min(5, Number(m[1]) - 1)) : 0;
  return slots[idx] || slots[0];
}

function fontStack(ff?: string): string {
  if (!ff || ff === "sans") return "Inter, 'PingFang SC', 'Microsoft YaHei', sans-serif";
  if (ff === "serif") return "'Times New Roman', Georgia, 'Songti SC', serif";
  if (ff === "mono") return "'JetBrains Mono', Consolas, monospace";
  return ff;
}

function renderMathHtml(tex?: string): string {
  if (!tex || !tex.trim()) return "";
  try {
    return katex.renderToString(tex, { throwOnError: false, displayMode: false });
  } catch {
    return `<em>${tex}</em>`;
  }
}

export function WorkbenchCanvas({
  item,
  chartImage,
  chartError,
  retryChart,
  selection,
  onSelect,
  tool,
  zoom,
  onZoomChange,
  showGrid,
  snap,
  grayscale,
  editingStyle,
  connectFromId,
  onPortClick,
  onNodeConnectClick,
  viewportRef,
}: Props) {
  const fs = useFigureStudio();
  const [editingNodeId, setEditingNodeId] = useState<string | null>(null);
  const [guides, setGuides] = useState<{ x: number | null; y: number | null }>({ x: null, y: null });
  const spaceHeldRef = useRef(false);

  const tokens = useMemo(() => {
    const pal = fs.findPalette(item.paletteId || fs.activePaletteId);
    const cm = fs.findColormap(item.cmapId || fs.activeCmapId);
    return derivePaletteTokens(item.customColors?.length ? item.customColors : pal.colors, cm, item.alphaPct || 0);
  }, [fs, item.paletteId, item.customColors, item.alphaPct, item.cmapId]);

  const scene = item.scene;
  const artW = item.mode === "scene" && scene ? scene.canvas.w : 960;
  const artH = item.mode === "scene" && scene ? scene.canvas.h : 600;

  React.useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const targetEl = e.target as HTMLElement | null;
      if (e.code === "Space" && !/INPUT|TEXTAREA|SELECT|BUTTON/.test(targetEl?.tagName || "") && !targetEl?.isContentEditable) {
        spaceHeldRef.current = true;
      }
    };
    const onKeyUp = (e: KeyboardEvent) => {
      if (e.code === "Space") spaceHeldRef.current = false;
    };
    const onBlur = () => { spaceHeldRef.current = false; };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("blur", onBlur);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("blur", onBlur);
    };
  }, []);

  // Non-passive wheel zoom: React synthetic onWheel is passive, so attach native { passive: false } to prevent scroll chaining.
  const zoomRef = useRef(zoom);
  zoomRef.current = zoom;
  const onZoomRef = useRef(onZoomChange);
  onZoomRef.current = onZoomChange;
  useEffect(() => {
    const vp = viewportRef.current;
    if (!vp) return;
    const onNativeWheel = (e: WheelEvent) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.09 : 1 / 1.09;
      const next = Math.max(0.3, Math.min(2.2, Number(((zoomRef.current || 1) * factor).toFixed(2))));
      onZoomRef.current(next);
    };
    vp.addEventListener("wheel", onNativeWheel, { passive: false });
    return () => vp.removeEventListener("wheel", onNativeWheel);
  }, [viewportRef]);

  // Middle-drag or Space+drag viewport pan
  const onViewportPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    const vp = viewportRef.current;
    if (vp && (e.button === 1 || (e.button === 0 && spaceHeldRef.current))) {
      e.preventDefault();
      const sx = e.clientX;
      const sy = e.clientY;
      const sl = vp.scrollLeft;
      const st = vp.scrollTop;
      vp.style.cursor = "grabbing";
      const onMove = (ev: PointerEvent) => {
        vp.scrollLeft = sl - (ev.clientX - sx);
        vp.scrollTop = st - (ev.clientY - sy);
      };
      const onUp = () => {
        vp.style.cursor = "";
        window.removeEventListener("pointermove", onMove);
        window.removeEventListener("pointerup", onUp);
      };
      window.addEventListener("pointermove", onMove);
      window.addEventListener("pointerup", onUp);
      return;
    }
    const target = e.target as HTMLElement;
    if (target === vp || target.classList.contains("wb-artboard") || target.classList.contains("wb-svg-layer")) {
      onSelect(null);
      setEditingNodeId(null);
    }
  };

  const snapVal = (v: number) => (snap ? Math.round(v / 4) * 4 : Math.round(v));

  const startMove = (
    kind: "node" | "group" | "annotation",
    id: string,
    origX: number,
    origY: number,
    origW: number,
    origH: number,
    locked?: boolean,
  ) => (e: React.PointerEvent) => {
    if (e.button !== 0 || spaceHeldRef.current) return;
    if ((e.target as HTMLElement).closest(".wb-handle") || (e.target as HTMLElement).closest(".wb-port") || (e.target as HTMLElement).closest(".wb-inline-editor")) {
      return;
    }
    e.stopPropagation();

    if (kind === "node" && tool === "connect") {
      onNodeConnectClick(id);
      return;
    }

    onSelect({ type: kind, id });
    if (locked) return;

    const sx = e.clientX;
    const sy = e.clientY;
    const scale = zoom || 1;
    let moved = false;

    const onMove = (ev: PointerEvent) => {
      const dx = (ev.clientX - sx) / scale;
      const dy = (ev.clientY - sy) / scale;
      if (!moved && Math.hypot(dx, dy) > 3) {
        fs.pushWorkbenchUndo();
        moved = true;
      }
      if (!moved) return;

      let nx = snapVal(origX + dx);
      let ny = snapVal(origY + dy);
      let gx: number | null = null;
      let gy: number | null = null;

      if (kind === "node" && snap && scene) {
        const cx = nx + origW / 2;
        const cy = ny + origH / 2;
        for (const other of scene.nodes) {
          if (other.id === id || other.hidden) continue;
          const ocx = other.x + other.w / 2;
          const ocy = other.y + other.h / 2;
          if (Math.abs(cx - ocx) <= 6) {
            nx = Math.round(ocx - origW / 2);
            gx = ocx;
          }
          if (Math.abs(cy - ocy) <= 6) {
            ny = Math.round(ocy - origH / 2);
            gy = ocy;
          }
        }
      }
      setGuides({ x: gx, y: gy });

      fs.updateActiveWbItem((prev) => {
        if (kind === "node" && prev.scene) {
          const n = prev.scene.nodes.find((x) => x.id === id);
          if (n) {
            n.x = nx;
            n.y = ny;
          }
        } else if (kind === "group" && prev.scene) {
          const g = prev.scene.groups.find((x) => x.id === id);
          if (g) {
            g.x = nx;
            g.y = ny;
          }
        } else if (kind === "annotation") {
          const a = prev.annotations.find((x) => x.id === id);
          if (a) {
            a.x = nx;
            a.y = ny;
          }
        }
        return prev;
      }, false, item.key);
    };

    const onUp = () => {
      setGuides({ x: null, y: null });
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
  };

  const startResize = (
    kind: "node" | "group" | "annotation",
    id: string,
    corner: "nw" | "ne" | "sw" | "se",
    orig: { x: number; y: number; w: number; h: number },
  ) => (e: React.PointerEvent) => {
    e.stopPropagation();
    e.preventDefault();
    const sx = e.clientX;
    const sy = e.clientY;
    const scale = zoom || 1;
    const minW = kind === "group" ? 120 : 70;
    const minH = kind === "group" ? 80 : 30;
    fs.pushWorkbenchUndo();

    const onMove = (ev: PointerEvent) => {
      const dx = (ev.clientX - sx) / scale;
      const dy = (ev.clientY - sy) / scale;
      let { x, y, w, h } = orig;
      if (corner.includes("e")) w = Math.max(minW, snapVal(orig.w + dx));
      if (corner.includes("s")) h = Math.max(minH, snapVal(orig.h + dy));
      if (corner.includes("w")) {
        const nw = Math.max(minW, snapVal(orig.w - dx));
        x = orig.x + (orig.w - nw);
        w = nw;
      }
      if (corner.includes("n")) {
        const nh = Math.max(minH, snapVal(orig.h - dy));
        y = orig.y + (orig.h - nh);
        h = nh;
      }
      fs.updateActiveWbItem((prev) => {
        if (kind === "node" && prev.scene) {
          const n = prev.scene.nodes.find((it) => it.id === id);
          if (n) Object.assign(n, { x, y, w, h });
        } else if (kind === "group" && prev.scene) {
          const g = prev.scene.groups.find((it) => it.id === id);
          if (g) Object.assign(g, { x, y, w, h });
        } else if (kind === "annotation") {
          const a = prev.annotations.find((it) => it.id === id);
          if (a) Object.assign(a, { x, y, w, h });
        }
        return prev;
      }, false, item.key);
    };
    const onUp = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
  };

  const nodeMap = useMemo(() => {
    const m = new Map<string, SceneNode>();
    (scene?.nodes || []).forEach((n) => {
      if (!n.hidden) m.set(n.id, n);
    });
    return m;
  }, [scene]);

  const renderHandles = (kind: "node" | "group" | "annotation", id: string, rect: { x: number; y: number; w: number; h: number }) => (
    <>
      {(["nw", "ne", "sw", "se"] as const).map((corner) => (
        <span key={corner} className={`wb-handle ${corner}`} onPointerDown={startResize(kind, id, corner, rect)} />
      ))}
    </>
  );

  return (
    <div className="wb-viewport" id="wb-viewport" ref={viewportRef} onPointerDown={onViewportPointerDown}>
      <div className="wb-artboard-space" style={{ width: Math.ceil(artW * zoom) }}>
        <div className="wb-artboard-meta" title={`画板 · ${artW} × ${artH} px`}>
          <span className="wb-artboard-meta-size">
            画板 · {artW} × {artH} px
          </span>
          {tool === "connect" && (
            <span className="badge badge-brand">
              {connectFromId ? "点击目标节点完成连线" : "点击起点节点发起连线"}
            </span>
          )}
        </div>
        <div
          className="wb-artboard-stage"
          style={{ width: Math.ceil(artW * zoom), height: Math.ceil(artH * zoom) }}
        >
          <div
            className={`wb-artboard-wrap${grayscale ? " grayscale-preview" : ""}`}
            id="wb-artboard-wrap"
            style={{ position: "absolute", top: 0, left: 0, transformOrigin: "top left", transform: `scale(${zoom})` }}
          >
            <div
              className={`wb-artboard${showGrid ? " show-grid" : ""}${tool === "connect" ? " wb-linking-mode" : ""}${editingStyle ? " editing-style" : ""}`}
          id="wb-artboard"
          style={{
            width: artW,
            height: artH,
            backgroundColor: item.mode === "scene" ? scene?.canvas?.bg || "#FFFFFF" : "#FFFFFF",
          }}
        >
          {item.mode === "scene" && scene ? (
            <>
              {/* Groups */}
              {(scene.groups || [])
                .filter((g) => !g.hidden)
                .map((g: SceneGroup) => {
                  const rc = slotColors(g.role, tokens.slots);
                  const isSel = selection?.type === "group" && selection.id === g.id;
                  return (
                    <div
                      key={g.id}
                      className={`wb-group-box${isSel ? " selected" : ""}`}
                      style={{
                        left: g.x,
                        top: g.y,
                        width: g.w,
                        height: g.h,
                        background: g.fill || rc.soft,
                        opacity: 0.92,
                        border: `1.5px ${g.dashed ? "dashed" : "solid"} ${g.stroke || rc.solid}`,
                        borderRadius: 12,
                      }}
                      onPointerDown={startMove("group", g.id, g.x, g.y, g.w, g.h, g.locked)}
                    >
                      {g.label && (
                        <span className="wb-group-title" style={{ background: g.stroke || rc.solid, color: "#FFFFFF" }}>
                          {g.label}
                        </span>
                      )}
                      {isSel && !g.locked && renderHandles("group", g.id, g)}
                    </div>
                  );
                })}

              {/* Edges SVG Layer */}
              <svg className="wb-svg-layer" viewBox={`0 0 ${artW} ${artH}`} width={artW} height={artH}>
                <defs>
                  {(scene.edges || []).map((e, idx) => {
                    const stroke = e.color || tokens.neutral.wireStroke;
                    return (
                      <marker
                        key={e.id}
                        id={`wb_arr_${idx}`}
                        viewBox="0 0 10 10"
                        refX="8.5"
                        refY="5"
                        markerWidth="6.5"
                        markerHeight="6.5"
                        orient="auto-start-reverse"
                      >
                        <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill={stroke} />
                      </marker>
                    );
                  })}
                </defs>
                {(scene.edges || []).map((e: SceneEdge, idx: number) => {
                  if (e.hidden) return null;
                  const geom = computeEdgePath(e, nodeMap);
                  if (!geom) return null;
                  const isSel = selection?.type === "edge" && selection.id === e.id;
                  const stroke = e.color || tokens.neutral.wireStroke;
                  const sw = e.sw || 1.7;
                  return (
                    <g key={e.id}>
                      <path
                        className="edge-hit"
                        d={geom.d}
                        fill="none"
                        stroke="transparent"
                        strokeWidth={14}
                        onPointerDown={(ev) => {
                          ev.stopPropagation();
                          onSelect({ type: "edge", id: e.id });
                        }}
                      />
                      <path
                        d={geom.d}
                        fill="none"
                        stroke={stroke}
                        strokeWidth={sw}
                        strokeDasharray={e.dashed ? "5 4" : undefined}
                        markerEnd={e.arrow === "none" ? undefined : `url(#wb_arr_${idx})`}
                        markerStart={e.arrow === "both" ? `url(#wb_arr_${idx})` : undefined}
                        strokeLinejoin="round"
                        style={{ pointerEvents: "none" }}
                      />
                      {isSel && (
                        <>
                          <circle
                            className="wb-sel-chrome"
                            cx={geom.p1.x}
                            cy={geom.p1.y}
                            r={4.5}
                            fill="#FFFFFF"
                            stroke="#2563EB"
                            strokeWidth={2}
                            style={{ pointerEvents: "none" }}
                          />
                          <circle
                            className="wb-sel-chrome"
                            cx={geom.p2.x}
                            cy={geom.p2.y}
                            r={4.5}
                            fill="#FFFFFF"
                            stroke="#2563EB"
                            strokeWidth={2}
                            style={{ pointerEvents: "none" }}
                          />
                        </>
                      )}
                      {e.label && (
                        <>
                          <rect
                            x={geom.mid.x - Math.max(22, e.label.length * 5.6 + 8)}
                            y={geom.mid.y - 10}
                            width={Math.max(44, e.label.length * 11.2 + 16)}
                            height={19}
                            rx={5}
                            fill="#FFFFFF"
                            stroke={stroke}
                            strokeOpacity={0.45}
                            strokeWidth={1}
                            style={{ pointerEvents: "none" }}
                          />
                          <text
                            x={geom.mid.x}
                            y={geom.mid.y + 3.5}
                            textAnchor="middle"
                            fill={stroke}
                            fontSize={10.5}
                            fontWeight={600}
                            style={{ pointerEvents: "none" }}
                          >
                            {e.label}
                          </text>
                        </>
                      )}
                    </g>
                  );
                })}
              </svg>

              {/* Nodes Layer */}
              {(scene.nodes || [])
                .filter((n) => !n.hidden)
                .map((n: SceneNode) => {
                  const st = n.style || {};
                  const rc = slotColors(n.role, tokens.slots);
                  const isSel = selection?.type === "node" && selection.id === n.id;
                  const isConnSrc = tool === "connect" && connectFromId === n.id;
                  const emph = Boolean(st.emphasized || n.kind === "pill");
                  const fill = st.fill || (emph ? rc.solid : rc.soft);
                  const stroke = st.stroke || rc.solid;
                  const textCol = st.textColor || (emph ? "#FFFFFF" : rc.ink);
                  const subCol = st.textColor || (emph ? "#F8FAFC" : "#475569");
                  const radius = n.kind === "pill" ? Math.min(n.h / 2, 28) : st.r != null ? st.r : 9;
                  const bg = n.kind === "card" && !st.fill && !st.emphasized ? "#FFFFFF" : fill;
                  const isDiamond = n.kind === "diamond";
                  const isRule = n.kind === "rule";
                  const ic = n.icon ? fs.iconMap.get(n.icon) : undefined;
                  const mathHtml = n.formula ? renderMathHtml(n.formula) : "";

                  return (
                    <div
                      key={n.id}
                      className={`wb-node${isSel ? " selected" : ""}${isConnSrc ? " connect-source" : ""}`}
                      style={{
                        left: n.x,
                        top: n.y,
                        width: n.w,
                        height: n.h,
                        background: isDiamond || isRule ? "transparent" : bg,
                        border: isDiamond || isRule ? "none" : `${st.sw ?? 1.5}px ${st.dash ? "dashed" : "solid"} ${stroke}`,
                        borderRadius: radius,
                        color: textCol,
                        opacity: (st.alpha ?? 100) / 100,
                        fontFamily: fontStack(st.fontFamily),
                        fontSize: st.fontSize || 13,
                        fontWeight: st.bold === false ? 500 : 700,
                        fontStyle: st.italic ? "italic" : "normal",
                        textDecoration: st.underline ? "underline" : "none",
                        textAlign: st.align || "center",
                      }}
                      onPointerDown={startMove("node", n.id, n.x, n.y, n.w, n.h, n.locked)}
                      onDoubleClick={(ev) => {
                        ev.stopPropagation();
                        setEditingNodeId(n.id);
                      }}
                    >
                      {n.kind === "card" && (
                        <div
                          style={{
                            position: "absolute",
                            top: 0,
                            left: 0,
                            right: 0,
                            height: 6,
                            background: stroke,
                            borderRadius: `${radius}px ${radius}px 0 0`,
                            pointerEvents: "none",
                          }}
                        />
                      )}
                      {isDiamond && (
                        <svg viewBox="0 0 100 100" preserveAspectRatio="none" style={{ position: "absolute", inset: 0, width: "100%", height: "100%", pointerEvents: "none" }}>
                          <polygon points="50,2 98,50 50,98 2,50" fill={fill} stroke={stroke} strokeWidth={(st.sw ?? 1.5) * 1.6} />
                        </svg>
                      )}
                      {isRule && <div style={{ width: "100%", height: Math.max(1.5, st.sw ?? 1.8), background: stroke }} />}

                      {!isRule && (
                        <>
                          {ic && (
                            <div className="wb-node-icon" style={{ color: emph ? textCol : stroke, position: "relative", zIndex: 2 }}>
                              <span dangerouslySetInnerHTML={{ __html: renderIconSvg(ic, 16, "currentColor") }} />
                            </div>
                          )}
                          <div className="wb-node-label" style={{ position: "relative", zIndex: 2 }}>
                            {n.label}
                          </div>
                          {n.secondary && (
                            <div
                              className="wb-node-sub"
                              style={{
                                position: "relative",
                                zIndex: 2,
                                fontSize: Math.max(10, (st.fontSize || 13) - 2.2),
                                color: subCol,
                                fontWeight: 500,
                              }}
                            >
                              {n.secondary}
                            </div>
                          )}
                          {mathHtml && (
                            <div
                              className="wb-node-math"
                              style={{
                                position: "relative",
                                zIndex: 2,
                                color: emph ? textCol : stroke,
                                fontSize: Math.max(10, (st.fontSize || 13) - 1.5),
                              }}
                              dangerouslySetInnerHTML={{ __html: mathHtml }}
                            />
                          )}
                        </>
                      )}

                      {editingNodeId === n.id && (
                        <textarea
                          className="wb-inline-editor"
                          autoFocus
                          value={n.label}
                          onChange={(ev) =>
                            fs.updateActiveWbItem((prev) => {
                              const target = prev.scene?.nodes.find((x) => x.id === n.id);
                              if (target) target.label = ev.target.value;
                              return prev;
                            }, true, item.key)
                          }
                          onBlur={() => setEditingNodeId(null)}
                          onKeyDown={(ev) => {
                            if (ev.key === "Enter" && !ev.shiftKey) {
                              ev.preventDefault();
                              setEditingNodeId(null);
                            }
                            if (ev.key === "Escape") setEditingNodeId(null);
                          }}
                        />
                      )}

                      {(["top", "right", "bottom", "left"] as const).map((side) => (
                        <span
                          key={side}
                          className={`wb-port ${side}`}
                          title="点击发起/连接连线"
                          onPointerDown={(ev) => {
                            ev.stopPropagation();
                            onPortClick(n.id, side);
                          }}
                        />
                      ))}

                      {isSel && !n.locked && renderHandles("node", n.id, n)}
                    </div>
                  );
                })}

              {/* Smart alignment guides */}
              {guides.x != null && <div className="wb-guide-v" style={{ left: guides.x }} />}
              {guides.y != null && <div className="wb-guide-h" style={{ top: guides.y }} />}
            </>
          ) : (
            /* Mode B: Data Chart Base + Draggable Vector Overlays */
            <>
              <div className="wb-data-chart-base">
                {!chartError && (chartImage || item.previewUrl) ? (
                  <img src={chartImage || item.previewUrl} alt={item.title} />
                ) : (
                  <div className="wb-chart-status" role="status">
                    {chartError || "正在读取图表底图…"}
                    {chartError && <button type="button" className="btn btn-sm" onClick={retryChart}>重新加载</button>}
                  </div>
                )}
              </div>

              {(item.annotations || []).map((ov: DataChartOverlayAnnotation) => {
                const isSel = selection?.type === "annotation" && selection.id === ov.id;
                const w = ov.w || 180;
                const h = ov.h || 46;
                const col = ov.color || tokens.slots[0].solid;

                if (ov.kind === "highlight") {
                  return (
                    <div
                      key={ov.id}
                      className={`wb-overlay-item${isSel ? " selected" : ""}`}
                      style={{
                        left: ov.x,
                        top: ov.y,
                        width: w,
                        height: h,
                        border: `2px dashed ${col}`,
                        background: ov.bg || "rgba(37,99,235,0.08)",
                        borderRadius: 8,
                        display: "flex",
                        alignItems: "flex-start",
                        justifyContent: "flex-end",
                        padding: "4px 7px",
                      }}
                      onPointerDown={startMove("annotation", ov.id, ov.x, ov.y, w, h, false)}
                    >
                      <span
                        style={{
                          fontSize: ov.fontSize || 11.5,
                          fontWeight: 700,
                          color: col,
                          background: "#FFFFFF",
                          padding: "1px 6px",
                          borderRadius: 4,
                        }}
                      >
                        {ov.text || "重点关注区"}
                      </span>
                      {isSel && renderHandles("annotation", ov.id, { x: ov.x, y: ov.y, w, h })}
                    </div>
                  );
                }

                if (ov.kind === "bracket" || ov.kind === "star") {
                  return (
                    <div
                      key={ov.id}
                      className={`wb-overlay-item${isSel ? " selected" : ""}`}
                      style={{
                        left: ov.x,
                        top: ov.y,
                        width: w,
                        height: h,
                        display: "flex",
                        flexDirection: "column",
                        alignItems: "center",
                      }}
                      onPointerDown={startMove("annotation", ov.id, ov.x, ov.y, w, h, false)}
                    >
                      <span style={{ fontSize: ov.fontSize || 12, fontWeight: 700, color: ov.color || "#0F172A" }}>
                        {ov.text || "p < 0.01 **"}
                      </span>
                      <div
                        style={{
                          width: "100%",
                          flex: 1,
                          borderTop: `2px solid ${ov.color || "#0F172A"}`,
                          borderLeft: `2px solid ${ov.color || "#0F172A"}`,
                          borderRight: `2px solid ${ov.color || "#0F172A"}`,
                          marginTop: 2,
                        }}
                      />
                      {isSel && (
                        <span
                          className="wb-handle se"
                          onPointerDown={startResize("annotation", ov.id, "se", { x: ov.x, y: ov.y, w, h })}
                        />
                      )}
                    </div>
                  );
                }

                const mathHtml = ov.formula ? renderMathHtml(ov.formula) : "";
                return (
                  <div
                    key={ov.id}
                    className={`wb-overlay-item${isSel ? " selected" : ""}`}
                    style={{
                      left: ov.x,
                      top: ov.y,
                      width: w,
                      minHeight: h,
                      background: ov.bg || "#FFFFFF",
                      border: `1.6px solid ${col}`,
                      color: col,
                      borderRadius: 8,
                      padding: "6px 10px",
                      fontSize: ov.fontSize || 12.5,
                      fontWeight: 700,
                      boxShadow: "0 4px 12px rgba(15,23,42,0.10)",
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      justifyContent: "center",
                      gap: 2,
                    }}
                    onPointerDown={startMove("annotation", ov.id, ov.x, ov.y, w, h, false)}
                  >
                    <div>{ov.text || "标注文本"}</div>
                    {mathHtml && <div dangerouslySetInnerHTML={{ __html: mathHtml }} />}
                    {isSel && (
                      <span
                        className="wb-handle se"
                        onPointerDown={startResize("annotation", ov.id, "se", { x: ov.x, y: ov.y, w, h })}
                      />
                    )}
                  </div>
                );
              })}
            </>
          )}
        </div>
      </div>
        </div>
      </div>
    </div>
  );
}
