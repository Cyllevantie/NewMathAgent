/* Genie-style macOS minimize / restore motion curves shared by the window controller and tests. */

export interface MotionRect {
  left: number;
  top: number;
  width: number;
  height: number;
}

export interface GenieKeyframe {
  transform: string;
  opacity: number;
  borderRadius: string;
  offset: number;
}

function easeInOutCubic(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

function easeOutQuint(t: number): number {
  return 1 - Math.pow(1 - t, 5);
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

/**
 * Build transform keyframes relative to a DOM element laid out at `layoutRect`
 * (transform-origin: 0 0).
 *
 * - mode "minimize": element starts at `layoutRect` (its current screen position) with identity transform
 *   and flies into `targetRect` (the minimized chip).
 * - mode "restore": element is laid out at `layoutRect` (its real window position) but visually starts at
 *   `targetRect` (the chip position) and expands back to identity transform at `layoutRect`.
 *
 * Funnel silhouette: during minimize, height collapses faster at first than width (curved funnel effect).
 */
export function buildGenieKeyframes(
  layoutRect: MotionRect,
  targetRect: MotionRect,
  mode: "minimize" | "restore",
): GenieKeyframe[] {
  const steps = 10;
  const frames: GenieKeyframe[] = [];
  const baseW = Math.max(1, layoutRect.width);
  const baseH = Math.max(1, layoutRect.height);

  // Screen rectangle occupied at t=0 and t=1 for each mode:
  const startScreen = mode === "minimize" ? layoutRect : targetRect;
  const endScreen = mode === "minimize" ? targetRect : layoutRect;

  for (let i = 0; i <= steps; i += 1) {
    const t = i / steps;
    const progressX = mode === "minimize" ? Math.pow(t, 1.4) : easeOutQuint(t);
    const progressY = mode === "minimize" ? easeInOutCubic(t) : easeOutQuint(t);

    const curX = lerp(startScreen.left, endScreen.left, mode === "minimize" ? easeInOutCubic(progressX) : progressX);
    const curY = lerp(startScreen.top, endScreen.top, progressY);
    const curW = lerp(startScreen.width, endScreen.width, progressX);
    const curH = lerp(startScreen.height, endScreen.height, progressY);

    // Offset relative to the element's own layout position so transform=0 lands on layoutRect.
    const tx = curX - layoutRect.left;
    const ty = curY - layoutRect.top;
    const sx = Math.max(0.002, curW / baseW);
    const sy = Math.max(0.002, curH / baseH);

    let opacity = 1;
    if (mode === "minimize") {
      opacity = t < 0.65 ? 1 : Math.max(0, 1 - ((t - 0.65) / 0.35) * 0.95);
    } else {
      opacity = Math.min(1, t / 0.5);
    }

    const radiusPx = Math.round(lerp(12, 8, t));

    frames.push({
      transform: `translate(${tx.toFixed(2)}px, ${ty.toFixed(2)}px) scale(${sx.toFixed(4)}, ${sy.toFixed(4)})`,
      opacity: Number(opacity.toFixed(3)),
      borderRadius: `${radiusPx}px`,
      offset: Number(t.toFixed(3)),
    });
  }
  return frames;
}

export function prefersReducedMotionNow(): boolean {
  return Boolean(
    typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
}
