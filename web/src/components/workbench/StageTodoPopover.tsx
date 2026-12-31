import { useMemo } from "react";
import { uiKey, useSessionUi } from "../../hooks/useSessionUi";
import { isTodoCompleted, parseToolCall } from "../../lib/toolArgs";
import type { StageLogEntry } from "../../types/studio";
import { Icon } from "../common/Icon";
import { TodoChecklistView } from "../common/TodoChecklistView";
import { WorkbenchPopover } from "./WorkbenchPopover";

export function StageTodoPopover({ workId, unit, latestTodo, loading }: {
  workId: string;
  unit: string;
  latestTodo?: StageLogEntry;
  loading: boolean;
}) {
  const [open, setOpen] = useSessionUi(uiKey("work", workId, unit, "todo"), false);
  const todo = useMemo(() => latestTodo ? parseToolCall(latestTodo.text) : null, [latestTodo]);
  const tasks = todo?.todos;
  const incomplete = Boolean(latestTodo && (!tasks || todo?.todosIncomplete));
  const completed = useMemo(() => tasks?.filter((task) => isTodoCompleted(task.status)).length ?? 0, [tasks]);
  const progress = incomplete ? "部分" : tasks?.length ? completed + " / " + tasks.length : "";
  const status = incomplete
    ? "最新待办记录不完整。"
    : tasks?.length ? "" : latestTodo ? "当前待办清单为空。"
      : loading ? "正在读取待办清单…" : "该阶段尚未生成待办清单。";

  return (
    <WorkbenchPopover
      title="待办清单"
      label="本阶段待办清单"
      open={open}
      onOpenChange={setOpen}
      triggerClassName="btn btn-sm stage-todo-toggle"
      panelClassName="stage-todo-panel"
      trigger={(
        <>
          待办清单
          {progress && (
            <span className="stage-todo-progress mono" aria-live="polite" title={incomplete ? "最新待办记录不完整" : "已完成项数 / 待办总数"}>
              {progress}
            </span>
          )}
          <Icon name="chevron-down" className="disclosure-chevron" size={11} />
        </>
      )}
    >
      {tasks?.length ? <TodoChecklistView items={tasks} expanded /> : null}
      {(status || latestTodo?.ts) && (
        <p className="stage-todo-meta">
          {status && <span>{status}</span>}
          {latestTodo?.ts && <span className="mono">更新于 {latestTodo.ts}</span>}
        </p>
      )}
    </WorkbenchPopover>
  );
}
