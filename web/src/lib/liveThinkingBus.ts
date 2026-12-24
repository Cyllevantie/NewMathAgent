/* Shared live-thinking state delivered over the workspace /events SSE stream.
   Keeping one stream per tab avoids exhausting the browser's 6-connection HTTP/1.1 pool. */

import type { LiveThinkingResponse } from "../api/client";

type Listener = (snapshot: LiveThinkingResponse) => void;

const snapshots = new Map<string, LiveThinkingResponse>();
const listeners = new Map<string, Set<Listener>>();
const connectedProjects = new Set<string>();
const transportListeners = new Set<() => void>();

function keyOf(projectId: string, channel: string): string {
  return `${projectId}:${channel || "primary"}`;
}

export function publishLiveThinking(
  projectId: string,
  channel: string,
  snapshot: LiveThinkingResponse,
): void {
  if (!projectId || !snapshot) return;
  snapshots.set(keyOf(projectId, channel), snapshot);
  const set = listeners.get(keyOf(projectId, channel));
  if (set) {
    for (const fn of set) {
      try {
        fn(snapshot);
      } catch {
        /* ignore subscriber errors */
      }
    }
  }
}

export function getLiveThinkingSnapshot(projectId: string, channel: string): LiveThinkingResponse | null {
  return snapshots.get(keyOf(projectId, channel)) || null;
}

export function subscribeLiveThinking(
  projectId: string,
  channel: string,
  listener: Listener,
): () => void {
  const key = keyOf(projectId, channel);
  let set = listeners.get(key);
  if (!set) {
    set = new Set();
    listeners.set(key, set);
  }
  set.add(listener);
  return () => {
    const current = listeners.get(key);
    if (!current) return;
    current.delete(listener);
    if (current.size === 0) listeners.delete(key);
  };
}

export function setLiveThinkingTransport(projectId: string, connected: boolean): void {
  if (!projectId) return;
  const changed = connected ? !connectedProjects.has(projectId) : connectedProjects.has(projectId);
  if (!changed) return;
  if (connected) connectedProjects.add(projectId);
  else connectedProjects.delete(projectId);
  for (const fn of transportListeners) {
    try {
      fn();
    } catch {
      /* ignore transport subscriber errors */
    }
  }
}

export function isLiveThinkingTransportConnected(projectId: string): boolean {
  return connectedProjects.has(projectId);
}

export function subscribeLiveThinkingTransport(listener: () => void): () => void {
  transportListeners.add(listener);
  return () => {
    transportListeners.delete(listener);
  };
}

export function resetLiveThinkingBus(): void {
  snapshots.clear();
  listeners.clear();
  connectedProjects.clear();
  transportListeners.clear();
}
