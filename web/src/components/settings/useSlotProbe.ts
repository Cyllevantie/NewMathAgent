/* Hook encapsulating per-slot model connection tests, model discovery, and probe busy state. */

import { useCallback, useState } from "react";
import { discoverProviderModels, testModelConnection } from "../../api/client";
import type { ApiType } from "../../types/studio";
import type { LocalSlotProbe } from "./slotHelpers";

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

export function useSlotProbe(params: {
  projectId?: string;
  showToast?: (msg: string) => void;
}) {
  const { projectId, showToast } = params;
  const [testingKeys, setTestingKeys] = useState<Set<string>>(() => new Set());
  const [fetchingKeys, setFetchingKeys] = useState<Set<string>>(() => new Set());
  const [slotProbes, setSlotProbes] = useState<Record<string, LocalSlotProbe>>({});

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
      if (req.mode === "test") setBusyKey("test", req.probeKey, true);
      else setBusyKey("fetch", req.probeKey, true);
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
          if (!req.modelId.trim()) {
            patchProbe(req.probeKey, { connStatus: { cls: "badge-yellow", text: "请先选择或填写模型 ID" } });
            showToast?.("请先选择或填写模型 ID");
            setBusyKey("test", req.probeKey, false);
            return;
          }
          const res = await testModelConnection({
            baseUrl: url,
            apiType: req.apiType,
            modelId: req.modelId.trim(),
            apiKey: req.apiKey,
            routeSlot: req.routeSlot,
            projectId,
            cardId: req.cardId,
          });
          const ms = Math.max(15, Math.round(performance.now() - t0));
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
        const msg = err instanceof Error ? err.message : "请求接口失败";
        patchProbe(req.probeKey, {
          connStatus: { cls: "badge-yellow", text: msg },
        });
        showToast?.(msg);
      } finally {
        if (req.mode === "test") setBusyKey("test", req.probeKey, false);
        else setBusyKey("fetch", req.probeKey, false);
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
