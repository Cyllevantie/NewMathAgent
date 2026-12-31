/* Reusable Model Cards library grid distinguishing General LLM cards vs Figure/Image-Gen cards. */

import { useState } from "react";
import { testCardConnection } from "../../api/client";
import type { ModelCardItem } from "../../types/studio";
import { Icon } from "../common/Icon";

interface ModelCardsSectionProps {
  cards: ModelCardItem[];
  titlePrefix?: string;
  onAdd: () => void;
  onEdit: (card: ModelCardItem) => void;
  onDelete: (card: ModelCardItem) => void;
  collapsible?: boolean;
  initiallyCollapsed?: boolean;
}

const API_SHORT: Record<string, string> = {
  "anthropic-messages": "Anthropic",
  "openai-chat-completions": "OpenAI Chat",
  "openai-responses": "Responses",
  "google-generative-ai": "Gemini",
  "google-interactions": "Gemini Int.",
  "openai-images": "OpenAI Images",
  "google-gemini-image": "Gemini Image",
};

const SLOT_LABELS: Record<string, string> = {
  primary: "主模型",
  chat: "对话",
  U1: "U1",
  U2: "U2",
  U3: "U3",
  U4: "U4",
  U5: "U5",
  artist_1: "画手1",
  artist_2: "画手2",
  artist_3: "画手3",
  artist_4: "画手4",
  vision: "视觉主审",
  visionSecondary: "视觉双盲",
  imageGen: "AI 生图",
};

function formatContextTag(preset: string, cw?: number): string {
  if (cw && cw < 480_000 && preset !== "1m") return `${Math.round(cw / 1024)}K 窗口`;
  if (preset === "1m" && (!cw || cw >= 900_000)) return "1M 窗口";
  if (preset === "500k" && (!cw || cw >= 480_000)) return "500K 窗口";
  if (cw && cw >= 900_000) return "自动 · 1M";
  if (cw && cw >= 400_000) return "自动 · 500K";
  if (cw) return `实际 ${Math.round(cw / 1024)}K`;
  return "自动 · 最高可用";
}

function isFigureCard(card: ModelCardItem): boolean {
  return (
    card.cardKind === "image_gen" ||
    card.apiType === "openai-images" ||
    card.apiType === "google-gemini-image"
  );
}

export function ModelCardsSection({ cards, titlePrefix = "2.", onAdd, onEdit, onDelete, collapsible = false, initiallyCollapsed = false }: ModelCardsSectionProps) {
  const [testingIds, setTestingIds] = useState<Set<string>>(() => new Set());
  const [testBadges, setTestBadges] = useState<Record<string, { ok: boolean; text: string }>>({});
  const [filterKind, setFilterKind] = useState<"all" | "general" | "image_gen">("all");
  const [collapsed, setCollapsed] = useState(initiallyCollapsed);

  const generalCount = cards.filter((c) => !isFigureCard(c)).length;
  const figureCount = cards.filter((c) => isFigureCard(c)).length;
  const showFilterTabs = generalCount > 0 && figureCount > 0;
  const visibleCards =
    filterKind === "all"
      ? cards
      : cards.filter((c) => (filterKind === "image_gen" ? isFigureCard(c) : !isFigureCard(c)));

  const handleQuickTest = async (card: ModelCardItem) => {
    setTestingIds((prev) => new Set(prev).add(card.id));
    const t0 = performance.now();
    try {
      const res = await testCardConnection({
        cardId: card.id,
        baseUrl: card.baseUrl,
        apiType: card.apiType,
        modelId: card.modelId,
      });
      const ms = Math.max(15, Math.round(performance.now() - t0));
      setTestBadges((prev) => ({
        ...prev,
        [card.id]: res.ok
          ? {
              ok: true,
              text: res.width && res.height ? `${res.width}×${res.height} · ${ms}ms` : `${ms}ms`,
            }
          : { ok: false, text: res.error || "连接失败" },
      }));
    } catch (err) {
      setTestBadges((prev) => ({
        ...prev,
        [card.id]: { ok: false, text: err instanceof Error ? err.message : "测试失败" },
      }));
    } finally {
      setTestingIds((prev) => {
        const next = new Set(prev);
        next.delete(card.id);
        return next;
      });
    }
  };

  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div>
          <strong style={{ fontSize: 15 }}>{titlePrefix} 我的模型卡片（一个模型 + 它的 Key）</strong>
          <div className="muted" style={{ fontSize: 11.5, marginTop: 2 }}>
            将常用通用模型或绘图生图 API 存为卡片，下方各阶段与画手可直接下拉选用，无需重复填写地址和 Key
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
          {showFilterTabs && !(collapsible && collapsed) && (
            <div className="card-kind-tabs" role="tablist" aria-label="筛选卡片类型">
              <button
                type="button"
                role="tab" aria-selected={filterKind === "all"} className={`card-kind-tab${filterKind === "all" ? " active" : ""}`}
                onClick={() => setFilterKind("all")}
              >
                全部 ({cards.length})
              </button>
              <button
                type="button"
                role="tab" aria-selected={filterKind === "general"} className={`card-kind-tab${filterKind === "general" ? " active" : ""}`}
                onClick={() => setFilterKind("general")}
              >
                通用 ({generalCount})
              </button>
              <button
                type="button"
                role="tab" aria-selected={filterKind === "image_gen"} className={`card-kind-tab${filterKind === "image_gen" ? " active" : ""}`}
                onClick={() => setFilterKind("image_gen")}
              >
                绘图 ({figureCount})
              </button>
            </div>
          )}
          <button type="button" className="btn btn-primary btn-sm" onClick={onAdd}>
            + 添加模型和 Key
          </button>
          {collapsible && (
            <button
              type="button"
              className="section-collapse-btn"
              aria-expanded={!collapsed}
              title={collapsed ? "展开我的模型卡片" : "收起我的模型卡片"}
              onClick={() => setCollapsed((v) => !v)}
            >
              {collapsed ? "展开" : "收起"}
              <Icon name={collapsed ? "chevron-down" : "chevron-up"} size={11} />
            </button>
          )}
        </div>
      </div>

      {collapsible && collapsed ? null : cards.length === 0 ? (
        <div
          style={{
            padding: "16px 14px",
            border: "1px dashed var(--border-strong)",
            borderRadius: "var(--radius-sm)",
            textAlign: "center",
            color: "var(--text-muted)",
            fontSize: 12.5,
          }}
        >
          还没有保存任何模型卡片，点击右上角「+ 添加模型和 Key」即可保存常用通用模型或绘图模型随时切换。
        </div>
      ) : (
        <div className="model-cards-grid">
          {visibleCards.map((card) => {
            const badge = testBadges[card.id];
            const isFig = isFigureCard(card);
            return (
              <div key={card.id} className="model-preset-card">
                <div className="model-preset-head">
                  <strong className="truncate" style={{ fontSize: 13.5 }} title={card.name}>
                    {card.name}
                  </strong>
                  <div className="model-preset-actions">
                    <button
                      type="button"
                      className="btn btn-xs"
                      disabled={testingIds.has(card.id)}
                      title="测试此卡片连通性"
                      onClick={() => void handleQuickTest(card)}
                    >
                      {testingIds.has(card.id) ? "…" : "测连通"}
                    </button>
                    <button type="button" className="btn btn-xs" onClick={() => onEdit(card)}>
                      编辑
                    </button>
                    <button
                      type="button"
                      className="btn btn-xs btn-ghost"
                      style={{ color: "var(--red)" }}
                      onClick={() => onDelete(card)}
                    >
                      删除
                    </button>
                  </div>
                </div>

                <div className="mono truncate" style={{ fontSize: 12.5, fontWeight: 600 }} title={card.modelId}>
                  {card.modelId}
                </div>

                <div className="model-preset-meta">
                  <span
                    className={`badge ${isFig ? "badge-figure" : "badge-brand"}`}
                    style={{ fontSize: 10.5 }}
                  >
                    {isFig ? "绘图模型" : "通用模型"}
                  </span>
                  {!isFig && (
                    <span className="badge badge-gray" style={{ fontSize: 10.5 }}>
                      {formatContextTag(card.contextWindowPreset, card.capabilities?.contextWindow)}
                    </span>
                  )}
                  <span className={`badge ${card.apiKeyBound ? "badge-green" : "badge-yellow"}`} style={{ fontSize: 10.5 }}>
                    {card.apiKeyBound ? "Key 已配置" : "需补填 Key"}
                  </span>
                  {badge && (
                    <span
                      className={`badge ${badge.ok ? "badge-green" : "badge-yellow"}`}
                      style={{ fontSize: 10.5 }}
                      title={badge.text}
                    >
                      {badge.text.slice(0, 22)}
                    </span>
                  )}
                </div>

                <div className="muted" style={{ fontSize: 11, display: "flex", flexWrap: "wrap", gap: 6, alignItems: "center" }}>
                  <span>{API_SHORT[card.apiType] || card.apiType}</span>
                  <span>·</span>
                  <span className="mono truncate" style={{ maxWidth: 155 }} title={card.baseUrl}>
                    {card.hostLabel || card.baseUrl}
                  </span>
                </div>

                {card.usedBySlots.length > 0 && (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 4, marginTop: 2 }}>
                    {card.usedBySlots.map((slot) => (
                      <span
                        key={slot}
                        className="badge badge-gray"
                        style={{ fontSize: 10, padding: "1px 6px" }}
                      >
                        {SLOT_LABELS[slot] || slot}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
