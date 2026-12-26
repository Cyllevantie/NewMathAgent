/* Floating popovers anchored to the composer footer: chat sub-agent config, cache telemetry, and token usage. */

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { formatForkBaseLabel } from "../../api/adapters";
import { EFFORT_LEVELS, STAGES } from "../../data/constants";
import { fmtTokens } from "../../lib/format";
import { useStudio } from "../../state/StudioContext";
import type { EffortLevel } from "../../types/studio";
import { ModelComboBox } from "../common/ModelComboBox";
import { Icon } from "../common/Icon";

interface PopoverProps {
  anchorEl: HTMLElement | null;
  onClose: () => void;
}

function useAnchoredPopover(
  anchorEl: HTMLElement | null,
  align: "left" | "right",
  defaultWidth: number,
  defaultHeight: number,
  onClose: () => void,
) {
  const popRef = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<{ left: number; top: number }>({ left: 14, top: 14 });

  useLayoutEffect(() => {
    if (!anchorEl) return;
    const rect = anchorEl.getBoundingClientRect();
    const popW = popRef.current?.offsetWidth || defaultWidth;
    const popH = popRef.current?.offsetHeight || defaultHeight;
    const rawLeft = align === "left" ? rect.left : rect.right - popW;
    setPos({
      left: Math.min(window.innerWidth - popW - 14, Math.max(14, rawLeft)),
      top: Math.max(14, Math.min(window.innerHeight - popH - 14, rect.top - popH - 10)),
    });
  }, [anchorEl, align, defaultWidth, defaultHeight]);

  useEffect(() => {
    const onDown = (e: MouseEvent) => {
      const target = e.target as HTMLElement;
      if (popRef.current?.contains(target) || anchorEl?.contains(target) || target.closest(".model-combo-menu")) {
        return;
      }
      onClose();
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("mousedown", onDown);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      window.removeEventListener("keydown", onKey);
    };
  }, [anchorEl, onClose]);

  return { popRef, pos };
}

export function ChatModelPopover({ anchorEl, onClose }: PopoverProps) {
  const { activeWork, activeModelSettings, getChatSubagentConfig, setWorkChatOverride, openSettings, resetDiscussion } =
    useStudio();
  const epoch = activeWork.discussionEpoch;
  const showEpochRow = Boolean(epoch || !activeWork.isDemo);
  const { popRef, pos } = useAnchoredPopover(anchorEl, "left", 410, showEpochRow ? 148 : 110, onClose);
  const cfg = getChatSubagentConfig(activeWork);

  return (
    <div
      ref={popRef}
      className="popover"
      role="dialog"
      aria-label="对话子代理配置"
      style={{ width: 410, maxWidth: "92vw", left: pos.left, top: pos.top }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 10 }}>
        <strong style={{ fontSize: 13.5 }}><Icon name="sparkle" size={12} /> 对话子代理配置</strong>
        <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
          <button
            type="button"
            className="btn btn-sm"
            style={{ padding: "3px 8px", fontSize: 11.5 }}
            onClick={() => {
              onClose();
              openSettings();
            }}
          >
            <Icon name="settings" size={12} /> 模型与接口配置
          </button>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
            <Icon name="x" size={12} />
          </button>
        </div>
      </div>

      <div className="chat-model-row" style={{ fontSize: 12.5 }}>
        <ModelComboBox
          value={activeWork.chatModelOverride || ""}
          onChange={(nextVal) => setWorkChatOverride(nextVal.trim() || null, undefined)}
          fetchedModels={activeModelSettings.fetchedModels}
          placeholder={`沿用默认（${cfg.defaultModel}）`}
          allowInherit
          inheritLabel={`（沿用默认 · ${cfg.defaultModel}）`}
        />
        <select
          className="select"
          value={cfg.effort}
          onChange={(e) => {
            const val = e.target.value as EffortLevel;
            setWorkChatOverride(undefined, val === cfg.defaultEffort ? null : val);
          }}
        >
          {EFFORT_LEVELS.map((lv) => (
            <option key={lv.id} value={lv.id}>
              {lv.label}
            </option>
          ))}
        </select>
      </div>

      {showEpochRow && (
        <div className="epoch-footer">
          <span className="muted truncate" style={{ fontSize: 11.5 }}>
            {epoch
              ? `${formatForkBaseLabel(epoch.base_source, epoch.base_unit)} · 已聊 ${epoch.turn_count} 轮`
              : "只读讨论子代理将在发送消息时按需 Fork"}
          </span>
          {epoch && (
            <button
              type="button"
              className="btn btn-sm"
              style={{ padding: "2px 8px", fontSize: 11 }}
              title="归档当前讨论纪要并重置子代理，聊天记录会永久保留"
              onClick={() => {
                resetDiscussion();
                onClose();
              }}
            >
              <Icon name="refresh" size={12} /> 新话题
            </button>
          )}
        </div>
      )}
    </div>
  );
}

export function CachePopover({ anchorEl, onClose }: PopoverProps) {
  const { activeWork } = useStudio();
  const cache = activeWork.cache;
  const alerts = cache.alerts || [];
  const redCount = cache.redAlertCount ?? alerts.filter((a) => a.severity === "red").length;
  const yellowCount = cache.yellowAlertCount ?? alerts.filter((a) => a.severity === "yellow").length;
  const recentAlerts = alerts.slice(-4).reverse();
  const hitTone =
    redCount > 0 || cache.healthLamp === "red"
      ? { bg: "var(--red-soft, rgba(220,38,38,0.1))", border: "var(--red-border, rgba(220,38,38,0.32))", fg: "var(--red, #dc2626)" }
      : yellowCount > 0 || cache.suspect || cache.healthLamp === "yellow"
        ? { bg: "var(--yellow-soft)", border: "var(--yellow-border)", fg: "var(--yellow)" }
        : { bg: "var(--green-soft)", border: "var(--green-border)", fg: "var(--green)" };
  const pricingUnknown = cache.pricingKnown === false;
  const { popRef, pos } = useAnchoredPopover(anchorEl, "right", 350, alerts.length ? 360 : 275, onClose);

  return (
    <div
      ref={popRef}
      className="popover"
      role="dialog"
      aria-label="缓存复用详情"
      style={{ width: 350, maxWidth: "92vw", left: pos.left, top: pos.top }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
        <strong style={{ fontSize: 13.5 }}><Icon name="bolt" size={12} /> 上下文缓存复用</strong>
        <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
          <Icon name="x" size={12} />
        </button>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 10, fontSize: 12.5 }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div style={{ padding: 9, borderRadius: "var(--radius-sm)", background: hitTone.bg, border: `1px solid ${hitTone.border}` }}>
            <div className="muted" style={{ fontSize: 11 }}>上下文复用率</div>
            <div style={{ fontSize: 19, fontWeight: 700, color: hitTone.fg }}>{cache.hitRate}%</div>
            {(redCount > 0 || yellowCount > 0) && (
              <div style={{ fontSize: 10.5, color: hitTone.fg, marginTop: 2 }}>
                {redCount > 0 ? `${redCount} 红` : ""}
                {redCount > 0 && yellowCount > 0 ? " · " : ""}
                {yellowCount > 0 ? `${yellowCount} 黄` : ""} 告警
              </div>
            )}
          </div>
          <div style={{ padding: 9, borderRadius: "var(--radius-sm)", background: "var(--brand-soft)", border: "1px solid var(--brand-border)" }}>
            <div className="muted" style={{ fontSize: 11 }}>估算节省开销</div>
            <div style={{ fontSize: pricingUnknown ? 15 : 19, fontWeight: 700, color: "var(--brand)" }}>
              {cache.suspect ? "待核对" : pricingUnknown ? "价格未配置" : `约 ${cache.savedPct}%`}
            </div>
            <div className="muted" style={{ fontSize: 10, marginTop: 2 }}>
              {pricingUnknown
                ? "仅统计真实命中率，无金额估算"
                : (cache.unpricedStepCount || 0) > 0
                  ? `按参考单价估算，含 ${cache.unpricedStepCount} 步未定价模型未计入金额`
                  : "按参考单价估算，非实际账单"}
            </div>
          </div>
        </div>
        {cache.suspect && (
          <div className="cache-alert-banner is-yellow" role="status">
            服务商连续多步回报仅 1 个未缓存 token，命中率及费用估算需核对。
          </div>
        )}
        {recentAlerts.length > 0 && (
          <div className="cache-alert-box" role="region" aria-label="缓存健康告警">
            <div className="cache-alert-box-head">
              <span>缓存健康告警</span>
              <span className="mono">
                {redCount > 0 && <strong className="cache-alert-cnt is-red">{redCount} 红</strong>}
                {yellowCount > 0 && <strong className="cache-alert-cnt is-yellow">{yellowCount} 黄</strong>}
              </span>
            </div>
            <div className="cache-alert-list">
              {recentAlerts.map((a, idx) => (
                <div key={`${a.code}-${a.stepIndex}-${idx}`} className={`cache-alert-item is-${a.severity}`}>
                  <span className="cache-alert-dot" />
                  <div style={{ minWidth: 0 }}>
                    <div className="cache-alert-meta mono">
                      {a.unit || "全局"} · Step #{a.stepIndex}
                      {a.timestamp ? ` · ${a.timestamp}` : ""}
                    </div>
                    <div className="cache-alert-msg">{a.message}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 4 }}>
            <span>{activeWork.cache.contextWindow || activeWork.isDemo ? "最近一次上下文占用" : "最近一次压缩阈值占比"}</span>
            <span className="mono">{activeWork.cache.contextReported === false ? "未上报"
              : activeWork.cache.contextWindow || activeWork.cache.hardThreshold || activeWork.isDemo
              ? `${activeWork.cache.contextPct}%` : "—"}</span>
          </div>
          <div className="bar-track">
            <div className="bar-fill" style={{ width: `${activeWork.cache.contextPct}%`, background: "var(--brand)" }} />
          </div>
          {!!activeWork.cache.contextWindow && (
            <div className="muted" style={{ fontSize: 11, marginTop: 4 }}>
              {activeWork.cache.contextReported === false ? "—" : (activeWork.cache.contextUsed ?? 0).toLocaleString()} / {activeWork.cache.contextWindow.toLocaleString()} tokens
              {!!activeWork.cache.hardThreshold && ` · 压缩阈值 ${activeWork.cache.hardThreshold.toLocaleString()}`}
            </div>
          )}
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 5, borderTop: "1px solid var(--border)", paddingTop: 8 }}>
          <div style={{ fontWeight: 600, fontSize: 12 }}>各阶段缓存复用</div>
          {STAGES.map((s, idx) => {
            const pct = activeWork.cache.stages[idx] || 0;
            return (
              <div key={s.id} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 11.5 }}>
                <span style={{ width: 74 }} className="muted">
                  {s.num} {s.title}
                </span>
                <div className="bar-track" style={{ flex: 1 }}>
                  <div className="bar-fill" style={{ width: `${pct}%` }} />
                </div>
                <span className="mono" style={{ width: 34, textAlign: "right" }}>
                  {pct ? `${pct}%` : "—"}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function fmtSharePct(part: number, total: number): string {
  if (!part || part <= 0 || total <= 0) return "0%";
  const pct = (part / total) * 100;
  if (pct < 0.1) return "<0.1%";
  if (pct < 10) return `${pct.toFixed(1)}%`;
  return `${Math.round(pct)}%`;
}

export function TokenPopover({ anchorEl, onClose }: PopoverProps) {
  const { activeWork, activeModelSettings } = useStudio();
  const { popRef, pos } = useAnchoredPopover(anchorEl, "right", 356, 278, onClose);
  const tk = activeWork.tokens || { input: 0, cached: 0, output: 0, stages: [0, 0, 0, 0, 0] };
  const cachedVal = Math.max(0, tk.cached || 0);
  const inputVal = Math.max(0, tk.input || 0);
  const outputVal = Math.max(0, tk.output || 0);
  const tot = Math.max(1, cachedVal + inputVal + outputVal);
  const cachedWidth = (cachedVal / tot) * 100;
  const inputWidth = (inputVal / tot) * 100;
  const outputWidth = (outputVal / tot) * 100;
  const maxStage = Math.max(1, ...(tk.stages || [0]));

  return (
    <div
      ref={popRef}
      className="popover"
      role="dialog"
      aria-label="Token 消耗详情"
      style={{ width: 356, left: pos.left, top: pos.top }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
        <strong style={{ fontSize: 13.5 }}>Token 消耗</strong>
        <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
          <Icon name="x" size={12} />
        </button>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 10, fontSize: 12.5 }}>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 7 }}>
          <div style={{ padding: 8, borderRadius: "var(--radius-sm)", background: "var(--brand-soft)", border: "1px solid var(--brand-border)" }}>
            <div className="muted" style={{ fontSize: 10.5 }}>总消耗</div>
            <div className="mono" style={{ fontSize: 16, fontWeight: 700, color: "var(--brand)" }}>
              {fmtTokens(cachedVal + inputVal + outputVal)}
            </div>
          </div>
          <div style={{ padding: 8, borderRadius: "var(--radius-sm)", background: "var(--green-soft)", border: "1px solid var(--green-border)" }}>
            <div className="muted" style={{ fontSize: 10.5 }}>输入 / 缓存</div>
            <div className="mono" style={{ fontSize: 16, fontWeight: 700, color: "var(--green)" }}>
              {fmtTokens(cachedVal + inputVal)}
            </div>
          </div>
          <div style={{ padding: 8, borderRadius: "var(--radius-sm)", background: "var(--yellow-soft)", border: "1px solid var(--yellow-border)" }}>
            <div className="muted" style={{ fontSize: 10.5 }}>输出 / 推理</div>
            <div className="mono" style={{ fontSize: 16, fontWeight: 700, color: "var(--yellow)" }}>
              {fmtTokens(outputVal)}
            </div>
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div className="token-stack-bar">
            {cachedVal > 0 && (
              <div
                className="token-seg-cached"
                style={{ flexGrow: cachedWidth, width: `${cachedWidth.toFixed(3)}%` }}
                title={`缓存命中 ${fmtTokens(cachedVal)} (${fmtSharePct(cachedVal, tot)})`}
              />
            )}
            {inputVal > 0 && (
              <div
                className="token-seg-input"
                style={{ flexGrow: inputWidth, width: `${inputWidth.toFixed(3)}%` }}
                title={`新输入 ${fmtTokens(inputVal)} (${fmtSharePct(inputVal, tot)})`}
              />
            )}
            {outputVal > 0 && (
              <div
                className="token-seg-output"
                style={{ flexGrow: outputWidth, width: `${outputWidth.toFixed(3)}%` }}
                title={`输出 ${fmtTokens(outputVal)} (${fmtSharePct(outputVal, tot)})`}
              />
            )}
          </div>
          <div className="token-legend">
            <span className="token-legend-item">
              <span className="token-legend-swatch" style={{ background: "var(--green)" }} />
              缓存命中 <strong className="mono">{fmtTokens(cachedVal)}</strong>
              <span className="muted">({fmtSharePct(cachedVal, tot)})</span>
            </span>
            <span className="token-legend-item">
              <span className="token-legend-swatch" style={{ background: "var(--brand)" }} />
              新输入 <strong className="mono">{fmtTokens(inputVal)}</strong>
              <span className="muted">({fmtSharePct(inputVal, tot)})</span>
            </span>
            <span className="token-legend-item">
              <span className="token-legend-swatch" style={{ background: "var(--yellow)" }} />
              输出 <strong className="mono">{fmtTokens(outputVal)}</strong>
              <span className="muted">({fmtSharePct(outputVal, tot)})</span>
            </span>
          </div>
        </div>

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 12 }}>
          <span>模型生成速度</span>
          <span className="mono">
            {tk.tps && tk.tps > 0 ? `${tk.tps.toFixed(1)} tok/s` : "—"}
            {tk.avgTps && tk.avgTps > 0 ? `（平均 ${tk.avgTps.toFixed(1)} tok/s）` : ""}
          </span>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 5, borderTop: "1px solid var(--border)", paddingTop: 8 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 12 }}>
            <span style={{ fontWeight: 600 }}>各阶段消耗分布</span>
            <span className="muted mono" style={{ fontSize: 10.5 }}>
              窗口 {activeModelSettings.contextWindow}
            </span>
          </div>
          {STAGES.map((s, idx) => {
            const val = tk.stages?.[idx] || 0;
            const pct = val ? Math.max(6, Math.round((val / maxStage) * 100)) : 0;
            const mdl = activeModelSettings.stageModels[s.id] || activeModelSettings.primaryModel;
            return (
              <div key={s.id} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 11.5 }}>
                <span style={{ width: 74 }} className="muted truncate" title={mdl}>
                  {s.num} {s.title}
                </span>
                <div className="bar-track" style={{ flex: 1 }}>
                  <div className="bar-fill" style={{ width: `${pct}%`, background: "var(--brand)" }} />
                </div>
                <span className="mono" style={{ width: 44, textAlign: "right" }}>
                  {val ? fmtTokens(val) : "—"}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
