/* Vision primary & double-blind secondary model slot panel extracted from ModelConfigSections. */

import React from "react";
import type { ApiType, ModelCardItem, ModelSettings } from "../../types/studio";
import { Icon } from "../common/Icon";
import { ModelSlotRow } from "./ModelSlotRow";
import { findMatchingCardId, type LocalSlotProbe, type ModelConfigDraftKeys } from "./slotHelpers";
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
  const visionPrimaryCardId = visionPrimaryUsePrimary
    ? ""
    : findMatchingCardId(
        cards,
        draft.slotCardIds?.vision,
        draft.visionPrimary?.apiType || "openai-chat-completions",
        draft.visionPrimary?.baseUrl || "",
        draft.visionPrimary?.modelId || "",
      );
  const visionPrimaryProbe = slotProbes.vision || { fetchedModels: [], connStatus: null };

  const visionSecondaryCardId = findMatchingCardId(
    cards,
    draft.slotCardIds?.visionSecondary,
    draft.visionSecondary?.apiType || "openai-chat-completions",
    draft.visionSecondary?.baseUrl || "",
    draft.visionSecondary?.modelId || "",
  );
  const visionSecondaryProbe = slotProbes.visionSecondary || { fetchedModels: [], connStatus: null };

  const updateVisionPrimary = (
    patch: Partial<{ apiType: string; baseUrl: string; modelId: string }>,
    fallbackFromPrimary = false,
  ) => {
    setSlotCardRef("vision", "");
    updateDraft((p) => ({
      ...p,
      visionPrimary: {
        enabled: true,
        usePrimaryProvider: false,
        apiType: patch.apiType ?? (p.visionPrimary?.apiType || (fallbackFromPrimary ? p.apiType : "") || "openai-chat-completions"),
        baseUrl: patch.baseUrl ?? (p.visionPrimary?.baseUrl || (fallbackFromPrimary ? p.baseUrl : "") || ""),
        modelId: patch.modelId ?? (p.visionPrimary?.modelId || ""),
      },
    }));
  };

  const updateVisionSecondary = (
    patch: Partial<{ apiType: string; baseUrl: string; modelId: string }>,
    fallbackFromPrimary = false,
  ) => {
    setSlotCardRef("visionSecondary", "");
    updateDraft((p) => ({
      ...p,
      visionSecondary: {
        apiType: patch.apiType ?? (p.visionSecondary?.apiType || (fallbackFromPrimary ? p.apiType : "") || "openai-chat-completions"),
        baseUrl: patch.baseUrl ?? (p.visionSecondary?.baseUrl || (fallbackFromPrimary ? p.baseUrl : "") || ""),
        modelId: patch.modelId ?? (p.visionSecondary?.modelId || ""),
      },
    }));
  };

  const applyCardToVisionPrimary = (val: string) => {
    setKeys((prev) => ({ ...prev, visionApiKey: "" }));
    if (!val) {
      updateDraft((prev) => {
        const nextRefs = { ...(prev.slotCardIds || {}) };
        delete nextRefs.vision;
        return {
          ...prev,
          visionPrimary: { enabled: true, usePrimaryProvider: true, apiType: "", baseUrl: "", modelId: "" },
          slotCardIds: nextRefs,
        };
      });
      return;
    }
    const card = cards.find((c) => c.id === val);
    if (!card) return;
    updateDraft((prev) => ({
      ...prev,
      visionPrimary: { enabled: true, usePrimaryProvider: false, apiType: card.apiType, baseUrl: card.baseUrl, modelId: card.modelId },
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
          visionSecondary: { apiType: "", baseUrl: "", modelId: "" },
          slotCardIds: nextRefs,
        };
      });
      return;
    }
    const card = cards.find((c) => c.id === val);
    if (!card) return;
    updateDraft((prev) => ({
      ...prev,
      visionSecondary: { apiType: card.apiType, baseUrl: card.baseUrl, modelId: card.modelId },
      slotCardIds: { ...(prev.slotCardIds || {}), visionSecondary: card.id },
    }));
  };

  const runVisionProbe = (slot: "vision" | "visionSecondary", mode: "test" | "fetch") => {
    const isPrimary = slot === "vision";
    const cfg = isPrimary ? draft.visionPrimary : draft.visionSecondary;
    const baseUrl = isPrimary ? cfg?.baseUrl || draft.baseUrl : cfg?.baseUrl || "";
    const modelId =
      isPrimary && mode === "test" ? cfg?.modelId || draft.primaryModel : cfg?.modelId || "";
    void handleProbeSlot({
      probeKey: slot,
      mode,
      apiType: (cfg?.apiType || "openai-chat-completions") as ApiType,
      baseUrl,
      modelId,
      apiKey: isPrimary ? keys.visionApiKey : keys.visionSecondaryApiKey,
      routeSlot: slot,
      cardId: (isPrimary ? visionPrimaryCardId : visionSecondaryCardId) || undefined,
    });
  };

  return (
    <ModelSlotRow
      title="视觉审图（主审）"
      subtitle="自动审图与流程图体检"
      selectProps={{
        cards,
        selectedCardId: visionPrimaryCardId,
        modelValue: visionPrimaryUsePrimary ? "" : draft.visionPrimary?.modelId || "",
        allowInherit: true,
        inheritLabel: inheritPrimaryLabel,
        placeholder: "输入主视觉审图模型 ID",
        onSelectCard: (card) => applyCardToVisionPrimary(card.id),
        onSelectInherit: () => applyCardToVisionPrimary(""),
        onChangeCustomModel: (m) => updateVisionPrimary({ modelId: m }, true),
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
        apiType: draft.visionPrimary?.apiType || "openai-chat-completions",
        baseUrl: draft.visionPrimary?.baseUrl || "",
        modelId: draft.visionPrimary?.modelId || "",
        apiKeyDraft: keys.visionApiKey,
        fetchedModels: visionPrimaryProbe.fetchedModels,
        connStatus: visionPrimaryProbe.connStatus,
        inheritLabel: "恢复沿用主模型",
        testing: isTesting("vision"),
        fetching: isFetching("vision"),
        onChangeApiType: (val) => updateVisionPrimary({ apiType: val }),
        onChangeBaseUrl: (val) => updateVisionPrimary({ baseUrl: val }),
        onChangeApiKey: (val) => {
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
              onChangeCustomModel: (m) => updateVisionSecondary({ modelId: m }, true),
            }}
            drawerOpen={Boolean(expandedDrawers.visionSecondary)}
            onToggleDrawer={() => toggleDrawer("visionSecondary")}
            drawerProps={{
              slot: "visionSecondary",
              apiType: draft.visionSecondary?.apiType || "openai-chat-completions",
              baseUrl: draft.visionSecondary?.baseUrl || "",
              modelId: draft.visionSecondary?.modelId || "",
              apiKeyDraft: keys.visionSecondaryApiKey,
              fetchedModels: visionSecondaryProbe.fetchedModels,
              connStatus: visionSecondaryProbe.connStatus,
              inheritLabel: "恢复复用主视觉",
              testing: isTesting("visionSecondary"),
              fetching: isFetching("visionSecondary"),
              onChangeApiType: (val) => updateVisionSecondary({ apiType: val }),
              onChangeBaseUrl: (val) => updateVisionSecondary({ baseUrl: val }),
              onChangeApiKey: (val) => {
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
