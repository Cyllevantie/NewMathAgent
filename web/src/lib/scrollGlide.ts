/** Fast eased glide to the bottom, used only by the “back to latest” pills.
    Live-tail following and mount jumps stay instant on purpose. */
export function glideToBottom(el: HTMLElement, onDone?: () => void): () => void {
  const start = el.scrollTop;
  const bottom = () => el.scrollHeight - el.clientHeight;
  const distance = Math.max(0, bottom() - start);
  if (typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    el.scrollTop = bottom();
    onDone?.();
    return () => {};
  }
  /* Long logs still finish fast, but get a few more frames so the motion reads as a slide. */
  const duration = Math.min(400, Math.max(220, 160 + distance * 0.004));
  let raf = 0;
  let cancelled = false;
  const t0 = performance.now();
  const step = (now: number) => {
    if (cancelled) return;
    if (distance < 2) {
      el.scrollTop = bottom();
      onDone?.();
      return;
    }
    const progress = Math.min(1, (now - t0) / duration);
    if (progress >= 1) {
      el.scrollTop = bottom();
      onDone?.();
      return;
    }
    const eased = 1 - Math.pow(1 - progress, 3);
    el.scrollTop = start + (bottom() - start) * eased;
    raf = requestAnimationFrame(step);
  };
  raf = requestAnimationFrame(step);
  return () => {
    cancelled = true;
    cancelAnimationFrame(raf);
  };
}
