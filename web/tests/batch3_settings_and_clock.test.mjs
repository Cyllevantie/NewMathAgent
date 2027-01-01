/* Regression & architecture tests for Batch 3 Track B3-1a:
   - ModelConfigSections extraction (slotHelpers, useSlotProbe, ModelSlotRow)
   - Dead probe removal in useSettingsState
   - Dead setAtlasTemplates removal & isolated 1s StudioClockContext
*/

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, describe, test } from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

let server;
let slotHelpers;
let modelConfigSections;
let studioClock;
let liveTimers;

function readSrc(relPath) {
  return readFileSync(new URL(relPath, import.meta.url), "utf8");
}

before(async () => {
  server = await createServer({
    root: process.cwd(),
    configFile: false,
    optimizeDeps: { noDiscovery: true },
    server: { middlewareMode: true, hmr: false },
    appType: "custom",
    logLevel: "error",
  });
  slotHelpers = await server.ssrLoadModule("/src/components/settings/slotHelpers.ts");
  modelConfigSections = await server.ssrLoadModule("/src/components/settings/ModelConfigSections.tsx");
  studioClock = await server.ssrLoadModule("/src/state/StudioClockContext.tsx");
  liveTimers = await server.ssrLoadModule("/src/components/workbench/LiveTimers.tsx");
});

after(async () => {
  if (server) await server.close();
});

describe("B3-1a (1): ModelConfigSections extraction & slotHelpers behavior", () => {
  test("ModelConfigSections preserves backward-compatible re-exports from slotHelpers", () => {
    assert.equal(modelConfigSections.resolveArtistProbeApiKey, slotHelpers.resolveArtistProbeApiKey);
    assert.equal(modelConfigSections.stripDeletedCardFromSlotRefs, slotHelpers.stripDeletedCardFromSlotRefs);
    assert.equal(modelConfigSections.createEmptyModelConfigKeys, slotHelpers.createEmptyModelConfigKeys);

    const empty = modelConfigSections.createEmptyModelConfigKeys();
    assert.deepEqual(empty, {
      apiKey: "",
      routeApiKeys: {},
      artistKeys: {},
      visionApiKey: "",
      visionSecondaryApiKey: "",
    });
  });

  test("resolveRouteProbeApiKey binds inherited primary key strictly to matching endpoint & protocol", () => {
    const resolve = slotHelpers.resolveRouteProbeApiKey;

    // 1. Explicit route key always wins
    assert.equal(
      resolve({
        routeKey: "  sk-route-u2  ",
        effBaseUrl: "https://other.example/v1",
        effApiType: "openai-chat-completions",
        primaryBaseUrl: "https://primary.example/v1",
        primaryApiType: "anthropic-messages",
        primaryApiKey: "sk-primary",
      }),
      "sk-route-u2",
    );

    // 2. Same normalized endpoint & apiType inherits primary key
    assert.equal(
      resolve({
        routeKey: "",
        effBaseUrl: "https://PRIMARY.example/v1///",
        effApiType: "anthropic-messages",
        primaryBaseUrl: "https://primary.example/v1",
        primaryApiType: "anthropic-messages",
        primaryApiKey: "sk-primary",
      }),
      "sk-primary",
    );

    // 3. Different baseUrl never leaks primary key
    assert.equal(
      resolve({
        routeKey: "",
        effBaseUrl: "https://custom.example/v1",
        effApiType: "anthropic-messages",
        primaryBaseUrl: "https://primary.example/v1",
        primaryApiType: "anthropic-messages",
        primaryApiKey: "sk-primary",
      }),
      "",
    );

    // 4. Different apiType on same URL never leaks primary key
    assert.equal(
      resolve({
        routeKey: "",
        effBaseUrl: "https://primary.example/v1",
        effApiType: "openai-chat-completions",
        primaryBaseUrl: "https://primary.example/v1",
        primaryApiType: "anthropic-messages",
        primaryApiKey: "sk-primary",
      }),
      "",
    );
  });

  test("isSlotCustomized and findMatchingCardId accurately detect custom routes and saved cards", () => {
    const { isSlotCustomized, findMatchingCardId } = slotHelpers;

    assert.equal(
      isSlotCustomized(
        { apiType: "", baseUrl: "https://api.example/v1/", apiKeyBound: false, apiKeyMasked: "", usesCustomEndpoint: false, fetchedModels: [], connStatus: null },
        "",
        "anthropic-messages",
        "https://api.example/v1",
      ),
      false,
    );
    assert.equal(
      isSlotCustomized(
        { apiType: "openai-chat-completions", baseUrl: "", apiKeyBound: false, apiKeyMasked: "", usesCustomEndpoint: false, fetchedModels: [], connStatus: null },
        "",
        "anthropic-messages",
        "https://api.example/v1",
      ),
      true,
    );
    assert.equal(
      isSlotCustomized(undefined, "sk-draft", "anthropic-messages", "https://api.example/v1"),
      true,
    );

    const cards = [
      { id: "c1", name: "Claude", apiType: "anthropic-messages", baseUrl: "https://a.example/v1/", modelId: "claude-opus" },
      { id: "c2", name: "GPT", apiType: "openai-chat-completions", baseUrl: "https://b.example/v1", modelId: "gpt-5" },
    ];
    // Explicit ID matches when modelId aligns
    assert.equal(findMatchingCardId(cards, "c1", "anthropic-messages", "https://a.example/v1", "claude-opus"), "c1");
    // Explicit ID mismatching modelId falls back to URL+protocol+model matching
    assert.equal(findMatchingCardId(cards, "c1", "openai-chat-completions", "https://B.example/v1///", "gpt-5"), "c2");
    // No match returns empty string
    assert.equal(findMatchingCardId(cards, undefined, "openai-chat-completions", "https://b.example/v1", "unknown-model"), "");
  });

  test("applyCardToPrimaryDraft and applyCardToRouteSlotDraft update routes cleanly and support inheriting primary", () => {
    const { applyCardToPrimaryDraft, applyCardToRouteSlotDraft } = slotHelpers;
    const baseDraft = {
      apiType: "anthropic-messages",
      baseUrl: "https://primary.example/v1",
      primaryModel: "claude-sonnet",
      contextWindow: "500k",
      apiKeyBound: true,
      apiKeyMasked: "sk-p***",
      fetchedModels: [],
      connStatus: null,
      chatSubagentModel: "",
      chatSubagentEffort: "medium",
      stageModels: { U1: "", U2: "", U3: "", U4: "", U5: "" },
      stageEfforts: { U1: "medium", U2: "high", U3: "high", U4: "medium", U5: "high" },
      gateEfforts: {},
      routeOverrides: {},
      slotCardIds: {},
    };
    const sameEndpointCard = {
      id: "c-same",
      name: "Same",
      apiType: "anthropic-messages",
      baseUrl: "https://primary.example/v1/",
      modelId: "claude-opus",
      contextWindowPreset: "1m",
      apiKeyBound: true,
      apiKeyMasked: "sk-s***",
      fetchedModels: ["claude-opus"],
    };
    const otherEndpointCard = {
      id: "c-other",
      name: "Other",
      apiType: "openai-chat-completions",
      baseUrl: "https://other.example/v1",
      modelId: "gpt-5",
      apiKeyBound: true,
      apiKeyMasked: "sk-o***",
      fetchedModels: ["gpt-5"],
    };

    const withPrimary = applyCardToPrimaryDraft(baseDraft, sameEndpointCard);
    assert.equal(withPrimary.primaryModel, "claude-opus");
    assert.equal(withPrimary.contextWindow, "1m");
    assert.equal(withPrimary.slotCardIds.primary, "c-same");

    // Distinct endpoint card sets usesCustomEndpoint = true
    const withU2 = applyCardToRouteSlotDraft(baseDraft, "U2", otherEndpointCard);
    assert.equal(withU2.stageModels.U2, "gpt-5");
    assert.equal(withU2.routeOverrides.U2.usesCustomEndpoint, true);
    assert.equal(withU2.routeOverrides.U2.baseUrl, "https://other.example/v1");
    assert.equal(withU2.slotCardIds.U2, "c-other");

    // Same normalized endpoint card keeps usesCustomEndpoint = false
    const withChatSame = applyCardToRouteSlotDraft(baseDraft, "chat", sameEndpointCard);
    assert.equal(withChatSame.chatSubagentModel, "claude-opus");
    assert.equal(withChatSame.routeOverrides.chat.usesCustomEndpoint, false);
    assert.equal(withChatSame.routeOverrides.chat.baseUrl, "");

    // Passing null resets route to inherit primary & deletes slotCardIds entry
    const resetU2 = applyCardToRouteSlotDraft(withU2, "U2", null);
    assert.equal(resetU2.stageModels.U2, "");
    assert.equal(resetU2.routeOverrides.U2.baseUrl, "");
    assert.equal(resetU2.slotCardIds.U2, undefined);
  });

  test("ModelConfigSections delegates repeated slot UI and probing to extracted modules and is substantially slimmed", () => {
    const src = readSrc("../src/components/settings/ModelConfigSections.tsx");
    const lineCount = src.trimEnd().split(/\r?\n/).length;
    assert.ok(lineCount < 950, `Expected slimmed ModelConfigSections.tsx (<950 lines, down from 1743), got ${lineCount}`);
    assert.ok(src.includes('from "./ModelSlotRow"'));
    assert.ok(src.includes('from "./useSlotProbe"'));
    assert.ok(src.includes('from "./slotHelpers"'));
    assert.ok(src.includes('from "./VisionSlotsPanel"'));
    assert.ok(src.includes('from "./GateEffortsSection"'));
    assert.equal(src.includes("discoverProviderModels("), false, "Direct probe calls should live in useSlotProbe.ts");
    assert.equal(src.includes("testModelConnection("), false, "Direct test calls should live in useSlotProbe.ts");
  });
});

describe("B3-1a (2): Dead probe methods removed from useSettingsState and StudioContext", () => {
  test("verified dead probe & stale effort methods are absent from useSettingsState.ts and StudioContext.tsx", () => {
    const settingsSrc = readSrc("../src/state/useSettingsState.ts");
    const studioSrc = readSrc("../src/state/StudioContext.tsx");

    const deadSymbols = [
      "runConnectionTest",
      "runFetchModels",
      "toggleFetchedListOpen",
      "resetRecommendedEfforts",
      "previewDraftEfforts",
      "patchSlotState",
    ];

    for (const sym of deadSymbols) {
      assert.equal(settingsSrc.includes(sym), false, `useSettingsState.ts should no longer contain dead symbol ${sym}`);
      assert.equal(studioSrc.includes(sym), false, `StudioContext.tsx should no longer forward dead symbol ${sym}`);
    }

    // Core active settings APIs remain intact
    for (const liveSym of [
      "saveAllSettings",
      "saveWorkspaceSettings",
      "createModelCard",
      "updateModelCard",
      "removeModelCard",
      "refreshWorkspaceModelProfile",
      "buildBackendProfile",
    ]) {
      assert.ok(settingsSrc.includes(liveSym), `useSettingsState.ts must retain ${liveSym}`);
    }
  });
});

describe("B3-1a (3): Dead setAtlasTemplates removed & 1s timer isolated into StudioClockContext", () => {
  test("setAtlasTemplates dead plumbing is removed while atlasTemplates remains available on StudioContext", () => {
    const studioSrc = readSrc("../src/state/StudioContext.tsx");
    const syncSrc = readSrc("../src/state/useWorkspaceSync.ts");

    assert.equal(studioSrc.includes("setAtlasTemplates"), false, "StudioContext.tsx must remove dead setAtlasTemplates");
    assert.equal(syncSrc.includes("setAtlasTemplates"), false, "useWorkspaceSync.ts must remove dead setAtlasTemplates");
    assert.ok(studioSrc.includes("atlasTemplates: BUILTIN_ATLAS_TEMPLATES"), "StudioContext must still expose atlasTemplates");
  });

  test("StudioContext no longer runs a 1s setInterval mutating works and wraps children in StudioClockProvider", () => {
    const studioSrc = readSrc("../src/state/StudioContext.tsx");

    assert.equal(/setInterval\([\s\S]*?1000\)/.test(studioSrc), false, "StudioContext.tsx must not run a 1000ms setInterval");
    assert.ok(studioSrc.includes("<StudioClockProvider"), "StudioProvider must wrap children in StudioClockProvider");
    assert.ok(studioSrc.includes("</StudioClockProvider>"));

    // Only dedicated leaf components subscribe to StudioClockContext — parent workbench views stay decoupled
    const ribbonSrc = readSrc("../src/components/workbench/StageRibbon.tsx");
    const detailSrc = readSrc("../src/components/workbench/StageDetailPanel.tsx");
    const chatSrc = readSrc("../src/components/workbench/ChatStream.tsx");
    assert.equal(ribbonSrc.includes("useStudioClock"), false, "StageRibbon should delegate ticking to leaf LiveTimers");
    assert.equal(detailSrc.includes("useStudioClock"), false, "StageDetailPanel should delegate ticking to leaf LiveTimers");
    assert.equal(chatSrc.includes("useStudioClock"), false, "ChatStream should delegate ticking to leaf LiveTimers");
    assert.ok(ribbonSrc.includes("<LiveStageDuration") && ribbonSrc.includes("<LiveTotalDuration"));
    assert.ok(detailSrc.includes("<LiveStageDurationBadge"));
    assert.ok(chatSrc.includes("<LiveConfirmCard"));
  });

  test("StudioClockContext pure helpers compute elapsed durations & countdowns with jitter tolerance", () => {
    const { computeElapsedSeconds, computeLiveStageSeconds, computeLiveConfirmSeconds } = studioClock;

    // Non-positive or invalid deltas clamp to 0
    assert.equal(computeElapsedSeconds(1000, 1000), 0);
    assert.equal(computeElapsedSeconds(900, 1000), 0);
    assert.equal(computeElapsedSeconds(Number.NaN, 1000), 0);

    // 50ms jitter tolerance prevents 998ms timer wakeup from skipping a beat
    assert.equal(computeElapsedSeconds(1949, 1000), 0);
    assert.equal(computeElapsedSeconds(1950, 1000), 1);
    assert.equal(computeElapsedSeconds(1998, 1000), 1);
    assert.equal(computeElapsedSeconds(11000, 1000), 10);

    // Stage duration adds elapsed only when actively running
    assert.equal(
      computeLiveStageSeconds({ baseSec: 42, isActiveRunningStage: false, nowMs: 15000, stageStartedAtMs: 1000 }),
      42,
    );
    assert.equal(
      computeLiveStageSeconds({ baseSec: 42, isActiveRunningStage: true, nowMs: 15000, stageStartedAtMs: 1000 }),
      56,
    );

    // Confirm countdown decrements when active, clamps at 0, freezes when paused
    assert.equal(
      computeLiveConfirmSeconds({ baseRemainingSec: 120, paused: false, nowMs: 11000, confirmStartedAtMs: 1000 }),
      110,
    );
    assert.equal(
      computeLiveConfirmSeconds({ baseRemainingSec: 5, paused: false, nowMs: 11000, confirmStartedAtMs: 1000 }),
      0,
    );
    assert.equal(
      computeLiveConfirmSeconds({ baseRemainingSec: 45, paused: true, nowMs: 61000, confirmStartedAtMs: 1000 }),
      45,
    );
  });

  test("StudioClockProvider and LiveTimers render cleanly via SSR and fall back safely outside provider", () => {
    const { StudioClockProvider, useStudioNow } = studioClock;
    const { LiveStageDuration, LiveTotalDuration, LiveStageDurationBadge, LiveConfirmCard } = liveTimers;

    const demoWork = {
      id: "ws-clock",
      status: "running",
      currentStage: "U2",
      stageDurations: { U1: 65, U2: 12, U3: 0, U4: 0, U5: 0 },
    };
    const confirmMsg = {
      type: "confirm",
      stage: "U2",
      summary: "请核对建模方案",
      remainingSec: 95,
      totalSec: 300,
      paused: false,
    };

    function NowProbe() {
      const now = useStudioNow();
      return React.createElement("span", { "data-now": String(now > 0) }, "ok");
    }

    // Inside provider
    const htmlInside = renderToStaticMarkup(
      React.createElement(
        StudioClockProvider,
        {
          workId: "ws-clock",
          isDemo: false,
          isRunning: true,
          currentStage: "U2",
          stageBaseSec: 12,
          confirmStage: "U2",
          confirmBaseRemainingSec: 95,
          confirmPaused: false,
          onDemoConfirmTimeout: () => {},
        },
        React.createElement(NowProbe),
        React.createElement(LiveStageDuration, { work: demoWork, stageId: "U1" }),
        React.createElement(LiveStageDuration, { work: demoWork, stageId: "U2" }),
        React.createElement(LiveTotalDuration, { work: demoWork }),
        React.createElement(LiveStageDurationBadge, { work: demoWork, stageId: "U2" }),
        React.createElement(LiveConfirmCard, {
          workId: "ws-clock",
          message: confirmMsg,
          onAdvance: () => {},
          onFocusStage: () => {},
          onResumeCountdown: () => {},
        }),
      ),
    );
    assert.ok(htmlInside.includes('data-now="true"'));
    assert.ok(htmlInside.includes("1m 05s"), "U1 static duration 65s should render");
    assert.ok(htmlInside.includes("12s"), "U2 initial running duration 12s should render");
    assert.ok(htmlInside.includes("1m 17s"), "Total duration 77s should render");
    assert.ok(htmlInside.includes("01:35"), "Confirm countdown 95s should render");
    assert.ok(htmlInside.includes("请核对建模方案"));

    // Outside provider: safe default fallback without throwing
    const htmlOutside = renderToStaticMarkup(
      React.createElement(
        React.Fragment,
        null,
        React.createElement(LiveStageDuration, { work: demoWork, stageId: "U2" }),
        React.createElement(LiveTotalDuration, { work: demoWork }),
      ),
    );
    assert.ok(htmlOutside.includes("12s"));
    assert.ok(htmlOutside.includes("1m 17s"));
  });
});
