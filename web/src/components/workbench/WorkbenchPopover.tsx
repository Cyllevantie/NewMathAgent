import { useEffect, useId, useLayoutEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { Icon } from "../common/Icon";

interface Placement {
  side: "above" | "below";
  left: number;
  edge: number;
  width: number;
  maxHeight: number;
}

interface WorkbenchPopoverProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  trigger: ReactNode;
  triggerClassName: string;
  title: string;
  label?: string;
  panelClassName: string;
  maxWidth?: number;
  maxHeight?: number;
  children: ReactNode;
}

export function WorkbenchPopover({
  open, onOpenChange, trigger, triggerClassName, title, label = title,
  panelClassName, maxWidth = 410, maxHeight = 340, children,
}: WorkbenchPopoverProps) {
  const [placement, setPlacement] = useState<Placement | null>(null);
  const anchorRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLElement>(null);
  const focusPanel = useRef(false);
  const id = useId();
  const shown = open && Boolean(placement);

  useLayoutEffect(() => {
    const anchor = anchorRef.current;
    if (!open || !anchor) return;
    const boundary = anchor.closest(".aside-body, .stage-ribbon-wrap");
    const viewport = window.visualViewport;
    let frame = 0;
    const position = () => {
      const rect = anchor.getBoundingClientRect();
      const clip = boundary?.getBoundingClientRect();
      const margin = 8;
      const left = viewport?.offsetLeft ?? 0;
      const top = viewport?.offsetTop ?? 0;
      const right = left + (viewport?.width ?? document.documentElement.clientWidth);
      const bottom = top + (viewport?.height ?? window.innerHeight);
      const paneLeft = Math.max(left, clip?.left ?? left);
      const paneRight = Math.min(right, clip?.right ?? right);
      const width = Math.min(maxWidth, paneRight - paneLeft - margin * 2);
      if (width <= 0 || rect.bottom <= Math.max(top, clip?.top ?? top) || rect.top >= Math.min(bottom, clip?.bottom ?? bottom)) {
        setPlacement(null);
        return;
      }
      const above = rect.top - top - margin * 2;
      const below = bottom - rect.bottom - margin * 2;
      const side = below >= 220 || below >= above ? "below" : "above";
      const next: Placement = {
        side,
        left: Math.round(Math.max(paneLeft + margin, Math.min(rect.left, paneRight - width - margin))),
        edge: Math.round(side === "below" ? rect.bottom + margin : window.innerHeight - rect.top + margin),
        width: Math.round(width),
        maxHeight: Math.round(Math.min(maxHeight, Math.max(0, side === "below" ? below : above))),
      };
      setPlacement((prev) => prev?.side === next.side && prev.edge === next.edge && prev.left === next.left &&
        prev.width === next.width && prev.maxHeight === next.maxHeight ? prev : next);
    };
    const schedule = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(position);
    };
    position();
    const resize = new ResizeObserver(schedule);
    resize.observe(anchor);
    if (boundary) resize.observe(boundary);
    window.addEventListener("scroll", schedule, true);
    window.addEventListener("resize", schedule);
    viewport?.addEventListener("resize", schedule);
    viewport?.addEventListener("scroll", schedule);
    return () => {
      cancelAnimationFrame(frame);
      resize.disconnect();
      window.removeEventListener("scroll", schedule, true);
      window.removeEventListener("resize", schedule);
      viewport?.removeEventListener("resize", schedule);
      viewport?.removeEventListener("scroll", schedule);
    };
  }, [open, maxWidth, maxHeight]);

  useLayoutEffect(() => {
    const panel = panelRef.current;
    if (!panel) return;
    panel.inert = !shown;
    if (shown && focusPanel.current) {
      panel.focus({ preventScroll: true });
      focusPanel.current = false;
    }
  }, [shown]);

  useEffect(() => {
    if (!open) return;
    const dismiss = (event: PointerEvent) => {
      const target = event.target;
      if (target instanceof Node && !anchorRef.current?.contains(target) && !panelRef.current?.contains(target)) {
        onOpenChange(false);
      }
    };
    document.addEventListener("pointerdown", dismiss, true);
    return () => document.removeEventListener("pointerdown", dismiss, true);
  }, [open, onOpenChange]);

  const close = () => {
    focusPanel.current = false;
    onOpenChange(false);
    anchorRef.current?.focus({ preventScroll: true });
  };
  const escape = (event: KeyboardEvent) => {
    if (open && event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close();
    }
  };

  return (
    <>
      <button
        ref={anchorRef}
        type="button"
        className={triggerClassName + (open ? " is-open" : "")}
        aria-controls={id}
        aria-expanded={open}
        onClick={(event) => {
          focusPanel.current = !open && event.detail === 0;
          onOpenChange(!open);
        }}
        onKeyDown={escape}
      >
        {trigger}
      </button>
      {createPortal(
        <section
          ref={panelRef}
          className={"workbench-popover " + panelClassName}
          id={id}
          data-open={shown}
          data-side={placement?.side}
          aria-label={label}
          aria-hidden={!shown}
          tabIndex={-1}
          onKeyDown={escape}
          style={placement ? {
            left: placement.left, width: placement.width, maxHeight: placement.maxHeight,
            [placement.side === "below" ? "top" : "bottom"]: placement.edge,
          } : undefined}
        >
          <header className="workbench-popover-head">
            <strong>{title}</strong>
            <button type="button" className="btn btn-ghost btn-xs" aria-label={"收起" + title} onClick={close}>
              <Icon name="x" size={13} />
            </button>
          </header>
          <div className="workbench-popover-body">
            {(open || placement) && children}
          </div>
        </section>, document.body,
      )}
    </>
  );
}
