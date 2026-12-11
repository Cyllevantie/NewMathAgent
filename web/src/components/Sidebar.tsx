/** Left global navigation shell with recent projects, theme switcher, and settings entry. */

import { useState } from "react";
import {
  BarChart3,
  MessageSquare,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Rocket,
  Search,
  Settings,
  Sun,
} from "lucide-react";
import type { WorkspaceItem } from "../api/types";

export type NavView = "lobby" | "workbench" | "assistant" | "figures" | "settings";

interface SidebarProps {
  activeView: NavView;
  onSelectView: (view: NavView) => void;
  workspaces: WorkspaceItem[];
  activeProjectId: string | null;
  onOpenWorkspace: (projectId: string) => void;
  theme: "light" | "dark";
  onToggleTheme: () => void;
}

export function Sidebar({
  activeView,
  onSelectView,
  workspaces,
  activeProjectId,
  onOpenWorkspace,
  theme,
  onToggleTheme,
}: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [recentFilter, setRecentFilter] = useState("");
  const [showFilter, setShowFilter] = useState(false);

  const filteredRecent = workspaces.filter((ws) =>
    recentFilter.trim()
      ? ws.name.toLowerCase().includes(recentFilter.trim().toLowerCase()) ||
        ws.contest.toLowerCase().includes(recentFilter.trim().toLowerCase())
      : true,
  );

  return (
    <aside className={`sidebar ${collapsed ? "collapsed" : ""}`}>
      <div className="sidebar-brand">
        {!collapsed && (
          <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span
              style={{
                width: 24,
                height: 24,
                borderRadius: 6,
                background: "var(--accent)",
                color: "var(--accent-contrast)",
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 12,
                fontWeight: 800,
              }}
            >
              M
            </span>
            NewMathAgent
          </span>
        )}
        <button
          className="btn btn-sm"
          style={{ border: "none", padding: 6 }}
          onClick={() => setCollapsed((c) => !c)}
          title={collapsed ? "展开侧栏" : "收起侧栏"}
        >
          {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
        </button>
      </div>

      <nav style={{ display: "flex", flexDirection: "column", gap: 4 }}>
        <button
          className={`nav-btn ${activeView === "lobby" || activeView === "workbench" ? "active" : ""}`}
          onClick={() => onSelectView("lobby")}
          title="全自动工作流"
        >
          <Rocket size={16} />
          {!collapsed && <span>全自动工作流</span>}
        </button>
        <button
          className={`nav-btn ${activeView === "assistant" ? "active" : ""}`}
          onClick={() => onSelectView("assistant")}
          title="助手对话"
        >
          <MessageSquare size={16} />
          {!collapsed && <span>助手对话</span>}
        </button>
        <button
          className={`nav-btn ${activeView === "figures" ? "active" : ""}`}
          onClick={() => onSelectView("figures")}
          title="图表模板库"
        >
          <BarChart3 size={16} />
          {!collapsed && <span>图表模板库</span>}
        </button>
      </nav>

      {!collapsed && (
        <>
          <div className="sidebar-section-label">
            <span>最近项目</span>
            <button
              style={{ border: "none", background: "transparent", color: "inherit", cursor: "pointer", padding: 2 }}
              onClick={() => setShowFilter((s) => !s)}
              title="搜索最近项目"
            >
              <Search size={13} />
            </button>
          </div>
          {showFilter && (
            <input
              className="input"
              style={{ marginBottom: 8, padding: "5px 8px", fontSize: 12 }}
              placeholder="筛选项目..."
              value={recentFilter}
              onChange={(e) => setRecentFilter(e.target.value)}
            />
          )}
          <div className="sidebar-recent">
            {filteredRecent.length === 0 ? (
              <div style={{ padding: "8px 10px", fontSize: 12, color: "var(--text-muted)" }}>
                还没有项目，点击右上角「新建全自动项目」开始
              </div>
            ) : (
              filteredRecent.slice(0, 12).map((ws) => (
                <button
                  key={ws.project_id}
                  className={`nav-btn ${activeProjectId === ws.project_id && activeView === "workbench" ? "active" : ""}`}
                  style={{ padding: "7px 10px", fontSize: 12.5, justifyContent: "space-between" }}
                  onClick={() => onOpenWorkspace(ws.project_id)}
                >
                  <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {ws.name}
                  </span>
                  <span className="badge badge-gray" style={{ fontSize: 10 }}>
                    {ws.current_unit || "U1"}
                  </span>
                </button>
              ))
            )}
          </div>
        </>
      )}

      <div className="sidebar-footer" style={{ marginTop: "auto" }}>
        <button
          className="nav-btn"
          style={{ justifyContent: collapsed ? "center" : "flex-start", padding: "8px 10px" }}
          onClick={onToggleTheme}
          title="切换浅色 / 深色配色"
        >
          {theme === "light" ? <Moon size={15} /> : <Sun size={15} />}
          {!collapsed && <span>配色</span>}
        </button>
        <button
          className={`nav-btn ${activeView === "settings" ? "active" : ""}`}
          style={{ justifyContent: collapsed ? "center" : "flex-start", padding: "8px 10px" }}
          onClick={() => onSelectView("settings")}
          title="模型与思考强度设置"
        >
          <Settings size={15} />
          {!collapsed && <span>设置</span>}
        </button>
      </div>
    </aside>
  );
}
