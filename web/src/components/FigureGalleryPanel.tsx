/** U4 figure gallery with isolated sandbox single-figure redraw and real side-by-side PNG comparison modal. */

import { useEffect, useState } from "react";
import { Check, RefreshCw, Sparkles, X } from "lucide-react";
import { api } from "../api/client";
import type { WorkspaceFigureItem } from "../api/types";

interface FigureGalleryPanelProps {
  projectId: string;
  revision?: string;
  draft?: { templateId: string; palette: string; figId: string };
  onClose?: () => void;
  onRefresh: () => void;
}

const PALETTES = ["ink", "blue", "mist", "print"];

export function FigureGalleryPanel({ projectId, revision, onRefresh, draft, onClose }: FigureGalleryPanelProps) {
  const [figures, setFigures] = useState<WorkspaceFigureItem[]>([]);
  const [activeFig, setActiveFig] = useState<string | null>(null);
  const [instruction, setInstruction] = useState("");
  const [templateId, setTemplateId] = useState("");
  const [palette, setPalette] = useState("blue");
  const [sandboxState, setSandboxState] = useState<Record<string, unknown> | null>(null);
  const [cacheBust, setCacheBust] = useState(0);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [caption, setCaption] = useState("");
  const [reviewed, setReviewed] = useState(false);
  const close = () => {
    if (busy) return;
    setActiveFig(null);
    onClose?.();
  };

  const loadFigures = () => {
    api
      .listWorkspaceFigures(projectId)
      .then((res) => setFigures(res.figures || []))
      .catch((error) => setMsg(String(error)));
  };

  useEffect(() => {
    loadFigures();
    if (draft) {
      setActiveFig(draft.figId);
      setTemplateId(draft.templateId);
      setPalette(draft.palette);
    }
  }, [projectId, revision, draft]);

  useEffect(() => {
    setSandboxState(null);
    setReviewed(false);
  }, [activeFig, templateId, palette, instruction]);

  const figCards = figures;
  const activeItem = figCards.find((f) => f.fig_id === activeFig) || null;

  const startRedo = async (figId: string) => {
    setBusy(true);
    setMsg("");
    setReviewed(false);
    setSandboxState(null);
    try {
      const res = await api.figureRedo(projectId, figId, {
        instruction: instruction.trim(),
        template_id: templateId.trim() || undefined,
        palette,
        adopt: false,
      });
      setSandboxState(res);
      setCaption(String(res.caption || activeItem?.caption || ""));
      setCacheBust(Date.now());
      if (!res.accepted || !res.after_preview_url) {
        setMsg(String(res.error || "没有可采用的新预览。"));
      } else {
        setMsg("请核对新图与图注，再决定是否采用。");
      }
    } catch (err) {
      setMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const adoptRedo = async (figId: string) => {
    setBusy(true);
    setMsg("");
    try {
      const response = await api.figureRedo(projectId, figId, {
        adopt: true,
        manual_reviewed: reviewed,
        caption: caption.trim(),
        sandbox_dir: sandboxState ? String(sandboxState.sandbox_dir || "") : undefined,
      });
      if (!response.accepted) throw new Error(String(response.error || "未采用新图。"));
      setMsg("已采用新图。");
      setSandboxState(null);
      setCacheBust(Date.now());
      loadFigures();
      onRefresh();
      setActiveFig(null);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const beforeUrl =
    (sandboxState && typeof sandboxState.before_preview_url === "string" && sandboxState.before_preview_url) ||
    activeItem?.preview_url ||
    "";
  const afterUrl =
    sandboxState && typeof sandboxState.after_preview_url === "string" ? sandboxState.after_preview_url : "";
  const checkRes =
    sandboxState && typeof sandboxState.check_result === "object" && sandboxState.check_result
      ? (sandboxState.check_result as { exit_code?: number; mechanical_passed?: boolean; min_font_pt?: number; issues?: Array<{ description?: string }> })
      : null;

  return (
    <div data-testid="figure-gallery-panel">
      {!draft && <>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <span className="muted" style={{ fontSize: 12.5 }}>
          {figCards.length ? "点击图件可预览重绘结果，确认采用后更新工作区。" : "暂无图件。可先从模板库创建，或等待 U4 生成。"}
        </span>
      </div>

      {!activeFig && msg && <p role="status">{msg}</p>}
      <div className="grid-cards">
        {figCards.map((item) => {
          const fid = item.fig_id;
          const fontBadge = item.min_font_pt ? `最小 ${item.min_font_pt.toFixed(1)}pt` : "字号未测";
          return (
            <div key={fid} className="card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong className="mono">{fid}</strong>
                <span className={`badge ${item.status === "failed" ? "badge-red" : item.status === "approved" && item.vision_exit_code === 0 ? "badge-green" : "badge-gray"}`}>{fontBadge}</span>
              </div>
              <div
                style={{
                  height: 126,
                  borderRadius: 8,
                  background: "var(--bg-subtle)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  overflow: "hidden",
                  fontSize: 12,
                  color: "var(--text-muted)",
                }}
              >
                {item.preview_url ? (
                  <img
                    src={`${item.preview_url}&t=${cacheBust}`}
                    alt={fid}
                    style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain" }}
                  />
                ) : (
                  <span>矢量 PDF / PNG 图件 ({fid}.pdf)</span>
                )}
              </div>
              <div className="muted">{item.status === "failed" ? "质检未通过" :
                item.manual_reviewed ? "已人工复核" : item.status === "approved" && item.vision_exit_code === 0 ?
                  "视觉审核通过" : "未完成视觉审核"}</div>
              <button
                className="btn btn-sm"
                onClick={() => {
                  setActiveFig(fid);
                  setInstruction("");
                  setTemplateId("");
                  setPalette(item.palette || "blue");
                  setCaption(item.caption || "");
                  setSandboxState(null);
                  setMsg("");
                }}
                data-testid={`redo-fig-${fid}`}
              >
                <RefreshCw size={13} /> 单图沙盒重绘
              </button>
            </div>
          );
        })}
      </div>

      </>}

      {activeFig && (
        <div className="modal-backdrop" onClick={close}>
          <div className="modal-panel" style={{ maxWidth: 820 }} onClick={(e) => e.stopPropagation()} data-testid="figure-redo-modal">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <h3 style={{ margin: 0, fontSize: 17 }}>
                <Sparkles size={16} style={{ verticalAlign: "-2px", marginRight: 6 }} />
                单图沙盒重绘 · <span className="mono">{activeFig}</span>
              </h3>
              <button className="btn btn-sm" onClick={close}>
                <X size={15} />
              </button>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 160px 130px", gap: 10, marginBottom: 12 }}>
              <input
                disabled={busy}
                className="input"
                placeholder="可选，填写文字将调用 U4 模型修改源码"
                value={instruction}
                onChange={(e) => setInstruction(e.target.value)}
              />
              <input
                disabled={busy}
                className="input"
                placeholder="可选模板 ID（如 roadmap-pipeline）"
                value={templateId}
                onChange={(e) => setTemplateId(e.target.value)}
              />
              <select disabled={busy} className="select" value={palette} onChange={(e) => setPalette(e.target.value)}>
                {PALETTES.map((p) => (
                  <option key={p} value={p}>
                    配色：{p}
                  </option>
                ))}
              </select>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 14 }}>
              <div className="card" style={{ background: "var(--bg-subtle)", textAlign: "center", padding: 14 }}>
                <div style={{ fontWeight: 600, marginBottom: 8 }}>原图（已锁定）</div>
                {beforeUrl ? (
                  <img
                    src={`${beforeUrl}&t=${cacheBust}`}
                    alt="before"
                    style={{ maxWidth: "100%", maxHeight: 220, objectFit: "contain", borderRadius: 6, background: "#fff" }}
                  />
                ) : (
                  <div className="mono muted" style={{ fontSize: 12, padding: "40px 0" }}>
                    work/figures/{activeFig}.pdf（尚未生成）
                  </div>
                )}
              </div>
              <div className="card" style={{ background: "var(--bg-subtle)", textAlign: "center", padding: 14 }}>
                <div style={{ fontWeight: 600, marginBottom: 8 }}>沙盒预览图</div>
                {afterUrl ? (
                  <img
                    src={`${afterUrl}&t=${cacheBust}`}
                    alt="after"
                    style={{ maxWidth: "100%", maxHeight: 220, objectFit: "contain", borderRadius: 6, background: "#fff" }}
                  />
                ) : (
                  <div className="mono muted" style={{ fontSize: 12, padding: "40px 0" }}>
                    {sandboxState ? String(sandboxState.sandbox_dir || "沙盒已就绪") : "点击下方「生成沙盒预览」"}
                  </div>
                )}
              </div>
            </div>

            {draft && <p>模板内为示意内容，请按真实数据核对公式、标注和统计量。</p>}
            {checkRes && (
              <div className="card" style={{ marginBottom: 12, padding: "8px 12px", fontSize: 12.5 }}>
                质检结果：
                <strong style={{ marginLeft: 4 }}>
                  {checkRes.exit_code === 0 ? "机械与视觉审核通过" :
                    checkRes.exit_code === 2 && checkRes.mechanical_passed ? "机检通过，视觉服务不可用" : "质检未通过"}
                </strong>
                {typeof checkRes.min_font_pt === "number" && checkRes.min_font_pt > 0 && (
                  <span className="muted" style={{ marginLeft: 10 }}>
                    印刷最小字号：{checkRes.min_font_pt.toFixed(2)}pt
                  </span>
                )}
                {checkRes.issues?.map((issue, idx) => <div key={idx}>{issue.description}</div>)}
                {checkRes.exit_code === 2 && checkRes.mechanical_passed && (
                  <label style={{ display: "block", marginTop: 8 }}>
                    <input type="checkbox" checked={reviewed} onChange={(e) => setReviewed(e.target.checked)} />
                    我已人工核对图件内容、数据和版式
                  </label>
                )}
                <label style={{ display: "block", marginTop: 8 }}>
                  图注 <input className="input" value={caption} onChange={(e) => setCaption(e.target.value)} />
                </label>
              </div>
            )}

            {msg && <div className="badge badge-blue" style={{ marginBottom: 12, padding: "6px 10px" }}>{msg}</div>}

            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
              <button className="btn" onClick={close}>
                放弃
              </button>
              <button className="btn" disabled={busy} onClick={() => startRedo(activeFig)} data-testid="btn-start-sandbox">
                <RefreshCw size={14} /> 生成沙盒预览
              </button>
              <button
                className="btn btn-primary"
                disabled={busy || !sandboxState?.accepted || !afterUrl || !caption.trim() || !checkRes?.mechanical_passed ||
                  (checkRes.exit_code !== 0 && !(checkRes.exit_code === 2 && reviewed))}
                onClick={() => adoptRedo(activeFig)}
                data-testid="btn-adopt-sandbox"
              >
                <Check size={14} /> 采用新图（原图自动备份）
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
