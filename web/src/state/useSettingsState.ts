/* Settings state hook managing model profile persistence, connection testing, and model discovery. */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { profileResponseToSettings, settingsToBackendProfile } from "../api/adapters";
import {
  createModelCardApi,
  deleteModelCardApi,
  fetchModelCards,
  fetchModelProfile,
  fetchStudioSettings,
  fetchWorkspaceModelProfile,
  saveModelProfile,
  saveStudioSettings,
  saveWorkspaceModelProfile,
  updateModelCardApi,
  type BackendModelProfile,
  type BackendModelProfileResponse,
  type ModelCardSavePayload,
} from "../api/client";
import { createDefaultRouteOverrides, DEFAULT_MODEL_SETTINGS, GATE_ROLES, STAGES } from "../data/constants";
import type {
  ConfirmMode,
  EffortLevel,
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
      if (!r.inherit) acc[r.key] = r.rec;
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
  const profileRequest = useRef(0);
  const defaultsRevision = useRef(0);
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
    const request = ++profileRequest.current;
    try {
      const resp = await fetchModelProfile();
      if (request !== profileRequest.current) return;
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
    const revision = defaultsRevision.current;
    fetchStudioSettings()
      .then((resp) => {
        if (cancelled || revision !== defaultsRevision.current || !resp?.settings) return;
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
        extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string };
      },
      options?: { closeModal?: boolean; successToast?: string; saveModel?: boolean; saveDefaults?: boolean },
    ): Promise<boolean> => {
      if (options?.saveDefaults !== false) {
        defaultsRevision.current++;
        try {
          const { settings } = await saveStudioSettings({
            default_output_dir: payload.defaultOutputDir,
            default_contest: payload.defaultContest,
            default_confirm_mode: payload.defaultConfirmMode,
          });
          defaultsRevision.current++;
          setDefaultOutputDir(settings.default_output_dir || "");
          setDefaultContest(settings.default_contest || payload.defaultContest);
          setDefaultConfirmMode(settings.default_confirm_mode || payload.defaultConfirmMode);
        } catch (err) {
          showToast("保存常规偏好失败：" + (err instanceof Error ? err.message : "请检查输出目录路径"));
          return false;
        }
      }
      if (options?.saveModel === false) {
        if (options.closeModal !== false) setSettingsOpen(false);
        showToast(options.successToast || "常规偏好已保存");
        return true;
      }
      let resp: BackendModelProfileResponse;
      profileRequest.current++;
      try {
        resp = await saveModelProfile(
          settingsToBackendProfile(payload.modelSettings, backendProfileRef.current),
          payload.apiKey,
          payload.routeApiKeys as Record<string, string> | undefined,
          payload.extraSecrets,
        );
      } catch (err) {
        const msg = formatProviderError(err instanceof Error ? err.message : "", "保存模型配置失败");
        setModelSettings((prev) => ({ ...prev, connStatus: { cls: "badge-yellow", text: msg } }));
        showToast((options?.saveDefaults === false ? "" : "常规偏好已保存，") + "模型保存失败：" + msg);
        return false;
      }
      profileRequest.current++;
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
    [refreshModelCards, showToast],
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
        extraSecrets?: { visionApiKey?: string; visionSecondaryApiKey?: string };
      },
      options?: { closeModal?: boolean; successToast?: string },
    ): Promise<boolean> => {
      const cachedWorkspaceProfile = workspaceProfilesRef.current[projectId];
      const existingProfile = cachedWorkspaceProfile?.hasOverride
        ? cachedWorkspaceProfile.rawProfile
        : backendProfileRef.current;
      // Workspace-scoped save only persists the workspace model profile. It must never
      // rewrite the global studio defaults (output dir / contest / confirm mode).
      let profileResult: PromiseSettledResult<BackendModelProfileResponse & { has_override: boolean; project_id: string }>;
      try {
        const backendPayload = settingsToBackendProfile(payload.modelSettings, existingProfile);
        profileResult = {
          status: "fulfilled",
          value: await saveWorkspaceModelProfile(
            projectId,
            backendPayload,
            payload.apiKey,
            payload.routeApiKeys as Record<string, string> | undefined,
            payload.extraSecrets,
          ),
        };
      } catch (reason) {
        profileResult = { status: "rejected", reason };
      }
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
    [applyWorkspaceProfileResponse, refreshModelCards, showToast],
  );

  return useMemo(
    () => ({
      settingsOpen,
      openSettings,
      closeSettings,
      defaultOutputDir,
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
      createModelCard,
      updateModelCard,
      removeModelCard,
      buildBackendProfile,
      recommendedUnitEfforts,
      recommendedRoleEfforts,
      saveAllSettings,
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
      recommendedRoleEfforts,
      recommendedUnitEfforts,
      refreshModelCards,
      refreshWorkspaceModelProfile,
      removeModelCard,
      saveAllSettings,
      saveWorkspaceSettings,
      settingsOpen,
      updateModelCard,
      workspaceProfiles,
    ],
  );
}
