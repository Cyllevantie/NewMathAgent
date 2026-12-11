/** Flat deliverable browser for `产物/` with conditional `AI使用说明/`, inline preview, and zip export. */

import { useState } from "react";
import { Download, Eye, FileText, Folder, Package, X } from "lucide-react";
import { api } from "../api/client";
import type { ArtifactItem, ArtifactsResponse } from "../api/types";

interface ArtifactsBrowserProps {
  projectId: string;
  data: ArtifactsResponse | null;
}

function fmtSize(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  if (bytes >= 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${bytes} B`;
}

function itemExt(item: ArtifactItem): string {
  if (item.ext) return item.ext.toLowerCase();
  const idx = (item.name || "").lastIndexOf(".");
  return idx >= 0 ? item.name.slice(idx).toLowerCase() : "";
}

export function ArtifactsBrowser({ projectId, data }: ArtifactsBrowserProps) {
  const [selectedFolder, setSelectedFolder] = useState<string>("全部");
  const [previewItem, setPreviewItem] = useState<ArtifactItem | null>(null);

  if (!data) {
    return <div className="muted">产物清单加载中...</div>;
  }

  const folders = data.folders || [];
  const items =
    selectedFolder === "全部"
      ? data.items
      : data.grouped[selectedFolder] || [];

  const isPreviewable = (item: ArtifactItem) =>
    [".pdf", ".png", ".jpg", ".jpeg", ".svg", ".webp", ".txt", ".md", ".json", ".csv"].includes(
      itemExt(item),
    );

  return (
    <div data-testid="artifacts-browser">
      <div className="toolbar-row" style={{ marginBottom: 12 }}>
        <div className="pill-group">
          <button
            className={`pill ${selectedFolder === "全部" ? "active" : ""}`}
            onClick={() => setSelectedFolder("全部")}
          >
            全部 ({data.items.length})
          </button>
          {folders.map((folder) => (
            <button
              key={folder}
              className={`pill ${selectedFolder === folder ? "active" : ""}`}
              onClick={() => setSelectedFolder(folder)}
            >
              <Folder size={12} style={{ marginRight: 4, verticalAlign: "-1px" }} />
              {folder} ({(data.grouped[folder] || []).length})
            </button>
          ))}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {!data.requires_standalone_ai_statement && (
            <span className="badge badge-blue">本赛事 AI 说明已内置论文正文，不建独立目录</span>
          )}
          <a className="btn btn-primary btn-sm" href={api.exportZipUrl(projectId)} download>
            <Package size={14} /> 打包下载 产物.zip
          </a>
        </div>
      </div>

      {items.length === 0 ? (
        <div className="card muted" style={{ textAlign: "center", padding: 32 }}>
          当前目录暂无文件，完成对应单元运行后自动汇总至此。
        </div>
      ) : (
        <div className="card" style={{ padding: 0, overflow: "hidden" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)", background: "var(--bg-subtle)" }}>
                <th style={{ padding: "9px 14px" }}>文件名</th>
                <th>归属目录</th>
                <th>大小</th>
                <th style={{ textAlign: "right", paddingRight: 14 }}>操作</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.relative_path} style={{ borderBottom: "1px solid var(--border)" }}>
                  <td style={{ padding: "9px 14px", display: "flex", alignItems: "center", gap: 8 }}>
                    <FileText size={14} className="muted" />
                    <span className="mono">{item.name}</span>
                  </td>
                  <td>
                    <span className="badge badge-gray">{item.folder}</span>
                  </td>
                  <td className="mono muted">{fmtSize(item.size_bytes)}</td>
                  <td style={{ textAlign: "right", paddingRight: 14 }}>
                    <div style={{ display: "inline-flex", gap: 6 }}>
                      {isPreviewable(item) && (
                        <button className="btn btn-sm" onClick={() => setPreviewItem(item)}>
                          <Eye size={13} /> 预览
                        </button>
                      )}
                      <a
                        className="btn btn-sm"
                        href={api.artifactDownloadUrl(projectId, item.relative_path, false)}
                        download={item.name}
                      >
                        <Download size={13} /> 下载
                      </a>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {previewItem && (
        <div className="modal-backdrop" onClick={() => setPreviewItem(null)}>
          <div className="modal-panel" style={{ maxWidth: 860 }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <strong className="mono">{previewItem.relative_path}</strong>
              <button className="btn btn-sm" onClick={() => setPreviewItem(null)}>
                <X size={15} />
              </button>
            </div>
            {[".png", ".jpg", ".jpeg", ".svg", ".webp"].includes(itemExt(previewItem)) ? (
              <img
                src={api.artifactDownloadUrl(projectId, previewItem.relative_path, true)}
                alt={previewItem.name}
                style={{ maxWidth: "100%", borderRadius: 8, border: "1px solid var(--border)" }}
              />
            ) : (
              <iframe
                title={previewItem.name}
                src={api.artifactDownloadUrl(projectId, previewItem.relative_path, true)}
                style={{ width: "100%", height: "68vh", border: "1px solid var(--border)", borderRadius: 8 }}
              />
            )}
          </div>
        </div>
      )}
    </div>
  );
}
