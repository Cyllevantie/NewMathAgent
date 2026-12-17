import { useState } from "react";
import type { StageLogEntry } from "../../types/studio";
import { useLogScroll } from "../../hooks/useLogScroll";

const filters = {
  all: "全部日志", setup: "技能与交接", review: "检查与评审", tool: "工具调用",
  compact: "动态压缩", problem: "警告与错误",
};
type Filter = keyof typeof filters;

export function logCategory({ tag = "" }: StageLogEntry): [Filter, string] {
  if (tag === "skill_reference") return ["setup", "参考"];
  if (tag.startsWith("skill_")) return ["setup", "技能"];
  if (tag === "guide_loaded") return ["setup", "指南"];
  if (tag.startsWith("handoff_")) return ["setup", "交接"];
  if (tag.startsWith("session_")) return ["setup", "会话"];
  if (tag === "checkpoint_reused") return ["setup", "续跑"];
  if (tag.startsWith("gate_")) return ["review", "检查"];
  if (tag.startsWith("judge_") || tag === "u2_review" || tag === "stage_review") return ["review", "评审"];
  if (tag.startsWith("tool:")) return ["tool", "工具"];
  if (tag.startsWith("compact")) return ["compact", "压缩"];
  if (tag === "deliverables_packaged") return ["review", "交付"];
  return ["all", ""];
}

export function filterLogs(logs: StageLogEntry[], filter: Filter) {
  if (filter === "all") return logs;
  return logs.filter(row => filter === "problem"
    ? row.level === "error" || row.level === "warn"
    : logCategory(row)[0] === filter);
}

export function RunLogLine({ entry }: { entry: StageLogEntry }) {
  const [category, label] = logCategory(entry);
  const badge = label || (entry.level === "error" ? "错误" : entry.level === "warn" ? "警告" : "");
  return (
    <div className="step-log-line" data-level={entry.level}>
      <span className="step-log-ts">{entry.ts}</span>
      {badge && <span className="step-log-tag" data-category={category}>{badge}</span>}
      <span className="step-log-message">{!badge && "• "}{entry.text}</span>
    </div>
  );
}

export function StageRunLog({ logs, running }: { logs: StageLogEntry[]; running: boolean }) {
  const [filter, setFilter] = useState<Filter>("all");
  const visible = filterLogs(logs, filter);
  const logBoxRef = useLogScroll(filter, visible);
  return (
    <div className="card stage-run-log">
      <div className="stage-run-log-head">
        <strong>{running && <span className="lamp lamp-blue" />}阶段运行日志</strong>
        <span className="muted mono">{filter === "all" ? logs.length : visible.length + " / " + logs.length} 条</span>
        <select aria-label="筛选阶段运行日志" value={filter} onChange={e => setFilter(e.target.value as Filter)}>
          {Object.entries(filters).map(([id, title]) => <option key={id} value={id}>{title}</option>)}
        </select>
      </div>
      <div className="stage-detail-log-box" ref={logBoxRef}>
        {visible.map((row, i) => <RunLogLine key={row.seq ?? (row.ts + "-" + i)} entry={row} />)}
        {!visible.length && <div className="muted">{logs.length ? "没有符合筛选条件的日志" : "该阶段尚未产生运行日志"}</div>}
      </div>
    </div>
  );
}
