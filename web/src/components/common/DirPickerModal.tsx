/* Local artifact directory picker modal shared between New Session and Settings. */

import { SAMPLE_DIRS } from "../../data/constants";
import { useStudio } from "../../state/StudioContext";

export function DirPickerModal() {
  const { dirPickerTarget, closeDirPicker, pickDirectory } = useStudio();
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
      <div className="modal-card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
          <strong style={{ fontSize: 14.5 }}>选择本地产物目录</strong>
          <button type="button" className="btn btn-sm" onClick={closeDirPicker}>
            关闭
          </button>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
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
      </div>
    </div>
  );
}
