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
  const onRectCommitRef = useRef(onRectCommit);
  onRectCommitRef.current = onRectCommit;
  const sizeRef = useRef({ w, h });
  sizeRef.current = { w, h };

  /* Observe native CSS resize without polling layout on every global click. */
  useEffect(() => {
    const el = winRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    let timer: number | null = null;
    const ro = new ResizeObserver(() => {
      if (dragRef.current) return;
      if (timer !== null) window.clearTimeout(timer);
      timer = window.setTimeout(() => {
        timer = null;
        const curW = el.offsetWidth;
        const curH = el.offsetHeight;
        if (Math.abs(curW - sizeRef.current.w) > 2 || Math.abs(curH - sizeRef.current.h) > 2) {
          onRectCommitRef.current({ w: curW, h: curH });
        }
      }, 120);
    });
    ro.observe(el);
    return () => {
      if (timer !== null) window.clearTimeout(timer);
      ro.disconnect();
    };
  }, []);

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
    dragCleanupRef.current?.();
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

  return (
    <div
      ref={winRef}
      className={`ps-win${flash ? " win-flash" : ""}`}
      data-win-type={winType}
      data-win-id={winId}
      style={{ left: x, top: y, width: w, height: h, zIndex: z }}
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
    </div>
  );
}
