/* Imperative runner for macOS Genie-style window minimize and restore animations. */

import { buildGenieKeyframes, prefersReducedMotionNow, type MotionRect } from "./genieMotion";
import { cancelOpenAnimation } from "./windowOpenAnimation";

function toMotionRect(r: DOMRect): MotionRect {
  return { left: r.left, top: r.top, width: r.width, height: r.height };
}

/** Find the live floating window element on screen (must be non-minimized / in DOM). */
export function findViewerWindowEl(winId: string): HTMLElement | null {
  const nodes = document.querySelectorAll<HTMLElement>(`.ps-win[data-win-type="viewer"][data-win-id]`);
  for (const el of Array.from(nodes)) {
    if (el.getAttribute("data-win-id") === winId) return el;
  }
  return null;
}

/** Find the minimized chip in the aside dock for this window id. */
export function findMinimizedChipEl(winId: string): HTMLElement | null {
  const dock = document.getElementById("minimized-dock");
  if (!dock) return null;
  const chips = dock.querySelectorAll<HTMLElement>(".min-tab[data-restore-viewer]");
  for (const el of Array.from(chips)) {
    if (el.getAttribute("data-restore-viewer") === winId) return el;
  }
  return null;
}

/** Fallback destination when minimizing while aside is collapsed or chip is not mounted yet: bottom of aside panel. */
function fallbackDestinationRect(): MotionRect {
  const aside = document.querySelector(".harness-aside:not(.is-collapsed)") || document.querySelector(".harness-aside");
  const r = aside?.getBoundingClientRect();
  if (r && r.width > 20) {
    return { left: r.left + 20, top: r.bottom - 48, width: Math.max(140, Math.min(320, r.width - 40)), height: 30 };
  }
  return {
    left: window.innerWidth - 260,
    top: window.innerHeight - 48,
    width: 200,
    height: 30,
  };
}

function pulseChip(el: HTMLElement | null): void {
  if (!el || typeof el.animate !== "function" || prefersReducedMotionNow()) return;
  el.animate(
    [
      { transform: "scale(0.86)", opacity: 0.55 },
      { transform: "scale(1.06)", opacity: 1, offset: 0.55 },
      { transform: "scale(1)", opacity: 1 },
    ],
    { duration: 320, easing: "cubic-bezier(0.22, 1, 0.36, 1)" },
  );
}

// Track in-flight animations by window id to prevent overlapping clones on rapid clicks.
const inFlight = new Map<string, { cancel: () => void }>();

function cancelInFlight(winId: string): void {
  const item = inFlight.get(winId);
  if (item) {
    inFlight.delete(winId);
    try {
      item.cancel();
    } catch {
      /* ignore */
    }
  }
}

/** Animate the live window into its minimized chip. Caller commits `minimized: true` right after this starts. */
export function playMinimizeAnimation(winId: string): void {
  cancelOpenAnimation(winId);
  cancelInFlight(winId);
  const winEl = findViewerWindowEl(winId);
  if (!winEl || prefersReducedMotionNow() || typeof winEl.animate !== "function") return;

  const startRect = toMotionRect(winEl.getBoundingClientRect());
  if (startRect.width < 20 || startRect.height < 20) return;

  // Clone visual appearance into a non-interactive overlay clone so the real window can unmount immediately.
  const clone = winEl.cloneNode(true) as HTMLElement;
  clone.style.pointerEvents = "none";
  clone.style.position = "fixed";
  clone.style.margin = "0";
  clone.style.left = `${startRect.left}px`;
  clone.style.top = `${startRect.top}px`;
  clone.style.width = `${startRect.width}px`;
  clone.style.height = `${startRect.height}px`;
  clone.style.transformOrigin = "0 0";
  clone.style.zIndex = "9990";
  clone.style.willChange = "transform, opacity";
  clone.style.boxShadow = "0 18px 48px rgba(15, 23, 42, 0.22)";
  clone.removeAttribute("role");
  clone.removeAttribute("data-win-id");
  clone.querySelectorAll("[data-nma-live], iframe, video, canvas").forEach((n) => {
    (n as HTMLElement).style.pointerEvents = "none";
  });

  // Hide interactive controls on the clone so it reads as a snapshot.
  clone.querySelectorAll("button, input, textarea, select").forEach((n) => {
    (n as HTMLElement).style.pointerEvents = "none";
  });

  document.body.appendChild(clone);

  const endRect: MotionRect = (() => {
    // Chip isn't rendered yet because minimized flag is still false at snapshot time; caller flips state next.
    // Compute expected chip position by laying out against dock once it mounts (deferred 16ms).
    return fallbackDestinationRect();
  })();
  void endRect;

  let finished = false;
  let rafId = 0;
  let chipRevealTimer: number | null = null;
  let trackedChip: HTMLElement | null = null;
  let animation: Animation | null = null;

  const resetChipInlineStyles = (chip: HTMLElement | null) => {
    if (!chip) return;
    chip.style.opacity = "";
    chip.style.transform = "";
    chip.style.transition = "";
  };

  const finish = (chipAfter?: HTMLElement | null, cancelled = false) => {
    if (finished) return;
    finished = true;
    cancelAnimationFrame(rafId);
    if (chipRevealTimer !== null) {
      window.clearTimeout(chipRevealTimer);
      chipRevealTimer = null;
    }
    const chipEl = chipAfter || trackedChip || findMinimizedChipEl(winId);
    resetChipInlineStyles(trackedChip);
    if (chipEl && chipEl !== trackedChip) resetChipInlineStyles(chipEl);
    trackedChip = null;
    inFlight.delete(winId);
    try {
      animation?.cancel();
    } catch {
      /* ignore */
    }
    clone.remove();
    if (!cancelled) pulseChip(chipEl);
  };

  rafId = requestAnimationFrame(() => {
    if (finished) return;
    // Now React has rendered the minimized chip; read its exact target rect.
    const chip = findMinimizedChipEl(winId);
    trackedChip = chip;
    const targetRect: MotionRect = chip
      ? toMotionRect(chip.getBoundingClientRect())
      : fallbackDestinationRect();

    if (chip) {
      // Keep chip invisible during flight (clone is flying into it); pulse reveals it at landing.
      chip.style.opacity = "0";
      chip.style.transform = "scale(0.92)";
      chip.style.transition = "none";
      chipRevealTimer = window.setTimeout(() => {
        chipRevealTimer = null;
        resetChipInlineStyles(chip);
      }, 400);
    }

    const frames = buildGenieKeyframes(startRect, targetRect, "minimize").map(
      ({ transform, opacity, borderRadius, offset }) => ({ transform, opacity, borderRadius, offset }),
    );
    animation = clone.animate(frames, { duration: 440, easing: "linear", fill: "forwards" });
    animation.onfinish = () => finish(chip || findMinimizedChipEl(winId), false);
    animation.oncancel = () => finish(chip || findMinimizedChipEl(winId), true);
  });

  inFlight.set(winId, { cancel: () => finish(undefined, true) });
}

/** Animate the newly restored window expanding out of its minimized chip. Call after setting minimized:false. */
export function playRestoreAnimation(
  winId: string,
  preCapturedChipRect?: { left: number; top: number; width: number; height: number } | null,
): void {
  cancelInFlight(winId);
  const winEl = findViewerWindowEl(winId);
  if (!winEl || prefersReducedMotionNow() || typeof winEl.animate !== "function") return;

  const chipBefore = findMinimizedChipEl(winId);
  const chipRect: MotionRect = preCapturedChipRect || (chipBefore
    ? toMotionRect(chipBefore.getBoundingClientRect())
    : fallbackDestinationRect());
  const winRect = toMotionRect(winEl.getBoundingClientRect());

  // Ghost chip that shrinks into the expanding window
  const ghost = document.createElement("div");
  ghost.style.cssText = [
    "position:fixed",
    `left:${chipRect.left}px`,
    `top:${chipRect.top}px`,
    `width:${Math.max(60, chipRect.width)}px`,
    `height:${Math.max(22, chipRect.height)}px`,
    "border-radius:8px",
    "background:var(--brand-soft, rgba(29,78,216,0.12))",
    "border:1px solid var(--brand-border, rgba(29,78,216,0.35))",
    "pointer-events:none",
    "z-index:9989",
    "box-shadow:var(--shadow-sm, 0 2px 6px rgba(0,0,0,0.08))",
  ].join(";");
  document.body.appendChild(ghost);

  winEl.style.transformOrigin = "0 0";
  winEl.style.willChange = "transform, opacity";

  const frames = buildGenieKeyframes(winRect, chipRect, "restore").map( // layoutRect=winRect, targetRect=chipRect
    ({ transform, opacity, borderRadius, offset }) => ({ transform, opacity, borderRadius, offset }),
  );

  const duration = 480;
  const animation = winEl.animate(frames, { duration, easing: "linear" });
  const chipAnim = ghost.animate(
    [
      { transform: "scale(1)", opacity: 0.95, offset: 0 },
      { transform: "scale(0.2)", opacity: 0, offset: 0.45 },
      { transform: "scale(0.2)", opacity: 0, offset: 1 },
    ],
    { duration, easing: "ease-out" },
  );

  const cleanup = () => {
    if (!inFlight.has(winId)) return;
    inFlight.delete(winId);
    ghost.remove();
    winEl.style.transformOrigin = "";
    winEl.style.willChange = "";
    winEl.style.transition = "";
    winEl.style.opacity = "";
  };
  animation.onfinish = cleanup;
  animation.oncancel = cleanup;
  void chipAnim;

  inFlight.set(winId, {
    cancel: () => {
      try {
        animation.cancel();
        chipAnim.cancel();
      } catch {
        /* ignore */
      }
      cleanup();
    },
  });
}
