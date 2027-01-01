import type { DataChartOverlayAnnotation } from "../../types/figures";

type Box = { x: number; y: number; w: number; h: number };
const overlap = (a: Box, b: Box) =>
  Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) *
  Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));

/** Position a new badge without covering the figure's visible labels and previous annotations. */
export function placeWorkbenchAnnotation(
  spec: Omit<DataChartOverlayAnnotation, "id">,
  canvas: { w: number; h: number },
  artboard: Element | null,
  existing: DataChartOverlayAnnotation[],
): Box {
  const margin = Math.min(8, Math.floor(Math.min(canvas.w, canvas.h) / 12));
  const minBadgeWidth = spec.formula ? 112 : 100;
  const maxWidth = spec.kind === "badge" ? Math.max(minBadgeWidth, Math.round(canvas.w * .23)) : Math.round(canvas.w * .49);
  const w = Math.max(1, Math.min(spec.w || 180, maxWidth, canvas.w - margin * 2));
  const h = Math.max(1, Math.min(spec.h || 46, canvas.h - margin * 2));
  const right = canvas.w - w - margin;
  const bottom = canvas.h - h - margin;
  const x = Math.min(right, Math.max(margin, Math.round(spec.x * canvas.w / 960)));
  const y = Math.min(bottom, Math.max(margin, Math.round(spec.y * canvas.h / 600)));
  const preferred = { x, y, w, h };
  if (spec.kind !== "badge") return preferred;

  const protectedBoxes = existing.map((item) => ({ x: item.x - 5, y: item.y - 5, w: (item.w || 180) + 10, h: (item.h || 46) + 10 }));
  const shapes: Box[] = [];
  const frame = artboard?.getBoundingClientRect();
  if (artboard && frame?.width && frame.height) {
    const scaleX = canvas.w / frame.width;
    const scaleY = canvas.h / frame.height;
    const bounds = (rect: DOMRect): Box => ({
      x: (rect.left - frame.left) * scaleX,
      y: (rect.top - frame.top) * scaleY,
      w: rect.width * scaleX,
      h: rect.height * scaleY,
    });
    for (const label of Array.from(artboard.querySelectorAll("svg text, svg g[id^='legend_']")).slice(0, 300)) {
      const box = bounds(label.getBoundingClientRect());
      if (!box.w || !box.h) continue;
      // Imported PDF-style SVGs may store a legend label and its color swatch
      // as siblings. Reserve that leading space even without a legend group.
      const leading = Math.min(24, box.h * 1.8);
      protectedBoxes.push({ x: box.x - leading, y: box.y - 5, w: box.w + leading + 6, h: box.h + 10 });
    }
    for (const shape of Array.from(artboard.querySelectorAll("svg rect, svg path")).slice(0, 260)) {
      if (shape.closest("defs, clipPath, mask") || getComputedStyle(shape).fill === "none") continue;
      const box = bounds(shape.getBoundingClientRect());
      if (box.w > 4 && box.h > 4 && box.w * box.h < canvas.w * canvas.h * .45) shapes.push(box);
    }
  }

  const score = (candidate: Box) => Math.hypot(candidate.x - x, candidate.y - y) +
    protectedBoxes.reduce((sum, box) => sum + overlap(box, candidate) * 12, 0) +
    shapes.reduce((sum, box) => sum + overlap(box, candidate) * .27, 0);
  let best = preferred;
  let bestScore = score(best);
  for (let row = 0; row <= 12; row++) {
    for (let col = 0; col <= 12; col++) {
      const candidate = { x: Math.round(margin + (right - margin) * col / 12), y: Math.round(margin + (bottom - margin) * row / 12), w, h };
      const candidateScore = score(candidate);
      if (candidateScore < bestScore) { best = candidate; bestScore = candidateScore; }
    }
  }
  return best;
}
