/* Non-blocking draggable & resizable Atlas floating preview windows matching prototype 1:1. */

import React, { useEffect, useRef } from "react";
import { ChartSvgStage, FlowchartHtmlStage } from "./TemplateVectorStage";
import { renderChartSvg } from "../../lib/figures/chartSvg";
import { renderSceneToSvg } from "../../lib/figures/flowchartSvg";
import { useFigureStudio } from "../../state/FigureStudioContext";
import { Icon } from "../common/Icon";

export function AtlasFloatingPreviews() {
  const fs = useFigureStudio();
  const dragCleanupRef = useRef<(() => void) | null>(null);
  useEffect(() => {
    return () => {
      dragCleanupRef.current?.();
      dragCleanupRef.current = null;
    };
  }, []);

  const visible = fs.floatingPreviews.filter((w) => !w.minimized);
  if (!visible.length) return null;

  const startDrag = (id: string, origX: number, origY: number) => (e: React.PointerEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest("button")) return;
    e.preventDefault();
    fs.bringFloatingPreviewFront(id);
    const sx = e.clientX;
    const sy = e.clientY;
    const onMove = (ev: PointerEvent) => {
      fs.updateFloatingPreviewRect(id, {
        x: Math.max(8, Math.min(window.innerWidth - 140, origX + (ev.clientX - sx))),
        y: Math.max(8, Math.min(window.innerHeight - 60, origY + (ev.clientY - sy))),
      });
    };
    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      if (dragCleanupRef.current === cleanup) dragCleanupRef.current = null;
    };
    const onUp = () => {
      cleanup();
    };
    dragCleanupRef.current?.();
    dragCleanupRef.current = cleanup;
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
  };

  const startResize = (id: string, origW: number, origH: number) => (e: React.PointerEvent<HTMLDivElement>) => {
    e.stopPropagation();
    e.preventDefault();
    fs.bringFloatingPreviewFront(id);
    const sx = e.clientX;
    const sy = e.clientY;
    const onMove = (ev: PointerEvent) => {
      fs.updateFloatingPreviewRect(id, {
        w: Math.max(360, Math.min(window.innerWidth - 40, origW + (ev.clientX - sx))),
        h: Math.max(260, Math.min(window.innerHeight - 40, origH + (ev.clientY - sy))),
      });
    };
    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      if (dragCleanupRef.current === cleanup) dragCleanupRef.current = null;
    };
    const onUp = () => {
      cleanup();
    };
    dragCleanupRef.current?.();
    dragCleanupRef.current = cleanup;
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
  };

  return (
    <div className="floating-previews-layer" id="floating-previews-layer">
      {visible.map((win) => {
        let svgMarkup = "";
        const fc = win.kind === "flowchart" ? fs.flowcharts.find((t) => t.id === win.targetId) : undefined;
        const ch = win.kind === "chart" ? fs.charts.find((c) => c.id === win.targetId) : undefined;
        const useHtmlFc = Boolean(fc && (fc.render_mode === "html" || !fc.scene));
        const useRealSvgCh = Boolean(ch && ch.svg_file);
        if (fc?.scene && !useHtmlFc) {
          svgMarkup = renderSceneToSvg(fc.scene, fs.activeTokens, {
            useCssVars: false,
            iconMap: fs.iconMap,
            markerPrefix: `fp_${win.targetId.replace(/[^a-zA-Z0-9]/g, "")}`,
          });
        } else if (ch && !useRealSvgCh) {
          svgMarkup = renderChartSvg(ch, fs.activeTokens, {});
        }

        return (
          <div
            key={win.id}
            className="float-preview-win"
            style={{ left: win.x, top: win.y, width: win.w, height: win.h, zIndex: win.z }}
            onPointerDown={() => fs.bringFloatingPreviewFront(win.id)}
          >
            <div className="float-win-head" onPointerDown={startDrag(win.id, win.x, win.y)}>
              <div style={{ display: "flex", alignItems: "center", gap: 6, minWidth: 0 }}>
                <span className={`badge ${win.kind === "flowchart" ? "badge-brand" : "badge-green"}`}>
                  {win.kind === "flowchart" ? "流程图" : "数据图"}
                </span>
                {((fc?.tags || ch?.tags) || []).map((tag) => (
                  <span key={tag} className="atlas-tag-chip">
                    {tag}
                  </span>
                ))}
                <strong className="truncate" style={{ fontSize: 12.5 }}>
                  {win.title}
                </strong>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 4, flexShrink: 0 }}>
                <button
                  type="button"
                  className="btn btn-xs btn-soft"
                  onClick={(e) => {
                    e.stopPropagation();
                    fs.minimizeFloatingPreview(win.id);
                    if (fc) fs.openFlowchartInWorkbench(fc);
                    else if (ch) fs.openDataChartInWorkbench(ch);
                  }}
                >
                  进工作台
                </button>
                <button
                  type="button"
                  className="btn btn-xs btn-ghost"
                  title="缩小至分类栏下方"
                  onClick={(e) => {
                    e.stopPropagation();
                    fs.minimizeFloatingPreview(win.id);
                  }}
                >
                  －
                </button>
                <button
                  type="button"
                  className="btn btn-xs btn-ghost"
                  title="关闭"
                  onClick={(e) => {
                    e.stopPropagation();
                    fs.closeFloatingPreview(win.id);
                  }}
                >
                  <Icon name="x" size={12} />
                </button>
              </div>
            </div>
            <div className="float-win-body">
              {useHtmlFc && fc ? (
                <FlowchartHtmlStage
                  templateId={fc.id}
                  widthPx={fc.width_px}
                  heightPx={fc.height_px}
                  eager
                />
              ) : useRealSvgCh && ch ? (
                <ChartSvgStage chartId={ch.id} scope={ch.scope} eager />
              ) : (
                <div style={{ width: "100%", height: "100%" }} dangerouslySetInnerHTML={{ __html: svgMarkup }} />
              )}
            </div>
            <div
              className="float-win-resize"
              title="拖动右下角缩放"
              onPointerDown={startResize(win.id, win.w, win.h)}
            />
          </div>
        );
      })}
    </div>
  );
}
