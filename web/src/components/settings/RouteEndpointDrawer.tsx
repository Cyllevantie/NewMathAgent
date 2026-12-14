/* Collapsible custom provider endpoint drawer (API type, Base URL, API Key, test & model fetch) for chat or U1..U5. */

import { API_TYPE_OPTIONS } from "../../data/constants";
import type { ApiType, RouteProviderOverride, RouteSlot } from "../../types/studio";

interface RouteEndpointDrawerProps {
  slot: RouteSlot;
  primaryApiType: ApiType;
  primaryBaseUrl: string;
  primaryModel: string;
  slotModelId: string;
  override: RouteProviderOverride;
  apiKeyDraft: string;
  testing: boolean;
  fetching: boolean;
  onChangeApiType: (apiType: ApiType | "") => void;
  onChangeBaseUrl: (baseUrl: string) => void;
  onChangeApiKey: (apiKey: string) => void;
  onSelectModel: (modelId: string) => void;
  onResetInherit: () => void;
  onTest: () => void;
  onFetchModels: () => void;
}

export function RouteEndpointDrawer({
  slot,
  primaryApiType,
  primaryBaseUrl,
  primaryModel,
  slotModelId,
  override,
  apiKeyDraft,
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
  const effectiveApiType: ApiType = override.apiType || primaryApiType;
  const effectiveBaseUrl = override.baseUrl.trim() || primaryBaseUrl;
  const effectiveModel = slotModelId.trim() || primaryModel;
  const primaryNorm = primaryBaseUrl.trim().replace(/\/+$/, "");
  const customNorm = override.baseUrl.trim().replace(/\/+$/, "");
  const hasDistinctEndpoint = Boolean(
    (customNorm && customNorm !== primaryNorm) || (override.apiType && override.apiType !== primaryApiType),
  );
  const needsKey = hasDistinctEndpoint && !override.apiKeyBound && !apiKeyDraft.trim();
  const primaryApiLabel = API_TYPE_OPTIONS.find((o) => o.id === primaryApiType)?.label || primaryApiType;

  return (
    <div className="route-endpoint-drawer" data-route-slot={slot}>
      <div className="route-endpoint-head">
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
          <span style={{ fontSize: 12, fontWeight: 600 }}>独立接口配置</span>
          {hasDistinctEndpoint ? (
            <span className={`badge ${needsKey ? "badge-yellow" : "badge-brand"}`}>
              {needsKey ? "需填写独立 API Key" : "已启用独立接口"}
            </span>
          ) : (
            <span className="badge badge-gray">当前沿用主模型接口</span>
          )}
          {override.connStatus && <span className={`badge ${override.connStatus.cls}`}>{override.connStatus.text}</span>}
          {override.fetchedModels.length > 0 && (
            <span className="badge badge-brand">✓ 已获取 {override.fetchedModels.length} 个模型</span>
          )}
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-sm"
            disabled={testing || !effectiveBaseUrl}
            title={`测试 ${effectiveModel} 在该接口的连通性`}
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
          {(override.baseUrl || override.apiType || apiKeyDraft) && (
            <button type="button" className="btn btn-ghost btn-sm" onClick={onResetInherit}>
              恢复沿用主接口
            </button>
          )}
        </div>
      </div>

      <div className="route-endpoint-grid">
        <div>
          <div className="route-endpoint-label">API 协议</div>
          <select
            className="select"
            value={override.apiType}
            onChange={(e) => onChangeApiType(e.target.value as ApiType | "")}
          >
            <option value="">沿用主协议（{primaryApiLabel}）</option>
            {API_TYPE_OPTIONS.map((opt) => (
              <option key={opt.id} value={opt.id}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <div className="route-endpoint-label">请求地址 (Base URL)</div>
          <input
            className="input mono"
            placeholder={primaryBaseUrl ? `留空沿用主地址（${primaryBaseUrl}）` : "例如：https://api.openai.com/v1"}
            value={override.baseUrl}
            onChange={(e) => onChangeBaseUrl(e.target.value)}
          />
        </div>

        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
            <span className="route-endpoint-label">API Key</span>
            {override.apiKeyBound && override.apiKeyMasked && (
              <span className="muted mono" style={{ fontSize: 10.5 }}>
                已保存：{override.apiKeyMasked}
              </span>
            )}
          </div>
          <input
            type="password"
            className="input mono"
            placeholder={
              override.apiKeyBound
                ? "留空沿用已保存独立密钥，输入新值可更新"
                : hasDistinctEndpoint
                  ? "填写该独立接口的 API Key"
                  : "留空沿用主模型 API Key（也可单独指定）"
            }
            value={apiKeyDraft}
            onChange={(e) => onChangeApiKey(e.target.value)}
            autoComplete="off"
          />
        </div>
      </div>

      {override.fetchedModels.length > 0 && (
        <div className="fetched-models-tray" style={{ marginTop: 2 }}>
          {override.fetchedModels.map((m) => (
            <button
              key={m}
              type="button"
              className={`fetched-model-chip${slotModelId === m ? " active" : ""}`}
              title={`点击设为 ${slot === "chat" ? "对话子代理" : slot} 模型`}
              onClick={() => onSelectModel(m)}
            >
              {m}
            </button>
          ))}
        </div>
      )}

      <div className="muted" style={{ fontSize: 11 }}>
        当前生效：{effectiveApiType} · {effectiveBaseUrl || "未配置地址"}
      </div>
    </div>
  );
}
