/* Frontend contract tests verifying backend DTO adapters, SSE envelope unwrapping, and URL helpers. */

import assert from "node:assert/strict";
import { after, before, describe, test } from "node:test";
import { createServer } from "vite";

let server;
let adapters;
let client;
let workspaceSync;

before(async () => {
  server = await createServer({
    root: process.cwd(),
    configFile: false,
    optimizeDeps: { noDiscovery: true },
    server: { middlewareMode: true, hmr: false },
    appType: "custom",
    logLevel: "error",
  });
  adapters = await server.ssrLoadModule("/src/api/adapters.ts");
  client = await server.ssrLoadModule("/src/api/client.ts");
  workspaceSync = await server.ssrLoadModule("/src/state/useWorkspaceSync.ts");
});

after(async () => {
  if (server) await server.close();
});

describe("telemetryToWorkMetrics", () => {
  test("maps real backend telemetry.py fields without double-counting cached tokens", () => {
    const res = adapters.telemetryToWorkMetrics({
      tier1_global: {
        weighted_hit_rate: 0.82,
        input_tokens: 100_000,
        uncached_input_tokens: 15_000,
        cache_read_tokens: 80_000,
        cache_write_tokens: 5_000,
        output_tokens: 12_000,
        context_used: 150_000,
        hard_threshold: 300_000,
        cost_usd: 0.4,
        cache_saved_usd: 0.6,
      },
      tier2_by_unit: {
        U1: { weighted_hit_rate: 0.75, input_tokens: 20_000, output_tokens: 3_000 },
        U2: { weighted_hit_rate: 0.85, input_tokens: 40_000, output_tokens: 5_000 },
      },
    });

    assert.equal(res.cache.hitRate, 82);
    assert.equal(res.cache.contextPct, 50);
    assert.equal(res.cache.savedPct, 60);
    assert.deepEqual(res.cache.stages, [75, 85, 0, 0, 0]);
    assert.equal(res.tokens.cached, 80_000);
    assert.equal(res.tokens.input, 20_000);
    assert.equal(res.tokens.output, 12_000);
    assert.deepEqual(res.tokens.stages, [23_000, 45_000, 0, 0, 0]);
  });
});

describe("profileResponseToSettings & settingsToBackendProfile", () => {
  test("round-trips enabled effort and model_default context window", () => {
    const settings = adapters.profileResponseToSettings({
      api_key_masked: "sk-***99",
      api_key_bound: true,
      profile: {
        schemaVersion: 1,
        provider: {
          id: "primary",
          apiType: "anthropic-messages",
          baseUrl: "https://api.example.com/anthropic",
          modelId: "deepseek-flash",
        },
        contextWindowPreset: "model_default",
        effortPreset: "custom",
        effortByUnit: { U1: "enabled", U2: "high", U3: "high", U4: "medium", U5: "max" },
        effortOverridesByRole: { "U2:judge": "enabled" },
        unitModelOverrides: {
          U2: { id: "u2", apiType: "anthropic-messages", baseUrl: "https://api.example.com/anthropic", modelId: "claude-opus-5.5" },
        },
        chatSubagentModel: "deepseek-flash",
        chatSubagentEffort: "enabled",
      },
    });

    assert.equal(settings.contextWindow, "model_default");
    assert.equal(settings.stageEfforts.U1, "enabled");
    assert.equal(settings.gateEfforts["U2:judge"], "enabled");
    assert.equal(settings.chatSubagentEffort, "enabled");

    const back = adapters.settingsToBackendProfile(settings);
    assert.equal(back.contextWindowPreset, "model_default");
    assert.equal(back.effortByUnit.U1, "enabled");
    assert.equal(back.unitModelOverrides.U2.modelId, "claude-opus-5.5");
    assert.equal(back.unitModelOverrides.U1, undefined);
  });

  test("round-trips per-stage and chat-subagent custom Base URL, API protocol, and masked keys", () => {
    const settings = adapters.profileResponseToSettings({
      api_key_masked: "sk-p...11",
      api_key_bound: true,
      route_credentials: {
        U1: { has_api_key: true, api_key_bound: true, api_key_masked: "sk-o...22", uses_custom_endpoint: true },
        U2: { has_api_key: false, api_key_bound: false, api_key_masked: "", uses_custom_endpoint: false },
        chat: { has_api_key: true, api_key_bound: true, api_key_masked: "sk-g...33", uses_custom_endpoint: true },
      },
      profile: {
        schemaVersion: 1,
        provider: {
          id: "primary",
          apiType: "anthropic-messages",
          baseUrl: "https://anthropic.example",
          modelId: "claude-sonnet-5",
        },
        contextWindowPreset: "500k",
        effortPreset: "custom",
        effortByUnit: { U1: "medium", U2: "high", U3: "high", U4: "medium", U5: "high" },
        effortOverridesByRole: {},
        unitModelOverrides: {
          U1: {
            id: "u1",
            apiType: "openai-chat-completions",
            baseUrl: "https://openai.example/v1",
            modelId: "gpt-6.2-sol",
          },
          U2: {
            id: "u2",
            apiType: "anthropic-messages",
            baseUrl: "https://anthropic.example",
            modelId: "claude-opus-5.5",
          },
        },
        chatSubagentModel: "gemini-4-neon",
        chatSubagentEffort: "medium",
        chatSubagentProvider: {
          id: "chat",
          apiType: "google-generative-ai",
          baseUrl: "https://gemini.example/v1beta",
          modelId: "gemini-4-neon",
        },
      },
    });

    assert.equal(settings.stageModels.U1, "gpt-6.2-sol");
    assert.equal(settings.routeOverrides.U1.apiType, "openai-chat-completions");
    assert.equal(settings.routeOverrides.U1.baseUrl, "https://openai.example/v1");
    assert.equal(settings.routeOverrides.U1.apiKeyMasked, "sk-o...22");
    assert.equal(settings.stageModels.U2, "claude-opus-5.5");
    assert.equal(settings.routeOverrides.U2.baseUrl, "");
    assert.equal(settings.routeOverrides.U2.apiType, "");
    assert.equal(settings.routeOverrides.chat.baseUrl, "https://gemini.example/v1beta");
    assert.equal(settings.routeOverrides.chat.apiType, "google-generative-ai");

    const back = adapters.settingsToBackendProfile(settings);
    assert.equal(back.unitModelOverrides.U1.baseUrl, "https://openai.example/v1");
    assert.equal(back.unitModelOverrides.U1.apiType, "openai-chat-completions");
    assert.equal(back.unitModelOverrides.U1.modelId, "gpt-6.2-sol");
    assert.equal(back.unitModelOverrides.U2.baseUrl, "https://anthropic.example");
    assert.equal(back.unitModelOverrides.U2.modelId, "claude-opus-5.5");
    assert.equal(back.chatSubagentProvider?.baseUrl, "https://gemini.example/v1beta");
    assert.equal(back.chatSubagentProvider?.apiType, "google-generative-ai");
    assert.equal(back.chatSubagentProvider?.modelId, "gemini-4-neon");
  });
});

describe("chatHistoryToMessages & workspaceMetaToWorkItem", () => {
  test("reconciles committed proposal events and hydrates workspace deliverables", () => {
    const msgs = adapters.chatHistoryToMessages(
      [
        { role: "user", message: "调整 U2 目标函数权重" },
        {
          role: "assistant",
          ok: true,
          reply: "建议修改目标函数并热修 U2。",
          action: "confirm_proposal",
          proposal: {
            proposal_id: "prop_1",
            epoch_id: "ep_1",
            summary: "调整目标函数权重",
            target_unit: "U2",
            target_nodes: ["model_formulation"],
            affected_paths: ["work/reports/MODEL_DESIGN.md"],
            execution_mode: "focus_patch",
            instruction: "将成本权重从 0.5 调至 0.7",
            accepted: ["成本权重=0.7"],
            rejected: [],
            status: "pending",
          },
        },
        {
          role: "system",
          event: "proposal_committed",
          proposal_id: "prop_1",
          execution_mode: "focus_patch",
        },
      ],
      null,
    );

    assert.equal(msgs.length, 3);
    assert.equal(msgs[2].type, "proposal");
    assert.equal(msgs[2].proposal.status, "committed");

    const work = adapters.workspaceMetaToWorkItem(
      {
        project_id: "mcm_2026_demo",
        name: "2026 美赛测试",
        contest: "mcm",
        u1_confirm_mode: "manual",
        status: "paused",
        current_unit: "U2",
      },
      null,
      [{ relative_path: "论文/main.pdf", name: "main.pdf", folder: "论文", size_bytes: 2048 }],
      [],
      null,
      {
        running: false,
        project_id: "mcm_2026_demo",
        units: { U1: { status: "passed" }, U2: { status: "paused_confirm" } },
        stage_durations: { U1: 42, U2: 18 },
      },
    );

    assert.equal(work.status, "paused");
    assert.equal(work.currentStage, "U2");
    assert.deepEqual(work.stagesDone, ["U1"]);
    assert.equal(work.files[0].artifactPath, "产物/论文/main.pdf");
    assert.equal(work.messages.some((m) => m.type === "confirm" && m.stage === "U2"), true);
  });
});

describe("subscribeWorkspaceEvents & URL helpers", () => {
  test("unwraps SSE payload envelope, preserves timestamp, and invokes onReconnect", () => {
    class FakeEventSource {
      static lastInstance = null;
      constructor(url) {
        this.url = url;
        this.listeners = new Map();
        this.closed = false;
        FakeEventSource.lastInstance = this;
      }
      addEventListener(name, fn) {
        this.listeners.set(name, fn);
      }
      removeEventListener(name) {
        this.listeners.delete(name);
      }
      emit(name, raw) {
        const fn = this.listeners.get(name);
        if (fn) fn({ data: JSON.stringify(raw) });
      }
      close() {
        this.closed = true;
      }
    }

    const prevES = globalThis.EventSource;
    globalThis.EventSource = FakeEventSource;
    try {
      const received = [];
      let reconnects = 0;
      const unsub = client.subscribeWorkspaceEvents(
        "proj_1",
        (evName, data) => received.push({ evName, data }),
        { onReconnect: () => { reconnects += 1; } },
      );
      const es = FakeEventSource.lastInstance;
      es.onopen?.();
      es.emit("log", {
        type: "log",
        timestamp: "2026-12-14T11:30:00Z",
        payload: { unit: "U2", message: "建模推导完成" },
      });
      es.onerror?.();
      es.onopen?.();
      unsub();

      assert.equal(es.closed, true);
      assert.equal(reconnects, 1);
      assert.equal(received.length, 1);
      assert.equal(received[0].evName, "log");
      assert.equal(received[0].data.unit, "U2");
      assert.equal(received[0].data.message, "建模推导完成");
      assert.equal(received[0].data.timestamp, "2026-12-14T11:30:00Z");

      const baseWork = adapters.workspaceMetaToWorkItem({
        project_id: "proj_1",
        name: "Test",
        contest: "mcm",
        u1_confirm_mode: "manual",
        status: "running",
        current_unit: "U2",
      });
      const updated = workspaceSync.applyWorkspaceSseEvent(baseWork, "log", received[0].data);
      assert.equal(updated.stageLogs.U2.at(-1).text, "建模推导完成");
      assert.equal(updated.stageLogs.U2.at(-1).ts, "11:30:00");
    } finally {
      globalThis.EventSource = prevES;
    }
  });

  test("builds safe export and artifact download URLs stripping leading 产物/", () => {
    assert.equal(client.workspaceExportUrl("p 1"), "/api/workspaces/p%201/export");
    assert.equal(
      client.artifactDownloadUrl("p1", "产物/论文/main.pdf"),
      "/api/workspaces/p1/artifacts/download?path=%E8%AE%BA%E6%96%87%2Fmain.pdf",
    );
    assert.equal(
      client.artifactDownloadUrl("p1", "论文/main.pdf", true),
      "/api/workspaces/p1/artifacts/download?path=%E8%AE%BA%E6%96%87%2Fmain.pdf&inline=true",
    );
  });
});
