/* Frontend contract tests verifying backend DTO adapters, SSE envelope unwrapping, and URL helpers. */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, describe, test } from "node:test";
import { createServer } from "vite";

let server;
let adapters;
let client;
let workspaceSync;
let liveThinkingBus;
let latexPackages;
let textSelection;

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
  liveThinkingBus = await server.ssrLoadModule("/src/lib/liveThinkingBus.ts");
  latexPackages = await server.ssrLoadModule("/src/data/latexPackages.ts");
  textSelection = await server.ssrLoadModule("/src/hooks/useTextSelection.ts");
});

after(async () => {
  if (server) await server.close();
});

describe("telemetryToWorkMetrics", () => {
  test("does not reuse an older session's token count when the new model omits usage", () => {
    const result = adapters.telemetryToWorkMetrics({ tier1_global: {
      context_reported: false, context_used: 99800, physical_window: 64000, hard_threshold: 57600,
    }});
    assert.equal(result.cache.contextReported, false);
    assert.equal(result.cache.contextUsed, 0);
    assert.equal(result.cache.contextPct, 0);
  });
  test("uses the physical window at completion and only shows 100% for a full window", () => {
    const metric = (context_used, hard_threshold = 450_000) => adapters.telemetryToWorkMetrics({
      tier1_global: { context_used, hard_threshold, physical_window: 500_000, weighted_hit_rate: 0.9525 },
    }).cache;
    const last = metric(447_866);
    assert.equal(last.hitRate, 95);
    assert.equal(last.contextPct, 90);
    assert.equal(last.contextUsed, 447_866);
    assert.equal(last.contextWindow, 500_000);
    assert.equal(last.hardThreshold, 450_000);
    assert.equal(metric(450_000).contextPct, 90);
    assert.equal(metric(250_000, 0).contextPct, 50);
    assert.equal(metric(499_999).contextPct, 99);
    assert.equal(metric(500_000).contextPct, 100);
    assert.equal(metric(520_000).contextPct, 100);
  });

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
  test("dedicated vision routes need a model and an endpoint, inherited routes do not", async () => {
    const { visionConfigIssue } = await server.ssrLoadModule("/src/components/settings/slotHelpers.ts");
    const visionPrimary = { enabled: true, usePrimaryProvider: true, modelId: "", baseUrl: "" };
    assert.equal(visionConfigIssue({ visionPrimary }), "");
    assert.match(visionConfigIssue({ visionPrimary: { ...visionPrimary, usePrimaryProvider: false } }), /主视觉/);
    const visionSecondary = { modelId: "reviewer", baseUrl: "" };
    assert.match(visionConfigIssue({ visionPrimary, visionSecondary }), /第二视觉/);
    assert.equal(visionConfigIssue({ visionPrimary, visionSecondary: { ...visionSecondary, baseUrl: "http://localhost/v1" } }), "");
  });

  test("clearing inherited review roles drops stale overrides and preserves provider limits", () => {
    const provider = { id: "primary", apiType: "openai-chat", baseUrl: "http://localhost/v1", modelId: "main" };
    const route = { ...provider, modelId: "custom", baseUrl: "http://localhost/custom",
      maxOutputTokens: 16384, supportedLevelsOverride: ["medium", "high"], effortMapping: { max: "high" } };
    const profile = { provider, unitModelOverrides: { U3: route }, chatSubagentProvider: route,
      figureArtistOverrides: { artist_2: route }, effortOverridesByRole: {} };
    const before = adapters.profileResponseToSettings({
      profile: { ...profile, effortOverridesByRole: { "U3:robustness": "max", "U5:formula_review": "low" } },
    });
    const current = adapters.profileResponseToSettings({ profile }, before);
    current.figureArtistModels.artist_1 = { modelId: "", apiType: "anthropic-messages" };
    const saved = adapters.settingsToBackendProfile(current, profile);
    assert.equal(saved.effortOverridesByRole["U3:robustness"], undefined);
    assert.equal(saved.effortOverridesByRole["U5:formula_review"], undefined);
    assert.equal(saved.figureArtistOverrides.artist_1.apiType, "anthropic-messages");
    for (const slot of [saved.unitModelOverrides.U3, saved.chatSubagentProvider, saved.figureArtistOverrides.artist_2]) {
      assert.equal(slot.maxOutputTokens, 16384);
      assert.deepEqual(slot.supportedLevelsOverride, route.supportedLevelsOverride);
      assert.deepEqual(slot.effortMapping, route.effortMapping);
    }
  });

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

describe("workspace uploads", () => {
  test("preserves filenames and bytes and stops unreadable files before POST", async () => {
    const original = globalThis.fetch;
    let posts = 0;
    const params = { name: "case", contest: "mcm", confirmMode: "manual" };
    try {
      globalThis.fetch = async (url, init) => {
        posts++;
        assert.equal(url, "/api/workspaces");
        const part = init.body.get("files");
        assert.equal(part.name, "附件/题面.pdf");
        assert.equal(await part.text(), "sample");
        return Response.json({ workspace: { project_id: "test" } });
      };
      const file = new File(["sample"], "题面.pdf");
      Object.defineProperty(file, "webkitRelativePath", { value: "附件/题面.pdf" });
      await client.createWorkspace({ ...params, files: [file] });
      file.arrayBuffer = async () => { throw new Error("unreadable"); };
      await assert.rejects(client.createWorkspace({ ...params, files: [file] }), /无法读取.*题面/);
      assert.equal(posts, 1);
    } finally {
      globalThis.fetch = original;
    }
  });
});

describe("stage transitions", () => {
  const reopen = (units, countdown = null) => adapters.workspaceMetaToWorkItem(
    { project_id: "continued", name: "demo", contest: "mcm", status: "running", current_unit: "U1" },
    null, [], [], null, { running: false, units, confirm_countdown: countdown },
  );

  test("selects the first incomplete checkpoint and ignores stale countdowns", () => {
    const passed = { status: "passed" };
    const old = { unit: "U2", state: "running", remaining_seconds: 12 };
    for (const status of ["cancelled", "unavailable", "pending"]) {
      const item = reopen({ U1: passed, U2: { status }, U4: { status: "failed" } }, old);
      assert.equal(item.currentStage, "U2");
      assert.equal(item.status, "paused");
      assert.equal(item.messages.some((m) => m.type === "confirm"), false);
    }
    const item = reopen({ U1: passed, U2: passed, U3: passed });
    assert.equal(item.currentStage, "U4");
    assert.equal(item.status, "paused");
  });

  test("preserves the current confirmation card without jumping past it", () => {
    const item = reopen({ U1: { status: "paused_confirm" }, U3: { status: "failed" } },
      { unit: "U1", state: "paused", remaining_seconds: 45, total_seconds: 300 });
    assert.equal(item.currentStage, "U1");
    assert.equal(item.status, "paused");
    const card = item.messages.filter((m) => m.type === "confirm");
    assert.equal(card.length, 1);
    assert.equal(card[0].remainingSec, 45);
    assert.equal(card[0].paused, true);
  });

  test("keeps an unavailable U2 review on stage two, distinct from an explicit rerun", async () => {
    const item = adapters.workspaceMetaToWorkItem(
      { project_id: "p", name: "demo", contest: "mcm", status: "running", current_unit: "U1" },
      null, [], [], null, { running: false, units: { U1: { status: "passed" }, U2: { status: "unavailable" } } },
    );
    assert.equal(item.currentStage, "U2");
    assert.equal(item.status, "paused");
    assert.match(item.messages[0].title, /检查未完成/);
    const running = workspaceSync.applyWorkspaceSseEvent(item, "unit_status", { unit: "U2", status: "running" });
    assert.equal(running.messages.some((m) => m.title.includes("可继续推进")), false);
    const paused = workspaceSync.applyWorkspaceSseEvent(running, "unit_status", {
      unit: "U2", status: "unavailable", error: "timeout",
    });
    assert.equal(paused.status, "paused");
    const stepCard = [...paused.messages].reverse().find((m) => m.type === "steps");
    assert.ok(stepCard);
    assert.equal(stepCard.live, false);
    assert.equal(stepCard.logs.at(-1).text, "timeout");
    assert.equal(paused.messages.at(-1).type, "agent");
    assert.equal(paused.messages.at(-1).isError, true);
    assert.match(paused.messages.at(-1).text, /timeout/);
    const dup = workspaceSync.applyWorkspaceSseEvent(paused, "unit_status", {
      unit: "U2", status: "unavailable", error: "timeout",
    });
    assert.equal(dup.messages.filter((m) => m.type === "agent" && m.isError).length, 1);
    const original = globalThis.fetch;
    const requests = [];
    try {
      globalThis.fetch = async (_url, init) => {
        requests.push(JSON.parse(init.body));
        return Response.json({ accepted: true });
      };
      await client.runWorkflow("p", "U2", "manual");
      await client.runWorkflow("p", "U2", "manual", true);
      assert.deepEqual(requests.map((r) => r.force_start), [false, true]);
    } finally {
      globalThis.fetch = original;
    }
  });

  test("scopes cancellation to the displayed run when available", async () => {
    const original = globalThis.fetch;
    const urls = [];
    try {
      globalThis.fetch = async (url) => {
        urls.push(url);
        return Response.json({ cancelled: true });
      };
      await client.cancelWorkflow("test", "run +1");
      await client.cancelWorkflow("test");
      assert.deepEqual(urls, ["/api/workspaces/test/cancel?run_id=run%20%2B1", "/api/workspaces/test/cancel"]);
    } finally {
      globalThis.fetch = original;
    }
  });

  test("late workflow completion cannot pause a newer run", () => {
    const emit = workspaceSync.applyWorkspaceSseEvent;
    const initial = reopen({ U1: { status: "passed" } });
    const active = emit(initial, "unit_status", { unit: "U2", status: "running", run_id: "current" });
    assert.equal(emit(active, "workflow_done", { cancelled: true, run_id: "old" }), active);
    const stopped = emit(active, "workflow_done", { cancelled: true, run_id: "current" });
    assert.equal(stopped.status, "paused");
    assert.equal(stopped.activeRunId, null);
  });

  test("replaces the initial title, preserves history and handles restart followed by running", () => {
    const emit = workspaceSync.applyWorkspaceSseEvent;
    const work = adapters.workspaceMetaToWorkItem({
      project_id: "demo", name: "demo", contest: "mcm", status: "paused", current_unit: "U1",
    });
    let w = emit(work, "unit_status", { unit: "U1", status: "running" });
    assert.equal(w.messages.length, 1);
    w = emit(w, "log", { unit: "U1", message: "intake" });
    w = emit(w, "unit_status", { unit: "U1", status: "passed" });
    w = emit(w, "unit_status", { unit: "U2", status: "running", run_id: "run_2" });
    assert.equal(w.activeRunId, "run_2");
    assert.equal(w.currentStage, "U2");
    assert.equal(w.messages[0].logs.at(-1).text, "intake");
    assert.match(w.messages[0].title, /^已完成阶段 1/);
    assert.match(w.messages[1].title, /^正在运行阶段 2/);
    w = emit(w, "unit_restarted", { unit: "U1" });
    w = emit(w, "unit_status", { unit: "U1", status: "running" });
    assert.equal(w.currentStage, "U1");
    assert.equal(w.stagesDone.includes("U1"), false);
    assert.equal(w.messages.length, 3);
    assert.equal(w.messages.filter((m) => m.live).length, 1);
    assert.doesNotMatch(w.messages[1].title, /已完成|当前阶段|正在运行/);
    assert.match(w.messages[2].title, /^正在运行阶段 1/);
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
      const localDate = new Date("2026-12-14T11:30:00Z");
      const expectedTs = [localDate.getHours(), localDate.getMinutes(), localDate.getSeconds()]
        .map((n) => String(n).padStart(2, "0"))
        .join(":");
      assert.equal(updated.stageLogs.U2.at(-1).ts, expectedTs);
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

describe("live workspace snapshots", () => {
  const meta = { project_id: "p", name: "模型", status: "running", contest: "cumcm", current_unit: "U4" };
  test("keeps the latest main-agent todo list per stage across SSE and HTTP updates", async () => {
    const { parseToolCall } = await server.ssrLoadModule("/src/lib/toolArgs.ts");
    const { applyWorkspaceSseEvent, mergeStageTodoLogs } = workspaceSync;
    const tag = "tool_detail";
    const ts = "2026-12-16T12:34:56Z";
    const call = (todos, role = "primary") => "[" + role + "] 工具参数 · TodoWrite " + JSON.stringify({ todos });
    const original = { tag, ts, seq: 3, text: call([{ content: "核对底图", status: "pending" }]) };
    const empty = adapters.workspaceMetaToWorkItem(meta);
    let work = { ...empty, stageTodoLogs: mergeStageTodoLogs(undefined, { U4: original }) };
    assert.equal(work.stageLogs.U4.length, 0);
    assert.equal(parseToolCall(work.stageTodoLogs.U4.text).todos[0].status, "pending");

    const emit = (seq, unit, message) => {
      work = applyWorkspaceSseEvent(work, "log", { unit, seq, tag, timestamp: ts, message });
    };
    emit(4, "U5", call(["编辑论文"]));
    const completed = call([{ content: "核对底图", status: "completed", priority: "high" }]);
    emit(6, "U4", completed);
    emit(5, "U4", original.text);
    emit(7, "U4", call(["审稿清单"], "judge/figure"));
    assert.equal(work.stageTodoLogs.U4.text, completed);
    assert.equal(work.stageTodoLogs.U5.seq, 4);
    const stale = mergeStageTodoLogs(work.stageTodoLogs, { U4: original });
    assert.equal(stale, work.stageTodoLogs);

    emit(8, "U4", call([]));
    assert.deepEqual(parseToolCall(work.stageTodoLogs.U4.text).todos, []);
    assert.equal(work.stageTodoLogs.U5.seq, 4);
  });

  test("recovers complete tasks from legacy truncated arguments and flags the partial list", async () => {
    const { parseToolCall } = await server.ssrLoadModule("/src/lib/toolArgs.ts");
    const parsed = parseToolCall('[primary] 工具参数 · TodoWrite {"todos":[{"content":"检查 {公式}","status":"completed"},{"content":"检查');
    assert.equal(parsed.todosIncomplete, true);
    assert.deepEqual(parsed.todos.map((todo) => todo.content), ["检查 {公式}"]);
    assert.equal(parseToolCall('工具参数 · TodoWrite {"todos":{"todos":[]}}').todos.length, 0);
  });

  test("log tags survive bootstrap, SSE, HTTP reconciliation and stage filters", async () => {
    const { filterLogs, logCategory } = await server.ssrLoadModule("/src/components/workbench/RunLog.tsx");
    const ts = "2026-12-16T12:34:56Z";
    const skill = { seq: 1, ts, tag: "skill_loaded", level: "info", text: "已载入 u4_figure/SKILL.md", milestone: true };
    let w = adapters.workspaceMetaToWorkItem(meta, null, [], [], null, null, null, { by_unit: { U4: [skill] } });
    assert.equal(w.stageLogs.U4[0].tag, "skill_loaded");
    for (let seq = 2; seq <= 1668; ++seq) {
      w = workspaceSync.applyWorkspaceSseEvent(w, "log", { unit: "U4", timestamp: ts, tag: "tool:Read", message: "工具", seq });
    }
    assert.equal(w.stageLogs.U4.length, 1668);
    assert.equal(w.stageLogs.U4[0].seq, 1);
    const judge = { seq: 1669, ts, tag: "judge_verdict", level: "warn", text: "有建议", milestone: true };
    const cut = { seq: 1670, ts, tag: "compact:live_cut", level: "ok", text: "动态小切" };
    w = workspaceSync.applyWorkspaceSseEvent(w, "log", { unit: "U4", timestamp: ts, ...judge, message: judge.text });
    assert.equal(w.messages[0].logs.at(-1).tag, judge.tag);
    const logs = workspaceSync.mergeStageLogs(w.stageLogs, { U4: [judge, cut] }, 1668).U4;
    assert.equal(logs.length, 1670);
    assert.deepEqual(filterLogs(logs, "setup").map(l => l.seq), [1]);
    assert.equal(filterLogs(logs, "tool").length, 1667);
    assert.equal(filterLogs(logs, "review")[0].text, "有建议");
    assert.equal(filterLogs(logs, "compact")[0].text, "动态小切");
    assert.equal(filterLogs(logs, "problem")[0].seq, 1669);
    assert.equal(logCategory({ text: "历史日志", ts })[1], "");
  });

  test("same-second duplicates survive, a stale HTTP response retains newer SSE and retries do not duplicate", () => {
    const ts = "2026-12-16T12:34:56Z";
    const rows = [1, 2].map(seq => ({ ts, text: "同一日志", seq }));
    let w = adapters.workspaceMetaToWorkItem(meta);
    w = workspaceSync.applyWorkspaceSseEvent(w, "log", { unit: "U4", timestamp: ts, message: "新行", seq: 3 });
    w.stageLogs = workspaceSync.mergeStageLogs(w.stageLogs, { U4: rows });
    assert.deepEqual(w.stageLogs.U4.map(r => r.seq), [1, 2, 3]);
    assert.equal(workspaceSync.applyWorkspaceSseEvent(w, "log", { unit: "U4", message: "新行", seq: 3 }), w);
    for (let seq = 4; seq <= 1010; ++seq) {
      w = workspaceSync.applyWorkspaceSseEvent(w, "log", { unit: "U4", message: "进度", seq });
    }
    assert.equal(w.stageLogs.U4.length, 1010);
    assert.equal(w.stageLogs.U4[0].seq, 1);
  });
  test("document identities survive reorder and update, and an empty snapshot removes stale artifacts", () => {
    const file = { name: "图例.md", rel_path: "work/reports/图例.md", size_bytes: 10, version: "old" };
    const map = documents => adapters.workspaceMetaToWorkItem(meta, null, [
      { name: "old.pdf", relative_path: "论文/old.pdf", size_bytes: 3 },
    ], [], null, null, null, null, { documents, stage_docs: {} });
    const a = map([file]);
    const b = map([{ ...file, rel_path: "work/reports/其他.md" }, { ...file, version: "new" }]);
    assert.equal(a.files[0].id, b.files[1].id);
    assert.equal(b.files[1].version, "new");
    assert.equal(map([]).files.length, 0);
    assert.doesNotMatch(a.messages[0].logs[0].text, /产出文件|配图 \d/);
  });
  test("an HTTP delta fills a gap before the newest SSE row without losing older entries", () => {
    const line = seq => ({ seq, text: "消息", ts: "2026-12-16T12:34:56Z" });
    const merged = workspaceSync.mergeStageLogs({ U4: [line(9), line(10), line(12), line(13)] },
      { U4: [line(11), line(12)] }, 10);
    assert.deepEqual(merged.U4.map(r => r.seq), [9, 10, 11, 12, 13]);
  });
  test("archive paths keep reserved characters, version and disposition separate", () => {
    const path = "产物/原始数据/附件 #.zip", entry = "数据 A/测试 & 图#3+%.PNG";
    const url = new URL(client.workspaceDocumentRawUrl("p", path, { entry, inline: false, version: "v2" }), "http://localhost");
    assert.deepEqual(Object.fromEntries(url.searchParams), { path, entry, v: "v2", inline: "false" });
    assert.equal(url.hash, "");
  });
  test("lobby durations, failure notes and the active checkpoint agree after rehydration", () => {
    const w = adapters.workspaceMetaToWorkItem({ ...meta, status: "paused", stage_durations: { U4: 53 },
      unit_states: { U1: { status: "passed" }, U4: { status: "failed", notes: "复核失败" } } });
    assert.equal(w.currentStage, "U4");
    assert.equal(w.status, "failed");
    assert.equal(w.stageDurations.U4, 53);
    assert.match(w.messages[0].title, /执行失败/);
    assert.equal(w.messages[0].logs[0].text, "复核失败");
    const next = workspaceSync.applyWorkspaceSseEvent(w, "unit_restarted", { unit: "U4" });
    assert.equal(next.unitStates.U4.status, "running");
    assert.equal(next.unitStates.U4.notes, "");
  });

  test("direct patch execution badges survive history rehydration and live SSE transitions", () => {
    const hist = {
      project_id: "p",
      history: [
        { role: "user", message: "把路线图字号放大" },
        {
          role: "assistant",
          action: "direct_local_patch",
          reply: "按直接补丁处理。",
          direct_patch_execution: {
            dispatched: false,
            queued: true,
            status: "queued",
            reason: "workspace_running",
            patch_job_id: "dp_job1",
            position: 1,
            fig_id: "fig01_roadmap",
          },
        },
      ],
      memory: "",
      epoch: null,
      pending_proposal: null,
      countdown: null,
    };
    let w = adapters.workspaceMetaToWorkItem(meta, null, [], [], null, null, hist);
    const agentMsg = w.messages.find((m) => m.type === "agent");
    assert.ok(agentMsg);
    assert.equal(agentMsg.directPatchTone, "queued");
    assert.equal(agentMsg.directPatchJobId, "dp_job1");
    assert.match(agentMsg.directPatchStatus, /已入队/);

    w = workspaceSync.applyWorkspaceSseEvent(w, "direct_patch_status", {
      dispatched: true,
      async: true,
      status: "running",
      mode: "focus_patch",
      patch_job_id: "dp_job1",
      op_id: "op_fp1",
      fig_id: "fig01_roadmap",
    });
    const runningMsg = w.messages.find((m) => m.type === "agent");
    assert.equal(runningMsg.directPatchTone, "running");
    assert.equal(runningMsg.directPatchOpId, "op_fp1");
    assert.match(runningMsg.directPatchStatus, /正在后台执行/);

    w = workspaceSync.applyWorkspaceSseEvent(w, "figure_patched", {
      dispatched: true,
      async: true,
      status: "completed",
      mode: "focus_patch",
      patch_job_id: "dp_job1",
      fig_id: "fig01_roadmap",
    });
    const doneMsg = w.messages.find((m) => m.type === "agent");
    assert.equal(doneMsg.directPatchTone, "ok");
    assert.match(doneMsg.directPatchStatus, /已生效/);
  });

  test("Batch 3: cache alerts override green lamp, unknown pricing hides fake savings", () => {
    const res = adapters.telemetryToWorkMetrics({
      tier1_global: {
        weighted_hit_rate: 0.87,
        health_lamp: "green",
        pricing_known: false,
        cost_usd: 0,
        cache_saved_usd: 0,
        input_tokens: 100_000,
        cache_read_tokens: 87_000,
        output_tokens: 2_000,
      },
      alerts: [
        { code: "cache_not_effective", severity: "red", unit: "U5", step_index: 42, message: "连续两步缓存为 0" },
        { code: "ttl_expired_drop", severity: "yellow", unit: "U2", step_index: 12, message: "疑似 TTL 过期" },
      ],
    });
    assert.equal(res.cache.hitRate, 87);
    assert.equal(res.cache.healthLamp, "red");
    assert.equal(res.cache.redAlertCount, 1);
    assert.equal(res.cache.yellowAlertCount, 1);
    assert.equal(res.cache.alerts.length, 2);
    assert.equal(res.cache.pricingKnown, false);
    assert.equal(res.cache.savedPct, 0);
  });

  test("Batch 3: hydration preserves in-flight user prompts and maps auto-repair cards and repair rounds", async () => {
    const formatMod = await server.ssrLoadModule("/src/lib/format.ts");
    const existing = [
      { type: "user", clientMsgId: "cmsg_pending", text: "第一行\n第二行", sendStatus: "sending", timestamp: "12:00:01" },
    ];
    const hydratedBeforePersist = adapters.chatHistoryToMessages([
      { role: "system", event: "auto_repair_started", unit: "U5", round_index: 2, issue_count: 3, issue_codes: ["SYM_DRIFT"] },
    ]);
    const merged = adapters.mergeHydratedChatMessages(existing, hydratedBeforePersist);
    assert.equal(merged.some((m) => m.type === "repair" && m.stage === "U5" && m.roundIndex === 2), true);
    assert.equal(merged.some((m) => m.type === "user" && m.clientMsgId === "cmsg_pending"), true);

    const hydratedAfterPersist = adapters.chatHistoryToMessages([
      { role: "user", client_msg_id: "cmsg_pending", message: "第一行\n第二行", timestamp: "2026-12-19T12:00:01Z" },
    ]);
    const deduped = adapters.mergeHydratedChatMessages(existing, hydratedAfterPersist);
    assert.equal(deduped.filter((m) => m.type === "user").length, 1);
    assert.equal(deduped[0].sendStatus, "sent");
    assert.ok(deduped[0].timestamp);

    let w = adapters.workspaceMetaToWorkItem(
      { ...meta, status: "running", current_unit: "U5" },
      null, [], [], null,
      { running: true, units: { U5: { status: "running", repair_rounds: 3 } } },
    );
    assert.equal(w.unitStates.U5.repairRounds, 3);
    assert.match(w.messages[0].title, /返修.*第 3 轮/);
    assert.equal(formatMod.statusInfo("running", "running", 3).text, "返修第 3 轮");

    w = workspaceSync.applyWorkspaceSseEvent(w, "stage_review", {
      unit: "U5",
      repair_rounds: 4,
      issue_count: 2,
      issue_codes: ["A", "B"],
      summary: "修复 2 项问题",
    });
    assert.equal(w.unitStates.U5.repairRounds, 4);
    assert.equal(w.messages.some((m) => m.type === "repair" && m.roundIndex === 4), true);
  });

  test("Batch 3: TodoWrite parser exposes checklist items and coalesceToolLogRows deduplicates pairs", async () => {
    const toolArgs = await server.ssrLoadModule("/src/lib/toolArgs.ts");
    const runLog = await server.ssrLoadModule("/src/components/workbench/RunLog.tsx");

    const parsed = toolArgs.parseToolCall(
      '[primary] 工具参数 · TodoWrite {"todos":[{"id":"1","content":"核对量纲","status":"completed","priority":"high"},{"id":"2","content":"重跑灵敏度","status":"in_progress","priority":"medium"}]}',
    );
    assert.ok(parsed);
    assert.equal(parsed.todos.length, 2);
    assert.equal(parsed.todos[0].content, "核对量纲");
    assert.equal(parsed.todos[1].status, "in_progress");
    assert.match(parsed.summary, /重跑灵敏度/);

    const truncated = toolArgs.parseToolCall(
      '[primary] 工具参数 · TodoWrite {"todos":[{"content":"任务一","status":"completed","priority":"high"},{"content":"未完截断',
    );
    assert.ok(truncated);
    assert.equal(truncated.todos.length, 1);
    assert.equal(truncated.todos[0].content, "任务一");

    const coalesced = runLog.coalesceToolLogRows([
      { seq: 1, ts: "10:00:01", tag: "tool:Edit", level: "info", text: "[primary] 调用工具 Edit" },
      { seq: 2, ts: "10:00:01", tag: "tool_detail", level: "info", text: '[primary] 工具参数 · Edit {"file_path":"a.py"}' },
      { seq: 3, ts: "10:00:02", tag: "tool:Bash", level: "warn", text: "[primary] 工具异常: exit 1" },
      { seq: 4, ts: "10:00:03", tag: "tool:Read", level: "info", text: "[primary] 调用工具 Read" },
    ]);
    assert.deepEqual(coalesced.map((r) => r.seq), [2, 3, 4]);
  });
});

describe("workbench presentation across reloads", () => {
  test("round-trips a closed aside with a focused stage, file and active tab", async () => {
    const { readStudioLocation, studioLocationHash } = await server.ssrLoadModule("/src/lib/studioNavigation.ts");
    const workbench = {
      view: "workbench", workId: "ws_test", stage: "U2", panel: "stage-detail", fileId: "paper", aside: "closed",
    };
    assert.deepEqual(readStudioLocation(studioLocationHash(workbench)), workbench);
    assert.equal(readStudioLocation("#view=workbench&work=ws_test&stage=U2").aside, undefined);
    assert.equal(readStudioLocation("#view=workbench&aside=invalid").aside, undefined);
  });

  test("new sessions validate team numbers and explicitly empty package defaults", async () => {
    const { validTeamNumber, validPackages } = await server.ssrLoadModule("/src/lib/newSessionDraft.ts");
    for (const id of ["", " 0123456 ", "a_2-B"]) assert.equal(validTeamNumber(id), true);
    for (const id of ["a b", "甲组", "0".repeat(33)]) assert.equal(validTeamNumber(id), false);
    for (const value of [[], ["bm", "microtype"]]) assert.equal(validPackages(value), true);
    for (const value of [null, {}, "bm", ["bad-id"], ["bm", "bm"]]) assert.equal(validPackages(value), false);
  });

  test("an empty list of favorites remains empty on reload", async () => {
    const { resolveCatalogPrefsHydration } = await server.ssrLoadModule("/src/state/figureStudioHelpers.ts");
    const state = resolveCatalogPrefsHydration({ prefs: { favorite_palettes: [], favorite_colormaps: [] } });
    assert.deepEqual(state.favoritePalettes, []);
    assert.deepEqual(state.favoriteColormaps, []);
  });

  test("new session accepts valid tab overrides and falls back to settings for invalid or cleared choices", async () => {
    const { draftValidators } = await server.ssrLoadModule("/src/lib/newSessionDraft.ts");
    const { uiKey, readSessionUi, writeSessionUi } = await server.ssrLoadModule("/src/hooks/useSessionUi.ts");
    for (const [name, allowed, invalid] of [
      ["contest", ["mcm", "apmcm", "cumcm"], "unknown"],
      ["output", ["D:/papers", ""], {}],
      ["confirmMode", ["manual", "auto"], "always"],
    ]) {
      const key = uiKey("new-session-test", name);
      for (const value of [...allowed, null, invalid]) {
        writeSessionUi(key, value);
        assert.equal(readSessionUi(key, null, draftValidators[name]), value === invalid ? null : value);
      }
    }
  });

  test("keeps display preferences scoped to the workspace, stage and browser tab", async () => {
    const descriptor = Object.getOwnPropertyDescriptor(globalThis, "sessionStorage");
    const entries = new Map();
    Object.defineProperty(globalThis, "sessionStorage", {
      configurable: true,
      value: {
        getItem: (key) => entries.get(key) ?? null,
        setItem: (key, value) => entries.set(key, value),
        removeItem: (key) => entries.delete(key),
      },
    });
    try {
      const { uiKey, readSessionUi, writeSessionUi } = await server.ssrLoadModule("/src/hooks/useSessionUi.ts");
      const original = uiKey("work", "first", "U2", "todo");
      const otherStage = uiKey("work", "first", "U3", "todo");
      const otherWork = uiKey("work", "second", "U2", "todo");
      entries.set(original, "true");
      entries.set(otherStage, "invalid JSON");
      assert.equal(readSessionUi(original, false), true);
      assert.equal(readSessionUi(otherStage, false), false);
      assert.equal(readSessionUi(otherWork, false), false);
      writeSessionUi(original, false);
      assert.equal(entries.get(original), "false");
    } finally {
      if (descriptor) Object.defineProperty(globalThis, "sessionStorage", descriptor);
      else delete globalThis.sessionStorage;
    }
  });
});

describe("2026-12-23 UI regression contracts", () => {
  test("repair card wraps long provider text, reveals hidden issue count, and stage detail explains focused history", () => {
    const css = readFileSync(new URL("../src/styles/layout.css", import.meta.url), "utf8");
    const chat = readFileSync(new URL("../src/components/workbench/ChatStream.tsx", import.meta.url), "utf8");
    const stage = readFileSync(new URL("../src/components/workbench/StageDetailPanel.tsx", import.meta.url), "utf8");
    assert.match(css, /\.repair-card-summary\s*\{[^}]*overflow-wrap:\s*anywhere/s);
    assert.match(css, /\.repair-card\s*\{[^}]*min-width:\s*0/s);
    assert.match(chat, /const totalIssueCount = Math\.max\(m\.issueCount \|\| 0, m\.issueCodes\.length\)/);
    // run_p D-p1: hidden codes stay reachable through an explicit expand toggle; chips expose their full code via title.
    assert.match(chat, /展开全部 \$\{totalIssueCount\} 项/);
    assert.match(chat, /title=\{code\}/);
    assert.match(chat, /is-clamped/);
    assert.match(css, /\.repair-card-summary\.is-clamped/);
    assert.match(stage, /stage-focus-banner/);
    assert.match(stage, /回到当前阶段/);
  });
});


describe("live thinking multiplexing & stale-chunk recovery contracts", () => {
  test("live thinking bus caches snapshots, notifies subscribers, and tracks transport state", () => {
    liveThinkingBus.resetLiveThinkingBus();
    const seen = [];
    let transportEvents = 0;
    const unsub = liveThinkingBus.subscribeLiveThinking("proj_1", "U5", (s) => seen.push(s));
    const unsubTransport = liveThinkingBus.subscribeLiveThinkingTransport(() => { transportEvents += 1; });
    liveThinkingBus.publishLiveThinking("proj_1", "U5", { active: true, phase: "stream", text: "甲", elapsed_s: 1, tool: "" });
    liveThinkingBus.publishLiveThinking("proj_1", "U5", { active: true, phase: "stream", text: "甲乙", elapsed_s: 2, tool: "" });
    assert.equal(seen.length, 2);
    assert.equal(seen[1].text, "甲乙");
    assert.equal(liveThinkingBus.getLiveThinkingSnapshot("proj_1", "U5").text, "甲乙");
    assert.equal(liveThinkingBus.isLiveThinkingTransportConnected("proj_1"), false);
    liveThinkingBus.setLiveThinkingTransport("proj_1", true);
    assert.equal(liveThinkingBus.isLiveThinkingTransportConnected("proj_1"), true);
    assert.equal(transportEvents, 1);
    unsub();
    unsubTransport();
    liveThinkingBus.resetLiveThinkingBus();
  });

  test("workspace SSE reports open/disconnect and delivers multiplexed live_thinking frames", () => {
    class FakeEventSource {
      static lastInstance = null;
      constructor(url) { this.url = url; this.listeners = new Map(); FakeEventSource.lastInstance = this; }
      addEventListener(name, fn) { this.listeners.set(name, fn); }
      removeEventListener(name) { this.listeners.delete(name); }
      emit(name, raw) { const fn = this.listeners.get(name); if (fn) fn({ data: JSON.stringify(raw) }); }
      close() { this.closed = true; }
    }
    const prevES = globalThis.EventSource;
    globalThis.EventSource = FakeEventSource;
    try {
      const received = [];
      const counters = { open: 0, disconnect: 0, reconnect: 0 };
      const unsub = client.subscribeWorkspaceEvents("proj_1", (name, data) => received.push({ name, data }), {
        onOpen: () => { counters.open += 1; },
        onDisconnected: () => { counters.disconnect += 1; },
        onReconnect: () => { counters.reconnect += 1; },
      });
      const es = FakeEventSource.lastInstance;
      es.onopen?.();
      es.emit("live_thinking", {
        type: "live_thinking",
        payload: { channel: "U5", snapshot: { active: true, phase: "stream", text: "推理", elapsed_s: 1, tool: "" } },
      });
      es.onerror?.();
      es.onopen?.();
      unsub();
      assert.deepEqual(counters, { open: 2, disconnect: 1, reconnect: 1 });
      assert.equal(received.length, 1);
      assert.equal(received[0].name, "live_thinking");
      assert.equal(received[0].data.channel, "U5");
      assert.equal(received[0].data.snapshot.text, "推理");
    } finally {
      globalThis.EventSource = prevES;
    }
  });

  test("live-thinking hook does not create dedicated EventSource connections and boot has white-screen fallback", () => {
    const hook = readFileSync(new URL("../src/hooks/useLiveThinking.ts", import.meta.url), "utf8");
    const sync = readFileSync(new URL("../src/state/useWorkspaceSync.ts", import.meta.url), "utf8");
    const figStudio = readFileSync(new URL("../src/state/FigureStudioContext.tsx", import.meta.url), "utf8");
    const main = readFileSync(new URL("../src/main.tsx", import.meta.url), "utf8");
    const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
    assert.equal(hook.includes("new EventSource"), false);
    assert.match(hook, /eventSeq/);
    assert.match(sync, /live_thinking/);
    assert.match(sync, /setLiveThinkingTransport/);
    assert.match(sync, /IDLE_POLL_INTERVAL_MS/);
    assert.match(figStudio, /finalizeRegenSuccessRef/);
    assert.doesNotMatch(figStudio, /\[studio\.activeWork\?\.id, studio\.activeWork\?\.isDemo, finalizeRegenSuccess, studio\]/);
    assert.match(main, /vite:preloadError/);
    assert.match(html, /boot-fallback/);
  });
});

describe("new-session LaTeX package options", () => {
  test("exposes unique optional package ids grouped into categories", () => {
    const options = latexPackages.LATEX_PACKAGE_OPTIONS;
    const ids = options.map((pkg) => pkg.id);
    assert.equal(new Set(ids).size, ids.length);
    assert.ok(ids.includes("siunitx"));
    assert.ok(ids.includes("tcolorbox"));
    assert.ok(ids.includes("unicode-math"));
    assert.ok(ids.includes("multirow"));
    for (const added of ["gradbars", "diagbox", "tabularray", "rotating", "cancel", "mhchem"]) {
      assert.ok(ids.includes(added), `missing ${added}`);
    }
    for (const removed of ["tikz", "forest", "subcaption", "pgfplots"]) {
      assert.equal(ids.includes(removed), false, `unexpected ${removed}`);
    }
    assert.equal(latexPackages.LATEX_PACKAGE_CATEGORIES.length >= 5, true);
    for (const pkg of options) {
      assert.ok(pkg.label && pkg.packageName && pkg.description && pkg.category);
    }
  });

  test("every option has a showcase preview, in-modal toggle, and no CUMCM option filtering", () => {
    const options = latexPackages.LATEX_PACKAGE_OPTIONS;
    const modal = readFileSync(
      new URL("../src/components/settings/LatexPackageShowcaseModal.tsx", import.meta.url),
      "utf8",
    );
    for (const pkg of options) {
      assert.ok(modal.includes(`case "${pkg.id}":`), `missing showcase preview for ${pkg.id}`);
    }
    assert.match(modal, /role="switch"/);
    assert.match(modal, /onToggle\(option\.id\)/);
    const view = readFileSync(new URL("../src/views/NewSessionView.tsx", import.meta.url), "utf8");
    assert.equal(view.includes("hiddenCumcmPackages"), false);
    assert.match(view, /LatexPackageShowcaseModal/);
    assert.match(view, /section-collapse-btn/);
    assert.ok(view.includes("latex-pkg-preview-btn"));
  });
});

describe("chat selection pill scroll isolation", () => {
  test("ignores scrolls from unrelated containers and repositions only for ancestor scrolls", () => {
    const fakeContainer = { contains: (n) => n === "chat-text-node" };
    const stageLogBox = { contains: () => false };
    assert.equal(textSelection.isScrollRelevantToSelection(stageLogBox, "chat-text-node"), false);
    assert.equal(textSelection.isScrollRelevantToSelection(fakeContainer, "chat-text-node"), true);
    assert.equal(textSelection.isScrollRelevantToSelection(documentLikeRoot(), "chat-text-node"), true);
    function documentLikeRoot() { return { contains: () => true }; }
  });
});
