/* Coordinate math and semantic region labeling for figure point/box annotations. */

import { BUILTIN_ATLAS_TEMPLATES, findAtlasTemplate } from "../data/atlasCatalog";
import type { AtlasTemplate, FigurePin } from "../types/studio";

export interface BoxBounds {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export function clampPct(v: number, min = 2, max = 98): number {
  return Math.max(min, Math.min(max, Math.round(v)));
}

export function pointFrameBounds(p: Pick<FigurePin, "cx" | "cy">): BoxBounds {
  const hw = 6;
  const hh = 7;
  const x1 = Math.max(1, Math.min(87, Math.round(p.cx - hw)));
  const y1 = Math.max(1, Math.min(85, Math.round(p.cy - hh)));
  return { x1, y1, x2: Math.min(99, x1 + hw * 2), y2: Math.min(99, y1 + hh * 2) };
}

export function detectRegionLabel(
  tplId: string | undefined,
  xPct: number,
  yPct: number,
  box: BoxBounds | null,
  catalog: AtlasTemplate[] = BUILTIN_ATLAS_TEMPLATES,
): string {
  const tpl = findAtlasTemplate(catalog, tplId);
  const nodes = tpl.nodes || [];
  if (box) {
    const i1 = Math.max(0, Math.min(nodes.length - 1, Math.floor((box.x1 / 100) * nodes.length)));
    const i2 = Math.max(0, Math.min(nodes.length - 1, Math.floor((box.x2 / 100) * nodes.length)));
    const span = i1 === i2 ? `STEP 0${i1 + 1} (${nodes[i1] || ""})` : `STEP 0${i1 + 1}–0${i2 + 1}`;
    return `框选 ${span} · (${box.x1}%–${box.x2}%, ${box.y1}%–${box.y2}%)`;
  }
  if (yPct < 21) return `标题栏 (${Math.round(xPct)}%, ${Math.round(yPct)}%)`;
  if (yPct > 73) return `闭环反馈连线 (${Math.round(xPct)}%, ${Math.round(yPct)}%)`;
  const idx = Math.max(0, Math.min(nodes.length - 1, Math.floor((xPct / 100) * nodes.length)));
  return `STEP 0${idx + 1} · ${nodes[idx] || "节点"} (${Math.round(xPct)}%, ${Math.round(yPct)}%)`;
}
