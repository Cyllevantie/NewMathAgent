/* Stage detail tab showing focused stage model/effort config, gate efforts, live logs, and selectable report preview. */

import { lazy, Suspense } from "react";
import { useLogScroll } from "../../hooks/useLogScroll";
import { EFFORT_LEVELS, GATE_ROLES, STAGES } from "../../data/constants";
import { fmtDur, fullPathOf } from "../../lib/format";
import { useStudio } from "../../state/StudioContext";
const MarkdownPreview = lazy(() => import("../windows/MarkdownPreview").then(m => ({ default: m.MarkdownPreview })));

export function StageDetailPanel() {
  const { activeWork, modelSettings, openSettings, openFileViewer, openFileLocation, rerunStage } = useStudio();

  const stg = activeWork.focusedStage || activeWork.currentStage;
  const stgObj = STAGES.find((s) => s.id === stg) || STAGES[0];
  const stgIdx = STAGES.findIndex((s) => s.id === stg);
  const done = activeWork.stagesDone.includes(stg);
  const active = activeWork.currentStage === stg && !done;

  const customModel = modelSettings.stageModels[stg];
  const stageRoute = modelSettings.routeOverrides?.[stg];
  const effModel = customModel || modelSettings.primaryModel;
  const effApiType = stageRoute?.apiType || modelSettings.apiType;
  const hasCustomEndpoint = Boolean(stageRoute?.baseUrl || stageRoute?.usesCustomEndpoint);
  const effortId = modelSettings.stageEfforts[stg] || stgObj.recEffort;
  const effortObj = EFFORT_LEVELS.find((e) => e.id === effortId);
  const effortRes = modelSettings.effortResolutions?.[stg];
  const actualEffortLabel =
    effortRes?.mapped
      ? `${effortRes.effective}（自动映射自 ${effortRes.configured}）`
      : effortRes?.effective || effortId;
  const stageGates = GATE_ROLES.filter((g) => g.key.startsWith(`${stg}:`));
  const cachePct = activeWork.cache.stages?.[stgIdx] || 0;
  const logs = activeWork.stageLogs[stg] || [];
  const doc = activeWork.stageDocs[stg] || null;
  const sourceFile = doc?.sourceFile || `${stg}_report.md`;
  const matchedFile = activeWork.files.find((f) => f.name === sourceFile);

  const logBoxRef = useLogScroll(activeWork.id + stg, logs);
  const checkpoint = activeWork.unitStates?.[stg];
  const state = checkpoint?.status || (done ? "passed" : active && activeWork.status === "running" ? "running" :
    active && activeWork.status === "failed" ? "failed" : active && activeWork.status === "paused" ? "paused_confirm" : "pending");
  const labels: Record<string, string> = { pending: "待执行", passed: "已完成", failed: "执行失败",
    unavailable: "检查未完成", cancelled: "已停止", paused_confirm: "等待确认", running: "运行中" };

  return (
    <div className="stage-detail-wrap">
      <div className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <strong style={{ fontSize: 15 }}>
              阶段 {stgObj.num} · {stgObj.title} ({stg})
            </strong>
            <span
              className={`badge ${
                done ? "badge-green" : state === "running" ? "badge-brand" : state === "pending" ? "badge-gray" : "badge-yellow"
              }`}
            >
              {labels[state] || state}
            </span>
            <span className="badge badge-gray mono">⏱ {fmtDur(activeWork.stageDurations[stg])}</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-sm"
              disabled={activeWork.status === "running"}
              title={activeWork.status === "running" ? "运行中无法重跑，请先停止" : `从阶段 ${stgObj.num}（${stg}）开始执行`}
              onClick={() => rerunStage(stg)}
            >
              ↻ 从本阶段重跑
            </button>
            <button type="button" className="btn btn-sm" onClick={openSettings}>
              ⚙ 调整模型与复杂度
            </button>
          </div>
        </div>

        {checkpoint?.notes && ["unavailable", "failed", "cancelled"].includes(state) &&
          <div className="stage-interruption" role="status">{checkpoint.notes}</div>}
        <div className="stage-cfg-grid">
          <div className="stage-cfg-cell">
            <div className="stage-cfg-k">执行模型</div>
            <div className="stage-cfg-v mono truncate">
              {effModel}
              {!customModel && (
                <span className="muted" style={{ fontWeight: 400, fontSize: 11 }}>
                  {" "}
                  (主)
                </span>
              )}
            </div>
          </div>
          <div className="stage-cfg-cell">
            <div className="stage-cfg-k">推理复杂度</div>
            <div className="stage-cfg-v" title={effortRes?.note || ""}>
              {effortObj ? effortObj.label : effortId}
              <span className="muted" style={{ fontWeight: 400, fontSize: 11 }}>
                {" "}
                · 实际 {actualEffortLabel}
              </span>
            </div>
          </div>
          <div className="stage-cfg-cell">
            <div className="stage-cfg-k">上下文 / 协议</div>
            <div className="stage-cfg-v mono" style={{ fontSize: 12 }} title={stageRoute?.baseUrl || modelSettings.baseUrl}>
              {modelSettings.contextWindow.toUpperCase()} · {effApiType}
              {hasCustomEndpoint && (
                <span className="badge badge-brand" style={{ marginLeft: 6, fontSize: 10, padding: "1px 5px" }}>
                  独立接口
                </span>
              )}
            </div>
          </div>
          <div className="stage-cfg-cell">
            <div className="stage-cfg-k">模板 / 推进 / 缓存</div>
            <div className="stage-cfg-v" style={{ fontSize: 12 }}>
              {activeWork.contestLabel} · {activeWork.confirmMode === "auto" ? "全自动" : "人工确认"} ·{" "}
              {cachePct ? `${cachePct}%` : "—"}
            </div>
          </div>
        </div>

        {stageGates.length > 0 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <div style={{ fontSize: 12, fontWeight: 600, color: "var(--text-secondary)" }}>门禁与子角色复杂度</div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {stageGates.map((g) => {
                const gv = modelSettings.gateEfforts[g.key] || g.rec;
                return (
                  <span key={g.key} className="badge badge-gray">
                    {g.label}：
                    <strong className="mono" style={{ color: "var(--text-primary)" }}>
                      {gv}
                    </strong>
                  </span>
                );
              })}
            </div>
          </div>
        )}
      </div>

      <div className="card" style={{ display: "flex", flexDirection: "column", gap: 9 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <strong style={{ fontSize: 13.5, display: "inline-flex", alignItems: "center", gap: 6 }}>
            {active && activeWork.status === "running" && <span className="lamp lamp-blue" />}
            阶段运行日志
          </strong>
          <span className="muted mono" style={{ fontSize: 11.5 }}>
            {logs.length} 条
          </span>
        </div>
        <div className="stage-detail-log-box" ref={logBoxRef}>
          {logs.length > 0 ? (
            logs.map((l, idx) => (
              <div key={l.seq ?? `${l.ts}-${idx}`} className="step-log-line">
                <span className="step-log-ts">{l.ts}</span>
                <span>• {l.text}</span>
              </div>
            ))
          ) : (
            <div className="muted" style={{ fontSize: 12 }}>
              该阶段尚未产生运行日志
            </div>
          )}
        </div>
      </div>

      {doc && (
        <article
          className="card"
          data-selectable-doc="stage"
          data-doc-stage={stg}
          data-doc-file={sourceFile}
          style={{ display: "flex", flexDirection: "column", gap: 8 }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
            <strong style={{ fontSize: 13.5 }}>{doc.title}</strong>
            <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <span className="muted mono" style={{ fontSize: 11 }}>
                {sourceFile}
              </span>
              {matchedFile && (
                <button type="button" className="btn btn-sm" onClick={() => openFileViewer(matchedFile)}>
                  打开报告
                </button>
              )}
              <button
                type="button"
                className="btn icon-btn-xs"
                title="打开文件位置"
                onClick={() => openFileLocation(activeWork.isDemo ? fullPathOf(activeWork, sourceFile) : sourceFile)}
              >
                📂
              </button>
            </div>
          </div>

          {doc.sections.map((s) => (
            <div key={s.id}>
              <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 2 }} data-sec-heading={s.heading}>
                {s.heading}
              </div>
              <div
                style={{ margin: 0, fontSize: 12.5, color: "var(--text-secondary)" }}
                data-sec-id={s.id}
                data-sec-heading={s.heading}
                className={s.revised ? "md-revised-mark" : undefined}
              >
                <Suspense fallback={s.body}><MarkdownPreview content={s.body} /></Suspense>
              </div>
            </div>
          ))}
        </article>
      )}
    </div>
  );
}
