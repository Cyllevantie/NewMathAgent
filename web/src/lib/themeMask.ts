/* Circular-mask theme reveal via the View Transitions API: the new theme expands from the click point over the old one.
   Uses a feathered radial-gradient mask (registered @property lengths for compositor interpolation) when supported,
   and falls back to an expanding clip-path circle otherwise. */

export interface ThemeOrigin {
  x: number;
  y: number;
}

interface ViewTransitionLike {
  ready: Promise<void>;
  finished: Promise<void>;
}

type DocWithViewTransition = Document & {
  startViewTransition?: (update: () => void) => ViewTransitionLike;
};

const MASK_CLASS = "theme-mask-active";
const SOFT_MASK_CLASS = "theme-mask-soft";

let activeRunId = 0;
let propertyRegistered = false;

function ensureMaskProperties(): boolean {
  if (propertyRegistered) return true;
  try {
    const css = CSS as unknown as { registerProperty?: (def: object) => void };
    if (typeof css.registerProperty !== "function") return false;
    css.registerProperty({
      name: "--theme-mask-p",
      syntax: "<number>",
      inherits: true,
      initialValue: "0",
    });
    propertyRegistered = true;
    return true;
  } catch {
    propertyRegistered = true;
    return true;
  }
}

function prefersReducedMotion(): boolean {
  try {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  } catch {
    return false;
  }
}

function clearMaskVars(root: HTMLElement): void {
  root.classList.remove(MASK_CLASS, SOFT_MASK_CLASS);
  root.style.removeProperty("--theme-mask-x");
  root.style.removeProperty("--theme-mask-y");
  root.style.removeProperty("--theme-mask-r");
  root.style.removeProperty("--theme-mask-dur");
}

/**
 * Reveals `apply` from a circle at `origin` (viewport coordinates) over the old theme.
 * - Old snapshot stays static underneath (animation: none, no cross-fade).
 * - New snapshot expands with a soft gradient edge band so hard color borders never strobe.
 * - Rapid clicks supersede the previous transition safely without clearing the new run's classes.
 */
export function runThemeMaskTransition(origin: ThemeOrigin | undefined, apply: () => void): boolean {
  const doc = document as DocWithViewTransition;
  if (typeof doc.startViewTransition !== "function" || prefersReducedMotion()) return false;

  const runId = ++activeRunId;
  const root = document.documentElement;
  const vw = window.innerWidth || 1;
  const vh = window.innerHeight || 1;
  const x = origin ? Math.max(0, Math.min(vw, origin.x)) : vw / 2;
  const y = origin ? Math.max(0, Math.min(vh, origin.y)) : vh / 2;
  const radius = Math.ceil(Math.hypot(Math.max(x, vw - x), Math.max(y, vh - y)));
  const durationMs = Math.round(Math.min(920, Math.max(780, 720 + (radius / Math.max(vw, vh)) * 180)));

  const soft = ensureMaskProperties();
  root.style.setProperty("--theme-mask-x", `${Math.round(x)}px`);
  root.style.setProperty("--theme-mask-y", `${Math.round(y)}px`);
  root.style.setProperty("--theme-mask-r", `${radius}px`);
  root.style.setProperty("--theme-mask-dur", `${durationMs}ms`);
  root.classList.add(MASK_CLASS);
  root.classList.toggle(SOFT_MASK_CLASS, soft);

  const cleanup = () => {
    if (runId === activeRunId) clearMaskVars(root);
  };

  try {
    const transition = doc.startViewTransition(() => {
      apply();
    });
    transition.finished.then(cleanup, cleanup);
    transition.ready.catch(() => undefined);
    return true;
  } catch {
    cleanup();
    return false;
  }
}
