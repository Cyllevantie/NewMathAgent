/* Reusable draggable and resizable floating window chrome without unmount flash across view updates. */

import { useEffect, useRef } from "react";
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
  x,
  y,
  w,
  h,
  z,
  flash = false,
  onFocus,
  onRectCommit,
  onMinimize,
  onClose,
  children,
}: FloatingWindowFrameProps) {
  const winRef = useRef<HTMLDivElement>(null);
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

    const onMove = (ev: PointerEvent) => {
      const d = dragRef.current;
      const el = winRef.current;
      if (!d || !el) return;
      const nx = Math.max(8, Math.min(window.innerWidth - 120, d.origX + (ev.clientX - d.startX)));
      const ny = Math.max(8, Math.min(window.innerHeight - 60, d.origY + (ev.clientY - d.startY)));
      d.curX = nx;
      d.curY = ny;
      el.style.left = `${nx}px`;
      el.style.top = `${ny}px`;
    };

    const cleanup = () => {
      releaseHeaderCapture();
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", finish);
      window.removeEventListener("pointercancel", finish);
      dragCleanupRef.current = null;
    };

    const finish = () => {
      cleanup();
      const d = dragRef.current;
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

  const moveWindowResize = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = resizeRef.current;
    const el = winRef.current;
    if (!d || !el || d.pointerId !== e.pointerId) return;
    const maxW = Math.min(window.innerWidth * 0.92, Math.max(340, window.innerWidth - x - 8));
    const maxH = Math.min(window.innerHeight * 0.88, Math.max(240, window.innerHeight - y - 8));
    const nw = Math.round(Math.max(340, Math.min(maxW, d.origW + (e.clientX - d.startX))));
    const nh = Math.round(Math.max(240, Math.min(maxH, d.origH + (e.clientY - d.startY))));
    d.curW = nw;
    d.curH = nh;
    el.style.width = `${nw}px`;
    el.style.height = `${nh}px`;
  };

  const endWindowResize = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = resizeRef.current;
    if (!d || d.pointerId !== e.pointerId) return;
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
      aria-label={title}
      onKeyDown={(e) => {
        if (e.key === "Escape" && !document.querySelector(".modal-backdrop[role='dialog']")) {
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
