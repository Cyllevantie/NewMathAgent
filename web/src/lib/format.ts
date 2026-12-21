/* Formatting and status presentation helpers shared across Studio views. */

import { EFFORT_LEVELS } from "../data/constants";
import type { EffortLevel, WorkItem, WorkStatus } from "../types/studio";

export function fmtDur(sec?: number): string {
  if (!sec || sec <= 0) return "—";
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = sec % 60;
  if (h > 0) return `${h}h ${String(m).padStart(2, "0")}m`;
  return `${m}m ${String(s).padStart(2, "0")}s`;
}

export function fmtCountdown(sec?: number): string {
  const s = Math.max(0, Math.floor(sec || 0));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
}

export function totalDur(w: WorkItem): number {
  return Object.values(w.stageDurations || {}).reduce((a, b) => a + (b || 0), 0);
}

export function fmtTokens(n?: number): string {
  if (!n || n <= 0) return "—";
  if (n < 1000) return String(Math.round(n));
  if (n < 1_000_000) return `${(n / 1000).toFixed(1)}k`;
  return `${(n / 1_000_000).toFixed(2)}M`;
}

export function totalTokens(w?: WorkItem | null): number {
  const tk = w?.tokens;
  if (!tk) return 0;
  return (tk.input || 0) + (tk.cached || 0) + (tk.output || 0);
}

export function fmtBytes(bytes?: number): string {
  if (!bytes || bytes <= 0) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function effortShort(id?: EffortLevel | string | null): string {
  if (id === "enabled") return "开启";
  const lv = EFFORT_LEVELS.find((e) => e.id === id);
  return lv ? lv.short : id || "中";
}

export function statusInfo(
  status: WorkStatus,
  state?: string,
  repairRounds?: number,
): { text: string; cls: string; lamp: string } {
  if (status === "running" && repairRounds && repairRounds > 0) {
    return { text: `返修第 ${repairRounds} 轮`, cls: "badge-yellow", lamp: "lamp-blue" };
  }
  if (status !== "running" && state === "unavailable") return { text: "检查未完成", cls: "badge-yellow", lamp: "lamp-yellow" };
  if (status !== "running" && state === "cancelled") return { text: "已停止", cls: "badge-gray", lamp: "lamp-gray" };
  if (status !== "running" && state === "pending") return { text: "待执行", cls: "badge-gray", lamp: "lamp-gray" };
  if (status === "completed") return { text: "已完成", cls: "badge-green", lamp: "lamp-green" };
  if (status === "paused") return { text: "等待确认", cls: "badge-yellow", lamp: "lamp-yellow" };
  if (status === "running") return { text: "运行中", cls: "badge-brand", lamp: "lamp-blue" };
  if (status === "failed") return { text: "异常中止", cls: "badge-yellow", lamp: "lamp-yellow" };
  return { text: "已创建", cls: "badge-gray", lamp: "lamp-gray" };
}

export function fullPathOf(w: WorkItem, rel: string): string {
  const base = (w.outputDir || "").replace(/[\\/]+$/, "");
  const cleanRel = String(rel || "").replace(/\//g, "\\").replace(/^\\+/, "");
  return base ? `${base}\\${cleanRel}` : cleanRel;
}

export function nowHms(): string {
  const d = new Date();
  return [d.getHours(), d.getMinutes(), d.getSeconds()]
    .map((n) => String(n).padStart(2, "0"))
    .join(":");
}

export function fmtLocalClock(timestamp?: string): string {
  const raw = String(timestamp || "").trim();
  if (!raw) return "—";
  if (/^\d{2}:\d{2}(:\d{2})?$/.test(raw)) return raw;
  const d = new Date(raw);
  if (Number.isNaN(d.getTime())) return raw;
  return [d.getHours(), d.getMinutes(), d.getSeconds()]
    .map((n) => String(n).padStart(2, "0"))
    .join(":");
}
