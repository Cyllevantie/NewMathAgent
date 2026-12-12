/** Single-project 5-unit workbench with live SSE, gate lamps, interventions, focus_patch, and deliverables. */

import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  CheckCircle2,
  Play,
  RotateCcw,
  Send,
  ShieldAlert,
  Wrench,
} from "lucide-react";
import { api } from "../api/client";
import type {
  ArtifactsResponse,
  CacheTelemetryPayload,
  FocusPatchProposal,
  UnitId,
  WorkflowStatusResponse,
  WorkspaceDetailResponse,
} from "../api/types";
import { ArtifactsBrowser } from "../components/ArtifactsBrowser";
import { CacheTelemetryBar } from "../components/CacheTelemetryBar";
import { FigureGalleryPanel } from "../components/FigureGalleryPanel";

interface WorkbenchViewProps {
  projectId: string;
  onBack: () => void;
}

const UNITS: Array<{ id: UnitId; title: string; judge: string }> = [
  { id: "U1", title: "审题 · 文献 · 规格", judge: "双模式确认" },
  { id: "U2", title: "建模 · 推导 · 探针", judge: "AI 关 1 (3路)" },
  { id: "U3", title: "求解 · 保真 · 冻结", judge: "AI 关 2 (eq_id)" },
  { id: "U4", title: "三轨叙事绘图", judge: "流式 check_figure" },
  { id: "U5", title: "写作 · 审修 · 交付", judge: "AI 关 3 (两波)" },
];

function gateLamp(state: string): string {
  if (state === "pass" || state === "passed") return "lamp-green";
  if (state === "advisory" || state === "paused_confirm" || state === "running") return "lamp-yellow";
  if (state === "fail" || state === "failed" || state === "unavailable" || state === "needs_input") return "lamp-red";
  return "lamp-gray";
}

export function WorkbenchView({ projectId, onBack }: WorkbenchViewProps) {
  const [detail, setDetail] = useState<WorkspaceDetailResponse | null>(null);
  const [status, setStatus] = useState<WorkflowStatusResponse | null>(null);
  const [telemetry, setTelemetry] = useState<CacheTelemetryPayload | null>(null);
  const [artifacts, setArtifacts] = useState<ArtifactsResponse | null>(null);
  const [tab, setTab] = useState<"artifacts" | "figures" | "digests">("artifacts");

  const [interveneUnit, setInterveneUnit] = useState<UnitId>("U2");
  const [interveneText, setInterveneText] = useState("");
  const [patchNodes, setPatchNodes] = useState("model:q2");
  const [patchInstr, setPatchInstr] = useState("");
  const [proposal, setProposal] = useState<FocusPatchProposal | null>(null);
  const [feedback, setFeedback] = useState("");
  const [busy, setBusy] = useState(false);

  const [interveneScope, setInterveneScope] = useState("");
  const [connectionLost, setConnectionLost] = useState(false);
  const requestIndex = useRef(0);
  const loadAll = async () => {
    const index = ++requestIndex.current;
    try {
      const [d, s, t, a] = await Promise.all([
        api.getWorkspaceDetail(projectId),
        api.getWorkflowStatus(projectId),
        api.getCacheTelemetry(projectId),
        api.getArtifacts(projectId),
      ]);
      if (index !== requestIndex.current) return;
      setDetail(d);
      setStatus(s);
      setTelemetry(t);
      setArtifacts(a);
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : String(err));
    }
  };

  useEffect(() => {
    loadAll();
    const es = new EventSource(`/api/workspaces/${encodeURIComponent(projectId)}/events`);
    const refresh = () => { void loadAll(); };
    for (const event of ["gate_result", "confirm_required", "intervention", "focus_patch_result", "patch_undone",
                         "workflow_done", "deliverables_packaged", "figure_adopted", "judge_verdict"]) {
      es.addEventListener(event, refresh);
    }
    es.addEventListener("open", () => { setConnectionLost(false); refresh(); });
    const report = (event: Event) => {
      if (event instanceof MessageEvent) {
        const { payload } = JSON.parse(event.data);
        if (payload?.error || payload?.message) setFeedback(payload.error || payload.message);
      } else {
        setConnectionLost(true);
      }
      refresh();
    };
    es.addEventListener("error", report);
    es.addEventListener("unit_status", report);
    return () => { requestIndex.current++; es.close(); };
  }, [projectId]);

  useEffect(() => {
    if (!status?.running && !connectionLost) return;
    const timer = window.setInterval(() => void loadAll(), 3500);
    return () => window.clearInterval(timer);
  }, [projectId, status?.running, connectionLost]);

  const handleRun = async (startUnit: UnitId = "U1") => {
    setBusy(true);
    setFeedback("");
    try {
      const run = await api.runWorkflow(projectId, startUnit, detail?.workspace.u1_confirm_mode);
      if (!run.accepted) throw new Error(String(run.message || run.error || "运行请求未受理。"));
      setFeedback(`已触发从 ${startUnit} 启动执行，状态将通过 SSE 实时更新。`);
      await loadAll();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleConfirm = async (unit: string, approved: boolean) => {
    setBusy(true);
    try {
      const res = await api.confirmUnit(projectId, unit, approved);
      if (!res.accepted) throw new Error(String(res.error || "确认请求未受理。"));
      setFeedback(approved && res.continued_from ? "已通过确认，正在继续执行 " + res.continued_from :
        approved ? "已通过确认。" : "已驳回，可从当前单元重新运行。");
      await loadAll();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleIntervene = async () => {
    if (!interveneText.trim()) return;
    setBusy(true);
    try {
      const result = await api.intervene(projectId, {
        unit: interveneUnit,
        scope: interveneScope.trim() ? interveneScope.split(/[,，]/).map((id) => id.trim()).filter(Boolean) : [interveneUnit],
        user_raw_text: interveneText.trim(),
      });
      setInterveneText("");
      setFeedback(result.scheduled ? "干预已记录，正在重新执行 " + interveneUnit : "意见已记录，后续执行将读取这些约束。");
      await loadAll();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleFocusPatch = async (confirmed: boolean) => {
    const nodes = patchNodes
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    if (nodes.length === 0) return;
    setBusy(true);
    setFeedback("");
    try {
      const res = await api.focusPatch(projectId, {
        target_nodes: nodes,
        instruction: patchInstr.trim() || "按最新要求局部修订",
        proposal_revision: confirmed ? proposal?.proposal_revision || "" : "",
        confirmed,
      });
      if (!confirmed && res.proposal) {
        setProposal(res.proposal);
        setFeedback(`已生成影响面提案 (revision=${res.proposal.proposal_revision})，请确认后执行。`);
      } else {
        setProposal(null);
        setFeedback(res.accepted ? "局部热修已原子提交，原版本已存入撤销快照。" : res.error || "热修未通过并已自动回滚。");
        await loadAll();
      }
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleUndo = async (patchId: string) => {
    setBusy(true);
    try {
      const res = await api.undoPatch(projectId, patchId);
      setFeedback(res.result?.message || "已撤销补丁快照。");
      await loadAll();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const pausedUnit = Object.values(status?.units || {}).find((u) => u.status === "paused_confirm");
  const locked = busy || !!status?.running;
  const decisions = detail?.decisions?.entries || [];

  return (
    <div data-testid="workbench-view">
      <div className="page-header" style={{ marginBottom: 14 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <button className="btn btn-sm" onClick={onBack}>
            <ArrowLeft size={14} /> 返回大厅
          </button>
          <div>
            <h1 className="page-title" style={{ fontSize: 20 }}>
              {detail?.workspace.name || projectId}
            </h1>
            <div className="muted mono" style={{ fontSize: 12 }}>
              {detail?.workspace.contest.toUpperCase()} · 版心{" "}
              {detail?.workspace.contest_profile?.page_width_mm || 160}mm ·{" "}
              {detail?.workspace.u1_confirm_mode === "auto" ? "U1 全自动确认" : "U1 人工确认"}
              {detail?.raw_data_integrity && (
                <span style={{ marginLeft: 10, color: detail.raw_data_integrity.ok ? "var(--green)" : "var(--red)" }}>
                  {detail.raw_data_integrity.ok ? "✓ 原始数据 SHA256 锁完整" : "⚠ 原始数据锁异常"}
                </span>
              )}
            </div>
          </div>
        </div>

        <button className="btn btn-primary" disabled={locked} onClick={() => handleRun("U1")} data-testid="btn-run-pipeline">
          <Play size={14} /> 启动 / 续跑全流程
        </button>
      </div>

      {/* Top 3-tier live cache & context health panel */}
      <CacheTelemetryBar data={telemetry} />

      {connectionLost && <p role="status">实时连接暂时断开，正在轮询状态并尝试重连。</p>}
      {feedback && (
        <div className="card" style={{ marginBottom: 14, padding: "9px 14px", borderColor: "var(--brand)", fontSize: 13 }}>
          {feedback}
        </div>
      )}

      {/* U1-U5 pipeline bar */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(5, minmax(0, 1fr))", gap: 10, marginBottom: 16 }}>
        {UNITS.map((u) => {
          const cp = status?.units?.[u.id];
          const st = cp?.status || "pending";
          return (
            <div key={u.id} className="card" style={{ padding: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                <strong>{u.id}</strong>
                <span className="badge badge-gray" style={{ fontSize: 11 }}>
                  <span className={`lamp ${gateLamp(st)}`} /> {st}
                </span>
              </div>
              <div style={{ fontSize: 12.5, fontWeight: 600 }}>{u.title}</div>
              <div className="muted" style={{ fontSize: 11.5, marginTop: 4 }}>
                门禁 {cp?.gate_verdict || "待检"} · {u.judge}
                {["U2", "U3", "U5"].includes(u.id) && <div>裁判结论 {cp?.judge_verdict || "待审"}</div>}
                {cp?.notes && <div style={{ overflowWrap: "anywhere" }}>{cp.notes}</div>}
              </div>
              <button
                className="btn btn-sm"
                style={{ marginTop: 8, width: "100%", justifyContent: "center" }}
                disabled={locked}
                onClick={() => handleRun(u.id)}
              >
                从 {u.id} 运行
              </button>
            </div>
          );
        })}
      </div>

      {/* Confirmation card when U1 or U2 pauses in manual mode */}
      {pausedUnit && (
        <div className="card" style={{ marginBottom: 16, borderColor: "var(--yellow)", background: "var(--yellow-soft)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <div>
              <strong>
                <ShieldAlert size={15} style={{ verticalAlign: "-2px", marginRight: 6 }} />
                {pausedUnit.unit} 已暂停等待人工确认
              </strong>
              <div style={{ fontSize: 12.5, marginTop: 2 }}>
                核对当前摘要与规格无误后点击「通过并继续」，或先在下方提交自然语言干预。
              </div>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <button className="btn btn-sm" disabled={locked} onClick={() => handleConfirm(pausedUnit.unit, false)}>
                驳回并重置
              </button>
              <button className="btn btn-primary btn-sm" disabled={locked} onClick={() => handleConfirm(pausedUnit.unit, true)}>
                <CheckCircle2 size={14} /> 通过并继续
              </button>
            </div>
          </div>
          <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", maxHeight: 260, overflowY: "auto" }}>
            {status?.confirmation_summary || JSON.stringify(detail?.digests?.[pausedUnit.unit] || detail?.workspace.contest_profile, null, 2)}
          </pre>
        </div>
      )}

      {/* Dual interactive row: Natural-language intervention + focus_patch hotfix */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(360px, 1fr))", gap: 14, marginBottom: 18 }}>
        <div className="card" style={{ minWidth: 0 }}>
          <div style={{ fontWeight: 700, marginBottom: 8 }}>自然语言干预与偏好账本 (decisions.json)</div>
          <div style={{ display: "flex", gap: 8, marginBottom: 10, flexWrap: "wrap" }}>
            <select
              className="select"
              style={{ width: 78 }}
              value={interveneUnit}
              onChange={(e) => setInterveneUnit(e.target.value as UnitId)}
            >
              {UNITS.map((u) => (
                <option key={u.id} value={u.id}>{u.id}</option>
              ))}
            </select>
            <input
              className="input"
              style={{ flex: "1 1 160px", minWidth: 0 }}
              placeholder="范围可留空，如 model:q2"
              value={interveneScope}
              onChange={(e) => setInterveneScope(e.target.value)}
            />
            <input
              className="input"
              style={{ flex: "1 1 200px", minWidth: 0 }}
              placeholder="例如：不要用遗传算法，改用 MILP 整数规划"
              value={interveneText}
              onChange={(e) => setInterveneText(e.target.value)}
              data-testid="intervene-input"
            />
            <button className="btn btn-primary btn-sm" style={{ whiteSpace: "nowrap" }} disabled={busy} onClick={handleIntervene} data-testid="btn-intervene">
              <Send size={13} /> 记录
            </button>
          </div>

          <div style={{ maxHeight: 130, overflowY: "auto", display: "flex", flexDirection: "column", gap: 6 }}>
            {decisions.length === 0 ? (
              <span className="muted" style={{ fontSize: 12 }}>暂无干预记录；写入的否决项将永久锁入 Pin Anchors。</span>
            ) : (
              decisions.slice(-6).reverse().map((d) => (
                <div key={d.id} style={{ fontSize: 12, padding: "6px 8px", background: "var(--bg-subtle)", borderRadius: 7 }}>
                  <strong>[{d.unit}]</strong> {d.user_raw_text}
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 4 }}>
                    {d.accepted.map((a, idx) => (
                      <span key={`a-${idx}`} className="badge badge-green">✓ {a}</span>
                    ))}
                    {d.rejected.map((r, idx) => (
                      <span key={`r-${idx}`} className="badge badge-red" style={{ textDecoration: "line-through" }}>
                        ✕ {r}
                      </span>
                    ))}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="card" style={{ minWidth: 0 }}>
          <div style={{ fontWeight: 700, marginBottom: 8 }}>
            <Wrench size={14} style={{ verticalAlign: "-2px", marginRight: 6 }} />
            受控局部热修 (focus_patch) 与一键撤销
          </div>
          <div style={{ display: "flex", gap: 8, marginBottom: 8, flexWrap: "wrap" }}>
            <input
              className="input mono"
              style={{ width: 120, minWidth: 0 }}
              placeholder="model:q2"
              value={patchNodes}
              onChange={(e) => { setProposal(null); setPatchNodes(e.target.value); }}
              data-testid="focus-patch-nodes"
            />
            <input
              className="input"
              style={{ flex: "1 1 150px", minWidth: 0 }}
              placeholder="修订说明（仅重跑标脏子图，锁定干净节点）"
              value={patchInstr}
              onChange={(e) => { setProposal(null); setPatchInstr(e.target.value); }}
              data-testid="focus-patch-instr"
            />
            <button className="btn btn-sm" style={{ whiteSpace: "nowrap" }} disabled={locked} onClick={() => handleFocusPatch(false)} data-testid="btn-propose-patch">
              预览影响面
            </button>
          </div>

          {proposal && (
            <div
              style={{ padding: 10, borderRadius: 8, background: "var(--brand-soft)", fontSize: 12, marginBottom: 8 }}
              data-testid="focus-patch-preview-card"
            >
              <div>
                <strong>脏子图 ({proposal.dirty_nodes.length})：</strong>
                <span className="mono">{proposal.dirty_nodes.join(" → ")}</span>
              </div>
              <div style={{ marginTop: 3 }}>
                <strong>锁定节点 ({proposal.locked_nodes.length})：</strong>
                <span className="mono muted">{proposal.locked_nodes.join(", ")}</span>
              </div>
              <div style={{ marginTop: 3, overflowWrap: "anywhere" }}>
                <strong>将运行 {proposal.units_to_run.join(" → ")}</strong>
                {proposal.affected_paths.map((item) => <div className="mono" key={item}>{item}</div>)}
              </div>
              {proposal.zero_token_fig_candidates.length > 0 && (
                <div style={{ marginTop: 3, color: "var(--green)" }}>
                  ⚡ 0-Token 脚本快通候选图：{proposal.zero_token_fig_candidates.join(", ")}
                </div>
              )}
              <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                <button className="btn btn-primary btn-sm" disabled={locked || !proposal.dirty_nodes.length} onClick={() => handleFocusPatch(true)}>
                  确认执行热修
                </button>
                <button className="btn btn-sm" onClick={() => setProposal(null)}>
                  取消
                </button>
              </div>
            </div>
          )}

          {(status?.snapshots || []).length > 0 && (
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {status!.snapshots.slice(0, 4).map((snap) => (
                <button
                  key={snap.patch_id}
                  className="btn btn-sm"
                  disabled={locked || !!snap.undone_at}
                  onClick={() => handleUndo(snap.patch_id)}
                  title={`撤销 ${snap.label}`}
                >
                  <RotateCcw size={12} /> 撤销 {snap.patch_id}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Bottom tabs: Deliverables / Figure Gallery / Digests */}
      <div className="pill-group" style={{ marginBottom: 14 }}>
        <button className={`pill ${tab === "artifacts" ? "active" : ""}`} onClick={() => setTab("artifacts")}>
          扁平 产物/ 浏览器
        </button>
        <button className={`pill ${tab === "figures" ? "active" : ""}`} onClick={() => setTab("figures")}>
          U4 图廊与单图重绘
        </button>
        <button className={`pill ${tab === "digests" ? "active" : ""}`} onClick={() => setTab("digests")}>
          U1–U5 单元摘要
        </button>
      </div>

      {tab === "artifacts" && <ArtifactsBrowser projectId={projectId} data={artifacts} />}
      {tab === "figures" && (
        <FigureGalleryPanel
          projectId={projectId}
          revision={status?.units.U4?.updated_at}
          onRefresh={loadAll}
        />
      )}
      {tab === "digests" && (
        <div className="grid-cards">
          {UNITS.map((u) => {
            const dig = detail?.digests?.[u.id];
            return (
              <div key={u.id} className="card">
                <strong style={{ display: "block", marginBottom: 6 }}>{u.id} Digest</strong>
                {dig ? (
                  <pre className="mono" style={{ fontSize: 11.5, margin: 0, whiteSpace: "pre-wrap", maxHeight: 200, overflowY: "auto" }}>
                    {JSON.stringify(dig, null, 2)}
                  </pre>
                ) : (
                  <span className="muted" style={{ fontSize: 12 }}>尚未生成 {u.id}_DIGEST.json</span>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
