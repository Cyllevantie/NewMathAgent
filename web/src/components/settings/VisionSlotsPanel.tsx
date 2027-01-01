/* Vision primary & double-blind secondary model slot panel extracted from ModelConfigSections. */

import React from "react";
import type { ApiType, ModelCardItem, ModelSettings } from "../../types/studio";
import { Icon } from "../common/Icon";
import { ModelSlotRow } from "./ModelSlotRow";
import {
  findMatchingCardId,
  normalizeEndpointUrl,
  visionConfigIssue,
  type LocalSlotProbe,
  type ModelConfigDraftKeys,
} from "./slotHelpers";
import type { SlotProbeRequest } from "./useSlotProbe";

export interface VisionSlotsPanelProps {
  draft: ModelSettings;
  keys: ModelConfigDraftKeys;
  cards: ModelCardItem[];
  inheritPrimaryLabel: string;
  visionSecondaryOpen: boolean;
  setVisionSecondaryOpen: React.Dispatch<React.SetStateAction<boolean>>;
  expandedDrawers: Record<string, boolean>;
  toggleDrawer: (key: string) => void;
  slotProbes: Record<string, LocalSlotProbe>;
  isTesting: (key: string) => boolean;
  isFetching: (key: string) => boolean;
  handleProbeSlot: (req: SlotProbeRequest) => Promise<void>;
  updateDraft: (updater: (prev: ModelSettings) => ModelSettings) => void;
  setKeys: React.Dispatch<React.SetStateAction<ModelConfigDraftKeys>>;
  setSlotCardRef: (slot: string, cardId: string) => void;
  markMutated: () => void;
}

export function VisionSlotsPanel({
  draft,
  keys,
  cards,
  inheritPrimaryLabel,
  visionSecondaryOpen,
  setVisionSecondaryOpen,
  expandedDrawers,
  toggleDrawer,
  slotProbes,
  isTesting,
  isFetching,
  handleProbeSlot,
  updateDraft,
  setKeys,
  setSlotCardRef,
  markMutated,
}: VisionSlotsPanelProps) {
  const visionPrimaryUsePrimary = draft.visionPrimary?.usePrimaryProvider !== false;
  const primary = {
    modelId: draft.primaryModel,
    baseUrl: draft.baseUrl,
    apiType: draft.apiType || "openai-chat-completions",
  };
  const primaryVisionEffectiveApiType = visionPrimaryUsePrimary
    ? primary.apiType
    : draft.visionPrimary?.apiType ||
      (draft.visionPrimary?.baseUrl?.trim() ? "openai-chat-completions" : primary.apiType);
  const main = visionPrimaryUsePrimary
    ? primary
    : {
        apiType: primaryVisionEffectiveApiType,
        baseUrl: draft.visionPrimary?.baseUrl || "",
        modelId: draft.visionPrimary?.modelId || "",
      };
  const secondary = draft.visionSecondary;
  const reuseMain = !secondary?.modelId && !secondary?.baseUrl && !secondary?.apiType;
  const issue = visionConfigIssue(draft);
  const visionPrimaryCardId = visionPrimaryUsePrimary
    ? ""
    : findMatchingCardId(
        cards,
        draft.slotCardIds?.vision,
        primaryVisionEffectiveApiType,
        draft.visionPrimary?.baseUrl || "",
        draft.visionPrimary?.modelId || "",
      );
  const visionPrimaryCard = visionPrimaryCardId ? cards.find((c) => c.id === visionPrimaryCardId) : undefined;
  const visionPrimaryKeyBound = Boolean(
    draft.visionPrimary?.apiKeyBound ||
      (visionPrimaryUsePrimary ? draft.apiKeyBound : visionPrimaryCard?.apiKeyBound),
  );
  const visionPrimaryKeyMasked =
    draft.visionPrimary?.apiKeyMasked ||
    (visionPrimaryUsePrimary ? draft.apiKeyMasked || "" : visionPrimaryCard?.apiKeyMasked || "");
  const visionPrimaryProbe = slotProbes.vision || { fetchedModels: [], connStatus: null };

  const visionSecondaryCardId = findMatchingCardId(
    cards,
    draft.slotCardIds?.visionSecondary,
    draft.visionSecondary?.apiType || "openai-chat-completions",
    draft.visionSecondary?.baseUrl || "",
    draft.visionSecondary?.modelId || "",
  );
  const visionSecondaryCard = visionSecondaryCardId ? cards.find((c) => c.id === visionSecondaryCardId) : undefined;
  const visionSecondaryKeyBound = Boolean(
    draft.visionSecondary?.apiKeyBound || visionSecondaryCard?.apiKeyBound,
  );
  const visionSecondaryKeyMasked =
    draft.visionSecondary?.apiKeyMasked || visionSecondaryCard?.apiKeyMasked || "";
  const visionSecondaryProbe = slotProbes.visionSecondary || { fetchedModels: [], connStatus: null };

  const updateVisionPrimary = (
    patch: Partial<{ apiType: string; baseUrl: string; modelId: string }>,
  ) => {
    setSlotCardRef("vision", "");
    updateDraft((p) => {
      const cur = p.visionPrimary;
      const wasInheriting = cur?.usePrimaryProvider !== false;
      const curApiType = wasInheriting ? p.apiType || "openai-chat-completions" : cur?.apiType ?? "";
      const curBaseUrl = wasInheriting ? p.baseUrl || "" : cur?.baseUrl ?? "";
      const curModelId = wasInheriting ? p.primaryModel || "" : cur?.modelId ?? "";
      const nextApiType = patch.apiType !== undefined ? patch.apiType : curApiType || "openai-chat-completions";
      const nextBaseUrl = patch.baseUrl !== undefined ? patch.baseUrl : curBaseUrl;
      const nextModelId = patch.modelId !== undefined ? patch.modelId : curModelId;
      const endpointChanged =
        (patch.apiType !== undefined && patch.apiType !== curApiType) ||
        (patch.baseUrl !== undefined && patch.baseUrl !== curBaseUrl);
      return {
        ...p,
        visionPrimary: {
          enabled: true,
          usePrimaryProvider: false,
          apiType: nextApiType,
          baseUrl: nextBaseUrl,
          modelId: nextModelId,
          apiKeyBound: endpointChanged ? false : cur?.apiKeyBound,
          apiKeyMasked: endpointChanged ? "" : cur?.apiKeyMasked,
        },
      };
    });
  };

  const updateVisionSecondary = (
    patch: Partial<{ apiType: string; baseUrl: string; modelId: string }>,
  ) => {
    setSlotCardRef("visionSecondary", "");
    updateDraft((p) => {
      const curSec = p.visionSecondary;
      const wasInheriting = !curSec?.modelId && !curSec?.baseUrl && !curSec?.apiType;
      const pUsePrimary = p.visionPrimary?.usePrimaryProvider !== false;
      const mainApiType = pUsePrimary
        ? p.apiType || "openai-chat-completions"
        : p.visionPrimary?.apiType ||
          (p.visionPrimary?.baseUrl?.trim() ? "openai-chat-completions" : p.apiType || "openai-chat-completions");
      const mainBaseUrl = pUsePrimary ? p.baseUrl || "" : p.visionPrimary?.baseUrl || "";
      const mainModelId = pUsePrimary ? p.primaryModel || "" : p.visionPrimary?.modelId || "";

      const curApiType = wasInheriting ? mainApiType : curSec?.apiType ?? "";
      const curBaseUrl = wasInheriting ? mainBaseUrl : curSec?.baseUrl ?? "";
      const curModelId = wasInheriting ? mainModelId : curSec?.modelId ?? "";

      const nextApiType = patch.apiType !== undefined ? patch.apiType : curApiType || "openai-chat-completions";
      const nextBaseUrl = patch.baseUrl !== undefined ? patch.baseUrl : curBaseUrl;
      const nextModelId = patch.modelId !== undefined ? patch.modelId : curModelId;
      const endpointChanged =
        (patch.apiType !== undefined && patch.apiType !== curApiType) ||
        (patch.baseUrl !== undefined && patch.baseUrl !== curBaseUrl);

      return {
        ...p,
        visionSecondary: {
          apiType: nextApiType,
          baseUrl: nextBaseUrl,
          modelId: nextModelId,
          apiKeyBound: endpointChanged ? false : curSec?.apiKeyBound,
          apiKeyMasked: endpointChanged ? "" : curSec?.apiKeyMasked,
        },
      };
    });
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
            apiKeyBound: false,
            apiKeyMasked: "",
          },
          slotCardIds: nextRefs,
        };
      });
      return;
    }
    const card = cards.find((c) => c.id === val);
    if (!card) return;
    updateDraft((prev) => ({
      ...prev,
      visionPrimary: {
        enabled: true,
        usePrimaryProvider: false,
        apiType: card.apiType,
        baseUrl: card.baseUrl,
        modelId: card.modelId,
        apiKeyBound: card.apiKeyBound,
        apiKeyMasked: card.apiKeyMasked,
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
          visionSecondary: { apiType: "", baseUrl: "", modelId: "", apiKeyBound: false, apiKeyMasked: "" },
          slotCardIds: nextRefs,
        };
      });
      return;
    }
    const card = cards.find((c) => c.id === val);
    if (!card) return;
    updateDraft((prev) => ({
      ...prev,
      visionSecondary: {
        apiType: card.apiType,
        baseUrl: card.baseUrl,
        modelId: card.modelId,
        apiKeyBound: card.apiKeyBound,
        apiKeyMasked: card.apiKeyMasked,
      },
      slotCardIds: { ...(prev.slotCardIds || {}), visionSecondary: card.id },
    }));
  };

  const runVisionProbe = (slot: "vision" | "visionSecondary", mode: "test" | "fetch") => {
    const primaryCardId =
      findMatchingCardId(cards, draft.slotCardIds?.primary, draft.apiType, draft.baseUrl, draft.primaryModel) ||
      draft.slotCardIds?.primary ||
      "";
    const normPrimaryUrl = normalizeEndpointUrl(draft.baseUrl);
    const normPrimaryApi = primary.apiType;

    const visCustomBaseUrl = (draft.visionPrimary?.baseUrl || "").trim();
    const visCustomApiType = draft.visionPrimary?.apiType || "";
    const visLegacyInheritsEndpoint = !visionPrimaryUsePrimary && !visCustomBaseUrl && !visCustomApiType;
    const visBaseUrl = visionPrimaryUsePrimary
      ? draft.baseUrl
      : visLegacyInheritsEndpoint
        ? draft.baseUrl
        : visCustomBaseUrl;
    const visApiType = (
      visionPrimaryUsePrimary
        ? normPrimaryApi
        : visCustomApiType || (visCustomBaseUrl ? "openai-chat-completions" : normPrimaryApi)
    ) as ApiType;
    const visModelId = visionPrimaryUsePrimary ? draft.primaryModel : draft.visionPrimary?.modelId || "";
    const visMatchesPrimaryEndpoint =
      visionPrimaryUsePrimary ||
      visLegacyInheritsEndpoint ||
      (Boolean(normPrimaryUrl) &&
        normalizeEndpointUrl(visBaseUrl) === normPrimaryUrl &&
        visApiType === normPrimaryApi);
    const visEffectiveKey = keys.visionApiKey || (visMatchesPrimaryEndpoint ? keys.apiKey : "");
    const visEffectiveCardId = (visionPrimaryCardId || (visMatchesPrimaryEndpoint ? primaryCardId : "")) || undefined;

    const second = slot === "visionSecondary" && !reuseMain;
    if (!second) {
      void handleProbeSlot({
        probeKey: slot,
        mode,
        apiType: visApiType,
        baseUrl: visBaseUrl,
        modelId: visModelId,
        apiKey: slot === "visionSecondary" ? keys.visionSecondaryApiKey || visEffectiveKey : visEffectiveKey,
        routeSlot: visionPrimaryUsePrimary ? undefined : "vision",
        cardId: visEffectiveCardId,
      });
      return;
    }

    const secBaseUrl = (secondary?.baseUrl || "").trim();
    const secApiType = (secondary?.apiType || "openai-chat-completions") as ApiType;
    const secModelId = secondary?.modelId || "";
    const normSecUrl = normalizeEndpointUrl(secBaseUrl);
    const normVisUrl = normalizeEndpointUrl(visBaseUrl);
    const secMatchesMainEndpoint = Boolean(normVisUrl) && normSecUrl === normVisUrl && secApiType === visApiType;
    const secMatchesPrimaryEndpoint = Boolean(normPrimaryUrl) && normSecUrl === normPrimaryUrl && secApiType === normPrimaryApi;
    const secApiKey =
      keys.visionSecondaryApiKey ||
      (secMatchesMainEndpoint ? visEffectiveKey : "") ||
      (secMatchesPrimaryEndpoint ? keys.apiKey : "");
    const secCardId =
      (visionSecondaryCardId ||
        (secMatchesMainEndpoint ? visEffectiveCardId || "" : "") ||
        (secMatchesPrimaryEndpoint ? primaryCardId : "")) ||
      undefined;

    void handleProbeSlot({
      probeKey: slot,
      mode,
      apiType: secApiType,
      baseUrl: secBaseUrl,
      modelId: secModelId,
      apiKey: secApiKey,
      routeSlot: "visionSecondary",
      cardId: secCardId,
    });
  };

  return (
    <ModelSlotRow
      title="视觉审图（主审）"
      subtitle={draft.visionPrimary?.enabled === false ? "视觉审图已关闭" : "自动审图与流程图体检"}
      headerExtra={draft.visionPrimary?.enabled === false ? (
        <button type="button" className="btn btn-sm" onClick={() => updateDraft((prev) => ({
          ...prev,
          visionPrimary: {
            enabled: true,
            usePrimaryProvider: prev.visionPrimary?.usePrimaryProvider ?? true,
            apiType: prev.visionPrimary?.apiType || "",
            baseUrl: prev.visionPrimary?.baseUrl || "",
            modelId: prev.visionPrimary?.modelId || "",
            apiKeyBound: prev.visionPrimary?.apiKeyBound,
            apiKeyMasked: prev.visionPrimary?.apiKeyMasked,
          },
        }))}>启用视觉审图</button>
      ) : issue ? <small role="alert" className="pref-warn">{issue}</small> : null}
      selectProps={{
        cards,
        selectedCardId: visionPrimaryCardId,
        modelValue: visionPrimaryUsePrimary ? "" : draft.visionPrimary?.modelId || "",
        allowInherit: true,
        inheritLabel: inheritPrimaryLabel,
        placeholder: "输入主视觉审图模型 ID",
        onSelectCard: (card) => applyCardToVisionPrimary(card.id),
        onSelectInherit: () => applyCardToVisionPrimary(""),
        onChangeCustomModel: (m) => updateVisionPrimary({ modelId: m }),
      }}
      middleControl={
        <button
          type="button"
          className={`btn route-toggle-btn${visionSecondaryOpen || draft.visionSecondary?.modelId ? " btn-soft" : ""}`}
          onClick={() => setVisionSecondaryOpen((v) => !v)}
        >
          <span>{visionSecondaryOpen ? "收起双盲" : "双盲视觉"}</span>
          <span>
            {visionSecondaryOpen ? <Icon name="chevron-up" size={11} /> : <Icon name="chevron-down" size={11} />}
          </span>
        </button>
      }
      drawerOpen={Boolean(expandedDrawers.vision)}
      onToggleDrawer={() => toggleDrawer("vision")}
      drawerProps={{
        slot: "vision",
        apiType: visionPrimaryUsePrimary ? "" : main.apiType || "openai-chat-completions",
        primaryApiType: primary.apiType,
        primaryBaseUrl: visionPrimaryUsePrimary ? primary.baseUrl : "",
        allowInheritApi: visionPrimaryUsePrimary,
        baseUrl: visionPrimaryUsePrimary ? "" : main.baseUrl,
        modelId: main.modelId,
        apiKeyDraft: keys.visionApiKey,
        apiKeyBound: visionPrimaryKeyBound,
        apiKeyMasked: visionPrimaryKeyMasked,
        fetchedModels: visionPrimaryProbe.fetchedModels,
        connStatus: visionPrimaryProbe.connStatus,
        inheritLabel: "恢复沿用主模型",
        testing: isTesting("vision"),
        fetching: isFetching("vision"),
        onChangeApiType: (val) => updateVisionPrimary({ apiType: val }),
        onChangeBaseUrl: (val) => updateVisionPrimary({ baseUrl: val }),
        onChangeApiKey: (val) => {
          if (visionPrimaryUsePrimary && val.trim()) updateVisionPrimary({});
          markMutated();
          setKeys((prev) => ({ ...prev, visionApiKey: val }));
        },
        onSelectModel: (m) => updateVisionPrimary({ modelId: m }),
        onResetInherit: () => applyCardToVisionPrimary(""),
        onTest: () => runVisionProbe("vision", "test"),
        onFetchModels: () => runVisionProbe("vision", "fetch"),
      }}
    >
      {visionSecondaryOpen && (
        <div className="sub-slots-stack">
          <ModelSlotRow
            compact
            title="双盲第二视觉"
            subtitle="交叉校对图文保真"
            selectProps={{
              cards,
              selectedCardId: visionSecondaryCardId,
              modelValue: draft.visionSecondary?.modelId || "",
              allowInherit: true,
              inheritLabel: "不单独指定（复用主视觉）",
              placeholder: "输入双盲第二视觉模型 ID",
              onSelectCard: (card) => applyCardToVisionSecondary(card.id),
              onSelectInherit: () => applyCardToVisionSecondary(""),
              onChangeCustomModel: (m) => updateVisionSecondary({ modelId: m }),
            }}
            drawerOpen={Boolean(expandedDrawers.visionSecondary)}
            onToggleDrawer={() => toggleDrawer("visionSecondary")}
            drawerProps={{
              slot: "visionSecondary",
              apiType: reuseMain ? "" : secondary?.apiType || "openai-chat-completions",
              primaryApiType: main.apiType || "openai-chat-completions",
              primaryBaseUrl: reuseMain ? main.baseUrl : "",
              allowInheritApi: reuseMain,
              baseUrl: draft.visionSecondary?.baseUrl || "",
              modelId: reuseMain ? main.modelId : secondary?.modelId || "",
              apiKeyDraft: keys.visionSecondaryApiKey,
              apiKeyBound: visionSecondaryKeyBound,
              apiKeyMasked: visionSecondaryKeyMasked,
              fetchedModels: visionSecondaryProbe.fetchedModels,
              connStatus: visionSecondaryProbe.connStatus,
              inheritLabel: "恢复复用主视觉",
              testing: isTesting("visionSecondary"),
              fetching: isFetching("visionSecondary"),
              onChangeApiType: (val) => updateVisionSecondary({ apiType: val }),
              onChangeBaseUrl: (val) => updateVisionSecondary({ baseUrl: val }),
              onChangeApiKey: (val) => {
                if (reuseMain && val.trim()) updateVisionSecondary({});
                markMutated();
                setKeys((prev) => ({ ...prev, visionSecondaryApiKey: val }));
              },
              onSelectModel: (m) => updateVisionSecondary({ modelId: m }),
              onResetInherit: () => applyCardToVisionSecondary(""),
              onTest: () => runVisionProbe("visionSecondary", "test"),
              onFetchModels: () => runVisionProbe("visionSecondary", "fetch"),
            }}
          />
        </div>
      )}
    </ModelSlotRow>
  );
}
