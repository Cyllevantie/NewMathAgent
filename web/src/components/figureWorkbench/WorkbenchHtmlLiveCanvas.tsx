/* Plan A: 100% zero-loss live HTML+SVG direct editor inside Figure Workbench.
 * Editable boxes/badges/text/formulas support click-select, drag-reposition, double-click text editing, and inspector styling.
 * Bespoke inline <svg> domain schematics are protected as intact units (move/scale/recolor via 232 palettes without breaking inner paths). */

import katex from "katex";
import React, { forwardRef, useCallback, useEffect, useImperativeHandle, useMemo, useRef, useState } from "react";
import { derivePaletteTokens, sampleColormap } from "../../lib/figures/paletteEngine";
import { useFigureStudio } from "../../state/FigureStudioContext";
import type {
  DataChartOverlayAnnotation,
  DerivedPaletteTokens,
  HtmlDomElementInfo,
  HtmlDomElementKind,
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

export interface WorkbenchHtmlLiveHandle {
  applyPatch: (eid: string, patch: HtmlDomStylePatch, recordUndo?: boolean) => void;
  applyGlobalOp: (op: string) => void;
  nudge: (eid: string, dx: number, dy: number) => void;
  resetTransform: (eid: string) => void;
  toggleHidden: (eid: string) => void;
  deleteElement: (eid: string) => void;
  selectElement: (eid: string | null) => void;
  insertNode: (kind: "rect" | "card" | "pill" | "diamond" | "cylinder" | "formula", opts?: { label?: string; iconSvg?: string }) => void;
  insertGroup: (dashed: boolean) => void;
  flushPending: () => string | null;
}

interface Props {
  item: WorkbenchItemState;
  tool: "select" | "connect";
  onToolDone: () => void;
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

const EDITOR_CHROME_STYLE_ID = "nma-live-editor-chrome";
const LIVE_FONT_STYLE_ID = "nma-live-fonts";
const LIVE_PALETTE_STYLE_ID = "nma-live-palette-vars";
const LIVE_BASE_ID = "nma-live-base";

const BUNDLED_FONT_CSS = `
@font-face { font-family: 'Lexend'; src: url('/api/figures/html-assets/fonts/Lexend-Regular.ttf') format('truetype'); font-weight: 400; font-style: normal; font-display: swap; }
@font-face { font-family: 'Lexend'; src: url('/api/figures/html-assets/fonts/Lexend-SemiBold.ttf') format('truetype'); font-weight: 600; font-style: normal; font-display: swap; }
@font-face { font-family: 'Lexend'; src: url('/api/figures/html-assets/fonts/Lexend-Bold.ttf') format('truetype'); font-weight: 700; font-style: normal; font-display: swap; }
@font-face { font-family: 'Roboto Serif'; src: url('/api/figures/html-assets/fonts/RobotoSerif-Regular.ttf') format('truetype'); font-weight: 400; font-style: normal; font-display: swap; }
@font-face { font-family: 'Roboto Serif'; src: url('/api/figures/html-assets/fonts/RobotoSerif-Italic.ttf') format('truetype'); font-weight: 400; font-style: italic; font-display: swap; }
@font-face { font-family: 'Roboto Serif'; src: url('/api/figures/html-assets/fonts/RobotoSerif-Bold.ttf') format('truetype'); font-weight: 700; font-style: normal; font-display: swap; }
`;

function preparePreviewSrcDoc(rawHtml: string): string {
  const html = rawHtml || "<!doctype html><html><head><meta charset='utf-8'/></head><body></body></html>";
  const origin = typeof window !== "undefined" ? window.location.origin : "";
  const baseTag = `<base id="${LIVE_BASE_ID}" href="${origin}/api/figures/html-assets/" />`;
  if (/<head[^>]*>/i.test(html)) {
    return html.replace(/<head[^>]*>/i, (m) => `${m}\n${baseTag}`);
  }
  return `<!doctype html><html><head><meta charset="utf-8"/>${baseTag}</head><body>${html}</body></html>`;
}

const EDITOR_CHROME_CSS = `
html, body {
  overflow: visible !important;
}
html {
  padding: 0 !important;
  margin: 0 !important;
}
html:has(.fig), body:has(.fig) {
  display: block !important;
  min-height: 0 !important;
  min-width: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-nma-eid]:not([data-nma-passthrough="1"]) {
  cursor: pointer;
  pointer-events: auto;
  user-select: none;
  -webkit-user-select: none;
}
svg[data-nma-eid]:not([data-nma-passthrough="1"]) {
  pointer-events: bounding-box;
}
[data-nma-passthrough="1"],
svg.wires,
svg.svg-layer,
svg.bglayer,
svg.bg-layer {
  pointer-events: none !important;
}
[data-nma-hover="1"]:not([data-nma-sel="1"]) {
  outline: 1.5px dashed rgba(37, 99, 235, 0.65) !important;
  outline-offset: 2px !important;
}
[data-nma-sel="1"] {
  outline: 2px solid #2563EB !important;
  outline-offset: 1px !important;
}
[data-nma-kind="illustration"][data-nma-sel="1"] {
  outline: 2px dashed #0EA5E9 !important;
  outline-offset: 1px !important;
}
body.nma-editing-style [data-nma-sel="1"] {
  outline: none !important;
}
[data-nma-editing="1"] {
  outline: 2px solid #10B981 !important;
  outline-offset: 1px !important;
  cursor: text !important;
  user-select: text !important;
}
body:not([data-nma-exporting]) [data-nma-hidden="1"] {
  visibility: visible !important;
  opacity: 0.18 !important;
}
`;

function rgbToHex(raw: string, fallback = "#1E293B"): string {
  const s = (raw || "").trim();
  if (!s || s === "transparent" || s === "rgba(0, 0, 0, 0)") return "";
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

function detectFontFamily(ff: string): "sans" | "serif" | "mono" {
  const low = (ff || "").toLowerCase();
  if (low.includes("mono") || low.includes("consolas") || low.includes("courier")) return "mono";
  if (low.includes("serif") || low.includes("times") || low.includes("georgia") || low.includes("song")) return "serif";
  return "sans";
}

function fontStackFor(ff: "sans" | "serif" | "mono"): string {
  if (ff === "serif") return "'Times New Roman', 'Roboto Serif', Georgia, 'Songti SC', serif";
  if (ff === "mono") return "'JetBrains Mono', Consolas, monospace";
  return "'Microsoft YaHei', 'PingFang SC', Inter, sans-serif";
}

function buildPaletteCssVars(tokens: DerivedPaletteTokens): string {
  const lines = [
    `  --canvas-bg: ${tokens.neutral.canvasBg};`,
    `  --wire-stroke: ${tokens.neutral.wireStroke};`,
    `  --ink-primary: ${tokens.neutral.inkPrimary};`,
    `  --ink-muted: ${tokens.neutral.inkMuted};`,
    `  --grid-line: ${tokens.neutral.gridLine};`,
    `  --bg: ${tokens.neutral.canvasBg};`,
    `  --surface: #FFFFFF;`,
    `  --ink: ${tokens.neutral.inkPrimary};`,
    `  --muted: ${tokens.neutral.inkMuted};`,
    `  --accent: ${tokens.slots[0]?.solid || "#1D4E89"};`,
    `  --accent-2: ${tokens.slots[1]?.solid || "#2A9D8F"};`,
    `  --soft: ${tokens.slots[0]?.soft || "#EFF6FF"};`,
    `  --soft-2: ${tokens.slots[1]?.soft || "#ECFDF5"};`,
    `  --badge: ${tokens.slots[0]?.tint || "#DBEAFE"};`,
  ];
  tokens.slots.forEach((sl, idx) => {
    const n = idx + 1;
    lines.push(`  --c${n}: ${sl.solid};`);
    lines.push(`  --c${n}-solid: ${sl.solid};`);
    lines.push(`  --c${n}-tint: ${sl.tint};`);
    lines.push(`  --c${n}-soft: ${sl.soft};`);
    lines.push(`  --c${n}-ink: ${sl.ink};`);
  });
  const stops = tokens.cmap?.stops?.length ? tokens.cmap.stops : ["#352A87", "#38B99E", "#F9FB0E"];
  for (let i = 0; i < 8; i += 1) {
    lines.push(`  --cmap-${i + 1}: ${sampleColormap(stops, i / 7)};`);
  }
  for (let i = 0; i < 64; i += 1) {
    lines.push(`  --cmap-s${i}: ${sampleColormap(stops, i / 63)};`);
  }
  lines.push(`  --cmap-grad: linear-gradient(90deg, ${stops.join(", ")});`);
  lines.push(`  --cmap-grad-v: linear-gradient(180deg, ${stops.join(", ")});`);
  return `:root, body, body[data-palette], svg {\n${lines.join("\n")}\n}`;
}

function readElementInfo(el: Element, win: Window): HtmlDomElementInfo {
  const htmlEl = el as HTMLElement;
  const cs = win.getComputedStyle(el);
  const eid = el.getAttribute("data-nma-eid") || "";
  const rawKind = (el.getAttribute("data-nma-kind") || "text") as HtmlDomElementKind;
  const isProtected = rawKind === "illustration";
  const textRaw = isProtected ? "" : (el.textContent || "").replace(/\s+/g, " ").trim();
  const ariaLabel = (el.getAttribute("aria-label") || "").trim();
  const label =
    el.getAttribute("data-nma-label") ||
    (isProtected
      ? ariaLabel || `精绘矢量插画 (${Math.round(el.getBoundingClientRect().width)}×${Math.round(el.getBoundingClientRect().height)})`
      : rawKind === "arrow"
        ? ariaLabel || "连接箭头"
        : textRaw.slice(0, 22) || rawKind);

  const dx = Number(el.getAttribute("data-nma-dx") || "0") || 0;
  const dy = Number(el.getAttribute("data-nma-dy") || "0") || 0;
  const scale = Number(el.getAttribute("data-nma-scale") || "1") || 1;
  const fontSize = Math.round((parseFloat(cs.fontSize || "12") || 12) * 10) / 10;
  const fw = parseInt(cs.fontWeight || "400", 10);
  const alignRaw = (cs.textAlign || "left").toLowerCase();
  const align: "left" | "center" | "right" =
    alignRaw === "center" ? "center" : alignRaw === "right" || alignRaw === "end" ? "right" : "left";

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
    fontFamily: detectFontFamily(cs.fontFamily || ""),
    bold: Number.isFinite(fw) ? fw >= 600 : cs.fontWeight === "bold",
    italic: cs.fontStyle === "italic",
    underline: (cs.textDecorationLine || cs.textDecoration || "").includes("underline"),
    align,
    color: rgbToHex(cs.color, "#0F172A") || "#0F172A",
    background: rgbToHex(cs.backgroundColor, "") || "",
    borderColor: rgbToHex(cs.borderTopColor || cs.borderColor, "") || "",
    borderWidth: Math.round((parseFloat(cs.borderTopWidth || "0") || 0) * 10) / 10,
    borderRadius: Math.round((parseFloat(cs.borderTopLeftRadius || "0") || 0) * 10) / 10,
    hidden: el.getAttribute("data-nma-hidden") === "1" || htmlEl.style?.display === "none",
    protected: isProtected,
  };
}

function applyElementTransform(el: Element, dx: number, dy: number, scale: number) {
  const rdx = Math.round(dx * 10) / 10;
  const rdy = Math.round(dy * 10) / 10;
  const rsc = Math.round(scale * 100) / 100;
  el.setAttribute("data-nma-dx", String(rdx));
  el.setAttribute("data-nma-dy", String(rdy));
  el.setAttribute("data-nma-scale", String(rsc));
  const styled = el as HTMLElement;
  if (rdx === 0 && rdy === 0 && rsc === 1) {
    styled.style.transform = "";
  } else if (rsc === 1) {
    styled.style.transform = `translate(${rdx}px, ${rdy}px)`;
  } else {
    styled.style.transform = `translate(${rdx}px, ${rdy}px) scale(${rsc})`;
    styled.style.transformOrigin = "center center";
  }
}

function classifyAndTagDocument(doc: Document, win: Window): HtmlDomElementInfo[] {
  let seq = 1;
  doc.querySelectorAll("[data-nma-eid]").forEach((el) => {
    const m = /^e_(\d+)$/.exec(el.getAttribute("data-nma-eid") || "");
    if (m) seq = Math.max(seq, Number(m[1]) + 1);
  });

  // Two-phase (Read -> Write) classification to avoid layout thrashing on complex HTML+SVG figures.
  const pendingTags: Array<{ el: Element; kind: HtmlDomElementKind }> = [];
  const taggedSet = new Set<Element>();

  const queueTag = (el: Element, kind: HtmlDomElementKind) => {
    if (taggedSet.has(el)) return;
    taggedSet.add(el);
    pendingTags.push({ el, kind });
  };

  const bodyWidth = Math.max(doc.body.clientWidth || 0, doc.body.scrollWidth || 0, 605);
  const bodyHeight = Math.max(doc.body.clientHeight || 0, doc.body.scrollHeight || 0, 360);

  // 1. Protect standalone bespoke <svg> schematics FIRST so child SVG shapes are never split apart,
  //    while keeping full-canvas decorative wire/backdrop SVG overlays strictly click-passthrough!
  doc.querySelectorAll("svg").forEach((svg) => {
    if (svg.parentElement?.closest("svg")) return;
    const explicit = (svg.getAttribute("data-edit") || "").toLowerCase();
    const rect = svg.getBoundingClientRect();
    const cs = win.getComputedStyle(svg);
    const cls = svg.getAttribute("class") || "";
    const isOverlayClass =
      /\b(wires|svg-layer|bglayer|bg-layer|wire-layer|conn-layer|connector-layer|edge-layer|bg-svg)\b/i.test(cls);
    const coversCanvas = rect.width >= bodyWidth * 0.68 && rect.height >= bodyHeight * 0.62;
    const isPassthroughOverlay =
      isOverlayClass ||
      (cs.pointerEvents === "none" &&
        (coversCanvas || (cs.position === "absolute" && rect.width >= bodyWidth * 0.45 && rect.height >= bodyHeight * 0.45))) ||
      (cs.position === "absolute" && coversCanvas);
    if (isPassthroughOverlay) {
      svg.removeAttribute("data-nma-eid");
      svg.removeAttribute("data-nma-kind");
      svg.setAttribute("data-nma-passthrough", "1");
      return;
    }
    const prims = svg.querySelectorAll("path,circle,ellipse,rect,polygon,polyline,line").length;
    if (explicit === "arrow") {
      queueTag(svg, "arrow");
    } else if (explicit === "illustration" || prims >= 3 || rect.width >= 26 || rect.height >= 26) {
      queueTag(svg, "illustration");
    } else if (prims >= 1 && (rect.width >= 10 || rect.height >= 10)) {
      queueTag(svg, "arrow");
    }
  });

  // 2. Tag explicit data-edit HTML elements.
  const leafTaggedAncestors = new Set<Element>();
  doc.querySelectorAll("[data-edit]").forEach((el) => {
    if (el.tagName.toLowerCase() === "svg" || el.closest("svg")) return;
    const raw = (el.getAttribute("data-edit") || "").toLowerCase();
    const kind: HtmlDomElementKind =
      raw === "card" || raw === "badge" || raw === "text" || raw === "formula" || raw === "arrow"
        ? (raw as HtmlDomElementKind)
        : raw === "illustration"
          ? "illustration"
          : "text";
    queueTag(el, kind);
    const hasNestedStructured = Boolean(el.querySelector("[data-edit], svg"));
    if (kind !== "card" && kind !== "arrow" && !hasNestedStructured) leafTaggedAncestors.add(el);
  });

  // Helper to check if an element lives inside an already-tagged non-card leaf (avoids micro-splitting inline spans)
  const insideTaggedLeaf = (el: Element): boolean => {
    let cur = el.parentElement;
    while (cur && cur !== doc.body) {
      if (leafTaggedAncestors.has(cur)) return true;
      cur = cur.parentElement;
    }
    return false;
  };

  // 3. Auto-discover untagged badges, formulas, leaf text blocks, and standalone cards (read-only pass).
  const candidates = doc.body.querySelectorAll("div, section, article, header, footer, h1, h2, h3, h4, p, li, span, td, th");
  candidates.forEach((el) => {
    if (taggedSet.has(el) || el.getAttribute("data-nma-eid")) return;
    if (el.closest("svg") || el.closest(".katex")) return;
    if (insideTaggedLeaf(el)) return;
    const rect = el.getBoundingClientRect();
    if (rect.width < 12 || rect.height < 8) return;
    const cs = win.getComputedStyle(el);
    const hasBg = Boolean(rgbToHex(cs.backgroundColor, ""));
    const hasBorder = (parseFloat(cs.borderTopWidth || "0") || 0) >= 0.7;
    const directText = Array.from(el.childNodes)
      .filter((n) => n.nodeType === 3)
      .map((n) => (n.textContent || "").trim())
      .join("")
      .trim();

    if (
      el.classList.contains("math") ||
      el.classList.contains("math-chip") ||
      el.classList.contains("formula") ||
      el.querySelector(":scope > .katex")
    ) {
      queueTag(el, "formula");
      leafTaggedAncestors.add(el);
      return;
    }
    const minTextLen = el.hasAttribute("data-slot") || el.classList.contains("slot") || hasBg || hasBorder ? 1 : 2;
    if (directText.length >= minTextLen) {
      const kind: HtmlDomElementKind = hasBg && rect.height <= 36 && rect.width <= 260 ? "badge" : "text";
      queueTag(el, kind);
      leafTaggedAncestors.add(el);
      return;
    }
    if ((hasBg || hasBorder) && rect.width >= 64 && rect.height >= 28 && rect.width < bodyWidth * 0.96) {
      // Skip wrapper divs that already directly wrap tagged cards
      if (el.querySelector("[data-edit='card']")) return;
      queueTag(el, "card");
    }
  });

  // Write pass: apply attributes in one batch
  for (const { el, kind } of pendingTags) {
    if (!el.getAttribute("data-nma-eid")) {
      el.setAttribute("data-nma-eid", `e_${seq++}`);
    }
    el.setAttribute("data-nma-kind", kind);
  }

  // Collect metadata in one read pass
  const out: HtmlDomElementInfo[] = [];
  doc.querySelectorAll("[data-nma-eid]").forEach((el) => {
    if (el.parentElement?.closest("svg")) return;
    out.push(readElementInfo(el, win));
  });
  return out;
}

function serializeCleanHtml(doc: Document): string {
  const clone = doc.documentElement.cloneNode(true) as HTMLElement;
  clone.querySelector(`#${EDITOR_CHROME_STYLE_ID}`)?.remove();
  clone.querySelector(`#${LIVE_FONT_STYLE_ID}`)?.remove();
  clone.querySelector(`#${LIVE_PALETTE_STYLE_ID}`)?.remove();
  clone.querySelector(`#${LIVE_BASE_ID}`)?.remove();
  clone.querySelector("body")?.classList.remove("nma-editing-style");
  clone.querySelector("body")?.removeAttribute("data-nma-bound");
  clone.querySelectorAll("[data-nma-sel],[data-nma-hover],[data-nma-editing],[data-nma-passthrough],[contenteditable]").forEach((el) => {
    el.removeAttribute("data-nma-sel");
    el.removeAttribute("data-nma-hover");
    el.removeAttribute("data-nma-editing");
    el.removeAttribute("data-nma-passthrough");
    el.removeAttribute("contenteditable");
  });
  return `<!doctype html>\n${clone.outerHTML}`;
}

function renderMathHtml(tex?: string): string {
  if (!tex || !tex.trim()) return "";
  try {
    return katex.renderToString(tex, { throwOnError: false, displayMode: false });
  } catch {
    return `<em>${tex}</em>`;
  }
}

export const WorkbenchHtmlLiveCanvas = forwardRef<WorkbenchHtmlLiveHandle, Props>(function WorkbenchHtmlLiveCanvas(
  {
    item,
    tool,
    onToolDone,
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
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const lastSerializedRef = useRef<string>(item.htmlContent || "");
  const lastKeyRef = useRef<string>(item.key);
  const [srcDocVersion, setSrcDocVersion] = useState(0);
  const [loadedHtml, setLoadedHtml] = useState<string>(item.htmlContent || "");
  const [measuredSize, setMeasuredSize] = useState<{ w: number; h: number } | null>(null);
  const [connectStart, setConnectStart] = useState<{ x: number; y: number } | null>(null);
  const [connectCur, setConnectCur] = useState<{ x: number; y: number } | null>(null);
  const elementsCacheRef = useRef<HtmlDomElementInfo[]>([]);
  const debounceCommitTimerRef = useRef<number | null>(null);
  const pendingCommitRef = useRef<boolean>(false);

  // Stable refs so iframe DOM listeners never go stale and never force re-binding
  const selectedEidRef = useRef<string | null>(selectedEid);
  selectedEidRef.current = selectedEid;
  const toolRef = useRef(tool);
  toolRef.current = tool;
  const zoomRef = useRef(zoom);
  zoomRef.current = zoom;
  const snapRef = useRef(snap);
  snapRef.current = snap;
  const editingStyleRef = useRef(editingStyle);
  editingStyleRef.current = editingStyle;
  const onSelectDomRef = useRef(onSelectDom);
  onSelectDomRef.current = onSelectDom;
  const onSelectAnnRef = useRef(onSelectAnn);
  onSelectAnnRef.current = onSelectAnn;
  const onElementsChangeRef = useRef(onElementsChange);
  onElementsChangeRef.current = onElementsChange;
  const onZoomChangeRef = useRef(onZoomChange);
  onZoomChangeRef.current = onZoomChange;
  const onCanvasInteractRef = useRef(onCanvasInteract);
  onCanvasInteractRef.current = onCanvasInteract;
  const updateActiveWbItemRef = useRef(fs.updateActiveWbItem);
  updateActiveWbItemRef.current = fs.updateActiveWbItem;
  const undoWbRef = useRef(fs.undoWorkbench);
  undoWbRef.current = fs.undoWorkbench;
  const redoWbRef = useRef(fs.redoWorkbench);
  redoWbRef.current = fs.redoWorkbench;
  const insertSeqRef = useRef(0);

  useEffect(() => {
    if (tool !== "connect") {
      setConnectStart(null);
      setConnectCur(null);
    }
  }, [tool]);

  // Memoize palette tokens strictly on palette/colormap values so unrelated context changes never touch the iframe
  const palId = item.paletteId || fs.activePaletteId;
  const cmapId = item.cmapId || fs.activeCmapId;
  const alphaPct = item.alphaPct || 0;
  const customColorsKey = (item.customColors || []).join(",");
  const palObj = fs.findPalette(palId);
  const cmObj = fs.findColormap(cmapId);
  const palColorsKey = item.customColors?.length ? customColorsKey : palObj.colors.join(",");
  const cmStopsKey = cmObj.stops.join(",");

  const tokens = useMemo(() => {
    const colors = palColorsKey ? palColorsKey.split(",") : palObj.colors;
    return derivePaletteTokens(colors, cmObj, alphaPct);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [palColorsKey, cmObj.id, cmStopsKey, alphaPct]);

  const paletteCssText = useMemo(() => buildPaletteCssVars(tokens), [tokens]);
  const paletteCssTextRef = useRef(paletteCssText);
  paletteCssTextRef.current = paletteCssText;

  const srcDocHtml = useMemo(() => preparePreviewSrcDoc(loadedHtml), [loadedHtml]);

  const baseW = item.htmlWidthPx || 605;
  const baseH = item.htmlHeightPx || 406;
  const artW = measuredSize ? Math.max(baseW, measuredSize.w) : baseW;
  const artH = measuredSize ? Math.max(baseH, measuredSize.h) : baseH;

  // Reload iframe ONLY when switching to a different figure OR when Undo/Redo replaces htmlContent externally
  useEffect(() => {
    const nextHtml = item.htmlContent || "";
    if (item.key !== lastKeyRef.current || (nextHtml && nextHtml !== lastSerializedRef.current)) {
      if (debounceCommitTimerRef.current) {
        window.clearTimeout(debounceCommitTimerRef.current);
        debounceCommitTimerRef.current = null;
      }
      pendingCommitRef.current = false;
      lastKeyRef.current = item.key;
      lastSerializedRef.current = nextHtml;
      setMeasuredSize(null);
      setLoadedHtml(nextHtml);
      setSrcDocVersion((v) => v + 1);
    }
  }, [item.key, item.htmlContent]);

  useEffect(() => {
    return () => {
      if (debounceCommitTimerRef.current) {
        window.clearTimeout(debounceCommitTimerRef.current);
        debounceCommitTimerRef.current = null;
      }
    };
  }, []);

  const flushSerializedHtml = useCallback((doc: Document, recordUndo: boolean): string => {
    if (debounceCommitTimerRef.current) {
      window.clearTimeout(debounceCommitTimerRef.current);
      debounceCommitTimerRef.current = null;
    }
    pendingCommitRef.current = false;
    const clean = serializeCleanHtml(doc);
    lastSerializedRef.current = clean;
    updateActiveWbItemRef.current((prev) => ({ ...prev, htmlContent: clean }), recordUndo);
    return clean;
  }, []);

  const scheduleSerializedHtml = useCallback(
    (doc: Document) => {
      pendingCommitRef.current = true;
      if (debounceCommitTimerRef.current) window.clearTimeout(debounceCommitTimerRef.current);
      debounceCommitTimerRef.current = window.setTimeout(() => {
        debounceCommitTimerRef.current = null;
        if (!pendingCommitRef.current) return;
        if (iframeRef.current?.contentDocument !== doc) {
          pendingCommitRef.current = false;
          return;
        }
        flushSerializedHtml(doc, false);
      }, 650);
    },
    [flushSerializedHtml],
  );

  // Fast single-element metadata refresh (O(1) instead of rescanning all 60+ DOM nodes)
  const updateSingleElementMeta = useCallback((el: Element, win: Window, syncList = false) => {
    const info = readElementInfo(el, win);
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

  // Full commit used when DOM structure changes (insert/delete/global op) or drag finishes
  const commitDocument = useCallback(
    (doc: Document, win: Window, recordUndo = true, rescanList = false) => {
      flushSerializedHtml(doc, recordUndo);
      if (rescanList) {
        const list: HtmlDomElementInfo[] = [];
        doc.querySelectorAll("[data-nma-eid]").forEach((el) => {
          if (el.parentElement?.closest("svg")) return;
          list.push(readElementInfo(el, win));
        });
        elementsCacheRef.current = list;
        onElementsChangeRef.current(list);
      }
      if (selectedEidRef.current) {
        const curEl = doc.querySelector(`[data-nma-eid="${CSS.escape(selectedEidRef.current)}"]`);
        onSelectDomRef.current(curEl ? readElementInfo(curEl, win) : null);
      }
    },
    [flushSerializedHtml],
  );

  // Sync 232-palette CSS custom properties into live iframe instantly (0-cost no-op if unchanged, never touches @font-face!)
  const syncPaletteIntoIframe = useCallback((doc: Document | null | undefined, cssText: string) => {
    if (!doc || !doc.head) return;
    let styleEl = doc.getElementById(LIVE_PALETTE_STYLE_ID) as HTMLStyleElement | null;
    if (!styleEl) {
      styleEl = doc.createElement("style");
      styleEl.id = LIVE_PALETTE_STYLE_ID;
      doc.head.appendChild(styleEl);
    }
    if (styleEl.textContent !== cssText) {
      styleEl.textContent = cssText;
    }
  }, []);

  useEffect(() => {
    syncPaletteIntoIframe(iframeRef.current?.contentDocument, paletteCssText);
  }, [paletteCssText, syncPaletteIntoIframe]);

  // Sync editingStyle body class so selection outline disappears while tuning colors/borders
  useEffect(() => {
    const body = iframeRef.current?.contentDocument?.body;
    if (!body) return;
    body.classList.toggle("nma-editing-style", editingStyle);
  }, [editingStyle]);

  // Sync selection outline highlight inside iframe
  const highlightSelection = useCallback((doc: Document | null | undefined, eid: string | null) => {
    if (!doc) return;
    doc.querySelectorAll("[data-nma-sel='1']").forEach((el) => el.removeAttribute("data-nma-sel"));
    if (eid) {
      const target = doc.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`);
      if (target) target.setAttribute("data-nma-sel", "1");
    }
  }, []);

  useEffect(() => {
    highlightSelection(iframeRef.current?.contentDocument, selectedEid);
  }, [selectedEid, highlightSelection]);

  // Bind iframe interactive DOM editor once the iframe loads (idempotent via data-nma-bound guard)
  const handleIframeLoad = useCallback(() => {
    const iframe = iframeRef.current;
    const doc = iframe?.contentDocument;
    const win = iframe?.contentWindow;
    if (!doc || !win || !doc.body) return;
    if (doc.body.getAttribute("data-nma-bound") === "1") return;
    doc.body.setAttribute("data-nma-bound", "1");

    // 1. Inject static bundled fonts ONCE, editor chrome CSS, and active 232-palette CSS tokens
    if (!doc.getElementById(LIVE_FONT_STYLE_ID)) {
      const fontEl = doc.createElement("style");
      fontEl.id = LIVE_FONT_STYLE_ID;
      fontEl.textContent = BUNDLED_FONT_CSS;
      doc.head.appendChild(fontEl);
    }
    let chromeEl = doc.getElementById(EDITOR_CHROME_STYLE_ID) as HTMLStyleElement | null;
    if (!chromeEl) {
      chromeEl = doc.createElement("style");
      chromeEl.id = EDITOR_CHROME_STYLE_ID;
      doc.head.appendChild(chromeEl);
    }
    chromeEl.textContent = EDITOR_CHROME_CSS;
    syncPaletteIntoIframe(doc, paletteCssTextRef.current);
    doc.body.classList.toggle("nma-editing-style", editingStyleRef.current);

    // Measure actual rendered body bounds so double-padded html/body rules never clip edges
    const bodyRect = doc.body.getBoundingClientRect();
    const fitW = Math.ceil(Math.max(bodyRect.width, doc.body.scrollWidth || 0));
    const fitH = Math.ceil(Math.max(bodyRect.height, doc.body.scrollHeight || 0));
    if (fitW > 0 && fitH > 0) {
      setMeasuredSize((prev) => (prev && prev.w === fitW && prev.h === fitH ? prev : { w: fitW, h: fitH }));
      // Auto-fit initial zoom if the measured figure exceeds the center stage width/height
      const vp = viewportRef.current;
      if (vp && vp.clientWidth > 120 && vp.clientHeight > 120) {
        const curZ = zoomRef.current || 1;
        const maxFit = Math.min((vp.clientWidth - 44) / fitW, (vp.clientHeight - 134) / fitH, 1.0);
        if (fitW * curZ > vp.clientWidth - 32 || fitH * curZ > vp.clientHeight - 116) {
          onZoomChangeRef.current(Math.max(0.45, Number(maxFit.toFixed(2))));
        }
      }
    }

    // 2. Discover & tag editable boxes/text + protected <svg> illustrations
    const discovered = classifyAndTagDocument(doc, win);
    elementsCacheRef.current = discovered;
    onElementsChangeRef.current(discovered);
    highlightSelection(doc, selectedEidRef.current);
    // Re-sync Inspector with reloaded iframe DOM (critical after Ctrl+Z / Ctrl+Y undo-redo reload!)
    if (selectedEidRef.current) {
      const curEl = doc.querySelector(`[data-nma-eid="${CSS.escape(selectedEidRef.current)}"]`);
      onSelectDomRef.current(curEl ? readElementInfo(curEl, win) : null);
    }

    // 3. Realm-safe helper to resolve selectable target from any click/hover inside the iframe.
    // IMPORTANT: Never use `raw instanceof Element` across iframe realms — parent `Element` !== iframe `win.Element`!
    const findDirectSelectable = (raw: EventTarget | null): Element | null => {
      if (!raw || typeof raw !== "object") return null;
      const node = raw as Node;
      const el: Element | null =
        node.nodeType === 1 ? (node as Element) : node.nodeType === 3 ? node.parentElement : null;
      if (!el || typeof el.closest !== "function") return null;
      // Clicking anywhere inside a bespoke protected <svg> resolves to that <svg> unit (passthrough wire layers are ignored).
      const svgAncestor = el.closest("svg");
      if (svgAncestor) {
        let topSvg: Element = svgAncestor;
        while (topSvg.parentElement?.closest("svg")) {
          topSvg = topSvg.parentElement.closest("svg")!;
        }
        if (topSvg.getAttribute("data-nma-passthrough") !== "1" && topSvg.getAttribute("data-nma-eid")) {
          return topSvg;
        }
      }
      return el.closest("[data-nma-eid]:not([data-nma-passthrough='1'])");
    };

    // Forgiving proximity hit-tester: clicking slightly beside inline text/badges/formulas inside a card
    // effortlessly selects that text block instead of requiring pixel-perfect hits on thin spans,
    // while clicking open padding/border of a card still selects the card itself.
    const findSelectableAt = (raw: EventTarget | null, clientX?: number, clientY?: number): Element | null => {
      const direct = findDirectSelectable(raw);
      if (clientX === undefined || clientY === undefined) return direct;
      const directKind = direct?.getAttribute("data-nma-kind") || "";
      if (direct && directKind !== "card") return direct;

      const scope: ParentNode = direct || doc.body;
      const leaves = scope.querySelectorAll(
        "[data-nma-eid][data-nma-kind='text'], [data-nma-eid][data-nma-kind='badge'], [data-nma-eid][data-nma-kind='formula']",
      );
      let bestLeaf: Element | null = null;
      let bestScore = Infinity;
      for (let i = 0; i < leaves.length; i += 1) {
        const el = leaves[i];
        if (el.getAttribute("data-nma-hidden") === "1" || el.closest("svg")) continue;
        const r = el.getBoundingClientRect();
        if (r.width <= 0 || r.height <= 0) continue;
        const padX = Math.max(6, (24 - r.width) / 2);
        const padY = Math.max(5, (22 - r.height) / 2);
        if (
          clientX >= r.left - padX &&
          clientX <= r.right + padX &&
          clientY >= r.top - padY &&
          clientY <= r.bottom + padY
        ) {
          const exactInside = clientX >= r.left && clientX <= r.right && clientY >= r.top && clientY <= r.bottom;
          const dist = Math.hypot(clientX - (r.left + r.right) / 2, clientY - (r.top + r.bottom) / 2);
          const areaPenalty = Math.min(180, (r.width * r.height) / 220);
          const score = (exactInside ? 0 : 100) + dist + areaPenalty;
          if (score < bestScore) {
            bestScore = score;
            bestLeaf = el;
          }
        }
      }
      return bestLeaf || direct;
    };

    // Throttled hover highlight (batches via rAF so mouse sweep is 0-lag & matches click hit-testing 1:1)
    let hoveredEl: Element | null = null;
    let lastHoverPt: { target: EventTarget | null; x: number; y: number } | null = null;
    let hoverRaf = 0;
    let isDragging = false;

    doc.addEventListener("pointerenter", () => {
      onCanvasInteractRef.current?.();
    });
    doc.addEventListener("pointermove", (ev) => {
      if (isDragging) return;
      lastHoverPt = { target: ev.target, x: ev.clientX, y: ev.clientY };
      if (hoverRaf) return;
      hoverRaf = win.requestAnimationFrame(() => {
        hoverRaf = 0;
        if (isDragging || !lastHoverPt || doc.querySelector("[data-nma-editing='1']")) return;
        const target = findSelectableAt(lastHoverPt.target, lastHoverPt.x, lastHoverPt.y);
        if (target !== hoveredEl) {
          hoveredEl?.removeAttribute("data-nma-hover");
          hoveredEl = target;
          hoveredEl?.setAttribute("data-nma-hover", "1");
          doc.body.style.cursor = hoveredEl ? "pointer" : "";
        }
      });
    });
    doc.addEventListener("pointerleave", () => {
      if (hoverRaf) {
        win.cancelAnimationFrame(hoverRaf);
        hoverRaf = 0;
      }
      lastHoverPt = null;
      hoveredEl?.removeAttribute("data-nma-hover");
      hoveredEl = null;
      doc.body.style.cursor = "";
    });

    // Forward mouse wheel inside iframe to canvas zoom so wheel zoom works anywhere over the figure
    doc.addEventListener(
      "wheel",
      (ev) => {
        ev.preventDefault();
        const factor = ev.deltaY < 0 ? 1.09 : 1 / 1.09;
        const nextZoom = Math.max(0.4, Math.min(2.4, Number(((zoomRef.current || 1) * factor).toFixed(2))));
        onZoomChangeRef.current(nextZoom);
      },
      { passive: false },
    );

    // Forward keyboard shortcuts (Ctrl+Z/Y, Arrow nudge, Delete, Escape) when focus is inside the iframe
    doc.addEventListener("keydown", (ev) => {
      if (doc.querySelector("[data-nma-editing='1']")) return;
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "z" && !ev.shiftKey) {
        ev.preventDefault();
        undoWbRef.current();
        return;
      }
      if ((ev.ctrlKey || ev.metaKey) && (ev.key.toLowerCase() === "y" || (ev.shiftKey && ev.key.toLowerCase() === "z"))) {
        ev.preventDefault();
        redoWbRef.current();
        return;
      }
      const selEid = selectedEidRef.current;
      if (!selEid) return;
      if (ev.key === "Escape") {
        highlightSelection(doc, null);
        onSelectDomRef.current(null);
        return;
      }
      if (ev.key === "Delete" || ev.key === "Backspace") {
        ev.preventDefault();
        const el = doc.querySelector(`[data-nma-eid="${CSS.escape(selEid)}"]`);
        if (el) {
          el.remove();
          onSelectDomRef.current(null);
          commitDocument(doc, win, true, true);
        }
        return;
      }
      if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(ev.key)) {
        ev.preventDefault();
        const el = doc.querySelector(`[data-nma-eid="${CSS.escape(selEid)}"]`);
        if (!el) return;
        const step = ev.shiftKey ? 5 : 1;
        const dx = ev.key === "ArrowLeft" ? -step : ev.key === "ArrowRight" ? step : 0;
        const dy = ev.key === "ArrowUp" ? -step : ev.key === "ArrowDown" ? step : 0;
        const curDx = Number(el.getAttribute("data-nma-dx") || "0") || 0;
        const curDy = Number(el.getAttribute("data-nma-dy") || "0") || 0;
        const curSc = Number(el.getAttribute("data-nma-scale") || "1") || 1;
        if (pendingCommitRef.current) flushSerializedHtml(doc, false);
        applyElementTransform(el, curDx + dx, curDy + dy, curSc);
        updateSingleElementMeta(el, win, false);
        flushSerializedHtml(doc, true);
      }
    });

    // Click to select + 60fps pure-DOM drag to reposition (zero React re-renders during drag!)
    doc.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0 || toolRef.current === "connect") return;
      onCanvasInteractRef.current?.();
      const activeEdit = doc.querySelector("[data-nma-editing='1']");
      if (activeEdit && activeEdit.contains(ev.target as Node)) return;

      const target = findSelectableAt(ev.target, ev.clientX, ev.clientY);
      if (!target) {
        highlightSelection(doc, null);
        onSelectDomRef.current(null);
        onSelectAnnRef.current(null);
        return;
      }
      const eid = target.getAttribute("data-nma-eid") || "";
      highlightSelection(doc, eid);
      onSelectAnnRef.current(null);
      onSelectDomRef.current(readElementInfo(target, win));
      try {
        win.focus();
      } catch {
        /* ignore */
      }

      const startX = ev.screenX;
      const startY = ev.screenY;
      const origDx = Number(target.getAttribute("data-nma-dx") || "0") || 0;
      const origDy = Number(target.getAttribute("data-nma-dy") || "0") || 0;
      const origScale = Number(target.getAttribute("data-nma-scale") || "1") || 1;
      let moved = false;
      isDragging = true;

      const onMove = (me: PointerEvent) => {
        const z = zoomRef.current || 1;
        const rawDx = (me.screenX - startX) / z;
        const rawDy = (me.screenY - startY) / z;
        if (!moved && Math.hypot(rawDx, rawDy) < 3) return;
        moved = true;
        const nextDx = snapRef.current ? Math.round((origDx + rawDx) / 2) * 2 : Math.round(origDx + rawDx);
        const nextDy = snapRef.current ? Math.round((origDy + rawDy) / 2) * 2 : Math.round(origDy + rawDy);
        // Pure GPU transform update during drag: 0 React renders, 0 layout thrash!
        applyElementTransform(target, nextDx, nextDy, origScale);
      };
      const onUp = () => {
        isDragging = false;
        win.removeEventListener("pointermove", onMove);
        win.removeEventListener("pointerup", onUp);
        win.removeEventListener("pointercancel", onUp);
        window.removeEventListener("pointermove", onMove);
        window.removeEventListener("pointerup", onUp);
        window.removeEventListener("pointercancel", onUp);
        if (moved) {
          commitDocument(doc, win, true, false);
        }
      };
      win.addEventListener("pointermove", onMove);
      win.addEventListener("pointerup", onUp);
      win.addEventListener("pointercancel", onUp);
      window.addEventListener("pointermove", onMove);
      window.addEventListener("pointerup", onUp);
      window.addEventListener("pointercancel", onUp);
    });

    // Double-click editable HTML text/badge/card/formula for instant in-place text editing
    doc.addEventListener("dblclick", (ev) => {
      onCanvasInteractRef.current?.();
      const target = findSelectableAt(ev.target, ev.clientX, ev.clientY);
      if (!target) return;
      if (target.getAttribute("data-nma-kind") === "illustration" || target.tagName.toLowerCase() === "svg") return;
      ev.preventDefault();
      const htmlEl = target as HTMLElement;
      const originalInnerHtml = htmlEl.innerHTML;
      htmlEl.setAttribute("contenteditable", "true");
      htmlEl.setAttribute("data-nma-editing", "1");
      htmlEl.focus();

      let cancelled = false;
      const finishEdit = () => {
        htmlEl.removeAttribute("contenteditable");
        htmlEl.removeAttribute("data-nma-editing");
        htmlEl.removeEventListener("blur", finishEdit);
        htmlEl.removeEventListener("keydown", onKey);
        if (cancelled) {
          htmlEl.innerHTML = originalInnerHtml;
          updateSingleElementMeta(htmlEl, win, true);
          return;
        }
        updateSingleElementMeta(htmlEl, win, true);
        commitDocument(doc, win, true, false);
      };
      const onKey = (ke: KeyboardEvent) => {
        if (ke.key === "Escape") {
          ke.preventDefault();
          ke.stopPropagation();
          cancelled = true;
          htmlEl.blur();
        }
      };
      htmlEl.addEventListener("blur", finishEdit);
      htmlEl.addEventListener("keydown", onKey);
    });
  }, [commitDocument, highlightSelection, scheduleSerializedHtml, syncPaletteIntoIframe, updateSingleElementMeta]);

  // Safety fallback in case srcDoc completed synchronously before React attached onLoad
  useEffect(() => {
    if (!loadedHtml) return;
    const timer = window.setTimeout(() => {
      const doc = iframeRef.current?.contentDocument;
      if (doc && doc.readyState === "complete" && doc.body && doc.body.getAttribute("data-nma-bound") !== "1") {
        handleIframeLoad();
      }
    }, 60);
    return () => window.clearTimeout(timer);
  }, [loadedHtml, srcDocVersion, handleIframeLoad]);

  useImperativeHandle(
    ref,
    () => ({
      applyPatch(eid, patch, recordUndo = false) {
        void recordUndo;
        const doc = iframeRef.current?.contentDocument;
        const win = iframeRef.current?.contentWindow;
        if (!doc || !win) return;
        const el = doc.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as HTMLElement | null;
        if (!el) return;
        const isProtected = el.getAttribute("data-nma-kind") === "illustration";

        if (patch.dx !== undefined || patch.dy !== undefined || patch.scale !== undefined) {
          const curDx = Number(el.getAttribute("data-nma-dx") || "0") || 0;
          const curDy = Number(el.getAttribute("data-nma-dy") || "0") || 0;
          const curSc = Number(el.getAttribute("data-nma-scale") || "1") || 1;
          applyElementTransform(el, patch.dx ?? curDx, patch.dy ?? curDy, patch.scale ?? curSc);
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
        if (!isProtected) {
          const isCard = el.getAttribute("data-nma-kind") === "card";
          const propagateToTextChildren = (fn: (child: HTMLElement) => void) => {
            el.querySelectorAll(".slot, span, p, div, li, h1, h2, h3, h4, td, th").forEach((child) => {
              if (child.closest("svg")) return;
              if (!isCard && child.hasAttribute("data-nma-eid")) return;
              if (child.getAttribute("data-nma-kind") === "illustration") return;
              fn(child as HTMLElement);
            });
          };
          if (patch.text !== undefined) el.textContent = patch.text;
          if (patch.fontSize !== undefined) {
            el.style.fontSize = `${patch.fontSize}px`;
            if (isCard) propagateToTextChildren((c) => { c.style.fontSize = `${patch.fontSize}px`; });
          }
          if (patch.fontFamily !== undefined) {
            const ff = fontStackFor(patch.fontFamily);
            el.style.fontFamily = ff;
            if (isCard) propagateToTextChildren((c) => { c.style.fontFamily = ff; });
          }
          if (patch.bold !== undefined) {
            const fw = patch.bold ? "700" : "400";
            el.style.fontWeight = fw;
            if (isCard) propagateToTextChildren((c) => { c.style.fontWeight = fw; });
          }
          if (patch.italic !== undefined) {
            const fs = patch.italic ? "italic" : "normal";
            el.style.fontStyle = fs;
            if (isCard) propagateToTextChildren((c) => { c.style.fontStyle = fs; });
          }
          if (patch.underline !== undefined) {
            const td = patch.underline ? "underline" : "none";
            el.style.textDecoration = td;
            if (isCard) propagateToTextChildren((c) => { c.style.textDecoration = td; });
          }
          if (patch.align !== undefined) {
            el.style.textAlign = patch.align;
            if (isCard) propagateToTextChildren((c) => { c.style.textAlign = patch.align!; });
          }
          if (patch.color !== undefined) {
            el.style.color = patch.color;
            propagateToTextChildren((c) => { c.style.color = patch.color!; });
          }
          if (patch.background !== undefined) el.style.background = patch.background;
          if (patch.borderColor !== undefined) {
            el.style.borderColor = patch.borderColor;
            if (!el.style.borderStyle || el.style.borderStyle === "none") el.style.borderStyle = "solid";
          }
          if (patch.borderWidth !== undefined) {
            el.style.borderWidth = `${patch.borderWidth}px`;
            if (patch.borderWidth > 0 && (!el.style.borderStyle || el.style.borderStyle === "none")) {
              el.style.borderStyle = "solid";
            }
          }
          if (patch.borderRadius !== undefined) el.style.borderRadius = `${patch.borderRadius}px`;
          if (patch.paletteSlot !== undefined) {
            const k = Math.max(1, Math.min(6, patch.paletteSlot));
            const kind = el.getAttribute("data-nma-kind");
            if (kind === "badge") {
              el.style.background = `var(--c${k})`;
              el.style.color = "#FFFFFF";
            } else if (kind === "card") {
              el.style.borderColor = `var(--c${k})`;
            } else {
              el.style.color = `var(--c${k}-ink)`;
              if (el.style.background) el.style.background = `var(--c${k}-soft)`;
            }
          }
        }
        const listNeedsSync = patch.text !== undefined || patch.hidden !== undefined;
        updateSingleElementMeta(el, win, listNeedsSync);
        // Coalesce slider/typing bursts into one undo entry via updateActiveWbItem's 600ms window.
        flushSerializedHtml(doc, true);
      },
      applyGlobalOp(op) {
        const doc = iframeRef.current?.contentDocument;
        const win = iframeRef.current?.contentWindow;
        if (!doc || !win) return;
        if (op === "reset-transforms") {
          doc.querySelectorAll("[data-nma-eid]").forEach((node) => {
            applyElementTransform(node, 0, 0, 1);
          });
          commitDocument(doc, win, true, false);
          return;
        }
        doc.querySelectorAll("[data-nma-eid]").forEach((node) => {
          const kind = node.getAttribute("data-nma-kind");
          if (kind === "illustration" || kind === "arrow" || node.tagName.toLowerCase() === "svg") return;
          const el = node as HTMLElement;
          const cs = win.getComputedStyle(el);
          const curSize = parseFloat(cs.fontSize || "12") || 12;
          if (op === "serif") el.style.fontFamily = fontStackFor("serif");
          if (op === "sans") el.style.fontFamily = fontStackFor("sans");
          if (op === "mono") el.style.fontFamily = fontStackFor("mono");
          if (op === "bigger-font") el.style.fontSize = `${Math.min(26, curSize + 1.2).toFixed(1)}px`;
          if (op === "smaller-font") el.style.fontSize = `${Math.max(10.5, curSize - 1).toFixed(1)}px`;
        });
        commitDocument(doc, win, true, false);
      },
      nudge(eid, dx, dy) {
        const doc = iframeRef.current?.contentDocument;
        const win = iframeRef.current?.contentWindow;
        if (!doc || !win) return;
        const el = doc.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`);
        if (!el) return;
        // Flush pending baseline into active item before snapshotting (without recording a duplicate step).
        if (pendingCommitRef.current) flushSerializedHtml(doc, false);
        const curDx = Number(el.getAttribute("data-nma-dx") || "0") || 0;
        const curDy = Number(el.getAttribute("data-nma-dy") || "0") || 0;
        const curSc = Number(el.getAttribute("data-nma-scale") || "1") || 1;
        applyElementTransform(el, curDx + dx, curDy + dy, curSc);
        updateSingleElementMeta(el, win, false);
        flushSerializedHtml(doc, true);
      },
      resetTransform(eid) {
        const doc = iframeRef.current?.contentDocument;
        const win = iframeRef.current?.contentWindow;
        if (!doc || !win) return;
        const el = doc.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`);
        if (!el) return;
        applyElementTransform(el, 0, 0, 1);
        updateSingleElementMeta(el, win, false);
        flushSerializedHtml(doc, true);
      },
      toggleHidden(eid) {
        const doc = iframeRef.current?.contentDocument;
        const win = iframeRef.current?.contentWindow;
        if (!doc || !win) return;
        const el = doc.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`) as HTMLElement | null;
        if (!el) return;
        const wasHidden = el.getAttribute("data-nma-hidden") === "1";
        if (wasHidden) {
          el.removeAttribute("data-nma-hidden");
          el.style.visibility = "";
        } else {
          el.setAttribute("data-nma-hidden", "1");
          el.style.visibility = "hidden";
        }
        updateSingleElementMeta(el, win, true);
        flushSerializedHtml(doc, true);
      },
      deleteElement(eid) {
        const doc = iframeRef.current?.contentDocument;
        const win = iframeRef.current?.contentWindow;
        if (!doc || !win) return;
        const el = doc.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`);
        if (!el) return;
        el.remove();
        onSelectDomRef.current(null);
        commitDocument(doc, win, true, true);
      },
      selectElement(eid) {
        const doc = iframeRef.current?.contentDocument;
        const win = iframeRef.current?.contentWindow;
        if (!doc || !win) return;
        highlightSelection(doc, eid);
        if (!eid) {
          onSelectDomRef.current(null);
          return;
        }
        const el = doc.querySelector(`[data-nma-eid="${CSS.escape(eid)}"]`);
        onSelectDomRef.current(el ? readElementInfo(el, win) : null);
      },
      insertNode(kind, opts) {
        const doc = iframeRef.current?.contentDocument;
        const win = iframeRef.current?.contentWindow;
        if (!doc || !win || !doc.body) return;
        if (win.getComputedStyle(doc.body).position === "static") {
          doc.body.style.position = "relative";
        }
        insertSeqRef.current += 1;
        const idx = insertSeqRef.current;
        const slot = ((idx - 1) % 4) + 1;
        const eid = `e_add_${Date.now().toString(36).slice(-4)}_${idx}`;
        const box = doc.createElement("div");
        box.setAttribute("data-nma-eid", eid);
        box.setAttribute("data-edit", kind === "formula" ? "formula" : kind === "pill" ? "badge" : "card");
        box.setAttribute("data-nma-kind", kind === "formula" ? "formula" : kind === "pill" ? "badge" : "card");
        const off = ((idx - 1) % 5) * 18;
        const left = Math.round(Math.max(24, (artW - 156) / 2 + off));
        const top = Math.round(Math.max(24, (artH - 46) / 2 + off));
        const radius = kind === "pill" ? "20px" : kind === "diamond" ? "4px" : "8px";
        box.style.cssText = [
          "position:absolute",
          `left:${left}px`,
          `top:${top}px`,
          "min-width:128px",
          "padding:7px 12px",
          `border:1.5px solid var(--c${slot}, #1D4E89)`,
          `border-radius:${radius}`,
          kind === "pill"
            ? `background:var(--c${slot}, #1D4E89);color:#FFFFFF`
            : `background:var(--c${slot}-soft, #F0F6FC);color:var(--c${slot}-ink, #0F172A)`,
          kind === "card" ? `border-top:4px solid var(--c${slot}, #1D4E89)` : "",
          "font-size:12px",
          "font-weight:700",
          "box-shadow:0 2px 8px rgba(15,23,42,0.12)",
          "z-index:30",
          "display:inline-flex",
          "align-items:center",
          "justify-content:center",
          "gap:6px",
        ]
          .filter(Boolean)
          .join(";");
        if (kind === "formula") {
          box.innerHTML = renderMathHtml("\\min_x \\sum_t c_t x_t");
        } else {
          const text =
            opts?.label ||
            (kind === "diamond"
              ? "条件判定？"
              : kind === "pill"
                ? "关键结论"
                : kind === "cylinder"
                  ? "数据输入"
                  : "新增节点（双击改字）");
          if (opts?.iconSvg) {
            box.innerHTML = `<span style="display:inline-flex;flex-shrink:0;">${opts.iconSvg}</span><span>${text}</span>`;
          } else {
            box.textContent = text;
          }
        }
        doc.body.appendChild(box);
        highlightSelection(doc, eid);
        onSelectDomRef.current(readElementInfo(box, win));
        commitDocument(doc, win, true, true);
      },
      insertGroup(dashed) {
        const doc = iframeRef.current?.contentDocument;
        const win = iframeRef.current?.contentWindow;
        if (!doc || !win || !doc.body) return;
        if (win.getComputedStyle(doc.body).position === "static") {
          doc.body.style.position = "relative";
        }
        insertSeqRef.current += 1;
        const idx = insertSeqRef.current;
        const eid = `e_grp_${Date.now().toString(36).slice(-4)}_${idx}`;
        const grp = doc.createElement("div");
        grp.setAttribute("data-nma-eid", eid);
        grp.setAttribute("data-edit", "card");
        grp.setAttribute("data-nma-kind", "card");
        grp.style.cssText = [
          "position:absolute",
          `left:${40 + ((idx - 1) % 4) * 16}px`,
          `top:${40 + ((idx - 1) % 4) * 16}px`,
          "width:220px",
          "height:120px",
          `border:1.5px ${dashed ? "dashed" : "solid"} var(--c2, #2A9D8F)`,
          "border-radius:10px",
          "background:rgba(255,255,255,0.45)",
          "padding:6px 10px",
          "font-size:12px",
          "font-weight:700",
          "color:var(--c2-ink, #0F172A)",
          "z-index:20",
        ].join(";");
        grp.textContent = dashed ? "新增迭代子环" : "新增阶段分区";
        doc.body.appendChild(grp);
        highlightSelection(doc, eid);
        onSelectDomRef.current(readElementInfo(grp, win));
        commitDocument(doc, win, true, true);
      },
      flushPending() {
        const doc = iframeRef.current?.contentDocument;
        if (!doc) return null;
        if (pendingCommitRef.current || debounceCommitTimerRef.current) {
          return flushSerializedHtml(doc, false);
        }
        return lastSerializedRef.current || serializeCleanHtml(doc);
      },
    }),
    [artH, artW, commitDocument, flushSerializedHtml, highlightSelection, scheduleSerializedHtml, updateSingleElementMeta],
  );

  // Interactive vector arrow drawing overlay when tool === "connect" in html_live mode
  const handleConnectClick = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    e.stopPropagation();
    const rect = e.currentTarget.getBoundingClientRect();
    const pt = {
      x: Math.round((e.clientX - rect.left) / (zoom || 1)),
      y: Math.round((e.clientY - rect.top) / (zoom || 1)),
    };
    if (!connectStart) {
      setConnectStart(pt);
      setConnectCur(pt);
      return;
    }
    const doc = iframeRef.current?.contentDocument;
    const win = iframeRef.current?.contentWindow;
    if (doc && win && doc.body && Math.hypot(pt.x - connectStart.x, pt.y - connectStart.y) >= 10) {
      if (win.getComputedStyle(doc.body).position === "static") {
        doc.body.style.position = "relative";
      }
      insertSeqRef.current += 1;
      const eid = `e_arr_${Date.now().toString(36).slice(-4)}_${insertSeqRef.current}`;
      const pad = 12;
      const x0 = Math.min(connectStart.x, pt.x) - pad;
      const y0 = Math.min(connectStart.y, pt.y) - pad;
      const w = Math.max(24, Math.abs(pt.x - connectStart.x) + pad * 2);
      const h = Math.max(24, Math.abs(pt.y - connectStart.y) + pad * 2);
      const lx1 = connectStart.x - x0;
      const ly1 = connectStart.y - y0;
      const lx2 = pt.x - x0;
      const ly2 = pt.y - y0;
      const ns = "http://www.w3.org/2000/svg";
      const svg = doc.createElementNS(ns, "svg");
      svg.setAttribute("data-nma-eid", eid);
      svg.setAttribute("data-edit", "arrow");
      svg.setAttribute("data-nma-kind", "arrow");
      svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
      svg.setAttribute("width", String(w));
      svg.setAttribute("height", String(h));
      svg.style.cssText = `position:absolute;left:${x0}px;top:${y0}px;z-index:35;overflow:visible;`;
      const mid = `m_${eid}`;
      svg.innerHTML = `<defs><marker id="${mid}" markerWidth="8" markerHeight="8" refX="6.5" refY="4" orient="auto"><path d="M0,1 L7,4 L0,7 Z" fill="var(--c1, #1D4E89)"/></marker></defs><line x1="${lx1}" y1="${ly1}" x2="${lx2}" y2="${ly2}" stroke="var(--c1, #1D4E89)" stroke-width="2" stroke-linecap="round" marker-end="url(#${mid})"/>`;
      doc.body.appendChild(svg);
      highlightSelection(doc, eid);
      onSelectDomRef.current(readElementInfo(svg, win));
      commitDocument(doc, win, true, true);
    }
    setConnectStart(null);
    setConnectCur(null);
    onToolDone();
  };

  // Draggable overlay annotation helper on top of live HTML figure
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

  const onWheelRef = useRef(onZoomChange);
  onWheelRef.current = onZoomChange;
  useEffect(() => {
    const vp = viewportRef.current;
    if (!vp) return;
    const onNativeWheel = (e: WheelEvent) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.09 : 1 / 1.09;
      onWheelRef.current(Math.max(0.4, Math.min(2.4, Number(((zoomRef.current || 1) * factor).toFixed(2)))));
    };
    vp.addEventListener("wheel", onNativeWheel, { passive: false });
    return () => vp.removeEventListener("wheel", onNativeWheel);
  }, [viewportRef]);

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
          highlightSelection(iframeRef.current?.contentDocument, null);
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
          title={`画板 · ${artW} × ${artH} px · 精绘矢量流程图（方框可直编 · 插画整块保护）`}
        >
          <span className="wb-artboard-meta-size">
            画板 · {artW} × {artH} px
          </span>
          <span className="wb-artboard-meta-sep">·</span>
          <span className="wb-artboard-meta-hint">精绘矢量流程图（方框可直编 · 插画整块保护）</span>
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
            {loadedHtml ? (
              <iframe
                key={`${item.key}:${srcDocVersion}`}
                ref={iframeRef}
                title={item.title}
                srcDoc={srcDocHtml}
                onLoad={handleIframeLoad}
                sandbox="allow-same-origin allow-scripts"
                style={{
                  width: artW,
                  height: artH,
                  border: "none",
                  display: "block",
                  background: "#FFFFFF",
                }}
              />
            ) : item.previewUrl ? (
              <img
                src={item.previewUrl}
                alt={item.title}
                style={{ width: artW, height: artH, objectFit: "contain", display: "block", background: "#FFFFFF" }}
              />
            ) : (
              <div
                style={{
                  width: artW,
                  height: artH,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  color: "var(--muted)",
                  fontSize: 12.5,
                }}
              >
                正在载入精绘矢量画布...
              </div>
            )}

            {/* Interactive 2-click vector arrow drawing surface when <Icon name="line" size={12} /> 连线 tool is active */}
            {tool === "connect" && (
              <div
                onPointerDown={handleConnectClick}
                onPointerMove={(e) => {
                  if (!connectStart) return;
                  const rect = e.currentTarget.getBoundingClientRect();
                  setConnectCur({
                    x: Math.round((e.clientX - rect.left) / (zoom || 1)),
                    y: Math.round((e.clientY - rect.top) / (zoom || 1)),
                  });
                }}
                style={{
                  position: "absolute",
                  inset: 0,
                  cursor: "crosshair",
                  zIndex: 50,
                  background: "rgba(37, 99, 235, 0.02)",
                }}
              >
                {connectStart && connectCur && (
                  <svg width={artW} height={artH} style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
                    <line
                      x1={connectStart.x}
                      y1={connectStart.y}
                      x2={connectCur.x}
                      y2={connectCur.y}
                      stroke="#2563EB"
                      strokeWidth={2}
                      strokeDasharray="5 3"
                    />
                    <circle cx={connectStart.x} cy={connectStart.y} r={4} fill="#2563EB" />
                  </svg>
                )}
              </div>
            )}

            {/* Optional vector overlay annotations floating cleanly above the live HTML artboard */}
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
