import { useCallback, useMemo, useSyncExternalStore, type SetStateAction } from "react";

const values = new Map<string, string | null>();
const listeners = new Map<string, Set<() => void>>();

export function uiKey(...parts: (string | number)[]): string {
  return "nma-ui:" + JSON.stringify(parts);
}

function readRaw(key: string): string | null {
  if (!values.has(key)) {
    try { values.set(key, sessionStorage.getItem(key)); }
    catch { values.set(key, null); }
  }
  return values.get(key) ?? null;
}

function decode<T>(raw: string | null, fallback: T, valid?: (value: unknown) => boolean): T {
  if (raw === null) return fallback;
  try {
    const value: unknown = JSON.parse(raw);
    const accepted = valid ? valid(value) : typeof value === typeof fallback && (value !== null || fallback === null);
    return accepted ? value as T : fallback;
  } catch {
    return fallback;
  }
}

export function readSessionUi<T>(key: string, fallback: T, valid?: (value: unknown) => boolean): T {
  return decode(readRaw(key), fallback, valid);
}

export function writeSessionUi<T>(key: string, value: T): void {
  const raw = JSON.stringify(value) ?? null;
  if (raw === readRaw(key)) return;
  values.set(key, raw);
  try {
    if (raw === null) sessionStorage.removeItem(key);
    else sessionStorage.setItem(key, raw);
  } catch { /* Volatile state is still usable when browser storage is unavailable. */ }
  listeners.get(key)?.forEach((notify) => notify());
}

/** Presentation preferences are scoped by tab, workspace and view as appropriate. */
export function useSessionUi<T>(key: string, fallback: T, valid?: (value: unknown) => boolean) {
  const subscribe = useCallback((notify: () => void) => {
    const entries = listeners.get(key) ?? new Set<() => void>();
    entries.add(notify);
    listeners.set(key, entries);
    return () => {
      entries.delete(notify);
      if (!entries.size) listeners.delete(key);
    };
  }, [key]);
  const snapshot = useCallback(() => readRaw(key), [key]);
  const raw = useSyncExternalStore(subscribe, snapshot, () => null);
  const value = useMemo(() => decode(raw, fallback, valid), [raw, fallback, valid]);
  const set = useCallback((next: SetStateAction<T>) => {
    const update = typeof next === "function" ? (next as (current: T) => T)(readSessionUi(key, fallback, valid)) : next;
    writeSessionUi(key, update);
  }, [key, fallback, valid]);
  return [value, set] as const;
}
