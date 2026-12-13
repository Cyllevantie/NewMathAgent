/* Text-selection detector on selectable report and file surfaces for provenance-linked revisions. */

import { useEffect, useState } from "react";
import type { StageId } from "../types/studio";

export interface SelectionPillState {
  left: number;
  top: number;
  text: string;
  sourceFile: string;
  fileId: string | null;
  stage: StageId | null;
  sectionId: string | null;
  loc: string;
}

export function useTextSelection() {
  const [selectionPill, setSelectionPill] = useState<SelectionPillState | null>(null);

  useEffect(() => {
    const onMouseUp = (e: MouseEvent) => {
      if (document.body.classList.contains("is-dragging-item") || document.body.classList.contains("is-resizing-split")) {
        return;
      }
      const target = e.target as HTMLElement | null;
      if (!target) return;
      if (target.closest("#select-revise-pill")) return;

      const surface = target.closest("[data-selectable-doc]") as HTMLElement | null;
      if (!surface) {
        setSelectionPill(null);
        return;
      }

      const sel = window.getSelection();
      const txt = sel ? sel.toString().trim() : "";
      if (txt.length < 2 || !sel || sel.rangeCount === 0) {
        setSelectionPill(null);
        return;
      }

      const docKind = surface.getAttribute("data-selectable-doc");
      const docFile = surface.getAttribute("data-doc-file") || "";
      const fileId = surface.getAttribute("data-doc-file-id") || null;
      const stage = (surface.getAttribute("data-doc-stage") as StageId | null) || null;
      let loc = "";
      let sectionId: string | null = null;

      if (docKind === "file") {
        const full = surface.textContent || "";
        const idx = full.indexOf(txt.slice(0, 24));
        if (idx >= 0) {
          const startLine = full.slice(0, idx).split("\n").length;
          const endLine = startLine + txt.split("\n").length - 1;
          loc = startLine === endLine ? `L${startLine}` : `L${startLine}-L${endLine}`;
        }
      } else {
        const secEl = target.closest("[data-sec-heading]") as HTMLElement | null;
        if (secEl) {
          loc = secEl.getAttribute("data-sec-heading") || "";
          sectionId = secEl.getAttribute("data-sec-id") || null;
        }
      }

      const rect = sel.getRangeAt(0).getBoundingClientRect();
      setSelectionPill({
        left: Math.min(window.innerWidth - 190, Math.max(20, rect.left + rect.width / 2 - 75)),
        top: Math.max(14, rect.top - 38),
        text: txt.slice(0, 140),
        sourceFile: docFile,
        fileId,
        stage,
        sectionId,
        loc,
      });
    };

    document.addEventListener("mouseup", onMouseUp);
    return () => document.removeEventListener("mouseup", onMouseUp);
  }, []);

  return { selectionPill, clearSelectionPill: () => setSelectionPill(null) };
}
