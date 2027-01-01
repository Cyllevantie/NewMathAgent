/* Reusable draggable and resizable floating window chrome without unmount flash across view updates. */

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { hasActiveModal } from "../../hooks/useModalA11y";
import { Icon } from "../common/Icon";

interface FloatingWindowFrameProps {
  winType: "viewer" | "panel";
  winId: string;
  icon?: React.ReactNode;
  title: string;
  x: number;
  y: number;
  w: number;
  h: number;
  z: number;
  flash?: boolean;
  onFocus: () => void;
  onRectCommit: (rect: { x?: number; y?: number; w?: number; h?: number }) => void;
  onMinimize?: () => void;
  onClose: () => void;
  children: React.ReactNode;
}

export function FloatingWindowFrame({
  winType,
  winId,
  icon,
  title,
  x: requestedX,
  y: requestedY,
  w: requestedW,
  h: requestedH,
  z,
  flash = false,
  onFocus,
  onRectCommit,
  onMinimize,
  onClose,
  children,
}: FloatingWindowFrameProps) {
  const winRef = useRef<HTMLDivElement>(null);
  const [viewport, setViewport] = useState(() => ({ width: window.innerWidth, height: window.innerHeight }));
  const w = Math.max(1, Math.min(requestedW, viewport.width - 16));
  const h = Math.max(1, Math.min(requestedH, viewport.height - 16));
  const x = Math.max(8, Math.min(requestedX, viewport.width - w - 8));
  const y = Math.max(8, Math.min(requestedY, viewport.height - h - 8));

  useLayoutEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const root = winRef.current;
    const frame = requestAnimationFrame(() => {
      if (!hasActiveModal()) root?.focus({ preventScroll: true });
    });
    const resize = () => setViewport({ width: window.innerWidth, height: window.innerHeight });
    window.addEventListener("resize", resize);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
      if (root?.contains(document.activeElement) && previous?.isConnected) previous.focus({ preventScroll: true });
    };
  }, []);

  const dragRef = useRef<{ startX: number; startY: number; origX: number; origY: number; curX: number; curY: number } | null>(null);
  const resizeRef = useRef<{ pointerId: number; startX: number; startY: number; origW: number; origH: number; curW: number; curH: number } | null>(null);
  const onRectCommitRef = useRef(onRectCommit);
  onRectCommitRef.current = onRectCommit;

  const dragCleanupRef = useRef<(() => void) | null>(null);
  useEffect(() => {
    return () => {
      dragCleanupRef.current?.();
      dragCleanupRef.current = null;
    };
  }, []);

  const startWindowDrag = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0 || (e.target as HTMLElement).closest("button")) return;
    e.preventDefault();
    onFocus();
    dragCleanupRef.current?.();
    const headerEl = e.currentTarget;
    try {
      headerEl.setPointerCapture(e.pointerId);
    } catch {
      /* ignore capture failure */
    }
    const releaseHeaderCapture = () => {
      try {
        if (headerEl.hasPointerCapture(e.pointerId)) headerEl.releasePointerCapture(e.pointerId);
      } catch {
        /* ignore */
      }
    };
    dragRef.current = { startX: e.clientX, startY: e.clientY, origX: x, origY: y, curX: x, curY: y };
    const el = winRef.current;
    el?.classList.add("is-dragging");

    /* rAF-throttled drag: pointermove only records the latest target position, one style write per frame. */
    let raf = 0;
    let frame = false;
    const flush = () => {
      if (!frame) return;
      frame = false;
      raf = 0;
      const d = dragRef.current;
      if (!d || !el) return;
      el.style.left = `${d.curX}px`;
      el.style.top = `${d.curY}px`;
    };
    const onMove = (ev: PointerEvent) => {
      const d = dragRef.current;
      if (!d) return;
      d.curX = Math.max(8, Math.min(window.innerWidth - w - 8, d.origX + (ev.clientX - d.startX)));
      d.curY = Math.max(8, Math.min(window.innerHeight - h - 8, d.origY + (ev.clientY - d.startY)));
      if (!frame) {
        frame = true;
        raf = requestAnimationFrame(flush);
      }
    };

    const cleanup = () => {
      if (raf) cancelAnimationFrame(raf);
      raf = 0;
      frame = false;
      el?.classList.remove("is-dragging");
      releaseHeaderCapture();
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", finish);
      window.removeEventListener("pointercancel", finish);
      dragCleanupRef.current = null;
    };

    const finish = () => {
      const d = dragRef.current;
      if (d && el) {
        flush();
        el.style.left = `${d.curX}px`;
        el.style.top = `${d.curY}px`;
      }
      cleanup();
      dragRef.current = null;
      if (d) {
        onRectCommitRef.current({ x: d.curX, y: d.curY });
      }
    };

    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", finish);
    window.addEventListener("pointercancel", finish);
    dragCleanupRef.current = cleanup;
  };

  /* Resize only from the explicit bottom-right grip so the header is always move-only. */
  const startWindowResize = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    onFocus();
    const el = winRef.current;
    if (!el) return;
    const origW = el.offsetWidth;
    const origH = el.offsetHeight;
    resizeRef.current = {
      pointerId: e.pointerId,
      startX: e.clientX,
      startY: e.clientY,
      origW,
      origH,
      curW: origW,
      curH: origH,
    };
    e.currentTarget.setPointerCapture(e.pointerId);
  };

  const resizeRafRef = useRef<number | null>(null);
  const moveWindowResize = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = resizeRef.current;
    const el = winRef.current;
    if (!d || !el || d.pointerId !== e.pointerId) return;
    const maxW = Math.max(1, window.innerWidth - x - 8);
    const maxH = Math.max(1, window.innerHeight - y - 8);
    d.curW = Math.round(Math.min(maxW, Math.max(260, d.origW + (e.clientX - d.startX))));
    d.curH = Math.round(Math.min(maxH, Math.max(180, d.origH + (e.clientY - d.startY))));
    if (resizeRafRef.current !== null) return;
    resizeRafRef.current = requestAnimationFrame(() => {
      resizeRafRef.current = null;
      const cur = resizeRef.current;
      const frameEl = winRef.current;
      if (!cur || !frameEl) return;
      frameEl.style.width = `${cur.curW}px`;
      frameEl.style.height = `${cur.curH}px`;
    });
  };

  const endWindowResize = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = resizeRef.current;
    if (!d || d.pointerId !== e.pointerId) return;
    if (resizeRafRef.current !== null) {
      cancelAnimationFrame(resizeRafRef.current);
      resizeRafRef.current = null;
    }
    const el = winRef.current;
    if (el) {
      el.style.width = `${d.curW}px`;
      el.style.height = `${d.curH}px`;
    }
    resizeRef.current = null;
    if (e.currentTarget.hasPointerCapture(e.pointerId)) {
      e.currentTarget.releasePointerCapture(e.pointerId);
    }
    onRectCommitRef.current({ w: d.curW, h: d.curH });
  };

  return (
    <div
      ref={winRef}
      className={`ps-win${flash ? " win-flash" : ""}`}
      data-win-type={winType}
      data-win-id={winId}
      style={{ left: x, top: y, width: w, height: h, zIndex: z }}
      role="dialog"
      tabIndex={-1}
      aria-label={title}
      onKeyDown={(e) => {
        if (e.key === "Escape" && !hasActiveModal()) {
          e.stopPropagation();
          onClose();
        }
      }}
      onPointerDown={() => onFocus()}
    >
      <div className="ps-win-head" onPointerDown={startWindowDrag}>
        <div className="ps-win-title">
          {icon && <span>{icon}</span>}
          <span className="truncate">{title}</span>
        </div>
        <div className="ps-win-actions">
          {onMinimize && (
            <button
              type="button"
              className="ps-win-btn"
              aria-label={`缩小窗口：${title}`}
              title="缩小"
              onClick={(e) => {
                e.stopPropagation();
                onMinimize();
              }}
            >
              —
            </button>
          )}
          <button
            type="button"
            className="ps-win-btn close"
            aria-label={`关闭窗口：${title}`}
            title="关闭"
            onClick={(e) => {
              e.stopPropagation();
              onClose();
            }}
          >
            <Icon name="x" size={12} />
          </button>
        </div>
      </div>
      <div className="ps-win-body">{children}</div>
      <div
        className="ps-win-resize"
        title="拖拽调整窗口大小"
        onPointerDown={startWindowResize}
        onPointerMove={moveWindowResize}
        onPointerUp={endWindowResize}
        onPointerCancel={endWindowResize}
      />
    </div>
  );
}
