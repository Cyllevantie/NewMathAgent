import { useEffect, useState } from "react";
import { ApiHttpError, fetchLiveThinking, type LiveThinkingResponse } from "../api/client";

/** Subscribe to the running turn's reasoning stream over SSE, with polling only as a fallback. */
export function useLiveThinking(projectId: string, channel: string, enabled: boolean) {
  const [live, setLive] = useState<LiveThinkingResponse | null>(null);

  useEffect(() => {
    if (!enabled || !projectId) {
      setLive(null);
      return;
    }
    let stopped = false;
    let source: EventSource | null = null;
    let pollId: number | null = null;
    let received = false;

    const apply = (snapshot: LiveThinkingResponse) => {
      if (!stopped) setLive(snapshot);
    };
    const startPolling = () => {
      if (stopped || pollId !== null) return;
      const tick = async () => {
        try {
          apply(await fetchLiveThinking(projectId, channel));
        } catch (err) {
          /* A 404 means the backend does not serve this channel/workspace: stop the timer
             instead of hammering it every second (observed: 343 wasted polls in one run). */
          if (err instanceof ApiHttpError && err.status === 404 && pollId !== null) {
            window.clearInterval(pollId);
            pollId = null;
          }
        }
      };
      void tick();
      pollId = window.setInterval(() => void tick(), 1200);
    };

    try {
      source = new EventSource(
        `/api/workspaces/${encodeURIComponent(projectId)}/live-thinking/stream?channel=${encodeURIComponent(channel)}`,
      );
      source.onmessage = (event) => {
        received = true;
        try {
          apply(JSON.parse(event.data) as LiveThinkingResponse);
        } catch {
          /* Ignore keepalive or malformed frames. */
        }
      };
      source.onerror = () => {
        /* EventSource retries by itself; only a stream that never opened falls back to polling. */
        if (!received) {
          source?.close();
          source = null;
          startPolling();
        }
      };
    } catch {
      startPolling();
    }

    /* Local SSE should open immediately; this covers proxies that buffer the stream. */
    const fallbackTimer = window.setTimeout(() => {
      if (!received) startPolling();
    }, 2500);

    return () => {
      stopped = true;
      window.clearTimeout(fallbackTimer);
      source?.close();
      if (pollId !== null) window.clearInterval(pollId);
      setLive(null);
    };
  }, [projectId, channel, enabled]);

  return live;
}
