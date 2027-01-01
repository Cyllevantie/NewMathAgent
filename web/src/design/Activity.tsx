import { useEffect, useId, useRef, useSyncExternalStore } from "react";
import { Icon } from "../components/common/Icon";
import { useStudio } from "../state/StudioContext";
import { recordActivity, subscribeToActivity, recentActivity } from "./activityStore";

const destinations = ["portfolio", "new-chat", "atlas", "figure-workbench"] as const;
const shortcuts = [
  ["Alt + 1", "作品集"], ["Alt + 2", "新建建模"], ["Alt + 3", "科研图集"],
  ["Alt + 4", "图工作台"], ["?", "操作记录与快捷键"], ["Esc", "关闭当前弹层"],
];

type ActivityHost = {
  openDialog: () => void;
  setView: (view: (typeof destinations)[number]) => void;
};

const activeHosts = new Set<ActivityHost>();
let listenersBound = false;

function getTopHost(): ActivityHost | undefined {
  let latest: ActivityHost | undefined;
  for (const host of activeHosts) latest = host;
  return latest;
}

function handleGlobalShortcut(event: KeyboardEvent) {
  const host = getTopHost();
  if (!host) return;
  if (event.defaultPrevented || event.isComposing || (event.target instanceof HTMLElement &&
    event.target.closest("input, textarea, select, [contenteditable]"))) return;
  if (document.querySelector('dialog[open], [aria-modal="true"]')) return;

  if (event.key === "?" && !event.altKey && !event.ctrlKey && !event.metaKey) {
    event.preventDefault();
    host.openDialog();
  } else if (event.altKey && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
    const idx = /^Digit[1-4]$/.test(event.code)
      ? Number(event.code.slice(5)) - 1
      : !event.code && /^[1-4]$/.test(event.key)
        ? Number(event.key) - 1
        : -1;
    if (idx >= 0) {
      event.preventDefault();
      host.setView(destinations[idx]);
    }
  }
}

const handleOffline = () => recordActivity("连接已断开，界面保留上次读取的数据。");
const handleOnline = () => recordActivity("连接已恢复。");

function syncGlobalListeners() {
  if (activeHosts.size > 0 && !listenersBound) {
    listenersBound = true;
    window.addEventListener("keydown", handleGlobalShortcut);
    window.addEventListener("offline", handleOffline);
    window.addEventListener("online", handleOnline);
  } else if (activeHosts.size === 0 && listenersBound) {
    listenersBound = false;
    window.removeEventListener("keydown", handleGlobalShortcut);
    window.removeEventListener("offline", handleOffline);
    window.removeEventListener("online", handleOnline);
  }
}

export function Activity({ compact = false, globalShortcuts = true }: { compact?: boolean; globalShortcuts?: boolean }) {
  const { setView } = useStudio();
  const dialog = useRef<HTMLDialogElement>(null);
  const headingId = useId();
  const setViewRef = useRef(setView);
  setViewRef.current = setView;
  const items = useSyncExternalStore(subscribeToActivity, recentActivity, recentActivity);

  useEffect(() => {
    if (!globalShortcuts) return;
    const host: ActivityHost = {
      openDialog: () => {
        if (dialog.current && !dialog.current.open) dialog.current.showModal();
      },
      setView: (nextView) => setViewRef.current(nextView),
    };
    activeHosts.add(host);
    syncGlobalListeners();
    return () => {
      activeHosts.delete(host);
      syncGlobalListeners();
    };
  }, [globalShortcuts]);

  return (
    <>
      <button type="button" className={compact ? "rail-btn" : "activity-link"} title="操作记录与快捷键"
        aria-label="操作记录与快捷键" onClick={() => dialog.current?.showModal()}>
        <Icon name="info" size={16} />
        {!compact && <>操作记录与快捷键 <kbd>?</kbd></>}
      </button>
      <dialog ref={dialog} className="history-panel" aria-labelledby={headingId}
        onKeyDown={(event) => { if (event.key === "Escape") event.stopPropagation(); }}
        onClick={(event) => { if (event.target === event.currentTarget) dialog.current?.close(); }}>
        <section>
          <button type="button" className="btn btn-sm history-close" onClick={() => dialog.current?.close()}>关闭</button>
          <h2 id={headingId}>操作记录</h2>
          {items.length ? <ol className="activity-list">{items.map((item) => (
            <li key={item.id}><time>{item.time}</time><span>{item.message}</span></li>
          ))}</ol> : <p>本次会话暂无操作记录。</p>}
          <h3>快捷键</h3>
          <div className="shortcut-list">{shortcuts.map(([key, label]) => <div key={key}>{label}<kbd>{key}</kbd></div>)}</div>
        </section>
      </dialog>
    </>
  );
}
