/* Interactive figure stage with point/box annotation, 8-handle resize, below-box auto-grow editor, and composer sync. */

import { useEffect, useRef, useState } from "react";
import { findAtlasTemplate } from "../../data/atlasCatalog";
import { PALETTES } from "../../data/constants";
import { clampPct, detectRegionLabel, pointFrameBounds, type BoxBounds } from "../../lib/figureGeometry";
import { useStudio } from "../../state/StudioContext";
import type { FigurePin, ViewerWindow } from "../../types/studio";
import { DiagramSvg } from "../common/DiagramSvg";

interface LiveDragBox {
  left: number;
  top: number;
  width: number;
  height: number;
}

interface PinOverride {
  pinId: string;
  mode: "box" | "point";
  box?: BoxBounds;
  cx?: number;
  cy?: number;
}

export function FigureViewerBody({ vw }: { vw: ViewerWindow }) {
  const {
    atlasTemplates,
    atlasPalette,
    openFileLocation,
    setViewerDraftPin,
    selectViewerPin,
    confirmFigPin,
    updateFigPinNote,
    updateFigPinGeometry,
    deleteFigPin,
    showToast,
    armSuppressClick,
  } = useStudio();

  const stageRef = useRef<HTMLDivElement>(null);
  const draftInputRef = useRef<HTMLInputElement>(null);
  const dragCleanupRef = useRef<(() => void) | null>(null);
  const [draftNote, setDraftNote] = useState("");
  const [liveDragBox, setLiveDragBox] = useState<LiveDragBox | null>(null);
  const [pinOverride, setPinOverride] = useState<PinOverride | null>(null);
  const prevNoteMapRef = useRef<Record<string, string>>({});

  useEffect(() => {
    return () => {
      dragCleanupRef.current?.();
      dragCleanupRef.current = null;
    };
  }, []);

  const tpl = findAtlasTemplate(atlasTemplates, vw.tplId);
  const pal = PALETTES[vw.palette || atlasPalette] || PALETTES.blue;

  useEffect(() => {
    if (vw.draftPin) {
      setDraftNote(vw.draftPin.note || "");
      window.requestAnimationFrame(() => draftInputRef.current?.focus());
    }
  }, [vw.draftPin]);

  const startStagePick = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    const target = e.target as HTMLElement;
    if (
      target.closest("[data-fig-popover]") ||
      target.closest(".fig-pin-bar") ||
      target.closest("[data-fig-pin]") ||
      target.closest("[data-pin-handle]") ||
      target.closest("button")
    ) {
      return;
    }
    const stageEl = stageRef.current;
    if (!stageEl) return;
    const rect = stageEl.getBoundingClientRect();
    const sx = e.clientX;
    const sy = e.clientY;
    let cx = sx;
    let cy = sy;
    let moved = false;
    const hadSelected = Boolean(vw.selectedPinId);

    const onMove = (ev: PointerEvent) => {
      cx = ev.clientX;
      cy = ev.clientY;
      if (!moved && Math.hypot(cx - sx, cy - sy) > 10) moved = true;
      if (moved) {
        const x1 = Math.max(0, Math.min(rect.width, Math.min(sx, cx) - rect.left));
        const y1 = Math.max(0, Math.min(rect.height, Math.min(sy, cy) - rect.top));
        const x2 = Math.max(0, Math.min(rect.width, Math.max(sx, cx) - rect.left));
        const y2 = Math.max(0, Math.min(rect.height, Math.max(sy, cy) - rect.top));
        setLiveDragBox({
          left: (x1 / rect.width) * 100,
          top: (y1 / rect.height) * 100,
          width: ((x2 - x1) / rect.width) * 100,
          height: ((y2 - y1) / rect.height) * 100,
        });
      }
    };

    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onCancel);
      dragCleanupRef.current = null;
    };

    const onCancel = () => {
      cleanup();
      setLiveDragBox(null);
    };

    const onUp = () => {
      cleanup();
      setLiveDragBox(null);

      if (!moved && hadSelected) {
        selectViewerPin(vw.id, null);
        return;
      }

      if (moved) {
        const x1 = clampPct(((Math.min(sx, cx) - rect.left) / rect.width) * 100);
        const y1 = clampPct(((Math.min(sy, cy) - rect.top) / rect.height) * 100);
        const x2 = clampPct(((Math.max(sx, cx) - rect.left) / rect.width) * 100);
        const y2 = clampPct(((Math.max(sy, cy) - rect.top) / rect.height) * 100);
        const box: BoxBounds = { x1, y1, x2, y2 };
        setViewerDraftPin(vw.id, {
          mode: "box",
          x1,
          y1,
          x2,
          y2,
          cx: Math.round((x1 + x2) / 2),
          cy: Math.round((y1 + y2) / 2),
          regionLabel: detectRegionLabel(vw.tplId, (x1 + x2) / 2, (y1 + y2) / 2, box, atlasTemplates),
          note: "",
        });
      } else {
        const xPct = clampPct(((sx - rect.left) / rect.width) * 100);
        const yPct = clampPct(((sy - rect.top) / rect.height) * 100);
        setViewerDraftPin(vw.id, {
          mode: "point",
          cx: xPct,
          cy: yPct,
          regionLabel: detectRegionLabel(vw.tplId, xPct, yPct, null, atlasTemplates),
          note: "",
        });
      }
    };

    dragCleanupRef.current?.();
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onCancel);
    dragCleanupRef.current = cleanup;
  };

  const startPinMove = (e: React.PointerEvent, pin: FigurePin, isPointMarker: boolean) => {
    if (e.button !== 0) return;
    const target = e.target as HTMLElement;
    if (target.closest("button") || target.closest(".fig-pin-bar") || target.closest("[data-pin-handle]")) return;
    e.preventDefault();
    e.stopPropagation();

    const stageEl = stageRef.current;
    if (!stageEl) return;
    const rect = stageEl.getBoundingClientRect();
    const startX = e.clientX;
    const startY = e.clientY;
    const orig: BoxBounds =
      pin.mode === "box" && pin.x1 !== undefined && pin.y1 !== undefined && pin.x2 !== undefined && pin.y2 !== undefined
        ? { x1: pin.x1, y1: pin.y1, x2: pin.x2, y2: pin.y2 }
        : pointFrameBounds(pin);
    const origPt = { cx: pin.cx, cy: pin.cy };
    let curBox = { ...orig };
    let curPt = { ...origPt };
    let moved = false;

    const onMove = (ev: PointerEvent) => {
      const dxPct = ((ev.clientX - startX) / rect.width) * 100;
      const dyPct = ((ev.clientY - startY) / rect.height) * 100;
      if (!moved && Math.hypot(ev.clientX - startX, ev.clientY - startY) > 4) moved = true;
      if (!moved) return;

      if (isPointMarker) {
        const cx = clampPct(origPt.cx + dxPct);
        const cy = clampPct(origPt.cy + dyPct);
        curPt = { cx, cy };
        setPinOverride({ pinId: pin.id, mode: "point", cx, cy });
      } else {
        const bw = orig.x2 - orig.x1;
        const bh = orig.y2 - orig.y1;
        const nx1 = Math.max(1, Math.min(99 - bw, orig.x1 + dxPct));
        const ny1 = Math.max(1, Math.min(99 - bh, orig.y1 + dyPct));
        curBox = {
          x1: Math.round(nx1),
          y1: Math.round(ny1),
          x2: Math.round(nx1 + bw),
          y2: Math.round(ny1 + bh),
        };
        curPt = { cx: Math.round((curBox.x1 + curBox.x2) / 2), cy: Math.round((curBox.y1 + curBox.y2) / 2) };
        setPinOverride({ pinId: pin.id, mode: "box", box: curBox });
      }
    };

    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onCancel);
      dragCleanupRef.current = null;
    };

    const onCancel = () => {
      cleanup();
      setPinOverride(null);
    };

    const onUp = () => {
      cleanup();
      setPinOverride(null);
      selectViewerPin(vw.id, pin.id);
      if (moved) {
        armSuppressClick();
        if (pin.mode === "box" || !isPointMarker) {
          updateFigPinGeometry(vw.id, pin.id, {
            mode: "box",
            x1: curBox.x1,
            y1: curBox.y1,
            x2: curBox.x2,
            y2: curBox.y2,
            cx: curPt.cx,
            cy: curPt.cy,
            regionLabel: detectRegionLabel(vw.tplId, curPt.cx, curPt.cy, curBox, atlasTemplates),
          });
        } else {
          updateFigPinGeometry(vw.id, pin.id, {
            cx: curPt.cx,
            cy: curPt.cy,
            regionLabel: detectRegionLabel(vw.tplId, curPt.cx, curPt.cy, null, atlasTemplates),
          });
        }
      }
    };

    dragCleanupRef.current?.();
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onCancel);
    dragCleanupRef.current = cleanup;
  };

  const startPinResize = (e: React.PointerEvent, pin: FigurePin, handle: string) => {
    if (e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    const stageEl = stageRef.current;
    if (!stageEl) return;
    const rect = stageEl.getBoundingClientRect();
    const startX = e.clientX;
    const startY = e.clientY;
    const orig: BoxBounds =
      pin.mode === "box" && pin.x1 !== undefined && pin.y1 !== undefined && pin.x2 !== undefined && pin.y2 !== undefined
        ? { x1: pin.x1, y1: pin.y1, x2: pin.x2, y2: pin.y2 }
        : pointFrameBounds(pin);
    let cur = { ...orig };
    let moved = false;

    const onMove = (ev: PointerEvent) => {
      const dxPct = ((ev.clientX - startX) / rect.width) * 100;
      const dyPct = ((ev.clientY - startY) / rect.height) * 100;
      if (!moved && Math.hypot(ev.clientX - startX, ev.clientY - startY) > 2) moved = true;
      let nx1 = orig.x1;
      let ny1 = orig.y1;
      let nx2 = orig.x2;
      let ny2 = orig.y2;
      if (handle.includes("w")) nx1 = Math.max(1, Math.min(orig.x2 - 4, orig.x1 + dxPct));
      if (handle.includes("e")) nx2 = Math.min(99, Math.max(orig.x1 + 4, orig.x2 + dxPct));
      if (handle.includes("n")) ny1 = Math.max(1, Math.min(orig.y2 - 4, orig.y1 + dyPct));
      if (handle.includes("s")) ny2 = Math.min(99, Math.max(orig.y1 + 4, orig.y2 + dyPct));
      cur = { x1: Math.round(nx1), y1: Math.round(ny1), x2: Math.round(nx2), y2: Math.round(ny2) };
      setPinOverride({ pinId: pin.id, mode: "box", box: cur });
    };

    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onCancel);
      dragCleanupRef.current = null;
    };

    const onCancel = () => {
      cleanup();
      setPinOverride(null);
    };

    const onUp = () => {
      cleanup();
      setPinOverride(null);
      if (moved) {
        armSuppressClick();
        const cx = Math.round((cur.x1 + cur.x2) / 2);
        const cy = Math.round((cur.y1 + cur.y2) / 2);
        updateFigPinGeometry(vw.id, pin.id, {
          mode: "box",
          x1: cur.x1,
          y1: cur.y1,
          x2: cur.x2,
          y2: cur.y2,
          cx,
          cy,
          regionLabel: detectRegionLabel(vw.tplId, cx, cy, cur, atlasTemplates),
        });
      }
    };

    dragCleanupRef.current?.();
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onCancel);
    dragCleanupRef.current = cleanup;
  };

  const handleConfirmDraft = () => {
    if (confirmFigPin(vw.id, draftNote)) {
      setDraftNote("");
      window.requestAnimationFrame(() => document.getElementById("composer-input")?.focus());
    } else {
      draftInputRef.current?.focus();
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
        <span className="mono muted truncate" style={{ fontSize: 11.5, minWidth: 0, flex: 1 }}>
          📁 {vw.sourcePath || vw.sourceFile}
        </span>
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }}>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => openFileLocation(vw.sourcePath || vw.sourceFile, vw.projectId)}
          >
            📂 打开文件位置
          </button>
          <span className="badge badge-brand" style={{ fontSize: 11 }}>
            📍 点选修改
          </span>
        </div>
      </div>

      <div className="fig-stage" ref={stageRef} onPointerDown={startStagePick}>
        <DiagramSvg tplId={vw.tplId} paletteId={vw.palette || atlasPalette} previewUrl={vw.previewUrl} alt={vw.title} />

        {liveDragBox && (
          <div
            className="fig-draft-box"
            style={{
              left: `${liveDragBox.left}%`,
              top: `${liveDragBox.top}%`,
              width: `${liveDragBox.width}%`,
              height: `${liveDragBox.height}%`,
            }}
          />
        )}

        {vw.savedPins.map((p, idx) => {
          const isSel = vw.selectedPinId === p.id;
          const ov = pinOverride && pinOverride.pinId === p.id ? pinOverride : null;

          if (p.mode === "box" || isSel) {
            const b: BoxBounds =
              ov?.box ||
              (p.mode === "box" && p.x1 !== undefined && p.y1 !== undefined && p.x2 !== undefined && p.y2 !== undefined
                ? { x1: p.x1, y1: p.y1, x2: p.x2, y2: p.y2 }
                : pointFrameBounds(p));
            const dirs = p.mode === "box" ? ["nw", "n", "ne", "e", "se", "s", "sw", "w"] : ["nw", "ne", "se", "sw"];
            const barPos = b.x1 > 72 ? " is-right" : "";

            return (
              <div
                key={p.id}
                className={`fig-region-saved${isSel ? " is-selected" : ""}${p.mode === "point" ? " is-point-frame" : ""}`}
                data-fig-pin={p.id}
                style={{
                  left: `${b.x1}%`,
                  top: `${b.y1}%`,
                  width: `${b.x2 - b.x1}%`,
                  height: `${b.y2 - b.y1}%`,
                }}
                title={`${p.note}（点击调整大小或删除）`}
                onPointerDown={(e) => startPinMove(e, p, false)}
              >
                <span className="fig-region-badge">{idx + 1}</span>
                {isSel && (
                  <>
                    <div
                      className={`fig-pin-bar${barPos}`}
                      onPointerDown={(e) => e.stopPropagation()}
                      onClick={(e) => e.stopPropagation()}
                    >
                      <div className="fig-pin-edit-wrap">
                        <span className="fig-pin-mirror" aria-hidden="true">
                          {p.note || "输入修改…"}
                        </span>
                        <textarea
                          rows={1}
                          className="fig-pin-bar-input"
                          placeholder="输入修改…"
                          value={p.note}
                          onFocus={(e) => {
                            prevNoteMapRef.current[p.id] = e.target.value;
                          }}
                          onChange={(e) => {
                            const clean = e.target.value.replace(/[\r\n]+/g, " ");
                            updateFigPinNote(vw.id, p.id, clean);
                          }}
                          onBlur={(e) => {
                            const trimmed = e.target.value.trim();
                            if (!trimmed) {
                              const fallback = prevNoteMapRef.current[p.id] || "";
                              updateFigPinNote(vw.id, p.id, fallback);
                            } else if (trimmed !== e.target.value) {
                              updateFigPinNote(vw.id, p.id, trimmed);
                            }
                          }}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") {
                              e.preventDefault();
                              const trimmed = e.currentTarget.value.trim();
                              if (!trimmed) {
                                showToast("请先输入想修改的内容");
                                return;
                              }
                              prevNoteMapRef.current[p.id] = trimmed;
                              updateFigPinNote(vw.id, p.id, trimmed);
                              e.currentTarget.blur();
                              showToast("已更新标注文字");
                            } else if (e.key === "Escape") {
                              e.preventDefault();
                              e.stopPropagation();
                              selectViewerPin(vw.id, null);
                            }
                          }}
                        />
                      </div>
                      <button
                        type="button"
                        className="fig-pin-del"
                        title="删除此框选"
                        onClick={(e) => {
                          e.stopPropagation();
                          deleteFigPin(vw.id, p.id);
                        }}
                      >
                        ✕
                      </button>
                    </div>
                    {dirs.map((d) => (
                      <span
                        key={d}
                        className="fig-pin-handle"
                        data-pin-handle={d}
                        onPointerDown={(e) => startPinResize(e, p, d)}
                      />
                    ))}
                  </>
                )}
              </div>
            );
          }

          const cx = ov?.cx ?? p.cx;
          const cy = ov?.cy ?? p.cy;
          return (
            <div
              key={p.id}
              className="fig-pin-marker confirmed"
              data-fig-pin={p.id}
              style={{ left: `${cx}%`, top: `${cy}%` }}
              title={`${p.note}（点击调整大小或删除）`}
              onPointerDown={(e) => startPinMove(e, p, true)}
            >
              {idx + 1}
            </div>
          );
        })}

        {vw.draftPin && (() => {
          const dp = vw.draftPin;
          const popLeft = dp.cx > 56 ? Math.max(6, dp.cx - 46) : Math.min(54, dp.cx + 3);
          const popTop = dp.cy > 62 ? Math.max(6, dp.cy - 36) : Math.min(72, dp.cy + 6);
          return (
            <>
              {dp.mode === "box" && dp.x1 !== undefined && dp.y1 !== undefined && dp.x2 !== undefined && dp.y2 !== undefined && (
                <div
                  className="fig-draft-box"
                  style={{
                    left: `${dp.x1}%`,
                    top: `${dp.y1}%`,
                    width: `${dp.x2 - dp.x1}%`,
                    height: `${dp.y2 - dp.y1}%`,
                  }}
                />
              )}
              <div className="fig-pin-marker" style={{ left: `${dp.cx}%`, top: `${dp.cy}%` }}>
                ✎
              </div>
              <div
                className="fig-pin-popover"
                data-fig-popover={vw.id}
                style={{ left: `${popLeft}%`, top: `${popTop}%` }}
                onPointerDown={(e) => e.stopPropagation()}
              >
                <div className="fig-pin-pop-head">
                  <span className="truncate">📍 {dp.regionLabel}</span>
                </div>
                <div className="fig-pin-pop-row">
                  <input
                    ref={draftInputRef}
                    className="input"
                    style={{ padding: "5px 8px", fontSize: 12 }}
                    placeholder="输入此处修改要求…"
                    value={draftNote}
                    onChange={(e) => setDraftNote(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        handleConfirmDraft();
                      } else if (e.key === "Escape") {
                        e.stopPropagation();
                        setViewerDraftPin(vw.id, null);
                      }
                    }}
                  />
                  <button
                    type="button"
                    className="fig-pin-btn cancel"
                    title="取消"
                    onClick={() => setViewerDraftPin(vw.id, null)}
                  >
                    ✕
                  </button>
                  <button
                    type="button"
                    className="fig-pin-btn ok"
                    title="确认并提交到输入栏"
                    onClick={handleConfirmDraft}
                  >
                    ✓
                  </button>
                </div>
              </div>
            </>
          );
        })()}
      </div>

      {vw.caption && <div style={{ fontSize: 12.5, color: "var(--text-secondary)" }}>{vw.caption}</div>}

      <div className="fig-detail-grid">
        <div className="fig-detail-cell">
          <div className="fig-detail-k">源文件</div>
          <div className="fig-detail-v mono truncate">{vw.sourceFile || "—"}</div>
        </div>
        <div className="fig-detail-cell">
          <div className="fig-detail-k">阶段 / 位置</div>
          <div className="fig-detail-v">{[vw.stage, vw.section].filter(Boolean).join(" · ") || tpl.section}</div>
        </div>
        <div className="fig-detail-cell">
          <div className="fig-detail-k">规格</div>
          <div className="fig-detail-v">{[vw.format || "SVG / PDF", vw.size].filter(Boolean).join(" · ")}</div>
        </div>
        <div className="fig-detail-cell">
          <div className="fig-detail-k">配色 / 模板</div>
          <div className="fig-detail-v truncate">
            {pal.label} · {tpl.title}
          </div>
        </div>
      </div>

      <div className="fig-node-pills">
        {(tpl.nodes || []).map((n, i) => (
          <span key={`${i}-${n}`} className="fig-node-pill">
            0{i + 1} {n}
          </span>
        ))}
      </div>
    </div>
  );
}
