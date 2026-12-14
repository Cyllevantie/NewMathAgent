/* Settings state hook managing model profile persistence, connection testing, and model discovery. */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { profileResponseToSettings, settingsToBackendProfile } from "../api/adapters";
import {
  discoverProviderModels,
  fetchModelProfile,
  fetchStudioSettings,
  saveModelProfile,
  saveStudioSettings,
  testModelConnection,
  type BackendModelProfile,
} from "../api/client";
import { DEFAULT_MODEL_SETTINGS, GATE_ROLES, STAGES } from "../data/constants";
import type { ApiType, ConfirmMode, ConnStatusBadge, EffortLevel, ModelSettings, RouteSlot, StageId } from "../types/studio";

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
  const [recommendedUnitEfforts, setRecommendedUnitEfforts] = useState<Record<StageId, EffortLevel>>(
    defaultRecUnitEfforts,
  );
  const [recommendedRoleEfforts, setRecommendedRoleEfforts] = useState<Record<string, EffortLevel>>(
    defaultRecRoleEfforts,
  );
  const backendProfileRef = useRef<BackendModelProfile | null>(null);
  const modelSettingsRef = useRef(modelSettings);
  modelSettingsRef.current = modelSettings;

  const openSettings = useCallback(() => setSettingsOpen(true), []);
  const closeSettings = useCallback(() => setSettingsOpen(false), []);

  useEffect(() => {
    let cancelled = false;
    fetchModelProfile()
      .then((resp) => {
        if (!cancelled && resp?.profile) {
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
      })
      .catch(() => {
        /* retain default local settings when backend profile is unreachable */
      });
    fetchStudioSettings()
      .then((resp) => {
        if (cancelled || !resp?.settings) return;
        const resolved = resp.settings.default_output_dir || resp.resolved_default_output_dir;
        if (resolved) setDefaultOutputDir(resolved);
        if (resp.settings.default_contest) setDefaultContest(resp.settings.default_contest);
        if (resp.settings.default_confirm_mode) setDefaultConfirmMode(resp.settings.default_confirm_mode);
      })
      .catch(() => {
        /* keep local defaults when studio settings endpoint is offline */
      });
    return () => {
      cancelled = true;
    };
  }, []);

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
    async (params: { baseUrl: string; apiType: ApiType; modelId: string; apiKey?: string; routeSlot?: RouteSlot }) => {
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
        });
        const ms = Math.max(12, Math.round(performance.now() - started));
        if (res.ok) {
          patchSlotState(params.routeSlot, { connStatus: { cls: "badge-green", text: `✓ 连通正常 · ${ms}ms` } });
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
    async (params: { baseUrl: string; apiType: ApiType; apiKey?: string; routeSlot?: RouteSlot }) => {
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

  const saveAllSettings = useCallback(
    async (payload: {
      defaultOutputDir: string;
      defaultContest: string;
      defaultConfirmMode: ConfirmMode;
      modelSettings: ModelSettings;
      apiKey?: string;
      routeApiKeys?: Partial<Record<RouteSlot, string>>;
    }) => {
      const [studioResult, profileResult] = await Promise.allSettled([
        saveStudioSettings({
          default_output_dir: payload.defaultOutputDir || defaultOutputDir,
          default_contest: payload.defaultContest,
          default_confirm_mode: payload.defaultConfirmMode,
        }),
        (async () => {
          const backendPayload = settingsToBackendProfile(payload.modelSettings, backendProfileRef.current);
          return saveModelProfile(backendPayload, payload.apiKey, payload.routeApiKeys as Record<string, string> | undefined);
        })(),
      ]);
      if (studioResult.status === "rejected") {
        const errText = studioResult.reason instanceof Error ? studioResult.reason.message : "";
        showToast(`保存目录/赛事默认配置失败：${errText || "请检查输出目录路径"}`);
        return;
      }
      setDefaultOutputDir(payload.defaultOutputDir || defaultOutputDir);
      setDefaultContest(payload.defaultContest);
      setDefaultConfirmMode(payload.defaultConfirmMode);
      if (profileResult.status === "rejected") {
        const errText = profileResult.reason instanceof Error ? profileResult.reason.message : "";
        const msg = formatProviderError(errText, "保存模型配置失败");
        setModelSettings((prev) => ({ ...prev, connStatus: { cls: "badge-yellow", text: msg } }));
        showToast(`保存失败：${msg}`);
        return;
      }
      const resp = profileResult.value;
      if (resp?.profile) {
        backendProfileRef.current = resp.profile;
        setModelSettings(profileResponseToSettings(resp, { ...payload.modelSettings, connStatus: null }));
      } else {
        setModelSettings(payload.modelSettings);
      }
      setSettingsOpen(false);
      showToast("设置已保存");
    },
    [defaultOutputDir, showToast],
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
      recommendedUnitEfforts,
      recommendedRoleEfforts,
      saveAllSettings,
      resetRecommendedEfforts,
      runConnectionTest,
      runFetchModels,
      toggleFetchedListOpen,
    }),
    [
      closeSettings,
      defaultConfirmMode,
      defaultContest,
      defaultOutputDir,
      modelSettings,
      openSettings,
      recommendedRoleEfforts,
      recommendedUnitEfforts,
      resetRecommendedEfforts,
      runConnectionTest,
      runFetchModels,
      saveAllSettings,
      settingsOpen,
      toggleFetchedListOpen,
    ],
  );
}
