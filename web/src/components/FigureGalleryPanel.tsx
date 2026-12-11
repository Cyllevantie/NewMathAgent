/** U4 figure gallery with isolated sandbox single-figure redraw and real side-by-side PNG comparison modal. */

import { useEffect, useState } from "react";
import { Check, RefreshCw, Sparkles, X } from "lucide-react";
import { api } from "../api/client";
import type { WorkspaceFigureItem } from "../api/types";

interface FigureGalleryPanelProps {
  projectId: string;
  figurePaths: string[];
  onRefresh: () => void;
}

const PALETTES = ["ink", "blue", "mist", "print"];

export function FigureGalleryPanel({ projectId, figurePaths, onRefresh }: FigureGalleryPanelProps) {
  const [figures, setFigures] = useState<WorkspaceFigureItem[]>([]);
  const [activeFig, setActiveFig] = useState<string | null>(null);
  const [instruction, setInstruction] = useState("");
  const [templateId, setTemplateId] = useState("");
  const [palette, setPalette] = useState("blue");
  const [sandboxState, setSandboxState] = useState<Record<string, unknown> | null>(null);
  const [cacheBust, setCacheBust] = useState(0);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  const loadFigures = () => {
    api
      .listWorkspaceFigures(projectId)
      .then((res) => setFigures(res.figures || []))
      .catch(() => {});
  };

  useEffect(() => {
    loadFigures();
  }, [projectId, figurePaths.length]);

  const figCards: WorkspaceFigureItem[] =
    figures.length > 0
      ? figures
      : (figurePaths.length > 0 ? figurePaths : ["fig_roadmap", "fig_q1_main", "fig_q2_main"]).map((fid) => ({
          fig_id: fid,
        }));

  const activeItem = figCards.find((f) => f.fig_id === activeFig) || null;

  const startRedo = async (figId: string) => {
    setBusy(true);
    setMsg("");
    try {
      const res = await api.figureRedo(projectId, figId, {
        instruction: instruction.trim() || "优化图注字号、去重叠并突出最优对比项",
        template_id: templateId.trim() || undefined,
        palette,
        adopt: false,
      });
      setSandboxState(res);
      setCacheBust(Date.now());
      if (res.accepted === false && res.error) {
        setMsg(`沙盒重绘出现错误：${String(res.error)}`);
      } else {
        setMsg(`已在隔离沙盒完成重绘（模式：${String(res.mode || "sandbox")}），确认无误后点击「采用新图」。`);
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
      await api.figureRedo(projectId, figId, {
        adopt: true,
        sandbox_dir: sandboxState ? String(sandboxState.sandbox_dir || "") : undefined,
      });
      setMsg("已归档旧图至 .workspace/versions/ 并原子替换完成。");
      setSandboxState(null);
      setCacheBust(Date.now());
      loadFigures();
      onRefresh();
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
      ? (sandboxState.check_result as { exit_code?: number; min_font_pt?: number; issues?: Array<{ description?: string }> })
      : null;

  return (
    <div data-testid="figure-gallery-panel">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <span className="muted" style={{ fontSize: 12.5 }}>
          单图画完即审（check_figure 流式视觉闭环）；点击任意图件可发起隔离沙盒局部重绘，不影响其余图件。
        </span>
      </div>

      <div className="grid-cards">
        {figCards.map((item) => {
          const fid = item.fig_id;
          const fontBadge = item.min_font_pt ? `最小 ${item.min_font_pt.toFixed(1)}pt` : "印刷 ≥8pt";
          return (
            <div key={fid} className="card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong className="mono">{fid}</strong>
                <span className={`badge ${item.status === "failed" ? "badge-red" : "badge-green"}`}>{fontBadge}</span>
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
              <button
                className="btn btn-sm"
                onClick={() => {
                  setActiveFig(fid);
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

      {activeFig && (
        <div className="modal-backdrop" onClick={() => setActiveFig(null)}>
          <div className="modal-panel" style={{ maxWidth: 820 }} onClick={(e) => e.stopPropagation()} data-testid="figure-redo-modal">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <h3 style={{ margin: 0, fontSize: 17 }}>
                <Sparkles size={16} style={{ verticalAlign: "-2px", marginRight: 6 }} />
                单图沙盒重绘 · <span className="mono">{activeFig}</span>
              </h3>
              <button className="btn btn-sm" onClick={() => setActiveFig(null)}>
                <X size={15} />
              </button>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 160px 130px", gap: 10, marginBottom: 12 }}>
              <input
                className="input"
                placeholder="输入修改要求（例如：加大图例字号、标出最优拐点、换用蓝灰配色）"
                value={instruction}
                onChange={(e) => setInstruction(e.target.value)}
              />
              <input
                className="input"
                placeholder="可选模板 ID（如 roadmap-pipeline）"
                value={templateId}
                onChange={(e) => setTemplateId(e.target.value)}
              />
              <select className="select" value={palette} onChange={(e) => setPalette(e.target.value)}>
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

            {checkRes && (
              <div className="card" style={{ marginBottom: 12, padding: "8px 12px", fontSize: 12.5 }}>
                质检结果：
                <strong style={{ marginLeft: 4 }}>
                  {checkRes.exit_code === 0 ? "通过" : `检出 ${checkRes.issues?.length || 0} 项问题`}
                </strong>
                {typeof checkRes.min_font_pt === "number" && checkRes.min_font_pt > 0 && (
                  <span className="muted" style={{ marginLeft: 10 }}>
                    印刷最小字号：{checkRes.min_font_pt.toFixed(2)}pt
                  </span>
                )}
              </div>
            )}

            {msg && <div className="badge badge-blue" style={{ marginBottom: 12, padding: "6px 10px" }}>{msg}</div>}

            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
              <button className="btn" onClick={() => setActiveFig(null)}>
                放弃
              </button>
              <button className="btn" disabled={busy} onClick={() => startRedo(activeFig)} data-testid="btn-start-sandbox">
                <RefreshCw size={14} /> 生成沙盒预览
              </button>
              <button
                className="btn btn-primary"
                disabled={busy || !sandboxState || sandboxState.accepted === false}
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
