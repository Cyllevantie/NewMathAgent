/* Report and code file viewer supporting open-location, whole-file revision, and text-selection revision. */

import { artifactDownloadUrl } from "../../api/client";
import { useStudio } from "../../state/StudioContext";
import type { ViewerWindow } from "../../types/studio";

export function FileViewerBody({ vw }: { vw: ViewerWindow }) {
  const { openFileLocation, openTextRevise } = useStudio();
  const deliverablePath = vw.projectId && vw.sourcePath?.startsWith("产物/") ? vw.sourcePath : null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
        <span className="mono muted truncate" style={{ fontSize: 11.5, minWidth: 0, flex: 1 }}>
          📁 {vw.sourcePath || vw.title}
        </span>
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }}>
          {deliverablePath && vw.projectId && (
            <a
              className="btn btn-sm"
              href={artifactDownloadUrl(vw.projectId, deliverablePath)}
              download
              style={{ textDecoration: "none" }}
            >
              ⬇ 下载
            </a>
          )}
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => openFileLocation(vw.sourcePath || vw.title, vw.projectId)}
          >
            📂 打开文件位置
          </button>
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
        </div>
      </div>

      <pre
        className="mono file-viewer-pre"
        data-selectable-doc="file"
        data-doc-file-id={vw.fileId || ""}
        data-doc-file={vw.title}
      >
        {vw.content || ""}
      </pre>
    </div>
  );
}
