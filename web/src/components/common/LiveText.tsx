import { useEffect, useRef, useState } from "react";
import { suffixPrefixOverlap } from "../../lib/liveText";

/**
 * Reveal live text without accumulating lag: the stable prefix renders immediately, only the
 * newest provider chunk is typed (bounded by windowMs). When the next chunk arrives the previous
 * one is finalized, so the display stays within one chunk of the server even for very long text.
 */
export function LiveText({
  text,
  active = true,
  onGrow,
  windowMs = 220,
}: {
  text: string;
  active?: boolean;
  onGrow?: () => void;
  windowMs?: number;
}) {
  const prevRef = useRef("");
  const [prefix, setPrefix] = useState("");
  const [chunk, setChunk] = useState("");
  const [shown, setShown] = useState(0);
  const growRef = useRef(onGrow);
  growRef.current = onGrow;

  useEffect(() => {
    const previous = prevRef.current;
    prevRef.current = text;
    if (!text.startsWith(previous)) {
      /* The server caps live text at 24k: once full, every update is a suffix of the old text.
         Keep that shared tail as the stable prefix and type only the truly new characters. */
      const overlap = previous ? suffixPrefixOverlap(previous, text) : 0;
      if (text.length > previous.length && overlap >= 200) {
        setPrefix(text.slice(0, overlap));
        setChunk(text.slice(overlap));
        setShown(0);
        return;
      }
      /* A real new block or a late join: show it immediately instead of re-typing thousands of chars. */
      setPrefix(text);
      setChunk("");
      setShown(0);
      return;
    }
    if (text.length <= previous.length) {
      setPrefix(text);
      setChunk("");
      setShown(0);
      return;
    }
    const fresh = text.slice(previous.length);
    setPrefix(text.slice(0, text.length - fresh.length));
    setChunk(fresh);
    setShown(0);
  }, [text]);

  useEffect(() => {
    if (!chunk) return;
    const frames = Math.max(6, Math.round(windowMs / 16));
    const step = Math.max(1, Math.ceil(chunk.length / frames));
    const id = window.setInterval(() => {
      setShown((current) => {
        const next = Math.min(chunk.length, current + step);
        if (next >= chunk.length) window.clearInterval(id);
        growRef.current?.();
        return next;
      });
    }, 16);
    return () => window.clearInterval(id);
  }, [chunk, windowMs]);

  return (
    <>
      {prefix}
      {chunk.slice(0, shown)}
      {active && <span className="stream-caret" />}
    </>
  );
}
