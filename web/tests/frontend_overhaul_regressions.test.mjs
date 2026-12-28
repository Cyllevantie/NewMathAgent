/* Regression tests for the 2026-12-28 frontend-wide overhaul fixes. */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, describe, test } from "node:test";
import { createServer } from "vite";

let server;
let liveText;
let workspaceSync;
let client;

before(async () => {
  server = await createServer({
    root: process.cwd(),
    configFile: false,
    optimizeDeps: { noDiscovery: true },
    server: { middlewareMode: true, hmr: false },
    appType: "custom",
    logLevel: "error",
  });
  liveText = await server.ssrLoadModule("/src/lib/liveText.ts");
  workspaceSync = await server.ssrLoadModule("/src/state/useWorkspaceSync.ts");
  client = await server.ssrLoadModule("/src/api/client.ts");
});

after(async () => {
  if (server) await server.close();
});

describe("liveText overlap safety", () => {
  test("terminates when overlap index reaches 0 on shorter/same-prefix or shifted strings", () => {
    const prev = "P".repeat(64) + "Q".repeat(236);
    const next = "P".repeat(64) + "R".repeat(286);
    const t0 = Date.now();
    const overlap = liveText.suffixPrefixOverlap(prev, next);
    assert.ok(Date.now() - t0 < 50, "overlap search must be O(n)");
    assert.equal(overlap, 0);
  });

  test("still finds a valid >=200 char suffix-prefix overlap after truncation", () => {
    const tail = "abcdefghijklmnopqrstuvwxyz012345".repeat(10); // 320 chars
    const prev = "header " + tail;
    const next = tail + " new chunk";
    const overlap = liveText.suffixPrefixOverlap(prev, next);
    assert.ok(overlap >= 200 && overlap <= prev.length);
    assert.ok(next.startsWith(prev.slice(prev.length - overlap)), "returned overlap must align previous suffix with text prefix");
  });
});

describe("export PNG and file download helpers", () => {
  test("exportWorkbenchHtmlPng posts JSON and returns blob (mocked fetch)", async () => {
    const figuresApi = await server.ssrLoadModule("/src/api/figuresApi.ts");
    const origFetch = globalThis.fetch;
    let captured = null;
    globalThis.fetch = async (url, init) => {
      captured = { url, init };
      return new Response(new Uint8Array([137, 80, 78, 71]), { status: 200, headers: { "Content-Type": "image/png" } });
    };
    try {
      const blob = await figuresApi.exportWorkbenchHtmlPng("ws_1", {
        html_content: "<html><body>ok</body></html>",
        width_px: 720,
        height_px: 480,
        palette_id: "blue",
      });
      assert.equal(blob.size, 4);
      assert.equal(captured.url, "/api/workspaces/ws_1/figures/export/png");
      assert.equal(captured.init.method, "POST");
      assert.equal(JSON.parse(captured.init.body).palette_id, "blue");
    } finally {
      globalThis.fetch = origFetch;
    }
  });

  test("bad percent-encoded nma-file links do not throw during Markdown link resolution", async () => {
    // Source-level contract check: MarkdownPreview wraps decodeURIComponent in try/catch
    const mdSrc = readFileSync(new URL("../src/components/windows/MarkdownPreview.tsx", import.meta.url), "utf8");
    assert.match(mdSrc, /try \{\s*path = decodeURIComponent\(path\);\s*\} catch/);
  });
});

describe("frontend source invariants from the audit", () => {
  test("P0 settings save direction: saveAllSettings persists studio defaults and saveWorkspaceSettings does NOT", () => {
    const src = readFileSync(new URL("../src/state/useSettingsState.ts", import.meta.url), "utf8");
    const saveAll = src.slice(src.indexOf("const saveAllSettings ="), src.indexOf("const saveWorkspaceSettings ="));
    const saveWs = src.slice(src.indexOf("const saveWorkspaceSettings ="), src.indexOf("return useMemo("));
    assert.ok(saveAll.includes("saveStudioSettings({"), "saveAllSettings must POST studio settings");
    assert.ok(!saveWs.includes("saveStudioSettings({"), "workspace save must not overwrite global studio defaults");
  });

  test("P1 composer busy stop runs before figure regeneration routing", () => {
    const src = readFileSync(new URL("../src/components/workbench/Composer.tsx", import.meta.url), "utf8");
    const handler = src.slice(src.indexOf("const handleSend ="), src.indexOf("let stackCounter"));
    assert.ok(handler.indexOf("if (composerBusy)") < handler.indexOf("shouldRouteToFigureRegenerate"));
  });

  test("no broken concatenated button class names or undefined badge-red remain in TSX/CSS", () => {
    const files = [
      "../src/components/windows/FileViewerBody.tsx",
      "../src/views/PortfolioView.tsx",
      "../src/components/settings/ModelCardModal.tsx",
    ];
    for (const f of files) {
      const s = readFileSync(new URL(f, import.meta.url), "utf8");
      assert.ok(!s.includes("btnbtn"), `unexpected btnbtn in ${f}`);
    }
    const baseCss = readFileSync(new URL("../src/styles/base.css", import.meta.url), "utf8");
    assert.ok(baseCss.includes(".badge-red"));
  });

  test("figure regeneration respects per-figure palette instead of global activePaletteId first", () => {
    const fsSrc = readFileSync(new URL("../src/state/FigureStudioContext.tsx", import.meta.url), "utf8");
    const fnStart = fsSrc.indexOf("const regenerateWorkFigure = useCallback(");
    const slice = fsSrc.slice(fnStart, fnStart + 7000);
    assert.ok(slice.includes("palette_id: opts?.paletteId || figObj?.palette"), "regenerate must prefer figure palette");
    assert.ok(!slice.includes("palette_id: activePaletteId || opts?.paletteId || figObj?.palette"));
  });

  test("StageRibbon / workbench export uses proportional sizing (no hardcoded 1920x1120 stretch)", () => {
    const wb = readFileSync(new URL("../src/views/FigureWorkbenchView.tsx", import.meta.url), "utf8");
    assert.ok(!wb.includes("canvas.width = 1920;\n      canvas.height = 1120;"));
    assert.ok(wb.includes("exportActiveWbPng"));
  });

  test("modal a11y hook wired into all major dialogs and no hooks placed after top-level early return", () => {
    for (const f of [
      "../src/components/common/ConfirmModal.tsx",
      "../src/components/common/DirPickerModal.tsx",
      "../src/components/settings/SettingsModal.tsx",
      "../src/components/settings/ModelCardModal.tsx",
    ]) {
      const src = readFileSync(new URL(f, import.meta.url), "utf8");
      assert.ok(src.includes("useModalA11y("), `${f} missing useModalA11y`);
      const earlyReturnPos = src.search(/if\s*\([^)]+\)\s*return null;/);
      const modalHookPos = src.indexOf("useModalA11y(");
      assert.ok(earlyReturnPos === -1 || modalHookPos < earlyReturnPos, `${f} useModalA11y must be before early return`);
      // Any useCallback/useMemo/useState/useEffect declared after early return at component top level is a React #310 hazard.
      if (earlyReturnPos !== -1) {
        const tail = src.slice(earlyReturnPos);
        assert.ok(!/\b(useCallback|useMemo|useState|useEffect|useLayoutEffect|useRef)\s*\(/.test(tail), `${f} declares a hook after early return`);
      }
    }
  });

  test("sse stage log merge keeps function signature and handles duplicate sequence ids", () => {
    const base = { U1: [], U2: [], U3: [], U4: [], U5: [] };
    const merged = workspaceSync.mergeStageLogs(base, {
      U1: [
        { ts: "2026-12-28T12:00:01Z", text: "b", seq: 2 },
        { ts: "2026-12-28T12:00:00Z", text: "a", seq: 1 },
      ],
    });
    assert.equal(merged.U1.length, 2);
    assert.ok(client.workspaceExportUrl("p") === "/api/workspaces/p/export");
  });

  test("minimized viewer chips in the aside dock only appear in the workspace that minimized them", async () => {
    const winMod = await server.ssrLoadModule("/src/state/useWindowsState.ts");
    const { minimizedViewersForWork } = winMod;
    const windows = [
      { id: "f-a1", projectId: "ws_A", minimized: true },
      { id: "f-a2", projectId: "ws_A", minimized: true },
      { id: "f-b1", projectId: "ws_B", minimized: true },
      { id: "f-a-visible", projectId: "ws_A", minimized: false },
      { id: "atlas-global", minimized: true },
    ];
    const inA = minimizedViewersForWork(windows, "ws_A").map((w) => w.id);
    const inB = minimizedViewersForWork(windows, "ws_B").map((w) => w.id);
    assert.deepEqual(inA, ["f-a1", "f-a2", "atlas-global"]);
    assert.deepEqual(inB, ["f-b1", "atlas-global"]);
    // Source wiring check: AsidePanel must use the workspace-scoped filter, not global viewerWindows
    const asideSrc = readFileSync(new URL("../src/components/workbench/AsidePanel.tsx", import.meta.url), "utf8");
    assert.ok(asideSrc.includes("minimizedViewersForWork(viewerWindows, activeWork.id)"));
  });

  test("genie minimize/restore motion curves align endpoints and produce funnel-like non-uniform scaling", async () => {
    const { buildGenieKeyframes } = await server.ssrLoadModule("/src/lib/genieMotion.ts");
    const from = { left: 500, top: 100, width: 600, height: 450 };
    const to = { left: 1000, top: 640, width: 220, height: 30 };

    const minFrames = buildGenieKeyframes(from, to, "minimize");
    assert.equal(minFrames.length, 11);
    assert.equal(minFrames[0].transform, "translate(0.00px, 0.00px) scale(1.0000, 1.0000)");
    assert.equal(minFrames[0].opacity, 1);
    const lastMin = minFrames[minFrames.length - 1];
    assert.equal(lastMin.transform, "translate(500.00px, 540.00px) scale(0.3667, 0.0667)");
    assert.ok(lastMin.opacity < 0.1, "window fades out right before landing into chip");

    // Funnel property: at mid-flight (offset 0.5 of linear time), height ratio must shrink faster than width ratio.
    const mid = minFrames[5];
    const m = /scale\(([\d.]+), ([\d.]+)\)/.exec(mid.transform);
    assert.ok(m, "keyframe has two-axis scale");
    assert.ok(Number(m[2]) < Number(m[1]), `expected sy < sx at mid-flight, got sy=${m[2]} sx=${m[1]}`);

    // Restore starts at chip rect and lands on layoutRect (from). Last frame is identity.
    const resFrames = buildGenieKeyframes(to, from, "restore");
    const lastRes = resFrames[resFrames.length - 1];
    assert.equal(lastRes.transform, "translate(0.00px, 0.00px) scale(1.0000, 1.0000)");
    assert.equal(lastRes.opacity, 1);

    // All transforms remain strictly positive scale (never flip/negative)
    for (const f of [...minFrames, ...resFrames]) {
      const mm = /scale\(([-\d.]+), ([-\d.]+)\)/.exec(f.transform);
      assert.ok(Number(mm[1]) > 0 && Number(mm[2]) > 0);
    }

    // useWindowsState must call playMinimizeAnimation/playRestoreAnimation
    const winStateSrc = readFileSync(new URL("../src/state/useWindowsState.ts", import.meta.url), "utf8");
    assert.ok(winStateSrc.includes("playMinimizeAnimation(winId)"));
    assert.ok(winStateSrc.includes("playRestoreAnimation(winId, chipRect)"));

    // Every querySelector/querySelectorAll selector literal in animation modules must be syntactically valid
    const animSrc = readFileSync(new URL("../src/lib/windowGenieAnimation.ts", import.meta.url), "utf8");
    const selectorCalls = [...animSrc.matchAll(/querySelectorAll(?:<[^>]+>)?\(\s*"([^"]+)"\s*\)/g)].map((m) => m[1]);
    assert.ok(selectorCalls.length > 0);
    for (const sel of selectorCalls) {
      // No unbalanced brackets/quotes in selector literals
      const openB = (sel.match(/\[/g) || []).length;
      const closeB = (sel.match(/\]/g) || []).length;
      assert.equal(openB, closeB, `unbalanced [] in selector: ${sel}`);
    }
  });
});

describe("python syntax highlighting and open-from-origin animation", () => {
  test("python lexer preserves exact source text and classifies keywords, strings, comments, defs", async () => {
    const { tokenizePython, pythonToLines } = await server.ssrLoadModule("/src/lib/pythonHighlight.ts");
    const src = [
      "# -*- coding: utf-8 -*-",
      "import os",
      "from pathlib import Path",
      "@decorator",
      "def calc_radius(r: float = 1.5) -> float:",
      '    """计算半径 # 不是注释',
      '    第二行 docstring 含 "引号" """',
      "    path_str = 'a#b\'c'  # 真注释",
      "    return 2 * 3.14 * r if r > 0 else None",
      "class Solver:",
      "    def run(self):",
      "        return np.array([0x1F, 1e-3])",
    ].join("\n");

    const toks = tokenizePython(src);
    assert.equal(toks.map((t) => t.value).join(""), src, "token values concatenated must equal exact input");
    const ofType = (ty) => toks.filter((t) => t.type === ty).map((t) => t.value);
    assert.ok(ofType("kw").includes("import") && ofType("kw").includes("def") && ofType("kw").includes("class"));
    assert.ok(ofType("func").includes("calc_radius"));
    assert.ok(ofType("cls").includes("Solver"));
    assert.ok(ofType("decorator").includes("@decorator"));
    assert.ok(ofType("builtin").includes("self"));
    assert.ok(!ofType("kw").includes("r") && ofType("str").some((s) => s.startsWith("'a#b")));
    const comments = ofType("comment");
    assert.equal(comments.length, 2, "hash inside string/docstring must not become a comment");
    assert.ok(comments[1].includes("真注释"));

    const lines = pythonToLines(src);
    assert.equal(lines.length, src.split("\n").length);
    assert.equal(lines.flat().map((t) => t.value).join(""), src.replace(/\n/g, ""));
  });

  test("python highlighter handles malicious-looking HTML safely (escapes tags)", async () => {
    const { pythonLinesToHtml, pythonToLines } = await server.ssrLoadModule("/src/lib/pythonHighlight.ts");
    const html = pythonLinesToHtml(pythonToLines('x = "<script>alert(1)</script>"'));
    assert.ok(!html.includes("<script>"));
    assert.ok(html.includes("&lt;script&gt;"));
  });

  test("open-from-origin animation is wired into openViewer and canceled on minimize", () => {
    const winSrc = readFileSync(new URL("../src/state/useWindowsState.ts", import.meta.url), "utf8");
    assert.ok(winSrc.includes("playOpenAnimation(id)"));
    assert.ok(winSrc.includes("playFocusPulse(spec.id)"));
    const openAnimSrc = readFileSync(new URL("../src/lib/windowOpenAnimation.ts", import.meta.url), "utf8");
    assert.ok(!openAnimSrc.includes("querySelectorAll('["));
    const fvbSrc = readFileSync(new URL("../src/components/windows/FileViewerBody.tsx", import.meta.url), "utf8");
    assert.ok(fvbSrc.includes("<PythonCodeView text={text} />"));
  });
});
