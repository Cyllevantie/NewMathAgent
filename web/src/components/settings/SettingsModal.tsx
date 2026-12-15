/* Centered Settings modal covering output defaults, primary & per-route endpoints/keys, model discovery, and efforts. */

import { useEffect, useState } from "react";
import {
  API_TYPE_OPTIONS,
  createEmptyRouteOverride,
  DEFAULT_CONTESTS,
  EFFORT_LEVELS,
  GATE_ROLES,
  ROUTE_SLOTS,
  STAGES,
} from "../../data/constants";
import { useStudio } from "../../state/StudioContext";
import type {
  ApiType,
  ConfirmMode,
  ContextWindowPreset,
  EffortLevel,
  ModelSettings,
  RouteProviderOverride,
  RouteSlot,
} from "../../types/studio";
import { ModelComboBox } from "../common/ModelComboBox";
import { RouteEndpointDrawer } from "./RouteEndpointDrawer";

function isSlotCustomized(
  ov: RouteProviderOverride | undefined,
  apiKeyDraft: string | undefined,
  primaryApiType: ApiType,
  primaryBaseUrl: string,
): boolean {
  if (!ov) return Boolean(apiKeyDraft?.trim());
  const pNorm = primaryBaseUrl.trim().replace(/\/+$/, "");
  const cNorm = ov.baseUrl.trim().replace(/\/+$/, "");
  return Boolean(
    (cNorm && cNorm !== pNorm) ||
      (ov.apiType && ov.apiType !== primaryApiType) ||
      ov.apiKeyBound ||
      Boolean(apiKeyDraft?.trim()),
  );
}

export function SettingsModal() {
  const {
    settingsOpen,
    closeSettings,
    defaultOutputDir,
    defaultContest,
    defaultConfirmMode,
    modelSettings,
    recommendedUnitEfforts,
    recommendedRoleEfforts,
    saveAllSettings,
    runConnectionTest,
    runFetchModels,
    toggleFetchedListOpen,
    openDirPicker,
  } = useStudio();

  const [outDir, setOutDir] = useState(defaultOutputDir);
  const [contest, setContest] = useState(defaultContest);
  const [mode, setMode] = useState<ConfirmMode>(defaultConfirmMode);
  const [draft, setDraft] = useState<ModelSettings>(modelSettings);
  const [apiKey, setApiKey] = useState("");
  const [routeApiKeys, setRouteApiKeys] = useState<Partial<Record<RouteSlot, string>>>({});
  const [expandedSlots, setExpandedSlots] = useState<Partial<Record<RouteSlot, boolean>>>({});
  const [testingSlot, setTestingSlot] = useState<"primary" | RouteSlot | null>(null);
  const [fetchingSlot, setFetchingSlot] = useState<"primary" | RouteSlot | null>(null);

  useEffect(() => {
    if (!settingsOpen) return;
    setOutDir(defaultOutputDir);
    setContest(defaultContest);
    setMode(defaultConfirmMode);
    setDraft(modelSettings);
    setApiKey("");
    setRouteApiKeys({});
    setExpandedSlots({});
  }, [settingsOpen]);

  /* Keep directory field and async connection/fetched-model results in sync while modal stays open. */
  useEffect(() => {
    if (settingsOpen) setOutDir(defaultOutputDir);
  }, [defaultOutputDir, settingsOpen]);

  useEffect(() => {
    if (!settingsOpen) return;
    setDraft((prev) => {
      const nextRoutes = { ...prev.routeOverrides };
      for (const slot of ROUTE_SLOTS) {
        const cur = prev.routeOverrides?.[slot] || createEmptyRouteOverride();
        const incoming = modelSettings.routeOverrides?.[slot];
        if (!incoming) continue;
        nextRoutes[slot] = {
          ...cur,
          connStatus: incoming.connStatus,
          fetchedModels: incoming.fetchedModels,
          apiKeyMasked: incoming.apiKeyMasked,
          apiKeyBound: incoming.apiKeyBound,
        };
      }
      return {
        ...prev,
        connStatus: modelSettings.connStatus,
        fetchedModels: modelSettings.fetchedModels,
        fetchedListOpen: modelSettings.fetchedListOpen,
        apiKeyMasked: modelSettings.apiKeyMasked,
        apiKeyBound: modelSettings.apiKeyBound,
        routeOverrides: nextRoutes,
      };
    });
  }, [
    settingsOpen,
    modelSettings.connStatus,
    modelSettings.fetchedModels,
    modelSettings.fetchedListOpen,
    modelSettings.apiKeyMasked,
    modelSettings.apiKeyBound,
    modelSettings.routeOverrides,
  ]);

  if (!settingsOpen) return null;

  const inheritPh = `沿用主模型（${draft.primaryModel || modelSettings.primaryModel}）`;
  const effortPreferences: Record<string, string[]> = {
    disabled: ["disabled", "none", "low"],
    none: ["disabled", "none", "low"],
    enabled: ["enabled", "medium", "high", "max", "low"],
    low: ["low", "medium", "enabled", "high", "max"],
    medium: ["high", "enabled", "low", "max"],
    high: ["high", "max", "enabled", "medium", "low"],
    xhigh: ["xhigh", "max", "high", "enabled", "medium"],
    max: ["max", "xhigh", "high", "enabled", "medium", "low"],
  };
  const previewEffort = (configured: string, supported: string[]): { effective: string; mapped: boolean; supported: string[] } => {
    if (!supported.length) return { effective: configured, mapped: false, supported: [] };
    if (supported.includes(configured)) return { effective: configured, mapped: false, supported };
    const prefs = effortPreferences[configured] || ["high", "enabled", "medium", "max", "low"];
    const chosen = prefs.find((v) => supported.includes(v)) || supported[0];
    return { effective: chosen, mapped: chosen !== configured, supported };
  };
  const effortHint = (key: string, configured?: EffortLevel | string | null): string => {
    const res = draft.effortResolutions?.[key] || modelSettings.effortResolutions?.[key];
    const supported = res?.supported_levels?.length ? res.supported_levels : modelSettings.supportedEffortLevels || [];
    const wanted = String(configured || res?.configured || res?.effective || "");
    if (!wanted) return "";
    const preview = previewEffort(wanted, supported || []);
    const levels = preview.supported.filter((x) => x !== "disabled").join("/");
    return preview.mapped
      ? `实际映射：${preview.effective}（供应商仅支持 ${levels}）`
      : `实际强度：${preview.effective}`;
  };

  const updateRouteDraft = (slot: RouteSlot, patch: Partial<RouteProviderOverride>) => {
    setDraft((prev) => ({
      ...prev,
      routeOverrides: {
        ...prev.routeOverrides,
        [slot]: {
          ...(prev.routeOverrides?.[slot] || createEmptyRouteOverride()),
          ...patch,
        },
      },
    }));
  };

  const toggleSlotDrawer = (slot: RouteSlot) => {
    setExpandedSlots((prev) => ({ ...prev, [slot]: !prev[slot] }));
  };

  const handleTestPrimary = async () => {
    setTestingSlot("primary");
    try {
      await runConnectionTest({
        baseUrl: draft.baseUrl,
        apiType: draft.apiType,
        modelId: draft.primaryModel,
        apiKey,
      });
    } finally {
      setTestingSlot(null);
    }
  };

  const handleFetchPrimary = async () => {
    setFetchingSlot("primary");
    try {
      await runFetchModels({
        baseUrl: draft.baseUrl,
        apiType: draft.apiType,
        apiKey,
      });
    } finally {
      setFetchingSlot(null);
    }
  };

  const handleTestSlot = async (slot: RouteSlot, slotModelId: string) => {
    const ov = draft.routeOverrides?.[slot] || createEmptyRouteOverride();
    const effBaseUrl = ov.baseUrl.trim() || draft.baseUrl;
    const effApiType = ov.apiType || draft.apiType;
    const effKey = (routeApiKeys[slot] || "").trim() || (effBaseUrl === draft.baseUrl && effApiType === draft.apiType ? apiKey : "");
    setTestingSlot(slot);
    try {
      await runConnectionTest({
        baseUrl: effBaseUrl,
        apiType: effApiType,
        modelId: slotModelId.trim() || draft.primaryModel,
        apiKey: effKey,
        routeSlot: slot,
      });
    } finally {
      setTestingSlot(null);
    }
  };

  const handleFetchSlot = async (slot: RouteSlot) => {
    const ov = draft.routeOverrides?.[slot] || createEmptyRouteOverride();
    const effBaseUrl = ov.baseUrl.trim() || draft.baseUrl;
    const effApiType = ov.apiType || draft.apiType;
    const effKey = (routeApiKeys[slot] || "").trim() || (effBaseUrl === draft.baseUrl && effApiType === draft.apiType ? apiKey : "");
    setFetchingSlot(slot);
    try {
      await runFetchModels({
        baseUrl: effBaseUrl,
        apiType: effApiType,
        apiKey: effKey,
        routeSlot: slot,
      });
    } finally {
      setFetchingSlot(null);
    }
  };

  const handleResetSlotInherit = (slot: RouteSlot) => {
    updateRouteDraft(slot, {
      apiType: "",
      baseUrl: "",
      usesCustomEndpoint: false,
      fetchedModels: [],
      connStatus: null,
    });
    setRouteApiKeys((prev) => ({ ...prev, [slot]: "" }));
  };

  const handleSave = async () => {
    await saveAllSettings({
      defaultOutputDir: outDir.trim() || defaultOutputDir,
      defaultContest: contest,
      defaultConfirmMode: mode,
      modelSettings: {
        ...draft,
        primaryModel: draft.primaryModel.trim() || modelSettings.primaryModel,
        baseUrl: draft.baseUrl.trim() || modelSettings.baseUrl,
      },
      apiKey,
      routeApiKeys,
    });
  };

  const chatOv = draft.routeOverrides?.chat || createEmptyRouteOverride();
  const chatCustom = isSlotCustomized(chatOv, routeApiKeys.chat, draft.apiType, draft.baseUrl);
  const chatComboModels = chatOv.fetchedModels.length > 0 ? chatOv.fetchedModels : draft.fetchedModels;

  return (
    <div
      className="modal-backdrop settings-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="设置"
      onClick={(e) => {
        if (e.target === e.currentTarget) closeSettings();
      }}
    >
      <div className="modal-card settings-modal-card">
        <div className="settings-modal-head">
          <strong style={{ fontSize: 16, fontFamily: "var(--font-display)" }}>⚙ 设置</strong>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => void handleSave()}>
              保存全部设置
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              title="关闭"
              aria-label="关闭设置"
              onClick={closeSettings}
            >
              ✕
            </button>
          </div>
        </div>

        <div className="settings-modal-body">
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 13 }}>
            <strong style={{ fontSize: 15 }}>1. 默认产物路径与赛事偏好</strong>
            <div>
              <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>默认产物保存目录</div>
              <div style={{ display: "flex", gap: 8 }}>
                <input className="input mono" value={outDir} onChange={(e) => setOutDir(e.target.value)} />
                <button type="button" className="btn" onClick={() => openDirPicker("settings")}>
                  浏览
                </button>
              </div>
            </div>
            <div className="grid-2">
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>默认赛事模板</div>
                <select className="select" value={contest} onChange={(e) => setContest(e.target.value)}>
                  {DEFAULT_CONTESTS.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>默认推进方式</div>
                <select className="select" value={mode} onChange={(e) => setMode(e.target.value as ConfirmMode)}>
                  <option value="manual">关键节点人工确认</option>
                  <option value="auto">全自动连续完成</option>
                </select>
              </div>
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 13 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                <strong style={{ fontSize: 15 }}>2. 主模型接入</strong>
                {draft.connStatus && <span className={`badge ${draft.connStatus.cls}`}>{draft.connStatus.text}</span>}
                {draft.fetchedModels.length > 0 && (
                  <button
                    type="button"
                    className="badge badge-brand"
                    style={{ cursor: "pointer" }}
                    title="点击展开或收起已获取的模型列表"
                    onClick={toggleFetchedListOpen}
                  >
                    ✓ 已获取 {draft.fetchedModels.length} 个模型 {draft.fetchedListOpen ? "▴" : "▾"}
                  </button>
                )}
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <button
                  type="button"
                  className="btn btn-sm"
                  disabled={testingSlot === "primary"}
                  onClick={() => void handleTestPrimary()}
                >
                  {testingSlot === "primary" ? "检测中…" : "检测连通"}
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  disabled={fetchingSlot === "primary"}
                  onClick={() => void handleFetchPrimary()}
                >
                  {fetchingSlot === "primary" ? "获取中…" : "获取模型列表"}
                </button>
              </div>
            </div>

            {draft.fetchedModels.length > 0 && draft.fetchedListOpen && (
              <div className="fetched-models-tray">
                {draft.fetchedModels.map((m) => (
                  <button
                    key={m}
                    type="button"
                    className={`fetched-model-chip${draft.primaryModel === m ? " active" : ""}`}
                    title="点击设为主模型"
                    onClick={() => setDraft((p) => ({ ...p, primaryModel: m }))}
                  >
                    {m}
                  </button>
                ))}
              </div>
            )}

            <div className="grid-2">
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>API 协议</div>
                <select
                  className="select"
                  value={draft.apiType}
                  onChange={(e) =>
                    setDraft((p) => ({
                      ...p,
                      apiType: e.target.value as ApiType,
                      fetchedModels: [],
                      fetchedListOpen: false,
                      connStatus: null,
                    }))
                  }
                >
                  {API_TYPE_OPTIONS.map((opt) => (
                    <option key={opt.id} value={opt.id}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>主模型 ID</div>
                <ModelComboBox
                  value={draft.primaryModel}
                  onChange={(v) => setDraft((p) => ({ ...p, primaryModel: v }))}
                  fetchedModels={draft.fetchedModels}
                  placeholder="输入或选择主模型 ID"
                />
              </div>
            </div>

            <div className="grid-2">
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>请求地址 (Base URL)</div>
                <input
                  className="input mono"
                  value={draft.baseUrl}
                  onChange={(e) =>
                    setDraft((p) => ({
                      ...p,
                      baseUrl: e.target.value,
                      fetchedModels: [],
                      fetchedListOpen: false,
                      connStatus: null,
                    }))
                  }
                />
              </div>
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>上下文窗口档位</div>
                <select
                  className="select"
                  value={draft.contextWindow}
                  onChange={(e) => setDraft((p) => ({ ...p, contextWindow: e.target.value as ContextWindowPreset }))}
                >
                  <option value="500k">500K（推荐）</option>
                  <option value="1m">1M（超长任务）</option>
                  <option value="model_default">模型默认</option>
                </select>
              </div>
            </div>

            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 5 }}>
                <span style={{ fontSize: 12.5, fontWeight: 600 }}>API Key</span>
                {draft.apiKeyBound && draft.apiKeyMasked && (
                  <span className="muted mono" style={{ fontSize: 11 }}>
                    已保存：{draft.apiKeyMasked}
                  </span>
                )}
              </div>
              <input
                type="password"
                className="input mono"
                placeholder={draft.apiKeyBound ? "留空则沿用已保存密钥，输入新值可更新" : "输入服务商 API Key"}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                autoComplete="off"
              />
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <strong style={{ fontSize: 15 }}>3. 对话子代理默认配置（前置讨论）</strong>
            <div className="stage-cfg-card">
              <div className="stage-cfg-row">
                <div>
                  <strong style={{ fontSize: 13 }}>对话子代理（按需 Fork）</strong>
                  <div className="muted" style={{ fontSize: 11 }}>
                    推荐：沿用主模型 · medium
                  </div>
                </div>
                <ModelComboBox
                  value={draft.chatSubagentModel}
                  onChange={(v) => setDraft((p) => ({ ...p, chatSubagentModel: v }))}
                  fetchedModels={chatComboModels}
                  placeholder={inheritPh}
                  allowInherit
                />
                <select
                  className="select"
                  value={draft.chatSubagentEffort}
                  onChange={(e) => setDraft((p) => ({ ...p, chatSubagentEffort: e.target.value as EffortLevel }))}
                >
                  {EFFORT_LEVELS.map((lv) => (
                    <option key={lv.id} value={lv.id}>
                      {lv.label}
                    </option>
                  ))}
                </select>
                <div className="muted" style={{ fontSize: 10.5, flexBasis: "100%", marginTop: -4 }}>
                  {effortHint("chat", draft.chatSubagentEffort)}
                </div>
                <button
                  type="button"
                  className={`btn route-toggle-btn${chatCustom ? " btn-soft" : ""}`}
                  title="为对话子代理单独配置 API 协议、请求地址与 API Key"
                  onClick={() => toggleSlotDrawer("chat")}
                >
                  <span>{chatCustom ? "独立接口 ✓" : "自定义接口"}</span>
                  <span>{expandedSlots.chat ? "▴" : "▾"}</span>
                </button>
              </div>
              {expandedSlots.chat && (
                <RouteEndpointDrawer
                  slot="chat"
                  primaryApiType={draft.apiType}
                  primaryBaseUrl={draft.baseUrl}
                  primaryModel={draft.primaryModel}
                  slotModelId={draft.chatSubagentModel}
                  override={chatOv}
                  apiKeyDraft={routeApiKeys.chat || ""}
                  testing={testingSlot === "chat"}
                  fetching={fetchingSlot === "chat"}
                  onChangeApiType={(apiType) => updateRouteDraft("chat", { apiType, fetchedModels: [], connStatus: null })}
                  onChangeBaseUrl={(baseUrl) => updateRouteDraft("chat", { baseUrl, fetchedModels: [], connStatus: null })}
                  onChangeApiKey={(val) => setRouteApiKeys((prev) => ({ ...prev, chat: val }))}
                  onSelectModel={(m) => setDraft((p) => ({ ...p, chatSubagentModel: m }))}
                  onResetInherit={() => handleResetSlotInherit("chat")}
                  onTest={() => void handleTestSlot("chat", draft.chatSubagentModel)}
                  onFetchModels={() => void handleFetchSlot("chat")}
                />
              )}
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
              <strong style={{ fontSize: 15 }}>4. 分阶段默认模型、独立接口与推理复杂度（U1–U5）</strong>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setDraft((p) => ({
                    ...p,
                    chatSubagentEffort: "medium",
                    stageEfforts: { ...p.stageEfforts, ...recommendedUnitEfforts },
                    gateEfforts: { ...p.gateEfforts, ...recommendedRoleEfforts },
                  }));
                }}
              >
                恢复推荐值
              </button>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {STAGES.map((s) => {
                const ov = draft.routeOverrides?.[s.id] || createEmptyRouteOverride();
                const customized = isSlotCustomized(ov, routeApiKeys[s.id], draft.apiType, draft.baseUrl);
                const comboModels = ov.fetchedModels.length > 0 ? ov.fetchedModels : draft.fetchedModels;
                return (
                  <div key={s.id} className="stage-cfg-card">
                    <div className="stage-cfg-row">
                      <div>
                        <strong style={{ fontSize: 13 }}>
                          {s.num} {s.title} ({s.id})
                        </strong>
                        <div className="muted" style={{ fontSize: 11 }}>
                          推荐强度：{recommendedUnitEfforts[s.id] || s.recEffort}
                        </div>
                        <div className="muted" style={{ fontSize: 10.5 }}>
                          {effortHint(s.id, draft.stageEfforts[s.id] || s.recEffort)}
                        </div>
                      </div>
                      <ModelComboBox
                        value={draft.stageModels[s.id] || ""}
                        onChange={(v) =>
                          setDraft((p) => ({ ...p, stageModels: { ...p.stageModels, [s.id]: v } }))
                        }
                        fetchedModels={comboModels}
                        placeholder={inheritPh}
                        allowInherit
                      />
                      <select
                        className="select"
                        value={draft.stageEfforts[s.id] || s.recEffort}
                        onChange={(e) =>
                          setDraft((p) => ({
                            ...p,
                            stageEfforts: { ...p.stageEfforts, [s.id]: e.target.value as EffortLevel },
                          }))
                        }
                      >
                        {EFFORT_LEVELS.map((lv) => (
                          <option key={lv.id} value={lv.id}>
                            {lv.label}
                          </option>
                        ))}
                      </select>
                      <button
                        type="button"
                        className={`btn route-toggle-btn${customized ? " btn-soft" : ""}`}
                        title={`为阶段 ${s.id} 单独配置 API 协议、请求地址与 API Key`}
                        onClick={() => toggleSlotDrawer(s.id)}
                      >
                        <span>{customized ? "独立接口 ✓" : "自定义接口"}</span>
                        <span>{expandedSlots[s.id] ? "▴" : "▾"}</span>
                      </button>
                    </div>
                    {expandedSlots[s.id] && (
                      <RouteEndpointDrawer
                        slot={s.id}
                        primaryApiType={draft.apiType}
                        primaryBaseUrl={draft.baseUrl}
                        primaryModel={draft.primaryModel}
                        slotModelId={draft.stageModels[s.id] || ""}
                        override={ov}
                        apiKeyDraft={routeApiKeys[s.id] || ""}
                        testing={testingSlot === s.id}
                        fetching={fetchingSlot === s.id}
                        onChangeApiType={(apiType) => updateRouteDraft(s.id, { apiType, fetchedModels: [], connStatus: null })}
                        onChangeBaseUrl={(baseUrl) => updateRouteDraft(s.id, { baseUrl, fetchedModels: [], connStatus: null })}
                        onChangeApiKey={(val) => setRouteApiKeys((prev) => ({ ...prev, [s.id]: val }))}
                        onSelectModel={(m) =>
                          setDraft((p) => ({ ...p, stageModels: { ...p.stageModels, [s.id]: m } }))
                        }
                        onResetInherit={() => handleResetSlotInherit(s.id)}
                        onTest={() => void handleTestSlot(s.id, draft.stageModels[s.id] || "")}
                        onFetchModels={() => void handleFetchSlot(s.id)}
                      />
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <strong style={{ fontSize: 15 }}>5. 门禁与审校子角色推理复杂度</strong>
            <div className="grid-2">
              {GATE_ROLES.map((r) => (
                <div key={r.key} className="gate-cfg-row">
                    <div>
                      <div style={{ fontWeight: 600 }}>{r.label}</div>
                      <div className="muted" style={{ fontSize: 11 }}>
                        推荐：{recommendedRoleEfforts[r.key] || r.rec}
                      </div>
                      <div className="muted" style={{ fontSize: 10.5 }}>
                        {effortHint(r.key, draft.gateEfforts[r.key] || r.rec)}
                      </div>
                    </div>
                  <select
                    className="select"
                    style={{ width: 142, flexShrink: 0 }}
                    value={draft.gateEfforts[r.key] || r.rec}
                    onChange={(e) =>
                      setDraft((p) => ({
                        ...p,
                        gateEfforts: { ...p.gateEfforts, [r.key]: e.target.value as EffortLevel },
                      }))
                    }
                  >
                    {EFFORT_LEVELS.map((lv) => (
                      <option key={lv.id} value={lv.id}>
                        {lv.label}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
