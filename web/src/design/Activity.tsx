import { useEffect, useRef, useSyncExternalStore } from "react";
import { Icon } from "../components/common/Icon";
import { useStudio } from "../state/StudioContext";
import { recordActivity, subscribeToActivity, recentActivity } from "./activityStore";

const destinations = ["portfolio", "new-chat", "atlas", "figure-workbench"] as const;
const shortcuts = [
  ["Alt + 1", "作品集"], ["Alt + 2", "新建建模"], ["Alt + 3", "科研图集"],
  ["Alt + 4", "图工作台"], ["?", "操作记录与快捷键"], ["Esc", "关闭当前弹层"],
];

export function Activity({ compact = false }: { compact?: boolean }) {
  const { setView } = useStudio();
  const dialog = useRef<HTMLDialogElement>(null);
  const items = useSyncExternalStore(subscribeToActivity, recentActivity, recentActivity);

  useEffect(() => {
    function handleShortcut(event: KeyboardEvent) {
      if (event.defaultPrevented || event.isComposing || (event.target instanceof HTMLElement &&
        event.target.closest("input, textarea, select, [contenteditable]"))) return;
      if (document.querySelector('dialog[open], [aria-modal="true"]')) return;

      if (event.key === "?" && !event.altKey && !event.ctrlKey && !event.metaKey) {
        event.preventDefault();
        dialog.current?.showModal();
      } else if (event.altKey && !event.ctrlKey && !event.metaKey && /^[1-4]$/.test(event.key)) {
        event.preventDefault();
        setView(destinations[Number(event.key) - 1]);
      }
    }
    const offline = () => recordActivity("连接已断开，界面保留上次读取的数据。");
    const online = () => recordActivity("连接已恢复。");
    window.addEventListener("keydown", handleShortcut);
    window.addEventListener("offline", offline);
    window.addEventListener("online", online);
    return () => {
      window.removeEventListener("keydown", handleShortcut);
      window.removeEventListener("offline", offline);
      window.removeEventListener("online", online);
    };
  }, [setView]);

  return (
    <>
      <button type="button" className={compact ? "rail-btn" : "activity-link"} title="操作记录与快捷键"
        aria-label="操作记录与快捷键" onClick={() => dialog.current?.showModal()}>
        <Icon name="info" size={16} />
        {!compact && <>操作记录与快捷键 <kbd>?</kbd></>}
      </button>
      <dialog ref={dialog} className="history-panel" aria-labelledby="activity-heading"
        onKeyDown={(event) => { if (event.key === "Escape") event.stopPropagation(); }}
        onClick={(event) => { if (event.target === event.currentTarget) dialog.current?.close(); }}>
        <section>
          <button type="button" className="btn btn-sm history-close" onClick={() => dialog.current?.close()}>关闭</button>
          <h2 id="activity-heading">操作记录</h2>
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
