/* Shared Model Cards, Model Routing & Custom Interfaces, and Gate Efforts editor used by Settings and New Session. */

import React, { useEffect, useRef, useState } from "react";
import type { ModelCardSavePayload } from "../../api/client";
import { Icon } from "../common/Icon";
import { FormFold } from "../common/FormFold";
import { useStudio } from "../../state/StudioContext";
import { createEmptyRouteOverride, GATE_ROLES, STAGES } from "../../data/constants";
import type {
  ApiType,
  ContextWindowPreset,
  EffortLevel,
  ModelCardItem,
  ModelSettings,
  RouteProviderOverride,
  RouteSlot,
  StageId,
} from "../../types/studio";
import { StyledSelect } from "../common/StyledSelect";
import { GateEffortsSection } from "./GateEffortsSection";
import { ModelCardModal } from "./ModelCardModal";
import { ModelCardsSection } from "./ModelCardsSection";
import { EffortSelect, ModelSlotRow } from "./ModelSlotRow";
import {
  applyArtistsBatchDraft,
  applyCardToPrimaryDraft,
  applyCardToRouteSlotDraft,
  ARTIST_IDS,
  createEmptyModelConfigKeys,
  findMatchingCardId,
  isSlotCustomized,
  resolveArtistProbeApiKey,
  resolveRouteProbeApiKey,
  stripDeletedCardFromSlotRefs,
  type ArtistId,
  type ModelConfigDraftKeys,
  type ModelPanel,
} from "./slotHelpers";
import { useSlotProbe } from "./useSlotProbe";
import { VisionSlotsPanel } from "./VisionSlotsPanel";

export {
  createEmptyModelConfigKeys,
  resolveArtistProbeApiKey,
  stripDeletedCardFromSlotRefs,
  type ModelConfigDraftKeys,
  type ModelPanel,
};

export interface ModelConfigSectionsProps {
  panel?: ModelPanel;
  projectId?: string;
  draft: ModelSettings;
  setDraft: React.Dispatch<React.SetStateAction<ModelSettings>>;
  keys: ModelConfigDraftKeys;
  setKeys: React.Dispatch<React.SetStateAction<ModelConfigDraftKeys>>;
  fallbackPrimaryModel: string;
  modelCards: ModelCardItem[];
  createModelCard: (payload: ModelCardSavePayload) => Promise<ModelCardItem | null>;
  updateModelCard: (cardId: string, payload: ModelCardSavePayload) => Promise<ModelCardItem | null>;
  removeModelCard: (cardId: string) => Promise<boolean>;
  recommendedUnitEfforts: Record<StageId, EffortLevel>;
  recommendedRoleEfforts: Record<string, EffortLevel>;
  showToast?: (msg: string) => void;
  sectionNumbers?: { cards: string; routing: string; gates: string };
  routingSubtitle?: string;
  routingHeaderExtra?: React.ReactNode;
  resetSignal?: number;
  onMutateConfig?: () => void;
  collapsible?: boolean;
  initiallyCollapsed?: boolean;
}

export function ModelConfigSections({
  draft,
  setDraft,
  keys,
  setKeys,
  fallbackPrimaryModel,
  modelCards,
  createModelCard,
  updateModelCard,
  removeModelCard,
  recommendedUnitEfforts,
  recommendedRoleEfforts,
  showToast,
  panel,
  projectId,
  sectionNumbers = { cards: "2.", routing: "3.", gates: "4." },
  routingSubtitle = "优先从已保存卡片下拉选用，选「自定义模型」可直接在框内手填模型 ID，右侧「自定义接口」用于独立配置协议与地址",
  routingHeaderExtra,
  resetSignal = 0,
  onMutateConfig,
  collapsible = false,
  initiallyCollapsed = false,
}: ModelConfigSectionsProps) {
  const [collapsedRouting, setCollapsedRouting] = useState(initiallyCollapsed);
  const [collapsedGates, setCollapsedGates] = useState(initiallyCollapsed);
  const [expandedDrawers, setExpandedDrawers] = useState<Record<string, boolean>>({});
  const [artistsSplitOpen, setArtistsSplitOpen] = useState(false);
  const [visionSecondaryOpen, setVisionSecondaryOpen] = useState(Boolean(draft.visionSecondary?.modelId));
  const { slotProbes, setSlotProbes, patchProbe, isTesting, isFetching, handleProbeSlot } = useSlotProbe({
    projectId,
    showToast,
    draft,
    keys,
  });
  const draftRef = useRef(draft);
  draftRef.current = draft;
  const { askConfirm } = useStudio();
  const [cardModalOpen, setCardModalOpen] = useState(false);
  const [editingCard, setEditingCard] = useState<ModelCardItem | null>(null);

  useEffect(() => {
    setExpandedDrawers(panel ? { primary: true } : {});
    setArtistsSplitOpen(false);
    setVisionSecondaryOpen(Boolean(draft.visionSecondary?.modelId));
    setSlotProbes({});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resetSignal]);

  const markMutated = () => {
    onMutateConfig?.();
  };

  const updateDraft = (updater: (prev: ModelSettings) => ModelSettings) => {
    markMutated();
    setDraft(updater);
  };

  const setApiKey = (val: string) => {
    markMutated();
    setKeys((prev) => ({ ...prev, apiKey: val }));
  };

  const setRouteApiKey = (slot: RouteSlot, val: string) => {
    markMutated();
    setKeys((prev) => ({ ...prev, routeApiKeys: { ...prev.routeApiKeys, [slot]: val } }));
  };

  const generalCards = modelCards;
  const inheritPrimaryLabel = `沿用主模型（${draft.primaryModel || fallbackPrimaryModel}）`;
  const u4EffectiveModel = draft.stageModels.U4 || draft.primaryModel || fallbackPrimaryModel;
  const u4EffectiveBaseUrl = draft.routeOverrides?.U4?.baseUrl || draft.baseUrl;
  const u4EffectiveApiType = draft.routeOverrides?.U4?.apiType || draft.apiType;
  const inheritU4Label = `沿用阶段 U4（${u4EffectiveModel}）`;

  const toggleDrawer = (key: string) => {
    setExpandedDrawers((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const updateRouteDraft = (slot: RouteSlot, patch: Partial<RouteProviderOverride>) => {
    updateDraft((prev) => ({
      ...prev,
      routeOverrides: {
        ...prev.routeOverrides,
        [slot]: { ...(prev.routeOverrides?.[slot] || createEmptyRouteOverride()), ...patch },
      },
    }));
  };

  const setSlotCardRef = (slot: string, cardId: string) => {
    updateDraft((prev) => {
      const nextRefs = { ...(prev.slotCardIds || {}) };
      if (cardId) nextRefs[slot] = cardId;
      else delete nextRefs[slot];
      return { ...prev, slotCardIds: nextRefs };
    });
  };

  const updateRouteModel = (slot: RouteSlot, modelId: string) => {
    setSlotCardRef(slot, "");
    updateDraft((prev) =>
      slot === "chat"
        ? { ...prev, chatSubagentModel: modelId }
        : { ...prev, stageModels: { ...prev.stageModels, [slot]: modelId } },
    );
  };

  const applyCardToPrimary = (val: string) => {
    const card = generalCards.find((c) => c.id === val);
    if (!card) return;
    setKeys((prev) => ({ ...prev, apiKey: "" }));
    updateDraft((prev) => applyCardToPrimaryDraft(prev, card));
    patchProbe("primary", { fetchedModels: card.fetchedModels || [], connStatus: null });
  };

  const applyCardToRouteSlot = (slot: RouteSlot, val: string) => {
    const card = val ? generalCards.find((c) => c.id === val) : null;
    if (val && !card) return;
    setKeys((prev) => ({ ...prev, routeApiKeys: { ...prev.routeApiKeys, [slot]: "" } }));
    updateDraft((prev) => applyCardToRouteSlotDraft(prev, slot, card ?? null));
    patchProbe(slot, { fetchedModels: card?.fetchedModels || [], connStatus: null });
  };

  const applyArtistsBatch = (
    targets: readonly ArtistId[],
    updater: (cur: {
      modelId: string;
      baseUrl?: string;
      apiType?: ApiType;
      apiKeyBound?: boolean;
      apiKeyMasked?: string;
    }) => {
      modelId: string;
      baseUrl?: string;
      apiType?: ApiType;
      apiKeyBound?: boolean;
      apiKeyMasked?: string;
    } | null,
    cardId?: string | null,
    keyOverride?: string | null,
  ) => {
    if (keyOverride !== undefined) {
      setKeys((prev) => {
        const nextArtists = { ...prev.artistKeys };
        for (const aid of targets) {
          if (keyOverride === null) delete nextArtists[aid];
          else nextArtists[aid] = keyOverride;
        }
        return { ...prev, artistKeys: nextArtists };
      });
    }
    updateDraft((prev) => applyArtistsBatchDraft(prev, targets, updater, cardId));
  };

  const applyCardToArtists = (targets: readonly ArtistId[], val: string) => {
    if (!val) {
      applyArtistsBatch(targets, () => null, null, null);
      return;
    }
    const card = generalCards.find((c) => c.id === val);
    if (!card) return;
    applyArtistsBatch(
      targets,
      () => ({
        modelId: card.modelId,
        baseUrl: card.baseUrl,
        apiType: card.apiType as ApiType,
        apiKeyBound: card.apiKeyBound,
        apiKeyMasked: card.apiKeyMasked,
      }),
      card.id,
      null,
    );
  };

  const handleSaveCard = async (payload: ModelCardSavePayload, editingId?: string) => {
    if (editingId) await updateModelCard(editingId, payload);
    else await createModelCard(payload);
  };

  const handleDeleteCard = (card: ModelCardItem) => {
    const usedText = card.usedBySlots.length > 0 ? `（当前有 ${card.usedBySlots.length} 处路由正在使用，删除后会解除绑定）` : "";
    askConfirm({
      title: `确认删除模型卡片「${card.name}」？`,
      body: `将删除模型 ID 为 ${card.modelId} 的模型卡片，已保存到该卡片的接口密钥也会一并解除引用。${usedText}`,
      highlight: `${card.name} · ${card.modelId}`,
      okText: "确认删除",
      onConfirm: () => {
        void removeModelCard(card.id).then((ok) => {
          if (!ok) return;
          const { changed } = stripDeletedCardFromSlotRefs(draftRef.current.slotCardIds, card.id);
          if (!changed) return;
          markMutated();
          setDraft((prev) => {
            const res = stripDeletedCardFromSlotRefs(prev.slotCardIds, card.id);
            return res.changed ? { ...prev, slotCardIds: res.nextRefs } : prev;
          });
        });
      },
    });
  };

  const primaryCardId = findMatchingCardId(
    generalCards,
    draft.slotCardIds?.primary,
    draft.apiType,
    draft.baseUrl,
    draft.primaryModel,
  );
  const primaryProbe = slotProbes.primary;
  const primaryFetched = primaryProbe ? primaryProbe.fetchedModels : draft.fetchedModels;
  const primaryConnStatus = primaryProbe ? primaryProbe.connStatus : draft.connStatus;

  const artistRows = ARTIST_IDS.map((aid) => {
    const cur = draft.figureArtistModels?.[aid] || { modelId: "", baseUrl: "" };
    const cardId = cur.modelId
      ? findMatchingCardId(
          generalCards,
          draft.slotCardIds?.[aid],
          cur.apiType || u4EffectiveApiType,
          cur.baseUrl || u4EffectiveBaseUrl,
          cur.modelId,
        )
      : "";
    const matchedCard = cardId ? generalCards.find((c) => c.id === cardId) : undefined;
    const apiKeyBound = Boolean(cur.apiKeyBound || matchedCard?.apiKeyBound);
    const apiKeyMasked = cur.apiKeyMasked || matchedCard?.apiKeyMasked || "";
    return { aid, cur, cardId, apiKeyBound, apiKeyMasked };
  });
  const artistFingerprints = new Set(
    artistRows.map((r) => `${r.cardId}|${r.cur.apiType || ""}|${r.cur.baseUrl || ""}|${r.cur.modelId || ""}`),
  );
  const artistsHeterogeneous = artistFingerprints.size > 1;
  const sharedArtist = artistRows[0];
  const sharedArtistKeyBound = !artistsHeterogeneous && artistRows.every((r) => r.apiKeyBound);
  const sharedArtistKeyMasked =
    sharedArtistKeyBound &&
    artistRows.every((r) => r.apiKeyMasked && r.apiKeyMasked === artistRows[0].apiKeyMasked)
      ? artistRows[0].apiKeyMasked
      : "";
  const sharedArtistProbe = slotProbes.artist_shared || { fetchedModels: [], connStatus: null };
  const artistKeyBase = {
    u4BaseUrl: u4EffectiveBaseUrl,
    u4ApiType: u4EffectiveApiType,
    u4RouteKey: keys.routeApiKeys.U4,
    primaryBaseUrl: draft.baseUrl,
    primaryApiType: draft.apiType,
    primaryApiKey: keys.apiKey,
  };
  const probeArtistSlot = (
    probeKey: string,
    routeSlot: ArtistId,
    mode: "test" | "fetch",
    cur: { modelId: string; baseUrl?: string; apiType?: ApiType },
    cardId: string,
    apiKey: string,
  ) => {
    void handleProbeSlot({
      probeKey,
      mode,
      apiType: (cur.apiType || u4EffectiveApiType) as ApiType,
      baseUrl: (cur.baseUrl || "").trim() || u4EffectiveBaseUrl,
      modelId: cur.modelId || u4EffectiveModel,
      apiKey,
      routeSlot,
      cardId: cardId || undefined,
    });
  };

  const renderRouteSlotRow = (cfg: {
    slot: RouteSlot;
    title: string;
    subtitle: string;
    modelValue: string;
    placeholder: string;
    effortValue: EffortLevel;
    onChangeEffort: (next: EffortLevel) => void;
    matchCardWhenEmpty?: boolean;
    highlightCustomWithCard?: boolean;
  }) => {
    const ov = draft.routeOverrides?.[cfg.slot] || createEmptyRouteOverride();
    const customized = isSlotCustomized(ov, keys.routeApiKeys[cfg.slot], draft.apiType, draft.baseUrl);
    const cardId =
      cfg.matchCardWhenEmpty || cfg.modelValue || ov.baseUrl
        ? findMatchingCardId(
            generalCards,
            draft.slotCardIds?.[cfg.slot],
            ov.apiType || draft.apiType,
            ov.baseUrl || draft.baseUrl,
            cfg.matchCardWhenEmpty ? cfg.modelValue : cfg.modelValue || draft.primaryModel,
          )
        : "";
    const probe = slotProbes[cfg.slot];
    const fetched = probe ? probe.fetchedModels : ov.fetchedModels;
    const connStatus = probe ? probe.connStatus : ov.connStatus;

    const runRouteProbe = (mode: "test" | "fetch") => {
      const effBase = ov.baseUrl.trim() || draft.baseUrl;
      const effApi = ov.apiType || draft.apiType;
      const effKey = resolveRouteProbeApiKey({
        routeKey: keys.routeApiKeys[cfg.slot],
        effBaseUrl: effBase,
        effApiType: effApi,
        primaryBaseUrl: draft.baseUrl,
        primaryApiType: draft.apiType,
        primaryApiKey: keys.apiKey,
      });
      void handleProbeSlot({
        probeKey: cfg.slot,
        mode,
        apiType: effApi,
        baseUrl: effBase,
        modelId:
          mode === "test"
            ? cfg.modelValue.trim() || draft.primaryModel || fallbackPrimaryModel
            : cfg.modelValue,
        apiKey: effKey,
        routeSlot: cfg.slot,
        cardId: cardId || undefined,
      });
    };

    return (
      <ModelSlotRow
        key={cfg.slot}
        title={cfg.title}
        subtitle={cfg.subtitle}
        selectProps={{
          cards: generalCards,
          selectedCardId: cardId,
          modelValue: cfg.modelValue,
          allowInherit: true,
          inheritLabel: inheritPrimaryLabel,
          placeholder: cfg.placeholder,
          onSelectCard: (card) => applyCardToRouteSlot(cfg.slot, card.id),
          onSelectInherit: () => applyCardToRouteSlot(cfg.slot, ""),
          onChangeCustomModel: (m) => updateRouteModel(cfg.slot, m),
        }}
        middleControl={<EffortSelect value={cfg.effortValue} onChange={cfg.onChangeEffort} />}
        drawerOpen={Boolean(expandedDrawers[cfg.slot])}
        drawerToggleActive={cfg.highlightCustomWithCard ? customized : customized && !cardId}
        drawerToggleLabel={customized && !cardId ? "自定义接口 " : "自定义接口"}
        onToggleDrawer={() => toggleDrawer(cfg.slot)}
        drawerProps={{
          slot: cfg.slot,
          apiType: ov.apiType,
          baseUrl: ov.baseUrl,
          modelId: cfg.modelValue,
          apiKeyDraft: keys.routeApiKeys[cfg.slot] || "",
          apiKeyBound: ov.apiKeyBound,
          apiKeyMasked: ov.apiKeyMasked,
          fetchedModels: fetched,
          connStatus,
          primaryApiType: draft.apiType,
          primaryBaseUrl: draft.baseUrl,
          allowInheritApi: true,
          inheritLabel: "恢复沿用主模型",
          testing: isTesting(cfg.slot),
          fetching: isFetching(cfg.slot),
          onChangeApiType: (val) => {
            setSlotCardRef(cfg.slot, "");
            updateRouteDraft(cfg.slot, { apiType: val as ApiType | "", fetchedModels: [], connStatus: null });
            patchProbe(cfg.slot, { fetchedModels: [], connStatus: null });
          },
          onChangeBaseUrl: (val) => {
            setSlotCardRef(cfg.slot, "");
            updateRouteDraft(cfg.slot, { baseUrl: val, fetchedModels: [], connStatus: null });
            patchProbe(cfg.slot, { fetchedModels: [], connStatus: null });
          },
          onChangeApiKey: (val) => setRouteApiKey(cfg.slot, val),
          onSelectModel: (m) => updateRouteModel(cfg.slot, m),
          onResetInherit: () => applyCardToRouteSlot(cfg.slot, ""),
          onTest: () => runRouteProbe("test"),
          onFetchModels: () => runRouteProbe("fetch"),
        }}
      />
    );
  };

  const pinnedStages = STAGES.filter(({ id }) => draft.stageModels[id] || draft.slotCardIds?.[id] ||
    isSlotCustomized(draft.routeOverrides?.[id], keys.routeApiKeys[id], draft.apiType, draft.baseUrl))
    .map(({ id }) => `${id}(${draft.stageModels[id]?.split("/").pop() || "独立接口"})`);
  const resetRoles = (current: ModelSettings) => {
    const roles = { ...current.gateEfforts, ...recommendedRoleEfforts };
    for (const role of GATE_ROLES) if (role.inherit) delete roles[role.key];
    return roles;
  };

  return (
    <>
      {(!panel || panel === "cards") && (
        <ModelCardsSection
          cards={modelCards}
          titlePrefix={sectionNumbers.cards}
          collapsible={collapsible}
          initiallyCollapsed={initiallyCollapsed}
          onAdd={() => {
            setEditingCard(null);
            setCardModalOpen(true);
          }}
          onEdit={(card) => {
            setEditingCard(card);
            setCardModalOpen(true);
          }}
          onDelete={(card) => void handleDeleteCard(card)}
        />
      )}

      {(!panel || ["primary", "stages", "figures"].includes(panel)) && (
        <div className={panel ? "settings-model-rows" : "card"} style={{ display: "flex", flexDirection: "column", gap: collapsible ? 0 : 9 }}>
          {(!panel || panel === "stages") && (
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
              <div hidden={!!panel}>
                <strong style={{ fontSize: 15 }}>{sectionNumbers.routing} 模型分配与接口配置</strong>
                <div className="muted" style={{ fontSize: 11.5, marginTop: 2 }}>
                  {routingSubtitle}
                </div>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                {routingHeaderExtra}
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => {
                    updateDraft((p) => ({
                      ...p,
                      ...(!panel
                        ? { chatSubagentEffort: "medium" as const, gateEfforts: resetRoles(p) }
                        : {}),
                      stageEfforts: { ...p.stageEfforts, ...recommendedUnitEfforts },
                    }));
                  }}
                >
                  恢复推荐强度
                </button>
                {collapsible && (
                  <button
                    type="button"
                    className="section-collapse-btn"
                    aria-expanded={!collapsedRouting}
                    title={collapsedRouting ? "展开模型分配与接口配置" : "收起模型分配与接口配置"}
                    onClick={() => setCollapsedRouting((v) => !v)}
                  >
                    {collapsedRouting ? "展开" : "收起"}
                    <Icon name="chevron-down" className="disclosure-chevron" size={11} />
                  </button>
                )}
              </div>
            </div>
          )}

          <FormFold enabled={collapsible} open={!collapsedRouting} spacing={9} stacked>
              {(!panel || panel === "primary") && (
                <>
                  <ModelSlotRow
                    title="默认主模型"
                    subtitle="未单独指定的阶段沿用它"
                    headerExtra={
                      pinnedStages.length > 0 ? (
                        <div className="muted" style={{ fontSize: 10.5, marginTop: 3, color: "var(--brand, #2563eb)" }}>
                          仍独立锁定：{pinnedStages.join("、")}
                          <button
                            type="button"
                            className="btn btn-ghost btn-xs"
                            style={{ marginLeft: 6, padding: "0 5px", fontSize: 10.5 }}
                            title="清除这些阶段的独立模型覆盖，让 U1–U5 全部跟随默认主模型"
                            onClick={() => {
                              const stageIds: StageId[] = ["U1", "U2", "U3", "U4", "U5"];
                              setKeys((prev) => {
                                const nextRouteKeys = { ...prev.routeApiKeys };
                                for (const sid of stageIds) nextRouteKeys[sid] = "";
                                return { ...prev, routeApiKeys: nextRouteKeys };
                              });
                              updateDraft((prev) => {
                                const nextRefs = { ...(prev.slotCardIds || {}) };
                                const nextRoutes = { ...prev.routeOverrides };
                                for (const sid of stageIds) {
                                  delete nextRefs[sid];
                                  nextRoutes[sid] = createEmptyRouteOverride();
                                }
                                return {
                                  ...prev,
                                  stageModels: { U1: "", U2: "", U3: "", U4: "", U5: "" },
                                  routeOverrides: nextRoutes,
                                  slotCardIds: nextRefs,
                                };
                              });
                              setSlotProbes((prev) => {
                                const next = { ...prev };
                                for (const sid of stageIds) delete next[sid];
                                return next;
                              });
                            }}
                          >
                            一键跟随主模型
                          </button>
                        </div>
                      ) : null
                    }
                    selectProps={{
                      cards: generalCards,
                      selectedCardId: primaryCardId,
                      modelValue: draft.primaryModel,
                      allowInherit: false,
                      placeholder: "输入主模型 ID，例如 deepseek-flash",
                      onSelectCard: (card) => applyCardToPrimary(card.id),
                      onChangeCustomModel: (m) => {
                        setSlotCardRef("primary", "");
                        updateDraft((p) => ({ ...p, primaryModel: m }));
                      },
                    }}
                    middleControl={
                      <StyledSelect
                        title="上下文窗口档位"
                        ariaLabel="上下文窗口档位"
                        value={draft.contextWindow}
                        options={[
                          { value: "500k", label: "500K 窗口" },
                          { value: "1m", label: "1M 窗口" },
                          { value: "model_default", label: "模型默认窗口" },
                        ]}
                        onChange={(v) => updateDraft((p) => ({ ...p, contextWindow: v as ContextWindowPreset }))}
                      />
                    }
                    drawerOpen={Boolean(expandedDrawers.primary)}
                    onToggleDrawer={() => toggleDrawer("primary")}
                    drawerProps={{
                      slot: "primary",
                      apiType: draft.apiType,
                      baseUrl: draft.baseUrl,
                      modelId: draft.primaryModel,
                      apiKeyDraft: keys.apiKey,
                      apiKeyBound: draft.apiKeyBound,
                      apiKeyMasked: draft.apiKeyMasked,
                      fetchedModels: primaryFetched,
                      connStatus: primaryConnStatus,
                      testing: isTesting("primary"),
                      fetching: isFetching("primary"),
                      onChangeApiType: (val) => {
                        setSlotCardRef("primary", "");
                        updateDraft((p) => ({ ...p, apiType: val as ApiType, fetchedModels: [], connStatus: null }));
                        patchProbe("primary", { fetchedModels: [], connStatus: null });
                      },
                      onChangeBaseUrl: (val) => {
                        setSlotCardRef("primary", "");
                        updateDraft((p) => ({ ...p, baseUrl: val, fetchedModels: [], connStatus: null }));
                        patchProbe("primary", { fetchedModels: [], connStatus: null });
                      },
                      onChangeApiKey: setApiKey,
                      onSelectModel: (m) => {
                        setSlotCardRef("primary", "");
                        updateDraft((p) => ({ ...p, primaryModel: m }));
                      },
                      onTest: () =>
                        void handleProbeSlot({
                          probeKey: "primary",
                          mode: "test",
                          apiType: draft.apiType,
                          baseUrl: draft.baseUrl,
                          modelId: draft.primaryModel,
                          apiKey: keys.apiKey,
                          cardId: primaryCardId || undefined,
                        }),
                      onFetchModels: () =>
                        void handleProbeSlot({
                          probeKey: "primary",
                          mode: "fetch",
                          apiType: draft.apiType,
                          baseUrl: draft.baseUrl,
                          modelId: draft.primaryModel,
                          apiKey: keys.apiKey,
                          cardId: primaryCardId || undefined,
                        }),
                    }}
                  />

                  {renderRouteSlotRow({
                    slot: "chat",
                    title: "对话子代理（前置讨论）",
                    subtitle: "推荐强度：medium",
                    modelValue: draft.chatSubagentModel,
                    placeholder: "输入对话子代理模型 ID",
                    effortValue: draft.chatSubagentEffort,
                    onChangeEffort: (next) => updateDraft((p) => ({ ...p, chatSubagentEffort: next })),
                    matchCardWhenEmpty: true,
                    highlightCustomWithCard: true,
                  })}
                </>
              )}

              {(!panel || panel === "stages") && (
                <>
                  {!panel && <div className="settings-group-sep">分阶段模型与思考强度（U1–U5）</div>}
                  {STAGES.map((s) =>
                    renderRouteSlotRow({
                      slot: s.id,
                      title: `${s.num} ${s.title} (${s.id})`,
                      subtitle: `推荐强度：${recommendedUnitEfforts[s.id] || s.recEffort}`,
                      modelValue: draft.stageModels[s.id] || "",
                      placeholder: `输入阶段 ${s.id} 模型 ID`,
                      effortValue: draft.stageEfforts[s.id] || s.recEffort,
                      onChangeEffort: (next) =>
                        updateDraft((p) => ({ ...p, stageEfforts: { ...p.stageEfforts, [s.id]: next } })),
                    }),
                  )}
                </>
              )}

              {(!panel || panel === "figures") && (
                <>
                  {!panel && <div className="settings-group-sep">机理图画手与视觉审图</div>}

                  <ModelSlotRow
                    title="绘图画手（4 位共用）"
                    subtitle="默认 4 位沿用同一模型"
                    selectProps={{
                      cards: generalCards,
                      selectedCardId: artistsHeterogeneous ? "" : sharedArtist.cardId,
                      modelValue: sharedArtist.cur.modelId || "",
                      allowInherit: true,
                      inheritLabel: inheritU4Label,
                      isMixed: artistsHeterogeneous,
                      mixedLabel: "已分别指定 4 位画手",
                      placeholder: "输入 4 位画手共用模型 ID",
                      onSelectCard: (card) => applyCardToArtists(ARTIST_IDS, card.id),
                      onSelectInherit: () => applyCardToArtists(ARTIST_IDS, ""),
                      onChangeCustomModel: (m) =>
                        applyArtistsBatch(ARTIST_IDS, (cur) => ({ ...cur, modelId: m }), null),
                    }}
                    middleControl={
                      <button
                        type="button"
                        className={`btn route-toggle-btn${artistsSplitOpen || artistsHeterogeneous ? " btn-soft" : ""}`}
                        onClick={() => setArtistsSplitOpen((v) => !v)}
                      >
                        <span>{artistsSplitOpen ? "收起 4 位" : "分别配 4 位"}</span>
                        <span>{artistsSplitOpen ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
                      </button>
                    }
                    drawerOpen={Boolean(expandedDrawers.artist_shared)}
                    onToggleDrawer={() => toggleDrawer("artist_shared")}
                    drawerProps={{
                      slot: "artist_shared",
                      apiType: sharedArtist.cur.apiType || "",
                      baseUrl: sharedArtist.cur.baseUrl || "",
                      modelId: sharedArtist.cur.modelId || "",
                      apiKeyDraft: ARTIST_IDS.every((aid) => (keys.artistKeys[aid] || "") === (keys.artistKeys.artist_1 || ""))
                        ? keys.artistKeys.artist_1 || ""
                        : "",
                      apiKeyHint: "输入后同步应用到全部 4 位画手；留空则不改动各自已填的 Key",
                      apiKeyBound: sharedArtistKeyBound,
                      apiKeyMasked: sharedArtistKeyMasked,
                      fetchedModels: sharedArtistProbe.fetchedModels,
                      connStatus: sharedArtistProbe.connStatus,
                      primaryApiType: u4EffectiveApiType,
                      primaryBaseUrl: u4EffectiveBaseUrl,
                      allowInheritApi: true,
                      inheritLabel: "恢复沿用 U4",
                      testing: isTesting("artist_shared"),
                      fetching: isFetching("artist_shared"),
                      onChangeApiType: (val) =>
                        applyArtistsBatch(
                          ARTIST_IDS,
                          (cur) => ({ ...cur, apiType: (val || undefined) as ApiType | undefined, apiKeyBound: false, apiKeyMasked: "" }),
                          null,
                        ),
                      onChangeBaseUrl: (val) =>
                        applyArtistsBatch(ARTIST_IDS, (cur) => ({ ...cur, baseUrl: val, apiKeyBound: false, apiKeyMasked: "" }), null),
                      onChangeApiKey: (val) => {
                        markMutated();
                        setKeys((prev) => ({
                          ...prev,
                          artistKeys: { ...prev.artistKeys, artist_1: val, artist_2: val, artist_3: val, artist_4: val },
                        }));
                      },
                      onSelectModel: (m) =>
                        applyArtistsBatch(ARTIST_IDS, (cur) => ({ ...cur, modelId: m }), null),
                      onResetInherit: () => applyCardToArtists(ARTIST_IDS, ""),
                      onTest: () =>
                        probeArtistSlot(
                          "artist_shared",
                          "artist_1",
                          "test",
                          sharedArtist.cur,
                          sharedArtist.cardId,
                          resolveArtistProbeApiKey({
                            ...artistKeyBase,
                            artistKey: keys.artistKeys.artist_1,
                            effBaseUrl: (sharedArtist.cur.baseUrl || "").trim() || u4EffectiveBaseUrl,
                            effApiType: sharedArtist.cur.apiType || u4EffectiveApiType,
                          }),
                        ),
                      onFetchModels: () =>
                        probeArtistSlot(
                          "artist_shared",
                          "artist_1",
                          "fetch",
                          sharedArtist.cur,
                          sharedArtist.cardId,
                          resolveArtistProbeApiKey({
                            ...artistKeyBase,
                            artistKey: keys.artistKeys.artist_1,
                            effBaseUrl: (sharedArtist.cur.baseUrl || "").trim() || u4EffectiveBaseUrl,
                            effApiType: sharedArtist.cur.apiType || u4EffectiveApiType,
                          }),
                        ),
                    }}
                  >
                    {artistsSplitOpen && (
                      <div className="sub-slots-stack">
                        {artistRows.map(({ aid, cur, cardId, apiKeyBound, apiKeyMasked }, idx) => {
                          const probe = slotProbes[aid] || { fetchedModels: [], connStatus: null };
                          return (
                            <ModelSlotRow
                              key={aid}
                              compact
                              title={`画手 ${idx + 1}`}
                              subtitle="独立覆盖（可选）"
                              selectProps={{
                                cards: generalCards,
                                selectedCardId: cardId,
                                modelValue: cur.modelId || "",
                                allowInherit: true,
                                inheritLabel: inheritU4Label,
                                placeholder: `输入画手 ${idx + 1} 模型 ID`,
                                onSelectCard: (card) => applyCardToArtists([aid], card.id),
                                onSelectInherit: () => applyCardToArtists([aid], ""),
                                onChangeCustomModel: (m) => applyArtistsBatch([aid], (c) => ({ ...c, modelId: m }), null),
                              }}
                              drawerOpen={Boolean(expandedDrawers[aid])}
                              onToggleDrawer={() => toggleDrawer(aid)}
                              drawerProps={{
                                slot: aid,
                                apiType: cur.apiType || "",
                                baseUrl: cur.baseUrl || "",
                                modelId: cur.modelId || "",
                                apiKeyDraft: keys.artistKeys[aid] || "",
                                apiKeyBound,
                                apiKeyMasked,
                                fetchedModels: probe.fetchedModels,
                                connStatus: probe.connStatus,
                                primaryApiType: u4EffectiveApiType,
                                primaryBaseUrl: u4EffectiveBaseUrl,
                                allowInheritApi: true,
                                inheritLabel: "恢复沿用 U4",
                                testing: isTesting(aid),
                                fetching: isFetching(aid),
                                onChangeApiType: (val) =>
                                  applyArtistsBatch(
                                    [aid],
                                    (c) => ({ ...c, apiType: (val || undefined) as ApiType | undefined, apiKeyBound: false, apiKeyMasked: "" }),
                                    null,
                                  ),
                                onChangeBaseUrl: (val) =>
                                  applyArtistsBatch([aid], (c) => ({ ...c, baseUrl: val, apiKeyBound: false, apiKeyMasked: "" }), null),
                                onChangeApiKey: (val) => {
                                  markMutated();
                                  setKeys((prev) => ({ ...prev, artistKeys: { ...prev.artistKeys, [aid]: val } }));
                                },
                                onSelectModel: (m) => applyArtistsBatch([aid], (c) => ({ ...c, modelId: m }), null),
                                onResetInherit: () => applyCardToArtists([aid], ""),
                                onTest: () =>
                                  probeArtistSlot(
                                    aid,
                                    aid,
                                    "test",
                                    cur,
                                    cardId,
                                    resolveArtistProbeApiKey({
                                      ...artistKeyBase,
                                      artistKey: keys.artistKeys[aid],
                                      effBaseUrl: (cur.baseUrl || "").trim() || u4EffectiveBaseUrl,
                                      effApiType: cur.apiType || u4EffectiveApiType,
                                    }),
                                  ),
                                onFetchModels: () =>
                                  probeArtistSlot(
                                    aid,
                                    aid,
                                    "fetch",
                                    cur,
                                    cardId,
                                    resolveArtistProbeApiKey({
                                      ...artistKeyBase,
                                      artistKey: keys.artistKeys[aid],
                                      effBaseUrl: (cur.baseUrl || "").trim() || u4EffectiveBaseUrl,
                                      effApiType: cur.apiType || u4EffectiveApiType,
                                    }),
                                  ),
                              }}
                            />
                          );
                        })}
                      </div>
                    )}
                  </ModelSlotRow>

                  <VisionSlotsPanel
                    draft={draft}
                    keys={keys}
                    cards={generalCards}
                    inheritPrimaryLabel={inheritPrimaryLabel}
                    visionSecondaryOpen={visionSecondaryOpen}
                    setVisionSecondaryOpen={setVisionSecondaryOpen}
                    expandedDrawers={expandedDrawers}
                    toggleDrawer={toggleDrawer}
                    slotProbes={slotProbes}
                    isTesting={isTesting}
                    isFetching={isFetching}
                    handleProbeSlot={handleProbeSlot}
                    updateDraft={updateDraft}
                    setKeys={setKeys}
                    setSlotCardRef={setSlotCardRef}
                    markMutated={markMutated}
                  />
                </>
              )}
          </FormFold>
        </div>
      )}

      {(!panel || panel === "gates") && (
        <GateEffortsSection
          sectionNumber={sectionNumbers.gates}
          showResetButton={Boolean(panel)}
          collapsible={collapsible}
          collapsed={collapsedGates}
          onToggleCollapse={() => setCollapsedGates((v) => !v)}
          gateEfforts={draft.gateEfforts}
          recommendedRoleEfforts={recommendedRoleEfforts}
          onResetRecommended={() =>
            updateDraft((p) => ({ ...p, gateEfforts: resetRoles(p) }))
          }
          onChangeGateEffort={(roleKey, next) =>
            updateDraft((p) => {
              const gateEfforts = { ...p.gateEfforts };
              if (next) gateEfforts[roleKey] = next;
              else delete gateEfforts[roleKey];
              return { ...p, gateEfforts };
            })
          }
        />
      )}

      <ModelCardModal
        open={cardModalOpen}
        editingCard={editingCard}
        existingCards={modelCards}
        onClose={() => setCardModalOpen(false)}
        onSave={handleSaveCard}
      />
    </>
  );
}
