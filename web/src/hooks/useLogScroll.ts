import { useCallback, useLayoutEffect, useRef, useState } from "react";
import type { StageLogEntry } from "../types/studio";
import { glideToBottom } from "../lib/scrollGlide";
import { useRememberedScroll } from "./useRememberedScroll";

/** Follow the tail only while the user is already there. Handle capped rolling lists. */
export function useLogScroll(key: string, logs: StageLogEntry[], ready: boolean) {
  const ref = useRef<HTMLDivElement>(null);
  const follow = useRef(true);
  const glideRef = useRef<(() => void) | null>(null);
  const gliding = useRef(false);
  const [atBottom, setAtBottom] = useState(true);
  const { restoring } = useRememberedScroll(ref, key, ready, (pinned) => {
    follow.current = pinned;
    setAtBottom(pinned);
  });

  useLayoutEffect(() => {
    const box = ref.current;
    if (!box) return;
    const update = () => {
      if (gliding.current || restoring.current) return;
      const next = box.scrollHeight - box.scrollTop - box.clientHeight < 28;
      follow.current = next;
      setAtBottom(next);
    };
    const cancelUserGlide = () => {
      if (!gliding.current) return;
      glideRef.current?.();
      glideRef.current = null;
      gliding.current = false;
      follow.current = false;
      setAtBottom(false);
    };
    box.addEventListener("scroll", update, { passive: true });
    box.addEventListener("wheel", cancelUserGlide, { passive: true });
    box.addEventListener("touchstart", cancelUserGlide, { passive: true });
    return () => {
      box.removeEventListener("scroll", update);
      box.removeEventListener("wheel", cancelUserGlide);
      box.removeEventListener("touchstart", cancelUserGlide);
      glideRef.current?.();
      glideRef.current = null;
      gliding.current = false;
    };
  }, [key, restoring]);

  const last = logs[logs.length - 1];
  useLayoutEffect(() => {
    const box = ref.current;
    if (box && follow.current && !gliding.current) box.scrollTop = box.scrollHeight;
  }, [key, logs.length, last?.seq, last?.ts, last?.text]);

  /* Mount/stage jumps stay instant; only the explicit “back to latest” pill glides. */
  const scrollToBottom = useCallback(() => {
    const box = ref.current;
    if (!box) return;
    glideRef.current?.();
    follow.current = true;
    gliding.current = true;
    setAtBottom(true);
    glideRef.current = glideToBottom(box, () => {
      glideRef.current = null;
      gliding.current = false;
      follow.current = true;
      setAtBottom(true);
    });
  }, []);

  /* Growing content may only pull the viewport when the user is already following the tail. */
  const nudgeToBottom = useCallback(() => {
    const box = ref.current;
    if (box && follow.current && !gliding.current) box.scrollTop = box.scrollHeight;
  }, []);

  return { ref, atBottom, scrollToBottom, nudgeToBottom };
}
