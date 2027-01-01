/* Interactive figure stage with point/box annotation, 8-handle resize, below-box auto-grow editor, and composer sync. */

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { clampPct, coordinateRegionLabel, pointFrameBounds, type BoxBounds } from "../../lib/figureGeometry";
import { useFigureStudio } from "../../state/FigureStudioContext";
import { useStudio } from "../../state/StudioContext";
import type { FigureItem, FigurePin, ViewerWindow, WorkItem } from "../../types/studio";
import { DiagramSvg } from "../common/DiagramSvg";
import { Icon } from "../common/Icon";

/** Compute a box-resize patch for keyboard arrow nudging on a pin handle.
 *  Horizontal arrows only adjust west/east edges; vertical arrows only adjust north/south edges.
 *  Always upgrades mode to "box" and recomputes center (cx, cy) and regionLabel. */
export function computeKeyboardPinResize(
  pin: Pick<FigurePin, "mode" | "cx" | "cy" | "x1" | "y1" | "x2" | "y2">,
  handle: string,
  key: string,
  shiftKey = false,
): Partial<FigurePin> | null {
  if (!["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(key)) return null;
  const curBox: BoxBounds =
    pin.mode === "box" &&
    pin.x1 !== undefined &&
    pin.y1 !== undefined &&
    pin.x2 !== undefined &&
    pin.y2 !== undefined
      ? { x1: pin.x1, y1: pin.y1, x2: pin.x2, y2: pin.y2 }
      : pointFrameBounds(pin);
  const step = shiftKey ? 4 : 1;
  const isHoriz = key === "ArrowLeft" || key === "ArrowRight";
  const isVert = key === "ArrowUp" || key === "ArrowDown";
  const dx = key === "ArrowLeft" ? -step : key === "ArrowRight" ? step : 0;
  const dy = key === "ArrowUp" ? -step : key === "ArrowDown" ? step : 0;

  let { x1, y1, x2, y2 } = curBox;
  let changed = false;
  if (isHoriz && handle.includes("w")) {
    x1 = Math.max(1, Math.min(curBox.x2 - 4, curBox.x1 + dx));
    changed = true;
  }
  if (isHoriz && handle.includes("e")) {
    x2 = Math.min(99, Math.max(curBox.x1 + 4, curBox.x2 + dx));
    changed = true;
  }
  if (isVert && handle.includes("n")) {
    y1 = Math.max(1, Math.min(curBox.y2 - 4, curBox.y1 + dy));
    changed = true;
  }
  if (isVert && handle.includes("s")) {
    y2 = Math.min(99, Math.max(curBox.y1 + 4, curBox.y2 + dy));
    changed = true;
  }
  if (!changed) return null;
  if (x1 >= x2 - 3 || y1 >= y2 - 3) return null;
  const box: BoxBounds = { x1, y1, x2, y2 };
  const cx = Math.round((x1 + x2) / 2);
  const cy = Math.round((y1 + y2) / 2);
  return {
    mode: "box",
    x1,
    y1,
    x2,
    y2,
    cx,
    cy,
    regionLabel: coordinateRegionLabel(cx, cy, box),
  };
}

/** Resolve the figure metadata for opening a viewer in the Figure Workbench, with a clean fallback
 *  when the figure isn't indexed in the primary workspace figures list (e.g. legacy or uncached history version). */
export function resolveViewerFigureForWorkbench(
  vw: Pick<ViewerWindow, "projectId" | "figId" | "title" | "sourceFile" | "stage" | "section" | "format" | "size" | "tplId" | "palette" | "caption" | "previewUrl">,
  works: Array<Pick<WorkItem, "id" | "figures">>,
  fallbackPalette: string,
): FigureItem | null {
  if (!vw.figId) return null;
  const proj = vw.projectId ? works.find((w) => w.id === vw.projectId) : undefined;
  const indexed = proj?.figures.find((f) => f.id === vw.figId);
  if (indexed) return indexed;
  const baseTitle = vw.title.split(" · ")[0] || vw.title || vw.figId;
  return {
    id: vw.figId,
    file: vw.sourceFile || `figures/${vw.figId}.png`,
    stage: vw.stage || "论文配图",
    section: vw.section || "",
    format: vw.format || "PNG",
    size: vw.size || "",
    title: baseTitle,
    tplId: vw.tplId || "",
    palette: vw.palette || fallbackPalette,
    caption: vw.caption || baseTitle,
    previewUrl: vw.previewUrl,
  };
}

/** Preserve clean figure base title when opening the history modal from a version viewer ("Title · 版本 1"). */
export function resolveHistoryModalTitle(
  vw: Pick<ViewerWindow, "projectId" | "figId" | "title">,
  works: Array<Pick<WorkItem, "id" | "figures">>,
): string {
  const proj = vw.projectId ? works.find((w) => w.id === vw.projectId) : undefined;
  const indexed = vw.figId ? proj?.figures.find((f) => f.id === vw.figId) : undefined;
  return indexed?.title || vw.title.split(" · ")[0] || vw.title;
}

interface LiveDragBox {
  left: number;
  top: number;
  width: number;
  height: number;
}

interface PinOverride {
  pinId: string;
  mode: "box" | "point";
  box?: BoxBounds;
  cx?: number;
  cy?: number;
}

export function FigureViewerBody({ vw }: { vw: ViewerWindow }) {
  const {
    atlasPalette,
    openFileLocation,
    setViewerDraftPin,
    selectViewerPin,
    confirmFigPin,
    updateFigPinNote,
    updateFigPinGeometry,
    deleteFigPin,
    showToast,
    armSuppressClick,
    works,
  } = useStudio();
  const figStudio = useFigureStudio();

  const stageRef = useRef<HTMLDivElement>(null);
  const overlayRef = useRef<HTMLDivElement>(null);
  const readImageRect = () => {
    const graphic = stageRef.current?.querySelector("img, svg[data-diagram]");
    if (graphic instanceof HTMLImageElement && !graphic.naturalWidth) return null;
    const rect = graphic?.getBoundingClientRect();
    return rect && rect.width > 0 && rect.height > 0 ? rect : null;
  };
  useLayoutEffect(() => {
    const stage = stageRef.current;
    const layer = overlayRef.current;
    if (!stage || !layer) return;
    const layoutPins = () => {
      const image = readImageRect();
      layer.style.visibility = image ? "visible" : "hidden";
      if (!image) return;
      const outer = stage.getBoundingClientRect();
      layer.style.left = `${image.left - outer.left - stage.clientLeft}px`;
      layer.style.top = `${image.top - outer.top - stage.clientTop}px`;
      layer.style.width = `${image.width}px`;
      layer.style.height = `${image.height}px`;
    };
    const observer = new ResizeObserver(layoutPins);
    observer.observe(stage);
    const watch = () => {
      const graphic = stage.querySelector("img, svg[data-diagram]");
      if (graphic) observer.observe(graphic);
      layoutPins();
    };
    const changes = new MutationObserver(watch);
    changes.observe(stage, { childList: true, subtree: true });
    stage.addEventListener("load", layoutPins, true);
    watch();
    return () => {
      observer.disconnect();
      changes.disconnect();
      stage.removeEventListener("load", layoutPins, true);
    };
  }, [vw.previewUrl]);
  const draftInputRef = useRef<HTMLInputElement>(null);
  const dragCleanupRef = useRef<(() => void) | null>(null);
  const [draftNote, setDraftNote] = useState("");
  const [liveDragBox, setLiveDragBox] = useState<LiveDragBox | null>(null);
  const [pinOverride, setPinOverride] = useState<PinOverride | null>(null);
  const prevNoteMapRef = useRef<Record<string, string>>({});
  const regenKey = vw.projectId && vw.figId ? `${vw.projectId}:${vw.figId}` : "";
  const regenState = regenKey ? figStudio.regeneratingFigs[regenKey] : undefined;
  const isRegening = Boolean(regenState);
  const regenOwnerWork = vw.projectId ? works.find((w) => w.id === vw.projectId) : undefined;
  const isPipelineRunning = regenOwnerWork?.status === "running";
  const regenLabel = regenState && regenState.elapsedSec > 0 ? `生成中 ${regenState.elapsedSec}s` : "生成中...";
  const isDemoWork = Boolean(vw.projectId && works.find((w) => w.id === vw.projectId)?.isDemo);

  useEffect(() => {
    return () => {
      dragCleanupRef.current?.();
      dragCleanupRef.current = null;
    };
  }, []);

  const draftKey = vw.draftPin
    ? `${vw.draftPin.mode}:${vw.draftPin.cx}:${vw.draftPin.cy}:${vw.draftPin.x1 ?? ""}:${vw.draftPin.y1 ?? ""}:${vw.draftPin.x2 ?? ""}:${vw.draftPin.y2 ?? ""}`
    : "";
  useEffect(() => {
    if (vw.draftPin) {
      setDraftNote(vw.draftPin.note || "");
      const raf = window.requestAnimationFrame(() => draftInputRef.current?.focus());
      return () => window.cancelAnimationFrame(raf);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [draftKey]);

  const startStagePick = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    const target = e.target as HTMLElement;
    if (
      target.closest("[data-fig-popover]") ||
      target.closest(".fig-pin-bar") ||
      target.closest("[data-fig-pin]") ||
      target.closest("[data-pin-handle]") ||
      target.closest("button")
    ) {
      return;
    }
    const rect = readImageRect();
    if (!rect) return;
    const sx = e.clientX;
    const sy = e.clientY;
    if (sx < rect.left || sx > rect.right || sy < rect.top || sy > rect.bottom) return;
    let cx = sx;
    let cy = sy;
    let moved = false;
    const hadSelected = Boolean(vw.selectedPinId);

    const onMove = (ev: PointerEvent) => {
      cx = ev.clientX;
      cy = ev.clientY;
      if (!moved && Math.hypot(cx - sx, cy - sy) > 10) moved = true;
      if (moved) {
        const x1 = Math.max(0, Math.min(rect.width, Math.min(sx, cx) - rect.left));
        const y1 = Math.max(0, Math.min(rect.height, Math.min(sy, cy) - rect.top));
        const x2 = Math.max(0, Math.min(rect.width, Math.max(sx, cx) - rect.left));
        const y2 = Math.max(0, Math.min(rect.height, Math.max(sy, cy) - rect.top));
        setLiveDragBox({
          left: (x1 / rect.width) * 100,
          top: (y1 / rect.height) * 100,
          width: ((x2 - x1) / rect.width) * 100,
          height: ((y2 - y1) / rect.height) * 100,
        });
      }
    };

    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onCancel);
      dragCleanupRef.current = null;
    };

    const onCancel = () => {
      cleanup();
      setLiveDragBox(null);
    };

    const onUp = () => {
      cleanup();
      setLiveDragBox(null);

      if (!moved && hadSelected) {
        selectViewerPin(vw.id, null);
        return;
      }

      if (moved) {
        const x1 = clampPct(((Math.min(sx, cx) - rect.left) / rect.width) * 100);
        const y1 = clampPct(((Math.min(sy, cy) - rect.top) / rect.height) * 100);
        const x2 = clampPct(((Math.max(sx, cx) - rect.left) / rect.width) * 100);
        const y2 = clampPct(((Math.max(sy, cy) - rect.top) / rect.height) * 100);
        const box: BoxBounds = { x1, y1, x2, y2 };
        setViewerDraftPin(vw.id, {
          mode: "box",
          x1,
          y1,
          x2,
          y2,
          cx: Math.round((x1 + x2) / 2),
          cy: Math.round((y1 + y2) / 2),
          regionLabel: coordinateRegionLabel((x1 + x2) / 2, (y1 + y2) / 2, box),
          note: "",
        });
      } else {
        const xPct = clampPct(((sx - rect.left) / rect.width) * 100);
        const yPct = clampPct(((sy - rect.top) / rect.height) * 100);
        setViewerDraftPin(vw.id, {
          mode: "point",
          cx: xPct,
          cy: yPct,
          regionLabel: coordinateRegionLabel(xPct, yPct, null),
          note: "",
        });
      }
    };

    dragCleanupRef.current?.();
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onCancel);
    dragCleanupRef.current = cleanup;
  };

  const startPinMove = (e: React.PointerEvent, pin: FigurePin, isPointMarker: boolean) => {
    if (e.button !== 0) return;
    const target = e.target as HTMLElement;
    if (target.closest("button") || target.closest(".fig-pin-bar") || target.closest("[data-pin-handle]")) return;
    e.preventDefault();
    e.stopPropagation();

    const rect = readImageRect();
    if (!rect) return;
    if (rect.width <= 0 || rect.height <= 0) return;
    const startX = e.clientX;
    const startY = e.clientY;
    const orig: BoxBounds =
      pin.mode === "box" && pin.x1 !== undefined && pin.y1 !== undefined && pin.x2 !== undefined && pin.y2 !== undefined
        ? { x1: pin.x1, y1: pin.y1, x2: pin.x2, y2: pin.y2 }
        : pointFrameBounds(pin);
    const origPt = { cx: pin.cx, cy: pin.cy };
    let curBox = { ...orig };
    let curPt = { ...origPt };
    let moved = false;

    const onMove = (ev: PointerEvent) => {
      const dxPct = ((ev.clientX - startX) / rect.width) * 100;
      const dyPct = ((ev.clientY - startY) / rect.height) * 100;
      if (!moved && Math.hypot(ev.clientX - startX, ev.clientY - startY) > 4) moved = true;
      if (!moved) return;

      if (isPointMarker) {
        const cx = clampPct(origPt.cx + dxPct);
        const cy = clampPct(origPt.cy + dyPct);
        curPt = { cx, cy };
        setPinOverride({ pinId: pin.id, mode: "point", cx, cy });
      } else {
        const bw = orig.x2 - orig.x1;
        const bh = orig.y2 - orig.y1;
        const nx1 = Math.max(1, Math.min(99 - bw, orig.x1 + dxPct));
        const ny1 = Math.max(1, Math.min(99 - bh, orig.y1 + dyPct));
        curBox = {
          x1: Math.round(nx1),
          y1: Math.round(ny1),
          x2: Math.round(nx1 + bw),
          y2: Math.round(ny1 + bh),
        };
        curPt = { cx: Math.round((curBox.x1 + curBox.x2) / 2), cy: Math.round((curBox.y1 + curBox.y2) / 2) };
        setPinOverride({ pinId: pin.id, mode: "box", box: curBox });
      }
    };

    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onCancel);
      dragCleanupRef.current = null;
    };

    const onCancel = () => {
      cleanup();
      setPinOverride(null);
    };

    const onUp = () => {
      cleanup();
      setPinOverride(null);
      selectViewerPin(vw.id, pin.id);
      if (moved) {
        armSuppressClick();
        if (pin.mode === "box") {
          updateFigPinGeometry(vw.id, pin.id, {
            mode: "box",
            x1: curBox.x1,
            y1: curBox.y1,
            x2: curBox.x2,
            y2: curBox.y2,
            cx: curPt.cx,
            cy: curPt.cy,
            regionLabel: coordinateRegionLabel(curPt.cx, curPt.cy, curBox),
          });
        } else {
          updateFigPinGeometry(vw.id, pin.id, {
            cx: curPt.cx,
            cy: curPt.cy,
            regionLabel: coordinateRegionLabel(curPt.cx, curPt.cy, null),
          });
        }
      }
    };

    dragCleanupRef.current?.();
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onCancel);
    dragCleanupRef.current = cleanup;
  };

  const startPinResize = (e: React.PointerEvent, pin: FigurePin, handle: string) => {
    if (e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    const rect = readImageRect();
    if (!rect) return;
    if (rect.width <= 0 || rect.height <= 0) return;
    const startX = e.clientX;
    const startY = e.clientY;
    const orig: BoxBounds =
      pin.mode === "box" && pin.x1 !== undefined && pin.y1 !== undefined && pin.x2 !== undefined && pin.y2 !== undefined
        ? { x1: pin.x1, y1: pin.y1, x2: pin.x2, y2: pin.y2 }
        : pointFrameBounds(pin);
    let cur = { ...orig };
    let moved = false;

    const onMove = (ev: PointerEvent) => {
      const dxPct = ((ev.clientX - startX) / rect.width) * 100;
      const dyPct = ((ev.clientY - startY) / rect.height) * 100;
      if (!moved && Math.hypot(ev.clientX - startX, ev.clientY - startY) > 2) moved = true;
      let nx1 = orig.x1;
      let ny1 = orig.y1;
      let nx2 = orig.x2;
      let ny2 = orig.y2;
      if (handle.includes("w")) nx1 = Math.max(1, Math.min(orig.x2 - 4, orig.x1 + dxPct));
      if (handle.includes("e")) nx2 = Math.min(99, Math.max(orig.x1 + 4, orig.x2 + dxPct));
      if (handle.includes("n")) ny1 = Math.max(1, Math.min(orig.y2 - 4, orig.y1 + dyPct));
      if (handle.includes("s")) ny2 = Math.min(99, Math.max(orig.y1 + 4, orig.y2 + dyPct));
      cur = { x1: Math.round(nx1), y1: Math.round(ny1), x2: Math.round(nx2), y2: Math.round(ny2) };
      setPinOverride({ pinId: pin.id, mode: "box", box: cur });
    };

    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onCancel);
      dragCleanupRef.current = null;
    };

    const onCancel = () => {
      cleanup();
      setPinOverride(null);
    };

    const onUp = () => {
      cleanup();
      setPinOverride(null);
      if (moved) {
        armSuppressClick();
        const cx = Math.round((cur.x1 + cur.x2) / 2);
        const cy = Math.round((cur.y1 + cur.y2) / 2);
        updateFigPinGeometry(vw.id, pin.id, {
          mode: "box",
          x1: cur.x1,
          y1: cur.y1,
          x2: cur.x2,
          y2: cur.y2,
          cx,
          cy,
          regionLabel: coordinateRegionLabel(cx, cy, cur),
        });
      }
    };

    dragCleanupRef.current?.();
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onCancel);
    dragCleanupRef.current = cleanup;
  };

  const handleConfirmDraft = () => {
    if (confirmFigPin(vw.id, draftNote)) {
      setDraftNote("");
      window.requestAnimationFrame(() => document.getElementById("composer-input")?.focus());
    } else {
      draftInputRef.current?.focus();
    }
  };

  return (
    <div className="fig-viewer-root">
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap", flexShrink: 0 }}>
        <span className="mono muted truncate" style={{ fontSize: 11.5, minWidth: 0, flex: 1 }}>
          <Icon name="folder" size={12} /> {vw.sourcePath || vw.sourceFile}
        </span>
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }}>
          {vw.figId && vw.projectId && (
            <>
              <button
                type="button"
                className="btn btn-xs btn-primary"
                onClick={() => {
                  const fig = resolveViewerFigureForWorkbench(vw, works, atlasPalette);
                  if (fig) void figStudio.openWorkFigureInWorkbench(vw.projectId!, fig, true, vw.artistId);
                }}
              >
                <Icon name="pencil" size={12} /> 在图工作台编辑
              </button>
              <button
                type="button"
                className="btn btn-xs btn-soft"
                onClick={() => {
                  const proj = works.find((w) => w.id === vw.projectId);
                  const fig = proj?.figures.find((f) => f.id === vw.figId);
                  figStudio.openCandidatesModal({
                    workId: vw.projectId!,
                    figId: vw.figId!,
                    title: resolveHistoryModalTitle(vw, works),
                    paletteId: fig?.palette || vw.palette || atlasPalette,
                    tplId: fig?.tplId || vw.tplId,
                  });
                }}
              >
                历史绘图
              </button>
            </>
          )}
          <button
            type="button"
            className="btn btn-xs"
            onClick={() => openFileLocation(vw.sourcePath || vw.sourceFile, vw.projectId)}
          >
            <Icon name="folder-open" size={12} /> 打开文件位置
          </button>
          {vw.figId && vw.projectId && !isDemoWork && (
            <button
              type="button"
              className={`btn btn-xs btn-primary${isRegening ? " btn-regenerating" : ""}`}
              disabled={isRegening || isPipelineRunning}
              title={isPipelineRunning ? "主流程运行中暂不可重新生成配图，请等阶段结束后再试" : "基于当前图片重新生成 1 份新版本并追加到历史绘图（同步上下文至左侧对话框）"}
              onClick={() => {
                void figStudio
                  .regenerateWorkFigure(vw.projectId!, vw.figId!, {
                    title: vw.title.split(" · ")[0] || vw.title,
                    section: vw.section,
                    caption: vw.caption,
                    paletteId: vw.palette || atlasPalette,
                    baseArtistId: vw.artistId,
                    baseLabel: vw.artistId ? vw.caption : undefined,
                  })
                  .catch(() => {});
              }}
            >
              {isRegening ? <><Icon name="hourglass" size={12} /> {regenLabel}</> : <><Icon name="refresh" size={12} /> 重新生成</>}
            </button>
          )}
        </div>
      </div>

      <div className="fig-viewer-stage-wrap">
        <div
          className="fig-stage fit-contain"
          ref={stageRef}
          tabIndex={0}
          aria-label="配图标注画布（点击打点，拖拽框选）"
          onPointerDown={startStagePick}
        >
          <DiagramSvg
            tplId={vw.tplId}
            paletteId={vw.palette || atlasPalette}
            previewUrl={vw.previewUrl}
            alt={vw.title}
            fitContain
          />

        <div ref={overlayRef} className="fig-pins-layer">
        {liveDragBox && (
          <div
            className="fig-draft-box"
            style={{
              left: `${liveDragBox.left}%`,
              top: `${liveDragBox.top}%`,
              width: `${liveDragBox.width}%`,
              height: `${liveDragBox.height}%`,
            }}
          />
        )}

        {vw.savedPins.map((p, idx) => {
          const isSel = vw.selectedPinId === p.id;
          const ov = pinOverride && pinOverride.pinId === p.id ? pinOverride : null;

          if (p.mode === "box" || isSel) {
            const b: BoxBounds =
              ov?.box ||
              (p.mode === "box" && p.x1 !== undefined && p.y1 !== undefined && p.x2 !== undefined && p.y2 !== undefined
                ? { x1: p.x1, y1: p.y1, x2: p.x2, y2: p.y2 }
                : pointFrameBounds(p));
            const dirs = p.mode === "box" ? ["nw", "n", "ne", "e", "se", "s", "sw", "w"] : ["nw", "ne", "se", "sw"];
            const barPos = b.x1 > 72 ? " is-right" : "";

            return (
              <div
                key={p.id}
                className={`fig-region-saved${isSel ? " is-selected" : ""}${p.mode === "point" ? " is-point-frame" : ""}`}
                data-fig-pin={p.id}
                style={{
                  left: `${b.x1}%`,
                  top: `${b.y1}%`,
                  width: `${b.x2 - b.x1}%`,
                  height: `${b.y2 - b.y1}%`,
                }}
                title={`${p.note}（点击调整大小或删除）`}
                onPointerDown={(e) => startPinMove(e, p, false)}
              >
                <span className="fig-region-badge">{idx + 1}</span>
                {isSel && (
                  <>
                    <div
                      className={`fig-pin-bar${barPos}`}
                      onPointerDown={(e) => e.stopPropagation()}
                      onClick={(e) => e.stopPropagation()}
                    >
                      <div className="fig-pin-edit-wrap">
                        <span className="fig-pin-mirror" aria-hidden="true">
                          {p.note || "输入修改…"}
                        </span>
                        <textarea
                          rows={1}
                          className="fig-pin-bar-input"
                          placeholder="输入修改…"
                          value={p.note}
                          onFocus={(e) => {
                            prevNoteMapRef.current[p.id] = e.target.value;
                          }}
                          onChange={(e) => {
                            const clean = e.target.value.replace(/[\r\n]+/g, " ");
                            updateFigPinNote(vw.id, p.id, clean);
                          }}
                          onBlur={(e) => {
                            const trimmed = e.target.value.trim();
                            if (!trimmed) {
                              const fallback = prevNoteMapRef.current[p.id] || "";
                              updateFigPinNote(vw.id, p.id, fallback);
                            } else if (trimmed !== e.target.value) {
                              updateFigPinNote(vw.id, p.id, trimmed);
                            }
                          }}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") {
                              e.preventDefault();
                              const trimmed = e.currentTarget.value.trim();
                              if (!trimmed) {
                                showToast("请先输入想修改的内容");
                                return;
                              }
                              prevNoteMapRef.current[p.id] = trimmed;
                              updateFigPinNote(vw.id, p.id, trimmed);
                              e.currentTarget.blur();
                              showToast("已更新标注文字");
                            } else if (e.key === "Escape") {
                              e.preventDefault();
                              e.stopPropagation();
                              selectViewerPin(vw.id, null);
                            }
                          }}
                        />
                      </div>
                      <button
                        type="button"
                        className="fig-pin-del"
                        title="删除此框选"
                        onClick={(e) => {
                          e.stopPropagation();
                          deleteFigPin(vw.id, p.id);
                        }}
                      >
                        <Icon name="x" size={12} />
                      </button>
                    </div>
                    {dirs.map((d) => (
                      <span
                        key={d}
                        className="fig-pin-handle"
                        data-pin-handle={d}
                        tabIndex={0}
                        role="button"
                        aria-label={`调整标注 ${idx + 1} 大小（方向键微调）`}
                        onPointerDown={(e) => startPinResize(e, p, d)}
                        onKeyDown={(e) => {
                          if (!["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) return;
                          e.preventDefault();
                          e.stopPropagation();
                          const next = computeKeyboardPinResize(p, d, e.key, e.shiftKey);
                          if (next) {
                            updateFigPinGeometry(vw.id, p.id, next);
                          }
                        }}
                      />
                    ))}
                  </>
                )}
              </div>
            );
          }

          const cx = ov?.cx ?? p.cx;
          const cy = ov?.cy ?? p.cy;
          return (
            <div
              key={p.id}
              className="fig-pin-marker confirmed"
              data-fig-pin={p.id}
              style={{ left: `${cx}%`, top: `${cy}%` }}
              title={`${p.note}（点击调整大小或删除）`}
              onPointerDown={(e) => startPinMove(e, p, true)}
            >
              {idx + 1}
            </div>
          );
        })}

        {vw.draftPin && (() => {
          const dp = vw.draftPin;
          const popLeft = dp.cx > 56 ? Math.max(6, dp.cx - 46) : Math.min(54, dp.cx + 3);
          const popTop = dp.cy > 62 ? Math.max(6, dp.cy - 36) : Math.min(72, dp.cy + 6);
          return (
            <>
              {dp.mode === "box" && dp.x1 !== undefined && dp.y1 !== undefined && dp.x2 !== undefined && dp.y2 !== undefined && (
                <div
                  className="fig-draft-box"
                  style={{
                    left: `${dp.x1}%`,
                    top: `${dp.y1}%`,
                    width: `${dp.x2 - dp.x1}%`,
                    height: `${dp.y2 - dp.y1}%`,
                  }}
                />
              )}
              <div className="fig-pin-marker" style={{ left: `${dp.cx}%`, top: `${dp.cy}%` }}>
                <Icon name="pencil" size={12} />
              </div>
              <div
                className="fig-pin-popover"
                data-fig-popover={vw.id}
                style={{ left: `clamp(0px, ${popLeft}%, max(0px, 100% - 252px))`, top: `clamp(0px, ${popTop}%, max(0px, 100% - 78px))` }}
                onPointerDown={(e) => e.stopPropagation()}
              >
                <div className="fig-pin-pop-head">
                  <span className="truncate"><Icon name="pin" size={12} /> {dp.regionLabel}</span>
                </div>
                <div className="fig-pin-pop-row">
                  <input
                    ref={draftInputRef}
                    className="input"
                    style={{ padding: "5px 8px", fontSize: 12 }}
                    placeholder="输入此处修改要求…"
                    value={draftNote}
                    onChange={(e) => setDraftNote(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.nativeEvent.isComposing && e.nativeEvent.keyCode !== 229) {
                        e.preventDefault();
                        handleConfirmDraft();
                      } else if (e.key === "Escape") {
                        e.stopPropagation();
                        setViewerDraftPin(vw.id, null);
                      }
                    }}
                  />
                  <button
                    type="button"
                    className="fig-pin-btn cancel"
                    title="取消"
                    onClick={() => setViewerDraftPin(vw.id, null)}
                  >
                    <Icon name="x" size={12} />
                  </button>
                  <button
                    type="button"
                    className="fig-pin-btn ok"
                    title="确认并提交到输入栏"
                    onClick={handleConfirmDraft}
                  >
                    <Icon name="check" size={12} />
                  </button>
                </div>
              </div>
            </>
          );
        })()}
        </div>
      </div>
      </div>

      {vw.caption && (
        <div style={{ fontSize: 12, color: "var(--text-secondary)", flexShrink: 0 }} className="truncate">
          {vw.caption}
        </div>
      )}
    </div>
  );
}
