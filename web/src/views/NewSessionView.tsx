/* New modeling session wizard for selecting contest template, uploading files, and launching a workspace. */

import { useRef, useState } from "react";
import { DEFAULT_CONTESTS } from "../data/constants";
import { fmtBytes } from "../lib/format";
import { useStudio } from "../state/StudioContext";
import type { ConfirmMode } from "../types/studio";

export function NewSessionView() {
  const {
    draftUploads,
    setDraftUploads,
    newWorkName,
    setNewWorkName,
    newContest,
    setNewContest,
    newOutputDir,
    setNewOutputDir,
    newConfirmMode,
    setNewConfirmMode,
    openDirPicker,
    startNewModeling,
  } = useStudio();

  const folderInputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);

  const acceptFiles = (files: FileList | File[]) => {
    const arr = Array.from(files);
    if (!arr.length) return;
    setDraftUploads(
      arr.map((f) => ({
        name: (f as File & { webkitRelativePath?: string }).webkitRelativePath || f.name,
        size: fmtBytes(f.size),
        file: f,
      })),
    );
  };

  return (
    <div className="scroll-page">
      <div className="page-inner" style={{ maxWidth: 880, display: "flex", flexDirection: "column", gap: 18 }}>
        <div>
          <h1 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 24 }}>新建建模</h1>
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div>
            <div style={{ fontWeight: 600, marginBottom: 8 }}>1. 选择赛事模板</div>
            <div className="grid-3">
              {DEFAULT_CONTESTS.map((c) => {
                const picked = newContest === c.id;
                return (
                  <button
                    key={c.id}
                    type="button"
                    className="card"
                    style={{
                      textAlign: "left",
                      cursor: "pointer",
                      padding: 13,
                      borderColor: picked ? "var(--brand)" : "var(--border)",
                      background: picked ? "var(--brand-soft)" : "var(--bg-surface)",
                    }}
                    onClick={() => setNewContest(c.id)}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 5 }}>
                      <strong style={{ fontSize: 13.5 }}>{c.short}</strong>
                      <span className={`badge ${picked ? "badge-brand" : "badge-gray"}`}>{c.lang}</span>
                    </div>
                    <div className="muted" style={{ fontSize: 11.5, lineHeight: 1.45 }}>
                      {c.desc}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
              <span style={{ fontWeight: 600 }}>2. 上传赛题与数据文件夹</span>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setDraftUploads([
                    { name: "2026_MCM_Problem_C.pdf", size: "1.4 MB" },
                    { name: "microgrid_load_hourly.csv", size: "620 KB" },
                    { name: "weather_solar_2025.xlsx", size: "380 KB" },
                  ]);
                  setNewWorkName("2026 MCM C 题 · 新建实验");
                }}
              >
                载入示例赛题文件夹
              </button>
            </div>
            <div
              className={`dropzone${dragOver ? " is-drag-over" : ""}`}
              onClick={() => folderInputRef.current?.click()}
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                if (e.dataTransfer.files?.length) acceptFiles(e.dataTransfer.files);
              }}
            >
              <div style={{ fontWeight: 600, marginBottom: 4 }}>拖拽赛题文件夹到此处，或点击选择文件夹</div>
              <div className="muted" style={{ fontSize: 12, marginBottom: 10 }}>
                支持 PDF 题干、CSV / Excel 附件与代码
              </div>
              <input
                ref={folderInputRef}
                type="file"
                multiple
                style={{ display: "none" }}
                {...({ webkitdirectory: "" } as React.InputHTMLAttributes<HTMLInputElement>)}
                onChange={(e) => {
                  if (e.target.files) acceptFiles(e.target.files);
                }}
              />
              <button
                type="button"
                className="btn btn-sm"
                onClick={(e) => {
                  e.stopPropagation();
                  folderInputRef.current?.click();
                }}
              >
                选择文件夹
              </button>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 8 }}>
              {draftUploads.map((f, idx) => (
                <div
                  key={`${f.name}-${idx}`}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    padding: "7px 10px",
                    border: "1px solid var(--border)",
                    borderRadius: "var(--radius-sm)",
                    background: "var(--bg-surface)",
                    fontSize: 12.5,
                  }}
                >
                  <span className="mono">📄 {f.name}</span>
                  <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <span className="muted mono">{f.size}</span>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => setDraftUploads(draftUploads.filter((_, i) => i !== idx))}
                    >
                      移除
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="grid-2">
            <div>
              <div style={{ fontWeight: 600, marginBottom: 6, fontSize: 13 }}>3. 作品名称</div>
              <input
                className="input"
                placeholder="例如：2026 美赛 C 题 · 城市微电网"
                value={newWorkName}
                onChange={(e) => setNewWorkName(e.target.value)}
              />
            </div>
            <div>
              <div style={{ fontWeight: 600, marginBottom: 6, fontSize: 13 }}>4. 推进方式</div>
              <select
                className="select"
                value={newConfirmMode}
                onChange={(e) => setNewConfirmMode(e.target.value as ConfirmMode)}
              >
                <option value="manual">关键节点人工确认</option>
                <option value="auto">全自动连续完成</option>
              </select>
            </div>
          </div>

          <div>
            <div style={{ fontWeight: 600, marginBottom: 6, fontSize: 13 }}>5. 保存位置</div>
            <div style={{ display: "flex", gap: 8 }}>
              <input
                className="input mono"
                value={newOutputDir}
                onChange={(e) => setNewOutputDir(e.target.value)}
              />
              <button type="button" className="btn" onClick={() => openDirPicker("new")}>
                浏览
              </button>
            </div>
          </div>

          <div style={{ display: "flex", justifyContent: "flex-end", paddingTop: 6, borderTop: "1px solid var(--border)" }}>
            <button type="button" className="btn btn-primary" onClick={() => void startNewModeling()}>
              ▶ 开始建模并进入工作区
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
