/** Modal dialog for creating an isolated project workspace with raw uploads and U1 confirm mode. */

import { useState, type DragEvent, type FormEvent } from "react";
import { Upload, X } from "lucide-react";
import { api } from "../api/client";
import type { ConfirmMode, WorkspaceCategory } from "../api/types";

interface CreateProjectModalProps {
  open: boolean;
  onClose: () => void;
  onCreated: (projectId: string) => void;
}

const CONTEST_OPTIONS = [
  { id: "cumcm", label: "CUMCM 全国大学生数模（中文 · 160mm · 独立AI说明）", category: "competition" as WorkspaceCategory },
  { id: "mcm", label: "MCM / ICM 美赛（英文 · 159.3mm · 正文AI报告）", category: "competition" as WorkspaceCategory },
  { id: "apmcm", label: "APMCM 亚太赛（英文 · 146.3mm · 独立AI说明）", category: "competition" as WorkspaceCategory },
];

export function CreateProjectModal({ open, onClose, onCreated }: CreateProjectModalProps) {
  const [name, setName] = useState("");
  const [contest, setContest] = useState("cumcm");
  const [category, setCategory] = useState<WorkspaceCategory>("competition");
  const [confirmMode, setConfirmMode] = useState<ConfirmMode>("manual");
  const [files, setFiles] = useState<File[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (!open) return null;

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    const dropped = Array.from(e.dataTransfer.files || []);
    if (dropped.length > 0) setFiles((prev) => [...prev, ...dropped]);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError("请填写项目名称");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      const res = await api.createWorkspace({
        name: name.trim(),
        contest,
        category,
        u1_confirm_mode: confirmMode,
        files,
      });
      setName("");
      setFiles([]);
      onCreated(res.workspace.project_id);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" onClick={(e) => e.stopPropagation()} data-testid="create-project-modal">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
          <h3 style={{ margin: 0, fontSize: 18 }}>新建全自动项目</h3>
          <button className="btn btn-sm" style={{ border: "none" }} onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <label style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <span style={{ fontWeight: 600 }}>项目名称</span>
            <input
              className="input"
              data-testid="new-project-name"
              placeholder="例如：2026国赛A题_产线多目标调度"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </label>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 160px", gap: 12 }}>
            <label style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <span style={{ fontWeight: 600 }}>赛事模板包（单源版心/语言/AI说明）</span>
              <select
                className="select"
                data-testid="new-project-contest"
                value={contest}
                onChange={(e) => setContest(e.target.value)}
              >
                {CONTEST_OPTIONS.map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </label>

            <label style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <span style={{ fontWeight: 600 }}>项目分类</span>
              <select
                className="select"
                value={category}
                onChange={(e) => setCategory(e.target.value as WorkspaceCategory)}
              >
                <option value="competition">竞赛</option>
                <option value="academic">学术写作</option>
                <option value="research">科研</option>
              </select>
            </label>
          </div>

          <div>
            <div style={{ fontWeight: 600, marginBottom: 6 }}>U1 审题确认模式</div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
              <label
                className="card"
                style={{
                  padding: "10px 12px",
                  cursor: "pointer",
                  borderColor: confirmMode === "manual" ? "var(--brand)" : "var(--border)",
                }}
              >
                <input
                  type="radio"
                  name="confirmMode"
                  checked={confirmMode === "manual"}
                  onChange={() => setConfirmMode("manual")}
                />{" "}
                <strong>人工确认（推荐）</strong>
                <div className="muted" style={{ fontSize: 12, marginTop: 2 }}>
                  U1/U2 完成后暂停展示规格与方案卡，核对无误再继续。
                </div>
              </label>
              <label
                className="card"
                style={{
                  padding: "10px 12px",
                  cursor: "pointer",
                  borderColor: confirmMode === "auto" ? "var(--brand)" : "var(--border)",
                }}
              >
                <input
                  type="radio"
                  name="confirmMode"
                  checked={confirmMode === "auto"}
                  onChange={() => setConfirmMode("auto")}
                />{" "}
                <strong>全自动确认（无人值守）</strong>
                <div className="muted" style={{ fontSize: 12, marginTop: 2 }}>
                  通过机械探针且无物理硬错时自动直通，适合夜间跑题。
                </div>
              </label>
            </div>
          </div>

          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
            style={{
              border: "1.5px dashed var(--border-strong)",
              borderRadius: 10,
              padding: "18px 14px",
              textAlign: "center",
              background: "var(--bg-subtle)",
            }}
          >
            <Upload size={18} style={{ marginBottom: 4 }} />
            <div style={{ fontSize: 13 }}>
              拖拽原始赛题与数据附件至此（写入只读 <span className="mono">产物/原始数据/</span>）
            </div>
            <input
              type="file"
              multiple
              style={{ marginTop: 8, fontSize: 12 }}
              onChange={(e) => setFiles(Array.from(e.target.files || []))}
            />
            {files.length > 0 && (
              <div style={{ marginTop: 8, fontSize: 12, textAlign: "left" }}>
                已选 {files.length} 个文件：{files.map((f) => f.name).join("、")}
              </div>
            )}
          </div>

          {error && <div className="badge badge-red" style={{ padding: "8px 12px" }}>{error}</div>}

          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginTop: 4 }}>
            <button type="button" className="btn" onClick={onClose}>
              取消
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting} data-testid="submit-create-project">
              {submitting ? "创建中..." : "创建并进入工作台"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
