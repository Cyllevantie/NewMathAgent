/** Final ZCode build step. Reject unknown shapes before touching the input. */
import { readFile, writeFile, rename, stat, unlink } from "node:fs/promises";
import { randomUUID } from "node:crypto";
import { Script } from "node:vm";
import { createMathPolicy } from "./math_live.mjs";

const file = process.argv[2];
if (!file) throw Error("Expected zcode-nma.cjs path");
const source = await readFile(file, "utf8");
const factory = createMathPolicy.toString().replace(/\r\n/g, "\n");
const marker = "const __nmaMathLive=(";
function one(re) {
  const matches = [...source.matchAll(re)];
  if (matches.length !== 1) throw Error("Expected one " + re + ", got " + matches.length);
  return matches[0];
}
function name(key) {
  return one(new RegExp('\\(([\\w$]+),"' + key + '"\\)', "g"))[1];
}
function token(id) {
  return id.replaceAll("$", "\\$");
}
if (source.includes(marker)) {
  if (!source.replace(/\r\n/g, "\n").includes(marker + factory) ||
      !source.includes("__nmaMathLive.preserve(") || !source.includes(".committed();")) {
    throw Error("Policy mismatch. Restore the original CLI or rebuild it before updating.");
  }
  new Script(source);
  console.log("NMA policy already present");
} else {
  const load = name("loadPinAnchors"), format = name("formatPinAnchorsBlock");
  const apply = name("applyLiveCut"), summary = name("formatCompactSummaryOrThrow");
  const wiring = [
    "estimate:" + name("estimateMessageTokens"), "plan:" + name("planLiveCut"),
    "path:" + name("shadowPath"), "write:" + name("writeShadowBackup"),
    "visible:" + name("visibleTextOf"), "failed:" + name("isToolFailureMessage"),
    'read:p=>require("node:fs").readFileSync(p,"utf8")', 'uuid:require("node:crypto").randomUUID',
  ];
  const loader = one(new RegExp("function " + token(load) + "\\([\\w$]+\\)\\{[\\s\\S]{1,4000}?(?=function " +
    token(format) + "\\()", "g"));
  const engine = one(new RegExp("async function " + token(apply) + "\\([\\w$]+\\)\\{[\\s\\S]{1,7000}?(?=var [\\w$]+,)", "g"));
  if (!engine[0].includes("shadow_backup_failed") || !loader[0].includes("task_contract_numbers")) {
    throw Error("Unexpected ZCode live compaction implementation");
  }
  const call = one(new RegExp("async function [\\w$]+\\(([\\w$]+),[\\w$]+,([\\w$]+),[\\w$]+,([\\w$]+)\\)" +
    "\\{let [\\w$]+=\\3\\.turnRequestState\\.entries,[^;]{1,180};if\\([^;]{1,80};let [^;]{1,180}," +
    "([\\w$]+)=await " + token(apply) + "\\((\\{messages:[^;]{1,1250}?\"replaceToolContent\"\\)\\})\\)", "g"));
  const [, owner, trace, context, result, args] = call;
  const commit = one(/\.messageHistory\.replaceMessages\([^;]{1,240}\),([\w$]+)\.turnRequestState\.entries=[\w$]+;(?=let [\w$]+=\{trigger:[\w$]+\.TokenPressure,strategy:[\w$]+\.LocalToolResultClear,compactKind:"live_cut")/g);
  if (commit[1] !== context || commit.index <= call.index || commit.index - call.index > 3500) {
    throw Error("Checkpoint ordering changed");
  }
  const pins = one(new RegExp("([\\w$]+)=" + token(format) + "\\(" + token(load) +
    "\\(this\\.config\\.compact\\?\\.pinAnchorsFile\\)\\)", "g"));
  const reply = one(new RegExp("let ([\\w$]+)=" + token(summary) +
    "\\(this,[\\w$]+,[\\w$]+\\),([\\w$]+)=\\1,(?=\\[)", "g"));
  if (reply.index <= pins.index || reply.index - pins.index > 10000) throw Error("Hard summary flow changed");
  const next = source
    .replace(loader[0], () => marker + factory + ")({" + wiring.join(",") + "});\n" +
      "function " + load + "(file){return __nmaMathLive.load(file)}")
    .replace(engine[0], () => "async function " + apply + "(...args){return __nmaMathLive.apply(...args)}")
    .replace(call[0], () => call[0].slice(0, -1) + "," + owner + "," + trace + ".turnId," + context + ".modelStepIndex)")
    .replace(commit[0], () => commit[0] + result + ".committed();")
    .replace(reply[0], () => reply[0].slice(0, -reply[1].length - 1) +
      "__nmaMathLive.preserve(" + reply[1] + "," + pins[1] + "),");
  if (!next.includes(args + "," + owner) || !next.includes("__nmaMathLive.preserve(")) throw Error("Bridge incomplete");
  new Script(next);
  const temp = file + "." + randomUUID() + ".tmp";
  try {
    await writeFile(temp, next, { flag: "wx", mode: (await stat(file)).mode });
    await rename(temp, file);
  } finally {
    await unlink(temp).catch(() => {});
  }
  console.log("Installed Math Live policy");
}
