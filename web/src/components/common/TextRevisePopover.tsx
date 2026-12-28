/* Floating popover collecting user modification notes for selected text or whole files. */

import { useEffect, useRef, useState } from "react";
import { useStudio } from "../../state/StudioContext";
import { Icon } from "./Icon";

export function TextRevisePopover() {
  const { textReviseDraft, closeTextRevise, addComposerQuote, showToast } = useStudio();
  const [note, setNote] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const popRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!textReviseDraft) return;
    setNote("");
    const raf = window.requestAnimationFrame(() => inputRef.current?.focus());
    return () => window.cancelAnimationFrame(raf);
  }, [textReviseDraft]);

  useEffect(() => {
    if (!textReviseDraft) return;
    const onDown = (e: MouseEvent) => {
      const target = e.target as HTMLElement;
      if (popRef.current?.contains(target) || target.closest("#select-revise-pill")) return;
      closeTextRevise();
    };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [textReviseDraft, closeTextRevise]);

  if (!textReviseDraft) return null;

  const popW = 316;
  const popH = 115;
  const r = textReviseDraft.anchorRect;
  const left = Math.min(window.innerWidth - popW - 14, Math.max(14, r.left));
  const top = r.bottom + popH + 14 < window.innerHeight ? r.bottom + 8 : Math.max(14, r.top - popH - 8);

  const submit = () => {
    const trimmed = note.trim();
    if (!trimmed) {
      inputRef.current?.focus();
      showToast("请先输入想修改的内容");
      return;
    }
    addComposerQuote({
      sourceFile: textReviseDraft.sourceFile,
      fileId: textReviseDraft.fileId,
      stage: textReviseDraft.stage,
      sectionId: textReviseDraft.sectionId,
      loc: textReviseDraft.loc,
      snippet: textReviseDraft.snippet,
      note: trimmed,
    });
    const srcLabel = textReviseDraft.sourceFile;
    closeTextRevise();
    showToast(`已提交到输入栏：${srcLabel}`);
    window.requestAnimationFrame(() => document.getElementById("composer-input")?.focus());
  };

  return (
    <div
      ref={popRef}
      className="text-revise-popover"
      role="dialog"
      aria-label="输入修改要求"
      style={{ left, top }}
    >
      <div className="text-revise-src truncate">
        <Icon name="file" size={12} /> {[textReviseDraft.sourceFile, textReviseDraft.loc].filter(Boolean).join(" · ")}
      </div>
      {textReviseDraft.snippet && textReviseDraft.loc !== "全文" && (
        <div className="text-revise-snippet">{textReviseDraft.snippet}</div>
      )}
      <div className="fig-pin-pop-row">
        <input
          ref={inputRef}
          className="input"
          style={{ padding: "5px 8px", fontSize: 12 }}
          placeholder="输入想修改的内容…"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              submit();
            } else if (e.key === "Escape") {
              e.stopPropagation();
              closeTextRevise();
            }
          }}
        />
        <button type="button" className="fig-pin-btn cancel" title="取消" onClick={closeTextRevise}>
          <Icon name="x" size={12} />
        </button>
        <button type="button" className="fig-pin-btn ok" title="确认并提交到输入栏" onClick={submit}>
          <Icon name="check" size={12} />
        </button>
      </div>
    </div>
  );
}
