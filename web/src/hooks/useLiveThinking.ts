import { useEffect, useState } from "react";
import { ApiHttpError, fetchLiveThinking, type LiveThinkingResponse } from "../api/client";
import {
  getLiveThinkingSnapshot,
  isLiveThinkingTransportConnected,
  publishLiveThinking,
  subscribeLiveThinking,
  subscribeLiveThinkingTransport,
} from "../lib/liveThinkingBus";

/** Consume the running turn's reasoning stream multiplexed over the workspace SSE connection.
    Polling is used only as a fallback while that connection is not open. */
export function useLiveThinking(projectId: string, channel: string, enabled: boolean) {
  const [live, setLive] = useState<LiveThinkingResponse | null>(null);

  useEffect(() => {
    if (!enabled || !projectId) {
      setLive(null);
      return;
    }
    let stopped = false;
    let pollId: number | null = null;
    let lastRequestAt = 0;
    let eventSeq = 0;

    const apply = (snapshot: LiveThinkingResponse) => {
      if (!stopped) setLive(snapshot);
    };
    const tick = async () => {
      const now = Date.now();
      if (now - lastRequestAt < 350) return;
      lastRequestAt = now;
      const seqAtStart = eventSeq;
      try {
        const snapshot = await fetchLiveThinking(projectId, channel);
        /* A live SSE frame that arrived while this HTTP snapshot was in flight is newer;
           never let the older response overwrite it in the shared bus. */
        if (stopped || eventSeq !== seqAtStart) return;
        publishLiveThinking(projectId, channel, snapshot);
      } catch (err) {
        /* A 404 means the backend does not serve this channel/workspace: stop the timer
           instead of hammering it every second (observed: 343 wasted polls in one run). */
        if (err instanceof ApiHttpError && err.status === 404 && pollId !== null) {
          window.clearInterval(pollId);
          pollId = null;
        }
      }
    };
    const startPolling = () => {
      if (stopped || pollId !== null) return;
      pollId = window.setInterval(() => void tick(), 1200);
    };
    const stopPolling = () => {
      if (pollId !== null) {
        window.clearInterval(pollId);
        pollId = null;
      }
    };
    const syncTransport = () => {
      if (stopped) return;
      if (isLiveThinkingTransportConnected(projectId)) stopPolling();
      else startPolling();
    };

    const cached = getLiveThinkingSnapshot(projectId, channel);
    if (cached) apply(cached);
    const unsubscribe = subscribeLiveThinking(projectId, channel, (snapshot) => {
      eventSeq += 1;
      apply(snapshot);
    });
    const unsubscribeTransport = subscribeLiveThinkingTransport(syncTransport);
    void tick();
    syncTransport();

    return () => {
      stopped = true;
      unsubscribe();
      unsubscribeTransport();
      stopPolling();
    };
  }, [projectId, channel, enabled]);

  return live;
}
