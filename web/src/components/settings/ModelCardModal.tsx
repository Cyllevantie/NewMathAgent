/* Add/Edit Model Card dialog distinguishing General LLM cards vs Figure/Image-Gen cards. */

import { useEffect, useRef, useState } from "react";
import { discoverCardModels, testCardConnection, type ModelCardSavePayload } from "../../api/client";
import { API_TYPE_OPTIONS, IMAGE_GEN_API_TYPE_OPTIONS } from "../../data/constants";
import type { CardApiType, CardKind, ContextWindowPreset, ModelCardItem } from "../../types/studio";
import { ModelComboBox } from "../common/ModelComboBox";
import { useModalA11y } from "../../hooks/useModalA11y";
import { StyledSelect } from "../common/StyledSelect";
import { Icon } from "../common/Icon";

interface ModelCardModalProps {
  open: boolean;
  editingCard: ModelCardItem | null;
  existingCards: ModelCardItem[];
  onClose: () => void;
  onSave: (payload: ModelCardSavePayload, editingId?: string) => Promise<void>;
}

export function ModelCardModal({
  open,
  editingCard,
  existingCards,
  onClose,
  onSave,
}: ModelCardModalProps) {
  const [name, setName] = useState("");
  const [cardKind, setCardKind] = useState<CardKind>("general");
  const [apiType, setApiType] = useState<CardApiType>("openai-chat-completions");
  const [baseUrl, setBaseUrl] = useState("");
  const [modelId, setModelId] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [copyKeyFromCardId, setCopyKeyFromCardId] = useState("");
  const [contextWindow, setContextWindow] = useState<ContextWindowPreset>("500k");
  const [fetchedModels, setFetchedModels] = useState<string[]>([]);
  const backdropDownRef = useRef(false);
  const backdropUpRef = useRef(false);
  const mountedRef = useRef(true);
  useEffect(() => {
    mountedRef.current = true;
    return () => { mountedRef.current = false; };
  }, []);

  const [discovering, setDiscovering] = useState(false);
  const [testing, setTesting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<{ tone: "ok" | "warn" | "err"; text: string } | null>(null);

  useEffect(() => {
    if (!open) return;
    if (editingCard) {
      const isFig =
        editingCard.cardKind === "image_gen" ||
        editingCard.apiType === "openai-images" ||
        editingCard.apiType === "google-gemini-image";
      setName(editingCard.name);
      setCardKind(isFig ? "image_gen" : "general");
      setApiType(editingCard.apiType);
      setBaseUrl(editingCard.baseUrl);
      setModelId(editingCard.modelId);
      setApiKey("");
      setCopyKeyFromCardId("");
      setContextWindow(editingCard.contextWindowPreset || "500k");
      setFetchedModels(editingCard.fetchedModels || []);
    } else {
      setName("");
      setCardKind("general");
      setApiType("openai-chat-completions");
      setBaseUrl("");
      setModelId("");
      setApiKey("");
      setCopyKeyFromCardId("");
      setContextWindow("500k");
      setFetchedModels([]);
    }
    setStatusMsg(null);
  }, [editingCard, open]);

  const dialogRef = useModalA11y(open, onClose);

  if (!open) return null;

  const isFigure = cardKind === "image_gen";
  const protocolOptions = isFigure ? IMAGE_GEN_API_TYPE_OPTIONS : API_TYPE_OPTIONS;

  const handleSwitchKind = (nextKind: CardKind) => {
    if (nextKind === cardKind) return;
    setCardKind(nextKind);
    setApiType(nextKind === "image_gen" ? "openai-images" : "openai-chat-completions");
    setFetchedModels([]);
    setCopyKeyFromCardId("");
    setStatusMsg(null);
  };

  const normUrl = baseUrl.trim().replace(/\/+$/, "").toLowerCase();
  const matchingKeyCards = existingCards.filter(
    (c) =>
      c.apiKeyBound &&
      c.id !== editingCard?.id &&
      c.apiType === apiType &&
      c.baseUrl.trim().replace(/\/+$/, "").toLowerCase() === normUrl &&
      normUrl.length > 0,
  );
  const effectiveProbeCardId = editingCard?.id || copyKeyFromCardId || "";

  const handleDiscover = async () => {
    if (!baseUrl.trim()) {
      setStatusMsg({ tone: "warn", text: "请先填写请求地址 (Base URL)" });
      return;
    }
    setDiscovering(true);
    setStatusMsg(null);
    try {
      const res = await discoverCardModels({
        cardId: effectiveProbeCardId,
        baseUrl: baseUrl.trim(),
        apiType,
        apiKey: apiKey.trim(),
      });
      if (!mountedRef.current) return;
      if (res.ok && res.models.length > 0) {
        const uniq = Array.from(new Set(res.models));
        setFetchedModels(uniq);
        if (!modelId.trim()) setModelId(uniq[0]);
        setStatusMsg({ tone: "ok", text: `已获取 ${uniq.length} 个模型，点击下方标签即可选用` });
      } else {
        setStatusMsg({ tone: "warn", text: res.error || "接口未返回可用模型，可手动填写模型 ID" });
      }
    } catch (err) {
      if (mountedRef.current) setStatusMsg({ tone: "err", text: err instanceof Error ? err.message : "获取模型列表失败" });
    } finally {
      if (mountedRef.current) setDiscovering(false);
    }
  };

  const handleTest = async () => {
    if (!baseUrl.trim() || !modelId.trim()) {
      setStatusMsg({ tone: "warn", text: "请先填写请求地址与模型 ID" });
      return;
    }
    setTesting(true);
    setStatusMsg(null);
    const t0 = performance.now();
    try {
      const res = await testCardConnection({
        cardId: effectiveProbeCardId,
        baseUrl: baseUrl.trim(),
        apiType,
        modelId: modelId.trim(),
        apiKey: apiKey.trim(),
      });
      const ms = Math.max(15, Math.round(performance.now() - t0));
      if (!mountedRef.current) return;
      if (res.ok) {
        const dim = res.width && res.height ? `${res.width}×${res.height}px · ` : "";
        setStatusMsg({ tone: "ok", text: `连通正常（${dim}${ms}ms）` });
      } else {
        setStatusMsg({ tone: "err", text: res.error || "连通测试失败，请检查模型名、协议与 API Key" });
      }
    } catch (err) {
      if (mountedRef.current) setStatusMsg({ tone: "err", text: err instanceof Error ? err.message : "连通测试失败" });
    } finally {
      if (mountedRef.current) setTesting(false);
    }
  };

  const handleSubmit = async () => {
    const finalName = name.trim() || modelId.trim();
    if (!finalName) {
      setStatusMsg({ tone: "warn", text: "请填写模型卡片名称" });
      return;
    }
    if (!baseUrl.trim()) {
      setStatusMsg({ tone: "warn", text: "请填写请求地址 (Base URL)" });
      return;
    }
    if (!modelId.trim()) {
      setStatusMsg({ tone: "warn", text: "请填写或选择模型 ID" });
      return;
    }
    setSaving(true);
    setStatusMsg(null);
    try {
      await onSave(
        {
          name: finalName,
          cardKind,
          apiType,
          baseUrl: baseUrl.trim(),
          modelId: modelId.trim(),
          apiKey: apiKey.trim() || undefined,
          contextWindowPreset: contextWindow,
          supportedLevelsOverride: editingCard?.supportedLevelsOverride || [],
          effortMapping: editingCard?.effortMapping || {},
          fetchedModels,
          copyKeyFromCardId: !editingCard && !apiKey.trim() ? copyKeyFromCardId : undefined,
        },
        editingCard?.id,
      );
      onClose();
    } catch (err) {
      setStatusMsg({ tone: "err", text: err instanceof Error ? err.message : "保存模型卡片失败" });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="modal-backdrop confirm-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={editingCard ? "编辑模型卡片" : "添加模型卡片"}
      onMouseDown={(e) => {
        backdropDownRef.current = e.target === e.currentTarget;
        backdropUpRef.current = false;
      }}
      onMouseUp={(e) => {
        backdropUpRef.current = e.target === e.currentTarget;
      }}
      onClick={(e) => {
        // Dragging a text selection out of an input can end with mouseup on the backdrop.
        // Close only when the press also started on the backdrop, never after a selection drag.
        const onBackdrop = e.target === e.currentTarget;
        const startedOnBackdrop = backdropDownRef.current && backdropUpRef.current;
        backdropDownRef.current = false;
        backdropUpRef.current = false;
        if (onBackdrop && startedOnBackdrop) onClose();
      }}
    >
      <div ref={dialogRef} className="modal-card model-card-editor-modal" tabIndex={-1} style={{ maxWidth: 620 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
          <div>
            <strong style={{ fontSize: 15.5 }}>
              {editingCard ? `编辑模型卡片 · ${editingCard.name}` : "+ 添加模型和 Key"}
            </strong>
            <div className="muted" style={{ fontSize: 11.5, marginTop: 2 }}>
              一次保存接口地址、密钥与模型 ID，后续各阶段、画手或 AI 生图接口直接下拉选用
            </div>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose} aria-label="关闭">
            <Icon name="x" size={12} />
          </button>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 11 }}>
          <div>
            <div className="route-endpoint-label">卡片用途</div>
            <div className="card-kind-tabs" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", width: "100%" }}>
              <button
                type="button"
                className={`card-kind-tab${!isFigure ? " active" : ""}`}
                style={{ padding: "7px 10px" }}
                onClick={() => handleSwitchKind("general")}
              >
                通用模型（主模型 / 各阶段 / 画手 / 视觉）
              </button>
              <button
                type="button"
                className={`card-kind-tab${isFigure ? " active" : ""}`}
                style={{ padding: "7px 10px" }}
                onClick={() => handleSwitchKind("image_gen")}
              >
                绘图模型（AI 生图 API）
              </button>
            </div>
          </div>

          <div className="grid-2">
            <div>
              <div className="route-endpoint-label">卡片名称（方便记忆）</div>
              <input
                aria-label="模型卡片名称"
                className="input"
                placeholder={isFigure ? "例如：MixAPI GPT-Image 2.6" : "例如：DeepSeek 官方 / 中转 GPT"}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
            <div>
              <div className="route-endpoint-label">API 协议</div>
              <StyledSelect
                value={apiType}
                ariaLabel="API 协议"
                options={protocolOptions.map((opt) => ({ value: opt.id, label: opt.label }))}
                onChange={(v) => {
                  setApiType(v as CardApiType);
                  setFetchedModels([]);
                  setStatusMsg(null);
                }}
              />
            </div>
          </div>

          <div>
            <div className="route-endpoint-label">请求地址 (Base URL)</div>
            <input
              aria-label="请求地址 (Base URL)"
              className="input mono"
              placeholder={
                isFigure
                  ? "例如：https://mixapi.io/v1 或 https://generativelanguage.googleapis.com"
                  : "例如：https://api.deepseek.com/anthropic 或 https://your-relay.com/v1"
              }
              value={baseUrl}
              onChange={(e) => {
                setBaseUrl(e.target.value);
                setFetchedModels([]);
              }}
            />
          </div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
              <span className="route-endpoint-label">API Key（仅安全保存在本地 .env）</span>
              {editingCard?.apiKeyBound && editingCard.apiKeyMasked && (
                <span className="muted mono" style={{ fontSize: 11 }}>
                  已保存：{editingCard.apiKeyMasked}
                </span>
              )}
            </div>
            <input
              type="password"
              aria-label="API Key"
              className="input mono"
              autoComplete="off"
              placeholder={
                editingCard?.apiKeyBound
                  ? "留空沿用已保存 Key（变更地址/协议时需重新输入）"
                  : copyKeyFromCardId
                    ? "将复用下方选中的同地址卡片 Key，也可手动输入新 Key"
                    : "输入服务商 API Key"
              }
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
            />
            {!editingCard && matchingKeyCards.length > 0 && !apiKey.trim() && (
              <div style={{ marginTop: 6, display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                <span className="muted" style={{ fontSize: 11 }}>
                  检测到同地址已存 Key，可直接复用：
                </span>
                {matchingKeyCards.map((mc) => (
                  <button
                    key={mc.id}
                    type="button"
                    className={`btn btn-xs${copyKeyFromCardId === mc.id ? " btn-primary" : " btn-soft"}`}
                    onClick={() => setCopyKeyFromCardId((cur) => (cur === mc.id ? "" : mc.id))}
                  >
                    {copyKeyFromCardId === mc.id ? <Icon name="check" size={12} /> : null}复用「{mc.name}」({mc.apiKeyMasked})
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className={isFigure ? "" : "grid-2"}>
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                <span className="route-endpoint-label" style={{ marginBottom: 0 }}>
                  模型 ID
                </span>
                <button
                  type="button"
                  className="btn btn-xs btn-soft"
                  disabled={discovering || !baseUrl.trim()}
                  onClick={() => void handleDiscover()}
                >
                  {discovering ? "获取中…" : "获取模型"}
                </button>
              </div>
              <ModelComboBox
                value={modelId}
                onChange={(v) => {
                  setModelId(v);
                  if (!name.trim() && v) setName(v);
                }}
                fetchedModels={fetchedModels}
                placeholder={isFigure ? "如 gpt-image-2.6 / gemini-2.5-flash-image" : "输入或从拉取列表中选择模型 ID"}
              />
            </div>
            {!isFigure && (
              <div>
                <div className="route-endpoint-label">上下文档位</div>
                <StyledSelect
                  value={contextWindow}
                  ariaLabel="上下文档位"
                  options={[
                    { value: "500k", label: "500K（推荐）" },
                    { value: "1m", label: "1M（超长任务）" },
                    { value: "model_default", label: "自动 · 模型默认" },
                  ]}
                  onChange={(v) => setContextWindow(v as ContextWindowPreset)}
                />
              </div>
            )}
          </div>

          {fetchedModels.length > 0 && (
            <div className="fetched-models-row">
              {fetchedModels.map((m) => (
                <button
                  key={m}
                  type="button"
                  className={`fetched-model-chip${modelId === m ? " active" : ""}`}
                  onClick={() => {
                    setModelId(m);
                    if (!name.trim()) setName(m);
                  }}
                >
                  {m}
                </button>
              ))}
            </div>
          )}

          {statusMsg && (
            <div
              className={`badge ${
                statusMsg.tone === "ok" ? "badge-green" : statusMsg.tone === "warn" ? "badge-yellow" : "badge-red"
              }`}
              style={{ alignSelf: "flex-start", whiteSpace: "normal", lineHeight: 1.45, padding: "5px 9px" }}
            >
              {statusMsg.text}
            </div>
          )}

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 6, gap: 8 }}>
            <button
              type="button"
              className="btn btn-sm"
              disabled={testing || !baseUrl.trim() || !modelId.trim()}
              onClick={() => void handleTest()}
            >
              {testing ? "检测中…" : "检测连通"}
            </button>
            <div style={{ display: "flex", gap: 8 }}>
              <button type="button" className="btn btn-sm" onClick={onClose}>
                取消
              </button>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                disabled={saving}
                onClick={() => void handleSubmit()}
              >
                {saving ? "保存中…" : editingCard ? "保存修改" : "保存为模型卡片"}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
