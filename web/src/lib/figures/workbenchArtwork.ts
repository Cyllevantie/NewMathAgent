import type { DataChartOverlayAnnotation, DerivedPaletteTokens } from "../../types/figures";
import { buildPaletteCssText } from "./paletteEngine";

const SVG_NS = "http://www.w3.org/2000/svg";

export function parseFigureSvg(markup: string): SVGSVGElement {
  const doc = new DOMParser().parseFromString(markup, "image/svg+xml");
  const root = doc.documentElement;
  if (root.localName !== "svg" || root.namespaceURI !== SVG_NS || doc.querySelector("parsererror")) {
    throw new Error("图件的 SVG 内容无法读取");
  }
  return root as unknown as SVGSVGElement;
}

function svgElement(parent: SVGElement, tag: string, attrs: Record<string, number | string>, text?: string) {
  const el = parent.ownerDocument.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, String(value));
  if (text !== undefined) el.textContent = text;
  parent.append(el);
  return el;
}

/** Position the original chart in the same inset used by the workbench. */
export function placeChartOnArtboard(markup: string, width: number, height: number, padding: number): string {
  const chart = parseFigureSvg(markup);
  const board = parseFigureSvg(`<svg xmlns="${SVG_NS}" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"/>`);
  if (!chart.hasAttribute("viewBox")) {
    const w = parseFloat(chart.getAttribute("width") || "") || width;
    const h = parseFloat(chart.getAttribute("height") || "") || height;
    chart.setAttribute("viewBox", `0 0 ${w} ${h}`);
  }
  chart.setAttribute("x", String(22 + padding));
  chart.setAttribute("y", String(18 + padding));
  chart.setAttribute("width", String(width - 44 - 2 * padding));
  chart.setAttribute("height", String(height - 36 - 2 * padding));
  chart.setAttribute("preserveAspectRatio", "xMidYMid meet");
  chart.removeAttribute("style");
  board.append(board.ownerDocument.importNode(chart, true));
  return new XMLSerializer().serializeToString(board);
}

/** Wrap an archived bitmap at its original aspect ratio when the source has no editable SVG. */
export function placeRasterOnArtboard(dataUrl: string, width: number, height: number): string {
  const board = parseFigureSvg(`<svg xmlns="${SVG_NS}" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"/>`);
  svgElement(board, "image", { href: dataUrl, x: 22, y: 18, width: width - 44, height: height - 36, preserveAspectRatio: "xMidYMid meet" });
  return new XMLSerializer().serializeToString(board);
}

export function composeDataArtwork(
  markup: string,
  tokens: DerivedPaletteTokens,
  annotations: DataChartOverlayAnnotation[],
  width: number,
  height: number,
  renderFormula?: (formula: string) => string,
): string {
  const root = parseFigureSvg(markup);
  root.querySelector("#nma-workbench-palette")?.remove();
  root.querySelector("#nma-workbench-annotations")?.remove();
  const style = svgElement(root, "style", { id: "nma-workbench-palette" }, buildPaletteCssText(tokens));
  root.prepend(style);
  const layer = svgElement(root, "svg", {
    id: "nma-workbench-annotations", x: "0%", y: "0%", width: "100%", height: "100%",
    viewBox: `0 0 ${width} ${height}`,
  });
  for (const ann of annotations) {
    const w = ann.w || 180;
    const h = ann.h || 46;
    const color = ann.color || tokens.slots[0].solid;
    const size = ann.fontSize || 12.5;
    const g = svgElement(layer, "g", { transform: `translate(${ann.x} ${ann.y})`, "data-annotation-id": ann.id });
    const font = { "font-family": "Arial, Microsoft YaHei, sans-serif", "font-size": size, "font-weight": "700", fill: color };
    if (ann.kind === "bracket" || ann.kind === "star") {
      svgElement(g, "path", { d: `M0 ${h} V${size + 4} H${w} V${h}`, fill: "none", stroke: color, "stroke-width": 2 });
      svgElement(g, "text", { ...font, x: w / 2, y: size, "text-anchor": "middle" }, ann.text || "p < 0.01 **");
      continue;
    }
    const highlight = ann.kind === "highlight";
    svgElement(g, "rect", {
      width: w, height: h, rx: 8, fill: ann.bg || (highlight ? "rgba(37,99,235,0.08)" : "#ffffff"),
      stroke: color, "stroke-width": highlight ? 2 : 1.6, "stroke-dasharray": highlight ? "5 3" : "none",
    });
    svgElement(g, "text", {
      ...font, x: highlight ? w - 9 : w / 2, y: highlight ? size + 5 : h / 2 + (ann.formula ? -1 : size / 3),
      "text-anchor": highlight ? "end" : "middle",
    }, ann.text || (highlight ? "重点关注区" : "标注文本"));
    if (!ann.formula) continue;
    const rendered = renderFormula?.(ann.formula);
    if (!rendered) {
      svgElement(g, "text", { ...font, x: w / 2, y: h - 5, "text-anchor": "middle" }, ann.formula);
      continue;
    }
    const math = parseFigureSvg(rendered);
    const widthEx = parseFloat(math.getAttribute("width") || "");
    const heightEx = parseFloat(math.getAttribute("height") || "");
    const scale = Math.min(size / 2, (w - 8) / widthEx, (h / 2 - 3) / heightEx);
    const formulaWidth = Math.max(1, widthEx * scale);
    const formulaHeight = Math.max(1, heightEx * scale);
    math.removeAttribute("style");
    math.setAttribute("width", String(formulaWidth));
    math.setAttribute("height", String(formulaHeight));
    math.setAttribute("x", String((w - formulaWidth) / 2));
    math.setAttribute("y", String(h / 2 + 1));
    math.setAttribute("color", color);
    math.setAttribute("aria-label", ann.formula);
    g.append(root.ownerDocument.importNode(math, true));
  }
  return new XMLSerializer().serializeToString(root);
}

export function svgImageUrl(svg: string): string {
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}
