/* DiagramScene v1 vector SVG renderer, orthogonal/bezier edge router, and icon SVG builder. */

import type {
  DerivedPaletteTokens,
  DiagramScene,
  SceneEdge,
  SceneNode,
  SciIconDef,
} from "../../types/figures";

function esc(s: unknown): string {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function getPortCoords(node: SceneNode, port = "right"): { x: number; y: number } {
  if (port === "top") return { x: node.x + node.w / 2, y: node.y };
  if (port === "bottom") return { x: node.x + node.w / 2, y: node.y + node.h };
  if (port === "left") return { x: node.x, y: node.y + node.h / 2 };
  return { x: node.x + node.w, y: node.y + node.h / 2 };
}

export interface EdgePathGeometry {
  d: string;
  mid: { x: number; y: number };
  p1: { x: number; y: number };
  p2: { x: number; y: number };
}

export function computeEdgePath(edge: SceneEdge, nodeMap: Map<string, SceneNode>): EdgePathGeometry | null {
  const a = nodeMap.get(edge.from);
  const b = nodeMap.get(edge.to);
  if (!a || !b) return null;
  const acx = a.x + a.w / 2;
  const acy = a.y + a.h / 2;
  const bcx = b.x + b.w / 2;
  const bcy = b.y + b.h / 2;
  const dx = bcx - acx;
  const dy = bcy - acy;
  const fp = edge.fromPort || (Math.abs(dx) >= Math.abs(dy) ? (dx >= 0 ? "right" : "left") : dy >= 0 ? "bottom" : "top");
  const tp = edge.toPort || (Math.abs(dx) >= Math.abs(dy) ? (dx >= 0 ? "left" : "right") : dy >= 0 ? "top" : "bottom");
  const p1 = getPortCoords(a, fp);
  const p2 = getPortCoords(b, tp);
  const kind = edge.kind || "ortho";
  const off = Number(edge.offset || 0);

  if (kind === "straight") {
    return {
      d: `M${p1.x.toFixed(1)},${p1.y.toFixed(1)} L${p2.x.toFixed(1)},${p2.y.toFixed(1)}`,
      mid: { x: (p1.x + p2.x) / 2, y: (p1.y + p2.y) / 2 },
      p1,
      p2,
    };
  }
  if (kind === "curve") {
    const mx = (p1.x + p2.x) / 2;
    const my = (p1.y + p2.y) / 2;
    const horiz = fp === "left" || fp === "right";
    const c1 = horiz ? { x: mx + off, y: p1.y } : { x: p1.x, y: my + off };
    const c2 = horiz ? { x: mx + off, y: p2.y } : { x: p2.x, y: my + off };
    return {
      d: `M${p1.x.toFixed(1)},${p1.y.toFixed(1)} C${c1.x.toFixed(1)},${c1.y.toFixed(1)} ${c2.x.toFixed(1)},${c2.y.toFixed(1)} ${p2.x.toFixed(1)},${p2.y.toFixed(1)}`,
      mid: { x: mx + (horiz ? off * 0.45 : 0), y: my + (horiz ? 0 : off * 0.45) },
      p1,
      p2,
    };
  }
  if ((fp === "left" || fp === "right") && (tp === "left" || tp === "right")) {
    const mx = (p1.x + p2.x) / 2 + off;
    return {
      d: `M${p1.x.toFixed(1)},${p1.y.toFixed(1)} L${mx.toFixed(1)},${p1.y.toFixed(1)} L${mx.toFixed(1)},${p2.y.toFixed(1)} L${p2.x.toFixed(1)},${p2.y.toFixed(1)}`,
      mid: { x: mx, y: (p1.y + p2.y) / 2 },
      p1,
      p2,
    };
  }
  if ((fp === "top" || fp === "bottom") && (tp === "top" || tp === "bottom")) {
    const my = (p1.y + p2.y) / 2 + off;
    return {
      d: `M${p1.x.toFixed(1)},${p1.y.toFixed(1)} L${p1.x.toFixed(1)},${my.toFixed(1)} L${p2.x.toFixed(1)},${my.toFixed(1)} L${p2.x.toFixed(1)},${p2.y.toFixed(1)}`,
      mid: { x: (p1.x + p2.x) / 2, y: my },
      p1,
      p2,
    };
  }
  if (fp === "left" || fp === "right") {
    return {
      d: `M${p1.x.toFixed(1)},${p1.y.toFixed(1)} L${p2.x.toFixed(1)},${p1.y.toFixed(1)} L${p2.x.toFixed(1)},${p2.y.toFixed(1)}`,
      mid: { x: p2.x, y: p1.y },
      p1,
      p2,
    };
  }
  return {
    d: `M${p1.x.toFixed(1)},${p1.y.toFixed(1)} L${p1.x.toFixed(1)},${p2.y.toFixed(1)} L${p2.x.toFixed(1)},${p2.y.toFixed(1)}`,
    mid: { x: p1.x, y: p2.y },
    p1,
    p2,
  };
}

function slotIndex(role?: string): number {
  const m = /^slot-([1-6])$/.exec(String(role || "slot-1"));
  return m ? Math.max(0, Math.min(5, Number(m[1]) - 1)) : 0;
}

function roleColors(role: string | undefined, tokens: DerivedPaletteTokens, useCssVars: boolean) {
  const idx = slotIndex(role);
  if (useCssVars) {
    const k = idx + 1;
    return {
      solid: `var(--c${k}-solid, ${tokens.slots[idx]?.solid || "#1D4E89"})`,
      tint: `var(--c${k}-tint, ${tokens.slots[idx]?.tint || "#DBEAFE"})`,
      soft: `var(--c${k}-soft, ${tokens.slots[idx]?.soft || "#EFF6FF"})`,
      ink: `var(--c${k}-ink, ${tokens.slots[idx]?.ink || "#1E3A8A"})`,
    };
  }
  return tokens.slots[idx] || tokens.slots[0];
}

function fontStack(ff?: string): string {
  if (ff === "serif") return "'Roboto Serif', 'Songti SC', Georgia, serif";
  if (ff === "mono") return "'JetBrains Mono', Consolas, monospace";
  return "'Lexend', 'Microsoft YaHei', 'PingFang SC', sans-serif";
}

export function renderIconSvg(icon: SciIconDef | undefined, size = 16, stroke = "currentColor"): string {
  if (!icon) return "";
  return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="${stroke}" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icon.d}</svg>`;
}

export function renderSceneToSvg(
  scene: DiagramScene,
  tokens: DerivedPaletteTokens,
  options?: {
    useCssVars?: boolean;
    iconMap?: Map<string, SciIconDef>;
    markerPrefix?: string;
  },
): string {
  const useCssVars = options?.useCssVars !== false;
  const iconMap = options?.iconMap;
  const mp = options?.markerPrefix || "fc";
  const w = scene.canvas?.w || 760;
  const h = scene.canvas?.h || 400;
  const wire = useCssVars ? `var(--wire-stroke, ${tokens.neutral.wireStroke})` : tokens.neutral.wireStroke;
  const inkPrimary = useCssVars ? `var(--ink-primary, ${tokens.neutral.inkPrimary})` : tokens.neutral.inkPrimary;
  const inkMuted = useCssVars ? `var(--ink-muted, ${tokens.neutral.inkMuted})` : tokens.neutral.inkMuted;
  const bg = useCssVars ? `var(--canvas-bg, ${scene.canvas?.bg || "#FFFFFF"})` : scene.canvas?.bg || "#FFFFFF";
  const edgeColors: string[] = [wire];
  for (const e of scene.edges || []) {
    if (e.hidden) continue;
    const stroke = e.color || wire;
    if (!edgeColors.includes(stroke)) edgeColors.push(stroke);
  }
  const markerIdsForColor = (col: string): { end: string; start: string } => {
    const idx = edgeColors.indexOf(col);
    if (idx <= 0) return { end: `${mp}_end`, start: `${mp}_start` };
    return { end: `${mp}_end_${idx}`, start: `${mp}_start_${idx}` };
  };

  const markerDefs = edgeColors
    .map((col, idx) => {
      const endId = idx === 0 ? `${mp}_end` : `${mp}_end_${idx}`;
      const startId = idx === 0 ? `${mp}_start` : `${mp}_start_${idx}`;
      const safeCol = esc(col);
      return (
        `<marker id="${endId}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M1,1.5 L8.8,5 L1,8.5 z" fill="${safeCol}"/></marker>` +
        `<marker id="${startId}" viewBox="0 0 10 10" refX="1.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M9,1.5 L1.2,5 L9,8.5 z" fill="${safeCol}"/></marker>`
      );
    })
    .join("");

  const out: string[] = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="100%" height="100%" preserveAspectRatio="xMidYMid meet">`,
    "<defs>",
    markerDefs,
    "</defs>",
    `<rect x="0" y="0" width="${w}" height="${h}" rx="6" fill="${bg}"/>`,
  ];

  for (const g of scene.groups || []) {
    if (g.hidden) continue;
    const rc = roleColors(g.role, tokens, useCssVars);
    const fill = g.fill || rc.soft;
    const stroke = g.stroke || rc.solid;
    const dash = g.dashed !== false ? ' stroke-dasharray="6 4"' : "";
    out.push(
      `<g><rect x="${g.x.toFixed(1)}" y="${g.y.toFixed(1)}" width="${g.w.toFixed(1)}" height="${g.h.toFixed(1)}" rx="10" fill="${fill}" stroke="${stroke}" stroke-opacity="0.55" stroke-width="1.35"${dash}/>`,
    );
    if (g.label) {
      out.push(
        `<text x="${(g.x + 12).toFixed(1)}" y="${(g.y + 18).toFixed(1)}" font-size="11.5" font-weight="700" fill="${rc.ink}" font-family="${fontStack("sans")}">${esc(g.label)}</text>`,
      );
    }
    out.push("</g>");
  }

  const nodeMap = new Map<string, SceneNode>();
  for (const n of scene.nodes || []) {
    if (!n.hidden) nodeMap.set(n.id, n);
  }

  for (const e of scene.edges || []) {
    if (e.hidden) continue;
    const geom = computeEdgePath(e, nodeMap);
    if (!geom) continue;
    const stroke = e.color || wire;
    const mids = markerIdsForColor(stroke);
    const dash = e.dashed ? ' stroke-dasharray="5 4"' : "";
    const me = e.arrow === "end" || e.arrow === "both" || !e.arrow ? ` marker-end="url(#${mids.end})"` : "";
    const ms = e.arrow === "both" ? ` marker-start="url(#${mids.start})"` : "";
    out.push(
      `<path d="${geom.d}" fill="none" stroke="${stroke}" stroke-width="${(e.sw || 1.6).toFixed(2)}" stroke-linecap="round" stroke-linejoin="round"${dash}${ms}${me}/>`,
    );
    if (e.label) {
      const pw = Math.max(30, Math.min(130, e.label.length * 8.5 + 14));
      out.push(
        `<rect x="${(geom.mid.x - pw / 2).toFixed(1)}" y="${(geom.mid.y - 10).toFixed(1)}" width="${pw.toFixed(1)}" height="18" rx="9" fill="${bg}" stroke="${stroke}" stroke-opacity="0.35" stroke-width="0.9"/>`,
        `<text x="${geom.mid.x.toFixed(1)}" y="${(geom.mid.y + 3).toFixed(1)}" text-anchor="middle" font-size="10" font-weight="600" fill="${inkMuted}" font-family="${fontStack("sans")}">${esc(e.label)}</text>`,
      );
    }
  }

  for (const n of scene.nodes || []) {
    if (n.hidden) continue;
    const st = n.style || {};
    const rc = roleColors(n.role, tokens, useCssVars);
    const cx = n.x + n.w / 2;
    const cy = n.y + n.h / 2;
    const emph = Boolean(st.emphasized);
    const fill =
      st.fill || (emph || n.kind === "pill" ? rc.solid : n.kind === "card" ? "#FFFFFF" : n.kind === "math" ? rc.soft : rc.tint);
    const stroke = st.stroke || rc.solid;
    const txtCol =
      st.textColor || (emph || n.kind === "pill" ? "#FFFFFF" : n.kind === "title" ? inkPrimary : rc.ink);
    const sw = st.sw != null ? st.sw : 1.5;
    const dash = st.dash ? ' stroke-dasharray="5 3"' : "";
    const alpha = st.alpha != null && st.alpha < 100 ? ` opacity="${(st.alpha / 100).toFixed(2)}"` : "";
    const rot = n.rotate ? ` transform="rotate(${n.rotate.toFixed(1)} ${cx.toFixed(1)} ${cy.toFixed(1)})"` : "";
    const ff = fontStack(st.fontFamily);
    const fsize = st.fontSize || 12;
    const fw = st.bold !== false ? "700" : "400";
    const fs = st.italic ? "italic" : "normal";
    const td = st.underline ? "underline" : "none";

    out.push(`<g${alpha}${rot}>`);
    if (n.kind === "rule") {
      out.push(`<line x1="${n.x.toFixed(1)}" y1="${cy.toFixed(1)}" x2="${(n.x + n.w).toFixed(1)}" y2="${cy.toFixed(1)}" stroke="${stroke}" stroke-width="${Math.max(1.2, sw).toFixed(2)}"${dash}/>`);
    } else if (n.kind === "title") {
      out.push(`<text x="${cx.toFixed(1)}" y="${(cy + fsize * 0.35).toFixed(1)}" text-anchor="middle" font-size="${fsize.toFixed(1)}" font-weight="${fw}" font-style="${fs}" text-decoration="${td}" fill="${txtCol}" font-family="${ff}">${esc(n.label)}</text>`);
    } else if (n.kind === "diamond") {
      const pts = `${cx.toFixed(1)},${n.y.toFixed(1)} ${(n.x + n.w).toFixed(1)},${cy.toFixed(1)} ${cx.toFixed(1)},${(n.y + n.h).toFixed(1)} ${n.x.toFixed(1)},${cy.toFixed(1)}`;
      out.push(`<polygon points="${pts}" fill="${fill}" stroke="${stroke}" stroke-width="${sw.toFixed(2)}"${dash}/>`);
      out.push(`<text x="${cx.toFixed(1)}" y="${(cy + 4).toFixed(1)}" text-anchor="middle" font-size="${fsize.toFixed(1)}" font-weight="${fw}" fill="${txtCol}" font-family="${ff}">${esc(n.label)}</text>`);
    } else {
      const rx = n.kind === "pill" ? n.h / 2 : Math.min(st.r != null ? st.r : 9, n.h / 2);
      out.push(`<rect x="${n.x.toFixed(1)}" y="${n.y.toFixed(1)}" width="${n.w.toFixed(1)}" height="${n.h.toFixed(1)}" rx="${rx.toFixed(1)}" fill="${fill}" stroke="${stroke}" stroke-width="${sw.toFixed(2)}"${dash}/>`);
      if (n.kind === "card") {
        out.push(`<rect x="${n.x.toFixed(1)}" y="${n.y.toFixed(1)}" width="${n.w.toFixed(1)}" height="5.5" rx="${Math.min(rx, 4).toFixed(1)}" fill="${stroke}"/>`);
      }
      const ic = n.icon && iconMap ? iconMap.get(n.icon) : undefined;
      if (ic) {
        const ix = n.x + (n.kind === "card" ? 12 : 10);
        const iy = n.y + (n.h - 16) / 2;
        out.push(`<g transform="translate(${ix.toFixed(1)},${iy.toFixed(1)}) scale(0.67)" fill="none" stroke="${txtCol}" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">${ic.d}</g>`);
      }
      const align = st.align || "center";
      const tx = align === "left" ? n.x + (ic ? 34 : 12) : align === "right" ? n.x + n.w - 12 : cx + (ic ? 8 : 0);
      const anchor = align === "left" ? "start" : align === "right" ? "end" : "middle";
      const sub = n.formula || n.secondary || "";
      const mainY = cy - (sub ? 6 : -4);
      out.push(`<text x="${tx.toFixed(1)}" y="${mainY.toFixed(1)}" text-anchor="${anchor}" font-size="${fsize.toFixed(1)}" font-weight="${fw}" font-style="${fs}" text-decoration="${td}" fill="${txtCol}" font-family="${ff}">${esc(n.label)}</text>`);
      if (sub) {
        const subCol = n.kind === "pill" ? "#E2E8F0" : inkMuted;
        out.push(`<text x="${tx.toFixed(1)}" y="${(cy + 12.5).toFixed(1)}" text-anchor="${anchor}" font-size="${Math.max(9.5, fsize - 2).toFixed(1)}" font-style="${n.formula ? "italic" : "normal"}" fill="${subCol}" font-family="${fontStack(n.formula ? "serif" : "sans")}">${esc(sub)}</text>`);
      }
    }
    out.push("</g>");
  }

  out.push("</svg>");
  return out.join("");
}
