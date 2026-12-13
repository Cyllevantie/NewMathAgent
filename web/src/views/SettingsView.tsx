/** Model configuration, 5-protocol discovery, fixed 500K/1M preset, and transparent U1-U5 effort settings. */

import { useEffect, useState } from "react";
import { ChevronDown, ChevronUp, RefreshCw, RotateCcw, Save, Search, Wifi } from "lucide-react";
import { api } from "../api/client";
import type {
  ApiType,
  ContextWindowPreset,
  DiscoveredModel,
  EffortLevel,
  ModelProfileData,
  ModelProfileResponse,
  UnitId,
} from "../api/types";

interface SettingsViewProps {
  onBack: () => void;
}

const API_TYPES: Array<{ id: ApiType; label: string }> = [
  { id: "anthropic-messages", label: "Anthropic Messages (/v1/messages)" },
  { id: "openai-chat-completions", label: "OpenAI Chat Completions (/v1/chat/completions)" },
  { id: "openai-responses", label: "OpenAI Responses (/v1/responses)" },
  { id: "google-generative-ai", label: "Google Generative AI (Gemini)" },
  { id: "google-interactions", label: "Google Interactions API" },
];

const EFFORT_CHOICES: EffortLevel[] = ["disabled", "low", "medium", "high", "xhigh", "max"];
const UNITS: Array<{ id: UnitId; label: string }> = [
  { id: "U1", label: "U1 审题 · 文献 · 定规格" },
  { id: "U2", label: "U2 建模 · 推导账本 · 探针" },
  { id: "U3", label: "U3 求解 · 保真 · 稳健冻结" },
  { id: "U4", label: "U4 三轨叙事绘图工厂" },
  { id: "U5", label: "U5 论文写作 · 审修 · 排版交付" },
];

const ROLE_LABELS: Record<string, string> = {
  "U1:literature_scout": "U1 文献并行检索",
  "U2:judge": "U2 AI 关 1 证明反例裁判",
  "U3:judge": "U3 AI 关 2 代码保真裁判",
  "U5:judge_wave1": "U5 AI 关 3 Wave1 裁判",
  "U5:judge_wave2": "U5 AI 关 3 Wave2 裁判",
  "U5:layout": "U5 尾段排版微调",
};

function contextBudgetLabel(data: ModelProfileResponse) {
  const window = data.physical_window_tokens.toLocaleString();
  const threshold = data.hard_threshold_tokens;
  const policy = threshold > 0
    ? `硬压阈值 ${threshold.toLocaleString()} tokens`
    : "窗口不足以预留摘要空间，自动压缩已停用";
  return `主模型窗口 ${window} tokens · ${policy}`;
}

export function SettingsView({ onBack }: SettingsViewProps) {
  const [resp, setResp] = useState<ModelProfileResponse | null>(null);
  const [profile, setProfile] = useState<ModelProfileData | null>(null);
  const [apiKeyInput, setApiKeyInput] = useState("");
  const [discovered, setDiscovered] = useState<DiscoveredModel[]>([]);
  const [modelSearch, setModelSearch] = useState("");
  const [showDropdown, setShowDropdown] = useState(false);
  const [showRoles, setShowRoles] = useState(false);
  const [showUnitModels, setShowUnitModels] = useState(false);
  const [msg, setMsg] = useState("");
  const [msgKind, setMsgKind] = useState<"info" | "ok" | "err">("info");
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState<ModelProfileResponse | null>(null);
  const [previewError, setPreviewError] = useState("");

  const load = async () => {
    try {
      const data = await api.getModelProfile();
      setResp(data);
      setProfile(data.profile);
    } catch (err) {
      setMsgKind("err");
      setMsg(err instanceof Error ? err.message : String(err));
    }
  };

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    setPreview(null);
    setPreviewError("");
    if (!profile || profile === resp?.profile) return;
    const controller = new AbortController();
    const delay = window.setTimeout(() => {
      api.previewModelProfile(profile, controller.signal)
        .then((resolved) => { if (!controller.signal.aborted) setPreview(resolved); })
        .catch(() => { if (!controller.signal.aborted) setPreviewError("请补全配置后查看档位"); });
    }, 200);
    return () => { controller.abort(); window.clearTimeout(delay); };
  }, [profile, resp]);

  if (!profile || !resp) {
    return <div className="muted">{msg || "配置加载中..."}</div>;
  }
  const effective = profile === resp.profile ? resp : preview;

  const updateProvider = (patch: Partial<ModelProfileData["provider"]>) => {
    setProfile((prev) => (prev ? { ...prev, provider: { ...prev.provider, ...patch } } : prev));
  };

  const updateEffort = (unit: UnitId, level: EffortLevel) => {
    setProfile((prev) =>
      prev ? { ...prev, effortPreset: "custom", effortByUnit: { ...prev.effortByUnit, [unit]: level } } : prev,
    );
  };

  const updateRoleEffort = (roleKey: string, level: EffortLevel) => {
    setProfile((prev) =>
      prev
        ? {
            ...prev,
            effortPreset: "custom",
            effortOverridesByRole: { ...prev.effortOverridesByRole, [roleKey]: level },
          }
        : prev,
    );
  };

  const resetRecommended = () => {
    setProfile((prev) =>
      prev
        ? {
            ...prev,
            effortPreset: "recommended",
            effortByUnit: { ...resp.recommended_effort_by_unit },
            effortOverridesByRole: { ...resp.recommended_effort_by_role },
          }
        : prev,
    );
    setMsgKind("info");
    setMsg("已恢复全部单元与子角色的推荐思考强度，点击「保存设置」生效。");
  };

  const handleDiscoverModels = async () => {
    setBusy(true);
    setMsg("");
    try {
      const res = await api.discoverModels(profile.provider.baseUrl, profile.provider.apiType, apiKeyInput);
      setDiscovered(res.models || []);
      setShowDropdown(true);
      if (res.ok) {
        setMsgKind("ok");
        setMsg(`已从 ${res.endpoint || "上游接口"} 拉取 ${res.count} 个可用模型（不落盘）。`);
      } else {
        setMsgKind("err");
        setMsg(res.error || "未能拉取到模型列表，请检查接口地址或手动输入模型名。");
      }
    } catch (err) {
      setMsgKind("err");
      setMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleTest = async () => {
    setBusy(true);
    setMsg("");
    try {
      const res = await api.testConnection(profile.provider.baseUrl, profile.provider.apiType, apiKeyInput, profile.provider.modelId);
      if (res.ok) {
        setMsgKind("ok");
        setMsg((res.model_id || "所选模型") + " 已返回有效回复。");
      } else {
        setMsgKind("err");
        setMsg(res.error || "连接测试失败");
      }
    } catch (err) {
      setMsgKind("err");
      setMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleSave = async () => {
    setBusy(true);
    setMsg("");
    try {
      const saved = await api.saveModelProfile(profile, apiKeyInput.trim() || undefined);
      setResp(saved);
      setProfile(saved.profile);
      setApiKeyInput("");
      setMsgKind("ok");
      setMsg(
        `配置已保存（${contextBudgetLabel(saved)} · 合法档位 [${saved.supported_levels.join(", ")}]）。`,
      );
    } catch (err) {
      setMsgKind("err");
      setMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const filteredDiscovered = discovered.filter((m) =>
    modelSearch.trim() ? m.id.toLowerCase().includes(modelSearch.trim().toLowerCase()) : true,
  );

  return (
    <div style={{ maxWidth: 880 }} data-testid="settings-view">
      <div className="page-header">
        <div>
          <h1 className="page-title" style={{ fontSize: 22 }}>模型配置与思考强度</h1>
          <div className="muted" style={{ fontSize: 12.5 }}>
            纯 ZCode 单内核路由 · 支持 5 种 API 协议一键拉模型 · U1–U5 思考强度透明映射
          </div>
        </div>
        <button id="cf_back" className="btn" onClick={onBack}>
          返回工作流
        </button>
      </div>

      {/* Section 1: Provider & 5-Protocol Discovery */}
      <section className="card" style={{ marginBottom: 16 }}>
        <h3 style={{ margin: "0 0 14px", fontSize: 16 }}>1. 主模型接入与一键拉取</h3>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 12 }}>
          <label style={{ display: "flex", flexDirection: "column", gap: 5 }}>
            <span style={{ fontWeight: 600 }}>API 协议（5 种协议自适应）</span>
            <select
              className="select"
              value={profile.provider.apiType}
              onChange={(e) => updateProvider({ apiType: e.target.value as ApiType })}
            >
              {API_TYPES.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.label}
                </option>
              ))}
            </select>
          </label>

          <label style={{ display: "flex", flexDirection: "column", gap: 5 }}>
            <span style={{ fontWeight: 600 }}>请求地址 (Base URL)</span>
            <input
              id="cf_zcode_base"
              className="input mono"
              placeholder="https://api.example.com/v1"
              value={profile.provider.baseUrl}
              onChange={(e) => updateProvider({ baseUrl: e.target.value })}
            />
          </label>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 12 }}>
          <label style={{ display: "flex", flexDirection: "column", gap: 5 }}>
            <span style={{ fontWeight: 600 }}>
              API Key{" "}
              <span className="muted" style={{ fontWeight: 400 }}>
                {resp.api_key_bound ? `（已存 ${resp.api_key_masked}，与当前 endpoint 匹配）` : resp.has_api_key ? "（已存密钥不匹配当前 endpoint，请重新输入）" : "（未配置）"}
              </span>
            </span>
            <input
              id="cf_zcode_key"
              type="password"
              className="input mono"
              placeholder={resp.has_api_key ? "留空仅复用已保存地址的密钥；更换地址请重新输入" : "输入 API Key"}
              value={apiKeyInput}
              onChange={(e) => setApiKeyInput(e.target.value)}
            />
          </label>

          <div style={{ display: "flex", flexDirection: "column", gap: 5, position: "relative" }}>
            <span style={{ fontWeight: 600 }}>主模型 ID（支持点选或手填）</span>
            <div style={{ display: "flex", gap: 6 }}>
              <input
                id="cf_model"
                className="input mono"
                style={{ flex: 1 }}
                placeholder="claude-sonnet-5 / deepseek-v4.1-flash"
                value={profile.provider.modelId}
                onChange={(e) => updateProvider({ modelId: e.target.value })}
              />
              <button
                type="button"
                className="btn"
                disabled={busy}
                onClick={handleDiscoverModels}
                data-testid="btn-fetch-models"
              >
                <Search size={14} /> 获取模型
              </button>
            </div>

            {showDropdown && discovered.length > 0 && (
              <div
                className="card"
                style={{
                  position: "absolute",
                  top: 66,
                  left: 0,
                  right: 0,
                  zIndex: 30,
                  maxHeight: 220,
                  overflowY: "auto",
                  padding: 8,
                  boxShadow: "var(--shadow-md)",
                }}
              >
                <input
                  className="input"
                  style={{ width: "100%", marginBottom: 6, padding: "5px 8px", fontSize: 12 }}
                  placeholder="搜索已拉取的模型..."
                  value={modelSearch}
                  onChange={(e) => setModelSearch(e.target.value)}
                />
                {filteredDiscovered.map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    className="nav-btn"
                    style={{ padding: "6px 8px", fontSize: 12.5, justifyContent: "space-between" }}
                    onClick={() => {
                      updateProvider({ modelId: m.id });
                      setShowDropdown(false);
                    }}
                  >
                    <span className="mono">{m.id}</span>
                    {m.supported_levels && (
                      <span className="muted mono" style={{ fontSize: 11 }}>
                        [{m.supported_levels.join(",")}]
                      </span>
                    )}
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Fixed 500K (Recommended) / 1M dropdown — NO custom hard threshold input */}
        <div style={{ display: "grid", gridTemplateColumns: "260px 1fr", gap: 14, alignItems: "center" }}>
          <label style={{ display: "flex", flexDirection: "column", gap: 5 }}>
            <span style={{ fontWeight: 600 }}>上下文窗口档位</span>
            <select
              className="select"
              data-testid="context-window-preset"
              value={profile.contextWindowPreset}
              onChange={(e) =>
                setProfile((prev) =>
                  prev ? { ...prev, contextWindowPreset: e.target.value as ContextWindowPreset } : prev,
                )
              }
            >
              <option value="500k">500K（推荐）</option>
              <option value="1m">1M（长任务）</option>
            </select>
          </label>

          <div style={{ padding: "10px 12px", borderRadius: 8, background: "var(--bg-subtle)", fontSize: 12.5 }}>
            <div>
              <span className="mono">{effective ? contextBudgetLabel(effective) : previewError || "计算中…"}</span>
            </div>
            <div className="muted" style={{ marginTop: 2 }}>
              当前模型合法思考档位：<span className="mono">{effective ? effective.supported_levels.join(", ") : previewError || "计算中…"}</span>
            </div>
          </div>
        </div>
      </section>

      {/* Section 2: Configurable U1-U5 Effort with transparent mapping echo */}
      <section className="card" style={{ marginBottom: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
          <h3 style={{ margin: 0, fontSize: 16 }}>2. U1–U5 思考强度配置（默认推荐，可自由覆盖）</h3>
          <button type="button" className="btn btn-sm" onClick={resetRecommended} data-testid="btn-reset-effort">
            <RotateCcw size={13} /> 恢复全部推荐值
          </button>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {UNITS.map((u) => {
            const configured = profile.effortByUnit[u.id] || resp.recommended_effort_by_unit[u.id];
            const resolution = effective?.effort_resolutions[u.id];
            const u5MaxHint = u.id === "U5" && configured === "max";
            const u2LowHint = u.id === "U2" && (configured === "disabled" || configured === "low");

            return (
              <div
                key={u.id}
                style={{
                  display: "grid",
                  gridTemplateColumns: "220px 150px 1fr",
                  gap: 12,
                  alignItems: "center",
                  padding: "8px 10px",
                  borderRadius: 8,
                  background: "var(--bg-subtle)",
                }}
              >
                <div>
                  <strong style={{ fontSize: 13 }}>{u.label}</strong>
                  <div className="muted" style={{ fontSize: 11.5 }}>
                    推荐：{resp.recommended_effort_by_unit[u.id]}
                  </div>
                </div>

                <select
                  className="select"
                  value={configured}
                  onChange={(e) => updateEffort(u.id, e.target.value as EffortLevel)}
                  data-testid={`effort-select-${u.id}`}
                >
                  {EFFORT_CHOICES.map((lv) => (
                    <option key={lv} value={lv}>
                      {lv}
                    </option>
                  ))}
                </select>

                <div style={{ fontSize: 12 }}>
                  {resolution && (
                    <span className="muted mono">
                      可选 {resolution.supported_levels.join(" / ")} · 实际映射 <strong>{resolution.effective}</strong>
                      {resolution.mapped ? `（当前模型无 ${configured}，已自动映射）` : ""}
                    </span>
                  )}
                  {u5MaxHint && (
                    <div className="muted" style={{ marginTop: 2 }}>
                      提示：写作开 max 易重推公式绕晕，推荐保持 medium。
                    </div>
                  )}
                  {u2LowHint && (
                    <div style={{ color: "var(--yellow)", marginTop: 2 }}>
                      提示：建模与推导建议保持 high 或 max。
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Collapsible advanced sub-roles */}
        <div style={{ marginTop: 12 }}>
          <button type="button" className="btn btn-sm" onClick={() => setShowRoles((s) => !s)}>
            高级子角色思考强度覆盖 {showRoles ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
          </button>
          {showRoles && (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginTop: 10 }}>
              {Object.entries(ROLE_LABELS).map(([roleKey, label]) => (
                <div
                  key={roleKey}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: "7px 10px",
                    borderRadius: 8,
                    border: "1px solid var(--border)",
                    fontSize: 12.5,
                  }}
                >
                  <span>{label}</span>
                  <select
                    className="select"
                    style={{ padding: "4px 8px", fontSize: 12 }}
                    value={profile.effortOverridesByRole[roleKey] || resp.recommended_effort_by_role[roleKey] || "medium"}
                    onChange={(e) => updateRoleEffort(roleKey, e.target.value as EffortLevel)}
                  >
                    {EFFORT_CHOICES.map((lv) => (
                      <option key={lv} value={lv}>{lv}</option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Optional per-unit model overrides */}
        <div style={{ marginTop: 10 }}>
          <button type="button" className="btn btn-sm" onClick={() => setShowUnitModels((s) => !s)}>
            按单元单独指定模型路由（可选） {showUnitModels ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
          </button>
          {showUnitModels && (
            <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 10 }}>
              {UNITS.map((u) => {
                const override = profile.unitModelOverrides?.[u.id];
                return (
                  <div key={u.id} style={{ display: "grid", gridTemplateColumns: "70px 1fr", gap: 10, alignItems: "center" }}>
                    <strong>{u.id}</strong>
                    <input
                      className="input mono"
                      placeholder={`留空默认复用主模型 (${profile.provider.modelId})`}
                      value={override?.modelId || ""}
                      onChange={(e) => {
                        const val = e.target.value.trim();
                        setProfile((prev) => {
                          if (!prev) return prev;
                          const next = { ...(prev.unitModelOverrides || {}) };
                          if (!val) {
                            delete next[u.id];
                          } else {
                            next[u.id] = { ...prev.provider, id: `override_${u.id.toLowerCase()}`, modelId: val };
                          }
                          return { ...prev, unitModelOverrides: next };
                        });
                      }}
                    />
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </section>

      {/* Action footer keeping stable IDs cf_test / cf_save / cf_msg */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
        <div style={{ display: "flex", gap: 8 }}>
          <button id="cf_test" type="button" className="btn" disabled={busy} onClick={handleTest}>
            <Wifi size={14} /> 测试模型（发送一次简短请求）
          </button>
          <button id="cf_save" type="button" className="btn btn-primary" disabled={busy} onClick={handleSave}>
            {busy ? <RefreshCw size={14} /> : <Save size={14} />} 保存设置
          </button>
        </div>
        <div
          id="cf_msg"
          className={msgKind === "err" ? "badge badge-red" : msgKind === "ok" ? "badge badge-green" : "muted"}
          style={{ fontSize: 12.5, padding: msg ? "6px 10px" : 0 }}
        >
          {msg}
        </div>
      </div>
    </div>
  );
}
