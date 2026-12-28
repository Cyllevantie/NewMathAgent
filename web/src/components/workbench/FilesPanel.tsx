/* Deliverables and report files list shared between the inline Files tab and its detached floating window. */

import { artifactDownloadUrl, workspaceExportUrl } from "../../api/client";
import { fullPathOf } from "../../lib/format";
import { useStudio } from "../../state/StudioContext";
import { Icon } from "../common/Icon";

export function FilesPanel({ targetWork }: { targetWork?: import("../../types/studio").WorkItem } = {}) {
  const { activeWork: currentWork, openFileViewer, openFileLocation } = useStudio();
  const activeWork = targetWork || currentWork;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14, maxWidth: 860, margin: "0 auto" }}>
      <div
        className="card"
        style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}
      >
        <div style={{ minWidth: 0 }}>
          <strong style={{ fontSize: 13.5 }}>本地作品文件夹</strong>
          <div className="muted mono truncate" style={{ fontSize: 12, marginTop: 2 }}>
            {activeWork.outputDir}
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
          {!activeWork.isDemo && (
            <a
              className="btn btn-sm"
              href={workspaceExportUrl(activeWork.id)}
              download
              style={{ textDecoration: "none" }}
            >
              <Icon name="download" size={12} /> 打包导出
            </a>
          )}
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() => openFileLocation(activeWork.outputDir, activeWork.id)}
          >
            <Icon name="folder-open" size={12} /> 打开文件位置
          </button>
        </div>
      </div>

      <div className="card file-list-card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
          <strong style={{ fontSize: 13.5 }}>报告与文件产出 ({activeWork.files.length})</strong>
        </div>
        {activeWork.files.length === 0 ? (
          <div className="muted" style={{ fontSize: 12.5, padding: "12px 0" }}>
            暂无文件产出
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {activeWork.files.map((f) => {
              const fp = activeWork.isDemo ? fullPathOf(activeWork, f.name) : f.artifactPath || f.name;
              const isDeliverable = !activeWork.isDemo && Boolean(f.artifactPath?.startsWith("产物/"));
              return (
                <div
                  key={f.id}
                  className="workspace-file-row"
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 10,
                    padding: "8px 11px",
                    border: "1px solid var(--border)",
                    borderRadius: "var(--radius-sm)",
                    background: "var(--bg-log)",
                    cursor: "pointer",
                  }}
                  role="button"
                  tabIndex={0}
                  onClick={() => openFileViewer(f, activeWork)}
                  onKeyDown={(e) => {
                    if (e.target !== e.currentTarget) return;
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      openFileViewer(f, activeWork);
                    }
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                    <span className="badge badge-brand" style={{ fontSize: 10.5 }}>
                      {f.kind}
                    </span>
                    <span className="mono file-row-name" title={f.name} style={{ fontSize: 12.5, fontWeight: 500 }}>
                      {f.name}
                    </span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }}>
                    <span className="badge badge-gray" style={{ fontSize: 10.5 }}>
                      {f.stage}
                    </span>
                    <span className="muted mono" style={{ fontSize: 11.5 }}>
                      {f.size}
                    </span>
                    {isDeliverable && f.artifactPath && (
                      <a
                        className="btn icon-btn-xs"
                        title="下载此文件"
                        href={artifactDownloadUrl(activeWork.id, f.artifactPath)}
                        download
                        style={{ textDecoration: "none" }}
                        onClick={(e) => e.stopPropagation()}
                      >
                        <Icon name="download" size={12} />
                      </a>
                    )}
                    <button
                      type="button"
                      className="btn icon-btn-xs"
                      title="打开文件位置"
                      onClick={(e) => {
                        e.stopPropagation();
                        openFileLocation(fp, activeWork.id);
                      }}
                    >
                      <Icon name="folder-open" size={12} />
                    </button>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        openFileViewer(f, activeWork);
                      }}
                    >
                      查看
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
