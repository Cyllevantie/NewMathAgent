/* Workspace file viewer: rendered Markdown, PDF/raw media, Excel sheets, and zip archive browsing. */

import { useEffect, useMemo, useState } from "react";
import {
  fetchWorkspaceArchiveListing,
  fetchWorkspaceArchiveText,
  fetchWorkspaceDocumentContent,
  fetchWorkspaceExcelPreview,
  workspaceDocumentRawUrl,
  type BackendArchiveEntry,
  type BackendExcelPreview,
} from "../../api/client";
import { useStudio } from "../../state/StudioContext";
import type { ViewerWindow } from "../../types/studio";
import { MarkdownPreview } from "./MarkdownPreview";

const EXCEL_EXTS = new Set([".xlsx", ".xlsm", ".xltx", ".xltm", ".xls"]);
const MARKDOWN_EXTS = new Set([".md", ".markdown"]);
const TEXT_EXTS = new Set([".txt", ".json", ".py", ".m", ".csv", ".tex", ".yaml", ".yml", ".log", ".xml", ".html", ".css", ".js", ".ts", ".tsx"]);
const IMAGE_EXTS = new Set([".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".bmp"]);
const ARCHIVE_EXTS = new Set([".zip"]);

function extOf(path: string): string {
  const match = /\.([a-z0-9]+)$/i.exec(path || "");
  return match ? `.${match[1].toLowerCase()}` : "";
}

function kindOf(ext: string, fallback?: string): string {
  if (fallback) return fallback;
  if (MARKDOWN_EXTS.has(ext)) return "markdown";
  if (ext === ".pdf") return "pdf";
  if (EXCEL_EXTS.has(ext)) return "excel";
  if (ARCHIVE_EXTS.has(ext)) return "archive";
  if (IMAGE_EXTS.has(ext)) return "image";
  if (TEXT_EXTS.has(ext)) return "text";
  return "binary";
}

function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function FileViewerBody({ vw }: { vw: ViewerWindow }) {
  const { openFileLocation, openTextRevise } = useStudio();
  const projectId = vw.projectId || "";
  const sourcePath = vw.sourcePath || vw.title;
  const isWorkspaceFile = Boolean(projectId && vw.artifactPath);
  const baseExt = vw.ext || extOf(sourcePath);
  const baseKind = kindOf(baseExt, vw.previewKind);

  const [archivePrefix, setArchivePrefix] = useState("");
  const [archiveEntries, setArchiveEntries] = useState<BackendArchiveEntry[]>([]);
  const [archiveParent, setArchiveParent] = useState("");
  const [archiveLoading, setArchiveLoading] = useState(false);
  const [entryPath, setEntryPath] = useState("");
  const [entryText, setEntryText] = useState("");
  const [entryTruncated, setEntryTruncated] = useState(false);
  const [excel, setExcel] = useState<BackendExcelPreview | null>(null);
  const [excelSheet, setExcelSheet] = useState("");
  const [excelLoading, setExcelLoading] = useState(false);
  const [textContent, setTextContent] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setArchivePrefix("");
    setArchiveEntries([]);
    setArchiveParent("");
    setEntryPath("");
    setEntryText("");
    setEntryTruncated(false);
    setExcel(null);
    setExcelSheet("");
    setTextContent("");
    setError("");
  }, [vw.id, vw.projectId, vw.artifactPath, vw.title]);

  useEffect(() => {
    if (!isWorkspaceFile) return;
    let cancelled = false;
    if (baseKind === "archive") {
      setArchiveLoading(true);
      fetchWorkspaceArchiveListing(projectId, sourcePath, archivePrefix)
        .then((res) => {
          if (cancelled) return;
          setArchiveEntries(res.entries || []);
          setArchiveParent(res.parent || "");
          setError("");
        })
        .catch((err) => {
          if (!cancelled) setError(err instanceof Error ? err.message : String(err));
        })
        .finally(() => {
          if (!cancelled) setArchiveLoading(false);
        });
      return () => {
        cancelled = true;
      };
    }
    if (baseKind === "markdown" || baseKind === "text") {
      if (vw.readableText === false) {
        setError("该文件超过纯文本预览上限，请下载后查看。");
        return;
      }
      setLoading(true);
      fetchWorkspaceDocumentContent(projectId, sourcePath)
        .then((res) => {
          if (cancelled) return;
          setTextContent(res.content || "");
          setError("");
        })
        .catch((err) => {
          if (!cancelled) setError(err instanceof Error ? err.message : String(err));
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
      return () => {
        cancelled = true;
      };
    }
    if (baseKind === "excel") {
      setExcelLoading(true);
      fetchWorkspaceExcelPreview(projectId, sourcePath, { sheet: excelSheet })
        .then((res) => {
          if (cancelled) return;
          setExcel(res);
          if (!excelSheet) setExcelSheet(res.sheet);
          setError("");
        })
        .catch((err) => {
          if (!cancelled) setError(err instanceof Error ? err.message : String(err));
        })
        .finally(() => {
          if (!cancelled) setExcelLoading(false);
        });
    }
    return () => {
      cancelled = true;
    };
  }, [isWorkspaceFile, projectId, sourcePath, baseKind, vw.readableText, archivePrefix, excelSheet]);

  const entryExt = extOf(entryPath);
  const entryKind = kindOf(entryExt);
  const entryRawUrl = useMemo(
    () => (isWorkspaceFile && entryPath ? workspaceDocumentRawUrl(projectId, sourcePath, { entry: entryPath, inline: true }) : ""),
    [isWorkspaceFile, projectId, sourcePath, entryPath],
  );

  useEffect(() => {
    if (!isWorkspaceFile || !entryPath) return;
    let cancelled = false;
    if (entryKind === "excel") {
      setExcelLoading(true);
      fetchWorkspaceExcelPreview(projectId, sourcePath, { entry: entryPath, sheet: excelSheet })
        .then((res) => {
          if (cancelled) return;
          setExcel(res);
          setError("");
        })
        .catch((err) => {
          if (!cancelled) setError(err instanceof Error ? err.message : String(err));
        })
        .finally(() => {
          if (!cancelled) setExcelLoading(false);
        });
      return () => {
        cancelled = true;
      };
    }
    if (entryKind === "markdown" || entryKind === "text") {
      setLoading(true);
      fetchWorkspaceArchiveText(projectId, sourcePath, entryPath)
        .then((res) => {
          if (cancelled) return;
          setEntryText(res.content || "");
          setEntryTruncated(Boolean(res.truncated));
          setError("");
        })
        .catch((err) => {
          if (!cancelled) setError(err instanceof Error ? err.message : String(err));
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
      return () => {
        cancelled = true;
      };
    }
    return () => {
      cancelled = true;
    };
  }, [isWorkspaceFile, projectId, sourcePath, entryPath, entryKind, excelSheet]);

  const rawUrl = isWorkspaceFile
    ? workspaceDocumentRawUrl(projectId, sourcePath, { entry: entryPath || undefined, inline: true })
    : "";
  const downloadUrl = isWorkspaceFile
    ? workspaceDocumentRawUrl(projectId, sourcePath, { entry: entryPath || undefined, inline: false })
    : "";

  const renderExcel = () => {
    if (excelLoading && !excel) return <div className="file-viewer-hint">正在读取 Excel…</div>;
    if (!excel) return null;
    return (
      <div className="file-excel-preview">
        <div className="file-excel-tabs">
          {excel.sheets.map((name) => (
            <button
              key={name}
              type="button"
              className={`btn btn-sm ${name === excel.sheet ? "btn-primary" : ""}`}
              onClick={() => {
                setExcelSheet(name);
                if (entryPath) {
                  setExcelLoading(true);
                  fetchWorkspaceExcelPreview(projectId, sourcePath, { entry: entryPath, sheet: name })
                    .then((res) => setExcel(res))
                    .finally(() => setExcelLoading(false));
                }
              }}
            >
              {name}
            </button>
          ))}
        </div>
        <div className="file-excel-scroll">
          <table className="file-excel-table">
            <tbody>
              {excel.rows.map((row, ri) => (
                <tr key={ri}>
                  {row.map((cell, ci) => (
                    <td key={ci}>{cell === null || cell === undefined ? "" : String(cell)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {excel.truncated && (
          <div className="file-viewer-hint">
            仅显示前 {excel.max_rows} 行、{excel.max_cols} 列，完整内容请下载原文件。
          </div>
        )}
      </div>
    );
  };

  const renderBody = () => {
    if (!isWorkspaceFile) {
      return (
        <pre className="mono file-viewer-pre" data-selectable-doc="file" data-doc-file-id={vw.fileId || ""} data-doc-file={vw.title}>
          {vw.content || ""}
        </pre>
      );
    }
    if (error) {
      return (
        <div className="file-viewer-error">
          <div>{error}</div>
          <a className="btn btn-sm" href={downloadUrl} style={{ textDecoration: "none" }}>
            ⬇ 下载文件
          </a>
        </div>
      );
    }
    if (baseKind === "archive") {
      if (entryPath) {
        return (
          <div className="file-archive-entry">
            <div className="file-archive-toolbar">
              <button type="button" className="btn btn-sm" onClick={() => setEntryPath("")}>
                ← 返回压缩包目录
              </button>
              <span className="mono muted truncate" style={{ fontSize: 12 }}>
                {entryPath}
              </span>
            </div>
            {entryKind === "excel" && renderExcel()}
            {entryKind === "markdown" && (
              loading ? <div className="file-viewer-hint">正在加载…</div> : (
                <>
                  <MarkdownPreview content={entryText} />
                  {entryTruncated && <div className="file-viewer-hint">内容较长，仅显示前部分。</div>}
                </>
              )
            )}
            {entryKind === "text" && (
              loading ? <div className="file-viewer-hint">正在加载…</div> : (
                <pre className="mono file-viewer-pre">{entryText}</pre>
              )
            )}
            {entryKind === "pdf" && (
              <iframe className="file-pdf-frame" title={entryPath} src={entryRawUrl} />
            )}
            {entryKind === "image" && <img className="file-image-preview" src={entryRawUrl} alt={entryPath} />}
            {entryKind === "binary" && (
              <div className="file-viewer-error">
                <div>该压缩包内文件暂不支持在线预览，请下载原文件或压缩包。</div>
                <a className="btn btn-sm" href={entryRawUrl.replace("inline=true", "inline=false")} style={{ textDecoration: "none" }}>
                  ⬇ 下载该文件
                </a>
              </div>
            )}
          </div>
        );
      }
      return (
        <div className="file-archive-browser">
          <div className="file-archive-toolbar">
            {archivePrefix ? (
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => setArchivePrefix(archiveParent ? `${archiveParent}/` : "")}
              >
                ← 上级目录
              </button>
            ) : (
              <span className="badge badge-brand">根目录</span>
            )}
            <span className="mono muted truncate" style={{ fontSize: 12 }}>
              {archivePrefix || "/"}
            </span>
          </div>
          {archiveLoading ? (
            <div className="file-viewer-hint">正在读取压缩包目录…</div>
          ) : archiveEntries.length === 0 ? (
            <div className="file-viewer-hint">压缩包为空或没有可显示文件。</div>
          ) : (
            <div className="file-archive-list">
              {archiveEntries.map((item) => (
                <button
                  key={item.path}
                  type="button"
                  className="file-archive-row"
                  onClick={() => {
                    if (item.is_dir) {
                      setArchivePrefix(`${item.path}/`);
                    } else {
                      setEntryPath(item.path);
                      setExcel(null);
                      setExcelSheet("");
                      setEntryText("");
                    }
                  }}
                >
                  <span className="file-archive-icon">{item.is_dir ? "📁" : "📄"}</span>
                  <span className="mono truncate" style={{ flex: 1, textAlign: "left" }}>
                    {item.name}
                  </span>
                  {!item.is_dir && <span className="muted mono">{formatBytes(item.size_bytes)}</span>}
                </button>
              ))}
            </div>
          )}
        </div>
      );
    }
    if (baseKind === "markdown") {
      return loading ? <div className="file-viewer-hint">正在加载…</div> : <MarkdownPreview content={textContent} />;
    }
    if (baseKind === "text") {
      return loading ? <div className="file-viewer-hint">正在加载…</div> : <pre className="mono file-viewer-pre">{textContent}</pre>;
    }
    if (baseKind === "pdf") {
      return <iframe className="file-pdf-frame" title={vw.title} src={rawUrl} />;
    }
    if (baseKind === "image") {
      return <img className="file-image-preview" src={rawUrl} alt={vw.title} />;
    }
    if (baseKind === "excel") {
      return renderExcel();
    }
    return (
      <div className="file-viewer-error">
        <div>该文件为二进制格式或暂不支持在线预览。</div>
        <a className="btn btn-sm" href={downloadUrl} style={{ textDecoration: "none" }}>
          ⬇ 下载文件
        </a>
      </div>
    );
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10, minHeight: 0 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
        <span className="mono muted truncate" style={{ fontSize: 11.5, minWidth: 0, flex: 1 }}>
          📁 {sourcePath || vw.title}
          {entryPath ? ` › ${entryPath}` : ""}
        </span>
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }}>
          {isWorkspaceFile && (
            <a className="btn btn-sm" href={downloadUrl} download style={{ textDecoration: "none" }}>
              ⬇ 下载
            </a>
          )}
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => openFileLocation(sourcePath || vw.title, vw.projectId)}
          >
            📂 打开文件位置
          </button>
          {!entryPath && (
            <button
              type="button"
              className="btn btn-soft btn-sm"
              onClick={(e) => {
                const r = e.currentTarget.getBoundingClientRect();
                openTextRevise({
                  sourceFile: vw.sourceFile || vw.title,
                  fileId: vw.fileId || null,
                  loc: "全文",
                  snippet: "",
                  anchorRect: { left: r.left, top: r.top, bottom: r.bottom, width: r.width },
                });
              }}
            >
              ✎ 让 Agent 修改此文件
            </button>
          )}
        </div>
      </div>

      {renderBody()}
    </div>
  );
}
