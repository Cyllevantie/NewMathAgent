import test from "node:test";
import assert from "node:assert/strict";
import { createMathPolicy } from "./math_live.mjs";

const call = (...ids) => ({ role: "assistant", toolCalls: ids.map(id => ({ id })), content: "" });
const tool = (id, content = "") => ({ role: "tool", toolCallId: id, content });
function rig() {
  const writes = [], plans = [];
  const host = {
    estimate: ms => ms.reduce((n, m) => n + (m.size ?? m.content.length), 0),
    read: path => path, visible: m => m.content, failed: m => m.isError, uuid: () => "id",
    path: () => "/private/dir/cut_id.json",
    write: async input => { writes.push(input); return { ok: true, filePath: host.path() }; },
    plan: (ms, opts) => {
      plans.push(opts);
      return { span: { kind: "span", start: 1, end: 2 }, floorIndex: 1, keptToolCallIds: ["recent"] };
    },
  };
  const api = createMathPolicy(host);
  const input = {
    options: { liveCutMinTokens: 48000, hardThresholdTokens: 450000, shadowDir: "/private" },
    messages: [{ role: "user", size: 50000 }, call("old"), { ...tool("old"), size: 30000 },
      call("recent"), { ...tool("recent"), size: 11000 }],
    makeCheckpointMessage: content => ({ role: "user", content }),
  };
  return { host, api, input, writes, plans };
}

test("exact pairing, parallel outputs, duplicate ids, interleaving and orphans", () => {
  const { api } = rig();
  assert(api.paired([call("a", "b"), tool("b"), tool("a")]));
  for (const rows of [
    [call("a"), tool("x")], [call("a", "a"), tool("a"), tool("a")],
    [call("a"), tool("a"), tool("a")], [call("a")], [tool("x")],
    [call("a"), { role: "user" }, tool("a")], [call(""), tool("")],
    [call("a"), tool("a"), call("a"), tool("a")],
  ]) assert(!api.paired(rows));
});

test("malformed anchors and wrong field types fail closed, unset and empty are valid", () => {
  const { api } = rig();
  assert.equal(api.load(""), null);
  assert.deepEqual(api.load("{}").task_contract_numbers, []);
  for (const bad of ["{", "[]", "null", '{"user_decisions_rejected":[1]}', '{"active_repair_ticket":"x"}']) {
    assert.throws(() => api.load(bad), { name: "PinAnchorsUnavailableError" });
  }
});

test("final card, prefix, repeat, rewrite, budget and invalid cost vetoes", () => {
  const { api } = rig();
  const reason = override => api.veto({ before: 80000, after: 50000, prefix: 40000, rewrite: 10000,
    card: 1000, spent: 0, floor: 48000, ...override });
  assert.equal(reason({}), "");
  assert.equal(reason({ card: 31000 }), "low_gain");
  assert.equal(reason({ after: 80000 }), "not_shorter");
  assert.equal(reason({ after: 72001 }), "low_gain");
  assert.equal(reason({ rewrite: 31000, prefix: 19000 }), "rewrite_cost");
  assert.equal(reason({ spent: 86001 }), "rewrite_budget");
  assert.equal(reason({ before: 60000, after: 20000, prefix: 10000 }), "cache_prefix");
  assert.equal(reason({ before: 68000, spent: 10 }), "repeat_gain");
  assert.equal(reason({ after: NaN }), "invalid_estimate");
});

test("only checkpointed cuts count, retry gap 4, rolling eviction at 48, per-owner and turn", async () => {
  const { api, input } = rig(), owner = {};
  const run = (step, turn = "t", key = owner) => api.apply(input, key, turn, step);
  assert((await run(2)).applied); // Simulate failed checkpoint.
  assert.equal((await run(5)).reason, "cooldown");
  for (const step of [6, 10, 14, 18, 22, 26]) {
    const cut = await run(step);
    assert(cut.applied);
    cut.committed();
    cut.committed();
  }
  assert.equal((await run(30)).reason, "rewrite_budget");
  assert.equal((await run(53)).reason, "rewrite_budget");
  assert((await run(30, "t", {})).applied);
  assert((await run(54)).applied);
  assert((await run(2, "next")).applied);
});

test("low return backs off without writing, and growth is checked after commit", async () => {
  const { api, input, writes } = rig(), owner = {};
  input.messages[2].size = 5000;
  assert.equal((await api.apply(input, owner, "t", 2)).reason, "low_gain");
  assert.equal((await api.apply(input, owner, "t", 4)).reason, "cooldown");
  assert.equal(writes.length, 0);
  input.messages[2].size = 20000;
  const cut = await api.apply(input, owner, "t", 6);
  cut.committed();
  input.messages[2].size = 5000;
  assert.equal((await api.apply(input, owner, "t", 10)).reason, "insufficient_growth");
  assert.equal(writes.length, 1);
});

test("capacity failure preserves input and never creates a committable cut", async () => {
  const { host, api, input } = rig(), before = structuredClone(input.messages);
  host.write = async () => ({ ok: false, reason: "shadow_capacity" });
  const cut = await api.apply(input, {}, "t", 2);
  assert.equal(cut.reason, "shadow_capacity");
  assert.equal(cut.committed, undefined);
  assert.deepEqual(input.messages, before);
});

test("small window has a nonempty interval, then yields before hard threshold", async () => {
  const { api, input } = rig();
  input.options = { ...input.options, hardThresholdTokens: 31536, liveCutMinTokens: 15768 };
  input.messages[0].size = 5000;
  input.messages[2].size = 13000;
  input.messages[4].size = 3000;
  assert((await api.apply(input, {}, "t", 2)).applied);
  input.messages[0].size = 10805;
  assert.equal((await api.apply(input, {}, "t", 2)).reason, "above_stop_line");
});

test("media floor, historical quotes and errors survive noisy numbers", async () => {
  const { api, input, plans } = rig();
  const card = api.render([tool("x", "1.999\n".repeat(250) + "FAILED check\nfigure 42")],
    "span", "C:\\private\\cut_id.json", { unit: "U4" });
  assert(card.includes("FAILED check") && card.includes("figure 42") && !card.includes("private"));
  input.messages[0] = { role: "tool", content: [{ type: "image" }], size: 50000, toolCallId: "x" };
  input.messages.unshift(call("x"));
  await api.apply(input, {}, "t", 2);
  assert.equal(plans[0].minFloorIndex, 2);
  input.messages.push({ role: "user", content: "new direction" });
  assert.equal((await api.apply(input, {}, "t", 2)).reason, "not_tool_boundary");
});

test("protected failures advance the floor, visible assistant decisions stay separate from tool data", async () => {
  const { api, input, plans, writes } = rig();
  input.messages[2].isError = true;
  const skipped = await api.apply(input, {}, "t", 2);
  assert.equal(plans[0].minFloorIndex, 3);
  assert.equal(skipped.reason, "protected_failure");
  assert.equal(writes.length, 0);
  const card = api.render([{ ...call("x"), content: "Assume demand >= 1" }, tool("x", "objective 23")],
    "span", "/tmp/cut.json", { unit: "U3" });
  assert.match(card, /Prior assistant "Assume demand >= 1"/);
  assert(card.includes('[1,"objective 23"]'));
});
