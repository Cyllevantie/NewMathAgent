/** Three-tier live prompt-cache and context-watermark diagnostic panel. */

import { useState } from "react";
import { AlertCircle, ChevronDown, ChevronUp, Scissors, Zap } from "lucide-react";
import type { CacheBucket, CacheTelemetryPayload, TelemetryStepRow } from "../api/types";

interface CacheTelemetryBarProps {
  data: CacheTelemetryPayload | null;
}

function fmtK(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return String(n);
}

function fmtRate(bucket: CacheBucket): string {
  if (bucket.cache_status !== "reported" || bucket.weighted_hit_rate === null) {
    return "上游未回报";
  }
  return `${(bucket.weighted_hit_rate * 100).toFixed(1)}%`;
}

function markerGlyph(kind: TelemetryStepRow["event_kind"]): string {
  if (kind === "compact_live_cut") return "✂";
  if (kind === "compact_hard") return "🗜";
  if (kind === "keepalive") return "💓";
  if (kind === "resume") return "🔄";
  return "";
}

export function CacheTelemetryBar({ data }: CacheTelemetryBarProps) {
  const [drawerOpen, setDrawerOpen] = useState(false);

  if (!data) {
    return (
      <div className="card" style={{ marginBottom: 16, padding: "12px 16px" }}>
        <span className="muted">缓存与上下文遥测加载中...</span>
      </div>
    );
  }

  const t1 = data.tier1_global;
  const alerts = data.alerts || [];
  const hardThreshold = t1.hard_threshold || 450_000;
  const physicalWindow = t1.physical_window || 500_000;
  const watermarkPct = Math.min(100, (t1.context_used / Math.max(1, physicalWindow)) * 100);
  const thresholdPct = Math.min(100, (hardThreshold / Math.max(1, physicalWindow)) * 100);
  const lampClass = `lamp lamp-${t1.health_lamp}`;
  const badgeClass = `badge badge-${t1.health_lamp}`;
  const units = ["U1", "U2", "U3", "U4", "U5"];

  const modelSteps = data.tier3_steps.filter((s) => s.event_kind === "model_step");
  const svgW = 680;
  const svgH = 120;
  const maxX = Math.max(1, data.tier3_steps.length - 1);

  const hitPoints = modelSteps
    .map((s) => {
      const idx = data.tier3_steps.indexOf(s);
      const x = (idx / maxX) * (svgW - 24) + 12;
      const pct = s.cache_hit_rate !== null ? s.cache_hit_rate : 0;
      const y = svgH - 14 - pct * (svgH - 28);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  const ctxPoints = data.tier3_steps
    .map((s, idx) => {
      const x = (idx / maxX) * (svgW - 24) + 12;
      const used = s.context_used || s.post_tokens || s.input_tokens || 0;
      const ratio = Math.min(1, used / Math.max(1, physicalWindow));
      const y = svgH - 14 - ratio * (svgH - 28);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <section className="card" style={{ marginBottom: 16, padding: "14px 16px" }} data-testid="cache-telemetry-panel">
      {/* Tier 1: Global permanent health bar */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          <span className={badgeClass}>
            <span className={lampClass} />
            缓存命中 {fmtRate(t1)}
          </span>
          <span className="mono" style={{ fontSize: 12 }}>
            Read <strong>{fmtK(t1.cache_read_tokens)}</strong> · Write{" "}
            <strong>{fmtK(t1.cache_write_tokens)}</strong> · Uncached{" "}
            <strong>{fmtK(t1.uncached_input_tokens)}</strong> · Out{" "}
            <strong>{fmtK(t1.output_tokens)}</strong>
          </span>
          <span className="badge badge-green">
            <Zap size={12} /> 省费 ${t1.cache_saved_usd.toFixed(3)}
          </span>
          <span className="badge badge-blue">
            <Scissors size={12} /> 已小切 {t1.live_cut_count} 刀
          </span>
          {alerts.length > 0 && (
            <span className={`badge ${alerts.some((a) => a.severity === "red") ? "badge-red" : "badge-yellow"}`}>
              <AlertCircle size={12} /> {alerts.length} 条告警
            </span>
          )}
        </div>

        <button className="btn btn-sm" onClick={() => setDrawerOpen((o) => !o)} data-testid="toggle-cache-drawer">
          逐轮诊断抽屉 {drawerOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </button>
      </div>

      {/* Watermark bar */}
      <div style={{ marginTop: 10 }}>
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, marginBottom: 4 }}>
          <span className="muted">
            上下文水位：<strong className="mono">{fmtK(t1.context_used)}</strong> / 硬压阈值{" "}
            <strong className="mono">{fmtK(hardThreshold)}</strong> / 窗口{" "}
            <strong className="mono">{fmtK(physicalWindow)}</strong>
          </span>
          <span className="muted">硬压 {t1.hard_compact_count} 次 · 小切释放 {fmtK(t1.live_cut_tokens_saved)}</span>
        </div>
        <div className="progress-track" style={{ position: "relative" }}>
          <div
            className="progress-fill"
            style={{
              width: `${watermarkPct}%`,
              background: watermarkPct >= thresholdPct ? "var(--red)" : "var(--brand)",
            }}
          />
          <div
            title={`硬压阈值 ${fmtK(hardThreshold)}`}
            style={{
              position: "absolute",
              left: `${thresholdPct}%`,
              top: 0,
              bottom: 0,
              width: 2,
              background: "var(--yellow)",
            }}
          />
        </div>
      </div>

      {/* Tier 2: Per-unit cache badges */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 10 }}>
        {units.map((u) => {
          const b = data.tier2_by_unit[u];
          if (!b) return null;
          return (
            <div
              key={u}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 6,
                padding: "4px 10px",
                borderRadius: 8,
                background: "var(--bg-subtle)",
                fontSize: 12,
              }}
            >
              <span className={`lamp lamp-${b.health_lamp}`} />
              <strong>{u}</strong>
              <span className="mono">{fmtRate(b)}</span>
              <span className="muted">✂{b.live_cut_count}</span>
              <span className="muted">${b.cache_saved_usd.toFixed(2)}</span>
            </div>
          );
        })}
      </div>

      {/* Automated alerts bar */}
      {alerts.length > 0 && (
        <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 10 }}>
          {alerts.map((al, i) => (
            <div
              key={`${al.code}-${i}`}
              style={{
                padding: "7px 11px",
                borderRadius: 8,
                fontSize: 12.5,
                background: al.severity === "red" ? "var(--red-soft)" : "var(--yellow-soft)",
                color: al.severity === "red" ? "var(--red)" : "var(--yellow)",
                fontWeight: 500,
              }}
            >
              [{al.code}] Step #{al.step_index} ({al.unit}): {al.message}
            </div>
          ))}
        </div>
      )}

      {/* Tier 3: Expandable step-by-step curve drawer */}
      {drawerOpen && (
        <div style={{ marginTop: 14, borderTop: "1px solid var(--border)", paddingTop: 12 }} data-testid="cache-tier3-drawer">
          <div style={{ fontSize: 12, marginBottom: 8, display: "flex", justifyContent: "space-between" }}>
            <span style={{ fontWeight: 600 }}>逐轮命中率（绿）与上下文水位（蓝）曲线</span>
            <span className="muted">锚点：✂ 小切 / 🗜 硬压 / 💓 240s保活 / 🔄 --resume 续接</span>
          </div>
          {data.tier3_steps.length === 0 ? (
            <div className="muted" style={{ fontSize: 12.5, padding: "12px 0" }}>
              暂无遥测步骤，启动工作流后实时绘制曲线。
            </div>
          ) : (
            <>
              <svg viewBox={`0 0 ${svgW} ${svgH}`} style={{ width: "100%", height: 130, background: "var(--bg-subtle)", borderRadius: 8 }}>
                {ctxPoints && <polyline fill="none" stroke="var(--brand)" strokeWidth="2" points={ctxPoints} />}
                {hitPoints && <polyline fill="none" stroke="var(--green)" strokeWidth="2" points={hitPoints} />}
                {data.tier3_steps.map((s, idx) => {
                  const glyph = markerGlyph(s.event_kind);
                  if (!glyph) return null;
                  const x = (idx / maxX) * (svgW - 24) + 12;
                  return (
                    <g key={idx}>
                      <line x1={x} y1={10} x2={x} y2={svgH - 12} stroke="var(--yellow)" strokeDasharray="3,3" />
                      <text x={x - 5} y={14} fontSize="11">
                        {glyph}
                      </text>
                    </g>
                  );
                })}
              </svg>
              <div style={{ maxHeight: 170, overflowY: "auto", marginTop: 10 }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                  <thead>
                    <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)", color: "var(--text-muted)" }}>
                      <th style={{ padding: "4px 6px" }}>#</th>
                      <th>单元</th>
                      <th>事件</th>
                      <th>命中率</th>
                      <th>Read/Write/Uncached</th>
                      <th>水位</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.tier3_steps.slice(-20).map((s) => (
                      <tr key={`${s.step_index}-${s.timestamp}`} style={{ borderBottom: "1px solid var(--border)" }}>
                        <td className="mono" style={{ padding: "4px 6px" }}>{s.step_index}</td>
                        <td>{s.unit}</td>
                        <td>{markerGlyph(s.event_kind)} {s.event_kind}</td>
                        <td className="mono">
                          {s.event_kind !== "model_step"
                            ? "-"
                            : s.cache_status === "reported" && s.cache_hit_rate !== null
                              ? `${(s.cache_hit_rate * 100).toFixed(1)}%`
                              : "unknown"}
                        </td>
                        <td className="mono">
                          {fmtK(s.cache_read_tokens)} / {fmtK(s.cache_write_tokens)} / {fmtK(s.uncached_input_tokens)}
                        </td>
                        <td className="mono">{fmtK(s.context_used || s.post_tokens)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      )}
    </section>
  );
}
