/** Workspace-bound assistant chat view backed by the 5 isolated hotpatch MCP tools. */

import { useState } from "react";
import { Bot, Send, User } from "lucide-react";
import { api } from "../api/client";
import type { WorkspaceItem } from "../api/types";

interface AssistantViewProps {
  workspaces: WorkspaceItem[];
  activeProjectId: string | null;
  onSelectProject: (id: string) => void;
}

interface ChatMsg {
  role: "user" | "assistant";
  text: string;
}

const QUICK_PROMPTS = [
  "分析如果把第二问模型改为 MILP，需要重算哪些节点？",
  "记录决策：不要用遗传算法，优先使用解析梯度或整数规划。",
  "检查当前工作区有哪些可回滚的补丁快照。",
];

export function AssistantView({ workspaces, activeProjectId, onSelectProject }: AssistantViewProps) {
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: "assistant",
      text: "你好！我已绑定当前工作区，拥有 5 个专属热修与干预工具（propose_focus_patch / remember_decision / rerun_script / undo_patch / tell_task），局部热修可先预览影响范围。",
    },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  const selectedId = activeProjectId || workspaces[0]?.project_id || "";

  const sendMessage = async (textToSend?: string) => {
    const content = (textToSend ?? input).trim();
    if (!content || !selectedId) return;
    setMessages((prev) => [...prev, { role: "user", text: content }]);
    setInput("");
    setBusy(true);
    try {
      const res = await api.chatAssistant(selectedId, content);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: res.accepted ? res.reply || "模型未返回文本。" : res.error || "请求未受理。" },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `调用失败：${err instanceof Error ? err.message : String(err)}` },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "calc(100vh - 110px)" }} data-testid="assistant-view">
      <div className="page-header" style={{ marginBottom: 14 }}>
        <h1 className="page-title" style={{ fontSize: 22 }}>助手对话</h1>
        <select
          className="select"
          value={selectedId}
          onChange={(e) => onSelectProject(e.target.value)}
          disabled={workspaces.length === 0}
        >
          {workspaces.length === 0 ? (
            <option value="">请先在全自动工作流中创建项目</option>
          ) : (
            workspaces.map((ws) => (
              <option key={ws.project_id} value={ws.project_id}>
                绑定工作区：{ws.name} ({ws.contest.toUpperCase()})
              </option>
            ))
          )}
        </select>
      </div>

      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
        {QUICK_PROMPTS.map((q) => (
          <button key={q} className="btn btn-sm" disabled={!selectedId || busy} onClick={() => sendMessage(q)}>
            {q}
          </button>
        ))}
      </div>

      <div
        className="card"
        style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: 12, marginBottom: 12 }}
      >
        {messages.map((m, idx) => (
          <div
            key={idx}
            style={{
              display: "flex",
              gap: 10,
              alignItems: "flex-start",
              justifyContent: m.role === "user" ? "flex-end" : "flex-start",
            }}
          >
            {m.role === "assistant" && <Bot size={18} style={{ marginTop: 4, flexShrink: 0 }} />}
            <div
              style={{
                maxWidth: "78%",
                padding: "10px 14px",
                borderRadius: 12,
                background: m.role === "user" ? "var(--accent)" : "var(--bg-subtle)",
                color: m.role === "user" ? "var(--accent-contrast)" : "var(--text-primary)",
                whiteSpace: "pre-wrap",
                fontSize: 13.5,
              }}
            >
              {m.text}
            </div>
            {m.role === "user" && <User size={18} style={{ marginTop: 4, flexShrink: 0 }} />}
          </div>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage();
        }}
        style={{ display: "flex", gap: 10 }}
      >
        <input
          className="input"
          style={{ flex: 1 }}
          disabled={!selectedId || busy}
          placeholder={selectedId ? "向工作区助手提问或提出局部修订要求..." : "请先创建项目工作区"}
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button type="submit" className="btn btn-primary" disabled={!selectedId || busy || !input.trim()}>
          <Send size={14} /> 发送
        </button>
      </form>
    </div>
  );
}
