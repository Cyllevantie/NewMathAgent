/* Coordinate math and semantic region labeling for figure point/box annotations. */

import type { FigurePin } from "../types/studio";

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

export function coordinateRegionLabel(xPct: number, yPct: number, box: BoxBounds | null): string {
  return box
    ? `框选区域（${box.x1}%–${box.x2}%，${box.y1}%–${box.y2}%）`
    : `定点标注（${Math.round(xPct)}%，${Math.round(yPct)}%）`;
}
