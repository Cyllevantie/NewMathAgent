/* Shared modal accessibility behavior: initial focus, focus restoration, Escape handling (nested popovers first), and Tab focus trap. */

import { useEffect, useRef } from "react";

const FOCUSABLE_SELECTOR =
  'button:not([disabled]), [href], input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

const openModals: HTMLElement[] = [];

export function hasActiveModal(): boolean {
  return openModals.length > 0 || (typeof document !== "undefined" && Boolean(document.querySelector("dialog[open]")));
}

/** Returns true when an inner floating menu/popover is open so Escape closes it instead of the dialog. */
export function hasOpenInnerOverlay(): boolean {
  const selectors = [
    ".styled-select-menu",
    ".model-combo-menu",
    ".popover",
    ".text-revise-popover",
    ".wb-smart-pop.open",
    ".wb-export-menu.open",
    ".wb-pal-popover.open",
  ];
  for (const sel of selectors) {
    const nodes = document.querySelectorAll(sel);
    for (const node of Array.from(nodes)) {
      const el = node as HTMLElement;
      if (el.getClientRects().length > 0 && el.getAttribute("aria-hidden") !== "true") return true;
    }
  }
  return false;
}

export function useModalA11y(
  open: boolean,
  onClose: () => void,
  options: { closeOnEscape?: boolean } = {},
) {
  const containerRef = useRef<HTMLDivElement>(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;
  const optionsRef = useRef(options);
  optionsRef.current = options;

  useEffect(() => {
    if (!open) return;
    const root = containerRef.current;
    if (!root) return;
    const previousActive = document.activeElement as HTMLElement | null;
    openModals.push(root);
    const raf = window.requestAnimationFrame(() => {
      if (openModals[openModals.length - 1] !== root) return;
      const first = Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR))
        .find((element) => element.getClientRects().length > 0);
      if (first) first.focus();
      else root.focus();
    });

    const onKeyDown = (e: KeyboardEvent) => {
      if (openModals[openModals.length - 1] !== root || e.defaultPrevented) return;
      if (e.key === "Escape" && optionsRef.current.closeOnEscape !== false) {
        if (hasOpenInnerOverlay()) return;
        e.preventDefault();
        e.stopImmediatePropagation();
        onCloseRef.current();
        return;
      }
      if (e.key !== "Tab") return;
      const focusables = Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
        (el) => el.getClientRects().length > 0,
      );
      if (focusables.length === 0) {
        e.preventDefault();
        root.focus();
        return;
      }
      const firstEl = focusables[0];
      const lastEl = focusables[focusables.length - 1];
      if (e.shiftKey && (document.activeElement === firstEl || !root.contains(document.activeElement))) {
        e.preventDefault();
        lastEl.focus();
      } else if (!e.shiftKey && (document.activeElement === lastEl || !root.contains(document.activeElement))) {
        e.preventDefault();
        firstEl.focus();
      }
    };

    document.addEventListener("keydown", onKeyDown);
    return () => {
      window.cancelAnimationFrame(raf);
      document.removeEventListener("keydown", onKeyDown);
      const index = openModals.indexOf(root);
      const wasTop = index === openModals.length - 1;
      if (index >= 0) openModals.splice(index, 1);
      if (wasTop && previousActive?.isConnected && previousActive.getClientRects().length) {
        previousActive.focus();
      }
    };
  }, [open]);

  return containerRef;
}
