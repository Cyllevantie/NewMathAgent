import { useCallback, useLayoutEffect, useRef, type RefObject } from "react";
import { readSessionUi, writeSessionUi } from "./useSessionUi";

type Position = number | "bottom" | null;
const validPosition = (v: unknown) => v === "bottom" || (typeof v === "number" && Number.isFinite(v) && v >= 0);

/** Wait for async rows to arrive before restoring a saved reading position. */
export function useRememberedScroll(
  ref: RefObject<HTMLElement>,
  key: string,
  ready: boolean,
  onRestore?: (atBottom: boolean) => void,
) {
  const restoring = useRef(false);
  const finishCurrentRestore = useRef<(() => void) | null>(null);
  const cancelRestore = useCallback(() => finishCurrentRestore.current?.(), []);
  const restoreCallback = useRef(onRestore);
  restoreCallback.current = onRestore;

  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (!ready) {
      const initialTop = el.scrollTop;
      let interacted = false;
      const rememberWhileLoading = () => {
        const top = el.scrollTop;
        if (!interacted || top === initialTop) return;
        writeSessionUi(key, top);
        restoreCallback.current?.(false);
      };
      const startInteraction = () => {
        interacted = true;
        rememberWhileLoading();
      };
      el.addEventListener("scroll", rememberWhileLoading, { passive: true });
      el.addEventListener("pointerdown", startInteraction);
      el.addEventListener("wheel", startInteraction, { passive: true });
      el.addEventListener("touchstart", startInteraction, { passive: true });
      el.addEventListener("keydown", startInteraction);
      return () => {
        rememberWhileLoading();
        el.removeEventListener("scroll", rememberWhileLoading);
        el.removeEventListener("pointerdown", startInteraction);
        el.removeEventListener("wheel", startInteraction);
        el.removeEventListener("touchstart", startInteraction);
        el.removeEventListener("keydown", startInteraction);
      };
    }
    const follow = Boolean(restoreCallback.current);
    const saved = readSessionUi<Position>(key, null, validPosition);
    let lastSaved = saved;
    let observer: MutationObserver | undefined;
    let resize: ResizeObserver | undefined;
    const finishRestore = () => {
      restoring.current = false;
      observer?.disconnect();
      resize?.disconnect();
      el.removeEventListener("load", restore, true);
    };
    finishCurrentRestore.current = finishRestore;
    const restore = () => {
      if (saved === "bottom" || (saved === null && follow)) {
        el.scrollTop = el.scrollHeight;
        restoreCallback.current?.(true);
        finishRestore();
        return;
      }
      el.scrollTop = saved ?? 0;
      restoreCallback.current?.(false);
      if (saved === null || el.scrollTop >= saved - 1) finishRestore();
    };
    const remember = () => {
      if (restoring.current) return;
      const atBottom = el.scrollHeight - el.clientHeight - el.scrollTop <= 1;
      const position = follow && atBottom ? "bottom" : Math.max(0, el.scrollTop);
      if (position === lastSaved) return;
      lastSaved = position;
      writeSessionUi(key, position);
    };
    restoring.current = typeof saved === "number";
    restore();
    if (restoring.current) {
      observer = new MutationObserver(restore);
      observer.observe(el, { childList: true, subtree: true });
      resize = new ResizeObserver(restore);
      resize.observe(el);
      el.addEventListener("load", restore, true);
    }
    el.addEventListener("scroll", remember, { passive: true });
    el.addEventListener("wheel", finishRestore, { passive: true });
    el.addEventListener("touchstart", finishRestore, { passive: true });
    el.addEventListener("pointerdown", finishRestore);
    el.addEventListener("keydown", finishRestore);
    return () => {
      finishRestore();
      finishCurrentRestore.current = null;
      el.removeEventListener("scroll", remember);
      el.removeEventListener("wheel", finishRestore);
      el.removeEventListener("touchstart", finishRestore);
      el.removeEventListener("pointerdown", finishRestore);
      el.removeEventListener("keydown", finishRestore);
    };
  }, [ref, key, ready]);

  return { restoring, cancelRestore };
}
