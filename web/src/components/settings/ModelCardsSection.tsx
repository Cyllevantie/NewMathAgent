/* Reusable Model Cards library grid. */

import { useRef, useState } from "react";
import { testCardConnection } from "../../api/client";
import type { ModelCardItem } from "../../types/studio";
import { Icon } from "../common/Icon";
import { FormFold } from "../common/FormFold";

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

type CardTest = { ok: boolean; text: string; testedAt: string };
const latestTests = new Map<string, CardTest>();
const cardIdentity = (card: ModelCardItem) =>
  [card.id, card.updatedAt, card.apiType, card.modelId, card.baseUrl, card.apiKeyBound ? "1" : "0", card.apiKeyMasked || ""].join("\u0000");

export function ModelCardsSection({ cards, titlePrefix = "2.", onAdd, onEdit, onDelete, collapsible = false, initiallyCollapsed = false }: ModelCardsSectionProps) {
  const [testingIds, setTestingIds] = useState<Set<string>>(() => new Set());
  const [testBadges, setTestBadges] = useState<Record<string, CardTest>>(() => Object.fromEntries(latestTests));
  const testing = useRef(new Set<string>());
  const [collapsed, setCollapsed] = useState(initiallyCollapsed);

  const visibleCards = cards;

  const handleQuickTest = async (card: ModelCardItem) => {
    if (testing.current.has(card.id)) return;
    testing.current.add(card.id);
    setTestingIds(new Set(testing.current));
    const start = performance.now();
    const cacheKey = cardIdentity(card);
    const put = (result: { ok: boolean; text: string }) => {
      const entry = { ...result, testedAt: new Date().toLocaleTimeString() };
      latestTests.set(cacheKey, entry);
      if (latestTests.size > 60) latestTests.delete(latestTests.keys().next().value!);
      setTestBadges(Object.fromEntries(latestTests));
    };
    try {
      const response = await testCardConnection({
        cardId: card.id, baseUrl: card.baseUrl, apiType: card.apiType, modelId: card.modelId,
      });
      const elapsed = Math.round(response.latency_ms ?? performance.now() - start);
      const imageSize = response.width && response.height ? response.width + "×" + response.height + " · " : "";
      put({ ok: response.ok, text: response.ok ? imageSize + elapsed + " ms" : response.error || "连接失败" });
    } catch (error) {
      put({ ok: false, text: error instanceof Error ? error.message : "测试失败" });
    } finally {
      testing.current.delete(card.id);
      setTestingIds(new Set(testing.current));
    }
  };

  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: collapsible ? 0 : 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div>
          <strong style={{ fontSize: 15 }}>{titlePrefix} 我的模型卡片</strong>
          <div className="muted" style={{ fontSize: 11.5, marginTop: 2 }}>
            将常用模型存为卡片，下方各阶段、机理图画手与视觉审核可直接下拉选用，无需重复填写地址和 Key
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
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
              <Icon name="chevron-down" className="disclosure-chevron" size={11} />
            </button>
          )}
        </div>
      </div>

      <FormFold enabled={collapsible} open={!collapsed} spacing={12}>
      {cards.length === 0 ? (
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
          还没有保存任何模型卡片，点击右上角「+ 添加模型和 Key」即可保存常用模型随时切换。
        </div>
      ) : (
        <div className="model-cards-grid">
          {visibleCards.map((card) => {
            const badge = testBadges[cardIdentity(card)];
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
                  <span className="badge badge-brand" style={{ fontSize: 10.5 }}>
                    通用模型
                  </span>
                  <span className="badge badge-gray" style={{ fontSize: 10.5 }}>
                    {formatContextTag(card.contextWindowPreset, card.capabilities?.contextWindow)}
                  </span>
                  <span className={`badge ${card.apiKeyBound ? "badge-green" : "badge-yellow"}`} style={{ fontSize: 10.5 }}>
                    {card.apiKeyBound ? "Key 已配置" : "需补填 Key"}
                  </span>
                  {badge && (
                    <span
                      className={`badge ${badge.ok ? "badge-green" : "badge-yellow"}`}
                      style={{ fontSize: 10.5 }}
                      title={badge.testedAt + " · " + badge.text}
                    >
                      {badge.ok ? badge.testedAt + " · " + badge.text : "连接失败 · " + badge.testedAt}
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

                {badge && !badge.ok && <small className="model-card-test-error" role="status">{badge.text}</small>}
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
      </FormFold>
    </div>
  );
}
