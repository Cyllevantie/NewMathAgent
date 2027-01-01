/* Unified collapsible custom endpoint drawer (API type, Base URL, API Key, test, fetch & click-to-select models). */

import { useState } from "react";
import { API_TYPE_OPTIONS } from "../../data/constants";
import type { CardApiType, ConnStatusBadge } from "../../types/studio";
import { StyledSelect } from "../common/StyledSelect";

interface RouteEndpointDrawerProps {
  slot: string;
  apiType: string;
  baseUrl: string;
  modelId: string;
  apiKeyDraft: string;
  apiKeyHint?: string;
  apiKeyBound?: boolean;
  apiKeyMasked?: string;
  fetchedModels: string[];
  connStatus?: ConnStatusBadge | null;
  primaryApiType?: string;
  primaryBaseUrl?: string;
  allowInheritApi?: boolean;
  inheritLabel?: string;
  apiTypeOptions?: Array<{ id: CardApiType; label: string }>;
  testing: boolean;
  fetching: boolean;
  onChangeApiType: (apiType: string) => void;
  onChangeBaseUrl: (baseUrl: string) => void;
  onChangeApiKey: (apiKey: string) => void;
  onSelectModel: (modelId: string) => void;
  onResetInherit?: () => void;
  onTest: () => void;
  onFetchModels: () => void;
}

export function RouteEndpointDrawer({
  slot,
  apiType,
  baseUrl,
  modelId,
  apiKeyDraft,
  apiKeyHint,
  apiKeyBound = false,
  apiKeyMasked = "",
  fetchedModels,
  connStatus = null,
  primaryApiType = "",
  primaryBaseUrl = "",
  allowInheritApi = false,
  inheritLabel = "恢复沿用默认",
  apiTypeOptions = API_TYPE_OPTIONS,
  testing,
  fetching,
  onChangeApiType,
  onChangeBaseUrl,
  onChangeApiKey,
  onSelectModel,
  onResetInherit,
  onTest,
  onFetchModels,
}: RouteEndpointDrawerProps) {
  const [manualInputOpen, setManualInputOpen] = useState(false);

  const effectiveApiType = apiType || primaryApiType || apiTypeOptions[0]?.id || "openai-chat-completions";
  const effectiveBaseUrl = baseUrl.trim() || primaryBaseUrl;
  const primaryApiLabel =
    apiTypeOptions.find((o) => o.id === primaryApiType)?.label || primaryApiType || "";

  return (
    <div className="route-endpoint-drawer" data-route-slot={slot}>
      <div className="route-endpoint-head">
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
          <span style={{ fontSize: 12, fontWeight: 600 }}>自定义接口配置</span>
          {connStatus && <span className={`badge ${connStatus.cls}`}>{connStatus.text}</span>}
          {fetchedModels.length > 0 && (
            <span className="badge badge-brand">已获取 {fetchedModels.length} 个模型</span>
          )}
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-sm"
            disabled={testing || !effectiveBaseUrl}
            title={modelId ? `检测 ${modelId} 连通性` : "检测该接口连通性"}
            onClick={onTest}
          >
            {testing ? "检测中…" : "检测连通"}
          </button>
          <button
            type="button"
            className="btn btn-sm"
            disabled={fetching || !effectiveBaseUrl}
            title="从该接口拉取可用模型列表"
            onClick={onFetchModels}
          >
            {fetching ? "获取中…" : "获取模型"}
          </button>
          {onResetInherit && (baseUrl || apiType || apiKeyDraft) && (
            <button type="button" className="btn btn-ghost btn-sm" onClick={onResetInherit}>
              {inheritLabel}
            </button>
          )}
        </div>
      </div>

      <div className="route-endpoint-grid">
        <div>
          <div className="route-endpoint-label">API 协议</div>
          <StyledSelect
            value={apiType}
            ariaLabel="API 协议"
            options={[
              ...(allowInheritApi && primaryApiType
                ? [{ value: "", label: `沿用主协议（${primaryApiLabel}）` }]
                : []),
              ...apiTypeOptions.map((opt) => ({ value: opt.id, label: opt.label })),
            ]}
            onChange={onChangeApiType}
          />
        </div>

        <div>
          <div className="route-endpoint-label">请求地址 (Base URL)</div>
          <input
            aria-label="请求地址 (Base URL)"
            className="input mono"
            placeholder={
              allowInheritApi && primaryBaseUrl
                ? `留空沿用主地址（${primaryBaseUrl}）`
                : "例如：https://api.openai.com/v1"
            }
            value={baseUrl}
            onChange={(e) => onChangeBaseUrl(e.target.value)}
          />
        </div>

        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
            <span className="route-endpoint-label">{apiKeyHint ? "API Key（批量）" : "API Key"}</span>
            {apiKeyBound && apiKeyMasked && (
              <span className="muted mono" style={{ fontSize: 10.5 }}>
                已保存：{apiKeyMasked}
              </span>
            )}
          </div>
          <input
            type="password"
            aria-label={apiKeyHint ? "批量 API Key" : "API Key"}
            className="input mono"
            placeholder={
              apiKeyHint ||
              (apiKeyBound
                ? "留空沿用已保存密钥，输入新值可更新"
                : "填写该接口的 API Key")
            }
            value={apiKeyDraft}
            onChange={(e) => onChangeApiKey(e.target.value)}
            autoComplete="off"
          />
        </div>
      </div>

      {fetchedModels.length > 0 && (
        <div className="fetched-models-row">
          <span className="muted" style={{ fontSize: 11, marginRight: 2 }}>
            点击选用：
          </span>
          {fetchedModels.map((m) => (
            <button
              key={m}
              type="button"
              className={`fetched-model-chip${modelId === m ? " active" : ""}`}
              title={`点击选用模型 ${m}`}
              onClick={() => onSelectModel(m)}
            >
              {m}
            </button>
          ))}
        </div>
      )}

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
        <span className="muted mono" style={{ fontSize: 11 }}>
          当前接口：{effectiveApiType} · {effectiveBaseUrl || "未配置地址"}
          {modelId ? ` · ${modelId}` : ""}
        </span>
        {!manualInputOpen ? (
          <button
            type="button"
            className="btn btn-ghost btn-xs"
            style={{ fontSize: 11, padding: "2px 6px" }}
            onClick={() => setManualInputOpen(true)}
          >
            手动输入模型名
          </button>
        ) : (
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <input
              aria-label="手动输入模型 ID"
              className="input mono"
              style={{ width: 210, padding: "4px 8px", fontSize: 12 }}
              placeholder="输入模型 ID"
              value={modelId}
              onChange={(e) => onSelectModel(e.target.value)}
            />
            <button
              type="button"
              className="btn btn-ghost btn-xs"
              onClick={() => setManualInputOpen(false)}
            >
              收起
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
