/* Settings state hook managing model profile persistence, connection testing, and model discovery. */

import { useCallback, useEffect, useRef, useState } from "react";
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
import { BASE_MODEL_LIST, DEFAULT_MODEL_SETTINGS, FETCHED_MODEL_EXTRAS, GATE_ROLES, STAGES } from "../data/constants";
import type { ApiType, ConfirmMode, ModelSettings } from "../types/studio";

export function useSettingsState(showToast: (msg: string) => void) {
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [defaultOutputDir, setDefaultOutputDir] = useState("D:\\MathModeling\\Outputs");
  const [defaultContest, setDefaultContest] = useState("mcm");
  const [defaultConfirmMode, setDefaultConfirmMode] = useState<ConfirmMode>("manual");
  const [modelSettings, setModelSettings] = useState<ModelSettings>(DEFAULT_MODEL_SETTINGS);
  const backendProfileRef = useRef<BackendModelProfile | null>(null);
  const modelSettingsRef = useRef(modelSettings);
  modelSettingsRef.current = modelSettings;

  useEffect(() => {
    let cancelled = false;
    fetchModelProfile()
      .then((resp) => {
        if (!cancelled && resp?.profile) {
          backendProfileRef.current = resp.profile;
          setModelSettings((prev) => profileResponseToSettings(resp, prev));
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

  const runConnectionTest = useCallback(
    async (params: { baseUrl: string; apiType: ApiType; modelId: string; apiKey?: string }) => {
      const url = params.baseUrl.trim();
      if (!url) {
        setModelSettings((prev) => ({ ...prev, connStatus: { cls: "badge-yellow", text: "请先填写请求地址" } }));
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
        });
        const ms = Math.max(12, Math.round(performance.now() - started));
        if (res.ok) {
          setModelSettings((prev) => ({ ...prev, connStatus: { cls: "badge-green", text: `✓ 连通正常 · ${ms}ms` } }));
          showToast(`接口连通正常（${ms}ms）`);
        } else {
          setModelSettings((prev) => ({
            ...prev,
            connStatus: { cls: "badge-yellow", text: res.error || "连接校验未通过" },
          }));
          showToast(res.error || "连接校验未通过，请检查地址、密钥与模型 ID");
        }
      } catch (err) {
        const msg = err instanceof Error ? err.message : "无法连接到本地服务";
        setModelSettings((prev) => ({ ...prev, connStatus: { cls: "badge-yellow", text: msg } }));
        showToast(msg);
      }
    },
    [showToast],
  );

  const runFetchModels = useCallback(
    async (params: { baseUrl: string; apiType: ApiType; apiKey?: string }) => {
      try {
        const res = await discoverProviderModels({
          baseUrl: params.baseUrl.trim(),
          apiType: params.apiType,
          apiKey: params.apiKey,
        });
        if (res.ok && res.models.length > 0) {
          const uniq = Array.from(new Set(res.models));
          setModelSettings((prev) => ({ ...prev, fetchedModels: uniq }));
          showToast(`已获取 ${uniq.length} 个模型，展开下拉框即可直接选用`);
          return;
        }
      } catch {
        /* fallback to preset catalog when provider key is not configured yet */
      }
      const fallback = Array.from(new Set([...BASE_MODEL_LIST, ...FETCHED_MODEL_EXTRAS]));
      setModelSettings((prev) => ({ ...prev, fetchedModels: fallback }));
      showToast(`已载入 ${fallback.length} 个可选模型，展开下拉框即可直接选用`);
    },
    [showToast],
  );

  const toggleFetchedListOpen = useCallback(() => {
    setModelSettings((prev) => ({ ...prev, fetchedListOpen: !prev.fetchedListOpen }));
  }, []);

  const resetRecommendedEfforts = useCallback(() => {
    setModelSettings((prev) => {
      const stageEfforts = { ...prev.stageEfforts };
      STAGES.forEach((s) => {
        stageEfforts[s.id] = s.recEffort;
      });
      const gateEfforts = { ...prev.gateEfforts };
      GATE_ROLES.forEach((r) => {
        gateEfforts[r.key] = r.rec;
      });
      return { ...prev, chatSubagentEffort: "medium", stageEfforts, gateEfforts };
    });
    showToast("已恢复推荐推理复杂度");
  }, [showToast]);

  const saveAllSettings = useCallback(
    async (payload: {
      defaultOutputDir: string;
      defaultContest: string;
      defaultConfirmMode: ConfirmMode;
      modelSettings: ModelSettings;
      apiKey?: string;
    }) => {
      setDefaultOutputDir(payload.defaultOutputDir || defaultOutputDir);
      setDefaultContest(payload.defaultContest);
      setDefaultConfirmMode(payload.defaultConfirmMode);
      setModelSettings(payload.modelSettings);
      await Promise.allSettled([
        saveStudioSettings({
          default_output_dir: payload.defaultOutputDir || defaultOutputDir,
          default_contest: payload.defaultContest,
          default_confirm_mode: payload.defaultConfirmMode,
        }),
        (async () => {
          const backendPayload = settingsToBackendProfile(payload.modelSettings, backendProfileRef.current);
          const resp = await saveModelProfile(backendPayload, payload.apiKey);
          if (resp?.profile) {
            backendProfileRef.current = resp.profile;
            setModelSettings((prev) => profileResponseToSettings(resp, prev));
          }
        })(),
      ]);
      setSettingsOpen(false);
      showToast("设置已保存");
    },
    [defaultOutputDir, showToast],
  );

  return {
    settingsOpen,
    openSettings: () => setSettingsOpen(true),
    closeSettings: () => setSettingsOpen(false),
    defaultOutputDir,
    setDefaultOutputDir,
    defaultContest,
    defaultConfirmMode,
    modelSettings,
    modelSettingsRef,
    updateModelSettings: setModelSettings,
    saveAllSettings,
    resetRecommendedEfforts,
    runConnectionTest,
    runFetchModels,
    toggleFetchedListOpen,
  };
}
