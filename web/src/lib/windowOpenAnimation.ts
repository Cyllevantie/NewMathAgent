/* Origin-aware opening animation for floating file/figure preview windows ("unfold from click point"). */

import { prefersReducedMotionNow } from "./genieMotion";

interface OpenOrigin {
  x: number;
  y: number;
  left: number;
  top: number;
  width: number;
  height: number;
  time: number;
}

let lastOrigin: OpenOrigin | null = null;
let installed = false;

/** Install passive global listeners so clicking "查看" / file row / file link records where the preview came from. */
export function installOpenOriginTracker(): void {
  if (installed || typeof window === "undefined") return;
  installed = true;

  const recordFromPoint = (clientX: number, clientY: number, target: EventTarget | null) => {
    const el = target instanceof Element ? target : null;
    const clickable = el?.closest("button, a, [role='button'], .workspace-file-row, .file-archive-row, .min-tab");
    const rect = clickable ? clickable.getBoundingClientRect() : null;
    if (rect && rect.width > 0 && rect.height > 0) {
      lastOrigin = {
        x: clientX,
        y: clientY,
        left: rect.left,
        top: rect.top,
        width: rect.width,
        height: rect.height,
        time: Date.now(),
      };
    } else {
      lastOrigin = { x: clientX, y: clientY, left: clientX - 8, top: clientY - 8, width: 16, height: 16, time: Date.now() };
    }
  };

  window.addEventListener(
    "pointerdown",
    (e) => {
      if (!e.isPrimary || e.button !== 0) return;
      recordFromPoint(e.clientX, e.clientY, e.target);
    },
    true,
  );

  window.addEventListener(
    "click",
    (e) => {
      // Keyboard activation (Enter/Space on buttons) has e.detail === 0 and coordinates (0,0).
      if (e.detail === 0) {
        const el = e.target instanceof Element ? e.target : null;
        const btn = el?.closest("button, a, [role='button']");
        if (btn) {
          const r = btn.getBoundingClientRect();
          if (r.width > 0) {
            lastOrigin = {
              x: r.left + r.width / 2,
              y: r.top + r.height / 2,
              left: r.left,
              top: r.top,
              width: r.width,
              height: r.height,
              time: Date.now(),
            };
          }
        }
      }
    },
    true,
  );
}

function findWindowEl(winId: string): HTMLElement | null {
  const nodes = document.querySelectorAll<HTMLElement>(`.ps-win[data-win-type="viewer"][data-win-id]`);
  for (const el of Array.from(nodes)) {
    if (el.getAttribute("data-win-id") === winId) return el;
  }
  return null;
}

const openInFlight = new Map<string, () => void>();

export function cancelOpenAnimation(winId: string): void {
  const fn = openInFlight.get(winId);
  if (!fn) return;
  openInFlight.delete(winId);
  try {
    fn();
  } catch {
    /* ignore */
  }
}

/**
 * Unfold a freshly opened preview window out of the button/row that triggered it:
 * starts compact at the source with soft fade-in, expands with a tiny 1.6% overshoot, lands on exact identity.
 */
export function playOpenAnimation(winId: string): void {
  cancelOpenAnimation(winId);
  const winEl = findWindowEl(winId);
  if (!winEl || prefersReducedMotionNow() || typeof winEl.animate !== "function") return;

  const rect = winEl.getBoundingClientRect();
  if (rect.width < 20 || rect.height < 20) return;

  const origin = lastOrigin && Date.now() - lastOrigin.time < 900 ? lastOrigin : null;
  const startScale = origin ? Math.max(0.12, Math.min(0.24, Math.min(88 / rect.width, 44 / rect.height))) : 0.9;

  // With transform-origin 50% 50%, translate(tx, ty) scale(s) places the scaled center at rectCenter + (tx, ty).
  const winCx = rect.left + rect.width / 2;
  const winCy = rect.top + rect.height / 2;
  const startX = origin ? origin.left + origin.width / 2 - winCx : 0;
  const startY = origin ? origin.top + origin.height / 2 - winCy : 18;
  const endScale = origin ? 1.018 : 1.012;

  winEl.style.transformOrigin = "50% 50%";
  winEl.style.willChange = "transform, opacity";

  const frames: Keyframe[] = [
    {
      transform: `translate(${startX.toFixed(1)}px, ${startY.toFixed(1)}px) scale(${startScale.toFixed(4)})`,
      opacity: 0,
      borderRadius: "18px",
      offset: 0,
      easing: "cubic-bezier(0.25, 0.9, 0.35, 1)",
    },
    {
      transform: `translate(${(startX * 0.94).toFixed(1)}px, ${(startY * 0.94).toFixed(1)}px) scale(${(
        startScale + (1 - startScale) * 0.16
      ).toFixed(4)})`,
      opacity: 0.72,
      borderRadius: "16px",
      offset: 0.18,
      easing: "cubic-bezier(0.16, 1, 0.3, 1)",
    },
    {
      transform: `translate(${(startX * 0.62).toFixed(1)}px, ${(startY * 0.62).toFixed(1)}px) scale(${(
        startScale + (1 - startScale) * 0.52
      ).toFixed(4)})`,
      opacity: 1,
      borderRadius: "15px",
      offset: 0.38,
      easing: "cubic-bezier(0.16, 1, 0.3, 1)",
    },
    {
      transform: `translate(0px, 0px) scale(${endScale})`,
      opacity: 1,
      borderRadius: "14px",
      offset: 0.72,
      easing: "ease-out",
    },
    {
      transform: "translate(0px, 0px) scale(1)",
      opacity: 1,
      borderRadius: "14px",
      offset: 1,
    },
  ];

  const bodyEl = winEl.querySelector<HTMLElement>(".ps-win-body");
  const bodyAnim = bodyEl
    ? bodyEl.animate(
        [
          { opacity: 0, transform: "translateY(10px)" },
          { opacity: 1, transform: "translateY(0px)" },
        ],
        { duration: 340, delay: 70, easing: "cubic-bezier(0.22, 1, 0.36, 1)", fill: "both" },
      )
    : null;

  const animation = winEl.animate(frames, { duration: 430, easing: "linear" });

  let done = false;
  const cleanup = () => {
    if (done) return;
    done = true;
    openInFlight.delete(winId);
    try {
      bodyAnim?.cancel();
    } catch {
      /* ignore */
    }
    winEl.style.transformOrigin = "";
    winEl.style.willChange = "";
  };

  animation.onfinish = () => {
    cleanup();
    try {
      animation.cancel();
    } catch {
      /* ignore */
    }
  };
  animation.oncancel = cleanup;

  openInFlight.set(winId, () => {
    try {
      animation.cancel();
      bodyAnim?.cancel();
    } catch {
      /* ignore */
    }
    cleanup();
  });
}

/** Subtle pulse when user clicks "查看" on a window that is already open (brings attention without replaying open). */
export function playFocusPulse(winId: string): void {
  const winEl = findWindowEl(winId);
  if (!winEl || prefersReducedMotionNow() || typeof winEl.animate !== "function") return;
  winEl.style.transformOrigin = "50% 50%";
  const animation = winEl.animate(
    [
      { transform: "scale(1)" },
      { transform: "scale(0.985)", offset: 0.4 },
      { transform: "scale(1)" },
    ],
    { duration: 240, easing: "cubic-bezier(0.22, 1, 0.36, 1)" },
  );
  animation.onfinish = () => {
    winEl.style.transformOrigin = "";
  };
}
