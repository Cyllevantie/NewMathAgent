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
  /** `revise` targets files/stage docs; `quote` copies chat text into the composer as a reference. */
  mode: "revise" | "quote";
  sourceLabel?: string;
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

      const docSurface = target.closest("[data-selectable-doc]") as HTMLElement | null;
      const chatSurface = target.closest("[data-selectable-chat]") as HTMLElement | null;
      if (!docSurface && !chatSurface) {
        setSelectionPill(null);
        return;
      }

      const sel = window.getSelection();
      const txt = sel ? sel.toString().trim() : "";
      const surface = docSurface || chatSurface!;
      if (txt.length < 2 || !sel || sel.rangeCount === 0 || !surface.contains(sel.anchorNode) || !surface.contains(sel.focusNode)) {
        setSelectionPill(null);
        return;
      }

      if (!docSurface && chatSurface) {
        const rect = sel.getRangeAt(0).getBoundingClientRect();
        setSelectionPill({
          left: Math.min(window.innerWidth - 190, Math.max(20, rect.left + rect.width / 2 - 75)),
          top: Math.max(14, rect.top - 38),
          text: txt.slice(0, 400),
          sourceFile: chatSurface.getAttribute("data-chat-source") || "对话",
          fileId: null,
          stage: null,
          sectionId: null,
          loc: chatSurface.getAttribute("data-chat-loc") || "",
          mode: "quote",
          sourceLabel: chatSurface.getAttribute("data-chat-source") || "对话",
        });
        return;
      }

      const docKind = docSurface!.getAttribute("data-selectable-doc");
      const docFile = surface.getAttribute("data-doc-file") || "";
      const fileId = surface.getAttribute("data-doc-file-id") || null;
      const stage = (surface.getAttribute("data-doc-stage") as StageId | null) || null;
      let loc = "";
      let sectionId: string | null = null;

      const page = target.closest("[data-doc-page]")?.getAttribute("data-doc-page");
      if (page) {
        loc = "第 " + page + " 页";
      } else if (docKind === "markdown") {
        loc = "选中文本";
      } else if (docKind === "file") {
        const range = sel.getRangeAt(0);
        const pre = target.closest("pre") || surface;
        if (pre.contains(range.startContainer)) {
          const before = document.createRange();
          before.selectNodeContents(pre);
          before.setEnd(range.startContainer, range.startOffset);
          const startLine = before.toString().split("\n").length;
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
        mode: "revise",
      });
    };

    const dismiss = () => setSelectionPill(null);
    document.addEventListener("mouseup", onMouseUp);
    document.addEventListener("scroll", dismiss, true);
    return () => {
      document.removeEventListener("mouseup", onMouseUp);
      document.removeEventListener("scroll", dismiss, true);
    };
  }, []);

  return { selectionPill, clearSelectionPill: () => setSelectionPill(null) };
}
