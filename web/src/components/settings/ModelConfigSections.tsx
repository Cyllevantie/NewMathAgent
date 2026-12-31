/* Shared Model Cards, Model Routing & Custom Interfaces, and Gate Efforts editor used by Settings and New Session. */

import React, { useEffect, useState } from "react";
import {
  discoverProviderModels,
  testModelConnection,
  type ModelCardSavePayload,
} from "../../api/client";
import { Icon } from "../common/Icon";
import { useStudio } from "../../state/StudioContext";
import {
  createEmptyRouteOverride,
  EFFORT_LEVELS,
  GATE_ROLES,
  IMAGE_GEN_API_TYPE_OPTIONS,
  STAGES,
} from "../../data/constants";
import type {
  ApiType,
  ConnStatusBadge,
  ContextWindowPreset,
  EffortLevel,
  ImageGenApiType,
  ModelCardItem,
  ModelSettings,
  RouteProviderOverride,
  RouteSlot,
  StageId,
} from "../../types/studio";
import { StyledSelect } from "../common/StyledSelect";
import { ModelCardModal } from "./ModelCardModal";
import { ModelCardsSection } from "./ModelCardsSection";
import { ModelRouteSelect } from "./ModelRouteSelect";
import { RouteEndpointDrawer } from "./RouteEndpointDrawer";

const ARTIST_IDS = ["artist_1", "artist_2", "artist_3", "artist_4"] as const;
type ArtistId = (typeof ARTIST_IDS)[number];

interface LocalSlotProbe {
  fetchedModels: string[];
  connStatus: ConnStatusBadge | null;
}

export interface ModelConfigDraftKeys {
  apiKey: string;
  routeApiKeys: Partial<Record<RouteSlot, string>>;
  artistKeys: Record<string, string>;
  imageGenApiKey: string;
  visionApiKey: string;
  visionSecondaryApiKey: string;
}

export function createEmptyModelConfigKeys(): ModelConfigDraftKeys {
  return {
    apiKey: "",
    routeApiKeys: {},
    artistKeys: {},
    imageGenApiKey: "",
    visionApiKey: "",
    visionSecondaryApiKey: "",
  };
}

export type ModelPanel = "cards" | "primary" | "stages" | "figures" | "gates";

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

function isFigureCard(card: ModelCardItem): boolean {
  return (
    card.cardKind === "image_gen" ||
    card.apiType === "openai-images" ||
    card.apiType === "google-gemini-image"
  );
}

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

function findMatchingCardId(
  cards: ModelCardItem[],
  explicitId: string | undefined,
  apiType: string,
  baseUrl: string,
  modelId: string,
): string {
  if (explicitId) {
    const hit = cards.find((c) => c.id === explicitId);
    if (hit && (!modelId.trim() || hit.modelId.trim() === modelId.trim())) return explicitId;
  }
  const urlNorm = baseUrl.trim().replace(/\/+$/, "").toLowerCase();
  const mid = modelId.trim();
  if (!urlNorm || !mid) return "";
  const hit = cards.find(
    (c) =>
      c.apiType === apiType &&
      c.baseUrl.trim().replace(/\/+$/, "").toLowerCase() === urlNorm &&
      c.modelId.trim() === mid,
  );
  return hit ? hit.id : "";
}

function EffortSelect({
  value,
  onChange,
  style,
}: {
  value: EffortLevel;
  onChange: (next: EffortLevel) => void;
  style?: React.CSSProperties;
}) {
  const hasCurrent = EFFORT_LEVELS.some((lv) => lv.id === value);
  const options = [
    ...(!hasCurrent && value === "enabled" ? [{ value: "enabled", label: "开启 (enabled)" }] : []),
    ...EFFORT_LEVELS.map((lv) => ({ value: lv.id, label: lv.label })),
  ];
  return (
    <StyledSelect
      value={value}
      options={options}
      onChange={(next) => onChange(next as EffortLevel)}
      ariaLabel="推理复杂度"
      style={style}
    />
  );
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
  const [testingKeys, setTestingKeys] = useState<Set<string>>(() => new Set());
  const [fetchingKeys, setFetchingKeys] = useState<Set<string>>(() => new Set());
  const setBusyKey = (kind: "test" | "fetch", key: string, on: boolean) => {
    const setter = kind === "test" ? setTestingKeys : setFetchingKeys;
    setter((prev) => {
      const next = new Set(prev);
      if (on) next.add(key);
      else next.delete(key);
      return next;
    });
  };
  const isTesting = (k: string) => testingKeys.has(k);
  const isFetching = (k: string) => fetchingKeys.has(k);
  const [slotProbes, setSlotProbes] = useState<Record<string, LocalSlotProbe>>({});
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

  const setVisionApiKey = (val: string) => {
    markMutated();
    setKeys((prev) => ({ ...prev, visionApiKey: val }));
  };

  const setVisionSecondaryApiKey = (val: string) => {
    markMutated();
    setKeys((prev) => ({ ...prev, visionSecondaryApiKey: val }));
  };

  const setImageGenApiKey = (val: string) => {
    markMutated();
    setKeys((prev) => ({ ...prev, imageGenApiKey: val }));
  };

  const generalCards = modelCards.filter((c) => !isFigureCard(c));
  const figureCards = modelCards.filter((c) => isFigureCard(c));

  const inheritPrimaryLabel = `沿用主模型（${draft.primaryModel || fallbackPrimaryModel}）`;
  const u4EffectiveModel = draft.stageModels.U4 || draft.primaryModel || fallbackPrimaryModel;
  const u4EffectiveBaseUrl = draft.routeOverrides?.U4?.baseUrl || draft.baseUrl;
  const u4EffectiveApiType = draft.routeOverrides?.U4?.apiType || draft.apiType;
  const inheritU4Label = `沿用阶段 U4（${u4EffectiveModel}）`;

  const toggleDrawer = (key: string) => {
    setExpandedDrawers((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const patchProbe = (key: string, patch: Partial<LocalSlotProbe>) => {
    setSlotProbes((prev) => ({
      ...prev,
      [key]: {
        fetchedModels: prev[key]?.fetchedModels || [],
        connStatus: prev[key]?.connStatus || null,
        ...patch,
      },
    }));
  };

  const updateRouteDraft = (slot: RouteSlot, patch: Partial<RouteProviderOverride>) => {
    updateDraft((prev) => ({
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

  const setSlotCardRef = (slot: string, cardId: string) => {
    updateDraft((prev) => {
      const nextRefs = { ...(prev.slotCardIds || {}) };
      if (cardId) nextRefs[slot] = cardId;
      else delete nextRefs[slot];
      return { ...prev, slotCardIds: nextRefs };
    });
  };

  const applyCardToPrimary = (val: string) => {
    const card = generalCards.find((c) => c.id === val);
    if (!card) return;
    setKeys((prev) => ({ ...prev, apiKey: "" }));
    updateDraft((prev) => ({
      ...prev,
      apiType: card.apiType as ApiType,
      baseUrl: card.baseUrl,
      primaryModel: card.modelId,
      contextWindow: card.contextWindowPreset || prev.contextWindow,
      apiKeyBound: card.apiKeyBound,
      apiKeyMasked: card.apiKeyMasked,
      fetchedModels: card.fetchedModels || [],
      connStatus: null,
      slotCardIds: { ...(prev.slotCardIds || {}), primary: card.id },
    }));
    patchProbe("primary", { fetchedModels: card.fetchedModels || [], connStatus: null });
  };

  const applyCardToRouteSlot = (slot: RouteSlot, val: string) => {
    if (!val) {
      setKeys((prev) => ({ ...prev, routeApiKeys: { ...prev.routeApiKeys, [slot]: "" } }));
      updateDraft((prev) => {
        const nextRefs = { ...(prev.slotCardIds || {}) };
        delete nextRefs[slot];
        const nextRoutes = {
          ...prev.routeOverrides,
          [slot]: createEmptyRouteOverride(),
        };
        if (slot === "chat") {
          return { ...prev, chatSubagentModel: "", routeOverrides: nextRoutes, slotCardIds: nextRefs };
        }
        return {
          ...prev,
          stageModels: { ...prev.stageModels, [slot]: "" },
          routeOverrides: nextRoutes,
          slotCardIds: nextRefs,
        };
      });
      patchProbe(slot, { fetchedModels: [], connStatus: null });
      return;
    }
    const card = generalCards.find((c) => c.id === val);
    if (!card) return;
    setKeys((prev) => ({ ...prev, routeApiKeys: { ...prev.routeApiKeys, [slot]: "" } }));
    updateDraft((prev) => {
      const pNorm = prev.baseUrl.trim().replace(/\/+$/, "").toLowerCase();
      const cNorm = card.baseUrl.trim().replace(/\/+$/, "").toLowerCase();
      const distinct = cNorm !== pNorm || card.apiType !== prev.apiType;
      const nextOv: RouteProviderOverride = {
        apiType: distinct ? (card.apiType as ApiType) : "",
        baseUrl: distinct ? card.baseUrl : "",
        apiKeyMasked: card.apiKeyMasked,
        apiKeyBound: card.apiKeyBound,
        usesCustomEndpoint: distinct,
        fetchedModels: card.fetchedModels || [],
        connStatus: null,
      };
      const nextRefs = { ...(prev.slotCardIds || {}), [slot]: card.id };
      if (slot === "chat") {
        return {
          ...prev,
          chatSubagentModel: card.modelId,
          routeOverrides: { ...prev.routeOverrides, chat: nextOv },
          slotCardIds: nextRefs,
        };
      }
      return {
        ...prev,
        stageModels: { ...prev.stageModels, [slot]: card.modelId },
        routeOverrides: { ...prev.routeOverrides, [slot]: nextOv },
        slotCardIds: nextRefs,
      };
    });
    patchProbe(slot, { fetchedModels: card.fetchedModels || [], connStatus: null });
  };

  const applyArtistsBatch = (
    targets: readonly ArtistId[],
    updater: (cur: { modelId: string; baseUrl?: string; apiType?: ApiType }) => {
      modelId: string;
      baseUrl?: string;
      apiType?: ApiType;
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
    updateDraft((prev) => {
      const nextArtists = { ...(prev.figureArtistModels || {}) };
      const nextRefs = { ...(prev.slotCardIds || {}) };
      for (const aid of targets) {
        const cur = nextArtists[aid] || { modelId: "", baseUrl: "" };
        const updated = updater(cur);
        if (!updated) delete nextArtists[aid];
        else nextArtists[aid] = updated;
        if (cardId === null) delete nextRefs[aid];
        else if (cardId) nextRefs[aid] = cardId;
      }
      return { ...prev, figureArtistModels: nextArtists, slotCardIds: nextRefs };
    });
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
      () => ({ modelId: card.modelId, baseUrl: card.baseUrl, apiType: card.apiType as ApiType }),
      card.id,
      null,
    );
  };

  const applyCardToVisionPrimary = (val: string) => {
    setKeys((prev) => ({ ...prev, visionApiKey: "" }));
    if (!val) {
      updateDraft((prev) => {
        const nextRefs = { ...(prev.slotCardIds || {}) };
        delete nextRefs.vision;
        return {
          ...prev,
          visionPrimary: {
            enabled: true,
            usePrimaryProvider: true,
            apiType: "",
            baseUrl: "",
            modelId: "",
          },
          slotCardIds: nextRefs,
        };
      });
      return;
    }
    const card = generalCards.find((c) => c.id === val);
    if (!card) return;
    updateDraft((prev) => ({
      ...prev,
      visionPrimary: {
        enabled: true,
        usePrimaryProvider: false,
        apiType: card.apiType,
        baseUrl: card.baseUrl,
        modelId: card.modelId,
      },
      slotCardIds: { ...(prev.slotCardIds || {}), vision: card.id },
    }));
  };

  const applyCardToVisionSecondary = (val: string) => {
    setKeys((prev) => ({ ...prev, visionSecondaryApiKey: "" }));
    if (!val) {
      updateDraft((prev) => {
        const nextRefs = { ...(prev.slotCardIds || {}) };
        delete nextRefs.visionSecondary;
        return {
          ...prev,
          visionSecondary: { apiType: "", baseUrl: "", modelId: "" },
          slotCardIds: nextRefs,
        };
      });
      return;
    }
    const card = generalCards.find((c) => c.id === val);
    if (!card) return;
    updateDraft((prev) => ({
      ...prev,
      visionSecondary: {
        apiType: card.apiType,
        baseUrl: card.baseUrl,
        modelId: card.modelId,
      },
      slotCardIds: { ...(prev.slotCardIds || {}), visionSecondary: card.id },
    }));
  };

  const applyCardToImageGen = (val: string) => {
    setKeys((prev) => ({ ...prev, imageGenApiKey: "" }));
    if (!val) {
      updateDraft((prev) => {
        const nextRefs = { ...(prev.slotCardIds || {}) };
        delete nextRefs.imageGen;
        return {
          ...prev,
          imageGen: {
            enabled: false,
            apiType: prev.imageGen?.apiType || "openai-images",
            baseUrl: prev.imageGen?.baseUrl || "",
            modelId: prev.imageGen?.modelId || "",
          },
          slotCardIds: nextRefs,
        };
      });
      return;
    }
    const card = figureCards.find((c) => c.id === val);
    if (!card) return;
    updateDraft((prev) => ({
      ...prev,
      imageGen: {
        enabled: true,
        apiType: (card.apiType === "google-gemini-image" ? "google-gemini-image" : "openai-images") as ImageGenApiType,
        baseUrl: card.baseUrl,
        modelId: card.modelId,
      },
      slotCardIds: { ...(prev.slotCardIds || {}), imageGen: card.id },
    }));
  };

  const handleProbeSlot = async (params: {
    probeKey: string;
    mode: "test" | "fetch";
    apiType: ApiType | ImageGenApiType;
    baseUrl: string;
    modelId: string;
    apiKey?: string;
    routeSlot?: string;
    cardId?: string;
  }) => {
    const url = params.baseUrl.trim();
    if (!url) {
      patchProbe(params.probeKey, { connStatus: { cls: "badge-yellow", text: "请先填写请求地址" } });
      showToast?.("请先填写请求地址 (Base URL)");
      return;
    }
    if (params.mode === "test") setBusyKey("test", params.probeKey, true);
    else setBusyKey("fetch", params.probeKey, true);
    const t0 = performance.now();
    try {
      if (params.mode === "fetch") {
        const res = await discoverProviderModels({
          baseUrl: url,
          apiType: params.apiType,
          apiKey: params.apiKey,
          routeSlot: params.routeSlot,
          projectId,
          cardId: params.cardId,
        });
        if (res.ok && res.models.length > 0) {
          const uniq = Array.from(new Set(res.models));
          patchProbe(params.probeKey, {
            fetchedModels: uniq,
            connStatus: { cls: "badge-green", text: `获取 ${uniq.length} 个模型` },
          });
          showToast?.(`已从接口获取 ${uniq.length} 个模型`);
        } else {
          const msg = res.error || "接口未返回可用模型";
          patchProbe(params.probeKey, {
            fetchedModels: [],
            connStatus: { cls: "badge-yellow", text: msg },
          });
          showToast?.(msg);
        }
      } else {
        if (!params.modelId.trim()) {
          patchProbe(params.probeKey, { connStatus: { cls: "badge-yellow", text: "请先选择或填写模型 ID" } });
          showToast?.("请先选择或填写模型 ID");
          setBusyKey("test", params.probeKey, false);
          return;
        }
        const res = await testModelConnection({
          baseUrl: url,
          apiType: params.apiType,
          modelId: params.modelId.trim(),
          apiKey: params.apiKey,
          routeSlot: params.routeSlot,
          projectId,
          cardId: params.cardId,
        });
        const ms = Math.max(15, Math.round(performance.now() - t0));
        if (res.ok) {
          const dim = res.width && res.height ? `${res.width}×${res.height} · ` : "";
          patchProbe(params.probeKey, {
            connStatus: { cls: "badge-green", text: `连通正常 (${dim}${ms}ms)` },
          });
          showToast?.(`接口连通正常（${ms}ms）`);
        } else {
          const msg = res.error || "连通测试失败";
          patchProbe(params.probeKey, {
            connStatus: { cls: "badge-yellow", text: msg },
          });
          showToast?.(msg);
        }
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "请求接口失败";
      patchProbe(params.probeKey, {
        connStatus: { cls: "badge-yellow", text: msg },
      });
      showToast?.(msg);
    } finally {
      if (params.mode === "test") setBusyKey("test", params.probeKey, false);
      else setBusyKey("fetch", params.probeKey, false);
    }
  };

  const handleSaveCard = async (payload: ModelCardSavePayload, editingId?: string) => {
    if (editingId) {
      await updateModelCard(editingId, payload);
    } else {
      await createModelCard(payload);
    }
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
          markMutated();
          setDraft((prev) => {
            const nextRefs = { ...(prev.slotCardIds || {}) };
            for (const [slot, cid] of Object.entries(nextRefs)) {
              if (cid === card.id) delete nextRefs[slot];
            }
            return { ...prev, slotCardIds: nextRefs };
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

  const chatOv = draft.routeOverrides?.chat || createEmptyRouteOverride();
  const chatCustom = isSlotCustomized(chatOv, keys.routeApiKeys.chat, draft.apiType, draft.baseUrl);
  const chatCardId = findMatchingCardId(
    generalCards,
    draft.slotCardIds?.chat,
    chatOv.apiType || draft.apiType,
    chatOv.baseUrl || draft.baseUrl,
    draft.chatSubagentModel,
  );
  const chatProbe = slotProbes.chat;
  const chatFetched = chatProbe ? chatProbe.fetchedModels : chatOv.fetchedModels;
  const chatConnStatus = chatProbe ? chatProbe.connStatus : chatOv.connStatus;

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
    return { aid, cur, cardId };
  });
  const artistFingerprints = new Set(
    artistRows.map((r) => `${r.cardId}|${r.cur.apiType || ""}|${r.cur.baseUrl || ""}|${r.cur.modelId || ""}`),
  );
  const artistsHeterogeneous = artistFingerprints.size > 1;
  const sharedArtist = artistRows[0];
  const sharedArtistProbe = slotProbes.artist_shared || { fetchedModels: [], connStatus: null };

  const visionPrimaryUsePrimary = draft.visionPrimary?.usePrimaryProvider !== false;
  const visionPrimaryCardId = visionPrimaryUsePrimary
    ? ""
    : findMatchingCardId(
        generalCards,
        draft.slotCardIds?.vision,
        draft.visionPrimary?.apiType || "openai-chat-completions",
        draft.visionPrimary?.baseUrl || "",
        draft.visionPrimary?.modelId || "",
      );
  const visionPrimaryProbe = slotProbes.vision || { fetchedModels: [], connStatus: null };

  const visionSecondaryCardId = findMatchingCardId(
    generalCards,
    draft.slotCardIds?.visionSecondary,
    draft.visionSecondary?.apiType || "openai-chat-completions",
    draft.visionSecondary?.baseUrl || "",
    draft.visionSecondary?.modelId || "",
  );
  const visionSecondaryProbe = slotProbes.visionSecondary || { fetchedModels: [], connStatus: null };

  const imageGenEnabled = Boolean(draft.imageGen?.enabled);
  const imageGenCardId = imageGenEnabled
    ? findMatchingCardId(
        figureCards,
        draft.slotCardIds?.imageGen,
        draft.imageGen?.apiType || "openai-images",
        draft.imageGen?.baseUrl || "",
        draft.imageGen?.modelId || "",
      )
    : "";
  const imageGenProbe = slotProbes.imageGen || { fetchedModels: [], connStatus: null };

  return (
    <>
      {/* Reusable Model Cards Library (distinguishes General vs Figure/ImageGen) */}
      {(!panel || panel === "cards") && <ModelCardsSection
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
      />}

      {/* Merged Model Routing & Custom Interfaces (Primary + Chat + U1-U5 + Artists + Vision + ImageGen) */}
      {(!panel || ["primary", "stages", "figures"].includes(panel)) && (
      <div className={panel ? "settings-model-rows" : "card"} style={{ display: "flex", flexDirection: "column", gap: 9 }}>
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
                  ...(!panel ? {
                    chatSubagentEffort: "medium" as const,
                    gateEfforts: { ...p.gateEfforts, ...recommendedRoleEfforts },
                  } : {}),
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
                <Icon name={collapsedRouting ? "chevron-down" : "chevron-up"} size={11} />
              </button>
            )}
          </div>
        </div>

        )}
        {!(collapsible && collapsedRouting) && (<>
        {(!panel || panel === "primary") && <>
        {/* Primary model row */}
        <div className="stage-cfg-card">
          <div className="stage-cfg-row">
            <div>
              <strong style={{ fontSize: 13 }}>默认主模型</strong>
              <div className="muted" style={{ fontSize: 11 }}>
                未单独指定的阶段沿用它
              </div>
              {(() => {
                const pinned = Object.entries(draft.stageModels || {})
                  .filter(([, m]) => m && m !== draft.primaryModel)
                  .map(([k, m]) => `${k}(${String(m).split("/").pop()})`);
                if (!pinned.length) return null;
                return (
                  <div className="muted" style={{ fontSize: 10.5, marginTop: 3, color: "var(--brand, #2563eb)" }}>
                    仍独立锁定：{pinned.join("、")}
                    <button
                      type="button"
                      className="btn btn-ghost btn-xs"
                      style={{ marginLeft: 6, padding: "0 5px", fontSize: 10.5 }}
                      title="清除这些阶段的独立模型覆盖，让 U1–U5 全部跟随默认主模型"
                      onClick={() => {
                        const nextRefs = { ...(draft.slotCardIds || {}) };
                        for (const k of Object.keys(draft.stageModels || {}) as StageId[]) {
                          if (draft.stageModels[k]) delete nextRefs[k];
                        }
                        updateDraft((prev) => ({
                          ...prev,
                          stageModels: { U1: "", U2: "", U3: "", U4: "", U5: "" },
                          slotCardIds: nextRefs,
                        }));
                      }}
                    >
                      一键跟随主模型
                    </button>
                  </div>
                );
              })()}
            </div>
            <ModelRouteSelect
              cards={generalCards}
              selectedCardId={primaryCardId}
              modelValue={draft.primaryModel}
              allowInherit={false}
              placeholder="输入主模型 ID，例如 deepseek-flash"
              onSelectCard={(card) => applyCardToPrimary(card.id)}
              onChangeCustomModel={(m) => {
                setSlotCardRef("primary", "");
                updateDraft((p) => ({ ...p, primaryModel: m }));
              }}
            />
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
            <button
              type="button"
              className={`btn route-toggle-btn${expandedDrawers.primary ? " btn-soft" : ""}`}
              onClick={() => toggleDrawer("primary")}
            >
              <span>自定义接口</span>
              <span>{expandedDrawers.primary ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
            </button>
          </div>
          {expandedDrawers.primary && (
            <RouteEndpointDrawer
              slot="primary"
              apiType={draft.apiType}
              baseUrl={draft.baseUrl}
              modelId={draft.primaryModel}
              apiKeyDraft={keys.apiKey}
              apiKeyBound={draft.apiKeyBound}
              apiKeyMasked={draft.apiKeyMasked}
              fetchedModels={primaryFetched}
              connStatus={primaryConnStatus}
              testing={isTesting("primary")}
              fetching={isFetching("primary")}
              onChangeApiType={(val) => {
                setSlotCardRef("primary", "");
                updateDraft((p) => ({ ...p, apiType: val as ApiType, fetchedModels: [], connStatus: null }));
                patchProbe("primary", { fetchedModels: [], connStatus: null });
              }}
              onChangeBaseUrl={(val) => {
                setSlotCardRef("primary", "");
                updateDraft((p) => ({ ...p, baseUrl: val, fetchedModels: [], connStatus: null }));
                patchProbe("primary", { fetchedModels: [], connStatus: null });
              }}
              onChangeApiKey={setApiKey}
              onSelectModel={(m) => {
                setSlotCardRef("primary", "");
                updateDraft((p) => ({ ...p, primaryModel: m }));
              }}
              onTest={() =>
                void handleProbeSlot({
                  probeKey: "primary",
                  mode: "test",
                  apiType: draft.apiType,
                  baseUrl: draft.baseUrl,
                  modelId: draft.primaryModel || fallbackPrimaryModel,
                  apiKey: keys.apiKey,
                  cardId: primaryCardId || undefined,
                })
              }
              onFetchModels={() =>
                void handleProbeSlot({
                  probeKey: "primary",
                  mode: "fetch",
                  apiType: draft.apiType,
                  baseUrl: draft.baseUrl,
                  modelId: draft.primaryModel,
                  apiKey: keys.apiKey,
                  cardId: primaryCardId || undefined,
                })
              }
            />
          )}
        </div>

        {/* Chat subagent row */}
        <div className="stage-cfg-card">
          <div className="stage-cfg-row">
            <div>
              <strong style={{ fontSize: 13 }}>对话子代理（前置讨论）</strong>
              <div className="muted" style={{ fontSize: 11 }}>
                推荐强度：medium
              </div>
            </div>
            <ModelRouteSelect
              cards={generalCards}
              selectedCardId={chatCardId}
              modelValue={draft.chatSubagentModel}
              allowInherit
              inheritLabel={inheritPrimaryLabel}
              placeholder="输入对话子代理模型 ID"
              onSelectCard={(card) => applyCardToRouteSlot("chat", card.id)}
              onSelectInherit={() => applyCardToRouteSlot("chat", "")}
              onChangeCustomModel={(m) => {
                setSlotCardRef("chat", "");
                updateDraft((p) => ({ ...p, chatSubagentModel: m }));
              }}
            />
            <EffortSelect
              value={draft.chatSubagentEffort}
              onChange={(next) => updateDraft((p) => ({ ...p, chatSubagentEffort: next }))}
            />
            <button
              type="button"
              className={`btn route-toggle-btn${chatCustom || expandedDrawers.chat ? " btn-soft" : ""}`}
              onClick={() => toggleDrawer("chat")}
            >
              <span>{chatCustom && !chatCardId ? "自定义接口 " : "自定义接口"}</span>
              <span>{expandedDrawers.chat ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
            </button>
          </div>
          {expandedDrawers.chat && (
            <RouteEndpointDrawer
              slot="chat"
              apiType={chatOv.apiType}
              baseUrl={chatOv.baseUrl}
              modelId={draft.chatSubagentModel}
              apiKeyDraft={keys.routeApiKeys.chat || ""}
              apiKeyBound={chatOv.apiKeyBound}
              apiKeyMasked={chatOv.apiKeyMasked}
              fetchedModels={chatFetched}
              connStatus={chatConnStatus}
              primaryApiType={draft.apiType}
              primaryBaseUrl={draft.baseUrl}
              allowInheritApi
              inheritLabel="恢复沿用主模型"
              testing={isTesting("chat")}
              fetching={isFetching("chat")}
              onChangeApiType={(val) => {
                setSlotCardRef("chat", "");
                updateRouteDraft("chat", { apiType: val as ApiType | "", fetchedModels: [], connStatus: null });
                patchProbe("chat", { fetchedModels: [], connStatus: null });
              }}
              onChangeBaseUrl={(val) => {
                setSlotCardRef("chat", "");
                updateRouteDraft("chat", { baseUrl: val, fetchedModels: [], connStatus: null });
                patchProbe("chat", { fetchedModels: [], connStatus: null });
              }}
              onChangeApiKey={(val) => setRouteApiKey("chat", val)}
              onSelectModel={(m) => {
                setSlotCardRef("chat", "");
                updateDraft((p) => ({ ...p, chatSubagentModel: m }));
              }}
              onResetInherit={() => applyCardToRouteSlot("chat", "")}
              onTest={() => {
                const effBase = chatOv.baseUrl.trim() || draft.baseUrl;
                const effApi = chatOv.apiType || draft.apiType;
                const effKey =
                  (keys.routeApiKeys.chat || "").trim() ||
                  (effBase === draft.baseUrl && effApi === draft.apiType ? keys.apiKey : "");
                void handleProbeSlot({
                  probeKey: "chat",
                  mode: "test",
                  apiType: effApi,
                  baseUrl: effBase,
                  modelId: draft.chatSubagentModel.trim() || draft.primaryModel || fallbackPrimaryModel,
                  apiKey: effKey,
                  routeSlot: "chat",
                  cardId: chatCardId || undefined,
                });
              }}
              onFetchModels={() => {
                const effBase = chatOv.baseUrl.trim() || draft.baseUrl;
                const effApi = chatOv.apiType || draft.apiType;
                const effKey =
                  (keys.routeApiKeys.chat || "").trim() ||
                  (effBase === draft.baseUrl && effApi === draft.apiType ? keys.apiKey : "");
                void handleProbeSlot({
                  probeKey: "chat",
                  mode: "fetch",
                  apiType: effApi,
                  baseUrl: effBase,
                  modelId: draft.chatSubagentModel,
                  apiKey: effKey,
                  routeSlot: "chat",
                  cardId: chatCardId || undefined,
                });
              }}
            />
          )}
        </div>

        </>}
        {(!panel || panel === "stages") && <>
        {!panel && <div className="settings-group-sep">分阶段模型与思考强度（U1–U5）</div>}

        {/* U1..U5 stage rows */}
        {STAGES.map((s) => {
          const ov = draft.routeOverrides?.[s.id] || createEmptyRouteOverride();
          const customized = isSlotCustomized(ov, keys.routeApiKeys[s.id], draft.apiType, draft.baseUrl);
          const stageModel = draft.stageModels[s.id] || "";
          const stageCardId =
            stageModel || ov.baseUrl
              ? findMatchingCardId(
                  generalCards,
                  draft.slotCardIds?.[s.id],
                  ov.apiType || draft.apiType,
                  ov.baseUrl || draft.baseUrl,
                  stageModel || draft.primaryModel,
                )
              : "";
          const stgProbe = slotProbes[s.id];
          const stgFetched = stgProbe ? stgProbe.fetchedModels : ov.fetchedModels;
          const stgConnStatus = stgProbe ? stgProbe.connStatus : ov.connStatus;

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
                </div>
                <ModelRouteSelect
                  cards={generalCards}
                  selectedCardId={stageCardId}
                  modelValue={stageModel}
                  allowInherit
                  inheritLabel={inheritPrimaryLabel}
                  placeholder={`输入阶段 ${s.id} 模型 ID`}
                  onSelectCard={(card) => applyCardToRouteSlot(s.id, card.id)}
                  onSelectInherit={() => applyCardToRouteSlot(s.id, "")}
                  onChangeCustomModel={(m) => {
                    setSlotCardRef(s.id, "");
                    updateDraft((p) => ({ ...p, stageModels: { ...p.stageModels, [s.id]: m } }));
                  }}
                />
                <EffortSelect
                  value={draft.stageEfforts[s.id] || s.recEffort}
                  onChange={(next) =>
                    updateDraft((p) => ({
                      ...p,
                      stageEfforts: { ...p.stageEfforts, [s.id]: next },
                    }))
                  }
                />
                <button
                  type="button"
                  className={`btn route-toggle-btn${(customized && !stageCardId) || expandedDrawers[s.id] ? " btn-soft" : ""}`}
                  onClick={() => toggleDrawer(s.id)}
                >
                  <span>{customized && !stageCardId ? "自定义接口 " : "自定义接口"}</span>
                  <span>{expandedDrawers[s.id] ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
                </button>
              </div>
              {expandedDrawers[s.id] && (
                <RouteEndpointDrawer
                  slot={s.id}
                  apiType={ov.apiType}
                  baseUrl={ov.baseUrl}
                  modelId={stageModel}
                  apiKeyDraft={keys.routeApiKeys[s.id] || ""}
                  apiKeyBound={ov.apiKeyBound}
                  apiKeyMasked={ov.apiKeyMasked}
                  fetchedModels={stgFetched}
                  connStatus={stgConnStatus}
                  primaryApiType={draft.apiType}
                  primaryBaseUrl={draft.baseUrl}
                  allowInheritApi
                  inheritLabel="恢复沿用主模型"
                  testing={isTesting(s.id)}
                  fetching={isFetching(s.id)}
                  onChangeApiType={(val) => {
                    setSlotCardRef(s.id, "");
                    updateRouteDraft(s.id, { apiType: val as ApiType | "", fetchedModels: [], connStatus: null });
                    patchProbe(s.id, { fetchedModels: [], connStatus: null });
                  }}
                  onChangeBaseUrl={(val) => {
                    setSlotCardRef(s.id, "");
                    updateRouteDraft(s.id, { baseUrl: val, fetchedModels: [], connStatus: null });
                    patchProbe(s.id, { fetchedModels: [], connStatus: null });
                  }}
                  onChangeApiKey={(val) => setRouteApiKey(s.id, val)}
                  onSelectModel={(m) => {
                    setSlotCardRef(s.id, "");
                    updateDraft((p) => ({ ...p, stageModels: { ...p.stageModels, [s.id]: m } }));
                  }}
                  onResetInherit={() => applyCardToRouteSlot(s.id, "")}
                  onTest={() => {
                    const effBase = ov.baseUrl.trim() || draft.baseUrl;
                    const effApi = ov.apiType || draft.apiType;
                    const effKey =
                      (keys.routeApiKeys[s.id] || "").trim() ||
                      (effBase === draft.baseUrl && effApi === draft.apiType ? keys.apiKey : "");
                    void handleProbeSlot({
                      probeKey: s.id,
                      mode: "test",
                      apiType: effApi,
                      baseUrl: effBase,
                      modelId: stageModel.trim() || draft.primaryModel || fallbackPrimaryModel,
                      apiKey: effKey,
                      routeSlot: s.id,
                      cardId: stageCardId || undefined,
                    });
                  }}
                  onFetchModels={() => {
                    const effBase = ov.baseUrl.trim() || draft.baseUrl;
                    const effApi = ov.apiType || draft.apiType;
                    const effKey =
                      (keys.routeApiKeys[s.id] || "").trim() ||
                      (effBase === draft.baseUrl && effApi === draft.apiType ? keys.apiKey : "");
                    void handleProbeSlot({
                      probeKey: s.id,
                      mode: "fetch",
                      apiType: effApi,
                      baseUrl: effBase,
                      modelId: stageModel,
                      apiKey: effKey,
                      routeSlot: s.id,
                      cardId: stageCardId || undefined,
                    });
                  }}
                />
              )}
            </div>
          );
        })}

        </>}
        {(!panel || panel === "figures") && <>
        {!panel && <div className="settings-group-sep">绘图画手、视觉审图与 AI 生图</div>}

        {/* Shared Figure Artists Row */}
        <div className="stage-cfg-card">
          <div className="stage-cfg-row">
            <div>
              <strong style={{ fontSize: 13 }}>绘图画手（4 位共用）</strong>
              <div className="muted" style={{ fontSize: 11 }}>
                默认 4 位沿用同一模型
              </div>
            </div>
            <ModelRouteSelect
              cards={generalCards}
              selectedCardId={artistsHeterogeneous ? "" : sharedArtist.cardId}
              modelValue={artistsHeterogeneous ? "" : sharedArtist.cur.modelId || ""}
              allowInherit
              inheritLabel={inheritU4Label}
              isMixed={artistsHeterogeneous}
              mixedLabel="已分别指定 4 位画手"
              placeholder="输入 4 位画手共用模型 ID"
              onSelectCard={(card) => applyCardToArtists(ARTIST_IDS, card.id)}
              onSelectInherit={() => applyCardToArtists(ARTIST_IDS, "")}
              onChangeCustomModel={(m) =>
                applyArtistsBatch(ARTIST_IDS, (cur) => ({ ...cur, modelId: m }), null)
              }
            />
            <button
              type="button"
              className={`btn route-toggle-btn${artistsSplitOpen || artistsHeterogeneous ? " btn-soft" : ""}`}
              onClick={() => setArtistsSplitOpen((v) => !v)}
            >
              <span>{artistsSplitOpen ? "收起 4 位" : "分别配 4 位"}</span>
              <span>{artistsSplitOpen ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
            </button>
            <button
              type="button"
              className={`btn route-toggle-btn${expandedDrawers.artist_shared ? " btn-soft" : ""}`}
              onClick={() => toggleDrawer("artist_shared")}
            >
              <span>自定义接口</span>
              <span>{expandedDrawers.artist_shared ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
            </button>
          </div>

          {expandedDrawers.artist_shared && (
            <RouteEndpointDrawer
              slot="artist_shared"
              apiType={sharedArtist.cur.apiType || ""}
              baseUrl={sharedArtist.cur.baseUrl || ""}
              modelId={sharedArtist.cur.modelId || ""}
              apiKeyDraft={
                ARTIST_IDS.every((aid) => (keys.artistKeys[aid] || "") === (keys.artistKeys.artist_1 || ""))
                  ? keys.artistKeys.artist_1 || ""
                  : ""
              }
              apiKeyHint="输入后同步应用到全部 4 位画手；留空则不改动各自已填的 Key"
              fetchedModels={sharedArtistProbe.fetchedModels}
              connStatus={sharedArtistProbe.connStatus}
              primaryApiType={u4EffectiveApiType}
              primaryBaseUrl={u4EffectiveBaseUrl}
              allowInheritApi
              inheritLabel="恢复沿用 U4"
              testing={isTesting("artist_shared")}
              fetching={isFetching("artist_shared")}
              onChangeApiType={(val) =>
                applyArtistsBatch(
                  ARTIST_IDS,
                  (cur) => ({ ...cur, apiType: (val || undefined) as ApiType | undefined }),
                  null,
                )
              }
              onChangeBaseUrl={(val) =>
                applyArtistsBatch(ARTIST_IDS, (cur) => ({ ...cur, baseUrl: val }), null)
              }
              onChangeApiKey={(val) => {
                markMutated();
                setKeys((prev) => ({
                  ...prev,
                  artistKeys: {
                    ...prev.artistKeys,
                    artist_1: val,
                    artist_2: val,
                    artist_3: val,
                    artist_4: val,
                  },
                }));
              }}
              onSelectModel={(m) =>
                applyArtistsBatch(ARTIST_IDS, (cur) => ({ ...cur, modelId: m }), null)
              }
              onResetInherit={() => applyCardToArtists(ARTIST_IDS, "")}
              onTest={() =>
                void handleProbeSlot({
                  probeKey: "artist_shared",
                  mode: "test",
                  apiType: (sharedArtist.cur.apiType || u4EffectiveApiType) as ApiType,
                  baseUrl: sharedArtist.cur.baseUrl || u4EffectiveBaseUrl,
                  modelId: sharedArtist.cur.modelId || u4EffectiveModel,
                  apiKey: keys.artistKeys.artist_1 || keys.routeApiKeys.U4 || keys.apiKey,
                  routeSlot: "artist_1",
                  cardId: sharedArtist.cardId || undefined,
                })
              }
              onFetchModels={() =>
                void handleProbeSlot({
                  probeKey: "artist_shared",
                  mode: "fetch",
                  apiType: (sharedArtist.cur.apiType || u4EffectiveApiType) as ApiType,
                  baseUrl: sharedArtist.cur.baseUrl || u4EffectiveBaseUrl,
                  modelId: sharedArtist.cur.modelId || u4EffectiveModel,
                  apiKey: keys.artistKeys.artist_1 || keys.routeApiKeys.U4 || keys.apiKey,
                  routeSlot: "artist_1",
                  cardId: sharedArtist.cardId || undefined,
                })
              }
            />
          )}

          {artistsSplitOpen && (
            <div className="sub-slots-stack">
              {artistRows.map(({ aid, cur, cardId }, idx) => {
                const probe = slotProbes[aid] || { fetchedModels: [], connStatus: null };
                return (
                  <div key={aid} className="stage-cfg-card">
                    <div className="stage-cfg-row" style={{ gridTemplateColumns: "136px 1fr 138px" }}>
                      <div>
                        <strong style={{ fontSize: 12.5 }}>画手 {idx + 1}</strong>
                        <div className="muted" style={{ fontSize: 10.5 }}>
                          独立覆盖（可选）
                        </div>
                      </div>
                      <ModelRouteSelect
                        cards={generalCards}
                        selectedCardId={cardId}
                        modelValue={cur.modelId || ""}
                        allowInherit
                        inheritLabel={inheritU4Label}
                        placeholder={`输入画手 ${idx + 1} 模型 ID`}
                        onSelectCard={(card) => applyCardToArtists([aid], card.id)}
                        onSelectInherit={() => applyCardToArtists([aid], "")}
                        onChangeCustomModel={(m) =>
                          applyArtistsBatch([aid], (c) => ({ ...c, modelId: m }), null)
                        }
                      />
                      <button
                        type="button"
                        className={`btn route-toggle-btn${expandedDrawers[aid] ? " btn-soft" : ""}`}
                        onClick={() => toggleDrawer(aid)}
                      >
                        <span>自定义接口</span>
                        <span>{expandedDrawers[aid] ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
                      </button>
                    </div>
                    {expandedDrawers[aid] && (
                      <RouteEndpointDrawer
                        slot={aid}
                        apiType={cur.apiType || ""}
                        baseUrl={cur.baseUrl || ""}
                        modelId={cur.modelId || ""}
                        apiKeyDraft={keys.artistKeys[aid] || ""}
                        fetchedModels={probe.fetchedModels}
                        connStatus={probe.connStatus}
                        primaryApiType={u4EffectiveApiType}
                        primaryBaseUrl={u4EffectiveBaseUrl}
                        allowInheritApi
                        inheritLabel="恢复沿用 U4"
                        testing={isTesting(aid)}
                        fetching={isFetching(aid)}
                        onChangeApiType={(val) =>
                          applyArtistsBatch(
                            [aid],
                            (c) => ({ ...c, apiType: (val || undefined) as ApiType | undefined }),
                            null,
                          )
                        }
                        onChangeBaseUrl={(val) =>
                          applyArtistsBatch([aid], (c) => ({ ...c, baseUrl: val }), null)
                        }
                        onChangeApiKey={(val) => {
                          markMutated();
                          setKeys((prev) => ({
                            ...prev,
                            artistKeys: { ...prev.artistKeys, [aid]: val },
                          }));
                        }}
                        onSelectModel={(m) =>
                          applyArtistsBatch([aid], (c) => ({ ...c, modelId: m }), null)
                        }
                        onResetInherit={() => applyCardToArtists([aid], "")}
                        onTest={() =>
                          void handleProbeSlot({
                            probeKey: aid,
                            mode: "test",
                            apiType: (cur.apiType || u4EffectiveApiType) as ApiType,
                            baseUrl: cur.baseUrl || u4EffectiveBaseUrl,
                            modelId: cur.modelId || u4EffectiveModel,
                            apiKey: keys.artistKeys[aid] || keys.routeApiKeys.U4 || keys.apiKey,
                            routeSlot: aid,
                            cardId: cardId || undefined,
                          })
                        }
                        onFetchModels={() =>
                          void handleProbeSlot({
                            probeKey: aid,
                            mode: "fetch",
                            apiType: (cur.apiType || u4EffectiveApiType) as ApiType,
                            baseUrl: cur.baseUrl || u4EffectiveBaseUrl,
                            modelId: cur.modelId || u4EffectiveModel,
                            apiKey: keys.artistKeys[aid] || keys.routeApiKeys.U4 || keys.apiKey,
                            routeSlot: aid,
                            cardId: cardId || undefined,
                          })
                        }
                      />
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Independent Vision Review Row */}
        <div className="stage-cfg-card">
          <div className="stage-cfg-row">
            <div>
              <strong style={{ fontSize: 13 }}>视觉审图（主审）</strong>
              <div className="muted" style={{ fontSize: 11 }}>
                自动审图与流程图体检
              </div>
            </div>
            <ModelRouteSelect
              cards={generalCards}
              selectedCardId={visionPrimaryCardId}
              modelValue={visionPrimaryUsePrimary ? "" : draft.visionPrimary?.modelId || ""}
              allowInherit
              inheritLabel={inheritPrimaryLabel}
              placeholder="输入主视觉审图模型 ID"
              onSelectCard={(card) => applyCardToVisionPrimary(card.id)}
              onSelectInherit={() => applyCardToVisionPrimary("")}
              onChangeCustomModel={(m) => {
                setSlotCardRef("vision", "");
                updateDraft((p) => ({
                  ...p,
                  visionPrimary: {
                    enabled: true,
                    usePrimaryProvider: false,
                    apiType: p.visionPrimary?.apiType || p.apiType || "openai-chat-completions",
                    baseUrl: p.visionPrimary?.baseUrl || p.baseUrl || "",
                    modelId: m,
                  },
                }));
              }}
            />
            <button
              type="button"
              className={`btn route-toggle-btn${visionSecondaryOpen || draft.visionSecondary?.modelId ? " btn-soft" : ""}`}
              onClick={() => setVisionSecondaryOpen((v) => !v)}
            >
              <span>{visionSecondaryOpen ? "收起双盲" : "双盲视觉"}</span>
              <span>{visionSecondaryOpen ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
            </button>
            <button
              type="button"
              className={`btn route-toggle-btn${expandedDrawers.vision ? " btn-soft" : ""}`}
              onClick={() => toggleDrawer("vision")}
            >
              <span>自定义接口</span>
              <span>{expandedDrawers.vision ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
            </button>
          </div>

          {expandedDrawers.vision && (
            <RouteEndpointDrawer
              slot="vision"
              apiType={draft.visionPrimary?.apiType || "openai-chat-completions"}
              baseUrl={draft.visionPrimary?.baseUrl || ""}
              modelId={draft.visionPrimary?.modelId || ""}
              apiKeyDraft={keys.visionApiKey}
              fetchedModels={visionPrimaryProbe.fetchedModels}
              connStatus={visionPrimaryProbe.connStatus}
              inheritLabel="恢复沿用主模型"
              testing={isTesting("vision")}
              fetching={isFetching("vision")}
              onChangeApiType={(val) => {
                setSlotCardRef("vision", "");
                updateDraft((p) => ({
                  ...p,
                  visionPrimary: {
                    enabled: true,
                    usePrimaryProvider: false,
                    apiType: val,
                    baseUrl: p.visionPrimary?.baseUrl || "",
                    modelId: p.visionPrimary?.modelId || "",
                  },
                }));
              }}
              onChangeBaseUrl={(val) => {
                setSlotCardRef("vision", "");
                updateDraft((p) => ({
                  ...p,
                  visionPrimary: {
                    enabled: true,
                    usePrimaryProvider: false,
                    apiType: p.visionPrimary?.apiType || "openai-chat-completions",
                    baseUrl: val,
                    modelId: p.visionPrimary?.modelId || "",
                  },
                }));
              }}
              onChangeApiKey={setVisionApiKey}
              onSelectModel={(m) => {
                setSlotCardRef("vision", "");
                updateDraft((p) => ({
                  ...p,
                  visionPrimary: {
                    enabled: true,
                    usePrimaryProvider: false,
                    apiType: p.visionPrimary?.apiType || "openai-chat-completions",
                    baseUrl: p.visionPrimary?.baseUrl || "",
                    modelId: m,
                  },
                }));
              }}
              onResetInherit={() => applyCardToVisionPrimary("")}
              onTest={() =>
                void handleProbeSlot({
                  probeKey: "vision",
                  mode: "test",
                  apiType: (draft.visionPrimary?.apiType || "openai-chat-completions") as ApiType,
                  baseUrl: draft.visionPrimary?.baseUrl || draft.baseUrl,
                  modelId: draft.visionPrimary?.modelId || draft.primaryModel,
                  apiKey: keys.visionApiKey,
                  routeSlot: "vision",
                  cardId: visionPrimaryCardId || undefined,
                })
              }
              onFetchModels={() =>
                void handleProbeSlot({
                  probeKey: "vision",
                  mode: "fetch",
                  apiType: (draft.visionPrimary?.apiType || "openai-chat-completions") as ApiType,
                  baseUrl: draft.visionPrimary?.baseUrl || draft.baseUrl,
                  modelId: draft.visionPrimary?.modelId || "",
                  apiKey: keys.visionApiKey,
                  routeSlot: "vision",
                  cardId: visionPrimaryCardId || undefined,
                })
              }
            />
          )}

          {visionSecondaryOpen && (
            <div className="sub-slots-stack">
              <div className="stage-cfg-card">
                <div className="stage-cfg-row" style={{ gridTemplateColumns: "136px 1fr 138px" }}>
                  <div>
                    <strong style={{ fontSize: 12.5 }}>双盲第二视觉</strong>
                    <div className="muted" style={{ fontSize: 10.5 }}>
                      交叉校对图文保真
                    </div>
                  </div>
                  <ModelRouteSelect
                    cards={generalCards}
                    selectedCardId={visionSecondaryCardId}
                    modelValue={draft.visionSecondary?.modelId || ""}
                    allowInherit
                    inheritLabel="不单独指定（复用主视觉）"
                    placeholder="输入双盲第二视觉模型 ID"
                    onSelectCard={(card) => applyCardToVisionSecondary(card.id)}
                    onSelectInherit={() => applyCardToVisionSecondary("")}
                    onChangeCustomModel={(m) => {
                      setSlotCardRef("visionSecondary", "");
                      updateDraft((p) => ({
                        ...p,
                        visionSecondary: {
                          apiType: p.visionSecondary?.apiType || p.apiType || "openai-chat-completions",
                          baseUrl: p.visionSecondary?.baseUrl || p.baseUrl || "",
                          modelId: m,
                        },
                      }));
                    }}
                  />
                  <button
                    type="button"
                    className={`btn route-toggle-btn${expandedDrawers.visionSecondary ? " btn-soft" : ""}`}
                    onClick={() => toggleDrawer("visionSecondary")}
                  >
                    <span>自定义接口</span>
                    <span>{expandedDrawers.visionSecondary ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
                  </button>
                </div>
                {expandedDrawers.visionSecondary && (
                  <RouteEndpointDrawer
                    slot="visionSecondary"
                    apiType={draft.visionSecondary?.apiType || "openai-chat-completions"}
                    baseUrl={draft.visionSecondary?.baseUrl || ""}
                    modelId={draft.visionSecondary?.modelId || ""}
                    apiKeyDraft={keys.visionSecondaryApiKey}
                    fetchedModels={visionSecondaryProbe.fetchedModels}
                    connStatus={visionSecondaryProbe.connStatus}
                    inheritLabel="恢复复用主视觉"
                    testing={isTesting("visionSecondary")}
                    fetching={isFetching("visionSecondary")}
                    onChangeApiType={(val) => {
                      setSlotCardRef("visionSecondary", "");
                      updateDraft((p) => ({
                        ...p,
                        visionSecondary: {
                          apiType: val,
                          baseUrl: p.visionSecondary?.baseUrl || "",
                          modelId: p.visionSecondary?.modelId || "",
                        },
                      }));
                    }}
                    onChangeBaseUrl={(val) => {
                      setSlotCardRef("visionSecondary", "");
                      updateDraft((p) => ({
                        ...p,
                        visionSecondary: {
                          apiType: p.visionSecondary?.apiType || "openai-chat-completions",
                          baseUrl: val,
                          modelId: p.visionSecondary?.modelId || "",
                        },
                      }));
                    }}
                    onChangeApiKey={setVisionSecondaryApiKey}
                    onSelectModel={(m) => {
                      setSlotCardRef("visionSecondary", "");
                      updateDraft((p) => ({
                        ...p,
                        visionSecondary: {
                          apiType: p.visionSecondary?.apiType || "openai-chat-completions",
                          baseUrl: p.visionSecondary?.baseUrl || "",
                          modelId: m,
                        },
                      }));
                    }}
                    onResetInherit={() => applyCardToVisionSecondary("")}
                    onTest={() =>
                      void handleProbeSlot({
                        probeKey: "visionSecondary",
                        mode: "test",
                        apiType: (draft.visionSecondary?.apiType || "openai-chat-completions") as ApiType,
                        baseUrl: draft.visionSecondary?.baseUrl || "",
                        modelId: draft.visionSecondary?.modelId || "",
                        apiKey: keys.visionSecondaryApiKey,
                        routeSlot: "visionSecondary",
                        cardId: visionSecondaryCardId || undefined,
                      })
                    }
                    onFetchModels={() =>
                      void handleProbeSlot({
                        probeKey: "visionSecondary",
                        mode: "fetch",
                        apiType: (draft.visionSecondary?.apiType || "openai-chat-completions") as ApiType,
                        baseUrl: draft.visionSecondary?.baseUrl || "",
                        modelId: draft.visionSecondary?.modelId || "",
                        apiKey: keys.visionSecondaryApiKey,
                        routeSlot: "visionSecondary",
                        cardId: visionSecondaryCardId || undefined,
                      })
                    }
                  />
                )}
              </div>
            </div>
          )}
        </div>

        {/* Optional AI Image Generation Row */}
        <div className="stage-cfg-card">
          <div className="stage-cfg-row">
            <div>
              <strong style={{ fontSize: 13 }}>AI 生图接口</strong>
              <div className="muted" style={{ fontSize: 11 }}>
                微插画 / 机理生图（可选）
              </div>
            </div>
            <ModelRouteSelect
              cards={figureCards}
              cardsGroupLabel="绘图卡片"
              selectedCardId={imageGenCardId}
              modelValue={imageGenEnabled ? draft.imageGen?.modelId || "" : ""}
              allowInherit
              inheritLabel="不启用（纯矢量 SVG）"
              placeholder="输入生图模型 ID，例如 gpt-image-1"
              onSelectCard={(card) => applyCardToImageGen(card.id)}
              onSelectInherit={() => applyCardToImageGen("")}
              onChangeCustomModel={(m) => {
                setSlotCardRef("imageGen", "");
                updateDraft((p) => ({
                  ...p,
                  imageGen: {
                    enabled: Boolean(m.trim()),
                    apiType: p.imageGen?.apiType || "openai-images",
                    baseUrl: p.imageGen?.baseUrl || "",
                    modelId: m,
                  },
                }));
              }}
            />
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
              <span className={`badge ${imageGenEnabled ? "badge-figure" : "badge-gray"}`}>
                {imageGenEnabled ? "已启用生图" : "纯矢量模式"}
              </span>
            </div>
            <button
              type="button"
              className={`btn route-toggle-btn${expandedDrawers.imageGen || (imageGenEnabled && !imageGenCardId) ? " btn-soft" : ""}`}
              onClick={() => toggleDrawer("imageGen")}
            >
              <span>{imageGenEnabled && !imageGenCardId ? "自定义接口 " : "自定义接口"}</span>
              <span>{expandedDrawers.imageGen ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}</span>
            </button>
          </div>
          {expandedDrawers.imageGen && (
            <RouteEndpointDrawer
              slot="imageGen"
              apiType={draft.imageGen?.apiType || "openai-images"}
              baseUrl={draft.imageGen?.baseUrl || ""}
              modelId={draft.imageGen?.modelId || ""}
              apiKeyDraft={keys.imageGenApiKey}
              fetchedModels={imageGenProbe.fetchedModels}
              connStatus={imageGenProbe.connStatus}
              apiTypeOptions={IMAGE_GEN_API_TYPE_OPTIONS}
              inheritLabel="关闭生图接口"
              testing={isTesting("imageGen")}
              fetching={isFetching("imageGen")}
              onChangeApiType={(val) => {
                setSlotCardRef("imageGen", "");
                updateDraft((p) => ({
                  ...p,
                  imageGen: {
                    enabled: true,
                    apiType: (val === "google-gemini-image" ? "google-gemini-image" : "openai-images") as ImageGenApiType,
                    baseUrl: p.imageGen?.baseUrl || "",
                    modelId: p.imageGen?.modelId || "",
                  },
                }));
              }}
              onChangeBaseUrl={(val) => {
                setSlotCardRef("imageGen", "");
                updateDraft((p) => ({
                  ...p,
                  imageGen: {
                    enabled: true,
                    apiType: p.imageGen?.apiType || "openai-images",
                    baseUrl: val,
                    modelId: p.imageGen?.modelId || "",
                  },
                }));
              }}
              onChangeApiKey={setImageGenApiKey}
              onSelectModel={(m) => {
                setSlotCardRef("imageGen", "");
                updateDraft((p) => ({
                  ...p,
                  imageGen: {
                    enabled: true,
                    apiType: p.imageGen?.apiType || "openai-images",
                    baseUrl: p.imageGen?.baseUrl || "",
                    modelId: m,
                  },
                }));
              }}
              onResetInherit={() => applyCardToImageGen("")}
              onTest={() =>
                void handleProbeSlot({
                  probeKey: "imageGen",
                  mode: "test",
                  apiType: (draft.imageGen?.apiType || "openai-images") as ImageGenApiType,
                  baseUrl: draft.imageGen?.baseUrl || "",
                  modelId: draft.imageGen?.modelId || "",
                  apiKey: keys.imageGenApiKey,
                  routeSlot: "imageGen",
                  cardId: imageGenCardId || undefined,
                })
              }
              onFetchModels={() =>
                void handleProbeSlot({
                  probeKey: "imageGen",
                  mode: "fetch",
                  apiType: (draft.imageGen?.apiType || "openai-images") as ImageGenApiType,
                  baseUrl: draft.imageGen?.baseUrl || "",
                  modelId: draft.imageGen?.modelId || "",
                  apiKey: keys.imageGenApiKey,
                  routeSlot: "imageGen",
                  cardId: imageGenCardId || undefined,
                })
              }
            />
          )}
        </div>
        </>}
        </>)}
      </div>)}

      {(!panel || panel === "gates") && <>
      {/* Gate & Sub-role Efforts */}
      <div className="card" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
        <div className="section-head-row">
          <strong style={{ fontSize: 15 }}>{sectionNumbers.gates} 门禁与审校子角色推理复杂度</strong>
          {panel && <button type="button" className="btn btn-sm" onClick={() => updateDraft((p) => ({
            ...p, gateEfforts: { ...p.gateEfforts, ...recommendedRoleEfforts },
          }))}>恢复推荐强度</button>}
          {collapsible && (
            <button
              type="button"
              className="section-collapse-btn"
              aria-expanded={!collapsedGates}
              title={collapsedGates ? "展开门禁与审校子角色推理复杂度" : "收起门禁与审校子角色推理复杂度"}
              onClick={() => setCollapsedGates((v) => !v)}
            >
              {collapsedGates ? "展开" : "收起"}
              <Icon name={collapsedGates ? "chevron-down" : "chevron-up"} size={11} />
            </button>
          )}
        </div>
        {!(collapsible && collapsedGates) && (
        <div className="grid-2">
          {GATE_ROLES.map((r) => (
            <div key={r.key} className="gate-cfg-row">
              <div style={{ minWidth: 0 }}>
                <div style={{ fontWeight: 600 }}>{r.label}</div>
                <div className="muted" style={{ fontSize: 11 }}>
                  推荐：{recommendedRoleEfforts[r.key] || r.rec}
                </div>
              </div>
              <EffortSelect
                style={{ width: 146, flexShrink: 0 }}
                value={draft.gateEfforts[r.key] || r.rec}
                onChange={(next) =>
                  updateDraft((p) => ({
                    ...p,
                    gateEfforts: { ...p.gateEfforts, [r.key]: next },
                  }))
                }
              />
            </div>
          ))}
        </div>
        )}
      </div>

      </>}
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
