import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { workspaceExportUrl } from "../api/client";
import { recordActivity } from "./activityStore";
import { createTransferArt, type TransferFrame } from "./transferArt";

const requestedAt = new Map<string, number>();
const listeners = new Set<() => void>();
const announce = () => listeners.forEach((listener) => listener());
function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}

function TransferIllustration({ start, label, hovering = false, count = 0 }: {
  start: number;
  label?: string;
  hovering?: boolean;
  count?: number;
}) {
  const artwork = useRef<HTMLSpanElement>(null);
  const draw = useRef<ReturnType<typeof createTransferArt>>();
  useEffect(() => {
    if (!artwork.current) return;
    draw.current = createTransferArt(artwork.current, "265 524 524 140");
  }, []);
  useEffect(() => {
    const options: TransferFrame = {
      count, compact: true, mode: label ? "download" : "upload", label,
      name: label ? "交付材料.zip" : count + " 份文件",
      done: label ? "已发起" : "已加入",
    };
    let animationFrame = 0;
    function tick() {
      const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
      const frame = reduced ? 199 : Math.min(199, 56 + (performance.now() - start) * 0.07);
      draw.current?.(frame, options);
      if (frame < 199) animationFrame = requestAnimationFrame(tick);
    }
    if (start && !hovering) tick();
    else draw.current?.(0, { ...options, hover: hovering ? 1 : 0 });
    return () => cancelAnimationFrame(animationFrame);
  }, [start, label, hovering, count]);
  return <span className="transfer-illustration" ref={artwork} aria-hidden="true" />;
}

export function WorkspaceDownloadLink({ workId, workName, label }: { workId: string; workName: string; label: string }) {
  const start = useSyncExternalStore(subscribe, () => requestedAt.get(workId) ?? 0, () => 0);
  return (
    <a
      className="transfer-control transfer-download"
      aria-label={label}
      aria-disabled={Boolean(start)}
      data-transferring={Boolean(start)}
      title="由浏览器下载 ZIP"
      href={workspaceExportUrl(workId)}
      download
      onClick={(event) => {
        if (requestedAt.has(workId)) {
          event.preventDefault();
          return;
        }
        requestedAt.set(workId, performance.now());
        announce();
        recordActivity(workName + " · 已发起下载完整材料");
        window.setTimeout(() => {
          requestedAt.delete(workId);
          announce();
        }, 2600);
      }}
    >
      <TransferIllustration start={start} label={label} />
      <span className="sr-only" role="status">{start ? "已发起下载，请查看浏览器下载列表。" : label}</span>
    </a>
  );
}

export function FileDropIllustration({ accepted, hovering }: { accepted: { count: number; id: number }; hovering: boolean }) {
  const [start, setStart] = useState(0);
  useEffect(() => {
    if (!accepted.id || !accepted.count) {
      setStart(0);
      return;
    }
    setStart(performance.now());
    const timeout = window.setTimeout(() => setStart(0), 2600);
    return () => window.clearTimeout(timeout);
  }, [accepted]);
  return (
    <div className="transfer-control transfer-drop" aria-hidden="true">
      <TransferIllustration start={start} hovering={hovering} count={accepted.count} />
    </div>
  );
}
