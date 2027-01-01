import { useEffect, type RefObject } from "react";

/** A long text field scrolls horizontally on blur. Neither that scroll nor a
 * queued event from scrolling the trigger into view should dismiss its menu. */
export function useMenuDismiss(open: boolean, anchor: RefObject<HTMLElement>,
  menu: RefObject<HTMLElement>, setOpen: (value: boolean) => void) {
  useEffect(() => {
    const trigger = anchor.current;
    if (!open || !trigger) return;
    const start = trigger.getBoundingClientRect();
    const close = () => setOpen(false);
    const outside = (event: MouseEvent) => {
      const node = event.target as Node;
      if (!trigger.contains(node) && !menu.current?.contains(node)) close();
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      event.stopPropagation();
      close();
      if (menu.current?.contains(document.activeElement)) {
        const control = trigger.matches("button") ? trigger : trigger.querySelector("input, button");
        if (control instanceof HTMLElement) control.focus({ preventScroll: true });
      }
    };
    const moved = (event: Event) => {
      if (!(event.target instanceof Node) || !event.target.contains(trigger)) return;
      const rect = trigger.getBoundingClientRect();
      if (Math.abs(rect.top - start.top) + Math.abs(rect.left - start.left) > 1) close();
    };
    document.addEventListener("mousedown", outside);
    window.addEventListener("keydown", escape, true);
    window.addEventListener("resize", close);
    window.addEventListener("scroll", moved, true);
    return () => {
      document.removeEventListener("mousedown", outside);
      window.removeEventListener("keydown", escape, true);
      window.removeEventListener("resize", close);
      window.removeEventListener("scroll", moved, true);
    };
  }, [open, anchor, menu, setOpen]);
}
