/* Reusable confirmation modal for undo rollback and template redraw confirmations. */

import { useStudio } from "../../state/StudioContext";

export function ConfirmModal() {
  const { confirmDialog, closeConfirm } = useStudio();
  if (!confirmDialog) return null;

  return (
    <div
      className="modal-backdrop"
      style={{ zIndex: 175 }}
      role="dialog"
      aria-modal="true"
      aria-label={confirmDialog.title}
      onClick={(e) => {
        if (e.target === e.currentTarget) closeConfirm();
      }}
    >
      <div className="modal-card">
        <strong style={{ fontSize: 15, display: "block", marginBottom: 8 }}>{confirmDialog.title}</strong>
        <div style={{ fontSize: 13, color: "var(--text-secondary)", marginBottom: 16, lineHeight: 1.6 }}>
          <div>{confirmDialog.body}</div>
          {confirmDialog.highlight && (
            <div style={{ marginTop: 10 }}>
              <strong style={{ color: "var(--text-primary)" }}>{confirmDialog.highlight}</strong>
            </div>
          )}
        </div>
        <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
          <button type="button" className="btn btn-sm" onClick={closeConfirm}>
            取消
          </button>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() => {
              const fn = confirmDialog.onConfirm;
              closeConfirm();
              fn();
            }}
          >
            {confirmDialog.okText || "确认"}
          </button>
        </div>
      </div>
    </div>
  );
}
