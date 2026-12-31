/* Interactive post-generation vector SVG editor for Mode B data figures.
 * - Instantly recolors live across 232 discrete palettes & 25 colormaps via CSS custom properties (60fps, zero rerun wait).
 * - Automatically splits Matplotlib/PDF SVGs into selectable text labels, movable legends, and color-tunable data series
 *   (numerical geometry stays protected unless nudged, while text can be double-click edited in place and dragged freely). */

import katex from "katex";
import React, { forwardRef, useCallback, useEffect, useImperativeHandle, useMemo, useRef, useState } from "react";
import { buildPaletteCssText, derivePaletteTokens } from "../../lib/figures/paletteEngine";
import { useFigureStudio } from "../../state/FigureStudioContext";
import type {
  DataChartOverlayAnnotation,
  HtmlDomElementInfo,
  HtmlDomElementKind,
  WorkbenchItemState,
} from "../../types/figures";
import type { HtmlDomStylePatch } from "./WorkbenchHtmlLiveCanvas";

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

function rgbToHex(raw: string, fallback = "#0F172A"): string {
  const s = (raw || "").trim();
  if (!s || s === "none" || s === "transparent" || s === "rgba(0, 0, 0, 0)") return "";
  if (s.startsWith("#")) {
    if (s.length === 4) return `#${s[1]}${s[1]}${s[2]}${s[2]}${s[3]}${s[3]}`.toUpperCase();
    return s.slice(0, 7).toUpperCase();
  }
  const m = /rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i.exec(s);
  if (!m) return fallback;
  const hex = (n: number) => Math.max(0, Math.min(255, n)).toString(16).padStart(2, "0");
  return `#${hex(Number(m[1]))}${hex(Number(m[2]))}${hex(Number(m[3]))}`.toUpperCase();
}

function detectFontFamily(ff: string): "sans" | "serif" | "mono" {
  const low = (ff || "").toLowerCase();
  if (low.includes("mono") || low.includes("consolas") || low.includes("courier")) return "mono";
  if (low.includes("serif") || low.includes("times") || low.includes("georgia") || low.includes("song")) return "serif";
  return "sans";
}

function fontStackFor(ff: "sans" | "serif" | "mono"): string {
  if (ff === "serif") return "'Times New Roman', 'Roboto Serif', Georgia, 'Songti SC', serif";
  if (ff === "mono") return "'JetBrains Mono', Consolas, monospace";
  return "'Microsoft YaHei', 'PingFang SC', 'DejaVu Sans', sans-serif";
}

function renderMathHtml(tex?: string): string {
  if (!tex || !tex.trim()) return "";
  try {
    return katex.renderToString(tex, { throwOnError: false, displayMode: false });
  } catch {
    return `<em>${tex}</em>`;
  }
}

function applySvgTransform(el: SVGElement, dx: number, dy: number, scale: number) {
  const rdx = Math.round(dx * 10) / 10;
  const rdy = Math.round(dy * 10) / 10;
  const rsc = Math.round(scale * 100) / 100;
  el.setAttribute("data-nma-dx", String(rdx));
  el.setAttribute("data-nma-dy", String(rdy));
  el.setAttribute("data-nma-scale", String(rsc));
  if (rdx === 0 && rdy === 0 && rsc === 1) {
    el.style.transform = "";
  } else if (rsc === 1) {
    el.style.transform = `translate(${rdx}px, ${rdy}px)`;
  } else {
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    el.style.transform = `translate(${rdx}px, ${rdy}px) scale(${rsc})`;
  }
}

function parseUseMatrix(el: Element): { x: number; y: number; scale: number } | null {
  const tr = el.getAttribute("transform") || "";
  const m = /matrix\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*[-\d.]+\s*,\s*[-\d.]+\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)/i.exec(tr);
  if (m) {
    const scale = Math.hypot(Number(m[1]), Number(m[2])) || 10;
    return { x: Number(m[3]), y: Number(m[4]), scale };
  }
  const x = Number(el.getAttribute("x") || "NaN");
  const y = Number(el.getAttribute("y") || "NaN");
  return Number.isFinite(x) && Number.isFinite(y) ? { x, y, scale: 10 } : null;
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
  let bx = parsed?.x ?? 0;
  let by = parsed?.y ?? 14;
  let fs = parsed?.scale ? Math.max(7, Math.min(28, Math.round(parsed.scale * 10) / 10)) : 10;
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
  const tn = document.createElementNS("http://www.w3.org/2000/svg", "text");
  tn.setAttribute("x", String(Math.round(bx * 10) / 10));
  tn.setAttribute("y", String(Math.round(by * 10) / 10));
  tn.style.fontSize = `${fs}px`;
  tn.style.fontFamily = fontStackFor("serif");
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

  const dx = Number(el.getAttribute("data-nma-dx") || "0") || 0;
  const dy = Number(el.getAttribute("data-nma-dy") || "0") || 0;
  const scale = Number(el.getAttribute("data-nma-scale") || "1") || 1;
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
        let prevPos: { x: number; y: number; scale: number } | null = null;
        let prevFill = "";
        for (const u of allUses) {
          const parent = u.parentElement;
          const pos = parseUseMatrix(u);
          const fill = (u.getAttribute("fill") || (u as SVGElement).style?.fill || "").toLowerCase();
          const tolY = prevPos ? Math.max(4.5, prevPos.scale * 0.55) : 5.5;
          const maxDx = prevPos ? Math.max(18, prevPos.scale * 3.4) : 34;
          const sameLine =
            parent &&
            parent === prevParent &&
            pos &&
            prevPos &&
            Math.abs(pos.y - prevPos.y) <= tolY &&
            pos.x >= prevPos.x - 4 &&
            pos.x - prevPos.x <= maxDx &&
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
  const debounceTimerRef = useRef<number | null>(null);
  const pendingRef = useRef<boolean>(false);
  const cleanupSvgListenersRef = useRef<(() => void) | null>(null);

  const [inlineEdit, setInlineEdit] = useState<{
    eid: string;
    value: string;
    x: number;
    y: number;
    w: number;
  } | null>(null);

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

  const palId = item.paletteId || fs.activePaletteId;
  const cmapId = item.cmapId || fs.activeCmapId;
  const alphaPct = item.alphaPct || 0;
  const palObj = fs.findPalette(palId);
  const cmObj = fs.findColormap(cmapId);
  const customColorsKey = (item.customColors || []).join(",");
  const palColorsKey = item.customColors?.length ? customColorsKey : palObj.colors.join(",");
  const cmStopsKey = cmObj.stops.join(",");

  const tokens = useMemo(() => {
    const colors = palColorsKey ? palColorsKey.split(",") : palObj.colors;
    return derivePaletteTokens(colors, cmObj, alphaPct);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [palColorsKey, cmObj.id, cmStopsKey, alphaPct]);

  const paletteCssText = useMemo(() => buildPaletteCssText(tokens), [tokens]);
  const paletteCssRef = useRef(paletteCssText);
  paletteCssRef.current = paletteCssText;

  const artW = item.svgWidthPx || 900;
  const artH = item.svgHeightPx || 560;

  const flushSerialized = useCallback((recordUndo: boolean): string | null => {
    if (debounceTimerRef.current) {
      window.clearTimeout(debounceTimerRef.current);
      debounceTimerRef.current = null;
    }
    pendingRef.current = false;
    const svg = svgRef.current;
    if (!svg) return null;
    const clean = serializeCleanSvg(svg);
    lastSerializedRef.current = clean;
    updateActiveWbItemRef.current((prev) => ({ ...prev, svgContent: clean }), recordUndo);
    return clean;
  }, []);

  const scheduleSerialized = useCallback(() => {
    pendingRef.current = true;
    if (debounceTimerRef.current) window.clearTimeout(debounceTimerRef.current);
    debounceTimerRef.current = window.setTimeout(() => {
      debounceTimerRef.current = null;
      if (!pendingRef.current) return;
      if (!svgRef.current) {
        pendingRef.current = false;
        return;
      }
      flushSerialized(false);
    }, 650);
  }, [flushSerialized]);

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
    if (!svg) return;
    svg.querySelectorAll("[data-nma-sel='1']").forEach((el) => el.removeAttribute("data-nma-sel"));
    if (eid) {
      const target = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`);
      if (target) target.setAttribute("data-nma-sel", "1");
    }
  }, []);

  const refreshSingleMeta = useCallback((el: Element, syncList = false) => {
    const info = readSvgElementInfo(el);
    if (selectedEidRef.current === info.eid) {
      onSelectDomRef.current(info);
    }
    if (syncList) {
      const idx = elementsCacheRef.current.findIndex((x) => x.eid === info.eid);
      if (idx >= 0) {
        const next = [...elementsCacheRef.current];
        next[idx] = info;
        elementsCacheRef.current = next;
        onElementsChangeRef.current(next);
      }
    }
  }, []);

  // Clean up listeners & timers strictly on unmount (never strip active listeners on self-serialized svgContent updates!)
  useEffect(() => {
    return () => {
      cleanupSvgListenersRef.current?.();
      cleanupSvgListenersRef.current = null;
      lastKeyRef.current = "";
      lastSerializedRef.current = "";
      if (debounceTimerRef.current) {
        window.clearTimeout(debounceTimerRef.current);
        debounceTimerRef.current = null;
      }
      pendingRef.current = false;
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
    if (debounceTimerRef.current) {
      window.clearTimeout(debounceTimerRef.current);
      debounceTimerRef.current = null;
    }
    pendingRef.current = false;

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
        if (
          clientX >= r.left - padX &&
          clientX <= r.right + padX &&
          clientY >= r.top - padY &&
          clientY <= r.bottom + padY
        ) {
          const exactInside = clientX >= r.left && clientX <= r.right && clientY >= r.top && clientY <= r.bottom;
          const cx = (r.left + r.right) / 2;
          const cy = (r.top + r.bottom) / 2;
          const dist = Math.hypot(clientX - cx, clientY - cy);
          const areaPenalty = Math.min(200, (r.width * r.height) / 180);
          const score = (exactInside ? 0 : 120) + (isCard ? 40 : 0) + dist + areaPenalty;
          if (score < bestScore) {
            bestScore = score;
            bestText = el;
          }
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
      const origDx = Number(target.getAttribute("data-nma-dx") || "0") || 0;
      const origDy = Number(target.getAttribute("data-nma-dy") || "0") || 0;
      const origSc = Number(target.getAttribute("data-nma-scale") || "1") || 1;
      let moved = false;
      isDragging = true;

      const moveFn = (me: PointerEvent) => {
        const z = zoomRef.current || 1;
        const rawDx = (me.clientX - startX) / z;
        const rawDy = (me.clientY - startY) / z;
        if (!moved && Math.hypot(rawDx, rawDy) < 3) return;
        moved = true;
        const nextDx = snapRef.current ? Math.round((origDx + rawDx) / 2) * 2 : Math.round(origDx + rawDx);
        const nextDy = snapRef.current ? Math.round((origDy + rawDy) / 2) * 2 : Math.round(origDy + rawDy);
        applySvgTransform(target, nextDx, nextDy, origSc);
      };
      const upFn = () => {
        isDragging = false;
        window.removeEventListener("pointermove", moveFn);
        window.removeEventListener("pointerup", upFn);
        window.removeEventListener("pointercancel", upFn);
        if (moved) {
          refreshSingleMeta(target, false);
          flushSerialized(true);
        }
      };
      window.addEventListener("pointermove", moveFn);
      window.addEventListener("pointerup", upFn);
      window.addEventListener("pointercancel", upFn);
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
      flushSerialized(true);
    }
  };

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
          const curDx = Number(el.getAttribute("data-nma-dx") || "0") || 0;
          const curDy = Number(el.getAttribute("data-nma-dy") || "0") || 0;
          const curSc = Number(el.getAttribute("data-nma-scale") || "1") || 1;
          applySvgTransform(el, patch.dx ?? curDx, patch.dy ?? curDy, patch.scale ?? curSc);
        }
        if (patch.hidden !== undefined) {
          if (patch.hidden) {
            el.setAttribute("data-nma-hidden", "1");
            el.style.visibility = "hidden";
          } else {
            el.removeAttribute("data-nma-hidden");
            el.style.visibility = "";
          }
        }

        if (isSeries) {
          const targetCol =
            patch.paletteSlot !== undefined
              ? `var(--c${Math.max(1, Math.min(6, patch.paletteSlot))})`
              : patch.color;
          if (targetCol) {
            const shapes = Array.from(el.querySelectorAll("path,rect,circle,polygon,line,polyline,ellipse"));
            if (shapes.length === 0) shapes.push(el);
            shapes.forEach((shape) => {
              const sEl = shape as SVGElement;
              const f = sEl.getAttribute("fill") || sEl.style.fill || "";
              const st = sEl.getAttribute("stroke") || sEl.style.stroke || "";
              if (f && f !== "none" && f !== "#ffffff" && f !== "#FFFFFF") {
                sEl.style.fill = targetCol;
              }
              if (st && st !== "none" && st !== "#ffffff" && st !== "#FFFFFF") {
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
              ? `var(--c${Math.max(1, Math.min(6, patch.paletteSlot))}-ink)`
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
            if (patch.fontFamily !== undefined) tn.style.fontFamily = fontStackFor(patch.fontFamily);
            if (patch.bold !== undefined) tn.style.fontWeight = patch.bold ? "700" : "400";
            if (patch.italic !== undefined) tn.style.fontStyle = patch.italic ? "italic" : "normal";
            if (patch.color !== undefined) tn.style.fill = patch.color;
            if (patch.paletteSlot !== undefined) {
              tn.style.fill = `var(--c${Math.max(1, Math.min(6, patch.paletteSlot))}-ink)`;
            }
          }
        }
        refreshSingleMeta(el, patch.text !== undefined || patch.hidden !== undefined);
        void recordUndo;
        flushSerialized(true);
      },
      applyGlobalOp(op) {
        const svg = svgRef.current;
        if (!svg) return;
        if (op === "reset-transforms") {
          svg.querySelectorAll("[data-nma-eid]").forEach((n) => applySvgTransform(n as SVGElement, 0, 0, 1));
          flushSerialized(true);
          return;
        }
        if (op === "clean-grid") {
          svg.querySelectorAll("g[id^='matplotlib.axis'] path").forEach((p) => {
            const st = p.getAttribute("style") || "";
            if (st.includes("stroke-dasharray") || st.includes("#b0b0b0") || st.includes("#94a3b8")) {
              (p as SVGElement).style.display = "none";
            }
          });
          flushSerialized(true);
          return;
        }
        if (op === "thicker-line") {
          svg.querySelectorAll("g[id^='line2d_'] path").forEach((p) => {
            const cur = parseFloat(window.getComputedStyle(p).strokeWidth || "1.5") || 1.5;
            (p as SVGElement).style.strokeWidth = `${Math.min(5, cur + 0.6).toFixed(1)}px`;
          });
          flushSerialized(true);
          return;
        }
        svg.querySelectorAll("text").forEach((t) => {
          const cur = parseFloat(window.getComputedStyle(t).fontSize || "11") || 11;
          if (op === "serif") t.style.fontFamily = fontStackFor("serif");
          if (op === "sans") t.style.fontFamily = fontStackFor("sans");
          if (op === "mono") t.style.fontFamily = fontStackFor("mono");
          if (op === "bigger-font") t.style.fontSize = `${Math.min(26, cur + 1.2).toFixed(1)}px`;
          if (op === "smaller-font") t.style.fontSize = `${Math.max(8.5, cur - 1).toFixed(1)}px`;
        });
        flushSerialized(true);
      },
      nudge(eid, dx, dy) {
        const svg = svgRef.current;
        if (!svg) return;
        const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as SVGElement | null;
        if (!el) return;
        if (pendingRef.current) flushSerialized(false);
        const curDx = Number(el.getAttribute("data-nma-dx") || "0") || 0;
        const curDy = Number(el.getAttribute("data-nma-dy") || "0") || 0;
        const curSc = Number(el.getAttribute("data-nma-scale") || "1") || 1;
        applySvgTransform(el, curDx + dx, curDy + dy, curSc);
        refreshSingleMeta(el, false);
        flushSerialized(true);
      },
      resetTransform(eid) {
        const svg = svgRef.current;
        if (!svg) return;
        const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as SVGElement | null;
        if (!el) return;
        applySvgTransform(el, 0, 0, 1);
        refreshSingleMeta(el, false);
        flushSerialized(true);
      },
      toggleHidden(eid) {
        const svg = svgRef.current;
        if (!svg) return;
        const el = svg.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as SVGElement | null;
        if (!el) return;
        const wasHidden = el.getAttribute("data-nma-hidden") === "1";
        if (wasHidden) {
          el.removeAttribute("data-nma-hidden");
          el.style.visibility = "";
        } else {
          el.setAttribute("data-nma-hidden", "1");
          el.style.visibility = "hidden";
        }
        refreshSingleMeta(el, true);
        flushSerialized(true);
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
        flushSerialized(true);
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
        if (pendingRef.current || debounceTimerRef.current) {
          return flushSerialized(false);
        }
        return lastSerializedRef.current || null;
      },
    }),
    [flushSerialized, highlightSelection, refreshSingleMeta, scheduleSerialized],
  );

  // Draggable overlay annotation helper
  const startAnnMove = (ann: DataChartOverlayAnnotation) => (e: React.PointerEvent) => {
    if (e.button !== 0) return;
    e.stopPropagation();
    onSelectDom(null);
    onSelectAnn(ann.id);
    const sx = e.clientX;
    const sy = e.clientY;
    const ox = ann.x;
    const oy = ann.y;
    let moved = false;
    const onMove = (ev: PointerEvent) => {
      const dx = (ev.clientX - sx) / zoom;
      const dy = (ev.clientY - sy) / zoom;
      if (!moved && Math.hypot(dx, dy) < 2) return;
      if (!moved) {
        fs.pushWorkbenchUndo();
        moved = true;
      }
      fs.updateActiveWbItem((prev) => {
        const target = prev.annotations.find((a) => a.id === ann.id);
        if (target) {
          target.x = Math.round(ox + dx);
          target.y = Math.round(oy + dy);
        }
        return prev;
      });
    };
    const onUp = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
  };

  useEffect(() => {
    const vp = viewportRef.current;
    if (!vp) return;
    const onNativeWheel = (e: WheelEvent) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.09 : 1 / 1.09;
      onZoomChange(Math.max(0.35, Math.min(2.4, Number(((zoomRef.current || 1) * factor).toFixed(2)))));
    };
    vp.addEventListener("wheel", onNativeWheel, { passive: false });
    return () => vp.removeEventListener("wheel", onNativeWheel);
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
                {item.annotations.map((ann) => {
                  const isSel = selectedAnnId === ann.id;
                  const col = ann.color || tokens.slots[0].solid;
                  return (
                    <div
                      key={ann.id}
                      onPointerDown={startAnnMove(ann)}
                      style={{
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
                        boxShadow: isSel && !editingStyle ? "0 0 0 2px #2563EB" : "0 2px 8px rgba(15,23,42,0.10)",
                        display: "flex",
                        flexDirection: "column",
                        justifyContent: "center",
                        gap: 2,
                      }}
                    >
                      <span>{ann.text}</span>
                      {ann.formula && (
                        <span
                          style={{ fontSize: Math.max(10, (ann.fontSize || 12) - 1) }}
                          dangerouslySetInnerHTML={{ __html: renderMathHtml(ann.formula) }}
                        />
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
        </div>
      </div>
    </div>
  );
});
