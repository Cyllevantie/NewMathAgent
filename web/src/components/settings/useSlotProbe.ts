/* Hook encapsulating per-slot model connection tests, model discovery, and probe busy state. */

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { discoverProviderModels, testModelConnection } from "../../api/client";
import type { ApiType, ModelSettings, RouteSlot } from "../../types/studio";
import { normalizeEndpointUrl, type LocalSlotProbe, type ModelConfigDraftKeys } from "./slotHelpers";

export interface SlotProbeRequest {
  probeKey: string;
  mode: "test" | "fetch";
  apiType: ApiType;
  baseUrl: string;
  modelId: string;
  apiKey?: string;
  routeSlot?: string;
  cardId?: string;
}

function buildSlotFingerprints(draft: ModelSettings, keys: ModelConfigDraftKeys): Record<string, string> {
  const pApi = draft.apiType || "openai-chat-completions";
  const pUrl = normalizeEndpointUrl(draft.baseUrl);
  const pModel = (draft.primaryModel || "").trim();
  const pKey = (keys.apiKey || "").trim();
  const pCard = draft.slotCardIds?.primary || "";
  const pBound = draft.apiKeyBound ? `1:${draft.apiKeyMasked || ""}` : "0";
  const primaryFp = [pApi, pUrl, pModel, pKey, pCard, pBound].join("\u0000");

  const routeFp = (slot: RouteSlot, rawModel: string): string => {
    const ov = draft.routeOverrides?.[slot];
    const effApi = ov?.apiType || pApi;
    const effUrl = normalizeEndpointUrl(ov?.baseUrl) || pUrl;
    const effModel = (rawModel || "").trim() || pModel;
    const routeKey = (keys.routeApiKeys?.[slot] || "").trim();
    const samePrimary = effUrl === pUrl && effApi === pApi;
    const effKey = routeKey || (samePrimary ? pKey : "");
    const effCard = draft.slotCardIds?.[slot] || (samePrimary && !ov?.apiKeyBound ? pCard : "");
    const effBound = ov?.apiKeyBound ? `1:${ov.apiKeyMasked || ""}` : samePrimary ? pBound : "0";
    return [effApi, effUrl, effModel, effKey, effCard, effBound].join("\u0000");
  };

  const u4Ov = draft.routeOverrides?.U4;
  const u4Api = u4Ov?.apiType || pApi;
  const u4Url = normalizeEndpointUrl(u4Ov?.baseUrl) || pUrl;
  const u4Model = (draft.stageModels?.U4 || "").trim() || pModel;
  const u4RouteKey = (keys.routeApiKeys?.U4 || "").trim();
  const u4SamePrimary = u4Url === pUrl && u4Api === pApi;
  const u4Bound = u4Ov?.apiKeyBound ? `1:${u4Ov.apiKeyMasked || ""}` : u4SamePrimary ? pBound : "0";
  const u4Card = draft.slotCardIds?.U4 || (u4SamePrimary && !u4Ov?.apiKeyBound ? pCard : "");

  const artistFp = (aid: "artist_1" | "artist_2" | "artist_3" | "artist_4"): string => {
    const cur = draft.figureArtistModels?.[aid];
    const effApi = cur?.apiType || u4Api;
    const effUrl = normalizeEndpointUrl(cur?.baseUrl) || u4Url;
    const effModel = (cur?.modelId || "").trim() || u4Model;
    const directKey = (keys.artistKeys?.[aid] || "").trim();
    const sameU4 = effUrl === u4Url && effApi === u4Api;
    const samePrimary = effUrl === pUrl && effApi === pApi;
    const effKey = directKey || (sameU4 && u4RouteKey ? u4RouteKey : "") || (samePrimary ? pKey : "");
    const effCard =
      draft.slotCardIds?.[aid] ||
      (sameU4 && !cur?.apiKeyBound ? u4Card : samePrimary && !cur?.apiKeyBound ? pCard : "");
    const effBound = cur?.apiKeyBound
      ? `1:${cur.apiKeyMasked || ""}`
      : sameU4
        ? u4Bound
        : samePrimary
          ? pBound
          : "0";
    return [effApi, effUrl, effModel, effKey, effCard, effBound].join("\u0000");
  };

  const visUsePrimary = draft.visionPrimary?.usePrimaryProvider !== false;
  const visRawUrl = normalizeEndpointUrl(draft.visionPrimary?.baseUrl);
  const visRawApi = draft.visionPrimary?.apiType || "";
  const visLegacyInheritsEndpoint = !visUsePrimary && !visRawUrl && !visRawApi;
  const visEffApi = visUsePrimary ? pApi : visRawApi || (visRawUrl ? "openai-chat-completions" : pApi);
  const visEffUrl = visUsePrimary || visLegacyInheritsEndpoint ? pUrl : visRawUrl;
  const visEffModel = visUsePrimary ? pModel : (draft.visionPrimary?.modelId || "").trim();
  const visSamePrimary =
    visUsePrimary || visLegacyInheritsEndpoint || (Boolean(pUrl) && visEffUrl === pUrl && visEffApi === pApi);
  const visDirectKey = (keys.visionApiKey || "").trim();
  const visEffKey = visDirectKey || (visSamePrimary ? pKey : "");
  const visCard = (visUsePrimary ? "" : draft.slotCardIds?.vision || "") || (visSamePrimary ? pCard : "");
  const visBound = draft.visionPrimary?.apiKeyBound
    ? `1:${draft.visionPrimary.apiKeyMasked || ""}`
    : visSamePrimary
      ? pBound
      : "0";
  const visionFp = [visUsePrimary ? "1" : "0", visEffApi, visEffUrl, visEffModel, visEffKey, visCard, visBound].join(
    "\u0000",
  );

  const sec = draft.visionSecondary;
  const reuseMain = !sec?.modelId && !sec?.baseUrl && !sec?.apiType;
  const secEffApi = reuseMain ? visEffApi : sec?.apiType || "openai-chat-completions";
  const secEffUrl = reuseMain ? visEffUrl : normalizeEndpointUrl(sec?.baseUrl);
  const secEffModel = reuseMain ? visEffModel : (sec?.modelId || "").trim();
  const secSameMain = reuseMain || (Boolean(visEffUrl) && secEffUrl === visEffUrl && secEffApi === visEffApi);
  const secSamePrimary = Boolean(pUrl) && secEffUrl === pUrl && secEffApi === pApi;
  const secDirectKey = (keys.visionSecondaryApiKey || "").trim();
  const secEffKey = secDirectKey || (secSameMain ? visEffKey : "") || (secSamePrimary ? pKey : "");
  const secCard =
    (reuseMain ? "" : draft.slotCardIds?.visionSecondary || "") ||
    (secSameMain ? visCard : "") ||
    (secSamePrimary ? pCard : "");
  const secBound = sec?.apiKeyBound ? `1:${sec.apiKeyMasked || ""}` : reuseMain ? visBound : "0";
  const visionSecondaryFp = [
    reuseMain ? "1" : "0",
    secEffApi,
    secEffUrl,
    secEffModel,
    secEffKey,
    secCard,
    secBound,
  ].join("\u0000");

  const a1 = artistFp("artist_1");
  const a2 = artistFp("artist_2");
  const a3 = artistFp("artist_3");
  const a4 = artistFp("artist_4");

  return {
    primary: primaryFp,
    chat: routeFp("chat", draft.chatSubagentModel || ""),
    U1: routeFp("U1", draft.stageModels?.U1 || ""),
    U2: routeFp("U2", draft.stageModels?.U2 || ""),
    U3: routeFp("U3", draft.stageModels?.U3 || ""),
    U4: routeFp("U4", draft.stageModels?.U4 || ""),
    U5: routeFp("U5", draft.stageModels?.U5 || ""),
    artist_1: a1,
    artist_2: a2,
    artist_3: a3,
    artist_4: a4,
    artist_shared: [a1, a2, a3, a4].join("\u0001"),
    vision: visionFp,
    visionSecondary: visionSecondaryFp,
  };
}

export function useSlotProbe(params: {
  draft: ModelSettings;
  keys: ModelConfigDraftKeys;
  projectId?: string;
  showToast?: (msg: string) => void;
}) {
  const { projectId, showToast, draft, keys } = params;
  const [testingKeys, setTestingKeys] = useState<Set<string>>(() => new Set());
  const [fetchingKeys, setFetchingKeys] = useState<Set<string>>(() => new Set());
  const [slotProbes, setSlotProbes] = useState<Record<string, LocalSlotProbe>>({});

  const mountedRef = useRef(true);
  const prevProjectIdRef = useRef(projectId);
  const fingerprintsRef = useRef<Record<string, string>>(buildSlotFingerprints(draft, keys));
  const slotRevisionsRef = useRef<Record<string, number>>({});
  const nextReqIdRef = useRef(0);
  const activeReqIdsRef = useRef<Map<string, number>>(new Map());

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  // A successful test describes the exact model, gateway and credentials tested.
  // Invalidate only the slots whose effective config (or inherited parent) actually changed.
  useLayoutEffect(() => {
    const nextFingerprints = buildSlotFingerprints(draft, keys);
    const projectChanged = prevProjectIdRef.current !== projectId;
    prevProjectIdRef.current = projectId;
    const prevFingerprints = fingerprintsRef.current;
    const changedSlots: string[] = [];
    const allKeys = new Set([...Object.keys(prevFingerprints), ...Object.keys(nextFingerprints)]);
    for (const key of allKeys) {
      if (projectChanged || prevFingerprints[key] !== nextFingerprints[key]) {
        changedSlots.push(key);
        slotRevisionsRef.current[key] = (slotRevisionsRef.current[key] || 0) + 1;
        activeReqIdsRef.current.delete(`test:${key}`);
        activeReqIdsRef.current.delete(`fetch:${key}`);
      }
    }
    fingerprintsRef.current = nextFingerprints;

    if (changedSlots.length === 0) return;

    const changedSet = new Set(changedSlots);
    setTestingKeys((prev) => {
      let mutated = false;
      const next = new Set(prev);
      for (const key of changedSet) {
        if (next.delete(key)) mutated = true;
      }
      return mutated ? next : prev;
    });
    setFetchingKeys((prev) => {
      let mutated = false;
      const next = new Set(prev);
      for (const key of changedSet) {
        if (next.delete(key)) mutated = true;
      }
      return mutated ? next : prev;
    });
    setSlotProbes((prev) => {
      let mutated = false;
      const next = { ...prev };
      for (const key of changedSet) {
        if (next[key]?.connStatus) {
          next[key] = { ...next[key], connStatus: null };
          mutated = true;
        }
      }
      return mutated ? next : prev;
    });
  }, [
    projectId,
    draft.apiType,
    draft.baseUrl,
    draft.primaryModel,
    draft.apiKeyBound,
    draft.apiKeyMasked,
    draft.chatSubagentModel,
    draft.stageModels,
    draft.routeOverrides,
    draft.figureArtistModels,
    draft.visionPrimary,
    draft.visionSecondary,
    draft.slotCardIds,
    keys,
  ]);

  const setBusyKey = useCallback((kind: "test" | "fetch", key: string, on: boolean) => {
    const setter = kind === "test" ? setTestingKeys : setFetchingKeys;
    setter((prev) => {
      const next = new Set(prev);
      if (on) next.add(key);
      else next.delete(key);
      return next;
    });
  }, []);

  const isTesting = useCallback((key: string) => testingKeys.has(key), [testingKeys]);
  const isFetching = useCallback((key: string) => fetchingKeys.has(key), [fetchingKeys]);

  const patchProbe = useCallback((key: string, patch: Partial<LocalSlotProbe>) => {
    setSlotProbes((prev) => ({
      ...prev,
      [key]: {
        fetchedModels: prev[key]?.fetchedModels || [],
        connStatus: prev[key]?.connStatus || null,
        ...patch,
      },
    }));
  }, []);

  const handleProbeSlot = useCallback(
    async (req: SlotProbeRequest) => {
      const url = req.baseUrl.trim();
      if (!url) {
        patchProbe(req.probeKey, { connStatus: { cls: "badge-yellow", text: "请先填写请求地址" } });
        showToast?.("请先填写请求地址 (Base URL)");
        return;
      }
      if (req.mode === "test" && !req.modelId.trim()) {
        patchProbe(req.probeKey, { connStatus: { cls: "badge-yellow", text: "请先选择或填写模型 ID" } });
        showToast?.("请先选择或填写模型 ID");
        return;
      }

      const busyKey = `${req.mode}:${req.probeKey}`;
      const slotRevision = slotRevisionsRef.current[req.probeKey] || 0;
      const reqId = ++nextReqIdRef.current;
      activeReqIdsRef.current.set(busyKey, reqId);
      setBusyKey(req.mode, req.probeKey, true);

      const isCurrent = () =>
        mountedRef.current &&
        (slotRevisionsRef.current[req.probeKey] || 0) === slotRevision &&
        activeReqIdsRef.current.get(busyKey) === reqId;

      const t0 = performance.now();
      try {
        if (req.mode === "fetch") {
          const res = await discoverProviderModels({
            baseUrl: url,
            apiType: req.apiType,
            apiKey: req.apiKey,
            routeSlot: req.routeSlot,
            projectId,
            cardId: req.cardId,
          });
          if (!isCurrent()) return;
          if (res.ok && res.models.length > 0) {
            const uniq = Array.from(new Set(res.models));
            patchProbe(req.probeKey, {
              fetchedModels: uniq,
              connStatus: { cls: "badge-green", text: `获取 ${uniq.length} 个模型` },
            });
            showToast?.(`已从接口获取 ${uniq.length} 个模型`);
          } else {
            const msg = res.error || "接口未返回可用模型";
            patchProbe(req.probeKey, {
              fetchedModels: [],
              connStatus: { cls: "badge-yellow", text: msg },
            });
            showToast?.(msg);
          }
        } else {
          const res = await testModelConnection({
            baseUrl: url,
            apiType: req.apiType,
            modelId: req.modelId.trim(),
            apiKey: req.apiKey,
            routeSlot: req.routeSlot,
            projectId,
            cardId: req.cardId,
          });
          if (!isCurrent()) return;
          const ms = Math.round(res.latency_ms ?? performance.now() - t0);
          if (res.ok) {
            const dim = res.width && res.height ? `${res.width}×${res.height} · ` : "";
            patchProbe(req.probeKey, {
              connStatus: { cls: "badge-green", text: `连通正常 (${dim}${ms}ms)` },
            });
            showToast?.(`接口连通正常（${ms}ms）`);
          } else {
            const msg = res.error || "连通测试失败";
            patchProbe(req.probeKey, {
              connStatus: { cls: "badge-yellow", text: msg },
            });
            showToast?.(msg);
          }
        }
      } catch (err) {
        if (!isCurrent()) return;
        const msg = err instanceof Error ? err.message : "请求接口失败";
        patchProbe(req.probeKey, {
          connStatus: { cls: "badge-yellow", text: msg },
        });
        showToast?.(msg);
      } finally {
        if (activeReqIdsRef.current.get(busyKey) === reqId) {
          activeReqIdsRef.current.delete(busyKey);
          if (mountedRef.current) setBusyKey(req.mode, req.probeKey, false);
        }
      }
    },
    [patchProbe, projectId, setBusyKey, showToast],
  );

  return {
    slotProbes,
    setSlotProbes,
    patchProbe,
    isTesting,
    isFetching,
    handleProbeSlot,
  };
}
