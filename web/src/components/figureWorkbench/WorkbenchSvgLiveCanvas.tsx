import { createDragMeasurement } from "../../design/dragMeasurement";
/* Interactive post-generation vector SVG editor for Mode B data figures.
 * - Instantly recolors live across 232 discrete palettes & 25 colormaps via CSS custom properties (60fps, zero rerun wait).
 * - Automatically splits Matplotlib/PDF SVGs into selectable text labels, movable legends, and color-tunable data series
 *   (numerical geometry stays protected unless nudged, while text can be double-click edited in place and dragged freely). */

import React, { forwardRef, useCallback, useEffect, useImperativeHandle, useMemo, useRef, useState } from "react";
import { buildPaletteCssText } from "../../lib/figures/paletteEngine";
import { useFigureStudio } from "../../state/FigureStudioContext";
import type {
  DataChartOverlayAnnotation,
  HtmlDomElementInfo,
  HtmlDomElementKind,
  WorkbenchItemState,
} from "../../types/figures";
import {
  applyDomElementTransform,
  bindNonPassiveWheelZoom,
  clampPaletteSlot,
  computeOverlayAnnotationStyle,
  computeSnappedOffset,
  detectFontFamily,
  escapeHtml,
  fontStackFor,
  highlightNmaSelection,
  readNmaTransform,
  renderMathHtml as renderSharedMathHtml,
  replaceElementMetaInList,
  rgbToHex,
  scoreRectProximityHit,
  setNmaElementHidden,
  startAnnotationOverlayDrag,
  useWorkbenchItemTokens,
  type HtmlDomStylePatch,
} from "./liveCanvasShared";

export interface WorkbenchSvgLiveHandle {
  applyPatch: (eid: string, patch: HtmlDomStylePatch, recordUndo?: boolean) => void;
  applyGlobalOp: (op: string) => void;
  nudge: (eid: string, dx: number, dy: number) => void;
  resetTransform: (eid: string) => void;
  toggleHidden: (eid: string) => void;
  deleteElement: (eid: string) => void;
  selectElement: (eid: string | null) => void;
  flushPending: () => string | null;
}

interface Props {
  item: WorkbenchItemState;
  selectedEid: string | null;
  selectedAnnId: string | null;
  onSelectDom: (info: HtmlDomElementInfo | null) => void;
  onSelectAnn: (id: string | null) => void;
  onElementsChange: (elements: HtmlDomElementInfo[]) => void;
  zoom: number;
  onZoomChange: (z: number) => void;
  showGrid: boolean;
  snap: boolean;
  grayscale: boolean;
  editingStyle: boolean;
  onCanvasInteract?: () => void;
  viewportRef: React.RefObject<HTMLDivElement>;
}

const SVG_PALETTE_STYLE_ID = "nma-svg-live-palette";
const SVG_CHROME_STYLE_ID = "nma-svg-live-chrome";

const SVG_CHROME_CSS = `
[data-nma-eid] {
  cursor: pointer;
  pointer-events: bounding-box;
}
[data-nma-eid] text,
[data-nma-eid] tspan,
[data-nma-outlined-text="1"] {
  pointer-events: bounding-box;
}
[data-nma-hover="1"]:not([data-nma-sel="1"]) {
  outline: 1.5px dashed rgba(37, 99, 235, 0.65);
  outline-offset: 2px;
}
[data-nma-sel="1"] {
  outline: 2px solid #2563EB;
  outline-offset: 2px;
}
[data-nma-kind="illustration"][data-nma-sel="1"] {
  outline: 2px dashed #0EA5E9;
  outline-offset: 2px;
}
svg.nma-editing-style [data-nma-sel="1"] {
  outline: none !important;
}
svg:not([data-nma-exporting]) [data-nma-hidden="1"] {
  visibility: visible !important;
  opacity: 0.2 !important;
}
`;

const renderMathHtml = (input?: string): string =>
  renderSharedMathHtml(input, (tex) => `<em>${escapeHtml(tex)}</em>`);

function applySvgTransform(el: SVGElement, dx: number, dy: number, scale: number) {
  applyDomElementTransform(el, dx, dy, scale, "svg");
}

export function parseUseMatrix(el: Element): { x: number; y: number; scale: number; angleDeg: number } | null {
  const tr = el.getAttribute("transform") || "";
  const m =
    /matrix\(\s*([-\d.eE+]+)\s*[,\s]\s*([-\d.eE+]+)\s*[,\s]\s*([-\d.eE+]+)\s*[,\s]\s*([-\d.eE+]+)\s*[,\s]\s*([-\d.eE+]+)\s*[,\s]\s*([-\d.eE+]+)\s*\)/i.exec(
      tr,
    );
  if (m) {
    const a = Number(m[1]);
    const b = Number(m[2]);
    const scale = Math.hypot(a, b) || 10;
    const angleDeg = Math.round(((Math.atan2(b, a) * 180) / Math.PI) * 100) / 100;
    return { x: Number(m[5]), y: Number(m[6]), scale, angleDeg };
  }
  const x = Number(el.getAttribute("x") || "NaN");
  const y = Number(el.getAttribute("y") || "NaN");
  return Number.isFinite(x) && Number.isFinite(y) ? { x, y, scale: 10, angleDeg: 0 } : null;
}

export function isNonRecolorablePaint(raw: string | null | undefined): boolean {
  const s = (raw || "").trim().toLowerCase();
  if (!s || s === "none" || s === "transparent") return true;
  if (s.startsWith("url(")) return true;
  if (s === "#fff" || s === "#ffffff" || s === "white") return true;
  if (/^rgba?\(\s*255\s*,\s*255\s*,\s*255(?:\s*,\s*[\d.]+)?\s*\)$/.test(s)) return true;
  return false;
}

function upgradeOutlinedTextToLiveText(el: SVGElement): SVGElement | null {
  const firstUse = el.querySelector("use");
  const rawText =
    el.getAttribute("data-nma-outlined-label") ||
    Array.from(el.querySelectorAll("use[data-text]"))
      .map((u) => u.getAttribute("data-text") || "")
      .join("")
      .trim();
  const sample = firstUse || el.querySelector("path") || el;
  const ucs = window.getComputedStyle(sample);
  const fillCol = rgbToHex(ucs.fill || ucs.stroke, "#0F172A") || "#0F172A";
  const parsed = firstUse ? parseUseMatrix(firstUse) : null;
  const angleDeg = parsed?.angleDeg ?? 0;
  const isRotated = Math.abs(angleDeg) > 0.5;
  let bx = parsed?.x ?? 0;
  let by = parsed?.y ?? 14;
  let fs = parsed?.scale ? Math.max(7, Math.min(28, Math.round(parsed.scale * 10) / 10)) : 10;
  if (!isRotated) {
    try {
      const bb = (el as unknown as SVGGraphicsElement).getBBox();
      if (bb && bb.width > 0 && bb.height > 0) {
        bx = bb.x;
        by = bb.y + bb.height * 0.82;
        if (!parsed?.scale) {
          fs = Math.max(7, Math.min(28, Math.round(bb.height * 0.9 * 10) / 10));
        }
      }
    } catch {
      /* ignore getBBox errors on hidden nodes */
    }
  }
  const rx = Math.round(bx * 10) / 10;
  const ry = Math.round(by * 10) / 10;
  const tn = document.createElementNS("http://www.w3.org/2000/svg", "text");
  tn.setAttribute("x", String(rx));
  tn.setAttribute("y", String(ry));
  if (isRotated) {
    tn.setAttribute("transform", `rotate(${angleDeg} ${rx} ${ry})`);
  }
  tn.style.fontSize = `${fs}px`;
  tn.style.fontFamily = fontStackFor("serif", "svg");
  tn.style.fill = fillCol;
  tn.textContent = rawText;
  while (el.firstChild) el.removeChild(el.firstChild);
  el.appendChild(tn);
  el.removeAttribute("data-nma-outlined-text");
  el.removeAttribute("data-nma-outlined-label");
  return tn;
}

function readSvgElementInfo(el: Element): HtmlDomElementInfo {
  const svgEl = el as SVGElement;
  const cs = window.getComputedStyle(el);
  const eid = el.getAttribute("data-nma-eid") || "";
  const rawKind = (el.getAttribute("data-nma-kind") || "text") as HtmlDomElementKind;
  const isProtected = rawKind === "illustration";
  const isOutlinedText = el.getAttribute("data-nma-outlined-text") === "1";
  const textRaw = isProtected
    ? ""
    : isOutlinedText
      ? el.getAttribute("data-nma-outlined-label") ||
        Array.from(el.querySelectorAll("use[data-text]"))
          .map((u) => u.getAttribute("data-text") || "")
          .join("")
          .trim()
      : (el.textContent || "").replace(/\s+/g, " ").trim();
  const label =
    el.getAttribute("data-nma-label") ||
    (rawKind === "card"
      ? `图例 / 分组${textRaw ? ` (${textRaw.slice(0, 16)})` : ""}`
      : isProtected
        ? `数据系列 (${el.getAttribute("id") || el.tagName.toLowerCase()})`
        : textRaw.slice(0, 24) || rawKind);

  const { dx, dy, scale } = readNmaTransform(el);
  const textNode = el.tagName.toLowerCase() === "text" ? el : el.querySelector("text");
  const textCs = textNode ? window.getComputedStyle(textNode) : cs;
  const firstUse = isOutlinedText ? el.querySelector("use") : null;
  const outlinedScale = firstUse ? parseUseMatrix(firstUse)?.scale : undefined;
  const fontSize = isOutlinedText && outlinedScale
    ? Math.round(Math.max(7, Math.min(28, outlinedScale)) * 10) / 10
    : Math.round((parseFloat(textCs.fontSize || "11") || 11) * 10) / 10;
  const fw = parseInt(textCs.fontWeight || "400", 10);

  let color = rgbToHex(textCs.fill || cs.fill || cs.stroke || cs.color, "#0F172A") || "#0F172A";
  if (isOutlinedText) {
    const sampleUse = el.querySelector("use, path") || el;
    const ucs = window.getComputedStyle(sampleUse);
    color = rgbToHex(ucs.fill || ucs.stroke, color) || color;
  } else if (isProtected) {
    const sample = el.querySelector("path,rect,circle,polygon,line,polyline") || el;
    const scs = window.getComputedStyle(sample);
    const fillHex = rgbToHex(scs.fill, "");
    const strokeHex = rgbToHex(scs.stroke, "");
    color = (fillHex && fillHex !== "#FFFFFF" ? fillHex : strokeHex) || color;
  }

  return {
    eid,
    kind: rawKind,
    tagName: el.tagName.toLowerCase(),
    label,
    text: textRaw,
    dx,
    dy,
    scale,
    fontSize,
    fontFamily: detectFontFamily(textCs.fontFamily || ""),
    bold: Number.isFinite(fw) ? fw >= 600 : textCs.fontWeight === "bold",
    italic: textCs.fontStyle === "italic",
    underline: (textCs.textDecorationLine || "").includes("underline"),
    align: "left",
    color,
    background: "",
    borderColor: rgbToHex(cs.stroke, ""),
    borderWidth: Math.round((parseFloat(cs.strokeWidth || "0") || 0) * 10) / 10,
    borderRadius: 0,
    hidden: el.getAttribute("data-nma-hidden") === "1" || svgEl.style.visibility === "hidden",
    protected: isProtected,
  };
}

function classifyAndTagSvg(svgRoot: SVGSVGElement): HtmlDomElementInfo[] {
  let seq = 1;
  svgRoot.querySelectorAll("[data-nma-eid]").forEach((el) => {
    const m = /^s_(\d+)$/.exec(el.getAttribute("data-nma-eid") || "");
    if (m) seq = Math.max(seq, Number(m[1]) + 1);
  });

  const tagged = new Set<Element>();
  const assign = (el: Element, kind: HtmlDomElementKind, customLabel?: string) => {
    if (tagged.has(el)) return;
    tagged.add(el);
    if (!el.getAttribute("data-nma-eid")) {
      el.setAttribute("data-nma-eid", `s_${seq++}`);
    }
    el.setAttribute("data-nma-kind", kind);
    if (customLabel && !el.getAttribute("data-nma-label")) {
      el.setAttribute("data-nma-label", customLabel);
    }
  };

  // 1. Tag Matplotlib legend containers as draggable whole groups
  svgRoot.querySelectorAll("g[id^='legend_']").forEach((g, idx) => {
    assign(g, "card", `图例组 ${idx + 1}`);
  });

  // 2. Tag Matplotlib text wrappers (<g id="text_*">) or standalone <text> elements (skip ticks inside dense axis if >90 texts)
  const textGroups = Array.from(svgRoot.querySelectorAll("g[id^='text_']"));
  if (textGroups.length > 0) {
    textGroups.forEach((g) => {
      if (g.closest("g[id^='legend_']") || g.closest("defs")) return;
      const txt = (g.textContent || "").replace(/\s+/g, " ").trim();
      if (!txt) return;
      assign(g, "text");
    });
  }
  const allTexts = Array.from(svgRoot.querySelectorAll("text"));
  allTexts.forEach((t) => {
    if (t.closest("defs") || t.closest("[data-nma-eid]")) return;
    const txt = (t.textContent || "").replace(/\s+/g, " ").trim();
    if (!txt) return;
    assign(t, "text");
  });

  // 3. Tag chromatic data series groups (lines / collections / bar patches) as protected series for live slot recoloring
  let seriesIdx = 1;
  const seriesGroups = svgRoot.querySelectorAll("g[id^='line2d_'], g[id^='PathCollection_'], g[id^='PolyCollection_'], g[id^='QuadMesh_'], g[id^='patch_']");
  seriesGroups.forEach((g) => {
    if (tagged.has(g) || g.closest("g[id^='legend_']") || g.closest("g[id^='matplotlib.axis']")) return;
    const rawHtml = g.innerHTML || "";
    if (!/var\(--c[1-6]\b|var\(--cmap-/.test(rawHtml)) return;
    // Skip full-figure white canvas backdrop patches (patch_1 / patch_2)
    const id = g.getAttribute("id") || "";
    if (id === "patch_1" || id === "patch_2") return;
    if (seriesIdx <= 40) {
      assign(g, "illustration", `数据系列 #${seriesIdx++}`);
    }
  });

  // 4. Fallback for outlined/TikZ/Chromium-PDF PyMuPDF SVGs (where text was converted to <use data-text=...> glyphs,
  //    either directly under <svg> or nested inside <g clip-path="..."> wrappers):
  //    group consecutive same-parent baseline-aligned <use> glyphs into selectable label groups and tag chromatic shapes.
  if (tagged.size === 0) {
    const existingOutlined = Array.from(svgRoot.querySelectorAll("g[data-nma-outlined-text='1']"));
    if (existingOutlined.length > 0) {
      existingOutlined.forEach((g) => assign(g, "text"));
    } else {
      const allUses = Array.from(svgRoot.querySelectorAll("use")).filter(
        (c) => !c.closest("defs") && !c.closest("clipPath") && !c.closest("[data-nma-eid]"),
      );
      if (allUses.length > 0) {
        const runs: Element[][] = [];
        let curRun: Element[] = [];
        let prevParent: Element | null = null;
        let prevPos: { x: number; y: number; scale: number; angleDeg: number } | null = null;
        let prevFill = "";
        for (const u of allUses) {
          const parent = u.parentElement;
          const pos = parseUseMatrix(u);
          const fill = (u.getAttribute("fill") || (u as SVGElement).style?.fill || "").toLowerCase();
          const tol = prevPos ? Math.max(4.5, prevPos.scale * 0.55) : 5.5;
          const maxAdv = prevPos ? Math.max(18, prevPos.scale * 3.4) : 34;
          const sameAngle = pos && prevPos && Math.abs(pos.angleDeg - prevPos.angleDeg) <= 1.5;
          let aligned = false;
          if (pos && prevPos && sameAngle) {
            const rad = (pos.angleDeg * Math.PI) / 180;
            const dx = pos.x - prevPos.x;
            const dy = pos.y - prevPos.y;
            const along = dx * Math.cos(rad) + dy * Math.sin(rad);
            const perp = Math.abs(-dx * Math.sin(rad) + dy * Math.cos(rad));
            aligned = perp <= tol && along >= -4 && along <= maxAdv;
          }
          const sameLine =
            parent &&
            parent === prevParent &&
            aligned &&
            fill === prevFill;
          if (!sameLine && curRun.length > 0) {
            runs.push(curRun);
            curRun = [];
          }
          curRun.push(u);
          prevParent = parent;
          prevPos = pos;
          prevFill = fill;
        }
        if (curRun.length > 0) runs.push(curRun);

        let lblIdx = 1;
        for (const run of runs) {
          if (lblIdx > 180) break;
          const first = run[0];
          const parent = first.parentElement;
          if (!parent) continue;
          const wrap = document.createElementNS("http://www.w3.org/2000/svg", "g");
          wrap.setAttribute("data-nma-outlined-text", "1");
          const txt = run
            .map((u) => u.getAttribute("data-text") || "")
            .join("")
            .trim();
          if (txt) wrap.setAttribute("data-nma-outlined-label", txt);
          parent.insertBefore(wrap, first);
          for (const u of run) wrap.appendChild(u);
          assign(wrap, "text", txt ? txt.slice(0, 24) : `矢量文字 #${lblIdx}`);
          lblIdx += 1;
        }
      }
    }

  }

  const hasIllustration = Array.from(tagged).some((el) => el.getAttribute("data-nma-kind") === "illustration");
  if (!hasIllustration) {
    let shapeIdx = 1;
    const leafShapes = Array.from(svgRoot.querySelectorAll("path, rect, circle, ellipse, polygon"));
    leafShapes.forEach((child) => {
      if (tagged.has(child) || shapeIdx > 160) return;
      if (child.closest("defs") || child.closest("clipPath") || child.closest("[data-nma-eid]")) return;
      const f = (child.getAttribute("fill") || (child as SVGElement).style?.fill || "").trim().toLowerCase();
      const st = (child.getAttribute("stroke") || (child as SVGElement).style?.stroke || "").trim().toLowerCase();
      const stAttr = (child.getAttribute("style") || "").toLowerCase();
      const combined = `${f} ${st} ${stAttr}`;
      if (!/var\(--c[1-6]\b|var\(--cmap-/.test(combined)) return;
      assign(child, "illustration", `矢量图形 #${shapeIdx++}`);
    });
  }

  const out: HtmlDomElementInfo[] = [];
  svgRoot.querySelectorAll("[data-nma-eid]").forEach((el) => {
    if (el.parentElement?.closest("[data-nma-eid]")) return;
    out.push(readSvgElementInfo(el));
  });
  return out;
}

function serializeCleanSvg(svgRoot: SVGSVGElement): string {
  const clone = svgRoot.cloneNode(true) as SVGSVGElement;
  clone.classList.remove("nma-editing-style");
  clone.querySelector(`#${SVG_PALETTE_STYLE_ID}`)?.remove();
  clone.querySelector(`#${SVG_CHROME_STYLE_ID}`)?.remove();
  clone.querySelectorAll("[data-nma-sel],[data-nma-hover]").forEach((el) => {
    el.removeAttribute("data-nma-sel");
    el.removeAttribute("data-nma-hover");
  });
  return new XMLSerializer().serializeToString(clone);
}

export const WorkbenchSvgLiveCanvas = forwardRef<WorkbenchSvgLiveHandle, Props>(function WorkbenchSvgLiveCanvas(
  {
    item,
    selectedEid,
    selectedAnnId,
    onSelectDom,
    onSelectAnn,
    onElementsChange,
    zoom,
    onZoomChange,
    showGrid,
    snap,
    grayscale,
    editingStyle,
    onCanvasInteract,
    viewportRef,
  },
  ref,
) {
  const fs = useFigureStudio();
  const hostRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const lastKeyRef = useRef<string>("");
  const lastSerializedRef = useRef<string>("");
  const elementsCacheRef = useRef<HtmlDomElementInfo[]>([]);
  const cleanupSvgListenersRef = useRef<(() => void) | null>(null);
  const activeDragCleanupRef = useRef<(() => void) | null>(null);

  const [inlineEdit, setInlineEdit] = useState<{
    eid: string;
    value: string;
    x: number;
    y: number;
    w: number;
  } | null>(null);
  const inlineEditRef = useRef(inlineEdit);
  inlineEditRef.current = inlineEdit;

  const selectedEidRef = useRef(selectedEid);
  selectedEidRef.current = selectedEid;
  const zoomRef = useRef(zoom);
  zoomRef.current = zoom;
  const snapRef = useRef(snap);
  snapRef.current = snap;
  const onSelectDomRef = useRef(onSelectDom);
  onSelectDomRef.current = onSelectDom;
  const onSelectAnnRef = useRef(onSelectAnn);
  onSelectAnnRef.current = onSelectAnn;
  const onElementsChangeRef = useRef(onElementsChange);
  onElementsChangeRef.current = onElementsChange;
  const onCanvasInteractRef = useRef(onCanvasInteract);
  onCanvasInteractRef.current = onCanvasInteract;
  const updateActiveWbItemRef = useRef(fs.updateActiveWbItem);
  updateActiveWbItemRef.current = fs.updateActiveWbItem;

  const tokens = useWorkbenchItemTokens(item, fs);

  const paletteCssText = useMemo(() => buildPaletteCssText(tokens), [tokens]);
  const paletteCssRef = useRef(paletteCssText);
  paletteCssRef.current = paletteCssText;

  const artW = item.svgWidthPx || 900;
  const artH = item.svgHeightPx || 560;

  const flushSerialized = useCallback((recordUndo: boolean, undoGroup?: string): string | null => {
    const svg = svgRef.current;
    if (!svg) return null;
    const clean = serializeCleanSvg(svg);
    lastSerializedRef.current = clean;
    updateActiveWbItemRef.current((prev) => ({ ...prev, svgContent: clean }), recordUndo, lastKeyRef.current || undefined, undoGroup);
    return clean;
  }, []);

  const syncPaletteIntoSvg = useCallback((svg: SVGSVGElement | null, cssText: string) => {
    if (!svg) return;
    let st = svg.querySelector(`#${SVG_PALETTE_STYLE_ID}`) as SVGStyleElement | null;
    if (!st) {
      st = document.createElementNS("http://www.w3.org/2000/svg", "style");
      st.id = SVG_PALETTE_STYLE_ID;
      svg.insertBefore(st, svg.firstChild);
    }
    if (st.textContent !== cssText) {
      st.textContent = cssText;
    }
  }, []);

  const highlightSelection = useCallback((svg: SVGSVGElement | null, eid: string | null) => {
    highlightNmaSelection(svg, eid);
  }, []);

  const refreshSingleMeta = useCallback((el: Element, syncList = false) => {
    const info = readSvgElementInfo(el);
    if (selectedEidRef.current === info.eid) {
      onSelectDomRef.current(info);
    }
    if (syncList) {
      const next = replaceElementMetaInList(elementsCacheRef.current, info);
      if (next) {
        elementsCacheRef.current = next;
        onElementsChangeRef.current(next);
      }
    }
  }, []);

  // Clean up listeners strictly on unmount (never strip active listeners on self-serialized svgContent updates!)
  useEffect(() => {
    return () => {
      activeDragCleanupRef.current?.();
      activeDragCleanupRef.current = null;
      cleanupSvgListenersRef.current?.();
      cleanupSvgListenersRef.current = null;
      lastKeyRef.current = "";
      lastSerializedRef.current = "";
    };
  }, []);

  // Mount / remount SVG DOM ONLY when switching figure or Undo/Redo replaces svgContent externally
  useEffect(() => {
    const host = hostRef.current;
    const rawSvg = item.svgContent || "";
    if (!host || !rawSvg) return;
    if (item.key === lastKeyRef.current && rawSvg === lastSerializedRef.current && cleanupSvgListenersRef.current) return;

    cleanupSvgListenersRef.current?.();
    cleanupSvgListenersRef.current = null;

    lastKeyRef.current = item.key;
    lastSerializedRef.current = rawSvg;
    setInlineEdit(null);

    const parser = new DOMParser();
    const parsed = parser.parseFromString(rawSvg, "image/svg+xml");
    const parsedSvg = parsed.querySelector("svg");
    if (!parsedSvg) return;

    const svgEl = document.importNode(parsedSvg, true) as unknown as SVGSVGElement;
    svgEl.setAttribute("width", String(artW));
    svgEl.setAttribute("height", String(artH));
    svgEl.style.display = "block";
    svgEl.style.width = `${artW}px`;
    svgEl.style.height = `${artH}px`;
    svgEl.style.overflow = "visible";

    // Inject chrome & live palette CSS inside SVG
    const chromeStyle = document.createElementNS("http://www.w3.org/2000/svg", "style");
    chromeStyle.id = SVG_CHROME_STYLE_ID;
    chromeStyle.textContent = SVG_CHROME_CSS;
    svgEl.insertBefore(chromeStyle, svgEl.firstChild);
    syncPaletteIntoSvg(svgEl, paletteCssRef.current);

    host.innerHTML = "";
    host.appendChild(svgEl);
    svgRef.current = svgEl;

    const discovered = classifyAndTagSvg(svgEl);
    elementsCacheRef.current = discovered;
    onElementsChangeRef.current(discovered);
    highlightSelection(svgEl, selectedEidRef.current);
    if (selectedEidRef.current) {
      const curEl = svgEl.querySelector(`[data-nma-eid="${CSS.escape(selectedEidRef.current)}"]`);
      onSelectDomRef.current(curEl ? readSvgElementInfo(curEl) : null);
    }

    // Bind 60fps pure-DOM selection, hover, drag, and double-click text edit directly on svgEl.
    // Two-stage forgiving hit-testing: padded hitboxes around text/legend labels take priority over background series
    // so users never have to pixel-hunt thin 8pt glyphs or 1px outlined strokes!
    const findSelectableAt = (raw: EventTarget | null, clientX: number, clientY: number): SVGElement | null => {
      const svgRect = svgEl.getBoundingClientRect();
      const textOrCard = svgEl.querySelectorAll("[data-nma-eid][data-nma-kind='text'], [data-nma-eid][data-nma-kind='card']");
      let bestText: SVGElement | null = null;
      let bestScore = Infinity;
      for (let i = 0; i < textOrCard.length; i += 1) {
        const el = textOrCard[i] as SVGElement;
        if (el.getAttribute("data-nma-hidden") === "1") continue;
        const r = el.getBoundingClientRect();
        if (r.width <= 0 && r.height <= 0) continue;
        const isCard = el.getAttribute("data-nma-kind") === "card";
        const padX = isCard ? 6 : Math.max(8, (26 - r.width) / 2);
        const padY = isCard ? 6 : Math.max(7, (26 - r.height) / 2);
        const score = scoreRectProximityHit(clientX, clientY, r, {
          padX,
          padY,
          missPenalty: 120,
          extraPenalty: isCard ? 40 : 0,
          areaDivisor: 180,
          maxAreaPenalty: 200,
        });
        if (score !== null && score < bestScore) {
          bestScore = score;
          bestText = el;
        }
      }
      if (bestText) return bestText;

      if (raw && raw instanceof Element) {
        const direct = raw.closest("[data-nma-eid]") as SVGElement | null;
        if (direct) return direct;
      }

      // Forgiving proximity hit for small vector shapes (avoid grabbing full-chart backdrop series)
      const shapes = svgEl.querySelectorAll("[data-nma-eid][data-nma-kind='illustration']");
      let bestShape: SVGElement | null = null;
      let bestShapeDist = Infinity;
      const maxShapeW = svgRect.width * 0.55;
      const maxShapeH = svgRect.height * 0.55;
      for (let i = 0; i < shapes.length; i += 1) {
        const el = shapes[i] as SVGElement;
        if (el.getAttribute("data-nma-hidden") === "1") continue;
        const r = el.getBoundingClientRect();
        if (r.width <= 0 || r.height <= 0 || r.width > maxShapeW || r.height > maxShapeH) continue;
        const pad = 5;
        if (
          clientX >= r.left - pad &&
          clientX <= r.right + pad &&
          clientY >= r.top - pad &&
          clientY <= r.bottom + pad
        ) {
          const dist = Math.hypot(clientX - (r.left + r.right) / 2, clientY - (r.top + r.bottom) / 2);
          if (dist < bestShapeDist) {
            bestShapeDist = dist;
            bestShape = el;
          }
        }
      }
      return bestShape;
    };

    let hovered: SVGElement | null = null;
    let isDragging = false;
    let hoverRaf = 0;
    let lastHoverEvent: { target: EventTarget | null; x: number; y: number } | null = null;

    const onPointerMove = (ev: PointerEvent) => {
      if (isDragging) return;
      lastHoverEvent = { target: ev.target, x: ev.clientX, y: ev.clientY };
      if (hoverRaf) return;
      hoverRaf = window.requestAnimationFrame(() => {
        hoverRaf = 0;
        if (isDragging || !lastHoverEvent) return;
        const target = findSelectableAt(lastHoverEvent.target, lastHoverEvent.x, lastHoverEvent.y);
        if (target !== hovered) {
          hovered?.removeAttribute("data-nma-hover");
          hovered = target;
          hovered?.setAttribute("data-nma-hover", "1");
          svgEl.style.cursor = hovered ? "pointer" : "";
        }
      });
    };
    const onPointerLeave = () => {
      if (hoverRaf) {
        window.cancelAnimationFrame(hoverRaf);
        hoverRaf = 0;
      }
      lastHoverEvent = null;
      hovered?.removeAttribute("data-nma-hover");
      hovered = null;
      svgEl.style.cursor = "";
    };
    const onPointerDown = (ev: PointerEvent) => {
      if (ev.button !== 0) return;
      onCanvasInteractRef.current?.();
      const target = findSelectableAt(ev.target, ev.clientX, ev.clientY);
      if (!target) {
        highlightSelection(svgEl, null);
        onSelectDomRef.current(null);
        onSelectAnnRef.current(null);
        setInlineEdit(null);
        return;
      }
      ev.stopPropagation();
      const eid = target.getAttribute("data-nma-eid") || "";
      highlightSelection(svgEl, eid);
      onSelectAnnRef.current(null);
      onSelectDomRef.current(readSvgElementInfo(target));

      // Keep numerical series geometry protected during accidental mouse clicks; texts & legends drag freely
      const kind = target.getAttribute("data-nma-kind");
      if (kind === "illustration") return;

      const startX = ev.clientX;
      const startY = ev.clientY;
      const { dx: origDx, dy: origDy, scale: origSc } = readNmaTransform(target);
      let moved = false;
      isDragging = true;
      const measurement = createDragMeasurement();

      const moveFn = (me: PointerEvent) => {
        const z = zoomRef.current || 1;
        const rawDx = (me.clientX - startX) / z;
        const rawDy = (me.clientY - startY) / z;
        if (!moved && Math.hypot(rawDx, rawDy) < 3) return;
        moved = true;
        const nextDx = computeSnappedOffset(origDx, me.clientX - startX, z, snapRef.current, 2);
        const nextDy = computeSnappedOffset(origDy, me.clientY - startY, z, snapRef.current, 2);
        measurement.move(me, nextDx - origDx, nextDy - origDy);
        applySvgTransform(target, nextDx, nextDy, origSc);
      };
      const cleanupDrag = () => {
        measurement.close();
        isDragging = false;
        window.removeEventListener("pointermove", moveFn);
        window.removeEventListener("pointerup", upFn);
        window.removeEventListener("pointercancel", cancelFn);
        if (activeDragCleanupRef.current === cleanupDrag) activeDragCleanupRef.current = null;
      };
      const cancelFn = () => {
        cleanupDrag();
        if (moved) {
          applySvgTransform(target, origDx, origDy, origSc);
          refreshSingleMeta(target, false);
        }
      };
      const upFn = () => {
        cleanupDrag();
        if (moved) {
          refreshSingleMeta(target, false);
          flushSerialized(true, "discrete:svg-drag");
        }
      };
      activeDragCleanupRef.current?.();
      activeDragCleanupRef.current = cleanupDrag;
      window.addEventListener("pointermove", moveFn);
      window.addEventListener("pointerup", upFn);
      window.addEventListener("pointercancel", cancelFn);
    };

    const onDblClick = (ev: MouseEvent) => {
      onCanvasInteractRef.current?.();
      const target = findSelectableAt(ev.target, ev.clientX, ev.clientY);
      if (!target) return;
      if (target.getAttribute("data-nma-kind") !== "text") return;
      ev.stopPropagation();
      ev.preventDefault();
      const eid = target.getAttribute("data-nma-eid") || "";
      const isOutlined = target.getAttribute("data-nma-outlined-text") === "1";
      const textNode = target.tagName.toLowerCase() === "text" ? target : target.querySelector("text");
      if (!textNode && !isOutlined) return;
      const initialValue = isOutlined
        ? target.getAttribute("data-nma-outlined-label") ||
          Array.from(target.querySelectorAll("use[data-text]"))
            .map((u) => u.getAttribute("data-text") || "")
            .join("")
            .trim()
        : (textNode?.textContent || "").trim();
      const svgRect = svgEl.getBoundingClientRect();
      const elRect = target.getBoundingClientRect();
      const z = zoomRef.current || 1;
      setInlineEdit({
        eid,
        value: initialValue,
        x: Math.max(4, Math.round((elRect.left - svgRect.left) / z)),
        y: Math.max(4, Math.round((elRect.top - svgRect.top) / z) - 4),
        w: Math.max(120, Math.round(elRect.width / z) + 28),
      });
    };

    svgEl.addEventListener("pointermove", onPointerMove);
    svgEl.addEventListener("pointerleave", onPointerLeave);
    svgEl.addEventListener("pointerdown", onPointerDown);
    svgEl.addEventListener("dblclick", onDblClick);

    cleanupSvgListenersRef.current = () => {
      activeDragCleanupRef.current?.();
      activeDragCleanupRef.current = null;
      if (hoverRaf) {
        window.cancelAnimationFrame(hoverRaf);
        hoverRaf = 0;
      }
      svgEl.removeEventListener("pointermove", onPointerMove);
      svgEl.removeEventListener("pointerleave", onPointerLeave);
      svgEl.removeEventListener("pointerdown", onPointerDown);
      svgEl.removeEventListener("dblclick", onDblClick);
    };
  }, [item.key, item.svgContent, artW, artH, flushSerialized, highlightSelection, refreshSingleMeta, syncPaletteIntoSvg]);

  // Live 60fps palette & colormap sync
  useEffect(() => {
    syncPaletteIntoSvg(svgRef.current, paletteCssText);
  }, [paletteCssText, syncPaletteIntoSvg]);

  // Sync editingStyle class
  useEffect(() => {
    svgRef.current?.classList.toggle("nma-editing-style", editingStyle);
  }, [editingStyle]);

  // Sync selection highlight
  useEffect(() => {
    highlightSelection(svgRef.current, selectedEid);
  }, [selectedEid, highlightSelection]);

  const commitInlineText = (eid: string, nextVal: string) => {
    const svg = svgRef.current;
    setInlineEdit(null);
    if (!svg) return;
    const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as SVGElement | null;
    if (!el) return;
    const prevVal =
      el.getAttribute("data-nma-outlined-text") === "1"
        ? el.getAttribute("data-nma-outlined-label") || ""
        : ((el.tagName.toLowerCase() === "text" ? el : el.querySelector("text"))?.textContent || "");
    if (nextVal.trim() === prevVal.trim()) return;
    const textNode =
      el.getAttribute("data-nma-outlined-text") === "1"
        ? upgradeOutlinedTextToLiveText(el)
        : el.tagName.toLowerCase() === "text"
          ? el
          : el.querySelector("text");
    if (textNode) {
      textNode.textContent = nextVal;
      el.setAttribute("data-nma-label", nextVal.trim().slice(0, 24) || "text");
      refreshSingleMeta(el, true);
      flushSerialized(true, "discrete:svg-text");
    }
  };
  const commitInlineTextRef = useRef(commitInlineText);
  commitInlineTextRef.current = commitInlineText;

  useImperativeHandle(
    ref,
    () => ({
      applyPatch(eid, patch, recordUndo = false) {
        const svg = svgRef.current;
        if (!svg) return;
        const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as SVGElement | null;
        if (!el) return;
        const kind = el.getAttribute("data-nma-kind");
        const isSeries = kind === "illustration";

        if (patch.dx !== undefined || patch.dy !== undefined || patch.scale !== undefined) {
          const cur = readNmaTransform(el);
          applySvgTransform(el, patch.dx ?? cur.dx, patch.dy ?? cur.dy, patch.scale ?? cur.scale);
        }
        if (patch.hidden !== undefined) {
          setNmaElementHidden(el, patch.hidden);
        }

        if (isSeries) {
          const targetCol =
            patch.paletteSlot !== undefined
              ? `var(--c${clampPaletteSlot(patch.paletteSlot)})`
              : patch.color;
          if (targetCol) {
            const shapes = Array.from(el.querySelectorAll("path,rect,circle,polygon,line,polyline,ellipse"));
            if (shapes.length === 0) shapes.push(el);
            shapes.forEach((shape) => {
              const sEl = shape as SVGElement;
              const f = sEl.style.fill || sEl.getAttribute("fill") || "";
              const st = sEl.style.stroke || sEl.getAttribute("stroke") || "";
              if (!isNonRecolorablePaint(f)) {
                sEl.style.fill = targetCol;
              }
              if (!isNonRecolorablePaint(st)) {
                sEl.style.stroke = targetCol;
              }
            });
          }
        } else if (
          el.getAttribute("data-nma-outlined-text") === "1" &&
          patch.text === undefined &&
          patch.fontSize === undefined &&
          patch.fontFamily === undefined &&
          patch.bold === undefined &&
          patch.italic === undefined
        ) {
          const targetCol =
            patch.paletteSlot !== undefined
              ? `var(--c${clampPaletteSlot(patch.paletteSlot)}-ink)`
              : patch.color;
          if (targetCol) {
            el.querySelectorAll("use, path").forEach((node) => {
              const sEl = node as SVGElement;
              sEl.style.fill = targetCol;
            });
          }
        } else {
          if (el.getAttribute("data-nma-outlined-text") === "1") {
            upgradeOutlinedTextToLiveText(el);
          }
          const textNode = (el.tagName.toLowerCase() === "text" ? el : el.querySelector("text")) as SVGElement | null;
          const allTextNodes = Array.from(el.querySelectorAll("text, tspan")) as SVGElement[];
          if (textNode && !allTextNodes.includes(textNode)) allTextNodes.unshift(textNode);
          if (textNode) {
            if (patch.text !== undefined) {
              textNode.textContent = patch.text;
              el.setAttribute("data-nma-label", patch.text.trim().slice(0, 24) || "text");
            }
          }
          for (const tn of allTextNodes) {
            if (patch.fontSize !== undefined) tn.style.fontSize = `${patch.fontSize}px`;
            if (patch.fontFamily !== undefined) tn.style.fontFamily = fontStackFor(patch.fontFamily, "svg");
            if (patch.bold !== undefined) tn.style.fontWeight = patch.bold ? "700" : "400";
            if (patch.italic !== undefined) tn.style.fontStyle = patch.italic ? "italic" : "normal";
            if (patch.color !== undefined) tn.style.fill = patch.color;
            if (patch.paletteSlot !== undefined) {
              tn.style.fill = `var(--c${clampPaletteSlot(patch.paletteSlot)}-ink)`;
            }
          }
        }
        refreshSingleMeta(el, patch.text !== undefined || patch.hidden !== undefined);
        const patchKeys = Object.keys(patch).sort().join(",");
        const undoGroup = recordUndo ? "discrete:svg-patch" : `svg-patch:${eid}:${patchKeys}`;
        flushSerialized(true, undoGroup);
      },
      applyGlobalOp(op) {
        const svg = svgRef.current;
        if (!svg) return;
        if (op === "reset-transforms") {
          svg.querySelectorAll("[data-nma-eid]").forEach((n) => applySvgTransform(n as SVGElement, 0, 0, 1));
          flushSerialized(true, `discrete:svg-global:${op}`);
          return;
        }
        if (op === "clean-grid") {
          svg.querySelectorAll("g[id^='matplotlib.axis'] path").forEach((p) => {
            const st = p.getAttribute("style") || "";
            if (st.includes("stroke-dasharray") || st.includes("#b0b0b0") || st.includes("#94a3b8")) {
              (p as SVGElement).style.display = "none";
            }
          });
          flushSerialized(true, `discrete:svg-global:${op}`);
          return;
        }
        if (op === "thicker-line") {
          svg.querySelectorAll("g[id^='line2d_'] path").forEach((p) => {
            const cur = parseFloat(window.getComputedStyle(p).strokeWidth || "1.5") || 1.5;
            (p as SVGElement).style.strokeWidth = `${Math.min(5, cur + 0.6).toFixed(1)}px`;
          });
          flushSerialized(true, `discrete:svg-global:${op}`);
          return;
        }
        svg.querySelectorAll("text").forEach((t) => {
          const cur = parseFloat(window.getComputedStyle(t).fontSize || "11") || 11;
          if (op === "serif") t.style.fontFamily = fontStackFor("serif", "svg");
          if (op === "sans") t.style.fontFamily = fontStackFor("sans", "svg");
          if (op === "mono") t.style.fontFamily = fontStackFor("mono", "svg");
          if (op === "bigger-font") t.style.fontSize = `${Math.min(26, cur + 1.2).toFixed(1)}px`;
          if (op === "smaller-font") t.style.fontSize = `${Math.max(8.5, cur - 1).toFixed(1)}px`;
        });
        flushSerialized(true, `discrete:svg-global:${op}`);
      },
      nudge(eid, dx, dy) {
        const svg = svgRef.current;
        if (!svg) return;
        const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as SVGElement | null;
        if (!el) return;
        const cur = readNmaTransform(el);
        applySvgTransform(el, cur.dx + dx, cur.dy + dy, cur.scale);
        refreshSingleMeta(el, false);
        flushSerialized(true, `svg-nudge:${eid}`);
      },
      resetTransform(eid) {
        const svg = svgRef.current;
        if (!svg) return;
        const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as SVGElement | null;
        if (!el) return;
        applySvgTransform(el, 0, 0, 1);
        refreshSingleMeta(el, false);
        flushSerialized(true, "discrete:svg-reset");
      },
      toggleHidden(eid) {
        const svg = svgRef.current;
        if (!svg) return;
        const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as SVGElement | null;
        if (!el) return;
        const wasHidden = el.getAttribute("data-nma-hidden") === "1";
        setNmaElementHidden(el, !wasHidden);
        refreshSingleMeta(el, true);
        flushSerialized(true, "discrete:svg-toggle-hidden");
      },
      deleteElement(eid) {
        const svg = svgRef.current;
        if (!svg) return;
        const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`);
        if (!el) return;
        el.remove();
        onSelectDomRef.current(null);
        const nextList = elementsCacheRef.current.filter((x) => x.eid !== eid);
        elementsCacheRef.current = nextList;
        onElementsChangeRef.current(nextList);
        flushSerialized(true, "discrete:svg-delete");
      },
      selectElement(eid) {
        const svg = svgRef.current;
        if (!svg) return;
        highlightSelection(svg, eid);
        if (!eid) {
          onSelectDomRef.current(null);
          return;
        }
        const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`);
        onSelectDomRef.current(el ? readSvgElementInfo(el) : null);
      },
      flushPending() {
        if (inlineEditRef.current) {
          commitInlineTextRef.current(inlineEditRef.current.eid, inlineEditRef.current.value);
        }
        return lastSerializedRef.current || null;
      },
    }),
    [flushSerialized, highlightSelection, refreshSingleMeta],
  );

  // Draggable overlay annotation helper
  const startAnnMove = (ann: DataChartOverlayAnnotation) => (event: React.PointerEvent) => {
    startAnnotationOverlayDrag({
      event,
      ann,
      itemKey: item.key,
      zoom,
      boardWidth: artW,
      boardHeight: artH,
      onSelectDom,
      onSelectAnn,
      pushUndo: fs.pushWorkbenchUndo,
      updateItem: fs.updateActiveWbItem,
      cleanupRef: activeDragCleanupRef,
    });
  };

  useEffect(() => {
    const vp = viewportRef.current;
    if (!vp) return;
    return bindNonPassiveWheelZoom(vp, () => zoomRef.current, onZoomChange, 0.35, 2.4);
  }, [viewportRef, onZoomChange]);

  return (
    <div
      ref={viewportRef}
      id="wb-viewport"
      className="wb-viewport"
      onPointerEnter={() => onCanvasInteractRef.current?.()}
      onPointerDown={(e) => {
        onCanvasInteractRef.current?.();
        if (e.target === viewportRef.current) {
          onSelectDom(null);
          onSelectAnn(null);
          setInlineEdit(null);
          highlightSelection(svgRef.current, null);
        }
      }}
    >
      <div
        className="wb-artboard-space"
        style={{
          width: Math.ceil(artW * zoom),
        }}
      >
        <div
          className="wb-artboard-meta"
          title={`画板 · ${artW} × ${artH} px · 矢量可直编数据图（文字/图例可拖改 · 色板实时联动 · 数值锁定）`}
        >
          <span className="wb-artboard-meta-size">
            画板 · {artW} × {artH} px
          </span>
          <span className="wb-artboard-meta-sep">·</span>
          <span className="wb-artboard-meta-hint">矢量可直编数据图（文字/图例可拖改 · 色板实时联动 · 数值锁定）</span>
        </div>
        <div
          className="wb-artboard-stage"
          style={{
            width: Math.ceil(artW * zoom),
            height: Math.ceil(artH * zoom),
          }}
        >
          <div
            className={`wb-artboard-wrap${grayscale ? " grayscale-preview" : ""}`}
            id="wb-artboard-wrap"
            style={{
              position: "absolute",
              top: 0,
              left: 0,
              transformOrigin: "top left",
              transform: `scale(${zoom})`,
              flexShrink: 0,
            }}
          >
            <div
              className={`wb-artboard${showGrid ? " show-grid" : ""}${editingStyle ? " editing-style" : ""}`}
            style={{
              width: artW,
              height: artH,
              minWidth: artW,
              minHeight: artH,
              position: "relative",
              background: "#FFFFFF",
            }}
          >
            <div ref={hostRef} style={{ width: artW, height: artH, position: "relative" }} />

            {inlineEdit && (
              <input
                type="text"
                autoFocus
                value={inlineEdit.value}
                onChange={(e) => setInlineEdit({ ...inlineEdit, value: e.target.value })}
                onBlur={() => commitInlineText(inlineEdit.eid, inlineEdit.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    commitInlineText(inlineEdit.eid, inlineEdit.value);
                  } else if (e.key === "Escape") {
                    setInlineEdit(null);
                  }
                }}
                style={{
                  position: "absolute",
                  left: inlineEdit.x,
                  top: inlineEdit.y,
                  minWidth: inlineEdit.w,
                  padding: "2px 6px",
                  fontSize: 12.5,
                  fontWeight: 600,
                  border: "2px solid #10B981",
                  borderRadius: 4,
                  background: "#FFFFFF",
                  color: "#0F172A",
                  zIndex: 60,
                  outline: "none",
                }}
              />
            )}

            {/* Draggable vector overlay annotations on top of editable SVG */}
            {item.annotations.length > 0 && (
              <div style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
                {item.annotations.map((ann) => (
                  <div
                    key={ann.id}
                    onPointerDown={startAnnMove(ann)}
                    style={computeOverlayAnnotationStyle(
                      ann,
                      tokens.slots[0].solid,
                      selectedAnnId === ann.id,
                      editingStyle,
                    )}
                  >
                    <span>{ann.text}</span>
                    {ann.formula && (
                      <span
                        style={{ fontSize: Math.max(10, (ann.fontSize || 12) - 1) }}
                        dangerouslySetInnerHTML={{ __html: renderMathHtml(ann.formula) }}
                      />
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
        </div>
      </div>
    </div>
  );
});
