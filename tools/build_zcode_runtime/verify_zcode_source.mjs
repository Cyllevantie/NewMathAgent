import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { lstat, readFile, readdir, readlink, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const toolDir = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(toolDir, "../..");
const lockPath = path.join(toolDir, "zcode-source-lock.json");
const mirrorPath = path.join(repoRoot, "vendor/zcode");
const expectedCommit = "82a618d43999f50b22115cfba5d602ec2c6b9e8b";

function git(args, cwd) {
  return execFileSync("git", args, { cwd, encoding: "utf8", maxBuffer: 16 * 1024 * 1024, stdio: ["ignore", "pipe", "pipe"] }).trim();
}

function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

async function snapshot(root) {
  const entries = [];
  async function visit(relative) {
    const folder = path.join(root, relative);
    const children = await readdir(folder, { withFileTypes: true });
    children.sort((a, b) => a.name.localeCompare(b.name));
    for (const child of children) {
      if (!relative && child.name === ".git") continue;
      const localPath = relative ? path.join(relative, child.name) : child.name;
      const normalized = localPath.split(path.sep).join("/");
      const absolute = path.join(root, localPath);
      const info = await lstat(absolute);
      if (info.isSymbolicLink()) {
        entries.push({ path: normalized, kind: "symlink", hash: sha256(Buffer.from(await readlink(absolute), "utf8")) });
      } else if (info.isDirectory()) {
        await visit(localPath);
      } else if (info.isFile()) {
        entries.push({ path: normalized, kind: "file", hash: sha256(await readFile(absolute)) });
      }
    }
  }
  await visit("");
  return entries;
}

function compare(expected, actual) {
  const expectedMap = new Map(expected.map((entry) => [entry.path, entry]));
  const actualMap = new Map(actual.map((entry) => [entry.path, entry]));
  const missing = [...expectedMap.keys()].filter((key) => !actualMap.has(key));
  const extra = [...actualMap.keys()].filter((key) => !expectedMap.has(key));
  const changed = [];
  for (const [key, entry] of expectedMap) {
    const current = actualMap.get(key);
    if (current && (current.kind !== entry.kind || current.hash !== entry.hash)) changed.push(key);
  }
  if (missing.length || extra.length || changed.length) {
    throw new Error("ZCode source mirror mismatch: missing=" + missing.length + ", extra=" + extra.length + ", changed=" + changed.length + "; " + [...missing, ...extra, ...changed].slice(0, 16).join(", "));
  }
}

const mode = process.argv[2] || "verify";
const sourcePath = process.argv[3] ? path.resolve(process.argv[3]) : "";
if (mode === "lock") {
  if (!sourcePath || git(["rev-parse", "HEAD"], sourcePath) !== expectedCommit) {
    throw new Error("Source checkout does not match the pinned revision.");
  }
  if (git(["status", "--porcelain", "--untracked-files=all"], sourcePath)) {
    throw new Error("Source checkout has local changes; refusing to create lock.");
  }
  const source = await snapshot(sourcePath);
  const mirror = await snapshot(mirrorPath);
  compare(source, mirror);
  const tree = git(["rev-parse", expectedCommit + "^{tree}"], sourcePath);
  await writeFile(lockPath, JSON.stringify({ version: 1, commit: expectedCommit, tree, entries: source }, null, 2) + "\n", "utf8");
  console.log("locked " + source.length + " files at " + expectedCommit);
} else if (mode === "verify") {
  const lock = JSON.parse(await readFile(lockPath, "utf8"));
  const commit = process.argv[4] || expectedCommit;
  if (lock.version !== 1 || lock.commit !== commit || !Array.isArray(lock.entries)) {
    throw new Error("Source lock is missing or does not match the requested revision.");
  }
  const verifyPath = sourcePath || mirrorPath;
  compare(lock.entries, await snapshot(verifyPath));
  console.log("verified " + lock.entries.length + " files at " + lock.commit + " (" + lock.tree + ")");
} else {
  throw new Error("Usage: verify_zcode_source.mjs verify | lock <clean-source-checkout>");
}
