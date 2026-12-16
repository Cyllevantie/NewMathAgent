import { useLayoutEffect, useRef } from "react";
import type { StageLogEntry } from "../types/studio";

/** Follow the tail only while the user is already there. Handle capped rolling lists. */
export function useLogScroll(key: string, logs: StageLogEntry[]) {
  const ref = useRef<HTMLDivElement>(null);
  const follow = useRef(true);
  useLayoutEffect(() => {
    const box = ref.current;
    if (!box) return;
    follow.current = true;
    const update = () => { follow.current = box.scrollHeight - box.scrollTop - box.clientHeight < 28; };
    box.addEventListener("scroll", update, { passive: true });
    return () => box.removeEventListener("scroll", update);
  }, [key]);
  const last = logs[logs.length - 1];
  useLayoutEffect(() => {
    const box = ref.current;
    if (box && follow.current) box.scrollTop = box.scrollHeight;
  }, [key, logs.length, last?.seq, last?.ts, last?.text]);
  return ref;
}
