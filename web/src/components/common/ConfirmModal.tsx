/* Reusable confirmation modal for undo rollback and template redraw confirmations. */

import { useRef } from "react";
import { useStudio } from "../../state/StudioContext";
import { useModalA11y } from "../../hooks/useModalA11y";

export function ConfirmModal() {
  const { confirmDialog, closeConfirm } = useStudio();
  const cardRef = useModalA11y(Boolean(confirmDialog), closeConfirm);
  const downOnBackdropRef = useRef(false);
  if (!confirmDialog) return null;

  return (
    <div
      className="modal-backdrop confirm-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={confirmDialog.title}
      onMouseDown={(e) => {
        downOnBackdropRef.current = e.target === e.currentTarget;
      }}
      onClick={(e) => {
        const started = downOnBackdropRef.current;
        downOnBackdropRef.current = false;
        if (e.target === e.currentTarget && started) closeConfirm();
      }}
    >
      <div ref={cardRef} className="modal-card" tabIndex={-1}>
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
            className={"btn btn-sm " + (confirmDialog.danger ? "btn-danger" : "btn-primary")}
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
