/* Centered Settings modal with unified model routing cards, general/figure card library, and clean effort tiers. */

import { useEffect, useState } from "react";
import {
  discoverProviderModels,
  testModelConnection,
  type ModelCardSavePayload,
} from "../../api/client";
import {
  createEmptyRouteOverride,
  DEFAULT_CONTESTS,
  EFFORT_LEVELS,
  GATE_ROLES,
  IMAGE_GEN_API_TYPE_OPTIONS,
  ROUTE_SLOTS,
  STAGES,
} from "../../data/constants";
import { useStudio } from "../../state/StudioContext";
import type {
  ApiType,
  ConfirmMode,
  ConnStatusBadge,
  ContextWindowPreset,
  EffortLevel,
  ImageGenApiType,
  ModelCardItem,
  ModelSettings,
  RouteProviderOverride,
  RouteSlot,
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
  if (explicitId && cards.some((c) => c.id === explicitId)) return explicitId;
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

export function SettingsModal() {
  const {
    settingsOpen,
    closeSettings,
    defaultOutputDir,
    defaultContest,
    defaultConfirmMode,
    modelSettings,
    modelCards,
    createModelCard,
    updateModelCard,
    removeModelCard,
    recommendedUnitEfforts,
    recommendedRoleEfforts,
    saveAllSettings,
    runConnectionTest,
    runFetchModels,
    openDirPicker,
  } = useStudio();

  const [outDir, setOutDir] = useState(defaultOutputDir);
  const [contest, setContest] = useState(defaultContest);
  const [mode, setMode] = useState<ConfirmMode>(defaultConfirmMode);
  const [draft, setDraft] = useState<ModelSettings>(modelSettings);
  const [apiKey, setApiKey] = useState("");
  const [routeApiKeys, setRouteApiKeys] = useState<Partial<Record<RouteSlot, string>>>({});
  const [artistKeys, setArtistKeys] = useState<Record<string, string>>({});
  const [imageGenApiKey, setImageGenApiKey] = useState("");
  const [visionApiKey, setVisionApiKey] = useState("");
  const [visionSecondaryApiKey, setVisionSecondaryApiKey] = useState("");

  // Collapsible custom interface drawers & sub-row groups
  const [expandedDrawers, setExpandedDrawers] = useState<Record<string, boolean>>({});
  const [artistsSplitOpen, setArtistsSplitOpen] = useState(false);
  const [visionSecondaryOpen, setVisionSecondaryOpen] = useState(false);

  // Testing/fetching spinners and local fetched-models state for extra slots (artists, vision, imageGen)
  const [testingKey, setTestingKey] = useState<string | null>(null);
  const [fetchingKey, setFetchingKey] = useState<string | null>(null);
  const [extraProbes, setExtraProbes] = useState<Record<string, LocalSlotProbe>>({});

  // Model Card modal state
  const [cardModalOpen, setCardModalOpen] = useState(false);
  const [editingCard, setEditingCard] = useState<ModelCardItem | null>(null);

  useEffect(() => {
    if (!settingsOpen) return;
    setOutDir(defaultOutputDir);
    setContest(defaultContest);
    setMode(defaultConfirmMode);
    setDraft(modelSettings);
    setApiKey("");
    setRouteApiKeys({});
    setArtistKeys({});
    setImageGenApiKey("");
    setVisionApiKey("");
    setVisionSecondaryApiKey("");
    setExpandedDrawers({});
    setArtistsSplitOpen(false);
    setVisionSecondaryOpen(Boolean(modelSettings.visionSecondary?.modelId));
    setExtraProbes({});
  }, [settingsOpen]);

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

  const generalCards = modelCards.filter((c) => !isFigureCard(c));
  const figureCards = modelCards.filter((c) => isFigureCard(c));

  const inheritPrimaryLabel = `沿用主模型（${draft.primaryModel || modelSettings.primaryModel}）`;
  const u4EffectiveModel = draft.stageModels.U4 || draft.primaryModel || modelSettings.primaryModel;
  const u4EffectiveBaseUrl = draft.routeOverrides?.U4?.baseUrl || draft.baseUrl;
  const u4EffectiveApiType = draft.routeOverrides?.U4?.apiType || draft.apiType;
  const inheritU4Label = `沿用阶段 U4（${u4EffectiveModel}）`;

  const toggleDrawer = (key: string) => {
    setExpandedDrawers((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const patchExtraProbe = (key: string, patch: Partial<LocalSlotProbe>) => {
    setExtraProbes((prev) => ({
      ...prev,
      [key]: {
        fetchedModels: prev[key]?.fetchedModels || [],
        connStatus: prev[key]?.connStatus || null,
        ...patch,
      },
    }));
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

  const setSlotCardRef = (slot: string, cardId: string) => {
    setDraft((prev) => {
      const nextRefs = { ...(prev.slotCardIds || {}) };
      if (cardId) nextRefs[slot] = cardId;
      else delete nextRefs[slot];
      return { ...prev, slotCardIds: nextRefs };
    });
  };

  const applyCardToPrimary = (val: string) => {
    const card = generalCards.find((c) => c.id === val);
    if (!card) return;
    setApiKey("");
    setDraft((prev) => ({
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
  };

  const applyCardToRouteSlot = (slot: RouteSlot, val: string) => {
    if (!val) {
      setRouteApiKeys((prev) => ({ ...prev, [slot]: "" }));
      setDraft((prev) => {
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
      return;
    }
    const card = generalCards.find((c) => c.id === val);
    if (!card) return;
    setRouteApiKeys((prev) => ({ ...prev, [slot]: "" }));
    setDraft((prev) => {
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
  };

  // Apply one artist config (or shared config to all 4 artists)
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
      setArtistKeys((prev) => {
        const next = { ...prev };
        for (const aid of targets) {
          if (keyOverride === null) delete next[aid];
          else next[aid] = keyOverride;
        }
        return next;
      });
    }
    setDraft((prev) => {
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
    setVisionApiKey("");
    if (!val) {
      setDraft((prev) => {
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
    setDraft((prev) => ({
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
    setVisionSecondaryApiKey("");
    if (!val) {
      setDraft((prev) => {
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
    setDraft((prev) => ({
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
    setImageGenApiKey("");
    if (!val) {
      setDraft((prev) => {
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
    setDraft((prev) => ({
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

  // --- Connection test & model discovery helpers ---
  const primaryCardId = findMatchingCardId(
    generalCards,
    draft.slotCardIds?.primary,
    draft.apiType,
    draft.baseUrl,
    draft.primaryModel,
  );

  const handleTestPrimary = async () => {
    setTestingKey("primary");
    try {
      await runConnectionTest({
        baseUrl: draft.baseUrl,
        apiType: draft.apiType,
        modelId: draft.primaryModel,
        apiKey,
        cardId: primaryCardId || undefined,
      });
    } finally {
      setTestingKey(null);
    }
  };

  const handleFetchPrimary = async () => {
    setFetchingKey("primary");
    try {
      await runFetchModels({
        baseUrl: draft.baseUrl,
        apiType: draft.apiType,
        apiKey,
        cardId: primaryCardId || undefined,
      });
    } finally {
      setFetchingKey(null);
    }
  };

  const handleTestRouteSlot = async (slot: RouteSlot, slotModelId: string) => {
    const ov = draft.routeOverrides?.[slot] || createEmptyRouteOverride();
    const effBaseUrl = ov.baseUrl.trim() || draft.baseUrl;
    const effApiType = ov.apiType || draft.apiType;
    const effKey =
      (routeApiKeys[slot] || "").trim() ||
      (effBaseUrl === draft.baseUrl && effApiType === draft.apiType ? apiKey : "");
    const slotCid = draft.slotCardIds?.[slot] || "";
    setTestingKey(slot);
    try {
      await runConnectionTest({
        baseUrl: effBaseUrl,
        apiType: effApiType,
        modelId: slotModelId.trim() || draft.primaryModel,
        apiKey: effKey,
        routeSlot: slot,
        cardId: slotCid || undefined,
      });
    } finally {
      setTestingKey(null);
    }
  };

  const handleFetchRouteSlot = async (slot: RouteSlot) => {
    const ov = draft.routeOverrides?.[slot] || createEmptyRouteOverride();
    const effBaseUrl = ov.baseUrl.trim() || draft.baseUrl;
    const effApiType = ov.apiType || draft.apiType;
    const effKey =
      (routeApiKeys[slot] || "").trim() ||
      (effBaseUrl === draft.baseUrl && effApiType === draft.apiType ? apiKey : "");
    const slotCid = draft.slotCardIds?.[slot] || "";
    setFetchingKey(slot);
    try {
      await runFetchModels({
        baseUrl: effBaseUrl,
        apiType: effApiType,
        apiKey: effKey,
        routeSlot: slot,
        cardId: slotCid || undefined,
      });
    } finally {
      setFetchingKey(null);
    }
  };

  const handleProbeExtra = async (params: {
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
      patchExtraProbe(params.probeKey, { connStatus: { cls: "badge-yellow", text: "请先填写请求地址" } });
      return;
    }
    if (params.mode === "test") setTestingKey(params.probeKey);
    else setFetchingKey(params.probeKey);
    const t0 = performance.now();
    try {
      if (params.mode === "fetch") {
        const res = await discoverProviderModels({
          baseUrl: url,
          apiType: params.apiType,
          apiKey: params.apiKey,
          routeSlot: params.routeSlot,
          cardId: params.cardId,
        });
        if (res.ok && res.models.length > 0) {
          patchExtraProbe(params.probeKey, {
            fetchedModels: Array.from(new Set(res.models)),
            connStatus: { cls: "badge-green", text: `✓ 获取 ${res.models.length} 个模型` },
          });
        } else {
          patchExtraProbe(params.probeKey, {
            fetchedModels: [],
            connStatus: { cls: "badge-yellow", text: res.error || "接口未返回可用模型" },
          });
        }
      } else {
        if (!params.modelId.trim()) {
          patchExtraProbe(params.probeKey, { connStatus: { cls: "badge-yellow", text: "请先选择或填写模型 ID" } });
          return;
        }
        const res = await testModelConnection({
          baseUrl: url,
          apiType: params.apiType,
          modelId: params.modelId.trim(),
          apiKey: params.apiKey,
          routeSlot: params.routeSlot,
          cardId: params.cardId,
        });
        const ms = Math.max(15, Math.round(performance.now() - t0));
        if (res.ok) {
          const dim = res.width && res.height ? `${res.width}×${res.height} · ` : "";
          patchExtraProbe(params.probeKey, {
            connStatus: { cls: "badge-green", text: `✓ 连通正常 (${dim}${ms}ms)` },
          });
        } else {
          patchExtraProbe(params.probeKey, {
            connStatus: { cls: "badge-yellow", text: res.error || "连通测试失败" },
          });
        }
      }
    } catch (err) {
      patchExtraProbe(params.probeKey, {
        connStatus: { cls: "badge-yellow", text: err instanceof Error ? err.message : "请求接口失败" },
      });
    } finally {
      if (params.mode === "test") setTestingKey(null);
      else setFetchingKey(null);
    }
  };

  // --- Card CRUD handlers ---
  const handleSaveCard = async (payload: ModelCardSavePayload, editingId?: string) => {
    if (editingId) {
      await updateModelCard(editingId, payload);
    } else {
      await createModelCard(payload);
    }
  };

  const handleDeleteCard = async (card: ModelCardItem) => {
    const usedText =
      card.usedBySlots.length > 0
        ? `\n\n⚠ 当前有 ${card.usedBySlots.length} 处路由正在使用该卡片，删除后对应位置会解除卡片绑定。`
        : "";
    if (!window.confirm(`确定删除模型卡片「${card.name}」（${card.modelId}）吗？${usedText}`)) {
      return;
    }
    const ok = await removeModelCard(card.id);
    if (ok) {
      setDraft((prev) => {
        const nextRefs = { ...(prev.slotCardIds || {}) };
        for (const [slot, cid] of Object.entries(nextRefs)) {
          if (cid === card.id) delete nextRefs[slot];
        }
        return { ...prev, slotCardIds: nextRefs };
      });
    }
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
      routeApiKeys: { ...routeApiKeys, ...artistKeys },
      extraSecrets: { imageGenApiKey, visionApiKey, visionSecondaryApiKey },
    });
  };

  // --- Computed states for Chat, Artists, Vision, ImageGen ---
  const chatOv = draft.routeOverrides?.chat || createEmptyRouteOverride();
  const chatCustom = isSlotCustomized(chatOv, routeApiKeys.chat, draft.apiType, draft.baseUrl);
  const chatCardId = findMatchingCardId(
    generalCards,
    draft.slotCardIds?.chat,
    chatOv.apiType || draft.apiType,
    chatOv.baseUrl || draft.baseUrl,
    draft.chatSubagentModel,
  );

  // Shared artist analysis: check if all 4 artists share the exact same config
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
  const sharedArtistProbe = extraProbes.artist_shared || { fetchedModels: [], connStatus: null };

  // Vision primary & secondary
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
  const visionPrimaryProbe = extraProbes.vision || { fetchedModels: [], connStatus: null };

  const visionSecondaryCardId = findMatchingCardId(
    generalCards,
    draft.slotCardIds?.visionSecondary,
    draft.visionSecondary?.apiType || "openai-chat-completions",
    draft.visionSecondary?.baseUrl || "",
    draft.visionSecondary?.modelId || "",
  );
  const visionSecondaryProbe = extraProbes.visionSecondary || { fetchedModels: [], connStatus: null };

  // ImageGen (绘图模型)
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
  const imageGenProbe = extraProbes.imageGen || { fetchedModels: [], connStatus: null };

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
          {/* 1. Output & Contest Defaults */}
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
                <StyledSelect
                  value={contest}
                  options={DEFAULT_CONTESTS.map((c) => ({ value: c.id, label: c.name }))}
                  onChange={setContest}
                  ariaLabel="默认赛事模板"
                />
              </div>
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>默认推进方式</div>
                <StyledSelect
                  value={mode}
                  options={[
                    { value: "manual", label: "关键节点人工确认" },
                    { value: "auto", label: "全自动连续完成" },
                  ]}
                  onChange={(v) => setMode(v as ConfirmMode)}
                  ariaLabel="默认推进方式"
                />
              </div>
            </div>
          </div>

          {/* 2. Reusable Model Cards Library (distinguishes General vs Figure/ImageGen) */}
          <ModelCardsSection
            cards={modelCards}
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

          {/* 3. Merged Model Routing & Custom Interfaces (Primary + Chat + U1-U5 + Artists + Vision + ImageGen) */}
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 9 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
              <div>
                <strong style={{ fontSize: 15 }}>3. 模型分配与接口配置</strong>
                <div className="muted" style={{ fontSize: 11.5, marginTop: 2 }}>
                  优先从已保存卡片下拉选用，选「自定义模型」可直接在框内手填模型 ID，右侧「自定义接口」用于独立配置协议与地址
                </div>
              </div>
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
                恢复推荐强度
              </button>
            </div>

            {/* Primary model row */}
            <div className="stage-cfg-card">
              <div className="stage-cfg-row">
                <div>
                  <strong style={{ fontSize: 13 }}>默认主模型</strong>
                  <div className="muted" style={{ fontSize: 11 }}>
                    未单独指定的阶段沿用它
                  </div>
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
                    setDraft((p) => ({ ...p, primaryModel: m }));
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
                  onChange={(v) => setDraft((p) => ({ ...p, contextWindow: v as ContextWindowPreset }))}
                />
                <button
                  type="button"
                  className={`btn route-toggle-btn${expandedDrawers.primary ? " btn-soft" : ""}`}
                  onClick={() => toggleDrawer("primary")}
                >
                  <span>自定义接口</span>
                  <span>{expandedDrawers.primary ? "▴" : "▾"}</span>
                </button>
              </div>
              {expandedDrawers.primary && (
                <RouteEndpointDrawer
                  slot="primary"
                  apiType={draft.apiType}
                  baseUrl={draft.baseUrl}
                  modelId={draft.primaryModel}
                  apiKeyDraft={apiKey}
                  apiKeyBound={draft.apiKeyBound}
                  apiKeyMasked={draft.apiKeyMasked}
                  fetchedModels={draft.fetchedModels}
                  connStatus={draft.connStatus}
                  testing={testingKey === "primary"}
                  fetching={fetchingKey === "primary"}
                  onChangeApiType={(val) => {
                    setSlotCardRef("primary", "");
                    setDraft((p) => ({ ...p, apiType: val as ApiType, fetchedModels: [], connStatus: null }));
                  }}
                  onChangeBaseUrl={(val) => {
                    setSlotCardRef("primary", "");
                    setDraft((p) => ({ ...p, baseUrl: val, fetchedModels: [], connStatus: null }));
                  }}
                  onChangeApiKey={setApiKey}
                  onSelectModel={(m) => {
                    setSlotCardRef("primary", "");
                    setDraft((p) => ({ ...p, primaryModel: m }));
                  }}
                  onTest={() => void handleTestPrimary()}
                  onFetchModels={() => void handleFetchPrimary()}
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
                    setDraft((p) => ({ ...p, chatSubagentModel: m }));
                  }}
                />
                <EffortSelect
                  value={draft.chatSubagentEffort}
                  onChange={(next) => setDraft((p) => ({ ...p, chatSubagentEffort: next }))}
                />
                <button
                  type="button"
                  className={`btn route-toggle-btn${chatCustom || expandedDrawers.chat ? " btn-soft" : ""}`}
                  onClick={() => toggleDrawer("chat")}
                >
                  <span>{chatCustom && !chatCardId ? "自定义接口 ✓" : "自定义接口"}</span>
                  <span>{expandedDrawers.chat ? "▴" : "▾"}</span>
                </button>
              </div>
              {expandedDrawers.chat && (
                <RouteEndpointDrawer
                  slot="chat"
                  apiType={chatOv.apiType}
                  baseUrl={chatOv.baseUrl}
                  modelId={draft.chatSubagentModel}
                  apiKeyDraft={routeApiKeys.chat || ""}
                  apiKeyBound={chatOv.apiKeyBound}
                  apiKeyMasked={chatOv.apiKeyMasked}
                  fetchedModels={chatOv.fetchedModels}
                  connStatus={chatOv.connStatus}
                  primaryApiType={draft.apiType}
                  primaryBaseUrl={draft.baseUrl}
                  allowInheritApi
                  inheritLabel="恢复沿用主模型"
                  testing={testingKey === "chat"}
                  fetching={fetchingKey === "chat"}
                  onChangeApiType={(val) => {
                    setSlotCardRef("chat", "");
                    updateRouteDraft("chat", { apiType: val as ApiType | "", fetchedModels: [], connStatus: null });
                  }}
                  onChangeBaseUrl={(val) => {
                    setSlotCardRef("chat", "");
                    updateRouteDraft("chat", { baseUrl: val, fetchedModels: [], connStatus: null });
                  }}
                  onChangeApiKey={(val) => setRouteApiKeys((prev) => ({ ...prev, chat: val }))}
                  onSelectModel={(m) => {
                    setSlotCardRef("chat", "");
                    setDraft((p) => ({ ...p, chatSubagentModel: m }));
                  }}
                  onResetInherit={() => applyCardToRouteSlot("chat", "")}
                  onTest={() => void handleTestRouteSlot("chat", draft.chatSubagentModel)}
                  onFetchModels={() => void handleFetchRouteSlot("chat")}
                />
              )}
            </div>

            <div className="settings-group-sep">分阶段模型与思考强度（U1–U5）</div>

            {/* U1..U5 stage rows */}
            {STAGES.map((s) => {
              const ov = draft.routeOverrides?.[s.id] || createEmptyRouteOverride();
              const customized = isSlotCustomized(ov, routeApiKeys[s.id], draft.apiType, draft.baseUrl);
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
                        setDraft((p) => ({ ...p, stageModels: { ...p.stageModels, [s.id]: m } }));
                      }}
                    />
                    <EffortSelect
                      value={draft.stageEfforts[s.id] || s.recEffort}
                      onChange={(next) =>
                        setDraft((p) => ({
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
                      <span>{customized && !stageCardId ? "自定义接口 ✓" : "自定义接口"}</span>
                      <span>{expandedDrawers[s.id] ? "▴" : "▾"}</span>
                    </button>
                  </div>
                  {expandedDrawers[s.id] && (
                    <RouteEndpointDrawer
                      slot={s.id}
                      apiType={ov.apiType}
                      baseUrl={ov.baseUrl}
                      modelId={stageModel}
                      apiKeyDraft={routeApiKeys[s.id] || ""}
                      apiKeyBound={ov.apiKeyBound}
                      apiKeyMasked={ov.apiKeyMasked}
                      fetchedModels={ov.fetchedModels}
                      connStatus={ov.connStatus}
                      primaryApiType={draft.apiType}
                      primaryBaseUrl={draft.baseUrl}
                      allowInheritApi
                      inheritLabel="恢复沿用主模型"
                      testing={testingKey === s.id}
                      fetching={fetchingKey === s.id}
                      onChangeApiType={(val) => {
                        setSlotCardRef(s.id, "");
                        updateRouteDraft(s.id, { apiType: val as ApiType | "", fetchedModels: [], connStatus: null });
                      }}
                      onChangeBaseUrl={(val) => {
                        setSlotCardRef(s.id, "");
                        updateRouteDraft(s.id, { baseUrl: val, fetchedModels: [], connStatus: null });
                      }}
                      onChangeApiKey={(val) => setRouteApiKeys((prev) => ({ ...prev, [s.id]: val }))}
                      onSelectModel={(m) => {
                        setSlotCardRef(s.id, "");
                        setDraft((p) => ({ ...p, stageModels: { ...p.stageModels, [s.id]: m } }));
                      }}
                      onResetInherit={() => applyCardToRouteSlot(s.id, "")}
                      onTest={() => void handleTestRouteSlot(s.id, stageModel)}
                      onFetchModels={() => void handleFetchRouteSlot(s.id)}
                    />
                  )}
                </div>
              );
            })}

            <div className="settings-group-sep">绘图画手、视觉审图与 AI 生图</div>

            {/* Shared Figure Artists Row (4 artists share 1 by default; expand to override each) */}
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
                  <span>{artistsSplitOpen ? "▴" : "▾"}</span>
                </button>
                <button
                  type="button"
                  className={`btn route-toggle-btn${expandedDrawers.artist_shared ? " btn-soft" : ""}`}
                  onClick={() => toggleDrawer("artist_shared")}
                >
                  <span>自定义接口</span>
                  <span>{expandedDrawers.artist_shared ? "▴" : "▾"}</span>
                </button>
              </div>

              {expandedDrawers.artist_shared && (
                <RouteEndpointDrawer
                  slot="artist_shared"
                  apiType={sharedArtist.cur.apiType || ""}
                  baseUrl={sharedArtist.cur.baseUrl || ""}
                  modelId={sharedArtist.cur.modelId || ""}
                  apiKeyDraft={artistKeys.artist_1 || ""}
                  fetchedModels={sharedArtistProbe.fetchedModels}
                  connStatus={sharedArtistProbe.connStatus}
                  primaryApiType={u4EffectiveApiType}
                  primaryBaseUrl={u4EffectiveBaseUrl}
                  allowInheritApi
                  inheritLabel="恢复沿用 U4"
                  testing={testingKey === "artist_shared"}
                  fetching={fetchingKey === "artist_shared"}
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
                  onChangeApiKey={(val) =>
                    setArtistKeys((prev) => ({
                      ...prev,
                      artist_1: val,
                      artist_2: val,
                      artist_3: val,
                      artist_4: val,
                    }))
                  }
                  onSelectModel={(m) =>
                    applyArtistsBatch(ARTIST_IDS, (cur) => ({ ...cur, modelId: m }), null)
                  }
                  onResetInherit={() => applyCardToArtists(ARTIST_IDS, "")}
                  onTest={() =>
                    void handleProbeExtra({
                      probeKey: "artist_shared",
                      mode: "test",
                      apiType: (sharedArtist.cur.apiType || u4EffectiveApiType) as ApiType,
                      baseUrl: sharedArtist.cur.baseUrl || u4EffectiveBaseUrl,
                      modelId: sharedArtist.cur.modelId || u4EffectiveModel,
                      apiKey: artistKeys.artist_1 || routeApiKeys.U4 || apiKey,
                      routeSlot: "artist_1",
                      cardId: sharedArtist.cardId || undefined,
                    })
                  }
                  onFetchModels={() =>
                    void handleProbeExtra({
                      probeKey: "artist_shared",
                      mode: "fetch",
                      apiType: (sharedArtist.cur.apiType || u4EffectiveApiType) as ApiType,
                      baseUrl: sharedArtist.cur.baseUrl || u4EffectiveBaseUrl,
                      modelId: sharedArtist.cur.modelId || u4EffectiveModel,
                      apiKey: artistKeys.artist_1 || routeApiKeys.U4 || apiKey,
                      routeSlot: "artist_1",
                      cardId: sharedArtist.cardId || undefined,
                    })
                  }
                />
              )}

              {artistsSplitOpen && (
                <div className="sub-slots-stack">
                  {artistRows.map(({ aid, cur, cardId }, idx) => {
                    const probe = extraProbes[aid] || { fetchedModels: [], connStatus: null };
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
                            <span>{expandedDrawers[aid] ? "▴" : "▾"}</span>
                          </button>
                        </div>
                        {expandedDrawers[aid] && (
                          <RouteEndpointDrawer
                            slot={aid}
                            apiType={cur.apiType || ""}
                            baseUrl={cur.baseUrl || ""}
                            modelId={cur.modelId || ""}
                            apiKeyDraft={artistKeys[aid] || ""}
                            fetchedModels={probe.fetchedModels}
                            connStatus={probe.connStatus}
                            primaryApiType={u4EffectiveApiType}
                            primaryBaseUrl={u4EffectiveBaseUrl}
                            allowInheritApi
                            inheritLabel="恢复沿用 U4"
                            testing={testingKey === aid}
                            fetching={fetchingKey === aid}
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
                            onChangeApiKey={(val) => setArtistKeys((prev) => ({ ...prev, [aid]: val }))}
                            onSelectModel={(m) =>
                              applyArtistsBatch([aid], (c) => ({ ...c, modelId: m }), null)
                            }
                            onResetInherit={() => applyCardToArtists([aid], "")}
                            onTest={() =>
                              void handleProbeExtra({
                                probeKey: aid,
                                mode: "test",
                                apiType: (cur.apiType || u4EffectiveApiType) as ApiType,
                                baseUrl: cur.baseUrl || u4EffectiveBaseUrl,
                                modelId: cur.modelId || u4EffectiveModel,
                                apiKey: artistKeys[aid] || routeApiKeys.U4 || apiKey,
                                routeSlot: aid,
                                cardId: cardId || undefined,
                              })
                            }
                            onFetchModels={() =>
                              void handleProbeExtra({
                                probeKey: aid,
                                mode: "fetch",
                                apiType: (cur.apiType || u4EffectiveApiType) as ApiType,
                                baseUrl: cur.baseUrl || u4EffectiveBaseUrl,
                                modelId: cur.modelId || u4EffectiveModel,
                                apiKey: artistKeys[aid] || routeApiKeys.U4 || apiKey,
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

            {/* Independent Vision Review Row (with collapsible secondary dual-blind reviewer) */}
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
                    setDraft((p) => ({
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
                  <span>{visionSecondaryOpen ? "▴" : "▾"}</span>
                </button>
                <button
                  type="button"
                  className={`btn route-toggle-btn${expandedDrawers.vision ? " btn-soft" : ""}`}
                  onClick={() => toggleDrawer("vision")}
                >
                  <span>自定义接口</span>
                  <span>{expandedDrawers.vision ? "▴" : "▾"}</span>
                </button>
              </div>

              {expandedDrawers.vision && (
                <RouteEndpointDrawer
                  slot="vision"
                  apiType={draft.visionPrimary?.apiType || "openai-chat-completions"}
                  baseUrl={draft.visionPrimary?.baseUrl || ""}
                  modelId={draft.visionPrimary?.modelId || ""}
                  apiKeyDraft={visionApiKey}
                  fetchedModels={visionPrimaryProbe.fetchedModels}
                  connStatus={visionPrimaryProbe.connStatus}
                  inheritLabel="恢复沿用主模型"
                  testing={testingKey === "vision"}
                  fetching={fetchingKey === "vision"}
                  onChangeApiType={(val) => {
                    setSlotCardRef("vision", "");
                    setDraft((p) => ({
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
                    setDraft((p) => ({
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
                    setDraft((p) => ({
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
                    void handleProbeExtra({
                      probeKey: "vision",
                      mode: "test",
                      apiType: (draft.visionPrimary?.apiType || "openai-chat-completions") as ApiType,
                      baseUrl: draft.visionPrimary?.baseUrl || draft.baseUrl,
                      modelId: draft.visionPrimary?.modelId || draft.primaryModel,
                      apiKey: visionApiKey,
                      routeSlot: "vision",
                      cardId: visionPrimaryCardId || undefined,
                    })
                  }
                  onFetchModels={() =>
                    void handleProbeExtra({
                      probeKey: "vision",
                      mode: "fetch",
                      apiType: (draft.visionPrimary?.apiType || "openai-chat-completions") as ApiType,
                      baseUrl: draft.visionPrimary?.baseUrl || draft.baseUrl,
                      modelId: draft.visionPrimary?.modelId || "",
                      apiKey: visionApiKey,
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
                          setDraft((p) => ({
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
                        <span>{expandedDrawers.visionSecondary ? "▴" : "▾"}</span>
                      </button>
                    </div>
                    {expandedDrawers.visionSecondary && (
                      <RouteEndpointDrawer
                        slot="visionSecondary"
                        apiType={draft.visionSecondary?.apiType || "openai-chat-completions"}
                        baseUrl={draft.visionSecondary?.baseUrl || ""}
                        modelId={draft.visionSecondary?.modelId || ""}
                        apiKeyDraft={visionSecondaryApiKey}
                        fetchedModels={visionSecondaryProbe.fetchedModels}
                        connStatus={visionSecondaryProbe.connStatus}
                        inheritLabel="恢复复用主视觉"
                        testing={testingKey === "visionSecondary"}
                        fetching={fetchingKey === "visionSecondary"}
                        onChangeApiType={(val) => {
                          setSlotCardRef("visionSecondary", "");
                          setDraft((p) => ({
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
                          setDraft((p) => ({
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
                          setDraft((p) => ({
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
                          void handleProbeExtra({
                            probeKey: "visionSecondary",
                            mode: "test",
                            apiType: (draft.visionSecondary?.apiType || "openai-chat-completions") as ApiType,
                            baseUrl: draft.visionSecondary?.baseUrl || "",
                            modelId: draft.visionSecondary?.modelId || "",
                            apiKey: visionSecondaryApiKey,
                            routeSlot: "visionSecondary",
                            cardId: visionSecondaryCardId || undefined,
                          })
                        }
                        onFetchModels={() =>
                          void handleProbeExtra({
                            probeKey: "visionSecondary",
                            mode: "fetch",
                            apiType: (draft.visionSecondary?.apiType || "openai-chat-completions") as ApiType,
                            baseUrl: draft.visionSecondary?.baseUrl || "",
                            modelId: draft.visionSecondary?.modelId || "",
                            apiKey: visionSecondaryApiKey,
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

            {/* Optional AI Image Generation Row (uses Figure / ImageGen cards!) */}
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
                    setDraft((p) => ({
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
                  <span>{imageGenEnabled && !imageGenCardId ? "自定义接口 ✓" : "自定义接口"}</span>
                  <span>{expandedDrawers.imageGen ? "▴" : "▾"}</span>
                </button>
              </div>
              {expandedDrawers.imageGen && (
                <RouteEndpointDrawer
                  slot="imageGen"
                  apiType={draft.imageGen?.apiType || "openai-images"}
                  baseUrl={draft.imageGen?.baseUrl || ""}
                  modelId={draft.imageGen?.modelId || ""}
                  apiKeyDraft={imageGenApiKey}
                  fetchedModels={imageGenProbe.fetchedModels}
                  connStatus={imageGenProbe.connStatus}
                  apiTypeOptions={IMAGE_GEN_API_TYPE_OPTIONS}
                  inheritLabel="关闭生图接口"
                  testing={testingKey === "imageGen"}
                  fetching={fetchingKey === "imageGen"}
                  onChangeApiType={(val) => {
                    setSlotCardRef("imageGen", "");
                    setDraft((p) => ({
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
                    setDraft((p) => ({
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
                    setDraft((p) => ({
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
                    void handleProbeExtra({
                      probeKey: "imageGen",
                      mode: "test",
                      apiType: (draft.imageGen?.apiType || "openai-images") as ImageGenApiType,
                      baseUrl: draft.imageGen?.baseUrl || "",
                      modelId: draft.imageGen?.modelId || "",
                      apiKey: imageGenApiKey,
                      routeSlot: "imageGen",
                      cardId: imageGenCardId || undefined,
                    })
                  }
                  onFetchModels={() =>
                    void handleProbeExtra({
                      probeKey: "imageGen",
                      mode: "fetch",
                      apiType: (draft.imageGen?.apiType || "openai-images") as ImageGenApiType,
                      baseUrl: draft.imageGen?.baseUrl || "",
                      modelId: draft.imageGen?.modelId || "",
                      apiKey: imageGenApiKey,
                      routeSlot: "imageGen",
                      cardId: imageGenCardId || undefined,
                    })
                  }
                />
              )}
            </div>
          </div>

          {/* 4. Gate & Sub-role Efforts */}
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <strong style={{ fontSize: 15 }}>4. 门禁与审校子角色推理复杂度</strong>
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
                      setDraft((p) => ({
                        ...p,
                        gateEfforts: { ...p.gateEfforts, [r.key]: next },
                      }))
                    }
                  />
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <ModelCardModal
        open={cardModalOpen}
        editingCard={editingCard}
        existingCards={modelCards}
        onClose={() => setCardModalOpen(false)}
        onSave={handleSaveCard}
      />
    </div>
  );
}
