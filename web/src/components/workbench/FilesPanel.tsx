/* Deliverables and report files list shared between the inline Files tab and its detached floating window. */

import { uiKey, useSessionUi } from "../../hooks/useSessionUi";
import type { FileItem } from "../../types/studio";
import { artifactDownloadUrl, workspaceExportUrl } from "../../api/client";
import { fullPathOf } from "../../lib/format";
import { useStudio } from "../../state/StudioContext";
import { Icon } from "../common/Icon";

export function findFinalPaper(files: FileItem[]): FileItem | undefined {
  const pdf = (file: FileItem) => /\.pdf$/i.test(file.artifactPath || file.name);
  return files.find((file) => pdf(file) && /(^|\/)产物\/论文\//.test(file.artifactPath || file.name))
    || files.find((file) => pdf(file) && file.kind === "论文");
}

export function FilesPanel({ targetWork }: { targetWork?: import("../../types/studio").WorkItem } = {}) {
  const { activeWork: currentWork, openFileViewer, openFileLocation, workspaceDetailStatus } = useStudio();
  const activeWork = targetWork || currentWork;
  const [query, setQuery] = useSessionUi(uiKey("work", activeWork.id, "file-search"), "");
  const [type, setType] = useSessionUi(uiKey("work", activeWork.id, "file-type"), "");
  const [stage, setStage] = useSessionUi(uiKey("work", activeWork.id, "file-stage"), "");
  const clean = query.trim().toLowerCase();
  const filtered = activeWork.files.filter((file) => (!type || type === file.kind) && (!stage || stage === file.stage)
    && (!clean || (file.name + " " + (file.artifactPath || "")).toLowerCase().includes(clean)));
  const finalPaper = findFinalPaper(activeWork.files);
  const aiNote = activeWork.files.find((file) => file.kind === "AI说明" && /\.pdf$/i.test(file.name));
  const hasSupport = activeWork.files.some((file) => file.kind === "支持材料");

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
          {finalPaper && <button type="button" className="btn btn-sm btn-soft" onClick={() => openFileViewer(finalPaper, activeWork)}>查看终稿 PDF</button>}
          {aiNote && <button type="button" className="btn btn-sm" onClick={() => openFileViewer(aiNote, activeWork)}>AI 使用说明</button>}
          {hasSupport && <button type="button" className="btn btn-sm" onClick={() => {
            setType("支持材料"); setStage(""); setQuery("");
          }}>支持材料</button>}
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
        <strong style={{ fontSize: 13.5 }}>报告与文件产出</strong>
        <div className="workspace-file-filters">
          <input className="input" aria-label="搜索文件名" placeholder="搜索文件名…" value={query} onChange={(event) => setQuery(event.target.value)} />
          <select className="select" aria-label="文件类型" value={type} onChange={(event) => setType(event.target.value)}>
            <option value="">全部类型</option>
            {[...new Set(activeWork.files.map((file) => file.kind))].map((kind) => <option key={kind}>{kind}</option>)}
          </select>
          <select className="select" aria-label="产出阶段" value={stage} onChange={(event) => setStage(event.target.value)}>
            <option value="">全部阶段</option>
            {[...new Set(activeWork.files.map((file) => file.stage))].map((unit) => <option key={unit}>{unit}</option>)}
          </select>
        </div>
        {filtered.length === 0 ? (
          <div className="muted" role="status" style={{ fontSize: 12.5, padding: "12px 0" }}>
            {activeWork.files.length ? "没有匹配的文件" : workspaceDetailStatus === "loading" ? "正在读取文件…" : "暂无文件产出"}
            {activeWork.files.length > 0 && <button type="button" className="btn btn-sm" onClick={() => {
              setQuery(""); setType(""); setStage("");
            }}>清空筛选</button>}
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {filtered.map((f) => {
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
                    flexWrap: "wrap",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                    <span className="badge badge-brand" style={{ fontSize: 10.5 }}>
                      {f.kind}
                    </span>
                    <button type="button" className="workspace-file-name mono file-row-name" title={f.name} onClick={() => openFileViewer(f, activeWork)}>
                      {f.name}
                    </button>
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
                      >
                        <Icon name="download" size={12} />
                      </a>
                    )}
                    <button
                      type="button"
                      className="btn icon-btn-xs"
                      title="打开文件位置"
                      onClick={() => openFileLocation(fp, activeWork.id)}
                    >
                      <Icon name="folder-open" size={12} />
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
