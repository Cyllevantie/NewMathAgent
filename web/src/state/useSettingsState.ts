/* Settings state hook managing model profile persistence, connection testing, and model discovery. */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { profileResponseToSettings, settingsToBackendProfile } from "../api/adapters";
import {
  createModelCardApi,
  deleteModelCardApi,
  discoverProviderModels,
  fetchModelCards,
  fetchModelProfile,
  fetchStudioSettings,
  fetchWorkspaceModelProfile,
  previewModelProfile,
  saveModelProfile,
  saveStudioSettings,
  saveWorkspaceModelProfile,
  testModelConnection,
  updateModelCardApi,
  type BackendModelProfile,
  type BackendModelProfileResponse,
  type ModelCardSavePayload,
} from "../api/client";
import { createDefaultRouteOverrides, DEFAULT_MODEL_SETTINGS, GATE_ROLES, STAGES } from "../data/constants";
import type {
  ApiType,
  ConfirmMode,
  ConnStatusBadge,
  EffortLevel,
  EffortResolutionInfo,
  ModelCardItem,
  ModelSettings,
  RouteSlot,
  StageId,
} from "../types/studio";

export interface WorkspaceModelProfileState {
  settings: ModelSettings;
  rawProfile: BackendModelProfile;
  hasOverride: boolean;
}

function formatProviderError(raw: string, fallback = "请求接口失败"): string {
  const text = String(raw || "").trim();
  if (!text) return fallback;
  const low = text.toLowerCase();
  if (low.includes("no api key is configured") || low.includes("api key is required")) {
    return "请先填写 API Key";
  }
  if (
    low.includes("saved api key can only be reused") ||
    low.includes("not bound to the active provider endpoint") ||
    low.includes("not bound to this provider endpoint")
  ) {
    return "请求地址或协议已变更，请重新填写该接口的 API Key";
  }
  if (low.includes("non-loopback provider endpoints must use https")) {
    return "非本机请求地址必须使用 https://";
  }
  if (low.includes("provider url is invalid") || low.includes("use an http(s) provider url")) {
    return "请求地址格式无效，请填写完整 http(s):// 地址";
  }
  return text;
}

function defaultRecUnitEfforts(): Record<StageId, EffortLevel> {
  return STAGES.reduce(
    (acc, s) => {
      acc[s.id] = s.recEffort;
      return acc;
    },
    {} as Record<StageId, EffortLevel>,
  );
}

function defaultRecRoleEfforts(): Record<string, EffortLevel> {
  return GATE_ROLES.reduce(
    (acc, r) => {
      acc[r.key] = r.rec;
      return acc;
    },
    {} as Record<string, EffortLevel>,
  );
}

export function useSettingsState(showToast: (msg: string) => void) {
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [defaultOutputDir, setDefaultOutputDir] = useState("");
  const [defaultContest, setDefaultContest] = useState("mcm");
  const [defaultConfirmMode, setDefaultConfirmMode] = useState<ConfirmMode>("manual");
  const [modelSettings, setModelSettings] = useState<ModelSettings>(DEFAULT_MODEL_SETTINGS);
  const [modelCards, setModelCards] = useState<ModelCardItem[]>([]);
  const [recommendedUnitEfforts, setRecommendedUnitEfforts] = useState<Record<StageId, EffortLevel>>(
    defaultRecUnitEfforts,
  );
  const [recommendedRoleEfforts, setRecommendedRoleEfforts] = useState<Record<string, EffortLevel>>(
    defaultRecRoleEfforts,
  );
  const backendProfileRef = useRef<BackendModelProfile | null>(null);
  const modelSettingsRef = useRef(modelSettings);
  modelSettingsRef.current = modelSettings;
  const modelCardsRef = useRef(modelCards);
  modelCardsRef.current = modelCards;
  const [workspaceProfiles, setWorkspaceProfiles] = useState<Record<string, WorkspaceModelProfileState>>({});
  const workspaceProfilesRef = useRef(workspaceProfiles);
  workspaceProfilesRef.current = workspaceProfiles;
  const workspaceProfileSeqRef = useRef<Record<string, number>>({});

  const applyWorkspaceProfileResponse = useCallback(
    (projectId: string, resp: BackendModelProfileResponse & { has_override?: boolean }) => {
      if (!projectId || !resp?.profile) return;
      workspaceProfileSeqRef.current[projectId] = (workspaceProfileSeqRef.current[projectId] || 0) + 1;
      const mapped = profileResponseToSettings(resp, {
        ...modelSettingsRef.current,
        routeOverrides: createDefaultRouteOverrides(),
        connStatus: null,
        fetchedModels: [],
      });
      const primaryCardId = resp.profile.slotCardIds?.primary || "";
      const primaryCard = primaryCardId ? modelCardsRef.current.find((c) => c.id === primaryCardId) : undefined;
      if (primaryCard?.fetchedModels?.length) {
        mapped.fetchedModels = primaryCard.fetchedModels;
      }
      setWorkspaceProfiles((prev) => ({
        ...prev,
        [projectId]: {
          settings: mapped,
          rawProfile: resp.profile,
          hasOverride: Boolean(resp.has_override),
        },
      }));
    },
    [],
  );

  const refreshWorkspaceModelProfile = useCallback(
    async (projectId: string) => {
      if (!projectId) return null;
      const seq = (workspaceProfileSeqRef.current[projectId] || 0) + 1;
      workspaceProfileSeqRef.current[projectId] = seq;
      try {
        const resp = await fetchWorkspaceModelProfile(projectId);
        if (workspaceProfileSeqRef.current[projectId] !== seq) return resp;
        applyWorkspaceProfileResponse(projectId, resp);
        return resp;
      } catch {
        /* keep any cached workspace profile; the next switch/refresh retries */
        return null;
      }
    },
    [applyWorkspaceProfileResponse],
  );

  const refreshCachedWorkspacesUsingCard = useCallback(
    async (cardId: string) => {
      const ids = Object.entries(workspaceProfilesRef.current)
        .filter(([, entry]) => Object.values(entry.rawProfile.slotCardIds || {}).includes(cardId))
        .map(([id]) => id);
      await Promise.all(ids.map((id) => refreshWorkspaceModelProfile(id)));
    },
    [refreshWorkspaceModelProfile],
  );

  const refreshModelCards = useCallback(async () => {
    try {
      const res = await fetchModelCards();
      if (Array.isArray(res?.cards)) setModelCards(res.cards);
    } catch {
      /* backend may be offline or not yet restarted with cards endpoint */
    }
  }, []);

  const refreshModelProfile = useCallback(async () => {
    try {
      const resp = await fetchModelProfile();
      if (resp?.profile) {
        backendProfileRef.current = resp.profile;
        setModelSettings((prev) => profileResponseToSettings(resp, prev));
        if (resp.recommended_effort_by_unit) {
          setRecommendedUnitEfforts((prev) => ({
            ...prev,
            ...(resp.recommended_effort_by_unit as Partial<Record<StageId, EffortLevel>>),
          }));
        }
        if (resp.recommended_effort_by_role) {
          setRecommendedRoleEfforts((prev) => ({ ...prev, ...resp.recommended_effort_by_role }));
        }
      }
    } catch {
      /* retain local settings when unreachable */
    }
  }, []);

  const openSettings = useCallback(() => {
    setSettingsOpen(true);
    void refreshModelProfile();
    void refreshModelCards();
  }, [refreshModelCards, refreshModelProfile]);
  const closeSettings = useCallback(() => setSettingsOpen(false), []);

  useEffect(() => {
    let cancelled = false;
    void refreshModelProfile();
    void refreshModelCards();
    fetchStudioSettings()
      .then((resp) => {
        if (cancelled || !resp?.settings) return;
        if (resp.settings.default_output_dir) setDefaultOutputDir(resp.settings.default_output_dir);
        else setDefaultOutputDir("");
        if (resp.settings.default_contest) setDefaultContest(resp.settings.default_contest);
        if (resp.settings.default_confirm_mode) setDefaultConfirmMode(resp.settings.default_confirm_mode);
      })
      .catch(() => {
        /* keep local defaults when studio settings endpoint is offline */
      });
    return () => {
      cancelled = true;
    };
  }, [refreshModelCards, refreshModelProfile]);

  const patchSlotState = useCallback(
    (
      routeSlot: RouteSlot | undefined,
      patch: { connStatus?: ConnStatusBadge | null; fetchedModels?: string[]; fetchedListOpen?: boolean },
    ) => {
      if (!routeSlot) {
        setModelSettings((prev) => ({
          ...prev,
          ...(patch.connStatus !== undefined ? { connStatus: patch.connStatus } : {}),
          ...(patch.fetchedModels !== undefined ? { fetchedModels: patch.fetchedModels } : {}),
          ...(patch.fetchedListOpen !== undefined ? { fetchedListOpen: patch.fetchedListOpen } : {}),
        }));
        return;
      }
      setModelSettings((prev) => ({
        ...prev,
        routeOverrides: {
          ...prev.routeOverrides,
          [routeSlot]: {
            ...prev.routeOverrides[routeSlot],
            ...(patch.connStatus !== undefined ? { connStatus: patch.connStatus } : {}),
            ...(patch.fetchedModels !== undefined ? { fetchedModels: patch.fetchedModels } : {}),
          },
        },
      }));
    },
    [],
  );

  const runConnectionTest = useCallback(
    async (params: {
      baseUrl: string;
      apiType: ApiType;
      modelId: string;
      apiKey?: string;
      routeSlot?: RouteSlot;
      cardId?: string;
    }) => {
      const url = params.baseUrl.trim();
      if (!url) {
        patchSlotState(params.routeSlot, { connStatus: { cls: "badge-yellow", text: "请先填写请求地址" } });
        showToast("请先填写请求地址 (Base URL)");
        return;
      }
      const started = performance.now();
      try {
        const res = await testModelConnection({
          baseUrl: url,
          apiType: params.apiType,
          modelId: params.modelId.trim() || modelSettingsRef.current.primaryModel,
          apiKey: params.apiKey,
          routeSlot: params.routeSlot,
          cardId: params.cardId,
        });
        const ms = Math.max(12, Math.round(performance.now() - started));
        if (res.ok) {
          patchSlotState(params.routeSlot, { connStatus: { cls: "badge-green", text: `连通正常 · ${ms}ms` } });
          showToast(`接口连通正常（${ms}ms）`);
        } else {
          const msg = formatProviderError(res.error || "", "连接校验未通过，请检查地址、密钥与模型 ID");
          patchSlotState(params.routeSlot, { connStatus: { cls: "badge-yellow", text: msg } });
          showToast(msg);
        }
      } catch (err) {
        const msg = formatProviderError(err instanceof Error ? err.message : "", "无法连接到本地服务");
        patchSlotState(params.routeSlot, { connStatus: { cls: "badge-yellow", text: msg } });
        showToast(msg);
      }
    },
    [patchSlotState, showToast],
  );

  const runFetchModels = useCallback(
    async (params: { baseUrl: string; apiType: ApiType; apiKey?: string; routeSlot?: RouteSlot; cardId?: string }) => {
      const url = params.baseUrl.trim();
      if (!url) {
        patchSlotState(params.routeSlot, {
          fetchedModels: [],
          fetchedListOpen: false,
          connStatus: { cls: "badge-yellow", text: "请先填写请求地址" },
        });
        showToast("请先填写请求地址 (Base URL)");
        return;
      }
      try {
        const res = await discoverProviderModels({
          baseUrl: url,
          apiType: params.apiType,
          apiKey: params.apiKey,
          routeSlot: params.routeSlot,
          cardId: params.cardId,
        });
        if (res.ok && res.models.length > 0) {
          const uniq = Array.from(new Set(res.models));
          const curStatus = params.routeSlot
            ? modelSettingsRef.current.routeOverrides[params.routeSlot]?.connStatus
            : modelSettingsRef.current.connStatus;
          patchSlotState(params.routeSlot, {
            fetchedModels: uniq,
            fetchedListOpen: true,
            connStatus: curStatus?.cls === "badge-green" ? curStatus : null,
          });
          showToast(`已从接口获取 ${uniq.length} 个模型`);
          return;
        }
        if (res.ok) {
          patchSlotState(params.routeSlot, {
            fetchedModels: [],
            fetchedListOpen: false,
            connStatus: { cls: "badge-yellow", text: "接口未返回可用模型" },
          });
          showToast("接口已响应但未返回可用模型，可手动输入模型 ID");
          return;
        }
        const msg = formatProviderError(res.error || "", "获取模型列表失败，请检查地址、协议与 API Key");
        patchSlotState(params.routeSlot, {
          fetchedModels: [],
          fetchedListOpen: false,
          connStatus: { cls: "badge-yellow", text: msg },
        });
        showToast(`获取模型列表失败：${msg}`);
      } catch (err) {
        const msg = formatProviderError(err instanceof Error ? err.message : "", "获取模型列表失败");
        patchSlotState(params.routeSlot, {
          fetchedModels: [],
          fetchedListOpen: false,
          connStatus: { cls: "badge-yellow", text: msg },
        });
        showToast(`获取模型列表失败：${msg}`);
      }
    },
    [patchSlotState, showToast],
  );

  const toggleFetchedListOpen = useCallback(() => {
    setModelSettings((prev) => ({ ...prev, fetchedListOpen: !prev.fetchedListOpen }));
  }, []);

  const resetRecommendedEfforts = useCallback(() => {
    setModelSettings((prev) => ({
      ...prev,
      chatSubagentEffort: "medium",
      stageEfforts: { ...prev.stageEfforts, ...recommendedUnitEfforts },
      gateEfforts: { ...prev.gateEfforts, ...recommendedRoleEfforts },
    }));
    showToast("已恢复推荐推理复杂度");
  }, [recommendedRoleEfforts, recommendedUnitEfforts, showToast]);

  const previewDraftEfforts = useCallback(
    async (
      draftSettings: ModelSettings,
    ): Promise<{ effortResolutions: Record<string, EffortResolutionInfo>; supportedLevels: string[] } | null> => {
      try {
        const backendPayload = settingsToBackendProfile(draftSettings, backendProfileRef.current);
        const resp = await previewModelProfile(backendPayload);
        return {
          effortResolutions: resp.effort_resolutions || {},
          supportedLevels: resp.supported_levels || [],
        };
      } catch {
        return null;
      }
    },
    [],
  );

  const createModelCard = useCallback(
    async (payload: ModelCardSavePayload): Promise<ModelCardItem | null> => {
      try {
        const res = await createModelCardApi(payload);
        if (Array.isArray(res.cards)) setModelCards(res.cards);
        showToast(`已保存模型卡片「${res.card.name}」`);
        return res.card;
      } catch (err) {
        const msg = formatProviderError(err instanceof Error ? err.message : "", "保存模型卡片失败");
        showToast(msg);
        throw new Error(msg);
      }
    },
    [showToast],
  );

  const updateModelCard = useCallback(
    async (cardId: string, payload: ModelCardSavePayload): Promise<ModelCardItem | null> => {
      try {
        const res = await updateModelCardApi(cardId, payload);
        if (Array.isArray(res.cards)) {
          modelCardsRef.current = res.cards;
          setModelCards(res.cards);
        }
        await refreshCachedWorkspacesUsingCard(cardId);
        const syncedTotal = (res.syncedSlots?.length || 0) + (res.syncedWorkspaces?.length || 0);
        if (syncedTotal > 0) {
          await refreshModelProfile();
          showToast(`已更新卡片「${res.card.name}」并同步 ${syncedTotal} 处路由`);
        } else {
          showToast(`已更新模型卡片「${res.card.name}」`);
        }
        return res.card;
      } catch (err) {
        const msg = formatProviderError(err instanceof Error ? err.message : "", "更新模型卡片失败");
        showToast(msg);
        throw new Error(msg);
      }
    },
    [refreshCachedWorkspacesUsingCard, refreshModelProfile, showToast],
  );

  const removeModelCard = useCallback(
    async (cardId: string): Promise<boolean> => {
      try {
        const res = await deleteModelCardApi(cardId);
        if (Array.isArray(res.cards)) {
          modelCardsRef.current = res.cards;
          setModelCards(res.cards);
        }
        await refreshCachedWorkspacesUsingCard(cardId);
        if ((res.clearedSlots && res.clearedSlots.length > 0) || (res.clearedWorkspaces && res.clearedWorkspaces.length > 0)) {
          await refreshModelProfile();
        }
        showToast("已删除该模型卡片");
        return true;
      } catch (err) {
        const msg = formatProviderError(err instanceof Error ? err.message : "", "删除模型卡片失败");
        showToast(msg);
        return false;
      }
    },
    [refreshCachedWorkspacesUsingCard, refreshModelProfile, showToast],
  );

  const buildBackendProfile = useCallback(
    (draftSettings: ModelSettings): BackendModelProfile =>
      settingsToBackendProfile(draftSettings, backendProfileRef.current),
    [],
  );

  const saveAllSettings = useCallback(
    async (
      payload: {
        defaultOutputDir: string;
        defaultContest: string;
        defaultConfirmMode: ConfirmMode;
        modelSettings: ModelSettings;
        apiKey?: string;
        routeApiKeys?: Partial<Record<RouteSlot, string>> & Record<string, string | undefined>;
        extraSecrets?: { imageGenApiKey?: string; visionApiKey?: string; visionSecondaryApiKey?: string };
      },
      options?: { closeModal?: boolean; successToast?: string },
    ): Promise<boolean> => {
      const [studioResult, profileResult] = await Promise.allSettled([
        saveStudioSettings({
          default_output_dir: payload.defaultOutputDir || defaultOutputDir,
          default_contest: payload.defaultContest,
          default_confirm_mode: payload.defaultConfirmMode,
        }),
        (async () => {
          const backendPayload = settingsToBackendProfile(payload.modelSettings, backendProfileRef.current);
          return saveModelProfile(
            backendPayload,
            payload.apiKey,
            payload.routeApiKeys as Record<string, string> | undefined,
            payload.extraSecrets,
          );
        })(),
      ]);
      if (studioResult.status === "rejected") {
        const errText = studioResult.reason instanceof Error ? studioResult.reason.message : "";
        showToast(`保存目录/赛事默认配置失败：${errText || "请检查输出目录路径"}`);
        return false;
      }
      setDefaultOutputDir(payload.defaultOutputDir || defaultOutputDir);
      setDefaultContest(payload.defaultContest);
      setDefaultConfirmMode(payload.defaultConfirmMode);
      if (profileResult.status === "rejected") {
        const errText = profileResult.reason instanceof Error ? profileResult.reason.message : "";
        const msg = formatProviderError(errText, "保存模型配置失败");
        setModelSettings((prev) => ({ ...prev, connStatus: { cls: "badge-yellow", text: msg } }));
        showToast(`保存失败：${msg}`);
        return false;
      }
      const resp = profileResult.value;
      if (resp?.profile) {
        backendProfileRef.current = resp.profile;
        setModelSettings(profileResponseToSettings(resp, { ...payload.modelSettings, connStatus: null }));
      } else {
        setModelSettings(payload.modelSettings);
      }
      void refreshModelCards();
      if (options?.closeModal !== false) {
        setSettingsOpen(false);
      }
      showToast(options?.successToast || "设置已保存");
      return true;
    },
    [defaultOutputDir, refreshModelCards, showToast],
  );

  const saveWorkspaceSettings = useCallback(
    async (
      projectId: string,
      payload: {
        defaultOutputDir: string;
        defaultContest: string;
        defaultConfirmMode: ConfirmMode;
        modelSettings: ModelSettings;
        apiKey?: string;
        routeApiKeys?: Partial<Record<RouteSlot, string>> & Record<string, string | undefined>;
        extraSecrets?: { imageGenApiKey?: string; visionApiKey?: string; visionSecondaryApiKey?: string };
      },
      options?: { closeModal?: boolean; successToast?: string },
    ): Promise<boolean> => {
      const cachedWorkspaceProfile = workspaceProfilesRef.current[projectId];
      const existingProfile = cachedWorkspaceProfile?.hasOverride
        ? cachedWorkspaceProfile.rawProfile
        : backendProfileRef.current;
      const [studioResult, profileResult] = await Promise.allSettled([
        saveStudioSettings({
          default_output_dir: payload.defaultOutputDir || defaultOutputDir,
          default_contest: payload.defaultContest,
          default_confirm_mode: payload.defaultConfirmMode,
        }),
        (async () => {
          const backendPayload = settingsToBackendProfile(payload.modelSettings, existingProfile);
          return saveWorkspaceModelProfile(
            projectId,
            backendPayload,
            payload.apiKey,
            payload.routeApiKeys as Record<string, string> | undefined,
            payload.extraSecrets,
          );
        })(),
      ]);
      if (studioResult.status === "rejected") {
        const errText = studioResult.reason instanceof Error ? studioResult.reason.message : "";
        showToast(`保存目录/赛事默认配置失败：${errText || "请检查输出目录路径"}`);
        return false;
      }
      setDefaultOutputDir(payload.defaultOutputDir || defaultOutputDir);
      setDefaultContest(payload.defaultContest);
      setDefaultConfirmMode(payload.defaultConfirmMode);
      if (profileResult.status === "rejected") {
        const errText = profileResult.reason instanceof Error ? profileResult.reason.message : "";
        const msg = formatProviderError(errText, "保存当前工作区模型配置失败");
        showToast(`保存失败：${msg}`);
        return false;
      }
      applyWorkspaceProfileResponse(projectId, profileResult.value);
      void refreshModelCards();
      if (options?.closeModal !== false) {
        setSettingsOpen(false);
      }
      showToast(options?.successToast || "已保存到当前工作区");
      return true;
    },
    [applyWorkspaceProfileResponse, defaultOutputDir, refreshModelCards, showToast],
  );

  return useMemo(
    () => ({
      settingsOpen,
      openSettings,
      closeSettings,
      defaultOutputDir,
      setDefaultOutputDir,
      defaultContest,
      defaultConfirmMode,
      modelSettings,
      modelSettingsRef,
      workspaceProfiles,
      applyWorkspaceProfileResponse,
      refreshWorkspaceModelProfile,
      saveWorkspaceSettings,
      modelCards,
      refreshModelCards,
      refreshModelProfile,
      createModelCard,
      updateModelCard,
      removeModelCard,
      previewDraftEfforts,
      buildBackendProfile,
      recommendedUnitEfforts,
      recommendedRoleEfforts,
      saveAllSettings,
      resetRecommendedEfforts,
      runConnectionTest,
      runFetchModels,
      toggleFetchedListOpen,
    }),
    [
      applyWorkspaceProfileResponse,
      buildBackendProfile,
      closeSettings,
      createModelCard,
      defaultConfirmMode,
      defaultContest,
      defaultOutputDir,
      modelCards,
      modelSettings,
      openSettings,
      previewDraftEfforts,
      recommendedRoleEfforts,
      recommendedUnitEfforts,
      refreshModelCards,
      refreshModelProfile,
      refreshWorkspaceModelProfile,
      removeModelCard,
      resetRecommendedEfforts,
      runConnectionTest,
      runFetchModels,
      saveAllSettings,
      saveWorkspaceSettings,
      settingsOpen,
      toggleFetchedListOpen,
      updateModelCard,
      workspaceProfiles,
    ],
  );
}
