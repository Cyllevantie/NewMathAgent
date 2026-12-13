/* Reusable draggable and resizable floating window chrome without unmount flash across view updates. */

import { useEffect, useRef } from "react";

interface FloatingWindowFrameProps {
  winType: "viewer" | "panel";
  winId: string;
  icon?: string;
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

  useEffect(() => {
    const onMove = (e: PointerEvent) => {
      const d = dragRef.current;
      const el = winRef.current;
      if (!d || !el) return;
      const nx = Math.max(8, Math.min(window.innerWidth - 120, d.origX + (e.clientX - d.startX)));
      const ny = Math.max(8, Math.min(window.innerHeight - 60, d.origY + (e.clientY - d.startY)));
      d.curX = nx;
      d.curY = ny;
      el.style.left = `${nx}px`;
      el.style.top = `${ny}px`;
    };

    const onUp = () => {
      const el = winRef.current;
      if (dragRef.current) {
        const d = dragRef.current;
        dragRef.current = null;
        onRectCommitRef.current({
          x: d.curX,
          y: d.curY,
          w: el ? el.offsetWidth : undefined,
          h: el ? el.offsetHeight : undefined,
        });
      } else if (el) {
        const curW = el.offsetWidth;
        const curH = el.offsetHeight;
        if (Math.abs(curW - w) > 2 || Math.abs(curH - h) > 2) {
          onRectCommitRef.current({ w: curW, h: curH });
        }
      }
    };

    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    return () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
  }, [w, h]);

  return (
    <div
      ref={winRef}
      className={`ps-win${flash ? " win-flash" : ""}`}
      data-win-type={winType}
      data-win-id={winId}
      style={{ left: x, top: y, width: w, height: h, zIndex: z }}
      onPointerDown={() => onFocus()}
    >
      <div
        className="ps-win-head"
        onPointerDown={(e) => {
          if (e.button !== 0 || (e.target as HTMLElement).closest("button")) return;
          e.preventDefault();
          dragRef.current = { startX: e.clientX, startY: e.clientY, origX: x, origY: y, curX: x, curY: y };
        }}
      >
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
            ✕
          </button>
        </div>
      </div>
      <div className="ps-win-body">{children}</div>
    </div>
  );
}
