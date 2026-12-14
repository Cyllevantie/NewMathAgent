/* Interactive local directory picker modal backed by /api/studio/dirs with offline fallback. */

import { useCallback, useEffect, useState } from "react";
import { browseLocalDirs, type BackendDirBrowseResponse } from "../../api/client";
import { SAMPLE_DIRS } from "../../data/constants";
import { useStudio } from "../../state/StudioContext";

export function DirPickerModal() {
  const { dirPickerTarget, closeDirPicker, pickDirectory, defaultOutputDir, newOutputDir } = useStudio();
  const [data, setData] = useState<BackendDirBrowseResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [offline, setOffline] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadDir = useCallback(async (targetPath = "") => {
    setLoading(true);
    setError(null);
    try {
      const res = await browseLocalDirs(targetPath);
      setData(res);
      setOffline(false);
    } catch (err) {
      setOffline(true);
      setError(err instanceof Error ? err.message : null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!dirPickerTarget) return;
    const seedPath = dirPickerTarget === "new" ? newOutputDir : defaultOutputDir;
    loadDir(seedPath || "");
  }, [dirPickerTarget, defaultOutputDir, newOutputDir, loadDir]);

  if (!dirPickerTarget) return null;

  return (
    <div
      className="modal-backdrop"
      style={{ zIndex: 170 }}
      role="dialog"
      aria-modal="true"
      aria-label="选择本地产物目录"
      onClick={(e) => {
        if (e.target === e.currentTarget) closeDirPicker();
      }}
    >
      <div className="modal-card" style={{ width: 540, maxWidth: "94vw" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
          <strong style={{ fontSize: 14.5 }}>选择本地产物目录</strong>
          <button type="button" className="btn btn-sm" onClick={closeDirPicker}>
            关闭
          </button>
        </div>

        {offline || !data ? (
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {error && (
              <div className="muted" style={{ fontSize: 11.5, marginBottom: 4 }}>
                当前未连接本地目录服务，已展示常用示例路径：
              </div>
            )}
            {SAMPLE_DIRS.map((dir) => (
              <button
                key={dir}
                type="button"
                className="btn"
                style={{ justifyContent: "flex-start" }}
                onClick={() => pickDirectory(dir)}
              >
                <span>📁</span>
                <span className="mono">{dir}</span>
              </button>
            ))}
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              {data.parent && (
                <button type="button" className="btn btn-sm" disabled={loading} onClick={() => loadDir(data.parent)}>
                  ⬆ 上一级
                </button>
              )}
              <button
                type="button"
                className="btn btn-sm"
                disabled={loading}
                onClick={() => loadDir(data.workspaces_dir)}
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
                  onClick={() => loadDir(drv)}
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
              📂 {data.current}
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
                    onClick={() => loadDir(d.path)}
                  >
                    <span>📁</span>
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
