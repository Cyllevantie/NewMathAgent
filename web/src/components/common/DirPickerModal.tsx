/* Interactive local directory picker modal backed by /api/studio/dirs without fake path fallbacks. */

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiHttpError, browseLocalDirs, type BackendDirBrowseResponse } from "../../api/client";
import { useStudio } from "../../state/StudioContext";
import { Icon } from "./Icon";
import { useModalA11y } from "../../hooks/useModalA11y";

export function DirPickerModal() {
  const { dirPickerTarget, dirPickerSeed, closeDirPicker, pickDirectory, defaultOutputDir, newOutputDir } = useStudio();
  const [data, setData] = useState<BackendDirBrowseResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [offline, setOffline] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const loadSeqRef = useRef(0);
  const lastRequestedPathRef = useRef("");
  const lastGoodDirRef = useRef("");

  const loadDir = useCallback(async (targetPath = "") => {
    const seq = ++loadSeqRef.current;
    lastRequestedPathRef.current = targetPath;
    setLoading(true);
    setError(null);
    try {
      const res = await browseLocalDirs(targetPath);
      if (seq !== loadSeqRef.current) return;
      setData(res);
      lastGoodDirRef.current = res.current || "";
      setOffline(false);
    } catch (err) {
      if (seq !== loadSeqRef.current) return;
      if (err instanceof ApiHttpError) {
        setOffline(false);
        setError(err.message || `无法访问该目录（HTTP ${err.status}）`);
      } else {
        setOffline(true);
        setError(err instanceof Error ? err.message : "无法连接到本地目录浏览服务");
      }
    } finally {
      if (seq === loadSeqRef.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!dirPickerTarget) return;
    const seedPath = dirPickerSeed || (dirPickerTarget === "new" ? newOutputDir : dirPickerTarget === "runtime" ? "" : defaultOutputDir);
    setData(null);
    void loadDir(seedPath || "");
  }, [dirPickerTarget, dirPickerSeed, defaultOutputDir, newOutputDir, loadDir]);

  const modalRef = useModalA11y(Boolean(dirPickerTarget), closeDirPicker);

  if (!dirPickerTarget) return null;
  const title = dirPickerTarget === "runtime" ? "选择安装目录" : "选择本地产物目录";

  return (
    <div
      className="modal-backdrop dir-picker-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      onMouseDown={(e) => { (e.currentTarget as HTMLElement).dataset.mdDown = e.target === e.currentTarget ? "1" : "0"; }}
      onClick={(e) => { if (e.target === e.currentTarget && e.currentTarget.dataset.mdDown === "1") closeDirPicker(); e.currentTarget.dataset.mdDown = "0"; }}
    >
      <div ref={modalRef} className="modal-card" tabIndex={-1} style={{ width: 540, maxWidth: "94vw" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
          <strong style={{ fontSize: 14.5 }}>{title}</strong>
          <button type="button" className="btn btn-sm" onClick={closeDirPicker}>
            关闭
          </button>
        </div>

        {error && (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 8,
              padding: "8px 10px",
              marginBottom: 8,
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--yellow-border)",
              background: "var(--yellow-soft)",
              color: "var(--yellow)",
              fontSize: 12,
            }}
          >
            <span>{error}</span>
            {!offline && (
              <button type="button" className="btn btn-sm" disabled={loading} onClick={() => void loadDir("")}>
                回到默认目录
              </button>
            )}
          </div>
        )}

        {offline || !data ? (
          <div style={{ display: "flex", flexDirection: "column", gap: 10, padding: "10px 0" }}>
            <div className="muted" style={{ fontSize: 12.5, lineHeight: 1.55 }}>
              {offline
                ? "当前无法连接到本地目录浏览服务，请确认后端服务已启动，或直接在输入框中手动填写目标目录路径。"
                : loading
                  ? "正在加载本地目录列表…"
                  : "未能读取目录，可点击重试或回到默认目录。"}
            </div>
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
              <button type="button" className="btn btn-sm" disabled={loading} onClick={() => void loadDir(lastRequestedPathRef.current)}>
                重试
              </button>
              <button type="button" className="btn btn-sm" onClick={closeDirPicker}>
                关闭
              </button>
            </div>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              {data.parent && (
                <button type="button" className="btn btn-sm" disabled={loading} onClick={() => void loadDir(data.parent)}>
                  <Icon name="upload" size={12} /> 上一级
                </button>
              )}
              <button
                type="button"
                className="btn btn-sm"
                disabled={loading}
                onClick={() => void loadDir(data.workspaces_dir)}
              >
                工作区目录
              </button>
              {data.drives.map((drv) => (
                <button
                  key={drv}
                  type="button"
                  className="btn btn-sm mono"
                  style={{ padding: "3px 7px", fontSize: 11 }}
                  disabled={loading}
                  onClick={() => void loadDir(drv)}
                >
                  {drv}
                </button>
              ))}
            </div>

            <div
              className="mono truncate"
              style={{
                padding: "7px 10px",
                borderRadius: "var(--radius-sm)",
                background: "var(--bg-subtle)",
                border: "1px solid var(--border)",
                fontSize: 12,
              }}
              title={data.current}
            >
              <Icon name="folder-open" size={12} /> {data.current}
            </div>

            <div
              style={{
                maxHeight: 260,
                overflowY: "auto",
                display: "flex",
                flexDirection: "column",
                gap: 4,
                paddingRight: 2,
              }}
            >
              {loading ? (
                <div className="muted" style={{ fontSize: 12, padding: 12 }}>
                  正在读取目录…
                </div>
              ) : data.dirs.length === 0 ? (
                <div className="muted" style={{ fontSize: 12, padding: 12 }}>
                  当前目录下没有子文件夹
                </div>
              ) : (
                data.dirs.map((d) => (
                  <button
                    key={d.path}
                    type="button"
                    className="btn"
                    style={{ justifyContent: "flex-start", padding: "6px 10px" }}
                    onClick={() => void loadDir(d.path)}
                  >
                    <span><Icon name="folder" size={12} /> </span>
                    <span className="truncate">{d.name}</span>
                  </button>
                ))
              )}
            </div>

            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, paddingTop: 6, borderTop: "1px solid var(--border)" }}>
              <button type="button" className="btn btn-sm" onClick={closeDirPicker}>
                取消
              </button>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                disabled={loading}
                onClick={() => pickDirectory(data.current)}
              >
                选择当前目录
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
