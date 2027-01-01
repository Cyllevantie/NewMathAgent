/* Parametric 60fps live-recoloring vector SVG renderers for all 157 scientific data, 3D field, and mechanism charts. */

import type {
  DataChartStyleOpts,
  DerivedPaletteTokens,
  SciChartCatalogItem,
} from "../../types/figures";
import { mixHex, sampleColormap } from "./paletteEngine";

function esc(s: unknown): string {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function seededRand(seed: number): () => number {
  let s = (seed * 9301 + 49297) % 233280;
  return () => {
    s = (s * 9301 + 49297) % 233280;
    return s / 233280;
  };
}

function fontStack(ff?: string): string {
  if (ff === "serif") return "'Roboto Serif', Georgia, 'Songti SC', serif";
  if (ff === "mono") return "'JetBrains Mono', Consolas, monospace";
  return "'Lexend', 'Microsoft YaHei', sans-serif";
}

function axisFrame(
  opts: DataChartStyleOpts,
  tokens: DerivedPaletteTokens,
  xLabel = "参数 / 时间步",
  yLabel = "响应指标",
): string {
  const grid = opts.gridMode || "y";
  const ff = fontStack(opts.fontFamily);
  const fs = Math.max(8, Math.min(13, opts.fontSize || 9.5));
  const parts: string[] = [];
  if (grid !== "none") {
    for (let i = 1; i <= 4; i++) {
      const y = 178 - i * 34;
      parts.push(`<line x1="46" y1="${y}" x2="296" y2="${y}" stroke="${tokens.neutral.gridLine}" stroke-dasharray="3 3" stroke-width="0.9"/>`);
    }
    if (grid === "both") {
      for (let i = 1; i <= 5; i++) {
        const x = 46 + i * 48;
        parts.push(`<line x1="${x}" y1="24" x2="${x}" y2="178" stroke="${tokens.neutral.gridLine}" stroke-dasharray="3 3" stroke-width="0.9"/>`);
      }
    }
  }
  parts.push(
    `<line x1="46" y1="24" x2="46" y2="178" stroke="#334155" stroke-width="1.2"/>`,
    `<line x1="46" y1="178" x2="298" y2="178" stroke="#334155" stroke-width="1.2"/>`,
    `<text x="172" y="200" text-anchor="middle" font-size="${fs}" fill="#475569" font-family="${ff}">${esc(opts.xlabel || xLabel)}</text>`,
    `<text x="16" y="102" text-anchor="middle" font-size="${fs}" fill="#475569" font-family="${ff}" transform="rotate(-90 16 102)">${esc(opts.ylabel || yLabel)}</text>`,
  );
  return parts.join("");
}

export function renderChartSvg(
  chart: Pick<SciChartCatalogItem, "id" | "name" | "preview_kind" | "scope" | "seed">,
  tokens: DerivedPaletteTokens,
  opts: DataChartStyleOpts = {},
): string {
  const c = tokens.colors;
  const stops = tokens.cmap.stops;
  const lw = Number(opts.lineWidth || 2.1);
  const rnd = seededRand(((chart.seed ?? 7) || 7) + 11);
  const kind = chart.preview_kind || "line_ci";
  const ff = fontStack(opts.fontFamily);
  let body = "";

  if (kind === "surface3d") {
    const nx = 11;
    const ny = 10;
    const polys: string[] = [];
    const proj = (ix: number, iy: number, z: number) => {
      const u = ix / nx - 0.5;
      const v = iy / ny - 0.5;
      const sx = 166 + (u - v) * 124;
      const sy = 128 + (u + v) * 48 - z * 54;
      return [sx, sy];
    };
    const freq = 2.6 + ((chart.seed ?? 7) % 3) * 0.45;
    const val = (ix: number, iy: number) => {
      const u = ix / nx - 0.5;
      const v = iy / ny - 0.5;
      return 0.5 + 0.45 * Math.cos(Math.hypot(u, v) * freq * 2.2) * Math.exp(-(u * u + v * v) * 1.4);
    };
    for (let iy = 0; iy < ny; iy++) {
      for (let ix = 0; ix < nx; ix++) {
        const z00 = val(ix, iy);
        const z10 = val(ix + 1, iy);
        const z11 = val(ix + 1, iy + 1);
        const z01 = val(ix, iy + 1);
        const p00 = proj(ix, iy, z00);
        const p10 = proj(ix + 1, iy, z10);
        const p11 = proj(ix + 1, iy + 1, z11);
        const p01 = proj(ix, iy + 1, z01);
        const zAvg = Math.max(0, Math.min(1, (z00 + z10 + z11 + z01) / 4));
        const fill = sampleColormap(stops, zAvg);
        polys.push(
          `<polygon points="${p00[0].toFixed(1)},${p00[1].toFixed(1)} ${p10[0].toFixed(1)},${p10[1].toFixed(1)} ${p11[0].toFixed(1)},${p11[1].toFixed(1)} ${p01[0].toFixed(1)},${p01[1].toFixed(1)}" fill="${fill}" stroke="#334155" stroke-opacity="0.32" stroke-width="0.45"/>`,
        );
      }
    }
    const barStops = stops.map((s, idx) => `<stop offset="${Math.round((idx / Math.max(1, stops.length - 1)) * 100)}%" stop-color="${s}"/>`).join("");
    body = `<defs><linearGradient id="cb_${esc(chart.id)}" x1="0" y1="1" x2="0" y2="0">${barStops}</linearGradient></defs>${polys.join("")}<rect x="292" y="34" width="11" height="132" rx="3" fill="url(#cb_${esc(chart.id)})" stroke="#64748B" stroke-width="0.6"/>`;
  } else if (kind === "heatmap") {
    const rows = 6;
    const cols = 7;
    const cw = 32;
    const ch = 24;
    const cells: string[] = [];
    for (let r = 0; r < rows; r++) {
      for (let k = 0; k < cols; k++) {
        const v = Math.max(0, Math.min(1, 0.5 + 0.45 * Math.sin(r * 0.7 + k * 0.55 + (chart.seed ?? 7)) * 0.75 + (rnd() - 0.5) * 0.35));
        const col = sampleColormap(stops, v);
        const x = 44 + k * cw;
        const y = 24 + r * ch;
        cells.push(`<rect x="${x}" y="${y}" width="${cw - 1.5}" height="${ch - 1.5}" rx="2" fill="${col}"/>`);
        cells.push(`<text x="${x + cw / 2 - 1}" y="${y + ch / 2 + 3}" text-anchor="middle" font-size="8" font-weight="600" fill="${v > 0.55 ? "#0F172A" : "#FFFFFF"}" font-family="${ff}">${(v * 0.99).toFixed(2)}</text>`);
      }
    }
    const barStops = stops.map((s, idx) => `<stop offset="${Math.round((idx / Math.max(1, stops.length - 1)) * 100)}%" stop-color="${s}"/>`).join("");
    body = `<defs><linearGradient id="hm_${esc(chart.id)}" x1="0" y1="1" x2="0" y2="0">${barStops}</linearGradient></defs>${cells.join("")}<rect x="282" y="24" width="11" height="143" rx="3" fill="url(#hm_${esc(chart.id)})" stroke="#64748B" stroke-width="0.6"/>`;
  } else if (kind === "contour") {
    const rings: string[] = [];
    const cx1 = 132 + ((chart.seed ?? 7) % 20);
    const cy1 = 94 + (((chart.seed ?? 7) * 3) % 18);
    const cx2 = 224 - ((chart.seed ?? 7) % 16);
    const cy2 = 122 - (((chart.seed ?? 7) * 5) % 18);
    for (let lv = 8; lv >= 1; lv--) {
      const t = lv / 8;
      const col = sampleColormap(stops, 1 - t);
      rings.push(`<ellipse cx="${cx1}" cy="${cy1}" rx="${lv * 14}" ry="${lv * 9.5}" fill="${col}" fill-opacity="0.42" stroke="${col}" stroke-width="1"/>`);
      rings.push(`<ellipse cx="${cx2}" cy="${cy2}" rx="${lv * 10}" ry="${lv * 7}" fill="${col}" fill-opacity="0.28" stroke="${col}" stroke-width="0.8"/>`);
    }
    body = axisFrame(opts, tokens, "x / 空间维 1", "y / 空间维 2") + `<clipPath id="cp_${esc(chart.id)}"><rect x="46" y="24" width="250" height="154"/></clipPath><g clip-path="url(#cp_${esc(chart.id)})">${rings.join("")}</g>`;
  } else if (kind === "vector_field") {
    const arrows: string[] = [];
    for (let gy = 0; gy < 6; gy++) {
      for (let gx = 0; gx < 9; gx++) {
        const x = 60 + gx * 27;
        const y = 38 + gy * 25;
        const ang = Math.atan2(y - 104, x - 168) + 1.15;
        const mag = 0.25 + 0.72 * Math.abs(Math.sin(gx * 0.45 + gy * 0.35 + (chart.seed ?? 7)));
        const len = 10 + mag * 10;
        const x2 = x + Math.cos(ang) * len;
        const y2 = y + Math.sin(ang) * len;
        const col = sampleColormap(stops, mag);
        arrows.push(`<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${col}" stroke-width="1.6" stroke-linecap="round"/>`);
        arrows.push(`<circle cx="${x2.toFixed(1)}" cy="${y2.toFixed(1)}" r="1.9" fill="${col}"/>`);
      }
    }
    body = axisFrame(opts, tokens, "X 空间坐标", "Y 空间坐标") + arrows.join("");
  } else if (kind === "raincloud" || kind === "violin") {
    const groups = [0, 1, 2, 3];
    const parts: string[] = [];
    groups.forEach((g) => {
      const cx = 82 + g * 58;
      const col = c[g % c.length];
      const top = 42 + (g % 2) * 16 + rnd() * 14;
      const mid = top + 46;
      const bot = mid + 44;
      const w = kind === "violin" ? 20 : 18;
      const d =
        kind === "violin"
          ? `M${cx},${top} C${cx + w},${top + 16} ${cx + w},${bot - 16} ${cx},${bot} C${cx - w},${bot - 16} ${cx - w},${top + 16} ${cx},${top} Z`
          : `M${cx},${top} C${cx + w * 1.3},${top + 14} ${cx + w * 1.2},${bot - 14} ${cx},${bot} Z`;
      parts.push(`<path d="${d}" fill="${mixHex(col, "#FFFFFF", 0.55)}" stroke="${col}" stroke-width="1.4"/>`);
      parts.push(`<line x1="${cx}" y1="${top + 14}" x2="${cx}" y2="${bot - 14}" stroke="#1E293B" stroke-width="1.3"/>`);
      parts.push(`<rect x="${cx - 4}" y="${mid - 10}" width="8" height="20" rx="2" fill="${col}" stroke="#1E293B" stroke-width="0.9"/>`);
      if (kind === "raincloud") {
        for (let p = 0; p < 7; p++) {
          const px = cx - 10 - rnd() * 11;
          const py = top + 10 + rnd() * (bot - top - 20);
          parts.push(`<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="2.1" fill="${col}" fill-opacity="0.72"/>`);
        }
      }
    });
    body = axisFrame(opts, tokens, "分组方案", "分布观测值") + parts.join("");
  } else if (kind === "boxplot") {
    const parts: string[] = [];
    for (let g = 0; g < 5; g++) {
      const cx = 74 + g * 48;
      const col = c[g % c.length];
      const q3 = 54 + rnd() * 34;
      const q1 = q3 + 36 + rnd() * 24;
      const med = (q1 + q3) / 2 + (rnd() - 0.5) * 10;
      parts.push(`<line x1="${cx}" y1="${q3 - 18}" x2="${cx}" y2="${q1 + 18}" stroke="${col}" stroke-width="1.3"/>`);
      parts.push(`<rect x="${cx - 12}" y="${q3}" width="24" height="${q1 - q3}" rx="3" fill="${mixHex(col, "#FFFFFF", 0.65)}" stroke="${col}" stroke-width="1.5"/>`);
      parts.push(`<line x1="${cx - 12}" y1="${med}" x2="${cx + 12}" y2="${med}" stroke="#0F172A" stroke-width="2"/>`);
    }
    body = axisFrame(opts, tokens, "模型 / 情景", "指标箱线分布") + parts.join("");
  } else if (kind === "ridgeline" || kind === "histogram") {
    const parts: string[] = [];
    if (kind === "ridgeline") {
      for (let r = 0; r < 4; r++) {
        const base = 76 + r * 30;
        const col = c[r % c.length];
        const peakX = 110 + r * 34 + (rnd() - 0.5) * 18;
        const pts: string[] = [`M50,${base}`];
        for (let x = 50; x <= 290; x += 8) {
          const z = (x - peakX) / 28;
          const y = base - 34 * Math.exp(-z * z);
          pts.push(`L${x},${y.toFixed(1)}`);
        }
        pts.push(`L290,${base} Z`);
        parts.push(`<path d="${pts.join(" ")}" fill="${mixHex(col, "#FFFFFF", 0.38)}" stroke="${col}" stroke-width="1.6"/>`);
      }
    } else {
      for (let i = 0; i < 14; i++) {
        const z = (i - 6.5) / 3.1;
        const h = 115 * Math.exp(-z * z * 0.7) + rnd() * 14;
        const x = 54 + i * 17;
        parts.push(`<rect x="${x}" y="${(178 - h).toFixed(1)}" width="14" height="${h.toFixed(1)}" rx="2" fill="${mixHex(c[0], "#FFFFFF", 0.3)}" stroke="${c[0]}" stroke-width="1"/>`);
      }
      const kde = Array.from({ length: 24 }, (_, k) => {
        const x = 56 + k * 10;
        const z = (x - 165) / 52;
        return `${k === 0 ? "M" : "L"}${x},${(176 - 122 * Math.exp(-z * z)).toFixed(1)}`;
      }).join(" ");
      parts.push(`<path d="${kde}" fill="none" stroke="${c[1 % c.length]}" stroke-width="2.1"/>`);
    }
    body = axisFrame(opts, tokens, "数值区间", "概率密度") + parts.join("");
  } else if (kind === "dumbbell" || kind === "tornado") {
    const parts: string[] = [];
    if (kind === "tornado") {
      const mid = 172;
      parts.push(`<line x1="${mid}" y1="28" x2="${mid}" y2="176" stroke="#334155" stroke-width="1.1"/>`);
      for (let i = 0; i < 5; i++) {
        const y = 38 + i * 27;
        const lwBar = 92 - i * 14 + rnd() * 12;
        const rwBar = 84 - i * 13 + rnd() * 12;
        parts.push(`<rect x="${(mid - lwBar).toFixed(1)}" y="${y}" width="${lwBar.toFixed(1)}" height="16" rx="3" fill="${c[1 % c.length]}"/>`);
        parts.push(`<rect x="${mid}" y="${y}" width="${rwBar.toFixed(1)}" height="16" rx="3" fill="${c[0]}"/>`);
      }
    } else {
      for (let i = 0; i < 5; i++) {
        const y = 46 + i * 28;
        const x1 = 78 + rnd() * 56;
        const x2 = x1 + 54 + rnd() * 78;
        parts.push(`<line x1="${x1.toFixed(1)}" y1="${y}" x2="${x2.toFixed(1)}" y2="${y}" stroke="#64748B" stroke-width="2"/>`);
        parts.push(`<circle cx="${x1.toFixed(1)}" cy="${y}" r="5.5" fill="${c[1 % c.length]}" stroke="#FFFFFF" stroke-width="1.2"/>`);
        parts.push(`<circle cx="${x2.toFixed(1)}" cy="${y}" r="5.5" fill="${c[0]}" stroke="#FFFFFF" stroke-width="1.2"/>`);
      }
    }
    body = axisFrame(opts, tokens, "效应幅度 / 变化量", "关键参数") + parts.join("");
  } else if (kind === "grouped_bar" || kind === "waterfall") {
    const parts: string[] = [];
    if (kind === "waterfall") {
      let cur = 152;
      const deltas = [-52, -32, 22, -26, 18, -14];
      deltas.forEach((d, i) => {
        const x = 60 + i * 38;
        const next = cur + d;
        const top = Math.min(cur, next);
        const h = Math.max(8, Math.abs(d));
        const col = i === 0 ? c[0] : d < 0 ? c[2 % c.length] : c[1 % c.length];
        parts.push(`<rect x="${x}" y="${top}" width="26" height="${h}" rx="3" fill="${col}" fill-opacity="0.88"/>`);
        cur = next;
      });
    } else {
      for (let g = 0; g < 4; g++) {
        for (let s = 0; s < 3; s++) {
          const h = 42 + rnd() * 102;
          const x = 60 + g * 58 + s * 15;
          parts.push(`<rect x="${x}" y="${(178 - h).toFixed(1)}" width="12.5" height="${h.toFixed(1)}" rx="2.5" fill="${c[s % c.length]}" fill-opacity="0.9"/>`);
        }
      }
    }
    body = axisFrame(opts, tokens, "对比方案", "综合得分") + parts.join("");
  } else if (kind === "stacked_area") {
    const xs = [50, 90, 130, 170, 210, 250, 292];
    const base = xs.map(() => 178);
    const layers = [0, 1, 2].map((li) => {
      const next = base.map((b, i) => b - (24 + 18 * Math.sin(i * 0.7 + li + (chart.seed ?? 7)) + 18));
      const d =
        xs.map((x, i) => `${i === 0 ? "M" : "L"}${x},${next[i].toFixed(1)}`).join(" ") +
        " " +
        xs
          .slice()
          .reverse()
          .map((x, i) => `L${x},${base[xs.length - 1 - i].toFixed(1)}`)
          .join(" ") +
        " Z";
      next.forEach((v, i) => {
        base[i] = v;
      });
      return `<path d="${d}" fill="${mixHex(c[li % c.length], "#FFFFFF", 0.25)}" stroke="${c[li % c.length]}" stroke-width="1.3"/>`;
    });
    body = axisFrame(opts, tokens, "时间周期", "占比构成") + layers.join("");
  } else if (kind === "radar") {
    const cx = 160;
    const cy = 104;
    const R = 74;
    const n = 6;
    const rings = [0.33, 0.66, 1.0].map((f) => {
      const pts = Array.from({ length: n }, (_, i) => {
        const a = (i * 2 * Math.PI) / n - Math.PI / 2;
        return `${(cx + Math.cos(a) * R * f).toFixed(1)},${(cy + Math.sin(a) * R * f).toFixed(1)}`;
      }).join(" ");
      return `<polygon points="${pts}" fill="none" stroke="#CBD5E1" stroke-width="0.9"/>`;
    });
    const series = [0, 1, 2].map((si) => {
      const pts = Array.from({ length: n }, (_, i) => {
        const a = (i * 2 * Math.PI) / n - Math.PI / 2;
        const r = R * (0.42 + 0.52 * Math.abs(Math.sin(i * 1.1 + si * 1.7 + (chart.seed ?? 7))));
        return `${(cx + Math.cos(a) * r).toFixed(1)},${(cy + Math.sin(a) * r).toFixed(1)}`;
      }).join(" ");
      return `<polygon points="${pts}" fill="${c[si % c.length]}" fill-opacity="0.18" stroke="${c[si % c.length]}" stroke-width="${lw}"/>`;
    });
    body = rings.join("") + series.join("");
  } else if (kind === "sankey") {
    const leftNodes = [
      { y: 28, h: 52, col: c[0] },
      { y: 92, h: 44, col: c[1 % c.length] },
      { y: 146, h: 36, col: c[2 % c.length] },
    ];
    const rightNodes = [
      { y: 26, h: 38, col: c[3 % c.length] },
      { y: 74, h: 50, col: c[0] },
      { y: 134, h: 48, col: c[4 % c.length] },
    ];
    const flows: string[] = [];
    leftNodes.forEach((ln, i) => {
      rightNodes.forEach((rn, j) => {
        if ((i + j) % 2 === 0 || j === 1) {
          const y1 = ln.y + ln.h * 0.5;
          const y2 = rn.y + rn.h * 0.5;
          flows.push(
            `<path d="M74,${y1} C150,${y1} 170,${y2} 246,${y2}" fill="none" stroke="${ln.col}" stroke-opacity="0.34" stroke-width="${Math.max(5, 16 - i * 3)}"/>`,
          );
        }
      });
    });
    const rects = [
      ...leftNodes.map((n) => `<rect x="56" y="${n.y}" width="18" height="${n.h}" rx="3" fill="${n.col}"/>`),
      ...rightNodes.map((n) => `<rect x="246" y="${n.y}" width="18" height="${n.h}" rx="3" fill="${n.col}"/>`),
    ];
    body = flows.join("") + rects.join("");
  } else if (kind === "network") {
    const pts = Array.from({ length: 9 }, (_, i) => {
      const a = (i * 2 * Math.PI) / 9;
      const r = i === 0 ? 0 : 62 + (i % 2) * 16;
      return { x: 160 + Math.cos(a) * r, y: 104 + Math.sin(a) * r * 0.78, col: c[i % c.length] };
    });
    const links: string[] = [];
    for (let i = 1; i < pts.length; i++) {
      links.push(`<line x1="${pts[0].x}" y1="${pts[0].y}" x2="${pts[i].x.toFixed(1)}" y2="${pts[i].y.toFixed(1)}" stroke="#94A3B8" stroke-width="1.3"/>`);
      const next = pts[(i % (pts.length - 1)) + 1];
      links.push(`<line x1="${pts[i].x.toFixed(1)}" y1="${pts[i].y.toFixed(1)}" x2="${next.x.toFixed(1)}" y2="${next.y.toFixed(1)}" stroke="#CBD5E1" stroke-width="1.1"/>`);
    }
    const circles = pts.map((p, i) => `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${i === 0 ? 11 : 7}" fill="${p.col}" stroke="#FFFFFF" stroke-width="1.5"/>`);
    body = links.join("") + circles.join("");
  } else if (kind === "scatter_pareto") {
    const pts: string[] = [];
    const frontier: string[] = [];
    for (let i = 0; i < 8; i++) {
      const x = 68 + i * 28;
      const y = 42 + Math.pow(i / 7, 1.55) * 116;
      frontier.push(`${i === 0 ? "M" : "L"}${x},${y.toFixed(1)}`);
      pts.push(`<circle cx="${x}" cy="${y.toFixed(1)}" r="4.5" fill="${c[0]}" stroke="#FFFFFF" stroke-width="1.2"/>`);
    }
    for (let k = 0; k < 22; k++) {
      const x = 72 + rnd() * 204;
      const y = 34 + rnd() * 126;
      pts.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.2" fill="${c[(k % 3) + 1]}" fill-opacity="0.65"/>`);
    }
    body = axisFrame(opts, tokens, "目标 1（成本）", "目标 2（风险）") + `<path d="${frontier.join(" ")}" fill="none" stroke="${c[0]}" stroke-width="${lw}"/>` + pts.join("");
  } else if (kind === "small_multiples") {
    const cells: string[] = [];
    for (let r = 0; r < 2; r++) {
      for (let k = 0; k < 2; k++) {
        const ox = 28 + k * 142;
        const oy = 18 + r * 92;
        const col = c[(r * 2 + k) % c.length];
        const path = Array.from({ length: 10 }, (_, t) => {
          const x = ox + 10 + t * 11;
          const y = oy + 62 - 38 * Math.abs(Math.sin(t * 0.45 + r + k + (chart.seed ?? 7)));
          return `${t === 0 ? "M" : "L"}${x},${y.toFixed(1)}`;
        }).join(" ");
        cells.push(`<rect x="${ox}" y="${oy}" width="126" height="78" rx="6" fill="#F8FAFC" stroke="#E2E8F0"/>`);
        cells.push(`<path d="${path}" fill="none" stroke="${col}" stroke-width="1.9"/>`);
      }
    }
    body = cells.join("");
  } else if (kind === "physics_force" || kind === "mech_schematic") {
    // Locked publication-grade ink mechanical schematic
    body =
      `<defs><marker id="ink_arr" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M1,1.5 L8.8,5 L1,8.5 z" fill="#1E293B"/></marker></defs>` +
      `<polygon points="56,172 262,172 262,72" fill="#F1F5F9" stroke="#1E293B" stroke-width="1.6"/>` +
      `<g transform="rotate(-25.8 164 114)">` +
      `<rect x="132" y="84" width="64" height="38" rx="3" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.8"/>` +
      `<line x1="164" y1="103" x2="164" y2="42" stroke="#1E293B" stroke-width="1.8" marker-end="url(#ink_arr)"/>` +
      `<line x1="164" y1="103" x2="226" y2="103" stroke="#B91C1C" stroke-width="1.8"/>` +
      `</g>` +
      `<line x1="164" y1="112" x2="164" y2="168" stroke="#1D4E89" stroke-width="1.8"/>` +
      `<text x="174" y="164" font-size="10.5" font-weight="700" fill="#1D4E89" font-family="${ff}">mg</text>` +
      `<text x="196" y="72" font-size="10.5" font-weight="700" fill="#B91C1C" font-family="${ff}">F_f</text>` +
      `<text x="128" y="54" font-size="10.5" font-weight="700" fill="#0F172A" font-family="${ff}">N</text>`;
  } else if (kind === "phase_portrait" || kind === "mech_diagram") {
    const curves = [0, 1, 2].map((i) => {
      const pts = Array.from({ length: 28 }, (_, k) => {
        const t = k * 0.28;
        const r = 68 * Math.exp(-t * 0.14) - i * 11;
        const x = 166 + Math.cos(t + i * 2) * r;
        const y = 104 + Math.sin(t + i * 2) * r * 0.72;
        return `${k === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
      }).join(" ");
      return `<path d="${pts}" fill="none" stroke="${c[i % c.length]}" stroke-width="1.8"/>`;
    });
    body = axisFrame(opts, tokens, "状态变量 x", "变化率 dx/dt") + curves.join("") + `<circle cx="166" cy="104" r="4" fill="#0F172A"/>`;
  } else {
    // Default crisp multi-series trend + confidence interval ribbon
    const xs = Array.from({ length: 14 }, (_, i) => 52 + i * 18.5);
    const s0 = xs.map((_, i) => 152 - 96 * (1 - Math.exp(-i * 0.24)) + Math.sin(i * 0.8 + (chart.seed ?? 7)) * 7);
    const s1 = xs.map((_, i) => 160 - 72 * (1 - Math.exp(-i * 0.19)) + Math.cos(i * 0.7 + (chart.seed ?? 7)) * 6);
    const s2 = xs.map((_, i) => 166 - 48 * (1 - Math.exp(-i * 0.16)) + Math.sin(i * 0.5) * 5);
    const band =
      xs.map((x, i) => `${i === 0 ? "M" : "L"}${x},${(s0[i] - 11).toFixed(1)}`).join(" ") +
      " " +
      xs
        .slice()
        .reverse()
        .map((x, i) => `L${x},${(s0[xs.length - 1 - i] + 11).toFixed(1)}`)
        .join(" ") +
      " Z";
    const mkLine = (ys: number[], col: string, dash = "") =>
      `<path d="${xs.map((x, i) => `${i === 0 ? "M" : "L"}${x},${ys[i].toFixed(1)}`).join(" ")}" fill="none" stroke="${col}" stroke-width="${lw}"${dash}/>`;
    body =
      axisFrame(opts, tokens, "迭代步 / 时间", "目标响应") +
      `<path d="${band}" fill="${c[0]}" fill-opacity="0.16"/>` +
      mkLine(s2, c[2 % c.length], ' stroke-dasharray="4 3"') +
      mkLine(s1, c[1 % c.length], ' stroke-dasharray="7 3"') +
      mkLine(s0, c[0]) +
      `<circle cx="${xs[xs.length - 2]}" cy="${s0[s0.length - 2].toFixed(1)}" r="4" fill="${c[0]}" stroke="#FFFFFF" stroke-width="1.3"/>`;
  }

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 212" width="100%" height="100%" preserveAspectRatio="xMidYMid meet"><rect x="0" y="0" width="320" height="212" rx="6" fill="#FFFFFF"/>${body}</svg>`;
}
