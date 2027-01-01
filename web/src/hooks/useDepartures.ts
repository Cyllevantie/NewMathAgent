import { useEffect, useRef, useState } from "react";

// Keep only the visual row alive. Selection, submission and totals always use
// the updated data, even if multiple items are removed in quick succession.
export function useDepartures<T>(items: T[], key: (item: T) => string, duration: number) {
  type Row = { item: T; id: string; leaving: boolean };
  const [exits, setExits] = useState<(Row & { index: number })[]>([]);
  const timers = useRef(new Set<number>());
  useEffect(() => {
    const pending = timers.current;
    return () => {
      pending.forEach((timer) => window.clearTimeout(timer));
      pending.clear();
    };
  }, []);

  const rows: Row[] = items.map((item) => ({ item, id: key(item), leaving: false }));
  const live = new Set(rows.map((row) => row.id));
  for (const exit of exits) {
    if (!live.has(exit.id)) rows.splice(exit.index, 0, exit);
  }
  const rowsRef = useRef(rows);
  rowsRef.current = rows;

  function depart(ids: string[]) {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const removed = new Set(ids);
    const batch = rowsRef.current.flatMap((row, index) =>
      !row.leaving && removed.has(row.id) ? [{ ...row, index, leaving: true }] : []);
    if (!batch.length) return;
    setExits((previous) => [...previous.filter((row) => !removed.has(row.id)), ...batch]
      .sort((a, b) => a.index - b.index));
    const timer = window.setTimeout(() => {
      timers.current.delete(timer);
      setExits((previous) => previous.filter((row) => !batch.includes(row)));
    }, duration);
    timers.current.add(timer);
  }
  return { rows, depart };
}
