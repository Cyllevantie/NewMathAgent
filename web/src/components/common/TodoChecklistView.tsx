/* Shared checklist renderer for TodoWrite tool calls in both stage run logs and chat thought bubbles. */

import { memo, useState } from "react";
import type { TodoChecklistItem } from "../../lib/toolArgs";
import { Icon, type IconName } from "./Icon";

function statusMeta(raw: string): { icon: IconName; cls: string; label: string } {
  const s = (raw || "").toLowerCase();
  if (s === "completed" || s === "done") return { icon: "check", cls: "is-done", label: "已完成" };
  if (s === "in_progress" || s === "running") return { icon: "dot", cls: "is-active", label: "进行中" };
  if (s === "cancelled" || s === "canceled") return { icon: "x", cls: "is-cancelled", label: "已取消" };
  return { icon: "square", cls: "is-pending", label: "待办" };
}

function priorityLabel(raw?: string): { text: string; cls: string } | null {
  const p = (raw || "").toLowerCase();
  if (p === "high") return { text: "高", cls: "is-high" };
  if (p === "medium") return { text: "中", cls: "is-medium" };
  if (p === "low") return { text: "低", cls: "is-low" };
  return null;
}

export const TodoChecklistView = memo(function TodoChecklistView({
  items,
  expanded,
  previewCount = 3,
}: {
  items: TodoChecklistItem[];
  expanded: boolean;
  previewCount?: number;
}) {
  const [selfExpanded, setSelfExpanded] = useState(false);
  if (!items.length) return null;
  const showAll = expanded || selfExpanded;
  const shown = showAll ? items : items.slice(0, previewCount);
  const hidden = items.length - shown.length;
  return (
    <div className="todo-checklist" role="list" aria-label="TodoWrite 待办清单">
      {shown.map((item, idx) => {
        const st = statusMeta(item.status);
        const pr = priorityLabel(item.priority);
        return (
          <div key={item.id || `${idx}-${item.content.slice(0, 20)}`} className={`todo-item ${st.cls}`} role="listitem">
            <span className="todo-ico" title={st.label} aria-hidden="true">
              <Icon name={st.icon} size={11} />
            </span>
            <span className="todo-content">{item.content}</span>
            {pr && <span className={`todo-prio ${pr.cls}`}>{pr.text}</span>}
          </div>
        );
      })}
      {hidden > 0 && (
        <button
          type="button"
          className="todo-more-hint"
          onClick={(e) => {
            e.stopPropagation();
            setSelfExpanded(true);
          }}
        >
          还有 {hidden} 项待办（点击展开全部 {items.length} 项）
        </button>
      )}
    </div>
  );
});
