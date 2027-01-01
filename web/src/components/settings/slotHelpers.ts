/* Pure helpers and shared types for ModelConfigSections slot matching, endpoint-bound API key resolution, and card refs. */

import { createEmptyRouteOverride } from "../../data/constants";
import type {
  ApiType,
  ConnStatusBadge,
  ModelCardItem,
  ModelSettings,
  RouteProviderOverride,
  RouteSlot,
} from "../../types/studio";

export const ARTIST_IDS = ["artist_1", "artist_2", "artist_3", "artist_4"] as const;
export type ArtistId = (typeof ARTIST_IDS)[number];

export interface LocalSlotProbe {
  fetchedModels: string[];
  connStatus: ConnStatusBadge | null;
}

export interface ModelConfigDraftKeys {
  apiKey: string;
  routeApiKeys: Partial<Record<RouteSlot, string>>;
  artistKeys: Record<string, string>;
  visionApiKey: string;
  visionSecondaryApiKey: string;
}

export function createEmptyModelConfigKeys(): ModelConfigDraftKeys {
  return {
    apiKey: "",
    routeApiKeys: {},
    artistKeys: {},
    visionApiKey: "",
    visionSecondaryApiKey: "",
  };
}

export type ModelPanel = "cards" | "primary" | "stages" | "figures" | "gates";

export function visionConfigIssue(draft: ModelSettings): string {
  const primary = draft.visionPrimary;
  if (primary?.enabled === false) return "";
  if (primary && !primary.usePrimaryProvider && (!primary.modelId.trim() || !primary.baseUrl.trim())) {
    return "请补全主视觉模型 ID 和请求地址，或恢复沿用主模型";
  }
  const second = draft.visionSecondary;
  if (second && (second.modelId || second.apiType || second.baseUrl) && (!second.modelId.trim() || !second.baseUrl.trim())) {
    return "请补全第二视觉模型 ID 和请求地址，或恢复复用主视觉";
  }
  return "";
}

export function normalizeEndpointUrl(url: string | undefined): string {
  return (url || "").trim().replace(/\/+$/, "").toLowerCase();
}

export function resolveRouteProbeApiKey(params: {
  routeKey?: string;
  effBaseUrl: string;
  effApiType: string;
  primaryBaseUrl: string;
  primaryApiType: string;
  primaryApiKey?: string;
}): string {
  const direct = (params.routeKey || "").trim();
  if (direct) return direct;
  const effBase = normalizeEndpointUrl(params.effBaseUrl);
  const effApi = (params.effApiType || "").trim();
  const pBase = normalizeEndpointUrl(params.primaryBaseUrl);
  const pApi = (params.primaryApiType || "").trim();
  if (effBase === pBase && effApi === pApi) {
    return (params.primaryApiKey || "").trim();
  }
  return "";
}

export function resolveArtistProbeApiKey(params: {
  artistKey?: string;
  effBaseUrl: string;
  effApiType: string;
  u4BaseUrl: string;
  u4ApiType: string;
  u4RouteKey?: string;
  primaryBaseUrl: string;
  primaryApiType: string;
  primaryApiKey?: string;
}): string {
  const direct = (params.artistKey || "").trim();
  if (direct) return direct;
  const effBase = normalizeEndpointUrl(params.effBaseUrl);
  const effApi = (params.effApiType || "").trim();
  const u4Base = normalizeEndpointUrl(params.u4BaseUrl);
  const u4Api = (params.u4ApiType || "").trim();
  const u4Key = (params.u4RouteKey || "").trim();
  if (effBase === u4Base && effApi === u4Api && u4Key) {
    return u4Key;
  }
  const pBase = normalizeEndpointUrl(params.primaryBaseUrl);
  const pApi = (params.primaryApiType || "").trim();
  if (effBase === pBase && effApi === pApi) {
    return (params.primaryApiKey || "").trim();
  }
  return "";
}

export function isSlotCustomized(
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

export function findMatchingCardId(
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
  const urlNorm = normalizeEndpointUrl(baseUrl);
  const mid = modelId.trim();
  if (!urlNorm || !mid) return "";
  const hit = cards.find(
    (c) =>
      c.apiType === apiType &&
      normalizeEndpointUrl(c.baseUrl) === urlNorm &&
      c.modelId.trim() === mid,
  );
  return hit ? hit.id : "";
}

export function stripDeletedCardFromSlotRefs(
  slotCardIds: Record<string, string> | undefined,
  cardId: string,
): { changed: boolean; nextRefs: Record<string, string> } {
  const cur = slotCardIds || {};
  let changed = false;
  const nextRefs: Record<string, string> = {};
  for (const [slot, cid] of Object.entries(cur)) {
    if (cid === cardId) {
      changed = true;
    } else {
      nextRefs[slot] = cid;
    }
  }
  return { changed, nextRefs };
}

export function applyCardToPrimaryDraft(prev: ModelSettings, card: ModelCardItem): ModelSettings {
  return {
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
  };
}

export function applyCardToRouteSlotDraft(
  prev: ModelSettings,
  slot: RouteSlot,
  card: ModelCardItem | null,
): ModelSettings {
  const nextRefs = { ...(prev.slotCardIds || {}) };
  if (!card) {
    delete nextRefs[slot];
    const nextRoutes = { ...prev.routeOverrides, [slot]: createEmptyRouteOverride() };
    return slot === "chat"
      ? { ...prev, chatSubagentModel: "", routeOverrides: nextRoutes, slotCardIds: nextRefs }
      : { ...prev, stageModels: { ...prev.stageModels, [slot]: "" }, routeOverrides: nextRoutes, slotCardIds: nextRefs };
  }
  const distinct =
    normalizeEndpointUrl(card.baseUrl) !== normalizeEndpointUrl(prev.baseUrl) || card.apiType !== prev.apiType;
  const nextOv: RouteProviderOverride = {
    apiType: distinct ? (card.apiType as ApiType) : "",
    baseUrl: distinct ? card.baseUrl : "",
    apiKeyMasked: card.apiKeyMasked,
    apiKeyBound: card.apiKeyBound,
    usesCustomEndpoint: distinct,
    fetchedModels: card.fetchedModels || [],
    connStatus: null,
  };
  nextRefs[slot] = card.id;
  return slot === "chat"
    ? { ...prev, chatSubagentModel: card.modelId, routeOverrides: { ...prev.routeOverrides, chat: nextOv }, slotCardIds: nextRefs }
    : {
        ...prev,
        stageModels: { ...prev.stageModels, [slot]: card.modelId },
        routeOverrides: { ...prev.routeOverrides, [slot]: nextOv },
        slotCardIds: nextRefs,
      };
}

export function applyArtistsBatchDraft(
  prev: ModelSettings,
  targets: readonly ArtistId[],
  updater: (cur: { modelId: string; baseUrl?: string; apiType?: ApiType }) => {
    modelId: string;
    baseUrl?: string;
    apiType?: ApiType;
  } | null,
  cardId?: string | null,
): ModelSettings {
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
}
