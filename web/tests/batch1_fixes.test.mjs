/* Regression tests for Batch 1 Track 5 frontend fixes (P0-2, D1, B1, B2, B5, B9, B10, B11, D2, D3, D4, D5). */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, describe, test } from "node:test";
import { createServer } from "vite";

let server;
let adapters;
let client;
let workspaceSync;
let modelConfigSections;
let htmlLiveCanvas;
let svgLiveCanvas;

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
  modelConfigSections = await server.ssrLoadModule("/src/components/settings/ModelConfigSections.tsx");
  htmlLiveCanvas = await server.ssrLoadModule("/src/components/figureWorkbench/WorkbenchHtmlLiveCanvas.tsx");
  svgLiveCanvas = await server.ssrLoadModule("/src/components/figureWorkbench/WorkbenchSvgLiveCanvas.tsx");
});

after(async () => {
  if (server) await server.close();
});

describe("P0-2 + D1: ModelConfigSections artist key isolation & follow-primary reset", () => {
  test("resolveArtistProbeApiKey never leaks U4/primary API key to a mismatched endpoint", () => {
    const resolve = modelConfigSections.resolveArtistProbeApiKey;
    // 1. Explicit artist key always wins
    assert.equal(
      resolve({
        artistKey: "sk-artist-1",
        effBaseUrl: "https://other.example/v1",
        effApiType: "openai-chat-completions",
        u4BaseUrl: "https://u4.example/v1",
        u4ApiType: "openai-chat-completions",
        u4RouteKey: "sk-u4",
        primaryBaseUrl: "https://primary.example/v1",
        primaryApiType: "anthropic-messages",
        primaryApiKey: "sk-primary",
      }),
      "sk-artist-1",
    );

    // 2. Matching normalized U4 endpoint inherits U4 route key (trailing slash / case insensitive)
    assert.equal(
      resolve({
        artistKey: "",
        effBaseUrl: "https://U4.Example/v1///",
        effApiType: "openai-chat-completions",
        u4BaseUrl: "https://u4.example/v1",
        u4ApiType: "openai-chat-completions",
        u4RouteKey: "sk-u4",
        primaryBaseUrl: "https://primary.example/v1",
        primaryApiType: "anthropic-messages",
        primaryApiKey: "sk-primary",
      }),
      "sk-u4",
    );

    // 3. Matching primary endpoint inherits primary key when U4 route key is absent/different
    assert.equal(
      resolve({
        artistKey: "",
        effBaseUrl: "https://primary.example/v1/",
        effApiType: "anthropic-messages",
        u4BaseUrl: "https://u4.example/v1",
        u4ApiType: "openai-chat-completions",
        u4RouteKey: "sk-u4",
        primaryBaseUrl: "https://primary.example/v1",
        primaryApiType: "anthropic-messages",
        primaryApiKey: "sk-primary",
      }),
      "sk-primary",
    );

    // 4. Custom third-party endpoint MUST receive empty string — NEVER leak U4 or primary key
    assert.equal(
      resolve({
        artistKey: "",
        effBaseUrl: "https://third-party.example/v1",
        effApiType: "openai-chat-completions",
        u4BaseUrl: "https://u4.example/v1",
        u4ApiType: "openai-chat-completions",
        u4RouteKey: "sk-u4",
        primaryBaseUrl: "https://primary.example/v1",
        primaryApiType: "anthropic-messages",
        primaryApiKey: "sk-primary",
      }),
      "",
    );

    // 5. Same baseUrl but different apiType also does not leak
    assert.equal(
      resolve({
        artistKey: "",
        effBaseUrl: "https://primary.example/v1",
        effApiType: "openai-chat-completions",
        u4BaseUrl: "https://primary.example/v1",
        u4ApiType: "anthropic-messages",
        u4RouteKey: "sk-u4",
        primaryBaseUrl: "https://primary.example/v1",
        primaryApiType: "anthropic-messages",
        primaryApiKey: "sk-primary",
      }),
      "",
    );
  });

  test("source contracts: artist drawers use resolveArtistProbeApiKey and '一键跟随主模型' resets U1-U5 routes, keys & probes", () => {
    const src = readFileSync(new URL("../src/components/settings/ModelConfigSections.tsx", import.meta.url), "utf8");
    assert.equal(src.includes("keys.artistKeys.artist_1 || keys.routeApiKeys.U4 || keys.apiKey"), false);
    assert.equal(src.includes("keys.artistKeys[aid] || keys.routeApiKeys.U4 || keys.apiKey"), false);
    assert.ok((src.match(/resolveArtistProbeApiKey\(/g) || []).length >= 4);

    const followIdx = src.indexOf("一键跟随主模型");
    assert.ok(followIdx > 0);
    const handlerBlock = src.slice(Math.max(0, followIdx - 1400), followIdx);
    assert.ok(handlerBlock.includes("createEmptyRouteOverride()"));
    assert.ok(handlerBlock.includes("routeApiKeys"));
    assert.ok(handlerBlock.includes("setSlotProbes"));
  });
});

describe("B5 + B11 (part 1): FigureStudioContext draft migration, loadSeq race guard & undo clearing", () => {
  test("source contracts verify draft->work migration, loadSeqRef race guard, multi-load wbLoading, and undo reset", () => {
    const src = readFileSync(new URL("../src/state/FigureStudioContext.tsx", import.meta.url), "utf8");

    // loadSeqRef prevents stale response from overwriting newer click
    assert.ok(src.includes("const loadSeqRef = useRef<Record<string, number>>({})"));
    assert.ok(src.includes("if (loadSeqRef.current[key] !== seq) return;"));
    assert.ok(src.includes("setWbLoading(loadingWbKeysRef.current.size > 0);"));
    // Does not short-circuit on local draft when forceReload or artistId is truthy
    assert.ok(src.includes("!forceReload && !artistId"));
    // Clears undo/redo when reloading with forceReload or artistId
    assert.ok(src.includes("delete undoMapRef.current[key];"));
    assert.ok(src.includes("delete redoMapRef.current[key];"));

    // saveActiveWorkbenchToPaper migrates draft:* -> work:${workId}:${targetFigId}
    const saveStart = src.indexOf("const saveActiveWorkbenchToPaper =");
    const saveEnd = src.indexOf("const canPrevPalette =", saveStart);
    const saveSlice = src.slice(saveStart, saveEnd > saveStart ? saveEnd : saveStart + 6500);
    assert.ok(saveSlice.includes('if (activeWbItem.key.startsWith("draft:"))'));
    assert.ok(saveSlice.includes("const workKey = `work:${workId}:${targetFigId}`"));
    assert.ok(saveSlice.includes("setWbWorkCache((prev) => ({"));
    assert.ok(saveSlice.includes("setWbDrafts((prev) => prev.filter((draft) => draft.key !== oldDraftKey))"));
    assert.ok(saveSlice.includes("setActiveWbKey(workKey)"));

    // bumpFigureHistory exposed on context for FigureCandidatesModal
    assert.ok(src.includes("bumpFigureHistory: (workId: string, figId: string) => void;"));
  });
});

describe("B1 + B2 + B9: WorkbenchHtmlLiveCanvas palette alignment, scene passthrough, KaTeX pre-render & XSS escaping", () => {
  test("prerenderHtmlKatex strips scripts, pre-renders $...$/\\(...\\)/$$...$$ outside <svg>, and injects katex.min.css", () => {
    const raw = `<!doctype html><html><head><style>:root{--x:1}</style></head><body>
      <div class="fig">
        <svg class="scene"><text>$not_math$</text></svg>
        <div class="lbl" data-edit="formula">$F_{mi} = C I / h^2$</div>
        <div class="lbl">inline \\(\\alpha + \\beta\\)</div>
      </div>
      <script>window.__ran = true;</script>
    </body></html>`;
    const prepared = htmlLiveCanvas.preparePreviewSrcDoc(raw);
    assert.equal(/<script\b/i.test(prepared), false, "all <script> tags must be stripped");
    assert.ok(prepared.includes('class="katex"'), "KaTeX markup must be pre-rendered on host");
    assert.ok(prepared.includes("katex.min.css"), "KaTeX CSS link must be auto-injected when missing");
    assert.ok(prepared.includes("<text>$not_math$</text>"), "SVG inner text must not be corrupted by HTML math pass");
  });

  test("escapeHtml escapes dangerous HTML characters and renderMathHtml fallback escapes", () => {
    assert.equal(
      htmlLiveCanvas.escapeHtml('<img src=x onerror="alert(1)">\'&'),
      "&lt;img src=x onerror=&quot;alert(1)&quot;&gt;&#39;&amp;",
    );
    const canvasSrc = readFileSync(
      new URL("../src/components/figureWorkbench/WorkbenchCanvas.tsx", import.meta.url),
      "utf8",
    );
    const svgSrc = readFileSync(
      new URL("../src/components/figureWorkbench/WorkbenchSvgLiveCanvas.tsx", import.meta.url),
      "utf8",
    );
    const htmlSrc = readFileSync(
      new URL("../src/components/figureWorkbench/WorkbenchHtmlLiveCanvas.tsx", import.meta.url),
      "utf8",
    );
    for (const [name, s] of [
      ["WorkbenchCanvas", canvasSrc],
      ["WorkbenchSvgLiveCanvas", svgSrc],
      ["WorkbenchHtmlLiveCanvas", htmlSrc],
    ]) {
      assert.ok(s.includes("<em>${escapeHtml(tex)}</em>"), `${name} renderMathHtml fallback must escape tex`);
    }
    assert.ok(htmlSrc.includes("<span>${escapeHtml(text)}</span>"), "insertNode with iconSvg must escape label");
  });

  test("HTML live canvas uses toDiagramPaletteTokens, passes svg.scene through, removes allow-scripts, and protects KaTeX/icon edits", () => {
    const htmlSrc = readFileSync(
      new URL("../src/components/figureWorkbench/WorkbenchHtmlLiveCanvas.tsx", import.meta.url),
      "utf8",
    );
    assert.ok(htmlSrc.includes("toDiagramPaletteTokens(tokens)"));
    assert.ok(htmlSrc.includes('svg.scene:not([data-edit="illustration"])'));
    assert.ok(htmlSrc.includes('(/\\bscene\\b/i.test(cls) && explicit !== "illustration")'));
    assert.ok(htmlSrc.includes('annotation[encoding="application/x-tex"]'));
    assert.ok(htmlSrc.includes('sandbox="allow-same-origin"'));
    assert.equal(htmlSrc.includes('sandbox="allow-same-origin allow-scripts"'), false);
    assert.ok(htmlSrc.includes("applyTextPatchToElement(el, patch.text, doc)"));
  });
});

describe("B10: WorkbenchSvgLiveCanvas, WorkbenchInspector & FigureWorkbenchView fixes", () => {
  test("parseUseMatrix preserves rotation angle for rotated Y-axis outlined text", () => {
    const makeEl = (transform) => ({
      getAttribute: (name) => (name === "transform" ? transform : null),
    });
    // -90 deg rotation matrix: a=0, b=-10, c=10, d=0, e=25, f=180
    const rotated = svgLiveCanvas.parseUseMatrix(makeEl("matrix(0, -10, 10, 0, 25, 180)"));
    assert.ok(rotated);
    assert.equal(rotated.x, 25);
    assert.equal(rotated.y, 180);
    assert.equal(rotated.scale, 10);
    assert.equal(rotated.angleDeg, -90);

    // 0 deg horizontal matrix
    const horiz = svgLiveCanvas.parseUseMatrix(makeEl("matrix(11.5, 0, 0, 11.5, 10, 20)"));
    assert.ok(horiz);
    assert.equal(horiz.angleDeg, 0);
    assert.equal(horiz.scale, 11.5);
  });

  test("isNonRecolorablePaint skips url(...) gradients and all white/none variants", () => {
    const skip = svgLiveCanvas.isNonRecolorablePaint;
    for (const val of [
      "",
      "none",
      "transparent",
      "url(#grad1)",
      " URL(#linear) ",
      "#fff",
      "#FFF",
      "#ffffff",
      "#FFFFFF",
      "white",
      " WHITE ",
      "rgb(255, 255, 255)",
      "rgba(255, 255, 255, 1)",
    ]) {
      assert.equal(skip(val), true, `expected skip for ${JSON.stringify(val)}`);
    }
    for (const val of ["#1D4E89", "var(--c1)", "rgb(30, 64, 175)", "steelblue"]) {
      assert.equal(skip(val), false, `expected recolorable for ${JSON.stringify(val)}`);
    }
  });

  test("source contracts for Step 4 shape scan, undo selection refresh, inspector mode gating, and shortcut deps", () => {
    const svgSrc = readFileSync(
      new URL("../src/components/figureWorkbench/WorkbenchSvgLiveCanvas.tsx", import.meta.url),
      "utf8",
    );
    assert.ok(svgSrc.includes('const hasIllustration = Array.from(tagged).some((el) => el.getAttribute("data-nma-kind") === "illustration")'));
    assert.ok(svgSrc.includes("onSelectDomRef.current(curEl ? readSvgElementInfo(curEl) : null)"));
    assert.ok(svgSrc.includes("tn.setAttribute(\"transform\", `rotate(${angleDeg} ${rx} ${ry})`)"));

    const inspSrc = readFileSync(
      new URL("../src/components/figureWorkbench/WorkbenchInspector.tsx", import.meta.url),
      "utf8",
    );
    assert.ok(inspSrc.includes('{item.mode === "html_live" && ('));
    assert.ok(inspSrc.includes('{item.mode === "html_live" ? ('));

    const viewSrc = readFileSync(
      new URL("../src/views/FigureWorkbenchView.tsx", import.meta.url),
      "utf8",
    );
    assert.match(
      viewSrc,
      /pointerenter[\s\S]*?pointerleave[\s\S]*?\}, \[workbenchIdentity, fs\.wbDraftsReady\]\);/,
    );
  });
});

describe("B11 (part 2): FigureCandidatesModal selection sync, focusNonce split & work filtering", () => {
  test("source contracts verify res.ok selection update, split focusNonce effect, work filter & target work status", () => {
    const src = readFileSync(
      new URL("../src/components/workbench/FigureCandidatesModal.tsx", import.meta.url),
      "utf8",
    );
    assert.ok(src.includes("if (res.ok || res.selected_candidate)"));
    assert.ok(src.includes("fs.bumpFigureHistory(target.workId, target.figId)"));
    assert.ok(src.includes('const targetWork = studio.works.find((w) => w.id === target.workId);'));
    assert.ok(src.includes('const isPipelineRunning = targetWork?.status === "running";'));
    assert.ok(src.includes("const visibleModals = fs.candidatesModals.filter((target) =>"));
    // setSwitchingVerId("") effect depends ONLY on [targetKey], not target.focusNonce
    assert.match(src, /setSwitchingVerId\(""\);\s*setError\(""\);\s*\}, \[targetKey\]\);/);
  });
});

describe("D2: adapters.ts running repair card status logic", () => {
  test("does NOT supersede the active running repair card on the current stage", () => {
    const work = adapters.workspaceMetaToWorkItem(
      { project_id: "p1", name: "demo", contest: "mcm", status: "running", current_unit: "U4" },
      null,
      [],
      [],
      null,
      { running: true, units: { U4: { status: "running", repair_rounds: 2 } } },
      {
        project_id: "p1",
        history: [
          { role: "system", event: "auto_repair_started", unit: "U4", round_index: 1, issue_count: 2, issue_codes: ["A"] },
          { role: "system", event: "auto_repair_started", unit: "U4", round_index: 2, issue_count: 1, issue_codes: ["B"] },
        ],
        memory: "",
        epoch: null,
        pending_proposal: null,
        countdown: null,
      },
    );
    const repairs = work.messages.filter((m) => m.type === "repair");
    assert.equal(repairs.length, 2);
    assert.equal(repairs[0].roundIndex, 1);
    assert.equal(repairs[0].status, "superseded", "older round must be superseded");
    assert.equal(repairs[1].roundIndex, 2);
    assert.notEqual(repairs[1].status, "superseded", "current latest running repair round must NOT be superseded");
    assert.ok(!repairs[1].status || repairs[1].status === "active");
  });

  test("marks earlier repair card superseded when a later card exists for the same stage even if repair_rounds is 0", () => {
    const work = adapters.workspaceMetaToWorkItem(
      { project_id: "p2", name: "demo", contest: "mcm", status: "running", current_unit: "U5" },
      null,
      [],
      [],
      null,
      { running: true, units: { U5: { status: "running", repair_rounds: 0 } } },
      {
        project_id: "p2",
        history: [
          { role: "system", event: "auto_repair_started", unit: "U5", round_index: 1, issue_count: 1, issue_codes: ["X"] },
          { role: "system", event: "auto_repair_started", unit: "U5", round_index: 2, issue_count: 1, issue_codes: ["Y"] },
        ],
        memory: "",
        epoch: null,
        pending_proposal: null,
        countdown: null,
      },
    );
    const repairs = work.messages.filter((m) => m.type === "repair");
    assert.equal(repairs[0].status, "superseded");
    assert.notEqual(repairs[1].status, "superseded");
    assert.ok(!repairs[1].status || repairs[1].status === "active");
  });
});

describe("D3: CSS stacking contexts, z-index tokens & editorial log contrast", () => {
  test("overlays.css removes separate z-index stacking contexts on panel/viewer stacks", () => {
    const css = readFileSync(new URL("../src/styles/overlays.css", import.meta.url), "utf8");
    assert.equal(/\.ps-panel-stack\s*\{\s*z-index\s*:/i.test(css), false);
    assert.equal(/\.ps-viewer-stack\s*\{\s*z-index\s*:/i.test(css), false);
  });

  test("tokens.css places popover (145) and select-pill (148) above floating (140) and below revise-popover (150)", () => {
    const css = readFileSync(new URL("../src/styles/tokens.css", import.meta.url), "utf8");
    const getZ = (name) => {
      const m = new RegExp(`--z-${name}\\s*:\\s*(\\d+)`).exec(css);
      assert.ok(m, `missing --z-${name}`);
      return Number(m[1]);
    };
    const zFloat = getZ("floating");
    const zPopover = getZ("popover");
    const zPill = getZ("select-pill");
    const zRevise = getZ("revise-popover");
    assert.equal(zPopover, 145);
    assert.equal(zPill, 148);
    assert.ok(zFloat < zPopover && zPopover < zPill && zPill < zRevise);
  });

  test("theme-overrides.css restores editorial stage-detail-log-box dark plate without dangling comma", () => {
    const css = readFileSync(new URL("../src/styles/theme-overrides.css", import.meta.url), "utf8");
    assert.equal(/html\[data-theme="editorial"\]\s*\.stage-detail-log-box\s*,/.test(css), false);
    assert.match(
      css,
      /html\[data-theme="editorial"\]\s*\.stage-detail-log-box\s*\{[^}]*background:\s*#1d1813;[^}]*border-color:\s*#1d1813;/s,
    );
  });
});

describe("D4: SSE backoff reconnect, new events, version-before-refresh & log history preservation", () => {
  test("subscribeWorkspaceEvents registers new events and reconnects with exponential backoff on CLOSED", async () => {
    const instances = [];
    class MockEventSource {
      static CLOSED = 2;
      constructor(url) {
        this.url = url;
        this.readyState = 1;
        this.listeners = new Map();
        this.closed = false;
        instances.push(this);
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
        this.readyState = MockEventSource.CLOSED;
      }
    }

    const prevES = globalThis.EventSource;
    globalThis.EventSource = MockEventSource;
    try {
      const seen = [];
      let reconnects = 0;
      let disconnects = 0;
      const unsub = client.subscribeWorkspaceEvents(
        "proj_sse",
        (evName, data) => seen.push({ evName, data }),
        {
          onReconnect: () => { reconnects += 1; },
          onDisconnected: () => { disconnects += 1; },
          reconnectBaseMs: 15,
          reconnectMaxMs: 60,
        },
      );
      assert.equal(instances.length, 1);
      const first = instances[0];
      assert.ok(first.listeners.has("figure_regenerated"));
      assert.ok(first.listeners.has("patch_undo_failed"));
      assert.ok(first.listeners.has("operation_cancel_requested"));

      // Error before first open (initial failure -> CLOSED) still reconnects and fires onReconnect when next opens
      first.readyState = MockEventSource.CLOSED;
      first.onerror?.();
      assert.equal(disconnects, 1);
      assert.equal(first.closed, true);

      await new Promise((r) => setTimeout(r, 40));
      assert.equal(instances.length, 2, "must create a new EventSource after CLOSED backoff");
      const second = instances[1];
      second.onopen?.();
      assert.equal(reconnects, 1, "onopen after error must trigger onReconnect even if first connection never opened");

      second.emit("figure_regenerated", { type: "figure_regenerated", payload: { fig_id: "fig1" } });
      second.emit("patch_undo_failed", { type: "patch_undo_failed", payload: { patch_id: "p9", error: "dirty" } });
      second.emit("operation_cancel_requested", { type: "operation_cancel_requested", payload: { op_id: "op1" } });
      assert.deepEqual(seen.map((s) => s.evName), [
        "figure_regenerated",
        "patch_undo_failed",
        "operation_cancel_requested",
      ]);

      unsub();
      assert.equal(second.closed, true);
    } finally {
      globalThis.EventSource = prevES;
    }
  });

  test("mergeStageLogs preserves older history when afterSeq === 0 on non-reset tail refresh", () => {
    const row = (seq) => ({ seq, ts: "2026-12-31T10:00:00Z", text: `line ${seq}` });
    const existing = { U1: Array.from({ length: 200 }, (_, i) => row(i + 1)) };
    const tail = Array.from({ length: 120 }, (_, i) => row(101 + i)); // seq 101..220
    const merged = workspaceSync.mergeStageLogs(existing, { U1: tail }, 0);
    assert.equal(merged.U1.length, 220);
    assert.equal(merged.U1[0].seq, 1);
    assert.equal(merged.U1[219].seq, 220);
  });

  test("applyWorkspaceSseEvent surfaces patch_undo_failed as an error message without duplicating", () => {
    const base = adapters.workspaceMetaToWorkItem({
      project_id: "p_undo",
      name: "demo",
      contest: "mcm",
      status: "paused",
      current_unit: "U4",
    });
    const once = workspaceSync.applyWorkspaceSseEvent(base, "patch_undo_failed", {
      patch_id: "patch_42",
      error: "文件已被手动修改",
    });
    const last = once.messages.at(-1);
    assert.equal(last.type, "agent");
    assert.equal(last.isError, true);
    assert.match(last.text, /patch_42/);
    assert.match(last.text, /文件已被手动修改/);
    const twice = workspaceSync.applyWorkspaceSseEvent(once, "patch_undo_failed", {
      patch_id: "patch_42",
      error: "文件已被手动修改",
    });
    assert.equal(twice, once);
  });

  test("useWorkspaceSync fetches versions BEFORE refreshBackendWorkspace and handles all 3 new events", () => {
    const src = readFileSync(new URL("../src/state/useWorkspaceSync.ts", import.meta.url), "utf8");
    assert.ok(src.includes('evName === "operation_cancel_requested"'));
    assert.ok(src.includes('evName === "figure_regenerated"'));
    assert.ok(src.includes('evName === "patch_undo_failed"'));
    // Initial sync fetches versions before refreshBackendWorkspace
    const initBlock = src.slice(src.indexOf("if (!versions.workflow)"), src.indexOf("const next = await fetchWorkspaceVersions"));
    assert.ok(initBlock.indexOf("fetchWorkspaceVersions") < initBlock.indexOf("refreshBackendWorkspace"));
  });
});

describe("D5: Cross-workspace figure annotation pin routing", () => {
  test("useWindowsState and StudioContext route pin create/update/delete by viewer projectId", () => {
    const winSrc = readFileSync(new URL("../src/state/useWindowsState.ts", import.meta.url), "utf8");
    const studioSrc = readFileSync(new URL("../src/state/StudioContext.tsx", import.meta.url), "utf8");
    assert.ok(winSrc.includes("updateComposerRegionsForWork"));
    assert.ok(winSrc.includes("getComposerRegionsForWork"));
    assert.ok((winSrc.match(/applyRegionsForWork\(/g) || []).length >= 4);
    assert.ok(studioSrc.includes("const updateComposerRegionsForWork = useCallback("));
    assert.ok(studioSrc.includes("composerDraftsByWorkRef.current.set(workId,"));
    assert.ok(studioSrc.includes("updateComposerRegionsForWork,"));
    assert.ok(studioSrc.includes("getComposerRegionsForWork,"));
  });
});
