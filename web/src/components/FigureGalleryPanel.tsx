/** U4 figure gallery with isolated sandbox single-figure redraw and side-by-side comparison modal. */

import { useState } from "react";
import { Check, RefreshCw, Sparkles, X } from "lucide-react";
import { api } from "../api/client";

interface FigureGalleryPanelProps {
  projectId: string;
  figurePaths: string[];
  onRefresh: () => void;
}

const PALETTES = ["ink", "blue", "mist", "print"];

export function FigureGalleryPanel({ projectId, figurePaths, onRefresh }: FigureGalleryPanelProps) {
  const [activeFig, setActiveFig] = useState<string | null>(null);
  const [instruction, setInstruction] = useState("");
  const [palette, setPalette] = useState("blue");
  const [sandboxState, setSandboxState] = useState<Record<string, unknown> | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  const figIds = figurePaths.length > 0 ? figurePaths : ["fig_roadmap", "fig_q1_main", "fig_q2_main"];

  const startRedo = async (figId: string) => {
    setBusy(true);
    setMsg("");
    try {
      const res = await api.figureRedo(projectId, figId, {
        instruction: instruction.trim() || "优化图注字号、去重叠并突出最优对比项",
        palette,
        adopt: false,
      });
      setSandboxState(res);
      setMsg("已在 .workspace/_sandbox/ 创建隔离重绘沙盒，可并排预览后点击「采用新图」。");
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
      await api.figureRedo(projectId, figId, { adopt: true });
      setMsg("已归档旧图至 .workspace/versions/ 并原子替换完成。");
      setSandboxState(null);
      onRefresh();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div data-testid="figure-gallery-panel">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <span className="muted" style={{ fontSize: 12.5 }}>
          单图画完即审（check_figure 流式视觉闭环）；点击任意图件可发起隔离沙盒局部重绘，不影响其余图件。
        </span>
      </div>

      <div className="grid-cards">
        {figIds.map((fid) => (
          <div key={fid} className="card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <strong className="mono">{fid}</strong>
              <span className="badge badge-green">印刷 ≥8pt</span>
            </div>
            <div
              style={{
                height: 110,
                borderRadius: 8,
                background: "var(--bg-subtle)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 12,
                color: "var(--text-muted)",
              }}
            >
              矢量 PDF / PNG 图件 ({fid}.pdf)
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
        ))}
      </div>

      {activeFig && (
        <div className="modal-backdrop" onClick={() => setActiveFig(null)}>
          <div className="modal-panel" style={{ maxWidth: 720 }} onClick={(e) => e.stopPropagation()} data-testid="figure-redo-modal">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <h3 style={{ margin: 0, fontSize: 17 }}>
                <Sparkles size={16} style={{ verticalAlign: "-2px", marginRight: 6 }} />
                单图沙盒重绘 · <span className="mono">{activeFig}</span>
              </h3>
              <button className="btn btn-sm" onClick={() => setActiveFig(null)}>
                <X size={15} />
              </button>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 140px", gap: 10, marginBottom: 12 }}>
              <input
                className="input"
                placeholder="输入修改要求（例如：加大图例字号、标出最优拐点、换用蓝灰配色）"
                value={instruction}
                onChange={(e) => setInstruction(e.target.value)}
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
              <div className="card" style={{ background: "var(--bg-subtle)", textAlign: "center", padding: 20 }}>
                <div style={{ fontWeight: 600, marginBottom: 6 }}>原图（已锁定）</div>
                <div className="mono muted" style={{ fontSize: 12 }}>work/figures/{activeFig}.pdf</div>
              </div>
              <div className="card" style={{ background: "var(--bg-subtle)", textAlign: "center", padding: 20 }}>
                <div style={{ fontWeight: 600, marginBottom: 6 }}>沙盒预览图</div>
                <div className="mono muted" style={{ fontSize: 12 }}>
                  {sandboxState ? String(sandboxState.sandbox_dir || "沙盒已就绪") : "点击下方「生成沙盒预览」"}
                </div>
              </div>
            </div>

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
                disabled={busy || !sandboxState}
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
