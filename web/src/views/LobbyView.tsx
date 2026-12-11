/** Multi-project workspace lobby with search, zip import, category/contest filters, and card/list toggle. */

import { useRef, useState } from "react";
import {
  FolderUp,
  LayoutGrid,
  List,
  Plus,
  Rocket,
  Search,
  Trash2,
} from "lucide-react";
import { api } from "../api/client";
import type { WorkspaceItem, WorkspaceListResponse } from "../api/types";

interface LobbyViewProps {
  data: WorkspaceListResponse | null;
  search: string;
  onSearchChange: (q: string) => void;
  category: string;
  onCategoryChange: (c: string) => void;
  contest: string;
  onContestChange: (c: string) => void;
  onOpenWorkspace: (projectId: string) => void;
  onOpenCreateModal: () => void;
  onRefresh: () => void;
}

const UNIT_STEPS = ["U1", "U2", "U3", "U4", "U5"];

function progressPercent(unit: string): number {
  const idx = UNIT_STEPS.indexOf((unit || "U1").toUpperCase());
  if (idx < 0) return 20;
  return Math.round(((idx + 1) / UNIT_STEPS.length) * 100);
}

function fmtHitBadge(ws: WorkspaceItem): { text: string; cls: string } {
  const t = ws.telemetry_summary;
  if (!t || t.cache_status !== "reported" || t.weighted_hit_rate === null) {
    return { text: "缓存未回报", cls: "badge badge-gray" };
  }
  const pct = `${(t.weighted_hit_rate * 100).toFixed(0)}%`;
  return { text: `缓存 ${pct}`, cls: `badge badge-${t.health_lamp}` };
}

export function LobbyView({
  data,
  search,
  onSearchChange,
  category,
  onCategoryChange,
  contest,
  onContestChange,
  onOpenWorkspace,
  onOpenCreateModal,
  onRefresh,
}: LobbyViewProps) {
  const [viewMode, setViewMode] = useState<"card" | "list">("card");
  const [importing, setImporting] = useState(false);
  const [notice, setNotice] = useState("");
  const fileRef = useRef<HTMLInputElement | null>(null);

  const items = data?.items || [];
  const counts = data?.counts || { all: 0, competition: 0, academic: 0, research: 0 };

  const handleImportZip = async (file: File | undefined) => {
    if (!file) return;
    setImporting(true);
    setNotice("");
    try {
      const res = await api.importWorkspaceZip(file, "cumcm", "manual");
      onRefresh();
      onOpenWorkspace(res.workspace.project_id);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : String(err));
    } finally {
      setImporting(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const handleDelete = async (ws: WorkspaceItem) => {
    if (!window.confirm(`确认删除项目「${ws.name}」及其工作区目录？`)) return;
    try {
      await api.deleteWorkspace(ws.project_id);
      onRefresh();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : String(err));
    }
  };

  return (
    <div data-testid="lobby-view">
      <div className="page-header">
        <h1 className="page-title">全自动工作流</h1>
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          <div style={{ position: "relative" }}>
            <Search
              size={14}
              style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }}
            />
            <input
              className="input"
              style={{ paddingLeft: 32, width: 220 }}
              placeholder="搜索项目"
              value={search}
              onChange={(e) => onSearchChange(e.target.value)}
              data-testid="lobby-search"
            />
          </div>

          <input
            ref={fileRef}
            type="file"
            accept=".zip"
            style={{ display: "none" }}
            onChange={(e) => handleImportZip(e.target.files?.[0])}
          />
          <button
            className="btn"
            disabled={importing}
            onClick={() => fileRef.current?.click()}
            data-testid="btn-import-zip"
          >
            <FolderUp size={15} /> {importing ? "导入中..." : "导入项目包 (.zip)"}
          </button>

          <button className="btn btn-primary" onClick={onOpenCreateModal} data-testid="btn-new-project">
            <Plus size={15} /> 新建全自动项目
          </button>
        </div>
      </div>

      <div className="toolbar-row">
        <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap" }}>
          <div className="pill-group">
            {[
              { id: "all", label: `全部 ${counts.all}` },
              { id: "competition", label: `竞赛 ${counts.competition}` },
              { id: "academic", label: `学术写作 ${counts.academic}` },
              { id: "research", label: `科研 ${counts.research}` },
            ].map((p) => (
              <button
                key={p.id}
                className={`pill ${category === p.id ? "active" : ""}`}
                onClick={() => onCategoryChange(p.id)}
              >
                {p.label}
              </button>
            ))}
          </div>

          <select
            className="select"
            style={{ padding: "5px 10px", fontSize: 12.5 }}
            value={contest}
            onChange={(e) => onContestChange(e.target.value)}
            aria-label="赛事筛选"
          >
            <option value="all">全部赛事</option>
            <option value="cumcm">CUMCM</option>
            <option value="mcm">MCM / ICM</option>
            <option value="apmcm">APMCM</option>
          </select>
        </div>

        <div className="card" style={{ padding: 3, display: "inline-flex", gap: 2, borderRadius: 9 }}>
          <button
            className={`btn btn-sm ${viewMode === "card" ? "btn-primary" : ""}`}
            style={{ border: "none", padding: "5px 8px" }}
            onClick={() => setViewMode("card")}
            title="卡片视图"
            data-testid="toggle-card-view"
          >
            <LayoutGrid size={14} />
          </button>
          <button
            className={`btn btn-sm ${viewMode === "list" ? "btn-primary" : ""}`}
            style={{ border: "none", padding: "5px 8px" }}
            onClick={() => setViewMode("list")}
            title="列表视图"
            data-testid="toggle-list-view"
          >
            <List size={14} />
          </button>
        </div>
      </div>

      {notice && (
        <div className="badge badge-red" style={{ marginBottom: 14, padding: "8px 12px" }}>
          {notice}
        </div>
      )}

      {items.length === 0 ? (
        <div className="empty-state">
          <div
            style={{
              width: 48,
              height: 48,
              borderRadius: 12,
              background: "var(--bg-subtle)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              marginBottom: 14,
            }}
          >
            <Rocket size={22} />
          </div>
          <h3 style={{ margin: "0 0 6px", color: "var(--text-primary)" }}>还没有项目</h3>
          <p style={{ margin: 0, fontSize: 13 }}>
            点击右上角「新建全自动项目」，上传赛题与数据后自动运行 U1–U5；或先导入项目包 (.zip)。
          </p>
        </div>
      ) : viewMode === "card" ? (
        <div className="grid-cards">
          {items.map((ws) => {
            const hit = fmtHitBadge(ws);
            const pct = progressPercent(ws.current_unit);
            return (
              <div
                key={ws.project_id}
                className="card"
                style={{ cursor: "pointer", display: "flex", flexDirection: "column", gap: 12 }}
                onClick={() => onOpenWorkspace(ws.project_id)}
                data-testid={`project-card-${ws.project_id}`}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8 }}>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: 15 }}>{ws.name}</div>
                    <div className="muted mono" style={{ fontSize: 11.5, marginTop: 2 }}>
                      {ws.contest.toUpperCase()} · {ws.u1_confirm_mode === "auto" ? "全自动确认" : "人工确认"}
                    </div>
                  </div>
                  <button
                    className="btn btn-sm"
                    style={{ border: "none", padding: 5, color: "var(--text-muted)" }}
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(ws);
                    }}
                    title="删除项目"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>

                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 5 }}>
                    <span>当前进度：<strong>{ws.current_unit || "U1"}</strong> / U5</span>
                    <span className="muted">{ws.status}</span>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${pct}%` }} />
                  </div>
                </div>

                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span className={hit.cls}>{hit.text}</span>
                  <span className="muted" style={{ fontSize: 11.5 }}>
                    {new Date(ws.updated_at).toLocaleString()}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="card" style={{ padding: 0, overflow: "hidden" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)", background: "var(--bg-subtle)" }}>
                <th style={{ padding: "10px 14px" }}>项目名称</th>
                <th>赛事</th>
                <th>单元进度</th>
                <th>缓存命中</th>
                <th>更新时间</th>
                <th style={{ textAlign: "right", paddingRight: 14 }}>操作</th>
              </tr>
            </thead>
            <tbody>
              {items.map((ws) => {
                const hit = fmtHitBadge(ws);
                return (
                  <tr
                    key={ws.project_id}
                    style={{ borderBottom: "1px solid var(--border)", cursor: "pointer" }}
                    onClick={() => onOpenWorkspace(ws.project_id)}
                  >
                    <td style={{ padding: "10px 14px", fontWeight: 600 }}>{ws.name}</td>
                    <td className="mono">{ws.contest.toUpperCase()}</td>
                    <td>{ws.current_unit || "U1"} · {ws.status}</td>
                    <td><span className={hit.cls}>{hit.text}</span></td>
                    <td className="muted">{new Date(ws.updated_at).toLocaleString()}</td>
                    <td style={{ textAlign: "right", paddingRight: 14 }}>
                      <button
                        className="btn btn-sm"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDelete(ws);
                        }}
                      >
                        删除
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
