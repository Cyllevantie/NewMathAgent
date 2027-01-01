import { findFinalPaper } from "../../lib/finalPaper";
import { PaperProof } from "../../design/PaperProof";
import { parseCsvPreview } from "../../design/csvPreview";
/* One navigation state for files, archives and their entries. Keep the parent reachable on any failure. */
import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchWorkspaceArchiveListing, fetchWorkspaceArchiveText, fetchWorkspaceDocumentContent,
  fetchWorkspaceExcelPreview, workspaceDocumentRawUrl, type BackendArchiveListing, type BackendExcelPreview,
} from "../../api/client";
import { useStudio } from "../../state/StudioContext";
import { useRememberedScroll } from "../../hooks/useRememberedScroll";
import { uiKey, useSessionUi } from "../../hooks/useSessionUi";
import type { FileItem, ViewerWindow } from "../../types/studio";
import { ImagePreview } from "./ImagePreview";
import { Icon } from "../common/Icon";
import { PythonCodeView } from "./PythonCodeView";

const MarkdownPreview = lazy(() => import("./MarkdownPreview").then(m => ({ default: m.MarkdownPreview })));
const PdfPreview = lazy(() => import("./PdfPreview"));

function kindOf(path: string) {
  const ext = path.split(".").pop()?.toLowerCase() || "";
  if (["md", "markdown"].includes(ext)) return "markdown";
  if (ext === "pdf") return "pdf";
  if (["xlsx", "xlsm", "xltx", "xltm", "xls"].includes(ext)) return "excel";
  if (ext === "zip") return "archive";
  if (["png", "jpg", "jpeg", "webp", "gif", "svg", "bmp", "avif"].includes(ext)) return "image";
  if (["txt", "json", "jsonl", "py", "m", "csv", "tex", "yaml", "yml", "log", "xml", "html", "css", "js", "ts", "tsx"].includes(ext)) return "text";
  return "binary";
}

function formatBytes(bytes: number) {
  if (bytes < 1024) return bytes + " B";
  return bytes < 1048576 ? (bytes / 1024).toFixed(1) + " KB" : (bytes / 1048576).toFixed(1) + " MB";
}

function Excel({ data, select }: { data: BackendExcelPreview; select: (sheet: string) => void }) {
  return <div className="file-excel-preview">
    <div className="file-excel-tabs">{data.sheets.map(name => (
      <button key={name} className={"btn btn-sm " + (name === data.sheet ? "btn-primary" : "")}
        onClick={() => select(name)}>{name}</button>
    ))}</div>
    <div className="file-excel-scroll"><table className="file-excel-table"><tbody>
      {data.rows.map((row, i) => <tr key={i}>{row.map((cell, j) => <td key={j}>{String(cell ?? "")}</td>)}</tr>)}
    </tbody></table></div>
    {data.truncated && <div className="file-viewer-hint">仅显示前 {data.max_rows} 行、{data.max_cols} 列。</div>}
  </div>;
}

function FileContent({ vw, entry, version, finalPaper, projectFiles, onOpenFile }: {
  vw: ViewerWindow;
  entry: string;
  version: string;
  finalPaper?: boolean;
  projectFiles: FileItem[];
  onOpenFile: (f: FileItem) => void;
}) {
  const project = vw.projectId || "";
  const path = vw.artifactPath || vw.sourcePath;
  const kind = entry ? kindOf(entry) : vw.previewKind || kindOf(path);
  const [displayedVersion, setDisplayedVersion] = useState(version);
  const docVersion = kind === "pdf" && displayedVersion ? displayedVersion : version;
  const newerPdf = kind === "pdf" && !!docVersion && !!version && docVersion !== version;
  useEffect(() => {
    if (kind === "pdf" && !displayedVersion && version) setDisplayedVersion(version);
  }, [kind, version, displayedVersion]);
  const [sheet, setSheet] = useSessionUi(uiKey("preview", vw.id, entry, "sheet"), "");
  const [data, setData] = useState<{ text?: string; excel?: BackendExcelPreview; truncated?: boolean }>({});
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const text = vw.artifactPath ? data.text : vw.content || "";
  const isCsv = /\.csv$/i.test(entry || path);
  const csvPreview = useMemo(
    () => (isCsv && text !== undefined ? parseCsvPreview(text) : null),
    [isCsv, text],
  );
  const textScroll = useRef<HTMLDivElement>(null);
  useRememberedScroll(textScroll, uiKey("preview", vw.id, entry, "text-scroll"),
    !error && text !== undefined && (kind === "markdown" || kind === "text"));
  const url = workspaceDocumentRawUrl(project, path, { entry, version: docVersion });
  const download = workspaceDocumentRawUrl(project, path, { entry, inline: false, version: docVersion || undefined });
  useEffect(() => {
    if (!project || !vw.artifactPath) return;
    let live = true;
    setError("");
    setData({});
    async function read() {
      if (kind === "excel") {
        const excel = await fetchWorkspaceExcelPreview(project, path, { entry, sheet });
        if (live) setData({ excel });
      } else if (kind === "markdown" || kind === "text") {
        if (!entry && vw.readableText === false) throw new Error("该文件超过纯文本预览上限，请下载后查看。");
        const result = entry ? await fetchWorkspaceArchiveText(project, path, entry)
          : await fetchWorkspaceDocumentContent(project, path);
        if (live) setData({ text: result.content, truncated: "truncated" in result && Boolean(result.truncated) });
      }
    }
    read().catch(e => { if (live) setError(e.message || "读取文件失败"); });
    return () => { live = false; };
  }, [project, path, entry, kind, sheet, vw.artifactPath, vw.readableText, version, retry]);

  const linkedImage = useCallback((value: string) => {
    if (!value || /^([a-z]+:|[/\\])/i.test(value)) return;
    const parts = (entry || path).split("/").slice(0, -1);
    let name;
    try { name = decodeURIComponent(value); } catch { return; }
    for (const part of name.replace(/\\/g, "/").split("/")) {
      if (part === "..") { if (parts.length <= (entry ? 0 : 1)) return; parts.pop(); }
      else if (part && part !== ".") parts.push(part);
    }
    const target = parts.join("/");
    if (kindOf(target) !== "image") return;
    return workspaceDocumentRawUrl(project, entry ? path : target, { entry: entry ? target : "", version });
  }, [entry, path, project, version]);
  if (error) return <div className="file-viewer-error" role="alert">{error}
    <button className="btn btn-sm" onClick={() => setRetry(i => i+1)}>重试</button></div>;
  if (kind === "image") return <ImagePreview key={url} url={url} name={entry || vw.title} download={download} />;
  if (kind === "pdf") {
    if (!vw.artifactPath) return <div className="file-text-scroll"><p>{text || "此文件暂无本地 PDF 预览。"}</p></div>;
    return <div className="pdf-content">
      {(newerPdf || finalPaper) && <div className="proof-bar">
        {finalPaper && <PaperProof readerId={vw.id} version={docVersion} />}
        {newerPdf && <div className="pdf-version-note" role="status">
          有更新的 PDF
          <button type="button" className="btn btn-sm btn-soft" onClick={() => setDisplayedVersion(version)}>打开新版</button>
        </div>}
      </div>}
      <PdfPreview key={url} url={url} title={entry || vw.title} resumeKey={vw.id + ":" + entry} />
    </div>;
  }
  if (kind === "excel" && data.excel) return <Excel data={data.excel} select={setSheet} />;
  if (kind === "binary" || kind === "archive") return <div className="file-viewer-hint">暂不支持该格式的在线预览，请下载原文件。</div>;
  if (text === undefined) return <div className="file-viewer-hint">正在读取文件…</div>;
  if (csvPreview) {
    const { rows, truncated } = csvPreview;
    const [header, ...records] = rows;
    return <div className="file-text-scroll" ref={textScroll}>
      {header ? <table className="csv-preview">
        <thead><tr>{header.map((value, index) => <th scope="col" key={index}>{value || "列 " + (index + 1)}</th>)}</tr></thead>
        <tbody>{records.map((row, index) => <tr key={index}>{row.map((value, col) => <td key={col}>{value}</td>)}</tr>)}</tbody>
      </table> : <div className="file-viewer-hint">该表格为空。</div>}
      {(truncated || data.truncated) && <div className="file-viewer-hint">这里只显示部分数据。下载原文件查看完整表格。</div>}
    </div>;
  }
  return <div className="file-text-scroll" ref={textScroll}>
    {kind === "markdown" ? (
        <MarkdownPreview
          content={text}
          imageUrl={linkedImage}
          onFileLink={(rel) => openMarkdownFileLink(rel, path, entry, projectFiles, onOpenFile)}
        />
      ) : /\.pyi?$/i.test(entry || path) ? (
        <PythonCodeView text={text} />
      ) : <pre className="mono file-viewer-pre">{text}</pre>}
    {data.truncated && <div className="file-viewer-hint">内容较长，仅显示前部分。</div>}
  </div>;
}

function openMarkdownFileLink(
  raw: string,
  docPath: string,
  entry: string,
  files: FileItem[],
  openFile: (f: FileItem) => void,
) {
  let clean = raw.replace(/\\/g, "/").replace(/^\.\//, "");
  try {
    clean = decodeURIComponent(clean);
  } catch {
    /* ignore malformed URI */
  }
  const base = clean.split("/").pop() || clean;
  const matched = files.find((f) => (f.artifactPath || f.name) === clean || f.name === clean)
    || files.find((f) => (f.artifactPath || f.name).endsWith("/" + clean))
    || files.find((f) => (f.name || "").split("/").pop() === base);
  if (matched) {
    openFile(matched);
    return;
  }
  const baseDir = (entry ? docPath + "/" + entry : docPath).split("/").slice(0, -1);
  for (const part of clean.split("/")) {
    if (part === "..") {
      if (baseDir.length > 1) baseDir.pop();
    } else if (part && part !== ".") {
      baseDir.push(part);
    }
  }
  const relPath = baseDir.join("/");
  if (!relPath) return;
  openFile({
    id: "mdlink-" + relPath,
    name: relPath.split("/").pop() || relPath,
    kind: "文件",
    size: "",
    stage: "",
    content: "",
    artifactPath: relPath,
    ext: "." + (relPath.split(".").pop() || "").toLowerCase(),
  });
}

export function FileViewerBody({ vw }: { vw: ViewerWindow }) {
  const { activeWork, works, workspaceDetailStatus, openFileLocation, openTextRevise, openFileViewer } = useStudio();
  const project = vw.projectId || "";
  const path = vw.artifactPath || vw.sourcePath || vw.title;
  const remote = Boolean(vw.artifactPath && project);
  const archive = remote && (vw.previewKind || kindOf(path)) === "archive";
  const [prefix, setPrefix] = useSessionUi(uiKey("preview", vw.id, "archive-directory"), "");
  const [listing, setListing] = useState<BackendArchiveListing>();
  const [entry, setEntry] = useSessionUi(uiKey("preview", vw.id, "archive-entry"), "");
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const current = activeWork.id === project;
  const owner = current ? activeWork : works.find((work) => work.id === project);
  const isVirtualMdLink = Boolean(vw.fileId?.startsWith("mdlink-") || vw.fileId?.startsWith("mention-"));
  const file = remote ? owner?.files.find((item) => item.artifactPath === path) : undefined;
  const latestPaper = owner && findFinalPaper(owner.files);
  const [wasFinalPaper, setWasFinalPaper] = useState(Boolean(file && latestPaper?.id === file.id));
  useEffect(() => {
    if (file && latestPaper?.id === file.id) setWasFinalPaper(true);
  }, [file?.id, latestPaper?.id]);
  const replacement = wasFinalPaper && !file && latestPaper?.artifactPath && latestPaper.artifactPath !== path
    ? latestPaper : undefined;
  const version = file?.version || "";
  const viewName = entry || path;
  const download = workspaceDocumentRawUrl(project, replacement?.artifactPath || path, {
    entry, inline: false, version: replacement?.version || version || undefined,
  });
  const images = (listing?.entries || []).filter(f => !f.is_dir && kindOf(f.path) === "image");
  const imageIndex = images.findIndex(f => f.path === entry);
  const step = (n: number) => { if (images[imageIndex+n]) setEntry(images[imageIndex+n].path); };

  useEffect(() => {
    if (!archive) return;
    let live = true;
    setListing(undefined);
    setError("");
    fetchWorkspaceArchiveListing(project, path, prefix)
      .then(res => { if (live) setListing(res); })
      .catch(err => { if (live) setError(err.message || "目录读取失败"); });
    return () => { live = false; };
  }, [project, path, prefix, archive, retry, version]);

  return <div className="file-reader">
    <div className="file-reader-bar">
      <span className="mono muted truncate" title={path}>{path}</span>
      {remote && <a className="btn btn-sm" href={download} download>{entry ? "下载此文件" : kindOf(path) === "pdf" ? "下载最新 PDF" : "下载"}</a>}
      <button className="btn btn-sm" onClick={() => openFileLocation(path, project)}>打开位置</button>
      {current && !archive && <button className="btn btn-soft btn-sm" onClick={e => {
        const { left, top, bottom, width } = e.currentTarget.getBoundingClientRect();
        openTextRevise({ sourceFile: vw.sourceFile || vw.title, fileId: vw.fileId || null,
          loc: "全文", snippet: "", anchorRect: { left, top, bottom, width } });
      }}>让 Agent 修改此文件</button>}
    </div>
    {replacement && owner && <div className="proof-bar" role="status">
      论文已重新生成，文件名已更新
      <button type="button" className="btn btn-sm btn-soft" onClick={() => {
        // The new filename creates a distinct window. Restore the reader's page in that window.
        try {
          const oldKey = "nma-pdf-position:" + vw.id + ":";
          const position = sessionStorage.getItem(oldKey);
          if (position) sessionStorage.setItem("nma-pdf-position:file-" + owner.id + "-" + replacement.id + ":", position);
        } catch { /* Browser storage is optional for opening a new preview. */ }
        openFileViewer(replacement, owner);
      }}>打开新版 PDF</button>
    </div>}
    {archive && <div className="file-archive-toolbar">
      {entry ? <button className="btn btn-sm" onClick={() => setEntry("")}><Icon name="arrow-left" size={12} /> 返回压缩包目录</button> :
        prefix ? <button className="btn btn-sm" onClick={() => setPrefix(listing?.parent || "")}><Icon name="arrow-left" size={12} /> 上级目录</button> :
          <span className="badge badge-brand">根目录</span>}
      <span className="mono muted truncate" title={entry || prefix}>{entry || prefix || "/"}</span>
      {imageIndex >= 0 && images.length > 1 && <div className="preview-controls">
        <button className="btn btn-sm" disabled={!imageIndex} onClick={() => step(-1)}>上一张</button>
        <span>{imageIndex+1} / {images.length}</span>
        <button className="btn btn-sm" disabled={imageIndex === images.length-1} onClick={() => step(1)}>下一张</button>
      </div>}
    </div>}
    {remote && current && !file && !isVirtualMdLink && !replacement ? <div className="file-viewer-hint">
      {workspaceDetailStatus === "loading" ? "正在读取工作区文件…" : "原文件暂不可用。"}
    </div> :
      archive && !entry ? error ? <div className="file-viewer-error" role="alert">{error}
        <button className="btn btn-sm" onClick={() => setRetry(i => i+1)}>重试</button></div> :
        !listing ? <div className="file-viewer-hint">正在读取压缩包目录…</div> :
        <div className="file-archive-list">
          {!listing.entries.length && <div className="file-viewer-hint">目录为空。</div>}
          {listing.entries.map(item => <button type="button" className="file-archive-row" key={item.path}
            onClick={() => item.is_dir ? setPrefix(item.path) : setEntry(item.path)}>
            <span className="file-archive-icon"><Icon name={item.is_dir ? "folder" : kindOf(item.path) === "image" ? "image" : "file"} size={13} /></span>
            <span className="mono truncate">{item.name}</span>
            <span className="muted mono">{item.is_dir ? "›" : formatBytes(item.size_bytes)}</span>
          </button>)}
          {listing.truncated && <div className="file-viewer-hint">条目过多，仅显示当前目录的前 {listing.entries.length} 项。</div>}
        </div> :
        <div className="file-reader-content" data-selectable-doc={current ? (kindOf(viewName) === "markdown" ? "markdown" : "file") : undefined}
          data-doc-file={entry ? path + " › " + entry : vw.sourceFile} data-doc-file-id={vw.fileId}>
          <Suspense fallback={<div className="file-viewer-hint">正在加载预览…</div>}>
            <FileContent key={viewName} vw={vw} entry={entry} version={version}
              finalPaper={!entry && (wasFinalPaper || Boolean(file && latestPaper?.id === file.id))} projectFiles={owner?.files || []}
              onOpenFile={(f) => { if (owner) openFileViewer(f, owner); }} />
          </Suspense>
        </div>}
  </div>;
}
