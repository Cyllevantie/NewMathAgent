import { createDragMeasurement } from "../../design/dragMeasurement";
/* Shared pure helpers, pointer-drag lifecycle utilities, and annotation overlay helpers
 * for WorkbenchHtmlLiveCanvas, WorkbenchSvgLiveCanvas, and WorkbenchCanvas. */

import katex from "katex";
import type React from "react";
import { useMemo } from "react";
import { deriveWorkbenchItemTokens } from "../../lib/figures/paletteEngine";
import type {
  DataChartOverlayAnnotation,
  DerivedPaletteTokens,
  HtmlDomElementInfo,
  RoleColorSlot,
  ScientificColormap,
  ScientificPalette,
  WorkbenchItemState,
} from "../../types/figures";

export interface HtmlDomStylePatch {
  text?: string;
  dx?: number;
  dy?: number;
  scale?: number;
  fontSize?: number;
  fontFamily?: "sans" | "serif" | "mono";
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
  align?: "left" | "center" | "right";
  color?: string;
  background?: string;
  borderColor?: string;
  borderWidth?: number;
  borderRadius?: number;
  paletteSlot?: number; // 1..6 semantic slot mapping
  hidden?: boolean;
}

export type FontFamilyKey = "sans" | "serif" | "mono";
export type FontStackVariant = "html" | "svg" | "scene";

export interface RectLike {
  left: number;
  right: number;
  top: number;
  bottom: number;
  width: number;
  height: number;
}

export interface ProximityHitOptions {
  padX: number;
  padY: number;
  missPenalty?: number;
  extraPenalty?: number;
  areaDivisor?: number;
  maxAreaPenalty?: number;
}

export interface PointerDragCleanupRef {
  current: (() => void) | null;
}

export function escapeHtml(raw: string): string {
  return String(raw)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function renderMathHtml(
  tex?: string,
  formatFallback: (raw: string) => string = (raw) => `<em>${escapeHtml(raw)}</em>`,
): string {
  if (!tex || !tex.trim()) return "";
  try {
    return katex.renderToString(tex, { throwOnError: false, displayMode: false });
  } catch {
    return formatFallback(tex);
  }
}

export function rgbToHex(raw: string, fallback = "#1E293B"): string {
  const s = (raw || "").trim();
  if (!s || s === "none" || s === "transparent" || s === "rgba(0, 0, 0, 0)") return "";
  if (s.startsWith("#")) {
    if (s.length === 4) {
      return `#${s[1]}${s[1]}${s[2]}${s[2]}${s[3]}${s[3]}`.toUpperCase();
    }
    return s.slice(0, 7).toUpperCase();
  }
  const m = /rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i.exec(s);
  if (!m) return fallback;
  const hex = (n: number) => Math.max(0, Math.min(255, n)).toString(16).padStart(2, "0");
  return `#${hex(Number(m[1]))}${hex(Number(m[2]))}${hex(Number(m[3]))}`.toUpperCase();
}

export function detectFontFamily(ff: string): FontFamilyKey {
  const low = (ff || "").toLowerCase();
  if (low.includes("mono") || low.includes("consolas") || low.includes("courier")) return "mono";
  const withoutSansSerif = low.replace(/sans-serif/g, "");
  if (
    withoutSansSerif.includes("serif") ||
    low.includes("times") ||
    low.includes("georgia") ||
    low.includes("song")
  ) {
    return "serif";
  }
  return "sans";
}

export function fontStackFor(ff?: string, variant: FontStackVariant = "html"): string {
  if (!ff || ff === "sans") {
    if (variant === "svg") return "'Microsoft YaHei', 'PingFang SC', 'DejaVu Sans', sans-serif";
    if (variant === "scene") return "Inter, 'PingFang SC', 'Microsoft YaHei', sans-serif";
    return "'Microsoft YaHei', 'PingFang SC', Inter, sans-serif";
  }
  if (ff === "serif") {
    if (variant === "scene") return "'Times New Roman', Georgia, 'Songti SC', serif";
    return "'Times New Roman', 'Roboto Serif', Georgia, 'Songti SC', serif";
  }
  if (ff === "mono") {
    return "'JetBrains Mono', Consolas, monospace";
  }
  return ff;
}

export function clampPaletteSlot(slot: number): number {
  return Math.max(1, Math.min(6, slot));
}

export function slotRoleColors(role: string | undefined, slots: RoleColorSlot[]): RoleColorSlot {
  const m = /^slot-([1-6])$/.exec(String(role || "slot-1"));
  const idx = m ? Math.max(0, Math.min(5, Number(m[1]) - 1)) : 0;
  return slots[idx] || slots[0];
}

export function computeWheelZoom(
  currentZoom: number,
  deltaY: number,
  minZoom: number,
  maxZoom: number,
  stepFactor = 1.09,
): number {
  const factor = deltaY < 0 ? stepFactor : 1 / stepFactor;
  const base = Number.isFinite(currentZoom) && currentZoom > 0 ? currentZoom : 1;
  return Math.max(minZoom, Math.min(maxZoom, Number((base * factor).toFixed(2))));
}

export function bindNonPassiveWheelZoom(
  target: EventTarget,
  getZoom: () => number,
  onZoom: (nextZoom: number) => void,
  minZoom: number,
  maxZoom: number,
): () => void {
  const onNativeWheel = (ev: Event) => {
    const we = ev as WheelEvent;
    we.preventDefault();
    onZoom(computeWheelZoom(getZoom(), we.deltaY, minZoom, maxZoom));
  };
  target.addEventListener("wheel", onNativeWheel, { passive: false });
  return () => target.removeEventListener("wheel", onNativeWheel);
}

export function computeSnappedOffset(
  orig: number,
  deltaPx: number,
  zoom: number,
  snap: boolean,
  gridStep = 2,
): number {
  const safeZoom = zoom || 1;
  const raw = orig + deltaPx / safeZoom;
  return snap ? Math.round(raw / gridStep) * gridStep : Math.round(raw);
}

export function scoreRectProximityHit(
  clientX: number,
  clientY: number,
  rect: RectLike,
  opts: ProximityHitOptions,
): number | null {
  if (rect.width <= 0 && rect.height <= 0) return null;
  if (
    clientX < rect.left - opts.padX ||
    clientX > rect.right + opts.padX ||
    clientY < rect.top - opts.padY ||
    clientY > rect.bottom + opts.padY
  ) {
    return null;
  }
  const exactInside =
    clientX >= rect.left && clientX <= rect.right && clientY >= rect.top && clientY <= rect.bottom;
  const cx = (rect.left + rect.right) / 2;
  const cy = (rect.top + rect.bottom) / 2;
  const dist = Math.hypot(clientX - cx, clientY - cy);
  const areaPenalty = opts.areaDivisor
    ? Math.min(opts.maxAreaPenalty ?? 200, (rect.width * rect.height) / opts.areaDivisor)
    : 0;
  return (exactInside ? 0 : (opts.missPenalty ?? 100)) + (opts.extraPenalty ?? 0) + dist + areaPenalty;
}

/** Attach window/target pointer drag listeners with pointercancel + unmount cleanup safety. */
export function attachWindowPointerDrag(opts: {
  targets?: EventTarget[];
  onMove: (ev: PointerEvent) => void;
  onUp: (ev: PointerEvent) => void;
  onCancel?: (ev: PointerEvent) => void;
  onCleanup?: () => void;
  cleanupRef?: PointerDragCleanupRef;
}): () => void {
  const targets = opts.targets && opts.targets.length > 0 ? opts.targets : [window];
  let active = true;

  const moveHandler = (ev: Event) => {
    if (!active) return;
    opts.onMove(ev as PointerEvent);
  };
  const cleanup = () => {
    if (!active) return;
    active = false;
    for (const target of targets) {
      target.removeEventListener("pointermove", moveHandler);
      target.removeEventListener("pointerup", upHandler);
      target.removeEventListener("pointercancel", cancelHandler);
    }
    opts.onCleanup?.();
    if (opts.cleanupRef && opts.cleanupRef.current === cleanup) {
      opts.cleanupRef.current = null;
    }
  };
  const upHandler = (ev: Event) => {
    cleanup();
    opts.onUp(ev as PointerEvent);
  };
  const cancelHandler = (ev: Event) => {
    cleanup();
    if (opts.onCancel) opts.onCancel(ev as PointerEvent);
    else opts.onUp(ev as PointerEvent);
  };

  opts.cleanupRef?.current?.();
  if (opts.cleanupRef) opts.cleanupRef.current = cleanup;
  for (const target of targets) {
    target.addEventListener("pointermove", moveHandler);
    target.addEventListener("pointerup", upHandler);
    target.addEventListener("pointercancel", cancelHandler);
  }
  return cleanup;
}

export function readNmaTransform(el: Element): { dx: number; dy: number; scale: number } {
  return {
    dx: Number(el.getAttribute("data-nma-dx") || "0") || 0,
    dy: Number(el.getAttribute("data-nma-dy") || "0") || 0,
    scale: Number(el.getAttribute("data-nma-scale") || "1") || 1,
  };
}

export function applyDomElementTransform(
  el: Element,
  dx: number,
  dy: number,
  scale: number,
  mode: "html" | "svg",
): void {
  const rdx = Math.round(dx * 10) / 10;
  const rdy = Math.round(dy * 10) / 10;
  const rsc = Math.round(scale * 100) / 100;
  el.setAttribute("data-nma-dx", String(rdx));
  el.setAttribute("data-nma-dy", String(rdy));
  el.setAttribute("data-nma-scale", String(rsc));
  const styled = el as HTMLElement | SVGElement;
  if (rdx === 0 && rdy === 0 && rsc === 1) {
    styled.style.transform = "";
  } else if (rsc === 1) {
    styled.style.transform = `translate(${rdx}px, ${rdy}px)`;
  } else if (mode === "svg") {
    styled.style.transformBox = "fill-box";
    styled.style.transformOrigin = "center";
    styled.style.transform = `translate(${rdx}px, ${rdy}px) scale(${rsc})`;
  } else {
    styled.style.transform = `translate(${rdx}px, ${rdy}px) scale(${rsc})`;
    styled.style.transformOrigin = "center center";
  }
}

export function setNmaElementHidden(el: HTMLElement | SVGElement, hidden: boolean): void {
  if (hidden) {
    el.setAttribute("data-nma-hidden", "1");
    el.style.visibility = "hidden";
  } else {
    el.removeAttribute("data-nma-hidden");
    el.style.visibility = "";
  }
}

export function highlightNmaSelection(root: ParentNode | null | undefined, eid: string | null): void {
  if (!root) return;
  root.querySelectorAll("[data-nma-sel='1']").forEach((el) => el.removeAttribute("data-nma-sel"));
  if (eid) {
    const target = root.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`);
    if (target) target.setAttribute("data-nma-sel", "1");
  }
}

export function replaceElementMetaInList(
  list: HtmlDomElementInfo[],
  info: HtmlDomElementInfo,
): HtmlDomElementInfo[] | null {
  const idx = list.findIndex((x) => x.eid === info.eid);
  if (idx < 0) return null;
  const next = [...list];
  next[idx] = info;
  return next;
}

export function useWorkbenchItemTokens(
  item: Pick<WorkbenchItemState, "paletteId" | "cmapId" | "alphaPct" | "customColors" | "customCmapStops" | "customCmapKind">,
  opts: {
    activePaletteId: string;
    activeCmapId: string;
    findPalette: (id: string) => ScientificPalette;
    findColormap: (id: string) => ScientificColormap;
  },
): DerivedPaletteTokens {
  const palId = item.paletteId || opts.activePaletteId;
  const cmapId = item.cmapId || opts.activeCmapId;
  const alphaPct = item.alphaPct || 0;
  const palObj = opts.findPalette(palId);
  const cmObj = opts.findColormap(cmapId);
  const customColorsKey = (item.customColors || []).join(",");
  const customCmapStopsKey = (item.customCmapStops || []).join(",");
  const customCmapKind = item.customCmapKind || "";
  const palColorsKey = item.customColors?.length ? customColorsKey : palObj.colors.join(",");
  const cmStopsKey = customCmapStopsKey || cmObj.stops.join(",");

  return useMemo(() => {
    const colors = palColorsKey ? palColorsKey.split(",") : palObj.colors;
    return deriveWorkbenchItemTokens(
      { customColors: colors, alphaPct, customCmapStops: item.customCmapStops, customCmapKind: item.customCmapKind },
      palObj,
      cmObj,
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [palColorsKey, cmObj.id, cmStopsKey, customCmapKind, alphaPct]);
}

export function computeOverlayAnnotationStyle(
  ann: DataChartOverlayAnnotation,
  fallbackColor: string,
  isSelected: boolean,
  editingStyle: boolean,
): React.CSSProperties {
  const col = ann.color || fallbackColor;
  return {
    position: "absolute",
    left: ann.x,
    top: ann.y,
    width: ann.w || 168,
    minHeight: ann.h || 38,
    pointerEvents: "auto",
    cursor: "move",
    borderRadius: 8,
    padding: "5px 9px",
    border: ann.kind === "highlight" ? `1.6px dashed ${col}` : `1.5px solid ${col}`,
    background: ann.bg || (ann.kind === "highlight" ? "rgba(37,99,235,0.08)" : "rgba(255,255,255,0.96)"),
    color: "#0F172A",
    fontSize: ann.fontSize || 12,
    fontWeight: 600,
    boxShadow: isSelected && !editingStyle ? "0 0 0 2px #2563EB" : "0 2px 8px rgba(15,23,42,0.10)",
    display: "flex",
    flexDirection: "column",
    justifyContent: "center",
    gap: 2,
  };
}

export function startAnnotationOverlayDrag(params: {
  event: React.PointerEvent;
  ann: DataChartOverlayAnnotation;
  itemKey: string;
  zoom: number;
  boardWidth: number;
  boardHeight: number;
  onSelectDom: (info: null) => void;
  onSelectAnn: (id: string) => void;
  pushUndo: () => void;
  updateItem: (
    updater: (prev: WorkbenchItemState) => WorkbenchItemState,
    recordUndo?: boolean,
    targetKey?: string,
  ) => void;
  cleanupRef: PointerDragCleanupRef;
}): void {
  const { event, ann, itemKey, zoom, onSelectDom, onSelectAnn, pushUndo, updateItem, cleanupRef } = params;
  if (event.button !== 0) return;
  event.stopPropagation();
  onSelectDom(null);
  onSelectAnn(ann.id);
  const sx = event.clientX;
  const sy = event.clientY;
  const ox = ann.x;
  const oy = ann.y;
  let moved = false;
  const measurement = createDragMeasurement();
  const maxX = Math.max(0, params.boardWidth - (ann.w || 168));
  const maxY = Math.max(0, params.boardHeight - (ann.h || 38));

  attachWindowPointerDrag({
    cleanupRef,
    onMove: (ev) => {
      const dx = (ev.clientX - sx) / (zoom || 1);
      const dy = (ev.clientY - sy) / (zoom || 1);
      if (!moved && Math.hypot(dx, dy) < 2) return;
      if (!moved) {
        pushUndo();
        moved = true;
      }
      const x = Math.max(0, Math.min(maxX, Math.round(ox + dx)));
      const y = Math.max(0, Math.min(maxY, Math.round(oy + dy)));
      measurement.move(ev, x - ox, y - oy);
      updateItem(
        (prev) => {
          const target = prev.annotations.find((a) => a.id === ann.id);
          if (target) {
            target.x = x;
            target.y = y;
          }
          return prev;
        },
        false,
        itemKey,
      );
    },
    onUp: () => {},
    onCleanup: measurement.close,
  });
}
