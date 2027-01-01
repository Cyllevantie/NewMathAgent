/* Client-side scientific palette engine, WCAG semantic color derivation, and CSS custom property synchronization. */

import type {
  DerivedPaletteTokens,
  RoleColorSlot,
  ScientificColormap,
  ScientificPalette,
} from "../../types/figures";

export const PALETTE_ID_ALIASES: Record<string, string> = {
  npg: "cur_npg",
  aaas: "cur_science",
  lancet: "cur_lancet",
  nejm: "cur_nejm",
  okabe_ito: "cur_okabe",
  qinglan: "cur_slate_teal",
  morandi: "cur_morandi",
  tol_muted: "cur_tol_muted",
  blue: "cur_slate_teal",
  ink: "cur_lancet",
  mist: "cur_morandi",
  print: "cur_print_gray",
};

export function canonicalPaletteId(id: string): string {
  const s = String(id || "").trim();
  return PALETTE_ID_ALIASES[s] || s || "cur_slate_teal";
}

export const FALLBACK_PALETTES: ScientificPalette[] = [
  { id: "cur_npg", name: "Nature NPG", source: "顶刊精选", curated: true, colors: ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"] },
  { id: "cur_science", name: "Science AAAS", source: "顶刊精选", curated: true, colors: ["#3B4992", "#EE0000", "#008B45", "#631879", "#008280", "#BB0021"] },
  { id: "cur_lancet", name: "Lancet 医学", source: "顶刊精选", curated: true, colors: ["#00468B", "#ED0000", "#42B540", "#0099B4", "#925E9F", "#FDAF91"] },
  { id: "cur_nejm", name: "NEJM 临床", source: "顶刊精选", curated: true, colors: ["#BC3C29", "#0072B5", "#E18727", "#20854E", "#7876B1", "#6F99AD"] },
  { id: "cur_okabe", name: "Okabe-Ito 无障碍", source: "顶刊精选", curated: true, colors: ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9"] },
  { id: "cur_slate_teal", name: "青岚学术", source: "科研精选", curated: true, colors: ["#1D4E89", "#0081A7", "#D97706", "#B91C1C", "#2A9D8F", "#64748B"] },
  { id: "cur_morandi", name: "莫兰迪雅灰", source: "科研精选", curated: true, colors: ["#5B7290", "#7D9B84", "#B8847C", "#9E8AA6", "#C8A679", "#697B8C"] },
  { id: "cur_tol_muted", name: "Tol 柔和科研", source: "科研精选", curated: true, colors: ["#332288", "#44AA99", "#CC6677", "#DDCC77", "#88CCEE", "#882255"] },
];

export const FALLBACK_COLORMAPS: ScientificColormap[] = [
  { id: "parula", name: "Parula (3D 二次曲面)", kind: "sequential", stops: ["#352A87", "#0363E1", "#1485D4", "#06A7C6", "#38B99E", "#92BF73", "#D9BA56", "#FCCE2E", "#F9FB0E"] },
  { id: "coolwarm", name: "Coolwarm (3D 响应面)", kind: "diverging", stops: ["#3B4CC0", "#6282EA", "#8DB0FE", "#B9D0F9", "#DDDCDC", "#F5C4AC", "#F4987A", "#DD5F4B", "#B40426"] },
  { id: "viridis", name: "Viridis 感知均匀", kind: "sequential", stops: ["#440154", "#3B528B", "#21918C", "#5EC962", "#FDE725"] },
  { id: "cividis", name: "Cividis 色盲友好", kind: "sequential", stops: ["#00204D", "#414D6B", "#7C7B78", "#BCAF6F", "#FFEA46"] },
  { id: "rdbu", name: "RdBu 红蓝发散", kind: "diverging", stops: ["#2166AC", "#67A9CF", "#F7F7F7", "#EF8A62", "#B2182B"] },
  { id: "mako", name: "Mako 深海青", kind: "sequential", stops: ["#0B0405", "#35264C", "#34729E", "#49C1AD", "#DEF5E5"] },
];

export function normalizeHex(raw: string, fallback = "#1D4E89"): string {
  const s = String(raw || "").trim();
  const h = s.length === 9 && s.startsWith("#") ? s.slice(0, 7) : s;
  if (/^#?[0-9a-fA-F]{6}$/.test(h)) {
    return ("#" + h.replace(/^#/, "")).toUpperCase();
  }
  return fallback.toUpperCase();
}

export function hexToRgb(hex: string): [number, number, number] {
  const clean = normalizeHex(hex).slice(1);
  return [
    parseInt(clean.slice(0, 2), 16),
    parseInt(clean.slice(2, 4), 16),
    parseInt(clean.slice(4, 6), 16),
  ];
}

export function rgbToHex(r: number, g: number, b: number): string {
  const clamp = (v: number) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0");
  return `#${clamp(r)}${clamp(g)}${clamp(b)}`.toUpperCase();
}

export function hexToRgbStr(hex: string): string {
  return hexToRgb(hex).join("/");
}

export function mixHex(a: string, b: string, t: number): string {
  const clamped = Math.max(0, Math.min(1, t));
  const [ar, ag, ab] = hexToRgb(a);
  const [br, bg, bb] = hexToRgb(b);
  return rgbToHex(ar + (br - ar) * clamped, ag + (bg - ag) * clamped, ab + (bb - ab) * clamped);
}

export function relativeLuminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrastRatio(a: string, b: string): number {
  const la = relativeLuminance(a);
  const lb = relativeLuminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

export function deriveRoleSlot(baseHex: string): RoleColorSlot {
  const solid = normalizeHex(baseHex);
  const tint = mixHex(solid, "#FFFFFF", 0.78);
  const soft = mixHex(solid, "#FFFFFF", 0.90);
  let ink = mixHex(solid, "#0F172A", 0.45);
  for (const step of [0.58, 0.72, 0.85, 0.96]) {
    if (contrastRatio(ink, tint) >= 4.5 && contrastRatio(ink, "#FFFFFF") >= 4.5) break;
    ink = mixHex(solid, "#0F172A", step);
  }
  if (contrastRatio(ink, tint) < 4.5) ink = "#0F172A";
  return { solid, tint, soft, ink };
}

export function sampleColormap(stops: string[], t: number): string {
  if (!stops || stops.length === 0) return "#1D4E89";
  if (stops.length === 1) return normalizeHex(stops[0]);
  const clamped = Math.max(0, Math.min(1, t));
  const scaled = clamped * (stops.length - 1);
  const i = Math.min(stops.length - 2, Math.floor(scaled));
  return mixHex(stops[i], stops[i + 1], scaled - i);
}

function rgbToHsv(hex: string): [number, number, number] {
  const [r0, g0, b0] = hexToRgb(hex);
  const r = r0 / 255;
  const g = g0 / 255;
  const b = b0 / 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const d = max - min;
  let h = 0;
  if (d > 0) {
    if (max === r) h = ((g - b) / d) % 6;
    else if (max === g) h = (b - r) / d + 2;
    else h = (r - g) / d + 4;
    h *= 60;
    if (h < 0) h += 360;
  }
  const s = max === 0 ? 0 : d / max;
  return [h, s, max];
}

function isHarshWarmRed(hex: string): boolean {
  const [h, s, v] = rgbToHsv(hex);
  return s >= 0.48 && v >= 0.45 && (h <= 24 || h >= 332);
}

function isCalmCoolAnchor(hex: string): boolean {
  const [h, s, v] = rgbToHsv(hex);
  return h >= 155 && h <= 265 && s >= 0.15 && s <= 0.92 && v >= 0.20 && v <= 0.88;
}

function anchorRank(hex: string): number {
  const [h, s, v] = rgbToHsv(hex);
  const tier = h >= 195 && h <= 250 && v <= 0.72 ? 0 : h >= 185 && h <= 255 ? 1 : 2;
  return tier * 10 + Math.abs(v - 0.52) + Math.abs(s - 0.58) * 0.4;
}

/** Reorder a discrete palette for HTML flowcharts so `--c1` gets a calm cool primary color
 *  and vivid coral/red hues move to accent slots (`--c5`/`--c6`). Leaves data-chart tokens unchanged. */
export function orderColorsForDiagram(colors: string[]): string[] {
  const norm = (colors || []).map((c) => normalizeHex(c));
  if (norm.length < 3) return norm;
  if (!isHarshWarmRed(norm[0]) && !isHarshWarmRed(norm[1])) return norm;
  const calm = norm.filter((c) => !isHarshWarmRed(c));
  const harsh = norm.filter((c) => isHarshWarmRed(c));
  if (calm.length === 0) return norm;
  let orderedCalm = calm;
  if (isHarshWarmRed(norm[0])) {
    const coolCands = calm.filter(isCalmCoolAnchor);
    if (coolCands.length > 0) {
      let best = coolCands[0];
      let bestScore = anchorRank(best);
      for (const c of coolCands.slice(1)) {
        const sc = anchorRank(c);
        if (sc < bestScore) {
          best = c;
          bestScore = sc;
        }
      }
      const rest = calm.filter((c) => c !== best);
      orderedCalm = [best, ...rest.filter(isCalmCoolAnchor), ...rest.filter((c) => !isCalmCoolAnchor(c))];
    }
  }
  return [...orderedCalm, ...harsh];
}

const diagramTokensCache = new WeakMap<DerivedPaletteTokens, DerivedPaletteTokens>();

export function toDiagramPaletteTokens(tokens: DerivedPaletteTokens): DerivedPaletteTokens {
  const cached = diagramTokensCache.get(tokens);
  if (cached) return cached;
  const ordered = orderColorsForDiagram(tokens.colors);
  const same = ordered.length === tokens.colors.length && ordered.every((c, i) => c === tokens.colors[i]);
  const out: DerivedPaletteTokens = same
    ? tokens
    : {
        ...tokens,
        colors: ordered,
        slots: Array.from({ length: 6 }, (_, i) => deriveRoleSlot(ordered[i % ordered.length])),
      };
  diagramTokensCache.set(tokens, out);
  return out;
}

export function derivePaletteTokens(
  colors: string[],
  cmap: ScientificColormap,
  alphaPct = 0,
): DerivedPaletteTokens {
  const safeBase = colors && colors.length >= 2 ? colors : FALLBACK_PALETTES[5].colors;
  const a = Math.max(0, Math.min(85, Number(alphaPct) || 0));
  const effColors = safeBase.map((c) => (a > 0 ? mixHex(normalizeHex(c), "#FFFFFF", a / 100) : normalizeHex(c)));
  const slots: RoleColorSlot[] = Array.from({ length: 6 }, (_, i) => deriveRoleSlot(effColors[i % effColors.length]));
  return {
    colors: effColors,
    slots,
    neutral: {
      canvasBg: "#FFFFFF",
      wireStroke: "#475569",
      inkPrimary: "#111827",
      inkMuted: "#64748B",
      gridLine: "#E2E8F0",
    },
    cmap: cmap || FALLBACK_COLORMAPS[0],
  };
}

/** Derive palette tokens for a workbench item, preserving custom palette colors and custom colormap stops/kind. */
export function deriveWorkbenchItemTokens(
  item: {
    customColors?: string[] | null;
    alphaPct?: number | null;
    customCmapStops?: string[] | null;
    customCmapKind?: ScientificColormap["kind"] | null;
  } | null | undefined,
  palette: Pick<ScientificPalette, "colors">,
  colormap: ScientificColormap,
): DerivedPaletteTokens {
  const colors = item?.customColors?.length ? item.customColors : palette.colors;
  const effCmap = item?.customCmapStops?.length
    ? { ...colormap, stops: item.customCmapStops, kind: item.customCmapKind || colormap.kind }
    : colormap;
  return derivePaletteTokens(colors, effCmap, item?.alphaPct || 0);
}

export function applyDiscretePaletteVars(el: HTMLElement | null, tokens: DerivedPaletteTokens): void {
  if (!el) return;
  const st = el.style;
  st.setProperty("--canvas-bg", tokens.neutral.canvasBg);
  st.setProperty("--wire-stroke", tokens.neutral.wireStroke);
  st.setProperty("--ink-primary", tokens.neutral.inkPrimary);
  st.setProperty("--ink-secondary", "#334155");
  st.setProperty("--ink-muted", tokens.neutral.inkMuted);
  st.setProperty("--grid-line", tokens.neutral.gridLine);
  // Semantic compatibility tokens for HTML templates
  const s0 = tokens.slots[0];
  const s1 = tokens.slots[1] || s0;
  st.setProperty("--bg", tokens.neutral.canvasBg);
  st.setProperty("--surface", "#FFFFFF");
  st.setProperty("--ink", tokens.neutral.inkPrimary);
  st.setProperty("--muted", tokens.neutral.inkMuted);
  st.setProperty("--line", mixHex(s0.solid, "#CBD5E1", 0.55));
  st.setProperty("--accent", s0.solid);
  st.setProperty("--accent-2", s1.solid);
  st.setProperty("--soft", s0.soft);
  st.setProperty("--soft-2", s1.soft);
  st.setProperty("--badge", s0.tint);

  tokens.slots.forEach((sl, idx) => {
    const k = idx + 1;
    st.setProperty(`--c${k}`, sl.solid);
    st.setProperty(`--c${k}-solid`, sl.solid);
    st.setProperty(`--c${k}-tint`, sl.tint);
    st.setProperty(`--c${k}-soft`, sl.soft);
    st.setProperty(`--c${k}-light`, mixHex(sl.solid, "#FFFFFF", 0.62));
    st.setProperty(`--c${k}-mid`, mixHex(sl.solid, "#FFFFFF", 0.34));
    st.setProperty(`--c${k}-dark`, mixHex(sl.solid, "#0F172A", 0.28));
    st.setProperty(`--c${k}-ink`, sl.ink);
  });
  for (let k = 7; k <= 8; k++) {
    const fallbackSlot = tokens.slots[(k - 1) % tokens.slots.length];
    const extraColor = tokens.colors[k - 1] ? normalizeHex(tokens.colors[k - 1]) : fallbackSlot.solid;
    st.setProperty(`--c${k}`, extraColor);
  }
}

export function applyColormapVars(el: HTMLElement | null, tokens: DerivedPaletteTokens): void {
  if (!el) return;
  const st = el.style;
  // Continuous & diverging colormap CSS variables (8-stop + 64-stop smooth vector SVG LUT)
  const stops = tokens.cmap?.stops?.length >= 2 ? tokens.cmap.stops : FALLBACK_COLORMAPS[0].stops;
  for (let i = 0; i < 8; i++) {
    st.setProperty(`--cmap-${i + 1}`, sampleColormap(stops, i / 7));
  }
  for (let i = 0; i < 64; i++) {
    st.setProperty(`--cmap-s${i}`, sampleColormap(stops, i / 63));
  }
  st.setProperty("--cmap-grad", `linear-gradient(90deg, ${stops.join(", ")})`);
  st.setProperty("--cmap-grad-v", `linear-gradient(180deg, ${stops.join(", ")})`);
}

export function applyPaletteCssVars(el: HTMLElement | null, tokens: DerivedPaletteTokens): void {
  if (!el) return;
  applyDiscretePaletteVars(el, tokens);
  applyColormapVars(el, tokens);
}

const cssTextCache = new WeakMap<DerivedPaletteTokens, string>();

/** Build a compact CSS block containing all discrete + 64-stop colormap variables
 *  (memoized per DerivedPaletteTokens instance for <0.01ms off-thread SVG/HTML injection). */
export function buildPaletteCssText(tokens: DerivedPaletteTokens, selector = ":root"): string {
  let rootCss = cssTextCache.get(tokens);
  if (rootCss === undefined) {
    const s0 = tokens.slots[0];
    const s1 = tokens.slots[1] || s0;
    const parts: string[] = [
      `--canvas-bg:${tokens.neutral.canvasBg}`,
      `--wire-stroke:${tokens.neutral.wireStroke}`,
      `--ink-primary:${tokens.neutral.inkPrimary}`,
      `--ink-secondary:#334155`,
      `--ink-muted:${tokens.neutral.inkMuted}`,
      `--grid-line:${tokens.neutral.gridLine}`,
      `--bg:${tokens.neutral.canvasBg}`,
      `--surface:#FFFFFF`,
      `--ink:${tokens.neutral.inkPrimary}`,
      `--muted:${tokens.neutral.inkMuted}`,
      `--line:${mixHex(s0.solid, "#CBD5E1", 0.55)}`,
      `--accent:${s0.solid}`,
      `--accent-2:${s1.solid}`,
      `--soft:${s0.soft}`,
      `--soft-2:${s1.soft}`,
      `--badge:${s0.tint}`,
    ];
    tokens.slots.forEach((sl, idx) => {
      const k = idx + 1;
      parts.push(
        `--c${k}:${sl.solid}`,
        `--c${k}-solid:${sl.solid}`,
        `--c${k}-tint:${sl.tint}`,
        `--c${k}-soft:${sl.soft}`,
        `--c${k}-light:${mixHex(sl.solid, "#FFFFFF", 0.62)}`,
        `--c${k}-mid:${mixHex(sl.solid, "#FFFFFF", 0.34)}`,
        `--c${k}-dark:${mixHex(sl.solid, "#0F172A", 0.28)}`,
        `--c${k}-ink:${sl.ink}`,
      );
    });
    for (let k = 7; k <= 8; k++) {
      const fallbackSlot = tokens.slots[(k - 1) % tokens.slots.length];
      const extraColor = tokens.colors[k - 1] ? normalizeHex(tokens.colors[k - 1]) : fallbackSlot.solid;
      parts.push(`--c${k}:${extraColor}`);
    }
    const stops = tokens.cmap?.stops?.length >= 2 ? tokens.cmap.stops : FALLBACK_COLORMAPS[0].stops;
    for (let i = 0; i < 8; i++) {
      parts.push(`--cmap-${i + 1}:${sampleColormap(stops, i / 7)}`);
    }
    for (let i = 0; i < 64; i++) {
      parts.push(`--cmap-s${i}:${sampleColormap(stops, i / 63)}`);
    }
    parts.push(`--cmap-grad:linear-gradient(90deg,${stops.join(",")})`);
    parts.push(`--cmap-grad-v:linear-gradient(180deg,${stops.join(",")})`);
    rootCss = `:root{${parts.join(";")}}`;
    cssTextCache.set(tokens, rootCss);
  }
  return selector === ":root" ? rootCss : `${selector}${rootCss.slice(5)}`;
}

export function parseHexList(str: string): string[] {
  if (!str) return [];
  const matches = String(str).match(/#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?/g) || [];
  const seen = new Set<string>();
  const out: string[] = [];
  for (const m of matches) {
    const up = m.toUpperCase().slice(0, 7);
    if (!seen.has(up)) {
      seen.add(up);
      out.push(up);
    }
  }
  return out.slice(0, 16);
}

export function withAlphaHex(hex: string, alphaPct: number): string {
  const a = Math.max(0, Math.min(100, Number(alphaPct) || 0));
  const base = normalizeHex(hex);
  if (a <= 0) return base;
  const byte = Math.round(((100 - a) / 100) * 255).toString(16).padStart(2, "0").toUpperCase();
  return base + byte;
}
