/* Pointer-based horizontal splitter resize hook supporting smooth dragging and double-click reset. */

import { useCallback, useEffect, useRef, useState } from "react";

interface UseSplitterResizeOptions {
  currentWidth: number;
  minWidth: number;
  maxWidth: () => number;
  defaultWidth: number;
  onChange: (nextWidth: number, persist: boolean) => void;
}

export function useSplitterResize({
  currentWidth,
  minWidth,
  maxWidth,
  defaultWidth,
  onChange,
}: UseSplitterResizeOptions) {
  const [dragging, setDragging] = useState(false);
  const dragRef = useRef<{ startX: number; startW: number; latestW: number } | null>(null);
  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;
  const maxWidthRef = useRef(maxWidth);
  maxWidthRef.current = maxWidth;

  const onPointerDown = useCallback(
    (e: React.PointerEvent<HTMLDivElement>) => {
      if (e.button !== 0 || !e.isPrimary) return;
      e.preventDefault();
      try {
        (e.currentTarget as HTMLDivElement).setPointerCapture(e.pointerId);
      } catch {
        /* ignore */
      }
      dragRef.current = { startX: e.clientX, startW: currentWidth, latestW: currentWidth };
      setDragging(true);
      document.body.classList.add("is-resizing-split");
    },
    [currentWidth],
  );

  const onDoubleClick = useCallback(() => {
    onChangeRef.current(defaultWidth, true);
  }, [defaultWidth]);

  useEffect(() => {
    if (!dragging) return;
    const onMove = (e: PointerEvent) => {
      const d = dragRef.current;
      if (!d) return;
      const upper = Math.max(minWidth + 40, maxWidthRef.current());
      const nextW = Math.max(minWidth, Math.min(upper, Math.round(d.startW + (e.clientX - d.startX))));
      d.latestW = nextW;
      onChangeRef.current(nextW, false);
    };
    const onUp = () => {
      const d = dragRef.current;
      dragRef.current = null;
      setDragging(false);
      document.body.classList.remove("is-resizing-split");
      if (d) onChangeRef.current(d.latestW, true);
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    const onWindowBlur = () => { if (dragRef.current) onUp(); };
    window.addEventListener("pointercancel", onUp);
    window.addEventListener("blur", onWindowBlur);
    return () => {
      window.removeEventListener("blur", onWindowBlur);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      document.body.classList.remove("is-resizing-split");
    };
  }, [dragging, minWidth]);

  return { dragging, onPointerDown, onDoubleClick };
}
