import { useCallback, useLayoutEffect, useRef, useState } from "react";
import { glideToBottom } from "../lib/scrollGlide";
import { useRememberedScroll } from "./useRememberedScroll";

const TAIL_DISTANCE = 20;

function isNearLatest(viewport: HTMLElement): boolean {
  return viewport.scrollHeight - viewport.clientHeight - Math.max(0, viewport.scrollTop) <= TAIL_DISTANCE;
}

export function useChatScroll(key: string, ready: boolean) {
  const viewportRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const following = useRef(true);
  const gliding = useRef(false);
  const glideCancel = useRef<(() => void) | null>(null);
  const [canJump, setCanJump] = useState(false);

  const updateButton = useCallback(() => {
    const viewport = viewportRef.current;
    if (viewport) setCanJump(!gliding.current && !isNearLatest(viewport));
  }, []);
  const { restoring, cancelRestore } = useRememberedScroll(viewportRef, key, ready, (pinned) => {
    following.current = pinned;
    updateButton();
  });

  const stopGlide = useCallback(() => {
    glideCancel.current?.();
    glideCancel.current = null;
    gliding.current = false;
  }, []);

  const pauseFollowing = useCallback(() => {
    stopGlide();
    cancelRestore();
    following.current = false;
    updateButton();
  }, [cancelRestore, stopGlide, updateButton]);

  const jumpToLatest = useCallback((animate = true) => {
    const viewport = viewportRef.current;
    if (!viewport) return;
    stopGlide();
    cancelRestore();
    following.current = true;
    setCanJump(false);
    if (!animate) {
      viewport.scrollTop = viewport.scrollHeight;
      return;
    }
    gliding.current = true;
    const cancel = glideToBottom(viewport, () => {
      stopGlide();
      updateButton();
    });
    if (gliding.current) glideCancel.current = cancel;
  }, [cancelRestore, stopGlide, updateButton]);

  useLayoutEffect(() => {
    const viewport = viewportRef.current;
    const content = contentRef.current;
    if (!viewport || !content) return;

    const onScroll = () => {
      if (!gliding.current && !restoring.current) following.current = isNearLatest(viewport);
      updateButton();
    };
    const onResize = () => {
      if (following.current && !gliding.current && !restoring.current) viewport.scrollTop = viewport.scrollHeight;
      updateButton();
    };
    const onWheel = (event: WheelEvent) => {
      if (gliding.current || (event.deltaY < 0 && viewport.scrollHeight > viewport.clientHeight)) pauseFollowing();
    };
    const onPointerDown = () => {
      if (gliding.current) pauseFollowing();
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.target === viewport && ["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", " "].includes(event.key)) {
        if (gliding.current || viewport.scrollHeight > viewport.clientHeight) pauseFollowing();
      }
    };
    const resize = new ResizeObserver(onResize);
    resize.observe(viewport);
    resize.observe(content);
    onResize();
    viewport.addEventListener("scroll", onScroll, { passive: true });
    viewport.addEventListener("wheel", onWheel, { passive: true });
    viewport.addEventListener("pointerdown", onPointerDown);
    viewport.addEventListener("touchstart", onPointerDown, { passive: true });
    viewport.addEventListener("keydown", onKeyDown);
    return () => {
      resize.disconnect();
      stopGlide();
      viewport.removeEventListener("scroll", onScroll);
      viewport.removeEventListener("wheel", onWheel);
      viewport.removeEventListener("pointerdown", onPointerDown);
      viewport.removeEventListener("touchstart", onPointerDown);
      viewport.removeEventListener("keydown", onKeyDown);
    };
  }, [key, pauseFollowing, restoring, stopGlide, updateButton]);

  return { viewportRef, contentRef, canJump, jumpToLatest, pauseFollowing };
}
