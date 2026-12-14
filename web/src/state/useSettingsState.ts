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
import { DEFAULT_MODEL_SETTINGS, GATE_ROLES, STAGES } from "../data/constants";
import type { ApiType, ConfirmMode, ModelSettings } from "../types/studio";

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
          const msg = formatProviderError(res.error || "", "连接校验未通过，请检查地址、密钥与模型 ID");
          setModelSettings((prev) => ({
            ...prev,
            connStatus: { cls: "badge-yellow", text: msg },
          }));
          showToast(msg);
        }
      } catch (err) {
        const msg = formatProviderError(err instanceof Error ? err.message : "", "无法连接到本地服务");
        setModelSettings((prev) => ({ ...prev, connStatus: { cls: "badge-yellow", text: msg } }));
        showToast(msg);
      }
    },
    [showToast],
  );

  const runFetchModels = useCallback(
    async (params: { baseUrl: string; apiType: ApiType; apiKey?: string }) => {
      const url = params.baseUrl.trim();
      if (!url) {
        setModelSettings((prev) => ({
          ...prev,
          fetchedModels: [],
          fetchedListOpen: false,
          connStatus: { cls: "badge-yellow", text: "请先填写请求地址" },
        }));
        showToast("请先填写请求地址 (Base URL)");
        return;
      }
      try {
        const res = await discoverProviderModels({
          baseUrl: url,
          apiType: params.apiType,
          apiKey: params.apiKey,
        });
        if (res.ok && res.models.length > 0) {
          const uniq = Array.from(new Set(res.models));
          setModelSettings((prev) => ({
            ...prev,
            fetchedModels: uniq,
            fetchedListOpen: true,
            connStatus: prev.connStatus?.cls === "badge-green" ? prev.connStatus : null,
          }));
          showToast(`已从接口获取 ${uniq.length} 个模型`);
          return;
        }
        if (res.ok) {
          setModelSettings((prev) => ({
            ...prev,
            fetchedModels: [],
            fetchedListOpen: false,
            connStatus: { cls: "badge-yellow", text: "接口未返回可用模型" },
          }));
          showToast("接口已响应但未返回可用模型，可手动输入模型 ID");
          return;
        }
        const msg = formatProviderError(res.error || "", "获取模型列表失败，请检查地址、协议与 API Key");
        setModelSettings((prev) => ({
          ...prev,
          fetchedModels: [],
          fetchedListOpen: false,
          connStatus: { cls: "badge-yellow", text: msg },
        }));
        showToast(`获取模型列表失败：${msg}`);
      } catch (err) {
        const msg = formatProviderError(err instanceof Error ? err.message : "", "获取模型列表失败");
        setModelSettings((prev) => ({
          ...prev,
          fetchedModels: [],
          fetchedListOpen: false,
          connStatus: { cls: "badge-yellow", text: msg },
        }));
        showToast(`获取模型列表失败：${msg}`);
      }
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
      const [studioResult, profileResult] = await Promise.allSettled([
        saveStudioSettings({
          default_output_dir: payload.defaultOutputDir || defaultOutputDir,
          default_contest: payload.defaultContest,
          default_confirm_mode: payload.defaultConfirmMode,
        }),
        (async () => {
          const backendPayload = settingsToBackendProfile(payload.modelSettings, backendProfileRef.current);
          return saveModelProfile(backendPayload, payload.apiKey);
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
